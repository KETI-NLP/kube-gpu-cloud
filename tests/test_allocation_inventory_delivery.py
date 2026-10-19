"""Actual local signing/DB/outbox/recovery, CPU native bytes; NOT live GPU proof."""

# ruff: noqa: F811
import json
from pathlib import Path
from uuid import uuid4

import pytest
import test_rm_history_ingest as prior
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent.runtime_gsp_recovery import RuntimeGSPRawRecovery
from gpu_platform_evidence import gsp_observation
from gpu_platform_evidence import gsp_observation_chunks as chunks
from gpu_platform_evidence import runtime_gsp_diagnostic as gsp
from test_joint_history_transport import coverage, joint
from test_observation_ingest import obs  # noqa: F401
from test_rm_allocation_inventory import VM, memory, scenario
from test_rm_history_s1 import (  # noqa: F401
    elf,
    gpu_setup,
    handler_setup,
    head,
    image_native,
    inputs,
    installed,
    native_os,
    native_setup,
    prepared,
    raw,
    setup,
    target,
)
from test_runtime_gsp_recovery import bind, original, release  # noqa: F401

MODE = gsp.ALLOCATION_INVENTORY_MODE


def allocation(reg):
    return joint(reg, material=scenario().projection()["frames"], mode=MODE)


def test_existing_chunk_budget_and_exact_descriptor_frames_without_new_authority():
    from test_observation_ingest import registration

    _, reg = registration()
    rows, bundle, _ = allocation(reg)
    result = gsp_observation.prefix(rows, reg)
    assert result["raw"] == bundle["records"][3]["body"]["payload"]
    assert len(rows) == 18 and gsp.frame_sizes(MODE) == (112, 32768, 16384)
    assert len(result["raw"]["links"]) == 2 and chunks.MAX_CHUNKS == 24
    assert all(result["raw"][name] is False for name in gsp.FALSE.split())
    for stop in range(4, len(rows) - 2):
        partial = gsp_observation.prefix(rows[:stop], reg)
        assert "transport_pending" in partial and "raw" not in partial


def test_concurrent_duplicate_receipts_preserve_nonzero_Credit_hold(h, obs, submit, monkeypatch):
    monkeypatch.setattr(prior, "history", allocation)
    prior.test_out_of_order_chunk_head_concurrent_duplicates_immutable_receipts_no_accounting(
        h, obs, submit
    )


def test_partial_ACK_is_not_Raw_and_revocation_stops_next_fragment(h, obs, monkeypatch):
    monkeypatch.setattr(prior, "history", allocation)
    prior.test_partial_chunk_ACK_does_not_close_or_supply_Raw_and_revocation_stops_next_chunk(
        h, obs
    )


@pytest.mark.parametrize("fault", ["missing", "reorder", "early-end"])
def test_outer_signature_cannot_launder_missing_reordered_or_early_native_end(
    h, obs, monkeypatch, fault
):
    monkeypatch.setattr(prior, "history", allocation)
    prior.test_valid_outer_signatures_do_not_hide_invalid_chunk_prefix_or_rewrite_old_ACK(
        h, obs, fault
    )


def test_lost_HTTP_ACK_unsigned_outbox_restart_and_archive_exact_replay(
    h, obs, tmp_path, monkeypatch
):
    monkeypatch.setattr(prior, "history", allocation)
    prior.test_lost_fragment_HTTP_ACK_unsigned_outbox_restart_and_archive_replay_exact_native_signature(
        h, obs, tmp_path
    )


def test_keyless_restart_recovers_only_same_original_Raw_never_native_or_backing_custody(
    original, monkeypatch
):
    s = original
    bind(s)
    r = s.recorder
    r.begin(MODE, str(uuid4()), expected_head=r.journal.state()["head"])
    scope = r.dispatch_scope(mode=MODE)
    links = coverage(MODE)
    r.ready(MODE, links, expected_head=r.journal.state()["head"])
    vm = VM(scope)
    vm.parents()
    vm.pair(memory(), command=0x27)
    vm.close_root()
    assert vm.seal() == 1
    value = r.retain(
        MODE, lambda: (vm.projection(), links), expected_head=r.journal.state()["head"]
    )
    r.end(
        MODE,
        reason="Planned",
        resources_closed=True,
        links=links,
        expected_head=r.journal.state()["head"],
    )
    r.cleanup(MODE, resources_closed=True, expected_head=r.journal.state()["head"])
    release(s)
    descriptor = bootstrap.receipt(s.value["directory"], s.value["bootstrap_sha256"])
    Path(descriptor["key_file"]).unlink()  # This fresh /tmp TEST fixture key only.
    monkeypatch.setattr(bootstrap, "load", lambda *_: pytest.fail("no native resurrection"))
    database = Path(s.value["directory"], "boundary.sqlite3")
    before, saved = database.read_bytes(), None
    for _ in range(2):
        recovery = RuntimeGSPRawRecovery(s.value)
        try:
            result = recovery.recover()
            assert result["retained"] == 18 and not result["physical_authority"]
            assert recovery.recover() == result
            rows = recovery.box.c.execute(
                "SELECT raw,envelope FROM batches ORDER BY seq"
            ).fetchall()
            if saved is not None:
                assert rows == saved
            saved = rows
            assert (
                gsp_observation.prefix(
                    [json.loads(row[0]) for row in rows], recovery.box.registered
                )["raw"]
                == value
            )
        finally:
            recovery.close()
    assert database.read_bytes() == before
