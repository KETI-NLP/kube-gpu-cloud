"""NEW synthetic context/mmap rows; old Raw and original objects retained."""

import struct
from copy import deepcopy
from dataclasses import fields, replace

import pytest
from gpu_platform_agent import rm_mapping_context_decode as decoder
from gpu_platform_agent import rm_vma_mmap_decode as legacy
from gpu_platform_agent.rm_native_graph_program import KINDS
from test_rm_mapping_context_decode import components as components
from test_rm_mapping_context_decode import parse
from test_rm_mapping_context_program import ALLOCATION
from test_rm_mapping_mmap_program import VM


def prepared(components):
    v = VM()
    resource = next(r for r in components[1].resources if r.kind in KINDS[:3])
    v.task_hashes[45][0].clear()
    v.insert(
        45 + KINDS.index(resource.kind),
        ALLOCATION,
        struct.pack("<Q", resource.generation[1] << 4 | 1),
    )
    return v


def linked(components, v):
    contexts = parse(components, v)
    head = v.read(v.MAP_STATE, 32) * 2
    raw = v.read(v.MAP_ROWS, 2048)
    return (
        decoder.mmap_tables(head, raw, contexts, components[0], current=lambda: components[0]),
        head,
        raw,
    )


def test_original_context_resource_file_and_mmap_objects_remain_causal(components):
    v = prepared(components)
    v.completed()
    v.mmap()
    v.mmap(True)
    value, head, raw = linked(components, v)
    link = value.links[0]
    assert link.original_mmap is value.original_mmaps.attempts[0]
    assert link.original_context is value.original_contexts.attempts[0]
    assert link.original_mmap.original_file is link.original_context.original_file
    assert value.original_mmaps.files is value.original_contexts.original_files
    assert link.mapping_context_link_observed and link.same_context_return_observed
    assert all(getattr(value, f.name) is False for f in fields(value) if not f.init)
    with pytest.raises(ValueError):
        legacy.tables(head, raw, components[3], components[0], current=lambda: components[0])


@pytest.mark.parametrize("case", ["pending", "failed", "missing", "late"])
def test_pending_failure_or_late_context_never_becomes_mapping_link(components, case):
    v = prepared(components)
    if case in {"pending", "failed"}:
        v.completed()
    v.mmap()
    if case == "late":
        v.completed()
    if case != "pending":
        v.mmap(True, status=-12 if case == "failed" else 0)
    value, _, _ = linked(components, v)
    link = value.links[0]
    assert not link.mapping_context_link_observed
    assert (link.original_context is not None) == (case in {"pending", "failed"})
    assert link.same_context_return_observed == (case == "failed")


@pytest.mark.parametrize("which", ["entry", "return", "file", "context"])
def test_mismatched_context_generation_or_original_file_rejected(components, which):
    v = prepared(components)
    v.completed()
    v.mmap()
    v.mmap(True)
    contexts = parse(components, v)
    head = v.read(v.MAP_STATE, 32) * 2
    raw = bytearray(v.read(v.MAP_ROWS, 2048))
    if which in {"entry", "return"}:
        struct.pack_into("<I", raw, 24 if which == "entry" else 28, 2)
    elif which == "file":
        contexts = replace(
            contexts, attempts=(replace(contexts.attempts[0], original_file=components[3][1]),)
        )
    else:
        contexts = replace(
            contexts, attempts=(replace(contexts.attempts[0], binding_observed=False),)
        )
    with pytest.raises(ValueError):
        decoder.mmap_tables(
            head, bytes(raw), contexts, components[0], current=lambda: components[0]
        )


def test_new_view_does_not_mutate_or_rewrite_original_capture_bytes(components):
    v = prepared(components)
    v.completed()
    v.mmap()
    v.mmap(True)
    contexts = parse(components, v)
    head = v.read(v.MAP_STATE, 32) * 2
    raw = v.read(v.MAP_ROWS, 2048)
    saved = deepcopy((head, raw))
    value = decoder.mmap_tables(head, raw, contexts, components[0], current=lambda: components[0])
    assert (head, raw) == saved and value.links[0].mapping_context_link_observed
