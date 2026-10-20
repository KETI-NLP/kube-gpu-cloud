"""Fresh synthetic original registration Raw; no FD generation authority."""

import struct
from copy import deepcopy
from dataclasses import fields, replace

import pytest
from gpu_platform_agent import rm_policy_copy_decode as old
from gpu_platform_agent import rm_unix_registration_decode as m
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_joint_history_transport import coverage
from test_rm_os_descriptor_routes import material as route_material
from test_rm_root_class_normalization import RootVM
from test_rm_task_page_origins import tracescope
from test_rm_unix_registration_program import CONTROL, FILE, VM


def material(scope=None, *, fd=3, status=0, before=(0, 0, 0), after=(CONTROL, FILE, 2)):
    class RegistrationVM(RootVM):
        def pair(self, first, last=None, **kw):
            if kw.get("command") == 0x27:
                data = struct.pack("<i", fd)
                super().pair(data, data, command=0xC9, status=status)
                v = VM()
                row = v.registered(fd=fd, status=status, before=before, after=after)
                self.write(self.DESCRIPTORS + 128, struct.pack("<8Q", *row))
            else:
                super().pair(first, last, **kw)

    return dict(route_material(scope, _vm=RegistrationVM), mode=wire.UNIX_REGISTRATION_MODE)


@pytest.mark.parametrize(
    "status,before,after",
    [
        (0, (0, 0, 0), (CONTROL, FILE, 2)),
        (7, (0, 0, 0), (0, 0, 0)),
        (7, (CONTROL, FILE, 2), (CONTROL, FILE, 2)),
        (7, (0, 0, 1), (0, 0, 1)),
        (7, (0, 0, 0), (CONTROL, FILE, 2)),
    ],
)
def test_original_call_task_and_snapshots_keep_unobserved_FD_lifetime(status, before, after):
    scope = tracescope()
    raw = material(scope, status=status, before=before, after=after)
    saved = deepcopy(raw)
    value = m.decode(raw, scope, current=lambda: scope)
    (item,) = value.registrations
    assert (
        item.invocation == (scope.capture_epoch, 3)
        and item.invoking_task_generation[0] == scope.capture_epoch
    )
    assert item.rm_status == status and item.unresolved and raw == saved
    assert all(getattr(item, f.name) is False for f in fields(item) if not f.init)
    assert not value.physical_authority and not value.accounting_eligible
    assert ("state-changed-across-failed-registration" in item.unresolved) == (
        bool(status) and before != after
    )
    assert value.original.original.lineage.tasks.allocations.native.calls[2].kind == 0
    assert (3, "failed-or-opaque-call") in value.original.allocations.references.unresolved
    with pytest.raises(ValueError):
        old.decode(dict(raw, mode=wire.POLICY_COPY_MODE), scope, current=lambda: scope)


@pytest.mark.parametrize(
    "fault",
    [
        "tag",
        "phase",
        "fd",
        "type",
        "presence",
        "flags",
        "missing-change",
        "false-equality",
        "failed-success-state",
        "mode",
        "current",
        "tail",
    ],
)
def test_missing_uncommitted_or_inconsistent_registration_cannot_be_retrofit(fault):
    scope = tracescope()
    raw = material(scope)
    fs = list(raw["frames"])
    r = bytearray(fs[2])
    row = list(struct.unpack_from("<8Q", r, 128))
    if fault == "tag":
        row[6] = 0
    elif fault == "phase":
        row[7] = 1
    elif fault == "fd":
        row[0] = 0
    elif fault == "type":
        row[4] = 3
    elif fault == "presence":
        row[3] = 2
    elif fault == "flags":
        row[5] = 32
    elif fault == "missing-change":
        row[5] |= 4
    elif fault == "false-equality":
        row[5] |= 1
    elif fault == "failed-success-state":
        row[3] = 0
    elif fault == "mode":
        raw["mode"] = wire.POLICY_COPY_MODE
    elif fault == "tail":
        r[-1] = 1
    struct.pack_into("<8Q", r, 128, *row)
    fs[2] = bytes(r)
    with pytest.raises(ValueError):
        m.decode(
            dict(raw, frames=tuple(fs)),
            scope,
            current=lambda: None if fault == "current" else scope,
        )


def test_registration_has_explicit_profile_same_frames_links_and_no_global_ABI_widening():
    from gpu_platform_agent.rm_dispatch_history import SPECS

    assert (0xC9, 4) not in SPECS
    assert history.PROFILES[history.UNIX_REGISTRATION_PROFILE] == wire.UNIX_REGISTRATION_MODE
    assert wire.frame_sizes(wire.UNIX_REGISTRATION_MODE) == wire.frame_sizes(wire.POLICY_COPY_MODE)
    links = coverage(wire.UNIX_REGISTRATION_MODE)
    assert len(links) == 33
    wire.links(links, mode=wire.UNIX_REGISTRATION_MODE)
    with pytest.raises(ValueError):
        wire.links(links[:-1], mode=wire.UNIX_REGISTRATION_MODE)


def test_original_scope_currentness_is_not_the_FD_or_client_identity():
    scope = tracescope()
    raw = material(scope)
    with pytest.raises(ValueError):
        m.decode(
            raw, scope, current=lambda: replace(scope, source_revision=scope.source_revision + 1)
        )


def test_private_active_value_growth_is_exact_profile_only_and_pinned_before_IO():
    from gpu_platform_agent.rm_policy_copy_capture import _CopyPolicyNative
    from gpu_platform_agent.rm_unix_registration_capture import _RegistrationNative

    for cls, size in ((_CopyPolicyNative, 32), (_RegistrationNative, 64)):
        n = cls(lambda: None, tracescope())
        assert n._capacity() == 1024 and n.ACTIVE_RECORD_BYTES == size
        n.ACTIVE_RECORD_BYTES = 64 if size == 32 else 32
        with pytest.raises(ValueError):
            n._capacity()


@pytest.mark.parametrize("fault", [None, "subclass", "noncompact", "late-arm"])
def test_exact_registration_native_only_in_original_compact_typed_graph(fault):
    from gpu_platform_agent.rm_unix_registration_capture import _RegistrationNative
    from gpu_platform_agent.runtime_rm_resource_graph import _System

    scope = tracescope()
    cls = _RegistrationNative
    if fault == "subclass":

        class NotQualified(cls):
            pass

        cls = NotQualified
    n = cls(lambda: None, scope)
    n._fresh = lambda: None
    n.started, n.closed, n.arm_attempted = True, False, fault == "late-arm"
    n.task_binding = (21, 22, 23)

    def create():
        return _System(
            lambda: None,
            scope.group_id,
            scope.level,
            native=n,
            native_graph=True,
            compact=fault != "noncompact",
            guard_pages=True,
            native_page_sites=True,
            task_page_origins=True,
        )

    if fault is None:
        assert create().native is n
    else:
        with pytest.raises(ValueError):
            create()
