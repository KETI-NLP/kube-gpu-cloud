"""Installer execution envelope in disposable local user/net namespaces ONLY.

Not host-root/native/member/central/GPU/CNI-plugin acceptance. No host network
effects; only a TEST ELF child enters its newly created network namespace.
"""

import json
import os
import subprocess
from pathlib import Path

import pytest
import test_runtime_daemon_process as fixture
from gpu_platform_agent import runtime_daemon_process as module

elf = fixture.elf
installed = fixture.installed

CHILD = r"""
import ctypes,hashlib,json,os,site,sys,time
from pathlib import Path
site.addsitedir(sys.argv[3])
from gpu_platform_agent import runtime_daemon_process as module
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle,ShimIdentity
from gpu_platform_agent.scoped_runc import DirectoryPin
prefix=Path(sys.argv[1]);case=sys.argv[2]
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
if case.startswith('missing-'):
 bit=int(case.split('-')[1]);kind=case.split('-')[2]
 lib=ctypes.CDLL(None,use_errno=True)
 class H(ctypes.Structure): _fields_=[('version',ctypes.c_uint32),('pid',ctypes.c_int)]
 class D(ctypes.Structure): _fields_=[('effective',ctypes.c_uint32),('permitted',ctypes.c_uint32),('inheritable',ctypes.c_uint32)]
 h=H(0x20080522,0);d=(D*2)()
 assert lib.capget(ctypes.byref(h),d)==0
 if kind=='bounding': assert lib.prctl(24,bit,0,0,0)==0
 else:
  d[0].effective&=~(1<<bit)
  if kind=='permitted': d[0].permitted&=~(1<<bit)
  assert lib.capset(ctypes.byref(h),d)==0
with KernelProcessHandle(ShimIdentity.inspect_kernel(os.getpid())) as creator:
 try:
  daemon=module.OriginalDaemonProcess(creator=creator,binary=str(prefix/'bin/containerd'),
   binary_sha256=sha(prefix/'bin/containerd'),config=str(prefix/'runtime.toml'),
   config_sha256=sha(prefix/'runtime.toml'),prefix=str(prefix),
   prefix_pin=DirectoryPin.capture(str(prefix)),execution_profile=module.ROOTFUL_CNI,timeout=10)
 except module.DaemonProcessError:
  assert case.startswith('missing-') or case.startswith('config-')
  assert not (prefix/'original-daemon.private.log').exists()
  print(json.dumps({'rejected_before_log_and_spawn':True}));sys.exit(0)
 assert case in ('success','profile-drift','32-contenders') or case.startswith('current-')
 try:
  if case=='32-contenders':
   from concurrent.futures import ThreadPoolExecutor
   def start(_):
    try: return daemon.start()
    except module.DaemonProcessError: return None
   with ThreadPoolExecutor(32) as pool: results=list(pool.map(start,range(32)))
   held=daemon.daemon_handle;assert sum(value is held for value in results)==1
  else: held=daemon.start()
  log=prefix/'original-daemon.private.log';until=time.monotonic()+5
  while not log.read_bytes():
   assert daemon.child.poll() is None and time.monotonic()<until
   time.sleep(.01)
  proof=json.loads(log.read_bytes())
  assert proof['TEST_cni_envelope_and_exec'] and proof['TEST_new_netns_raw_loopback']
  assert proof['original_netns_unchanged'] and proof['ambient_present']==0
  daemon.current();assert daemon.daemon_handle is held
  if case=='profile-drift': daemon.execution_profile=module.METADATA_ONLY
  if case.startswith('current-'):
   original=module.bounded_read
   key=case.split('-')[1].encode()
   def changed(path):
    raw=original(path)
    if path==f'/proc/{held.inspect().pid}/status':
     rows=raw.splitlines()
     for i,row in enumerate(rows):
      if row.startswith(key+b':'):
       value=b'0' if key==b'NoNewPrivs' else b'0000000000000100'
       rows[i]=key+b':\t'+value
     raw=b'\n'.join(rows)+b'\n'
    return raw
   module.bounded_read=changed
  if case=='profile-drift' or case.startswith('current-'):
   try: daemon.current();raise AssertionError('TEST drift accepted')
   except module.DaemonProcessError: pass
  assert daemon.stop()==0
  try: daemon.start();raise AssertionError('TEST repeated start accepted')
  except module.DaemonProcessError: pass
  assert creator.inspect().pid==os.getpid()
  proof.update(explicit_owned_stop=0,not_restarted=True)
  print(json.dumps(proof))
 finally:
  if daemon.child is not None and daemon.child.poll() is None: daemon.stop()
  daemon.close()
"""


