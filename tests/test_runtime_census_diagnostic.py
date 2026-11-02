"""Failure-only metadata tests, not GPU/cluster/physical-return evidence."""

import json
import stat
from types import FunctionType, SimpleNamespace

import pytest
from gpu_platform_agent import runtime_gpu_kernel_custody as custody
from gpu_platform_agent import runtime_gpu_mappings as mappings
from gpu_platform_agent.runtime_startup_diagnostic import census_failure_locations
from runtime_host_census_fixture import synthetic_host_tables
from test_runtime_gpu_admission_descriptors import cuts as cuts
from test_runtime_gpu_admission_descriptors import info


def rows(error):
    value = census_failure_locations(error)
    assert len(value) <= 8
    assert all(set(v) == {"component", "line", "error_kind"} for v in value)
    assert all(type(v["line"]) is int and v["line"] > 0 for v in value)
    assert not any(s in json.dumps(value) for s in ("TEST_SECRET", "/proc/", ".py", "errno"))
    return value


class ExternalMissing(FileNotFoundError):
    pass


@pytest.mark.parametrize("cut", [0, 1])
@pytest.mark.parametrize(
    "error,kind",
    [
        (FileNotFoundError, "missing-entry"),
        (PermissionError, "permission-denied"),
        (OSError, "os-error"),
        (ExternalMissing, "product-check-or-other"),
    ],
)
def test_nested_FD_cut_retains_closed_failure_kind_without_OS_text(cuts, cut, error, kind):
    cuts["rows"][cut]["0"] = error("TEST_SECRET /proc/private/credential")
    with pytest.raises(mappings.GPUDeviceMappingsError) as caught:
        mappings.admission_device_descriptors(100, 101, {195}, remaining=8)
    value = rows(caught.value)
    assert {"census:FD-reader", "census:FD-cut"} <= {v["component"] for v in value}
    assert any(v["component"] == "census:FD-cut" and v["error_kind"] == kind for v in value)


def test_protected_identity_mismatch_is_not_an_unresolved_FD(cuts):
    cuts["rows"][1]["4"] = info(stat.S_IFCHR | 0o600, 21, 195, 255)
    with pytest.raises(mappings.GPUDeviceMappingsError) as caught:
        mappings.admission_device_descriptors(100, 101, {195}, remaining=8)
    value = rows(caught.value)
    assert value and all(v["error_kind"] == "product-check-or-other" for v in value)
    assert not any(v["component"] == "census:FD-cut" for v in value)


@pytest.mark.parametrize("drift", ["add", "remove", "birth", "task-id"])
def test_completed_task_sweep_membership_drift_has_no_stale_FD_explanation(monkeypatch, drift):
    synthetic_host_tables(monkeypatch)
    initial = {(100, 101): (1, b"0::/TEST\n")}
    final = dict(initial)
    if drift == "add":
        final[100, 102] = (1, b"0::/TEST\n")
    elif drift == "remove":
        final.clear()
    elif drift == "birth":
        final[100, 101] = (2, b"0::/TEST\n")
    else:
        final[100, 102] = final.pop((100, 101))
    inventories = iter([initial, final])
    monkeypatch.setattr(custody, "host_task_inventory", lambda: next(inventories))
    monkeypatch.setattr(custody, "original_infrastructure", lambda *_: None)
    monkeypatch.setattr(custody, "device_descriptors", lambda *_, **__: ([], 0))
    monkeypatch.setattr(custody, "device_mappings", lambda *_, **__: ([], 0))

    def read(path):
        assert path in {"/proc/100/task/101/stat", "/proc/100/task/101/cgroup"}
        if path.endswith("cgroup"):
            return b"0::/TEST\n"
        return b"101 (TEST_SECRET) " + b" ".join([b"0"] * 19 + [b"1"])

    monkeypatch.setattr(custody, "bounded_read", read)
    owner = SimpleNamespace(
        creator_identity=SimpleNamespace(pid=200), daemon_identity=SimpleNamespace(pid=201)
    )
    with pytest.raises(custody.GPUKernelCustodyError) as caught:
        custody._foreign_fds(owner, object(), {195}, None)
    value = rows(caught.value)
    assert {v["component"] for v in value} == {"census:foreign-fds", "census:global-bookend"}
    assert all(v["error_kind"] == "product-check-or-other" for v in value)


@pytest.mark.parametrize("shape", ["wrapped", "cycle", "two-cycle", "long"])
def test_exception_wrapping_and_restart_style_chains_are_bounded(cuts, shape):
    cuts["rows"][0]["0"] = FileNotFoundError("TEST_SECRET")
    with pytest.raises(mappings.GPUDeviceMappingsError) as caught:
        mappings.admission_device_descriptors(100, 101, {195}, remaining=8)
    error = caught.value
    original = rows(error)
    if shape == "wrapped":
        outer = ValueError("TEST_SECRET")
        outer.__context__ = error
        assert rows(outer) == original
    elif shape == "cycle":
        error.__context__.__context__ = error
        assert rows(error) == original
    elif shape == "two-cycle":
        outer = ValueError("TEST_SECRET")
        outer.__context__, error.__context__.__context__ = error, outer
        assert rows(outer) == original
    else:
        for _ in range(100):
            outer = ValueError("TEST_SECRET")
            outer.__context__ = error
            error = outer
        assert rows(error) == []


def test_hostile_exception_attributes_and_metaclass_are_not_invoked(cuts):
    class Meta(type):
        def __hash__(cls):
            raise AssertionError("TEST_SECRET metaclass must not run")

        def __eq__(cls, other):
            raise AssertionError("TEST_SECRET equality must not run")

    class Hostile(OSError, metaclass=Meta):
        def __getattribute__(self, name):
            raise AssertionError("TEST_SECRET attribute must not run")

    cuts["rows"][0]["0"] = Hostile("TEST_SECRET")
    with pytest.raises(mappings.GPUDeviceMappingsError) as caught:
        mappings.admission_device_descriptors(100, 101, {195}, remaining=8)
    assert any(v["component"] == "census:FD-cut" for v in rows(caught.value))


def test_equal_but_distinct_product_code_object_is_not_provenance():
    fn = mappings._device_descriptors
    clone = fn.__code__.replace()
    assert clone == fn.__code__ and clone is not fn.__code__
    caller = FunctionType(clone, fn.__globals__)
    with pytest.raises(mappings.GPUDeviceMappingsError) as caught:
        caller(0, 0, set(), remaining=0, deny_exports=False, admission=False)
    assert rows(caught.value) == []


def test_unknown_input_and_external_read_name_are_not_product_code():
    def read():
        raise FileNotFoundError("TEST_SECRET")

    with pytest.raises(FileNotFoundError) as caught:
        read()
    assert rows(caught.value) == rows(None) == rows(object()) == []


def test_diagnostic_introspection_error_is_only_empty_metadata(monkeypatch):
    monkeypatch.setattr(mappings, "_device_descriptors", object())
    assert rows(ValueError("TEST_SECRET")) == []
