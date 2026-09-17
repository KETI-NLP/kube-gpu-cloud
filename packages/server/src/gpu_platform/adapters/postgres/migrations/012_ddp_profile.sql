-- Fixed two-rank CUDA DDP development profile; no historical resource or ledger rewrite.
ALTER TABLE control.agents DROP CONSTRAINT agents_runtime_check;
ALTER TABLE control.agents ADD CHECK(runtime IN ('local-simulated','kubernetes-cpu-experimental','kubernetes-gpu-experimental','kubernetes-ddp-experimental'));
ALTER TABLE control.workloads DROP CONSTRAINT workloads_execution_mode_check;
ALTER TABLE control.workloads ADD CHECK(execution_mode IN ('fake','kubernetes-cpu-experimental','kubernetes-gpu-experimental','kubernetes-ddp-experimental'));
ALTER TABLE control.credit_rate_bindings DROP CONSTRAINT credit_rate_bindings_kind_check;
ALTER TABLE control.credit_rate_bindings ADD CHECK(kind IN ('training','cpu-smoke','gpu-smoke','ddp-smoke'));
