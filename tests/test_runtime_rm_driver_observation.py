"""Real S1 locks/history; RM/kernel/root positives TEST, never release authority."""

# ruff: noqa: F811
import os
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace

import pytest
import test_runtime_gpu_physical_fact as fixtures
from gpu_platform_agent import runtime_gpu_driver as module
from gpu_platform_agent.runtime_gpu_physical_fact import GPUPhysicalFactError
from gpu_platform_evidence import runtime_rm_driver as contract

target = fixtures.target
elf = fixtures.elf
native_setup = fixtures.native_setup
native_os = fixtures.native_os
head = fixtures.head
handler_setup = fixtures.handler_setup
gpu_setup = fixtures.gpu_setup
image_native = fixtures.image_native
inputs = fixtures.inputs
prepared = fixtures.prepared
setup = fixtures.setup
ended = fixtures.ended
deadline_installed = fixtures.deadline_installed
fence_installed = fixtures.fence_installed
base_installed = fixtures.installed
original_quiescent = module.OriginalGPUDriverInventory.quiescent


@pytest.fixture
def installed(base_installed, monkeypatch):
    driver = base_installed[2].driver
    driver.pid, driver.is_rm = os.getpid(), True
    original = module.OriginalGPUDriverInventory.inventory

    def inventory(self):
        v = original(self)
        scope = v["declaration"]["scope"]
        device = v["devices"][0]
        observation = dict(
            profile=contract.PROBE,
            boot_id=scope["boot_id"],
            driver_version=contract.DRIVER,
            gpu_uuid=device["uuid"],
            ABI=dict(contract.ABI),
            query_class=0x2080,
            observer_pid=v["observer_pid"],
            MIG_mode=2,
            user_clients=[dict(pid=v["observer_pid"], start_ticks=100, memory=[0] * 6)],
            internal_kernel_clients_included=False,
            metadata_session_closed=True,
            physical_or_execution_or_accounting_authority=False,
        )
        result = dict(
            profile=contract.INVENTORY,
            declaration=dict(
                profile=contract.PROFILE,
                scope=scope,
                driver_version=contract.DRIVER,
                probe_sha256="a" * 64,
                gpu_uuid=device["uuid"],
            ),
            mapping_sha256=v["mapping_sha256"],
            observer_pid=v["observer_pid"],
            observer_sha256=v["observer_sha256"],
            observation=observation,
            devices=[{k: device[k] for k in ("uuid", "major", "minor")}],
        )
        contract.inventory(result)
        return result

    monkeypatch.setattr(module.OriginalGPUDriverInventory, "inventory", inventory)
    yield base_installed


def test_original_rm_observation_is_durable_idempotent_and_not_release(installed):
    setup, source, issuer, _, samples, *_ = installed
    driver, node = issuer.driver, issuer.node
    claims = dict(setup[3].gpu_claims)
    one = driver.retain_observation(node)
    two = driver.retain_observation(node)
    assert one == two and one["retained"] == 1
    state = issuer.authority.journal.state()
    assert len(state["gpu_driver_observations"]) == 1 and not state.get("gpu_physical_facts")
    assert source.box.status()["retained"] == 0 and setup[3].gpu_claims == claims
    with pytest.raises(module.GPUDriverError):
        original_quiescent(driver)
    with pytest.raises(GPUPhysicalFactError):
        issuer.observe()
    assert len(samples) == 3  # Two observations plus rejected legacy TEST physical path.
    assert all(
        one[k] is False
        for k in ("physical_release_verified", "settlement_authorized", "execution_enabled")
    )


def test_32_competitors_keep_one_existing_signed_record(installed):
    _, _, issuer, *_ = installed
    with ThreadPoolExecutor(max_workers=8) as pool:
        values = list(pool.map(lambda _: issuer.driver.retain_observation(issuer.node), range(32)))
    assert all(v == values[0] for v in values)
    assert len(issuer.authority.journal.state()["gpu_driver_observations"]) == 1


@pytest.mark.parametrize("committed", [False, True])
def test_response_loss_preserves_raw_and_replay_never_queries_closed_driver(installed, committed):
    _, _, issuer, _, samples, *_ = installed
    journal = issuer.authority.journal
    append = journal.append

    def lose(*args, **kw):
        if committed:
            append(*args, **kw)
        raise OSError("TEST response lost")

    journal.append = lose
    try:
        with pytest.raises(OSError):
            issuer.driver.retain_observation(issuer.node)
    finally:
        journal.append = append
    before = len(samples)
    issuer.driver.closed = True
    state = journal.state()
    assert len(state.get("gpu_driver_observations", [])) == int(committed)
    assert len(samples) == before and not state.get("gpu_physical_facts")


def test_permission_loss_cannot_append_diagnostic_or_change_claim(installed):
    setup, _, issuer, *_ = installed
    setup[0][7][3][0] = replace(setup[0][7][3][0], permission_current=False)
    with pytest.raises(ValueError):
        issuer.driver.retain_observation(issuer.node)
    assert not issuer.authority.journal.state().get("gpu_driver_observations")


@pytest.mark.parametrize(
    "change", ["authority", "scope", "creator", "target", "device", "profile", "closed"]
)
def test_replay_cannot_relabel_diagnostic_as_positive_or_other_execution(installed, change):
    _, _, issuer, *_ = installed
    issuer.driver.retain_observation(issuer.node)
    state = issuer.authority.journal.state()
    row = deepcopy(state["gpu_driver_observations"][0])
    if change == "authority":
        row["physical_release_verified"] = True
    elif change == "scope":
        row["inventory"]["declaration"]["scope"]["boot_id"] = "00000000-0000-0000-0000-000000000001"
    elif change == "creator":
        row["inventory"]["observer_sha256"] = "b" * 64
    elif change == "target":
        row["target_sha256"] = "b" * 64
    elif change == "device":
        row["inventory"]["devices"][0]["minor"] = 1
    elif change == "profile":
        row["profile"] = "runtime-gpu-physical-release-fact/v1"
    else:
        row["inventory"]["observation"]["metadata_session_closed"] = False
    with pytest.raises(ValueError):
        contract.validate_record(
            row, issuer.authority.journal.binding, state["gpu_allocation_open"]
        )
