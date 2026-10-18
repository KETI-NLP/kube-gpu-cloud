"""Real signed S1/SQLite, original kernel/cgroup/sensors explicit TEST fixtures."""

import multiprocessing
import threading
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from uuid import uuid4

import pytest
import test_runtime_target_driver as fixture
from gpu_platform_agent.boundary_journal import SignedDispatchJournal
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected, GSPRawStale, OriginalGSPRawJournal
from gpu_platform_evidence import canonical, digest, runtime_dispatch
from gpu_platform_evidence import runtime_gsp_diagnostic as c
from gpu_platform_evidence.node_observation import public_key
from test_runtime_gsp_diagnostic import status

target = fixture.target
elf = fixture.elf
native_setup = fixture.native_setup
native_os = fixture.native_os
head = fixture.head
handler_setup = fixture.handler_setup
gpu_setup = fixture.gpu_setup
image_native = fixture.image_native
inputs = fixture.inputs
prepared = fixture.prepared
setup = fixture.setup
installed = fixture.installed


def coverage():
    return [
        dict(
            kind=kind,
            link_id=i + 501,
            program_id=i + 601,
            program_tag="a" * 16,
            kernel_probe_missed=0,
            BPF_recursion_missed=0,
        )
        for i, kind in enumerate(("return", "entry"))
    ]


@pytest.fixture
def raw(installed):
    capture, setup, counters = installed
    setup[2].allocate()
    recorder = OriginalGSPRawJournal(capture)
    return recorder, capture, setup, counters


def begin_ready(raw, mode="allocation-request"):
    recorder = raw[0]
    epoch = str(uuid4())
    recorder.begin(mode, epoch, expected_head=recorder.journal.state()["head"])
    recorder.ready(mode, coverage(), expected_head=recorder.journal.state()["head"])
    return epoch


def frames(mode="allocation-request"):
    return tuple(
        bytes([0xA0 if mode == "allocation-request" else 0xA0 + i]) * size
        for i, size in enumerate(c.MODES[mode])
    )


def projection(mode="allocation-request", raw_frames=None):
    return dict(
        mode=mode, frames=frames(mode) if raw_frames is None else raw_frames, status=status(mode)
    )


@pytest.mark.parametrize("mode", list(c.MODES))
def test_original_S1_raw_is_durable_BEFORE_any_interpretation_and_never_authority(raw, mode):
    recorder, capture, *_ = raw
    original_state = recorder.journal.state()
    begin_ready(raw, mode)
    observed = []

    def read():
        entry = recorder.journal.state()["gsp_diagnostics"][mode]
        assert "read" in entry and "raw" not in entry
        observed.append(True)
        return projection(mode), coverage()

    result = recorder.retain(mode, read, expected_head=recorder.journal.state()["head"])
    entry = recorder.journal.state()["gsp_diagnostics"][mode]
    assert observed == [True] and entry["raw"] == result
    assert result["frames"] == [f.hex() for f in frames(mode)]
    assert all(result[n] is False for n in c.FALSE.split())
    assert all(
        recorder.journal.state()[n] is False
        for n in ("accounting_eligible", "release_verified", "execution_enabled")
    )
    assert {
        k: v
        for k, v in recorder.journal.state().items()
        if k not in ("gsp_diagnostics", "head", "sequence", "observed_ns")
    } == {k: v for k, v in original_state.items() if k not in ("head", "sequence", "observed_ns")}
    assert "raw" not in repr(recorder).lower().replace("originalgsprawjournal", "")


def test_scope_labels_come_from_original_source_S1_cgroup_and_target_not_manual_handles(raw):
    recorder, capture, *_ = raw
    epoch = begin_ready(raw)
    scope = recorder.origin_scope(0x1000000)  # TEST-only fake function base.
    state = recorder.journal.state()
    opened = state["gpu_allocation_open"]
    registered = opened["registered"]["registration"]
    assert scope.capture_epoch == epoch and scope.source_uid == registered["source_id"]
    assert scope.source_revision == registered["revision"]
    assert scope.execution_uid == opened["snapshot"]["allocation"]["attempt_id"]
    assert scope.group_id == opened["cgroup"]["inode"] == capture.group_pin.inode
    assert scope.level == state["gpu_driver_capture_ready"]["capture"]["ancestor_level"]
    assert not {"client", "parent", "object", "actor"} & set(scope.__dataclass_fields__)


def test_requires_existing_original_Open_and_exact_capture_type(installed):
    capture, *_ = installed
    with pytest.raises(GSPRawRejected):
        OriginalGSPRawJournal(capture)
    with pytest.raises(GSPRawRejected):
        OriginalGSPRawJournal(object())


