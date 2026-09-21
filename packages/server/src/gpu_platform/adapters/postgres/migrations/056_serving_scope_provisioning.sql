-- Durable product-owned Kubernetes scope plans and UID-bound execution journal.
CREATE TABLE control.user_serving_scopes (
 id uuid PRIMARY KEY,
 tenant_id uuid NOT NULL,
 project_id uuid NOT NULL,
 revision bigint NOT NULL CHECK(revision>0),
 state text NOT NULL CHECK(state IN ('Planned','Applying','Ready','Failed','Unknown','Deleting','Absent')),
 plan jsonb NOT NULL CHECK(jsonb_typeof(plan)='object'),
 plan_sha256 text NOT NULL CHECK(plan_sha256 ~ '^[a-f0-9]{64}$'),
 ownership_token uuid NOT NULL,
 cluster_uid uuid NOT NULL,
 namespace text NOT NULL CHECK(namespace ~ '^[a-z][a-z0-9-]{0,62}$'),
 queue text NOT NULL CHECK(queue ~ '^[a-z][a-z0-9-]{0,62}$'),
 approved_by uuid NOT NULL REFERENCES control.principals(id),
 approver_revision bigint NOT NULL,
 expires_at timestamptz NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(cluster_uid,namespace),
 UNIQUE(cluster_uid,queue),
 FOREIGN KEY(tenant_id,project_id) REFERENCES control.projects(tenant_id,id)
);

CREATE TABLE control.user_serving_scope_objects (
 scope_id uuid NOT NULL REFERENCES control.user_serving_scopes(id),
 logical_key text NOT NULL CHECK(logical_key ~ '^[a-z][a-z0-9-]{0,62}$'),
 ordinal integer NOT NULL CHECK(ordinal BETWEEN 0 AND 63),
 api_version text NOT NULL,
 kind text NOT NULL,
 name text NOT NULL,
 collection_path text NOT NULL CHECK(collection_path LIKE '/api/%' OR collection_path LIKE '/apis/%'),
 object_path text NOT NULL CHECK(object_path LIKE '/api/%' OR object_path LIKE '/apis/%'),
 desired_body jsonb NOT NULL CHECK(jsonb_typeof(desired_body)='object'),
 desired_sha256 text NOT NULL CHECK(desired_sha256 ~ '^[a-f0-9]{64}$'),
 state text NOT NULL CHECK(state IN ('Planned','Applying','Ready','Unknown','Deleting','Absent','Failed')),
 create_attempts integer NOT NULL DEFAULT 0 CHECK(create_attempts>=0),
 observed_uid uuid,
 uncertain_reason text,
 error_code text,
 updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(scope_id,logical_key),
 UNIQUE(scope_id,ordinal),
 UNIQUE(scope_id,object_path)
);

CREATE TABLE control.user_serving_scope_commands (
 id uuid PRIMARY KEY,
 scope_id uuid NOT NULL REFERENCES control.user_serving_scopes(id),
 goal text NOT NULL CHECK(goal IN ('Apply','Delete')),
 action text NOT NULL CHECK(action IN ('Apply','Reconcile','Delete')),
 state text NOT NULL DEFAULT 'Ready' CHECK(state IN ('Ready','Claimed','Done','Failed')),
 cursor integer NOT NULL DEFAULT 0 CHECK(cursor BETWEEN 0 AND 64),
 lease_epoch bigint NOT NULL DEFAULT 0,
 uncertain_attempts integer NOT NULL DEFAULT 0 CHECK(uncertain_attempts BETWEEN 0 AND 9),
 lease_until timestamptz,
 requested_by uuid NOT NULL REFERENCES control.principals(id),
 automatic boolean NOT NULL DEFAULT false,
 reason text NOT NULL CHECK(length(reason) BETWEEN 1 AND 500),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE UNIQUE INDEX user_serving_scope_active_command
 ON control.user_serving_scope_commands(scope_id) WHERE state IN ('Ready','Claimed');

CREATE TABLE control.user_serving_scope_events (
 position bigserial PRIMARY KEY,
 scope_id uuid NOT NULL REFERENCES control.user_serving_scopes(id),
 command_id uuid REFERENCES control.user_serving_scope_commands(id),
 logical_key text,
 kind text NOT NULL,
 body jsonb NOT NULL CHECK(jsonb_typeof(body)='object'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX user_serving_scope_event_order
 ON control.user_serving_scope_events(scope_id,position);
CREATE TRIGGER user_serving_scope_event_immutable
 BEFORE UPDATE OR DELETE ON control.user_serving_scope_events
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();

CREATE FUNCTION control.guard_user_serving_scope_object() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF OLD.scope_id<>NEW.scope_id OR OLD.logical_key<>NEW.logical_key OR OLD.ordinal<>NEW.ordinal OR
    OLD.api_version<>NEW.api_version OR OLD.kind<>NEW.kind OR OLD.name<>NEW.name OR
    OLD.collection_path<>NEW.collection_path OR OLD.object_path<>NEW.object_path OR
    OLD.desired_body<>NEW.desired_body OR OLD.desired_sha256<>NEW.desired_sha256 OR
    (OLD.observed_uid IS NOT NULL AND OLD.observed_uid IS DISTINCT FROM NEW.observed_uid)
 THEN RAISE EXCEPTION 'immutable scope object identity/spec changed'; END IF;
 IF NEW.state='Ready' AND NEW.observed_uid IS NULL THEN
  RAISE EXCEPTION 'ready scope object requires UID';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER user_serving_scope_object_guard
 BEFORE UPDATE ON control.user_serving_scope_objects
 FOR EACH ROW EXECUTE FUNCTION control.guard_user_serving_scope_object();

CREATE FUNCTION control.guard_user_serving_scope() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF OLD.id<>NEW.id OR OLD.tenant_id<>NEW.tenant_id OR OLD.project_id<>NEW.project_id OR
    OLD.plan<>NEW.plan OR OLD.plan_sha256<>NEW.plan_sha256 OR
    OLD.ownership_token<>NEW.ownership_token OR OLD.cluster_uid<>NEW.cluster_uid OR
    OLD.namespace<>NEW.namespace OR OLD.queue<>NEW.queue OR OLD.approved_by<>NEW.approved_by OR
    OLD.approver_revision<>NEW.approver_revision OR OLD.expires_at<>NEW.expires_at
 THEN RAISE EXCEPTION 'immutable scope plan changed'; END IF;
 IF NEW.revision<>OLD.revision AND NEW.revision<>OLD.revision+1 THEN
  RAISE EXCEPTION 'invalid scope revision'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER user_serving_scope_guard BEFORE UPDATE ON control.user_serving_scopes
 FOR EACH ROW EXECUTE FUNCTION control.guard_user_serving_scope();
