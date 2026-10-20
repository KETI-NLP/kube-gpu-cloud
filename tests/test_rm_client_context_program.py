"""TEST original root/native/task, not cached-client or GPU authority."""

import struct

import pytest
from gpu_platform_agent import rm_client_context_program as context
from gpu_platform_agent import rm_dispatch_windows as windows
from test_rm_allocation_inventory import ROOT
from test_rm_dispatch_completion import alloc
from test_rm_dispatch_history import ACTOR
from test_rm_unix_file_program import VM as FileVM
from test_rm_unix_registration_program import CONTROL, FILE, NVFP

CLIENT = 0xFFFF000012400000
RETURNS = (0xFFFF000050000084, 0xFFFF0000500000A4)


class VM(FileVM):
    def parents(self):
        pass

    def __init__(self):
        self.client_ready = False
        super().__init__()
        self.active_record_bytes = 128
        self.client_ready = True
        self.task_current_pointer = self.worker_tasks[ACTOR]
        self.write(CLIENT, bytes(624))
        self.put(CLIENT + 280, ACTOR >> 32, 4)
        self.put(CLIENT + 400, NVFP)
        self.task_public_reads |= {(CLIENT + 280, 4), (CLIENT + 400, 8)}

    def program(self, kind):
        if not self.client_ready:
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
        )

    def start_root(self, *, klass=0, extended=True):
        self.input = alloc(extended=extended, obj=0, klass=klass)
        self.output = alloc(extended=extended, obj=ROOT, klass=0x41)
        self.begin(self.input, aliases={2: NVFP})

    def complete_root(self, *, status=0):
        self.end(self.output, aliases={2: NVFP}, status=status)

    def context_event(
        self, kind, *, lr=None, pid=ACTOR >> 32, worker=ACTOR, client=CLIENT, length=100
    ):
        self.write(self.CONTEXT, bytes(272))
        name = kind.startswith("name")
        if not kind.endswith("return"):
            self.put(self.CONTEXT + 30 * 8, RETURNS[1 if name else 0] if lr is None else lr)
            if name:
                self.put(self.CONTEXT, client + 416)
                self.put(self.CONTEXT + 8, length)
                self.put(self.CONTEXT + 23 * 8, client)
            else:
                self.put(self.CONTEXT + 19 * 8, client)
        else:
            self.put(self.CONTEXT, pid)
        return self.run(
            context.instructions(self.scope, (17, 18, 19), (21, 22, 23), 30, kind, RETURNS), worker
        )

    def assigned(self):
        for kind in ("pid-entry", "pid-return", "name-entry", "name-return"):
            self.context_event(kind)

    def meta(self, index=0):
        return struct.unpack_from("<2I", self.records, index * 128 + 120)


@pytest.mark.parametrize("extended", [False, True])
@pytest.mark.parametrize("klass", [0, 1, 0x41])
def test_original_stored_PID_and_OSInfo_same_native_task_not_getter_guess(extended, klass):
    v = VM()
    v.opened()
    v.start_root(klass=klass, extended=extended)
    v.assigned()
    v.complete_root()
    assert v.meta() == (0xC11F0101, ACTOR >> 32)
    assert v.get(v.STATE + 48) == 0 and not v.hash
    assert all(struct.pack("<Q", p) not in v.records for p in (CLIENT, NVFP))


def test_other_known_OSInfo_generation_is_distinct_from_original_source():
    v = VM()
    v.opened()
    v.opened(CONTROL, filp=FILE)
    v.put(CLIENT + 400, CONTROL)
    v.start_root()
    v.assigned()
    v.complete_root()
    assert v.meta() == (0xC12F0201, ACTOR >> 32) and v.get(v.STATE + 48) == 0


def test_unobserved_OSInfo_is_unknown_not_adopted_from_client_pointer():
    v = VM()
    v.opened()
    v.put(CLIENT + 400, CONTROL)
    v.start_root()
    v.assigned()
    v.complete_root()
    assert v.meta() == (0xC12F0001, ACTOR >> 32) and len(v.task_hashes[30][0]) == 1


@pytest.mark.parametrize("kind", ["pid", "name"])
def test_unrelated_nested_getter_return_cannot_finish_original_selected_call(kind):
    v = VM()
    v.opened()
    v.start_root()
    v.context_event("pid-entry")
    if kind == "name":
        v.context_event("pid-return")
        v.context_event("name-entry")
    v.context_event(kind + "-entry", lr=RETURNS[0] + 8)
    v.context_event(kind + "-return", pid=999)
    v.context_event(kind + "-return")
    if kind == "pid":
        v.context_event("name-entry")
        v.context_event("name-return")
    v.complete_root()
    assert v.meta() == (0xC11F0101, ACTOR >> 32) and v.get(v.STATE + 48) == 0


