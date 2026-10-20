"""LOCAL synthetic CUDA ports only; no device, real CUDA or release authority."""

import ctypes as c
import json
import os
import select
import threading
from types import SimpleNamespace
from uuid import UUID

import pytest

from scripts import cuda_stream_completion_fixture as fixture

GPU = "GPU-11111111-1111-1111-1111-111111111111"


@pytest.mark.parametrize("interrupt", ["exit", "parent-eof"])
def test_original_child_interruption_at_pending_is_not_completed_cleanup(interrupt):
    """Real process/pidfd protocol, SYNTHETIC CUDA: no GPU or return authority."""
    pidfd_open = c.CDLL(None, use_errno=True).pidfd_open
    pidfd_open.argtypes, pidfd_open.restype = [c.c_int, c.c_uint], c.c_int
    command_read, command_write = os.pipe2(os.O_CLOEXEC)
    report_read, report_write = os.pipe2(os.O_CLOEXEC)
    child = os.fork()
    if child == 0:
        os.close(command_write)
        os.close(report_read)
        status = 1
        try:

            def report(row):
                raw = json.dumps(row).encode() + b"\n"
                assert len(raw) < 4096 and os.write(report_write, raw) == len(raw)

            report({"ready": True})
            assert os.read(command_read, 1) == b"S"  # Before any synthetic CUDA.
            backend = Backend()

            def checkpoint(row):
                report({"phase": row, "calls": [n for n, _ in backend.calls]})
                command = os.read(command_read, 1)
                if row["phase"] == "pending" and command == b"E":
                    os._exit(86)  # Deliberately bypass all Python/CUDA cleanup.
                if command != b"C":
                    raise EOFError("TEST parent disappeared")

            result = run(backend, checkpoint=checkpoint)
            report({"terminal": result})
        except BaseException:
            pass
        finally:
            os.close(command_read)
            os.close(report_write)
            os._exit(status)

    os.close(command_read)
    os.close(report_write)
    pidfd = None
    reaped = False

    def receive():
        raw = bytearray()
        while not raw.endswith(b"\n"):
            assert select.select([report_read], [], [], 10)[0]
            byte = os.read(report_read, 1)
            assert byte and len(raw) < 32768
            raw.extend(byte)
        return json.loads(raw)

    try:
        opened_pidfd = pidfd_open(child, 0)
        assert opened_pidfd >= 0
        pidfd = opened_pidfd
        assert receive() == {"ready": True}
        assert not select.select([pidfd], [], [], 0)[0]
        assert os.write(command_write, b"S") == 1
        allocated = receive()
        assert allocated["phase"]["phase"] == "allocated"
        assert os.write(command_write, b"C") == 1
        pending = receive()
        assert pending["phase"] == {
            "phase": "pending",
            "pending_event_destroy_status": 0,
            "following_recorded_event_status": fixture.NOT_READY,
        }
        assert not select.select([pidfd], [], [], 0)[0]
        assert "cuMemFree_v2" not in pending["calls"]
        assert "cuCtxDestroy_v2" not in pending["calls"]
        if interrupt == "exit":
            assert os.write(command_write, b"E") == 1
        else:
            os.close(command_write)
            command_write = None
            terminal = receive()["terminal"]
            assert not terminal["success"] and terminal["error"] == "EOFError"
            assert not terminal["cleanup_errors"]
            assert [p["phase"] for p in terminal["phases"]] == ["allocated", "pending"]
            assert not terminal["physical_or_execution_or_accounting_authority"]
            assert not terminal["whole_factory_live_source_S1_or_settlement_accepted"]
            assert sum(r["operation"] == "cuCtxDestroy_v2" for r in terminal["calls"]) == 1
        assert select.select([pidfd], [], [], 10)[0]
        waited, status = os.waitpid(child, 0)
        reaped = True
        assert waited == child and os.waitstatus_to_exitcode(status) == (
            86 if interrupt == "exit" else 1
        )
        # No "complete"/"closed" or successful cleanup can be invented for exit86.
        assert os.read(report_read, 1) == b""
    finally:
        if command_write is not None:
            os.close(command_write)
        if not reaped and pidfd is not None:
            # EOF lets only our own fixture unwind. Never kill/retry by numeric PID.
            assert select.select([pidfd], [], [], 10)[0]
            os.waitpid(child, 0)
        elif not reaped:
            os.waitpid(child, 0)  # Start was never sent; EOF exits the child.
        if pidfd is not None:
            os.close(pidfd)
        os.close(report_read)


