-- Tenant/project custody for the private allocation and release authority transports.
-- Existing schema059/060 rows are intentionally left unscoped and cannot be adopted by
-- the management API; fresh pilot registrations always provide both columns.
ALTER TABLE control.allocation_authority_sources
 ADD COLUMN tenant_id uuid,
 ADD COLUMN project_id uuid,
 ADD CONSTRAINT allocation_authority_source_scope_pair
  CHECK ((tenant_id IS NULL) = (project_id IS NULL)),
 ADD CONSTRAINT allocation_authority_source_project
  FOREIGN KEY(tenant_id,project_id) REFERENCES control.projects(tenant_id,id);

ALTER TABLE control.release_authority_sources
 ADD COLUMN tenant_id uuid,
 ADD COLUMN project_id uuid,
 ADD CONSTRAINT release_authority_source_scope_pair
  CHECK ((tenant_id IS NULL) = (project_id IS NULL)),
 ADD CONSTRAINT release_authority_source_project
  FOREIGN KEY(tenant_id,project_id) REFERENCES control.projects(tenant_id,id);

CREATE INDEX allocation_authority_source_custody
 ON control.allocation_authority_sources(tenant_id,project_id,id)
 WHERE tenant_id IS NOT NULL;
CREATE INDEX release_authority_source_custody
 ON control.release_authority_sources(tenant_id,project_id,id)
 WHERE tenant_id IS NOT NULL;
