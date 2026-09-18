CREATE TABLE control.cluster_sessions(
 tenant_id uuid NOT NULL, lease_id uuid NOT NULL,
 revision bigint NOT NULL CHECK(revision>0),
 state text NOT NULL CHECK(state IN ('Provisioning','Active','Failed')),
 lease_revision bigint NOT NULL, revocation_generation bigint NOT NULL,
 provider_id uuid NOT NULL, provider_epoch uuid NOT NULL,
 provider_revision bigint NOT NULL, provider_hash text NOT NULL,
 issuer jsonb NOT NULL, started_at timestamptz NOT NULL, expires_at timestamptz NOT NULL,
 error_code text,
 PRIMARY KEY(tenant_id,lease_id),
 FOREIGN KEY(tenant_id,lease_id) REFERENCES control.access_leases(tenant_id,id),
 FOREIGN KEY(tenant_id,provider_id) REFERENCES control.reader_providers(tenant_id,id),
 CHECK(expires_at>started_at));
CREATE TABLE control.cluster_session_events(
 tenant_id uuid NOT NULL, lease_id uuid NOT NULL, revision bigint NOT NULL,
 state text NOT NULL, actor_id uuid NOT NULL, body jsonb NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,lease_id,revision),
 FOREIGN KEY(tenant_id,lease_id) REFERENCES control.cluster_sessions(tenant_id,lease_id),
 FOREIGN KEY(tenant_id,actor_id) REFERENCES control.principals(tenant_id,id));
CREATE INDEX cluster_provision_rate ON control.cluster_session_events(tenant_id,actor_id,created_at);
CREATE TABLE control.cluster_credentials(
 token_hash text PRIMARY KEY CHECK(token_hash ~ '^[a-f0-9]{64}$'),
 tenant_id uuid NOT NULL, lease_id uuid NOT NULL, session_revision bigint NOT NULL,
 issued_at timestamptz NOT NULL, expires_at timestamptz NOT NULL,
 FOREIGN KEY(tenant_id,lease_id) REFERENCES control.cluster_sessions(tenant_id,lease_id),
 FOREIGN KEY(tenant_id,lease_id,session_revision) REFERENCES control.cluster_session_events(tenant_id,lease_id,revision),
 CHECK(expires_at>issued_at AND expires_at<=issued_at+interval '60 seconds'));
CREATE INDEX cluster_credential_rate ON control.cluster_credentials(lease_id,issued_at);
CREATE TRIGGER cluster_session_event_immutable BEFORE UPDATE OR DELETE ON control.cluster_session_events
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE TRIGGER cluster_credential_immutable BEFORE UPDATE OR DELETE ON control.cluster_credentials
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
