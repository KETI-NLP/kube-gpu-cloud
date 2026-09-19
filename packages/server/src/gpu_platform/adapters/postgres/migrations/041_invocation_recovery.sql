-- Preserve original intent/outcome. An independent terminal receipt releases only its request slot.
-- Hold writers until backfill, index replacement and tracking triggers commit together.
LOCK TABLE control.serving_invocations IN ACCESS EXCLUSIVE MODE;
CREATE TABLE control.serving_invocation_terminations (
 invocation_id uuid PRIMARY KEY REFERENCES control.serving_invocations(id),
 tenant_id uuid NOT NULL REFERENCES control.tenants(id),
 backend_id uuid NOT NULL REFERENCES control.serving_backends(id),
 source_id uuid NOT NULL,
 epoch uuid NOT NULL,
 sequence bigint NOT NULL CHECK(sequence>0),
 body_sha256 text NOT NULL CHECK(body_sha256 ~ '^[a-f0-9]{64}$'),
 envelope_sha256 text NOT NULL CHECK(envelope_sha256 ~ '^[a-f0-9]{64}$'),
 envelope jsonb NOT NULL,
 authority jsonb NOT NULL,
 accepted_by uuid NOT NULL REFERENCES control.principals(id),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(backend_id,source_id,epoch,sequence)
);
CREATE TABLE control.serving_invocation_slots (
 group_id uuid PRIMARY KEY REFERENCES control.serving_groups(id),
 invocation_id uuid NOT NULL UNIQUE REFERENCES control.serving_invocations(id)
);
CREATE UNIQUE INDEX invocation_termination_fence_once
 ON control.serving_invocation_terminations(backend_id,(envelope->'body'->>'fence_id'));
INSERT INTO control.serving_invocation_slots(group_id,invocation_id)
 SELECT group_id,id FROM control.serving_invocations WHERE state<>'Succeeded';
DROP INDEX control.serving_invocation_one_unresolved;

CREATE FUNCTION control.guard_invocation_slot() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_OP='UPDATE' THEN RAISE EXCEPTION 'immutable invocation slot'; END IF;
 IF TG_OP='INSERT' THEN
  IF NOT EXISTS(SELECT 1 FROM control.serving_invocations i WHERE i.id=NEW.invocation_id
   AND i.group_id=NEW.group_id AND i.state<>'Succeeded') OR EXISTS(
   SELECT 1 FROM control.serving_invocation_terminations t WHERE t.invocation_id=NEW.invocation_id)
  THEN RAISE EXCEPTION 'invalid invocation slot'; END IF;
  RETURN NEW;
 END IF;
 IF NOT EXISTS(SELECT 1 FROM control.serving_invocations i WHERE i.id=OLD.invocation_id AND i.state='Succeeded')
  AND NOT EXISTS(SELECT 1 FROM control.serving_invocation_terminations t WHERE t.invocation_id=OLD.invocation_id)
 THEN RAISE EXCEPTION 'unresolved invocation slot'; END IF;
 RETURN OLD;
END $$;
CREATE TRIGGER invocation_slot_guard BEFORE INSERT OR UPDATE OR DELETE ON control.serving_invocation_slots
 FOR EACH ROW EXECUTE FUNCTION control.guard_invocation_slot();

CREATE FUNCTION control.track_invocation_slot() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_OP='INSERT' THEN
  INSERT INTO control.serving_invocation_slots VALUES(NEW.group_id,NEW.id);
 ELSIF NEW.state='Succeeded' THEN
  DELETE FROM control.serving_invocation_slots WHERE invocation_id=NEW.id;
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER invocation_slot_tracking AFTER INSERT OR UPDATE ON control.serving_invocations
 FOR EACH ROW EXECUTE FUNCTION control.track_invocation_slot();

