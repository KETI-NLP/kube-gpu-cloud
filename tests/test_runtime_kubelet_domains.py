"""Actual original resolver/classes; signed binding/custody/rights are TEST."""

import base64
import os
import threading
from pathlib import Path

import pytest
import test_runtime_kubelet_owned as originals
import test_runtime_kubelet_queries as queries
import test_runtime_sandbox_image as images
from gpu_platform_agent import runtime_kubelet_domains as domains
from gpu_platform_agent.runtime_gpu_host_execution import OriginalGPUHostExecution, _target
from gpu_platform_evidence.runtime_cri_wire import message

target = queries.target
declaration = queries.declaration
original_nodes = originals.original_nodes
bridge_binary = originals.bridge_binary
pipeline = originals.pipeline
coordinator = originals.coordinator
daemon = originals.daemon
retained = originals.retained
R = "/runtime.v1.RuntimeService/"
IMAGE = "/runtime.v1.ImageService/"


@pytest.fixture
def frame(original_nodes, declaration):
    obj = object.__new__(OriginalGPUHostExecution)
    obj.pid, obj.lock, obj.value = os.getpid(), threading.Lock(), declaration
    obj.runtime, obj.remote = original_nodes.runtime, original_nodes.remote
    obj.target = _target(declaration)
    for name in ("sandbox", "gpu"):
        service = getattr(original_nodes, name)
        t = service.plan.member.target
        t.scope, t.binding, t.group_id = obj.target.scope, obj.target.binding, obj.target.group_id
        t.generation, t.rank, t.member.group_id = (
            obj.target.generation,
            obj.target.rank,
            obj.target.group_id,
        )
        t.member.generation, t.member.rank = obj.target.generation, obj.target.rank
        setattr(obj, name, service)
    obj.sandbox_target, obj.created_id = (
        None,
        None,
    )  # Simulate lost replies, not missing signed nodes.
    obj._local = lambda: None  # TEST installed frame input/resource guard only.
    obj.sandbox_image = obj.application_image = None
    return obj


def test_signed_original_members_reserve_ID_even_without_confirmed_RPC_reply(frame):
    assert domains.classify(frame, R + "StopContainer", b"\x0a\x40" + b"2" * 64).kind == "scoped"
    assert frame.sandbox_target is frame.created_id is None
    assert domains.classify(frame, R + "Version", b"").kind == "primary"


@pytest.mark.parametrize("name", ["sandbox", "gpu"])
def test_consumed_enrollment_without_its_original_node_is_unknown_not_primary(frame, name):
    plan = getattr(frame, name).plan
    plan.member = None
    with pytest.raises(ValueError):
        domains.classify(frame, R + "Version", b"")


@pytest.mark.parametrize(
    "change", ["binding", "generation", "confirmed-id", "creator", "source-node"]
)
def test_replaced_original_graph_or_confirmed_id_never_causes_primary_fallback(frame, change):
    if change == "binding":
        frame.gpu.plan.member.target.binding = object()
    elif change == "generation":
        frame.gpu.plan.member.target.generation += 1
    elif change == "confirmed-id":
        frame.created_id = "f" * 64
    elif change == "creator":
        frame.gpu.plan.member.creator = object()
    else:
        frame.gpu.plan.member.control.first.node = object()
    with pytest.raises(ValueError):
        domains.classify(frame, R + "StopContainer", b"\x0a\x40" + b"2" * 64)


def test_graph_changed_between_parse_and_return_rejects_without_rebasing(frame, monkeypatch):
    select = domains.select

    def raced(*args):
        result = select(*args)
        frame.gpu.plan.member.target.container_id = "f" * 64
        return result

    monkeypatch.setattr(domains, "select", raced)
    with pytest.raises(ValueError):
        domains.classify(frame, R + "ContainerStatus", b"\x0a\x40" + b"2" * 64)


