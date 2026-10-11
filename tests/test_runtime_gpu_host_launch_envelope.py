"""FIRST native preflight; kernel positives are disposable TEST userns only.

No host/root grant, native child, allocation/fence, physical return or settlement.
S1 positive ports below are TEST; the capability reader itself uses the kernel.
"""

import copy
import json
import os
import subprocess
import sys
import sysconfig
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from gpu_platform_agent import nri_s1_install_journal as journal_module
from gpu_platform_agent import runtime_daemon_process as daemon
from gpu_platform_agent import runtime_gpu_current as gpu
from gpu_platform_agent import runtime_gpu_host_runtime as runtime
from gpu_platform_agent import runtime_sandbox_current as sandbox
from test_runtime_gpu_host_bootstrap import inputs as bootstrap_inputs
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gpu_host_execution import target as target
from test_runtime_gpu_host_execution_startup import startup

REQUIRED = gpu.GPU_ADMISSION_CAPS | daemon.CNI_CAPS
APPROVED_SIX = sum(1 << bit for bit in (8, 12, 13, 18, 19, 21))
BITS = tuple(bit for bit in range(64) if REQUIRED & (1 << bit))
MISSING = tuple(bit for bit in BITS if not APPROVED_SIX & (1 << bit))


def test_fixed_existing_native_and_CNI_masks_no_new_authority():
    assert BITS == (0, 1, 3, 5, 6, 7, 8, 12, 13, 18, 19, 21, 27)
    assert MISSING == (0, 1, 3, 5, 6, 7, 27)
    assert REQUIRED != daemon.CNI_CAPS
    assert sandbox.OWNED_CAPS == (1 << 1) | (1 << 5)


