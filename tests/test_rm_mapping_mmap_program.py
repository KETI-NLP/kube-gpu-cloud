"""Prospective context->mmap VM link, no backing/fence authority."""

import hashlib
import struct

import pytest
from gpu_platform_agent import rm_vma_mmap_program as mapped
from test_rm_dispatch_history import ACTOR
from test_rm_mapping_context_program import VM as ContextVM
from test_rm_unix_file_program import NVFP, SOURCE_FILE
from test_rm_vma_mmap_program import VM as MmapVM
from test_rm_vma_mmap_program import VMA


class VM(ContextVM):
    MAP_STATE, MAP_ROWS = MmapVM.MAP_STATE, MmapVM.MAP_ROWS
    prepare = MmapVM.prepare

    def __init__(self):
        super().__init__()
        self.task_hashes |= {35: ({}, 56), 36: ({}, 64)}
        self.extra_arrays |= {37: (self.MAP_STATE, 32, 1), 38: (self.MAP_ROWS, 32, 64)}
        self.write(self.MAP_STATE, bytes(32))
        self.write(self.MAP_ROWS, bytes(2048))
        self.prepare()

    def mmap(self, returning=False, *, status=0, worker=ACTOR, vma=VMA):
        self.write(self.CONTEXT, bytes(272))
        self.put(self.CONTEXT, status if returning else SOURCE_FILE)
        self.put(self.CONTEXT + 8, vma)
        return self.run(
            mapped.instructions(
                35,
                36,
                37,
                38,
                self.scope,
                (17, 18, 19),
                (30, 31, 32),
                23,
                returning,
                context_objects=42,
            ),
            worker,
        )

    def mapping_row(self):
        return struct.unpack("<8I", self.read(self.MAP_ROWS, 32))


def test_original_setter_generation_is_selected_at_mmap_entry_and_rechecked_at_return():
    v = VM()
    v.completed()
    v.mmap()
    assert v.mapping_row()[6:] == (1, 0)
    v.mmap(True)
    assert v.mapping_row() == (1, 3, 1, 2, 0, 1, 1, 1)
    assert v.get(v.STATE + 48) == v.get(v.STATE + 32) == 0
    assert VMA in v.task_hashes[36][0]


def test_context_created_after_mmap_entry_is_not_adopted_by_late_lookup():
    v = VM()
    v.mmap()
    v.completed()
    v.mmap(True)
    assert v.mapping_row()[6:] == (0, 0) and v.get(v.STATE + 48) == 0


def test_stale_context_from_previous_file_generation_is_not_same_original():
    v = VM()
    v.completed()
    v.freed()
    v.opened()
    v.mmap()
    v.mmap(True)
    assert v.mapping_row()[6:] == (0, 0) and v.get(v.STATE + 48) == 0


@pytest.mark.parametrize("fault", ["generation", "file", "file-stamp", "missing", "CAS"])
def test_context_substitution_between_mmap_entry_and_return_is_sticky(fault):
    v = VM()
    v.completed()
    v.mmap()
    value = v.task_hashes[42][0][NVFP]
    if fault == "generation":
        v.put(value, 3 | (2 << 32))
    elif fault == "file":
        v.put(value + 32, SOURCE_FILE + 8)
    elif fault == "file-stamp":
        v.put(value + 40, 3 | (2 << 32))
    elif fault == "missing":
        v.task_hashes[42][0].clear()
    else:
        v.before_atomic = lambda vm, at, op: (
            vm.put(at, 3 | (2 << 32)) if at == value and op == 0xF1 else None
        )
    v.mmap(True)
    assert v.get(v.STATE + 48) and v.mapping_row()[1] == 1 and VMA not in v.task_hashes[36][0]


@pytest.mark.parametrize("has_context", [False, True])
def test_failed_mmap_keeps_original_context_attempt_without_installation(has_context):
    v = VM()
    if has_context:
        v.completed()
    v.mmap()
    v.mmap(True, status=-12)
    assert v.mapping_row() == (
        1,
        5,
        1,
        2,
        (-12) & 0xFFFFFFFF,
        0,
        int(has_context),
        int(has_context),
    )
    assert VMA not in v.task_hashes[36][0] and v.get(v.STATE + 48) == 0


@pytest.mark.parametrize("returning", [False, True])
def test_default_builder_preserves_exact_legacy_bytecode(returning):
    v = VM()
    args = (35, 36, 37, 38, v.scope, (17, 18, 19), (30, 31, 32), 23, returning)
    expected = (
        "13a1bb3d2736a6dfa18860a6b9540426b0f337615138bd56ba322a524febaa36"
        if returning
        else "5f2f55aa0a1bbf2cc014863f1b09522a443c3e57a4b608f7845a70b759150dc3"
    )
    assert hashlib.sha256(mapped.instructions(*args)).hexdigest() == expected


@pytest.mark.parametrize("fd", [True, -1, 2**31, 35])
def test_optional_context_fd_contract_is_closed_before_emission(fd):
    v = VM()
    with pytest.raises(ValueError):
        mapped.instructions(
            35, 36, 37, 38, v.scope, (17, 18, 19), (30, 31, 32), 23, False, context_objects=fd
        )
