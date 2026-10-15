"""Local RM ioctl emulator + same original owner/FD locks; NOT GPU authority."""

# ruff: noqa: F811

import hashlib
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_gpu_driver as module
from gpu_platform_agent import runtime_rm_client_probe as rm
from gpu_platform_agent.gpu_device_spec import DeviceNode
from gpu_platform_agent.runtime_creator_lease import OriginalDaemonCreator
from gpu_platform_agent.runtime_gpu_host_admission import OriginalGPUHostAdmission
from gpu_platform_agent.runtime_gpu_infrastructure import OriginalGPUInfrastructure
from gpu_platform_evidence import runtime_gpu_driver as old
from gpu_platform_evidence import runtime_rm_driver as contract
from gpu_platform_evidence.allocation_lifecycle import NodeScope
from test_gpu_device_spec import GPU, mapping
from test_runtime_gpu_infrastructure import SCOPE, declared
from test_runtime_rm_client_probe import BOOT
from test_runtime_rm_client_probe import backend as ioctl_backend  # noqa: F401

from scripts import runtime_first_driver_probe as preflight


@pytest.fixture
def installed(ioctl_backend, monkeypatch, tmp_path):
    state, current, _ = ioctl_backend
    # Repository dirs are developer-writable. Use explicit TEST root-owned
    # metadata port on a private immutable-by-convention 0644 source copy.
    source = tmp_path / "TEST-RM-probe.py"
    source.write_bytes(Path(rm.__file__).read_bytes())
    source.chmod(0o644)
    monkeypatch.setattr(rm, "__file__", str(source))
    owner = object.__new__(OriginalDaemonCreator)
    owner.scope = NodeScope(**(SCOPE | dict(boot_id=BOOT)))
    owner.metadata = threading.RLock()
    owner.creator_identity = SimpleNamespace(
        pid=os.getpid(),
        start_ticks=os.getpid() + 100,
        namespaces=((1, 2), (3, 4), (5, 6)),
        sha256="a" * 64,
    )
    owner.gpu_driver_inventory = None
    controls = dict(lost=False)

    def check_current():
        if controls["lost"]:
            raise OSError("TEST original permission lost")
        current()

    owner.current = owner._current = check_current
    admission = object.__new__(OriginalGPUHostAdmission)
    admission.owner = owner
    owner.gpu_host_admission = admission
    infra = object.__new__(OriginalGPUInfrastructure)
    infra.owner = owner
    infra.TEST_declaration = declared()
    infra.TEST_declaration["scope"] = asdict(owner.scope)
    for m in infra.TEST_declaration["participants"]:
        m["process"]["boot_id"] = BOOT
    # Explicit TEST original infrastructure, NOT discovered/adopted trust.
    infra.TEST_declaration["participants"][0]["process"].update(
        pid=2000000000,
        start_ticks=2000000100,
    )
    owner.gpu_infrastructure = infra
    monkeypatch.setattr(OriginalGPUHostAdmission, "observer_current", lambda _: check_current())
    monkeypatch.setattr(OriginalGPUInfrastructure, "current", lambda _: check_current())
    monkeypatch.setattr(
        OriginalGPUInfrastructure, "declaration", lambda s: deepcopy(s.TEST_declaration)
    )
    monkeypatch.setattr(module, "thread_namespaces", lambda: owner.creator_identity.namespaces)
    idle = []
    monkeypatch.setattr(
        module, "observer_idle", lambda *_: idle.append(len(state["opened"]) - len(state["closed"]))
    )
    real_fstat = os.fstat

    def root_stat(fd):
        s = real_fstat(fd)
        return SimpleNamespace(
            **{
                k: getattr(s, k)
                for k in (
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

    monkeypatch.setattr(
        module,
        "os",
        SimpleNamespace(
            **{k: getattr(os, k) for k in ("getpid", "dup", "read", "close")},
            getuid=lambda: 0,
            getgid=lambda: 0,
            fstat=root_stat,
        ),
    )
    monkeypatch.setattr(preflight, "os", module.os)
    mapped = mapping(owner.scope)
    monkeypatch.setattr(
        DeviceNode,
        "capture",
        classmethod(lambda _cls, path: next(n for n in mapped.nodes if n.path == path)),
    )
    value = dict(
        profile=contract.PROFILE,
        scope=asdict(owner.scope),
        driver_version=contract.DRIVER,
        probe_sha256=hashlib.sha256(Path(rm.__file__).read_bytes()).hexdigest(),
        gpu_uuid=GPU,
    )
    driver = module.OriginalGPUDriverInventory(owner, mapped, value)
    try:
        yield driver, state, owner, controls, idle
    finally:
        driver.close()


def test_32_queries_are_serialized_original_bound_and_explicit_rm_profile(installed):
    driver, state, owner, _, idle = installed
    with ThreadPoolExecutor(max_workers=8) as pool:

        def observe(_):
            result = driver.inventory()
            driver.current()
            return result

        values = list(pool.map(observe, range(32)))
    assert all(v == values[0] for v in values)
    assert values[0]["profile"] == contract.INVENTORY
    assert state["frees"] == [0xCAFE] * 32
    assert len(state["opened"]) == len(state["closed"]) == 64
    assert idle and set(idle) == {0}
    assert owner.gpu_driver_inventory is driver and not hasattr(owner, "gpu_claims")
    with pytest.raises(ValueError):
        old.inventory(values[0])
    with pytest.raises(module.GPUDriverError):
        driver.quiescent()


@pytest.mark.parametrize(
    "fault",
    [
        "alloc",
        "uuid",
        "MIG",
        "duplicate",
        "saturated",
        "no_self",
        "zero_pid",
        "changed_pids",
        "birth",
        "per_pid_error",
        "unknown_memory",
        "instance",
        "row_pid",
        "control",
        "lost_reply",
        "free",
        "multi_gpu",
        "gpu_denied",
        "gpu_wrong",
        "MIG_pending",
        "MIG_unknown",
    ],
)
def test_partial_or_failed_rm_observation_never_returns_or_reconnects(installed, fault):
    driver, state, *_ = installed
    state["fault"] = fault
    with pytest.raises(module.GPUDriverError):
        driver.inventory()
    assert sorted(state["opened"]) == sorted(state["closed"]) and driver.session_uncertain
    calls = len(state["calls"])
    with pytest.raises(module.GPUDriverError):
        driver.inventory()
    assert len(state["calls"]) == calls


@pytest.mark.parametrize(
    "change", ["lost", "slot", "infra", "mapping", "implementation", "closed", "fork"]
)
def test_original_current_identity_or_function_loss_denies_before_gpu_io(
    installed, monkeypatch, change
):
    driver, state, owner, controls, _ = installed
    if change == "lost":
        controls["lost"] = True
    elif change == "slot":
        owner.gpu_driver_inventory = None
    elif change == "infra":
        owner.gpu_infrastructure = object()
    elif change == "mapping":
        driver.mapping_raw = b"changed"
    elif change == "implementation":
        monkeypatch.setattr(rm, "probe", lambda **kw: {})
    elif change == "closed":
        driver.close()
    else:
        child = os.fork()
        if child == 0:
            try:
                driver.inventory()
            except module.GPUDriverError:
                os._exit(91)
            os._exit(92)
        assert os.waitpid(child, 0)[1] == 91 << 8
        return
    with pytest.raises(module.GPUDriverError):
        driver.inventory()
    assert not state["opened"]


def test_permission_loss_during_rm_io_cleans_original_metadata(installed, monkeypatch):
    driver, state, _, controls, _ = installed
    original = driver._rm_current

    def lost():
        if any(n == 0x2B for n, _ in state["calls"]):
            controls["lost"] = True
        original()

    monkeypatch.setattr(driver, "_rm_current", lost)
    with pytest.raises(module.GPUDriverError):
        driver.inventory()
    assert state["frees"] == [0xCAFE] and sorted(state["opened"]) == sorted(state["closed"])


def test_replaced_infrastructure_birth_or_undeclared_client_never_quiescent(installed):
    driver, _, owner, *_ = installed
    participant = owner.gpu_infrastructure.TEST_declaration["participants"][0]
    participant["process"]["start_ticks"] += 1
    with pytest.raises(ValueError):
        contract.user_clients_clear(
            driver.inventory(),
            owner.gpu_infrastructure.declaration(),
            creator_sha256=owner.creator_identity.sha256,
        )
    participant["process"]["start_ticks"] -= 1
    participant["process"]["pid"] = 1234
    with pytest.raises(ValueError):
        contract.user_clients_clear(
            driver.inventory(),
            owner.gpu_infrastructure.declaration(),
            creator_sha256=owner.creator_identity.sha256,
        )


def test_diagnostic_RM_cannot_pass_first_execution_or_release_preflight(installed):
    driver, state, owner, *_ = installed
    import json

    with pytest.raises(ValueError):
        preflight.probe(json.loads(driver.raw), asdict(owner.scope), lambda: None)
    assert not state["calls"]


@pytest.mark.parametrize(
    "change",
    [
        "ABI",
        "Device_class",
        "kernel",
        "closed",
        "authority",
        "birth",
        "memory_bool",
        "unavailable",
        "duplicate",
        "no_self",
        "MIG_bool",
        "MIG_unknown",
        "scope",
        "observer",
    ],
)
def test_closed_RM_parser_preserves_limited_scope_and_exact_types(installed, change):
    driver, *_ = installed
    value = driver.inventory()
    observed = value["observation"]
    if change == "ABI":
        observed["ABI"]["Pids"] += 4
    elif change == "Device_class":
        observed["query_class"] = 0x80
    elif change == "kernel":
        observed["internal_kernel_clients_included"] = True
    elif change == "closed":
        observed["metadata_session_closed"] = False
    elif change == "authority":
        observed["physical_or_execution_or_accounting_authority"] = True
    elif change == "birth":
        observed["user_clients"][0]["start_ticks"] = 0
    elif change == "memory_bool":
        observed["user_clients"][0]["memory"][0] = False
    elif change == "unavailable":
        observed["user_clients"][0]["memory"][0] = 2**64 - 1
    elif change == "duplicate":
        observed["user_clients"].append(deepcopy(observed["user_clients"][0]))
    elif change == "no_self":
        observed["user_clients"] = [
            r for r in observed["user_clients"] if r["pid"] != value["observer_pid"]
        ]
    elif change == "MIG_bool":
        observed["MIG_mode"] = False
    elif change == "MIG_unknown":
        observed["MIG_mode"] = 3
    elif change == "scope":
        value["declaration"]["scope"]["boot_id"] = "00000000-0000-0000-0000-000000000001"
    else:
        value["observer_pid"] += 1
    with pytest.raises(ValueError):
        contract.inventory(value)


def test_shared_RM_driver_cannot_arm_original_release_sources(installed):
    from gpu_platform_agent.runtime_gpu_release_sources import OriginalGPUReleaseSources

    driver, state, owner, *_ = installed
    with pytest.raises(ValueError):
        OriginalGPUReleaseSources(owner, driver, {})
    assert not state["calls"]


def test_RM_declaration_cannot_be_laundered_through_legacy_ALL_inventory(installed):
    driver, *_ = installed
    value = driver.inventory()
    value.pop("observation")
    value.update(profile=old.INVENTORY, mode=3)
    value["devices"][0]["processes"] = []
    with pytest.raises(ValueError):
        old.inventory(value)
