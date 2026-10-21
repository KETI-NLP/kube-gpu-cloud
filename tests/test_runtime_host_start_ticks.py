"""Host census kernel birth tick zero is metadata, not runtime process custody."""

import pytest
from gpu_platform_agent import oci_deadline as oci
from gpu_platform_agent import runtime_gpu_allocation_end as end
from gpu_platform_agent import runtime_gpu_kernel_custody as custody
from gpu_platform_agent import runtime_gpu_mappings as mappings
from test_oci_deadline import stat
from test_runtime_gpu_census_membership import host as host
from test_runtime_gpu_census_membership import proc as proc
from test_runtime_gpu_census_membership import sweep


def material(pid=2, ticks=0, flags="2129984"):
    prefix, separator, tail = stat(pid=pid, ticks=ticks).rpartition(b") ")
    fields = tail.split()
    fields[6] = flags.encode()
    return prefix + separator + b" ".join(fields)


@pytest.mark.parametrize("route", ["end", "before-grant"])
def test_kernel_tick_zero_does_not_make_full_host_metadata_unreadable(host, monkeypatch, route):
    tasks, _, _ = host
    tasks[2, 2] = {"group": "/", "fds": {}}
    original = end.bounded_read

    def read(path):
        return material() if path == "/proc/2/task/2/stat" else original(path)

    for port in (mappings, end, custody):
        monkeypatch.setattr(port, "bounded_read", read)
    value = sweep(host, route)
    if route == "end":
        assert value["tasks_examined"] == 3
        assert set(value) == {"census_sha256", "tasks_examined", "fds_examined"}
    else:
        assert value is None


@pytest.mark.parametrize("pid", [2, 3, 100, 101])
@pytest.mark.parametrize("flags", ["2097152", "2129984", "4294967295"])
def test_host_kernel_zero_is_preserved_without_rewriting_or_changing_runtime_policy(pid, flags):
    raw = material(pid=pid, flags=flags)
    saved = bytes(raw)
    assert oci.host_start_ticks(raw, pid) == 0 and raw == saved
    with pytest.raises(oci.OCIError):
        oci.start_ticks(raw, pid)


@pytest.mark.parametrize(
    "flags", ["0", "64", "4194304", "-1", "True", "x", "4294967296", "4297064448"]
)
def test_zero_user_missing_kernel_bit_or_invalid_flags_is_never_host_identity(flags):
    with pytest.raises(oci.OCIError):
        oci.host_start_ticks(material(flags=flags), 2)


@pytest.mark.parametrize("ticks", [1, 987, 2**64 - 1])
@pytest.mark.parametrize("pid", [1, 2, 100])
def test_positive_ticks_and_existing_PID1_zero_are_unchanged(pid, ticks):
    raw = material(pid=pid, ticks=ticks, flags="0")
    assert oci.host_start_ticks(raw, pid) == oci.start_ticks(raw, pid) == ticks
    assert oci.host_start_ticks(material(pid=1, ticks=0, flags="0"), 1) == 0


@pytest.mark.parametrize(
    "fault", ["prefix", "short", "text", "negative", "overflow", "type", "oversize"]
)
def test_host_parser_retains_original_shape_and_boundaries(fault):
    raw = material()
    if fault == "prefix":
        raw = material(pid=3)
    elif fault == "short":
        raw = b"2 (TEST) S 0"
    elif fault in {"text", "negative", "overflow"}:
        raw = material(ticks={"text": "unknown", "negative": -1, "overflow": 2**64}[fault])
    elif fault == "type":
        raw = bytearray(raw)
    elif fault == "oversize":
        raw = b"2 (" + b"X" * 65536 + b") " + raw.rpartition(b") ")[2]
    with pytest.raises(oci.OCIError):
        oci.host_start_ticks(raw, 2)


@pytest.mark.parametrize("route", ["end", "before-grant"])
@pytest.mark.parametrize("fault", ["kernel-bit-lost", "birth-drift"])
def test_zero_kernel_task_still_requires_stable_original_birth_and_flags(
    host, monkeypatch, route, fault
):
    tasks, _, _ = host
    tasks[2, 2] = {"group": "/", "fds": {}}
    original = end.bounded_read
    reads = []

    def read(path):
        if path != "/proc/2/task/2/stat":
            return original(path)
        reads.append(path)
        if len(reads) == 1:
            return material()
        return material(flags="0") if fault == "kernel-bit-lost" else material(ticks=1)

    for port in (mappings, end, custody):
        monkeypatch.setattr(port, "bounded_read", read)
    with pytest.raises(ValueError):
        sweep(host, route)
    assert len(reads) == 2
