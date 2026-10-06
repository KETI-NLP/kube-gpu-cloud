"""Production private-manager adapter; PID1/units are explicit TEST doubles.

Real local ELF/codec/FDs, never actual parent installation or GPU authority.
"""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest
from gpu_platform_agent import systemd_private_manager as m
from gpu_platform_agent.runtime_deadline_gate import RuntimeDeadlineError, RuntimeDeadlineGate
from gpu_platform_agent.systemd_deadline import DeadlineError, SystemdDeadlineReader
from gpu_platform_evidence.runtime_allocation import INTENT
from test_systemd_private_manager import case as case
from test_systemd_private_manager import installed as installed
from test_systemd_private_manager import target as target
from test_workload_compiler import NOW


@pytest.fixture
def managed(installed):
    s = installed
    old = s.plan
    s.plan = replace(
        old, target=replace(old.target, allocation_binding_profile=INTENT), gpu_managed=True
    )
    # Explicit TEST unit metadata. Production code does not synthesize units.
    for before, after in zip(
        (old.service, old.timer, old.stop_service),
        (s.plan.service, s.plan.timer, s.plan.stop_service),
        strict=True,
    ):
        path = s.paths.pop(before)
        s.paths[after] = path
        s.values[path, "Unit", "Id"]["data"] = after
    s.values[s.root_path, "Service", "ControlGroup"]["data"] = s.plan.anchor_group
    s.values[s.root_path, "Service", "Slice"] = {
        "type": "s",
        "data": s.plan.anchor_group.split("/")[-2],
    }
    s.values[s.helper_path, "Service", "ExecStart"]["data"][0][1] = s.plan.stop_command
    s.values[s.timer_path, "Timer", "Unit"]["data"] = s.plan.stop_service
    path = "/org/freedesktop/systemd1/unit/GPUparentTEST"
    s.paths[s.plan.parent_unit] = path
    s.parent_path = path
    for iface, prop, signature, value in [
        ("Unit", "Id", "s", s.plan.parent_unit),
        ("Unit", "InvocationID", "ay", [4] * 16),
        ("Unit", "ActiveState", "s", "active"),
        ("Unit", "SubState", "s", "active"),
        ("Slice", "ControlGroup", "s", s.plan.anchor_group.rsplit("/", 1)[0]),
    ]:
        s.values[path, iface, prop] = {"type": signature, "data": value}
    return s


def test_managed_GPU_inspection_uses_production_private_PID1_port(managed):
    s = managed
    with m.PrivateSystemdManager(s.plan, s.policy) as manager:
        reader = manager.reader()
        assert type(reader) is SystemdDeadlineReader and reader.run is manager
        result = reader.inspect("01" * 16, "02" * 16, now=NOW)
        assert result["native_metadata_matches"]
        assert not result["allocation_authority_verified"]
        assert "gpu_parent_metadata" not in result  # Existing deadline wire stays closed/unchanged.
        assert reader.gpu_parent_current("04" * 16)["invocation"] == "04" * 16
        assert s.unit_calls == []


def test_retained_parent_invocation_readback_reopens_without_install_or_adoption(managed):
    s = managed
    results = []
    for _ in range(2):
        with m.PrivateSystemdManager(s.plan, s.policy) as manager:
            result = manager.reader().gpu_parent_current("04" * 16)
            assert result["unit"] == s.plan.parent_unit
            assert result["cgroup"] == s.plan.anchor_group.rsplit("/", 1)[0]
            assert result["native_metadata_matches"]
            assert all(result[k] is False for k in result if k.endswith(("verified", "authorized")))
            results.append(result)
        assert manager.bus is manager.peer is manager.channel is None
    assert results[0] == results[1] and s.unit_calls == []


def test_existing_closed_deadline_gate_composes_with_GPU_private_port_without_new_grant(managed):
    s = managed
    with m.PrivateSystemdManager(s.plan, s.policy) as manager:
        gate = RuntimeDeadlineGate(
            manager.reader(),
            service_invocation="01" * 16,
            timer_invocation="02" * 16,
            clock=lambda: NOW,
        )
        result = gate.inspect(s.plan.target)
        assert result["native_metadata_matches"] and result["production_OS_timer_metadata_current"]
        assert all(result[k] is False for k in result if k.endswith(("verified", "authorized")))
        s.values[s.parent_path, "Unit", "ActiveState"]["data"] = "inactive"
        with pytest.raises(RuntimeDeadlineError):
            gate.inspect(s.plan.target)
    assert s.unit_calls == []


def test_boot_change_rejects_parent_without_unit_queries(managed):
    s = managed
    with m.PrivateSystemdManager(s.plan, s.policy) as manager:
        reader = manager.reader()
        reader.boot = lambda: "aaaaaaaa-aaaa-4aaa-aaaa-aaaaaaaaaaaa"
        with pytest.raises(DeadlineError):
            reader.gpu_parent_current("04" * 16)
        assert s.state["calls"] == []


