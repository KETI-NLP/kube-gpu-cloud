CREATE TABLE control.observation_sources (
 id uuid PRIMARY KEY, tenant_id uuid NOT NULL, project_id uuid NOT NULL,
 epoch uuid NOT NULL, revision bigint NOT NULL CHECK(revision>0),
 token_hash text NOT NULL UNIQUE CHECK(length(token_hash)=64), revoked boolean NOT NULL DEFAULT false,
 body jsonb NOT NULL, retained_bytes bigint NOT NULL DEFAULT 0 CHECK(retained_bytes BETWEEN 0 AND 67108864), UNIQUE(tenant_id,id),
 FOREIGN KEY(tenant_id,project_id) REFERENCES control.projects(tenant_id,id)
);
CREATE TABLE control.observation_registrations (
 source_id uuid NOT NULL REFERENCES control.observation_sources(id), epoch uuid NOT NULL,
 revision bigint NOT NULL, body jsonb NOT NULL, PRIMARY KEY(source_id,epoch), UNIQUE(source_id,revision)
);
CREATE TABLE control.observation_sessions (
 id uuid PRIMARY KEY, source_id uuid NOT NULL, epoch uuid NOT NULL,
 head_sequence bigint NOT NULL DEFAULT 0 CHECK(head_sequence BETWEEN 0 AND 10000),
 head_hash text NOT NULL DEFAULT repeat('0',64), maximum_sequence bigint NOT NULL DEFAULT 0,
 phase text NOT NULL DEFAULT 'New', conflict boolean NOT NULL DEFAULT false,
 received_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 FOREIGN KEY(source_id,epoch) REFERENCES control.observation_registrations(source_id,epoch)
);
CREATE TABLE control.observation_batches (
 session_id uuid NOT NULL REFERENCES control.observation_sessions(id), sequence bigint NOT NULL CHECK(sequence BETWEEN 1 AND 10000),
 batch_hash text NOT NULL, raw bytea NOT NULL CHECK(octet_length(raw) BETWEEN 1 AND 32768),
 envelope bytea NOT NULL CHECK(octet_length(envelope) BETWEEN 1 AND 32768),
 receipt jsonb NOT NULL, PRIMARY KEY(session_id,sequence)
);
CREATE TABLE control.observation_conflicts (
 session_id uuid NOT NULL, sequence bigint NOT NULL, envelope_hash text NOT NULL,
 envelope bytea NOT NULL CHECK(octet_length(envelope) BETWEEN 1 AND 32768), receipt jsonb NOT NULL,
 PRIMARY KEY(session_id,sequence,envelope_hash),
 FOREIGN KEY(session_id,sequence) REFERENCES control.observation_batches(session_id,sequence)
);
CREATE FUNCTION control.observation_immutable() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN RAISE EXCEPTION 'observation evidence is immutable'; END $$;
CREATE TRIGGER observation_registration_immutable BEFORE UPDATE OR DELETE ON control.observation_registrations FOR EACH ROW EXECUTE FUNCTION control.observation_immutable();
CREATE TRIGGER observation_batch_immutable BEFORE UPDATE OR DELETE ON control.observation_batches FOR EACH ROW EXECUTE FUNCTION control.observation_immutable();
CREATE TRIGGER observation_conflict_immutable BEFORE UPDATE OR DELETE ON control.observation_conflicts FOR EACH ROW EXECUTE FUNCTION control.observation_immutable();
