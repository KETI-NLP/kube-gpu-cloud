import copy

import pytest
import test_runtime_rm_resource_graph as original
from gpu_platform_agent import runtime_rm_resource_graph as producer
from gpu_platform_agent import runtime_rm_resource_report as m
from gpu_platform_evidence import runtime_rm_resource_graph as wire


def graph():
    item = producer.RMResourceGraphTrace(lambda: None, 77, 4)
    item.started = True
    system, state = original.reader("rm_system_pages")
    state.rows[1][0] = 0xA000
    state.master = {0xA000: 19}
    contiguous, _ = original.reader("rm_system_pages")
    contiguous.__class__ = producer._Contiguous
    dma, dstate = original.reader("rm_dma")
    imported, _ = original.reader("rm_dmabuf_import")
    item.traces = [system, contiguous, dma, imported]
    item.trace_pins = tuple(item.traces)
    for index, trace in enumerate(item.traces):
        rows = [dict(link_id=index * 4 + n, program_id=index * 4 + n) for n in range(4)]
        trace.baseline_coverage = rows
        trace.coverage = lambda rows=rows: rows
    return item, dstate


def test_renderer_matches_current_producer_exactly_without_third_history_read():
    item, _ = graph()
    snapshots = [trace._history() for trace in item.traces]
    assert m.assemble(snapshots) == item.sample()


def test_shared_single_page_can_close_two_mapping_edges_and_still_has_no_authority():
    item, state = graph()
    state.raw[1:6] = [2] * 5
    state.count = 2
    state.rows[2] = [0x6001, 33, 27, 0x8000, 4, 0xA000, 17, 1, 0]
    state.master[0x6001] = 35
    item.traces[2]._next_key = lambda previous: next(
        (key for key in sorted(state.master) if previous is None or key > previous), None
    )
    report = m.assemble([trace._history() for trace in item.traces])
    assert report == item.sample()
    assert report["positive_unmap_and_same_generation_page_free"] == 2
    assert report["resources"][0]["positive_free_returns"] == 1
    assert not report["whole_GPU_or_fence_or_accounting_or_execution_authority"]


def test_unresolved_input_cannot_join_a_page_seen_later_at_same_address():
    item, state = graph()
    state.rows[1][6:8] = [0, 0]
    report = m.assemble([trace._history() for trace in item.traces])
    assert report == item.sample()
    assert report["unresolved_or_preexisting_DMA_inputs"] == 1
    assert report["prospective_page_DMA_edges"] == 0


@pytest.mark.parametrize(
    "fault", ["missing-generation", "wrong-address", "wrong-kind", "positive-flag", "counter"]
)
def test_renderer_never_turns_inconsistent_private_data_into_a_positive_wire(fault):
    item, _ = graph()
    snapshots = copy.deepcopy([trace._history() for trace in item.traces])
    if fault == "positive-flag":
        snapshots[0][0]["physical_release_verified"] = True
    elif fault == "counter":
        snapshots[0][0]["captured_blocks"] = 2
    else:
        row = list(snapshots[2][1][1])
        if fault == "missing-generation":
            row[6] = 33
        elif fault == "wrong-address":
            row[5] = 0xA001
        else:
            row[7] = 3
        snapshots[2][1][1] = tuple(row)
    with pytest.raises(ValueError):
        m.assemble(snapshots)


def test_private_identity_bytes_do_not_escape_renderer_output():
    item, _ = graph()
    report = m.assemble([trace._history() for trace in item.traces])
    wire.validate(report)
    assert "pointer" not in str(report) and "0xA000" not in str(report)
    assert 0xA000 not in report.values()
