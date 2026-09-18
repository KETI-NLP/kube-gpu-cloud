CREATE TABLE control.observation_archives (
 id uuid PRIMARY KEY, session_id uuid NOT NULL, sequence bigint NOT NULL,
 object_hash text NOT NULL CHECK(object_hash ~ '^[a-f0-9]{64}$'),
 object_bytes integer NOT NULL CHECK(object_bytes BETWEEN 1 AND 131072),
 hot_bytes integer NOT NULL CHECK(hot_bytes>0),
 store_id uuid NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(session_id,sequence),
 FOREIGN KEY(session_id,sequence) REFERENCES control.observation_batches(session_id,sequence)
);
CREATE TABLE control.observation_archive_verifications (
 archive_id uuid PRIMARY KEY REFERENCES control.observation_archives(id),
 verified_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE control.observation_archive_tombstones (
 archive_id uuid PRIMARY KEY REFERENCES control.observation_archive_verifications(archive_id),
 actor_id uuid NOT NULL REFERENCES control.principals(id),
 source_revision bigint NOT NULL, policy_revision bigint NOT NULL,
 purged_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TRIGGER observation_archive_immutable BEFORE UPDATE OR DELETE ON control.observation_archives FOR EACH ROW EXECUTE FUNCTION control.observation_immutable();
CREATE TRIGGER observation_archive_verification_immutable BEFORE UPDATE OR DELETE ON control.observation_archive_verifications FOR EACH ROW EXECUTE FUNCTION control.observation_immutable();
CREATE TRIGGER observation_archive_tombstone_immutable BEFORE UPDATE OR DELETE ON control.observation_archive_tombstones FOR EACH ROW EXECUTE FUNCTION control.observation_immutable();
ALTER TABLE control.observation_batches ALTER COLUMN raw DROP NOT NULL;
ALTER TABLE control.observation_batches ALTER COLUMN envelope DROP NOT NULL;
ALTER TABLE control.observation_batches ADD CONSTRAINT observation_raw_pair CHECK((raw IS NULL)=(envelope IS NULL));
-- Only byte removal with a matching immutable verification+tombstone is permitted.
-- Row identity, hashes and historical receipt can never change; DELETE is never allowed.
CREATE FUNCTION control.observation_purge_guard() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE src control.observation_sources%ROWTYPE; pol control.observation_policies%ROWTYPE; latest timestamptz;
BEGIN
 IF TG_OP<>'UPDATE' THEN RAISE EXCEPTION 'observation rows cannot be deleted'; END IF;
 IF OLD.raw IS NULL OR NEW.raw IS NOT NULL OR NEW.envelope IS NOT NULL OR
    ROW(NEW.session_id,NEW.sequence,NEW.batch_hash,NEW.receipt) IS DISTINCT FROM ROW(OLD.session_id,OLD.sequence,OLD.batch_hash,OLD.receipt)
 THEN RAISE EXCEPTION 'immutable observation metadata'; END IF;
 SELECT o.* INTO src FROM control.observation_sources o JOIN control.observation_sessions s ON s.source_id=o.id WHERE s.id=OLD.session_id FOR UPDATE OF o;
 SELECT * INTO pol FROM control.observation_policies WHERE source_id=src.id;
 IF NOT src.revoked OR coalesce(pol.hold,false) THEN RAISE EXCEPTION 'source or hold blocks purge'; END IF;
 IF EXISTS(SELECT 1 FROM control.observation_sessions WHERE source_id=src.id AND (phase<>'Closed' OR conflict OR maximum_sequence<>head_sequence)) THEN RAISE EXCEPTION 'unresolved observation'; END IF;
 SELECT max(ts) INTO latest FROM (
  SELECT received_at AS ts FROM control.observation_sessions WHERE source_id=src.id
  UNION ALL SELECT created_at FROM control.observation_retained WHERE source_id=src.id
 ) times;
 IF latest IS NULL OR latest+make_interval(days=>coalesce(pol.retention_days,30))>clock_timestamp() THEN RAISE EXCEPTION 'retention period'; END IF;
 IF NOT EXISTS(SELECT 1 FROM control.observation_archives a JOIN control.observation_archive_tombstones t ON t.archive_id=a.id
  WHERE a.session_id=OLD.session_id AND a.sequence=OLD.sequence AND a.hot_bytes=octet_length(OLD.raw)+octet_length(OLD.envelope)
  AND t.source_revision=src.revision AND t.policy_revision=coalesce(pol.revision,0))
 THEN RAISE EXCEPTION 'verified archive tombstone required'; END IF;
 RETURN NEW;
END $$;
DROP TRIGGER observation_batch_immutable ON control.observation_batches;
CREATE TRIGGER observation_batch_immutable BEFORE UPDATE OR DELETE ON control.observation_batches FOR EACH ROW EXECUTE FUNCTION control.observation_purge_guard();
