-- Non-charge disposition in the EXISTING Credit journal. Zero is a marker,
-- never a measured usage value or a quantified/capped operator loss.
CREATE UNIQUE INDEX serving_incident_one_resolution ON control.serving_group_events(group_id)
 WHERE kind='LostEvidenceIncidentResolved';
ALTER TABLE control.credit_postings ADD COLUMN incident_position bigint UNIQUE
 REFERENCES control.serving_group_events(position);
ALTER TABLE control.credit_postings DROP CONSTRAINT credit_posting_source;
ALTER TABLE control.credit_postings ADD CONSTRAINT credit_posting_source CHECK(
 (incident_position IS NULL AND (
  (kind='Charge' AND group_id IS NOT NULL AND priced_usage_id IS NOT NULL AND grant_id IS NULL AND correction_id IS NULL)
  OR (kind='Grant' AND group_id IS NULL AND priced_usage_id IS NULL AND grant_id IS NOT NULL AND correction_id IS NULL AND amount_microcredits>0)
  OR (kind IN ('DebitAdjustment','CreditAdjustment') AND group_id IS NOT NULL AND priced_usage_id IS NULL AND grant_id IS NULL AND correction_id IS NOT NULL AND amount_microcredits>0)))
 OR (kind='IncidentDisposition' AND incident_position IS NOT NULL AND group_id IS NULL
  AND priced_usage_id IS NULL AND grant_id IS NULL AND correction_id IS NULL AND amount_microcredits=0));

CREATE FUNCTION control.guard_incident_disposition_posting() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.incident_position IS NOT NULL AND NOT EXISTS(
  SELECT 1 FROM control.serving_group_events e JOIN control.serving_groups g ON g.id=e.group_id
  WHERE e.position=NEW.incident_position AND e.kind='LostEvidenceIncidentResolved'
   AND g.tenant_id=NEW.tenant_id AND g.project_id=NEW.project_id
   AND e.body->>'credit_posting_id'=NEW.id::text
   AND e.body->>'policy'='operator-borne-unmeasured-usage/v1')
 THEN RAISE EXCEPTION 'incident posting must reference its original resolution'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER incident_posting_guard BEFORE INSERT ON control.credit_postings
 FOR EACH ROW EXECUTE FUNCTION control.guard_incident_disposition_posting();

-- A journal marker alone must not lift quarantine. All changes commit together.
CREATE FUNCTION control.check_incident_disposition() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE g control.serving_groups%ROWTYPE; p control.principals%ROWTYPE;
BEGIN
 IF NEW.kind<>'LostEvidenceIncidentResolved' THEN RETURN NEW; END IF;
 SELECT * INTO STRICT g FROM control.serving_groups WHERE id=NEW.group_id;
 SELECT * INTO STRICT p FROM control.principals WHERE id=(NEW.body->>'reviewer_id')::uuid;
 IF p.disabled OR NOT p.policy_admin OR p.tenant_id<>g.tenant_id
  OR p.revision IS DISTINCT FROM (NEW.body->>'reviewer_revision')::bigint
  OR (NEW.body->>'profile') IS DISTINCT FROM 'incident-operator-disposition/v1'
  OR (NEW.body->>'policy') IS DISTINCT FROM 'operator-borne-unmeasured-usage/v1'
  OR (NEW.body->'target'->>'group_id') IS DISTINCT FROM g.id::text
  OR (NEW.body->'target'->>'attempt_id') IS DISTINCT FROM g.attempt_id::text
  OR (NEW.body->'target'->>'tenant_id') IS DISTINCT FROM g.tenant_id::text
  OR (NEW.body->'target'->>'project_id') IS DISTINCT FROM g.project_id::text
  OR (NEW.body->'historical_usage_verified') IS DISTINCT FROM 'false'::jsonb
  OR (NEW.body->'settlement_approved') IS DISTINCT FROM 'false'::jsonb
  OR (NEW.body->'operator_loss_microcredits') IS DISTINCT FROM 'null'::jsonb
  OR NOT EXISTS(SELECT 1 FROM control.serving_group_events e WHERE e.group_id=g.id
   AND e.kind='LostEvidenceIncidentRequested' AND e.body->>'id'=NEW.body->>'incident_id'
   AND e.body->>'requester_id'<>p.id::text)
  OR NOT EXISTS(SELECT 1 FROM control.credit_postings c WHERE c.incident_position=NEW.position
   AND c.kind='IncidentDisposition' AND c.id::text=NEW.body->>'credit_posting_id')
  OR NOT EXISTS(SELECT 1 FROM control.credit_holds h WHERE h.attempt_id=g.attempt_id
   AND h.id::text=NEW.body->'target'->'credit_hold'->>'id' AND h.state='Released')
  OR NOT EXISTS(SELECT 1 FROM control.reservations r WHERE r.attempt_id=g.attempt_id
   AND r.id::text=NEW.body->'target'->'reservation'->>'id' AND r.state='Released')
  OR EXISTS(SELECT 1 FROM control.serving_invocation_slots s WHERE s.group_id=g.id)
  OR NOT EXISTS(SELECT 1 FROM control.audit a WHERE a.tenant_id=g.tenant_id
   AND a.project_id=g.project_id AND a.actor_id=p.id AND a.target_id=g.id
   AND a.action='user-serving.incident-resolve:'||(NEW.body->'target'->>'deployment_id')
   AND a.detail->>'resolution_id'=NEW.body->>'id')
 THEN RAISE EXCEPTION 'incomplete atomic incident disposition'; END IF;
 RETURN NEW;
END $$;
CREATE CONSTRAINT TRIGGER incident_disposition_complete AFTER INSERT ON control.serving_group_events
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION control.check_incident_disposition();

CREATE OR REPLACE FUNCTION control.guard_invocation_slot() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_OP='UPDATE' THEN RAISE EXCEPTION 'immutable invocation slot'; END IF;
 IF TG_OP='INSERT' THEN
  IF NOT EXISTS(SELECT 1 FROM control.serving_invocations i WHERE i.id=NEW.invocation_id
   AND i.group_id=NEW.group_id AND i.state<>'Succeeded') OR EXISTS(
   SELECT 1 FROM control.serving_invocation_terminations t WHERE t.invocation_id=NEW.invocation_id)
   OR EXISTS(SELECT 1 FROM control.serving_group_events e WHERE e.group_id=NEW.group_id
    AND e.kind='LostEvidenceIncidentResolved')
  THEN RAISE EXCEPTION 'invalid invocation slot'; END IF;
  RETURN NEW;
 END IF;
 IF NOT EXISTS(SELECT 1 FROM control.serving_invocations i WHERE i.id=OLD.invocation_id AND i.state='Succeeded')
  AND NOT EXISTS(SELECT 1 FROM control.serving_invocation_terminations t WHERE t.invocation_id=OLD.invocation_id)
  AND NOT EXISTS(SELECT 1 FROM control.serving_group_events e WHERE e.group_id=OLD.group_id
   AND e.kind='LostEvidenceIncidentResolved'
   AND e.body->'target'->'invocation_exposure'->'slot'->>'invocation_id'=OLD.invocation_id::text)
 THEN RAISE EXCEPTION 'unresolved invocation slot'; END IF;
 RETURN OLD;
END $$;
