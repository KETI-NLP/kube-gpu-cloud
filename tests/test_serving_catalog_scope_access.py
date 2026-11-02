"""Catalog installation lifecycle: TEST native model and fresh /tmp PostgreSQL."""

import copy
import fcntl
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform.adapters.postgres.credit_management import CreditManagement
from gpu_platform.domain.models import Problem
from test_quota_accounting import query
from test_release_pilot_route_rbac import args as render_args
from test_scope_worker_access import ready as ready  # noqa: F401
from test_scope_worker_access import scope_snapshot

from scripts import cleanup_release_pilot_route_rbac as route
from scripts import render_release_pilot_route_rbac as renderer
from scripts import run_release_pilot_scope_operator as owner
from scripts import serving_catalog_scope_access as access


@pytest.fixture
def env(ready, monkeypatch, request):
    args = SimpleNamespace(**vars(ready.args))
    args.owner_directory = args.directory
    args.directory = args.directory.parent / "catalog-install"
    args.route_directory = args.directory.parent / "route-render"
    core = owner._plan(args.owner_directory / owner.PLAN_FILE)
    render = render_args(args.directory.parent)
    render.output_directory = str(args.route_directory)
    render.cluster_uid = core["cluster_uid"]
    render.product_namespace = "product-pilot"
    render.product_namespace_uid = str(args.worker_namespace_uid)
    render.route_service_account_uid = str(uuid4())
    render.execution_namespace = core["namespace"]
    render.execution_namespace_uid = ready.runtime.objects[
        "/api/v1/namespaces/" + core["namespace"]
    ]["metadata"]["uid"]
    render.queue = core["queue"]
    render.runtime_class = "gpu-platform-scoped=" + str(uuid4())
    render.resource_budget_reads = True
    render.consumer_identity_names = getattr(request, "param", False)
    target = renderer.render(render)
    args.api_deployment_uid, args.user_worker_deployment_uid = uuid4(), uuid4()
    paths = access.dependency_pins(target) + [
        {
            "path": f"/api/v1/namespaces/product-pilot/serviceaccounts/{target['route_service_account']}",
            "uid": target["route_service_account_uid"],
        }
    ]
    for pin in paths:
        ready.runtime.objects[pin["path"]] = {"metadata": {"uid": pin["uid"]}}
    for name, uid in zip(
        access.CONSUMERS, (args.api_deployment_uid, args.user_worker_deployment_uid), strict=True
    ):
        ready.runtime.objects[f"/apis/apps/v1/namespaces/product-pilot/deployments/{name}"] = {
            "metadata": {"uid": str(uid)},
            "spec": {"template": {"spec": {"serviceAccountName": "gpu-platform-route"}}},
        }
    monkeypatch.setattr(route, "_whoami", lambda fd, subject: subject)
    return SimpleNamespace(args=args, ready=ready, runtime=ready.runtime, target=target)


def prepared(env):
    assert access.prepare(env.args)["cluster_mutation_performed"] is False
    return access.read_plan(env.args.directory)


@pytest.mark.parametrize("env", [True], indirect=True)
def test_consumer_isolated_names_use_same_owner_history_and_exact_replay(h, env):
    before = scope_snapshot(h, env.ready)
    plan = prepared(env)
    assert plan["target"]["consumer_identity_names"] is True
    assert access.execute(env.args)["POST"] == 10
    assert access.execute(env.args)["POST"] == 0
    assert scope_snapshot(h, env.ready) == before


