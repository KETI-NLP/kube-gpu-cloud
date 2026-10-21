"""Synthetic CUDA kernel ports. These tests never load CUDA or access a GPU."""

import ctypes as c
import hashlib
import struct

import pytest
import test_cuda_stream_completion_fixture as stream_tests
from test_cuda_stream_completion_fixture import Backend, Function, run

from scripts import cuda_stream_completion_fixture as fixture


class KernelBackend(Backend):
    def __init__(self):
        super().__init__()
        self.kernel_launched = False
        for name in fixture.signatures(kernel=True):
            setattr(self, name, Function(self, name))

    def invoke(self, name, args):
        result = super().invoke(name, args)
        if result != 0:
            return result
        if name in {"cuModuleLoadData", "cuModuleGetFunction"}:
            if name == "cuModuleLoadData":
                assert c.string_at(args[1]) == fixture.KERNEL_PTX
            else:
                assert args[2] == b"gp_vector"
            self.next_handle += 1
            args[0]._obj.value = self.next_handle
        elif name == "cuLaunchKernel":
            assert args[1:8] == (16, 1, 1, 256, 1, 1, 0)
            assert args[10] is None and len(args[9]) == 1
            memory = next(a[0]._obj.value for n, a in self.calls if n == "cuMemAlloc_v2")
            assert c.cast(args[9][0], c.POINTER(c.c_uint64)).contents.value == memory
            self.kernel_launched = True
        elif name == "cuMemcpyDtoH_v2" and not self.bad_data:
            assert self.kernel_launched and not any(t.is_alive() for t in self.threads)
            expected = struct.pack("<4096I", *(3 * i + 7 for i in range(4096)))
            c.memmove(args[0], expected, len(expected))
        return result


@pytest.fixture
def backend():
    port = KernelBackend()
    yield port
    for thread in port.threads:
        thread.join(2)
        assert not thread.is_alive()


def test_fixed_kernel_computes_all_elements_after_pending_not_memset(backend):
    result = run(backend, kernel=True)
    assert result["success"] and not result["cleanup_errors"]
    assert result["profile"] == "own-cuda-kernel-qualification/v1"
    assert [p["phase"] for p in result["phases"]] == ["allocated", "pending", "complete", "closed"]
    expected = struct.pack("<4096I", *(3 * i + 7 for i in range(4096)))
    assert result["phases"][2]["data_sha256"] == hashlib.sha256(expected).hexdigest()
    assert result["kernel"] == dict(
        PTX_sha256=hashlib.sha256(fixture.KERNEL_PTX).hexdigest(),
        output_elements=4096,
        requested_bytes=16384,
        grid=[16, 1, 1],
        block=[256, 1, 1],
    )
    operations = [r["operation"] for r in result["calls"]]
    assert operations.count("cuMemAlloc_v2") == operations.count("cuLaunchKernel") == 1
    assert "cuMemsetD8Async" not in operations
    assert operations.count("cuModuleUnload") == operations.count("cuCtxDestroy_v2") == 1
    assert operations.index("cuStreamSynchronize") < operations.index("cuModuleUnload")
    assert operations.index("cuModuleUnload") < operations.index("cuCtxDestroy_v2")
    assert [r["status"] for r in result["calls"] if r["operation"] == "cuEventQuery"] == [
        600,
        600,
        600,
        0,
    ]
    assert not result["physical_or_execution_or_accounting_authority"]
    assert not result["whole_factory_live_source_S1_or_settlement_accepted"]


@pytest.mark.parametrize(
    "operation", ["cuModuleLoadData", "cuModuleGetFunction", "cuLaunchKernel", "cuModuleUnload"]
)
def test_kernel_native_failure_keeps_failure_and_consumes_cleanup_once(backend, operation):
    backend.fault = operation, 1
    result = run(backend, kernel=True)
    assert not result["success"]
    assert "closed" not in [p["phase"] for p in result["phases"]]
    names = [r["operation"] for r in result["calls"]]
    assert names.count(operation) == 1
    assert names.count("cuCtxDestroy_v2") == 1
    assert names.count("cuModuleUnload") == (operation != "cuModuleLoadData")
    if operation == "cuModuleUnload":
        assert result["error"] is None
        assert result["cleanup_errors"] == [{"resource": "module", "error": "ValueError"}]
    else:
        assert result["error"] == "ValueError"
    assert not result["physical_or_execution_or_accounting_authority"]


@pytest.mark.parametrize("phase", ["allocated", "pending", "complete", "closed"])
def test_kernel_checkpoint_loss_preserves_error_and_original_cleanup(backend, phase):
    def checkpoint(row):
        if row["phase"] == phase:
            raise EOFError("synthetic private caller data")

    result = run(backend, kernel=True, checkpoint=checkpoint)
    assert not result["success"] and result["error"] == "EOFError"
    assert not result["cleanup_errors"] and "private caller" not in str(result)
    names = [r["operation"] for r in result["calls"]]
    assert (
        names.count("cuModuleUnload")
        == names.count("cuMemFree_v2")
        == names.count("cuCtxDestroy_v2")
        == 1
    )


@pytest.mark.parametrize("operation", ["cuModuleLoadData", "cuModuleGetFunction", "cuLaunchKernel"])
def test_revoked_currentness_after_creation_retains_then_cleans_original_module(backend, operation):
    def current():
        if any(n == operation for n, _ in backend.calls):
            raise PermissionError("synthetic revoked sampling")

    result = run(backend, kernel=True, current=current)
    assert not result["success"] and result["error"] == "PermissionError"
    assert not result["cleanup_errors"]
    names = [r["operation"] for r in result["calls"]]
    assert names.count("cuModuleUnload") == names.count("cuCtxDestroy_v2") == 1
    assert not result["physical_or_execution_or_accounting_authority"]


def test_kernel_result_corruption_is_not_completed_work(backend):
    backend.bad_data = True
    result = run(backend, kernel=True)
    assert not result["success"] and result["error"] == "ValueError"
    assert [p["phase"] for p in result["phases"]] == ["allocated", "pending"]


@pytest.mark.parametrize("kernel", [None, 0, 1, "true"])
def test_non_boolean_kernel_selection_rejected_before_any_CUDA(backend, kernel):
    with pytest.raises(ValueError, match="CUDAStreamFixtureRejected"):
        run(backend, kernel=kernel)
    assert not backend.calls


def test_missing_kernel_symbol_refused_before_CUDA_and_no_implicit_fallback(backend):
    del backend.cuModuleUnload
    with pytest.raises(AttributeError):
        run(backend, kernel=True)
    assert not backend.calls


def test_default_ABI_and_record_contract_remain_unchanged():
    assert len(fixture.signatures()) == 19
    assert set(fixture.signatures(kernel=True)) - set(fixture.signatures()) == {
        "cuModuleLoadData",
        "cuModuleGetFunction",
        "cuLaunchKernel",
        "cuModuleUnload",
    }
    assert fixture.BYTES == 16384


@pytest.mark.parametrize("interrupt", ["exit", "parent-eof"])
def test_kernel_pending_original_child_exit_and_parent_loss(monkeypatch, interrupt):
    original = stream_tests.run
    monkeypatch.setattr(stream_tests, "Backend", KernelBackend)
    monkeypatch.setattr(stream_tests, "run", lambda port, **kw: original(port, kernel=True, **kw))
    stream_tests.test_original_child_interruption_at_pending_is_not_completed_cleanup(interrupt)
