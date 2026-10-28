"""Real local ctypes ELF/locks; NVML/root/infrastructure positives are TEST.

The C library is a named TEST ABI emulator, never physical GPU evidence.
"""

import ctypes
import fcntl
import hashlib
import itertools
import os
import shutil
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import asdict, replace
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_gpu_driver as module
from gpu_platform_agent.gpu_device_spec import DeviceNode
from gpu_platform_agent.runtime_creator_lease import OriginalDaemonCreator
from gpu_platform_agent.runtime_gpu_host_admission import OriginalGPUHostAdmission
from gpu_platform_agent.runtime_gpu_infrastructure import OriginalGPUInfrastructure
from gpu_platform_evidence import runtime_gpu_driver as contract
from gpu_platform_evidence.allocation_lifecycle import NodeScope
from test_gpu_device_spec import GPU, mapping
from test_runtime_gpu_infrastructure import SCOPE, declared

TEST_FDS = itertools.count(700)

C = r"""
#include <stdint.h>
#include <string.h>
typedef struct {unsigned pid; unsigned long long used; unsigned gi,ci; unsigned long long protected;} Proc;
typedef struct {unsigned version,mode,count; Proc *processes;} Detail;
static unsigned fault=0, starts=0, stops=0, observer=0;
static unsigned arch=9, arch_after=9, arch_status=0, arch_reads=0, details=0;
void TEST_set(unsigned value,unsigned pid){fault=value;observer=pid;}
void TEST_architecture(unsigned before,unsigned after,unsigned status){arch=before;arch_after=after;arch_status=status;arch_reads=0;details=0;}
unsigned TEST_arch_reads(void){return arch_reads;}
unsigned TEST_details(void){return details;}
unsigned TEST_starts(void){return starts;}
unsigned TEST_stops(void){return stops;}
int nvmlInit_v2(void){starts++;return fault==1?1:0;}
int nvmlShutdown(void){stops++;return fault==17?1:0;}
int nvmlSystemGetDriverVersion(char *b,unsigned n){strncpy(b,fault==2?"999.99":"610.43.02",n);return 0;}
int nvmlDeviceGetCount_v2(unsigned *n){*n=fault==3?2:1;return 0;}
int nvmlDeviceGetHandleByIndex_v2(unsigned n,void **h){(void)n;*h=(void *)(uintptr_t)(fault==4?0:1);return 0;}
int nvmlDeviceGetUUID(void *h,char *b,unsigned n){(void)h;strncpy(b,fault==5?"GPU-00000000-0000-0000-0000-000000000002":"GPU-00000000-0000-0000-0000-000000000001",n);return 0;}
int nvmlDeviceGetMinorNumber(void *h,unsigned *n){(void)h;*n=fault==6?1:0;return 0;}
int nvmlDeviceGetArchitecture(void *h,unsigned *n){
 (void)h;arch_reads++;
 if(fault==21)return 3;
 if(arch_status)return arch_status;
 if(fault==22)return 0; /* TEST success without writing the output pointer. */
 *n=arch_reads==1?arch:arch_after;
 return 0;
}
int nvmlDeviceGetRunningProcessDetailList(void *h,Detail *d){
 (void)h;details++;
 if(d->mode!=3 || d->version!=(24u|(1u<<24)) || d->count!=4096 || !d->processes)return 90;
 if(fault==7)return 13;
 if(fault==18)return 2; /* TEST legacy driver rejects ALL, not an empty list. */
 if(fault==19)return 3; /* TEST not supported, never try a partial mode. */
 if(fault==20)return 4; /* TEST no permission, distinct from invalid argument. */
 if(fault==23 || fault==24){
  /* TEST partial success: one required memory output is never written. */
  d->count=1;
  d->processes[0].pid=observer;
  d->processes[0].gi=d->processes[0].ci=UINT32_MAX;
  if(fault==23)d->processes[0].protected=0;
  if(fault==24)d->processes[0].used=0;
  return 0;
 }
 if(fault==25){d->count=0;return 0;} /* TEST genuine empty response. */
 d->count=fault==8?4097:(fault==9?2:1);
 d->processes[0]=(Proc){observer,0,UINT32_MAX,UINT32_MAX,0};
 d->processes[1]=d->processes[0];
 if(fault==10)d->processes[0].used=UINT64_MAX;
 if(fault==11)d->processes[0].used=1;
 if(fault==12)d->processes[0].protected=1;
 if(fault==13)d->processes[0].gi=0;
 if(fault==14)d->mode=1;
 if(fault==15)d->version=0;
 if(fault==16)d->processes=0;
 return 0;
}
"""


