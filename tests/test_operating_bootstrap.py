import json
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from uuid import uuid4

import psycopg
import pytest
from gpu_platform.adapters.postgres.database import migrate
from gpu_platform.adapters.postgres.operating_bootstrap import (
    OperatingBootstrapSpec,
    apply,
    plan,
)
from gpu_platform.entrypoints.operating_bootstrap import main
from psycopg import sql
from psycopg.rows import dict_row


@pytest.fixture
def empty_db(postgres):
    name = "bootstrap_" + uuid4().hex[:16]
    with psycopg.connect(postgres, autocommit=True) as conn:
        conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    dsn = postgres.replace("dbname=postgres", "dbname=" + name)
    migrate(dsn)
    try:
        yield dsn
    finally:
        with psycopg.connect(postgres, autocommit=True) as conn:
            conn.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))


def specification(seed=None):
    ids = [uuid4() for _ in range(30)]
    (
        bootstrap,
        tenant,
        admin,
        user,
        team,
        project,
        pool,
        physical,
        rate,
        agent,
        source,
        scope,
        namespace_uid,
        *quota_ids,
    ) = ids
    suffix = seed or bootstrap.hex
    quota_scopes = [
        ("tenant", tenant),
        ("principal", admin),
        ("principal", user),
        ("team", team),
        ("project", project),
        ("pool", pool),
        ("physical", physical),
    ]
    quotas = [
        {
            "id": str(quota_ids[index]),
            "scope_type": kind,
            "scope_id": str(identity),
            "gpu_cap": 2,
            "cpu_cap": 4000,
            "memory_cap": 8 * 1024**3,
            "max_elapsed_ms": 60000,
        }
        for index, (kind, identity) in enumerate(quota_scopes)
    ]
    budgets = [
        {"scope_type": kind, "scope_id": str(identity), "limit_microcredits": 1000000}
        for kind, identity in quota_scopes[:5]
    ]
    classes = {"gpu": "nvidia-full", "cpu": "standard-cpu", "memory": "standard-memory"}
    return {
        "contract": "operating-bootstrap-v1",
        "bootstrap_id": str(bootstrap),
        "tenant_id": str(tenant),
        "issuer": "https://issuer.example.test/" + suffix,
        "administrator_id": str(admin),
        "reason": "initial operating configuration",
        "principals": [
            {
                "id": str(admin),
                "subject": "operator-" + suffix[:12],
                "oidc_subject": "oidc-admin-" + suffix,
                "policy_admin": True,
            },
            {
                "id": str(user),
                "subject": "user-" + suffix[:12],
                "oidc_subject": "oidc-user-" + suffix,
                "policy_admin": False,
            },
        ],
        "teams": [{"id": str(team)}],
        "projects": [
            {
                "id": str(project),
                "name": "project-" + suffix[:12],
                "billing_team_id": str(team),
                "memberships": [
                    {"principal_id": str(admin), "role": "manager"},
                    {"principal_id": str(user), "role": "researcher"},
                ],
            }
        ],
        "pools": [{"id": str(pool), "physical_id": str(physical), "name": "pool-" + suffix[:12]}],
        "quotas": quotas,
        "rate_version": {
            "id": str(rate),
            "effective_at": "2020-01-01T00:00:00Z",
            "rows": [
                {
                    "tier": "initial",
                    "resource_class": classes[meter],
                    "meter": meter,
                    "basis_quantity": 1,
                    "basis_ms": 1000,
                    "price_microcredits": 1 if meter == "gpu" else 0,
                }
                for meter in ("gpu", "cpu", "memory")
            ],
        },
        "bindings": [
            {
                "project_id": str(project),
                "kind": kind,
                "tier": "initial",
                "classes": classes,
                "cleanup_margin_ms": 30000,
            }
            for kind in ("user-container", "user-lws")
        ],
        "budgets": budgets,
        "grants": [{"project_id": str(project), "amount_microcredits": 1000000}],
        "workload_policies": [
            {
                "enabled": True,
                "policy": {
                    "contract": "user-workload-policy-v1",
                    "project_id": str(project),
                    "pool_id": str(pool),
                    "revision": 1,
                    "expires_at": "2099-01-01T00:00:00Z",
                    "allowed_adapters": ["container-v1", "lws-v1"],
                    "allowed_registries": ["registry.example.test"],
                    "allowed_architectures": ["amd64"],
                    "allowed_gpu_classes": ["nvidia-full"],
                    "allowed_network_profiles": ["isolated"],
                    "ceiling": {
                        "nodes": 2,
                        "gpu": 2,
                        "cpu_millicores": 4000,
                        "memory_bytes": 8 * 1024**3,
                        "max_allocated_seconds": 60,
                    },
                },
            }
        ],
        "agents": [
            {
                "id": str(agent),
                "project_id": str(project),
                "source_id": str(source),
                "cluster_uid": "cluster-" + suffix,
                "namespace": "namespace-" + suffix[:20],
                "token_sha256": agent.hex * 2,
                "runtime": "kubernetes-user-cpu-experimental",
                "routing": {
                    "contract": "user-cpu-route-v1",
                    "pool_id": str(pool),
                    "scope_id": str(scope),
                    "namespace_uid": str(namespace_uid),
                    "configuration_sha256": "b" * 64,
                    "architecture": "amd64",
                    "valid_until": "2099-01-01T00:00:00Z",
                },
            }
        ],
        "enable_credit": True,
    }


