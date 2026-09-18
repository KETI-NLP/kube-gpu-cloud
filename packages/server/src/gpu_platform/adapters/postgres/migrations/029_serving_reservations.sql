-- Accounting preparation only: this coordinator cannot dispatch runtime commands.
ALTER TABLE control.workloads ADD COLUMN coordinator text NOT NULL DEFAULT 'batch'
 CHECK(coordinator IN ('batch','serving-reservation'));
ALTER TABLE control.workloads DROP CONSTRAINT workloads_execution_mode_check;
ALTER TABLE control.workloads ADD CONSTRAINT workloads_execution_mode_check CHECK(execution_mode IN
 ('fake','kubernetes-cpu-experimental','kubernetes-gpu-experimental','kubernetes-ddp-experimental','serving-reservation-only'));
ALTER TABLE control.workloads ADD CONSTRAINT workload_coordinator_mode CHECK
 ((coordinator='serving-reservation')=(execution_mode='serving-reservation-only'));
ALTER TABLE control.workloads ADD CONSTRAINT serving_accounting_subject CHECK
 ((coordinator='batch' AND coalesce(spec->>'kind','training')<>'serving-lws') OR
  (coordinator='serving-reservation' AND spec->>'kind' IS NOT DISTINCT FROM 'serving-lws' AND credit_enforced));
CREATE FUNCTION control.guard_workload_coordinator() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.coordinator<>OLD.coordinator OR
    (OLD.coordinator='serving-reservation' AND
     (NEW.spec<>OLD.spec OR NEW.execution_mode<>OLD.execution_mode OR
      NEW.submitter_id<>OLD.submitter_id OR NEW.billing_team_id<>OLD.billing_team_id))
 THEN RAISE EXCEPTION 'immutable workload coordinator and serving accounting subject'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER workload_coordinator_immutable BEFORE UPDATE ON control.workloads
 FOR EACH ROW EXECUTE FUNCTION control.guard_workload_coordinator();

CREATE FUNCTION control.guard_batch_dispatch() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NOT EXISTS(SELECT 1 FROM control.workloads w WHERE w.id=NEW.workload_id
   AND w.tenant_id=NEW.tenant_id AND w.project_id=NEW.project_id AND w.coordinator='batch')
 THEN RAISE EXCEPTION 'batch dispatch cannot own a serving reservation'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER batch_dispatch_only BEFORE INSERT OR UPDATE ON control.outbox
 FOR EACH ROW EXECUTE FUNCTION control.guard_batch_dispatch();

ALTER TABLE control.serving_deployments DROP CONSTRAINT serving_deployments_state_check;
ALTER TABLE control.serving_deployments ADD CONSTRAINT serving_deployments_state_check
 CHECK(state IN ('Draft','Reserved','ReservationUnknown','Stopped'));
CREATE OR REPLACE FUNCTION control.guard_serving_draft() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF (to_jsonb(NEW)-ARRAY['state','revision','stopped_at']) IS DISTINCT FROM
    (to_jsonb(OLD)-ARRAY['state','revision','stopped_at']) OR NEW.revision<>OLD.revision+1 OR NOT
    ((OLD.state='Draft' AND NEW.state IN ('Reserved','Stopped')) OR
     (OLD.state='Reserved' AND NEW.state IN ('Stopped','ReservationUnknown')))
 THEN RAISE EXCEPTION 'invalid serving reservation transition'; END IF;
 RETURN NEW;
END $$;

ALTER TABLE control.serving_deployments ADD UNIQUE(tenant_id,project_id,id);
CREATE TABLE control.serving_reservations(
 deployment_id uuid PRIMARY KEY,
 tenant_id uuid NOT NULL, project_id uuid NOT NULL,
 workload_id uuid NOT NULL UNIQUE, attempt_id uuid NOT NULL UNIQUE,
 expires_at timestamptz NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 FOREIGN KEY(tenant_id,project_id,deployment_id) REFERENCES control.serving_deployments(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,project_id,workload_id) REFERENCES control.workloads(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,project_id,attempt_id) REFERENCES control.attempts(tenant_id,project_id,id));
CREATE FUNCTION control.guard_serving_reservation_link() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NOT EXISTS(SELECT 1 FROM control.serving_deployments d
   JOIN control.workloads w ON w.id=NEW.workload_id
   JOIN control.attempts a ON a.id=NEW.attempt_id AND a.workload_id=w.id
   JOIN control.grants g ON g.attempt_id=a.id
   WHERE d.id=NEW.deployment_id AND d.state='Draft' AND w.coordinator='serving-reservation'
   AND w.submitter_id=d.owner_id AND a.agent_id IS NULL AND g.start_before=NEW.expires_at
   AND w.spec->'resources'->>'pool_id'=d.pool_id::text
   AND w.spec->'serving_plan'=d.plan)
 THEN RAISE EXCEPTION 'serving reservation identity mismatch'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER serving_reservation_link_check BEFORE INSERT ON control.serving_reservations
 FOR EACH ROW EXECUTE FUNCTION control.guard_serving_reservation_link();
CREATE TRIGGER serving_reservation_immutable BEFORE UPDATE OR DELETE ON control.serving_reservations
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
