ALTER TABLE control.agents ADD COLUMN runtime text NOT NULL DEFAULT 'local-simulated'
 CHECK(runtime IN ('local-simulated','kubernetes-cpu-experimental'));
ALTER TABLE control.workloads ADD COLUMN execution_mode text NOT NULL DEFAULT 'fake'
 CHECK(execution_mode IN ('fake','kubernetes-cpu-experimental'));
ALTER TABLE control.reservations DROP CONSTRAINT reservations_gpu_check;
ALTER TABLE control.reservations ADD CHECK(gpu>=0);
ALTER TABLE control.usage_intervals DROP CONSTRAINT usage_intervals_gpu_check;
ALTER TABLE control.usage_intervals ADD CHECK(gpu>=0);
ALTER TABLE control.attempts DROP CONSTRAINT attempts_outcome_check;
ALTER TABLE control.attempts ADD CHECK(outcome IN ('Cancelled','Failed','TimedOut','Succeeded'));
