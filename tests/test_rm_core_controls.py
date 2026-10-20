"""Core classification is not a Unix FD, GPU attachment or return witness."""

# ruff: noqa: F401,F811

import struct
from copy import deepcopy
from dataclasses import fields, replace

import pytest
import test_policy_copy_s1 as prior_s1
from gpu_platform_agent import rm_core_controls as m
from gpu_platform_agent import rm_policy_copy_decode as copied
from gpu_platform_agent import rm_resource_ownership as owned
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected
from test_policy_copy_s1 import (  # noqa: F401
    elf,
    gpu_setup,
    handler_setup,
    head,
    image_native,
    inputs,
    installed,
    native_os,
    native_setup,
    prepared,
    sensor,
    setup,
    target,
)
from test_rm_inherited_policy import policy, replay
from test_rm_os_descriptor_routes import material as route_material
from test_rm_resource_ownership import EPOCH, Scenario
from test_rm_root_class_normalization import RootVM
from test_rm_task_page_origins import tracescope
from test_runtime_rm_history_capture import start


def query(s, spec, *, root=101, obj=None):
    cls, cmd, size, _ = spec
    if obj is None:
        obj = root if cls == 0x41 else 1001
    seq = s.add(6, root, obj, cmd, 0, size)
    s.calls[-1] = replace(s.calls[-1], command=0x2A, parameter_bytes=32)
    return seq


@pytest.mark.parametrize("spec", m.SPECS)
def test_exact_resource_class_and_ABI_keeps_Unix_FD_obligation(spec):
    s = Scenario()
    root = s.root(101)
    obj = root if spec[0] == 0x41 else s.add(2, 101, 101, 1001, spec[0])
    q = query(s, spec)
    retired = s.free(101)
    before = deepcopy(s.calls)
    value, history = replay(s, [])
    (item,) = history.core_controls
    assert item.invocation == (EPOCH, q) and item.resource_generation == (EPOCH, obj)
    assert (item.class_id, item.control, item.payload_bytes, item.meaning) == spec
    assert "unix-FD-lifetime-and-registered-links-unobserved" in item.unresolved
    assert item.public_wrapper_route == "RmGetDeviceFd-default-skip-device-ref"
    assert ("unix-device-attachment-and-rollback-unobserved" in item.unresolved) == (
        spec[1] == 0x215
    )
    assert all(getattr(item, f.name) is False for f in fields(item) if not f.init)
    assert value.clients[0][2] == 2 * retired and not value.unresolved and s.calls == before
    assert not value.physical_authority and not history.complete_policy_or_delegation_history
    legacy = owned.replay(s.batch(), EPOCH, _capacity=1024)
    if spec[1] in owned.READS:
        # GID/GPU queries already had number-only legacy classification.
        # Preserve that record; the explicit path now binds class and ABI.
        assert legacy.clients[0][2] == 2 * retired and not legacy.unresolved
    else:
        assert legacy.clients[0][2] is None and (q, "unclassified-control") in legacy.unresolved


@pytest.mark.parametrize("spec", m.SPECS)
@pytest.mark.parametrize(
    "fault",
    [
        "command",
        "header-size",
        "flags",
        "padding",
        "status",
        "rm-status",
        "input",
        "class",
        "payload-size",
    ],
)
def test_no_nearby_ABI_class_flags_or_failed_control_whitelist(spec, fault):
    s = Scenario()
    s.root(101)
    if spec[0] != 0x41:
        s.add(2, 101, 101, 1001, spec[0])
    query(s, spec)
    call = s.calls[-1]
    cls = spec[0]
    if fault == "command":
        call = replace(call, command=0x28)
    elif fault == "header-size":
        call = replace(call, parameter_bytes=48)
    elif fault == "class":
        cls = 0x81 if spec[0] == 0x80 else 0x80
    else:
        a, b = list(call.before), list(call.after)
        if fault in {"flags", "padding", "payload-size"}:
            index = {"flags": 3, "padding": 5, "payload-size": 4}[fault]
            a[index] += 1
            b[index] += 1
        elif fault in {"status", "rm-status"}:
            b[6 if fault == "status" else 7] = 1
        else:
            b[0] += 1
        call = replace(call, before=tuple(a), after=tuple(b))
    assert m.classify(call, cls, (EPOCH, 1)) is None


@pytest.mark.parametrize(
    "fault", ["missing-root", "wrong-object", "retired", "later-object", "prior-opaque"]
)
def test_Core_class_must_come_from_original_live_generation_not_late_adoption(fault):
    s = Scenario()
    if fault != "missing-root":
        s.root(101)
    if fault not in {"missing-root", "later-object"}:
        s.add(2, 101, 101, 1001, 0x80 if fault == "wrong-object" else 0xCB33)
    if fault == "retired":
        s.free(101, 1001)
    if fault == "prior-opaque":
        s.add(0, 101)
    q = query(s, m.SPECS[-1])
    if fault == "later-object":
        s.add(2, 101, 101, 1001, 0xCB33)
    s.free(101)
    value, h = replay(s, [])
    assert not h.core_controls and value.unresolved
    assert (q, "unclassified-control") in value.unresolved or (
        q,
        "uncertain-client-history",
    ) in value.unresolved


