-- Internal allocation authority intake. These rows are not release or accounting grants.
CREATE TABLE control.allocation_authority_sources (
 id uuid PRIMARY KEY,
 epoch uuid NOT NULL,
 revision bigint NOT NULL CHECK(revision>0),
 token_hash text NOT NULL UNIQUE CHECK(token_hash ~ '^[a-f0-9]{64}$'),
 revoked boolean NOT NULL DEFAULT false,
 body jsonb NOT NULL CHECK(jsonb_typeof(body)='object'),
 retained_bytes bigint NOT NULL DEFAULT 0 CHECK(retained_bytes BETWEEN 0 AND 67108864)
);
CREATE TABLE control.allocation_authority_registrations (
 source_id uuid NOT NULL REFERENCES control.allocation_authority_sources(id),
 epoch uuid NOT NULL,
 revision bigint NOT NULL CHECK(revision>0),
 body jsonb NOT NULL CHECK(jsonb_typeof(body)='object'),
 registered_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(source_id,epoch), UNIQUE(source_id,revision)
);
CREATE TABLE control.allocation_authority_sessions (
 id uuid PRIMARY KEY,
 source_id uuid NOT NULL,
 epoch uuid NOT NULL,
 head_sequence bigint NOT NULL DEFAULT 0 CHECK(head_sequence BETWEEN 0 AND 10000),
 head_hash text NOT NULL DEFAULT repeat('0',64) CHECK(head_hash ~ '^[a-f0-9]{64}$'),
 maximum_sequence bigint NOT NULL DEFAULT 0 CHECK(maximum_sequence BETWEEN 0 AND 10000),
 conflict boolean NOT NULL DEFAULT false,
 received_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 FOREIGN KEY(source_id,epoch)
  REFERENCES control.allocation_authority_registrations(source_id,epoch)
);
CREATE TABLE control.allocation_authority_snapshots (
 session_id uuid NOT NULL REFERENCES control.allocation_authority_sessions(id),
 sequence bigint NOT NULL CHECK(sequence BETWEEN 1 AND 10000),
 group_id uuid NOT NULL REFERENCES control.serving_groups(id),
 attempt_id uuid NOT NULL,
 rank integer NOT NULL CHECK(rank BETWEEN 0 AND 1),
 snapshot_hash text NOT NULL CHECK(snapshot_hash ~ '^[a-f0-9]{64}$'),
 raw bytea NOT NULL CHECK(octet_length(raw) BETWEEN 1 AND 32768),
 envelope bytea NOT NULL CHECK(octet_length(envelope) BETWEEN 1 AND 32768),
 receipt jsonb NOT NULL CHECK(jsonb_typeof(receipt)='object'),
 PRIMARY KEY(session_id,sequence)
);
CREATE INDEX allocation_authority_snapshot_group
 ON control.allocation_authority_snapshots(group_id,attempt_id,rank);
CREATE TABLE control.allocation_authority_conflicts (
 session_id uuid NOT NULL,
 sequence bigint NOT NULL,
 envelope_hash text NOT NULL CHECK(envelope_hash ~ '^[a-f0-9]{64}$'),
 envelope bytea NOT NULL CHECK(octet_length(envelope) BETWEEN 1 AND 32768),
 receipt jsonb NOT NULL CHECK(jsonb_typeof(receipt)='object'),
 PRIMARY KEY(session_id,sequence,envelope_hash),
 FOREIGN KEY(session_id,sequence)
  REFERENCES control.allocation_authority_snapshots(session_id,sequence)
);

CREATE FUNCTION control.allocation_authority_immutable() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN RAISE EXCEPTION 'allocation authority evidence is immutable'; END $$;
CREATE TRIGGER allocation_authority_registration_immutable
 BEFORE UPDATE OR DELETE ON control.allocation_authority_registrations
 FOR EACH ROW EXECUTE FUNCTION control.allocation_authority_immutable();
CREATE TRIGGER allocation_authority_snapshot_immutable
 BEFORE UPDATE OR DELETE ON control.allocation_authority_snapshots
 FOR EACH ROW EXECUTE FUNCTION control.allocation_authority_immutable();
CREATE TRIGGER allocation_authority_conflict_immutable
 BEFORE UPDATE OR DELETE ON control.allocation_authority_conflicts
 FOR EACH ROW EXECUTE FUNCTION control.allocation_authority_immutable();
