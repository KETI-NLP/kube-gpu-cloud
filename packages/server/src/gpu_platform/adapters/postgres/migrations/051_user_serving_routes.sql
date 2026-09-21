-- Per-group operator route approval and a separate durable user start intent.
CREATE TABLE control.user_serving_routes (
 id uuid PRIMARY KEY,
 tenant_id uuid NOT NULL,
 project_id uuid NOT NULL,
 deployment_id uuid NOT NULL,
 group_id uuid NOT NULL REFERENCES control.serving_groups(id),
 generation bigint NOT NULL CHECK(generation>0),
 route jsonb NOT NULL CHECK(jsonb_typeof(route)='object'),
 route_sha256 text NOT NULL CHECK(route_sha256 ~ '^[a-f0-9]{64}$'),
 approved_by uuid NOT NULL REFERENCES control.principals(id),
 approver_revision bigint NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 revoked_at timestamptz,
 UNIQUE(group_id,generation),
 UNIQUE(id,group_id),
 FOREIGN KEY(tenant_id,project_id,deployment_id) REFERENCES control.serving_deployments(tenant_id,project_id,id)
);
CREATE UNIQUE INDEX user_serving_route_active ON control.user_serving_routes(group_id) WHERE revoked_at IS NULL;
CREATE FUNCTION control.guard_user_serving_route() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_OP='INSERT' THEN
  IF NEW.revoked_at IS NOT NULL OR NOT EXISTS (
   SELECT 1 FROM control.serving_groups g JOIN control.serving_deployments d ON d.id=g.deployment_id
   JOIN control.principals p ON p.id=NEW.approved_by
   WHERE g.id=NEW.group_id AND g.deployment_id=NEW.deployment_id AND g.tenant_id=NEW.tenant_id
    AND g.project_id=NEW.project_id AND d.profile='user-lws-v1' AND g.state='Pending'
    AND d.state='ExecutionPending' AND g.start_before>clock_timestamp()
    AND NEW.route->>'group_id'=g.id::text AND NEW.route->>'attempt_id'=g.attempt_id::text
    AND NEW.route->>'tenant_id'=g.tenant_id::text AND NEW.route->>'project_id'=g.project_id::text
    AND NEW.route->>'pool_id'=d.pool_id::text
    AND p.tenant_id=g.tenant_id AND p.policy_admin AND NOT p.disabled AND p.revision=NEW.approver_revision)
   THEN RAISE EXCEPTION 'invalid user serving route'; END IF;
 ELSIF OLD.revoked_at IS NOT NULL OR NEW.revoked_at IS NULL OR
  (to_jsonb(NEW)-'revoked_at') IS DISTINCT FROM (to_jsonb(OLD)-'revoked_at')
 THEN RAISE EXCEPTION 'immutable user serving route'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER user_serving_route_guard BEFORE INSERT OR UPDATE ON control.user_serving_routes
 FOR EACH ROW EXECUTE FUNCTION control.guard_user_serving_route();
CREATE TRIGGER user_serving_route_no_delete BEFORE DELETE ON control.user_serving_routes
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE TABLE control.user_serving_starts (
 group_id uuid PRIMARY KEY REFERENCES control.serving_groups(id),
 route_id uuid NOT NULL,
 caller_id uuid NOT NULL REFERENCES control.principals(id),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 FOREIGN KEY(route_id,group_id) REFERENCES control.user_serving_routes(id,group_id)
);
CREATE FUNCTION control.guard_user_serving_start() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NOT EXISTS(SELECT 1 FROM control.user_serving_routes r JOIN control.serving_groups g ON g.id=r.group_id
  JOIN control.principals p ON p.id=r.approved_by
  JOIN control.principals caller ON caller.id=NEW.caller_id AND caller.tenant_id=g.tenant_id
  JOIN control.memberships m ON m.principal_id=caller.id AND m.project_id=g.project_id AND m.tenant_id=g.tenant_id
  WHERE r.id=NEW.route_id AND r.group_id=NEW.group_id AND r.revoked_at IS NULL
  AND g.state='Pending' AND g.start_before>clock_timestamp() AND NOT p.disabled AND p.policy_admin
  AND p.revision=r.approver_revision AND NOT caller.disabled AND m.active)
 THEN RAISE EXCEPTION 'invalid user serving start'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER user_serving_start_guard BEFORE INSERT ON control.user_serving_starts
 FOR EACH ROW EXECUTE FUNCTION control.guard_user_serving_start();
CREATE TRIGGER user_serving_start_immutable BEFORE UPDATE OR DELETE ON control.user_serving_starts
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
