"""Synthetic committed cached fields, never process/user/FD/GPU authority."""

import struct
from copy import deepcopy
from dataclasses import fields

import pytest
from gpu_platform_agent import rm_client_context_decode as m
from gpu_platform_agent import rm_unix_file_decode as old
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_rm_client_context_program import CLIENT, CONTROL, FILE, NVFP, ROOT, VM, alloc
from test_rm_task_page_origins import tracescope
from test_rm_unix_file_decode import material as file_material


def material(scope=None, *, other=False, unknown=False, closed=True):
    raw = file_material(scope, closed=closed)
    v = VM()
    v.opened()
    v.opened(CONTROL, filp=FILE)
    if other:
        v.put(CLIENT + 400, CONTROL)
    if unknown:
        v.put(CLIENT + 400, CONTROL + 4096)
    v.start_root()
    v.assigned()
    v.complete_root()
    data = alloc(root=ROOT, parent=ROOT, obj=1001, klass=0x80)
    v.begin(data, aliases={2: NVFP})
    v.end(data, aliases={2: NVFP})
    v.registered()
    data = struct.pack("<4I", ROOT, ROOT, 0, 0)
    v.begin(data, command=0x29, aliases={2: NVFP})
    v.end(data, command=0x29, aliases={2: NVFP})
    assert v.get(v.STATE + 48) == 0 and not v.hash and v.get(v.STATE + 16) == 4
    fs = list(raw["frames"])
    rows = bytearray(fs[1])
    for i in range(4):
        rows[i * 128 + 120 : i * 128 + 128] = v.records[i * 128 + 120 : i * 128 + 128]
        # TEST composition: the old lineage fixture uses a different observer
        # worker. Model its stored PID before Raw COMMIT, never rewrite an
        # actual producer's Raw or infer a missing production getter value.
        packed, pid = struct.unpack_from("<2I", rows, i * 128 + 120)
        if pid:
            worker = struct.unpack_from("<Q", rows, i * 128 + 8)[0]
            struct.pack_into("<I", rows, i * 128 + 124, worker >> 32)
    fs[1] = bytes(rows)
    return dict(mode=wire.CLIENT_CONTEXT_MODE, frames=tuple(fs), status=raw["status"])


@pytest.mark.parametrize(
    "other,unknown,closed",
    [(False, False, True), (True, False, True), (False, True, True), (False, False, False)],
)
def test_actual_stored_field_values_join_original_task_and_private_births_only(
    other, unknown, closed
):
    s = tracescope()
    raw = material(s, other=other, unknown=unknown, closed=closed)
    before = deepcopy(raw)
    v = m.decode(raw, s, current=lambda: s)
    assert raw == before
    (r,) = v.roots
    assert (
        r.invocation == (s.capture_epoch, 1)
        and r.cached_ProcID == struct.unpack_from("<Q", raw["frames"][1], 8)[0] >> 32
        and r.cached_ProcID_observed
    )
    assert r.source_private_generation == (s.capture_epoch, 1)
    assert r.clientOSInfo_private_generation == (
        None if unknown else (s.capture_epoch, 2 if other else 1)
    )
    assert r.original_pointer_equal_to_source is (not other and not unknown)
    assert r.root_creation_succeeded and r.invoking_task_start_boottime_ns > 0
    assert all(getattr(r, f.name) is False for f in fields(r) if not f.init)
    assert not v.user_process_bound and not v.physical_authority and not v.accounting_eligible
    assert all(
        not c.cached_ProcID_observed
        for c in v.original.original.original.policy_history.client_origins
    )
    with pytest.raises(ValueError):
        old.decode(dict(raw, mode=wire.UNIX_FILE_MODE), s, current=lambda: s)


@pytest.mark.parametrize(
    "fault",
    [
        "mode",
        "marker",
        "source-index",
        "OS-index",
        "OS-birth-missing",
        "flags",
        "PID-zero",
        "PID-foreign",
        "missing-root",
        "nonroot-context",
        "equality",
        "tail",
        "current",
        "short",
        "before-source",
    ],
)
def test_malformed_or_missing_context_never_gets_PID_or_OSInfo_from_task_fallback(fault):
    s = tracescope()
    raw = material(s)
    fs = list(raw["frames"])
    rows = bytearray(fs[1])
    packed, pid = struct.unpack_from("<2I", rows, 120)
    if fault == "mode":
        raw["mode"] = wire.UNIX_FILE_MODE
    elif fault == "marker":
        packed &= 0xFFFFFF
    elif fault == "source-index":
        packed = (packed & ~255) | 65
    elif fault == "OS-index":
        packed = (packed & ~0xFF00) | (65 << 8)
    elif fault == "OS-birth-missing":
        packed = (packed & ~0xFFFF00) | (3 << 8) | (47 << 16)
    elif fault == "flags":
        packed = (packed & ~0xFF0000) | (15 << 16)
    elif fault == "PID-zero":
        pid = 0
    elif fault == "PID-foreign":
        pid += 1
    elif fault == "missing-root":
        packed = 0xC1000001
        pid = 0
    elif fault == "nonroot-context":
        struct.pack_into("<2I", rows, 128 + 120, packed, pid)
    elif fault == "equality":
        packed = (packed & ~0xFF00) | (2 << 8)
    elif fault == "tail":
        rows[-1] = 1
    elif fault == "before-source":
        packed = (packed & ~255) | 2
    struct.pack_into("<2I", rows, 120, packed, pid)
    fs[1] = bytes(rows)
    if fault == "short":
        fs = fs[:-1]
    with pytest.raises(ValueError):
        m.decode(dict(raw, frames=tuple(fs)), s, current=lambda: None if fault == "current" else s)


def test_fixed_original_mode_no_new_Raw_frames_or_old_private_shape_change():
    from gpu_platform_agent.rm_client_context_capture import _ClientContextNative
    from gpu_platform_agent.rm_unix_file_capture import _UnixFileNative

    assert history.PROFILES[history.CLIENT_CONTEXT_PROFILE] == wire.CLIENT_CONTEXT_MODE
    assert wire.frame_sizes(wire.CLIENT_CONTEXT_MODE) == wire.frame_sizes(wire.UNIX_FILE_MODE)
    assert sum(wire.frame_sizes(wire.CLIENT_CONTEXT_MODE)) == 256528
    assert (
        _ClientContextNative.ACTIVE_RECORD_BYTES == 128
        and _UnixFileNative.ACTIVE_RECORD_BYTES == 80
    )


@pytest.mark.parametrize("observed", [False, True])
def test_failed_constructor_attempt_never_creates_live_client_or_PID_fallback(observed):
    s = tracescope()
    raw = material(s)
    fs = list(raw["frames"])
    rows = bytearray(fs[1])
    struct.pack_into("<I", rows, 108, 7)
    if not observed:
        struct.pack_into("<2I", rows, 120, 0xC1000001, 0)
    fs[1] = bytes(rows)
    value = m.decode(dict(raw, frames=tuple(fs)), s, current=lambda: s)
    (root,) = value.roots
    assert not root.root_creation_succeeded and root.cached_ProcID_observed is observed
    assert (root.cached_ProcID is None) is (not observed)
    assert not value.original.original.original.policy_history.client_origins
    assert not root.accounting_eligible and not root.physical_authority
