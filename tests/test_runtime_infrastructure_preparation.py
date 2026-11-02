"""Original preparation lifecycle TEST; fixtures are not GPU custody/authority."""

import ast
import inspect
import os
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_gpu_infrastructure as infrastructure
from gpu_platform_agent import systemd_private_manager as systemd
from gpu_platform_evidence import canonical
from gpu_platform_evidence.allocation_lifecycle import NodeScope
from test_runtime_gpu_infrastructure import original as original

from scripts import runtime_original_native_frame as native


def prepare_environment(original):
    s = original
    s.manager.plan = SimpleNamespace(scope=s.owner.scope)
    s.manager.channel, s.manager.peer = object(), object()
    return s


def test_same_original_handles_current_32_readers_and_close_without_owner_binding(original):
    s = prepare_environment(original)
    raw = deepcopy(s.raw)
    prepared = native.InfrastructureProcessPreparation(raw, s.owner.scope, s.manager)
    raw["participants"].clear()
    assert len(prepared.handles) == 3
    handles = prepared.handles
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert list(pool.map(lambda _: prepared.current(), range(32))) == [None] * 32
    assert prepared.handles is handles
    assert s.owner.gpu_infrastructure is s.held and s.owner.gpu_boundary_installer is None
    assert not any(hasattr(prepared, name) for name in ("owner", "policy", "permits_FD", "bind"))
    before = list(s.state["closed"])
    prepared.close()
    assert len(s.state["closed"]) == len(before) + 6
    prepared.close()
    assert len(s.state["closed"]) == len(before) + 6
    with pytest.raises(ValueError):
        prepared.current()
    assert not any(kind == "manager" for kind, _ in s.state["closed"])


@pytest.mark.parametrize("operation", ["current", "close"])
def test_actual_fork_cannot_adopt_or_close_parent_preparation(original, operation):
    s = prepare_environment(original)
    prepared = native.InfrastructureProcessPreparation(s.raw, s.owner.scope, s.manager)
    reader, writer = os.pipe()
    child = os.fork()
    if child == 0:
        os.close(reader)
        try:
            getattr(prepared, operation)()
        except ValueError:
            os.write(writer, b"rejected")
        finally:
            os._exit(0)
    os.close(writer)
    try:
        assert os.read(reader, 16) == b"rejected"
        assert os.waitpid(child, 0)[1] == 0
        prepared.current()
        assert not prepared.closed and s.owner.gpu_infrastructure is s.held
    finally:
        os.close(reader)
        prepared.close()


@pytest.mark.parametrize(
    "fault", ["scope", "manager_type", "recovery", "manager_scope", "init", "oversized"]
)
def test_invalid_scope_or_original_manager_rejected_before_opening_handles(original, fault):
    s = prepare_environment(original)
    raw = deepcopy(s.raw)
    scope, manager = s.owner.scope, s.manager
    if fault == "scope":
        scope = NodeScope(scope.cluster_uid, scope.node_uid, "99999999-9999-4999-8999-999999999999")
    elif fault == "manager_type":
        manager = SimpleNamespace()
    elif fault == "recovery":
        manager.recovery = True
    elif fault == "manager_scope":
        manager.plan.scope = None
    elif fault == "init":
        manager.policy.original.pid = 2
    else:
        raw["participants"][0]["binding"]["image_id"] = (
            "registry.invalid/" + "a" * 65536 + "@sha256:" + "f" * 64
        )
    before = list(s.state["closed"])
    with pytest.raises(ValueError):
        native.InfrastructureProcessPreparation(raw, scope, manager)
    assert s.state["closed"] == before


