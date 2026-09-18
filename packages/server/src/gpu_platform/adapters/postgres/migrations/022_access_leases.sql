-- Metadata approval only: no credential, external provisioning or Active state.
CREATE TABLE control.access_leases(
 id uuid PRIMARY KEY, position bigint GENERATED ALWAYS AS IDENTITY UNIQUE,
 tenant_id uuid NOT NULL, project_id uuid NOT NULL, principal_id uuid NOT NULL,
 agent_id uuid NOT NULL, source_id uuid NOT NULL, cluster_uid text NOT NULL,
 namespace text NOT NULL, namespace_uid text NOT NULL,
 principal_revision bigint NOT NULL, membership_revision bigint NOT NULL,
 agent_revision bigint NOT NULL, profile text NOT NULL CHECK(profile IN ('workload-observer','project-observer')),
 profile_version integer NOT NULL DEFAULT 1 CHECK(profile_version=1),
 policy_version integer NOT NULL DEFAULT 1 CHECK(policy_version=1),
 state text NOT NULL DEFAULT 'Requested' CHECK(state IN ('Requested','Approved','Denied','Revoked')),
 revision bigint NOT NULL DEFAULT 1 CHECK(revision>0),
 revocation_generation bigint NOT NULL DEFAULT 0 CHECK(revocation_generation>=0),
 requested_ttl_seconds integer NOT NULL CHECK(requested_ttl_seconds BETWEEN 60 AND 3600),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 expires_at timestamptz NOT NULL, max_expires_at timestamptz NOT NULL,
 approved_by uuid, approver_revision bigint,
 reason text NOT NULL CHECK(length(reason) BETWEEN 1 AND 256),
 CHECK(expires_at<=max_expires_at),
 CHECK((approved_by IS NULL)=(approver_revision IS NULL)),
 CHECK((state='Approved')=(approved_by IS NOT NULL)),
 FOREIGN KEY(tenant_id,project_id,agent_id) REFERENCES control.agents(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,principal_id) REFERENCES control.principals(tenant_id,id),
 FOREIGN KEY(tenant_id,approved_by) REFERENCES control.principals(tenant_id,id));
CREATE INDEX access_lease_page ON control.access_leases(tenant_id,project_id,position);
CREATE INDEX access_lease_owner_page ON control.access_leases(tenant_id,project_id,principal_id,position);
CREATE TABLE control.access_lease_events(
 lease_id uuid NOT NULL REFERENCES control.access_leases(id), revision bigint NOT NULL,
 actor_id uuid NOT NULL REFERENCES control.principals(id), kind text NOT NULL,
 body jsonb NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(lease_id,revision));
CREATE TRIGGER access_lease_event_immutable BEFORE UPDATE OR DELETE ON control.access_lease_events
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
