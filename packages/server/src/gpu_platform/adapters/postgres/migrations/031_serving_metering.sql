-- Separate serving evidence provenance; no historical allocations or refunds are backfilled.
CREATE TABLE control.serving_meter_sources(
 id uuid PRIMARY KEY, group_id uuid NOT NULL REFERENCES control.serving_groups(id),
 tenant_id uuid NOT NULL, owner_id uuid NOT NULL,
 kind text NOT NULL CHECK(kind IN ('usage','release')),
 public_key text NOT NULL CHECK(public_key ~ '^[a-f0-9]{64}$'),
 contract text NOT NULL CHECK(contract='serving-node-journal-v1'),
 disabled boolean NOT NULL DEFAULT false, revision bigint NOT NULL DEFAULT 1,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(group_id,kind), UNIQUE(group_id,owner_id), UNIQUE(group_id,public_key),
 FOREIGN KEY(tenant_id,owner_id) REFERENCES control.principals(tenant_id,id));
CREATE TRIGGER serving_source_guard BEFORE UPDATE OR DELETE ON control.serving_meter_sources
 FOR EACH ROW EXECUTE FUNCTION control.protect_recovery_issuer();

CREATE TABLE control.serving_usage_reports(
 group_id uuid NOT NULL REFERENCES control.serving_groups(id), sequence bigint NOT NULL CHECK(sequence BETWEEN 1 AND 10000),
 source_id uuid NOT NULL REFERENCES control.serving_meter_sources(id),
 body jsonb NOT NULL CHECK(jsonb_typeof(body)='object'),
 body_hash text NOT NULL CHECK(body_hash ~ '^[a-f0-9]{64}$'),
 signature text NOT NULL CHECK(signature ~ '^[a-f0-9]{128}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(group_id,sequence),UNIQUE(group_id,body_hash));
CREATE TRIGGER serving_usage_report_immutable BEFORE UPDATE OR DELETE ON control.serving_usage_reports
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();

CREATE TABLE control.serving_settlements(
 id uuid PRIMARY KEY, group_id uuid NOT NULL REFERENCES control.serving_groups(id),
 tenant_id uuid NOT NULL, requester_id uuid NOT NULL,
 usage_source_id uuid NOT NULL REFERENCES control.serving_meter_sources(id),
 release_source_id uuid NOT NULL REFERENCES control.serving_meter_sources(id),
 body jsonb NOT NULL, body_hash text NOT NULL UNIQUE, source_hash text NOT NULL,
 reason text NOT NULL, created_at timestamptz NOT NULL, expires_at timestamptz NOT NULL,
 CHECK(expires_at>created_at AND expires_at<=created_at+interval '10 minutes'),
 FOREIGN KEY(tenant_id,requester_id) REFERENCES control.principals(tenant_id,id));
CREATE INDEX serving_settlement_page ON control.serving_settlements(group_id,id);
CREATE TABLE control.serving_release_evidence(
 id uuid PRIMARY KEY REFERENCES control.serving_settlements(id),
 body jsonb NOT NULL, body_hash text NOT NULL,
 signature text NOT NULL CHECK(signature ~ '^[a-f0-9]{128}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp());
CREATE TABLE control.serving_settlement_decisions(
 id uuid PRIMARY KEY REFERENCES control.serving_settlements(id),
 tenant_id uuid NOT NULL, actor_id uuid NOT NULL,
 decision text NOT NULL CHECK(decision IN ('Approved','Rejected')), reason text NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 FOREIGN KEY(tenant_id,actor_id) REFERENCES control.principals(tenant_id,id));
CREATE TRIGGER serving_settlement_immutable BEFORE UPDATE OR DELETE ON control.serving_settlements
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE TRIGGER serving_release_immutable BEFORE UPDATE OR DELETE ON control.serving_release_evidence
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE TRIGGER serving_decision_immutable BEFORE UPDATE OR DELETE ON control.serving_settlement_decisions
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();

CREATE FUNCTION control.guard_serving_settlement_decision() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE r record; BEGIN
 SELECT s.tenant_id,s.requester_id,u.owner_id AS usage_owner,f.owner_id AS release_owner,w.submitter_id,g.state
 INTO r FROM control.serving_settlements s
 JOIN control.serving_meter_sources u ON u.id=s.usage_source_id
 JOIN control.serving_meter_sources f ON f.id=s.release_source_id
 JOIN control.serving_groups g ON g.id=s.group_id JOIN control.workloads w ON w.id=g.workload_id
 WHERE s.id=NEW.id;
 IF NOT FOUND OR r.tenant_id<>NEW.tenant_id OR NEW.actor_id IN
 (r.requester_id,r.usage_owner,r.release_owner,r.submitter_id)
 THEN RAISE EXCEPTION 'serving settlement requires independent approver'; END IF;
 IF NEW.decision='Approved' AND (r.state<>'ApiAbsent' OR NOT EXISTS
 (SELECT 1 FROM control.serving_release_evidence WHERE id=NEW.id))
 THEN RAISE EXCEPTION 'serving settlement requires release evidence and absent controller'; END IF;
 RETURN NEW; END $$;
CREATE TRIGGER serving_settlement_decision_guard BEFORE INSERT ON control.serving_settlement_decisions
 FOR EACH ROW EXECUTE FUNCTION control.guard_serving_settlement_decision();

ALTER TABLE control.serving_groups DROP CONSTRAINT serving_groups_state_check;
ALTER TABLE control.serving_groups ADD CONSTRAINT serving_groups_state_check CHECK
 (state IN ('Pending','CreateIssued','Submitted','Stopping','Unknown','ApiAbsent','Stopped','Settled'));
DROP INDEX control.serving_groups_pending_scan;
CREATE INDEX serving_groups_pending_scan ON control.serving_groups(created_at,id)
 WHERE state NOT IN ('Stopped','ApiAbsent','Settled');

CREATE FUNCTION control.guard_serving_settled() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
 IF OLD.state='Settled' AND NEW IS DISTINCT FROM OLD
 THEN RAISE EXCEPTION 'settled serving group immutable'; END IF;
 IF NEW.state='Settled' AND NOT EXISTS(SELECT 1 FROM control.serving_settlements s
 JOIN control.serving_settlement_decisions d ON d.id=s.id
 WHERE s.group_id=NEW.id AND d.decision='Approved')
 THEN RAISE EXCEPTION 'verified serving settlement required'; END IF;
 RETURN NEW; END $$;
CREATE TRIGGER serving_settled_guard BEFORE UPDATE ON control.serving_groups
 FOR EACH ROW EXECUTE FUNCTION control.guard_serving_settled();

CREATE OR REPLACE FUNCTION control.guard_serving_draft() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF (to_jsonb(NEW)-ARRAY['state','revision','stopped_at']) IS DISTINCT FROM
    (to_jsonb(OLD)-ARRAY['state','revision','stopped_at']) OR NEW.revision<>OLD.revision+1 OR NOT
    ((OLD.state='Draft' AND NEW.state IN ('Reserved','Stopped')) OR
     (OLD.state='Reserved' AND NEW.state IN ('Stopped','ReservationUnknown','ExecutionPending')) OR
     (OLD.state='ExecutionPending' AND NEW.state IN ('Submitted','Stopping','Stopped','ExecutionUnknown')) OR
     (OLD.state='Submitted' AND NEW.state IN ('Stopping','ExecutionUnknown')) OR
     (OLD.state='Stopping' AND NEW.state='ExecutionUnknown') OR
     (OLD.state='ExecutionUnknown' AND NEW.state='Stopping') OR
     (OLD.state='ExecutionUnknown' AND NEW.state='Stopped' AND EXISTS
       (SELECT 1 FROM control.serving_groups g WHERE g.deployment_id=OLD.id AND g.state='Settled')))
 THEN RAISE EXCEPTION 'invalid serving transition'; END IF;
 RETURN NEW;
END $$;
