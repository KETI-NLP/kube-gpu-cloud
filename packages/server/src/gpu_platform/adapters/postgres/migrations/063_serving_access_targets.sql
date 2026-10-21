-- Extend the existing approval/credential lifecycle, never synthesize an agent.
ALTER TABLE control.access_leases ALTER COLUMN agent_id DROP NOT NULL;
ALTER TABLE control.access_leases ALTER COLUMN source_id DROP NOT NULL;
ALTER TABLE control.access_leases ALTER COLUMN agent_revision DROP NOT NULL;
ALTER TABLE control.access_leases ADD COLUMN serving_group_id uuid
 REFERENCES control.serving_groups(id);
ALTER TABLE control.access_leases ADD COLUMN serving_lws_uid uuid;
ALTER TABLE control.access_leases ADD CONSTRAINT access_target_kind CHECK (
 (serving_group_id IS NULL AND serving_lws_uid IS NULL AND agent_id IS NOT NULL
  AND source_id IS NOT NULL AND agent_revision IS NOT NULL) OR
 (serving_group_id IS NOT NULL AND serving_lws_uid IS NOT NULL AND agent_id IS NULL
  AND source_id IS NULL AND agent_revision IS NULL
  AND profile IN ('workload-observer','project-observer')));

CREATE FUNCTION control.guard_access_target() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_OP='UPDATE' AND
  (to_jsonb(NEW)-ARRAY['state','revision','revocation_generation','expires_at',
    'approved_by','approver_revision','requested_ttl_seconds','max_expires_at']) IS DISTINCT FROM
  (to_jsonb(OLD)-ARRAY['state','revision','revocation_generation','expires_at',
    'approved_by','approver_revision','requested_ttl_seconds','max_expires_at'])
 THEN RAISE EXCEPTION 'immutable access target and authority snapshot'; END IF;
 IF TG_OP='INSERT' AND NEW.serving_group_id IS NOT NULL AND NOT EXISTS (
  SELECT 1 FROM control.serving_groups g
  JOIN control.serving_deployments d ON d.id=g.deployment_id
  JOIN control.workloads w ON w.id=g.workload_id
  JOIN control.attempts a ON a.id=g.attempt_id AND a.workload_id=w.id
  WHERE g.id=NEW.serving_group_id AND g.tenant_id=NEW.tenant_id
   AND g.project_id=NEW.project_id AND g.lws_uid=NEW.serving_lws_uid
   AND d.profile='user-lws-v1' AND w.coordinator='serving-lws' AND a.agent_id IS NULL
   AND g.binding->>'cluster_uid'=NEW.cluster_uid
   AND g.binding->>'namespace'=NEW.namespace
   AND g.binding->>'namespace_uid'=NEW.namespace_uid)
 THEN RAISE EXCEPTION 'invalid central serving access target'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER access_target_guard BEFORE INSERT OR UPDATE ON control.access_leases
 FOR EACH ROW EXECUTE FUNCTION control.guard_access_target();
