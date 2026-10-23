"""NEW synthetic39 Raw only, not a relabeled stored/real observation."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import fields

import pytest
from gpu_platform_agent import rm_mapping_context_custody_decode as decoder
from test_rm_mapping_context_decode import components as components
from test_rm_mapping_context_links import prepared
from test_rm_root_free_decode import material


def raw39(components, *, pending=False):
    scope = components[0]
    raw = material(scope)
    v = prepared(components)
    v.completed()
    v.mmap()
    if not pending:
        v.mmap(True)
    return dict(
        mode=decoder.MODE,
        frames=(
            *raw["frames"],
            v.read(v.MAP_STATE, 32) * 2,
            v.read(v.MAP_ROWS, 2048),
            bytes(192),
            bytes(2048),
            bytes(2048),
            bytes(2048),
            v.read(v.CSTATE, 32) * 2,
            v.read(v.CROWS, 3072),
        ),
        status=raw["status"],
    )


@pytest.mark.parametrize("pending", [False, True])
def test_full39_original_Root_context_mmap_and_joint_share_objects(components, pending):
    raw = raw39(components, pending=pending)
    saved = deepcopy(raw)
    scope = components[0]
    value = decoder.decode(raw, scope, current=lambda: scope)
    assert len(raw["frames"]) == 39 and sum(map(len, raw["frames"])) == 358992 and raw == saved
    assert value.mapping.original_mmaps is value.joint.original
    assert value.joint.mmap_unresolved is value.mapping.original_mmaps.unresolved
    assert value.mapping.links[0].original_mmap is value.mapping.original_mmaps.attempts[0]
    ctx = value.mapping.original_contexts
    lineage = value.original.original.original.original.original.original.lineage.original
    assert ctx.original_graph is lineage.files.buffers.graph and ctx.original_tasks is lineage.tasks
    assert ctx.original_files is value.original.original.original.files
    assert value.mapping.links[0].mapping_context_link_observed is (not pending)
    assert all(getattr(value, f.name) is False for f in fields(value) if not f.init)


@pytest.mark.parametrize(
    "fault", ["mode", "old37", "mutable", "tail", "unstable", "missing-context", "prefix"]
)
def test_no_old_mode_Raw_normalization_missing_context_or_tamper(components, fault):
    raw = raw39(components)
    fs = list(raw["frames"])
    if fault == "mode":
        raw["mode"] = "rm-native-task-vma-joint-1024"
    elif fault == "old37":
        fs = fs[:-2]
    elif fault == "mutable":
        fs[-1] = bytearray(fs[-1])
    elif fault == "tail":
        fs[-1] = fs[-1][:-1] + b"\x01"
    elif fault == "unstable":
        fs[-2] = bytes(32) + fs[-2][32:]
    elif fault == "missing-context":
        fs[-2] = bytes(64)
        fs[-1] = bytes(3072)
    else:
        fs[0] = b"\x01" + fs[0][1:]
    raw["frames"] = tuple(fs)
    with pytest.raises(ValueError):
        decoder.decode(raw, components[0], current=lambda: components[0])


@pytest.mark.parametrize("where", [1, 2])
def test_live_permission_loss_brackets_entire_pure_parse(components, where):
    raw = raw39(components)
    calls = 0

    def current():
        nonlocal calls
        calls += 1
        if calls == where:
            raise ValueError("TEST scope lost")
        return components[0]

    with pytest.raises(ValueError):
        decoder.decode(raw, components[0], current=current)
    assert calls == where


def test_pure_namespace_callback_expires_and_never_crosses_thread(components, monkeypatch):
    raw = raw39(components)
    seen = []
    original = decoder.context.tables

    def tables(*args, **kwargs):
        namespace = kwargs["current"]
        seen.append(namespace)
        with ThreadPoolExecutor(max_workers=1) as pool:
            with pytest.raises(ValueError):
                pool.submit(namespace).result()
        return original(*args, **kwargs)

    monkeypatch.setattr(decoder.context, "tables", tables)
    decoder.decode(raw, components[0], current=lambda: components[0])
    assert len(seen) == 1
    with pytest.raises(ValueError):
        seen[0]()
