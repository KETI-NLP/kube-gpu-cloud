"""NEW synthetic joint table fixtures, not actual source/COMMIT/fence evidence."""

import json
import os
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, fields, replace
from pathlib import Path

import pytest
from gpu_platform_agent import rm_unix_file_decode as files
from gpu_platform_agent import rm_vma_joint_decode as m
from gpu_platform_agent import rm_vma_mmap_decode as mmaps
from test_rm_unix_file_decode import material as file_material
from test_rm_vma_joint_program import CHILD, MM, VM


def material(case="child"):
    v = VM()
    v.opened()
    if case != "missing-mmap":
        v.mapped()
    if case in {
        "child",
        "unopened",
        "null",
        "pending-dup",
        "pending-open",
        "pending-close",
        "pending-free",
        "grandchild",
        "reuse",
        "concurrent",
    }:
        v.dup()
        if case != "pending-dup":
            v.dup(True, child=0 if case == "null" else CHILD)
        if case not in {"unopened", "null", "pending-dup", "concurrent"}:
            v.callback("open", vma=CHILD)
            if case != "pending-open":
                v.callback("open", True, vma=CHILD)
                if case == "grandchild":
                    other = CHILD + 8192
                    v.prepare(other, mm=MM + 65536)
                    v.dup(parent=CHILD)
                    v.dup(True, child=other)
                    v.callbacks("open", vma=other)
                v.callback("close", vma=CHILD)
                if case != "pending-close":
                    v.callback("close", True, vma=CHILD)
        if case in {"child", "unopened", "pending-free", "reuse"}:
            v.free(vma=CHILD)
            if case != "pending-free":
                v.free(True)
        if case == "reuse":
            v.dup()
            v.dup(True)
            v.callbacks("open", vma=CHILD)
    elif case == "initial-free":
        v.callbacks("close")
        v.free()
        v.free(True)
    elif case == "independent":
        v.callbacks("open", vma=CHILD)
    elif case == "unknown-close":
        v.callbacks("close", vma=CHILD)
    assert v.get(v.STATE + 48) == v.get(v.STATE + 32) == 0
    scope = v.scope
    source = file_material(scope, closed=False)
    original_files = files.decode(source, scope, current=lambda: scope).files
    mmap_head = v.read(v.MAP_STATE, 32) * 2
    mmap_rows = v.read(v.MAP_ROWS, 2048)
    original = mmaps.tables(mmap_head, mmap_rows, original_files, scope, current=lambda: scope)
    tables = (
        v.read(v.JOINT_STATE, 96) * 2,
        v.read(v.CALLBACK_ROWS, 2048),
        v.read(v.DUP_ROWS, 2048),
        v.read(v.FREE_ROWS, 2048),
    )
    return scope, tables, original, (source, mmap_head, mmap_rows)


def decode(scope, raw, original):
    return m.tables(*raw, original, scope, current=lambda: scope)


@pytest.mark.parametrize(
    "case",
    [
        "initial",
        "missing-mmap",
        "child",
        "unopened",
        "null",
        "pending-dup",
        "pending-open",
        "pending-close",
        "pending-free",
        "grandchild",
        "reuse",
        "independent",
        "unknown-close",
    ],
)
def test_same_original_objects_uncertainties_and_no_authority(case):
    s, raw, original, _ = material(case)
    value = decode(s, raw, original)
    assert value.original is original and value.mmap_unresolved is original.unresolved
    assert value.joint_unresolved
    for obj in (value, *value.callbacks, *value.duplications, *value.retirements):
        assert all(getattr(obj, f.name) is False for f in fields(obj) if not f.init)
    if value.duplications:
        assert value.duplications[0].original_parent is original.attempts[0]
        assert value.duplications[0].original_file is original.files[0]
    if case in {"child", "reuse"}:
        assert value.callbacks[0].original is value.duplications[0]
        assert value.callbacks[1].original is value.duplications[0]
        assert value.callbacks[1].opened_by is value.callbacks[0]
        assert value.retirements[0].original is value.duplications[0]
        assert value.retirements[0].original_close is value.callbacks[1]
    if case == "grandchild":
        assert value.duplications[1].original_parent is value.duplications[0]
        assert value.duplications[1].parent_open is value.callbacks[0]
    if case == "unopened":
        assert value.retirements[0].unopened_duplicate
        assert value.retirements[0].original_close is None
    if case == "null":
        assert value.duplications[0].outcome == "null" and not value.callbacks
    if case == "reuse":
        assert value.callbacks[2].original is value.duplications[1]


