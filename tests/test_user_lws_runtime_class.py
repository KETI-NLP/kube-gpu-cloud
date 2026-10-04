"""Pinned sole-CRI routing; fake Kubernetes is not allocation/fence authority."""

import copy
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from gpu_platform.adapters.lws_runtime import DIGEST
from gpu_platform.adapters.user_lws import compile_user_group
from gpu_platform.adapters.user_lws_runtime import UserLwsRuntime, digest
from gpu_platform.adapters.user_serving_catalog import RegisteredUserLwsRuntime, UserServingCatalog
from gpu_platform.adapters.user_serving_placement import resolve_placement
from gpu_platform.application.user_serving_prepare import UserServingPrepareService
from gpu_platform.application.user_serving_routes import (
    RegisteredUserServingWorker,
    UserServingRouteService,
)
from gpu_platform.domain.models import Problem
from gpu_platform_agent.user_workloads import compile_workload
from gpu_platform_contracts.dependencies import check_runtime_class
from gpu_platform_contracts.planning import DraftError
from gpu_platform_contracts.serving_gateway import serving_route
from gpu_platform_contracts.workload_bindings import ServingRuntimeClassBinding, WorkloadBinding
from pydantic import ValidationError
from test_quota_accounting import query
from test_serving_groups import group_row
from test_serving_placement_registry import (
    prepare,
    publish,
    transport_identity,
)
from test_serving_placement_registry import (
    registry_case as registry_case,
)
from test_user_lws_compiler import example, templates
from test_user_lws_runtime import configured, sample
from test_user_serving import draft
from test_user_serving_placement_resolver import case
from test_user_serving_prepare import placement_case as placement_case
from test_workload_compiler import NOW, fixture, ref

CLASS = "/apis/node.k8s.io/v1/runtimeclasses/gpu-platform-scoped"


def pin():
    return {
        "contract": "user-serving-runtime-class-v1",
        "object": ref("gpu-platform-scoped"),
        "handler": "gpu-platform-scoped",
    }


def runtime_class():
    value = pin()
    return {
        "apiVersion": "node.k8s.io/v1",
        "kind": "RuntimeClass",
        "metadata": {**value["object"], "resourceVersion": "5"},
        "handler": value["handler"],
    }


def bind(group, api, route):
    b = group["binding"]["user_runtime"]
    b["runtime_class"] = pin()
    for pod in templates(group["compiled_manifest"]):
        pod["runtimeClassName"] = pin()["object"]["name"]
    rehash(group, route)
    api.objects[CLASS] = runtime_class()
    return UserLwsRuntime(api, route, clock=lambda: NOW)


def rehash(group, route):
    body = group["compiled_manifest"]
    body["metadata"]["annotations"].pop(DIGEST)
    body["metadata"]["annotations"][DIGEST] = digest(body)
    route["manifest_sha256"] = body["metadata"]["annotations"][DIGEST]
    route["runtime_sha256"] = digest(
        WorkloadBinding.model_validate(group["binding"]["user_runtime"]).model_dump(mode="json")
    )


def test_original_binding_bytes_and_compilation_unchanged_when_absent():
    g, d, p, b = example()
    one = WorkloadBinding.model_validate(b).model_dump_json()
    manifest = compile_user_group(g, d, p, b, now=NOW)
    b["runtime_class"] = None
    assert WorkloadBinding.model_validate(b).model_dump_json() == one
    assert compile_user_group(g, d, p, b, now=NOW) == manifest
    assert all("runtimeClassName" not in pod for pod in templates(manifest))


def test_compiler_pins_both_ranks_and_original_manifest_hash():
    g, d, p, b = example()
    before = compile_user_group(g, d, p, b, now=NOW)
    b["runtime_class"] = pin()
    snapshot = copy.deepcopy(b)
    body = compile_user_group(g, d, p, b, now=NOW)
    assert body != before and b == snapshot
    assert [pod["runtimeClassName"] for pod in templates(body)] == ["gpu-platform-scoped"] * 2
    checksum = body["metadata"]["annotations"].pop(DIGEST)
    assert digest(body) == checksum


