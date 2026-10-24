"""LOCAL S1/held-user/API/archive; synthetic child tables, never GPU authority.

Generate the joint lane BEFORE native Read/Raw COMMIT. Never amend saved Raw,
reuse another capture's decoded objects, or treat a TEST VM as a kernel source.
"""

# ruff: noqa: F401,F811
import json
import struct
from copy import deepcopy
from uuid import uuid4

import pytest
import test_native_process_observation_delivery as provenance
from conftest import query
from gpu_platform.adapters.observation_archive_store import LocalObservationArchive
from gpu_platform.application.scheduler import Scheduler
from gpu_platform_agent import rm_mapping_context_custody_decode as decoder
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_agent import runtime_rm_user_tasks as users
from gpu_platform_agent.observation_outbox import ObservationOutbox
from gpu_platform_agent.runtime_gsp_observation import (
    OriginalGSPObservationPublisher,
    projection_rows,
)
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected
from gpu_platform_evidence import canonical, digest, gsp_observation
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from gpu_platform_evidence.observation import verify as verify_envelope
from test_credit_execution import setup as credit_setup
from test_observation_archive import export, verify
from test_observation_archive_outbox import ArchiveRemote
from test_quota_accounting import prepared as credit_prepared
from test_rm_vma_joint_decode import material as joint_material
from test_runtime_gpu_process_observation import invoke
from test_runtime_gsp_observation import box_for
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

pytestmark = [
    pytest.mark.parametrize("window", [wire.VMA_CONTEXT_MODE], indirect=True),
    pytest.mark.parametrize("installed", [False, True], indirect=True),
]


@pytest.fixture(scope="module")
def child_tables():
    # Only immutable, freshly generated synthetic ordinal tables are shared.
    # Scope authority and decoded object graphs are NEVER cached/adopted here.
    return {case: joint_material(case)[1] for case in ("child", "grandchild")}


@pytest.fixture
def child_window(window, child_tables, monkeypatch):
    control = dict(case="child", malformed=False, sampled=[])
    original_sample = history._VMACapture.sample
    original_boundary = history._VMACapture.boundary

    def sample(trace):
        raw, links = original_sample(trace)
        assert "raw" not in window["history"].recorder._entry(wire.VMA_CONTEXT_MODE)
        tables = child_tables[control["case"]]
        if control["malformed"]:
            rows = bytearray(tables[2])
            struct.pack_into("<I", rows, 20, 64)  # No original mmap64 exists.
            tables = (tables[0], tables[1], bytes(rows), tables[3])
        raw = dict(raw, frames=(*raw["frames"][:-6], *tables, *raw["frames"][-2:]))
        assert len(raw["frames"]) == 39 and sum(map(len, raw["frames"])) == 358992
        control["sampled"].append(deepcopy(raw))
        return raw, links

    monkeypatch.setattr(history._VMACapture, "sample", sample)
    monkeypatch.setattr(
        history._VMACapture,
        "boundary",
        lambda trace, **kw: original_boundary(trace, **kw) | dict(native_calls=0, native_clock=0),
    )
    return window | dict(child_control=control)


def assert_ancestry(
    capture, view, duplications, *, expected_view_type=users.MappingContextUserView
):
    observed = capture.last_vma_custody
    assert type(view) is expected_view_type
    assert len(observed.joint.duplications) == duplications > 0
    assert len(view.mapping_ancestry) == len(view.vma_observations) > duplications
    original_link = observed.mapping.links[0]
    resource = next(
        r
        for r in view.resource_observations
        if r.original is original_link.original_context.original_resource
    )
    for ancestry, observation in zip(view.mapping_ancestry, view.vma_observations, strict=True):
        assert ancestry.original_observation is observation
        assert ancestry.original_mapping_link is original_link
        assert ancestry.original_resource_observation is resource
        assert not any(
            (
                ancestry.mapping_backing_identity_verified,
                ancestry.complete_FD_VMA_history,
                ancestry.physical_authority,
                ancestry.accounting_eligible,
            )
        )
    assert not view.physical_authority and not view.accounting_eligible
    assert view.joint_unresolved is observed.joint.joint_unresolved