def test_install_reopen_historical_verify_preserve_scope_owner_and_accounting(h, env):
    value = prepared(env)
    before = scope_snapshot(h, env.ready)
    result = access.execute(env.args)
    assert result["POST"] == 10 and result["DELETE"] == 0
    originals = {p.name: p.read_bytes() for p in env.args.directory.iterdir()}
    assert access.execute(env.args)["POST"] == 0
    assert originals == {p.name: p.read_bytes() for p in env.args.directory.iterdir()}
    assert access.verify(env.args)["current_authorization_verified"] is False
    assert result["execution_or_release_or_accounting_authority"] is False
    assert scope_snapshot(h, env.ready) == before
    for name, raw in env.ready.originals.items():
        assert (env.args.owner_directory / name).read_bytes() == raw
    assert query(h, "SELECT count(*) n FROM control.workloads")[0]["n"] == 0
    assert env.args.directory.stat().st_mode & 0o777 == 0o700
    assert all(p.stat().st_mode & 0o777 == 0o600 for p in env.args.directory.iterdir())
    rules = [r for b in value["objects"] for r in b.get("rules", [])]
    assert not {resource for r in rules for resource in r["resources"]} & {
        "secrets",
        "pods/exec",
        "persistentvolumes",
    }
    writes = [r for r in rules if set(r["verbs"]) - {"get", "list"}]
    assert len(writes) == 1 and writes[0]["resources"] == ["leaderworkersets"]


@pytest.mark.parametrize(
    "failure",
    [
        "expired",
        "revoked",
        "scope_uid",
        "scope_body",
        "dependency_uid",
        "consumer_uid",
        "consumer_spec",
        "consumer_sa",
        "product_uid",
        "route_sa_uid",
        "subject",
    ],
)
def test_current_changes_reject_before_any_post(h, env, monkeypatch, failure):
    value = prepared(env)
    if failure == "expired":
        now = CreditManagement.now
        monkeypatch.setattr(CreditManagement, "now", lambda self: now(self) + timedelta(days=2))
    elif failure == "revoked":
        query(h, "UPDATE control.principals SET revision=revision+1 WHERE policy_admin")
    elif failure == "subject":

        def invalid(*_):
            raise ValueError("IdentityChanged")

        monkeypatch.setattr(route, "_whoami", invalid)
    else:
        if failure.startswith("scope_"):
            path = value["scope_snapshot"][1][0]["path"]
        elif failure.startswith("consumer_"):
            path = value["consumers"][0]["path"]
        elif failure == "dependency_uid":
            path = value["dependencies"][0]["path"]
        elif failure == "product_uid":
            path = "/api/v1/namespaces/product-pilot"
        else:
            path = "/api/v1/namespaces/product-pilot/serviceaccounts/gpu-platform-route"
        row = env.runtime.objects[path]
        if failure == "scope_body":
            row["metadata"]["labels"] = {}
        elif failure == "consumer_spec":
            row["spec"]["replicas"] = 2
        elif failure == "consumer_sa":
            row["spec"]["template"]["spec"]["serviceAccountName"] = "owner"
        else:
            row["metadata"]["uid"] = str(uuid4())
    posts = env.runtime.post_number
    with pytest.raises((ValueError, Problem)):
        access.execute(env.args)
    assert env.runtime.post_number == posts
    assert not (env.args.directory / access.RECEIPT).exists()


def test_late_central_revocation_stops_next_grant_and_allows_original_cleanup(h, env, monkeypatch):
    prepared(env)
    original = env.runtime.post

    def post(path, body):
        result = original(path, body)
        query(h, "UPDATE control.principals SET revision=revision+1 WHERE policy_admin")
        return result

    monkeypatch.setattr(env.runtime, "post", post)
    posts = env.runtime.post_number
    with pytest.raises((ValueError, Problem)):
        access.execute(env.args)
    assert env.runtime.post_number == posts + 1
    assert access.revoke(env.args)["DELETE"] == 1


def test_lost_create_response_restart_adopts_original_nonce_once(env):
    prepared(env)
    start = env.runtime.post_number
    env.runtime.lose_create = {start + 1}
    with pytest.raises(TimeoutError):
        access.execute(env.args)
    assert not (env.args.directory / "grant-0.json").exists()
    assert access.execute(env.args)["POST"] == 9
    assert env.runtime.post_number == start + 10
    assert access.execute(env.args)["POST"] == 0