@pytest.fixture
def backend(tmp_path, monkeypatch):
    binary = tmp_path / "TEST-nvml.so"
    subprocess.run(
        ["cc", "-Wall", "-Werror", "-shared", "-fPIC", "-x", "c", "-", "-o", str(binary)],
        input=C.encode(),
        capture_output=True,
        check=True,
    )
    native = ctypes.CDLL(str(binary))
    binary.chmod(0o644)
    native.TEST_set.argtypes = [ctypes.c_uint, ctypes.c_uint]
    native.TEST_architecture.argtypes = [ctypes.c_uint, ctypes.c_uint, ctypes.c_uint]
    native.TEST_set(0, os.getpid())
    owner = object.__new__(OriginalDaemonCreator)
    owner.scope = NodeScope(**SCOPE)
    owner.metadata = threading.RLock()
    owner.creator_identity = SimpleNamespace(namespaces=((1, 2), (3, 4), (5, 6)), sha256="a" * 64)
    owner.gpu_driver_inventory = None
    controls = {"lost": False, "checks": 0}

    def TEST_current():
        controls["checks"] += 1
        if controls["lost"]:
            raise OSError("TEST original permission lost")

    owner.current = owner._current = TEST_current
    admission = object.__new__(OriginalGPUHostAdmission)
    admission.owner = owner
    owner.gpu_host_admission = admission
    # Explicit TEST pre-pin host-placement/current and protected-FD/VMA ports.
    # Dedicated observer tests exercise the real gates separately.
    monkeypatch.setattr(OriginalGPUHostAdmission, "observer_current", lambda _: TEST_current())
    monkeypatch.setattr(module, "observer_idle", lambda *_: None)
    infra = object.__new__(OriginalGPUInfrastructure)
    infra.owner = owner
    infra.TEST_declaration = declared()
    owner.gpu_infrastructure = infra
    monkeypatch.setattr(OriginalGPUInfrastructure, "current", lambda _: TEST_current())
    monkeypatch.setattr(
        OriginalGPUInfrastructure, "declaration", lambda s: deepcopy(s.TEST_declaration)
    )
    monkeypatch.setattr(module, "thread_namespaces", lambda: owner.creator_identity.namespaces)
    # Explicit TEST root/path port, actual held local ELF and native ABI.
    monkeypatch.setattr(
        module,
        "os",
        SimpleNamespace(
            **{
                n: getattr(os, n)
                for n in (
                    "getpid",
                    "dup",
                    "fstat",
                    "read",
                    "close",
                    "makedev",
                    "RTLD_LOCAL",
                    "RTLD_NOW",
                )
            },
            getuid=lambda: 0,
            getgid=lambda: 0,
        ),
    )

    monkeypatch.setattr(
        module.os, "dup", lambda fd: fcntl.fcntl(fd, fcntl.F_DUPFD_CLOEXEC, next(TEST_FDS))
    )

    @contextmanager
    def TEST_open(_path, *, directory):
        assert _path == "/usr/lib/TEST-nvml.so" and directory is False
        fd = os.open(binary, os.O_RDONLY)
        try:
            yield fd
        finally:
            os.close(fd)

    monkeypatch.setattr(module, "opened", TEST_open)
    original_fstat = module.os.fstat

    def TEST_root(fd):
        value = original_fstat(fd)
        return SimpleNamespace(
            **{
                n: getattr(value, n)
                for n in (
                    "st_mode",
                    "st_dev",
                    "st_ino",
                    "st_size",
                    "st_mtime_ns",
                    "st_ctime_ns",
                    "st_nlink",
                )
            },
            st_uid=0,
            st_gid=0,
        )

    monkeypatch.setattr(module.os, "fstat", TEST_root)
    value = dict(
        profile=contract.PROFILE,
        scope=asdict(owner.scope),
        library="/usr/lib/TEST-nvml.so",
        library_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),
        driver_version="610.43.02",
    )
    mapped = mapping(owner.scope)
    monkeypatch.setattr(
        DeviceNode,
        "capture",
        classmethod(lambda _cls, path: next(n for n in mapped.nodes if n.path == path)),
    )
    driver = module.OriginalGPUDriverInventory(owner, mapped, value)
    try:
        yield driver, native, controls, binary, owner
    finally:
        driver.close()


