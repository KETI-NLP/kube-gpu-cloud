-- Explicit agent opt-in; old registrations remain incapable of diagnostic execution.
ALTER TABLE control.agents ADD COLUMN fault_probe_profile text CHECK(fault_probe_profile='gpu-ready-delay-v1');
ALTER TABLE control.agents ADD CHECK(fault_probe_profile IS NULL OR runtime='kubernetes-ddp-volcano-experimental');