def retain(s):
    assert invoke(s, "create")["native_invoked"]
    assert invoke(s, "start")["native_invoked"]
    h = s["history"]
    return h.retain(expected_head=h.recorder.journal.state()["head"])


def test_grandchildren_keep_original_graph_after_S1_COMMIT_and_known_Raw_after_exit(
    child_window, monkeypatch
):
    s, h = child_window, child_window["history"]
    s["child_control"]["case"] = "grandchild"
    select = users.select

    def selected(*args, **kw):
        assert "raw" in h.recorder._entry(h.MODE)
        return select(*args, **kw)

    monkeypatch.setattr(users, "select", selected)
    raw = retain(s)
    view = h.last_user_task_view
    assert_ancestry(h, view, 2)
    assert wire.decode_frames(h.MODE, raw["frames"]) == s["child_control"]["sampled"][0]["frames"]
    committed = h.recorder.journal.bundle()
    s["port"]["live"] = False
    monkeypatch.setattr(h, "_sample", lambda: pytest.fail("known Raw must not resample"))
    assert h.retain(expected_head="0" * 64) == raw and h.last_user_task_view is view
    assert_ancestry(h, view, 2)
    assert view.mapping_contexts is h.last_vma_custody.mapping.original_contexts.attempts
    assert view.mapping_links is h.last_vma_custody.mapping.links
    assert h.recorder.journal.bundle() == committed


def test_child_selection_holder_loss_keeps_COMMIT_Gap_and_no_published_view(
    child_window, monkeypatch
):
    s, h = child_window, child_window["history"]
    select, seen = users.select, []

    def selected(*args, **kw):
        assert "raw" in h.recorder._entry(h.MODE)
        view = select(*args, **kw)
        assert_ancestry(h, view, 1)
        seen.append(view)
        s["port"]["live"] = False
        return view

    monkeypatch.setattr(users, "select", selected)
    with pytest.raises(GSPRawRejected):
        retain(s)
    entry = h.recorder._entry(h.MODE)
    assert len(seen) == 1 and h.last_user_task_view is None
    assert "raw" in entry and entry["end"]["reason"] == "Gap"
    assert entry["cleanup"]["resources_closed"]
    assert (
        wire.decode_frames(h.MODE, entry["raw"]["frames"])
        == s["child_control"]["sampled"][0]["frames"]
    )


def test_missing_child_parent_rejected_after_Raw_COMMIT_without_rewriting_bytes(child_window):
    s, h = child_window, child_window["history"]
    s["child_control"]["malformed"] = True
    with pytest.raises(ValueError):
        retain(s)
    entry = h.recorder._entry(h.MODE)
    assert h.last_user_task_view is None and entry["end"]["reason"] == "Gap"
    assert entry["cleanup"]["resources_closed"]
    assert (
        wire.decode_frames(h.MODE, entry["raw"]["frames"])
        == s["child_control"]["sampled"][0]["frames"]
    )


