"""Real original signed S1/SQLite/locks/crypto. Kernel/driver IO TEST ONLY."""

import io
import json
import multiprocessing
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import pytest
import test_runtime_target_driver as f
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_gsp_recovery as m
from gpu_platform_agent.observation_outbox import ObservationOutbox
from gpu_platform_agent.observation_remote import ObservationRemote
from gpu_platform_agent.runtime_gsp_observation import OriginalGSPObservationPublisher
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected, OriginalGSPRawJournal
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.boundary_events import signed
from test_runtime_gsp_observation import box_for
from test_runtime_gsp_raw import begin_ready, coverage, projection

target = f.target
elf = f.elf
native_setup = f.native_setup
native_os = f.native_os
head = f.head
handler_setup = f.handler_setup
gpu_setup = f.gpu_setup
image_native = f.image_native
inputs = f.inputs
prepared = f.prepared
setup = f.setup


def private(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(data)
    return str(path)


@pytest.fixture
def original(setup, tmp_path, monkeypatch):
    from gpu_platform_agent import runtime_target_driver as lifecycle

    body = bootstrap.receipt(str(setup[1].handler.authority.journal.directory), setup[-1])
    value = dict(profile=m.PROFILE)

    def provision(node):
        j = node.handler.authority.journal
        b = deepcopy(body)
        b.update(
            directory=str(j.directory),
            directory_pin=DirectoryPin.capture(str(j.directory)).__dict__,
        )
        raw = canonical(signed(j.key, bootstrap.DOMAIN, b))
        with bootstrap.opened(str(j.directory), directory=True) as fd:
            bootstrap.publish(fd, raw)
        import hashlib

        value.update(directory=str(j.directory), bootstrap_sha256=hashlib.sha256(raw).hexdigest())

    # Publish at the original prospective CaptureStart boundary. GSP raw
    # recovery does NOT reopen trace pins, so do not manufacture 26 unrelated
    # bpffs pins or couple its fixture to kernel-capture adoption.
    original_capture = lifecycle.OriginalTargetDriverLifecycle

    def create(node, **kwargs):
        monkeypatch.setattr(lifecycle, "OriginalTargetDriverLifecycle", original_capture)
        provision(node)
        return original_capture(node, **kwargs)

    monkeypatch.setattr(lifecycle, "OriginalTargetDriverLifecycle", create)
    gen = f.installed.__wrapped__(setup, monkeypatch, tmp_path, SimpleNamespace(param=f.c.V2))
    capture, node_setup, counters = next(gen)
    node_setup[2].allocate()
    recorder = OriginalGSPRawJournal(capture)
    raw = recorder, capture, node_setup, counters
    box = box_for(raw, tmp_path)
    value["observer"] = dict(
        directory=str(box.directory),
        registration_file=private(tmp_path / "observer-registration", canonical(box.registered)),
        registration_sha256=digest(box.registered),
        key_file=private(tmp_path / "observer-key", bytes.fromhex(box.private_key)),
        transport=dict(
            server="http://127.0.0.1",
            token_file=private(tmp_path / "observer-token", b"TEST-token"),
        ),
    )
    publisher = OriginalGSPObservationPublisher(recorder, box)
    s = SimpleNamespace(
        raw=raw,
        recorder=recorder,
        capture=capture,
        setup=node_setup,
        box=box,
        publisher=publisher,
        value=value,
        closed=False,
    )
    try:
        yield s
    finally:
        if not s.closed:
            box.close()
        next(gen, None)


def bind(s):
    return s.publisher.bind(
        dict(server="http://127.0.0.1", ca_sha256=None),
        expected_head=s.recorder.journal.state()["head"],
    )


def populate(s, stage=4):
    bind(s)
    if stage:
        begin_ready(s.raw)
    if stage >= 4:
        s.recorder.retain(
            "allocation-request",
            lambda: (projection(), coverage()),
            expected_head=s.recorder.journal.state()["head"],
        )
    if stage >= 5:
        s.recorder.end(
            "allocation-request",
            reason="ScopeLost",
            resources_closed=False,
            links=coverage(),
            expected_head=s.recorder.journal.state()["head"],
        )
    if stage >= 6:
        s.recorder.cleanup(
            "allocation-request",
            resources_closed=True,
            expected_head=s.recorder.journal.state()["head"],
        )


def release(s):
    s.capture.close()
    s.capture.authority.close()
    s.box.close()
    s.closed = True


def test_binding_is_original_one_time_and_exact_retry_does_not_append(original):
    s = original
    policy = bind(s)
    bundle = s.recorder.journal.bundle()
    assert bind(s) == policy and s.recorder.journal.bundle() == bundle
    with pytest.raises(GSPRawRejected):
        s.publisher.bind(
            dict(server="http://localhost", ca_sha256=None),
            expected_head=s.recorder.journal.state()["head"],
        )
    assert s.recorder.journal.bundle() == bundle


@pytest.mark.parametrize("stage", [0, 2, 4, 5, 6])
def test_owner_loss_recovers_only_committed_prefix_without_native_key_or_runtime(
    original, monkeypatch, stage
):
    s = original
    populate(s, stage)
    bundle = s.recorder.journal.bundle()
    release(s)
    body = bootstrap.receipt(s.value["directory"], s.value["bootstrap_sha256"])
    Path(body["key_file"]).unlink()
    monkeypatch.setattr(bootstrap, "load", lambda *_: pytest.fail("no native reconstruction"))
    database = Path(s.value["directory"], "boundary.sqlite3")
    before = database.read_bytes()
    r = m.RuntimeGSPRawRecovery(s.value)
    try:
        result = r.recover()
        expected = stage
        assert result["retained"] == expected
        assert result["sessions"] == bool(stage)
        assert not any(
            result[k]
            for k in (
                "physical_authority",
                "original_source_authenticated",
                "execution_enabled",
                "accounting_eligible",
                "release_verified",
            )
        )
        stored = r.box.c.execute("SELECT raw,envelope FROM batches ORDER BY seq").fetchall()
        assert [json.loads(row[0])["projection"][0]["record"] for row in stored] == [
            row for row in bundle["records"] if row["body"]["kind"].startswith("GSPDiagnostic")
        ]
        assert r.recover() == result
    finally:
        r.close()
    r = m.RuntimeGSPRawRecovery(s.value)
    try:
        assert r.recover() == result
        assert r.box.c.execute("SELECT raw,envelope FROM batches ORDER BY seq").fetchall() == stored
    finally:
        r.close()
    assert database.read_bytes() == before


def test_live_original_writer_and_unbound_history_refused_before_credentials(original, monkeypatch):
    s = original
    monkeypatch.setattr(m, "read_private_token", lambda *_: pytest.fail("credential read"))
    with pytest.raises(m.GSPRecoveryError):
        m.RuntimeGSPRawRecovery(s.value)
    release(s)
    with pytest.raises(m.GSPRecoveryError):
        m.RuntimeGSPRawRecovery(s.value)


@pytest.mark.parametrize(
    "fault",
    [
        "destination",
        "registration",
        "outbox",
        "bootstrap",
        "native-key",
        "native-registration",
        "native-token",
        "db-inode",
        "wal",
        "shm",
        "journal",
    ],
)
def test_wrong_origin_and_dirty_native_database_rejected_before_credentials(
    original, monkeypatch, fault
):
    s = original
    populate(s)
    release(s)
    value = deepcopy(s.value)
    if fault == "destination":
        value["observer"]["transport"]["server"] = "http://localhost"
    elif fault == "registration":
        value["observer"]["registration_sha256"] = "a" * 64
    elif fault == "outbox":
        value["observer"]["directory"] += "-missing"
    elif fault == "bootstrap":
        value["bootstrap_sha256"] = "a" * 64
    elif fault in {"native-key", "native-registration", "native-token"}:
        native_key = bootstrap.receipt(value["directory"], value["bootstrap_sha256"])["key_file"]
        if fault == "native-token":
            value["observer"]["transport"]["token_file"] = native_key
        else:
            field = "key_file" if fault == "native-key" else "registration_file"
            value["observer"][field] = native_key
    elif fault == "db-inode":
        db = Path(value["observer"]["directory"], "observation.sqlite")
        db.rename(db.with_suffix(".original"))
        private(db, b"TEST replacement must not be opened")
    else:
        private(
            Path(value["directory"], "boundary.sqlite3-" + fault), b"TEST retained dirty sidecar"
        )
    monkeypatch.setattr(m, "read_private_token", lambda *_: pytest.fail("credential read"))
    monkeypatch.setattr(m, "read_registration", lambda *_: pytest.fail("registration read"))
    monkeypatch.setattr(bootstrap, "key_at", lambda *_: pytest.fail("key read"))
    with pytest.raises(m.GSPRecoveryError, match="^OriginalGSPRawRecoveryRejected$"):
        m.RuntimeGSPRawRecovery(value)


def test_local_commit_response_loss_reopens_same_prefix_no_resampling(original, monkeypatch):
    s = original
    populate(s)
    release(s)
    r = m.RuntimeGSPRawRecovery(s.value)
    append = r.box.append

    def uncertain(record):
        append(record)
        if record["body"]["sequence"] == 3:
            raise OSError("TEST SECRET committed response lost")

    monkeypatch.setattr(r.box, "append", uncertain)
    with pytest.raises(m.GSPRecoveryError):
        r.recover()
    saved = r.box.c.execute("SELECT raw,envelope FROM batches ORDER BY seq").fetchall()
    assert len(saved) == 3
    r.close()
    r = m.RuntimeGSPRawRecovery(s.value)
    try:
        assert r.recover()["retained"] == 4
        assert (
            r.box.c.execute("SELECT raw,envelope FROM batches ORDER BY seq").fetchall()[:3] == saved
        )
    finally:
        r.close()


def test_foreign_thread_rejected_before_inherited_lock_and_same_writer_restart(original):
    s = original
    populate(s)
    release(s)
    r = m.RuntimeGSPRawRecovery(s.value)
    try:
        with r.mutex, ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(r.recover)
            with pytest.raises(m.GSPRecoveryError):
                future.result(timeout=2)
        with pytest.raises(m.GSPRecoveryError):
            m.RuntimeGSPRawRecovery(s.value)
        assert r.recover()["retained"] == 4
    finally:
        r.close()


def test_cli_private_input_recovers_and_does_not_print_credentials(original, tmp_path):
    s = original
    populate(s)
    release(s)
    config = private(tmp_path / "recovery-input", canonical(s.value))
    out = subprocess.run(
        [sys.executable, "-B", "-m", "gpu_platform_agent.runtime_gsp_recovery", "--input", config],
        capture_output=True,
        timeout=30,
    )
    assert out.returncode == 0, out.stderr.decode()
    assert json.loads(out.stdout)["retained"] == 4
    assert b"TEST-token" not in out.stdout + out.stderr


def test_existing_writer_never_creates_missing_destination_or_accepts_other_key(tmp_path):
    from test_observation_ingest import registration

    key, reg = registration()
    missing = tmp_path / "missing"
    with pytest.raises(FileNotFoundError):
        ObservationOutbox.existing_writer(missing, reg, key)
    assert not missing.exists()
    box = ObservationOutbox(tmp_path / "box", reg, key)
    box.close()
    before = (tmp_path / "box" / "observation.sqlite").read_bytes()
    other, _ = registration()
    with pytest.raises(ValueError):
        ObservationOutbox.existing_writer(tmp_path / "box", reg, other)
    with pytest.raises(ValueError):
        ObservationOutbox(tmp_path / "box", reg, key, existing_only=True)
    box = ObservationOutbox.existing_writer(tmp_path / "box", reg, key)
    box.close()
    assert (tmp_path / "box" / "observation.sqlite").read_bytes() == before


def test_consuming_read_response_loss_preserves_intent_and_does_not_invent_Raw_or_End(
    original, monkeypatch
):
    s = original
    bind(s)
    begin_ready(s.raw)
    append = s.recorder.journal.append

    def uncertain(kind, *args):
        result = append(kind, *args)
        if kind == "GSPDiagnosticRead":
            raise OSError("TEST committed read intent response lost")
        return result

    monkeypatch.setattr(s.recorder.journal, "append", uncertain)
    with pytest.raises(GSPRawRejected):
        s.recorder.retain(
            "allocation-request",
            lambda: pytest.fail("must not sample"),
            expected_head=s.recorder.journal.state()["head"],
        )
    monkeypatch.setattr(s.recorder.journal, "append", append)
    release(s)
    r = m.RuntimeGSPRawRecovery(s.value)
    try:
        assert r.recover()["retained"] == 3
        assert [
            json.loads(row[0])["projection"][0]["record"]["body"]["kind"]
            for row in r.box.c.execute("SELECT raw FROM batches ORDER BY seq")
        ] == ["GSPDiagnosticBegin", "GSPDiagnosticReady", "GSPDiagnosticRead"]
    finally:
        r.close()


def test_late_original_binding_refused_without_modifying_history(original):
    s = original
    begin_ready(s.raw)
    s.recorder.retain(
        "allocation-request",
        lambda: (projection(), coverage()),
        expected_head=s.recorder.journal.state()["head"],
    )
    bundle = s.recorder.journal.bundle()
    with pytest.raises(GSPRawRejected):
        bind(s)
    assert s.recorder.journal.bundle() == bundle


@pytest.mark.parametrize(
    "fault", ["observer-key", "observer-token", "observer-registration", "remote"]
)
def test_existing_recovery_checks_current_files_and_fixed_transport_before_append(original, fault):
    s = original
    populate(s)
    release(s)
    r = m.RuntimeGSPRawRecovery(s.value)
    try:
        if fault == "remote":
            r.remote.server = "http://localhost"
        else:
            path = Path(
                s.value["observer"][
                    {"observer-key": "key_file", "observer-registration": "registration_file"}.get(
                        fault, "key_file"
                    )
                ]
            )
            if fault == "observer-token":
                path = Path(s.value["observer"]["transport"]["token_file"])
            path.rename(path.with_suffix(".before"))
            private(path, b"TEST invalid replacement")
        with pytest.raises(m.GSPRecoveryError):
            r.recover()
        assert r.box.c.execute("SELECT count(*) FROM batches").fetchone()[0] == 0
    finally:
        r.close()


def test_fork_rejected_before_inherited_mutex_without_affecting_parent(original):
    s = original
    populate(s)
    release(s)
    r = m.RuntimeGSPRawRecovery(s.value)
    ctx = multiprocessing.get_context("fork")
    parent, child = ctx.Pipe(duplex=False)

    def work():
        try:
            r.recover()
        except m.GSPRecoveryError:
            child.send("rejected")

    try:
        with r.mutex:
            proc = ctx.Process(target=work)
            proc.start()
            proc.join(timeout=5)
            assert not proc.is_alive() and proc.exitcode == 0
            assert parent.poll() and parent.recv() == "rejected"
        assert r.recover()["retained"] == 4
    finally:
        parent.close()
        child.close()
        r.close()


def test_original_recovery_to_real_API_archive_lost_ACK_restart_and_revoke(
    original, h, tmp_path, monkeypatch, submit
):
    import hashlib
    import urllib.error
    from urllib.parse import urlsplit
    from uuid import uuid4

    from conftest import query
    from gpu_platform.adapters.observation_archive_store import LocalObservationArchive
    from gpu_platform.application.scheduler import Scheduler
    from test_credit_execution import setup as credits
    from test_observation_archive import verify
    from test_observation_ingest import admin
    from test_observation_review import revoke
    from test_quota_accounting import prepared as budget

    s = original
    populate(s, 6)
    reg, key = deepcopy(s.box.registered), s.box.private_key
    response = h.client.post(
        "/api/v1/observation-sources",
        json=dict(
            project_id=h.project,
            registration=reg,
            token_hash=hashlib.sha256(b"TEST-token").hexdigest(),
            reason="TEST prospective original",
        ),
        headers=admin(h),
    )
    assert response.status_code == 200, response.text
    h.db.archive_store = LocalObservationArchive(tmp_path / "archive", str(uuid4()))
    credits(h)
    attempt = budget(h, submit, "TEST-gsp-recovery-budget")
    assert Scheduler(h.db.uow, h.runtime).admit(attempt)
    tables = ("ledger", "credit_holds", "reservations", "quota_buckets")
    before = {t: query(h, f"SELECT * FROM control.{t}") for t in tables}
    assert before["credit_holds"][0]["initial_microcredits"] > 0
    release(s)
    calls = []
    uncertain = [True]

    class Wire:
        def open(self, request, timeout):
            path = urlsplit(request.full_url).path
            calls.append((request.get_method(), path))
            response = h.client.request(
                request.get_method(),
                path,
                content=request.data,
                headers=dict(request.header_items()),
            )
            if response.status_code >= 400:
                raise urllib.error.HTTPError(
                    request.full_url, response.status_code, "TEST", {}, io.BytesIO()
                )
            if request.data is not None and uncertain[0]:
                uncertain[0] = False
                raise OSError("TEST server committed ACK lost")
            return io.BytesIO(response.content)

    remote = ObservationRemote("http://127.0.0.1", "TEST-token", opener=Wire())
    r = m.RuntimeGSPRawRecovery(s.value, remote=remote)
    with pytest.raises(m.GSPRecoveryError):
        r.flush()
    assert len(query(h, "SELECT * FROM control.observation_batches")) == 1
    r.close()
    r = m.RuntimeGSPRawRecovery(s.value, remote=remote)
    try:
        # Existing counter is newly acknowledged locally (including the first
        # receipt recovered by GET), NOT the number of new HTTP POSTs.
        assert r.flush()["delivered"] == 6
        assert r.box.status()["acknowledged"] == 6
        assert sum(method == "POST" for method, _ in calls) == 6  # No duplicate first POST.
        native = [
            row
            for row in r._snapshot()[0]["records"]
            if row["body"]["kind"].startswith("GSPDiagnostic")
        ]
        central = query(h, "SELECT raw FROM control.observation_batches ORDER BY sequence")
        rows = [json.loads(bytes(row["raw"])) for row in central]
        assert [row["projection"][0]["record"] for row in rows] == native
        assert (
            r.box.c.execute("SELECT count(*) FROM archive_witnesses").fetchone()[0] == 0
        )  # Hot is not verified.
        obs = key, reg, "TEST-token"
        assert verify(h, (obs, rows, None))["state"] == "ArchiveVerified"
        assert r.flush()["delivered"] == 0
        assert r.box.c.execute("SELECT count(*) FROM archive_witnesses").fetchone()[0] == 1
        revoke(h, obs)
        with pytest.raises(m.GSPRecoveryError):
            r.flush()
        assert before == {t: query(h, f"SELECT * FROM control.{t}") for t in tables}
    finally:
        r.close()
