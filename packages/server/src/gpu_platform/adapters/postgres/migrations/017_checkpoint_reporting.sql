ALTER TABLE control.agents DROP CONSTRAINT agents_report_profile_check;
ALTER TABLE control.agents ADD CONSTRAINT agents_report_profile_check CHECK(report_profile IN ('pod-log-v1','pod-log-v2'));
ALTER TABLE control.report_producers DROP CONSTRAINT report_producers_source_check;
ALTER TABLE control.report_producers ADD CONSTRAINT report_producers_source_check CHECK(source IN ('local-spool','kubernetes-pod-log-v1','kubernetes-checkpoint-log-v1'));
ALTER TABLE control.report_producers ADD COLUMN progress_contract jsonb;
ALTER TABLE control.report_producers ADD CHECK ((source='kubernetes-checkpoint-log-v1') = (progress_contract IS NOT NULL));
CREATE INDEX checkpoint_workload_idx ON control.checkpoints(workload_id);
CREATE INDEX checkpoint_resume_parent_idx ON control.checkpoint_resumes(parent_workload_id);
