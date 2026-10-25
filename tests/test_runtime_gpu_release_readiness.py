"""Real local ctypes/locks; TEST ELF and source ports, NOT pilot GPU authority."""

import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_gpu_release_sources as module
from gpu_platform_agent.runtime_gpu_driver import GPUDriverError, OriginalGPUDriverInventory
from test_runtime_gpu_driver import backend as backend
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gpu_release_sources import v3
from test_scoped_runtime_guard import target as target


@pytest.fixture
def startup(backend, declaration, monkeypatch):
    driver, native, controls, _, owner = backend
    owner.gpu_release_sources = None
    events = []
    value = v3(declaration)["release_sources"]

    def source(inputs, *, threadsafe):
        assert threadsafe is True
        capability = inputs["directory"].split("/")[2]
        assert capability in dict((c, None) for c, _, _ in module.CLASSES)
        assert native.TEST_starts() == native.TEST_stops() == 1
        events.append(("open", capability))
        return SimpleNamespace(
            box=SimpleNamespace(
                registered={
                    "registration": dict(
                        capabilities=[capability],
                        scope=asdict(owner.scope),
                        source_id=capability,
                        principal=capability,
                        public_key=capability,
                    )
                }
            ),
            remote=SimpleNamespace(token=capability),
            current=lambda: events.append(("current", capability)),
            close=lambda: events.append(("close", capability)),
        )

    monkeypatch.setattr(module, "RuntimeReleaseSource", source)
    return driver, native, controls, owner, value, events


@pytest.mark.parametrize("fault", list(range(1, 11)) + [13, 14, 15, 16, 17, 18, 19, 20, 21, 22])
def test_unavailable_backend_denies_before_any_release_source_or_owner_slot(startup, fault):
    driver, native, _, owner, value, events = startup
    native.TEST_set(fault, os.getpid())
    with pytest.raises(GPUDriverError):
        module.OriginalGPUReleaseSources(owner, driver, value)
    assert events == [] and owner.gpu_release_sources is None
    assert owner.gpu_driver_inventory is driver
    assert not hasattr(owner, "gpu_claims")


@pytest.mark.parametrize("architecture", [0, 6, 8, 11, 0xFFFFFFFF])
def test_unsupported_architecture_denies_before_ALL_or_credentials(startup, architecture):
    driver, native, _, owner, value, events = startup
    native.TEST_architecture(architecture, architecture, 0)
    with pytest.raises(GPUDriverError):
        module.OriginalGPUReleaseSources(owner, driver, value)
    assert not events and owner.gpu_release_sources is None
    assert native.TEST_details() == 0
    assert native.TEST_starts() == native.TEST_stops() == 1


@pytest.mark.parametrize("fault", [0, 11, 12])
def test_readable_nonzero_inventory_is_not_an_extra_quiescence_prerequisite(startup, fault):
    driver, native, _, owner, value, events = startup
    native.TEST_set(fault, os.getpid())
    registry = module.OriginalGPUReleaseSources(owner, driver, value)
    try:
        assert owner.gpu_release_sources is registry
        assert len([e for e in events if e[0] == "open"]) == 3
        assert native.TEST_details() == 1 and not registry.nodes
        assert not hasattr(registry, "driver_witness")
        # Readiness is never reused as current or pre-Close return proof.
        native.TEST_set(18, os.getpid())
        registry.current()  # Metadata current is still not an ALL query.
        with pytest.raises(GPUDriverError):
            driver.quiescent()
        assert native.TEST_starts() == native.TEST_stops() == 2
        assert owner.gpu_release_sources is registry
    finally:
        registry.close()


def test_current_revocation_after_query_never_opens_source(startup, monkeypatch):
    driver, native, controls, owner, value, events = startup
    inventory = OriginalGPUDriverInventory.inventory

    def revoke(self):
        result = inventory(self)
        controls["lost"] = True
        return result

    monkeypatch.setattr(OriginalGPUDriverInventory, "inventory", revoke)
    with pytest.raises(OSError, match="TEST original permission lost"):
        module.OriginalGPUReleaseSources(owner, driver, value)
    assert native.TEST_starts() == native.TEST_stops() == 1
    assert not events and owner.gpu_release_sources is None


def test_instance_callback_cannot_skip_concrete_startup_inventory(startup):
    driver, native, _, owner, value, events = startup
    native.TEST_set(18, os.getpid())
    driver.inventory = lambda: events.append(("forged", "inventory"))
    with pytest.raises(GPUDriverError):
        module.OriginalGPUReleaseSources(owner, driver, value)
    assert not events and owner.gpu_release_sources is None
    assert native.TEST_starts() == native.TEST_stops() == 1


@pytest.mark.parametrize("slot", ["gpu_driver_inventory", "gpu_release_sources"])
def test_owner_slot_change_during_query_never_overwrites_original_or_opens_sources(
    startup, monkeypatch, slot
):
    driver, native, _, owner, value, events = startup
    inventory = OriginalGPUDriverInventory.inventory
    replacement = object()

    def changed(self):
        result = inventory(self)
        setattr(owner, slot, replacement)
        return result

    monkeypatch.setattr(OriginalGPUDriverInventory, "inventory", changed)
    with pytest.raises(ValueError):
        module.OriginalGPUReleaseSources(owner, driver, value)
    assert getattr(owner, slot) is replacement and not events
    assert native.TEST_starts() == native.TEST_stops() == 1


def test_32_startup_races_open_sources_once_and_never_requery_after_slot_commit(startup):
    driver, native, _, owner, value, events = startup

    def create(_):
        try:
            return module.OriginalGPUReleaseSources(owner, driver, value)
        except ValueError:
            return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(create, range(32)))
    winners = [v for v in results if v is not None]
    assert winners == [owner.gpu_release_sources]
    assert native.TEST_starts() == native.TEST_stops() == 1
    assert len([e for e in events if e[0] == "open"]) == 3
    winners[0].close()


def test_new_registry_after_metadata_close_cannot_adopt_or_repeat_readiness(startup):
    driver, native, _, owner, value, events = startup
    original = module.OriginalGPUReleaseSources(owner, driver, value)
    original.close()
    before = list(events)
    with pytest.raises(ValueError):
        module.OriginalGPUReleaseSources(owner, driver, value)
    assert owner.gpu_release_sources is original
    assert native.TEST_starts() == native.TEST_stops() == 1 and events == before
