-- Independent signed release facts and immutable settlement-candidate provenance.
-- Neither table grants physical release, accounting, or settlement by itself.
CREATE TABLE control.release_authority_sources (
 id uuid PRIMARY KEY,
 epoch uuid NOT NULL,
 revision bigint NOT NULL CHECK(revision>0),
 capability text NOT NULL CHECK(capability IN
  ('launch_fence','independent_deadline','physical_release')),
 token_hash text NOT NULL UNIQUE CHECK(token_hash ~ '^[a-f0-9]{64}$'),
 revoked boolean NOT NULL DEFAULT false,
 body jsonb NOT NULL CHECK(jsonb_typeof(body)='object'),
 retained_bytes bigint NOT NULL DEFAULT 0 CHECK(retained_bytes BETWEEN 0 AND 67108864)
);
CREATE TABLE control.release_authority_registrations (
 source_id uuid NOT NULL REFERENCES control.release_authority_sources(id),
 epoch uuid NOT NULL,
 revision bigint NOT NULL CHECK(revision>0),
 capability text NOT NULL CHECK(capability IN
  ('launch_fence','independent_deadline','physical_release')),
 body jsonb NOT NULL CHECK(jsonb_typeof(body)='object'),
 registered_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(source_id,epoch), UNIQUE(source_id,revision)
);
CREATE TABLE control.release_authority_sessions (
 id uuid PRIMARY KEY,
 source_id uuid NOT NULL,
 epoch uuid NOT NULL,
 head_sequence bigint NOT NULL DEFAULT 0 CHECK(head_sequence BETWEEN 0 AND 10000),
 head_hash text NOT NULL DEFAULT repeat('0',64) CHECK(head_hash ~ '^[a-f0-9]{64}$'),
 maximum_sequence bigint NOT NULL DEFAULT 0 CHECK(maximum_sequence BETWEEN 0 AND 10000),
 conflict boolean NOT NULL DEFAULT false,
 received_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 FOREIGN KEY(source_id,epoch)
  REFERENCES control.release_authority_registrations(source_id,epoch)
);
CREATE TABLE control.release_authority_facts (
 session_id uuid NOT NULL REFERENCES control.release_authority_sessions(id),
 sequence bigint NOT NULL CHECK(sequence BETWEEN 1 AND 10000),
 group_id uuid NOT NULL REFERENCES control.serving_groups(id),
 attempt_id uuid NOT NULL,
 rank integer NOT NULL CHECK(rank BETWEEN 0 AND 1),
 capability text NOT NULL CHECK(capability IN
  ('launch_fence','independent_deadline','physical_release')),
 fact_hash text NOT NULL CHECK(fact_hash ~ '^[a-f0-9]{64}$'),
 raw bytea NOT NULL CHECK(octet_length(raw) BETWEEN 1 AND 32768),
 envelope bytea NOT NULL CHECK(octet_length(envelope) BETWEEN 1 AND 32768),
 receipt jsonb NOT NULL CHECK(jsonb_typeof(receipt)='object'),
 PRIMARY KEY(session_id,sequence)
);
CREATE INDEX release_authority_fact_group
 ON control.release_authority_facts(group_id,attempt_id,rank,capability);
CREATE TABLE control.release_authority_conflicts (
 session_id uuid NOT NULL,
 sequence bigint NOT NULL,
 envelope_hash text NOT NULL CHECK(envelope_hash ~ '^[a-f0-9]{64}$'),
 envelope bytea NOT NULL CHECK(octet_length(envelope) BETWEEN 1 AND 32768),
 receipt jsonb NOT NULL CHECK(jsonb_typeof(receipt)='object'),
 PRIMARY KEY(session_id,sequence,envelope_hash),
 FOREIGN KEY(session_id,sequence)
  REFERENCES control.release_authority_facts(session_id,sequence)
);

CREATE FUNCTION control.release_authority_immutable() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN RAISE EXCEPTION 'release authority evidence is immutable'; END $$;
CREATE TRIGGER release_authority_registration_immutable
 BEFORE UPDATE OR DELETE ON control.release_authority_registrations
 FOR EACH ROW EXECUTE FUNCTION control.release_authority_immutable();
