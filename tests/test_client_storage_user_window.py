"""LOCAL original S1/actor/held-user; native, OCI and GPU inputs are TEST only."""

# ruff: noqa: F401,F811
import multiprocessing
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
from uuid import uuid4

import pytest
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_agent import runtime_rm_user_tasks as users
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected
from gpu_platform_evidence import digest, gsp_observation
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_runtime_gpu_process_observation import invoke
from test_runtime_user_task_window import (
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
from test_runtime_user_task_window import (
    test_new_Start_rechecks_original_holder_and_window_without_new_adoption as old_start,
)
from test_runtime_user_task_window import (
    test_uncertain_window_publication_never_reexecutes_Create as old_uncertain,
)
from test_runtime_user_task_window import (
    test_user_exit_after_Raw_read_preserves_original_bytes_but_no_user_view as old_exit,
)

pytestmark = [
    pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True),
    pytest.mark.parametrize("installed", [False, True], indirect=True),
]


def test_original_user_exit_after_read_keeps_Raw(window):
    old_exit(window)


@pytest.mark.parametrize("fault", ["holder", "cut", "boundary"])
def test_original_Start_rechecks_holder_cut_and_boundary(window, fault):
    old_start(window, fault)


@pytest.mark.parametrize("committed", [False, True, "omitted"])
def test_uncertain_Create_never_reexecutes_or_adopts_new_window(window, monkeypatch, committed):
    old_uncertain(window, monkeypatch, committed)


@pytest.mark.parametrize("fault", ["tail", "miss", "unstable"])
def test_malformed_sample_retains_exact_Raw_and_Gap(window, monkeypatch, fault):
    capture = window["history"]
    invoke(window, "create")
    invoke(window, "start")
    sample = history._ClientStorageCapture.sample
    seen = []

    def changed(self):
        raw, links = sample(self)
        if fault == "tail":
            raw = dict(raw, frames=(*raw["frames"][:-1], raw["frames"][-1][:-1] + b"\x01"))
        elif fault == "miss":
            links[41]["kernel_probe_missed"] = 1
        else:
            raw = dict(raw, status=raw["status"] | dict(stable=False))
        seen.append(deepcopy(raw))
        return raw, links

    monkeypatch.setattr(history._ClientStorageCapture, "sample", changed)
    with pytest.raises(GSPRawRejected):
        capture.retain(expected_head=capture.recorder.journal.state()["head"])
    entry = capture.recorder._entry(capture.MODE)
    assert wire.decode_frames(capture.MODE, entry["raw"]["frames"]) == seen[0]["frames"]
    assert entry["end"]["reason"] == "Gap" and entry["cleanup"]["resources_closed"]
    assert capture.last_user_task_view is None and capture._retained_decode is None


def test_stale_CAS_does_not_consume_read_or_close_live_actor(window):
    capture = window["history"]
    before = capture.recorder.journal.bundle()
    with pytest.raises(GSPRawRejected):
        capture.retain(expected_head="0" * 64)
    assert capture.recorder.journal.bundle() == before and not capture.closed


def test_current_loss_after_read_preserves_Raw_ScopeLost_and_owned_cleanup(window, monkeypatch):
    capture = window["history"]
    current, lost = capture.recorder._current, []

    def checked():
        if lost:
            raise ValueError("TEST current source permission lost")
        return current()

    monkeypatch.setattr(capture.recorder, "_current", checked)
    window["task_control"]["after_read"] = lambda: lost.append(True)
    with pytest.raises(GSPRawRejected):
        capture.retain(expected_head=capture.recorder.journal.state()["head"])
    entry = capture.recorder._entry(capture.MODE)
    assert "raw" in entry and entry["raw"]["current_after_read"] is False
    assert entry["end"]["reason"] == "ScopeLost" and capture.close_result is True
    assert (
        capture.last_client_storage
        is capture.last_user_task_view
        is capture._retained_decode
        is None
    )
    lost.clear()  # Restore TEST permission only; original ScopeLost remains immutable.
    before = capture.recorder.journal.bundle()
    with pytest.raises(GSPRawRejected):
        capture.retain(expected_head=capture.recorder.journal.state()["head"])
    assert capture.recorder.journal.bundle() == before


def test_original_actor_concurrent_retries_keep_one_decode_without_regrant(window):
    capture = window["history"]
    raw = capture.retain(expected_head=capture.recorder.journal.state()["head"])
    observed, before = capture.last_client_storage, capture.recorder.journal.bundle()

    def retry():
        if capture.threaded:
            return capture.retain(expected_head="0" * 64)
        with pytest.raises(GSPRawRejected):
            capture.retain(expected_head="0" * 64)
        return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: retry(), range(2)))
    assert results == ([raw, raw] if capture.threaded else [None, None])
    assert capture.last_client_storage is observed and capture.recorder.journal.bundle() == before


