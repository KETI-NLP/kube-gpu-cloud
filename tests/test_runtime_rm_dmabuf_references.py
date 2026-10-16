"""TEST-only closed syscall/FD metadata ports; no kernel/export authority."""

from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_rm_dmabuf_references as m
from gpu_platform_agent import runtime_rm_export_references as base
from gpu_platform_agent import runtime_rm_shared_probe as shared


def test_exact_kernel_ioctl_ABI_not_the_RMAPI_control():
    assert m.abi() == dict(Export=2608, ioctl=217, bytes=16384, allow_mmap=False)
    assert m.Export.root.offset == 4 and m.Export.status.offset == 2600


@pytest.fixture
def owned(monkeypatch):
    from test_runtime_rm_export_references import sessions

    state = SimpleNamespace(fault=None, calls=[], closed=[], checks=0)

    def current():
        state.checks += 1
        if (
            state.fault == "current"
            or state.fault == "after-current"
            and state.calls
            or state.fault == "final-current"
            and state.checks >= 4
        ):
            raise PermissionError
        if state.fault == "after-binding" and state.calls:
            obj.source.fd = 99

    source, destination = sessions(current)
    obj = m.OwnDMABufReferences(source, destination, 18)

    def ioctl(fd, command, value):
        state.calls.append(1)
        assert fd == 18 and command == (3 << 30) | (2608 << 16) | (ord("F") << 8) | 217
        assert (value.fd, value.root, value.total, value.count, value.index, value.size) == (
            -1,
            0x9000,
            1,
            1,
            0,
            16384,
        )
        assert value.mapping == value.allow_mmap == 0
        assert list(value.handles) == [0x1003] + [0] * 127
        assert list(value.offsets) == [0] * 128
        assert list(value.sizes) == [16384] + [0] * 127
        if state.fault == "response-loss":
            raise OSError
        value.fd = 17 if state.fault == "foreign-fd" else -1 if state.fault == "no-fd" else 19
        value.status = 1 if state.fault == "status" else 0
        if state.fault == "body":
            value.handles[1] = 0xFFFF
        return 1 if state.fault == "result" else 0

    def fcntl(fd, command, *args):
        if command == m.fcntl.F_GETFD:
            return 0 if state.fault == "dup-flags" else m.fcntl.FD_CLOEXEC
        assert fd == 19 and command == m.fcntl.F_DUPFD_CLOEXEC and args == (0,)
        if state.fault == "dup":
            raise OSError
        return 17 if state.fault == "foreign-dup" else 20

    def identity(fd):
        assert fd in {19, 20}
        if state.fault == "identity":
            raise ValueError
        return (1, 3 if fd == 20 and state.fault == "dup-identity" else 2, 16384)

    def close(fd):
        state.closed.append(fd)
        if state.fault == ("close-original" if fd == 19 else "close-duplicate"):
            raise OSError

    monkeypatch.setattr(m.os, "sysconf", lambda *a: 65536 if state.fault == "page-size" else 4096)
    monkeypatch.setattr(m.fcntl, "ioctl", ioctl)
    monkeypatch.setattr(m.fcntl, "fcntl", fcntl)
    monkeypatch.setattr(m, "_identity", identity)
    monkeypatch.setattr(m.os, "close", close)
    return obj, state


def test_original_kernel_output_and_same_inode_duplicate_single_lifetime(owned):
    obj, state = owned
    with obj:
        assert not hasattr(obj, "import_once")
        with pytest.raises(ValueError):
            obj.__enter__()
        assert state.closed == []
        obj.source.root = obj.destination.root = 0
        obj.close_original()
        assert state.closed == [19] and obj.duplicate == 20
        obj.close_duplicate()
    obj.close()
    assert state.calls == [1] and state.closed == [19, 20]
    result = obj.report()
    assert result["Linux_DMA_BUF"] and result["same_original_exporter_size_inode"]
    assert not result["imported_or_peer_mapping_tested"]
    assert not result["whole_return_or_accounting_or_execution_authority"]
    assert "ino" not in result and "fd" not in result


@pytest.mark.parametrize(
    "fault", ["response-loss", "status", "result", "body", "foreign-fd", "no-fd"]
)
def test_ambiguous_output_never_discovered_adopted_retried_or_reported_clean(owned, fault):
    obj, state = owned
    state.fault = fault
    with pytest.raises((OSError, ValueError)):
        obj.__enter__()
    assert obj.closed and obj.ambiguous_output and state.closed == []
    assert state.calls == [1] and obj.original is obj.duplicate is None
    obj.close()
    with pytest.raises(ValueError):
        obj.__enter__()
    with pytest.raises(ValueError):
        obj.report()


@pytest.mark.parametrize(
    "fault,closed,calls",
    [
        ("current", [], 0),
        ("page-size", [], 0),
        ("after-current", [19], 1),
        ("after-binding", [19], 1),
        ("identity", [19], 1),
        ("dup", [19], 1),
        ("foreign-dup", [19], 1),
        ("dup-flags", [19, 20], 1),
        ("dup-identity", [19, 20], 1),
        ("final-current", [19, 20], 1),
    ],
)
def test_each_partial_failure_closes_only_known_own_output_and_duplicate(
    owned, fault, closed, calls
):
    obj, state = owned
    state.fault = fault
    with pytest.raises((OSError, ValueError)):
        obj.__enter__()
    obj.close()
    assert state.closed == closed and len(state.calls) == calls
    with pytest.raises(ValueError):
        obj.__enter__()
    with pytest.raises(ValueError):
        obj.report()