def test_immutable_verified_image_ID_reserved_after_archive_disappears_without_new_grant(
    frame, tmp_path
):
    root = tmp_path / "image"
    root.mkdir(mode=0o700)
    image = images.approved(root)
    frame.sandbox_image = frame.application_image = image
    frame.value["sandbox"]["reference"] = image.reference
    rpc = frame.value["rpc"]
    create = message("CreateContainerRequest").FromString(
        base64.b64decode(rpc["create_template_base64"])
    )
    create.config.image.image = image.reference
    rpc["create_template_base64"] = base64.b64encode(
        create.SerializeToString(deterministic=True)
    ).decode()
    q = message("ImageStatusRequest")()
    q.image.image = "sha256:" + image.config_sha256
    raw = q.SerializeToString(deterministic=True)
    Path(image.archive).unlink()  # TEST-only archive; metadata does not recreate content/authority.
    assert domains.classify(frame, IMAGE + "ImageStatus", raw).kind == "scoped"
    with pytest.raises(ValueError):
        image.current()


def test_worker_restart_same_original_graph_does_not_add_identity_or_erase_unknown(frame):
    scope, original = domains.snapshot(frame)
    assert domains.classify(frame, R + "ContainerStatus", b"\x0a\x40" + b"2" * 64).kind == "scoped"
    assert domains.snapshot(frame) == (scope, original)
    assert frame.sandbox_target is frame.created_id is None


def test_inherited_pid_or_foreign_frame_rejected_before_lock(frame):
    frame.pid += 1
    with pytest.raises(ValueError):
        domains.classify(frame, R + "Version", b"")
    with pytest.raises(ValueError):
        domains.classify(object(), R + "Version", b"")


@pytest.mark.parametrize("method", originals.owned.METHODS)
def test_selected_scoped_cleanup_same_original_local_ingress_and_fresh_owned_not_new_admission(
    retained, monkeypatch, method
):
    ingress, frame, _, state, calls, permission_checks, original = retained
    monkeypatch.setattr(
        domains, "members", lambda _: original
    )  # TEST signed ports, real kernel/IO.
    frame.source.current = lambda: (_ for _ in ()).throw(ValueError("TEST-source-revoked"))
    raw = originals.request(method)
    assert ingress.classify(method, raw).kind == "scoped" and not calls
    assert ingress.dispatch_selected(method, raw) == b""
    assert calls == [(method, raw)] and permission_checks and frame.retiring
    assert frame.status()["settlement_authorized"] is False


@pytest.mark.parametrize(
    "change", ["permission", "ownership", "foreign", "merge", "unsupported", "short-id"]
)
def test_selected_route_never_bypasses_denial_or_unimplemented_with_primary_fallback(
    retained, monkeypatch, change
):
    ingress, _, _, state, calls, _, original = retained
    monkeypatch.setattr(domains, "members", lambda _: original)
    method = R + "StopContainer"
    raw = originals.request(method)
    if change in {"permission", "ownership"}:
        state[change] = False
    elif change == "foreign":
        raw = originals.request(method, cid="f" * 64)
    elif change == "merge":
        method, raw = R + "ListContainers", b""
    elif change == "short-id":
        raw = b"\x0a\x08" + b"2" * 8
        assert ingress.classify(method, raw).kind == "scoped"
    else:
        method = R + "Exec"
        raw = b"\x0a\x40" + b"2" * 64
    with pytest.raises(ValueError):
        ingress.dispatch_selected(method, raw)
    assert not calls


def test_lost_original_peer_after_classification_never_dispatches_on_replacement(
    retained, monkeypatch
):
    ingress, _, _, _, calls, _, original = retained
    monkeypatch.setattr(domains, "members", lambda _: original)
    select = domains.select

    def lost(*args):
        result = select(*args)
        ingress.closed = True
        return result

    monkeypatch.setattr(domains, "select", lost)
    method = R + "StopContainer"
    with pytest.raises(ValueError):
        ingress.dispatch_selected(method, originals.request(method))
    assert not calls
    ingress.closed = False  # Only this fixture's metadata drain; not production re-enrollment.
