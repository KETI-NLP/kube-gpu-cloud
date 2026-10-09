"""Official named access lifecycle: TEST Kubernetes and fresh local PostgreSQL only."""

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform.adapters.postgres.bootstrap import PROJECT
from gpu_platform.adapters.postgres.credit_management import CreditManagement
from gpu_platform.application.serving_scopes import ServingScopeService
from gpu_platform.domain.models import Problem
from gpu_platform_evidence import digest
from test_quota_accounting import query
from test_scope_worker_access import ready as ready  # noqa: F401
from test_scope_worker_access import scope_snapshot
from test_serving_scope_provisioning import change

from scripts import run_release_pilot_scope_operator as owner
from scripts import scope_worker_reconcile_access as access


@pytest.fixture
def env(ready):
    owner.worker_access(ready.args)
    args = SimpleNamespace(**vars(ready.args))
    args.owner_directory = args.directory
    args.directory = args.directory.parent / "access-install"
    return SimpleNamespace(args=args, ready=ready, runtime=ready.runtime)


def prepared(env):
    assert access.prepare(env.args)["cluster_mutation_performed"] is False
    return access.read_plan(env.args.directory)


def test_install_verify_reopen_preserve_owner_scope_and_accounting(h, env):
    value = prepared(env)
    before = scope_snapshot(h, env.ready)
    first = access.execute(env.args)
    assert first["POST"] == 4 and first["DELETE"] == 0
    original = {p.name: p.read_bytes() for p in env.args.directory.iterdir()}
    assert access.verify(env.args)["current_authorization_verified"] is False
    assert access.execute(env.args)["POST"] == 0
    assert scope_snapshot(h, env.ready) == before
    assert original == {p.name: p.read_bytes() for p in env.args.directory.iterdir()}
    assert env.args.directory.stat().st_mode & 0o777 == 0o700
    assert all(p.stat().st_mode & 0o777 == 0o600 for p in env.args.directory.iterdir())
    for n, raw in env.ready.originals.items():
        assert (env.args.owner_directory / n).read_bytes() == raw
    assert query(h, "SELECT count(*) n FROM control.workloads")[0]["n"] == 0
    assert len(value["objects"]) == 4
    assert all(
        set(rule["verbs"]) <= {"get", "delete"}
        for obj in value["objects"]
        for rule in obj.get("rules", [])
    )
    assert not any(
        rule["resourceNames"] == ["kube-system"] and "delete" in rule["verbs"]
        for obj in value["objects"]
        for rule in obj.get("rules", [])
    )


@pytest.mark.parametrize(
    "failure",
    [
        "expired",
        "revoked",
        "superseded",
        "worker_uid",
        "worker_spec",
        "scope_uid",
        "scope_body",
        "subject",
    ],
)
def test_current_change_rejects_before_remote_write(h, env, monkeypatch, failure):
    value = prepared(env)
    if failure == "expired":
        now = CreditManagement.now
        monkeypatch.setattr(CreditManagement, "now", lambda self: now(self) + timedelta(days=2))
    elif failure == "revoked":
        query(h, "UPDATE control.principals SET revision=revision+1 WHERE policy_admin")
    elif failure == "superseded":
        scope = ServingScopeService(h.db.uow).get(h.operator, PROJECT, env.ready.scope_id)
        change(h, env.ready.scope_id, scope["revision"], "Delete")
    elif failure == "worker_uid":
        env.runtime.objects[value["worker_identities"][1]["path"]]["metadata"]["uid"] = str(uuid4())
    elif failure == "worker_spec":
        env.runtime.objects[value["worker_identities"][2]["path"]]["spec"]["replicas"] = 2
    elif failure == "subject":
        monkeypatch.setattr(owner, "_whoami", lambda fd, subject: "other")
    else:
        target = env.runtime.objects[value["scope_snapshot"][1][0]["path"]]
        if failure == "scope_uid":
            target["metadata"]["uid"] = str(uuid4())
        else:
            target["metadata"]["labels"] = {}
    posts = env.runtime.post_number
    with pytest.raises((ValueError, Problem)):
        access.execute(env.args)
    assert env.runtime.post_number == posts
    assert not (env.args.directory / access.RECEIPT).exists()


def test_late_central_revocation_preserves_partial_pin_then_cleanup(h, env, monkeypatch):
    prepared(env)
    original_post = env.runtime.post
    count = 0

    def post(path, body):
        nonlocal count
        status, row = original_post(path, body)
        count += 1
        if count == 1:
            query(h, "UPDATE control.principals SET revision=revision+1 WHERE policy_admin")
        return status, row

    monkeypatch.setattr(env.runtime, "post", post)
    with pytest.raises((ValueError, Problem)):
        access.execute(env.args)
    assert count == 1 and (env.args.directory / "grant-0.json").exists()
    assert not (env.args.directory / access.RECEIPT).exists()
    assert access.revoke(env.args)["RBAC_absent"] is True


