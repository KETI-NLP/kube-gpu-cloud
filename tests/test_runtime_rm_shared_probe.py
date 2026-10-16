"""Closed TEST ioctl/trace ports; positive cases are NOT actual kernel proof."""

import ctypes as c
import os
import stat
import struct
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_rm_os_block_trace as blocks
from gpu_platform_agent import runtime_rm_shared_probe as m


def test_vendor_memory_and_dup_abi_is_closed():
    assert m.abi() == dict(
        RegisterFD=4, Memory=48, MemoryFD=56, Duplicate=28, bytes=16384, flags=0x40001010
    )


@pytest.mark.parametrize("failure", ["none", "before", "after", "response-loss", "changed"])
def test_own_fd_registration_exact_abi_current_and_single_attempt(monkeypatch, failure):
    calls = []
    checks = []

    def current():
        checks.append(1)
        if failure == ("before" if len(checks) == 1 else "after"):
            raise PermissionError

    def ioctl(fd, request, value):
        calls.append(1)
        assert (
            fd == 18
            and request == (3 << 30) | (4 << 16) | (ord("F") << 8) | 201
            and value.value == 17
        )
        if failure == "response-loss":
            raise OSError
        if failure == "changed":
            value.value = 99
        return 0

    monkeypatch.setattr(m.fcntl, "ioctl", ioctl)
    if failure == "none":
        m._register_fd(18, 17, current)
        assert len(checks) == 2
    else:
        with pytest.raises((ValueError, OSError)):
            m._register_fd(18, 17, current)
    assert len(calls) == (0 if failure == "before" else 1)


@pytest.mark.parametrize("fd,control", [(17, 17), (-1, 17), (18, True), (None, 17), (18, 2**31)])
def test_invalid_registration_never_contacts_driver(monkeypatch, fd, control):
    def forbidden(*a, **kw):
        pytest.fail("invalid FD relationship must not issue ioctl")

    monkeypatch.setattr(m.fcntl, "ioctl", forbidden)
    with pytest.raises(ValueError):
        m._register_fd(fd, control, forbidden)


@pytest.mark.parametrize("operation", ["allocate", "duplicate"])
@pytest.mark.parametrize(
    "failure", ["none", "status", "identity", "revoked-before", "revoked-after", "response-loss"]
)
def test_fixed_own_ioctl_fields_current_checks_and_no_retry(monkeypatch, operation, failure):
    calls = []
    checks = []

    def current():
        checks.append(1)
        if failure == ("revoked-before" if len(checks) == 1 else "revoked-after"):
            raise PermissionError

    def ioctl(fd, request, value):
        calls.append((fd, request))
        assert fd == 17
        if operation == "allocate":
            assert request == (3 << 30) | (56 << 16) | (ord("F") << 8) | 0x27
            p = value.params
            assert (p.root, p.parent, p.new, p.klass, p.flags, p.memory, p.limit, value.fd) == (
                9,
                0x1001,
                0x1003,
                0x3E,
                m.FLAGS,
                0,
                m.BYTES - 1,
                -1,
            )
        else:
            assert request == (3 << 30) | (28 << 16) | (ord("F") << 8) | 0x34
            p = value
            assert (p.root, p.parent, p.new, p.source, p.object, p.flags) == (
                10,
                0x1001,
                0x1003,
                9,
                0x1003,
                0,
            )
        if failure == "response-loss":
            raise OSError
        p.status = 1 if failure == "status" else 0
        if failure == "identity":
            p.root = 99

    monkeypatch.setattr(m.fcntl, "ioctl", ioctl)

    def run():
        if operation == "allocate":
            return m._allocate(17, 9, current)
        return m._duplicate(17, 9, 10, current)

    if failure == "none":
        run()
        assert len(checks) == 2
    else:
        with pytest.raises((ValueError, OSError, PermissionError)):
            run()
    assert len(calls) == (0 if failure == "revoked-before" else 1)


