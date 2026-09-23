-- Immutable P1-O3 usage-candidate provenance. It never grants release authority.
-- Legacy observation registrations have no timestamp row and cannot be promoted retroactively.
CREATE TABLE control.observation_source_registration_times (
 source_id uuid NOT NULL,
 epoch uuid NOT NULL,
 registered_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(source_id,epoch),
 FOREIGN KEY(source_id,epoch) REFERENCES control.observation_registrations(source_id,epoch)
);
CREATE TRIGGER observation_source_registration_time_immutable
 BEFORE UPDATE OR DELETE ON control.observation_source_registration_times
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();

CREATE TABLE control.serving_usage_candidate_provenance (
 group_id uuid NOT NULL REFERENCES control.serving_groups(id),
 sequence bigint NOT NULL CHECK(sequence BETWEEN 1 AND 10000),
 source_id uuid NOT NULL REFERENCES control.serving_meter_sources(id),
 source_revision bigint NOT NULL CHECK(source_revision>0),
 body_hash text NOT NULL CHECK(body_hash ~ '^[a-f0-9]{64}$'),
 provenance_digest text NOT NULL CHECK(provenance_digest ~ '^[a-f0-9]{64}$'),
 previous_candidate_digest text NOT NULL CHECK(previous_candidate_digest ~ '^[a-f0-9]{64}$'),
 candidate_digest text NOT NULL UNIQUE CHECK(candidate_digest ~ '^[a-f0-9]{64}$'),
 snapshot jsonb NOT NULL CHECK(jsonb_typeof(snapshot)='object'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(group_id,sequence)
);

CREATE FUNCTION control.guard_serving_usage_candidate_provenance() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE src control.serving_meter_sources%ROWTYPE; prev record; report record;
BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('serving-usage-candidate:'||NEW.group_id::text,0));
 SELECT * INTO src FROM control.serving_meter_sources
  WHERE id=NEW.source_id AND group_id=NEW.group_id FOR SHARE;
 IF NOT FOUND OR src.disabled OR src.kind<>'usage' OR src.revision<>NEW.source_revision OR
    NOT EXISTS(SELECT 1 FROM control.principals p
      WHERE p.id=src.owner_id AND p.tenant_id=src.tenant_id AND NOT p.disabled) OR
    NEW.snapshot->>'contract' IS DISTINCT FROM 'user-serving-observation-bridge-v2' OR
    NEW.snapshot->>'state' IS DISTINCT FROM 'EligibleForMeteringValidation' OR
    NEW.snapshot->>'group_id' IS DISTINCT FROM NEW.group_id::text OR
    NEW.snapshot->>'accounting_eligible' IS DISTINCT FROM 'false' OR
    NEW.snapshot->>'release_verified' IS DISTINCT FROM 'false' OR
    NEW.snapshot#>>'{usage_projection,body_hash}' IS DISTINCT FROM NEW.body_hash OR
    NEW.snapshot#>>'{usage_projection,provenance_digest}' IS DISTINCT FROM NEW.provenance_digest OR
    NEW.snapshot#>>'{usage_projection,body,source_id}' IS DISTINCT FROM NEW.source_id::text OR
    (NEW.snapshot#>>'{usage_projection,body,source_revision}')::bigint
      IS DISTINCT FROM NEW.source_revision OR
    (NEW.snapshot#>>'{usage_projection,body,sequence}')::bigint IS DISTINCT FROM NEW.sequence
 THEN RAISE EXCEPTION 'invalid serving usage candidate provenance'; END IF;

 SELECT sequence,candidate_digest INTO prev
  FROM control.serving_usage_candidate_provenance
  WHERE group_id=NEW.group_id ORDER BY sequence DESC LIMIT 1;
 IF (prev.sequence IS NULL AND
      (NEW.sequence<>1 OR NEW.previous_candidate_digest<>repeat('0',64))) OR
    (prev.sequence IS NOT NULL AND
      (NEW.sequence<>prev.sequence+1 OR NEW.previous_candidate_digest<>prev.candidate_digest))
 THEN RAISE EXCEPTION 'serving usage candidate CAS changed'; END IF;

 SELECT body_hash INTO report FROM control.serving_usage_reports
  WHERE group_id=NEW.group_id AND sequence=NEW.sequence;
 IF report.body_hash IS NOT NULL AND report.body_hash<>NEW.body_hash
 THEN RAISE EXCEPTION 'serving usage candidate report conflict'; END IF;
 RETURN NEW;
END $$;

CREATE TRIGGER serving_usage_candidate_provenance_guard
 BEFORE INSERT ON control.serving_usage_candidate_provenance
 FOR EACH ROW EXECUTE FUNCTION control.guard_serving_usage_candidate_provenance();
CREATE TRIGGER serving_usage_candidate_provenance_immutable
 BEFORE UPDATE OR DELETE ON control.serving_usage_candidate_provenance
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
