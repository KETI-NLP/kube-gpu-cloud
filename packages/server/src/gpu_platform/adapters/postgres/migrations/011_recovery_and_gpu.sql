CREATE TABLE control.recovery_issuers(
 id uuid PRIMARY KEY,tenant_id uuid NOT NULL,project_id uuid NOT NULL,owner_id uuid NOT NULL,
 public_key text NOT NULL CHECK(public_key ~ '^[a-f0-9]{64}$'),
 cluster_uid text NOT NULL,namespace text NOT NULL,namespace_uid uuid NOT NULL,node_uid uuid NOT NULL,
 backend text NOT NULL CHECK(backend IN ('fixture-v1','kubernetes-job-v1')),
 disabled boolean NOT NULL DEFAULT false,revision bigint NOT NULL DEFAULT 1,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),UNIQUE(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,project_id) REFERENCES control.projects(tenant_id,id),
 FOREIGN KEY(tenant_id,owner_id) REFERENCES control.principals(tenant_id,id));
CREATE FUNCTION control.protect_recovery_issuer() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
 IF TG_OP='DELETE' OR OLD.disabled OR NOT NEW.disabled OR NEW.revision<>OLD.revision+1
 OR (to_jsonb(OLD)-ARRAY['disabled','revision'])<>(to_jsonb(NEW)-ARRAY['disabled','revision'])
 THEN RAISE EXCEPTION 'issuer identity immutable; revocation only'; END IF; RETURN NEW; END; $$;
CREATE TRIGGER recovery_issuer_guard BEFORE UPDATE OR DELETE ON control.recovery_issuers FOR EACH ROW EXECUTE FUNCTION control.protect_recovery_issuer();
CREATE TABLE control.recovery_challenges(
 id uuid PRIMARY KEY,tenant_id uuid NOT NULL,project_id uuid NOT NULL,workload_id uuid NOT NULL,attempt_id uuid NOT NULL,
 issuer_id uuid NOT NULL,requester_id uuid NOT NULL,body jsonb NOT NULL,body_hash text NOT NULL UNIQUE,
 source_hash text NOT NULL,reason text NOT NULL,created_at timestamptz NOT NULL DEFAULT clock_timestamp(),expires_at timestamptz NOT NULL,
 UNIQUE(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,project_id,workload_id,attempt_id) REFERENCES control.attempts(tenant_id,project_id,workload_id,id),
 FOREIGN KEY(tenant_id,project_id,issuer_id) REFERENCES control.recovery_issuers(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,requester_id) REFERENCES control.principals(tenant_id,id));
CREATE TABLE control.recovery_evidence(
 id uuid PRIMARY KEY REFERENCES control.recovery_challenges(id),body jsonb NOT NULL,signature text NOT NULL CHECK(signature ~ '^[a-f0-9]{128}$'),
 body_hash text NOT NULL,created_at timestamptz NOT NULL DEFAULT clock_timestamp());
CREATE TABLE control.recovery_decisions(
 id uuid PRIMARY KEY REFERENCES control.recovery_challenges(id),tenant_id uuid NOT NULL,actor_id uuid NOT NULL,
 decision text NOT NULL CHECK(decision IN ('Approved','Rejected')),reason text NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 FOREIGN KEY(tenant_id,actor_id) REFERENCES control.principals(tenant_id,id));
CREATE INDEX recovery_attempt_page ON control.recovery_challenges(attempt_id,id);
CREATE FUNCTION control.guard_recovery_decision() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE r record; BEGIN
 SELECT c.tenant_id,c.requester_id,i.owner_id INTO r FROM control.recovery_challenges c
 JOIN control.recovery_issuers i ON i.id=c.issuer_id WHERE c.id=NEW.id;
 IF NOT FOUND OR r.tenant_id<>NEW.tenant_id OR NEW.actor_id IN (r.requester_id,r.owner_id)
 THEN RAISE EXCEPTION 'recovery decision requires separate actor in same tenant'; END IF;
 IF NEW.decision='Approved' AND NOT EXISTS(SELECT 1 FROM control.recovery_evidence WHERE id=NEW.id)
 THEN RAISE EXCEPTION 'approved recovery requires evidence'; END IF;
 RETURN NEW; END; $$;
CREATE TRIGGER recovery_decision_guard BEFORE INSERT ON control.recovery_decisions FOR EACH ROW EXECUTE FUNCTION control.guard_recovery_decision();
CREATE TRIGGER recovery_challenge_immutable BEFORE UPDATE OR DELETE ON control.recovery_challenges FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE TRIGGER recovery_evidence_immutable BEFORE UPDATE OR DELETE ON control.recovery_evidence FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE TRIGGER recovery_decision_immutable BEFORE UPDATE OR DELETE ON control.recovery_decisions FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
-- The GPU adapter is a fixed, single-node development smoke profile.
ALTER TABLE control.agents DROP CONSTRAINT agents_runtime_check;
ALTER TABLE control.agents ADD CHECK(runtime IN ('local-simulated','kubernetes-cpu-experimental','kubernetes-gpu-experimental'));
ALTER TABLE control.workloads DROP CONSTRAINT workloads_execution_mode_check;
ALTER TABLE control.workloads ADD CHECK(execution_mode IN ('fake','kubernetes-cpu-experimental','kubernetes-gpu-experimental'));
ALTER TABLE control.credit_rate_bindings DROP CONSTRAINT credit_rate_bindings_kind_check;
ALTER TABLE control.credit_rate_bindings ADD CHECK(kind IN ('training','cpu-smoke','gpu-smoke'));
