-- Separate immutable user artifact/lineage history. Prior checkpoint profiles stay intact.
CREATE TABLE control.user_checkpoint_ranks(
 attempt_id uuid NOT NULL REFERENCES control.attempts(id), rank integer NOT NULL CHECK(rank IN (0,1)),
 body jsonb NOT NULL, body_hash text NOT NULL CHECK(body_hash ~ '^[a-f0-9]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(), PRIMARY KEY(attempt_id,rank));
CREATE TABLE control.user_checkpoint_groups(
 attempt_id uuid PRIMARY KEY REFERENCES control.attempts(id), body jsonb NOT NULL,
 body_hash text NOT NULL CHECK(body_hash ~ '^[a-f0-9]{64}$'), created_at timestamptz NOT NULL DEFAULT clock_timestamp());
CREATE TABLE control.user_checkpoint_restores(
 submission_id uuid PRIMARY KEY REFERENCES control.user_workload_submissions(id),
 source_attempt_id uuid NOT NULL UNIQUE REFERENCES control.user_checkpoint_groups(attempt_id),
 parent_submission_id uuid NOT NULL REFERENCES control.user_workload_submissions(id),
 agent_id uuid NOT NULL REFERENCES control.agents(id), context jsonb NOT NULL,
 remaining_ms bigint NOT NULL CHECK(remaining_ms>=1000 AND remaining_ms<=60000),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp());
CREATE TRIGGER user_checkpoint_rank_history BEFORE UPDATE OR DELETE ON control.user_checkpoint_ranks
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE TRIGGER user_checkpoint_group_history BEFORE UPDATE OR DELETE ON control.user_checkpoint_groups
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE TRIGGER user_checkpoint_restore_history BEFORE UPDATE OR DELETE ON control.user_checkpoint_restores
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE FUNCTION control.guard_user_checkpoint_storage() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.body->'checkpoint_storage' IS DISTINCT FROM OLD.body->'checkpoint_storage'
 THEN RAISE EXCEPTION 'checkpoint storage pins are immutable'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER user_checkpoint_storage_history BEFORE UPDATE ON control.user_training_pins
 FOR EACH ROW EXECUTE FUNCTION control.guard_user_checkpoint_storage();
CREATE FUNCTION control.guard_user_restore_link() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NOT EXISTS (SELECT 1 FROM control.user_workload_revisions child
  JOIN control.user_workload_revisions parent ON child.owner_id=parent.owner_id AND child.project_id=parent.project_id AND child.tenant_id=parent.tenant_id
  JOIN control.user_workload_executions e ON e.submission_id=parent.id
  JOIN control.user_checkpoint_groups g ON g.attempt_id=e.attempt_id
  WHERE child.id=NEW.submission_id AND parent.id=NEW.parent_submission_id AND e.attempt_id=NEW.source_attempt_id
  AND e.agent_id=NEW.agent_id AND child.spec-'max_allocated_seconds'=parent.spec-'max_allocated_seconds'
  AND (child.spec->>'max_allocated_seconds')::bigint*1000=NEW.remaining_ms
  AND NEW.context=g.body)
 THEN RAISE EXCEPTION 'invalid user checkpoint restore link'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER user_checkpoint_restore_link BEFORE INSERT ON control.user_checkpoint_restores
 FOR EACH ROW EXECUTE FUNCTION control.guard_user_restore_link();