def test_unknown_create_absent_is_never_reposted(env):
    value = prepared(env)
    start = env.runtime.post_number
    env.runtime.lose_create = {start + 1}
    with pytest.raises(TimeoutError):
        access.execute(env.args)
    del env.runtime.objects[route._path(value["objects"][0])]
    with pytest.raises(ValueError, match="CreateOutcomeUnknown"):
        access.execute(env.args)
    assert env.runtime.post_number == start + 1
    assert access.revoke(env.args)["DELETE"] == 0


@pytest.mark.parametrize("failure", ["nonce", "rules", "aggregation", "labels", "uid", "deleting"])
def test_grant_replacement_never_adopted_or_recreated(env, failure):
    value = prepared(env)
    access.execute(env.args)
    row = env.runtime.objects[route._path(value["objects"][-1])]
    if failure == "nonce":
        row["metadata"]["annotations"]["gpu-platform.dev/catalog-install-token"] = str(uuid4())
    elif failure == "rules":
        row["rules"] = []
    elif failure == "aggregation":
        row["aggregationRule"] = {}
    elif failure == "labels":
        row["metadata"]["labels"] = {}
    elif failure == "uid":
        row["metadata"]["uid"] = str(uuid4())
    else:
        row["metadata"]["deletionTimestamp"] = "TEST"
    posts = env.runtime.post_number
    with pytest.raises(ValueError):
        access.execute(env.args)
    assert env.runtime.post_number == posts
    if failure in {"uid", "labels", "aggregation"}:
        before = len([c for c in env.runtime.calls if c[0] == "DELETE"])
        with pytest.raises(ValueError):
            access.revoke(env.args)
        assert len([c for c in env.runtime.calls if c[0] == "DELETE"]) == before


@pytest.mark.parametrize("file", ["create-0.json", "grant-0.json"])
def test_tampered_intent_or_pin_rejects_before_native_mutation(env, file):
    prepared(env)
    access.execute(env.args)
    path = env.args.directory / file
    value = json.loads(path.read_text())
    value["plan_sha256"] = "0" * 64
    path.write_text(json.dumps(value))
    before = len(env.runtime.calls)
    with pytest.raises(ValueError):
        access.execute(env.args)
    assert all(call[0] == "GET" for call in env.runtime.calls[before:])
    if file.startswith("grant"):
        with pytest.raises(ValueError, match="CatalogPinInvalid"):
            access.revoke(env.args)


def test_lock_and_concurrent_reopen_allow_no_duplicate_posts(env):
    prepared(env)
    with (env.args.directory / "lock").open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with pytest.raises(BlockingIOError):
            access.execute(env.args)
    start = env.runtime.post_number

    def run(_):
        try:
            return access.execute(env.args)
        except BlockingIOError:
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(run, range(2)))
    assert any(r and r["POST"] == 10 for r in results)
    assert env.runtime.post_number == start + 10


def test_original_uid_cleanup_survives_missing_sa_expired_scope_then_new_plan(env, monkeypatch):
    value = prepared(env)
    access.execute(env.args)
    start = len(env.runtime.calls)
    target = value["target"]
    path = f"/api/v1/namespaces/{target['product_namespace']}/serviceaccounts/gpu-platform-route"
    original = env.runtime.objects.pop(path)
    monkeypatch.setattr(owner, "Database", lambda *_a, **_k: pytest.fail("cleanup must not use DB"))
    result = access.revoke(env.args)
    assert result["DELETE"] == 10 and result["RBAC_absent"] is True
    calls = [c for c in env.runtime.calls[start:] if c[0] == "DELETE"]
    assert all("binding" in c[1] for c in calls[:5])
    assert access.revoke(env.args)["DELETE"] == 0
    with pytest.raises(ValueError, match="Revoked"):
        access.execute(env.args)
    # A revoked journal is immutable, not authorization to resurrect its grants.
    env.runtime.objects[path] = original
    assert access.verify(env.args)["historical_install_receipt"] is True


