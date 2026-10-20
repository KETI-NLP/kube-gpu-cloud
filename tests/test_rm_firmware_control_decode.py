"""Synthetic committed GSP interval; preserves original opaque uncertainty."""

import struct
from copy import deepcopy
from dataclasses import fields

import pytest
from gpu_platform_agent import rm_client_context_decode as old
from gpu_platform_agent import rm_firmware_control_decode as m
from gpu_platform_agent import rm_firmware_control_program as rpc
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_rm_subdevice_queries import material as prior_material
from test_rm_task_page_origins import tracescope


def material(scope=None, *, observed=True, status=0):
    raw = prior_material(scope, spec=(0x2081, rpc.CONTROL, rpc.SIZE, "opaque"))
    frames = list(raw["frames"])
    rows = bytearray(frames[2])
    struct.pack_into(
        "<8Q",
        rows,
        128,
        7 if observed else 0,
        status if observed else 0,
        0,
        0,
        0,
        3 if observed else 0,
        rpc.TAG,
        2,
    )
    frames[2] = bytes(rows)
    return dict(raw, mode=wire.FIRMWARE_CONTROL_MODE, frames=tuple(frames))


@pytest.mark.parametrize("observed,status", [(True, 0), (True, 7), (False, 0)])
def test_RPC_return_is_interval_observation_not_payload_completion_or_query(observed, status):
    scope = tracescope()
    raw = material(scope, observed=observed, status=status)
    before = deepcopy(raw)
    value = m.decode(raw, scope, current=lambda: scope)
    (item,) = value.controls
    assert item.invocation == (scope.capture_epoch, 3) and item.rpc_return_observed is observed
    assert item.rpc_status == (status if observed else None)
    assert all(getattr(item, f.name) is False for f in fields(item) if not f.init)
    prior = value.original.original.original.original
    assert not prior.policy_history.core_controls
    assert (3, "unclassified-control") in prior.allocations.references.unresolved
    assert not value.physical_authority and not value.accounting_eligible and raw == before


@pytest.mark.parametrize(
    "fault",
    [
        "mode",
        "tag",
        "phase",
        "pending",
        "flags",
        "status-width",
        "outer",
        "reserved",
        "no-callback-with-status",
        "wrong-control",
        "current",
        "tail",
    ],
)
def test_changed_missing_partial_or_noncanonical_witness_never_repaired(fault):
    scope = tracescope()
    raw = material(scope)
    fs = list(raw["frames"])
    rows = bytearray(fs[2])
    if fault == "mode":
        raw["mode"] = wire.CLIENT_CONTEXT_MODE
    if fault == "tag":
        struct.pack_into("<Q", rows, 128 + 48, 5)
    if fault in {"phase", "pending"}:
        struct.pack_into("<Q", rows, 128 + 40, 1 if fault == "pending" else 7)
    if fault == "flags":
        struct.pack_into("<Q", rows, 128, 3)
    if fault == "status-width":
        struct.pack_into("<Q", rows, 128 + 8, 2**32)
    if fault == "outer":
        struct.pack_into("<Q", rows, 128 + 24, 7)
    if fault == "reserved":
        struct.pack_into("<Q", rows, 128 + 32, 1)
    if fault == "no-callback-with-status":
        struct.pack_into("<Q", rows, 128 + 40, 0)
    if fault == "wrong-control":
        calls = bytearray(fs[1])
        struct.pack_into("<I", calls, 256 + 56, rpc.CONTROL + 1)
        fs[1] = bytes(calls)
    if fault == "tail":
        rows[-1] = 1
    fs[2] = bytes(rows)
    with pytest.raises(ValueError):
        m.decode(
            dict(raw, frames=tuple(fs)),
            scope,
            current=lambda: None if fault == "current" else scope,
        )


def test_explicit_mode_same_frames_and_old_context_rejects_new_descriptor():
    scope = tracescope()
    raw = material(scope)
    assert wire.frame_sizes(wire.FIRMWARE_CONTROL_MODE) == wire.frame_sizes(
        wire.CLIENT_CONTEXT_MODE
    )
    assert sum(wire.frame_sizes(wire.FIRMWARE_CONTROL_MODE)) == 256528
    with pytest.raises(ValueError):
        old.decode(dict(raw, mode=wire.CLIENT_CONTEXT_MODE), scope, current=lambda: scope)