def test_create_response_loss_and_restart_adopt_only_exact_original_nonce(env):
    prepared(env)
    n = env.runtime.post_number
    env.runtime.lose_create = set(range(n + 1, n + 5))
    for _ in range(4):
        with pytest.raises(TimeoutError):
            access.execute(env.args)
    result = access.execute(env.args)
    assert result["POST"] == 0 and env.runtime.post_number == n + 4
    assert access.verify(env.args)["historical_install_receipt"] is True


@pytest.mark.parametrize(
    "mutation", ["nonce", "rules", "aggregation", "labels", "namespace", "uid"]
)
def test_installed_policy_or_identity_replacement_never_adopted(env, mutation):
    value = prepared(env)
    access.execute(env.args)
    index = 2 if mutation == "namespace" else 0
    _, path = access.grants(value)[index]
    row = env.runtime.objects[path]
    if mutation == "nonce":
        row["metadata"]["annotations"]["gpu-platform.dev/identity-install-token"] = str(uuid4())
    elif mutation == "rules":
        row["rules"][0]["verbs"].append("create")
    elif mutation == "aggregation":
        row["aggregationRule"] = {}
    elif mutation == "labels":
        row["metadata"]["labels"] = {}
    elif mutation == "namespace":
        row["metadata"]["namespace"] = "other"
    else:
        row["metadata"]["uid"] = str(uuid4())
    n = env.runtime.post_number
    with pytest.raises(ValueError):
        access.execute(env.args)
    assert env.runtime.post_number == n
    if mutation == "uid":
        with pytest.raises(ValueError, match="UIDChanged"):
            access.revoke(env.args)
        assert path in env.runtime.objects
    else:
        assert access.revoke(env.args)["RBAC_absent"] is True


def test_missing_original_uid_not_recreated_and_missing_receipt_pin_not_repaired(env):
    value = prepared(env)
    access.execute(env.args)
    _, path = access.grants(value)[0]
    del env.runtime.objects[path]
    posts = env.runtime.post_number
    with pytest.raises(ValueError):
        access.execute(env.args)
    assert env.runtime.post_number == posts
    (env.args.directory / "grant-1.json").unlink()
    with pytest.raises(ValueError):
        access.verify(env.args)
    assert not (env.args.directory / "grant-1.json").exists()


def test_partial_create_after_expiry_can_revoke_without_db_or_worker(env, monkeypatch):
    value = prepared(env)
    env.runtime.lose_create = {env.runtime.post_number + 1}
    with pytest.raises(TimeoutError):
        access.execute(env.args)
    assert not (env.args.directory / "grant-0.json").exists()
    for pin in value["worker_identities"]:
        del env.runtime.objects[pin["path"]]

    def unavailable(*args, **kwargs):
        raise AssertionError("cleanup must not connect to DB")

    monkeypatch.setattr(owner, "Database", unavailable)
    assert access.revoke(env.args)["RBAC_absent"] is True
    assert (env.args.directory / "grant-0.json").exists()


def test_delete_response_loss_restarts_remove_only_original_uids_and_cannot_resurrect(env):
    value = prepared(env)
    access.execute(env.args)
    pins = [json.loads((env.args.directory / f"grant-{i}.json").read_text()) for i in range(4)]
    env.runtime.lose_delete = {path for _, path in access.grants(value)}
    for _ in range(4):
        with pytest.raises(TimeoutError):
            access.revoke(env.args)
    assert access.revoke(env.args)["RBAC_absent"] is True
    deletes = [v for v in env.runtime.calls if v[0] == "DELETE" and v[1] in env.runtime.lose_delete]
    assert len(deletes) == 4
    assert all(
        any(pin["path"] == path and pin["uid"] == uid for pin in pins) for _, path, uid in deletes
    )
    posts = env.runtime.post_number
    with pytest.raises(ValueError, match="Revoked"):
        access.execute(env.args)
    assert env.runtime.post_number == posts
    assert access.revoke(env.args)["RBAC_absent"] is True


@pytest.mark.parametrize("field", ["rules", "subject", "path", "uid"])
def test_rehashed_plan_never_grants_untrusted_policy_or_target(env, field):
    value = prepared(env)
    if field == "rules":
        value["objects"][0]["rules"][0]["verbs"].append("create")
    elif field == "subject":
        value["objects"][1]["subjects"][0]["name"] = "other"
    elif field == "path":
        value["core"]["objects"][0]["object_path"] = owner.CLUSTER_PATH
    else:
        value["worker_identities"][1]["uid"] = str(uuid4())
        value["objects"] = access.objects(value)
    value["sha256"] = digest({k: v for k, v in value.items() if k != "sha256"})
    (env.args.directory / access.PLAN).write_text(json.dumps(value))
    n = env.runtime.post_number
    with pytest.raises((ValueError, Problem)):
        access.execute(env.args)
    assert env.runtime.post_number == n