@pytest.mark.parametrize(
    "fault",
    [
        "peer",
        "process_dead",
        "process_replaced",
        "cgroup_replaced",
        "unit_invocation",
        "unit_PID",
        "unit_state",
        "channel",
        "bus",
        "namespace",
        "declaration",
    ],
)
def test_current_loss_never_reopens_replaces_or_adopts_handles(original, monkeypatch, fault):
    s = prepare_environment(original)
    prepared = native.InfrastructureProcessPreparation(s.raw, s.owner.scope, s.manager)
    handles = prepared.handles
    member = s.raw["participants"][0]
    if fault == "peer":
        s.state["peer"] = False
    elif fault == "process_dead":
        s.state["live"] = False
    elif fault == "process_replaced":
        pid = member["process"]["pid"]
        s.state["processes"][pid] = replace(s.state["processes"][pid], start_ticks=999)
    elif fault == "cgroup_replaced":
        group = member["process"]["cgroup"]
        s.state["groups"][group] = replace(s.state["groups"][group], inode=999)
    elif fault == "unit_invocation":
        s.state["unit"]["InvocationID"] = [0] * 16
    elif fault == "unit_PID":
        s.state["unit"]["MainPID"] += 1
    elif fault == "unit_state":
        s.state["unit"]["ActiveState"] = "inactive"
    elif fault == "channel":
        s.manager.channel = object()
    elif fault == "bus":
        s.manager.bus = object()
    elif fault == "namespace":
        monkeypatch.setattr(systemd, "thread_namespaces", lambda: ((9, 9), (8, 8), (7, 7)))
    else:
        value = deepcopy(s.raw)
        value["participants"] = value["participants"][:1]
        prepared.raw = canonical(value)
    before = list(s.state["calls"])
    with pytest.raises(ValueError):
        prepared.current()
    assert prepared.handles is handles
    assert not any(
        call[1] in {"StartTransientUnit", "StopUnit"} for call in s.state["calls"][len(before) :]
    )
    prepared.close()
    assert s.owner.gpu_infrastructure is s.held


@pytest.mark.parametrize("point", ["process", "cgroup", "manager_IO"])
def test_partial_failure_closes_only_new_read_only_handles(original, monkeypatch, point):
    s = prepare_environment(original)
    process_init = infrastructure.InfrastructureKernelProcessHandle.__init__
    group_init = infrastructure.CgroupHandle.__init__
    count = 0

    def process(self, identity):
        nonlocal count
        count += 1
        if point == "process" and count == 2:
            raise RuntimeError("TEST read failure")
        process_init(self, identity)

    def group(self, path, identity):
        if point == "cgroup" and count == 2:
            raise RuntimeError("TEST cgroup failure")
        group_init(self, path, identity)

    monkeypatch.setattr(infrastructure.InfrastructureKernelProcessHandle, "__init__", process)
    monkeypatch.setattr(infrastructure.CgroupHandle, "__init__", group)
    if point == "manager_IO":
        s.state["hook"] = lambda: s.state.update(live=False)
    before = len(s.state["closed"])
    with pytest.raises(ValueError if point == "manager_IO" else RuntimeError):
        native.InfrastructureProcessPreparation(s.raw, s.owner.scope, s.manager)
    closed = s.state["closed"][before:]
    assert len(closed) == {"process": 2, "cgroup": 3, "manager_IO": 6}[point]
    assert not any(kind == "manager" for kind, _ in closed)
    assert s.owner.gpu_infrastructure is s.held and s.owner.gpu_boundary_installer is None


@pytest.mark.parametrize("kind", ["process", "group"])
def test_close_failure_still_attempts_every_own_handle_once_without_manager_stop(
    original, monkeypatch, kind
):
    s = prepare_environment(original)
    prepared = native.InfrastructureProcessPreparation(s.raw, s.owner.scope, s.manager)
    target = prepared.handles[0][1 if kind == "process" else 2]
    held_type = type(target)
    close = held_type.close

    def failing(self):
        close(self)
        if self is target:
            raise OSError("TEST close failure")

    monkeypatch.setattr(held_type, "close", failing)
    before = len(s.state["closed"])
    with pytest.raises(OSError):
        prepared.close()
    assert len(s.state["closed"]) == before + 6
    prepared.close()
    assert len(s.state["closed"]) == before + 6
    assert s.owner.gpu_infrastructure is s.held


def test_original_native_prepares_before_ready_reserve_and_rechecks_poll_bind_without_cleanup_gate():
    tree = ast.parse(inspect.getsource(native._main))
    calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)]
    prepared = next(
        node
        for node in calls
        if isinstance(node.func, ast.Name) and node.func.id == "InfrastructureProcessPreparation"
    )
    journal = next(
        node
        for node in calls
        if isinstance(node.func, ast.Subscript)
        and isinstance(node.func.slice, ast.Constant)
        and node.func.slice.value == "FirstBootstrapJournal"
    )
    assert prepared.lineno < journal.lineno
    refreshes = [
        node
        for node in calls
        if isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "infrastructure_preparation"
        and node.func.attr == "current"
    ]
    assert len(refreshes) == 3
    closes = [
        node
        for node in calls
        if isinstance(node.func, ast.Attribute)
        and node.func.attr == "callback"
        and node.args
        and isinstance(node.args[0], ast.Attribute)
        and isinstance(node.args[0].value, ast.Name)
        and node.args[0].value.id == "infrastructure_preparation"
    ]
    assert len(closes) == 1 and closes[0].args[0].attr == "close"
