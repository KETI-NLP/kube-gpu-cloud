CREATE TABLE control.agents(
 id uuid PRIMARY KEY,tenant_id uuid NOT NULL,project_id uuid NOT NULL,source_id uuid NOT NULL,
 cluster_uid text NOT NULL,namespace text NOT NULL,token_hash text NOT NULL UNIQUE,
 disabled boolean NOT NULL DEFAULT false,revision bigint NOT NULL DEFAULT 1,
 ack_seq bigint NOT NULL DEFAULT 0 CHECK(ack_seq>=0),last_seen_at timestamptz,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(tenant_id,project_id),UNIQUE(cluster_uid,namespace),UNIQUE(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,project_id) REFERENCES control.projects(tenant_id,id));
ALTER TABLE control.attempts ADD COLUMN agent_id uuid;
ALTER TABLE control.attempts ADD FOREIGN KEY(tenant_id,project_id,agent_id) REFERENCES control.agents(tenant_id,project_id,id);
ALTER TABLE control.attempts ADD UNIQUE(id,agent_id);
CREATE TABLE control.agent_commands(
 id uuid PRIMARY KEY REFERENCES control.outbox(command_id),agent_id uuid NOT NULL REFERENCES control.agents(id),
 attempt_id uuid NOT NULL REFERENCES control.attempts(id),body jsonb NOT NULL,body_hash text NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(id,agent_id),FOREIGN KEY(attempt_id,agent_id) REFERENCES control.attempts(id,agent_id));
CREATE INDEX agent_command_poll ON control.agent_commands(agent_id,created_at,id);
CREATE TRIGGER agent_command_immutable BEFORE UPDATE OR DELETE ON control.agent_commands
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE TABLE control.agent_observations(
 agent_id uuid NOT NULL REFERENCES control.agents(id),seq bigint NOT NULL CHECK(seq>0),
 command_id uuid NOT NULL REFERENCES control.agent_commands(id),body_hash text NOT NULL,result jsonb NOT NULL,
 received_at timestamptz NOT NULL DEFAULT clock_timestamp(),PRIMARY KEY(agent_id,seq),
 FOREIGN KEY(command_id,agent_id) REFERENCES control.agent_commands(id,agent_id));
CREATE INDEX agent_observation_command ON control.agent_observations(command_id,seq DESC);
CREATE TRIGGER agent_observation_immutable BEFORE UPDATE OR DELETE ON control.agent_observations
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