@pytest.mark.parametrize(
    "field,value",
    [
        ("handler", True),
        ("handler", ""),
        ("handler", "../runc"),
        ("handler", "a" * 64),
        ("contract", "other"),
        ("authority", True),
    ],
)
def test_binding_rejects_untrusted_flags_and_invalid_names(field, value):
    value_pin = pin()
    value_pin[field] = value
    with pytest.raises(ValidationError):
        ServingRuntimeClassBinding.model_validate(value_pin)


@pytest.mark.parametrize("training", [False, True])
def test_non_lws_compiler_never_silently_ignores_serving_pin(training):
    s, p, b = fixture(training=training)
    b["runtime_class"] = pin()
    with pytest.raises(DraftError, match="ServingRuntimeClassBindingUnavailable"):
        compile_workload(s, p, b, now=NOW)


@pytest.mark.parametrize(
    "fault",
    [
        "uid",
        "name",
        "handler",
        "kind",
        "api",
        "deleted",
        "namespace",
        "overhead",
        "scheduling",
        "null-overhead",
        "null-scheduling",
    ],
)
def test_selected_dependency_changed_blocks_post(fault):
    g, api, route = sample()
    adapter = bind(g, api, route)
    obj = api.objects[CLASS]
    if fault in {"uid", "name", "namespace"}:
        obj["metadata"][fault] = "changed"
    elif fault == "deleted":
        obj["metadata"]["deletionTimestamp"] = NOW.isoformat()
    elif fault == "handler":
        obj["handler"] = "runc"
    elif fault == "kind":
        obj["kind"] = "Node"
    elif fault == "api":
        obj["apiVersion"] = "v1"
    elif fault == "overhead":
        obj["overhead"] = {"podFixed": {"memory": "1Gi"}}
    elif fault == "scheduling":
        obj["scheduling"] = {"nodeSelector": {"unapproved": "yes"}}
    else:
        obj[fault.removeprefix("null-")] = None
    with pytest.raises(Problem):
        adapter.create(g)
    assert all(method != "POST" for method, *_ in api.calls)


@pytest.mark.parametrize("fault", ["missing", "forbidden", "unavailable"])
def test_runtime_class_no_default_fallback(fault):
    g, api, route = sample()
    adapter = bind(g, api, route)
    original = api.request

    def request(method, path, body=None):
        if path == CLASS:
            return {"missing": 404, "forbidden": 403, "unavailable": 503}[fault], {}
        return original(method, path, body)

    api.request = request
    with pytest.raises(Problem):
        adapter.create(g)
    assert all(method != "POST" for method, *_ in api.calls)


@pytest.mark.parametrize("role", ["leaderTemplate", "workerTemplate"])
def test_rehashed_manifest_cannot_drop_selected_class(role):
    g, api, route = sample()
    adapter = bind(g, api, route)
    g["compiled_manifest"]["spec"]["leaderWorkerTemplate"][role]["spec"].pop("runtimeClassName")
    rehash(g, route)
    adapter.route = serving_route(route)
    with pytest.raises(Problem, match="UserServingRuntimeClassChanged"):
        adapter.create(g)
    assert not api.calls


def test_unpinned_class_cannot_be_smuggled_into_legacy_manifest():
    g, api, route = sample()
    templates(g["compiled_manifest"])[0]["runtimeClassName"] = "runc"
    rehash(g, route)
    with pytest.raises(Problem, match="UserServingRuntimeClassChanged"):
        UserLwsRuntime(api, route, clock=lambda: NOW).create(g)
    assert not api.calls