@pytest.mark.parametrize(
    "profile", [runtime.EXECUTION_STARTUP_PROFILE, runtime.BOOTSTRAP_STARTUP_PROFILE]
)
def test_approved_CNI_parent_is_not_native_before_writable_S1(
    tmp_path, declaration, monkeypatch, profile
):
    if profile == runtime.BOOTSTRAP_STARTUP_PROFILE:
        value = bootstrap_inputs(tmp_path) | {"execution": declaration}
        value["daemon"]["execution_profile"] = daemon.ROOTFUL_CNI
        value["journal"]["host_bootstrap"]["daemon"]["execution_profile"] = daemon.ROOTFUL_CNI
        # TEST declarations carry independently generated scope IDs.
        scope = value["journal"]["host_bootstrap"]["target"]
        scope["cluster_uid"] = declaration["binding"]["cluster_uid"]
        for key in ("node_uid", "boot_id"):
            scope[key] = declaration["allocation_plan"][key]
    else:
        value = startup(tmp_path, declaration)
    detached, options = runtime._startup_inputs(value)
    # Decode real closed TEST inputs before the TEST root seam changes uid.
    monkeypatch.setattr(runtime, "_startup_inputs", lambda _: (detached, options))
    before = {str(p): p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    monkeypatch.setattr(os, "getuid", lambda: 0)
    monkeypatch.setattr(os, "getgid", lambda: 0)
    monkeypatch.setattr(sandbox, "capabilities", lambda: (APPROVED_SIX,) * 3)
    monkeypatch.setattr(journal_module, "S1InstallJournal", lambda **_: pytest.fail("S1 consumed"))
    # TEST root/capability values only, not a real granted host envelope.
    daemon.validate_execution_envelope(daemon.ROOTFUL_CNI)
    with pytest.raises(ValueError, match="RuntimeGPUHostInstallRejected"):
        runtime._configured(value, readonly=False)
    assert before == {str(p): p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}


def test_32_restarted_rejections_preserve_original_S1_and_launch_inputs(
    tmp_path, declaration, monkeypatch
):
    value = startup(tmp_path, declaration)
    detached, options = runtime._startup_inputs(value)
    monkeypatch.setattr(runtime, "_startup_inputs", lambda _: (copy.deepcopy(detached), options))
    writer = journal_module.S1InstallJournal(**value["journal"])
    assert writer.begin_create(writer.items[0]) == "IntentDurable"
    assert writer.durable_status()["unknown_request_outcome"]
    writer.close()
    original = tmp_path / "install" / "s1-install.sqlite"
    before = original.read_bytes()
    monkeypatch.setattr(os, "getuid", lambda: 0)
    monkeypatch.setattr(os, "getgid", lambda: 0)
    monkeypatch.setattr(sandbox, "capabilities", lambda: (APPROVED_SIX,) * 3)
    monkeypatch.setattr(journal_module, "S1InstallJournal", lambda **_: pytest.fail("S1 consumed"))

    def restart(_):
        with pytest.raises(ValueError):
            runtime._configured(copy.deepcopy(value), readonly=False)
        return True

    with ThreadPoolExecutor(8) as pool:
        assert all(pool.map(restart, range(32)))
    assert original.read_bytes() == before
    assert list(tmp_path.rglob("s1-install.sqlite")) == [original]


def test_readonly_unknown_needs_no_new_native_capabilities(tmp_path, monkeypatch):
    value = bootstrap_inputs(tmp_path)
    args = dict(value["journal"], registered=None, items=None)
    writer = journal_module.S1InstallJournal(**args)
    from test_runtime_gpu_host_bootstrap import plan

    assert writer.begin_host_install(plan(writer).record(), "parent") == "IntentDurable"
    before = writer.host_status()
    assert before["unknown_request_outcome"]
    writer.close()
    monkeypatch.setattr(runtime, "_validate_launch_envelope", lambda *_: pytest.fail("NEW launch"))
    for _ in range(2):
        reader, manager, host, inputs = runtime._configured(value, readonly=True)
        try:
            assert reader.host_status() == before
            assert manager is host is inputs is None
        finally:
            reader.close()


CHILD = r"""
import ctypes,json,os,site,sys
site.addsitedir(sys.argv[1])
sys.path[:0]=json.loads(sys.argv[2])
from gpu_platform_agent import runtime_gpu_host_runtime as runtime
from gpu_platform_agent import runtime_daemon_process as daemon
from gpu_platform_agent import runtime_gpu_current as gpu
from gpu_platform_agent.runtime_sandbox_current import capabilities
case=sys.argv[3];required=gpu.GPU_ADMISSION_CAPS|daemon.CNI_CAPS
assert os.getuid()==os.getgid()==0
lib=ctypes.CDLL(None,use_errno=True)
class H(ctypes.Structure): _fields_=[('version',ctypes.c_uint32),('pid',ctypes.c_int)]
class D(ctypes.Structure): _fields_=[('effective',ctypes.c_uint32),('permitted',ctypes.c_uint32),('inheritable',ctypes.c_uint32)]
h=H(0x20080522,0);d=(D*2)();assert lib.capget(ctypes.byref(h),d)==0
if case.startswith('missing-'):
 bit=int(case.split('-')[1]);kind=case.split('-')[2]
 if kind=='bounding': assert lib.prctl(24,bit,0,0,0)==0
 else:
  word,offset=divmod(bit,32);d[word].effective&=~(1<<offset)
  if kind=='permitted': d[word].permitted&=~(1<<offset)
  assert lib.capset(ctypes.byref(h),d)==0
value={'daemon':{'execution_profile':daemon.ROOTFUL_CNI},'execution':{}}
if case=='success':
 runtime._validate_launch_envelope(value)
 assert all(mask&required==required for mask in capabilities())
 print(json.dumps({'TEST_kernel_native_envelope':True,'host_native_authority':False}))
else:
 try: runtime._validate_launch_envelope(value);raise AssertionError('missing bit accepted')
 except ValueError: pass
 assert any(mask&required!=required for mask in capabilities())
 print(json.dumps({'TEST_kernel_missing_bit_rejected':True,'host_native_authority':False}))
"""


@pytest.mark.parametrize(
    "case",
    ["success"]
    + [f"missing-{bit}-{kind}" for bit in BITS for kind in ("effective", "permitted", "bounding")],
)
def test_actual_invoking_thread_caps_in_disposable_TEST_userns(case):
    before = os.stat("/proc/thread-self/ns/user")
    paths = [p for p in sys.path if Path(p).is_dir() and "/packages/" in p]
    result = subprocess.run(
        [
            "unshare",
            "--user",
            "--map-root-user",
            sys.executable,
            "-I",
            "-S",
            "-B",
            "-c",
            CHILD,
            sysconfig.get_path("purelib"),
            json.dumps(paths),
            case,
        ],
        env={"PATH": "/usr/bin:/bin", "LANG": "C"},
        capture_output=True,
        timeout=30,
    )
    if result.returncode and b"unshare failed: Operation not permitted" in result.stderr:
        pytest.skip("Disposable TEST userns unavailable; not a positive native proof")
    assert result.returncode == 0, result.stderr.decode(errors="replace")
    proof = json.loads(result.stdout)
    assert proof["host_native_authority"] is False
    assert proof[
        "TEST_kernel_native_envelope" if case == "success" else "TEST_kernel_missing_bit_rejected"
    ]
    after = os.stat("/proc/thread-self/ns/user")
    assert (before.st_dev, before.st_ino) == (after.st_dev, after.st_ino)
