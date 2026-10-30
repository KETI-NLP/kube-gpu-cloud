-- Add distinct operational ownership-return intake to the existing immutable
-- signed release history. This does not change any settlement/physical policy,
-- release reservations, rewrite facts, or create a parallel accounting path.
ALTER TABLE control.release_authority_sources
 DROP CONSTRAINT release_authority_sources_capability_check,
 ADD CONSTRAINT release_authority_sources_capability_check CHECK(capability IN
  ('launch_fence','independent_deadline','physical_release','operational_release'));
ALTER TABLE control.release_authority_registrations
 DROP CONSTRAINT release_authority_registrations_capability_check,
 ADD CONSTRAINT release_authority_registrations_capability_check CHECK(capability IN
  ('launch_fence','independent_deadline','physical_release','operational_release'));
ALTER TABLE control.release_authority_facts
 DROP CONSTRAINT release_authority_facts_capability_check,
 ADD CONSTRAINT release_authority_facts_capability_check CHECK(capability IN
  ('launch_fence','independent_deadline','physical_release','operational_release'));
