"""TEST local safe mmap tables, never a fabricated committed source profile."""

import struct
from concurrent.futures import ThreadPoolExecutor
from dataclasses import FrozenInstanceError, fields, replace

import pytest
from gpu_platform_agent import rm_vma_mmap_decode as m
from test_rm_task_page_origins import tracescope
from test_rm_unix_file_decode import material as file_material
from test_rm_vma_mmap_program import VM


def material(*, status=0, pending=False, missing=False):
    from gpu_platform_agent.rm_unix_file_decode import decode

    scope = tracescope()
    original = decode(file_material(scope, closed=False), scope, current=lambda: scope)
    v = VM()
    v.opened()
    if not missing:
        v.mmap()
        if not pending:
            v.mmap(True, status=status)
    assert v.get(v.STATE + 48) == v.get(v.STATE + 32) == 0
    head = v.read(v.MAP_STATE, 32) * 2
    return scope, head, v.read(v.MAP_ROWS, 2048), original.files


@pytest.mark.parametrize(
    "status,pending,missing",
    [(0, False, False), (-12, False, False), (0, True, False), (0, False, True)],
)
def test_same_original_file_object_and_distinct_attempts_never_authority(status, pending, missing):
    s, h, r, fs = material(status=status, pending=pending, missing=missing)
    value = m.tables(h, r, fs, s, current=lambda: s)
    assert value.files is fs and len(value.attempts) == 1 - missing
    assert all(getattr(value, f.name) is False for f in fields(value) if not f.init)
    if not missing:
        a = value.attempts[0]
        assert a.original_file is fs[0] and a.generation == (s.capture_epoch, 1)
        assert a.mmap_status == (None if pending else status)
        assert a.mapping_observed == (not pending and status == 0)
        assert all(getattr(a, f.name) is False for f in fields(a) if not f.init)
        with pytest.raises(FrozenInstanceError):
            a.physical_authority = True
        with pytest.raises(TypeError):
            m.Attempt(**{f.name: getattr(a, f.name) for f in fields(a)})
    assert any(reason == "original-mmap-entry-unobserved" for _, reason in value.unresolved)


@pytest.mark.parametrize(
    "fault",
    [
        "head",
        "raw",
        "unstable",
        "count",
        "pending",
        "clock",
        "returned",
        "tail",
        "file",
        "phase",
        "entry",
        "end",
        "status",
        "flags",
        "reserved",
        "other-epoch",
        "duplicate-file",
        "foreign-file",
        "current-before",
        "current-after",
    ],
)
def test_reject_malformed_or_foreign_or_stale_tables(fault):
    s, h, r, fs = material()
    h, r = bytearray(h), bytearray(r)
    if fault == "head":
        h = h[:-1]
    elif fault == "raw":
        r = r[:-1]
    elif fault == "unstable":
        h[32] ^= 1
    elif fault in {"count", "pending", "clock", "returned"}:
        offset = {"count": 0, "pending": 16, "clock": 8, "returned": 24}[fault]
        struct.pack_into("<Q", h, offset, 65)
        h[32:] = h[:32]
    elif fault == "tail":
        r[32] = 1
    elif fault in {"file", "phase", "entry", "end", "status", "flags", "reserved"}:
        offset, word = {
            "file": (0, 0),
            "phase": (4, 27),
            "entry": (8, 2),
            "end": (12, 0),
            "status": (16, 1),
            "flags": (20, 0),
            "reserved": (24, 1),
        }[fault]
        struct.pack_into("<I", r, offset, word)
    elif fault == "other-epoch":
        fs = (replace(fs[0], generation=("other", 1)), *fs[1:])
    elif fault == "duplicate-file":
        fs = (fs[0], fs[0])
    elif fault == "foreign-file":
        fs = (object(),)
    calls = []

    def current():
        calls.append(1)
        return (
            None
            if fault == "current-before" or (fault == "current-after" and len(calls) == 2)
            else s
        )

    with pytest.raises(ValueError):
        m.tables(bytes(h), bytes(r), fs, s, current=current)


def test_four_independent_readers_do_not_merge_or_mutate_original_input():
    s, h, r, fs = material()
    with ThreadPoolExecutor(max_workers=4) as pool:
        values = list(pool.map(lambda _: m.tables(h, r, fs, s, current=lambda: s), range(4)))
    assert all(v.files is fs and v.attempts[0].original_file is fs[0] for v in values)
    assert all(v == values[0] for v in values) and len({id(v) for v in values}) == 4
