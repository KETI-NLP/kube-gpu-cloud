-- Preserve the legacy implicit agent while adding explicit, immutable user CPU routes.
ALTER TABLE control.agents ADD COLUMN routing jsonb;
ALTER TABLE control.agents ADD CONSTRAINT agent_routing_contract CHECK
 (routing IS NULL OR (runtime='kubernetes-user-cpu-experimental'
  AND jsonb_typeof(routing)='object'
  AND routing->>'contract' IS NOT DISTINCT FROM 'user-cpu-route-v1'));
ALTER TABLE control.agents DROP CONSTRAINT agents_tenant_id_project_id_key;
CREATE UNIQUE INDEX agent_legacy_project ON control.agents(tenant_id,project_id)
 WHERE routing IS NULL;
CREATE INDEX agent_route_project ON control.agents(tenant_id,project_id)
 WHERE routing IS NOT NULL;
-- Cluster/namespace uniqueness and the attempt/command agent foreign keys remain intact.
CREATE FUNCTION control.guard_agent_route() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF (OLD.routing IS NOT NULL OR NEW.routing IS NOT NULL) AND
  (to_jsonb(NEW)-ARRAY['disabled','revision','ack_seq','last_seen_at']) IS DISTINCT FROM
  (to_jsonb(OLD)-ARRAY['disabled','revision','ack_seq','last_seen_at'])
 THEN RAISE EXCEPTION 'registered execution route is immutable'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER agent_route_immutable BEFORE UPDATE ON control.agents
 FOR EACH ROW EXECUTE FUNCTION control.guard_agent_route();
CREATE FUNCTION control.guard_attempt_agent() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.agent_id IS DISTINCT FROM OLD.agent_id AND EXISTS
  (SELECT 1 FROM control.workloads WHERE id=OLD.workload_id AND coordinator='user-cpu')
 THEN RAISE EXCEPTION 'attempt agent binding is immutable'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER attempt_agent_immutable BEFORE UPDATE OF agent_id ON control.attempts
 FOR EACH ROW EXECUTE FUNCTION control.guard_attempt_agent();
