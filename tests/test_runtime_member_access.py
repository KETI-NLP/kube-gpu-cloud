"""TEST scope/cluster lifecycle model + fresh /tmp DB, never native authority."""

import json
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
import test_serving_catalog_scope_access as catalog_fixture
from gpu_platform.adapters.postgres.credit_management import CreditManagement
from test_quota_accounting import query
from test_scope_worker_access import ready as ready  # noqa: F401
from test_scope_worker_access import scope_snapshot

from scripts import cleanup_release_pilot_route_rbac as route
from scripts import render_release_pilot_route_rbac as renderer
from scripts import run_release_pilot_scope_operator as owner
from scripts import serving_catalog_scope_access as access

catalog_env = catalog_fixture.env


@pytest.fixture
def env(catalog_env):
    e = catalog_env
    args = e.args
    args.directory = args.directory.parent / "member-install"
    args.route_directory = args.directory.parent / "member-render"
    core = owner._plan(args.owner_directory / owner.PLAN_FILE)
    ns = core["namespace"]
    ns_uid = e.runtime.objects["/api/v1/namespaces/" + ns]["metadata"]["uid"]
    sa_uid = e.runtime.objects["/api/v1/namespaces/" + ns + "/serviceaccounts/agent-execution"][
        "metadata"
    ]["uid"]
    values = SimpleNamespace(
        output_directory=str(args.route_directory),
        cluster_uid=core["cluster_uid"],
        product_namespace=ns,
        product_namespace_uid=ns_uid,
        execution_namespace=ns,
        execution_namespace_uid=ns_uid,
        route_service_account="agent-execution",
        route_service_account_uid=sa_uid,
        queue=core["queue"],
        member_graph_only=True,
        runtime_class="gpu-platform-scoped=" + e.target["runtime_class"]["uid"],
    )
    e.target = renderer.render(values)
    e.render_values = values
    return e


def prepared(e):
    assert access.prepare(e.args)["cluster_mutation_performed"] is False
    return access.read_plan(e.args.directory)


def test_minimal_original_subject_permissions_install_reopen_and_accounting(h, env):
    v = prepared(env)
    before = scope_snapshot(h, env.ready)
    assert v["consumers"] == [] and len(v["objects"]) == 4
    assert v["dependencies"] == [
        {
            "path": "/apis/node.k8s.io/v1/runtimeclasses/gpu-platform-scoped",
            "uid": env.target["runtime_class"]["uid"],
        }
    ]
    rules = [r for b in v["objects"] for r in b.get("rules", [])]
    assert rules == [
        {"apiGroups": ["apps"], "resources": ["statefulsets"], "verbs": ["get"]},
        {
            "apiGroups": ["node.k8s.io"],
            "resources": ["runtimeclasses"],
            "resourceNames": ["gpu-platform-scoped"],
            "verbs": ["get"],
        },
    ]
    assert all(
        b["subjects"]
        == [
            {
                "kind": "ServiceAccount",
                "name": "agent-execution",
                "namespace": v["core"]["namespace"],
            }
        ]
        for b in v["objects"]
        if "subjects" in b
    )
    assert access.execute(env.args)["POST"] == 4
    originals = {p.name: p.read_bytes() for p in env.args.directory.iterdir()}
    assert access.execute(env.args)["POST"] == 0
    assert originals == {p.name: p.read_bytes() for p in env.args.directory.iterdir()}
    assert access.verify(env.args)["current_authorization_verified"] is False
    assert scope_snapshot(h, env.ready) == before
    assert not query(h, "SELECT * FROM control.ledger")
    for name, raw in env.ready.originals.items():
        assert (env.args.owner_directory / name).read_bytes() == raw


@pytest.mark.parametrize(
    "bad",
    [
        "account",
        "product_namespace",
        "namespace_uid",
        "runtime",
        "resource",
        "node",
        "dns",
        "controller",
        "webhook",
        "mode",
    ],
)
def test_closed_member_renderer_rejects_other_subject_or_privileges_before_output(env, bad):
    v = deepcopy(env.render_values)
    v.output_directory = str(env.args.directory.parent / "bad-render")
    if bad == "account":
        v.route_service_account = "workload"
    elif bad == "product_namespace":
        v.product_namespace = "different-namespace"
    elif bad == "namespace_uid":
        v.product_namespace_uid = str(uuid4())
    elif bad == "runtime":
        v.runtime_class = "other-runtime=" + str(uuid4())
    elif bad == "resource":
        v.resource_budget_reads = True
    elif bad == "node":
        v.node = ["other-node=" + str(uuid4())]
    elif bad == "dns":
        v.dns_service = "kube-system/dns=" + str(uuid4())
    elif bad == "controller":
        v.controller = ["system/controller=" + str(uuid4())]
    elif bad == "webhook":
        v.webhook = ["hook=" + str(uuid4())]
    else:
        v.member_graph_only = 1
    with pytest.raises(ValueError):
        renderer.render(v)
    assert not __import__("pathlib").Path(v.output_directory).exists()


