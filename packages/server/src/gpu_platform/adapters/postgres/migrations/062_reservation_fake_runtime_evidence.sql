-- Runtime roles must not receive direct fake_runtime schema access.  Reservation
-- release still needs a fail-closed existence check so a synthetic execution can
-- never be mistaken for an unissued hold.  The database owner exposes only that
-- boolean predicate through the already-granted control function boundary.
CREATE FUNCTION control.reservation_has_fake_execution(target_attempt uuid)
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = pg_catalog
AS $$
 SELECT EXISTS(
  SELECT 1 FROM fake_runtime.executions e WHERE e.attempt_id=target_attempt
 )
$$;
REVOKE ALL ON FUNCTION control.reservation_has_fake_execution(uuid) FROM PUBLIC;

