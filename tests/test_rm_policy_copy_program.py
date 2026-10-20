"""TEST kernel-memory BPF model; no user bytes/physical/source authority."""

import struct

import pytest
from gpu_platform_agent import rm_dispatch_windows as windows
from gpu_platform_agent import rm_policy_copy_program as program
from test_rm_dispatch_history import ACTOR
from test_rm_share_policy_program import PARAMS
from test_rm_share_policy_program import VM as HandlerVM

USER = 0xFEDCBA9876543210


class VM(HandlerVM):
    def __init__(self):
        super().__init__()
        self.extra_reads.add((16, 8))
        self.task_public_reads |= {(PARAMS, 8), (PARAMS + 8, 3)}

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
        )

    def copy(
        self,
        kind,
        *,
        source=USER,
        destination=PARAMS,
        length=12,
        status=0,
        target=123,
        access=1,
        typ=2,
        action=0,
        worker=ACTOR,
    ):
        self.write(self.CONTEXT, bytes(272))
        if kind.endswith("entry"):
            for off, value in ((0, destination), (8, source), (16, length)):
                self.put(self.CONTEXT + off, value)
        else:
            self.put(self.CONTEXT, status)
            if not status:
                self.write(PARAMS, struct.pack("<IIHB", target, access, typ, action) + b"X")
        return self.run(program.instructions(17, 18, 19, 20, self.scope, kind), worker)


def complete(*, copy_status=0, control_status=0, typ=2, action=0):
    v = VM()
    v.begin(v.header(), command=0x2A)
    v.copy("policy-copy-entry")
    v.copy("policy-copy-return", status=copy_status, typ=typ, action=action)
    v.end(v.header(status=control_status), command=0x2A)
    return v


@pytest.mark.parametrize("typ", range(8))
@pytest.mark.parametrize("action", [0, 1, 2, 4, 7])
def test_only_successful_copied_kernel_destination_after_return_no_padding_or_user_read(
    typ, action
):
    v = VM()
    v.begin(v.header(), command=0x2A)
    v.copy("policy-copy-entry")
    assert v.row() == (0, 0, 0, 0, 0, 3, 3, 1)
    assert not any(
        a in {PARAMS - v.pointer, PARAMS + 8 - v.pointer, USER - v.pointer} for a, _ in v.reads
    )
    v.copy("policy-copy-return", typ=typ, action=action)
    v.end(v.header(), command=0x2A)
    assert v.row() == (123 | 1 << 32, typ | action << 16, 0, 0, 0, 15, 3, 2)
    assert v.get(v.STATE + 48) == v.get(v.STATE + 32) == 0
    assert (PARAMS - v.pointer, 8) in v.reads and (PARAMS + 8 - v.pointer, 3) in v.reads
    assert all(a != USER - v.pointer for a, _ in v.reads)
    assert struct.pack("<Q", PARAMS) not in v.read(v.DESCRIPTORS, 65536)


@pytest.mark.parametrize("status", [1, 7, 0xFFFFFFFF])
def test_failed_or_partial_copy_never_reads_or_invents_payload(status):
    v = complete(copy_status=status, control_status=7)
    assert v.row() == (0, 0, status, 7, 0, 15, 3, 2)
    assert not any(a in {PARAMS - v.pointer, PARAMS + 8 - v.pointer} for a, _ in v.reads)
    assert v.get(v.STATE + 48) == 0


@pytest.mark.parametrize(
    "fault", ["source", "length", "wrong-worker", "outside-native", "other-command"]
)
def test_unrelated_copy_is_not_adopted_by_size_or_worker_and_missing_original_stays_Gap(fault):
    v = VM()
    if fault != "outside-native":
        v.begin(v.header(), command=0x2A if fault != "other-command" else 0x2B)
    kw = (
        {"source": USER + 8}
        if fault == "source"
        else {"length": 11}
        if fault == "length"
        else {"worker": ACTOR + 1}
        if fault == "wrong-worker"
        else {}
    )
    v.copy("policy-copy-entry", **kw)
    v.copy("policy-copy-return", **kw)
    assert not any(a in {PARAMS - v.pointer, PARAMS + 8 - v.pointer} for a, _ in v.reads)
    if fault not in {"outside-native", "other-command"}:
        v.end(v.header(), command=0x2A)
        assert v.get(v.STATE + 48)


@pytest.mark.parametrize(
    "fault",
    [
        "nested",
        "missing-return",
        "missing-entry",
        "double-copy",
        "read",
        "worker-row",
        "native-slot",
        "CAS",
        "epoch",
        "copy-status-to-control",
    ],
)
def test_missing_reentrant_reused_current_or_publication_failure_is_original_Gap(fault):
    v = VM()
    v.begin(v.header(), command=0x2A)
    if fault != "missing-entry":
        v.copy("policy-copy-entry")
    if fault == "nested":
        v.copy("policy-copy-entry", source=USER + 8, length=5)
    elif fault == "read":
        v.read_failure = True
    elif fault == "worker-row":
        v.put(v.RECORDS + 2 * 128 + 8, ACTOR + 1)
    elif fault == "native-slot":
        v.put(v.hash[ACTOR], 1025)
    elif fault == "CAS":

        def race(vm, address, operation):
            if address == vm.DESCRIPTORS + 2 * 64 + 40:
                vm.put(address, 1)

        v.before_atomic = race
    elif fault == "epoch":

        def revoke(vm, address, size):
            if address == PARAMS:
                vm.put(vm.STATE, vm.scope.epoch + 1)

        v.before_read = revoke
    if fault != "missing-return":
        v.copy("policy-copy-return")
    if fault == "double-copy":
        v.copy("policy-copy-entry")
        v.copy("policy-copy-return")
    v.before_atomic = v.before_read = None
    v.read_failure = False
    v.put(v.STATE, v.scope.epoch)
    if fault == "copy-status-to-control":
        v.put(v.DESCRIPTORS + 2 * 64 + 40, 3)  # uncompleted return cannot be wrapper-completed
    v.end(v.header(), command=0x2A)
    assert v.get(v.STATE + 48) and v.get(v.STATE + 32) == 0