@pytest.mark.parametrize(
    "bad", ["scope_uid", "scope_body", "sa_uid", "runtime_uid", "expired", "revoked", "subject"]
)
def test_current_identity_approval_and_dependency_loss_before_post(h, env, monkeypatch, bad):
    v = prepared(env)
    if bad == "expired":
        now = CreditManagement.now
        monkeypatch.setattr(CreditManagement, "now", lambda self: now(self) + timedelta(days=2))
    elif bad == "revoked":
        query(h, "UPDATE control.principals SET revision=revision+1 WHERE policy_admin")
    elif bad == "subject":
        monkeypatch.setattr(
            route, "_whoami", lambda *_: (_ for _ in ()).throw(ValueError("IdentityChanged"))
        )
    else:
        path = (
            v["dependencies"][0]["path"]
            if bad == "runtime_uid"
            else "/api/v1/namespaces/" + v["core"]["namespace"]
        )
        if bad == "sa_uid":
            path += "/serviceaccounts/agent-execution"
        row = env.runtime.objects[path]
        if bad == "scope_body":
            row["metadata"]["labels"] = {}
        else:
            row["metadata"]["uid"] = str(uuid4())
    before = len(env.runtime.calls)
    with pytest.raises(ValueError):
        access.execute(env.args)
    assert not any(r[0] == "POST" for r in env.runtime.calls[before:])


def test_create_response_loss_reopen_and_no_recreate_after_disappearance(env):
    v = prepared(env)
    env.runtime.lose_create = {env.runtime.post_number + 1}
    with pytest.raises(TimeoutError):
        access.execute(env.args)
    assert access.execute(env.args)["POST"] == 3
    assert access.execute(env.args)["POST"] == 0
    p = route._path(v["objects"][0])
    del env.runtime.objects[p]
    before = len(env.runtime.calls)
    with pytest.raises(ValueError):
        access.execute(env.args)
    assert not any(r[0] == "POST" for r in env.runtime.calls[before:])


def test_canonical_privilege_tamper_refused_even_after_rehash(env):
    prepared(env)
    path = env.args.route_directory / "route-rbac.json"
    body = json.loads(path.read_bytes())
    body["items"][0]["rules"][0]["verbs"].append("list")
    path.write_text(json.dumps(body))  # TEST corruption only
    with pytest.raises(ValueError):
        access.read_plan(env.args.directory)


def test_same_namespace_new_account_uid_has_distinct_unadoptable_objects(env):
    old = env.target
    v = deepcopy(env.render_values)
    v.route_service_account_uid = str(uuid4())
    v.output_directory = str(env.args.directory.parent / "new-account-render")
    new = renderer.render(v)
    assert {x["name"] for x in old["objects"]}.isdisjoint(x["name"] for x in new["objects"])
    assert old["execution_namespace_uid"] == new["execution_namespace_uid"]


def test_original_uid_revoke_after_approval_loss_never_resurrects(h, env):
    prepared(env)
    access.execute(env.args)
    query(h, "UPDATE control.principals SET revision=revision+1 WHERE policy_admin")
    assert access.revoke(env.args)["DELETE"] == 4
    assert access.revoke(env.args)["DELETE"] == 0
    with pytest.raises(ValueError):
        access.execute(env.args)


@pytest.mark.parametrize("change", ["uid", "aggregation", "subject", "verbs", "nonce"])
def test_foreign_or_broadened_grant_never_adopted_or_deleted(env, change):
    value = prepared(env)
    access.execute(env.args)
    desired = value["objects"][2 if change in {"aggregation", "verbs"} else 3]
    row = env.runtime.objects[route._path(desired)]
    if change == "uid":
        row["metadata"]["uid"] = str(uuid4())
    elif change == "aggregation":
        row["aggregationRule"] = {"clusterRoleSelectors": [{}]}
    elif change == "subject":
        row["subjects"][0]["name"] = "workload"
    elif change == "verbs":
        row["rules"][0]["verbs"].append("list")
    else:
        row["metadata"]["annotations"]["gpu-platform.dev/catalog-install-token"] = str(uuid4())
    before = len(env.runtime.calls)
    with pytest.raises(ValueError):
        access.execute(env.args)
    if change == "nonce":
        # Known original UID + exact policy may still be revoked when an
        # install annotation changed; it cannot authorize a new installation.
        assert access.revoke(env.args)["DELETE"] == 4
        assert not any(r[0] == "POST" for r in env.runtime.calls[before:])
    else:
        with pytest.raises(ValueError):
            access.revoke(env.args)
        assert all(r[0] == "GET" for r in env.runtime.calls[before:])


def test_same_original_install_lock_concurrent_restart_has_no_duplicate_posts(env):
    prepared(env)
    start = env.runtime.post_number

    def run(_):
        try:
            return access.execute(env.args)
        except BlockingIOError:
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(run, range(2)))
    assert any(r and r["POST"] == 4 for r in results)
    assert env.runtime.post_number == start + 4
