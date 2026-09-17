ALTER TABLE control.agents ADD COLUMN rendezvous_profile text CHECK(rendezvous_profile='cluster-ip-v1');
ALTER TABLE control.agents ADD CHECK(rendezvous_profile IS NULL OR runtime='kubernetes-ddp-experimental');