def test_original_full_ALL_abi_and_serialized_32_queries_no_claim_or_accounting(backend):
    driver, native, _, _, owner = backend
    with ThreadPoolExecutor(max_workers=8) as pool:
        values = list(pool.map(lambda _: driver.quiescent(), range(32)))
    assert all(v == values[0] for v in values)
    assert values[0]["devices"][0]["uuid"] == GPU
    assert values[0]["devices"][0]["major"] == 195
    assert native.TEST_starts() == native.TEST_stops() == 32
    assert owner.gpu_driver_inventory is driver
    assert not hasattr(owner, "gpu_claims")


@pytest.mark.parametrize("fault", [23, 24], ids=["unwritten-used", "unwritten-protected"])
@pytest.mark.parametrize("warm", [False, True], ids=["fresh", "after-complete-read"])
def test_partial_memory_output_success_is_unknown_not_zero_inventory(backend, fault, warm):
    driver, native, *_ = backend
    if warm:
        driver.quiescent()
    native.TEST_set(fault, os.getpid())
    with pytest.raises(module.GPUDriverError):
        driver.inventory()
    assert native.TEST_starts() == native.TEST_stops() == 1 + int(warm)


def test_written_empty_ALL_response_does_not_require_unused_array_outputs(backend):
    driver, native, *_ = backend
    native.TEST_set(25, os.getpid())
    assert driver.quiescent()["devices"][0]["processes"] == []
    assert native.TEST_starts() == native.TEST_stops() == 1


@pytest.mark.parametrize("architecture", [0, 1, 6, 7, 8, 11, 0xFFFFFFFF])
def test_successful_ALL_on_older_architecture_is_not_complete_release_inventory(
    backend, architecture
):
    driver, native, *_ = backend
    native.TEST_architecture(architecture, architecture, 0)
    with pytest.raises(module.GPUDriverError):
        driver.quiescent()
    assert native.TEST_starts() == native.TEST_stops() == 1
    assert native.TEST_details() == 0


@pytest.mark.parametrize("architecture", [9, 10])
def test_qualified_architecture_is_necessary_but_not_itself_release_authority(
    backend, architecture
):
    driver, native, *_ = backend
    native.TEST_architecture(architecture, architecture, 0)
    row = driver.quiescent()
    assert row["profile"] == contract.INVENTORY and row["mode"] == 3
    assert native.TEST_arch_reads() == 2 and native.TEST_details() == 1
    assert native.TEST_starts() == native.TEST_stops() == 1


@pytest.mark.parametrize("architecture", [True, False, None, "9", -1, 2**32])
def test_architecture_contract_never_coerces_untrusted_ID(architecture):
    with pytest.raises(ValueError):
        contract.physical_architecture(architecture)


@pytest.mark.parametrize("status", [2, 3, 4])
def test_architecture_query_error_denies_before_ALL_and_closes_same_session(backend, status):
    driver, native, *_ = backend
    native.TEST_architecture(9, 9, status)
    with pytest.raises(module.GPUDriverError):
        driver.quiescent()
    assert native.TEST_details() == 0
    assert native.TEST_starts() == native.TEST_stops() == 1


def test_architecture_success_without_output_is_unknown_not_zero_or_qualified(backend):
    driver, native, *_ = backend
    native.TEST_set(22, os.getpid())
    with pytest.raises(module.GPUDriverError):
        driver.quiescent()
    assert native.TEST_details() == 0
    assert native.TEST_starts() == native.TEST_stops() == 1


