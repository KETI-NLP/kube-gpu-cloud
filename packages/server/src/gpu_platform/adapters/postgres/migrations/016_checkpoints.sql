ALTER TABLE control.agents ADD COLUMN checkpoint_profile text CHECK(checkpoint_profile='rank-pvc-v1');
ALTER TABLE control.agents ADD CHECK(checkpoint_profile IS NULL OR runtime='kubernetes-ddp-experimental');
CREATE TABLE control.checkpoints(
 id uuid PRIMARY KEY REFERENCES control.attempts(id), workload_id uuid NOT NULL REFERENCES control.workloads(id),
 state text NOT NULL DEFAULT 'Requested' CHECK(state IN ('Requested','Complete')),
 body jsonb, body_hash text, created_at timestamptz NOT NULL DEFAULT clock_timestamp(), completed_at timestamptz,
 CHECK((state='Requested' AND body IS NULL AND completed_at IS NULL) OR (state='Complete' AND body IS NOT NULL AND body_hash IS NOT NULL AND completed_at IS NOT NULL)));
CREATE FUNCTION control.protect_checkpoint() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN IF TG_OP='DELETE' OR OLD.state='Complete' THEN RAISE EXCEPTION 'immutable checkpoint'; END IF; RETURN NEW; END $$;
CREATE TRIGGER checkpoint_immutable BEFORE UPDATE OR DELETE ON control.checkpoints FOR EACH ROW EXECUTE FUNCTION control.protect_checkpoint();
CREATE TABLE control.checkpoint_resumes(
 checkpoint_id uuid PRIMARY KEY REFERENCES control.checkpoints(id), workload_id uuid NOT NULL UNIQUE REFERENCES control.workloads(id),
 attempt_id uuid NOT NULL UNIQUE REFERENCES control.attempts(id), parent_workload_id uuid NOT NULL REFERENCES control.workloads(id),
 baseline_step integer NOT NULL CHECK(baseline_step=2), remaining_ms bigint NOT NULL CHECK(remaining_ms>0), created_at timestamptz NOT NULL DEFAULT clock_timestamp());
CREATE TRIGGER checkpoint_resume_immutable BEFORE UPDATE OR DELETE ON control.checkpoint_resumes FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
