-- A durable send intent precedes external inference. Unknown never permits automatic re-send.
CREATE TABLE control.serving_invocations (
 id uuid PRIMARY KEY,
 tenant_id uuid NOT NULL,
 project_id uuid NOT NULL,
 deployment_id uuid NOT NULL,
 group_id uuid NOT NULL REFERENCES control.serving_groups(id),
 caller_id uuid NOT NULL REFERENCES control.principals(id),
 request_key text NOT NULL CHECK(length(request_key) BETWEEN 1 AND 128),
 request_digest text NOT NULL CHECK(request_digest ~ '^[a-f0-9]{64}$'),
 engine_witness jsonb NOT NULL CHECK(jsonb_typeof(engine_witness)='object'),
 deadline timestamptz NOT NULL,
 state text NOT NULL DEFAULT 'Issued' CHECK(state IN ('Issued','Succeeded','Unknown','Withheld')),
 response jsonb,
 reason text,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 completed_at timestamptz,
 UNIQUE(tenant_id,caller_id,deployment_id,request_key),
 FOREIGN KEY(tenant_id,project_id,deployment_id)
   REFERENCES control.serving_deployments(tenant_id,project_id,id),
 CHECK(deadline>created_at AND deadline<=created_at+interval '30 seconds'),
 CHECK((state='Succeeded')=(response IS NOT NULL)),
 CHECK((state='Issued')=(completed_at IS NULL)),
 CHECK((state IN ('Unknown','Withheld'))=(reason IS NOT NULL))
);
-- Withheld is conservatively unresolved too: a denied response does not cancel engine work.
CREATE UNIQUE INDEX serving_invocation_one_unresolved ON control.serving_invocations(group_id)
 WHERE state IN ('Issued','Unknown','Withheld');
CREATE FUNCTION control.guard_serving_invocation() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_OP='INSERT' THEN
   IF NEW.state<>'Issued' OR NOT EXISTS (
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
 ELSE
   IF OLD.state<>'Issued' OR NEW.state NOT IN ('Succeeded','Unknown','Withheld') OR
      (to_jsonb(NEW)-ARRAY['state','response','reason','completed_at']) IS DISTINCT FROM
      (to_jsonb(OLD)-ARRAY['state','response','reason','completed_at'])
   THEN RAISE EXCEPTION 'immutable invocation intent or outcome'; END IF;
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER serving_invocation_guard BEFORE INSERT OR UPDATE ON control.serving_invocations
 FOR EACH ROW EXECUTE FUNCTION control.guard_serving_invocation();
CREATE TRIGGER serving_invocation_no_delete BEFORE DELETE ON control.serving_invocations
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
