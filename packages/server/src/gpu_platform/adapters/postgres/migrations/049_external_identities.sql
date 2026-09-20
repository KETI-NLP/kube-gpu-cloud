-- External identities are explicit bindings; claims never grant tenant/admin roles.
CREATE TABLE control.external_identities (
    issuer text NOT NULL CHECK (length(issuer) BETWEEN 1 AND 2048),
    subject text NOT NULL CHECK (length(subject) BETWEEN 1 AND 512),
    tenant_id uuid NOT NULL,
    principal_id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (issuer,subject),
    FOREIGN KEY (tenant_id,principal_id) REFERENCES control.principals(tenant_id,id)
);
CREATE TRIGGER external_identity_append_only BEFORE UPDATE OR DELETE ON control.external_identities
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
