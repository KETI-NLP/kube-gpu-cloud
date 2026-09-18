-- A local authorization probe issuer, not a Kubernetes credential provider.
CREATE TABLE control.access_issuers(
 tenant_id uuid NOT NULL REFERENCES control.tenants(id), id uuid NOT NULL,
 audience text NOT NULL, epoch uuid NOT NULL, key_id text NOT NULL,
 revision bigint NOT NULL CHECK(revision>0),
 PRIMARY KEY(tenant_id,id));
CREATE TABLE control.access_issuer_epochs(
 tenant_id uuid NOT NULL, issuer_id uuid NOT NULL, epoch uuid NOT NULL,
 key_id text NOT NULL, actor_id uuid NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,issuer_id,epoch),
 FOREIGN KEY(tenant_id,issuer_id) REFERENCES control.access_issuers(tenant_id,id),
 FOREIGN KEY(tenant_id,actor_id) REFERENCES control.principals(tenant_id,id));
ALTER TABLE control.access_leases ADD UNIQUE(tenant_id,id);
CREATE TABLE control.access_credentials(
 token_hash text PRIMARY KEY CHECK(token_hash ~ '^[a-f0-9]{64}$'),
 lease_id uuid NOT NULL,
 tenant_id uuid NOT NULL, issuer_id uuid NOT NULL, epoch uuid NOT NULL,
 key_id text NOT NULL, audience text NOT NULL,
 lease_revision bigint NOT NULL, revocation_generation bigint NOT NULL,
 issued_at timestamptz NOT NULL, expires_at timestamptz NOT NULL,
 FOREIGN KEY(tenant_id,lease_id) REFERENCES control.access_leases(tenant_id,id),
 CHECK(expires_at>issued_at AND expires_at<=issued_at+interval '60 seconds'),
 FOREIGN KEY(tenant_id,issuer_id,epoch)
 REFERENCES control.access_issuer_epochs(tenant_id,issuer_id,epoch));
CREATE INDEX access_credential_rate ON control.access_credentials(lease_id,issued_at);
CREATE TRIGGER access_epoch_immutable BEFORE UPDATE OR DELETE ON control.access_issuer_epochs
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE TRIGGER access_credential_immutable BEFORE UPDATE OR DELETE ON control.access_credentials
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
