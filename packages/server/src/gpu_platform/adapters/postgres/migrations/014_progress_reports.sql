CREATE TABLE control.report_producers(
 id uuid PRIMARY KEY, attempt_id uuid NOT NULL REFERENCES control.attempts(id),
 agent_id uuid NOT NULL REFERENCES control.agents(id), epoch bigint NOT NULL,
 rank integer NOT NULL CHECK(rank BETWEEN 0 AND 1), pod_uid uuid NOT NULL,
 boot_id uuid NOT NULL, token_hash text NOT NULL CHECK(token_hash ~ '^[a-f0-9]{64}$'),
 expires_at timestamptz NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(attempt_id,rank), UNIQUE(attempt_id,boot_id));
CREATE TABLE control.progress_reports(
 producer_id uuid NOT NULL REFERENCES control.report_producers(id), seq bigint NOT NULL CHECK(seq>0),
 body jsonb NOT NULL, body_hash text NOT NULL, received_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(producer_id,seq));
CREATE TRIGGER progress_report_immutable BEFORE UPDATE OR DELETE ON control.progress_reports
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE TRIGGER report_producer_immutable BEFORE UPDATE OR DELETE ON control.report_producers
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
