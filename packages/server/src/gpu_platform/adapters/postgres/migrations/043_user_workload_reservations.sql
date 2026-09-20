-- Accounting preparation only. No agent or batch outbox may execute this subject.
ALTER TABLE control.workloads DROP CONSTRAINT workloads_coordinator_check;
ALTER TABLE control.workloads ADD CONSTRAINT workloads_coordinator_check CHECK
 (coordinator IN ('batch','serving-reservation','serving-lws','user-reservation'));
ALTER TABLE control.workloads DROP CONSTRAINT workloads_execution_mode_check;
ALTER TABLE control.workloads ADD CONSTRAINT workloads_execution_mode_check CHECK(execution_mode IN
 ('fake','kubernetes-cpu-experimental','kubernetes-gpu-experimental','kubernetes-ddp-experimental',
  'kubernetes-ddp-volcano-experimental','serving-reservation-only','kubernetes-serving-experimental','user-reservation-only'));
ALTER TABLE control.workloads DROP CONSTRAINT workload_coordinator_mode;
ALTER TABLE control.workloads ADD CONSTRAINT workload_coordinator_mode CHECK
 ((coordinator='serving-reservation')=(execution_mode='serving-reservation-only') AND
  (coordinator='serving-lws')=(execution_mode='kubernetes-serving-experimental') AND
  (coordinator='user-reservation')=(execution_mode='user-reservation-only'));
ALTER TABLE control.workloads DROP CONSTRAINT serving_accounting_subject;
ALTER TABLE control.workloads ADD CONSTRAINT serving_accounting_subject CHECK
 ((coordinator='batch' AND coalesce(spec->>'kind','training') NOT IN
    ('serving-lws','user-container','user-torchrun','user-lws')) OR
  (coordinator IN ('serving-reservation','serving-lws') AND
   spec->>'kind' IS NOT DISTINCT FROM 'serving-lws' AND credit_enforced) OR
  (coordinator='user-reservation' AND spec->>'kind' IS NOT NULL AND
   spec->>'kind' IN ('user-container','user-torchrun','user-lws') AND credit_enforced));

ALTER TABLE control.user_workload_submissions DROP CONSTRAINT user_workload_submissions_state_check;
ALTER TABLE control.user_workload_submissions ADD CONSTRAINT user_workload_submissions_state_check
 CHECK(state IN ('AwaitingAdmission','Reserved','ReservationUnknown','Cancelled'));
CREATE INDEX user_reserved_scan ON control.user_workload_submissions(position)
 WHERE state='Reserved';
CREATE TABLE control.user_workload_reservations (
 submission_id uuid PRIMARY KEY REFERENCES control.user_workload_submissions(id),
 tenant_id uuid NOT NULL, project_id uuid NOT NULL, pool_id uuid NOT NULL,
 workload_id uuid NOT NULL UNIQUE, attempt_id uuid NOT NULL UNIQUE,
 policy_revision bigint NOT NULL, expires_at timestamptz NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 FOREIGN KEY(tenant_id,project_id,submission_id)
 REFERENCES control.user_workload_revisions(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,project_id,workload_id) REFERENCES control.workloads(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,project_id,attempt_id) REFERENCES control.attempts(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,project_id,pool_id,policy_revision)
 REFERENCES control.user_workload_policies(tenant_id,project_id,pool_id,revision));
CREATE INDEX user_reservation_expiry ON control.user_workload_reservations(expires_at,submission_id);
CREATE FUNCTION control.guard_user_reservation() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NOT EXISTS(SELECT 1 FROM control.user_workload_revisions r
   JOIN control.user_workload_submissions s ON s.id=r.id
   JOIN control.workloads w ON w.id=NEW.workload_id
   JOIN control.attempts a ON a.workload_id=w.id AND a.id=NEW.attempt_id
   JOIN control.grants g ON g.attempt_id=a.id
   JOIN control.user_workload_policies p ON
    (p.tenant_id,p.project_id,p.pool_id,p.revision)=
    (NEW.tenant_id,NEW.project_id,NEW.pool_id,NEW.policy_revision)
   WHERE r.id=NEW.submission_id AND s.state='AwaitingAdmission'
   AND w.coordinator='user-reservation' AND a.agent_id IS NULL
   AND w.submitter_id=r.owner_id AND r.pool_id=NEW.pool_id
   AND w.spec->>'submission_id'=r.id::text
   AND w.spec->>'revision_sha256'=r.revision_sha256
   AND w.spec->>'policy_sha256'=p.policy_sha256
   AND w.spec->'resources'=r.spec->'resources'
   AND (w.spec->'limits'->>'max_allocated_ms')::bigint=
       (r.spec->>'max_allocated_seconds')::bigint*1000
   AND w.spec->>'kind'=CASE r.spec->>'adapter'
     WHEN 'container-v1' THEN 'user-container' WHEN 'torchrun-v1' THEN 'user-torchrun'
     WHEN 'lws-v1' THEN 'user-lws' END
   AND NEW.expires_at=g.start_before AND p.enabled
   AND NEW.expires_at<=(p.policy->>'expires_at')::timestamptz)
 THEN RAISE EXCEPTION 'invalid user reservation accounting link'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER user_reservation_link BEFORE INSERT ON control.user_workload_reservations
 FOR EACH ROW EXECUTE FUNCTION control.guard_user_reservation();
CREATE TRIGGER user_reservation_history BEFORE UPDATE OR DELETE ON control.user_workload_reservations
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE FUNCTION control.guard_user_submission() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF (to_jsonb(NEW)-ARRAY['state','revision','cancelled_at']) IS DISTINCT FROM
    (to_jsonb(OLD)-ARRAY['state','revision','cancelled_at']) OR NEW.revision<>OLD.revision+1 OR NOT
    ((OLD.state='AwaitingAdmission' AND NEW.state IN ('Reserved','Cancelled')) OR
     (OLD.state='Reserved' AND NEW.state IN ('Cancelled','ReservationUnknown')))
 THEN RAISE EXCEPTION 'invalid user submission transition'; END IF;
 IF NEW.state='Reserved' AND NOT EXISTS
    (SELECT 1 FROM control.user_workload_reservations WHERE submission_id=NEW.id)
 THEN RAISE EXCEPTION 'user reservation link required'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER user_submission_transition BEFORE UPDATE ON control.user_workload_submissions
 FOR EACH ROW EXECUTE FUNCTION control.guard_user_submission();
CREATE TRIGGER user_submission_history BEFORE DELETE ON control.user_workload_submissions
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
