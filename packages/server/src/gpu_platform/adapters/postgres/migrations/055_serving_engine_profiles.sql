-- Reusable append-only user-serving engine approvals. Private CA paths stay local.
CREATE TABLE control.user_serving_engine_profiles (
 id uuid PRIMARY KEY,
 profile_id uuid NOT NULL,
 tenant_id uuid NOT NULL,
 project_id uuid NOT NULL,
 generation bigint NOT NULL CHECK(generation>0),
 state text NOT NULL CHECK(state IN ('Approved','Revoked')),
 profile jsonb NOT NULL CHECK(jsonb_typeof(profile)='object'),
 profile_sha256 text NOT NULL CHECK(profile_sha256 ~ '^[a-f0-9]{64}$'),
 catalog_sha256 text NOT NULL CHECK(catalog_sha256 ~ '^[a-f0-9]{64}$'),
 approved_by uuid NOT NULL REFERENCES control.principals(id),
 approver_revision bigint NOT NULL,
 reason text NOT NULL CHECK(length(reason) BETWEEN 1 AND 500),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(profile_id,generation),
 FOREIGN KEY(tenant_id,project_id) REFERENCES control.projects(tenant_id,id)
);
CREATE INDEX user_serving_engine_profile_scope
 ON control.user_serving_engine_profiles(tenant_id,project_id,profile_id,generation DESC);

CREATE FUNCTION control.guard_user_serving_engine_profile() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE prev control.user_serving_engine_profiles;
BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('serving-engine-profile:'||NEW.profile_id::text,0));
 SELECT * INTO prev FROM control.user_serving_engine_profiles
  WHERE profile_id=NEW.profile_id ORDER BY generation DESC LIMIT 1;
 IF NEW.generation<>coalesce(prev.generation,0)+1 OR
   (prev.id IS NOT NULL AND (NEW.tenant_id,NEW.project_id)
    IS DISTINCT FROM (prev.tenant_id,prev.project_id)) OR
   NOT EXISTS(SELECT 1 FROM control.principals p WHERE p.id=NEW.approved_by
    AND p.tenant_id=NEW.tenant_id AND p.policy_admin AND NOT p.disabled
    AND p.revision=NEW.approver_revision)
 THEN RAISE EXCEPTION 'invalid engine profile generation/approver'; END IF;
 IF NEW.state='Revoked' THEN
  IF prev.id IS NULL OR prev.state<>'Approved' OR
    (NEW.profile,NEW.profile_sha256,NEW.catalog_sha256) IS DISTINCT FROM
    (prev.profile,prev.profile_sha256,prev.catalog_sha256)
  THEN RAISE EXCEPTION 'invalid engine profile revocation'; END IF;
 ELSE
  IF NEW.profile->>'contract'<>'user-serving-engine-profile-v1' OR
    NEW.profile->>'profile_id'<>NEW.profile_id::text OR
    NEW.profile->>'tenant_id'<>NEW.tenant_id::text OR
    NEW.profile->>'project_id'<>NEW.project_id::text OR
    NEW.profile->>'protocol'<>'user-serving-json-v1' OR
    (NEW.profile->>'issued_at')::timestamptz>clock_timestamp() OR
    (NEW.profile->>'expires_at')::timestamptz<=clock_timestamp()
  THEN RAISE EXCEPTION 'invalid engine profile scope/lease'; END IF;
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER user_serving_engine_profile_guard
 BEFORE INSERT ON control.user_serving_engine_profiles
 FOR EACH ROW EXECUTE FUNCTION control.guard_user_serving_engine_profile();
CREATE TRIGGER user_serving_engine_profile_immutable
 BEFORE UPDATE OR DELETE ON control.user_serving_engine_profiles
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