def test_reused_object_handle_uses_new_class_and_prior_generation_stays_retired():
    s = Scenario()
    s.root(101)
    first = s.add(2, 101, 101, 1001, 0xCB33)
    query(s, m.SPECS[-1])
    retired = s.free(101, 1001)
    s.add(2, 101, 101, 1001, 0x80)
    q = query(s, m.SPECS[-1])
    value, h = replay(s, [])
    assert len(h.core_controls) == 1 and h.core_controls[0].resource_generation == (EPOCH, first)
    assert value.references[0][6] == retired * 2 and (q, "unclassified-control") in value.unresolved


def test_query_overlap_with_policy_is_not_silently_read_only_or_return_ordered():
    s = Scenario()
    s.root(101)
    p = policy(s)
    q = query(s, m.SPECS[0])
    s.calls[1] = replace(s.calls[1], end=7)
    value, h = replay(s, [p])
    assert not h.changes and not h.core_controls
    assert (q, "overlapping-mutation") in value.unresolved


@pytest.mark.parametrize(
    "token", [(EPOCH, True), (EPOCH, 0), (EPOCH, 1025), ("00000000-0000-4000-8000-000000000002", 1)]
)
def test_foreign_or_noncanonical_original_generation_is_rejected(token):
    s = Scenario()
    s.root(101)
    query(s, m.SPECS[0])
    with pytest.raises(ValueError):
        m.classify(s.calls[-1], 0x41, token)


class CoreVM(RootVM):
    def pair(self, before, after=None, **kw):
        if kw.get("command") == 0x27:
            before = struct.pack("<4IQII", 101, 101, 0x1F0, 0, 0xFEDCBA9876543210, 4, 0)
            after = before
            kw["command"] = 0x2A
        return super().pair(before, after, **kw)


def core_material(scope):
    return dict(route_material(scope, _vm=CoreVM), mode=copied.POLICY_COPY_MODE)


def test_fresh_synthetic_query_Raw_preserves_legacy_and_refines_existing_native_path():
    scope = tracescope()
    raw = core_material(scope)
    before = deepcopy(raw)
    result = copied.decode(raw, scope, current=lambda: scope)
    assert not result.policies and len(result.policy_history.core_controls) == 1
    assert result.original.lineage.tasks.allocations.references.references[0][6] is None
    assert result.allocations.references.references[0][6] == 8 and raw == before
    assert not result.policy_history.core_controls[0].complete_Unix_FD_lifetime


@pytest.mark.parametrize("installed", [False, prior_s1.V2], indirect=True)
def test_Core_query_only_after_same_original_COMMIT_and_no_FD_or_physical_closure(
    sensor, monkeypatch
):
    monkeypatch.setattr(prior_s1, "material", core_material)
    s = start(sensor)
    s.retain(expected_head=s.recorder.journal.state()["head"])
    value = s.last_policy_copy
    assert len(value.policy_history.core_controls) == 1 and not value.policies
    assert value.allocations.references.references[0][6] == 8
    assert not value.policy_history.core_controls[0].complete_Unix_FD_lifetime
    assert s.last_user_task_view is None and not value.physical_authority
    s.close(reason="Planned", expected_head=s.recorder.journal.state()["head"])


@pytest.mark.parametrize("installed", [False, prior_s1.V2], indirect=True)
def test_fixed_Core_interpretation_cannot_reopen_original_closed_Gap(sensor, monkeypatch):
    monkeypatch.setattr(prior_s1, "material", core_material)
    s = start(sensor)
    original = prior_s1.m.policy_copy.decode

    def rejected(*a, **kw):
        raise DiagnosticError("TEST original Core interpretation")

    monkeypatch.setattr(prior_s1.m.policy_copy, "decode", rejected)
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    entry = s.recorder._entry(s.MODE)
    assert entry["end"]["reason"] == "Gap" and entry["cleanup"]["resources_closed"]
    monkeypatch.setattr(prior_s1.m.policy_copy, "decode", original)
    assert original(
        dict(
            mode=s.MODE,
            frames=tuple(bytes.fromhex(f) for f in entry["raw"]["frames"]),
            status=entry["raw"]["status"],
        ),
        s.scope,
        current=lambda: s.scope,
    ).policy_history.core_controls
    before = list(sensor[1])
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    assert before == sensor[1] and s.recorder._entry(s.MODE) == entry