@pytest.mark.parametrize("profile", [True, 0, (), {}, "", "rootful-cni-v2", " SYS_ADMIN "])
def test_no_arbitrary_execution_profile_or_mask(installed, profile):
    with pytest.raises(module.DaemonProcessError):
        module.OriginalDaemonProcess(**installed, execution_profile=profile)
    assert not (Path(installed["prefix"]) / "original-daemon.private.log").exists()


def test_explicit_CNI_profile_does_not_elevate_development_host(installed):
    if os.getuid() == 0:
        pytest.skip("Negative non-root host case only")
    with pytest.raises(module.DaemonProcessError):
        module.OriginalDaemonProcess(**installed, execution_profile=module.ROOTFUL_CNI)
    assert not (Path(installed["prefix"]) / "original-daemon.private.log").exists()


@pytest.mark.parametrize(
    "case",
    ["success", "profile-drift", "32-contenders"]
    + ["current-" + key for key in ("CapEff", "CapPrm", "CapInh", "CapBnd", "CapAmb", "NoNewPrivs")]
    + [
        f"missing-{bit}-{kind}"
        for bit in (8, 12, 13, 21)
        for kind in ("effective", "permitted", "bounding")
    ]
    + ["config-netns", "config-bins", "config-conf"],
)
def test_closed_CNI_profile_real_kernel_exec_and_owned_cleanup_in_TEST_userns(installed, case):
    prefix = Path(installed["prefix"])
    config = Path(installed["config"])
    original = config.read_text()
    original = "test_cni_probe = true\n" + original
    original += (
        '[plugins."io.containerd.cri.v1.runtime"]\nnetns_mounts_under_state_dir = true\n'
        '[plugins."io.containerd.cri.v1.runtime".cni]\n'
        f'bin_dirs = ["{prefix}/cni/bin"]\nconf_dir = "{prefix}/cni/conf"\n'
    )
    if case == "config-netns":
        original = original.replace(
            "netns_mounts_under_state_dir = true", "netns_mounts_under_state_dir = false"
        )
    if case == "config-bins":
        original = original.replace(str(prefix) + "/cni/bin", "/opt/cni/bin")
    if case == "config-conf":
        original = original.replace(str(prefix) + "/cni/conf", "/etc/cni/net.d")
    config.write_text(original)
    # The host-owned system Python is uid65534 in this TEST user namespace.
    # Preserve the product's kernel executable owner check; use an exact-byte
    # disposable interpreter owned by the mapped uid instead of weakening it.
    interpreter = prefix / "TEST-python"
    interpreter.write_bytes(Path("/proc/self/exe").read_bytes())
    interpreter.chmod(0o755)
    site_packages = Path(__file__).resolve().parents[1] / ".venv/lib/python3.12/site-packages"
    before = os.stat("/proc/thread-self/ns/net")
    result = subprocess.run(
        [
            "unshare",
            "--user",
            "--map-root-user",
            str(interpreter),
            "-I",
            "-S",
            "-B",
            "-c",
            CHILD,
            str(prefix),
            case,
            str(site_packages),
        ],
        env={"PATH": "/usr/bin:/bin", "LANG": "C"},
        capture_output=True,
        timeout=40,
    )
    if result.returncode and b"unshare failed: Operation not permitted" in result.stderr:
        pytest.skip("Disposable user namespace unavailable; NOT a positive execution proof")
    assert result.returncode == 0, result.stderr.decode(errors="replace")
    proof = json.loads(result.stdout)
    after = os.stat("/proc/thread-self/ns/net")
    assert (before.st_dev, before.st_ino) == (after.st_dev, after.st_ino)
    if case.startswith(("missing-", "config-")):
        assert proof == {"rejected_before_log_and_spawn": True}
    else:
        assert proof["TEST_cni_envelope_and_exec"] and proof["not_restarted"]
