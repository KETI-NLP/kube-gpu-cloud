"""Shared live/pin graph decoder: CPU map ports, not kernel or authority proof."""

from copy import deepcopy
from types import SimpleNamespace

import pytest
import test_runtime_rm_resource_report as originals
from gpu_platform_agent import runtime_target_trace_pins as m
from gpu_platform_evidence import runtime_target_trace_pins as contract


def retained(graph=None, *, imported=False, exported=False):
    if graph is None:
        graph, _ = originals.graph()
    value = object.__new__(m.RetainedTargetTracePins)
    objects, fds, ports, actions, byfd = [], {}, {}, [], {}
    control = dict(fault=None, count=0)
    scopes = (
        contract.EXPORTED_SCOPES
        if exported
        else contract.IMPORTED_SCOPES
        if imported
        else contract.RESOURCE_SCOPES
    )
    for index, (scope, tr) in enumerate(zip(scopes, graph.traces, strict=True)):
        for j, (role, original) in enumerate(
            (("state", 17), ("counter", 21), ("objects", 19), ("history", 23))
        ):
            name, fd = scope + "/map-" + role, 100 + 10 * index + j
            fds[name] = fd
            objects.append(dict(role=name, object={"TEST": fd}))
            ports[name] = (SimpleNamespace(current=lambda _: actions.append("pin-current")), None)
            byfd[fd] = (tr, original, name)
    value._fds, value._ports = fds, ports
    value.receipt = dict(
        profile=m.EXPORTED if exported else m.IMPORTED if imported else m.RESOURCES,
        declaration=dict(objects=objects),
    )
    value.current = lambda: actions.append("full-current")

    def guard():
        actions.append("current-authority")
        if control["fault"] == "revoked":
            raise ValueError("TEST revoked")

    value._guard = guard

    def read_state(fd, size, **kw):
        actions.append("read-state")
        tr, _, _ = byfd[fd]
        return deepcopy(tr._history()[0])

    def read(fd, key, size):
        actions.append("read-element")
        tr, original, _ = byfd[fd]
        control["count"] += 1
        row = tr._read(original, key, size // 8)
        if control["fault"] == "after-read":
            control["fault"] = "revoked"
        elif control["fault"] == "corrupt" and size == 72:
            return (row[0], 33, *row[2:])
        return row

    def info(fd, role):
        if control["fault"] == "object":
            return {"TEST": 0}
        return {"TEST": fd}

    value.owner = SimpleNamespace(
        _object_info=info,
        _read_state=read_state,
        _read_element=read,
        _next_key=lambda fd, previous: byfd[fd][0]._next_key(previous),
    )
    return value, graph, control, actions


def test_readonly_original_pins_and_live_composite_produce_identical_pointer_free_bytes():
    value, graph, _, actions = retained()
    assert value._resource_snapshot() == graph.sample()
    assert actions[0] == actions[-1] == "full-current"
    assert actions.count("current-authority") > actions.count("read-element")


@pytest.mark.parametrize("fault", ["revoked", "after-read", "object", "corrupt"])
def test_loss_or_map_change_during_read_cannot_return_a_later_success(fault):
    value, _, control, _ = retained()
    control["fault"] = fault
    with pytest.raises(ValueError):
        value._resource_snapshot()


def test_whole_four_scope_history_change_between_snapshots_is_not_a_stable_report():
    value, graph, _, _ = retained()
    original = value.owner._read_state
    reads = []

    def state(fd, size, **kw):
        row = original(fd, size, **kw)
        reads.append(fd)
        if len(reads) == 8:
            # The second full pass retains counter values but changes private
            # creator identity in import history: wire counts alone miss this.
            trace = graph.traces[3]
            read = trace._read

            def changed(fd, key, words):
                r = read(fd, key, words)
                return (*r[:-1], r[-1] + 1) if words == 9 else r

            trace._read = changed
        return row

    value.owner._read_state = state
    with pytest.raises(ValueError):
        value._resource_snapshot()
