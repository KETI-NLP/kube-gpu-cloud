"""Closed new factory, pinned old context bytes and explicit 43-link contract."""

from copy import deepcopy
from io import StringIO

import pytest
from gpu_platform_agent import rm_dispatch_windows as windows
from gpu_platform_agent import rm_firmware_control_capture as capture
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_agent.rm_client_context_capture import _ClientContextNative
from gpu_platform_agent.rm_history_actor_port import _HistoryPort
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_joint_history_transport import coverage
from test_rm_task_page_origins import tracescope


def empty_capture(monkeypatch, cls=capture._FirmwareControlCapture):
    class Graph:
        def __init__(self, current, scope, *, compact):
            assert compact is True
            self.native = object()

    monkeypatch.setattr(capture._FirmwareControlCapture, "_graph_type", lambda self: Graph)
    return cls(lambda: None, object())


def test_explicit_original_factory_not_a_new_source_or_automatic_fallback():
    value = object.__new__(history.OriginalRMHistoryCapture)
    value.MODE = wire.FIRMWARE_CONTROL_MODE
    assert value._trace_factory() is capture._FirmwareControlCapture
    assert value._trace_types() == {capture._FirmwareControlCapture, _HistoryPort}
    assert history.PROFILES[history.FIRMWARE_CONTROL_PROFILE] == wire.FIRMWARE_CONTROL_MODE
    value.MODE = wire.CLIENT_CONTEXT_MODE
    assert value._trace_factory() is not capture._FirmwareControlCapture
    assert (
        capture._FirmwareNative.ACTIVE_RECORD_BYTES
        == _ClientContextNative.ACTIVE_RECORD_BYTES
        == 128
    )
    assert capture._FirmwareTrace.THREAD_VALUE_BYTES == 32


@pytest.mark.parametrize("fault", ["missing", "order", "duplicate", "program", "regressed", "kind"])
def test_two_RPC_links_currentness_order_identity_and_both_miss_counters_are_required(fault):
    rows = coverage(wire.FIRMWARE_CONTROL_MODE)
    prior = deepcopy(rows)
    wire.links(rows, prior, mode=wire.FIRMWARE_CONTROL_MODE)
    if fault == "missing":
        rows.pop()
    elif fault == "order":
        rows[41], rows[42] = rows[42], rows[41]
    elif fault == "duplicate":
        rows[42]["link_id"] = rows[41]["link_id"]
    elif fault == "program":
        rows[42]["program_id"] += 1
    elif fault == "regressed":
        prior[42]["BPF_recursion_missed"] = 1
    else:
        del rows[42]["kind"]
    with pytest.raises(ValueError):
        wire.links(rows, prior, mode=wire.FIRMWARE_CONTROL_MODE)


@pytest.mark.parametrize("fault", ["client-context-required", "not-bool"])
def test_new_descriptor_branch_cannot_be_enabled_on_a_legacy_window(fault):
    scope = tracescope()
    with pytest.raises(ValueError):
        windows.instructions(
            17,
            18,
            19,
            scope,
            "call-entry",
            _firmware_control=True if fault == "client-context-required" else 1,
        )


@pytest.mark.parametrize(
    "listing",
    [
        "",
        "rpcRmApiControl_GSP [other]\n",
        "rpcRmApiControl_GSP\n",
        "rpcRmApiControl_GSP [nvidia]\nrpcRmApiControl_GSP [nvidia]\n",
        "x" * 4096,
    ],
)
def test_unavailable_target_rejected_before_any_inherited_hook_effects(monkeypatch, listing):
    value = empty_capture(monkeypatch)
    effects = []
    monkeypatch.setattr(capture.Path, "open", lambda self: StringIO(listing))
    monkeypatch.setattr(
        capture._ClientContextCapture, "__enter__", lambda self: effects.append("inherited")
    )
    monkeypatch.setattr(
        capture._FirmwareControlCapture, "close", lambda self: effects.append("closed")
    )
    with pytest.raises(ValueError):
        value.__enter__()
    assert effects == ["closed"]


def test_exact_module_and_freshness_are_required_for_pre_effect_availability(monkeypatch):
    monkeypatch.setattr(
        capture.Path,
        "open",
        lambda self: StringIO("other [nvidia]\nrpcRmApiControl_GSP [nvidia]\n"),
    )
    calls = []
    capture._available(lambda: calls.append(1))
    assert calls == [1, 1]
    responses = iter((None, "changed"))
    with pytest.raises(ValueError):
        capture._available(lambda: next(responses))


def test_missing_trace_listing_is_not_a_fallback_or_late_hook_install(monkeypatch):
    def missing(self):
        raise FileNotFoundError

    monkeypatch.setattr(capture.Path, "open", missing)
    with pytest.raises(FileNotFoundError):
        capture._available(lambda: None)


def test_actual_constructor_registered_in_closed_owner_mode_contract(monkeypatch):
    value = empty_capture(monkeypatch)
    value._owned()
    value.MODE = wire.CLIENT_CONTEXT_MODE
    with pytest.raises(ValueError):
        value._owned()

    class Derived(capture._FirmwareControlCapture):
        pass

    value = empty_capture(monkeypatch, Derived)
    with pytest.raises(ValueError):
        value._owned()


def test_original_process_currentness_is_rechecked_in_preparation_before_graph_effects(monkeypatch):
    value = empty_capture(monkeypatch)
    effects = []
    monkeypatch.setattr(value, "_current", lambda: effects.append("original-current"))
    monkeypatch.setattr(capture, "_available", lambda current: current())
    monkeypatch.setattr(
        capture._ClientContextCapture, "_prepare", lambda self: effects.append("parent-prepare")
    )
    value._prepare()
    assert effects == ["original-current", "parent-prepare"]