@pytest.mark.parametrize("failure", ["none", "response-loss", "bad-identity"])
def test_root_custody_consumed_before_free_and_never_retried(monkeypatch, failure):
    calls = []
    session = SimpleNamespace(fd=17, root=9)

    def ioctl(fd, number, value):
        assert session.root == 0 and fd == 17 and number == 0x29
        calls.append(1)
        if failure == "response-loss":
            raise OSError
        if failure == "bad-identity":
            value.root = 10

    monkeypatch.setattr(m, "_ioctl", ioctl)
    if failure == "none":
        m._close_once(session)
    else:
        with pytest.raises((OSError, ValueError)):
            m._close_once(session)
    m._close_once(session)
    assert len(calls) == 1 and session.root == 0


@pytest.mark.parametrize("fault", ["none", "mode", "owner", "major", "minor"])
def test_device_validation_never_leaks_or_adopts_fd(monkeypatch, fault):
    closed = []
    monkeypatch.setattr(m.os, "open", lambda path, flags: 17)
    monkeypatch.setattr(m.os, "close", closed.append)
    monkeypatch.setattr(
        m.os,
        "fstat",
        lambda fd: SimpleNamespace(
            st_mode=stat.S_IFREG if fault == "mode" else stat.S_IFCHR,
            st_uid=1 if fault == "owner" else 0,
            st_rdev=os.makedev(194 if fault == "major" else 195, 1 if fault == "minor" else 0),
        ),
    )
    if fault == "none":
        assert m._device("/dev/nvidia0", 0) == 17 and not closed
    else:
        with pytest.raises(ValueError):
            m._device("/dev/nvidia0", 0)
        assert closed == [17]


@pytest.mark.parametrize(
    "value", [None, "GPU-bad", "GPU-217A6F07-bd96-2280-dd89-46bf9f274bab", "invalid"]
)
def test_invalid_gpu_identity_before_any_os_context_or_effect(monkeypatch, value):
    def forbidden(*a, **kw):
        pytest.fail("invalid identity must not open context or native device")

    monkeypatch.setattr(m, "_context", forbidden)
    with pytest.raises((ValueError, TypeError)):
        m.probe(boot_id="bad", gpu_uuid=value, current=lambda: None)


@pytest.mark.parametrize(
    "raw,valid",
    [
        ((0, 3, 3, 3, 1, 1, 0, 0), True),
        ((0, 3, 3, 3, 3, 3, 0, 0), True),
        ((0, 3, 3, 3, 1, 1, 1, 0), True),
        ((0, 3, 3, 3, 4, 4, 0, 0), False),
        ((0, 3, 3, 2, 1, 1, 0, 0), False),
        ((0, 1025, 1025, 1025, 0, 0, 0, 0), False),
        ((0xFEED, 3, 3, 3, 1, 1, 0, 0), False),
    ],
)
def test_sample_redacts_private_address_and_preserves_non_authority(monkeypatch, raw, valid):
    trace = object.__new__(blocks.RMOSBlockTrace)
    trace.map_fd = 17
    monkeypatch.setattr(trace, "_fresh", lambda: None)

    def bpf(cmd, arg):
        assert cmd == 1
        fd, _, key, value, _ = struct.unpack("=IIQQQ", arg)
        assert fd == 17 and c.c_uint32.from_address(key).value == 0
        c.memmove(value, struct.pack("=QQQQQQQQ", *raw), 64)

    monkeypatch.setattr(trace, "_bpf", bpf)
    if valid:
        result = trace.sample()
        assert result["pending_blocks"] == raw[1] - raw[5] and result["errors"] == raw[6]
        assert (
            result["physical_release_verified"]
            is result["accounting_or_execution_authority"]
            is False
        )
        assert "address" not in result and "object" not in result
    else:
        with pytest.raises(ValueError):
            trace.sample()


