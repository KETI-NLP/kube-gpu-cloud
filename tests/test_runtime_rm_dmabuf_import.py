"""Closed TEST own FD-import and full-probe ports; not native authority."""

from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_rm_dmabuf_import as m
from gpu_platform_agent import runtime_rm_shared_probe as shared


@pytest.fixture
def imported(monkeypatch):
    from test_runtime_rm_dmabuf_references import owned

    reference, state = owned.__wrapped__(monkeypatch)
    reference.__enter__()
    obj = m.OwnDMABufImport(reference)
    state.fault = None
    state.import_calls = []

    def ioctl(fd, number, value):
        state.import_calls.append(1)
        assert fd == 17 and number == 0x2B
        assert (value.root, value.parent, value.new, value.klass, value.size) == (
            0x9001,
            0x1001,
            0x1003,
            0x71,
            40,
        )
        body = m.Parameters.from_address(value.params)
        assert (
            body.kind,
            body.flags,
            body.attr,
            body.attr2,
            body.descriptor,
            body.limit,
            body.descriptor_type,
            body.tag,
        ) == (6, 0x8000, 0x2A000000, 8, 19, 16383, 4, 0)
        if state.fault == "response-loss":
            raise OSError
        value.status = 1 if state.fault == "status" else 0
        if state.fault == "header":
            value.new += 1
        if state.fault == "body":
            body.descriptor_type = 5
        if state.fault == "root-after":
            reference.destination.root = 0xFFFF
        if state.fault == "permission-after":
            state.fault = "current"

    monkeypatch.setattr(
        m, "_identity", lambda fd: (1, 3 if state.fault == "identity" else 2, 16384)
    )
    monkeypatch.setattr(m, "_ioctl", ioctl)
    return obj, reference, state


def test_public_FILE_HANDLE_ABI_and_one_original_import_root_cleanup(imported):
    obj, reference, state = imported
    assert m.abi() == dict(
        Parameters=40,
        klass=0x71,
        descriptor_type=4,
        bytes=16384,
        flags=0x8000,
        attr=0x2A000000,
        attr2=8,
    )
    obj.create_once()
    with pytest.raises(ValueError):
        obj.create_once()
    with pytest.raises(ValueError):
        obj.report()
    reference.destination.root = 0
    assert obj.report()["original_root_cleanup_consumed"]
    assert not obj.report()["whole_return_or_accounting_or_execution_authority"]
    assert state.import_calls == [1]
    reference.close()


@pytest.mark.parametrize(
    "fault",
    [
        "response-loss",
        "status",
        "header",
        "body",
        "root-after",
        "permission-after",
        "current",
        "identity",
        "closed-FD",
        "root-before",
    ],
)
def test_ambiguous_or_revoked_import_consumed_without_second_IO_or_handle_cleanup(imported, fault):
    obj, reference, state = imported
    state.fault = fault
    if fault == "closed-FD":
        reference.close_original()
    if fault == "root-before":
        reference.destination.root = 0xFFFF
    with pytest.raises((OSError, ValueError)):
        obj.create_once()
    with pytest.raises((OSError, ValueError)):
        obj.create_once()
    assert len(state.import_calls) == (
        0 if fault in {"current", "identity", "closed-FD", "root-before"} else 1
    )
    assert not obj.created
    with pytest.raises((OSError, ValueError)):
        obj.report()
    reference.close()
    assert state.closed == [19, 20]  # Only known FD pair; containing root has its own finally.


@pytest.mark.parametrize("fault", ["type", "unverified", "closed", "missing", "foreign-owner"])
def test_foreign_or_unqualified_reference_rejected_before_import(imported, fault):
    obj, reference, state = imported
    if fault == "type":
        reference = SimpleNamespace()
    elif fault == "unverified":
        reference.verified = False
    elif fault == "closed":
        reference.closed = True
    elif fault == "missing":
        reference.original = None
    else:
        reference.owner = (0, 0)
    with pytest.raises(ValueError):
        m.OwnDMABufImport(reference)
    assert state.import_calls == []


@pytest.mark.parametrize("thread", [False, True])
def test_original_import_cannot_be_inherited_by_other_process_or_thread(imported, thread):
    obj, reference, state = imported
    owner = obj.owner
    obj.owner = (owner[0], owner[1] + 1) if thread else (owner[0] + 1, owner[1])
    with pytest.raises(ValueError):
        obj.create_once()
    assert state.import_calls == []
    obj.owner = owner
    reference.close()


@pytest.mark.parametrize(
    "fault", ["source-fd", "destination-current", "binding-current", "control"]
)
def test_session_binding_change_before_or_during_current_check_blocks_import(imported, fault):
    obj, reference, state = imported
    if fault == "source-fd":
        reference.source.fd = 99
    elif fault == "destination-current":
        reference.destination.current = lambda: None
    elif fault == "control":
        reference.control_fd = 99
    else:
        state.fault = "after-binding"
    with pytest.raises(ValueError):
        obj.create_once()
    assert state.import_calls == []
    reference.close()


@pytest.mark.parametrize("field", ["import_dmabuf", "importer_last"])
@pytest.mark.parametrize("value", [None, 0, 1, "yes", {}])
def test_new_flags_explicit_boolean_before_context(monkeypatch, field, value):
    monkeypatch.setattr(shared, "_context", lambda *a, **kw: pytest.fail("no native IO"))
    with pytest.raises(ValueError):
        shared.probe(boot_id="TEST", gpu_uuid="TEST", current=lambda: None, **{field: value})


@pytest.mark.parametrize(
    "kw",
    [
        dict(import_dmabuf=True),
        dict(importer_last=True),
        dict(import_dmabuf=True, export_references=True),
    ],
)
def test_import_needs_existing_DMABUF_and_last_order_needs_import(monkeypatch, kw):
    monkeypatch.setattr(shared, "_context", lambda *a, **kw: pytest.fail("no native IO"))
    with pytest.raises(ValueError):
        shared.probe(boot_id="TEST", gpu_uuid="TEST", current=lambda: None, **kw)


@pytest.mark.parametrize("last", [False, True])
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
        "trace-enter5",
        "reference-enter",
        "reference-original",
        "reference-duplicate",
        "sample5",
        "sample6",
        "errors5",
        "errors6",
        "coverage",
        "import-create",
        "import-sample",
        "import-report",
    ],
)
def test_whole_probe_both_reference_orders_and_failure_cleanup(monkeypatch, last, fault):
    import test_runtime_rm_shared_probe as tests

    tests.test_whole_own_probe_partial_failure_closes_each_root_and_fd_once(
        monkeypatch, fault, True, False, True, False, True, True, last
    )