class Function:
    def __init__(self, backend, name):
        self.backend, self.name = backend, name

    def __call__(self, *args):
        return self.backend.invoke(self.name, args)


class Backend:
    def __init__(self):
        self.calls, self.threads, self.destroyed, self.recorded = [], [], set(), set()
        self.next_handle = 100
        self.fault = None
        self.bad_count, self.bad_uuid, self.bad_data, self.early = False, False, False, False
        self.no_callback = False
        for name in fixture.signatures():
            setattr(self, name, Function(self, name))

    def invoke(self, name, args):
        self.calls.append((name, args))
        count = sum(operation == name for operation, _ in self.calls)
        if (name, count) == self.fault:
            return 999
        if name == "cuDeviceGetCount":
            args[0]._obj.value = 2 if self.bad_count else 1
        elif name == "cuDeviceGetUuid_v2":
            args[0]._obj[:] = UUID(int=0).bytes if self.bad_uuid else UUID(GPU[4:]).bytes
        elif name in {"cuCtxCreate_v2", "cuStreamCreate", "cuEventCreate", "cuMemAlloc_v2"}:
            self.next_handle += 1
            args[0]._obj.value = self.next_handle
        elif name == "cuLaunchHostFunc" and not self.no_callback:
            thread = threading.Thread(target=args[1], args=(None,))
            self.threads.append(thread)
            thread.start()
        elif name == "cuEventRecord":
            self.recorded.add(args[0].value)
        elif name == "cuEventQuery":
            handle = args[0].value
            assert handle in self.recorded and handle not in self.destroyed
            return (
                fixture.NOT_READY
                if any(t.is_alive() for t in self.threads) and not self.early
                else 0
            )
        elif name in {"cuStreamSynchronize", "cuEventSynchronize", "cuCtxDestroy_v2"}:
            for thread in self.threads:
                thread.join(2)
                assert not thread.is_alive()
        elif name == "cuMemcpyDtoH_v2":
            c.memset(args[0], 0 if self.bad_data else 0xA5, args[2])
        elif name == "cuEventDestroy_v2":
            assert args[0].value not in self.destroyed
            self.destroyed.add(args[0].value)
        return 0


@pytest.fixture
def backend():
    port = Backend()
    yield port
    for thread in port.threads:
        thread.join(2)
        assert not thread.is_alive()


def run(backend, **overrides):
    return fixture.run(
        backend,
        **(dict(gpu_uuid=GPU, current=lambda: None, checkpoint=lambda _: None) | overrides),
    )


def test_recorded_pending_event_destroy_zero_is_not_completion(backend):
    result = run(backend)
    assert result["success"] and result["error"] is None and not result["cleanup_errors"]
    assert [p["phase"] for p in result["phases"]] == ["allocated", "pending", "complete", "closed"]
    pending = result["phases"][1]
    assert pending["pending_event_destroy_status"] == 0
    assert pending["following_recorded_event_status"] == 600
    assert [r["status"] for r in result["calls"] if r["operation"] == "cuEventQuery"] == [
        600,
        600,
        600,
        0,
    ]
    assert not result["physical_or_execution_or_accounting_authority"]
    assert not result["whole_factory_live_source_S1_or_settlement_accepted"]
    assert not result["callback_expired"]
    # Each of TWO distinct owned event handles is consumed exactly once.
    events = [a[0].value for n, a in backend.calls if n == "cuEventDestroy_v2"]
    assert len(events) == len(set(events)) == 2
    assert sum(n == "cuMemFree_v2" for n, _ in backend.calls) == 1
    assert sum(n == "cuCtxDestroy_v2" for n, _ in backend.calls) == 1
    assert backend.cuLaunchHostFunc.argtypes[1] is fixture.HOST_FN
    assert backend.cuMemsetD8Async.argtypes == [c.c_uint64, c.c_ubyte, c.c_size_t, c.c_void_p]