@pytest.mark.parametrize("fault", ["close-original", "close-duplicate"])
def test_ambiguous_close_consumed_once_and_report_denied(owned, fault):
    obj, state = owned
    obj.__enter__()
    state.fault = fault
    with pytest.raises(OSError):
        obj.close()
    obj.close()
    assert state.closed == [19, 20] and obj.cleanup_failed
    with pytest.raises(ValueError):
        obj.report()


@pytest.mark.parametrize("field", ["fd", "current", "root"])
def test_original_binding_drift_rejected_before_export(owned, field):
    obj, state = owned
    setattr(obj.source, field, (lambda: None) if field == "current" else 99)
    with pytest.raises(ValueError):
        obj.__enter__()
    assert state.calls == state.closed == []


@pytest.mark.parametrize("thread", [False, True])
def test_foreign_process_or_thread_cannot_reopen_or_clean_parent(owned, thread):
    obj, state = owned
    obj.__enter__()
    owner = obj.owner
    obj.owner = (owner[0], owner[1] + 1) if thread else (owner[0] + 1, owner[1])
    with pytest.raises(ValueError):
        obj.close()
    assert state.closed == []
    obj.owner = owner
    obj.close()
    assert state.closed == [19, 20]


@pytest.mark.parametrize(
    "fault", ["none", "size", "exporter", "inode", "duplicate-key", "long", "flags", "stat-size"]
)
def test_own_FD_metadata_is_bounded_exact_and_not_an_authority(monkeypatch, fault):
    import io

    rows = "pos:\t0\nflags:\t02000002\nmnt_id:\t1\nino:\t2\nsize:\t16384\ncount:\t2\nexp_name:\tnv_dmabuf\n"
    if fault == "size":
        rows = rows.replace("16384", "8192")
    if fault == "exporter":
        rows = rows.replace("nv_dmabuf", "other")
    if fault == "inode":
        rows = rows.replace("ino:\t2", "ino:\t3")
    if fault == "duplicate-key":
        rows += "exp_name:\tnv_dmabuf\n"
    if fault == "long":
        rows += "x" * 4096

    class Path:
        def __init__(self, value):
            assert value == "/proc/self/fdinfo/19"

        def open(self):
            return io.StringIO(rows)

    monkeypatch.setattr(m, "Path", Path)
    monkeypatch.setattr(
        m.os,
        "fstat",
        lambda *a: SimpleNamespace(
            st_dev=1, st_ino=2, st_size=8192 if fault == "stat-size" else 16384
        ),
    )
    monkeypatch.setattr(m.fcntl, "fcntl", lambda *a: 0 if fault == "flags" else m.fcntl.FD_CLOEXEC)
    if fault == "none":
        assert m._identity(19) == (1, 2, 16384)
    else:
        with pytest.raises(ValueError):
            m._identity(19)


@pytest.mark.parametrize("value", [None, 0, 1, "yes", {}])
def test_explicit_boolean_before_native_IO(monkeypatch, value):
    monkeypatch.setattr(shared, "_context", lambda *a, **kw: pytest.fail("no native IO"))
    with pytest.raises(ValueError):
        shared.probe(boot_id="TEST", gpu_uuid="TEST", current=lambda: None, dmabuf_references=value)


@pytest.mark.parametrize("observe_dma,export", [(False, False), (True, True)])
def test_DMABUF_requires_page_DMA_and_excludes_RM_export_mode(monkeypatch, observe_dma, export):
    monkeypatch.setattr(shared, "_context", lambda *a, **kw: pytest.fail("no native IO"))
    with pytest.raises(ValueError):
        shared.probe(
            boot_id="TEST",
            gpu_uuid="TEST",
            current=lambda: None,
            observe_system_pages=True,
            observe_dma=observe_dma,
            export_references=export,
            dmabuf_references=True,
        )


@pytest.mark.parametrize("contiguous", [False, True])
@pytest.mark.parametrize(
    "fault",
    [
        "none",
        "pending",
        "current",
        "source-create",
        "source-free",
        "last-free",
        "register",
        "allocate",
        "duplicate",
        "close-gpu",
        "close-control",
        "trace-enter1",
        "trace-enter2",
        "trace-enter3",
        "trace-enter4",
        "reference-enter",
        "reference-original",
        "reference-duplicate",
        "sample5",
        "sample6",
        "errors5",
        "errors6",
        "coverage",
    ],
)
def test_complete_probe_DMABUF_reference_stages_and_failure_cleanup(monkeypatch, contiguous, fault):
    import test_runtime_rm_shared_probe as tests

    tests.test_whole_own_probe_partial_failure_closes_each_root_and_fd_once(
        monkeypatch, fault, True, contiguous, True, False, True
    )


def test_common_reference_cleanup_is_shared_not_a_second_owner():
    assert m.OwnDMABufReferences.__bases__ == base.OwnExportReferences.__bases__
    for name in [
        "_bound",
        "_owned",
        "_close",
        "close_original",
        "close_duplicate",
        "close",
        "__exit__",
        "_duplicate_original",
    ]:
        assert getattr(m.OwnDMABufReferences, name) is getattr(base.OwnExportReferences, name)
