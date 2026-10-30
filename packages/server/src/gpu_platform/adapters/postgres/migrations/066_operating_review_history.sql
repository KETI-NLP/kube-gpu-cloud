-- Prospective signer/policy prefix and original operating return transcript.
-- No new ledger, reservation or release authority. Never backfill old Unknown.
CREATE TABLE control.runtime_operating_pins (
 group_id uuid NOT NULL REFERENCES control.serving_groups(id),
 rank integer NOT NULL CHECK(rank IN (0,1)),
 target_sha256 text NOT NULL UNIQUE CHECK(target_sha256 ~ '^[a-f0-9]{64}$'),
 body_hash text NOT NULL CHECK(body_hash ~ '^[a-f0-9]{64}$'),
 body bytea NOT NULL CHECK(octet_length(body) BETWEEN 1 AND 67108864),
 actor_id uuid NOT NULL REFERENCES control.principals(id),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(group_id,rank)
);
CREATE TABLE control.runtime_operating_returns (
 group_id uuid NOT NULL,
 rank integer NOT NULL,
 journal_sha256 text NOT NULL CHECK(journal_sha256 ~ '^[a-f0-9]{64}$'),
 journal_sequence bigint NOT NULL CHECK(journal_sequence>0),
 fact_hash text NOT NULL CHECK(fact_hash ~ '^[a-f0-9]{64}$'),
 body bytea NOT NULL CHECK(octet_length(body) BETWEEN 1 AND 67108864),
 actor_id uuid NOT NULL REFERENCES control.principals(id),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(group_id,rank,journal_sha256),
 UNIQUE(group_id,rank,journal_sequence),
 UNIQUE(group_id,rank,fact_hash),
 FOREIGN KEY(group_id,rank) REFERENCES control.runtime_operating_pins(group_id,rank)
);
CREATE TRIGGER runtime_operating_pin_immutable BEFORE UPDATE OR DELETE
 ON control.runtime_operating_pins FOR EACH ROW
 EXECUTE FUNCTION control.release_authority_immutable();
CREATE TRIGGER runtime_operating_return_immutable BEFORE UPDATE OR DELETE
 ON control.runtime_operating_returns FOR EACH ROW
 EXECUTE FUNCTION control.release_authority_immutable();
