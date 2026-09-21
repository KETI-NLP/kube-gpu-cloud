-- A single immutable drain per group; deployment state remains Submitted while waiting.
CREATE TABLE control.user_serving_drains (
 group_id uuid PRIMARY KEY REFERENCES control.serving_groups(id),
 requested_by uuid NOT NULL REFERENCES control.principals(id),
 requested_at timestamptz NOT NULL,
 deadline timestamptz NOT NULL,
 grace_seconds integer NOT NULL CHECK(grace_seconds BETWEEN 0 AND 30),
 deployment_revision bigint NOT NULL CHECK(deployment_revision>0),
 reason text NOT NULL CHECK(length(reason) BETWEEN 1 AND 500),
 CHECK(deadline>=requested_at AND deadline<=requested_at+interval '30 seconds')
);
CREATE FUNCTION control.guard_user_serving_drain() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NOT EXISTS(SELECT 1 FROM control.serving_groups g
  JOIN control.serving_deployments d ON d.id=g.deployment_id
  JOIN control.principals p ON p.id=NEW.requested_by AND p.tenant_id=g.tenant_id
  WHERE g.id=NEW.group_id AND d.profile='user-lws-v1' AND g.state='Submitted'
   AND d.state='Submitted' AND d.revision=NEW.deployment_revision AND NOT p.disabled
   AND NEW.deadline=least(g.deadline,NEW.requested_at+NEW.grace_seconds*interval '1 second'))
 THEN RAISE EXCEPTION 'invalid drain scope/state/deadline'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER user_serving_drain_guard BEFORE INSERT ON control.user_serving_drains
 FOR EACH ROW EXECUTE FUNCTION control.guard_user_serving_drain();
CREATE TRIGGER user_serving_drain_immutable BEFORE UPDATE OR DELETE ON control.user_serving_drains
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE INDEX serving_health_events ON control.serving_group_events(group_id,position DESC)
 WHERE kind='UserHealthObserved';
