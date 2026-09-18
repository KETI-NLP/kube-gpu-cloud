-- Only newly received execution evidence is indexed. Never infer historical ownership.
CREATE TABLE control.execution_objects(
 attempt_id uuid NOT NULL REFERENCES control.attempts(id),
 agent_id uuid NOT NULL REFERENCES control.agents(id),
 source_id uuid NOT NULL, cluster_uid text NOT NULL, namespace text NOT NULL,
 namespace_uid uuid NOT NULL, rank integer NOT NULL CHECK(rank BETWEEN 0 AND 1),
 resource text NOT NULL CHECK(resource IN ('jobs','pods')), object_uid uuid NOT NULL,
 job_uid uuid NOT NULL, observation_seq bigint NOT NULL,
 PRIMARY KEY(attempt_id,resource,object_uid),
 UNIQUE(cluster_uid,namespace_uid,object_uid),
 FOREIGN KEY(attempt_id,agent_id) REFERENCES control.attempts(id,agent_id),
 FOREIGN KEY(agent_id,observation_seq) REFERENCES control.agent_observations(agent_id,seq),
 CHECK(resource<>'jobs' OR object_uid=job_uid));
CREATE UNIQUE INDEX execution_object_rank_job ON control.execution_objects(attempt_id,rank)
 WHERE resource='jobs';
CREATE TRIGGER execution_object_immutable BEFORE UPDATE OR DELETE ON control.execution_objects
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