CREATE TRIGGER release_authority_fact_immutable
 BEFORE UPDATE OR DELETE ON control.release_authority_facts
 FOR EACH ROW EXECUTE FUNCTION control.release_authority_immutable();
CREATE TRIGGER release_authority_conflict_immutable
 BEFORE UPDATE OR DELETE ON control.release_authority_conflicts
 FOR EACH ROW EXECUTE FUNCTION control.release_authority_immutable();

CREATE TABLE control.serving_release_candidate_provenance (
 settlement_id uuid PRIMARY KEY REFERENCES control.serving_settlements(id),
 group_id uuid NOT NULL REFERENCES control.serving_groups(id),
 source_id uuid NOT NULL REFERENCES control.serving_meter_sources(id),
 source_revision bigint NOT NULL CHECK(source_revision>0),
 body_hash text NOT NULL CHECK(body_hash ~ '^[a-f0-9]{64}$'),
 provenance_digest text NOT NULL CHECK(provenance_digest ~ '^[a-f0-9]{64}$'),
 candidate_digest text NOT NULL UNIQUE CHECK(candidate_digest ~ '^[a-f0-9]{64}$'),
 snapshot jsonb NOT NULL CHECK(jsonb_typeof(snapshot)='object'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE FUNCTION control.guard_serving_release_candidate_provenance() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE src control.serving_meter_sources%ROWTYPE; settlement record;
BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('serving-release-candidate:'||NEW.settlement_id::text,0));
 SELECT * INTO src FROM control.serving_meter_sources
  WHERE id=NEW.source_id AND group_id=NEW.group_id FOR SHARE;
 SELECT s.body_hash challenge_hash,s.release_source_id INTO settlement
  FROM control.serving_settlements s
  WHERE s.id=NEW.settlement_id AND s.group_id=NEW.group_id FOR SHARE;
 IF NOT FOUND OR src.id IS NULL OR src.disabled OR src.kind<>'release' OR
    src.revision<>NEW.source_revision OR settlement.release_source_id<>NEW.source_id OR
    NOT EXISTS(SELECT 1 FROM control.principals p
      WHERE p.id=src.owner_id AND p.tenant_id=src.tenant_id AND NOT p.disabled) OR
    NEW.snapshot->>'contract' IS DISTINCT FROM 'user-serving-release-bridge-v1' OR
    NEW.snapshot->>'state' IS DISTINCT FROM 'EligibleForSettlementReview' OR
    NEW.snapshot->>'group_id' IS DISTINCT FROM NEW.group_id::text OR
    NEW.snapshot->>'settlement_id' IS DISTINCT FROM NEW.settlement_id::text OR
    NEW.snapshot->>'accounting_eligible' IS DISTINCT FROM 'false' OR
    NEW.snapshot->>'release_verified' IS DISTINCT FROM 'false' OR
    NEW.snapshot->>'settlement_authorized' IS DISTINCT FROM 'false' OR
    NEW.snapshot#>>'{release_projection,body_hash}' IS DISTINCT FROM NEW.body_hash OR
    NEW.snapshot#>>'{release_projection,body,source_id}' IS DISTINCT FROM NEW.source_id::text OR
    (NEW.snapshot#>>'{release_projection,body,source_revision}')::bigint
      IS DISTINCT FROM NEW.source_revision OR
    NEW.snapshot#>>'{release_projection,body,challenge_hash}'
      IS DISTINCT FROM settlement.challenge_hash
 THEN RAISE EXCEPTION 'invalid serving release candidate provenance'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER serving_release_candidate_provenance_guard
 BEFORE INSERT ON control.serving_release_candidate_provenance
 FOR EACH ROW EXECUTE FUNCTION control.guard_serving_release_candidate_provenance();
CREATE TRIGGER serving_release_candidate_provenance_immutable
 BEFORE UPDATE OR DELETE ON control.serving_release_candidate_provenance
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