@pytest.mark.parametrize("fault", ["uid", "handler", "expiry"])
def test_last_class_read_after_name_lookup_catches_race(fault):
    g, api, route = sample()
    adapter = bind(g, api, route)
    original = api.request
    clock = [NOW]
    adapter.clock = lambda: clock[0]
    from gpu_platform.domain.serving_execution import group_name

    target = adapter.path(g) + "/" + group_name(g["id"])

    def request(method, path, body=None):
        result = original(method, path, body)
        if method == "GET" and path == target:
            api.objects[CLASS]["metadata"]["uid"] = (
                str(uuid4()) if fault == "uid" else pin()["object"]["uid"]
            )
            if fault == "handler":
                api.objects[CLASS]["handler"] = "runc"
        if path == CLASS and fault == "expiry" and sum(p == CLASS for _, p, _ in api.calls) == 2:
            clock[0] += timedelta(days=1)
        return result

    api.request = request
    with pytest.raises(Problem):
        adapter.create(g)
    assert all(method != "POST" for method, *_ in api.calls)


def test_irrelevant_metadata_changes_do_not_make_an_artificial_rv_fence():
    g, api, route = sample()
    adapter = bind(g, api, route)
    api.objects[CLASS]["metadata"].update(resourceVersion="9", labels={"operator-note": "ok"})
    api.objects[CLASS]["overhead"] = {}
    api.objects[CLASS]["scheduling"] = {}
    adapter.create(g)
    assert sum(method == "POST" for method, *_ in api.calls) == 1
    assert sum(path == CLASS for _, path, _ in api.calls) == 2
    assert all("runtimeClassName" in pod for pod in templates(g["compiled_manifest"]))


@pytest.mark.parametrize("fault", [False, True])
def test_placement_resolver_retains_pin_and_rechecks_after_other_io(fault):
    row, profile, api, draft_value, policy = case()
    profile["runtime"]["runtime_class"] = pin()
    api.objects[CLASS] = runtime_class()
    original = api.request
    reads = [0]

    def request(method, path, body=None):
        if path == CLASS:
            reads[0] += 1
            if fault and reads[0] == 2:
                api.objects[CLASS]["handler"] = "runc"
        return original(method, path, body)

    api.request = request
    args = ({profile["runtime"]["cluster_uid"]: api}, profile, row, draft_value, policy)
    if fault:
        with pytest.raises(Problem):
            resolve_placement(*args, clock=lambda: NOW)
    else:
        _, retained, _ = resolve_placement(*args, clock=lambda: NOW)
        assert retained["runtime_class"] == pin()
    assert reads[0] == 2 and all(method == "GET" for method, *_ in api.calls)


def registered(h, c):
    c.profile["runtime"]["runtime_class"] = pin()
    c.api.objects[CLASS] = runtime_class()
    publish(h, c)
    # Restart uses the original immutable registry, not an in-memory file fallback.
    catalog = UserServingCatalog(c.catalog.transports, uow=h.db.uow)
    c.prepare = UserServingPrepareService(h.db.uow, catalog)
    prepare(h, c)
    g = group_row(h, c.row)
    assert g["binding"]["user_runtime"]["runtime_class"] == pin()
    api, route = configured(g, draft(h)["spec"], datetime.now(UTC))
    api.objects[CLASS] = runtime_class()
    transport_identity(api)
    catalog.transports[g["binding"]["cluster_uid"]] = api
    manager = UserServingRouteService(h.db.uow, catalog)
    manager.register(h.operator, c.row["id"], route, 0, "route")
    manager.start(h.token, c.row["id"], 3, "start")
    runtime = RegisteredUserLwsRuntime(h.db.uow, catalog)
    worker = RegisteredUserServingWorker(h.db.uow, runtime, authority=runtime)
    return g, api, worker


