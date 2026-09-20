-- Dedicated two-rank user training; previous accounting subjects and routes stay immutable.
ALTER TABLE control.workloads DROP CONSTRAINT workloads_coordinator_check;
ALTER TABLE control.workloads ADD CONSTRAINT workloads_coordinator_check CHECK
 (coordinator IN ('batch','serving-reservation','serving-lws','user-reservation','user-cpu','user-training'));
ALTER TABLE control.workloads DROP CONSTRAINT workloads_execution_mode_check;
ALTER TABLE control.workloads ADD CONSTRAINT workloads_execution_mode_check CHECK(execution_mode IN
 ('fake','kubernetes-cpu-experimental','kubernetes-gpu-experimental','kubernetes-ddp-experimental',
  'kubernetes-ddp-volcano-experimental','serving-reservation-only','kubernetes-serving-experimental','user-reservation-only','kubernetes-user-cpu-experimental','kubernetes-user-training-experimental'));
ALTER TABLE control.workloads DROP CONSTRAINT workload_coordinator_mode;
ALTER TABLE control.workloads ADD CONSTRAINT workload_coordinator_mode CHECK
 ((coordinator='serving-reservation')=(execution_mode='serving-reservation-only') AND
  (coordinator='serving-lws')=(execution_mode='kubernetes-serving-experimental') AND
  (coordinator='user-reservation')=(execution_mode='user-reservation-only') AND
  (coordinator='user-cpu')=(execution_mode='kubernetes-user-cpu-experimental') AND
  (coordinator='user-training')=(execution_mode='kubernetes-user-training-experimental'));
ALTER TABLE control.workloads DROP CONSTRAINT serving_accounting_subject;
ALTER TABLE control.workloads ADD CONSTRAINT serving_accounting_subject CHECK
 ((coordinator='batch' AND coalesce(spec->>'kind','training') NOT IN
    ('serving-lws','user-container','user-torchrun','user-lws')) OR
  (coordinator IN ('serving-reservation','serving-lws') AND
   spec->>'kind' IS NOT DISTINCT FROM 'serving-lws' AND credit_enforced) OR
  (coordinator='user-reservation' AND spec->>'kind' IS NOT NULL AND
   spec->>'kind' IN ('user-container','user-torchrun','user-lws') AND credit_enforced) OR
  (coordinator='user-cpu' AND spec->>'kind' IS NOT DISTINCT FROM 'user-container' AND credit_enforced) OR
  (coordinator='user-training' AND spec->>'kind' IS NOT DISTINCT FROM 'user-torchrun' AND credit_enforced));


ALTER TABLE control.agents DROP CONSTRAINT agents_runtime_check;
ALTER TABLE control.agents ADD CONSTRAINT agents_runtime_check CHECK(runtime IN
 ('local-simulated','kubernetes-cpu-experimental','kubernetes-gpu-experimental',
 'kubernetes-ddp-experimental','kubernetes-ddp-volcano-experimental','kubernetes-user-cpu-experimental','kubernetes-user-training-experimental'));
ALTER TABLE control.agents DROP CONSTRAINT agent_routing_contract;
ALTER TABLE control.agents ADD CONSTRAINT agent_routing_contract CHECK
 ((routing IS NULL AND runtime<>'kubernetes-user-training-experimental') OR
  (routing IS NOT NULL AND jsonb_typeof(routing)='object' AND
   ((runtime='kubernetes-user-cpu-experimental' AND routing->>'contract' IS NOT DISTINCT FROM 'user-cpu-route-v1') OR
    (runtime='kubernetes-user-training-experimental' AND routing->>'contract' IS NOT DISTINCT FROM 'user-training-route-v1'))));
CREATE TABLE control.user_training_pins(
 attempt_id uuid PRIMARY KEY REFERENCES control.attempts(id),
 body jsonb NOT NULL CHECK(jsonb_typeof(body)='object'));
CREATE OR REPLACE FUNCTION control.guard_user_execution() RETURNS trigger LANGUAGE plpgsql AS $$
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
  AND NOT g.disabled AND ((w.coordinator='user-cpu' AND g.runtime='kubernetes-user-cpu-experimental' AND r.spec->>'adapter'='container-v1') OR
   (w.coordinator='user-training' AND g.runtime='kubernetes-user-training-experimental' AND r.spec->>'adapter'='torchrun-v1' AND g.routing->>'pool_id'=r.pool_id::text))
  AND w.submitter_id=r.owner_id AND r.pool_id=NEW.pool_id
  AND w.spec->>'submission_id'=r.id::text AND w.spec->>'revision_sha256'=r.revision_sha256
  AND w.spec->>'policy_sha256'=p.policy_sha256 AND w.spec->'resources'=r.spec->'resources'
  AND p.enabled)
 THEN RAISE EXCEPTION 'invalid user execution link'; END IF;
 RETURN NEW;
