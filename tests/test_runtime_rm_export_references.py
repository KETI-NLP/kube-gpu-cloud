"""Closed TEST ioctl/FD ports; fake positives are NOT export or GPU authority."""

import ctypes as c
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_rm_client_probe as client
from gpu_platform_agent import runtime_rm_export_references as m
from gpu_platform_agent import runtime_rm_shared_probe as shared


def sessions(current=lambda: None):
    source, destination = client._Session(17, current), client._Session(17, current)
    source.root, destination.root = 0x9000, 0x9001
    return source, destination


def test_exact_public_export_import_ABI_and_input_FD():
    assert m.abi() == dict(Object=16, Export=24, Import=20, Control=32)
    assert m.Export.fd.offset == 16 and m.Import.object.offset == 4


@pytest.mark.parametrize("export", [False, True])
@pytest.mark.parametrize(
    "fault", ["none", "before", "after", "status", "header", "body", "session", "response-loss"]
)
def test_exact_control_current_checks_and_no_retry(monkeypatch, export, fault):
    checks = []
    calls = []

    def current():
        checks.append(1)
        if fault == ("before" if len(checks) == 1 else "after"):
            raise PermissionError

    source, _ = sessions(current)
    kind = m.Export if export else m.Import
    command = 0x3D05 if export else 0x3D06
    body = (
        m.Export(m.Object(1, 0x1001, 0x1001, 0x1003), 19, 0)
        if export
        else m.Import(19, m.Object(1, 0x1001, 0x1001, 0x1003))
    )

    def ioctl(fd, number, value):
        calls.append(1)
        assert fd == 17 and number == 0x2A
        assert (value.root, value.object, value.cmd, value.flags, value.size) == (
            0x9000,
            0x9000,
            command,
            0,
            c.sizeof(kind),
        )
        if fault == "response-loss":
            raise OSError
        value.status = 1 if fault == "status" else 0
        if fault == "header":
            value.root += 1
        if fault == "body":
            kind.from_address(value.params).fd = 20
        if fault == "session":
            source.root += 1

    monkeypatch.setattr(m, "_ioctl", ioctl)
    if fault == "none":
        m._control(source, command, body)
    else:
        with pytest.raises((ValueError, OSError)):
            m._control(source, command, body)
    assert len(calls) == (0 if fault == "before" else 1)


@pytest.mark.parametrize(
    "fault",
    [
        "command",
        "type",
        "kind",
        "device",
        "parent",
        "handle",
        "fd",
        "EMPTY_FD",
        "root",
        "session-type",
    ],
)
def test_invalid_or_library_only_export_never_touches_driver(monkeypatch, fault):
    source, _ = sessions()
    body = m.Export(m.Object(1, 0x1001, 0x1001, 0x1003), 19, 0)
    command = 0x3D05
    if fault == "command":
        command = 0x3D07
    elif fault == "type":
        command = 0x3D06
    elif fault == "kind":
        body.object.kind = 2
    elif fault == "device":
        body.object.device += 1
    elif fault == "parent":
        body.object.parent += 1
    elif fault == "handle":
        body.object.handle += 1
    elif fault == "fd":
        body.fd = -1
    elif fault == "EMPTY_FD":
        body.flags = 1
    elif fault == "root":
        source.root = 0
    else:
        source = SimpleNamespace(root=0x9000)
    monkeypatch.setattr(m, "_ioctl", lambda *a: pytest.fail("no ioctl"))
    with pytest.raises(ValueError):
        m._control(source, command, body)


@pytest.fixture
def owned(monkeypatch):
    state = SimpleNamespace(checks=0, calls=[], closed=[], fault=None)

    def current():
        state.checks += 1
        if state.fault == "current":
            raise PermissionError

    source, destination = sessions(current)

    def control(session, command, body):
        current()
        state.calls.append(command)
        if state.fault == ("export" if command == 0x3D05 else "import"):
            raise OSError

    def fcntl(fd, command, *args):
        if command == m.fcntl.F_GETFD:
            if state.fault == ("original-flags" if fd == 19 else "duplicate-flags"):
                return 0
            return m.fcntl.FD_CLOEXEC
        assert fd == 19 and command == m.fcntl.F_DUPFD_CLOEXEC and args == (0,)
        if state.fault == "dup":
            raise OSError
        if state.fault == "foreign-dup":
            return 17
        return 20

    def close(fd):
        state.closed.append(fd)
        if state.fault == ("close-original" if fd == 19 else "close-duplicate"):
            raise OSError

    monkeypatch.setattr(shared, "_device", lambda *a: 19)
    monkeypatch.setattr(m, "_control", control)
    monkeypatch.setattr(m.fcntl, "fcntl", fcntl)
    monkeypatch.setattr(m.os, "close", close)
    return m.OwnExportReferences(source, destination, 18), state


