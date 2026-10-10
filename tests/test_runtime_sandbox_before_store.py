"""Pre-store original graph/current gates; TLS/central/Pod are explicit TEST.

No actual CRI/native/CNI/GPU authority, physical return or central settlement.
"""

import json
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from copy import deepcopy

import pytest
import test_runtime_cri as cri
import test_runtime_member_graph as graph_f
from gpu_platform_agent.runtime_member_graph import RuntimeMemberError
from gpu_platform_agent.runtime_permission_reader import RuntimePermissionRemote
from gpu_platform_agent.runtime_sandbox_member import (
    OriginalSandboxMemberPreparation,
    SandboxMemberTarget,
    SandboxPreparationError,
)
from runtime_member_fixture import member_fixture

target = cri.target


@pytest.fixture
def fresh(target):
    app = cri.class_target(target)
    member = SandboxMemberTarget(
        app.binding,
        app.group_id,
        app.generation,
        app.rank,
        app.boot_id,
        app.pod_uid,
        app.start_before,
    )
    graph, receipt, objects, calls = member_fixture(member)
    remote = object.__new__(RuntimePermissionRemote)  # TEST central, no positive authority.
    central = []
    held = [0]
    mutex = threading.RLock()

    @contextmanager
    def lease(value):
        assert value is member
        with mutex:
            held[0] += 1
            try:
                yield
            finally:
                held[0] -= 1

    def prepare(value, *, current):
        assert held[0] and value is member
        current()
        central.append(True)
        return graph.prepared

    remote.prepare_member = prepare
    preparation = OriginalSandboxMemberPreparation(
        member, remote, graph.upstream, creation_lease=lease, current=lambda: None
    )
    return preparation, receipt, objects, calls, central


def unchanged(preparation):
    graph = preparation.graph
    assert not graph.attempted and graph.receipt is graph.receipt_pin is None


def test_pending_graph_before_store_needs_no_receipt_CID_or_Ready_and_reuses_later_acceptance(
    fresh,
):
    p, receipt, objects, calls, central = fresh
    before = len(central)
    p.before_store(receipt["pod_name"])
    assert len(central) == before + 2 and calls
    assert graph_f.objects_by_kind(objects, "Pod")["status"] == {"phase": "Pending"}
    unchanged(p)
    p.accept(receipt)
    p.current()
    assert p.graph.attempted and p.graph.receipt is not None
    with pytest.raises(SandboxPreparationError):
        p.before_store(receipt["pod_name"])
    assert p.lost  # Never a fresh second store preparation after accepted CID.


@pytest.mark.parametrize(
    "bad", ["UID", "owner", "image", "runtime", "node", "rank", "namespace", "hostPID"]
)
def test_wrong_actual_member_is_rejected_before_receipt_then_lost_even_if_restored(fresh, bad):
    p, receipt, objects, _, _ = fresh
    saved = deepcopy(objects)
    pod = graph_f.objects_by_kind(objects, "Pod")
    if bad == "UID":
        pod["metadata"]["uid"] = "22222222-2222-4222-8222-222222222222"
    elif bad == "owner":
        pod["metadata"]["ownerReferences"][0]["uid"] = "22222222-2222-4222-8222-222222222222"
    elif bad == "image":
        pod["spec"]["containers"][0]["image"] = "foreign"
    elif bad == "runtime":
        pod["spec"]["runtimeClassName"] = "foreign"
    elif bad == "node":
        pod["spec"]["nodeName"] = "foreign"
    elif bad == "rank":
        pod["metadata"]["labels"]["leaderworkerset.sigs.k8s.io/worker-index"] = "1"
    elif bad == "namespace":
        pod["metadata"]["namespace"] = "foreign"
    else:
        pod["spec"]["hostPID"] = True
    with pytest.raises(SandboxPreparationError):
        p.before_store(receipt["pod_name"])
    assert p.lost
    unchanged(p)
    objects.clear()
    objects.update(saved)
    with pytest.raises(SandboxPreparationError):
        p.before_store(receipt["pod_name"])


@pytest.mark.parametrize("part", ["Pod", "LeaderWorkerSet"])
def test_graph_changed_across_pre_store_IO_consumes_without_synthetic_store(fresh, part):
    p, receipt, _, calls, _ = fresh
    original = p.graph.upstream.request
    matched = []

    def changed(method, path, body=None):
        result = original(method, path, body)
        if result["kind"] == part:
            matched.append(path)
            if len(matched) == 2:
                result["metadata"]["uid"] = "22222222-2222-4222-8222-222222222222"
        return result

    p.graph.upstream.request = changed
    with pytest.raises(SandboxPreparationError):
        p.before_store(receipt["pod_name"])
    assert p.lost and calls
    unchanged(p)


@pytest.mark.parametrize("bad", ["policy", "404", "central", "recovery"])
def test_pre_store_identity_transport_central_and_owned_recovery_never_adopt_fresh_member(
    fresh, bad
):
    p, receipt, _, _, _ = fresh
    if bad == "policy":
        p.graph.upstream.config["namespace_uid"] = "22222222-2222-4222-8222-222222222222"
    elif bad == "404":

        def absent(*_args, **_kwargs):
            raise OSError("TEST original Pod unavailable")

        p.graph.upstream.request = absent
    elif bad == "central":

        def revoked(*_args, **_kwargs):
            raise OSError("TEST current permission withdrawn")

        p.remote.prepare_member = revoked
    else:
        p.recovery_only = True
    with pytest.raises(SandboxPreparationError):
        p.before_store(receipt["pod_name"])
    assert p.lost
    unchanged(p)


def test_32_pre_store_queries_share_original_lease_without_a_store_binding(fresh):
    p, receipt, _, _, central = fresh
    before = len(central)
    with ThreadPoolExecutor(max_workers=32) as workers:
        result = list(workers.map(lambda _: p.before_store(receipt["pod_name"]), range(32)))
    assert len(result) == 32 and all(type(raw) is bytes for raw in result)
    assert all(json.loads(raw)["metadata"]["uid"] == p.target.pod_uid for raw in result)
    assert len(set(result)) == 1 and len(central) == before + 64
    assert not p.lost
    unchanged(p)


def test_graph_pre_store_rejects_legacy_application_target_and_bad_name_without_receipt(
    fresh, target
):
    p, _, _, _, _ = fresh
    for value in ["../foreign", None]:
        with pytest.raises(RuntimeMemberError):
            p.graph.before_store(value)
    p.graph.target = cri.class_target(target)
    with pytest.raises(RuntimeMemberError):
        p.graph.before_store("original-pod")
    unchanged(p)