@pytest.mark.parametrize("phase", ["allocated", "pending", "complete", "closed"])
def test_checkpoint_loss_unwinds_only_own_resources_no_cached_success(backend, phase):
    def checkpoint(row):
        if row["phase"] == phase:
            raise OSError("TEST credential text must not leak")

    result = run(backend, checkpoint=checkpoint)
    assert not result["success"] and result["error"] == "OSError"
    assert "credential" not in str(result)
    assert not result["cleanup_errors"]
    assert sum(n == "cuCtxDestroy_v2" for n, _ in backend.calls) == 1
    assert sum(n == "cuMemFree_v2" for n, _ in backend.calls) == 1
    if phase != "closed":
        assert result["phases"][-1]["phase"] == phase


@pytest.mark.parametrize(
    "name,occurrence",
    [
        ("cuInit", 1),
        ("cuDeviceGetCount", 1),
        ("cuDeviceGet", 1),
        ("cuDeviceGetUuid_v2", 1),
        ("cuCtxCreate_v2", 1),
        ("cuStreamCreate", 1),
        ("cuEventCreate", 1),
        ("cuEventCreate", 2),
        ("cuMemAlloc_v2", 1),
        ("cuLaunchHostFunc", 1),
        ("cuMemsetD8Async", 1),
        ("cuEventRecord", 1),
        ("cuEventRecord", 2),
        ("cuEventQuery", 1),
        ("cuEventQuery", 2),
        ("cuEventQuery", 3),
        ("cuEventQuery", 4),
        ("cuEventSynchronize", 1),
        ("cuMemcpyDtoH_v2", 1),
    ],
)
def test_failed_or_uncertain_native_effect_not_retried_or_accepted(backend, name, occurrence):
    backend.fault = name, occurrence
    result = run(backend)
    assert not result["success"] and result["error"] == "ValueError"
    assert sum(n == name for n, _ in backend.calls) == occurrence
    assert "closed" not in [p["phase"] for p in result["phases"]]


@pytest.mark.parametrize(
    "name,occurrence",
    [
        ("cuEventDestroy_v2", 1),
        ("cuEventDestroy_v2", 2),
        ("cuStreamSynchronize", 1),
        ("cuMemFree_v2", 1),
        ("cuStreamDestroy_v2", 1),
        ("cuCtxDestroy_v2", 1),
    ],
)
def test_cleanup_failure_kept_and_same_handle_never_retried(backend, name, occurrence):
    backend.fault = name, occurrence
    before = len(fixture._UNCERTAIN_CALLBACKS)
    result = run(backend)
    assert not result["success"]
    if name == "cuEventDestroy_v2" and occurrence == 1:
        assert result["error"] == "ValueError"  # Initial deliberate pending destroy.
    else:
        assert result["cleanup_errors"] and len(fixture._UNCERTAIN_CALLBACKS) == before + 1
    # Event operation repeats only for the OTHER original event, never handle retry.
    handles = [a[0].value for n, a in backend.calls if n == name]
    assert len(handles) == len(set(handles))
    assert "closed" not in [p["phase"] for p in result["phases"]]


@pytest.mark.parametrize("fault", ["bad_count", "bad_uuid", "bad_data", "early"])
def test_wrong_device_data_or_already_completed_gate_rejected(backend, fault):
    setattr(backend, fault, True)
    result = run(backend)
    assert not result["success"] and result["error"] == "ValueError"
    assert not result["cleanup_errors"]


