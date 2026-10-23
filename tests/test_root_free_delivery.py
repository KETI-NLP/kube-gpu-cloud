"""LOCAL API/archive/keyless replay with synthetic original Root-Free kernel IO."""

# ruff: noqa: F401,F811
import json
from uuid import uuid4

import pytest
import test_native_process_observation_delivery as provenance
import test_rm_history_ingest as ingest
from conftest import h, postgres, query, submit
from gpu_platform.adapters.observation_archive_store import LocalObservationArchive
from gpu_platform_evidence import gsp_observation
from gpu_platform_evidence.runtime_gsp_diagnostic import ROOT_FREE_MODE
from test_joint_history_transport import joint
from test_observation_archive import export, verify
from test_observation_archive_outbox import ArchiveRemote
from test_observation_ingest import obs
from test_rm_root_free_decode import material
from test_runtime_gpu_process_observation import invoke
from test_user_task_window_delivery import (
    delivery,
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
    test_actual_local_API_ACK_loss_archive_and_keyless_outbox_keep_Credit,
    test_same_signed_window_survives_Copy_response_loss_and_no_new_sampling,
    window,
)

pytestmark = pytest.mark.parametrize("window", [ROOT_FREE_MODE], indirect=True)


def history(reg):
    raw = material()
    return joint(reg, material=raw["frames"], mode=ROOT_FREE_MODE)


@pytest.fixture
def raw_delivery(monkeypatch, window):
    monkeypatch.setattr(ingest, "history", history)


def test_Root_Raw_concurrent_duplicate_CAS_receipts_keep_nonzero_Credit(
    raw_delivery, h, obs, submit
):
    ingest.test_out_of_order_chunk_head_concurrent_duplicates_immutable_receipts_no_accounting(
        h, obs, submit
    )


def test_Root_Raw_lost_ACK_keyless_restart_archive_exact_bytes(raw_delivery, h, obs, tmp_path):
    ingest.test_lost_fragment_HTTP_ACK_unsigned_outbox_restart_and_archive_replay_exact_native_signature(
        h, obs, tmp_path
    )


def test_Root_partial_Raw_never_completes_and_current_revocation_stops_next_chunk(
    raw_delivery, h, obs
):
    ingest.test_partial_chunk_ACK_does_not_close_or_supply_Raw_and_revocation_stops_next_chunk(
        h, obs
    )


@pytest.mark.parametrize("fault", ["missing", "reorder", "early-end"])
def test_Root_invalid_prefix_never_rewrites_original_ACK(raw_delivery, h, obs, fault):
    ingest.test_valid_outer_signatures_do_not_hide_invalid_chunk_prefix_or_rewrite_old_ACK(
        h, obs, fault
    )


@pytest.mark.parametrize("installed", [False, True], indirect=True)
def test_original_S1_Raw_publisher_API_and_archive_keep_exact_Root_frames(delivery, h, tmp_path):
    s = delivery
    history = s["history"]
    assert invoke(s, "start")["native_invoked"]
    history.retain(expected_head=history.recorder.journal.state()["head"])
    original = history.recorder._entry(ROOT_FREE_MODE)["raw"]
    assert history.last_root_free and history.last_user_task_view
    root = history.last_root_free.roots[0]
    # This original Root is before the prospective user cut. Retain its Raw
    # provenance, but do not adopt it into the selected user's Root view.
    assert history.last_user_task_view.root_observations == ()
    assert root.lineage is not None
    assert root.lineage.source.private_generation == root.source_private_generation
    assert root.lineage.stored_OS_info.private_generation == root.client_private_generation
    assert not root.lineage.process_birth_verified and not root.lineage.physical_authority
    assert root.matched_responses[0] is history.last_root_free.copies[1]
    assert root.typed_response_observed and root.expected_consumer_observed
    assert root.successful_consumed_response_observed
    assert not root.firmware_completion_verified and not root.physical_authority
    assert "typed-firmware-root-free-response-unresolved" in root.unresolved
    history.close(reason="Planned", expected_head=history.recorder.journal.state()["head"])
    _roundtrip(s, h, tmp_path, original)


