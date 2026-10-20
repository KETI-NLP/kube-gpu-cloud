"""Synthetic public root outputs; no independent source/fence/settlement."""

from copy import deepcopy
from dataclasses import replace

import pytest
from gpu_platform_agent import rm_dispatch_window_decode as native
from gpu_platform_agent import rm_resource_ownership as m
from gpu_platform_evidence import runtime_gpu_driver as physical
from test_rm_allocation_inventory import ROOT
from test_rm_dispatch_completion import alloc
from test_rm_os_descriptor_routes import RequestVM
from test_rm_os_descriptor_routes import material as route_material
from test_rm_resource_ownership import EPOCH, Scenario


def normalized(s, handle=101, *, kind=2, klass=0, generated=True, pid=41):
    seq = s.add(kind, handle=handle, klass=0x41, pid=pid)
    c = s.calls[-1]
    before = (0, 0, 0 if generated else handle, klass, *c.before[4:])
    s.calls[-1] = replace(c, command=0x2B, parameter_bytes=32 if kind == 1 else 48, before=before)
    return seq


@pytest.mark.parametrize("kind", [1, 2])
@pytest.mark.parametrize("klass", [0, 1, 0x41])
@pytest.mark.parametrize("generated", [False, True])
@pytest.mark.parametrize("native_batch", [False, True])
def test_only_public_root_class_and_generated_handle_outputs_are_normalized(
    kind, klass, generated, native_batch
):
    s = Scenario()
    root = normalized(s, kind=kind, klass=klass, generated=generated)
    obj = s.obj(101, 1001)
    retired = s.free(101)
    original = deepcopy(s.calls)
    batch = native.Batch(tuple(s.calls)) if native_batch else s.batch()
    value = m.replay(batch, EPOCH).record()
    assert value["clients"] == [dict(generation=root, created_at=2, native_retired_at=2 * retired)]
    assert value["references"][0]["generation"] == obj and not value["unresolved"]
    assert s.calls == original and not value["backend_qualified"]
    with pytest.raises(ValueError):
        physical.inventory(value)


@pytest.mark.parametrize(
    "fault",
    [
        "owner",
        "parent",
        "explicit-handle",
        "entry-class",
        "exit-class",
        "aux",
        "flags",
        "command",
        "size",
        "kind",
        "child",
    ],
)
def test_root_normalization_does_not_forgive_other_mutations_or_allocation_ABIs(fault):
    s = Scenario()
    if fault == "child":
        s.root(101)
        s.obj(101, 1001)
        c = s.calls[-1]
        s.calls[-1] = replace(
            c,
            command=0x2B,
            parameter_bytes=32,
            before=(*c.before[:3], 0, *c.before[4:]),
            after=(*c.after[:3], 0x41, *c.after[4:]),
        )
    else:
        normalized(s, generated=fault != "explicit-handle")
        c = s.calls[-1]
        index = {
            "owner": 0,
            "parent": 1,
            "explicit-handle": 2,
            "entry-class": 3,
            "exit-class": 3,
            "aux": 4,
            "flags": 5,
        }
        if fault in index:
            words = list(c.before if fault == "entry-class" else c.after)
            words[index[fault]] = 0x80 if "class" in fault else 202
            s.calls[-1] = replace(
                c, **{"before" if fault == "entry-class" else "after": tuple(words)}
            )
        else:
            s.calls[-1] = replace(
                c,
                **{
                    "command": dict(command=0x28),
                    "size": dict(parameter_bytes=56),
                    "kind": dict(kind=5),
                }[fault],
            )
    value = s.result()
    assert any(r["reason"] == "changed-input-scalars" for r in value["unresolved"])
    assert not value["backend_qualified"]


def test_failure_never_creates_a_normalized_client():
    s = Scenario()
    normalized(s)
    c = s.calls[0]
    s.calls[0] = replace(c, after=(*c.after[:6], 1, 0))
    value = s.result()
    assert not value["clients"] and value["unresolved"] == [
        dict(sequence=1, reason="failed-or-opaque-call")
    ]


def test_original_overlap_and_live_reuse_are_sticky_after_normalization():
    s = Scenario()
    normalized(s)
    s.obj(101, 1001)
    s.free(101)
    s.calls[0] = replace(s.calls[0], end=7)
    value = s.result()
    assert not value["clients"] and any(
        r["reason"] == "overlapping-mutation" for r in value["unresolved"]
    )
    s = Scenario()
    normalized(s)
    normalized(s)
    s.free(101)
    value = s.result()
    assert dict(sequence=2, reason="live-handle-reuse") in value["unresolved"]
    assert value["clients"][0]["native_retired_at"] is None


def test_normalized_cross_client_duplicate_survives_exporter_free_and_handle_reuse():
    s = Scenario()
    normalized(s)
    origin = s.obj(101, 1001)
    other = normalized(s, 202, pid=52, klass=1)
    alias = s.dup(202, 2001, 101, 1001, pid=52)
    s.free(101)
    normalized(s)
    s.obj(101, 1001)
    s.free(202, pid=52)
    value = s.result()
    a, b, c = value["references"]
    assert a["origin_generation"] == b["origin_generation"] == origin != c["origin_generation"]
    assert b["generation"] == alias and b["client_generation"] == other and b["native_retired_at"]
    assert not value["unresolved"]


class RootVM(RequestVM):
    def parents(self):
        self.pair(alloc(extended=True, obj=0, klass=0), alloc(extended=True, obj=ROOT, klass=0x41))
        self.pair(alloc(root=ROOT, parent=ROOT, obj=1001, klass=0x80))


def material(scope=None):
    return route_material(scope, _vm=RootVM)


@pytest.mark.parametrize("fault", [None, "size", "payload-size", "flags", "object", "policy"])
def test_only_exact_build_version_query_is_non_mutating_not_share_policy(fault):
    s = Scenario()
    normalized(s)
    s.add(6, 101, 101, 0x101, 0, 40)
    c = s.calls[-1]
    c = replace(c, command=0x2A, parameter_bytes=32)
    if fault == "size":
        c = replace(c, parameter_bytes=48)
    elif fault:
        words = list(c.before)
        index, value = {
            "payload-size": (4, 48),
            "flags": (3, 1),
            "object": (1, 999),
            "policy": (2, 0xD04),
        }[fault]
        words[index] = value
        if fault == "policy":
            words[4] = 12
        c = replace(c, before=tuple(words), after=tuple(words))
    s.calls[-1] = c
    s.free(101)
    value = s.result()
    if fault is None:
        assert not value["unresolved"] and value["clients"][0]["native_retired_at"] == 6
    else:
        assert dict(sequence=2, reason="unclassified-control") in value["unresolved"]
        assert value["clients"][0]["native_retired_at"] is None
    assert not value["backend_qualified"]
