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


@pytest.mark.parametrize("architecture", [0, 1, 6, 7, 8, 11, 0xFFFFFFFF])
def test_successful_ALL_on_older_architecture_never_returns_prereserve_ready(probe, architecture):
    declared, current, lib, _, _ = probe
    lib.TEST_architecture(architecture, architecture, 0)
    with pytest.raises(ValueError):
        module.probe(declared, SCOPE, current)
    assert lib.TEST_starts() == lib.TEST_stops() == 1
    assert lib.TEST_details() == 0


@pytest.mark.parametrize("architecture", [9, 10])
def test_qualified_architecture_only_returns_readability_not_authority(probe, architecture):
    declared, current, lib, _, _ = probe
    lib.TEST_architecture(architecture, architecture, 0)
    result = module.probe(declared, SCOPE, current)
    assert result["metadata_session_closed"] and result["ALL_mode"] == 3
    assert not result["quiescence_verified"]
    assert not result["physical_or_execution_or_accounting_authority"]
    assert lib.TEST_arch_reads() == 2 and lib.TEST_details() == 1


@pytest.mark.parametrize("status", [2, 3, 4])
def test_architecture_error_keeps_exact_API_status_and_no_ALL(probe, status):
    declared, current, lib, _, _ = probe
    lib.TEST_architecture(9, 9, status)
    with pytest.raises(module.NVMLCallRejected) as caught:
        module.probe(declared, SCOPE, current)
    assert caught.value.operation == "nvmlDeviceGetArchitecture" and caught.value.status == status
    assert lib.TEST_details() == 0 and lib.TEST_starts() == lib.TEST_stops() == 1


def test_architecture_success_without_write_never_returns_ready(probe):
    declared, current, lib, _, _ = probe
    lib.TEST_set(22, os.getpid())
    with pytest.raises(ValueError):
        module.probe(declared, SCOPE, current)
    assert lib.TEST_details() == 0 and lib.TEST_starts() == lib.TEST_stops() == 1


@pytest.mark.parametrize("after", [6, 10, 0xFFFFFFFF])
def test_architecture_drift_after_ALL_never_returns_ready(probe, after):
    declared, current, lib, _, _ = probe
    lib.TEST_architecture(9, after, 0)
    with pytest.raises(ValueError):
        module.probe(declared, SCOPE, current)
    assert lib.TEST_arch_reads() == 2 and lib.TEST_details() == 1
    assert lib.TEST_starts() == lib.TEST_stops() == 1


def test_current_revoked_by_architecture_read_stops_before_ALL(probe):
    declared, current, lib, controls, _ = probe

    def revoke():
        if lib.TEST_arch_reads():
            controls["lost"] = True
        current()

    with pytest.raises(OSError, match="TEST-original-current-lost"):
        module.probe(declared, SCOPE, revoke)
    assert lib.TEST_details() == 0 and lib.TEST_starts() == lib.TEST_stops() == 1


def test_new_invocation_rechecks_architecture_not_prior_readability(probe):
    declared, current, lib, _, _ = probe
    assert module.probe(declared, SCOPE, current)["metadata_session_closed"]
    lib.TEST_architecture(6, 6, 0)
    with pytest.raises(ValueError):
        module.probe(declared, SCOPE, current)
    assert lib.TEST_details() == 0 and lib.TEST_starts() == lib.TEST_stops() == 2


def test_execution_without_capture_keeps_legacy_ALL_shape(probe):
    declared, current, _, _, _ = probe
    result = module.probe_execution({"driver": declared}, SCOPE, current)
    assert "target_driver_preflight" not in result and result["ALL_mode"] == 3


@pytest.mark.parametrize(
    "profile",
    ["runtime-original-target-driver-lifecycle/v1", "runtime-original-target-driver-lifecycle/v2"],
)
def test_opt_in_capture_compatibility_runs_before_mandatory_ALL(probe, monkeypatch, profile):
    from gpu_platform_agent import runtime_target_driver_preflight as capture

    declared, current, lib, _, _ = probe
    events = []

    def preflight(**kw):
        assert lib.TEST_starts() == 0
        assert kw == dict(boot_id=SCOPE["boot_id"], profile=profile, current=current)
        events.append("compatibility")
        return {"TEST-readonly": True, "capture_ready": False}

    monkeypatch.setattr(capture, "preflight", preflight)
    result = module.probe_execution(
        {"driver": declared, "target_driver_observation": profile}, SCOPE, current
    )
    assert events == ["compatibility"] and lib.TEST_starts() == lib.TEST_stops() == 1
    assert result["target_driver_preflight"]["capture_ready"] is False


def test_capture_failure_never_initializes_NVML_or_creates_native_attempt(probe, monkeypatch):
    from gpu_platform_agent import runtime_target_driver_preflight as capture

    declared, current, lib, _, _ = probe

    def reject(**_):
        raise ValueError("TEST incompatible original module")

    monkeypatch.setattr(capture, "preflight", reject)
    with pytest.raises(ValueError):
        module.probe_execution(
            {"driver": declared, "target_driver_observation": "TEST-selected"}, SCOPE, current
        )
    assert lib.TEST_starts() == lib.TEST_stops() == 0