def test_inherited_capture_and_new_instance_cannot_recover_parent_typed_authority(window):
    capture = window["history"]
    raw = capture.retain(expected_head=capture.recorder.journal.state()["head"])
    pin, before = capture._retained_decode, capture.recorder.journal.bundle()
    receiver, sender = multiprocessing.get_context("fork").Pipe(duplex=False)

    def work():
        try:
            capture.retain(expected_head="0" * 64)
        except GSPRawRejected:
            sender.send(True)

    child = multiprocessing.get_context("fork").Process(target=work)
    child.start()
    try:
        assert receiver.poll(5) and receiver.recv() is True
        child.join(5)
        assert child.exitcode == 0
    finally:
        if child.is_alive():
            child.terminate()  # Only this TEST's child, never a host/user process.
            child.join(5)
        receiver.close()
        sender.close()
    fresh = history.OriginalRMHistoryCapture(
        window["capture"], profile=history.CLIENT_STORAGE_PROFILE
    )
    assert fresh.last_client_storage is fresh.last_user_task_view is fresh._retained_decode is None
    with pytest.raises(GSPRawRejected):
        fresh.start(expected_head=capture.recorder.journal.state()["head"])
    assert capture._retained_decode is pin and capture.recorder.journal.bundle() == before
    assert capture.retain(expected_head="0" * 64) == raw


def test_same_held_user_S1_API_head_ACK_lost_reply_keyless_recovery_no_settlement(
    window, h, submit, tmp_path, monkeypatch
):
    storage_delivery(window, h, submit, tmp_path, monkeypatch)