def test_explicit_reference_lifetime_single_import_and_exact_own_FD_cleanup(owned):
    obj, state = owned
    with obj:
        obj.import_once()
        with pytest.raises(ValueError):
            obj.import_once()
        assert state.closed == []
        obj.source.root = obj.destination.root = (
            0  # Logical roots gone; original FD pair still owned.
        )
        obj.close_original()
        assert state.closed == [19]
        obj.close_duplicate()
        assert state.closed == [19, 20]
    obj.close()
    assert state.closed == [19, 20] and state.calls == [0x3D05, 0x3D06]
    result = obj.report()
    assert (
        result["owned_reference_FDs_closed"]
        and not result["Linux_DMA_BUF"]
        and not result["whole_return_or_accounting_or_execution_authority"]
    )
    with pytest.raises(ValueError):
        obj.__enter__()


@pytest.mark.parametrize(
    "fault,closed",
    [
        ("current", []),
        ("original-flags", [19]),
        ("export", [19]),
        ("dup", [19]),
        ("foreign-dup", [19]),
        ("duplicate-flags", [19, 20]),
    ],
)
def test_each_partial_setup_closes_only_confirmed_own_FDs_and_never_restarts(owned, fault, closed):
    obj, state = owned
    state.fault = fault
    with pytest.raises((ValueError, OSError)):
        obj.__enter__()
    obj.close()
    assert state.closed == closed and obj.closed
    with pytest.raises(ValueError):
        obj.__enter__()
    with pytest.raises(ValueError):
        obj.report()


@pytest.mark.parametrize("fault", ["import", "current"])
def test_import_ambiguity_consumed_before_IO_and_own_cleanup_after_permission_loss(owned, fault):
    obj, state = owned
    obj.__enter__()
    state.fault = fault
    with pytest.raises((ValueError, OSError)):
        obj.import_once()
    with pytest.raises(ValueError):
        obj.import_once()
    obj.close()
    assert state.closed == [19, 20] and obj.closed
    assert state.calls.count(0x3D06) == (1 if fault == "import" else 0)


@pytest.mark.parametrize("fault", ["close-original", "close-duplicate"])
def test_close_ambiguity_is_not_retried_or_reported_clean(owned, fault):
    obj, state = owned
    obj.__enter__()
    obj.import_once()
    state.fault = fault
    with pytest.raises(OSError):
        obj.close()
    obj.close()
    assert state.closed == [19, 20] and obj.cleanup_failed
    with pytest.raises(ValueError):
        obj.report()


@pytest.mark.parametrize("field", ["fd", "current", "root"])
def test_original_session_binding_drift_denied_before_export_or_import(owned, field):
    obj, state = owned
    if field == "fd":
        obj.source.fd = 99
    elif field == "current":
        obj.source.current = lambda: None
    else:
        obj.source.root = 0xFFFF
    with pytest.raises(ValueError):
        obj.__enter__()
    assert state.calls == [] and state.closed == []


def test_fork_or_wrong_thread_never_adopts_or_closes_parent_descriptors(owned, monkeypatch):
    obj, state = owned
    obj.__enter__()
    obj.import_once()
    original = obj.owner
    obj.owner = (original[0] + 1, original[1])
    with pytest.raises(ValueError):
        obj.close()
    assert state.closed == []
    obj.owner = original
    obj.close()
    assert state.closed == [19, 20]


@pytest.mark.parametrize("field", ["control_fd", "gpu_fd", "source_root", "destination_root"])
def test_cleanup_surface_never_closes_other_objects_fields(owned, field):
    obj, state = owned
    obj.__enter__()
    obj.import_once()
    with pytest.raises(ValueError):
        obj._close(field)
    assert state.closed == []
    obj.close()
    assert state.closed == [19, 20]


@pytest.mark.parametrize("value", [None, 0, 1, "yes", {}])
def test_export_opt_in_is_explicit_boolean_before_native_context(monkeypatch, value):
    monkeypatch.setattr(shared, "_context", lambda *a, **kw: pytest.fail("no native IO"))
    with pytest.raises(ValueError):
        shared.probe(
            boot_id="TEST",
            gpu_uuid="TEST",
            current=lambda: None,
            observe_system_pages=True,
            observe_dma=True,
            export_references=value,
        )


def test_export_observation_requires_existing_page_DMA_capture(monkeypatch):
    monkeypatch.setattr(shared, "_context", lambda *a, **kw: pytest.fail("no native IO"))
    with pytest.raises(ValueError):
        shared.probe(boot_id="TEST", gpu_uuid="TEST", current=lambda: None, export_references=True)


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
        "close-gpu",
        "close-control",
        "trace-enter1",
        "trace-enter2",
        "trace-enter3",
        "trace-enter4",
        "reference-enter",
        "reference-import",
        "reference-original",
        "reference-duplicate",
        "sample5",
        "sample6",
        "errors5",
        "errors6",
        "coverage",
    ],
)
def test_complete_probe_reference_stages_and_failure_cleanup(monkeypatch, contiguous, fault):
    import test_runtime_rm_shared_probe as tests

    tests.test_whole_own_probe_partial_failure_closes_each_root_and_fd_once(
        monkeypatch, fault, True, contiguous, True, True
    )
