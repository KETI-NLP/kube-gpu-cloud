-- Dedicated execution subjects never become batch or reservation-only subjects.
ALTER TABLE control.workloads DROP CONSTRAINT workloads_coordinator_check;
ALTER TABLE control.workloads ADD CONSTRAINT workloads_coordinator_check
 CHECK(coordinator IN ('batch','serving-reservation','serving-lws'));
ALTER TABLE control.workloads DROP CONSTRAINT workloads_execution_mode_check;
ALTER TABLE control.workloads ADD CONSTRAINT workloads_execution_mode_check CHECK(execution_mode IN
 ('fake','kubernetes-cpu-experimental','kubernetes-gpu-experimental','kubernetes-ddp-experimental','serving-reservation-only','kubernetes-serving-experimental'));
ALTER TABLE control.workloads DROP CONSTRAINT workload_coordinator_mode;
ALTER TABLE control.workloads ADD CONSTRAINT workload_coordinator_mode CHECK
 ((coordinator='serving-reservation')=(execution_mode='serving-reservation-only') AND
  (coordinator='serving-lws')=(execution_mode='kubernetes-serving-experimental'));
ALTER TABLE control.workloads DROP CONSTRAINT serving_accounting_subject;
ALTER TABLE control.workloads ADD CONSTRAINT serving_accounting_subject CHECK
 ((coordinator='batch' AND coalesce(spec->>'kind','training')<>'serving-lws') OR
  (coordinator IN ('serving-reservation','serving-lws') AND
   spec->>'kind' IS NOT DISTINCT FROM 'serving-lws' AND credit_enforced));
CREATE OR REPLACE FUNCTION control.guard_workload_coordinator() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.coordinator<>OLD.coordinator OR
    (OLD.coordinator<>'batch' AND
     (NEW.spec<>OLD.spec OR NEW.execution_mode<>OLD.execution_mode OR
      NEW.submitter_id<>OLD.submitter_id OR NEW.billing_team_id<>OLD.billing_team_id))
 THEN RAISE EXCEPTION 'immutable workload coordinator and serving accounting subject'; END IF;
 RETURN NEW;
END $$;

ALTER TABLE control.serving_deployments DROP CONSTRAINT serving_deployments_state_check;
ALTER TABLE control.serving_deployments ADD CONSTRAINT serving_deployments_state_check CHECK
 (state IN ('Draft','Reserved','ReservationUnknown','ExecutionPending','Submitted','Stopping','ExecutionUnknown','Stopped'));
CREATE OR REPLACE FUNCTION control.guard_serving_draft() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF (to_jsonb(NEW)-ARRAY['state','revision','stopped_at']) IS DISTINCT FROM
    (to_jsonb(OLD)-ARRAY['state','revision','stopped_at']) OR NEW.revision<>OLD.revision+1 OR NOT
    ((OLD.state='Draft' AND NEW.state IN ('Reserved','Stopped')) OR
     (OLD.state='Reserved' AND NEW.state IN ('Stopped','ReservationUnknown','ExecutionPending')) OR
     (OLD.state='ExecutionPending' AND NEW.state IN ('Submitted','Stopping','Stopped','ExecutionUnknown')) OR
     (OLD.state='Submitted' AND NEW.state IN ('Stopping','ExecutionUnknown')) OR
     (OLD.state='Stopping' AND NEW.state='ExecutionUnknown') OR
     (OLD.state='ExecutionUnknown' AND NEW.state='Stopping'))
 THEN RAISE EXCEPTION 'invalid serving transition'; END IF;
 RETURN NEW;
END $$;

CREATE TABLE control.serving_groups(
 id uuid PRIMARY KEY, deployment_id uuid NOT NULL UNIQUE,
 tenant_id uuid NOT NULL, project_id uuid NOT NULL,
 workload_id uuid NOT NULL UNIQUE, attempt_id uuid NOT NULL UNIQUE,
 binding jsonb NOT NULL CHECK(jsonb_typeof(binding)='object'),
 compiled_manifest jsonb NOT NULL CHECK(jsonb_typeof(compiled_manifest)='object'),
 start_before timestamptz NOT NULL, deadline timestamptz NOT NULL,
 lws_uid uuid, state text NOT NULL DEFAULT 'Pending'
 CHECK(state IN ('Pending','CreateIssued','Submitted','Stopping','Unknown','ApiAbsent','Stopped')),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 CHECK(deadline>start_before AND deadline<=start_before+interval '870 seconds'),
 FOREIGN KEY(tenant_id,project_id,deployment_id) REFERENCES control.serving_deployments(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,project_id,workload_id) REFERENCES control.workloads(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,project_id,attempt_id) REFERENCES control.attempts(tenant_id,project_id,id));
