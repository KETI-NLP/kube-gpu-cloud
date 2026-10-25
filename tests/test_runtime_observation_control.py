"""Real local controller TLS/S1/SQLite/API/PG; kernel/GPU inputs are TEST ports."""

# ruff: noqa: F401,F811
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from json import loads
from uuid import uuid4

import pytest
from gpu_platform_agent import runtime_control_transport as control
from gpu_platform_agent import runtime_gsp_observer as observer
from gpu_platform_agent.observation_outbox import ObservationOutbox
from gpu_platform_agent.runtime_gpu_node import GPUNodeError
from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_runtime_control_transport import endpoint
from test_runtime_exited_history_control import (
    FLAGS,
    certificates,
    elf,
    finish,
    gpu_setup,
    handler_setup,
    head,
    image_native,
    inputs,
    installed,
    launch,
    linked,
    native_os,
    native_setup,
    prepared,
    request,
    setup,
    target,
    terminal,
    window,
)

OP = "observation-flush"


def flush(s):
    return s["node"].dispatch(request(s["node"], OP))


@pytest.fixture
def remote(terminal, h, tmp_path, monkeypatch):
    from gpu_platform.adapters.observation_archive_store import LocalObservationArchive
    from test_native_process_observation_delivery import register
    from test_observation_archive_outbox import ArchiveRemote

    s = terminal
    obs = register(h, s, "TEST-control-observer")
    h.db.archive_store = LocalObservationArchive(tmp_path / "archive", str(uuid4()))
    value = ArchiveRemote(h, obs)
    # Explicit TEST transport port: real existing API/PG/archive rather than a
    # deployed host listener. Original descriptor/token/pins remain unchanged.
    monkeypatch.setattr(observer, "ObservationRemote", lambda *_args, **_kw: value)
    return s, value, obs


@pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True)
def test_TLS_delivery_does_not_hold_metadata_or_journal_during_central_IO(
    remote, certificates, monkeypatch
):
    s, value, _ = remote
    listing = value.list_sessions
    acquired = []

    def probe():
        def locks():
            # A different worker can acquire BOTH original locks while remote
            # IO is in progress. Merely reentering RLocks would not prove this.
            metadata = s["capture"].owner.metadata
            if not metadata.acquire(timeout=1):
                return False
            try:
                mutex = s["node"].handler.authority.mutex
                if not mutex.acquire(timeout=1):
                    return False
                mutex.release()
                return True
            finally:
                metadata.release()

        with ThreadPoolExecutor(1) as pool:
            acquired.append(pool.submit(locks).result(timeout=3))
        return listing()

    monkeypatch.setattr(value, "list_sessions", probe)
    before = s["history"].recorder.journal.bundle()
    with endpoint(s["node"], certificates) as (client, _, calls, _):
        result = client.dispatch(request(s["node"], OP))
    assert acquired == [True] and len(calls) == 2
    assert result["delivered"] > 0 and all(result[k] is False for k in FLAGS)
    assert result["native_invoked"] is False
    assert s["history"].recorder.journal.bundle() == before
    assert "read" not in s["history"].recorder._entry(wire.CLIENT_STORAGE_MODE)


@pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True)
def test_TLS_response_loss_keeps_ACK_and_retry_does_not_upload_or_resample(
    remote, certificates, monkeypatch
):
    s, value, _ = remote
    original = control.write_frame

    def lost(channel, result, limit, end):
        if "result" in result:
            raise OSError("TEST controller reply lost after durable central ACK")
        return original(channel, result, limit, end)

    with endpoint(s["node"], certificates) as (client, _, calls, _):
        with monkeypatch.context() as patch:
            patch.setattr(control, "write_frame", lost)
            with pytest.raises(control.RuntimeControlError):
                client.dispatch(request(s["node"], OP))
        acknowledged = s["box"].c.execute("SELECT * FROM acks ORDER BY session,seq").fetchall()
        assert acknowledged
        before = s["history"].recorder.journal.bundle()
        monkeypatch.setattr(value, "append_batch", lambda _: pytest.fail("no re-upload"))
        result = client.dispatch(request(s["node"], OP))
    assert result["delivered"] == 0 and len(calls) == 4
    assert acknowledged == s["box"].c.execute("SELECT * FROM acks ORDER BY session,seq").fetchall()
    assert s["history"].recorder.journal.bundle() == before


@pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True)
def test_concurrent_controller_delivery_keeps_one_immutable_ACK_per_batch(remote, certificates):
    s, _, _ = remote
    before = s["history"].recorder.journal.bundle()
    with endpoint(s["node"], certificates) as (client, _, calls, _), ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda _: client.dispatch(request(s["node"], OP)), range(2)))
    assert len(calls) == 4
    status = s["box"].status()
    assert status["retained"] == status["acknowledged"] > 0
    assert sum(r["delivered"] for r in results) == status["retained"]
    assert all(all(r[k] is False for k in FLAGS) for r in results)
    assert s["history"].recorder.journal.bundle() == before


@pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True)
def test_TLS_controller_revoked_during_IO_gets_no_success_but_preserves_ACK(
    remote, certificates, monkeypatch
):
    s, value, _ = remote
    revoked, listing = [], value.list_sessions

    def during():
        revoked.append(True)
        return listing()

    def authorize(*_):
        if revoked:
            raise ValueError("TEST controller revoked")

    monkeypatch.setattr(value, "list_sessions", during)
    with endpoint(s["node"], certificates, authorize=authorize) as (client, _, calls, _):
        with pytest.raises(control.RuntimeControlError):
            client.dispatch(request(s["node"], OP))
    assert len(calls) == 2 and s["box"].status()["acknowledged"] > 0
    assert not s["history"].recorder.journal.state()["release_verified"]


@pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True)
def test_denied_TLS_controller_never_opens_observer_files_or_calls_central(
    terminal, certificates, monkeypatch
):
    with monkeypatch.context() as patch:
        patch.setattr(observer, "ObservationRemote", lambda *_: pytest.fail("unauthorized IO"))
        with endpoint(terminal["node"], certificates, client="stranger") as (client, _, calls, _):
            with pytest.raises(control.RuntimeControlError):
                client.dispatch(request(terminal["node"], OP))
    assert len(calls) == 1 and terminal["box"].status()["retained"] == 0


@pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True)
@pytest.mark.parametrize("fault", ["binding", "configuration", "thread", "capture", "current"])
def test_original_graph_or_current_loss_rejects_before_IO(terminal, monkeypatch, fault):
    s, capture = terminal, terminal["capture"]
    before = s["history"].recorder.journal.bundle()
    issuer = s["node"].handler.authority.gpu_allocation_issuer
    with monkeypatch.context() as patch:
        patch.setattr(observer, "ObservationRemote", lambda *_: pytest.fail("before IO"))
        if fault == "binding":
            patch.setattr(s["relay"], "bound", None)
        elif fault == "configuration":
            patch.setitem(s["relay"].value["transport"], "server", "http://localhost")
        elif fault == "thread":
            patch.setattr(capture, "threaded", False)
        elif fault == "capture":
            patch.setattr(issuer, "driver_lifecycle", None)
        else:
            patch.setattr(
                capture, "_binding", lambda: (_ for _ in ()).throw(ValueError("TEST revoked"))
            )
        with pytest.raises(GPUNodeError):
            flush(s)
    assert s["history"].recorder.journal.bundle() == before


@pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True)
@pytest.mark.parametrize("fault", ["issuer", "capture", "relay", "current"])
def test_graph_or_permission_change_after_IO_never_returns_success(terminal, monkeypatch, fault):
    s, capture = terminal, terminal["capture"]
    authority, seen = s["node"].handler.authority, []

    def during(*, flush):
        assert flush is True
        seen.append(True)  # TEST IO completion is not a real central ACK.
        if fault == "issuer":
            patch.setattr(authority, "gpu_allocation_issuer", None)
        elif fault == "capture":
            patch.setattr(capture.issuer, "driver_lifecycle", None)
        elif fault == "relay":
            patch.setattr(capture, "gsp_relay", None)
        else:
            patch.setattr(
                capture, "_binding", lambda: (_ for _ in ()).throw(ValueError("TEST revoked"))
            )
        return dict(sessions=1, retained=2, delivered=2, physical_authority=False)

    with monkeypatch.context() as patch:
        patch.setattr(capture, "relay_gsp_origin", during)
        with pytest.raises(GPUNodeError):
            flush(s)
    assert seen == [True] and not authority.journal.state()["release_verified"]


@pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True)
def test_terminal_Raw_middle_COMMIT_loss_keyless_recovery_archive_and_nonzero_hold_preserved(
    remote, h, submit, tmp_path, monkeypatch
):
    from conftest import query
    from gpu_platform.application.scheduler import Scheduler
    from test_credit_execution import setup as credit_setup
    from test_observation_archive import export, verify
    from test_quota_accounting import prepared as credit_prepared

    s, value, obs = remote
    launch(s)
    result = finish(s)
    credit_setup(h)
    assert Scheduler(h.db.uow, h.runtime).admit(credit_prepared(h, submit, "control-credit"))
    tables = ("ledger", "credit_holds", "reservations", "quota_buckets")
    before = {t: query(h, f"SELECT * FROM control.{t} ORDER BY 1") for t in tables}
    assert before["credit_holds"][0]["initial_microcredits"] > 0
    bundle = s["history"].recorder.journal.bundle()
    rows = s["box"].c.execute("SELECT session,seq,raw FROM batches ORDER BY session,seq").fetchall()
    middle = rows[len(rows) // 2][:2]
    append = value.append_batch

    def lost(envelope):
        receipt = append(envelope)
        batch = envelope["body"]["batch"]
        if (batch["session_id"], batch["sequence"]) == middle:
            raise OSError("TEST middle reply lost after central COMMIT")
        return receipt

    with monkeypatch.context() as patch:
        patch.setattr(value, "append_batch", lost)
        with pytest.raises(GPUNodeError):
            flush(s)
    assert s["box"].status()["acknowledged"] > 0
    assert (
        s["box"].c.execute("SELECT session,seq,raw FROM batches ORDER BY session,seq").fetchall()
        == rows
    )
    registration, directory = deepcopy(s["box"].registered), s["box"].directory
    s["box"].close()
    # Existing writer-less recovery uses the SAME retained envelopes, not a new
    # source, secret or original driver adoption after process loss.
    recovered = ObservationOutbox(directory, registration, existing_only=True)
    try:
        assert recovered.private_key is None
        recovered.flush(value, verify_archives=True)
        assert recovered.status()["acknowledged"] == len(rows)
    finally:
        recovered.close()
    assert flush(s)["delivered"] == 0
    assert s["history"].recorder.journal.bundle() == bundle
    assert result["raw_payload_sha256"] == digest(
        s["history"].recorder._entry(wire.CLIENT_STORAGE_MODE)["raw"]
    )
    # ACK/Hot is not ArchiveVerified: perform the original explicit operator
    # intent/verify/export workflow, not a fabricated bundle or an SQL update.
    for session, sequence, raw in rows:
        archived = obs, [dict(session_id=session)], h.db.archive_store
        assert verify(h, archived, sequence)["state"] == "ArchiveVerified"
        exported = export(h, archived, sequence)
        assert exported.status_code == 200
        assert exported.json()["envelope"]["body"]["batch"] == loads(raw)
        response = h.client.get(
            f"/internal/v1/observation-sessions/{session}/archive/{sequence}", headers=value.headers
        )
        assert response.status_code == 200 and response.json()["bundle"] is not None
    assert flush(s)["delivered"] == 0  # Retain and recheck the verified archive witnesses.
    assert before == {t: query(h, f"SELECT * FROM control.{t} ORDER BY 1") for t in tables}


@pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True)
def test_central_source_revocation_preserves_original_envelopes_and_ACK(remote):
    from test_observation_review import revoke

    s, value, obs = remote
    assert flush(s)["delivered"] > 0
    rows = s["box"].c.execute("SELECT * FROM batches ORDER BY session,seq").fetchall()
    acks = s["box"].c.execute("SELECT * FROM acks ORDER BY session,seq").fetchall()
    revoke(value.h, obs)
    with pytest.raises(GPUNodeError):
        flush(s)
    assert rows == s["box"].c.execute("SELECT * FROM batches ORDER BY session,seq").fetchall()
    assert acks == s["box"].c.execute("SELECT * FROM acks ORDER BY session,seq").fetchall()
    assert not s["history"].recorder.journal.state()["release_verified"]


@pytest.mark.parametrize("fault", [None, *FLAGS, "native", "bool", "negative", "extra", "missing"])
def test_flush_response_is_closed_counts_only_and_never_authority(fault):
    req = dict(operation=OP, target_sha256="a" * 64, custody_sha256="b" * 64)
    result = dict(
        target_sha256=req["target_sha256"],
        operation=OP,
        native_invoked=False,
        sessions=1,
        retained=3,
        delivered=2,
        **{k: False for k in FLAGS},
    )
    if fault in FLAGS:
        result[fault] = True
    elif fault == "native":
        result["native_invoked"] = True
    elif fault == "bool":
        result["delivered"] = True
    elif fault == "negative":
        result["sessions"] = -1
    elif fault == "extra":
        result["raw"] = []
    elif fault == "missing":
        del result["allocation_authority_verified"]
    if fault is None:
        control.result_valid(result, req)
    else:
        with pytest.raises(ValueError):
            control.result_valid(result, req)
