-- Explicit opt-in; preserve every old registration and immutable checkpoint/report row.
ALTER TABLE control.agents ADD COLUMN volcano_checkpoint_profile text
 CHECK(volcano_checkpoint_profile='rank-pvc-report-v1');
-- Old migrations used generated names. Locate only the three two-column runtime guards.
DO $$
DECLARE capability text; guard_name text;
BEGIN
 FOREACH capability IN ARRAY ARRAY['report_profile','checkpoint_profile','rendezvous_profile'] LOOP
  SELECT c.conname INTO STRICT guard_name FROM pg_constraint c
  WHERE c.conrelid='control.agents'::regclass AND c.contype='c'
    AND cardinality(c.conkey)=2
    AND c.conkey @> ARRAY[
      (SELECT attnum FROM pg_attribute WHERE attrelid=c.conrelid AND attname='runtime'),
      (SELECT attnum FROM pg_attribute WHERE attrelid=c.conrelid AND attname=capability)
    ]::smallint[];
  EXECUTE format('ALTER TABLE control.agents DROP CONSTRAINT %I',guard_name);
 END LOOP;
END $$;
ALTER TABLE control.agents ADD CONSTRAINT agents_report_runtime_check CHECK
 (report_profile IS NULL OR runtime='kubernetes-ddp-experimental' OR
 (runtime='kubernetes-ddp-volcano-experimental' AND volcano_checkpoint_profile IS NOT NULL AND report_profile='pod-log-v2'));
ALTER TABLE control.agents ADD CONSTRAINT agents_checkpoint_runtime_check CHECK
 (checkpoint_profile IS NULL OR runtime='kubernetes-ddp-experimental' OR
 (runtime='kubernetes-ddp-volcano-experimental' AND volcano_checkpoint_profile IS NOT NULL));
ALTER TABLE control.agents ADD CONSTRAINT agents_rendezvous_runtime_check CHECK
 (rendezvous_profile IS NULL OR runtime='kubernetes-ddp-experimental' OR
 (runtime='kubernetes-ddp-volcano-experimental' AND volcano_checkpoint_profile IS NOT NULL));
ALTER TABLE control.agents ADD CONSTRAINT agents_volcano_checkpoint_check CHECK
 (volcano_checkpoint_profile IS NULL OR
 (runtime='kubernetes-ddp-volcano-experimental' AND report_profile IS NOT NULL AND report_profile='pod-log-v2'
 AND checkpoint_profile IS NOT NULL AND checkpoint_profile='rank-pvc-v1'
 AND rendezvous_profile IS NOT NULL AND rendezvous_profile='cluster-ip-v1'));