@pytest.mark.parametrize(
    "fault",
    [
        "none",
        "register",
        "allocate",
        "duplicate",
        "source-create",
        "source-free",
        "last-free",
        "sample1",
        "sample2",
        "sample3",
        "sample4",
        "pending",
        "close-gpu",
        "close-control",
        "trace-enter1",
        "trace-enter2",
        "coverage",
        "current",
    ],
)
@pytest.mark.parametrize("observe", [False, True])
def test_whole_own_probe_partial_failure_closes_each_root_and_fd_once(
    monkeypatch,
    fault,
    observe,
    contiguous=False,
    dma=False,
    references=False,
    dmabuf=False,
    import_dmabuf=False,
    importer_last=False,
    recipient_exit=None,
    recipient_import_sources=None,
    observe_os_failures=False,
):
    from gpu_platform_agent import runtime_rm_dma_map_trace as dma_module
    from gpu_platform_agent import runtime_rm_dmabuf_import as import_module
    from gpu_platform_agent import runtime_rm_dmabuf_import_trace as import_trace_module
    from gpu_platform_agent import runtime_rm_dmabuf_recipient as recipient_module
    from gpu_platform_agent import runtime_rm_dmabuf_references as dmabuf_module
    from gpu_platform_agent import runtime_rm_export_references as reference_module
    from gpu_platform_agent import runtime_rm_os_error_trace as error_module
    from gpu_platform_agent import runtime_rm_system_pages_trace as pages

    has_references = references or dmabuf

    sessions = []
    closed = []
    freed = []
    traces = []
    order = []

    def step(name):
        order.append(name)
        if fault == name:
            raise OSError("TEST-only-" + name)

    class Session:
        def __init__(self, fd, current):
            self.fd = fd
            self.root = 0
            self.index = len(sessions)
            sessions.append(self)

        def alloc(self, parent, new, klass, body):
            if klass == 0x41:
                if self.index == 0:
                    step("source-create")
                self.root = 0x9000 + self.index

        def get(self, obj, cmd, body):
            if cmd == 0x201:
                body.ids[0] = 0
            if cmd == 0x2080014A:
                data = b"GPU-217a6f07-bd96-2280-dd89-46bf9f274bab"
                body.length = len(data)
                body.data[: len(data)] = data
            if cmd == 0x20800102:
                body.rows[0].data = 2

    class Trace:
        def __init__(self, *a, **kw):
            self.index = len(traces)
            self.closed = False
            self.samples = 0
            traces.append(self)

        def __enter__(self):
            assert sessions[0].root == 0 and sessions[1].root != 0
            step("trace-enter" + str(self.index + 1))
            return self

        def __exit__(self, *args):
            self.closed = True

        def sample(self):
            self.samples += 1
            step("sample" + str(self.samples))
            pending = (
                [5, 2, 1, 1, 1, 1, 0]
                if recipient_exit is not None
                else [5, 2, 2, 2, 1, 0]
                if importer_last
                else [5, 2, 1, 1, 1, 0]
                if has_references
                else [5, 2, 1, 0]
            )[self.samples - 1]
            if fault == "pending" and self.samples == (
                7 if recipient_exit else 6 if has_references else 4
            ):
                pending = 1
            return dict(
                captured_blocks=5,
                pending_blocks=pending,
                created_entries=5,
                created_returns=5,
                destroy_entries=5 - pending,
                destroy_returns=5 - pending,
                errors=int(fault == "errors" + str(self.samples)),
            )

        def state(self):
            return dict(component_only=True)

        def coverage(self):
            step("coverage")
            return [dict(missed=0)] * 4

        def sample_for_import(self, imported):
            step("import-sample")
            return dict(TEST=True, exporter_or_peer_or_whole_return_verified=False)

        def sample_for_recipient(self, recipient):
            step("import-sample")
            return dict(TEST=True, exporter_or_peer_or_whole_return_verified=False)

        def failures(self):
            step("os-error-sites")
            return dict(TEST=True, physical_release_or_accounting_or_execution_authority=False)

    class Path:
        def __init__(self, path):
            self.path = path

        def read_text(self):
            return "0::/self\n"

    def stat_path(*a, **kw):
        return SimpleNamespace(st_mode=stat.S_IFDIR, st_uid=0, st_dev=1, st_ino=77)

    def native_free(fd, number, value):
        assert number == 0x29 and fd == 17
        session = sessions[value.root - 0x9000]
        assert session.root == 0
        freed.append(value.root)
        step("source-free" if session.index == 0 else "last-free")

    monkeypatch.setattr(m, "Path", Path)

    def close(fd):
        closed.append(fd)
        step("close-gpu" if fd == 18 else "close-control")

    monkeypatch.setattr(m, "os", SimpleNamespace(stat=stat_path, close=close))
    monkeypatch.setattr(m, "_Session", Session)
    monkeypatch.setattr(m, "TargetTrace", Trace)
    monkeypatch.setattr(m, "RMOSBlockTrace", Trace)
    monkeypatch.setattr(error_module, "RMOSErrorTrace", Trace)
    monkeypatch.setattr(pages, "RMSystemPagesTrace", Trace)
    monkeypatch.setattr(pages, "RMContiguousPagesTrace", Trace)
    monkeypatch.setattr(dma_module, "RMDMAMapTrace", Trace)
    monkeypatch.setattr(import_trace_module, "RMDMABufImportTrace", Trace)
    monkeypatch.setattr(
        dma_module,
        "linked_sample",
        lambda *a: dict(TEST=True, whole_return_or_accounting_or_execution_authority=False),
    )
    monkeypatch.setattr(m, "_context", lambda *a, **kw: (lambda: step("current"), 41, 41))
    monkeypatch.setattr(m, "_compiled_profile", lambda f: dict(TEST=True))
    monkeypatch.setattr(m, "_loaded_profile", lambda f: None)
    monkeypatch.setattr(m, "_device", lambda path, minor: 17 if minor == 255 else 18)
    monkeypatch.setattr(m, "_ioctl", native_free)
    monkeypatch.setattr(m, "_register_fd", lambda *a: step("register"))
    monkeypatch.setattr(m, "_allocate", lambda *a, **kw: step("allocate"))
    monkeypatch.setattr(m, "_duplicate", lambda *a: step("duplicate"))

    class References:
        def __init__(self, *a):
            self.closed = False
            self.original = True
            self.duplicate = True

        def __enter__(self):
            try:
                step("reference-enter")
                return self
            except BaseException:
                self.close()
                raise

        def import_once(self):
            step("reference-import")

        def close_original(self):
            if self.original:
                self.original = False
                step("reference-original")

        def close_duplicate(self):
            if self.duplicate:
                self.duplicate = False
                step("reference-duplicate")

        def close(self):
            try:
                self.close_original()
            finally:
                try:
                    self.close_duplicate()
                finally:
                    self.closed = True

        def __exit__(self, *a):
            self.close()

        def report(self):
            assert self.closed
            return dict(
                owned_reference_FDs_closed=True,
                whole_return_or_accounting_or_execution_authority=False,
            )

    monkeypatch.setattr(reference_module, "OwnExportReferences", References)
    monkeypatch.setattr(dmabuf_module, "OwnDMABufReferences", References)

    class Imported:
        def __init__(self, refs):
            self.refs = refs

        def create_once(self):
            step("import-create")

        def report(self):
            step("import-report")
            return dict(TEST=True, whole_return_or_accounting_or_execution_authority=False)

    monkeypatch.setattr(import_module, "OwnDMABufImport", Imported)

    class Recipient:
        def __init__(self, refs, *, boot_id, import_sources=None, gpu_uuid=None):
            assert boot_id == "TEST"
            assert import_sources == recipient_import_sources
            assert gpu_uuid == (
                "GPU-217a6f07-bd96-2280-dd89-46bf9f274bab" if import_sources is not None else None
            )
            self.closed = False

        def __enter__(self):
            try:
                step("recipient-enter")
                return self
            except BaseException:
                self.closed = True
                raise

        def finish(self, mode):
            assert mode == recipient_exit
            step("recipient-finish")

        def __exit__(self, *a):
            self.closed = True
            step("recipient-close")

        def report(self):
            assert self.closed
            step("recipient-report")
            return dict(TEST=True, physical_release_or_accounting_or_execution_authority=False)

    monkeypatch.setattr(recipient_module, "OwnDMABufRecipient", Recipient)
    if fault == "none":
        result = m.probe(
            boot_id="TEST",
            gpu_uuid="GPU-217a6f07-bd96-2280-dd89-46bf9f274bab",
            current=lambda: None,
            observe_system_pages=observe,
            contiguous=contiguous,
            observe_dma=dma,
            export_references=references,
            dmabuf_references=dmabuf,
            import_dmabuf=import_dmabuf,
            importer_last=importer_last,
            recipient_exit=recipient_exit,
            recipient_import_sources=recipient_import_sources,
            observe_os_failures=observe_os_failures,
        )
        assert result["owned_trace_FDs_closed"]
        assert (
            not result["whole_physical_release_verified"]
            and not result["accounting_or_execution_authority"]
        )
        assert result["after_source_root_free"]["pending_blocks"] == 2
        assert result["after_last_root_free"]["pending_blocks"] == 1
        assert (
            result["after_last_FD_close"]["pending_blocks"]
            == (1 if has_references and not importer_last else 0)
            and result["component_balanced"]
        )
        if observe:
            assert len(result["system_pages"]["samples"]) == (
                7 if recipient_exit else 6 if has_references else 4
            )
            assert result["system_pages"]["owned_trace_FDs_closed"]
            assert not result["system_pages"]["whole_physical_release_verified"]
        else:
            assert "system_pages" not in result
        if contiguous:
            assert result["ABI"]["flags"] == m.CONTIGUOUS_FLAGS
            assert result["system_pages"]["contiguous"]
        if dma:
            assert (
                len(result["DMA"]["samples"])
                == (7 if recipient_exit else 6 if has_references else 4)
                and result["DMA"]["owned_trace_FDs_closed"]
            )
            assert not result["DMA"]["whole_DMA_return_verified"]
        if references:
            assert len(result["export_references"]["samples"]) == 2
            assert result["export_references"]["ownership"]["owned_reference_FDs_closed"]
        if dmabuf:
            assert len(result["DMA_BUF_references"]["samples"]) == (3 if recipient_exit else 2)
            assert result["DMA_BUF_references"]["ownership"]["owned_reference_FDs_closed"]
        if import_dmabuf:
            assert len(result["DMA_BUF_import"]["samples"]) == 6
            assert result["DMA_BUF_import"]["owned_trace_FDs_closed"]
            assert result["DMA_BUF_import"]["importer_last"] is importer_last
            assert result["system_pages"]["stages"].index("last_root_free") == (
                4 if importer_last else 2
            )
    elif fault == "pending":
        with pytest.raises(m.RMSharedProbeIncomplete) as error:
            m.probe(
                boot_id="TEST",
                gpu_uuid="GPU-217a6f07-bd96-2280-dd89-46bf9f274bab",
                current=lambda: None,
                observe_system_pages=observe,
                contiguous=contiguous,
                observe_dma=dma,
                export_references=references,
                dmabuf_references=dmabuf,
                import_dmabuf=import_dmabuf,
                importer_last=importer_last,
                recipient_exit=recipient_exit,
                recipient_import_sources=recipient_import_sources,
                observe_os_failures=observe_os_failures,
            )
        assert not error.value.report["component_balanced"]
        assert error.value.report["after_last_FD_close"]["pending_blocks"] == 1
        assert not error.value.report["whole_physical_release_verified"]
    else:
        expected_error = ValueError if fault in {"errors5", "errors6", "errors7"} else OSError
        with pytest.raises(expected_error):
            m.probe(
                boot_id="TEST",
                gpu_uuid="GPU-217a6f07-bd96-2280-dd89-46bf9f274bab",
                current=lambda: None,
                observe_system_pages=observe,
                contiguous=contiguous,
                observe_dma=dma,
                export_references=references,
                dmabuf_references=dmabuf,
                import_dmabuf=import_dmabuf,
                importer_last=importer_last,
                recipient_exit=recipient_exit,
                recipient_import_sources=recipient_import_sources,
                observe_os_failures=observe_os_failures,
            )
    assert len(freed) == len(set(freed)) and all(s.root == 0 for s in sessions)
    assert closed == ([] if fault == "current" else [18, 17])
    for trace in traces:
        if "trace-enter" + str(trace.index + 1) in order and fault != "trace-enter" + str(
            trace.index + 1
        ):
            assert trace.closed


def test_incomplete_error_report_is_not_release_or_retry_authority():
    report = dict(
        pending_blocks=1, physical_release_verified=False, accounting_or_execution_authority=False
    )
    error = m.RMSharedProbeIncomplete(report)
    assert str(error) == "RMSharedProbeIncomplete" and error.report == report
    assert (
        not error.report["physical_release_verified"]
        and not error.report["accounting_or_execution_authority"]
    )
