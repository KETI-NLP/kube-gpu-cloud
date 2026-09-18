-- Context links preserve evidence; they never change release/accounting state.
ALTER TABLE control.inventory_scopes ADD UNIQUE(tenant_id,project_id,agent_id);
ALTER TABLE control.investigations ADD UNIQUE(tenant_id,project_id,workload_id,attempt_id,id);
CREATE TABLE control.inventory_attempt_links(
 id uuid PRIMARY KEY, position bigserial UNIQUE NOT NULL,
 tenant_id uuid NOT NULL, project_id uuid NOT NULL, agent_id uuid NOT NULL,
 workload_id uuid NOT NULL, attempt_id uuid NOT NULL,
 actor_id uuid NOT NULL, source_id uuid NOT NULL, namespace_uid text NOT NULL,
 scope_revision bigint NOT NULL, scan_seq bigint NOT NULL CHECK(scan_seq>0),
 scan_digest text NOT NULL CHECK(scan_digest ~ '^[a-f0-9]{64}$'),
 investigation_id uuid, investigation_revision bigint,
 reason text NOT NULL CHECK(length(btrim(reason)) BETWEEN 1 AND 256),
 context jsonb NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(agent_id,attempt_id,scan_seq),
 CHECK((investigation_id IS NULL)=(investigation_revision IS NULL)),
 FOREIGN KEY(tenant_id,project_id,agent_id) REFERENCES control.inventory_scopes(tenant_id,project_id,agent_id),
 FOREIGN KEY(tenant_id,project_id,workload_id,attempt_id) REFERENCES control.attempts(tenant_id,project_id,workload_id,id),
 FOREIGN KEY(attempt_id,agent_id) REFERENCES control.attempts(id,agent_id),
 FOREIGN KEY(tenant_id,actor_id) REFERENCES control.principals(tenant_id,id),
 FOREIGN KEY(agent_id,scope_revision) REFERENCES control.inventory_events(agent_id,revision),
 FOREIGN KEY(tenant_id,project_id,workload_id,attempt_id,investigation_id)
 REFERENCES control.investigations(tenant_id,project_id,workload_id,attempt_id,id));
CREATE INDEX inventory_link_scope ON control.inventory_attempt_links(agent_id,position);
CREATE INDEX inventory_link_workload ON control.inventory_attempt_links(tenant_id,workload_id,position);
CREATE TRIGGER inventory_link_immutable BEFORE UPDATE OR DELETE ON control.inventory_attempt_links
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();

-- Find one attempt binding without walking the agent-wide command history.
CREATE INDEX inventory_command_binding
 ON control.agent_commands(agent_id,attempt_id,created_at,id);