def rows(dsn, statement, args=()):
    with psycopg.connect(dsn, row_factory=dict_row) as conn:
        return conn.execute(statement, args).fetchall()


def test_empty_database_atomic_apply_replay_and_durable_receipt(empty_db):
    spec = specification()
    _, digest, dry = plan(spec)
    assert dry["database_writes"] is False
    assert dry["contains_raw_credentials"] is False
    assert "token" not in json.dumps(dry)

    first = apply(empty_db, spec)
    second = apply(empty_db, spec)
    assert first["created"] is True and second["created"] is False
    assert first["plan_sha256"] == second["plan_sha256"] == digest
    assert first["completed_at"] == second["completed_at"]
    assert len(rows(empty_db, "SELECT * FROM control.tenants")) == 1
    assert len(rows(empty_db, "SELECT * FROM control.principals")) == 2
    assert len(rows(empty_db, "SELECT * FROM control.external_identities")) == 2
    assert len(rows(empty_db, "SELECT * FROM control.memberships")) == 2
    assert len(rows(empty_db, "SELECT * FROM control.quota_buckets")) == 7
    assert len(rows(empty_db, "SELECT * FROM control.credit_budget_policies")) == 5
    assert len(rows(empty_db, "SELECT * FROM control.credit_grants")) == 1
    assert len(rows(empty_db, "SELECT * FROM control.credit_postings WHERE kind='Grant'")) == 1
    assert len(rows(empty_db, "SELECT * FROM control.credit_enforcement")) == 1
    assert len(rows(empty_db, "SELECT * FROM control.user_workload_policies")) == 1
    assert len(rows(empty_db, "SELECT * FROM control.agents")) == 1
    receipt = rows(empty_db, "SELECT * FROM control.operating_bootstraps")[0]
    assert receipt["plan_sha256"] == digest
    audit = rows(empty_db, "SELECT * FROM control.audit")[0]
    assert audit["action"] == "platform.bootstrap.offline"
    assert "oidc" not in json.dumps(audit["detail"])


@pytest.mark.parametrize("stage", ["identities", "authorization", "credit", "runtime", "receipt"])
def test_injected_partial_failure_rolls_back_everything(empty_db, stage):
    spec = specification(stage)

    def fail(current):
        if current == stage:
            raise RuntimeError("injected")

    with pytest.raises(RuntimeError, match="injected"):
        apply(empty_db, spec, fault=fail)
    tenant = spec["tenant_id"]
    assert not rows(empty_db, "SELECT * FROM control.tenants WHERE id=%s", (tenant,))
    assert not rows(
        empty_db, "SELECT * FROM control.operating_bootstraps WHERE tenant_id=%s", (tenant,)
    )
    assert not rows(empty_db, "SELECT * FROM control.audit WHERE tenant_id=%s", (tenant,))
    assert apply(empty_db, spec)["created"] is True


def test_concurrent_apply_serializes_and_does_not_duplicate_accounting(empty_db):
    spec = specification("concurrent")
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: apply(empty_db, spec), range(2)))
    assert sorted(result["created"] for result in results) == [False, True]
    assert len(rows(empty_db, "SELECT * FROM control.credit_grants")) == 1
    assert len(rows(empty_db, "SELECT * FROM control.credit_postings")) == 1
    assert len(rows(empty_db, "SELECT * FROM control.audit")) == 1


def test_existing_tenant_and_changed_replay_are_refused_without_overwrite(empty_db):
    existing = uuid4()
    with psycopg.connect(empty_db) as conn:
        conn.execute("INSERT INTO control.tenants(id) VALUES (%s)", (existing,))
    spec = specification("existing")
    spec["tenant_id"] = str(existing)
    for quota in spec["quotas"]:
        if quota["scope_type"] == "tenant":
            quota["scope_id"] = str(existing)
    for budget in spec["budgets"]:
        if budget["scope_type"] == "tenant":
            budget["scope_id"] = str(existing)
    with pytest.raises(ValueError, match="existing tenant"):
        apply(empty_db, spec)
    assert len(rows(empty_db, "SELECT * FROM control.tenants")) == 1

    clean = specification("immutable")
    apply(empty_db, clean)
    changed = deepcopy(clean)
    changed["reason"] = "different configuration"
    with pytest.raises(ValueError, match="conflicts"):
        apply(empty_db, changed)
    assert len(rows(empty_db, "SELECT * FROM control.audit")) == 1


