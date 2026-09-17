-- Additive history only. Existing producers, expiry, reports and collection status stay intact.
CREATE TABLE control.report_retirements(
 producer_id uuid PRIMARY KEY REFERENCES control.report_producers(id),
 state text NOT NULL CHECK(state IN ('Complete','Expired','Quarantined')),
 request jsonb NOT NULL, request_hash text NOT NULL CHECK(request_hash ~ '^[a-f0-9]{64}$'),
 receipt jsonb NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp());
CREATE TRIGGER report_retirement_immutable BEFORE UPDATE OR DELETE ON control.report_retirements
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