def storage_delivery(window, h, submit, tmp_path, monkeypatch, *, retain_raw=None, bound_box=None):
    from conftest import query
    from gpu_platform.adapters.observation_archive_store import LocalObservationArchive
    from gpu_platform.application.scheduler import Scheduler
    from gpu_platform_agent.observation_outbox import ObservationOutbox
    from gpu_platform_agent.runtime_gsp_observation import (
        OriginalGSPObservationPublisher,
        projection_rows,
    )
    from test_credit_execution import setup as credit_setup
    from test_native_process_observation_delivery import register
    from test_observation_archive import export, verify
    from test_observation_archive_outbox import ArchiveRemote
    from test_quota_accounting import prepared as credit_prepared
    from test_runtime_gsp_observation import box_for

    capture = window["history"]
    recorder = capture.recorder
    original = history._ClientStorageCapture.boundary
    monkeypatch.setattr(
        history._ClientStorageCapture,
        "boundary",
        lambda self, **kw: original(self, **kw) | dict(native_calls=0, native_clock=0),
    )
    box = bound_box if bound_box is not None else box_for((recorder,), tmp_path)
    publisher = OriginalGSPObservationPublisher(recorder, box)
    publisher.bind(
        dict(server="http://127.0.0.1", ca_sha256=None),
        expected_head=recorder.journal.state()["head"],
    )
    # The original delivery destination must be durable BEFORE Create/native
    # effects; a post-Create binding must not retrofit another source policy.
    invoke(window, "create")
    invoke(window, "start")
    raw = (
        capture.retain(expected_head=recorder.journal.state()["head"])
        if retain_raw is None
        else retain_raw()
    )
    view, observed = capture.last_user_task_view, capture.last_client_storage
    assert view.client_storage[0] is observed.storage[0]
    assert len(view.backing_storage) == len(view.backing_observations)
    assert all(
        link.backing is original and not link.physical_authority
        for link, original in zip(view.backing_storage, view.backing_observations, strict=True)
    )
    capture.close(reason="Planned", expected_head=recorder.journal.state()["head"])
    bundle = recorder.journal.bundle()
    native_raw = next(r for r in bundle["records"] if r["body"]["kind"] == "GSPDiagnosticRaw")
    rows = projection_rows(bundle, recorder.target.pod_uid, box.registered)[
        capture.scope.capture_epoch
    ]
    fragments = [
        r["sequence"]
        for r in rows
        if r["projection"][0].get("record_fragment", {}).get("record_sha256") == digest(native_raw)
    ]
    assert len(fragments) > 2
    middle = fragments[len(fragments) // 2]
    obs = register(h, dict(box=box), "TEST-storage-user")
    credit_setup(h)
    assert Scheduler(h.db.uow, h.runtime).admit(credit_prepared(h, submit, "storage-user-credit"))
    tables = ("ledger", "credit_holds", "reservations", "quota_buckets")
    before = {t: query(h, f"SELECT * FROM control.{t} ORDER BY 1") for t in tables}
    assert before["credit_holds"][0]["initial_microcredits"] > 0
    store = LocalObservationArchive(tmp_path / "archive", str(uuid4()))
    h.db.archive_store = store
    remote = ArchiveRemote(h, obs)
    publisher.copy()
    directory, registration = box.directory, deepcopy(box.registered)
    append = remote.append_batch

    def lost(envelope):
        result = append(envelope)
        if envelope["body"]["batch"]["sequence"] == middle:
            raise OSError("TEST middle Raw reply lost after COMMIT")
        return result

    try:
        monkeypatch.setattr(remote, "append_batch", lost)
        with pytest.raises(OSError):
            box.flush(remote, verify_archives=True)
        box.close()
        monkeypatch.setattr(remote, "append_batch", append)
        box = ObservationOutbox(directory, registration, existing_only=True)
        assert box.private_key is None
        box.flush(remote, verify_archives=True)
        archived = (obs, rows, store)
        restored = []
        for index in range(1, len(rows) + 1):
            assert verify(h, archived, index)["state"] == "ArchiveVerified"
            response = export(h, archived, index)
            assert response.status_code == 200
            restored.append(response.json()["envelope"]["body"]["batch"])
        assert restored == rows and gsp_observation.prefix(restored, registration)["raw"] == raw
        assert recorder.journal.bundle() == bundle
        assert capture.last_user_task_view is view and capture.last_client_storage is observed
        assert before == {t: query(h, f"SELECT * FROM control.{t} ORDER BY 1") for t in tables}
    finally:
        box.close()


@pytest.mark.parametrize(
    "fault", [None, "holder", "semantic", "storage-coverage", "view-replacement", "commit-reply"]
)
def test_original41_profile_actor_Raw_before_decode_same_view_and_immutable_Gap(
    window, monkeypatch, fault
):
    s, capture = window, window["history"]
    recorder = capture.recorder
    original = history._ClientStorageCapture.boundary
    monkeypatch.setattr(
        history._ClientStorageCapture,
        "boundary",
        lambda self, **kw: original(self, **kw) | dict(native_calls=0, native_clock=0),
    )
    assert capture.MODE == wire.CLIENT_STORAGE_MODE
    assert invoke(s, "create")["native_invoked"] and invoke(s, "start")["native_invoked"]
    raw_decode, decoded = history.client_storage.decode, []

    def decode(*args, **kwargs):
        assert "raw" in recorder._entry(capture.MODE)
        value = raw_decode(*args, **kwargs)
        decoded.append(value)
        if fault == "holder":
            s["port"]["live"] = False
        if fault == "semantic":
            raise ValueError("TEST invalid semantic tail after COMMIT")
        if fault == "storage-coverage":
            value = replace(
                value,
                unobserved_roots=(*value.unobserved_roots, value.storage[0].original_Root),
            )
        return value

    monkeypatch.setattr(history.client_storage, "decode", decode)
    append = recorder.journal.append
    lost = []

    def commit(kind, *args):
        value = append(kind, *args)
        if kind == "GSPDiagnosticRaw" and fault == "commit-reply":
            lost.append(1)
            raise OSError("TEST Raw COMMIT reply lost")
        return value

    monkeypatch.setattr(recorder.journal, "append", commit)
    expected = recorder.journal.state()["head"]
    if fault in {"holder", "semantic", "storage-coverage", "commit-reply"}:
        with pytest.raises(GSPRawRejected):
            capture.retain(expected_head=expected)
        entry = deepcopy(recorder._entry(capture.MODE))
        assert "raw" in entry
        if fault != "commit-reply":
            assert entry["end"]["reason"] == "Gap" and capture.last_user_task_view is None
            before = recorder.journal.bundle()
            s["port"]["live"] = True
            with pytest.raises(GSPRawRejected):
                capture.retain(expected_head=expected)
            assert recorder.journal.bundle() == before
            return
        assert lost == [1] and not decoded
    raw = capture.retain(expected_head=expected)
    observed, view = capture.last_client_storage, capture.last_user_task_view
    assert decoded == [observed] and type(view) is users.ClientStorageUserView
    assert observed.original is capture.last_vma_custody
    assert observed.original.original is capture.last_root_free
    assert view.client_storage[0] is observed.storage[0]
    assert view.client_storage[0].original_Root is view.root_observations[0]
    assert not view.physical_authority and not view.accounting_eligible
    before = recorder.journal.bundle()
    if fault == "view-replacement":
        capture.last_client_storage = deepcopy(observed)
        with pytest.raises(GSPRawRejected):
            capture.retain(expected_head="0" * 64)
        assert recorder._entry(capture.MODE)["end"]["reason"] == "Gap"
    else:
        s["port"]["live"] = False
        monkeypatch.setattr(capture, "_sample", lambda: pytest.fail("no second read"))
        assert capture.retain(expected_head="0" * 64) == raw
        assert capture.last_user_task_view is view and capture.last_client_storage is observed
        assert recorder.journal.bundle() == before
