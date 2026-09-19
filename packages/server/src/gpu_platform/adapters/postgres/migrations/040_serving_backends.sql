CREATE TABLE control.serving_backends (
 id uuid PRIMARY KEY,
 tenant_id uuid NOT NULL,
 project_id uuid NOT NULL,
 deployment_id uuid NOT NULL,
 group_id uuid NOT NULL REFERENCES control.serving_groups(id),
 generation bigint NOT NULL CHECK(generation>0),
 descriptor jsonb NOT NULL CHECK(jsonb_typeof(descriptor)='object'),
 witness jsonb NOT NULL CHECK(jsonb_typeof(witness)='object'),
 approved_by uuid NOT NULL REFERENCES control.principals(id),
 approver_revision bigint NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 revoked_at timestamptz,
 UNIQUE(deployment_id,generation),
 FOREIGN KEY(tenant_id,project_id,deployment_id)
  REFERENCES control.serving_deployments(tenant_id,project_id,id)
);
CREATE UNIQUE INDEX serving_backend_one_active ON control.serving_backends(deployment_id)
 WHERE revoked_at IS NULL;
CREATE FUNCTION control.guard_serving_backend() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_OP='INSERT' THEN
  IF NEW.revoked_at IS NOT NULL OR NOT EXISTS (
   SELECT 1 FROM control.serving_groups g JOIN control.serving_deployments d ON d.id=g.deployment_id
    JOIN control.principals p ON p.id=NEW.approved_by
   WHERE g.id=NEW.group_id AND g.deployment_id=NEW.deployment_id
    AND g.tenant_id=NEW.tenant_id AND g.project_id=NEW.project_id
    AND g.state='Submitted' AND d.state='Submitted' AND g.deadline>clock_timestamp()
    AND p.tenant_id=g.tenant_id AND p.policy_admin AND NOT p.disabled AND p.revision=NEW.approver_revision
    AND NEW.descriptor->>'group_id'=g.id::text AND NEW.descriptor->>'lws_uid'=g.lws_uid::text
    AND NEW.descriptor->>'cluster_uid'=g.binding->>'cluster_uid'
    AND NEW.descriptor->>'namespace_uid'=g.binding->>'namespace_uid'
    AND NEW.descriptor->>'audience'='gpu-platform:serving-invocation:v1'
    AND NEW.witness->>'group_id'=g.id::text AND NEW.witness->>'lws_uid'=g.lws_uid::text)
   THEN RAISE EXCEPTION 'invalid serving backend binding'; END IF;
 ELSIF OLD.revoked_at IS NOT NULL OR NEW.revoked_at IS NULL OR
  (to_jsonb(NEW)-'revoked_at') IS DISTINCT FROM (to_jsonb(OLD)-'revoked_at')
 THEN RAISE EXCEPTION 'immutable backend registration'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER serving_backend_guard BEFORE INSERT OR UPDATE ON control.serving_backends
 FOR EACH ROW EXECUTE FUNCTION control.guard_serving_backend();
CREATE TRIGGER serving_backend_no_delete BEFORE DELETE ON control.serving_backends
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();

CREATE TABLE control.serving_invocation_credentials (
 id uuid PRIMARY KEY,
 token_hash text NOT NULL UNIQUE CHECK(token_hash ~ '^[a-f0-9]{64}$'),
 backend_id uuid NOT NULL REFERENCES control.serving_backends(id),
 caller_id uuid NOT NULL REFERENCES control.principals(id),
 principal_revision bigint NOT NULL,
 membership_revision bigint NOT NULL,
 audience text NOT NULL CHECK(audience='gpu-platform:serving-invocation:v1'),
 issued_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 expires_at timestamptz NOT NULL,
 revoked_at timestamptz,
 CHECK(expires_at>issued_at AND expires_at<=issued_at+interval '60 seconds')
);
CREATE UNIQUE INDEX serving_invocation_credential_current
 ON control.serving_invocation_credentials(backend_id,caller_id) WHERE revoked_at IS NULL;
CREATE FUNCTION control.guard_serving_invocation_credential() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_OP='INSERT' THEN
  IF NEW.revoked_at IS NOT NULL OR NOT EXISTS (
   SELECT 1 FROM control.serving_backends b JOIN control.serving_groups g ON g.id=b.group_id
    JOIN control.principals p ON p.id=NEW.caller_id AND p.tenant_id=b.tenant_id
    JOIN control.memberships m ON m.tenant_id=b.tenant_id AND m.project_id=b.project_id AND m.principal_id=p.id
   WHERE b.id=NEW.backend_id AND b.revoked_at IS NULL AND g.state='Submitted'
    AND NEW.expires_at<=g.deadline AND NOT p.disabled AND p.revision=NEW.principal_revision
    AND m.active AND m.revision=NEW.membership_revision)
  THEN RAISE EXCEPTION 'invalid invocation credential binding'; END IF;
 ELSIF OLD.revoked_at IS NOT NULL OR NEW.revoked_at IS NULL OR
  (to_jsonb(NEW)-'revoked_at') IS DISTINCT FROM (to_jsonb(OLD)-'revoked_at')
 THEN RAISE EXCEPTION 'immutable invocation credential'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER serving_invocation_credential_guard BEFORE INSERT OR UPDATE ON control.serving_invocation_credentials
 FOR EACH ROW EXECUTE FUNCTION control.guard_serving_invocation_credential();
CREATE TRIGGER serving_invocation_credential_no_delete BEFORE DELETE ON control.serving_invocation_credentials
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();

-- A separate immutable binding keeps the schema038/039 intent and erasure guard unchanged.
CREATE TABLE control.serving_invocation_backend_bindings (
 invocation_id uuid PRIMARY KEY REFERENCES control.serving_invocations(id),
 backend_id uuid NOT NULL REFERENCES control.serving_backends(id)
);
CREATE FUNCTION control.guard_serving_invocation_backend_binding() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NOT EXISTS(SELECT 1 FROM control.serving_invocations i JOIN control.serving_backends b
  ON b.id=NEW.backend_id AND b.group_id=i.group_id AND b.tenant_id=i.tenant_id
  WHERE i.id=NEW.invocation_id AND i.state='Issued' AND b.revoked_at IS NULL)
 THEN RAISE EXCEPTION 'invalid invocation backend binding'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER serving_invocation_backend_binding_guard BEFORE INSERT ON control.serving_invocation_backend_bindings
 FOR EACH ROW EXECUTE FUNCTION control.guard_serving_invocation_backend_binding();
CREATE TRIGGER serving_invocation_backend_binding_immutable BEFORE UPDATE OR DELETE ON control.serving_invocation_backend_bindings
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
