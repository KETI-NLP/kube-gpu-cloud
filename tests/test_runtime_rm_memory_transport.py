"""Closed own contiguous-memory flags/native ports; not user GPU authority."""

import ctypes as c
from io import StringIO

import pytest
import test_runtime_rm_system_pages_trace as prior
from gpu_platform_agent import runtime_rm_shared_probe as shared
from gpu_platform_agent import runtime_rm_system_pages_trace as m


@pytest.mark.parametrize("contiguous", [False, True])
@pytest.mark.parametrize(
    "fault",
    ["none", "status", "flags", "limit", "fd", "current-before", "current-after", "response-loss"],
)
def test_fixed_NO_MAP_16KiB_allocation_flags_and_single_attempt(monkeypatch, contiguous, fault):
    checks = []
    calls = []

    def current():
        checks.append(1)
        if fault == ("current-before" if len(checks) == 1 else "current-after"):
            raise PermissionError

    def ioctl(fd, number, value):
        calls.append(1)
        assert fd == 17 and number == (3 << 30) | (56 << 16) | (ord("F") << 8) | 0x27
        p = value.params
        flags = shared.CONTIGUOUS_FLAGS if contiguous else shared.FLAGS
        assert (p.root, p.parent, p.new, p.klass, p.flags, p.memory, p.limit, value.fd) == (
            9,
            0x1001,
            0x1003,
            0x3E,
            flags,
            0,
            16383,
            -1,
        )
        if fault == "response-loss":
            raise OSError
        p.status = 1 if fault == "status" else 0
        if fault == "flags":
            p.flags ^= 16
        if fault == "limit":
            p.limit += 1
        if fault == "fd":
            value.fd = 19
        return 0

    monkeypatch.setattr(shared.fcntl, "ioctl", ioctl)
    if fault == "none":
        shared._allocate(17, 9, current, contiguous=contiguous)
    else:
        with pytest.raises((ValueError, OSError)):
            shared._allocate(17, 9, current, contiguous=contiguous)
    assert len(calls) == (0 if fault == "current-before" else 1)


@pytest.mark.parametrize("value", [None, 0, 1, "yes", {}])
def test_contiguous_flag_is_never_arbitrary_or_truthy(monkeypatch, value):
    monkeypatch.setattr(shared.fcntl, "ioctl", lambda *a: pytest.fail("no driver IO"))
    with pytest.raises(ValueError):
        shared._allocate(17, 9, lambda: None, contiguous=value)


def native(monkeypatch, **kwargs):
    trace, state = prior.native(monkeypatch, **kwargs)
    monkeypatch.setattr(prior.prior.original_tests.m, "CREATE", b"nv_alloc_contig_pages\0")
    monkeypatch.setattr(prior.prior.original_tests.m, "DESTROY", b"nv_free_contig_pages\0")
    trace.__class__ = m.RMContiguousPagesTrace
    trace.CREATE_FUNCTION, trace.DESTROY_FUNCTION = (
        b"nv_alloc_contig_pages\0",
        b"nv_free_contig_pages\0",
    )
    trace.scope_pin = trace._scope()

    class Path(prior.prior.original_tests.m.Path):
        def open(self):
            return StringIO(
                ""
                if state["fault"] == "notrace"
                else "nv_alloc_contig_pages [nvidia]\nnv_free_contig_pages [nvidia]\n"
            )

    monkeypatch.setattr(prior.prior.original_tests.m, "Path", Path)
    return trace, state


def test_original_contiguous_wrapper_names_and_fifteen_owned_FDs(monkeypatch):
    trace, state = native(monkeypatch)
    with trace:
        assert len(trace.coverage()) == 4
    assert trace.closed and len(trace.fds) == 15 and state["closed"] == list(reversed(trace.fds))
    with pytest.raises(ValueError):
        trace.__enter__()


@pytest.mark.parametrize("fail_at", range(1, 29))
def test_contiguous_partial_setup_closes_original_FDs(monkeypatch, fail_at):
    trace, state = native(monkeypatch, fail_at=fail_at)
    with pytest.raises(OSError):
        trace.__enter__()
    assert trace.closed and state["closed"] == list(reversed(trace.fds))


@pytest.mark.parametrize("fault", ["probe-miss", "recursion", "cookie", "foreign-prog", "notrace"])
def test_contiguous_unsupported_or_missed_never_qualified(monkeypatch, fault):
    trace, state = native(monkeypatch, fault=fault)
    with pytest.raises(ValueError):
        trace.__enter__()
    assert trace.closed and state["closed"] == list(reversed(trace.fds))


def test_contiguous_sample_is_distinct_profile_not_whole_DMA(monkeypatch):
    trace = object.__new__(m.RMContiguousPagesTrace)
    monkeypatch.setattr(
        m.RMSystemPagesTrace,
        "sample",
        lambda _: dict(
            profile="TEST",
            positive_system_page_free_returns=1,
            DMA_or_whole_GPU_return_verified=False,
            physical_release_verified=False,
        ),
    )
    result = trace.sample()
    assert result["profile"] == "runtime-target-rm-contiguous-pages-lifecycle/v1"
    assert (
        result["positive_contiguous_page_free_returns"] == 1
        and "positive_system_page_free_returns" not in result
    )
    assert (
        not result["DMA_or_whole_GPU_return_verified"] and not result["physical_release_verified"]
    )


def test_memory_abi_and_existing_profile_DEFAULTS_unchanged():
    assert c.sizeof(shared.Memory) == 48 and c.sizeof(shared.MemoryFD) == 56
    assert shared.abi()["flags"] == 0x40001010
    assert shared.CONTIGUOUS_FLAGS == shared.FLAGS & ~16
