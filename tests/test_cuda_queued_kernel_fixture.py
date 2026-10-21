"""Synthetic CUDA only. Submitted/pending is not GPU start or physical release."""

import ctypes as c
import hashlib
import struct

import pytest
import test_cuda_stream_completion_fixture as stream

from scripts import cuda_stream_completion_fixture as fixture


def expected():
    # Independent geometric-series oracle. Widen the modulus BEFORE division;
    # multiplier-1 is not invertible modulo 2^32.
    modulus, multiplier, increment = 1 << 32, 1664525, 1013904223
    n = 4194304
    a = pow(multiplier, n, modulus)
    b = increment * ((pow(multiplier, n, modulus * (multiplier - 1)) - 1) // (multiplier - 1))
    return struct.pack("<4096I", *((a * (i + 7) + b) % modulus for i in range(4096)))


class QueuedBackend(stream.Backend):
    def __init__(self):
        super().__init__()
        self.watchdog, self.completed, self.kernel_launched = 0, False, False
        for name in fixture.signatures(kernel=True, queued=True):
            setattr(self, name, stream.Function(self, name))

    def invoke(self, name, args):
        status = super().invoke(name, args)
        if status != 0 and name != "cuEventQuery":
            return status
        if name == "cuDeviceGetAttribute":
            assert args[1] == 17
            args[0]._obj.value = self.watchdog
        elif name in {"cuModuleLoadData", "cuModuleGetFunction"}:
            if name == "cuModuleLoadData":
                assert c.string_at(args[1]) == fixture.QUEUED_PTX
            else:
                assert args[2] == b"gp_vector"
            self.next_handle += 1
            args[0]._obj.value = self.next_handle
        elif name == "cuLaunchKernel":
            assert args[1:8] == (16, 1, 1, 256, 1, 1, 0)
            assert args[10] is None and len(args[9]) == 1
            assert self.threads == []
            self.kernel_launched = True
        elif name == "cuLaunchHostFunc":
            raise AssertionError("queued mode must not create a CPU gate")
        elif name == "cuEventQuery":
            if (name, sum(n == name for n, _ in self.calls)) == self.fault:
                return status
            assert self.kernel_launched
            return 0 if self.completed or self.early else fixture.NOT_READY
        elif name in {"cuEventSynchronize", "cuStreamSynchronize"}:
            self.completed = True
        elif name == "cuMemcpyDtoH_v2" and not self.bad_data:
            assert self.kernel_launched and self.completed and args[2] == 16384
            c.memmove(args[0], expected(), 16384)
        return status


def run(backend, **kwargs):
    return stream.run(backend, kernel=True, queued=True, **kwargs)


@pytest.mark.parametrize("watchdog", [0, 1])
def test_finite_device_work_has_no_CPU_gate_and_all_outputs_are_checked(watchdog):
    backend = QueuedBackend()
    backend.watchdog = watchdog
    result = run(backend)
    assert result["success"] and not result["cleanup_errors"]
    assert result["profile"] == "own-cuda-queued-kernel-qualification/v1"
    assert fixture.QUEUED_ITERATIONS == 4194304
    assert b"mov.u32 r6, 4194304;" in fixture.QUEUED_PTX
    assert fixture._queued_expected() == expected()
    assert [p["phase"] for p in result["phases"]] == ["allocated", "pending", "complete", "closed"]
    assert result["phases"][2]["data_sha256"] == hashlib.sha256(expected()).hexdigest()
    names = [r["operation"] for r in result["calls"]]
    assert "cuLaunchHostFunc" not in names and "cuMemsetD8Async" not in names
    assert names.count("cuLaunchKernel") == names.count("cuModuleUnload") == 1
    assert names.count("cuCtxDestroy_v2") == 1 and backend.threads == []
    assert result["kernel"]["CPU_host_gate"] is False
    assert result["kernel"]["device_execution_start_verified"] is False
    assert result["kernel"]["kernel_exec_timeout"] == watchdog
    assert not result["physical_or_execution_or_accounting_authority"]
    assert not result["whole_factory_live_source_S1_or_settlement_accepted"]


@pytest.mark.parametrize("watchdog", [-1, 2, 600])
def test_unknown_readback_denies_before_context_and_launch(watchdog):
    backend = QueuedBackend()
    backend.watchdog = watchdog
    result = run(backend)
    assert not result["success"] and result["error"] == "ValueError"
    assert not result["cleanup_errors"]
    assert not any(n == "cuCtxCreate_v2" for n, _ in backend.calls)


@pytest.mark.parametrize("queued", [None, 0, 1, "true"])
def test_non_boolean_choice_has_no_CUDA_effects(queued):
    backend = QueuedBackend()
    with pytest.raises(ValueError):
        stream.run(backend, kernel=True, queued=queued)
    assert backend.calls == []


def test_queued_requires_explicit_kernel_and_all_symbols_before_CUDA():
    backend = QueuedBackend()
    with pytest.raises(ValueError):
        stream.run(backend, queued=True)
    assert backend.calls == []
    del backend.cuDeviceGetAttribute
    with pytest.raises(AttributeError):
        run(backend)
    assert backend.calls == []
    assert len(fixture.signatures()) == 19
    assert len(fixture.signatures(kernel=True)) == 23
    assert len(fixture.signatures(kernel=True, queued=True)) == 24


def test_finite_work_may_finish_during_parent_ACK_without_becoming_release_authority():
    backend = QueuedBackend()

    def checkpoint(row):
        if row["phase"] == "pending":
            backend.completed = True

    result = run(backend, checkpoint=checkpoint)
    assert result["success"] and not result["cleanup_errors"]
    assert [r["status"] for r in result["calls"] if r["operation"] == "cuEventQuery"] == [
        600,
        600,
        0,
    ]
    assert not result["physical_or_execution_or_accounting_authority"]
    assert not result["whole_factory_live_source_S1_or_settlement_accepted"]


@pytest.mark.parametrize(
    "operation", ["cuDeviceGetAttribute", "cuModuleLoadData", "cuLaunchKernel", "cuModuleUnload"]
)
def test_failed_native_effect_is_not_retried_or_turned_into_release(operation):
    backend = QueuedBackend()
    backend.fault = operation, 1
    result = run(backend)
    assert not result["success"]
    names = [r["operation"] for r in result["calls"]]
    assert names.count(operation) == 1
    assert names.count("cuCtxDestroy_v2") == (operation != "cuDeviceGetAttribute")
    assert not result["physical_or_execution_or_accounting_authority"]


@pytest.mark.parametrize("phase", ["allocated", "pending", "complete", "closed"])
def test_checkpoint_loss_keeps_failure_and_cleans_original_resources(phase):
    backend = QueuedBackend()

    def checkpoint(row):
        if row["phase"] == phase:
            raise EOFError("TEST private data")

    result = run(backend, checkpoint=checkpoint)
    assert not result["success"] and result["error"] == "EOFError"
    assert "private data" not in str(result) and not result["cleanup_errors"]
    assert sum(n == "cuModuleUnload" for n, _ in backend.calls) == 1
    assert sum(n == "cuCtxDestroy_v2" for n, _ in backend.calls) == 1


@pytest.mark.parametrize("fault", ["early", "bad_data", "revoked"])
def test_early_completion_corruption_or_revocation_cannot_be_a_pending_success(fault):
    backend = QueuedBackend()
    if fault != "revoked":
        setattr(backend, fault, True)

    def current():
        if fault == "revoked" and backend.kernel_launched:
            raise PermissionError("TEST revoked")

    result = run(backend, current=current)
    assert not result["success"] and not result["cleanup_errors"]
    assert not result["physical_or_execution_or_accounting_authority"]


@pytest.mark.parametrize("interrupt", ["exit", "parent-eof"])
def test_original_pending_child_exit_and_parent_loss_never_invent_cleanup(monkeypatch, interrupt):
    original = stream.run
    monkeypatch.setattr(stream, "Backend", QueuedBackend)
    monkeypatch.setattr(
        stream,
        "run",
        lambda backend, **kwargs: original(backend, kernel=True, queued=True, **kwargs),
    )
    stream.test_original_child_interruption_at_pending_is_not_completed_cleanup(interrupt)
