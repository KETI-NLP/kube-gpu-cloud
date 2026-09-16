ALTER TABLE control.principals ADD COLUMN policy_admin boolean NOT NULL DEFAULT false;
CREATE TABLE control.teams(id uuid PRIMARY KEY, tenant_id uuid NOT NULL REFERENCES control.tenants(id), revision bigint NOT NULL DEFAULT 1, UNIQUE(tenant_id,id));
INSERT INTO control.teams(id,tenant_id) SELECT id,tenant_id FROM control.projects;
ALTER TABLE control.projects ADD COLUMN billing_team_id uuid;
UPDATE control.projects SET billing_team_id=id;
ALTER TABLE control.projects ALTER COLUMN billing_team_id SET NOT NULL;
ALTER TABLE control.projects ADD FOREIGN KEY(tenant_id,billing_team_id) REFERENCES control.teams(tenant_id,id);
ALTER TABLE control.workloads ADD COLUMN billing_team_id uuid;
UPDATE control.workloads w SET billing_team_id=p.billing_team_id FROM control.projects p WHERE p.id=w.project_id;
ALTER TABLE control.workloads ALTER COLUMN billing_team_id SET NOT NULL;
ALTER TABLE control.workloads ADD FOREIGN KEY(tenant_id,billing_team_id) REFERENCES control.teams(tenant_id,id);
ALTER TABLE control.workloads ADD COLUMN stop_reason text CHECK(stop_reason IN ('Cancelled','TimedOut','PermissionRevoked','StartWindowExpired'));
ALTER TABLE control.attempts DROP CONSTRAINT attempts_phase_check;
ALTER TABLE control.attempts ADD CHECK(phase IN ('Queued','Preparing','Running','Stopping','Finished'));
ALTER TABLE control.attempts DROP CONSTRAINT attempts_outcome_check;
ALTER TABLE control.attempts ADD CHECK(outcome IN ('Cancelled','TimedOut','Failed'));
ALTER TABLE control.attempts DROP CONSTRAINT attempts_release_state_check;
ALTER TABLE control.attempts ADD CHECK(release_state IN ('NotAllocated','Held','Releasing','ReleaseUnknown','ReleaseVerified'));
ALTER TABLE control.attempts ADD COLUMN wait_reason text;
ALTER TABLE control.attempts ADD COLUMN last_checked_at timestamptz;
CREATE INDEX attempts_scan ON control.attempts(last_checked_at NULLS FIRST,workload_id);
ALTER TABLE control.operations DROP CONSTRAINT operations_action_check;
ALTER TABLE control.operations ADD CHECK(action IN ('Prepare','Stop','Authorize'));
ALTER TABLE control.audit ADD COLUMN detail jsonb NOT NULL DEFAULT '{}';
CREATE TABLE control.pools(id uuid PRIMARY KEY, physical_id uuid NOT NULL, name text NOT NULL);
CREATE TABLE control.quota_buckets(
 id uuid PRIMARY KEY,tenant_id uuid REFERENCES control.tenants(id),
 scope_type text NOT NULL CHECK(scope_type IN ('tenant','principal','team','project','pool','physical')),scope_id uuid NOT NULL,
 gpu_cap bigint NOT NULL CHECK(gpu_cap>=0),cpu_cap bigint NOT NULL CHECK(cpu_cap>=0),memory_cap numeric(30,0) NOT NULL CHECK(memory_cap>=0),
 max_elapsed_ms bigint NOT NULL CHECK(max_elapsed_ms>0),
 reserved_gpu bigint NOT NULL DEFAULT 0 CHECK(reserved_gpu>=0),reserved_cpu bigint NOT NULL DEFAULT 0 CHECK(reserved_cpu>=0),
 reserved_memory numeric(30,0) NOT NULL DEFAULT 0 CHECK(reserved_memory>=0),revision bigint NOT NULL DEFAULT 1,
 UNIQUE NULLS NOT DISTINCT(tenant_id,scope_type,scope_id),
 CHECK((scope_type='physical')=(tenant_id IS NULL)));
