"""Fresh /tmp PG, HTTP and archive/restart; synthetic Raw, not physical proof."""

# ruff: noqa: F401,F811

from copy import deepcopy

import pytest
import test_rm_history_ingest as prior
from gpu_platform_evidence import canonical, digest, gsp_observation
from gpu_platform_evidence import runtime_dispatch as native
from gpu_platform_evidence import runtime_gsp_diagnostic as gsp
from gpu_platform_evidence.boundary_events import signed
from test_compact_control_queue_decode import material as compact_material
from test_joint_history_transport import joint
from test_observation_ingest import obs, registration
from test_rm_close_span_decode import material as close_material
from test_rm_control_queue_decode import material
from test_rm_outer_close_decode import material as outer_material


def history(reg, *, compact=False):
    raw = (
        outer_material()
        if compact == "outer"
        else close_material()
        if compact == "close"
        else compact_material(obligations=((1, 1),) * 574)
        if compact
        else material()
    )
    return joint(reg, material=raw["frames"], mode=raw["mode"])


@pytest.fixture(
    params=[False, True, "close", "outer"], ids=["v1", "v2", "close", "outer"], autouse=True
)
def encoding(request, monkeypatch):
    original = history
    monkeypatch.setitem(globals(), "history", lambda reg: original(reg, compact=request.param))
    return (
        gsp.OUTER_CLOSE_MODE
        if request.param == "outer"
        else gsp.CLOSE_SPAN_MODE
        if request.param == "close"
        else gsp.CONTROL_QUEUE_COMPACT_MODE
        if request.param
        else gsp.CONTROL_QUEUE_MODE
    )


def test_same_original_control_copy_Raw_46_links_never_physical_promotion(encoding):
    _, reg = registration()
    rows, bundle, _ = history(reg)
    value = gsp_observation.prefix(rows, reg)
    assert len(value["raw"]["links"]) == (
        50 if encoding == gsp.OUTER_CLOSE_MODE else 48 if encoding == gsp.CLOSE_SPAN_MODE else 46
    )
    assert len(value["raw"]["frames"]) == len(gsp.frame_sizes(encoding))
    assert value["raw"] == bundle["records"][3]["body"]["payload"]
    assert all(value["raw"][k] is False for k in gsp.FALSE.split())
    assert len(canonical(bundle["records"][3])) <= 524288


def test_fixed_shape_signed_Raw_budget_with_maximum_ids_misses_time_and_sequence():
    _, reg = registration()
    _, bundle, key = history(reg)
    body = deepcopy(bundle["records"][3]["body"])
    value = body["payload"]
    value["current_after_read"] = False
    value["status"] = {k: False for k in value["status"]}
    for i, r in enumerate(value["links"]):
        r["link_id"] = r["program_id"] = 2**32 - 1 - i
        r["kernel_probe_missed"] = r["BPF_recursion_missed"] = 2**64 - 1
    body["observed_ns"] = 2**63 - 1
    body["sequence"] = native.MAX_RECORDS
    body["payload_sha256"] = digest(value)
    body["operation_id"] = gsp.record_id(bundle["scope"], "GSPDiagnosticRaw", value)
    record = signed(key, native.JOURNAL, body)
    projection = dict(
        pod_uid=reg["pod_uids"][0],
        scope=bundle["scope"],
        journal_key=bundle["journal_key"],
        record=record,
        **{k: False for k in gsp_observation.FALSE.split()},
    )
    assert gsp_observation.record(projection, reg) == body
    assert len(canonical(record)) <= 524288


@pytest.mark.parametrize("fault", ["missing", "order", "duplicate", "changed", "regressed", "kind"])
def test_all_46_original_links_and_current_identities_required(fault, encoding):
    from test_joint_history_transport import coverage

    rows = coverage(encoding)
    previous = deepcopy(rows)
    if fault == "missing":
        rows.pop()
    elif fault == "order":
        rows[41], rows[42] = rows[42], rows[41]
    elif fault == "duplicate":
        rows[42]["link_id"] = rows[41]["link_id"]
    elif fault == "changed":
        rows[42]["program_id"] += 1
    elif fault == "regressed":
        previous[42]["kernel_probe_missed"] = 1
    elif fault == "kind":
        del rows[42]["kind"]
    with pytest.raises(ValueError):
        gsp.links(rows, previous, mode=encoding)


def test_control_copy_duplicate_receipts_nonzero_Credit_quota_unchanged(
    h, obs, submit, monkeypatch
):
    monkeypatch.setattr(prior, "history", history)
    prior.test_out_of_order_chunk_head_concurrent_duplicates_immutable_receipts_no_accounting(
        h,
        obs,
        submit,
    )


def test_control_copy_lost_ACK_keyless_restart_same_original_archive(h, obs, tmp_path, monkeypatch):
    monkeypatch.setattr(prior, "history", history)
    prior.test_lost_fragment_HTTP_ACK_unsigned_outbox_restart_and_archive_replay_exact_native_signature(
        h,
        obs,
        tmp_path,
    )


def test_control_copy_partial_ACK_current_revocation(h, obs, monkeypatch):
    monkeypatch.setattr(prior, "history", history)
    prior.test_partial_chunk_ACK_does_not_close_or_supply_Raw_and_revocation_stops_next_chunk(
        h,
        obs,
    )


@pytest.mark.parametrize("fault", ["missing", "reorder", "early-end"])
def test_original_control_copy_Gap_receipt_is_immutable(h, obs, monkeypatch, fault):
    monkeypatch.setattr(prior, "history", history)
    prior.test_valid_outer_signatures_do_not_hide_invalid_chunk_prefix_or_rewrite_old_ACK(
        h,
        obs,
        fault,
    )
