ALTER TABLE control.attempts ADD UNIQUE(tenant_id,project_id,workload_id,id);
CREATE TABLE control.investigations(
 id uuid PRIMARY KEY,tenant_id uuid NOT NULL,project_id uuid NOT NULL,
 workload_id uuid NOT NULL,attempt_id uuid NOT NULL UNIQUE,
 state text NOT NULL CHECK(state IN ('Open','Recovered')),
 error_code text NOT NULL CHECK(length(error_code) BETWEEN 1 AND 100),
 revision bigint NOT NULL DEFAULT 1 CHECK(revision>0),
 opened_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(tenant_id,id),
 FOREIGN KEY(tenant_id,project_id,workload_id,attempt_id)
 REFERENCES control.attempts(tenant_id,project_id,workload_id,id));
CREATE INDEX investigation_project ON control.investigations(tenant_id,project_id,id);
CREATE TABLE control.investigation_events(
 case_id uuid NOT NULL,tenant_id uuid NOT NULL,revision bigint NOT NULL CHECK(revision>0),
 actor_id uuid NOT NULL,kind text NOT NULL CHECK(kind IN ('Opened','Reopened','ErrorChanged','Recovered','RecordEvidence','EvidenceUnavailable')),
 error_code text NOT NULL,reason text CHECK(length(reason) BETWEEN 1 AND 500),
 evidence_ref text CHECK(length(evidence_ref) BETWEEN 1 AND 200),
 evidence_sha256 text CHECK(evidence_sha256 ~ '^[a-f0-9]{64}$'),
 result_digest text CHECK(result_digest ~ '^[a-f0-9]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),PRIMARY KEY(case_id,revision),
 FOREIGN KEY(tenant_id,case_id) REFERENCES control.investigations(tenant_id,id),
 FOREIGN KEY(tenant_id,actor_id) REFERENCES control.principals(tenant_id,id),
 CHECK((evidence_ref IS NULL)=(evidence_sha256 IS NULL)),
 CHECK(kind<>'RecordEvidence' OR evidence_ref IS NOT NULL));
CREATE TRIGGER investigation_event_append_only BEFORE UPDATE OR DELETE ON control.investigation_events
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
-- Preserve unresolved historical cases without inventing a release or an interval end.
INSERT INTO control.investigations(id,tenant_id,project_id,workload_id,attempt_id,state,error_code)
 SELECT gen_random_uuid(),a.tenant_id,a.project_id,a.workload_id,a.id,'Open','LegacyReleaseUnknown'
 FROM control.attempts a WHERE a.release_state='ReleaseUnknown'
 AND NOT EXISTS(SELECT 1 FROM control.reservations r WHERE r.attempt_id=a.id AND r.state='Released');
INSERT INTO control.investigation_events(case_id,tenant_id,revision,actor_id,kind,error_code,reason)
 SELECT i.id,i.tenant_id,1,w.submitter_id,'Opened',i.error_code,'Migration retained unresolved evidence; no release or settlement.'
 FROM control.investigations i JOIN control.workloads w ON w.id=i.workload_id;
