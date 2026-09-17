ALTER TABLE control.recovery_issuers ADD COLUMN group_scope jsonb;
ALTER TABLE control.recovery_issuers DROP CONSTRAINT recovery_issuers_backend_check;
ALTER TABLE control.recovery_issuers ADD CHECK(backend IN ('fixture-v1','kubernetes-job-v1','kubernetes-ddp-v1'));
ALTER TABLE control.recovery_issuers ADD CHECK ((backend='kubernetes-ddp-v1') = (group_scope IS NOT NULL));
CREATE TABLE control.attempt_group_pins(
 attempt_id uuid PRIMARY KEY REFERENCES control.attempts(id), body jsonb NOT NULL);