@pytest.mark.parametrize(
    "fault",
    [
        "head-length",
        "unstable",
        "callback-length",
        "dup-length",
        "free-length",
        "reserved",
        "count",
        "pending",
        "returned",
        "clock",
        "tail-callback",
        "tail-dup",
        "tail-free",
        "duplicate-clock",
        "file",
        "other-file",
        "phase",
        "flags",
        "source",
        "ordinal",
        "dup-kind",
        "dup-ordinal",
        "dup-outcome",
        "dup-reserved",
        "free-prior",
        "free-reserved",
        "open-before-dup",
        "free-before-close",
        "other-epoch",
        "copied-file",
        "current-before",
        "current-after",
    ],
)
def test_malformed_or_stale_or_impossible_original_tables_rejected(fault):
    s, raw, original, _ = material()
    buffers = list(map(bytearray, raw))
    if fault == "head-length":
        buffers[0].pop()
    elif fault == "unstable":
        buffers[0][96] ^= 1
    elif fault in {"callback-length", "dup-length", "free-length"}:
        buffers[{"callback-length": 1, "dup-length": 2, "free-length": 3}[fault]].pop()
    elif fault in {"reserved", "count", "pending", "returned", "clock"}:
        offset = {"reserved": 80, "count": 0, "pending": 16, "returned": 24, "clock": 8}[fault]
        struct.pack_into("<Q", buffers[0], offset, 65)
        buffers[0][96:] = buffers[0][:96]
    elif fault.startswith("tail-"):
        lane = {"tail-callback": 1, "tail-dup": 2, "tail-free": 3}[fault]
        buffers[lane][-1] = 1
    elif fault in {"duplicate-clock", "file", "other-file", "phase", "flags", "source", "ordinal"}:
        offset, value = {
            "duplicate-clock": (8, 1),
            "file": (0, 0),
            "other-file": (0, 2),
            "phase": (4, 27),
            "flags": (28, 3),
            "source": (20, 4),
            "ordinal": (24, 0),
        }[fault]
        struct.pack_into("<I", buffers[1], offset, value)
    elif fault.startswith("dup-"):
        offset, value = {
            "dup-kind": (16, 3),
            "dup-ordinal": (20, 0),
            "dup-outcome": (24, 0),
            "dup-reserved": (28, 1),
        }[fault]
        struct.pack_into("<I", buffers[2], offset, value)
    elif fault.startswith("free-") and fault != "free-before-close":
        offset, value = {"free-prior": (24, 5), "free-reserved": (28, 1)}[fault]
        struct.pack_into("<I", buffers[3], offset, value)
    elif fault == "open-before-dup":
        struct.pack_into("<2I", buffers[1], 8, 1, 2)
        struct.pack_into("<2I", buffers[2], 8, 3, 4)
    elif fault == "free-before-close":
        struct.pack_into("<2I", buffers[3], 8, 5, 6)
        struct.pack_into("<2I", buffers[1], 32 + 8, 7, 8)
    elif fault == "other-epoch":
        original = replace(
            original,
            files=(replace(original.files[0], generation=("other", 1)), *original.files[1:]),
        )
    elif fault == "copied-file":
        original = replace(original, files=(replace(original.files[0]), *original.files[1:]))
    calls = []

    def current():
        calls.append(1)
        return (
            None
            if fault == "current-before" or (fault == "current-after" and len(calls) == 2)
            else s
        )

    with pytest.raises(ValueError):
        m.tables(*map(bytes, buffers), original, s, current=current)


def fresh_rows(*rows):
    return b"".join(struct.pack("<8I", *row) for row in rows) + bytes(2048 - 32 * len(rows))


@pytest.mark.parametrize("child", [False, True])
def test_null_after_parent_retired_allowed_but_child_after_parent_closed_rejected(child):
    s, _, original, _ = material("initial")
    # Freshly declared TEST schedule, not modification of any saved actual Raw.
    h = struct.pack("<12Q", 1, 6, 0, 1, 1, 0, 1, 1, 0, 1, 0, 0) * 2
    cb = fresh_rows((1, 3, 2, 3, 2, 0, 1, 1))
    du = fresh_rows((1, 3, 1, 6, 0, 1, 2 if child else 1, 0))
    fr = fresh_rows((1, 3, 4, 5, 0, 1, 19, 0))
    if child:
        with pytest.raises(ValueError):
            decode(s, (h, cb, du, fr), original)
    else:
        value = decode(s, (h, cb, du, fr), original)
        assert value.duplications[0].outcome == "null"
        assert value.retirements[0].original is original.attempts[0]


