ALTER TABLE control.agents ADD COLUMN report_profile text CHECK(report_profile='pod-log-v1');
ALTER TABLE control.agents ADD CHECK(report_profile IS NULL OR runtime='kubernetes-ddp-experimental');
CREATE TABLE control.report_revocations(
 producer_id uuid PRIMARY KEY REFERENCES control.report_producers(id),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp());
CREATE TRIGGER report_revocations_immutable BEFORE UPDATE OR DELETE ON control.report_revocations
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
ALTER TABLE control.report_producers ADD COLUMN source text NOT NULL DEFAULT 'local-spool'
 CHECK(source IN ('local-spool','kubernetes-pod-log-v1'));
ALTER TABLE control.report_producers ADD COLUMN not_before timestamptz;
CREATE TABLE control.report_collection_status(
 producer_id uuid PRIMARY KEY REFERENCES control.report_producers(id), seq bigint NOT NULL CHECK(seq>0),
 body jsonb NOT NULL, received_at timestamptz NOT NULL DEFAULT clock_timestamp());