@pytest.mark.parametrize("mode", list(c.MODES))
def test_exact_commit_response_loss_retransmits_same_raw_without_another_sensor_read(
    raw, monkeypatch, mode
):
    recorder, *_ = raw
    begin_ready(raw, mode)
    old_append = recorder.journal.append
    reads = []

    def append(kind, *args):
        result = old_append(kind, *args)
        if kind == "GSPDiagnosticRaw":
            raise OSError("TEST-sensitive-response-loss")
        return result

    def read():
        reads.append(True)
        return projection(mode), coverage()

    monkeypatch.setattr(recorder.journal, "append", append)
    old_head = recorder.journal.state()["head"]
    with pytest.raises(GSPRawRejected, match="^OriginalGSPRawRejected$"):
        recorder.retain(mode, read, expected_head=old_head)
    retained = recorder.journal.bundle()
    result = recorder.retain(mode, read, expected_head=old_head)
    assert result["frames"] == [f.hex() for f in frames(mode)] and reads == [True]
    assert recorder.journal.bundle() == retained


@pytest.mark.parametrize("phase", ["GSPDiagnosticRead", "GSPDiagnosticRaw"])
@pytest.mark.parametrize("committed", [False, True])
def test_intent_raw_uncertainty_never_causes_second_read(raw, monkeypatch, phase, committed):
    recorder, *_ = raw
    begin_ready(raw)
    append = recorder.journal.append
    reads = []

    def lost(kind, *args):
        if kind == phase:
            if committed:
                append(kind, *args)
            raise OSError("TEST-uncertain-commit")
        return append(kind, *args)

    monkeypatch.setattr(recorder.journal, "append", lost)

    def read():
        reads.append(True)
        return projection(), coverage()

    old_head = recorder.journal.state()["head"]
    with pytest.raises(GSPRawRejected):
        recorder.retain("allocation-request", read, expected_head=old_head)
    before = recorder.journal.bundle()
    # Before Read-intent commit, no sensor was called. Keep fault installed;
    # recovery has no new successful begin/read permission from a stale head.
    if phase == "GSPDiagnosticRead" and not committed:
        assert not reads
        return
    if phase == "GSPDiagnosticRaw" and committed:
        recorder.retain("allocation-request", read, expected_head=old_head)
    else:
        with pytest.raises(GSPRawRejected):
            recorder.retain(
                "allocation-request", read, expected_head=recorder.journal.state()["head"]
            )
    assert len(reads) == int(phase == "GSPDiagnosticRaw")
    assert recorder.journal.bundle() == before


@pytest.mark.parametrize("fault", ["callback", "wrong-frame", "oversize", "wrong-links"])
def test_failed_read_is_consumed_no_raw_or_error_text_export_and_no_rearm(raw, fault):
    recorder, *_ = raw
    begin_ready(raw)

    def read():
        if fault == "callback":
            raise RuntimeError("TEST-secret-address")
        if fault == "wrong-frame":
            return projection(raw_frames=(bytearray(112),)), coverage()
        if fault == "oversize":
            return projection(raw_frames=(bytes(4096),)), coverage()
        rows = coverage()
        rows[0]["program_id"] += 10
        return projection(), rows

    with pytest.raises(GSPRawRejected, match="^OriginalGSPRawRejected$"):
        recorder.retain("allocation-request", read, expected_head=recorder.journal.state()["head"])
    entry = recorder.journal.state()["gsp_diagnostics"]["allocation-request"]
    assert "raw" not in entry and entry["end"]["reason"] == "ReadFailed"
    assert "TEST-secret" not in canonical(entry).decode()
    with pytest.raises(GSPRawRejected):
        recorder.retain(
            "allocation-request",
            lambda: (projection(), coverage()),
            expected_head=recorder.journal.state()["head"],
        )


def test_scope_lost_after_read_preserves_original_raw_but_is_permanent_gap(raw, monkeypatch):
    recorder, capture, *_ = raw
    begin_ready(raw)
    live = [True]
    original = capture.original_current

    def current():
        if not live[0]:
            raise RuntimeError("TEST-secret-revoked")
        original()

    monkeypatch.setattr(capture, "original_current", current)

    def read():
        live[0] = False
        return projection(), coverage()

    with pytest.raises(GSPRawRejected):
        recorder.retain("allocation-request", read, expected_head=recorder.journal.state()["head"])
    retained = recorder.journal.bundle()
    entry = recorder.journal.state()["gsp_diagnostics"]["allocation-request"]
    assert entry["raw"]["current_after_read"] is False and entry["raw"]["frames"] == [
        f.hex() for f in frames()
    ]
    assert entry["end"]["reason"] == "ScopeLost"
    live[0] = True  # Rights returning later does NOT retroactively qualify lost scope.
    with pytest.raises(GSPRawRejected):
        recorder.retain(
            "allocation-request",
            lambda: pytest.fail("must not reread"),
            expected_head=recorder.journal.state()["head"],
        )
    assert recorder.journal.bundle() == retained


