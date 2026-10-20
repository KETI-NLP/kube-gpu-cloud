"""TEST same-epoch private generations: no OS FD/cached ProcID/physical proof."""

import struct
from copy import deepcopy
from dataclasses import fields

import pytest
from gpu_platform_agent import rm_unix_file_decode as m
from gpu_platform_agent import rm_unix_registration_decode as old
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_rm_task_page_origins import tracescope
from test_rm_unix_file_program import CONTROL, FILE, NVFP, VM
from test_rm_unix_registration_decode import material as original_material


def material(scope=None, *, closed=True, unknown=False, pending=False):
    original = original_material(scope)
    v = VM()
    if not unknown:
        v.opened()
        v.opened(CONTROL, filp=FILE)
    row = v.registered()
    assert v.get(v.STATE + 48) == 0
    if not unknown and (closed or pending):
        v.fd_event("free", False, NVFP)
        if not pending:
            v.fd_event("free", True, 0)
        if closed and not pending:
            v.freed(CONTROL)
    fs = list(original["frames"])
    native_rows = bytearray(fs[1])
    for i in range(struct.unpack_from("<Q", fs[0], 8)[0]):
        struct.pack_into("<2I", native_rows, i * 128 + 120, 0, 1)
    for i in range(3):
        native_rows[i * 128 + 120 : i * 128 + 128] = v.records[i * 128 + 120 : i * 128 + 128]
    fs[1] = bytes(native_rows)
    desc = bytearray(fs[2])
    struct.pack_into("<8Q", desc, 128, *row)
    fs[2] = bytes(desc)
    counters = v.read(v.COUNTERS, 32)
    return dict(
        mode=wire.UNIX_FILE_MODE,
        frames=(*fs, counters + counters, v.read(v.FILE_ROWS, 1024)),
        status=original["status"],
    )


@pytest.mark.parametrize(
    "closed,pending,unknown",
    [(True, False, False), (False, False, False), (False, True, False), (False, False, True)],
)
def test_original_private_generations_and_cleanup_are_not_whole_FD_authority(
    closed, pending, unknown
):
    s = tracescope()
    raw = material(s, closed=closed, pending=pending, unknown=unknown)
    before = deepcopy(raw)
    v = m.decode(raw, s, current=lambda: s)
    assert raw == before
    assert v.invocation_files[2] == (
        (s.capture_epoch, 3),
        None if unknown else (s.capture_epoch, 1),
    )
    assert len(v.files) == (0 if unknown else 2) and len(v.bindings) == 1
    b = v.bindings[0]
    assert b.invocation == (s.capture_epoch, 3)
    assert b.source_private_generation == (None if unknown else (s.capture_epoch, 1))
    assert b.target_after == (None if unknown else (s.capture_epoch, 2))
    assert all(getattr(b, f.name) is False for f in fields(b) if not f.init)
    assert (
        not v.physical_authority and not v.complete_Unix_FD_lifetime and not v.accounting_eligible
    )
    if not unknown:
        assert [f.cleanup_returned is not None for f in v.files] == [closed and not pending] * 2
        assert v.files[0].cleanup_entered == (closed or pending)
    assert (3, "failed-or-opaque-call") in v.original.original.allocations.references.unresolved
    with pytest.raises(ValueError):
        old.decode(
            dict(raw, mode=wire.UNIX_REGISTRATION_MODE, frames=raw["frames"][:-2]),
            s,
            current=lambda: s,
        )


