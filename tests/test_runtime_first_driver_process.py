"""Actual local exec/socket/ELF lifetime; GPU, root and library path are TEST.

No actual NVML/GPU, Kubernetes authority or original source is provided here.
"""

import hashlib
import inspect
import os
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import pytest
from test_runtime_gpu_driver import C
from test_runtime_gpu_infrastructure import SCOPE

from scripts import runtime_first_driver_probe as module


def fds():
    result = set()
    for name in os.listdir("/proc/self/fd"):
        try:
            os.fstat(int(name))
        except OSError:
            continue
        result.add(int(name))
    return result


@pytest.fixture
def fixture(tmp_path, monkeypatch):
    path = tmp_path / "TEST-NVML-retained-FD.so"
    # Reproduce native metadata retained after successful shutdown, in the
    # disposable child only. Existing exact ALL ABI test library is reused.
    code = "#include <fcntl.h>\n" + C.replace(
        "int nvmlInit_v2(void){starts++;",
        'int nvmlInit_v2(void){(void)open("/dev/null",O_RDONLY);starts++;',
    )
    subprocess.run(
        ["cc", "-Wall", "-Werror", "-shared", "-fPIC", "-x", "c", "-", "-o", str(path)],
        input=code.encode(),
        capture_output=True,
        check=True,
    )
    value = dict(
        profile="gpu-platform-original-native-driver/v1",
        scope=SCOPE,
        library="/usr/lib/TEST-nvml.so",
        library_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        driver_version="610.43.02",
    )
    # Use the existing declaration's exact profile, without duplicating it.
    from gpu_platform_evidence.runtime_gpu_driver import PROFILE

    value["profile"] = PROFILE
    monkeypatch.setattr(
        module, "os", SimpleNamespace(getuid=lambda: 0, getgid=lambda: 0, getpid=os.getpid)
    )
    source = (
        inspect.getsource(module)
        + f"""
# Explicit TEST-only root/path/hash adapter; never present in production capsule.
from contextlib import contextmanager
from types import SimpleNamespace
import os as TEST_os
os=SimpleNamespace(getuid=lambda:0,getgid=lambda:0,getpid=TEST_os.getpid,
                   RTLD_LOCAL=TEST_os.RTLD_LOCAL,RTLD_NOW=TEST_os.RTLD_NOW)
@contextmanager
def opened(path,*,directory):
    assert path=='/usr/lib/TEST-nvml.so' and not directory
    fd=TEST_os.open({str(path)!r},TEST_os.O_RDONLY)
    try:yield fd
    finally:TEST_os.close(fd)
def _library_sha256(fd):
    with TEST_os.fdopen(TEST_os.dup(fd),'rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()
"""
    )
    return value, source


@pytest.mark.parametrize("repeats", [1, 3])
def test_actual_exec_retained_native_FD_does_not_enter_original_process(fixture, repeats):
    value, source = fixture
    before = fds()
    calls = []
    for _ in range(repeats):
        result = module.probe_isolated(
            value, SCOPE, lambda: calls.append(os.getpid()), source=source
        )
        assert result["metadata_session_closed"] and result["ALL_mode"] == 3
        assert not result["physical_or_execution_or_accounting_authority"]
        assert fds() == before
    assert len(calls) >= 5 and set(calls) == {os.getpid()}


@pytest.mark.parametrize("architecture", [6, 8, 0xFFFFFFFF])
def test_unsupported_architecture_in_fresh_exec_never_returns_ready_or_parent_FDs(
    fixture, architecture
):
    value, source = fixture
    source += "\nTEST_original_probe=probe\ndef probe(*args):\n"
    source += '    with opened(args[0]["library"],directory=False) as fd:\n'
    source += '        lib=ctypes.CDLL(f"/proc/self/fd/{fd}")\n'
    source += f"        lib.TEST_architecture({architecture},{architecture},0)\n"
    source += "        return TEST_original_probe(*args)\n"
    before = fds()
    with pytest.raises(ValueError, match="FirstDriverALLReadabilityRejected"):
        module.probe_isolated(value, SCOPE, lambda: None, source=source)
    assert fds() == before


@pytest.mark.parametrize(
    "fault,operation,status",
    [
        (1, "nvmlInit_v2", 1),
        (21, "nvmlDeviceGetArchitecture", 3),
        (18, "nvmlDeviceGetRunningProcessDetailList", 2),
        (19, "nvmlDeviceGetRunningProcessDetailList", 3),
        (20, "nvmlDeviceGetRunningProcessDetailList", 4),
        (17, "nvmlShutdown", 1),
    ],
)
def test_closed_API_rejection_survives_exec_without_fallback_or_parent_FDs(
    fixture, fault, operation, status
):
    value, source = fixture
    # Replace initialization of the existing TEST control, before first probe.
    source += "\nTEST_original_probe=probe\ndef probe(*args):\n"
    source += '    with opened(args[0]["library"],directory=False) as fd:\n'
    source += '        lib=ctypes.CDLL(f"/proc/self/fd/{fd}")\n'
    source += f"        lib.TEST_set({fault},TEST_os.getpid())\n"
    source += "        return TEST_original_probe(*args)\n"
    before = fds()
    with pytest.raises(module.NVMLCallRejected) as caught:
        module.probe_isolated(value, SCOPE, lambda: None, source=source)
    assert (caught.value.operation, caught.value.status) == (operation, status)
    assert fds() == before


