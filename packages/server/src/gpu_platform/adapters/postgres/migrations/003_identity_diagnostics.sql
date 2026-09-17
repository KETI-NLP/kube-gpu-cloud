ALTER TABLE control.memberships ADD COLUMN revision bigint NOT NULL DEFAULT 1 CHECK(revision>0);
ALTER TABLE control.workloads ADD COLUMN principal_revision bigint NOT NULL DEFAULT 1;
ALTER TABLE control.workloads ADD COLUMN membership_revision bigint NOT NULL DEFAULT 1;
UPDATE control.workloads w SET principal_revision=p.revision FROM control.principals p WHERE p.id=w.submitter_id;
ALTER TABLE control.audit ALTER COLUMN project_id DROP NOT NULL;
CREATE INDEX audit_page ON control.audit(tenant_id,created_at,id);
CREATE INDEX audit_target_page ON control.audit(tenant_id,target_id,created_at,id);
CREATE TABLE control.admin_commands(
 tenant_id uuid NOT NULL,actor_id uuid NOT NULL,action text NOT NULL,key text NOT NULL,
 request_hash text NOT NULL,response jsonb,
 PRIMARY KEY(tenant_id,actor_id,action,key),
 FOREIGN KEY(tenant_id,actor_id) REFERENCES control.principals(tenant_id,id));
CREATE TABLE control.revocations(
 id uuid PRIMARY KEY,tenant_id uuid NOT NULL,principal_id uuid NOT NULL,project_id uuid,
 cutoff_revision bigint NOT NULL CHECK(cutoff_revision>0),created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 FOREIGN KEY(tenant_id,principal_id) REFERENCES control.principals(tenant_id,id),
 FOREIGN KEY(tenant_id,project_id) REFERENCES control.projects(tenant_id,id));
CREATE INDEX revocation_subject ON control.revocations(tenant_id,principal_id,project_id,cutoff_revision);
CREATE TRIGGER revocation_append_only BEFORE UPDATE OR DELETE ON control.revocations
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
-- Preserve pre-upgrade revocations across later reactivation. Workload snapshots
-- above retain the old revision; every currently revoked scope gets a higher fence.
UPDATE control.principals SET revision=revision+1 WHERE disabled;
INSERT INTO control.revocations(id,tenant_id,principal_id,cutoff_revision)
 SELECT gen_random_uuid(),tenant_id,id,revision FROM control.principals WHERE disabled;
UPDATE control.memberships SET revision=revision+1 WHERE NOT active;
INSERT INTO control.revocations(id,tenant_id,principal_id,project_id,cutoff_revision)
 SELECT gen_random_uuid(),tenant_id,principal_id,project_id,revision FROM control.memberships WHERE NOT active;