def test_distinct_tenants_do_not_share_uuid_or_identity_rows(empty_db):
    one, two = specification("one"), specification("two")
    apply(empty_db, one)
    apply(empty_db, two)
    assert len(rows(empty_db, "SELECT * FROM control.tenants")) == 2
    assert len(rows(empty_db, "SELECT * FROM control.operating_bootstraps")) == 2
    assert len(rows(empty_db, "SELECT * FROM control.external_identities")) == 4
    assert len({row["id"] for row in rows(empty_db, "SELECT id FROM control.principals")}) == 4


def test_contract_rejects_missing_scope_and_uuid_reuse_before_database_access():
    spec = specification("invalid")
    spec["quotas"].pop()
    with pytest.raises(ValueError, match="exact quota coverage"):
        OperatingBootstrapSpec.model_validate(spec)
    spec = specification("reuse")
    spec["agents"][0]["source_id"] = spec["agents"][0]["id"]
    with pytest.raises(ValueError, match="must not be reused"):
        OperatingBootstrapSpec.model_validate(spec)


def test_expired_runtime_route_rolls_back_initial_configuration(empty_db):
    spec = specification("expired-route")
    spec["agents"][0]["routing"]["valid_until"] = "2020-01-01T00:00:00Z"
    with pytest.raises(ValueError, match="route must not be expired"):
        apply(empty_db, spec)
    assert not rows(empty_db, "SELECT * FROM control.tenants")


def test_cli_plan_is_redacted_and_rejects_private_input_leak(tmp_path, monkeypatch, capsys):
    config = tmp_path / "config.json"
    spec_file = tmp_path / "spec.json"
    spec = specification("cli")
    config.write_text(
        json.dumps(
            {
                "auth_mode": "oidc-access-token",
                "bootstrap_authority": "database-owner-offline-v1",
                "database_url": "postgresql://operator:DO-NOT-PRINT@example.invalid/platform",
                "oidc": {"issuer": spec["issuer"]},
            }
        )
    )
    token_hash = spec["agents"][0]["token_sha256"]
    spec_file.write_text(json.dumps(spec))
    config.chmod(0o600)
    spec_file.chmod(0o600)
    monkeypatch.setattr(
        "sys.argv",
        ["gpu-platform-bootstrap", "plan", "--config", str(config), "--spec", str(spec_file)],
    )
    main()
    output = capsys.readouterr()
    assert "DO-NOT-PRINT" not in output.out + output.err
    assert token_hash not in output.out + output.err
    assert json.loads(output.out)["database_writes"] is False

    config_values = json.loads(config.read_text())
    config_values["oidc"]["issuer"] = "https://wrong-issuer.example.test"
    config.write_text(json.dumps(config_values))
    with pytest.raises(SystemExit):
        main()
    output = capsys.readouterr()
    assert spec["issuer"] not in output.out + output.err
    config_values["oidc"]["issuer"] = spec["issuer"]
    config.write_text(json.dumps(config_values))

    bad = json.loads(spec_file.read_text())
    bad["admin_private_key"] = "NEVER-PRINT-THIS"
    spec_file.write_text(json.dumps(bad))
    with pytest.raises(SystemExit):
        main()
    output = capsys.readouterr()
    assert "NEVER-PRINT-THIS" not in output.out + output.err
    assert "DO-NOT-PRINT" not in output.out + output.err

    link = tmp_path / "spec-link.json"
    link.symlink_to(spec_file)
    monkeypatch.setattr(
        "sys.argv",
        ["gpu-platform-bootstrap", "plan", "--config", str(config), "--spec", str(link)],
    )
    with pytest.raises(SystemExit):
        main()
    output = capsys.readouterr()
    assert "NEVER-PRINT-THIS" not in output.out + output.err


def test_completion_marker_is_immutable(empty_db):
    apply(empty_db, specification("immutable-row"))
    for statement in (
        "UPDATE control.operating_bootstraps SET plan_sha256=repeat('0',64)",
        "DELETE FROM control.operating_bootstraps",
    ):
        with pytest.raises(psycopg.errors.RaiseException), psycopg.connect(empty_db) as conn:
            conn.execute(statement)
