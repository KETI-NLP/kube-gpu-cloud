-- Reuse provider verification/epoch/history/session, without an invented agent.
ALTER TABLE control.reader_providers ALTER COLUMN agent_id DROP NOT NULL;
ALTER TABLE control.reader_providers ADD COLUMN serving_group_id uuid
 REFERENCES control.serving_groups(id);
ALTER TABLE control.reader_providers ADD CONSTRAINT reader_target_kind CHECK (
 (agent_id IS NOT NULL AND serving_group_id IS NULL) OR
 (agent_id IS NULL AND serving_group_id IS NOT NULL AND
  (binding->>'contract'='restricted-serving-reader-v1' AND
   binding->>'serving_group_id'=serving_group_id::text) IS TRUE));
