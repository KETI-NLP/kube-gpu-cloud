"""Actual local TEST ELF/ctypes; root/current/NVML positives are TEST, not GPU."""

# ruff: noqa: F811
import fcntl
import json
import os
from contextlib import contextmanager

import pytest
from gpu_platform_agent import runtime_gpu_driver as native
from test_runtime_gpu_driver import TEST_FDS, backend  # noqa: F401
from test_runtime_gpu_infrastructure import SCOPE

from scripts import runtime_first_driver_probe as module


@pytest.fixture
def probe(backend, monkeypatch):
    driver, library, controls, _, _ = backend
    monkeypatch.setattr(module, "os", native.os)

    @contextmanager
    def opened(*a, **kw):
        # Each real native frame has a fresh process/loader. These TEST cases
        # share one pytest process: use the existing unique TEST fd range so
        # dlopen cannot cache another fixture's reused /proc/self/fd pathname.
        with native.opened(*a, **kw) as original:
            fd = fcntl.fcntl(original, fcntl.F_DUPFD_CLOEXEC, next(TEST_FDS))
            try:
                yield fd
            finally:
                os.close(fd)

    monkeypatch.setattr(module, "opened", opened)
    calls = []

    def current():
        calls.append(1)
        if controls["lost"]:
            raise OSError("TEST-original-current-lost")

    return json.loads(driver.raw), current, library, controls, calls


def test_all_readability_uses_existing_ABI_without_quiescence(probe):
    declaration, current, lib, _, calls = probe
    result = module.probe(declaration, SCOPE, current)
    assert len(calls) >= 5 and lib.TEST_starts() == lib.TEST_stops() == 1
    assert result["metadata_session_closed"] and result["ALL_mode"] == 3
    assert not result["quiescence_verified"]
    assert not result["physical_or_execution_or_accounting_authority"]
    assert "processes" not in result


@pytest.mark.parametrize("fault", [1, 2, 4, 7, 8, 14, 15, 16, 17, 18])
def test_unsupported_partial_or_corrupt_query_never_falls_back_or_grants(probe, fault):
    declaration, current, lib, _, _ = probe
    lib.TEST_set(fault, os.getpid())
    with pytest.raises(ValueError):
        module.probe(declaration, SCOPE, current)
    assert lib.TEST_starts() == lib.TEST_stops() == 1


def test_original_loss_after_init_closes_same_metadata_session(probe):
    declaration, current, lib, controls, calls = probe

    def lost():
        if len(calls) == 2:
            controls["lost"] = True
        current()

    with pytest.raises(OSError, match="TEST-original-current-lost"):
        module.probe(declaration, SCOPE, lost)
    assert lib.TEST_starts() == lib.TEST_stops() == 1


@pytest.mark.parametrize("response", [True, {}, {"ready": True}])
def test_cached_current_denied_before_library_or_init(probe, monkeypatch, response):
    declaration, _, lib, _, _ = probe
    monkeypatch.setattr(module, "opened", lambda *a, **kw: pytest.fail("no library IO"))
    with pytest.raises(ValueError):
        module.probe(declaration, SCOPE, lambda: response)
    assert lib.TEST_starts() == lib.TEST_stops() == 0


def test_scope_or_library_pin_mismatch_denies_before_init(probe):
    declaration, current, lib, _, _ = probe
    with pytest.raises(ValueError):
        module.probe(declaration, SCOPE | dict(node_uid="foreign"), current)
    declaration["library_sha256"] = "e" * 64
    with pytest.raises(ValueError):
        module.probe(declaration, SCOPE, current)
    assert lib.TEST_starts() == lib.TEST_stops() == 0


def test_reader_closes_on_ABI_rejection(probe, monkeypatch):
    declaration, current, lib, _, _ = probe
    lib.TEST_set(18, os.getpid())
    original = module.opened
    closed = []

    @contextmanager
    def opening(*a, **kw):
        try:
            with original(*a, **kw) as fd:
                yield fd
        finally:
            closed.append(True)

    monkeypatch.setattr(module, "opened", opening)
    with pytest.raises(ValueError):
        module.probe(declaration, SCOPE, current)
    assert closed == [True]