@pytest.mark.parametrize("after", [6, 10, 0xFFFFFFFF])
def test_changed_architecture_after_ALL_cannot_publish_inventory(backend, after):
    driver, native, *_ = backend
    native.TEST_architecture(9, after, 0)
    with pytest.raises(module.GPUDriverError):
        driver.quiescent()
    assert native.TEST_arch_reads() == 2 and native.TEST_details() == 1
    assert native.TEST_starts() == native.TEST_stops() == 1


def test_current_loss_after_architecture_cannot_call_ALL(backend, monkeypatch):
    driver, native, *_ = backend

    def revoke():
        if native.TEST_arch_reads():
            raise OSError("TEST architecture current revoked")

    monkeypatch.setattr(driver.admission, "observer_current", revoke)
    with pytest.raises(module.GPUDriverError):
        driver.quiescent()
    assert native.TEST_details() == 0
    assert native.TEST_starts() == native.TEST_stops() == 1


def test_replaced_architecture_function_denied_before_metadata_session(backend):
    driver, native, *_ = backend
    driver.functions["nvmlDeviceGetArchitecture"] = object()
    with pytest.raises(module.GPUDriverError):
        driver.quiescent()
    assert native.TEST_starts() == native.TEST_stops() == 0


@pytest.mark.parametrize("fault", range(1, 17))
def test_partial_unsupported_unavailable_MIG_changed_mapping_or_memory_denies(backend, fault):
    driver, native, *_ = backend
    native.TEST_set(fault, os.getpid())
    with pytest.raises((module.GPUDriverError, ValueError)):
        driver.quiescent()
    assert native.TEST_starts() == native.TEST_stops() == 1


@pytest.mark.parametrize(
    "change",
    ["lost", "library", "slot", "function", "signature", "infra", "mapping", "fork", "closed"],
)
def test_original_identity_drift_cannot_adopt_or_observe(backend, change):
    driver, native, controls, binary, owner = backend
    if change == "lost":
        controls["lost"] = True
    elif change == "library":
        binary.chmod(0o600)
    elif change == "slot":
        owner.gpu_driver_inventory = None
    elif change == "function":
        driver.functions["nvmlInit_v2"] = lambda: 0
    elif change == "signature":
        driver.functions["nvmlInit_v2"].argtypes = [ctypes.c_uint]
    elif change == "infra":
        owner.gpu_infrastructure = SimpleNamespace()
    elif change == "mapping":
        driver.mapping_raw = b"changed"
    elif change == "closed":
        driver.close()
    elif change == "fork":
        pid = os.fork()
        if pid == 0:
            try:
                driver.inventory()
            except module.GPUDriverError:
                os._exit(91)
            os._exit(92)
        assert os.waitpid(pid, 0)[1] == 91 << 8
        return
    with pytest.raises(module.GPUDriverError):
        driver.inventory()
    assert native.TEST_starts() == native.TEST_stops() == 0


def test_permission_loss_after_native_init_always_closes_original_session(backend, monkeypatch):
    driver, native, controls, *_ = backend
    local = driver._local

    def TEST_loss():
        if native.TEST_starts():
            controls["lost"] = True
        local()

    monkeypatch.setattr(driver, "_local", TEST_loss)
    with pytest.raises(module.GPUDriverError):
        driver.inventory()
    assert native.TEST_starts() == native.TEST_stops() == 1


def test_loader_cached_fd_alias_cannot_adopt_different_elf_inode(backend, monkeypatch):
    driver, _, _, binary, owner = backend
    original_fd, declaration = driver.fd, deepcopy(driver.raw)
    driver.close()
    prior = binary.with_suffix(".original")
    binary.rename(prior)
    shutil.copyfile(prior, binary)
    binary.chmod(0o644)
    owner.gpu_driver_inventory = None  # TEST fresh owner slot, not product reset.
    monkeypatch.setattr(
        module.os, "dup", lambda fd: fcntl.fcntl(fd, fcntl.F_DUPFD_CLOEXEC, original_fd)
    )
    import json

    with pytest.raises(module.GPUDriverError):
        module.OriginalGPUDriverInventory(owner, driver.mapping, json.loads(declaration))


