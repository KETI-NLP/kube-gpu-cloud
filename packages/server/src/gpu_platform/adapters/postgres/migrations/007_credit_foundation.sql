-- Internal-credit foundation only. No default prices, grants, or historical repricing.
-- Unconstrained NUMERIC avoids silently rounding fractional input to scale zero.
CREATE DOMAIN control.credit_integer AS numeric
 CHECK(VALUE>=0 AND VALUE<'Infinity'::numeric AND VALUE=trunc(VALUE));
CREATE TABLE control.rate_versions(
 id uuid PRIMARY KEY,tenant_id uuid NOT NULL REFERENCES control.tenants(id),
 state text NOT NULL CHECK(state IN ('Draft','Published')),
 effective_at timestamptz NOT NULL CHECK(isfinite(effective_at)),
 content_hash text CHECK(content_hash ~ '^[a-f0-9]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(tenant_id,id),CHECK((state='Published')=(content_hash IS NOT NULL)));
CREATE TABLE control.rate_rows(
 tenant_id uuid NOT NULL,version_id uuid NOT NULL,
 tier text NOT NULL CHECK(tier ~ '^[A-Za-z0-9][A-Za-z0-9._:/-]{0,99}$'),
 resource_class text NOT NULL CHECK(resource_class ~ '^[A-Za-z0-9][A-Za-z0-9._:/-]{0,99}$'),
 meter text NOT NULL CHECK(meter IN ('gpu','cpu','memory')),
 basis_quantity control.credit_integer NOT NULL CHECK(basis_quantity BETWEEN 1 AND 99999999999999999999999999999999999999),
 basis_ms control.credit_integer NOT NULL CHECK(basis_ms BETWEEN 1 AND 99999999999999999999999999999999999999),
 price_microcredits control.credit_integer NOT NULL CHECK(price_microcredits<=99999999999999999999999999999999999999),
 PRIMARY KEY(version_id,tier,resource_class,meter),
 FOREIGN KEY(tenant_id,version_id) REFERENCES control.rate_versions(tenant_id,id));
CREATE FUNCTION control.protect_published_rate() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF OLD.state='Published' THEN RAISE EXCEPTION 'published rate is immutable'; END IF;
 IF TG_OP='DELETE' THEN RETURN OLD; END IF;
 IF NEW.id<>OLD.id OR NEW.tenant_id<>OLD.tenant_id THEN RAISE EXCEPTION 'rate identity is immutable'; END IF;
 IF NEW.state='Published' AND NOT EXISTS(SELECT 1 FROM control.rate_rows WHERE version_id=OLD.id)
 THEN RAISE EXCEPTION 'empty published rate'; END IF;
 RETURN NEW;
END; $$;
CREATE TRIGGER protect_published_rate BEFORE UPDATE OR DELETE ON control.rate_versions
 FOR EACH ROW EXECUTE FUNCTION control.protect_published_rate();
CREATE FUNCTION control.protect_rate_rows() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE v uuid; s text;
BEGIN
 IF TG_OP='INSERT' THEN v:=NEW.version_id; ELSE v:=OLD.version_id; END IF;
 SELECT state INTO s FROM control.rate_versions WHERE id=v FOR UPDATE;
 IF s IS DISTINCT FROM 'Draft' THEN RAISE EXCEPTION 'published rate rows are immutable'; END IF;
 IF TG_OP='DELETE' THEN RETURN OLD; END IF;
 IF TG_OP='UPDATE' AND (NEW.version_id<>OLD.version_id OR NEW.tenant_id<>OLD.tenant_id)
 THEN RAISE EXCEPTION 'rate identity is immutable'; END IF;
 RETURN NEW;
END; $$;
CREATE TRIGGER protect_rate_rows BEFORE INSERT OR UPDATE OR DELETE ON control.rate_rows
 FOR EACH ROW EXECUTE FUNCTION control.protect_rate_rows();

CREATE TABLE control.billing_accounts(
 id uuid PRIMARY KEY,tenant_id uuid NOT NULL,project_id uuid NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(tenant_id,project_id),UNIQUE(tenant_id,id),UNIQUE(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,project_id) REFERENCES control.projects(tenant_id,id));
CREATE TABLE control.credit_periods(
 id uuid PRIMARY KEY,tenant_id uuid NOT NULL,account_id uuid NOT NULL,
 starts_at timestamptz NOT NULL CHECK(isfinite(starts_at)),
 ends_at timestamptz NOT NULL CHECK(isfinite(ends_at)),
 UNIQUE(account_id,starts_at),UNIQUE(tenant_id,account_id,id),
 FOREIGN KEY(tenant_id,account_id) REFERENCES control.billing_accounts(tenant_id,id),
 CHECK(starts_at AT TIME ZONE 'UTC'=date_trunc('month',starts_at AT TIME ZONE 'UTC')),
 CHECK(ends_at AT TIME ZONE 'UTC'=(starts_at AT TIME ZONE 'UTC')+interval '1 month'));
CREATE TABLE control.credit_snapshots(
 workload_id uuid PRIMARY KEY,tenant_id uuid NOT NULL,project_id uuid NOT NULL,
 account_id uuid NOT NULL,version_id uuid NOT NULL,tier text NOT NULL,classes jsonb NOT NULL,
 principal_id uuid NOT NULL,billing_team_id uuid NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(tenant_id,project_id,workload_id,account_id,version_id),
 FOREIGN KEY(tenant_id,project_id,workload_id) REFERENCES control.workloads(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,project_id,account_id) REFERENCES control.billing_accounts(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,version_id) REFERENCES control.rate_versions(tenant_id,id),
 FOREIGN KEY(tenant_id,principal_id) REFERENCES control.principals(tenant_id,id),
 FOREIGN KEY(tenant_id,billing_team_id) REFERENCES control.teams(tenant_id,id),
 CHECK(jsonb_typeof(classes)='object' AND classes ?& ARRAY['gpu','cpu','memory']
       AND classes-ARRAY['gpu','cpu','memory']='{}'::jsonb));
CREATE TABLE control.credit_rounding_groups(
 id uuid PRIMARY KEY,tenant_id uuid NOT NULL,project_id uuid NOT NULL,account_id uuid NOT NULL,
 workload_id uuid NOT NULL,version_id uuid NOT NULL,period_id uuid NOT NULL,
 exact_numerator control.credit_integer NOT NULL DEFAULT 0,
 exact_denominator control.credit_integer NOT NULL DEFAULT 1 CHECK(exact_denominator>0),
 posted_microcredits control.credit_integer NOT NULL DEFAULT 0,
 UNIQUE(account_id,workload_id,version_id,period_id),UNIQUE(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,project_id,workload_id,account_id,version_id)
 REFERENCES control.credit_snapshots(tenant_id,project_id,workload_id,account_id,version_id),
 FOREIGN KEY(tenant_id,account_id,period_id) REFERENCES control.credit_periods(tenant_id,account_id,id));
ALTER TABLE control.ledger ADD UNIQUE(tenant_id,project_id,id);
CREATE TABLE control.priced_usage(
 id uuid PRIMARY KEY,tenant_id uuid NOT NULL,project_id uuid NOT NULL,group_id uuid NOT NULL,
 ledger_id uuid NOT NULL UNIQUE,
 exact_numerator control.credit_integer NOT NULL,
 exact_denominator control.credit_integer NOT NULL CHECK(exact_denominator>0),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(tenant_id,project_id,group_id,id),
 FOREIGN KEY(tenant_id,project_id,group_id) REFERENCES control.credit_rounding_groups(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,project_id,ledger_id) REFERENCES control.ledger(tenant_id,project_id,id));
CREATE TABLE control.credit_postings(
 id uuid PRIMARY KEY,tenant_id uuid NOT NULL,project_id uuid NOT NULL,group_id uuid NOT NULL,
 priced_usage_id uuid NOT NULL UNIQUE,kind text NOT NULL CHECK(kind='Charge'),
 amount_microcredits control.credit_integer NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 FOREIGN KEY(tenant_id,project_id,group_id,priced_usage_id)
 REFERENCES control.priced_usage(tenant_id,project_id,group_id,id));
CREATE INDEX credit_postings_group ON control.credit_postings(group_id);
CREATE INDEX priced_usage_group ON control.priced_usage(group_id);
CREATE TRIGGER billing_account_identity BEFORE UPDATE OR DELETE ON control.billing_accounts
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE TRIGGER credit_period_immutable BEFORE UPDATE OR DELETE ON control.credit_periods
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE TRIGGER credit_snapshot_immutable BEFORE UPDATE OR DELETE ON control.credit_snapshots
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE TRIGGER priced_usage_append_only BEFORE UPDATE OR DELETE ON control.priced_usage
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
CREATE TRIGGER credit_posting_append_only BEFORE UPDATE OR DELETE ON control.credit_postings
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
