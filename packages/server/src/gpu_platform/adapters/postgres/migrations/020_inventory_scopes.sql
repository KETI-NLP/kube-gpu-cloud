CREATE TABLE control.inventory_scopes(
 agent_id uuid PRIMARY KEY, tenant_id uuid NOT NULL, project_id uuid NOT NULL,
 namespace_uid text NOT NULL, state text NOT NULL DEFAULT 'Quarantined'
 CHECK(state IN ('Quarantined','ClearRequested','Clear')),
 revision bigint NOT NULL DEFAULT 1 CHECK(revision>0),
 scan_seq bigint NOT NULL DEFAULT 0, scan_hash text, scan_digest text, scan jsonb,
 scanned_at timestamptz, request_id uuid, UNIQUE(tenant_id,agent_id),
 FOREIGN KEY(tenant_id,project_id,agent_id) REFERENCES control.agents(tenant_id,project_id,id));
CREATE TABLE control.inventory_clear_requests(
 id uuid PRIMARY KEY, agent_id uuid NOT NULL, tenant_id uuid NOT NULL,
 actor_id uuid NOT NULL, actor_revision bigint NOT NULL,
 FOREIGN KEY(tenant_id,agent_id) REFERENCES control.inventory_scopes(tenant_id,agent_id),
 FOREIGN KEY(tenant_id,actor_id) REFERENCES control.principals(tenant_id,id),
 scan_digest text NOT NULL, reason text NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(id,agent_id));
ALTER TABLE control.inventory_scopes ADD FOREIGN KEY(request_id,agent_id)
 REFERENCES control.inventory_clear_requests(id,agent_id);
CREATE TABLE control.inventory_decisions(
 request_id uuid PRIMARY KEY REFERENCES control.inventory_clear_requests(id),
 receipt jsonb NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp());
CREATE TABLE control.inventory_events(
 agent_id uuid NOT NULL REFERENCES control.inventory_scopes(agent_id), revision bigint NOT NULL,
 kind text NOT NULL, body jsonb NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(agent_id,revision));
CREATE TRIGGER inventory_request_immutable BEFORE UPDATE OR DELETE ON control.inventory_clear_requests
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE TRIGGER inventory_decision_immutable BEFORE UPDATE OR DELETE ON control.inventory_decisions
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE TRIGGER inventory_event_immutable BEFORE UPDATE OR DELETE ON control.inventory_events
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
