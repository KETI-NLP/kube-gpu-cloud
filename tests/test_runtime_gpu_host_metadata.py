"""Real local Go enrollment; current central/Pod/host positives TEST only."""

import json
from dataclasses import replace

import pytest
import test_runtime_gpu_host_service as f
from gpu_platform_agent.runtime_gpu_host_metadata import OriginalGPUHostMetadataCurrent
from gpu_platform_agent.runtime_member_graph import OriginalMemberGraph
from gpu_platform_agent.scoped_runtime_guard import validate_current
from gpu_platform_evidence import canonical

target = f.target
elf = f.elf
native_setup = f.native_setup
native_os = f.native_os
head = f.head
handler_setup = f.handler_setup
gpu_setup = f.gpu_setup
image_native = f.image_native
inputs = f.inputs
incoming = f.incoming
genesis = f.genesis
planned = f.planned
oracle = f.oracle
original_go_manager = f.original_go_manager


def enrolled(obj, planned, records):
    obj.start()
    assert f.begin(obj, planned, records) == {"rejected": False}
    reader = obj.assembly.metadata_current
    assert type(reader) is OriginalGPUHostMetadataCurrent
    assert obj.plan.member.factory["current_reader"] is reader
    return reader


def test_original_current_central_and_Pod_without_positive_callback_or_native_grant(planned):
    with f.setup(planned, metadata=True) as (obj, (_, _, records, *_), _, seen):
        reader = enrolled(obj, planned, records)
        old = len(seen["central"].calls)
        current = reader(obj.plan.target, "create")
        assert len(seen["central"].calls) == old + 1
        assert current.permission_current and current.ownership_current
        assert not current.allocation_current and not current.source_current
        assert not current.independent_deadline_current and current.launch_fenced
        assert (
            current.target_sha256 == obj.plan.target.sha256
            and current.scope == obj.plan.target.scope
        )
        with pytest.raises(ValueError):
            validate_current(current, obj.plan.target, launch=True, now=obj.assembly.remote.clock())
        assert not obj.lease.owner.gpu_claims and obj.plan.member.control is None
        assert repr(reader) == "OriginalGPUHostMetadataCurrent()"


@pytest.mark.parametrize("bad", ["permission", "ceiling", "nonce", "template", "lost"])
def test_current_never_reuses_initial_preparation_after_changed_or_lost_central_reply(planned, bad):
    enabled = [False]

    def change(value):
        if not enabled[0]:
            return
        if bad == "permission":
            value["permission_current"] = False
        elif bad == "ceiling":
            value["execution_enabled"] = True
        elif bad == "nonce":
            value["request_sha256"] = "f" * 64
        elif bad == "template":
            value["member"]["lws_uid"] = "22222222-2222-4222-8222-222222222222"
        else:
            raise ValueError("TEST current reply lost, no retry")

    with f.setup(planned, metadata=True, hook=change) as (obj, (_, _, records, *_), _, seen):
        reader = enrolled(obj, planned, records)
        count = len(seen["central"].calls)
        enabled[0] = True
        with pytest.raises(ValueError):
            reader(obj.plan.target, "create")
        assert len(seen["central"].calls) == count + 1
        assert obj.assembly.metadata_current is reader and not obj.lease.owner.gpu_claims
        assert obj.plan.member.control is None


@pytest.mark.parametrize("bad", ["final-target", "equal-target", "start", "state", "kill", "bool"])
def test_native_or_foreign_target_or_operation_denied_before_IO(planned, bad):
    with f.setup(planned, metadata=True) as (obj, (_, _, records, *_), _, seen):
        reader = enrolled(obj, planned, records)
        target, operation = obj.plan.target, "create"
        if bad == "final-target":
            target = replace(target, spec_sha256="a" * 64)
        elif bad == "equal-target":
            target = replace(target)
        else:
            operation = True if bad == "bool" else bad
        count = len(seen["central"].calls)
        with pytest.raises(ValueError):
            reader(target, operation)
        assert len(seen["central"].calls) == count


@pytest.mark.parametrize("bad", ["receipt", "plan", "graph", "reader", "plan-policy"])
def test_original_metadata_identity_drift_denied_before_central_IO(planned, bad):
    with f.setup(planned, metadata=True) as (obj, (_, _, records, *_), _, seen):
        reader = enrolled(obj, planned, records)
        count = len(seen["central"].calls)
        if bad == "receipt":
            obj.plan.receipt = canonical(json.loads(obj.plan.receipt) | {"pod_name": "other-pod"})
        elif bad == "plan":
            reader.plan = object()
        elif bad == "graph":
            reader.graph = object()
        elif bad == "plan-policy":
            obj.plan.source_root = "/TEST/foreign-source-root"
        else:
            obj.assembly.metadata_current = object()
        with pytest.raises(ValueError):
            reader(obj.plan.target, "create")
        assert len(seen["central"].calls) == count


@pytest.mark.parametrize("bad", ["Pod404", "PodUID", "LWSUID", "host"])
def test_live_ownership_or_host_loss_never_becomes_native_return_or_cached_current(planned, bad):
    with f.setup(planned, metadata=True) as (obj, (_, _, records, *_), controls, seen):
        reader = enrolled(obj, planned, records)
        before = len(seen["central"].calls)
        old_request = seen["upstream"].request

        def changed(method, path, body=None):
            result = old_request(method, path, body)
            if (bad == "PodUID" and result["kind"] == "Pod") or (
                bad == "LWSUID" and result["kind"] == "LeaderWorkerSet"
            ):
                result["metadata"]["uid"] = "22222222-2222-4222-8222-222222222222"
            if bad == "Pod404" and result["kind"] == "Pod":
                raise ValueError("TEST Kubernetes404, not physical return")
            return result

        seen["upstream"].request = changed
        if bad == "host":
            controls["live"] = False
        with pytest.raises(ValueError):
            reader(obj.plan.target, "create")
        assert len(seen["central"].calls) == before + (bad != "host")
        assert not obj.lease.owner.gpu_claims and obj.plan.member.control is None


def test_same_worker_restart_same_metadata_reader_receipt_and_fresh_permission(planned):
    with f.setup(planned, metadata=True) as (obj, (_, _, records, *_), _, seen):
        reader = enrolled(obj, planned, records)
        pin = obj.plan.receipt
        count = len(seen["central"].calls)
        obj.stop_worker()
        obj.start()
        with obj.lease.rpc():
            assert obj.plan.install(json.loads(pin))["state"] == "enrolled"
        assert obj.assembly.metadata_current is reader and obj.plan.receipt == pin
        assert len(seen["central"].calls) > count


def test_before_enrollment_reads_actual_graph_without_accepting_or_discovering_CID(target):
    from runtime_member_fixture import member_fixture
    from test_runtime_cri import class_target

    graph, receipt, _, calls = member_fixture(class_target(target))
    graph.before_enrollment(receipt)
    assert calls and not graph.attempted and graph.receipt is graph.receipt_pin is None
    assert type(graph) is OriginalMemberGraph
    graph.accept(receipt)  # Original later enrollment still consumes exactly once.
    assert graph.receipt == canonical(receipt)


@pytest.mark.parametrize("field", ["container_id", "pod_uid", "runtime", "container_name"])
def test_before_enrollment_rejects_foreign_receipt_without_Pod_IO(target, field):
    from runtime_member_fixture import member_fixture
    from test_runtime_cri import class_target

    graph, receipt, _, calls = member_fixture(class_target(target))
    with pytest.raises(ValueError):
        graph.before_enrollment(receipt | {field: "foreign"})
    assert not calls and not graph.attempted and graph.receipt is None