def test_CAS_and_current_permissions_checked_before_sensor_even_on_replay(raw, monkeypatch):
    recorder, capture, *_ = raw
    begin_ready(raw)
    with pytest.raises(GSPRawStale):
        recorder.retain(
            "allocation-request", lambda: pytest.fail("stale read"), expected_head="0" * 64
        )
    before = recorder.journal.bundle()

    def denied():
        raise RuntimeError("TEST-current-denied")

    monkeypatch.setattr(capture, "original_current", denied)
    with pytest.raises(GSPRawRejected, match="^OriginalGSPRawRejected$"):
        recorder.retain(
            "allocation-request",
            lambda: pytest.fail("denied read"),
            expected_head=recorder.journal.state()["head"],
        )
    assert recorder.journal.bundle() == before


def test_same_original_custody_serializes_concurrent_retransmission_and_performs_one_read(raw):
    recorder, *_ = raw
    begin_ready(raw)
    calls = []

    def read():
        calls.append(True)
        return projection(), coverage()

    head = recorder.journal.state()["head"]
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(
            pool.map(
                lambda _: recorder.retain("allocation-request", read, expected_head=head), range(8)
            )
        )
    assert calls == [True] and all(r == results[0] for r in results)


def test_planned_end_and_scope_loss_never_become_physical_or_continuity_authority(raw):
    recorder, *_ = raw
    epoch = begin_ready(raw)
    with pytest.raises(GSPRawRejected):
        recorder.end(
            "allocation-request",
            reason="Planned",
            resources_closed=True,
            links=coverage(),
            expected_head=recorder.journal.state()["head"],
        )
    recorder.retain(
        "allocation-request",
        lambda: (projection(), coverage()),
        expected_head=recorder.journal.state()["head"],
    )
    recorder.end(
        "allocation-request",
        reason="Planned",
        resources_closed=True,
        links=coverage(),
        expected_head=recorder.journal.state()["head"],
    )
    before = recorder.journal.bundle()
    assert recorder.begin("allocation-request", epoch, expected_head="0" * 64)
    with pytest.raises(GSPRawRejected):
        recorder.begin(
            "allocation-request", str(uuid4()), expected_head=recorder.journal.state()["head"]
        )
    assert recorder.journal.bundle() == before


def test_existing_signed_journal_reopens_identical_raw_without_new_tables_or_effects(raw):
    recorder, *_ = raw
    begin_ready(raw)
    recorder.retain(
        "allocation-request",
        lambda: (projection(), coverage()),
        expected_head=recorder.journal.state()["head"],
    )
    old = recorder.journal
    bundle, state = old.bundle(), old.state()
    path, key, binding = old.directory, old.key, old.binding
    old.close()
    with SignedDispatchJournal(path, binding, key, contract=runtime_dispatch) as journal:
        assert journal.bundle() == bundle and journal.state() == state
        names = {row[0] for row in journal.db.execute("SELECT name FROM sqlite_schema")}
        assert names == {
            "identity",
            "records",
            "identity_no_update",
            "identity_no_delete",
            "records_no_update",
            "records_no_delete",
        }
    # Restore original connection only for existing fixture-owned cleanup.
    recorder.authority.journal = SignedDispatchJournal(
        path, binding, key, contract=runtime_dispatch, threadsafe=True
    )


@pytest.mark.parametrize(
    "field,value",
    [
        ("physical_authority", True),
        ("generation_established", 1),
        ("original_source_authenticated", True),
        ("accounting_eligible", True),
        ("frames", ["ff" * 4096]),
        ("frames", ["zz" * 112]),
        ("raw_sha256", "0" * 64),
        ("current_after_read", 1),
        ("extra", "private-map"),
    ],
)
def test_validly_resigned_malicious_raw_cannot_escalate_or_expand_shape(raw, field, value):
    recorder, *_ = raw
    begin_ready(raw)
    recorder.retain(
        "allocation-request",
        lambda: (projection(), coverage()),
        expected_head=recorder.journal.state()["head"],
    )
    bundle = deepcopy(recorder.journal.bundle())
    body = bundle["records"][-1]["body"]
    body["payload"][field] = value
    body["payload_sha256"] = digest(body["payload"])
    body["operation_id"] = c.record_id(bundle["scope"], body["kind"], body["payload"])
    bundle["records"][-1] = runtime_dispatch.signed(
        recorder.journal.key, runtime_dispatch.JOURNAL, body
    )
    with pytest.raises(ValueError):
        runtime_dispatch.replay(bundle, bundle["scope"], public_key(recorder.journal.key))