def test_durable_registry_worker_restart_and_competition_use_one_original_create(h, registry_case):
    g, api, worker = registered(h, registry_case)
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: worker.once(), range(4)))
    assert results.count(True) == 1
    restarted = RegisteredUserServingWorker(h.db.uow, worker.runtime, authority=worker.runtime)
    assert not restarted.once()
    assert sum(method == "POST" for method, *_ in api.calls) == 1
    assert all(
        pod["runtimeClassName"] == "gpu-platform-scoped"
        for pod in templates(g["compiled_manifest"])
    )
    assert not query(h, "SELECT * FROM control.credit_postings WHERE kind='Charge'")


def test_lost_post_reply_restart_preserves_unknown_without_retry_or_refund(h, registry_case):
    _, api, worker = registered(h, registry_case)
    api.lose_create = True
    assert worker.once()
    assert group_row(h, registry_case.row)["state"] == "Unknown"
    before = query(h, "SELECT id,state FROM control.credit_holds ORDER BY id")
    restarted = RegisteredUserServingWorker(h.db.uow, worker.runtime, authority=worker.runtime)
    assert not restarted.once()
    assert sum(method == "POST" for method, *_ in api.calls) == 1
    assert query(h, "SELECT id,state FROM control.credit_holds ORDER BY id") == before
    assert not query(h, "SELECT * FROM control.credit_postings WHERE kind='Charge'")


def test_bound_runtime_class_never_claims_physical_authority():
    value = runtime_class()
    assert check_runtime_class(pin(), value) is None
    assert not ({"allocation_current", "launch_fenced", "release_verified"} & value.keys())


def test_owned_cleanup_does_not_require_vanished_launch_class(h, registry_case):
    from test_serving_deployments import stop

    _, api, worker = registered(h, registry_case)
    assert worker.once()
    api.objects.pop(CLASS)
    assert stop(h, registry_case.row, revision=4).status_code == 200
    assert worker.once()
    assert group_row(h, registry_case.row)["state"] == "ApiAbsent"
    assert sum(method == "POST" for method, *_ in api.calls) == 1
    assert sum(method == "DELETE" for method, *_ in api.calls) == 1
    assert query(h, "SELECT state FROM control.credit_holds WHERE state='Unknown'")
    assert not query(h, "SELECT * FROM control.credit_postings WHERE kind='Charge'")


def test_changed_class_during_registered_prepare_keeps_original_hold(h, registry_case):
    c = registry_case
    c.profile["runtime"]["runtime_class"] = pin()
    c.api.objects[CLASS] = runtime_class()
    publish(h, c)
    before = query(h, "SELECT id,state FROM control.credit_holds ORDER BY id")
    c.api.objects[CLASS]["handler"] = "runc"
    with pytest.raises(Problem):
        prepare(h, c)
    assert not query(h, "SELECT * FROM control.serving_groups")
    assert query(h, "SELECT id,state FROM control.credit_holds ORDER BY id") == before
    assert all(method == "GET" for method, *_ in c.api.calls)


def test_class_replaced_after_issued_intent_stays_unknown_without_fallback(h, registry_case):
    from gpu_platform.domain.serving_execution import group_name

    g, api, worker = registered(h, registry_case)
    target = UserLwsRuntime.path(g) + "/" + group_name(g["id"])
    original = api.request

    def request(method, path, body=None):
        result = original(method, path, body)
        if method == "GET" and path == target:
            api.objects[CLASS]["metadata"]["uid"] = str(uuid4())
        return result

    api.request = request
    assert worker.once()
    assert group_row(h, registry_case.row)["state"] == "Unknown"
    before = query(h, "SELECT id,state FROM control.credit_holds ORDER BY id")
    restarted = RegisteredUserServingWorker(h.db.uow, worker.runtime, authority=worker.runtime)
    assert not restarted.once()
    assert not any(method == "POST" for method, *_ in api.calls)
    assert query(h, "SELECT id,state FROM control.credit_holds ORDER BY id") == before
    assert not query(h, "SELECT * FROM control.credit_postings WHERE kind='Charge'")
