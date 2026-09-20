-- Preserve every previous producer/receipt; add a distinct bounded user source.
ALTER TABLE control.report_producers DROP CONSTRAINT report_producers_source_check;
ALTER TABLE control.report_producers ADD CONSTRAINT report_producers_source_check CHECK
 (source IN ('local-spool','kubernetes-pod-log-v1','kubernetes-checkpoint-log-v1','kubernetes-user-training-log-v1'));
ALTER TABLE control.report_producers DROP CONSTRAINT report_producers_check;
ALTER TABLE control.report_producers ADD CONSTRAINT report_producers_check CHECK
 ((source IN ('kubernetes-checkpoint-log-v1','kubernetes-user-training-log-v1')) = (progress_contract IS NOT NULL));
ALTER TABLE control.report_producers ADD CONSTRAINT user_report_profile CHECK
 (source <> 'kubernetes-user-training-log-v1' OR
  (progress_contract->>'profile' IS NOT DISTINCT FROM 'user-training-report-v1' AND
   progress_contract->>'max_reports' IS NOT DISTINCT FROM '64' AND
   progress_contract->>'max_log_bytes' IS NOT DISTINCT FROM '262144'));
