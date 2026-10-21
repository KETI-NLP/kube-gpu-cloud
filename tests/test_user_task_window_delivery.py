"""Actual local source/API/archive/outbox, TEST OCI/kernel and signed window."""

# ruff: noqa: F811
import json
from copy import deepcopy
from uuid import uuid4

import pytest
import test_native_process_observation_delivery as prior
from conftest import query
from gpu_platform.adapters.observation_archive_store import LocalObservationArchive
from gpu_platform_agent.observation_outbox import ObservationOutbox
from gpu_platform_agent.runtime_gsp_observation import OriginalGSPObservationPublisher
from gpu_platform_evidence import native_process_observation as contract
from test_observation_archive import change
from test_observation_archive_outbox import ArchiveRemote
from test_runtime_gpu_process_observation import invoke
from test_runtime_gsp_observation import box_for
from test_runtime_user_task_window import (  # noqa: F401
    elf,
    gpu_setup,
    handler_setup,
    head,
    image_native,
    inputs,
    installed,
    linked,
    native_os,
    native_setup,
    prepared,
    setup,
    target,
    window,
)


@pytest.fixture
def delivery(window, tmp_path):
    s = window
    recorder = s["history"].recorder
    box = box_for((recorder,), tmp_path)
    publisher = OriginalGSPObservationPublisher(recorder, box)
    publisher.bind(
        dict(server="http://127.0.0.1", ca_sha256=None),
        expected_head=recorder.journal.state()["head"],
    )
    invoke(s, "create")
    try:
        yield s | dict(recorder=recorder, box=box, publisher=publisher)
    finally:
        box.close()


@pytest.mark.parametrize("installed", [False, True], indirect=True)
def test_same_signed_window_survives_Copy_response_loss_and_no_new_sampling(delivery, monkeypatch):
    s = delivery
    before = s["recorder"].journal.bundle()
    append = s["box"].append

    def lost(record):
        answer = append(record)
        if record["body"]["schema"] == contract.SCHEMA:
            raise OSError("TEST same signed process window persisted; reply lost")
        return answer

    with monkeypatch.context() as patch:
        patch.setattr(s["box"], "append", lost)
        with pytest.raises(ValueError):
            s["publisher"].copy()
    sid = prior.row(s)["session_id"]
    stored = (
        s["box"].c.execute("SELECT raw,envelope FROM batches WHERE session=?", (sid,)).fetchall()
    )
    assert len(stored) == 1
    monkeypatch.setattr(s["history"], "_sample", lambda: pytest.fail("no resampling"))
    s["port"]["live"] = False
    from gpu_platform_evidence.runtime_gsp_diagnostic import LINK_CHUNK_MODES

    # v3's original Ready occupies two bounded metadata fragments, not one.
    assert s["publisher"].copy()["retained"] == (4 if s["history"].MODE in LINK_CHUNK_MODES else 3)
    assert (
        s["box"].c.execute("SELECT raw,envelope FROM batches WHERE session=?", (sid,)).fetchall()
        == stored
    )
    assert s["recorder"].journal.bundle() == before
    b = prior.row(delivery)
    assert b["projection"][0]["binding"]["body"]["payload"]["task_window"]["native_calls"] == 2
    assert not any(b["projection"][0][n] for n in contract.FALSE.split())


def test_actual_local_API_ACK_loss_archive_and_keyless_outbox_keep_Credit(
    delivery, h, tmp_path, monkeypatch, submit
):
    from gpu_platform.application.scheduler import Scheduler
    from test_credit_execution import setup as credit_setup
    from test_quota_accounting import prepared as credit_prepared

    s = delivery
    credit_setup(h)
    assert Scheduler(h.db.uow, h.runtime).admit(credit_prepared(h, submit, "user-window-credit"))
    tables = ("ledger", "credit_holds", "reservations", "quota_buckets")
    before = {t: query(h, f"SELECT * FROM control.{t}") for t in tables}
    assert before["credit_holds"][0]["initial_microcredits"] > 0
    obs = prior.register(h, s)
    h.db.archive_store = LocalObservationArchive(tmp_path / "archive", str(uuid4()))
    remote = ArchiveRemote(h, obs)
    s["publisher"].copy()
    b = prior.row(s)
    sid = b["session_id"]
    append = remote.append_batch

    def lost(envelope):
        from gpu_platform_evidence.observation import verify

        answer = append(envelope)
        if verify(envelope, s["box"].registered)["session_id"] == sid:
            raise OSError("TEST committed window receipt; reply lost")
        return answer

    monkeypatch.setattr(remote, "append_batch", lost)
    with pytest.raises(OSError):
        s["box"].flush(remote)
    acknowledged = s["box"].status()["acknowledged"]
    received = query(h, "SELECT received_at FROM control.observation_sessions WHERE id=%s", (sid,))
    raw = query(h, "SELECT raw FROM control.observation_batches WHERE session_id=%s", (sid,))
    assert len(raw) == 1 and json.loads(bytes(raw[0]["raw"])) == b
    directory, reg = s["box"].directory, deepcopy(s["box"].registered)
    s["box"].close()
    s["box"] = ObservationOutbox(directory, reg, existing_only=True)
    assert s["box"].private_key is None

    def only_other_sessions(envelope):
        from gpu_platform_evidence.observation import verify

        assert verify(envelope, reg)["session_id"] != sid, "lookup-before-retry"
        return append(envelope)

    monkeypatch.setattr(remote, "append_batch", only_other_sessions)
    from gpu_platform_evidence.runtime_gsp_diagnostic import LINK_CHUNK_MODES

    expected = 4 if s["history"].MODE in LINK_CHUNK_MODES else 3
    assert s["box"].flush(remote)["delivered"] == expected - acknowledged
    assert s["box"].status()["acknowledged"] == expected
    assert (
        query(h, "SELECT received_at FROM control.observation_sessions WHERE id=%s", (sid,))
        == received
    )
    for action in ("intent", "verify"):
        result = change(h, (obs, [b], h.db.archive_store), action)
        assert result.status_code == 200, result.text
    assert s["box"].flush(remote, verify_archives=True)["delivered"] == 0
    assert {t: query(h, f"SELECT * FROM control.{t}") for t in tables} == before
    s["box"].close()