def test_forked_fresh_wrapper_rejects_BEFORE_inherited_original_owner_lock(raw):
    recorder, capture, *_ = raw
    entered, release = threading.Event(), threading.Event()

    def hold():
        with recorder.owner.metadata:
            entered.set()
            release.wait(10)

    thread = threading.Thread(target=hold)
    thread.start()
    assert entered.wait(2)
    context = multiprocessing.get_context("fork")
    parent, child = context.Pipe(duplex=False)

    def attempt():
        try:
            OriginalGSPRawJournal(capture)
        except GSPRawRejected:
            child.send("rejected-before-lock")
        else:
            child.send("WRONGLY-accepted")
        finally:
            child.close()

    process = context.Process(target=attempt)
    process.start()
    child.close()
    try:
        assert parent.poll(2), "child blocked on inherited owner lock before PID check"
        assert parent.recv() == "rejected-before-lock"
    finally:
        release.set()
        thread.join(3)
        if process.is_alive():
            process.terminate()
        process.join(3)
        parent.close()


def test_revocation_during_raw_COMMIT_retains_bytes_but_cannot_later_interpret(raw, monkeypatch):
    recorder, capture, *_ = raw
    begin_ready(raw)
    live = [True]
    current, append = capture.original_current, recorder.journal.append

    def checked():
        if not live[0]:
            raise RuntimeError("TEST-revoked-at-commit")
        current()

    def committed(kind, *args):
        result = append(kind, *args)
        if kind == "GSPDiagnosticRaw":
            live[0] = False
        return result

    monkeypatch.setattr(capture, "original_current", checked)
    monkeypatch.setattr(recorder.journal, "append", committed)
    with pytest.raises(GSPRawRejected):
        recorder.retain(
            "allocation-request",
            lambda: (projection(), coverage()),
            expected_head=recorder.journal.state()["head"],
        )
    entry = recorder.journal.state()["gsp_diagnostics"]["allocation-request"]
    assert entry["raw"]["current_after_read"] is True  # It WAS current just after read.
    assert entry["end"]["reason"] == "ScopeLost"
    live[0] = True
    with pytest.raises(GSPRawRejected):
        recorder.retain(
            "allocation-request",
            lambda: pytest.fail("must not resample"),
            expected_head=recorder.journal.state()["head"],
        )


@pytest.mark.parametrize("fault", ["pending", "scope-label", "miss"])
def test_incomplete_capture_context_or_miss_is_durable_raw_then_permanent_Gap(raw, fault):
    recorder, *_ = raw
    begin_ready(raw)
    value, rows = projection(), coverage()
    if fault == "pending":
        value["status"]["pending_fields_clear"] = False
    elif fault == "scope-label":
        value["status"]["scope_matches"] = False
    else:
        rows[0]["kernel_probe_missed"] = 1
    with pytest.raises(GSPRawRejected):
        recorder.retain(
            "allocation-request",
            lambda: (value, rows),
            expected_head=recorder.journal.state()["head"],
        )
    entry = recorder.journal.state()["gsp_diagnostics"]["allocation-request"]
    assert entry["raw"]["status"] == value["status"] and entry["raw"]["frames"] == [
        f.hex() for f in frames()
    ]
    assert entry["end"]["reason"] == "Gap"
    with pytest.raises(GSPRawRejected):
        recorder.retain(
            "allocation-request",
            lambda: pytest.fail("must not reread"),
            expected_head=recorder.journal.state()["head"],
        )


def test_independent_diagnostic_does_not_require_old_unrelated_probe_health(raw, monkeypatch):
    recorder, capture, *_ = raw
    original_ready = recorder.journal.state()["gpu_driver_capture_ready"]

    def missing():
        raise ValueError("TEST old unrelated observer miss")

    for trace in capture.traces:
        monkeypatch.setattr(trace, "coverage", missing)
    with pytest.raises(ValueError):
        capture._ready()
    begin_ready(raw)
    retained = recorder.retain(
        "allocation-request",
        lambda: (projection(), coverage()),
        expected_head=recorder.journal.state()["head"],
    )
    assert retained["frames"] == [f.hex() for f in frames()]
    assert recorder.journal.state()["gpu_driver_capture_ready"] == original_ready
    assert all(retained[n] is False for n in c.FALSE.split())