@pytest.mark.parametrize("installed", [False, True], indirect=True)
def test_callback_graph_same_Raw_API_archive_ACK_keep_nonzero_Credit(
    delivery, h, tmp_path, monkeypatch, submit
):
    import derived_user_window_fixtures as materials
    from gpu_platform.application.scheduler import Scheduler
    from test_credit_execution import setup as credit_setup
    from test_quota_accounting import prepared as credit_prepared
    from test_user_resource_selection import material

    original_material = materials.material
    monkeypatch.setattr(
        materials,
        "material",
        lambda mode, scope: (
            material(scope) if mode == ROOT_FREE_MODE else original_material(mode, scope)
        ),
    )
    s = delivery
    history = s["history"]
    assert invoke(s, "start")["native_invoked"]
    history.retain(expected_head=history.recorder.journal.state()["head"])
    view = history.last_user_task_view
    (backing,) = view.backing_observations
    assert {row.kind for row in backing.resources} == {
        "system-pages",
        "contiguous-pages",
        "import",
        "SGT",
        "DMA",
    }
    assert any(link.native_invocation_selected is None for link in view.resource_observations)
    assert any(link.native_invocation_selected is False for link in view.resource_observations)
    assert not view.accounting_eligible and not view.physical_authority
    original = history.recorder._entry(ROOT_FREE_MODE)["raw"]
    history.close(reason="Planned", expected_head=history.recorder.journal.state()["head"])
    credit_setup(h)
    assert Scheduler(h.db.uow, h.runtime).admit(
        credit_prepared(h, submit, "callback-window-credit")
    )
    _roundtrip(s, h, tmp_path, original, nonzero=True)


@pytest.mark.parametrize("installed", [False, True], indirect=True)
def test_known_file_lifetimes_same_Raw_API_archive_ACK_keep_nonzero_Credit(
    delivery, h, tmp_path, monkeypatch, submit
):
    import test_user_resource_selection as resources
    from gpu_platform_agent import runtime_rm_user_tasks as selection
    from test_user_import_links import material

    monkeypatch.setattr(resources, "material", material)
    original = selection.select
    seen = []

    def observe(*args, **kwargs):
        view = original(*args, **kwargs)
        (link,) = view.import_observations
        assert link.lifetime is not None and link.lifetime.file is args[0].files.files[0]
        assert link.lifetime.exporter is args[0].files.buffers.buffers[0]
        assert not link.complete_FD_VMA_history and not view.physical_authority
        seen.append(view)
        return view

    monkeypatch.setattr(selection, "select", observe)
    test_callback_graph_same_Raw_API_archive_ACK_keep_nonzero_Credit(
        delivery, h, tmp_path, monkeypatch, submit
    )
    assert len(seen) == 1


def _roundtrip(s, h, tmp_path, original, *, nonzero=False):
    s["publisher"].copy()
    retained = [json.loads(row[0]) for row in s["box"].c.execute("SELECT raw FROM batches")]
    rows = sorted(
        (row for row in retained if row["schema"] == gsp_observation.LINK_CHUNK_SCHEMA),
        key=lambda row: row["sequence"],
    )
    assert rows and gsp_observation.prefix(rows, s["box"].registered)["raw"] == original
    registered = provenance.register(h, s)
    h.db.archive_store = LocalObservationArchive(tmp_path / "full-Root-archive", str(uuid4()))
    remote = ArchiveRemote(h, registered)
    tables = ("ledger", "credit_holds", "reservations", "quota_buckets")
    before = {table: query(h, f"SELECT * FROM control.{table}") for table in tables}
    if nonzero:
        assert before["credit_holds"][0]["initial_microcredits"] > 0
    assert s["box"].flush(remote, verify_archives=True)["acknowledged"] == len(retained)
    stored = [
        json.loads(bytes(row["raw"]))
        for row in query(
            h,
            "SELECT raw FROM control.observation_batches WHERE session_id=%s ORDER BY sequence",
            (rows[0]["session_id"],),
        )
    ]
    assert stored == rows
    archived = registered, rows, h.db.archive_store
    restored = []
    for row in rows:
        assert verify(h, archived, row["sequence"])["state"] == "ArchiveVerified"
        response = export(h, archived, row["sequence"])
        assert response.status_code == 200
        restored.append(response.json()["envelope"]["body"]["batch"])
    assert restored == rows
    assert gsp_observation.prefix(restored, s["box"].registered)["raw"] == original
    assert {table: query(h, f"SELECT * FROM control.{table}") for table in tables} == before
