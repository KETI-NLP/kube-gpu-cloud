CREATE TABLE control.credit_enforcement(
 tenant_id uuid PRIMARY KEY REFERENCES control.tenants(id),revision bigint NOT NULL DEFAULT 1 CHECK(revision=1),
 enabled_at timestamptz NOT NULL DEFAULT clock_timestamp(),actor_id uuid NOT NULL,reason text NOT NULL,
 FOREIGN KEY(tenant_id,actor_id) REFERENCES control.principals(tenant_id,id));
CREATE TRIGGER credit_enforcement_permanent BEFORE UPDATE OR DELETE ON control.credit_enforcement
 FOR EACH ROW EXECUTE FUNCTION control.forbid_history_mutation();
ALTER TABLE control.workloads ADD COLUMN credit_enforced boolean NOT NULL DEFAULT false;
CREATE TABLE control.credit_holds(
 id uuid PRIMARY KEY,tenant_id uuid NOT NULL,project_id uuid NOT NULL,workload_id uuid NOT NULL,
 attempt_id uuid NOT NULL UNIQUE,account_id uuid NOT NULL,period_id uuid NOT NULL,
 state text NOT NULL CHECK(state IN ('Held','Consuming','Unknown','Released')),
 initial_microcredits control.credit_integer NOT NULL,unconsumed_microcredits control.credit_integer NOT NULL,
 provisional_microcredits control.credit_integer NOT NULL DEFAULT 0,finalized_microcredits control.credit_integer NOT NULL DEFAULT 0,
 binding_revision bigint NOT NULL,budget_snapshot jsonb NOT NULL,valid_until timestamptz NOT NULL,
 as_of timestamptz NOT NULL DEFAULT clock_timestamp(),released_at timestamptz,
 UNIQUE(tenant_id,id),FOREIGN KEY(tenant_id,project_id,workload_id,attempt_id) REFERENCES control.attempts(tenant_id,project_id,workload_id,id),
 FOREIGN KEY(tenant_id,project_id,account_id) REFERENCES control.billing_accounts(tenant_id,project_id,id),
 FOREIGN KEY(tenant_id,account_id,period_id) REFERENCES control.credit_periods(tenant_id,account_id,id),
 CHECK((state='Released')=(released_at IS NOT NULL)),
 CHECK(state<>'Released' OR (unconsumed_microcredits=0 AND provisional_microcredits=0)));
CREATE INDEX credit_holds_tenant_active ON control.credit_holds(tenant_id,state,valid_until);
CREATE TABLE control.credit_hold_budgets(
 tenant_id uuid NOT NULL,hold_id uuid NOT NULL,policy_id uuid NOT NULL,PRIMARY KEY(hold_id,policy_id),
 FOREIGN KEY(tenant_id,hold_id) REFERENCES control.credit_holds(tenant_id,id),
 FOREIGN KEY(tenant_id,policy_id) REFERENCES control.credit_budget_policies(tenant_id,id));
