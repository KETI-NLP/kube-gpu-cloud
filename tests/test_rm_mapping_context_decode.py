"""CPU SAME-Raw components only; never an actual source/GPU acceptance."""

import struct
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import fields, replace

import pytest
from gpu_platform_agent import rm_mapping_context_decode as decoder
from gpu_platform_agent import rm_root_free_decode as root
from gpu_platform_agent.rm_native_graph_program import KINDS
from test_rm_mapping_context_program import ALLOCATION, VM
from test_rm_root_free_decode import material
from test_rm_task_page_origins import tracescope


@pytest.fixture(scope="module")
def components():
    scope = tracescope()
    raw = material(scope)
    value = root.decode(raw, scope, current=lambda: scope)
    lineage = value.original.original.original.original.original.lineage.original
    graph = lineage.files.buffers.graph
    tasks = lineage.tasks
    files = value.original.original.files
    assert graph.allocations is tasks.allocations
    return scope, graph, tasks, files


def prepared(components):
    scope, graph, tasks, files = components
    resource = next(r for r in graph.resources if r.kind in KINDS[:3])
    v = VM()
    v.task_hashes[45][0].clear()
    v.insert(
        45 + KINDS.index(resource.kind),
        ALLOCATION,
        struct.pack("<Q", resource.generation[1] << 4 | 1),
    )
    return v, resource


def parse(components, v, *, head=None, raw=None, current=None, graph=None, tasks=None, files=None):
    scope, g, t, f = components
    return decoder.tables(
        v.read(v.CSTATE, 32) * 2 if head is None else head,
        v.read(v.CROWS, 48 * 64) if raw is None else raw,
        g if graph is None else graph,
        t if tasks is None else tasks,
        f if files is None else files,
        scope,
        current=current or (lambda: scope),
    )


def test_success_reuses_original_same_prefix_objects_without_authority(components):
    v, resource = prepared(components)
    v.completed()
    value = parse(components, v)
    scope, graph, tasks, files = components
    a = value.attempts[0]
    assert (
        value.original_graph is graph
        and value.original_tasks is tasks
        and value.original_files is files
    )
    assert (
        a.original_resource is resource
        and a.original_task is tasks.tasks[0]
        and a.original_file is files[0]
    )
    assert a.binding_observed and a.control_path is True and a.setter_status == 0
    assert (a.entered, a.resolved, a.returned) == (1, 2, 3)
    assert all(getattr(value, f.name) is False for f in fields(value) if not f.init)
    assert all(getattr(a, f.name) is False for f in fields(a) if not f.init)


@pytest.mark.parametrize("at", ["setter-entry", "resolver-entry", "resolver-return"])
def test_pending_history_preserves_original_task_resource_and_missing_return(components, at):
    v, resource = prepared(components)
    v.setter()
    if at != "setter-entry":
        v.resolver()
    if at == "resolver-return":
        v.resolver(True)
    value = parse(components, v)
    a = value.attempts[0]
    assert a.original_resource is resource and a.original_task is components[2].tasks[0]
    assert a.returned is a.setter_status is None and not a.binding_observed
    assert "original-setter-return-unobserved" in a.unresolved
    assert (a.original_file is components[3][0]) == (at == "resolver-return")
    assert a.control_path is (None if at == "setter-entry" else True)


@pytest.mark.parametrize("which", ["allocation", "file", "non-control", "failed"])
def test_missing_unsupported_or_failed_path_never_promotes_binding(components, which):
    v, _ = prepared(components)
    if which == "allocation":
        for fd in (45, 46, 47):
            v.task_hashes[fd][0].clear()
    if which == "file":
        v.task_hashes[30][0].clear()
    v.setter()
    v.resolver(ctl=0 if which == "non-control" else 4)
    v.resolver(True)
    v.setter(True, status=31 if which == "failed" else 0)
    a = parse(components, v).attempts[0]
    assert not a.binding_observed and a.unresolved and not a.accounting_eligible
    if which == "non-control":
        assert a.control_path is False


@pytest.mark.parametrize(
    "fault",
    [
        "head",
        "tail",
        "ordinal",
        "phase",
        "task",
        "file",
        "resource",
        "kind",
        "clock",
        "duplicate-clock",
        "control",
        "flags",
        "status",
        "resolve",
        "pending",
    ],
)
def test_malformed_or_replayed_context_tables_rejected(components, fault):
    v, _ = prepared(components)
    v.completed()
    head = bytearray(v.read(v.CSTATE, 32) * 2)
    raw = bytearray(v.read(v.CROWS, 48 * 64))
    if fault == "head":
        head[32] ^= 1
    elif fault == "tail":
        raw[-1] = 1
    elif fault == "pending":
        for offset in (16, 48):
            struct.pack_into("<Q", head, offset, 1)
    else:
        offset, value = {
            "ordinal": (0, 2),
            "phase": (4, 7),
            "task": (40, 0),
            "file": (8, 65),
            "resource": (16, 1025),
            "kind": (12, 4),
            "clock": (20, 0),
            "duplicate-clock": (24, 1),
            "control": (44, 0),
            "flags": (36, 7),
            "status": (32, 31),
            "resolve": (24, 0),
        }[fault]
        struct.pack_into("<I", raw, offset, value)
    with pytest.raises(ValueError):
        parse(components, v, head=bytes(head), raw=bytes(raw))


def test_equal_second_decode_is_not_original_shared_allocation(components):
    v, _ = prepared(components)
    v.completed()
    g = deepcopy(components[1])
    assert g == components[1] and g is not components[1]
    with pytest.raises(ValueError):
        parse(components, v, graph=g)


def test_duplicate_resource_generation_cannot_select_arbitrary_original(components):
    v, r = prepared(components)
    v.completed()
    g = replace(components[1], resources=(*components[1].resources, r))
    with pytest.raises(ValueError):
        parse(components, v, graph=g)


@pytest.mark.parametrize("when", [1, 2])
def test_current_loss_before_or_after_decode_denies_publication(components, when):
    v, _ = prepared(components)
    v.completed()
    calls = 0

    def current():
        nonlocal calls
        calls += 1
        if calls == when:
            raise ValueError("TEST revoked")
        return components[0]

    with pytest.raises(ValueError):
        parse(components, v, current=current)
    assert calls == when and parse(components, v).attempts[0].binding_observed


def test_concurrent_pure_readers_keep_original_identity(components):
    v, resource = prepared(components)
    v.completed()
    with ThreadPoolExecutor(max_workers=4) as pool:
        values = list(pool.map(lambda _: parse(components, v), range(4)))
    assert all(value.attempts[0].original_resource is resource for value in values)
    assert len({id(value.attempts[0]) for value in values}) == 4


def test_no_numeric_comparison_between_original_resource_file_and_context_clocks(components):
    v, _ = prepared(components)
    v.completed()
    files = tuple(replace(f, born=f.born + 1000, cleanup_returned=None) for f in components[3])
    value = parse(components, v, files=files)
    assert value.attempts[0].original_file is files[0] and value.attempts[0].binding_observed