def test_capture_compatibility_never_bypasses_unsupported_ALL(probe, monkeypatch):
    from gpu_platform_agent import runtime_target_driver_preflight as capture

    declared, current, lib, _, _ = probe
    monkeypatch.setattr(capture, "preflight", lambda **_: {"TEST-readonly": True})
    lib.TEST_set(1, os.getpid())
    with pytest.raises(ValueError):
        module.probe_execution(
            {"driver": declared, "target_driver_observation": "TEST"}, SCOPE, current
        )
    assert lib.TEST_starts() == lib.TEST_stops() == 1


@pytest.fixture
def probe(backend, monkeypatch):
    driver, library, controls, _, _ = backend
    monkeypatch.setattr(module, "os", native.os)
    # These legacy cases exercise the exact native ABI in this TEST process.
    # Dedicated process tests cover actual exec/FD lifetime and RPC custody.
    monkeypatch.setattr(module, "probe_isolated", lambda *a, source: module.probe(*a))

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


@pytest.mark.parametrize("fault", [23, 24], ids=["unwritten-used", "unwritten-protected"])
@pytest.mark.parametrize("warm", [False, True], ids=["fresh", "after-complete-read"])
def test_partial_memory_output_success_cannot_pass_prereservation_probe(probe, fault, warm):
    declaration, current, lib, _, _ = probe
    if warm:
        module.probe(declaration, SCOPE, current)
    lib.TEST_set(fault, os.getpid())
    with pytest.raises(ValueError):
        module.probe(declaration, SCOPE, current)
    assert lib.TEST_starts() == lib.TEST_stops() == 1 + int(warm)


def test_written_empty_ALL_response_passes_readability_without_authority(probe):
    declaration, current, lib, _, _ = probe
    lib.TEST_set(25, os.getpid())
    result = module.probe(declaration, SCOPE, current)
    assert result["metadata_session_closed"] and not result["quiescence_verified"]
    assert not result["physical_or_execution_or_accounting_authority"]
    assert lib.TEST_starts() == lib.TEST_stops() == 1


@pytest.mark.parametrize("fault", [11, 12], ids=["busy-used", "busy-protected"])
def test_complete_nonzero_memory_is_readable_not_quiescence_or_authority(probe, fault):
    declaration, current, lib, _, _ = probe
    lib.TEST_set(fault, os.getpid())
    result = module.probe(declaration, SCOPE, current)
    assert result["metadata_session_closed"] and not result["quiescence_verified"]
    assert not result["physical_or_execution_or_accounting_authority"]
    assert lib.TEST_starts() == lib.TEST_stops() == 1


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


@pytest.mark.parametrize(
    ("fault", "operation", "status"),
    [
        (1, "nvmlInit_v2", 1),
        (7, "nvmlDeviceGetRunningProcessDetailList", 13),
        (18, "nvmlDeviceGetRunningProcessDetailList", 2),
        (19, "nvmlDeviceGetRunningProcessDetailList", 3),
        (20, "nvmlDeviceGetRunningProcessDetailList", 4),
        (17, "nvmlShutdown", 1),
    ],
)
def test_closed_numeric_API_failure_is_not_permission_empty_inventory_or_fallback(
    probe, fault, operation, status
):
    declaration, current, lib, _, _ = probe
    lib.TEST_set(fault, os.getpid())
    with pytest.raises(module.NVMLCallRejected) as caught:
        module.probe(declaration, SCOPE, current)
    error = caught.value
    assert (error.operation, error.status) == (operation, status)
    assert str(error) == f"FirstDriverALLReadabilityRejected:{operation}:{status}"
    assert declaration["library"] not in str(error) and declaration["library_sha256"] not in str(
        error
    )
    assert lib.TEST_starts() == lib.TEST_stops() == 1


@pytest.mark.parametrize(
    ("operation", "status"),
    [
        ("TEST-secret-must-not-be-exported", 2),
        (None, 2),
        ("nvmlInit_v2", True),
        ("nvmlInit_v2", -1),
        ("nvmlInit_v2", 2**32),
        ("nvmlInit_v2", "TEST-secret-must-not-be-exported"),
    ],
)
def test_untrusted_diagnostic_fields_stay_generic_and_redacted(operation, status):
    with pytest.raises(ValueError) as caught:
        module.nvml_ok(operation, status)
    assert type(caught.value) is ValueError
    assert str(caught.value) == "FirstDriverALLReadabilityRejected"


def test_fresh_read_after_failure_rechecks_current_and_never_adopts_old_readiness(probe):
    declaration, current, lib, controls, _ = probe
    lib.TEST_set(18, os.getpid())
    with pytest.raises(module.NVMLCallRejected) as caught:
        module.probe(declaration, SCOPE, current)
    assert caught.value.status == 2
    lib.TEST_set(0, os.getpid())
    result = module.probe(declaration, SCOPE, current)
    assert result["metadata_session_closed"] and not result["quiescence_verified"]
    assert lib.TEST_starts() == lib.TEST_stops() == 2
    controls["lost"] = True
    with pytest.raises(OSError, match="TEST-original-current-lost"):
        module.probe(declaration, SCOPE, current)
    assert lib.TEST_starts() == lib.TEST_stops() == 2