END $$;
CREATE OR REPLACE FUNCTION control.guard_batch_dispatch() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NOT EXISTS(SELECT 1 FROM control.workloads w WHERE w.id=NEW.workload_id
   AND w.tenant_id=NEW.tenant_id AND w.project_id=NEW.project_id AND
   (w.coordinator='batch' OR (w.coordinator IN ('user-cpu','user-training') AND EXISTS
    (SELECT 1 FROM control.user_workload_executions e WHERE e.workload_id=w.id AND e.attempt_id=NEW.attempt_id))))
 THEN RAISE EXCEPTION 'batch dispatch requires an executable coordinator link'; END IF;
 RETURN NEW;
END $$;
CREATE OR REPLACE FUNCTION control.guard_attempt_agent() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.agent_id IS DISTINCT FROM OLD.agent_id AND EXISTS
  (SELECT 1 FROM control.workloads WHERE id=OLD.workload_id AND coordinator IN ('user-cpu','user-training'))
 THEN RAISE EXCEPTION 'attempt agent binding is immutable'; END IF;
 RETURN NEW;
END $$;
CREATE FUNCTION control.guard_user_training_pins() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE k text; rank_index integer;
BEGIN
 IF NOT EXISTS(SELECT 1 FROM control.attempts a
  JOIN control.workloads w ON w.id=a.workload_id JOIN control.agents g ON g.id=a.agent_id
  WHERE a.id=NEW.attempt_id AND w.coordinator='user-training'
  AND g.runtime='kubernetes-user-training-experimental'
  AND NEW.body->>'contract'='user-training-group-v1'
  AND NEW.body->>'attempt_id'=a.id::text
  AND NEW.body->>'configuration_sha256'=g.routing->>'configuration_sha256'
  AND NEW.body->>'namespace_uid'=g.routing->>'namespace_uid'
  AND NEW.body->>'revision_sha256'=w.spec->>'revision_sha256'
  AND NEW.body->>'policy_sha256'=w.spec->>'policy_sha256')
 THEN RAISE EXCEPTION 'invalid training identity'; END IF;
 IF TG_OP='UPDATE' THEN
  IF NEW.attempt_id<>OLD.attempt_id THEN RAISE EXCEPTION 'training attempt is immutable'; END IF;
  FOREACH k IN ARRAY ARRAY['contract','attempt_id','namespace_uid','configuration_sha256','compiled_sha256','revision_sha256','policy_sha256'] LOOP
   IF NEW.body->k IS DISTINCT FROM OLD.body->k THEN RAISE EXCEPTION 'training identity is immutable'; END IF;
  END LOOP;
  FOREACH k IN ARRAY ARRAY['podgroup_uid','service_uid','network_uid'] LOOP
   IF OLD.body->>k IS NOT NULL AND NEW.body->k IS DISTINCT FROM OLD.body->k
   THEN RAISE EXCEPTION 'training object UID is immutable'; END IF;
  END LOOP;
  FOR rank_index IN 0..1 LOOP
   IF (OLD.body->'ranks'->rank_index->>'job_uid' IS NOT NULL AND
       NEW.body->'ranks'->rank_index->'job_uid' IS DISTINCT FROM OLD.body->'ranks'->rank_index->'job_uid') OR
      (OLD.body->'ranks'->rank_index->'pod_uids'<>'[]'::jsonb AND
       NEW.body->'ranks'->rank_index->'pod_uids' IS DISTINCT FROM OLD.body->'ranks'->rank_index->'pod_uids')
   THEN RAISE EXCEPTION 'training rank UID is immutable'; END IF;
  END LOOP;
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER user_training_pins_binding BEFORE INSERT OR UPDATE ON control.user_training_pins
 FOR EACH ROW EXECUTE FUNCTION control.guard_user_training_pins();
CREATE TRIGGER user_training_pins_history BEFORE DELETE ON control.user_training_pins
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
