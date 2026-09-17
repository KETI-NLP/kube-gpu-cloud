-- Additive financial corrections; original usage, postings and hold evidence stay intact.
CREATE TABLE control.credit_corrections(
 id uuid PRIMARY KEY,tenant_id uuid NOT NULL,project_id uuid NOT NULL,group_id uuid NOT NULL,
 requester_id uuid NOT NULL,direction text NOT NULL CHECK(direction IN ('Debit','Credit')),
 amount_microcredits control.credit_integer NOT NULL CHECK(amount_microcredits BETWEEN 1 AND 99999999999999999999999999999999999999),
 source_charged control.credit_integer NOT NULL,source_net control.credit_integer NOT NULL,
 source_corrections bigint NOT NULL CHECK(source_corrections>=0),
 reason text NOT NULL CHECK(length(reason) BETWEEN 1 AND 500),
 evidence_ref text NOT NULL CHECK(length(evidence_ref) BETWEEN 1 AND 500),
 evidence_sha256 text NOT NULL CHECK(evidence_sha256 ~ '^[a-f0-9]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(tenant_id,project_id,id),UNIQUE(tenant_id,project_id,group_id,id),
 FOREIGN KEY(tenant_id,project_id,group_id) REFERENCES control.credit_rounding_groups(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,requester_id) REFERENCES control.principals(tenant_id,id));
CREATE TABLE control.credit_correction_decisions(
 id uuid PRIMARY KEY,tenant_id uuid NOT NULL,project_id uuid NOT NULL,group_id uuid NOT NULL,
 actor_id uuid NOT NULL,decision text NOT NULL CHECK(decision IN ('Approved','Rejected')),
 reason text NOT NULL CHECK(length(reason) BETWEEN 1 AND 500),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),UNIQUE(tenant_id,project_id,group_id,id),
 FOREIGN KEY(tenant_id,project_id,group_id,id) REFERENCES control.credit_corrections(tenant_id,project_id,group_id,id),
 FOREIGN KEY(tenant_id,actor_id) REFERENCES control.principals(tenant_id,id));
CREATE FUNCTION control.validate_credit_decision() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.actor_id=(SELECT requester_id FROM control.credit_corrections WHERE id=NEW.id)
 THEN RAISE EXCEPTION 'requester cannot decide their own correction'; END IF;
 RETURN NEW;
END; $$;
CREATE TRIGGER credit_decision_separation BEFORE INSERT ON control.credit_correction_decisions
 FOR EACH ROW EXECUTE FUNCTION control.validate_credit_decision();
CREATE TRIGGER credit_correction_append_only BEFORE UPDATE OR DELETE ON control.credit_corrections
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE TRIGGER credit_decision_append_only BEFORE UPDATE OR DELETE ON control.credit_correction_decisions
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE INDEX credit_corrections_page ON control.credit_corrections(tenant_id,project_id,created_at,id);
ALTER TABLE control.credit_postings ADD COLUMN correction_id uuid UNIQUE;
ALTER TABLE control.credit_postings ADD FOREIGN KEY(tenant_id,project_id,group_id,correction_id)
 REFERENCES control.credit_correction_decisions(tenant_id,project_id,group_id,id);
-- 008 used an automatically named kind check. Locate just that constraint.
DO $$ DECLARE r record; BEGIN
 FOR r IN SELECT conname FROM pg_constraint WHERE conrelid='control.credit_postings'::regclass
 AND contype='c' AND pg_get_constraintdef(oid) LIKE '%kind%'
 LOOP EXECUTE format('ALTER TABLE control.credit_postings DROP CONSTRAINT %I',r.conname); END LOOP;
END; $$;
ALTER TABLE control.credit_postings ADD CONSTRAINT credit_posting_source CHECK(
 (kind='Charge' AND group_id IS NOT NULL AND priced_usage_id IS NOT NULL AND grant_id IS NULL AND correction_id IS NULL)
 OR (kind='Grant' AND group_id IS NULL AND priced_usage_id IS NULL AND grant_id IS NOT NULL AND correction_id IS NULL AND amount_microcredits>0)
 OR (kind IN ('DebitAdjustment','CreditAdjustment') AND group_id IS NOT NULL AND priced_usage_id IS NULL AND grant_id IS NULL AND correction_id IS NOT NULL AND amount_microcredits>0));
CREATE FUNCTION control.validate_correction_posting() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE r control.credit_corrections%ROWTYPE; d text;
BEGIN
 IF NEW.correction_id IS NOT NULL THEN
 SELECT * INTO r FROM control.credit_corrections WHERE id=NEW.correction_id;
 SELECT decision INTO d FROM control.credit_correction_decisions WHERE id=NEW.correction_id;
 IF d IS DISTINCT FROM 'Approved' OR NEW.kind<>r.direction||'Adjustment' OR NEW.amount_microcredits<>r.amount_microcredits
 THEN RAISE EXCEPTION 'posting must match approved correction'; END IF;
 END IF;
 RETURN NEW;
END; $$;
CREATE TRIGGER correction_posting_valid BEFORE INSERT ON control.credit_postings
 FOR EACH ROW EXECUTE FUNCTION control.validate_correction_posting();
CREATE VIEW control.credit_costs AS
 SELECT p.*,CASE WHEN kind='CreditAdjustment' THEN -amount_microcredits ELSE amount_microcredits END AS cost_microcredits
 FROM control.credit_postings p WHERE group_id IS NOT NULL;
ALTER TABLE control.attempts ADD COLUMN credit_wait_detail jsonb;
