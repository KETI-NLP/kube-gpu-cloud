-- Durable receipt for the database-owner-only initial operating configuration.
-- The configured rows remain governed by their existing history/CAS constraints;
-- this marker only proves that one complete transaction committed.
CREATE TABLE control.operating_bootstraps (
 bootstrap_id uuid PRIMARY KEY,
 tenant_id uuid NOT NULL UNIQUE REFERENCES control.tenants(id),
 plan_sha256 text NOT NULL CHECK(plan_sha256 ~ '^[a-f0-9]{64}$'),
 contract text NOT NULL CHECK(contract='operating-bootstrap-v1'),
 actor_id uuid NOT NULL,
 summary jsonb NOT NULL CHECK(jsonb_typeof(summary)='object'),
 completed_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 FOREIGN KEY(tenant_id,actor_id) REFERENCES control.principals(tenant_id,id)
);
CREATE TRIGGER operating_bootstrap_immutable
 BEFORE UPDATE OR DELETE ON control.operating_bootstraps
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