CREATE INDEX serving_groups_pending_scan ON control.serving_groups(created_at,id)
 WHERE state NOT IN ('Stopped','ApiAbsent');
CREATE FUNCTION control.guard_serving_group() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_OP='UPDATE' THEN
   IF (to_jsonb(NEW)-ARRAY['state','lws_uid'])<>(to_jsonb(OLD)-ARRAY['state','lws_uid'])
    OR (OLD.lws_uid IS NOT NULL AND NEW.lws_uid IS DISTINCT FROM OLD.lws_uid)
   THEN RAISE EXCEPTION 'immutable group identity or LWS UID'; END IF;
 ELSE
   IF NOT EXISTS(SELECT 1 FROM control.workloads w JOIN control.attempts a ON a.workload_id=w.id
     JOIN control.grants g ON g.attempt_id=a.id
     JOIN control.serving_deployments d ON d.id=NEW.deployment_id
     WHERE w.id=NEW.workload_id AND a.id=NEW.attempt_id AND w.coordinator='serving-lws'
     AND a.agent_id IS NULL AND d.owner_id=w.submitter_id AND d.state='Reserved'
     AND NEW.start_before=g.start_before
     AND NEW.deadline=g.start_before+g.remaining_ms*interval '1 millisecond'
     AND w.spec->'serving_plan'=d.plan)
   THEN RAISE EXCEPTION 'invalid serving group accounting link'; END IF;
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER serving_group_guard BEFORE INSERT OR UPDATE ON control.serving_groups
 FOR EACH ROW EXECUTE FUNCTION control.guard_serving_group();
CREATE TRIGGER serving_group_no_delete BEFORE DELETE ON control.serving_groups
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();

CREATE TABLE control.serving_commands(
 id uuid PRIMARY KEY, group_id uuid NOT NULL REFERENCES control.serving_groups(id),
 action text NOT NULL CHECK(action IN ('Create','Delete')),
 state text NOT NULL DEFAULT 'Ready' CHECK(state IN ('Ready','Issued','Done','Unknown','Cancelled')),
 lease_epoch bigint NOT NULL DEFAULT 0, lease_until timestamptz,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(group_id,action));
CREATE FUNCTION control.guard_serving_command() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.id<>OLD.id OR NEW.group_id<>OLD.group_id OR NEW.action<>OLD.action
    OR NEW.created_at<>OLD.created_at OR NOT
    ((OLD.state='Ready' AND NEW.state IN ('Issued','Cancelled') AND NEW.lease_epoch=OLD.lease_epoch+1) OR
     (OLD.state IN ('Issued','Unknown') AND NEW.state IN ('Done','Unknown') AND NEW.lease_epoch=OLD.lease_epoch) OR
     (OLD.action='Delete' AND OLD.state='Unknown' AND NEW.state='Ready' AND NEW.lease_epoch=OLD.lease_epoch+1))
 THEN RAISE EXCEPTION 'invalid serving command transition'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER serving_command_guard BEFORE UPDATE ON control.serving_commands
 FOR EACH ROW EXECUTE FUNCTION control.guard_serving_command();
CREATE TRIGGER serving_command_no_delete BEFORE DELETE ON control.serving_commands
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE TABLE control.serving_group_events(
 position bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 group_id uuid NOT NULL REFERENCES control.serving_groups(id),
 kind text NOT NULL, body jsonb NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp());
CREATE INDEX serving_group_events_page ON control.serving_group_events(group_id,position);
CREATE TRIGGER serving_group_event_immutable BEFORE UPDATE OR DELETE ON control.serving_group_events
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