def test_lost_delete_response_reopen_never_deletes_replacement(env):
    value = prepared(env)
    access.execute(env.args)
    first = route._path(value["objects"][1])
    env.runtime.lose_delete = {first}
    with pytest.raises(TimeoutError):
        access.revoke(env.args)
    assert first not in env.runtime.objects
    assert access.revoke(env.args)["DELETE"] == 9
    replacement = copy.deepcopy(value["objects"][1])
    replacement["metadata"].update(uid=str(uuid4()), resourceVersion="999")
    env.runtime.objects[first] = replacement
    before = len(env.runtime.calls)
    with pytest.raises(ValueError, match="Reappeared"):
        access.revoke(env.args)
    assert all(c[0] == "GET" for c in env.runtime.calls[before:])


def test_foreign_last_target_rejects_before_any_install(env):
    value = prepared(env)
    desired = value["objects"][-1]
    foreign = copy.deepcopy(desired)
    foreign["metadata"].update(uid=str(uuid4()), resourceVersion="1")
    env.runtime.objects[route._path(desired)] = foreign
    start = env.runtime.post_number
    with pytest.raises(ValueError, match="Foreign"):
        access.execute(env.args)
    assert env.runtime.post_number == start


def test_deleted_completed_grant_cannot_be_recreated(env):
    value = prepared(env)
    access.execute(env.args)
    del env.runtime.objects[route._path(value["objects"][0])]
    start = env.runtime.post_number
    with pytest.raises(ValueError, match="Unavailable"):
        access.execute(env.args)
    assert env.runtime.post_number == start


def test_reinstall_requires_new_journal_and_preserves_revoked_original_uids(env):
    prepared(env)
    first = access.execute(env.args)
    access.revoke(env.args)
    directory = env.args.directory
    original = {p.name: p.read_bytes() for p in directory.iterdir()}
    env.args.directory = directory.parent / "catalog-reinstall"
    prepared(env)
    second = access.execute(env.args)
    assert second["POST"] == 10
    assert {p["uid"] for p in first["grants"]}.isdisjoint(p["uid"] for p in second["grants"])
    assert original == {p.name: p.read_bytes() for p in directory.iterdir()}


def test_expired_authorization_denies_reopen_but_original_uid_cleanup_still_works(env, monkeypatch):
    prepared(env)
    access.execute(env.args)
    now = CreditManagement.now
    monkeypatch.setattr(CreditManagement, "now", lambda self: now(self) + timedelta(days=2))
    with pytest.raises((ValueError, Problem)):
        access.execute(env.args)
    assert access.revoke(env.args)["DELETE"] == 10


def test_delete_resource_version_race_rejects_then_rechecks_original_uid(env, monkeypatch):
    prepared(env)
    access.execute(env.args)
    factory = owner.KubectlProxyAPI
    captured = []

    def proxy(*args):
        api = factory(*args)
        request = api.request

        def raced(method, path, body=None):
            if method == "DELETE" and not captured:
                assert (
                    body["preconditions"]["resourceVersion"]
                    == env.runtime.objects[path]["metadata"]["resourceVersion"]
                )
                captured.append(body)
                env.runtime.objects[path]["metadata"]["resourceVersion"] = "changed"
                return 409, {}
            if method == "DELETE":
                assert (
                    body["preconditions"]["resourceVersion"]
                    == env.runtime.objects[path]["metadata"]["resourceVersion"]
                )
            return request(method, path, body)

        api.request = raced
        return api

    monkeypatch.setattr(owner, "KubectlProxyAPI", proxy)
    with pytest.raises(ValueError, match="DeleteRejected"):
        access.revoke(env.args)
    assert len(captured) == 1
    assert access.revoke(env.args)["DELETE"] == 10


