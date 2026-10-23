"""TEST safe callback tables and original objects, not committed GPU proof."""

import json
import os
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import FrozenInstanceError, fields, replace

import pytest
from gpu_platform_agent import rm_unix_file_decode as files
from gpu_platform_agent import rm_vma_callback_decode as m
from gpu_platform_agent import rm_vma_mmap_decode as mmap
from test_rm_task_page_origins import tracescope
from test_rm_unix_file_decode import material as file_material
from test_rm_vma_callback_program import VM, VMA


def material(variant="initial"):
    scope = tracescope()
    original_files = files.decode(
        file_material(scope, closed=False), scope, current=lambda: scope
    ).files
    v = VM()
    v.opened()
    if variant not in {"unbound", "empty"}:
        v.mapped()
    if variant == "initial":
        v.callbacks("close")
    elif variant == "clone":
        v.prepare(VMA + 8192)
        v.callbacks("open", vma=VMA + 8192)
        v.callbacks("close", vma=VMA + 8192)
    elif variant == "pending-open":
        v.prepare(VMA + 8192)
        v.callback("open", vma=VMA + 8192)
    elif variant == "pending-close":
        v.callback("close")
    elif variant == "unbound":
        v.callbacks("close")
    elif variant == "reuse":
        v.callbacks("close")
        v.mapped()
        v.callbacks("close")
    original = mmap.tables(
        v.read(v.MAP_STATE, 32) * 2,
        v.read(v.MAP_ROWS, 2048),
        original_files,
        scope,
        current=lambda: scope,
    )
    assert v.get(v.STATE + 48) == v.get(v.STATE + 32) == 0
    return scope, v.read(v.CALLBACK_STATE, 32) * 2, v.read(v.CALLBACK_ROWS, 2048), original


@pytest.mark.parametrize(
    "variant,count",
    [
        ("initial", 1),
        ("clone", 2),
        ("pending-open", 1),
        ("pending-close", 1),
        ("unbound", 1),
        ("reuse", 2),
        ("missing-close", 0),
        ("empty", 0),
    ],
)
def test_original_objects_callback_phases_and_unresolved_never_authority(variant, count):
    s, h, r, original = material(variant)
    value = m.tables(h, r, original, s, current=lambda: s)
    assert value.original is original and len(value.callbacks) == count
    assert all(getattr(value, f.name) is False for f in fields(value) if not f.init)
    for c in value.callbacks:
        assert c.original_file is original.files[0]
        assert all(getattr(c, f.name) is False for f in fields(c) if not f.init)
        assert type(c).__repr__ is object.__repr__
        with pytest.raises(FrozenInstanceError):
            c.physical_authority = True
        with pytest.raises(TypeError):
            m.Callback(**{f.name: getattr(c, f.name) for f in fields(c)})
    if variant in {"initial", "reuse", "pending-close"}:
        assert all(
            c.original_mmap is original.attempts[i] and c.original_open is None
            for i, c in enumerate(value.callbacks)
        )
    elif variant == "clone":
        opened, closed = value.callbacks
        assert opened.origin == ("open", 1) and opened.original_mmap is opened.original_open is None
        assert (
            closed.origin == ("open", 1)
            and closed.original_open is opened
            and closed.original_mmap is None
        )
        assert any(
            reason == "close-entry-unobserved" and key[1] == "mmap"
            for key, reason in value.unresolved
        )
    elif variant == "unbound":
        assert value.callbacks[0].origin is None
        assert any(reason == "close-original-mapping-unobserved" for _, reason in value.unresolved)
    if variant.startswith("pending"):
        assert value.callbacks[0].returned is None
        assert any(reason == "callback-return-unobserved" for _, reason in value.unresolved)


@pytest.mark.parametrize(
    "fault",
    [
        "head-size",
        "raw-size",
        "unstable",
        "count",
        "clock",
        "pending",
        "returned",
        "tail",
        "file",
        "phase",
        "entry",
        "end",
        "kind",
        "source",
        "ordinal",
        "flags",
        "other-epoch",
        "other-file-object",
        "failed-mmap",
        "null-mismatch",
        "current-before",
        "current-after",
    ],
)
def test_missing_foreign_malformed_stale_or_unsupported_rows_rejected(fault):
    s, h, r, original = material()
    h, r = bytearray(h), bytearray(r)
    if fault == "head-size":
        h = h[:-1]
    elif fault == "raw-size":
        r = r[:-1]
    elif fault == "unstable":
        h[32] ^= 1
    elif fault in {"count", "clock", "pending", "returned"}:
        offset = {"count": 0, "clock": 8, "pending": 16, "returned": 24}[fault]
        struct.pack_into("<Q", h, offset, 65)
        h[32:] = h[:32]
    elif fault == "tail":
        r[32] = 1
    elif fault in {
        "file",
        "phase",
        "entry",
        "end",
        "kind",
        "source",
        "ordinal",
        "flags",
        "null-mismatch",
    }:
        offset, word = {
            "file": (0, 2),
            "phase": (4, 27),
            "entry": (8, 2),
            "end": (12, 0),
            "kind": (16, 7),
            "source": (20, 3),
            "ordinal": (24, 0),
            "flags": (28, 0),
            "null-mismatch": (28, 3),
        }[fault]
        struct.pack_into("<I", r, offset, word)
    elif fault == "other-epoch":
        original = replace(
            original,
            files=(replace(original.files[0], generation=("other", 1)), *original.files[1:]),
        )
    elif fault == "other-file-object":
        original = replace(
            original,
            attempts=(replace(original.attempts[0], original_file=replace(original.files[0])),),
        )
    elif fault == "failed-mmap":
        original = replace(
            original,
            attempts=(replace(original.attempts[0], mapping_observed=False, mmap_status=-12),),
        )
    calls = []

    def current():
        calls.append(1)
        return (
            None
            if fault == "current-before" or (fault == "current-after" and len(calls) == 2)
            else s
        )

    with pytest.raises(ValueError):
        m.tables(bytes(h), bytes(r), original, s, current=current)