@pytest.mark.parametrize(
    "fault",
    [
        "get-return-missing",
        "name-return-missing",
        "wrong-LR",
        "wrong-worker",
        "wrong-PID",
        "wrong-client",
        "wrong-buffer-size",
        "PID-store-different",
        "OSInfo-null",
        "OSInfo-error",
        "read-failed",
        "stored-PID-changed",
        "stored-OSInfo-changed",
        "OS-generation-ended",
        "duplicate-selected",
        "depth-overflow",
        "scope-revoked",
    ],
)
def test_missing_changed_nested_or_wrong_source_is_sticky_original_Gap(fault):
    v = VM()
    v.opened()
    v.start_root()
    v.context_event("pid-entry", lr=RETURNS[0] + 8 if fault == "wrong-LR" else None)
    if fault == "duplicate-selected":
        v.context_event("pid-entry")
    if fault == "depth-overflow":
        for _ in range(8):
            v.context_event("pid-entry", lr=RETURNS[0] + 8)
    if fault != "get-return-missing":
        v.context_event(
            "pid-return",
            pid=99 if fault == "wrong-PID" else ACTOR >> 32,
            worker=ACTOR + 100 if fault == "wrong-worker" else ACTOR,
        )
    if fault == "PID-store-different":
        v.put(CLIENT + 280, 99, 4)
    if fault == "OSInfo-null":
        v.put(CLIENT + 400, 0)
    if fault == "OSInfo-error":
        v.put(CLIENT + 400, 2**64 - 14)
    if fault == "read-failed":
        v.read_failure = True
    if fault == "scope-revoked":
        v.put(v.STATE, v.scope.epoch + 1)
    v.context_event(
        "name-entry",
        client=CLIENT + 8 if fault == "wrong-client" else CLIENT,
        length=99 if fault == "wrong-buffer-size" else 100,
    )
    if fault == "stored-PID-changed":
        v.put(CLIENT + 280, 99, 4)
    if fault == "stored-OSInfo-changed":
        v.put(CLIENT + 400, CONTROL)
    if fault == "OS-generation-ended":
        v.freed()
    if fault != "name-return-missing":
        v.context_event("name-return")
    v.complete_root()
    if fault == "scope-revoked":
        from gpu_platform_agent import rm_dispatch_window_decode
        from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError

        raw = windows.project(v.scope, v.state, v.records, v.state, capacity=1024)
        assert raw["status"]["scope_matches"] is False
        with pytest.raises(DiagnosticError, match="^rm-windows-drift$"):
            rm_dispatch_window_decode.decode(raw, v.scope, current=lambda: v.scope)
    else:
        assert v.get(v.STATE + 48) != 0


def test_failed_root_before_constructor_stays_unobserved_not_task_PID_fallback():
    v = VM()
    v.opened()
    v.start_root()
    v.complete_root(status=7)
    assert v.meta() == (0xC1000001, 0) and v.get(v.STATE + 48) == 0


def test_non_root_native_stays_explicit_no_cached_context():
    v = VM()
    v.opened()
    v.begin(bytes(4), command=0x7E, aliases={2: NVFP})
    v.assigned()
    v.end(bytes(4), command=0x7E, aliases={2: NVFP})
    assert v.meta() == (0xC1000001, 0) and v.get(v.STATE + 48) == 0


def test_unrelated_getters_before_selected_constructor_leave_no_pending_depth():
    v = VM()
    v.opened()
    v.start_root()
    for k in ("pid", "name"):
        v.context_event(k + "-entry", lr=RETURNS[0] + 8)
        v.context_event(k + "-return", pid=999)
    v.assigned()
    v.complete_root()
    assert v.get(v.STATE + 48) == 0


@pytest.mark.parametrize("op", [0, 1, 0x40])
@pytest.mark.parametrize("value", [1, -1])
def test_TEST_VM_atomic32_never_overwrites_adjacent_pairing_word(op, value):
    v = VM()
    address = v.COUNTERS
    v.put(address, 0xFFFFFFFF, 4)
    v.put(address + 4, 0xDEADBEEF, 4)
    words = [
        (0x18, 1, 0, address),
        (0, 0, 0, 0),
        (0xB7, 2, 0, value),
        (0xC3, 1 | (2 << 4), 0, op),
        (0xB7, 0, 0, 0),
        (0x95, 0, 0, 0),
    ]
    v.run(b"".join(struct.pack("=BBhi", *w) for w in words), ACTOR)
    expected = (0xFFFFFFFF | value) if op == 0x40 else 0xFFFFFFFF + value
    assert v.get(address, 4) == expected & 0xFFFFFFFF and v.get(address + 4, 4) == 0xDEADBEEF