@pytest.mark.parametrize("field", ["major", "inode"])
def test_original_device_node_drift_denies_without_driver_io(backend, monkeypatch, field):
    driver, native, *_ = backend
    capture = DeviceNode.capture

    def TEST_changed(_cls, path):
        original = capture(path)
        return replace(original, **{field: getattr(original, field) + 1})

    monkeypatch.setattr(DeviceNode, "capture", classmethod(TEST_changed))
    with pytest.raises(module.GPUDriverError):
        driver.inventory()
    assert native.TEST_starts() == native.TEST_stops() == 0


@pytest.mark.parametrize("change", ["admission", "uncertain"])
def test_original_observer_placement_slot_and_uncertain_session_deny(backend, change):
    driver, native, _, _, owner = backend
    if change == "admission":
        owner.gpu_host_admission = object()
    else:
        driver.session_uncertain = True
    with pytest.raises(module.GPUDriverError):
        driver.inventory()
    assert native.TEST_starts() == native.TEST_stops() == 0


def test_unknown_shutdown_is_latched_no_new_session_or_claim_release(backend):
    driver, native, _, _, owner = backend
    native.TEST_set(17, os.getpid())
    with pytest.raises(module.GPUDriverError):
        driver.inventory()
    assert driver.session_uncertain and native.TEST_starts() == 1
    assert native.TEST_stops() == 2  # One original cleanup attempt, no re-init.
    native.TEST_set(0, os.getpid())
    with pytest.raises(module.GPUDriverError):
        driver.inventory()
    assert native.TEST_starts() == 1 and owner.gpu_driver_inventory is driver


@pytest.mark.parametrize("when", ["before", "after", "failure-cleanup"])
def test_retained_or_unreadable_observer_FD_VMA_denies_and_cleanup_latches(
    backend, monkeypatch, when
):
    driver, native, *_ = backend

    def TEST_retained(*_):
        if when == "before" or native.TEST_starts():
            raise OSError("TEST retained GPU FD/VMA, no device contents")

    monkeypatch.setattr(module, "observer_idle", TEST_retained)
    if when == "failure-cleanup":
        native.TEST_set(2, os.getpid())
    with pytest.raises(module.GPUDriverError):
        driver.inventory()
    if when == "before":
        assert not driver.session_uncertain and native.TEST_starts() == native.TEST_stops() == 0
    else:
        assert driver.session_uncertain and native.TEST_starts() == native.TEST_stops() == 1
        monkeypatch.setattr(module, "observer_idle", lambda *_: None)
        with pytest.raises(module.GPUDriverError):
            driver.inventory()
        assert native.TEST_starts() == 1


@pytest.mark.parametrize(
    "change",
    [
        "unknown",
        "same_minor_other_major",
        "memory",
        "protected",
        "unavailable",
        "duplicate",
        "observer",
        "scope",
        "extra",
    ],
)
def test_closed_driver_contract_requires_explicit_exact_pair_and_original_creator(backend, change):
    driver, _, *_ = backend
    value = driver.inventory()
    infra = driver.infrastructure.declaration()
    row = value["devices"][0]["processes"][0]
    if change in {"unknown", "same_minor_other_major"}:
        row["pid"] = 999 if change == "unknown" else infra["participants"][0]["process"]["pid"]
        if change == "same_minor_other_major":
            infra["participants"][0]["devices"] = [[238, 0]]
    elif change == "memory":
        row["used_memory"] = 1
    elif change == "protected":
        row["protected_memory"] = 1
    elif change == "unavailable":
        row["used_memory"] = 2**64 - 1
    elif change == "duplicate":
        value["devices"][0]["processes"].append(dict(row))
    elif change == "observer":
        value["observer_sha256"] = "b" * 64
    elif change == "scope":
        infra["scope"]["node_uid"] = "7" * 8 + "-7777-4777-8777-" + "7" * 12
    else:
        value["extra"] = True
    with pytest.raises(ValueError):
        contract.quiescent(value, infra, creator_sha256="a" * 64)
