CREATE SCHEMA control;
CREATE TABLE control.tenants(id uuid PRIMARY KEY, revision bigint NOT NULL DEFAULT 1);
CREATE TABLE control.principals(
 id uuid PRIMARY KEY, tenant_id uuid NOT NULL REFERENCES control.tenants(id), subject text NOT NULL,
 token_hash text UNIQUE NOT NULL, disabled boolean NOT NULL DEFAULT false, revision bigint NOT NULL DEFAULT 1,
 UNIQUE(tenant_id,id), UNIQUE(tenant_id,subject));
CREATE TABLE control.projects(
 id uuid PRIMARY KEY, tenant_id uuid NOT NULL REFERENCES control.tenants(id), name text NOT NULL,
 revision bigint NOT NULL DEFAULT 1, UNIQUE(tenant_id,id));
CREATE TABLE control.memberships(
 tenant_id uuid NOT NULL, project_id uuid NOT NULL, principal_id uuid NOT NULL,
 role text NOT NULL CHECK(role IN ('researcher','manager')), active boolean NOT NULL DEFAULT true,
 PRIMARY KEY(tenant_id,project_id,principal_id),
 FOREIGN KEY(tenant_id,project_id) REFERENCES control.projects(tenant_id,id),
 FOREIGN KEY(tenant_id,principal_id) REFERENCES control.principals(tenant_id,id));
CREATE TABLE control.workloads(
 id uuid PRIMARY KEY, tenant_id uuid NOT NULL, project_id uuid NOT NULL, submitter_id uuid NOT NULL,
 spec jsonb NOT NULL, desired text NOT NULL DEFAULT 'Run' CHECK(desired IN ('Run','Cancel')),
 generation bigint NOT NULL DEFAULT 1 CHECK(generation>0), revision bigint NOT NULL DEFAULT 1 CHECK(revision>0),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,project_id) REFERENCES control.projects(tenant_id,id),
 FOREIGN KEY(tenant_id,submitter_id) REFERENCES control.principals(tenant_id,id));
CREATE INDEX workload_list ON control.workloads(tenant_id,project_id,created_at,id);
CREATE TABLE control.attempts(
 id uuid PRIMARY KEY, tenant_id uuid NOT NULL, project_id uuid NOT NULL, workload_id uuid NOT NULL,
 ordinal integer NOT NULL DEFAULT 1 CHECK(ordinal>0), epoch bigint NOT NULL DEFAULT 1 CHECK(epoch>0),
 phase text NOT NULL DEFAULT 'Queued' CHECK(phase IN ('Queued','Preparing','Stopping','Finished')),
 outcome text CHECK(outcome IN ('Cancelled','Failed')),
 health text NOT NULL DEFAULT 'Healthy' CHECK(health IN ('Healthy','Unknown')),
 release_state text NOT NULL DEFAULT 'NotAllocated' CHECK(release_state IN ('NotAllocated','ReleaseUnknown','ReleaseVerified')),
 observed_generation bigint NOT NULL DEFAULT 0,
 UNIQUE(workload_id,ordinal), UNIQUE(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,project_id,workload_id) REFERENCES control.workloads(tenant_id,project_id,id));
CREATE UNIQUE INDEX active_attempt ON control.attempts(workload_id) WHERE phase <> 'Finished';
CREATE TABLE control.operations(
 id uuid PRIMARY KEY, tenant_id uuid NOT NULL, project_id uuid NOT NULL, workload_id uuid NOT NULL,
 action text NOT NULL CHECK(action IN ('Prepare','Stop')), generation bigint NOT NULL,
 state text NOT NULL DEFAULT 'Accepted' CHECK(state IN ('Accepted','Running','Succeeded','Failed','Superseded')),
 reason text, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,project_id,workload_id) REFERENCES control.workloads(tenant_id,project_id,id));
CREATE TABLE control.idempotency(
 tenant_id uuid NOT NULL, actor_id uuid NOT NULL, project_id uuid NOT NULL,
 action text NOT NULL, key text NOT NULL, request_hash text NOT NULL, response jsonb,
 PRIMARY KEY(tenant_id,actor_id,project_id,action,key),
 FOREIGN KEY(tenant_id,project_id) REFERENCES control.projects(tenant_id,id),
 FOREIGN KEY(tenant_id,actor_id) REFERENCES control.principals(tenant_id,id));
CREATE TABLE control.outbox(
 id uuid PRIMARY KEY, command_id uuid UNIQUE NOT NULL,
 tenant_id uuid NOT NULL, project_id uuid NOT NULL, workload_id uuid NOT NULL, attempt_id uuid NOT NULL,
 operation_id uuid NOT NULL, action text NOT NULL, generation bigint NOT NULL, epoch bigint NOT NULL DEFAULT 1,
 payload jsonb NOT NULL, state text NOT NULL DEFAULT 'Ready' CHECK(state IN ('Ready','Claimed','Done','DeadLetter')),
 priority integer NOT NULL DEFAULT 0, available_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(), lease_until timestamptz, lease_epoch bigint NOT NULL DEFAULT 0,
 retries integer NOT NULL DEFAULT 0, error text,
 UNIQUE(attempt_id,epoch,generation,action),
 FOREIGN KEY(tenant_id,project_id,operation_id) REFERENCES control.operations(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,project_id,workload_id) REFERENCES control.workloads(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,project_id,attempt_id) REFERENCES control.attempts(tenant_id,project_id,id));
CREATE INDEX outbox_ready ON control.outbox(state,available_at);
CREATE TABLE control.audit(
 id uuid PRIMARY KEY, tenant_id uuid NOT NULL, project_id uuid NOT NULL, actor_id uuid NOT NULL,
 action text NOT NULL, target_id uuid NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp());
CREATE TABLE control.ledger(
 id uuid PRIMARY KEY, tenant_id uuid NOT NULL, project_id uuid NOT NULL, attempt_id uuid NOT NULL,
 event_key text NOT NULL UNIQUE, gpu_ms numeric(24,0) NOT NULL CHECK(gpu_ms>=0),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 FOREIGN KEY(tenant_id,project_id,attempt_id) REFERENCES control.attempts(tenant_id,project_id,id));
CREATE FUNCTION control.forbid_history_mutation() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN RAISE EXCEPTION 'append-only history'; END; $$;
CREATE TRIGGER ledger_append_only BEFORE UPDATE OR DELETE ON control.ledger
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE TRIGGER audit_append_only BEFORE UPDATE OR DELETE ON control.audit
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE SCHEMA fake_runtime;
CREATE TABLE fake_runtime.executions(
 attempt_id uuid PRIMARY KEY, epoch bigint NOT NULL, generation bigint NOT NULL,
 desired text NOT NULL CHECK(desired IN ('Run','Cancel')), effect_count integer NOT NULL DEFAULT 1);
CREATE TABLE fake_runtime.inbox(
 command_id uuid PRIMARY KEY, effect_key text UNIQUE NOT NULL, payload_hash text NOT NULL,
 attempt_id uuid NOT NULL, generation bigint NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp());