@pytest.mark.parametrize("kind", ["alias", "changed"])
def test_parent_object_path_alias_or_replacement_cannot_rebase_pinned_manager(managed, kind):
    s = managed
    with m.PrivateSystemdManager(s.plan, s.policy) as manager:
        reader = manager.reader()
        if kind == "alias":
            reader._path(s.plan.service)
            s.paths[s.plan.parent_unit] = s.root_path
        else:
            reader.gpu_parent_current("04" * 16)
            s.paths[s.plan.parent_unit] = "/org/freedesktop/systemd1/unit/changedParentTEST"
        with pytest.raises(DeadlineError):
            reader.gpu_parent_current("04" * 16)
        assert manager.bus is None and len(s.state["sockets"]) == 1
    assert s.unit_calls == []


@pytest.mark.parametrize("invocation", [None, True, 4, "", "0" * 32, "04" * 15, "AA" * 16])
def test_invalid_retained_invocation_is_rejected_before_any_unit_IO(managed, invocation):
    s = managed
    with m.PrivateSystemdManager(s.plan, s.policy) as manager:
        with pytest.raises(DeadlineError):
            manager.reader().gpu_parent_current(invocation)
        assert s.state["calls"] == []


@pytest.mark.parametrize(
    "iface,prop,value",
    [
        ("Unit", "Id", "system.slice"),
        ("Unit", "InvocationID", [0] * 16),
        ("Unit", "InvocationID", [5] * 16),
        ("Unit", "InvocationID", [4] * 17),
        ("Unit", "ActiveState", "inactive"),
        ("Unit", "SubState", "dead"),
        ("Slice", "ControlGroup", "/system.slice"),
        ("Slice", "ControlGroup", "/system.slice/foreign.slice"),
        ("Slice", "ControlGroup", "/user.slice/foreign.slice"),
    ],
)
def test_wrong_or_absent_parent_metadata_cannot_satisfy_GPU_deadline(managed, iface, prop, value):
    s = managed
    s.values[s.parent_path, iface, prop]["data"] = value
    with m.PrivateSystemdManager(s.plan, s.policy) as manager:
        with pytest.raises(DeadlineError):
            if prop == "InvocationID" and value == [5] * 16:
                manager.reader().gpu_parent_current("04" * 16)
            else:
                manager.reader().inspect("01" * 16, "02" * 16, now=NOW)
    assert s.unit_calls == []


@pytest.mark.parametrize("prop", ["Id", "ActiveState", "SubState", "ControlGroup"])
def test_property_type_error_discards_reply_and_never_reconnects(managed, prop):
    s = managed
    iface = "Slice" if prop == "ControlGroup" else "Unit"
    s.values[s.parent_path, iface, prop] = {"type": "b", "data": True}
    with m.PrivateSystemdManager(s.plan, s.policy) as manager:
        reader = manager.reader()
        with pytest.raises(DeadlineError):
            reader.gpu_parent_current("04" * 16)
        assert manager.bus is None and len(s.state["sockets"]) == 1
    assert s.unit_calls == []


def test_authenticated_missing_parent_does_not_load_start_rebase_or_release(managed, monkeypatch):
    s = managed
    with m.PrivateSystemdManager(s.plan, s.policy) as manager:
        original = manager.bus.call

        def absent(path, interface, method, arguments, signature, *, variant):
            if method == "GetUnit" and arguments == [s.plan.parent_unit]:
                raise m._MissingUnit()
            return original(path, interface, method, arguments, signature, variant=variant)

        monkeypatch.setattr(manager.bus, "call", absent)
        reader = manager.reader()
        with pytest.raises(DeadlineError):
            reader.gpu_parent_current("04" * 16)
        assert reader.identity(s.plan.service) == "01" * 16
        assert s.plan.parent_unit not in manager.paths
        assert len(s.state["sockets"]) == 1 and s.unit_calls == []


@pytest.mark.parametrize("prop", ["InvocationID", "ActiveState", "SubState", "ControlGroup"])
def test_change_between_parent_reads_is_rejected(managed, prop):
    s = managed
    iface = "Slice" if prop == "ControlGroup" else "Unit"
    altered = {
        "InvocationID": [5] * 16,
        "ActiveState": "inactive",
        "SubState": "dead",
        "ControlGroup": "/foreign",
    }

    def change():
        call = s.state["calls"][-1]
        if call[0] == s.parent_path and call[3] == [m.IFACE + "Slice", "ControlGroup"]:
            s.values[s.parent_path, iface, prop]["data"] = altered[prop]

    s.state["hooks"][0] = change
    with m.PrivateSystemdManager(s.plan, s.policy) as manager:
        with pytest.raises(DeadlineError):
            manager.reader().gpu_parent_current("04" * 16)
    assert s.unit_calls == []


