"""Real local journal/locks/outbox. GPU/end/current/driver ports are TEST only."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import timedelta

import pytest
import test_runtime_gpu_physical_fact as fixtures
from gpu_platform_agent.runtime_gpu_allocation import GPUAllocationError
from gpu_platform_agent.runtime_gpu_driver import OriginalGPUDriverInventory
from gpu_platform_agent.runtime_gpu_physical_fact import GPUPhysicalFactError
from gpu_platform_evidence import runtime_gpu_physical_fact as contract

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
target = fixtures.target
certificates = fixtures.certificates
deadline_installed = fixtures.deadline_installed
fence_installed = fixtures.fence_installed
installed = fixtures.installed


@pytest.fixture
def ended(setup, monkeypatch, request):
    selected = (
        fixtures.fixtures.ended if getattr(request, "param", None) == "legacy" else fixtures.ended
    )
    return selected.__wrapped__(setup, monkeypatch)


def test_incomplete_driver_keeps_open_then_fresh_sample_precedes_new_close(ended):
    setup, _ = ended
    prepared, node, issuer, owner, *_ = setup
    driver = owner.gpu_driver_inventory
    history, claims = issuer.authority.journal.bundle(), dict(owner.gpu_claims)
    driver.TEST_controls["driver_fault"] = True
    with pytest.raises(GPUAllocationError):
        issuer.close_allocation()
    assert issuer.authority.journal.bundle() == history and owner.gpu_claims == claims
    prepared[5][0] += timedelta(seconds=5)
    driver.TEST_controls["driver_fault"] = False
    issuer.close_allocation()
    closed = issuer.authority.journal.state()["gpu_allocation_close"]
    assert closed["snapshot"]["allocation"]["ended_at"] == prepared[5][0].isoformat()
    assert closed["driver_witness"]["inventory"]["mapping_sha256"]
    assert driver.TEST_samples == ["TEST ALL driver query"]
    assert owner.gpu_claims == claims


def test_32_close_races_keep_one_original_witness_without_claim_or_effect_replay(ended):
    setup, scans = ended
    _, _, issuer, owner, _, effects, *_ = setup
    before, claims = len(effects), dict(owner.gpu_claims)
    with ThreadPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(lambda _: issuer.close_allocation(), range(32)))
    assert all(row["retained"] == 2 for row in rows)
    assert owner.gpu_driver_inventory.TEST_samples == ["TEST ALL driver query"]
    assert len(scans) == 3 and len(effects) == before and owner.gpu_claims == claims


@pytest.mark.parametrize("committed", [False, True])
def test_close_reply_loss_preserves_original_witness_or_samples_before_fresh_time(
    ended, monkeypatch, committed
):
    setup, _ = ended
    prepared, _, issuer, owner, *_ = setup
    journal = issuer.authority.journal
    append = journal.append

    def lose(kind, *args):
        if kind == "GPUAllocationClose":
            if committed:
                append(kind, *args)
            raise OSError("TEST original Close response lost")
        return append(kind, *args)

    monkeypatch.setattr(journal, "append", lose)
    with pytest.raises(GPUAllocationError):
        issuer.close_allocation()
    old = deepcopy(journal.state().get("gpu_allocation_close"))
    prepared[5][0] += timedelta(seconds=5)
    driver = owner.gpu_driver_inventory
    driver.closed = committed
    monkeypatch.setattr(journal, "append", append)
    issuer.close_allocation()
    closed = journal.state()["gpu_allocation_close"]
    if committed:
        assert closed == old and len(driver.TEST_samples) == 1
    else:
        assert old is None and len(driver.TEST_samples) == 2
        assert closed["snapshot"]["allocation"]["ended_at"] == prepared[5][0].isoformat()
    assert closed["driver_witness"] and owner.gpu_claims


@pytest.mark.parametrize("fault", ["callback", "slot-during-driver", "slot-during-permission"])
def test_original_driver_cannot_be_replaced_before_close_commit(ended, monkeypatch, fault):
    setup, _ = ended
    _, _, issuer, owner, *_ = setup
    driver = owner.gpu_driver_inventory
    history, claims = issuer.authority.journal.bundle(), dict(owner.gpu_claims)
    if fault == "callback":
        driver.quiescent = lambda: {}
    elif fault == "slot-during-driver":
        original = OriginalGPUDriverInventory.quiescent

        def changed(self):
            result = original(self)
            owner.gpu_driver_inventory = None
            return result

        monkeypatch.setattr(OriginalGPUDriverInventory, "quiescent", changed)
    else:
        original = issuer.authority.current_reader

        def changed(target, operation):
            result = original(target, operation)
            if driver.TEST_samples:
                owner.gpu_driver_inventory = None
            return result

        monkeypatch.setattr(issuer.authority, "current_reader", changed)
    with pytest.raises(GPUAllocationError):
        issuer.close_allocation()
    assert issuer.authority.journal.bundle() == history and owner.gpu_claims == claims


@pytest.mark.parametrize("ended", ["legacy"], indirect=True)
def test_later_inventory_cannot_backdate_a_legacy_logical_close(installed):
    setup, source, issuer, _, samples, *_ = installed
    history = issuer.authority.journal.bundle()
    assert "driver_witness" not in issuer.authority.journal.state()["gpu_allocation_close"]
    setup[0][5][0] += timedelta(seconds=5)
    with pytest.raises(GPUPhysicalFactError):
        issuer.observe()
    assert not samples and not issuer._rows() and source.box.status()["retained"] == 0
    assert issuer.authority.journal.bundle() == history and setup[3].gpu_claims


def test_v2_fact_replay_requires_preclose_witness_but_old_signed_shape_remains_readable(installed):
    _, _, issuer, *_ = installed
    issuer.observe()
    row = deepcopy(issuer._rows()[0])
    assert row["profile"] == contract.PROFILE
    state = issuer.authority.journal.state()
    closed = deepcopy(state["gpu_allocation_close"])
    assert closed.pop("driver_witness")
    args = (
        issuer.authority.journal.binding,
        state["operations"],
        state["gpu_allocation_open"],
        closed,
        state["deadline_kernel"],
        None,
    )
    with pytest.raises(ValueError):
        contract.validate(row, *args)
    row["profile"] = contract.LEGACY_PROFILE
    contract.validate(row, *args)  # TEST legacy bytes only, not new native authority.
