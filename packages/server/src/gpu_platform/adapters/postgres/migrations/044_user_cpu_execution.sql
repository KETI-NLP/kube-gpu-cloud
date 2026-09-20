-- Dedicated bounded user CPU execution. Existing reservation-only subjects stay immutable.
ALTER TABLE control.workloads DROP CONSTRAINT workloads_coordinator_check;
ALTER TABLE control.workloads ADD CONSTRAINT workloads_coordinator_check CHECK
 (coordinator IN ('batch','serving-reservation','serving-lws','user-reservation','user-cpu'));
ALTER TABLE control.workloads DROP CONSTRAINT workloads_execution_mode_check;
ALTER TABLE control.workloads ADD CONSTRAINT workloads_execution_mode_check CHECK(execution_mode IN
 ('fake','kubernetes-cpu-experimental','kubernetes-gpu-experimental','kubernetes-ddp-experimental',
  'kubernetes-ddp-volcano-experimental','serving-reservation-only','kubernetes-serving-experimental','user-reservation-only','kubernetes-user-cpu-experimental'));
ALTER TABLE control.workloads DROP CONSTRAINT workload_coordinator_mode;
ALTER TABLE control.workloads ADD CONSTRAINT workload_coordinator_mode CHECK
 ((coordinator='serving-reservation')=(execution_mode='serving-reservation-only') AND
  (coordinator='serving-lws')=(execution_mode='kubernetes-serving-experimental') AND
  (coordinator='user-reservation')=(execution_mode='user-reservation-only') AND
  (coordinator='user-cpu')=(execution_mode='kubernetes-user-cpu-experimental'));
ALTER TABLE control.workloads DROP CONSTRAINT serving_accounting_subject;
ALTER TABLE control.workloads ADD CONSTRAINT serving_accounting_subject CHECK
 ((coordinator='batch' AND coalesce(spec->>'kind','training') NOT IN
    ('serving-lws','user-container','user-torchrun','user-lws')) OR
  (coordinator IN ('serving-reservation','serving-lws') AND
   spec->>'kind' IS NOT DISTINCT FROM 'serving-lws' AND credit_enforced) OR
  (coordinator='user-reservation' AND spec->>'kind' IS NOT NULL AND
   spec->>'kind' IN ('user-container','user-torchrun','user-lws') AND credit_enforced) OR
  (coordinator='user-cpu' AND spec->>'kind' IS NOT DISTINCT FROM 'user-container' AND credit_enforced));


ALTER TABLE control.agents DROP CONSTRAINT agents_runtime_check;
ALTER TABLE control.agents ADD CONSTRAINT agents_runtime_check CHECK(runtime IN
 ('local-simulated','kubernetes-cpu-experimental','kubernetes-gpu-experimental',
 'kubernetes-ddp-experimental','kubernetes-ddp-volcano-experimental','kubernetes-user-cpu-experimental'));
ALTER TABLE control.user_workload_submissions DROP CONSTRAINT user_workload_submissions_state_check;
ALTER TABLE control.user_workload_submissions ADD CONSTRAINT user_workload_submissions_state_check
 CHECK(state IN ('AwaitingAdmission','Reserved','ReservationUnknown','ExecutionRequested','Cancelled'));
CREATE TABLE control.user_workload_executions(
 submission_id uuid PRIMARY KEY REFERENCES control.user_workload_submissions(id),
 tenant_id uuid NOT NULL, project_id uuid NOT NULL, pool_id uuid NOT NULL,
 workload_id uuid NOT NULL UNIQUE, attempt_id uuid NOT NULL UNIQUE, agent_id uuid NOT NULL,
 policy_revision bigint NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 FOREIGN KEY(tenant_id,project_id,submission_id) REFERENCES control.user_workload_revisions(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,project_id,workload_id) REFERENCES control.workloads(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,project_id,attempt_id) REFERENCES control.attempts(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,project_id,agent_id) REFERENCES control.agents(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,project_id,pool_id,policy_revision)
 REFERENCES control.user_workload_policies(tenant_id,project_id,pool_id,revision));
CREATE FUNCTION control.guard_user_execution() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NOT EXISTS(SELECT 1 FROM control.user_workload_revisions r
  JOIN control.user_workload_submissions s ON s.id=r.id
  JOIN control.workloads w ON w.id=NEW.workload_id
  JOIN control.attempts a ON a.id=NEW.attempt_id AND a.workload_id=w.id
  JOIN control.agents g ON g.id=NEW.agent_id AND g.id=a.agent_id
  JOIN control.user_workload_policies p ON
   (p.tenant_id,p.project_id,p.pool_id,p.revision)=
   (NEW.tenant_id,NEW.project_id,NEW.pool_id,NEW.policy_revision)
  WHERE r.id=NEW.submission_id AND s.state IN ('AwaitingAdmission','Reserved')
  AND w.coordinator='user-cpu' AND g.runtime='kubernetes-user-cpu-experimental' AND NOT g.disabled
  AND w.submitter_id=r.owner_id AND r.pool_id=NEW.pool_id
  AND w.spec->>'submission_id'=r.id::text AND w.spec->>'revision_sha256'=r.revision_sha256
  AND w.spec->>'policy_sha256'=p.policy_sha256 AND w.spec->'resources'=r.spec->'resources'
  AND r.spec->>'adapter'='container-v1' AND p.enabled)
 THEN RAISE EXCEPTION 'invalid user execution link'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER user_execution_link BEFORE INSERT ON control.user_workload_executions
 FOR EACH ROW EXECUTE FUNCTION control.guard_user_execution();
CREATE TRIGGER user_execution_history BEFORE UPDATE OR DELETE ON control.user_workload_executions
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE OR REPLACE FUNCTION control.guard_user_submission() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF (to_jsonb(NEW)-ARRAY['state','revision','cancelled_at']) IS DISTINCT FROM
    (to_jsonb(OLD)-ARRAY['state','revision','cancelled_at']) OR NEW.revision<>OLD.revision+1 OR NOT
    ((OLD.state='AwaitingAdmission' AND NEW.state IN ('Reserved','Cancelled','ExecutionRequested')) OR
     (OLD.state='Reserved' AND NEW.state IN ('Cancelled','ReservationUnknown','ExecutionRequested')) OR
     (OLD.state='ExecutionRequested' AND NEW.state='ExecutionRequested'))
 THEN RAISE EXCEPTION 'invalid user submission transition'; END IF;
 IF NEW.state='Reserved' AND NOT EXISTS
    (SELECT 1 FROM control.user_workload_reservations WHERE submission_id=NEW.id)
 THEN RAISE EXCEPTION 'user reservation link required'; END IF;
 IF NEW.state='ExecutionRequested' AND NOT EXISTS
    (SELECT 1 FROM control.user_workload_executions WHERE submission_id=NEW.id)
 THEN RAISE EXCEPTION 'user execution link required'; END IF;
 RETURN NEW;
END $$;
CREATE OR REPLACE FUNCTION control.guard_batch_dispatch() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NOT EXISTS(SELECT 1 FROM control.workloads w WHERE w.id=NEW.workload_id
   AND w.tenant_id=NEW.tenant_id AND w.project_id=NEW.project_id AND
   (w.coordinator='batch' OR (w.coordinator='user-cpu' AND EXISTS
    (SELECT 1 FROM control.user_workload_executions e WHERE e.workload_id=w.id AND e.attempt_id=NEW.attempt_id))))
 THEN RAISE EXCEPTION 'batch dispatch requires an executable coordinator link'; END IF;
 RETURN NEW;
END $$;
