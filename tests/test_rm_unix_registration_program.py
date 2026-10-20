"""TEST kernel BPF VM: original nvfp state is not FD lifetime authority."""

import struct

import pytest
from gpu_platform_agent import rm_dispatch_windows as windows
from gpu_platform_agent import rm_unix_registration_program as reg
from gpu_platform_agent.rm_task_generations_program import START_OFFSET
from test_rm_dispatch_history import ACTOR
from test_rm_policy_copy_program import VM as CopyVM
from test_rm_task_generations import TASK

NVFP = 0xFFFF000012360000
CONTROL = 0xFFFF000012370000
FILE = 0xFFFF000012380000


class VM(CopyVM):
    def __init__(self):
        self.active_record_bytes = 64
        super().__init__()
        self.extra_reads.add((0, 4))
        self.task_public_reads |= {(NVFP + reg.CTL_OFFSET, 16), (NVFP + reg.TYPE_OFFSET, 4)}
        self.task_public_reads.add((TASK + 4096 + START_OFFSET, 8))
        self.put(TASK + 4096 + START_OFFSET, 1)
        self.write(NVFP, bytes(120))

    def program(self, kind):
        return windows.instructions(
            17,
            18,
            19,
            self.scope,
            kind,
            allocation_fd=20,
            task_binding=(21, 22, 23),
            task_incarnations=True,
            capacity=1024,
            _typed=True,
            _share_policy=True,
            _policy_copy=True,
            _unix_registration=True,
        )

    def set_nvfp(self, ctl=0, private=0, typ=0):
        for off, val, width in (
            (reg.CTL_OFFSET, ctl, 8),
            (reg.PRIV_OFFSET, private, 8),
            (reg.TYPE_OFFSET, typ, 4),
        ):
            self.put(NVFP + off, val, width)

    def registered(self, *, fd=3, status=0, before=(0, 0, 0), after=(CONTROL, FILE, 2)):
        data = struct.pack("<i", fd)
        self.set_nvfp(*before)
        self.begin(data, command=0xC9, aliases={2: NVFP})
        self.set_nvfp(*after)
        self.end(data, command=0xC9, status=status, aliases={2: NVFP})
        return self.row()


def test_original_kernel_selector_and_nvfp_snapshots_no_pointer_or_FD_number_export():
    v = VM()
    assert v.registered() == (1, 0, 0, 1, 2, 16, 4, 2)
    assert v.get(v.STATE + 48) == v.get(v.STATE + 32) == 0 and not v.hash
    raw = v.read(v.DESCRIPTORS, 1024 * 64)
    assert all(struct.pack("<Q", p) not in raw for p in (NVFP, CONTROL, FILE))
    assert (NVFP + reg.CTL_OFFSET - v.pointer, 16) in v.reads


@pytest.mark.parametrize("fd", [-1, -2, 0, 321])
def test_failed_registration_keeps_exact_original_unchanged_state(fd):
    v = VM()
    row = v.registered(fd=fd, status=7, after=(0, 0, 0))
    assert row == ((0 if fd == -1 else 2 if fd < 0 else 1), 0, 0, 0, 0, 7, 4, 2)
    assert v.get(v.STATE + 48) == 0


def test_failed_already_registered_keeps_prior_held_link_not_noop_or_release():
    v = VM()
    assert v.registered(status=7, before=(CONTROL, FILE, 2)) == (1, 1, 2, 1, 2, 31, 4, 2)


def test_different_private_pointers_with_same_presence_not_silently_same_identity():
    v = VM()
    row = v.registered(status=7, before=(CONTROL + 8, FILE + 8, 2))
    assert row[5] == 28  # type same, both private present; original pointers differ


@pytest.mark.parametrize("fault", ["selector", "read", "scope", "worker", "active", "phase"])
def test_original_changed_or_missing_snapshot_is_sticky_Gap(fault):
    v = VM()
    data = struct.pack("<i", 3)
    v.set_nvfp()
    v.begin(data, command=0xC9, aliases={2: NVFP})
    v.set_nvfp(CONTROL, FILE, 2)
    if fault == "selector":
        data = struct.pack("<i", 4)
    elif fault == "read":
        v.read_failure = True
    elif fault == "scope":
        v.put(v.STATE, v.scope.epoch + 1)
    elif fault == "active":
        v.hash.clear()
    elif fault == "phase":
        v.put(v.DESCRIPTORS + 128 + 56, 0)
    v.end(data, command=0xC9, aliases={2: NVFP}, worker=ACTOR + 1 if fault == "worker" else ACTOR)
    if fault == "worker":
        from gpu_platform_agent import rm_dispatch_window_decode as decode
        from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError

        assert v.seal() == 1
        projection = windows.project(v.scope, v.state, v.records, v.state, capacity=1024)
        assert all(projection["status"].values())
        assert struct.unpack_from("<7Q", v.state, 8)[-2:] == (0, 1)
        assert ACTOR in v.hash and ACTOR + 1 not in v.hash
        with pytest.raises(DiagnosticError, match="^rm-windows-gap$"):
            decode.decode(projection, v.scope, current=lambda: v.scope)
        return
    assert v.get(v.STATE + 48) != 0 or v.seal() == 0


@pytest.mark.parametrize("command,size", [(0xC9, 8), (0xCA, 4), (0xD4, 4)])
def test_nearby_unknown_ABI_does_not_read_nvfp_or_selector(command, size):
    v = VM()
    before = list(v.reads)
    data = bytes(size)
    v.begin(data, command=command, aliases={2: NVFP})
    v.end(data, command=command, aliases={2: NVFP})
    assert v.row() == (0, 0, 0, 0, 0, 0, 0, 2)
    added = v.reads[len(before) :]
    assert (0, 4) not in added
    assert all((NVFP + off - v.pointer, width) not in added for off, width in ((88, 16), (104, 4)))
