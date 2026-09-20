-- User revisions and operator policy history cannot dispatch through legacy workloads/outbox.
CREATE TABLE control.user_workload_policies (
 tenant_id uuid NOT NULL, project_id uuid NOT NULL, pool_id uuid NOT NULL REFERENCES control.pools(id),
 revision bigint NOT NULL CHECK(revision>0), enabled boolean NOT NULL,
 policy jsonb NOT NULL, policy_sha256 text NOT NULL CHECK(policy_sha256 ~ '^[a-f0-9]{64}$'),
 actor_id uuid NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,project_id,pool_id,revision),
 FOREIGN KEY(tenant_id,project_id) REFERENCES control.projects(tenant_id,id),
 FOREIGN KEY(tenant_id,actor_id) REFERENCES control.principals(tenant_id,id));
CREATE TRIGGER user_policy_history BEFORE UPDATE OR DELETE ON control.user_workload_policies
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE TABLE control.user_workload_revisions (
 id uuid PRIMARY KEY, tenant_id uuid NOT NULL, project_id uuid NOT NULL, owner_id uuid NOT NULL,
 pool_id uuid NOT NULL, policy_revision bigint NOT NULL,
 revision_sha256 text NOT NULL CHECK(revision_sha256 ~ '^[a-f0-9]{64}$'),
 spec jsonb NOT NULL, plan jsonb NOT NULL,
 principal_revision bigint NOT NULL, membership_revision bigint NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,owner_id) REFERENCES control.principals(tenant_id,id),
 FOREIGN KEY(tenant_id,project_id,pool_id,policy_revision)
 REFERENCES control.user_workload_policies(tenant_id,project_id,pool_id,revision));
CREATE TRIGGER user_revision_history BEFORE UPDATE OR DELETE ON control.user_workload_revisions
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE TABLE control.user_workload_submissions (
 id uuid PRIMARY KEY, tenant_id uuid NOT NULL, project_id uuid NOT NULL,
 position bigint GENERATED ALWAYS AS IDENTITY UNIQUE,
 state text NOT NULL DEFAULT 'AwaitingAdmission' CHECK(state IN ('AwaitingAdmission','Cancelled')),
 revision bigint NOT NULL DEFAULT 1 CHECK(revision>0), cancelled_at timestamptz,
 CHECK((state='Cancelled')=(cancelled_at IS NOT NULL)),
 FOREIGN KEY(tenant_id,project_id,id) REFERENCES control.user_workload_revisions(tenant_id,project_id,id));
CREATE INDEX user_submission_page ON control.user_workload_submissions(tenant_id,project_id,position);
ALTER TABLE control.credit_rate_bindings DROP CONSTRAINT credit_rate_bindings_kind_check;
ALTER TABLE control.credit_rate_bindings ADD CONSTRAINT credit_rate_bindings_kind_check CHECK(kind IN
 ('training','cpu-smoke','gpu-smoke','ddp-smoke','serving-lws','ddp-volcano-smoke',
 'user-container','user-torchrun','user-lws'));
