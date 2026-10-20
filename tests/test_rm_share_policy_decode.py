"""Fresh synthetic original-call policy Raw, NOT a historical source upgrade."""

import struct
from copy import deepcopy
from dataclasses import fields

import pytest
from gpu_platform_agent import rm_share_policy_capture as capture
from gpu_platform_agent import rm_share_policy_decode as decode
from gpu_platform_agent import rm_task_page_decode as old
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_rm_os_descriptor_routes import material as route_material
from test_rm_root_class_normalization import RootVM
from test_rm_share_policy_program import complete
from test_rm_task_page_origins import tracescope


class PolicyVM(RootVM):
    def pair(self, before, after=None, **kw):
        if kw.get("command") == 0x27:
            before = struct.pack("<4IQII", 101, 101, 0xD04, 0, 0xFEDCBA9876543210, 12, 0)
            kw["command"] = 0x2A
            super().pair(before, **kw)
            self.write(self.DESCRIPTORS + 2 * 64, struct.pack("<8Q", *complete().row()))
        else:
            super().pair(before, after, **kw)


def material(scope=None):
    return dict(route_material(scope, _vm=PolicyVM), mode=capture.MODE)


def test_full_original_Raw_keeps_policy_but_never_whitelists_mutation_or_recipient():
    scope = tracescope()
    raw = material(scope)
    before = deepcopy(raw)
    value = decode.decode(raw, scope, current=lambda: scope)
    (policy,) = value.policies
    assert policy.invocation == (scope.capture_epoch, 3)
    assert policy.before == policy.after == (123, 1, 2, 0) and policy.returned_status == 0
    assert policy.unresolved == ("policy-recipients-and-delegation-history-unresolved",)
    owned = value.original.lineage.tasks.allocations.references
    assert any(reason == "unclassified-control" for _, reason in owned.unresolved)
    assert raw == before and not owned.backend_qualified
    assert all(getattr(value, f.name) is False for f in fields(value) if not f.init)
    with pytest.raises(ValueError):
        old.decode(dict(raw, mode=wire.TASK_PAGE_MODE), scope, current=lambda: scope)


@pytest.mark.parametrize(
    "offset,value", [(40, 3), (48, 0), (56, 1), (32, 7), (8, 1 << 24), (24, 1 << 24)]
)
def test_incomplete_corrupt_or_noncanonical_policy_is_not_hidden_by_derived_view(offset, value):
    scope = tracescope()
    raw = material(scope)
    fs = list(raw["frames"])
    row = bytearray(fs[2])
    struct.pack_into("<Q", row, 2 * 64 + offset, value)
    fs[2] = bytes(row)
    with pytest.raises(ValueError):
        decode.decode(dict(raw, frames=tuple(fs)), scope, current=lambda: scope)


@pytest.mark.parametrize(
    "fault",
    ["mode", "scope", "tail", "other-slot", "native-status", "header-flags", "missing-policy"],
)
def test_earlier_missing_corrupt_current_or_wrong_original_call_remains_Gap(fault):
    scope = tracescope()
    raw = material(scope)
    fs = list(raw["frames"])
    if fault == "mode":
        raw["mode"] = wire.TASK_PAGE_MODE
    elif fault == "tail":
        fs[2] = fs[2][:-1] + b"X"
    elif fault == "other-slot":
        row = bytearray(fs[2])
        row[:64] = row[128:192]
        fs[2] = bytes(row)
    elif fault in {"native-status", "header-flags"}:
        row = bytearray(fs[1])
        struct.pack_into("<I", row, 2 * 128 + (104 if fault == "native-status" else 60), 7)
        fs[1] = bytes(row)
    elif fault == "missing-policy":
        row = bytearray(fs[2])
        struct.pack_into("<8Q", row, 128, *([0] * 7), 2)
        fs[2] = bytes(row)
    with pytest.raises(ValueError):
        decode.decode(
            dict(raw, frames=tuple(fs)), scope, current=lambda: None if fault == "scope" else scope
        )


def test_new_diagnostic_cannot_enroll_as_existing_product_source_or_window_profile():
    assert capture.MODE not in history.PROFILES.values()
    with pytest.raises(ValueError):
        wire.frame_sizes(capture.MODE)
    n = capture._PolicyNative(lambda: None, tracescope())
    assert n._capacity() == 1024 and n.SHARE_POLICY is True
    assert len(history.PROFILES) > 10