def test_concurrent_prepare_and_install_preserve_one_private_original(env):
    def prepare():
        try:
            return access.prepare(env.args)
        except ValueError as error:
            return error

    with ThreadPoolExecutor(max_workers=2) as pool:
        values = list(pool.map(lambda _: prepare(), range(2)))
    assert sum(isinstance(v, dict) for v in values) == 1
    original = (env.args.directory / access.PLAN).read_bytes()

    def execute():
        try:
            return access.execute(env.args)
        except (ValueError, FileExistsError) as error:
            return error

    with ThreadPoolExecutor(max_workers=2) as pool:
        values = list(pool.map(lambda _: execute(), range(2)))
    # A conflicting response/atomic publication may stop a peer; GET-only restart resolves it.
    assert any(isinstance(v, dict) for v in values)
    assert access.execute(env.args)["POST"] == 0
    assert (env.args.directory / access.PLAN).read_bytes() == original
    assert len(access.verify(env.args)["receipt_sha256"]) == 64


def test_partial_plan_is_not_overwritten_or_used(env):
    env.args.directory.mkdir(mode=0o700)
    path = env.args.directory / access.PLAN
    path.write_text('{"partial":')
    path.chmod(0o600)
    n = env.runtime.post_number
    with pytest.raises(ValueError):
        access.prepare(env.args)
    with pytest.raises(ValueError):
        access.execute(env.args)
    assert path.read_text() == '{"partial":' and env.runtime.post_number == n


def test_namespace_removed_before_revoke_does_not_trap_cluster_grants(env):
    value = prepared(env)
    access.execute(env.args)
    for index in (2, 3):
        _, path = access.grants(value)[index]
        del env.runtime.objects[path]
    assert access.revoke(env.args)["RBAC_absent"] is True
    assert all(path not in env.runtime.objects for _, path in access.grants(value))


def test_completed_receipt_is_not_an_expiry_lease(env, monkeypatch):
    prepared(env)
    access.execute(env.args)
    assert access.verify(env.args)["current_authorization_verified"] is False
    now = CreditManagement.now
    monkeypatch.setattr(CreditManagement, "now", lambda self: now(self) + timedelta(days=2))
    with pytest.raises(ValueError, match="Expired"):
        access.execute(env.args)
    assert access.revoke(env.args)["RBAC_absent"] is True


def test_worker_changes_during_subject_check_stop_first_post(env, monkeypatch):
    value = prepared(env)

    def changed(fd, subject):
        env.runtime.objects[value["worker_identities"][2]["path"]]["spec"]["replicas"] = 2
        return subject

    monkeypatch.setattr(owner, "_whoami", changed)
    before = env.runtime.post_number
    with pytest.raises(ValueError, match="WorkerChanged"):
        access.execute(env.args)
    assert env.runtime.post_number == before


def test_central_revoke_during_grant_get_rechecked_before_post(h, env, monkeypatch):
    value = prepared(env)
    target = access.grants(value)[0][1]
    get = env.runtime.get

    def changed(path):
        result = get(path)
        if path == target:
            query(h, "UPDATE control.principals SET revision=revision+1 WHERE policy_admin")
        return result

    monkeypatch.setattr(env.runtime, "get", changed)
    before = env.runtime.post_number
    with pytest.raises(ValueError, match="ApprovalChanged"):
        access.execute(env.args)
    assert env.runtime.post_number == before


def test_rehashed_invalid_receipt_uid_is_not_historical_proof(env):
    prepared(env)
    access.execute(env.args)
    path = env.args.directory / access.RECEIPT
    receipt = json.loads(path.read_text())
    receipt["grants"][0]["uid"] = "not-a-UID"
    receipt["sha256"] = digest({k: v for k, v in receipt.items() if k != "sha256"})
    path.write_text(json.dumps(receipt))
    (env.args.directory / "grant-0.json").write_text(json.dumps(receipt["grants"][0]))
    with pytest.raises(ValueError):
        access.verify(env.args)


def test_foreign_nonce_after_unpinned_lost_response_is_not_removed(env):
    value = prepared(env)
    env.runtime.lose_create = {env.runtime.post_number + 1}
    with pytest.raises(TimeoutError):
        access.execute(env.args)
    path = access.grants(value)[0][1]
    env.runtime.objects[path]["metadata"]["annotations"][
        "gpu-platform.dev/identity-install-token"
    ] = str(uuid4())
    before = sum(v[0] == "DELETE" for v in env.runtime.calls)
    with pytest.raises(ValueError, match="OwnershipChanged"):
        access.revoke(env.args)
    assert sum(v[0] == "DELETE" for v in env.runtime.calls) == before
    assert path in env.runtime.objects and not (env.args.directory / "grant-0.json").exists()