@pytest.mark.parametrize("fault", [23, 24], ids=["unwritten-used", "unwritten-protected"])
def test_partial_memory_output_in_fresh_exec_is_rejected_and_original_child_reaped(fixture, fault):
    value, source = fixture
    source += "\nTEST_original_probe=probe\ndef probe(*args):\n"
    source += '    with opened(args[0]["library"],directory=False) as fd:\n'
    source += '        lib=ctypes.CDLL(f"/proc/self/fd/{fd}")\n'
    source += f"        lib.TEST_set({fault},TEST_os.getpid())\n"
    source += "        return TEST_original_probe(*args)\n"
    before = fds()
    with pytest.raises(ValueError, match="FirstDriverALLReadabilityRejected"):
        module.probe_isolated(value, SCOPE, lambda: None, source=source)
    assert fds() == before


def test_written_empty_ALL_in_fresh_exec_remains_non_authoritative(fixture):
    value, source = fixture
    source += "\nTEST_original_probe=probe\ndef probe(*args):\n"
    source += '    with opened(args[0]["library"],directory=False) as fd:\n'
    source += '        lib=ctypes.CDLL(f"/proc/self/fd/{fd}")\n'
    source += "        lib.TEST_set(25,TEST_os.getpid())\n"
    source += "        return TEST_original_probe(*args)\n"
    before = fds()
    result = module.probe_isolated(value, SCOPE, lambda: None, source=source)
    assert result["metadata_session_closed"] and not result["quiescence_verified"]
    assert not result["physical_or_execution_or_accounting_authority"]
    assert fds() == before


@pytest.mark.parametrize("after", [0, 3, 7])
def test_current_loss_never_accepts_result_and_reaps_only_original_child(fixture, after):
    value, source = fixture
    before = fds()
    calls = []

    def current():
        calls.append(1)
        if len(calls) > after:
            raise OSError("TEST-current-lost")

    with pytest.raises(OSError, match="TEST-current-lost"):
        module.probe_isolated(value, SCOPE, current, source=source)
    assert fds() == before


@pytest.mark.parametrize("bad", [True, {}, {"ready": True}])
def test_cached_current_never_launches(fixture, monkeypatch, bad):
    value, source = fixture
    monkeypatch.setattr(module.subprocess, "Popen", lambda *a, **kw: pytest.fail("no child"))
    with pytest.raises(ValueError):
        module.probe_isolated(value, SCOPE, lambda: bad, source=source)


def test_official_execution_uses_committed_source_not_inspection_or_parent_probe(
    fixture, monkeypatch
):
    value, source = fixture
    monkeypatch.setitem(module.__dict__, "__committed_probe_code__", source)
    monkeypatch.setattr(
        module.inspect, "getsource", lambda *_: pytest.fail("committed capsule already supplied")
    )
    monkeypatch.setattr(module, "probe", lambda *_: pytest.fail("NVML never in caller"))
    before = fds()
    result = module.probe_execution(dict(driver=value), SCOPE, lambda: None)
    assert result["metadata_session_closed"] and fds() == before


def test_two_workers_keep_current_on_original_thread_and_no_shared_native_session(fixture):
    value, source = fixture
    before = fds()

    def worker():
        owner = threading.get_native_id()
        calls = []

        def current():
            assert threading.get_native_id() == owner
            calls.append(owner)

        result = module.probe_isolated(value, SCOPE, current, source=source)
        assert len(calls) >= 5 and result["metadata_session_closed"]
        return owner

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert len(set(pool.map(lambda _: worker(), range(2)))) == 2
    assert fds() == before


@pytest.mark.parametrize(
    "reply",
    [
        b'{"current":true}',
        b'{"current":2}',
        b'{"error":null,"error":null}',
        b'{"result":{"physical_or_execution_or_accounting_authority":true}}',
        b'{"error":{"operation":"SECRET","status":2}}',
        pytest.param(b"!" * 65537, id="oversized"),
    ],
)
def test_malformed_child_has_no_result_retry_or_parent_FD_leak(fixture, monkeypatch, reply):
    value, source = fixture
    child = f"""import socket,sys
s=socket.socket(fileno=int(sys.argv[1]));s.recv(65536)
s.send({reply!r});s.close()
"""
    monkeypatch.setattr(module, "CHILD", child)
    before = fds()
    with pytest.raises(ValueError) as caught:
        module.probe_isolated(value, SCOPE, lambda: None, source=source)
    assert "SECRET" not in str(caught.value) and fds() == before


def test_spawn_failure_and_oversized_capsule_close_only_own_sockets(fixture, monkeypatch):
    value, source = fixture
    before = fds()

    def reject(*a, **kw):
        raise OSError("TEST-spawn-failed")

    monkeypatch.setattr(module.subprocess, "Popen", reject)
    with pytest.raises(OSError, match="TEST-spawn-failed"):
        module.probe_isolated(value, SCOPE, lambda: None, source=source)
    assert fds() == before
    with pytest.raises(ValueError):
        module.probe_isolated(value, SCOPE, lambda: None, source=source + "#" * 65536)
    assert fds() == before


def test_fork_inside_current_cannot_reap_or_kill_original_metadata_child(fixture):
    value, source = fixture
    owner = os.getpid()
    calls = []
    before = fds()

    def current():
        calls.append(1)
        if len(calls) == 3:
            pid = os.fork()
            if pid:
                waited, status = os.waitpid(pid, 0)
                assert waited == pid and os.waitstatus_to_exitcode(status) == 0

    try:
        result = module.probe_isolated(value, SCOPE, current, source=source)
    except ValueError:
        if os.getpid() != owner:
            os._exit(0)
        raise
    else:
        if os.getpid() != owner:
            os._exit(90)
    assert result["metadata_session_closed"] and fds() == before
