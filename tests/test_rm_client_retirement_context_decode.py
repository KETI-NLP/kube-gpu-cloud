"""New synthetic42 retained together, not an actual source/collector proof."""

import struct
from copy import deepcopy
from dataclasses import fields

import pytest
from gpu_platform_agent import rm_client_retirement_context_decode as m
from gpu_platform_agent import rm_client_retirement_decode as candidate
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from mapping_context_fixtures import material as context39
from test_rm_task_page_origins import tracescope


@pytest.fixture(scope="module")
def material():
    scope = tracescope()
    original = context39(scope)
    head = struct.pack("<4Q", 1, 1, 4, 0)
    return scope, dict(
        mode=m.MODE,
        frames=(
            *original["frames"],
            head * 2,
            struct.pack("<6I", 3, 1, 1, 2, 0, 0).ljust(1536, b"\0"),
            struct.pack("<12I", 3, 1, 3, 4, 0, 0, 0, 0, 0, 0, 0, 0).ljust(6144, b"\0"),
        ),
        status=original["status"],
    )


def test_same_Root_parse_retains_all39_VMA_context_objects_and_client_attempts(
    material, monkeypatch
):
    scope, raw = material
    before = deepcopy(raw)
    calls = []
    root_decode = m.context.root.decode

    def root(*args, **kwargs):
        calls.append(1)
        return root_decode(*args, **kwargs)

    monkeypatch.setattr(m.context.root, "decode", root)
    value = m.decode(raw, scope, current=lambda: scope)
    assert calls == [1] and raw == before
    assert len(raw["frames"]) == 42 and sum(map(len, raw["frames"])) == 366736
    assert value.retirement.original is value.original.original
    assert value.retirement.clients[0].birth.original_Root is value.original.original.roots[0]
    assert value.original.mapping.original_mmaps is value.original.joint.original
    assert (
        value.original.mapping.links[0].original_context
        is value.original.mapping.original_contexts.attempts[0]
    )
    for obj in (value, value.original, value.retirement, value.retirement.clients[0]):
        assert all(getattr(obj, f.name) is False for f in fields(obj) if not f.init)
    assert value.retirement.attempts[0].full_tree_call_returned_zero


@pytest.mark.parametrize(
    "fault",
    [
        "old34",
        "old39",
        "wrong-mode",
        "drop-context",
        "context-tail",
        "birth-tail",
        "foreign-pending",
        "unstable",
        "mutable",
    ],
)
def test_no_34_or_39_fallback_silent_drop_Gap_or_private_reconstruction(material, fault):
    scope, original = material
    raw = deepcopy(original)
    fs = list(raw["frames"])
    if fault == "old34":
        fs = fs[:31] + fs[-3:]
    elif fault == "old39":
        fs = fs[:39]
    elif fault == "wrong-mode":
        raw["mode"] = candidate.MODE
    elif fault == "drop-context":
        fs[37], fs[38] = bytes(64), bytes(3072)
    elif fault in {"context-tail", "birth-tail"}:
        i = 38 if fault == "context-tail" else 40
        fs[i] = fs[i][:-1] + b"\x01"
    elif fault == "foreign-pending":
        head = struct.pack("<4Q", 1, 1, 4, 1)
        fs[39] = head * 2
    elif fault == "unstable":
        raw["status"]["stable"] = False
    else:
        fs[-1] = bytearray(fs[-1])
    raw["frames"] = tuple(fs)
    with pytest.raises(ValueError):
        m.decode(raw, scope, current=lambda: scope)


@pytest.mark.parametrize("where", ["before", "after"])
def test_live_permission_checks_bracket_pure_parse_not_reused_by_child_decoder(
    material, where, monkeypatch
):
    scope, raw = material
    calls, retained = [], []
    original = m.retirement._tables

    def tables(*args, **kw):
        retained.append(kw["current"])
        return original(*args, **kw)

    def current():
        calls.append(1)
        return None if len(calls) == (1 if where == "before" else 2) else scope

    monkeypatch.setattr(m.retirement, "_tables", tables)
    with pytest.raises(ValueError):
        m.decode(raw, scope, current=current)
    assert len(calls) == (1 if where == "before" else 2)
    for callback in retained:
        with pytest.raises(ValueError):
            callback()


def test_local42_is_not_implicitly_registered_as_S1_or_central_physical_profile():
    assert m.MODE not in history.PROFILES.values()
    with pytest.raises(ValueError):
        wire.frame_sizes(m.MODE)
