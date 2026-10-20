"""Fresh TEST copied-policy Raw only; never actual allocation/recipient proof."""

import struct
from copy import deepcopy
from dataclasses import fields

import pytest
from gpu_platform_agent import rm_policy_copy_capture as capture
from gpu_platform_agent import rm_policy_copy_decode as decode
from gpu_platform_agent import rm_share_policy_decode as old_policy
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_joint_history_transport import coverage
from test_rm_os_descriptor_routes import material as route_material
from test_rm_policy_copy_program import complete
from test_rm_root_class_normalization import RootVM
from test_rm_task_page_origins import tracescope


def material(scope=None, *, copy_status=0, control_status=0):
    class PolicyVM(RootVM):
        def pair(self, before, after=None, **kw):
            if kw.get("command") == 0x27:
                before = struct.pack("<4IQII", 101, 101, 0xD04, 0, 0xFEDCBA9876543210, 12, 0)
                after = before[:-4] + struct.pack("<I", control_status)
                kw["command"] = 0x2A
                super().pair(before, after, **kw)
                self.write(
                    self.DESCRIPTORS + 128,
                    struct.pack(
                        "<8Q",
                        *complete(copy_status=copy_status, control_status=control_status).row(),
                    ),
                )
            else:
                super().pair(before, after, **kw)

    return dict(route_material(scope, _vm=PolicyVM), mode=wire.POLICY_COPY_MODE)


@pytest.mark.parametrize("copy_status,control_status", [(0, 0), (0, 7), (7, 7)])
def test_copied_request_and_status_preserved_without_whitelisting_policy(
    copy_status, control_status
):
    scope = tracescope()
    raw = material(scope, copy_status=copy_status, control_status=control_status)
    before = deepcopy(raw)
    result = decode.decode(raw, scope, current=lambda: scope)
    (p,) = result.policies
    assert (
        p.invocation == (scope.capture_epoch, 3)
        and p.copy_status == copy_status
        and p.control_status == control_status
    )
    assert p.copied_request == (None if copy_status else (123, 1, 2, 0))
    assert "policy-recipients-and-delegation-history-unresolved" in p.unresolved
    assert result.original.lineage.tasks.allocations.references.unresolved and raw == before
    assert all(getattr(result, f.name) is False for f in fields(result) if not f.init)
    with pytest.raises(ValueError):
        old_policy.decode(raw, scope, current=lambda: scope)


@pytest.mark.parametrize(
    "offset,value", [(40, 3), (48, 2), (56, 1), (24, 7), (8, 1 << 24), (16, 1 << 32), (32, 1)]
)
def test_incomplete_or_misclassified_policy_row_cannot_be_hidden_by_derived_view(offset, value):
    scope = tracescope()
    raw = material(scope)
    fs = list(raw["frames"])
    r = bytearray(fs[2])
    struct.pack_into("<Q", r, 128 + offset, value)
    fs[2] = bytes(r)
    with pytest.raises(ValueError):
        decode.decode(dict(raw, frames=tuple(fs)), scope, current=lambda: scope)


@pytest.mark.parametrize("fault", ["failed-copy-bytes", "tail", "mode", "current"])
def test_failed_copy_payload_original_tail_mode_and_currentness_not_forgiven(fault):
    scope = tracescope()
    raw = material(scope)
    fs = list(raw["frames"])
    if fault == "failed-copy-bytes":
        r = bytearray(fs[2])
        struct.pack_into("<Q", r, 128 + 16, 7)
        fs[2] = bytes(r)
    elif fault == "tail":
        fs[2] = fs[2][:-1] + b"X"
    elif fault == "mode":
        raw["mode"] = wire.TASK_PAGE_MODE
    with pytest.raises(ValueError):
        decode.decode(
            dict(raw, frames=tuple(fs)),
            scope,
            current=lambda: None if fault == "current" else scope,
        )


def test_registered_exact_mode_same_frames_33_links_and_no_generic_capture_type():
    assert history.PROFILES[history.POLICY_COPY_PROFILE] == capture.MODE == wire.POLICY_COPY_MODE
    assert wire.frame_sizes(capture.MODE) == wire.frame_sizes(wire.TASK_PAGE_MODE)
    rows = coverage(capture.MODE)
    assert len(rows) == 33
    wire.links(rows, mode=capture.MODE)
    with pytest.raises(ValueError):
        wire.links(rows[:-2], mode=capture.MODE)
    with pytest.raises(ValueError):
        wire.links(rows, mode=wire.TASK_PAGE_MODE)
    n = capture._CopyPolicyNative(lambda: None, tracescope())
    assert n._capacity() == 1024 and n.POLICY_COPY is n.SHARE_POLICY is True


@pytest.mark.parametrize("fault", [None, "subclass", "noncompact", "late-arm"])
def test_exact_copy_native_is_connected_to_compact_typed_graph_not_generic_subclasses(fault):
    from gpu_platform_agent.runtime_rm_resource_graph import _System

    scope = tracescope()
    cls = capture._CopyPolicyNative
    if fault == "subclass":

        class NotQualified(cls):
            pass

        cls = NotQualified
    native = cls(lambda: None, scope)
    native._fresh = lambda: None
    native.started, native.closed, native.arm_attempted = True, False, fault == "late-arm"
    native.task_binding = (21, 22, 23)

    def create():
        return _System(
            lambda: None,
            scope.group_id,
            scope.level,
            native=native,
            native_graph=True,
            compact=fault != "noncompact",
            guard_pages=True,
            native_page_sites=True,
            task_page_origins=True,
        )

    if fault is None:
        assert create().native is native
    else:
        with pytest.raises(ValueError):
            create()