CREATE TABLE control.reservations(
 id uuid PRIMARY KEY,tenant_id uuid NOT NULL,project_id uuid NOT NULL,workload_id uuid NOT NULL,attempt_id uuid NOT NULL UNIQUE,
 state text NOT NULL CHECK(state IN ('Held','Bound','Unknown','Released')),gpu bigint NOT NULL CHECK(gpu>0),cpu bigint NOT NULL CHECK(cpu>0),memory numeric(30,0) NOT NULL CHECK(memory>0),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),released_at timestamptz,
 FOREIGN KEY(tenant_id,project_id,attempt_id) REFERENCES control.attempts(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,project_id,workload_id) REFERENCES control.workloads(tenant_id,project_id,id));
CREATE TABLE control.reservation_buckets(reservation_id uuid NOT NULL REFERENCES control.reservations(id),bucket_id uuid NOT NULL REFERENCES control.quota_buckets(id),PRIMARY KEY(reservation_id,bucket_id));
CREATE TABLE control.grants(
 id uuid PRIMARY KEY,reservation_id uuid NOT NULL UNIQUE REFERENCES control.reservations(id),attempt_id uuid NOT NULL UNIQUE REFERENCES control.attempts(id),
 epoch bigint NOT NULL,generation bigint NOT NULL,grant_revision bigint NOT NULL DEFAULT 1,
 resource_hash text NOT NULL,policy_snapshot jsonb NOT NULL,resource_envelope jsonb NOT NULL,
 remaining_ms bigint NOT NULL CHECK(remaining_ms>0),start_before timestamptz NOT NULL,created_at timestamptz NOT NULL DEFAULT clock_timestamp());
CREATE TRIGGER immutable_grant BEFORE UPDATE OR DELETE ON control.grants FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE TABLE control.usage_intervals(
 id uuid PRIMARY KEY,tenant_id uuid NOT NULL,project_id uuid NOT NULL,attempt_id uuid NOT NULL,
 gpu bigint NOT NULL CHECK(gpu>0),cpu bigint NOT NULL CHECK(cpu>0),memory numeric(30,0) NOT NULL CHECK(memory>0),
 started_at timestamptz NOT NULL,ended_at timestamptz,observed_until timestamptz NOT NULL,
 FOREIGN KEY(tenant_id,project_id,attempt_id) REFERENCES control.attempts(tenant_id,project_id,id),
 CHECK(ended_at IS NULL OR ended_at>=started_at),CHECK(observed_until>=started_at));
CREATE INDEX usage_attempt ON control.usage_intervals(attempt_id);
ALTER TABLE control.ledger ADD COLUMN interval_id uuid REFERENCES control.usage_intervals(id);
ALTER TABLE control.ledger ADD COLUMN segment_start timestamptz;
ALTER TABLE control.ledger ADD COLUMN segment_end timestamptz;
ALTER TABLE control.ledger ADD COLUMN cpu_millicore_ms numeric(38,0) NOT NULL DEFAULT 0 CHECK(cpu_millicore_ms>=0);
ALTER TABLE control.ledger ADD COLUMN memory_byte_ms numeric(38,0) NOT NULL DEFAULT 0 CHECK(memory_byte_ms>=0);
ALTER TABLE control.ledger ADD COLUMN billing_team_id uuid REFERENCES control.teams(id);
CREATE UNIQUE INDEX ledger_segment ON control.ledger(interval_id,segment_start);
CREATE INDEX ledger_project ON control.ledger(tenant_id,project_id,segment_start);
ALTER TABLE fake_runtime.executions ADD COLUMN started_at timestamptz;
ALTER TABLE fake_runtime.executions ADD COLUMN deadline timestamptz;
ALTER TABLE fake_runtime.executions ADD COLUMN observed_at timestamptz;
ALTER TABLE fake_runtime.executions ADD COLUMN stopped boolean NOT NULL DEFAULT false;
ALTER TABLE fake_runtime.executions ADD COLUMN stop_reason text;
CREATE TABLE fake_runtime.allocations(
 id uuid PRIMARY KEY,attempt_id uuid NOT NULL REFERENCES fake_runtime.executions(attempt_id),
 gpu bigint NOT NULL,cpu bigint NOT NULL,memory numeric(30,0) NOT NULL,started_at timestamptz NOT NULL,ended_at timestamptz);
