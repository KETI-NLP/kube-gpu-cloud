CREATE TABLE control.observation_policies (
 source_id uuid PRIMARY KEY REFERENCES control.observation_sources(id),
 revision bigint NOT NULL CHECK(revision>0), freshness_seconds integer NOT NULL CHECK(freshness_seconds BETWEEN 1 AND 3600),
 retention_days integer NOT NULL CHECK(retention_days BETWEEN 1 AND 365), hold boolean NOT NULL,
 updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE control.observation_bindings (
 id uuid PRIMARY KEY, source_id uuid NOT NULL REFERENCES control.observation_sources(id),
 session_id uuid NOT NULL, sequence bigint NOT NULL, attempt_id uuid NOT NULL REFERENCES control.attempts(id),
 actor_id uuid NOT NULL REFERENCES control.principals(id), body jsonb NOT NULL,
 FOREIGN KEY(session_id,sequence) REFERENCES control.observation_batches(session_id,sequence)
);
CREATE TABLE control.observation_binding_revocations (
 binding_id uuid PRIMARY KEY REFERENCES control.observation_bindings(id), actor_id uuid NOT NULL REFERENCES control.principals(id),
 reason text NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE control.observation_retained (
 id uuid PRIMARY KEY, source_id uuid NOT NULL, epoch uuid NOT NULL,
 envelope_hash text NOT NULL, envelope bytea NOT NULL CHECK(octet_length(envelope) BETWEEN 1 AND 32768),
 actor_id uuid NOT NULL REFERENCES control.principals(id), reason text NOT NULL,
 receipt jsonb NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(source_id,epoch,envelope_hash),
 FOREIGN KEY(source_id,epoch) REFERENCES control.observation_registrations(source_id,epoch)
);
CREATE TRIGGER observation_binding_immutable BEFORE UPDATE OR DELETE ON control.observation_bindings FOR EACH ROW EXECUTE FUNCTION control.observation_immutable();
CREATE TRIGGER observation_binding_revocation_immutable BEFORE UPDATE OR DELETE ON control.observation_binding_revocations FOR EACH ROW EXECUTE FUNCTION control.observation_immutable();
CREATE TRIGGER observation_retained_immutable BEFORE UPDATE OR DELETE ON control.observation_retained FOR EACH ROW EXECUTE FUNCTION control.observation_immutable();
CREATE INDEX observation_source_sessions ON control.observation_sessions(source_id,epoch);
CREATE INDEX observation_session_bindings ON control.observation_bindings(session_id,id);
CREATE UNIQUE INDEX observation_binding_identity ON control.observation_bindings(session_id,attempt_id,(body->>'container_id'));
