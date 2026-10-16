import copy

import pytest
from gpu_platform_evidence import runtime_rm_resource_graph as m


def row(mode, total=0, free=0):
    return dict(
        profile=m.RESOURCE,
        resource_kind=mode,
        captured_blocks=total,
        created_entries=total,
        created_returns=total,
        destroy_entries=free,
        destroy_returns=free,
        errors=0,
        pending_blocks=total - free,
        retained_generations=total,
        reused_generations=max(0, total - 1),
        positive_free_returns=free,
        **{key: False for key in m.ROW_FALSE.split()},
    )


def value(pages=1, mappings=2, freed=False, unknown=0):
    return dict(
        profile=m.PROFILE,
        resources=[
            row(
                mode,
                pages if i == 0 else mappings if i == 2 else 0,
                pages if freed and i == 0 else mappings if freed and i == 2 else 0,
            )
            for i, mode in enumerate(m.MODES)
        ],
        prospective_page_DMA_edges=mappings - unknown,
        positive_unmap_and_same_generation_page_free=mappings - unknown if freed else 0,
        unresolved_or_preexisting_DMA_inputs=unknown,
        **{key: False for key in m.FALSE.split()},
    )


@pytest.mark.parametrize("mappings", [1, 2, 16, 1024])
def test_one_shared_page_can_back_many_DMA_generations(mappings):
    report = value(mappings=mappings, freed=True)
    m.validate(report)
    assert m.tracked_drained(report)
    assert not report["whole_GPU_or_fence_or_accounting_or_execution_authority"]


def test_positive_completion_is_not_allowed_from_zero_page_frees():
    report = value(freed=True)
    report["resources"][0] = row(m.MODES[0], 1, 0)
    with pytest.raises(ValueError):
        m.validate(report)


@pytest.mark.parametrize(
    "fault",
    [
        "extra",
        "true",
        "bool",
        "negative",
        "overflow",
        "missing",
        "mode",
        "generation",
        "error",
        "pending",
        "free",
        "edge",
        "complete",
        "unknown",
    ],
)
def test_untrusted_wire_inconsistency_or_authority_claim_refused(fault):
    report = value(freed=True)
    r = report["resources"][0]
    if fault == "extra":
        report["pointer"] = 123
    elif fault == "true":
        report[m.FALSE.split()[0]] = True
    elif fault == "missing":
        report["resources"].pop()
    elif fault == "mode":
        r["resource_kind"] = "other"
    elif fault == "generation":
        r["retained_generations"] = 0
    elif fault == "error":
        r["errors"] = 1
    elif fault == "pending":
        r["pending_blocks"] = 1
    elif fault == "free":
        r["positive_free_returns"] = 0
    elif fault == "edge":
        report["prospective_page_DMA_edges"] = 3
    elif fault == "complete":
        report["positive_unmap_and_same_generation_page_free"] = 3
    elif fault == "unknown":
        report["unresolved_or_preexisting_DMA_inputs"] = 1
    else:
        r["captured_blocks"] = {"bool": True, "negative": -1, "overflow": 1025}[fault]
    with pytest.raises(ValueError):
        m.validate(report)


@pytest.mark.parametrize(
    "path",
    [
        ("resources", 0, "physical_release_verified"),
        ("resources", 1, "accounting_or_execution_authority"),
        ("resources", 2, "whole_GPU_return_verified"),
    ],
)
def test_resource_positive_is_never_accepted_as_whole_authority(path):
    report = value()
    report[path[0]][path[1]][path[2]] = True
    with pytest.raises(ValueError):
        m.validate(report)


def test_monotonic_extension_and_positive_free_without_changing_old_generation_meaning():
    before = value()
    after = value(freed=True)
    m.advances(before, after)
    assert not m.tracked_drained(before) and m.tracked_drained(after)
    with pytest.raises(ValueError):
        m.advances(after, before)


def test_unknown_can_never_be_late_reclassified_as_a_prospective_edge():
    before = value(unknown=1)
    after = value(freed=True)
    with pytest.raises(ValueError):
        m.advances(before, after)


def test_import_completion_stays_separate_from_exporter_whole_return():
    report = value(freed=True)
    report["resources"][3] = row(m.MODES[3], 1, 0)
    assert not m.tracked_drained(report)
    later = copy.deepcopy(report)
    later["resources"][3] = row(m.MODES[3], 1, 1)
    m.advances(report, later)
    assert m.tracked_drained(later)
    assert not later["exporter_peer_pool_firmware_completeness_verified"]


def test_nonempty_history_cannot_claim_zero_distinct_objects():
    report = value()
    report["resources"][0]["reused_generations"] = 1
    with pytest.raises(ValueError):
        m.validate(report)


def test_actual_production_graph_report_matches_pure_contract():

    import test_runtime_rm_resource_graph as ports
    from gpu_platform_agent import runtime_rm_resource_graph as producer

    original = producer.RMResourceGraphTrace(lambda: None, 77, 4)
    original.started = True
    system, state = ports.reader("rm_system_pages")
    state.rows[1][0] = 0xA000
    state.master = {0xA000: 19}
    contiguous, _ = ports.reader("rm_system_pages")
    contiguous.__class__ = producer._Contiguous  # explicit TEST reader, no BPF calls
    dma, _ = ports.reader("rm_dma")
    imported, _ = ports.reader("rm_dmabuf_import")
    original.traces = [system, contiguous, dma, imported]
    original.trace_pins = tuple(original.traces)
    for index, trace in enumerate(original.traces):
        rows = [dict(link_id=index * 4 + n, program_id=index * 4 + n) for n in range(4)]
        trace.baseline_coverage = rows
        trace.coverage = lambda rows=rows: rows
    result = original.sample()
    m.validate(result)
    assert m.tracked_drained(result)
    assert (
        result["prospective_page_DMA_edges"]
        == result["positive_unmap_and_same_generation_page_free"]
        == 1
    )
