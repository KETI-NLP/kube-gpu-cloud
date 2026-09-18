CREATE TABLE control.reader_providers(
 tenant_id uuid NOT NULL REFERENCES control.tenants(id), id uuid NOT NULL,
 agent_id uuid NOT NULL REFERENCES control.agents(id), epoch uuid NOT NULL,
 config_hash text NOT NULL CHECK(config_hash ~ '^[a-f0-9]{64}$'),
 binding jsonb NOT NULL, target jsonb NOT NULL,
 state text NOT NULL CHECK(state IN ('Checking','Verified','Active','Failed','Revoked')),
 revision bigint NOT NULL CHECK(revision>0),
 actor_id uuid NOT NULL, actor_revision bigint NOT NULL,
 started_at timestamptz NOT NULL, expires_at timestamptz NOT NULL,
 proof jsonb, error_code text,
 PRIMARY KEY(tenant_id,id),
 FOREIGN KEY(tenant_id,actor_id) REFERENCES control.principals(tenant_id,id),
 CHECK(expires_at>started_at AND expires_at<=started_at+interval '300 seconds'));
CREATE TABLE control.reader_provider_epochs(
 tenant_id uuid NOT NULL, provider_id uuid NOT NULL, epoch uuid NOT NULL,
 config_hash text NOT NULL, PRIMARY KEY(tenant_id,provider_id,epoch),
 FOREIGN KEY(tenant_id,provider_id) REFERENCES control.reader_providers(tenant_id,id));
CREATE TABLE control.reader_provider_events(
 tenant_id uuid NOT NULL, provider_id uuid NOT NULL, revision bigint NOT NULL,
 state text NOT NULL, actor_id uuid NOT NULL, body jsonb NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,provider_id,revision),
 FOREIGN KEY(tenant_id,provider_id) REFERENCES control.reader_providers(tenant_id,id),
 FOREIGN KEY(tenant_id,actor_id) REFERENCES control.principals(tenant_id,id));
CREATE TRIGGER reader_provider_epoch_immutable BEFORE UPDATE OR DELETE ON control.reader_provider_epochs
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE TRIGGER reader_provider_event_immutable BEFORE UPDATE OR DELETE ON control.reader_provider_events
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
