-- Add an explicit fixed Volcano training runtime; existing profiles/history stay unchanged.
ALTER TABLE control.agents DROP CONSTRAINT agents_runtime_check;
ALTER TABLE control.agents ADD CONSTRAINT agents_runtime_check CHECK(runtime IN
 ('local-simulated','kubernetes-cpu-experimental','kubernetes-gpu-experimental','kubernetes-ddp-experimental','kubernetes-ddp-volcano-experimental'));
ALTER TABLE control.workloads DROP CONSTRAINT workloads_execution_mode_check;
ALTER TABLE control.workloads ADD CONSTRAINT workloads_execution_mode_check CHECK(execution_mode IN
 ('fake','kubernetes-cpu-experimental','kubernetes-gpu-experimental','kubernetes-ddp-experimental','kubernetes-ddp-volcano-experimental','serving-reservation-only','kubernetes-serving-experimental'));
ALTER TABLE control.credit_rate_bindings DROP CONSTRAINT credit_rate_bindings_kind_check;
ALTER TABLE control.credit_rate_bindings ADD CONSTRAINT credit_rate_bindings_kind_check CHECK(kind IN
 ('training','cpu-smoke','gpu-smoke','ddp-smoke','ddp-volcano-smoke','serving-lws'));