def test_permission_loss_before_next_effect_does_not_prevent_original_cleanup(backend):
    revoked = False

    def current():
        if revoked:
            raise PermissionError()

    def checkpoint(row):
        nonlocal revoked
        if row["phase"] == "pending":
            revoked = True

    result = run(backend, current=current, checkpoint=checkpoint)
    assert not result["success"] and result["error"] == "PermissionError"
    assert not result["cleanup_errors"]
    pending_end = next(
        i for i, r in enumerate(result["calls"]) if r["operation"] == "cuEventDestroy_v2"
    )
    assert all(r["cleanup"] for r in result["calls"][pending_end + 2 :])


@pytest.mark.parametrize(
    "name,occurrence,cleanup",
    [
        ("cuCtxCreate_v2", 1, "cuCtxDestroy_v2"),
        ("cuStreamCreate", 1, "cuStreamDestroy_v2"),
        ("cuEventCreate", 1, "cuEventDestroy_v2"),
        ("cuEventCreate", 2, "cuEventDestroy_v2"),
        ("cuMemAlloc_v2", 1, "cuMemFree_v2"),
    ],
)
def test_successful_create_is_owned_before_following_current_loss(
    backend, name, occurrence, cleanup
):
    revoked = False
    original = backend.invoke

    def invoke(operation, args):
        nonlocal revoked
        status = original(operation, args)
        if operation == name and sum(n == name for n, _ in backend.calls) == occurrence:
            revoked = True
        return status

    backend.invoke = invoke

    def current():
        if revoked:
            raise PermissionError()

    result = run(backend, current=current)
    assert not result["success"] and result["error"] == "PermissionError"
    assert not result["cleanup_errors"]
    assert sum(n == cleanup for n, _ in backend.calls) == occurrence


def test_missing_callback_start_is_not_pending_or_completion(backend, monkeypatch):
    class NoStart(threading.Event):
        def wait(self, timeout=None):
            return False if timeout == 10 else super().wait(timeout)

    backend.no_callback = True
    monkeypatch.setattr(
        fixture, "threading", SimpleNamespace(Event=NoStart, get_native_id=threading.get_native_id)
    )
    result = run(backend)
    assert not result["success"] and result["error"] == "ValueError"
    assert [p["phase"] for p in result["phases"]] == ["allocated"]
    assert not any(r["operation"] == "cuEventQuery" for r in result["calls"])


@pytest.mark.parametrize("identity", ["pid", "thread"])
def test_inherited_or_wrong_thread_handles_not_used_even_for_cleanup(
    backend, monkeypatch, identity
):
    def checkpoint(row):
        if row["phase"] == "allocated":
            target = fixture.os if identity == "pid" else fixture.threading
            name = "getpid" if identity == "pid" else "get_native_id"
            original = getattr(target, name)()
            monkeypatch.setattr(target, name, lambda: original + 1)

    result = run(backend, checkpoint=checkpoint)
    assert not result["success"] and result["error"] == "ValueError"
    assert result["cleanup_errors"]
    assert not any(r["cleanup"] for r in result["calls"])


@pytest.mark.parametrize("expected", [1, 600, -1, True])
def test_not_ready_cannot_be_a_success_expectation_for_other_calls(backend, expected):
    calls = fixture._Calls(backend, lambda: None)
    with pytest.raises(ValueError):
        calls.invoke("cuMemFree_v2", c.c_uint64(100), expected=expected)
    assert backend.calls == []


def test_callback_expiration_is_failure_not_permission_to_release(backend, monkeypatch):
    class ExpiringGate(threading.Event):
        def wait(self, timeout=None):
            return False if timeout == 45 else super().wait(timeout)

    monkeypatch.setattr(
        fixture,
        "threading",
        SimpleNamespace(Event=ExpiringGate, get_native_id=threading.get_native_id),
    )
    result = run(backend)
    assert not result["success"] and result["callback_expired"]
    assert not result["cleanup_errors"]


def test_fresh_run_is_not_recovery_of_failed_or_missing_history(backend):
    backend.early = True
    failed = run(backend)
    other = Backend()
    fresh = run(other)
    assert not failed["success"] and fresh["success"]
    assert len(failed["phases"]) == 1 and len(fresh["phases"]) == 4
    assert not fresh["whole_factory_live_source_S1_or_settlement_accepted"]