@pytest.mark.parametrize(
    "fault",
    [
        "count",
        "clock",
        "open-pending",
        "free-pending",
        "drift",
        "row-phase",
        "task",
        "birth",
        "end",
        "tail",
        "source-index",
        "target-index",
        "self-register",
        "tag",
        "mode",
        "current",
        "origin-marker",
        "origin-range",
        "origin-binding",
    ],
)
def test_missing_changed_or_inconsistent_file_generation_Raw_is_not_repaired(fault):
    s = tracescope()
    r = material(s)
    fs = list(r["frames"])
    h = list(struct.unpack("<4Q", fs[-2][:32]))
    rows = bytearray(fs[-1])
    desc = bytearray(fs[2])
    d = list(struct.unpack_from("<8Q", desc, 128))
    native_rows = bytearray(fs[1])
    if fault == "origin-marker":
        struct.pack_into("<I", native_rows, 124, 0)
    elif fault == "origin-range":
        struct.pack_into("<I", native_rows, 120, 3)
    elif fault == "origin-binding":
        struct.pack_into("<I", native_rows, 2 * 128 + 120, 2)
    if fault == "count":
        h[0] = 65
    elif fault == "clock":
        h[1] += 1
    elif fault == "open-pending":
        h[2] = 1
    elif fault == "free-pending":
        h[3] = 1
    elif fault == "row-phase":
        struct.pack_into("<I", rows, 4, 7)
    elif fault == "task":
        struct.pack_into("<I", rows, 0, 256)
    elif fault == "birth":
        struct.pack_into("<I", rows, 8, 0)
    elif fault == "end":
        struct.pack_into("<I", rows, 12, 1)
    elif fault == "tail":
        rows[-1] = 1
    elif fault == "source-index":
        d[0] = 1 | (3 << 32)
    elif fault == "target-index":
        d[3] = 1 | (3 << 32)
    elif fault == "self-register":
        d[3] = 1 | (1 << 32)
    elif fault == "tag":
        d[6] = 4
    elif fault == "mode":
        r["mode"] = wire.UNIX_REGISTRATION_MODE
    head = struct.pack("<4Q", *h)
    fs[-2] = head + head
    if fault == "drift":
        fs[-2] = bytes(32) + head
    struct.pack_into("<8Q", desc, 128, *d)
    fs[2] = bytes(desc)
    fs[1] = bytes(native_rows)
    fs[-1] = bytes(rows)
    with pytest.raises(ValueError):
        m.decode(dict(r, frames=tuple(fs)), s, current=lambda: None if fault == "current" else s)


def test_explicit_profile_fixed_24_frames_and_old_private_pin_shapes_unchanged():
    from gpu_platform_agent.rm_unix_file_capture import _UnixFileNative
    from gpu_platform_agent.rm_unix_file_program import SHAPES
    from gpu_platform_agent.rm_unix_registration_capture import _RegistrationNative

    assert history.PROFILES[history.UNIX_FILE_PROFILE] == wire.UNIX_FILE_MODE
    assert (
        len(wire.frame_sizes(wire.UNIX_FILE_MODE)) == 24
        and sum(wire.frame_sizes(wire.UNIX_FILE_MODE)) == 256528
    )
    assert (
        _UnixFileNative.ACTIVE_RECORD_BYTES == 80 and _RegistrationNative.ACTIVE_RECORD_BYTES == 64
    )
    assert SHAPES == ((1, 8, 16, 128, 0), (2, 4, 32, 1, 0), (2, 4, 16, 64, 0))


@pytest.mark.parametrize("fault", [None, "subclass", "noncompact", "late-arm"])
def test_new_private_native_has_only_exact_original_typed_graph(fault):
    from gpu_platform_agent.rm_unix_file_capture import _UnixFileNative
    from gpu_platform_agent.runtime_rm_resource_graph import _System

    cls = _UnixFileNative
    if fault == "subclass":

        class Other(cls):
            pass

        cls = Other
    n = cls(lambda: None, tracescope())
    n._fresh = lambda: None
    n.started, n.closed, n.arm_attempted = True, False, fault == "late-arm"
    n.task_binding = (21, 22, 23)

    def create():
        return _System(
            lambda: None,
            n.scope.group_id,
            n.scope.level,
            native=n,
            native_graph=True,
            compact=fault != "noncompact",
            guard_pages=True,
            native_page_sites=True,
            task_page_origins=True,
        )

    if fault is None:
        assert create().native is n
    else:
        with pytest.raises(ValueError):
            create()
