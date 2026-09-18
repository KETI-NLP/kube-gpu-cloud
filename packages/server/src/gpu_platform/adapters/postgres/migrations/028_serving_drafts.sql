-- Persistent intent only. No executable attempts, grants, holds, endpoints or outbox.
ALTER TABLE control.credit_rate_bindings DROP CONSTRAINT credit_rate_bindings_kind_check;
ALTER TABLE control.credit_rate_bindings ADD CONSTRAINT credit_rate_bindings_kind_check
 CHECK(kind IN ('training','cpu-smoke','gpu-smoke','ddp-smoke','serving-lws'));

CREATE TABLE control.serving_deployments(
 id uuid PRIMARY KEY,
 position bigint GENERATED ALWAYS AS IDENTITY UNIQUE,
 tenant_id uuid NOT NULL, project_id uuid NOT NULL, owner_id uuid NOT NULL,
 name text NOT NULL CHECK(length(name) BETWEEN 1 AND 100),
 pool_id uuid NOT NULL REFERENCES control.pools(id),
 profile text NOT NULL CHECK(profile='qwen25-05b-lws-v1'),
 max_allocated_seconds integer NOT NULL CHECK(max_allocated_seconds BETWEEN 60 AND 1800),
 plan jsonb NOT NULL CHECK(jsonb_typeof(plan)='object'),
 state text NOT NULL DEFAULT 'Draft' CHECK(state IN ('Draft','Stopped')),
 revision bigint NOT NULL DEFAULT 1 CHECK(revision>0),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(), stopped_at timestamptz,
 CHECK((state='Stopped')=(stopped_at IS NOT NULL)),
 FOREIGN KEY(tenant_id,project_id) REFERENCES control.projects(tenant_id,id),
 FOREIGN KEY(tenant_id,owner_id) REFERENCES control.principals(tenant_id,id));
CREATE INDEX serving_deployment_page ON control.serving_deployments(tenant_id,project_id,position);

CREATE FUNCTION control.guard_serving_draft() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF (to_jsonb(NEW)-ARRAY['state','revision','stopped_at']) IS DISTINCT FROM
    (to_jsonb(OLD)-ARRAY['state','revision','stopped_at'])
    OR OLD.state<>'Draft' OR NEW.state<>'Stopped' OR NEW.revision<>OLD.revision+1
 THEN RAISE EXCEPTION 'serving draft only permits one stop transition'; END IF;
 RETURN NEW;
END; $$;
CREATE TRIGGER serving_draft_immutable BEFORE UPDATE ON control.serving_deployments
 FOR EACH ROW EXECUTE FUNCTION control.guard_serving_draft();