CREATE FUNCTION control.guard_invocation_termination() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE i control.serving_invocations%ROWTYPE; previous control.serving_invocation_terminations%ROWTYPE;
BEGIN
 SELECT * INTO STRICT i FROM control.serving_invocations WHERE id=NEW.invocation_id FOR UPDATE;
 PERFORM 1 FROM control.serving_backends WHERE id=NEW.backend_id FOR UPDATE;
 IF COALESCE(i.tenant_id<>NEW.tenant_id OR i.state NOT IN ('Unknown','Withheld')
  OR NOT EXISTS(SELECT 1 FROM control.serving_invocation_backend_bindings b
   WHERE b.invocation_id=i.id AND b.backend_id=NEW.backend_id)
  OR NOT EXISTS(SELECT 1 FROM control.principals p WHERE p.id=NEW.accepted_by
   AND p.tenant_id=NEW.tenant_id AND p.policy_admin AND NOT p.disabled)
  OR NOT EXISTS(SELECT 1 FROM control.serving_invocation_slots s WHERE s.invocation_id=i.id)
  OR (NEW.envelope->'body'->>'invocation_id') IS DISTINCT FROM i.id::text
  OR (NEW.envelope->'body'->>'group_id') IS DISTINCT FROM i.group_id::text
  OR (NEW.envelope->'body'->>'backend_id') IS DISTINCT FROM NEW.backend_id::text
  OR (NEW.envelope->'body'->>'source_id') IS DISTINCT FROM NEW.source_id::text
  OR (NEW.envelope->'body'->>'epoch') IS DISTINCT FROM NEW.epoch::text
  OR (NEW.envelope->'body'->>'sequence')::bigint IS DISTINCT FROM NEW.sequence
  OR (NEW.envelope->'body'->'future_execution_fenced') IS DISTINCT FROM 'true'::jsonb
  OR (NEW.envelope->'body'->'no_active_generation') IS DISTINCT FROM 'true'::jsonb
  OR (NEW.authority->>'capability') IS DISTINCT FROM 'durable-request-fence-v1'
  OR (NEW.authority->>'tenant_id') IS DISTINCT FROM NEW.tenant_id::text
  OR (NEW.authority->>'backend_id') IS DISTINCT FROM NEW.backend_id::text
  OR (NEW.authority->>'source_id') IS DISTINCT FROM NEW.source_id::text
  OR (NEW.authority->>'epoch') IS DISTINCT FROM NEW.epoch::text
  OR (NEW.authority->>'valid_until')::timestamptz <= clock_timestamp()
  OR (NEW.envelope->'body'->>'contract') IS DISTINCT FROM 'invocation-termination-v1'
  OR COALESCE(NEW.envelope->'body'->>'outcome','') NOT IN ('Completed','Cancelled','Rejected')
  OR (NEW.envelope->'body'->>'terminal_at')::timestamptz < i.created_at
  OR (NEW.envelope->'body'->>'terminal_at')::timestamptz > (NEW.envelope->'body'->>'observed_at')::timestamptz
  OR (NEW.envelope->'body'->>'observed_at')::timestamptz > clock_timestamp()
  OR (NEW.envelope->'body'->>'observed_at')::timestamptz < clock_timestamp()-interval '60 seconds',true)
 THEN RAISE EXCEPTION 'invalid invocation termination binding'; END IF;
 SELECT * INTO previous FROM control.serving_invocation_terminations
  WHERE backend_id=NEW.backend_id AND source_id=NEW.source_id AND epoch=NEW.epoch
  ORDER BY sequence DESC LIMIT 1;
 IF NEW.sequence<>COALESCE(previous.sequence,0)+1 OR
  (NEW.envelope->'body'->>'previous_sha256') IS DISTINCT FROM COALESCE(previous.body_sha256,repeat('0',64))
  OR (previous.invocation_id IS NOT NULL AND (NEW.authority IS DISTINCT FROM previous.authority
   OR (NEW.envelope->'body'->>'observed_at')::timestamptz < (previous.envelope->'body'->>'observed_at')::timestamptz))
 THEN RAISE EXCEPTION 'invocation termination sequence gap'; END IF;
 NEW.created_at:=clock_timestamp();
 RETURN NEW;
END $$;
CREATE FUNCTION control.apply_invocation_termination() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 DELETE FROM control.serving_invocation_slots WHERE invocation_id=NEW.invocation_id;
 RETURN NEW;
END $$;
CREATE TRIGGER invocation_termination_guard BEFORE INSERT ON control.serving_invocation_terminations
 FOR EACH ROW EXECUTE FUNCTION control.guard_invocation_termination();
CREATE TRIGGER invocation_termination_apply AFTER INSERT ON control.serving_invocation_terminations
 FOR EACH ROW EXECUTE FUNCTION control.apply_invocation_termination();
CREATE TRIGGER invocation_termination_immutable BEFORE UPDATE OR DELETE ON control.serving_invocation_terminations
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
