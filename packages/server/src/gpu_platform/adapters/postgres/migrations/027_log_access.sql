-- New explicit content permissions; existing observer grants are never promoted.
ALTER TABLE control.access_leases DROP CONSTRAINT access_leases_profile_check;
ALTER TABLE control.access_leases ADD CONSTRAINT access_leases_profile_check
 CHECK(profile IN ('workload-observer','project-observer','workload-log-reader','project-log-reader'));
CREATE FUNCTION control.preserve_access_profile() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.profile IS DISTINCT FROM OLD.profile OR NEW.profile_version IS DISTINCT FROM OLD.profile_version THEN
  RAISE EXCEPTION 'access profile is immutable; request a new approval';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER access_profile_immutable BEFORE UPDATE ON control.access_leases
 FOR EACH ROW EXECUTE FUNCTION control.preserve_access_profile();
