"""TEST kernel VM for original RPC interval; no payload or authority."""

import struct

import pytest
from gpu_platform_agent import rm_dispatch_windows as windows
from gpu_platform_agent import rm_firmware_control_program as rpc
from test_rm_client_context_program import VM as ContextVM
from test_rm_dispatch_history import ACTOR
from test_rm_unix_registration_program import NVFP

ROOT, OBJECT, PAYLOAD = 101, 1001, 0xFFFF000012A00000


class VM(ContextVM):
    def row(self, i=0):
        return super().row(i)

    def __init__(self):
        self.firmware_ready = False
        super().__init__()
        self.task_hashes[35] = ({}, 32)
        self.firmware_ready = True

    def program(self, kind):
        if not self.firmware_ready:
            return super().program(kind)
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
            _unix_files=(30, 31, 32),
            _client_context=True,
            _firmware_control=True,
        )

    def start_control(self):
        self.opened()
        self.input = struct.pack("<4IQII", ROOT, OBJECT, rpc.CONTROL, 0, PAYLOAD, rpc.SIZE, 0)
        self.begin(self.input, command=0x2A, aliases={2: NVFP})

    def end_control(self):
        self.end(self.input, command=0x2A, aliases={2: NVFP})

    def rpc_event(
        self,
        kind,
        *,
        root=ROOT,
        obj=OBJECT,
        command=rpc.CONTROL,
        size=rpc.SIZE,
        pointer=PAYLOAD,
        status=0,
        worker=ACTOR,
    ):
        self.write(self.CONTEXT, bytes(272))
        if kind == "entry":
            for i, value in enumerate((1, root, obj, command, pointer, size)):
                self.put(self.CONTEXT + 8 * i, value)
        else:
            self.put(self.CONTEXT, status)
        return self.run(
            rpc.instructions(self.scope, (17, 18, 19), (21, 22, 23), 20, 35, kind), worker
        )


def test_exact_original_interval_status_no_payload_dereference_or_pointer_export():
    v = VM()
    v.start_control()
    v.rpc_event("entry")
    v.rpc_event("return")
    v.end_control()
    assert v.row() == (7, 0, 0, 0, 0, 3, rpc.TAG, 2)
    assert v.get(v.STATE + 48) == v.get(v.STATE + 32) == 0
    assert not v.task_hashes[35][0] and not v.hash
    assert struct.pack("<Q", PAYLOAD) not in v.read(v.DESCRIPTORS, 1024 * 64)


@pytest.mark.parametrize("status", [0, 1, 7, 0xFFFFFFFF])
def test_return_status_is_preserved_not_converted_to_success(status):
    v = VM()
    v.start_control()
    v.rpc_event("entry")
    v.rpc_event("return", status=status)
    v.end_control()
    assert v.row() == (7, status, 0, 0, 0, 3, rpc.TAG, 2)
    assert v.get(v.STATE + 48) == 0


def test_no_callback_is_unobserved_not_a_successful_firmware_return():
    v = VM()
    v.start_control()
    v.end_control()
    assert v.row() == (0, 0, 0, 0, 0, 0, rpc.TAG, 2)
    assert v.get(v.STATE + 48) == 0


@pytest.mark.parametrize(
    "field,value",
    [("root", 202), ("obj", 2002), ("command", rpc.CONTROL + 1), ("size", rpc.SIZE + 1)],
)
def test_unrelated_nested_return_cannot_complete_selected_original_RPC(field, value):
    v = VM()
    v.start_control()
    v.rpc_event("entry")
    v.rpc_event("entry", **{field: value})
    v.rpc_event("return", status=99)
    assert v.row()[5] == 1
    v.rpc_event("return")
    v.end_control()
    assert v.row() == (7, 0, 0, 0, 0, 3, rpc.TAG, 2) and v.get(v.STATE + 48) == 0


@pytest.mark.parametrize(
    "fault",
    [
        "missing-return",
        "duplicate",
        "null-pointer",
        "depth",
        "slot",
        "arg-copy",
        "phase",
        "insert",
        "delete",
        "stale",
        "task",
    ],
)
def test_partial_changed_reused_or_racing_original_witness_is_sticky_Gap(fault):
    v = VM()
    v.start_control()
    if fault == "insert":
        v.insert_failure = True
    v.rpc_event("entry", pointer=0 if fault == "null-pointer" else PAYLOAD)
    if fault == "duplicate":
        v.rpc_event("entry")
    if fault == "depth":
        for _ in range(8):
            v.rpc_event("entry", command=rpc.CONTROL + 1)
    if fault in {"slot", "arg-copy"}:
        v.put(next(iter(v.hash.values())) + (0 if fault == "slot" else 8), 99)
    if fault == "phase":
        v.put(v.DESCRIPTORS + 40, 99)
    if fault == "delete":
        v.delete_failure = True
    if fault == "stale":
        v.put(v.STATE, v.scope.epoch + 1)
    if fault == "task":
        v.task_current_pointer += 4096
    if fault != "missing-return":
        v.rpc_event("return")
    v.end_control()
    assert v.get(v.STATE + 48) != 0 or fault == "stale"


def test_callbacks_without_original_native_window_do_not_adopt_a_slot():
    v = VM()
    v.rpc_event("entry")
    v.rpc_event("return")
    assert not v.task_hashes[35][0] and v.get(v.STATE + 48) == 0


def test_unrelated_outer_RPC_return_never_supplies_matching_inner_status():
    v = VM()
    v.start_control()
    v.rpc_event("entry", command=rpc.CONTROL + 1)
    v.rpc_event("entry")
    v.rpc_event("return", status=7)
    v.rpc_event("return", status=99)
    v.end_control()
    assert v.row() == (7, 7, 0, 0, 0, 3, rpc.TAG, 2)
    assert not v.task_hashes[35][0] and v.get(v.STATE + 48) == 0


def test_repeated_matching_RPC_is_not_an_implicit_retry_of_the_original_witness():
    v = VM()
    v.start_control()
    v.rpc_event("entry")
    v.rpc_event("return")
    v.rpc_event("entry")
    assert v.get(v.STATE + 48) != 0


def test_descriptor_CAS_competitor_and_native_seal_are_not_successful_returns():
    v = VM()
    v.start_control()

    def compete(vm, address, op):
        if address == vm.DESCRIPTORS + 40 and op == 0xF1:
            vm.put(address, 99)
            vm.before_atomic = None

    v.before_atomic = compete
    v.rpc_event("entry")
    assert v.get(v.STATE + 48) != 0
    v = VM()
    v.start_control()
    v.rpc_event("entry")
    v.put(v.STATE + 8, 2)
    v.rpc_event("return")
    assert v.row()[5] == 1


@pytest.mark.parametrize("kind", ["entry", "return"])
def test_foreign_worker_has_no_adoption_or_matching_witness(kind):
    v = VM()
    v.start_control()
    v.rpc_event(kind, worker=ACTOR + 100)
    v.end_control()
    assert v.row() == (0, 0, 0, 0, 0, 0, rpc.TAG, 2)
    assert not v.task_hashes[35][0]