@pytest.mark.parametrize(
    "fault",
    [
        "forward-open",
        "self-open",
        "pending-open",
        "wrong-open",
        "open-after-close",
        "different-file",
        "different-null",
        "open-wrong-source",
        "open-wrong-ordinal",
    ],
)
def test_open_parent_not_guessed_and_close_requires_exact_prior_open_return(fault):
    s, h, r, original = material("clone")
    r = bytearray(r)
    if fault in {"forward-open", "self-open"}:
        struct.pack_into("<I", r, 32 + 24, 3 if fault == "forward-open" else 2)
    elif fault == "pending-open":
        struct.pack_into("<I", r, 4, 1)
        struct.pack_into("<I", r, 12, 0)
        struct.pack_into("<I", r, 32 + 8, 2)
        struct.pack_into("<I", r, 32 + 12, 3)
        h = struct.pack("<4Q", 2, 3, 1, 1) * 2
    elif fault == "wrong-open":
        struct.pack_into("<I", r, 16, 2)
    elif fault == "open-after-close":
        struct.pack_into("<I", r, 12, 3)
        struct.pack_into("<I", r, 32 + 8, 2)
    elif fault == "different-file":
        struct.pack_into("<I", r, 32, 2)
    elif fault == "different-null":
        struct.pack_into("<I", r, 32 + 28, 3)
    elif fault == "open-wrong-source":
        struct.pack_into("<I", r, 20, 0)
    elif fault == "open-wrong-ordinal":
        struct.pack_into("<I", r, 24, 2)
    with pytest.raises(ValueError):
        m.tables(h, bytes(r), original, s, current=lambda: s)


def test_duplicate_close_of_original_generation_is_not_two_valid_completions():
    s, h, r, original = material("reuse")
    r = bytearray(r)
    struct.pack_into("<I", r, 32 + 24, 1)
    with pytest.raises(ValueError):
        m.tables(h, bytes(r), original, s, current=lambda: s)


def test_four_readers_retain_exact_original_objects_without_mutation_or_merging():
    s, h, r, original = material("clone")
    with ThreadPoolExecutor(max_workers=4) as pool:
        values = list(pool.map(lambda _: m.tables(h, r, original, s, current=lambda: s), range(4)))
    assert all(
        v.original is original and v.callbacks[1].original_open is v.callbacks[0] for v in values
    )
    assert len({id(v) for v in values}) == 4


@pytest.mark.parametrize("valid", [True, False])
def test_new_process_reconstructs_only_safe_tables_not_old_pointer_maps_or_permission(
    tmp_path, valid
):
    s, h, r, original = material("clone")
    if not valid:
        r = bytearray(r)
        struct.pack_into("<I", r, 32 + 24, 2)  # close cannot select itself as an open
        r = bytes(r)
    payload = dict(
        epoch=s.capture_epoch,
        head=h.hex(),
        rows=r.hex(),
        files=[
            [f.generation, f.birth_task_generation, f.born, f.cleanup_returned, f.cleanup_entered]
            for f in original.files
        ],
        attempts=[
            [
                a.generation,
                original.files.index(a.original_file),
                a.entered,
                a.returned,
                a.mmap_status,
                a.mapping_observed,
                a.private_is_null,
                a.ops_is_null,
            ]
            for a in original.attempts
        ],
    )
    code = """
import json,sys
from types import SimpleNamespace
from gpu_platform_agent.rm_unix_file_decode import PrivateFile
from gpu_platform_agent import rm_vma_mmap_decode as mm
from gpu_platform_agent import rm_vma_callback_decode as cb
v=json.load(sys.stdin);s=SimpleNamespace(capture_epoch=v['epoch'])
fs=tuple(PrivateFile(tuple(g),tuple(t),b,e,p) for g,t,b,e,p in v['files'])
attempts=tuple(mm.Attempt(tuple(g),fs[f],a,b,c,d,e,h) for g,f,a,b,c,d,e,h in v['attempts'])
original=mm.Inventory(fs,attempts,())
try:
 result=cb.tables(bytes.fromhex(v['head']),bytes.fromhex(v['rows']),original,s,current=lambda:s)
 assert result.original is original and result.callbacks[1].original_open is result.callbacks[0]
 assert not result.physical_authority and not result.accounting_eligible
 accepted=True
except ValueError:accepted=False
print(json.dumps(accepted))
"""
    child = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        cwd=tmp_path,
        env={"PATH": os.defpath},
    )
    assert child.returncode == 0, child.stderr
    assert json.loads(child.stdout) is valid
    assert not list(tmp_path.iterdir())