def test_parent_replacement_during_anchor_inspection_is_rejected_by_final_read(managed):
    s = managed

    def change():
        call = s.state["calls"][-1]
        if call[0] == s.root_path and call[3] == [m.IFACE + "Service", "ExecStart"]:
            s.values[s.parent_path, "Unit", "InvocationID"]["data"] = [5] * 16

    s.state["hooks"][0] = change
    with m.PrivateSystemdManager(s.plan, s.policy) as manager:
        with pytest.raises(DeadlineError):
            manager.reader().inspect("01" * 16, "02" * 16, now=NOW)
    assert s.unit_calls == []


def test_restart_never_adopts_changed_parent_as_retained_original(managed):
    s = managed
    with m.PrivateSystemdManager(s.plan, s.policy) as manager:
        manager.reader().gpu_parent_current("04" * 16)
    s.values[s.parent_path, "Unit", "InvocationID"]["data"] = [5] * 16
    with m.PrivateSystemdManager(s.plan, s.policy) as manager:
        with pytest.raises(DeadlineError):
            manager.reader().gpu_parent_current("04" * 16)
    assert s.unit_calls == []


def test_original_manager_replacement_during_parent_reply_discards_it(managed):
    s = managed
    with m.PrivateSystemdManager(s.plan, s.policy) as manager:
        reader = manager.reader()
        s.state["hooks"][0] = lambda: s.state.update(peer=replace(s.original, start_ticks=101))
        with pytest.raises(DeadlineError):
            reader.gpu_parent_current("04" * 16)
        assert manager.paths == {} and manager.bus is None
        assert len(s.state["calls"]) == len(s.state["sockets"]) == 1


def test_concurrent_parent_readback_preserves_same_private_stream_and_no_effect(managed):
    s = managed
    with m.PrivateSystemdManager(s.plan, s.policy) as manager:
        reader = manager.reader()
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: reader.gpu_parent_current("04" * 16), range(32)))
        assert results == [results[0]] * 32
        assert len(s.state["sockets"]) == 1 and s.unit_calls == []


@pytest.mark.parametrize(
    "which",
    ["parent-service", "parent-property", "helper-Slice", "timer-Slice", "anchor-Slice-interface"],
)
def test_GPU_port_does_not_broaden_foreign_interfaces_or_helper_properties(managed, which):
    s = managed
    with m.PrivateSystemdManager(s.plan, s.policy) as manager:
        reader = manager.reader()
        names = {"helper-Slice": s.plan.stop_service, "timer-Slice": s.plan.timer}
        path = reader._path(names.get(which, s.plan.parent_unit))
        iface, prop = m.IFACE + "Service", "Slice"
        if which == "parent-service":
            prop = "MainPID"
        if which == "parent-property":
            iface, prop = m.IFACE + "Slice", "CPUAccounting"
        if which == "anchor-Slice-interface":
            path = reader._path(s.plan.service)
            iface, prop = m.IFACE + "Slice", "ControlGroup"
        count = len(s.state["calls"])
        with pytest.raises(m.PrivateManagerError):
            manager([*reader.args, "get-property", m.DEST, path, iface, prop])
        assert len(s.state["calls"]) == count


@pytest.mark.parametrize("name", ["system.slice", "user.slice", "foreign.slice"])
def test_GPU_port_rejects_unbound_parent_names_before_IO(managed, name):
    s = managed
    with m.PrivateSystemdManager(s.plan, s.policy) as manager:
        reader = manager.reader()
        with pytest.raises(m.PrivateManagerError):
            reader._path(name)
        assert s.state["calls"] == []


@pytest.mark.parametrize("kind", ["parent-read", "anchor-Slice", "parent-lookup"])
def test_CPU_port_surface_and_readback_are_not_implicitly_promoted(installed, kind):
    s = installed
    with m.PrivateSystemdManager(s.plan, s.policy) as manager:
        reader = manager.reader()
        if kind == "parent-read":
            with pytest.raises(DeadlineError):
                reader.gpu_parent_current("04" * 16)
            assert s.state["calls"] == []
            assert "gpu_parent_metadata" not in reader.inspect("01" * 16, "02" * 16, now=NOW)
        elif kind == "parent-lookup":
            with pytest.raises(m.PrivateManagerError):
                reader._path("system.slice")
            assert s.state["calls"] == []
        else:
            path = reader._path(s.plan.service)
            count = len(s.state["calls"])
            with pytest.raises(m.PrivateManagerError):
                reader._get(path, "Service", "Slice", "s")
            assert len(s.state["calls"]) == count
