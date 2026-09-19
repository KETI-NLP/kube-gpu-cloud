-- Withdrawal controls delivery, never proves engine cancellation or releases an allocation.
ALTER TABLE control.serving_invocations ADD COLUMN response_erased_at timestamptz;
DO $$
DECLARE constraint_name text;
BEGIN
 SELECT conname INTO STRICT constraint_name FROM pg_constraint
 WHERE conrelid='control.serving_invocations'::regclass AND contype='c'
   AND pg_get_constraintdef(oid) LIKE '%response IS NOT NULL%';
 EXECUTE format('ALTER TABLE control.serving_invocations DROP CONSTRAINT %I', constraint_name);
END $$;
ALTER TABLE control.serving_invocations ADD CONSTRAINT serving_invocation_response_presence
 CHECK((state='Succeeded')=(response IS NOT NULL OR response_erased_at IS NOT NULL));
ALTER TABLE control.serving_invocations ADD CONSTRAINT serving_invocation_erasure_shape
 CHECK(response_erased_at IS NULL OR (state='Succeeded' AND response IS NULL));

CREATE TABLE control.serving_invocation_withdrawals (
 invocation_id uuid PRIMARY KEY REFERENCES control.serving_invocations(id),
 caller_id uuid NOT NULL REFERENCES control.principals(id),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE control.serving_invocation_erasures (
 invocation_id uuid PRIMARY KEY REFERENCES control.serving_invocation_withdrawals(invocation_id),
 caller_id uuid NOT NULL REFERENCES control.principals(id),
 response_sha256 text NOT NULL CHECK(response_sha256 ~ '^[a-f0-9]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);

CREATE OR REPLACE FUNCTION control.guard_serving_invocation() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_OP='INSERT' THEN
   IF NEW.state<>'Issued' OR NEW.response_erased_at IS NOT NULL OR NOT EXISTS (
     SELECT 1 FROM control.serving_groups g JOIN control.serving_deployments d
       ON d.id=g.deployment_id JOIN control.workloads w ON w.id=g.workload_id
     WHERE g.id=NEW.group_id AND g.tenant_id=NEW.tenant_id
       AND g.project_id=NEW.project_id AND g.deployment_id=NEW.deployment_id
       AND g.state='Submitted' AND d.state='Submitted' AND w.desired='Run'
       AND NEW.deadline<=g.deadline
       AND NEW.engine_witness->>'group_id'=g.id::text
       AND NEW.engine_witness->>'lws_uid'=g.lws_uid::text
       AND EXISTS(SELECT 1 FROM control.principals p
         WHERE p.id=NEW.caller_id AND p.tenant_id=NEW.tenant_id))
   THEN RAISE EXCEPTION 'invalid invocation binding'; END IF;
 ELSIF OLD.state='Succeeded' AND OLD.response IS NOT NULL AND NEW.response IS NULL
   AND NEW.response_erased_at IS NOT NULL
   AND (to_jsonb(NEW)-ARRAY['response','response_erased_at']) =
       (to_jsonb(OLD)-ARRAY['response','response_erased_at'])
   AND EXISTS (SELECT 1 FROM control.serving_invocation_erasures e
     WHERE e.invocation_id=OLD.id AND e.caller_id=OLD.caller_id
       AND e.created_at=NEW.response_erased_at
       AND e.response_sha256=encode(sha256(convert_to(OLD.response::text,'UTF8')),'hex'))
 THEN RETURN NEW;
 ELSE
   IF OLD.state<>'Issued' OR NEW.state NOT IN ('Succeeded','Unknown','Withheld') OR
      (to_jsonb(NEW)-ARRAY['state','response','reason','completed_at']) IS DISTINCT FROM
      (to_jsonb(OLD)-ARRAY['state','response','reason','completed_at']) OR
      (NEW.state='Succeeded' AND EXISTS(SELECT 1 FROM control.serving_invocation_withdrawals
        WHERE invocation_id=OLD.id))
   THEN RAISE EXCEPTION 'immutable invocation intent or outcome'; END IF;
 END IF;
 RETURN NEW;
END $$;

CREATE FUNCTION control.guard_serving_invocation_disposition() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE invocation control.serving_invocations%ROWTYPE;
BEGIN
 SELECT * INTO STRICT invocation FROM control.serving_invocations
   WHERE id=NEW.invocation_id FOR UPDATE;
 IF invocation.caller_id<>NEW.caller_id THEN
   RAISE EXCEPTION 'invocation disposition caller mismatch';
 END IF;
 NEW.created_at := clock_timestamp();
 IF TG_TABLE_NAME='serving_invocation_erasures' THEN
   IF invocation.state<>'Succeeded' OR invocation.response IS NULL THEN
     RAISE EXCEPTION 'no retained successful invocation response';
   END IF;
   NEW.response_sha256 := encode(sha256(convert_to(invocation.response::text,'UTF8')),'hex');
 END IF;
 RETURN NEW;
END $$;
CREATE FUNCTION control.apply_serving_invocation_disposition() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_TABLE_NAME='serving_invocation_withdrawals' THEN
   UPDATE control.serving_invocations SET state='Withheld',reason='CallerWithdrawn',
     completed_at=NEW.created_at WHERE id=NEW.invocation_id AND state='Issued';
 ELSE
   UPDATE control.serving_invocations SET response=NULL,response_erased_at=NEW.created_at
     WHERE id=NEW.invocation_id;
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER serving_invocation_withdrawal_guard BEFORE INSERT ON control.serving_invocation_withdrawals
 FOR EACH ROW EXECUTE FUNCTION control.guard_serving_invocation_disposition();
CREATE TRIGGER serving_invocation_erasure_guard BEFORE INSERT ON control.serving_invocation_erasures
 FOR EACH ROW EXECUTE FUNCTION control.guard_serving_invocation_disposition();
CREATE TRIGGER serving_invocation_withdrawal_apply AFTER INSERT ON control.serving_invocation_withdrawals
 FOR EACH ROW EXECUTE FUNCTION control.apply_serving_invocation_disposition();
CREATE TRIGGER serving_invocation_erasure_apply AFTER INSERT ON control.serving_invocation_erasures
 FOR EACH ROW EXECUTE FUNCTION control.apply_serving_invocation_disposition();
CREATE TRIGGER serving_invocation_withdrawal_immutable BEFORE UPDATE OR DELETE
 ON control.serving_invocation_withdrawals FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE TRIGGER serving_invocation_erasure_immutable BEFORE UPDATE OR DELETE
 ON control.serving_invocation_erasures FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
