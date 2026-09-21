-- User programs have a separate immutable intent; existing trial profiles stay unchanged.
ALTER TABLE control.serving_deployments DROP CONSTRAINT serving_deployments_profile_check;
ALTER TABLE control.serving_deployments ADD CONSTRAINT serving_deployments_profile_check
 CHECK(profile IN ('qwen25-05b-lws-v1','user-lws-v1'));

CREATE TABLE control.user_serving_intents(
 deployment_id uuid PRIMARY KEY,
 tenant_id uuid NOT NULL, project_id uuid NOT NULL, pool_id uuid NOT NULL,
 policy_revision bigint NOT NULL,
 principal_revision bigint NOT NULL, membership_revision bigint NOT NULL,
 draft jsonb NOT NULL CHECK(jsonb_typeof(draft)='object'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 FOREIGN KEY(tenant_id,project_id,deployment_id)
 REFERENCES control.serving_deployments(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,project_id,pool_id,policy_revision)
 REFERENCES control.user_workload_policies(tenant_id,project_id,pool_id,revision));
CREATE TRIGGER user_serving_history BEFORE UPDATE OR DELETE ON control.user_serving_intents
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE FUNCTION control.guard_user_serving_intent() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NOT EXISTS(SELECT 1 FROM control.serving_deployments d
  JOIN control.principals p ON p.id=d.owner_id AND p.tenant_id=d.tenant_id
  JOIN control.memberships m ON m.principal_id=p.id AND m.tenant_id=p.tenant_id
   AND m.project_id=d.project_id
  WHERE d.id=NEW.deployment_id AND d.profile='user-lws-v1' AND d.state='Draft'
   AND d.pool_id=NEW.pool_id AND NEW.draft->>'name'=d.name
   AND NEW.draft->'spec'->>'project_id'=d.project_id::text
   AND NEW.draft->'spec'->'resources'->>'pool_id'=d.pool_id::text
   AND NEW.draft->'spec'->>'adapter'='lws-v1'
   AND NEW.draft->'spec'->>'kind'='serving'
   AND p.revision=NEW.principal_revision AND m.revision=NEW.membership_revision
   AND NOT p.disabled AND m.active)
 THEN RAISE EXCEPTION 'invalid user serving intent'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER user_serving_link BEFORE INSERT ON control.user_serving_intents
 FOR EACH ROW EXECUTE FUNCTION control.guard_user_serving_intent();

ALTER TABLE control.workloads DROP CONSTRAINT serving_accounting_subject;
ALTER TABLE control.workloads ADD CONSTRAINT serving_accounting_subject CHECK
 ((coordinator='batch' AND coalesce(spec->>'kind','training') NOT IN
    ('serving-lws','user-container','user-torchrun','user-lws')) OR
  (coordinator IN ('serving-reservation','serving-lws') AND
   spec->>'kind' IS NOT NULL AND spec->>'kind' IN ('serving-lws','user-lws') AND credit_enforced) OR
  (coordinator='user-reservation' AND spec->>'kind' IS NOT NULL AND
   spec->>'kind' IN ('user-container','user-torchrun','user-lws') AND credit_enforced) OR
  (coordinator='user-cpu' AND spec->>'kind' IS NOT DISTINCT FROM 'user-container' AND credit_enforced) OR
  (coordinator='user-training' AND spec->>'kind' IS NOT DISTINCT FROM 'user-torchrun' AND credit_enforced));
