-- Immutable user-LWS scope pins for retained runtime observations.
-- These rows never authorize execution, usage publication, or resource release.
CREATE TABLE control.serving_observation_links (
 id uuid PRIMARY KEY,
 tenant_id uuid NOT NULL,
 project_id uuid NOT NULL,
 deployment_id uuid NOT NULL REFERENCES control.serving_deployments(id),
 group_id uuid NOT NULL REFERENCES control.serving_groups(id),
 attempt_id uuid NOT NULL REFERENCES control.attempts(id),
 rank smallint NOT NULL CHECK(rank IN (0,1)),
 source_id uuid NOT NULL REFERENCES control.observation_sources(id),
 source_epoch uuid NOT NULL,
 source_revision bigint NOT NULL CHECK(source_revision>0),
 session_id uuid NOT NULL,
 sequence bigint NOT NULL CHECK(sequence BETWEEN 1 AND 10000),
 pod_uid uuid NOT NULL,
 container_id text NOT NULL CHECK(container_id ~ '^[a-f0-9]{64}$'),
 actor_id uuid NOT NULL REFERENCES control.principals(id),
 body jsonb NOT NULL CHECK(jsonb_typeof(body)='object'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 FOREIGN KEY(tenant_id,project_id) REFERENCES control.projects(tenant_id,id),
 FOREIGN KEY(source_id,source_epoch)
  REFERENCES control.observation_registrations(source_id,epoch),
 FOREIGN KEY(session_id,sequence)
  REFERENCES control.observation_batches(session_id,sequence),
 UNIQUE(group_id,rank,source_id,source_epoch,session_id,container_id)
);

CREATE TABLE control.serving_observation_link_revocations (
 link_id uuid PRIMARY KEY REFERENCES control.serving_observation_links(id),
 actor_id uuid NOT NULL REFERENCES control.principals(id),
 reason text NOT NULL CHECK(length(reason) BETWEEN 1 AND 500),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);

CREATE INDEX serving_observation_links_group
 ON control.serving_observation_links(group_id,created_at,id);

CREATE FUNCTION control.guard_serving_observation_link() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 PERFORM 1 FROM control.serving_groups WHERE id=NEW.group_id FOR UPDATE;
 IF NOT EXISTS (
  SELECT 1
  FROM control.serving_groups g
  JOIN control.serving_deployments d ON d.id=g.deployment_id
  JOIN control.observation_sources s ON s.id=NEW.source_id
  JOIN control.observation_sessions os ON os.id=NEW.session_id
  WHERE g.id=NEW.group_id AND g.deployment_id=NEW.deployment_id
   AND g.attempt_id=NEW.attempt_id AND g.tenant_id=NEW.tenant_id
   AND g.project_id=NEW.project_id AND g.state='Submitted' AND g.lws_uid IS NOT NULL
   AND d.profile='user-lws-v1'
   AND s.tenant_id=NEW.tenant_id AND s.project_id=NEW.project_id
   AND s.epoch=NEW.source_epoch AND s.revision=NEW.source_revision AND NOT s.revoked
   AND os.source_id=NEW.source_id AND os.epoch=NEW.source_epoch
 ) THEN RAISE EXCEPTION 'invalid serving observation link scope'; END IF;
 IF EXISTS (
  SELECT 1
  FROM control.serving_observation_links l
  LEFT JOIN control.serving_observation_link_revocations r ON r.link_id=l.id
  WHERE l.group_id=NEW.group_id AND r.link_id IS NULL
   AND (l.rank=NEW.rank OR l.pod_uid=NEW.pod_uid OR l.container_id=NEW.container_id)
 ) THEN RAISE EXCEPTION 'active serving observation link already exists'; END IF;
 RETURN NEW;
END $$;

CREATE TRIGGER serving_observation_link_guard
 BEFORE INSERT ON control.serving_observation_links
 FOR EACH ROW EXECUTE FUNCTION control.guard_serving_observation_link();
CREATE TRIGGER serving_observation_link_immutable
 BEFORE UPDATE OR DELETE ON control.serving_observation_links
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE TRIGGER serving_observation_link_revocation_immutable
 BEFORE UPDATE OR DELETE ON control.serving_observation_link_revocations
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