def test_reservation_ordinals_are_not_assumed_to_order_shared_clock():
    s, _, original, _ = material("initial")
    h = struct.pack("<12Q", 0, 4, 0, 0, 2, 0, 2, 0, 0, 0, 0, 0) * 2
    raw = fresh_rows((1, 3, 2, 4, 0, 1, 2, 0), (1, 3, 1, 3, 0, 1, 2, 0))
    value = decode(s, (h, bytes(2048), raw, bytes(2048)), original)
    assert [d.entered for d in value.duplications] == [2, 1]
    assert all(d.original_parent is original.attempts[0] for d in value.duplications)


def test_four_readers_keep_original_identity_and_do_not_mutate_inputs():
    s, raw, original, _ = material("grandchild")
    with ThreadPoolExecutor(max_workers=4) as pool:
        values = list(pool.map(lambda _: decode(s, raw, original), range(4)))
    assert all(
        summary(v) == summary(values[0])
        and v.original is original
        and v.mmap_unresolved is original.unresolved
        for v in values
    )
    assert len({id(v) for v in values}) == 4


def test_event_equality_is_identity_only_never_recursive_ancestry_or_copy_adoption():
    s, raw, original, _ = material()
    value = decode(s, raw, original)
    for obj in (value, *value.callbacks, *value.duplications, *value.retirements):
        assert type(obj).__eq__ is object.__eq__
        copied = replace(obj)
        assert copied is not obj and copied != obj
        assert not copied.physical_authority and not copied.accounting_eligible


def summary(value):
    return [
        value.mmap_unresolved,
        value.joint_unresolved,
        [c.generation for c in value.callbacks],
        [d.generation for d in value.duplications],
        [r.generation for r in value.retirements],
    ]


def cold_parser(tmp_path, case):
    s, raw, original, (source, mh, mr) = material(case)
    expected = json.loads(json.dumps(summary(decode(s, raw, original))))
    repo = Path(__file__).resolve().parents[1]
    paths = list(map(str, sorted((repo / "packages").glob("*/src"))))
    code = """
import json,sys
sys.path[:0]=json.loads(sys.argv[1])
from gpu_platform_agent.rm_dispatch_completion import Scope
from gpu_platform_agent.rm_unix_file_decode import decode
from gpu_platform_agent.rm_vma_mmap_decode import tables as mmaps
from gpu_platform_agent.rm_vma_joint_decode import tables
p=json.load(sys.stdin);s=Scope(**p['scope']);r=p['files'];r['frames']=tuple(bytes.fromhex(f)for f in r['frames'])
fs=decode(r,s,current=lambda:s).files
mm=mmaps(bytes.fromhex(p['mh']),bytes.fromhex(p['mr']),fs,s,current=lambda:s)
v=tables(*(bytes.fromhex(f)for f in p['joint']),mm,s,current=lambda:s)
assert not v.physical_authority and not v.accounting_eligible
assert sys.flags.isolated and sys.flags.ignore_environment
assert 'pytest' not in sys.modules and 'conftest' not in sys.modules
assert not any(name.startswith('test_') for name in sys.modules)
print(json.dumps([v.mmap_unresolved,v.joint_unresolved,
 [c.generation for c in v.callbacks],[d.generation for d in v.duplications],
 [r.generation for r in v.retirements]]),flush=True)
"""
    payload = dict(
        scope=asdict(s),
        files=dict(source, frames=[f.hex() for f in source["frames"]]),
        mh=mh.hex(),
        mr=mr.hex(),
        joint=[f.hex() for f in raw],
    )
    child = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code, json.dumps(paths)],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        cwd=tmp_path,
        env={"PATH": os.defpath},
        timeout=30,
    )
    assert child.returncode == 0, child.stderr
    assert json.loads(child.stdout) == expected and not list(tmp_path.iterdir())


def test_cold_parser_reuses_same_synthetic_bytes_without_keys_checkpoint_or_authority(tmp_path):
    cold_parser(tmp_path, "child")


@pytest.mark.parametrize(
    "case", ["initial", "null", "pending-dup", "grandchild", "reuse", "unopened"]
)
def test_cold_parser_variants_do_not_import_test_dependencies(tmp_path, case):
    cold_parser(tmp_path, case)