@pytest.mark.parametrize("outcome", ["lost-before", "accepted-live", "server-error"])
def test_uncertain_delete_is_not_resent_even_if_original_survives(env, monkeypatch, outcome):
    prepared(env)
    access.execute(env.args)
    factory = owner.KubectlProxyAPI
    attempts = []

    def proxy(*args):
        api = factory(*args)
        request = api.request

        def uncertain(method, path, body=None):
            if method == "DELETE":
                attempts.append(path)
                if outcome == "lost-before":
                    raise TimeoutError("response unavailable")
                return (202 if outcome == "accepted-live" else 503), {}
            return request(method, path, body)

        api.request = uncertain
        return api

    monkeypatch.setattr(owner, "KubectlProxyAPI", proxy)
    with pytest.raises((TimeoutError, ValueError)):
        access.revoke(env.args)
    assert len(attempts) == (10 if outcome == "accepted-live" else 1)
    before = list(attempts)
    with pytest.raises(ValueError, match="OutcomeUnknownNoResend"):
        access.revoke(env.args)
    assert attempts == before
    assert not (env.args.directory / access.REVOKED).exists()


@pytest.mark.parametrize("damage", ["digest", "status", "orphan", "uid", "path", "plan"])
def test_delete_history_damage_rejected_even_when_original_absent(env, damage):
    prepared(env)
    access.execute(env.args)
    access.revoke(env.args)
    directory = env.args.directory
    result_path = next(directory.glob("delete-result-*.json"))
    if damage in {"digest", "status", "orphan"}:
        result = json.loads(result_path.read_text())
        if damage == "digest":
            result["request_sha256"] = "0" * 64
        elif damage == "status":
            result["status"] = True
        else:
            result_path = directory / f"delete-result-0-{uuid4()}.json"
        result_path.write_text(json.dumps(result))
    else:
        request_path = directory / result_path.name.replace("delete-result-", "delete-", 1)
        request = json.loads(request_path.read_text())
        field = {"uid": "uid", "path": "path", "plan": "plan_sha256"}[damage]
        request[field] = "changed"
        request_path.write_text(json.dumps(request))
    before = len(env.runtime.calls)
    with pytest.raises(ValueError, match="DeleteHistoryInvalid"):
        access.revoke(env.args)
    assert all(call[0] == "GET" for call in env.runtime.calls[before:])


def test_legacy_uncertain_delete_absence_reconciles_without_resend(env):
    prepared(env)
    access.execute(env.args)
    access.revoke(env.args)
    for path in env.args.directory.glob("delete-result-*.json"):
        path.unlink()
    assert access.revoke(env.args)["DELETE"] == 0


def test_revoke_lock_and_competing_writers_delete_each_original_once(env):
    prepared(env)
    access.execute(env.args)
    with (env.args.directory / "lock").open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        before = len(env.runtime.calls)
        with pytest.raises(BlockingIOError):
            access.revoke(env.args)
        assert len(env.runtime.calls) == before

    def revoke(_):
        try:
            return access.revoke(env.args)
        except BlockingIOError:
            return None

    before = len(env.runtime.calls)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(revoke, range(2)))
    assert sum(r["DELETE"] for r in results if r) == 10
    paths = [c[1] for c in env.runtime.calls[before:] if c[0] == "DELETE"]
    assert len(paths) == len(set(paths)) == 10


def test_late_identity_loss_stops_revoke_then_reopen_reconciles(env, monkeypatch):
    prepared(env)
    access.execute(env.args)
    whoami = owner._whoami
    before = len(env.runtime.calls)

    def current(*args, **kwargs):
        if any(c[0] == "DELETE" for c in env.runtime.calls[before:]):
            raise ValueError("IdentityChanged")
        return whoami(*args, **kwargs)

    monkeypatch.setattr(owner, "_whoami", current)
    with pytest.raises(ValueError, match="IdentityChanged"):
        access.revoke(env.args)
    assert sum(c[0] == "DELETE" for c in env.runtime.calls[before:]) == 1
    monkeypatch.setattr(owner, "_whoami", whoami)
    assert access.revoke(env.args)["DELETE"] == 9
