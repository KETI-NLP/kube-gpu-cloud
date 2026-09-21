-- Append-only placement approval/revocation generations and atomic group provenance.
CREATE TABLE control.user_serving_placements (
 id uuid PRIMARY KEY,
 profile_id uuid NOT NULL,
 tenant_id uuid NOT NULL,
 project_id uuid NOT NULL,
 deployment_id uuid NOT NULL,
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
 FOREIGN KEY(tenant_id,project_id,deployment_id)
  REFERENCES control.serving_deployments(tenant_id,project_id,id)
);
CREATE INDEX user_serving_placement_scope
 ON control.user_serving_placements(tenant_id,deployment_id,profile_id,generation DESC);
CREATE FUNCTION control.guard_user_serving_placement() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE prev control.user_serving_placements;
BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('serving-placement:'||NEW.profile_id::text,0));
 SELECT * INTO prev FROM control.user_serving_placements WHERE profile_id=NEW.profile_id ORDER BY generation DESC LIMIT 1;
 IF NEW.generation<>coalesce(prev.generation,0)+1 OR
   (prev.id IS NOT NULL AND (NEW.tenant_id,NEW.project_id,NEW.deployment_id)
    IS DISTINCT FROM (prev.tenant_id,prev.project_id,prev.deployment_id)) OR
   NOT EXISTS(SELECT 1 FROM control.principals p WHERE p.id=NEW.approved_by
    AND p.tenant_id=NEW.tenant_id AND p.policy_admin AND NOT p.disabled AND p.revision=NEW.approver_revision)
 THEN RAISE EXCEPTION 'invalid placement generation/approver'; END IF;
 IF NEW.state='Revoked' THEN
  IF prev.id IS NULL OR prev.state<>'Approved' OR
    (NEW.profile,NEW.profile_sha256,NEW.catalog_sha256) IS DISTINCT FROM
    (prev.profile,prev.profile_sha256,prev.catalog_sha256)
  THEN RAISE EXCEPTION 'invalid placement revocation'; END IF;
 ELSE
  IF NOT EXISTS(SELECT 1 FROM control.serving_deployments d WHERE d.id=NEW.deployment_id
    AND d.profile='user-lws-v1' AND d.state IN ('Draft','Reserved')
    AND NEW.profile->>'contract'='user-serving-placement-v1'
    AND NEW.profile->>'profile_id'=NEW.profile_id::text
    AND NEW.profile->>'tenant_id'=d.tenant_id::text
    AND NEW.profile->>'project_id'=d.project_id::text
    AND NEW.profile->>'pool_id'=d.pool_id::text
    AND NEW.profile->>'deployment_id'=d.id::text
    AND (NEW.profile->>'revision')::bigint=d.revision+CASE WHEN d.state='Draft' THEN 1 ELSE 0 END
    AND (NEW.profile->'runtime'->>'issued_at')::timestamptz<=clock_timestamp()
    AND (NEW.profile->'runtime'->>'expires_at')::timestamptz>clock_timestamp())
  THEN RAISE EXCEPTION 'invalid placement scope/lease'; END IF;
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER user_serving_placement_guard BEFORE INSERT ON control.user_serving_placements
 FOR EACH ROW EXECUTE FUNCTION control.guard_user_serving_placement();
CREATE TRIGGER user_serving_placement_immutable BEFORE UPDATE OR DELETE ON control.user_serving_placements
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();

CREATE TABLE control.user_serving_group_placements (
 group_id uuid PRIMARY KEY REFERENCES control.serving_groups(id),
 placement_id uuid NOT NULL REFERENCES control.user_serving_placements(id),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE FUNCTION control.guard_user_serving_group_placement() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NOT EXISTS(SELECT 1 FROM control.user_serving_placements p
  JOIN control.serving_groups g ON g.id=NEW.group_id AND g.tenant_id=p.tenant_id
    AND g.deployment_id=p.deployment_id AND g.project_id=p.project_id
  JOIN control.principals a ON a.id=p.approved_by AND a.tenant_id=p.tenant_id
  WHERE p.id=NEW.placement_id AND p.state='Approved' AND g.state='Pending'
   AND NOT a.disabled AND a.policy_admin AND a.revision=p.approver_revision
   AND (p.profile->'runtime'->>'expires_at')::timestamptz>clock_timestamp()
   AND NOT EXISTS(SELECT 1 FROM control.user_serving_placements n
     WHERE n.profile_id=p.profile_id AND n.generation>p.generation))
 THEN RAISE EXCEPTION 'invalid group placement approval'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER user_serving_group_placement_guard BEFORE INSERT ON control.user_serving_group_placements
 FOR EACH ROW EXECUTE FUNCTION control.guard_user_serving_group_placement();
CREATE TRIGGER user_serving_group_placement_immutable BEFORE UPDATE OR DELETE ON control.user_serving_group_placements
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