def test_same_S1_child_Raw_fragment_lost_ACK_keyless_restart_archive_and_Credit_preserved(
    child_window, h, submit, tmp_path, monkeypatch
):
    s, capture = child_window, child_window["history"]
    recorder = capture.recorder
    box = box_for((recorder,), tmp_path)
    try:
        publisher = OriginalGSPObservationPublisher(recorder, box)
        publisher.bind(
            dict(server="http://127.0.0.1", ca_sha256=None),
            expected_head=recorder.journal.state()["head"],
        )
        raw = retain(s)
        assert_ancestry(capture, capture.last_user_task_view, 1)
        capture.close(reason="Planned", expected_head=recorder.journal.state()["head"])
        bundle = recorder.journal.bundle()
        native_raw = next(r for r in bundle["records"] if r["body"]["kind"] == "GSPDiagnosticRaw")
        assert native_raw["body"]["payload"] == raw
        rows = projection_rows(bundle, recorder.target.pod_uid, box.registered)[
            capture.scope.capture_epoch
        ]
        raw_rows = [
            row
            for row in rows
            if row["projection"][0].get("record_fragment", {}).get("record_sha256")
            == digest(native_raw)
        ]
        assert len(raw_rows) > 2
        target = raw_rows[len(raw_rows) // 2]["sequence"]
        assert raw_rows[0]["sequence"] < target < raw_rows[-1]["sequence"]
        s |= dict(box=box, recorder=recorder)
        credit_setup(h)
        assert Scheduler(h.db.uow, h.runtime).admit(
            credit_prepared(h, submit, "child-context-credit")
        )
        tables = ("ledger", "credit_holds", "reservations", "quota_buckets")
        before = {t: query(h, f"SELECT * FROM control.{t} ORDER BY 1") for t in tables}
        assert before["credit_holds"][0]["initial_microcredits"] > 0
        obs = provenance.register(h, s)
        store = LocalObservationArchive(tmp_path / "archive", str(uuid4()))
        h.db.archive_store = store
        remote = ArchiveRemote(h, obs)
        s["port"]["live"] = False
        monkeypatch.setattr(capture, "_sample", lambda: pytest.fail("relay must not sample"))
        publisher.copy()
        saved = box.c.execute(
            "SELECT session,seq,raw,envelope FROM batches ORDER BY session,seq"
        ).fetchall()
        append = remote.append_batch
        posted = []

        def lost(envelope):
            batch = verify_envelope(envelope, box.registered)
            posted.append((batch["session_id"], batch["sequence"]))
            answer = append(envelope)
            if batch["session_id"] == capture.scope.capture_epoch and batch["sequence"] == target:
                raise OSError("TEST same S1 child Raw fragment committed; reply lost")
            return answer

        monkeypatch.setattr(remote, "append_batch", lost)
        with pytest.raises(OSError, match="TEST same S1 child Raw"):
            box.flush(remote)
        prefix = gsp_observation.prefix(rows[:target], obs[1])
        assert "raw" not in prefix  # The selected middle Raw fragment is incomplete.
        sid = capture.scope.capture_epoch
        receipt_before = query(
            h,
            "SELECT * FROM control.observation_batches WHERE session_id=%s ORDER BY sequence",
            (sid,),
        )
        assert len(receipt_before) == target
        registration, directory = deepcopy(box.registered), box.directory
        box.close()
        box = ObservationOutbox(directory, registration, existing_only=True)
        assert box.private_key is None

        def lookup_before_retry(envelope):
            batch = verify_envelope(envelope, registration)
            assert (batch["session_id"], batch["sequence"]) != (sid, target)
            return append(envelope)

        monkeypatch.setattr(remote, "append_batch", lookup_before_retry)
        box.flush(remote)
        assert posted.count((sid, target)) == 1
        assert (
            box.c.execute(
                "SELECT session,seq,raw,envelope FROM batches ORDER BY session,seq"
            ).fetchall()
            == saved
        )
        assert (
            query(
                h,
                "SELECT * FROM control.observation_batches WHERE session_id=%s ORDER BY sequence",
                (sid,),
            )[:target]
            == receipt_before
        )
        restored = []
        for row in rows:
            archived = (obs, rows, store)
            assert verify(h, archived, row["sequence"])["state"] == "ArchiveVerified"
            response = export(h, archived, row["sequence"])
            assert response.status_code == 200
            restored.append(response.json()["envelope"]["body"]["batch"])
        assert restored == rows
        recovered = gsp_observation.prefix(restored, registration)
        assert canonical(recovered["raw"]) == canonical(raw)
        assert recovered["end"]["reason"] == "Planned"
        original_scope = capture.scope
        cold = decoder.decode(
            dict(
                mode=capture.MODE,
                frames=wire.decode_frames(capture.MODE, recovered["raw"]["frames"]),
                status=recovered["raw"]["status"],
            ),
            original_scope,
            current=lambda: original_scope,
        )
        assert len(cold.joint.duplications) == 1
        assert cold.joint.duplications[0].original_parent is cold.mapping.links[0].original_mmap
        assert not cold.physical_authority and not cold.accounting_eligible
        assert recorder.journal.bundle() == bundle
        assert before == {t: query(h, f"SELECT * FROM control.{t} ORDER BY 1") for t in tables}
        assert not recorder.journal.state()["release_verified"]
    finally:
        box.close()
