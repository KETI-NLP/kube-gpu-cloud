-- Management APIs only; admission/holds remain disabled until CR-03.
CREATE TABLE control.credit_rate_bindings(
 tenant_id uuid NOT NULL,project_id uuid NOT NULL,kind text NOT NULL CHECK(kind IN ('training','cpu-smoke')),
 version_id uuid NOT NULL,tier text NOT NULL,classes jsonb NOT NULL,
 cleanup_margin_ms bigint NOT NULL CHECK(cleanup_margin_ms BETWEEN 0 AND 3600000),
 revision bigint NOT NULL CHECK(revision>0),PRIMARY KEY(project_id,kind),
 FOREIGN KEY(tenant_id,project_id) REFERENCES control.projects(tenant_id,id),
 FOREIGN KEY(tenant_id,version_id) REFERENCES control.rate_versions(tenant_id,id),
 CHECK(jsonb_typeof(classes)='object' AND classes ?& ARRAY['gpu','cpu','memory']
 AND classes-ARRAY['gpu','cpu','memory']='{}'::jsonb));
CREATE TABLE control.credit_account_controls(
 tenant_id uuid NOT NULL,account_id uuid PRIMARY KEY,revision bigint NOT NULL DEFAULT 0 CHECK(revision>=0),
 FOREIGN KEY(tenant_id,account_id) REFERENCES control.billing_accounts(tenant_id,id));
CREATE TABLE control.credit_grants(
 id uuid PRIMARY KEY,tenant_id uuid NOT NULL,project_id uuid NOT NULL,account_id uuid NOT NULL,period_id uuid NOT NULL,
 amount_microcredits control.credit_integer NOT NULL CHECK(amount_microcredits BETWEEN 1 AND 99999999999999999999999999999999999999),
 valid_from timestamptz NOT NULL,expires_at timestamptz NOT NULL CHECK(expires_at>valid_from),
 actor_id uuid NOT NULL,source text NOT NULL CHECK(length(source) BETWEEN 1 AND 100),
 reason text NOT NULL CHECK(length(reason) BETWEEN 1 AND 500),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),UNIQUE(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,project_id,account_id) REFERENCES control.billing_accounts(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,account_id,period_id) REFERENCES control.credit_periods(tenant_id,account_id,id),
 FOREIGN KEY(tenant_id,actor_id) REFERENCES control.principals(tenant_id,id));
CREATE TRIGGER credit_grants_append_only BEFORE UPDATE OR DELETE ON control.credit_grants
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
ALTER TABLE control.credit_postings ALTER COLUMN group_id DROP NOT NULL;
ALTER TABLE control.credit_postings ALTER COLUMN priced_usage_id DROP NOT NULL;
ALTER TABLE control.credit_postings DROP CONSTRAINT credit_postings_kind_check;
ALTER TABLE control.credit_postings ADD COLUMN grant_id uuid UNIQUE;
ALTER TABLE control.credit_postings ADD FOREIGN KEY(tenant_id,project_id,grant_id) REFERENCES control.credit_grants(tenant_id,project_id,id);
ALTER TABLE control.credit_postings ADD CHECK(
 (kind='Charge' AND group_id IS NOT NULL AND priced_usage_id IS NOT NULL AND grant_id IS NULL)
 OR (kind='Grant' AND group_id IS NULL AND priced_usage_id IS NULL AND grant_id IS NOT NULL AND amount_microcredits>0));
CREATE INDEX credit_postings_project_page ON control.credit_postings(tenant_id,project_id,created_at,id);
CREATE TABLE control.credit_budget_policies(
 id uuid PRIMARY KEY,tenant_id uuid NOT NULL REFERENCES control.tenants(id),
 scope_type text NOT NULL CHECK(scope_type IN ('tenant','principal','team','project')),
 principal_id uuid,team_id uuid,project_id uuid,
 scope_id uuid GENERATED ALWAYS AS(coalesce(principal_id,team_id,project_id,tenant_id)) STORED,
 limit_microcredits control.credit_integer NOT NULL CHECK(limit_microcredits<=99999999999999999999999999999999999999),
 revision bigint NOT NULL CHECK(revision>0),UNIQUE(tenant_id,id),UNIQUE(tenant_id,scope_type,scope_id),
 FOREIGN KEY(tenant_id,principal_id) REFERENCES control.principals(tenant_id,id),
 FOREIGN KEY(tenant_id,team_id) REFERENCES control.teams(tenant_id,id),
 FOREIGN KEY(tenant_id,project_id) REFERENCES control.projects(tenant_id,id),
 CHECK((scope_type='tenant' AND num_nonnulls(principal_id,team_id,project_id)=0)
 OR (scope_type='principal' AND principal_id IS NOT NULL AND num_nonnulls(principal_id,team_id,project_id)=1)
 OR (scope_type='team' AND team_id IS NOT NULL AND num_nonnulls(principal_id,team_id,project_id)=1)
 OR (scope_type='project' AND project_id IS NOT NULL AND num_nonnulls(principal_id,team_id,project_id)=1)));
CREATE TABLE control.credit_budget_periods(
 id uuid PRIMARY KEY,tenant_id uuid NOT NULL,policy_id uuid NOT NULL,
 starts_at timestamptz NOT NULL CHECK(isfinite(starts_at)),ends_at timestamptz NOT NULL CHECK(isfinite(ends_at)),
 limit_microcredits control.credit_integer NOT NULL CHECK(limit_microcredits<=99999999999999999999999999999999999999),
 policy_revision bigint NOT NULL CHECK(policy_revision>0),UNIQUE(policy_id,starts_at),
 FOREIGN KEY(tenant_id,policy_id) REFERENCES control.credit_budget_policies(tenant_id,id),
 CHECK(starts_at AT TIME ZONE 'UTC'=date_trunc('month',starts_at AT TIME ZONE 'UTC')),
 CHECK(ends_at AT TIME ZONE 'UTC'=(starts_at AT TIME ZONE 'UTC')+interval '1 month'));
CREATE FUNCTION control.validate_credit_grant_period() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE p control.credit_periods%ROWTYPE;
BEGIN
 SELECT * INTO p FROM control.credit_periods WHERE tenant_id=NEW.tenant_id AND account_id=NEW.account_id AND id=NEW.period_id;
 IF p.id IS NULL OR NOT (NEW.valid_from>=p.starts_at AND NEW.valid_from<p.ends_at AND NEW.expires_at=p.ends_at)
 THEN RAISE EXCEPTION 'credit grant must expire at its UTC month boundary'; END IF;
 RETURN NEW;
END; $$;
CREATE TRIGGER validate_credit_grant_period BEFORE INSERT ON control.credit_grants
 FOR EACH ROW EXECUTE FUNCTION control.validate_credit_grant_period();
