"""Five original map ports: live/RO parity and races, not actual kernel evidence."""

from copy import deepcopy
from types import SimpleNamespace

import pytest
import test_runtime_resource_pin_reader as prior
import test_runtime_rm_imported_sgt as sgt
import test_runtime_rm_resource_graph as resources
from gpu_platform_agent import runtime_rm_imported_resource_graph as native
from gpu_platform_evidence import runtime_rm_imported_resource_graph as wire


def graph():
    traces, states = [], []
    for mode in wire.MODES:
        trace, state = sgt.reader() if mode == "rm_imported_sgt" else resources.reader(mode)
        traces.append(trace)
        states.append(state)
    for state in states[:2]:
        state.rows.clear()
        state.master.clear()
        state.count = 0
        state.raw = [0] * 8
    traces[2].registered = SimpleNamespace()
    states[2].rows[1][5:8] = [0xA000, 17, 3]
    states[3].rows[1][0] = 0xB000
    states[3].master = {0xB000: 19}
    states[4].rows[1][0] = 0xA000
    states[4].master = {0xA000: 19}
    states[4].rows[1][5:8] = [0xB000, 17, 3]
    item = native.RMImportedResourceGraphTrace(lambda: None, 77, 4)
    item.started, item.traces, item.trace_pins = True, traces, tuple(traces)
    for index, trace in enumerate(traces):
        rows = [dict(link_id=index * 4 + n, program_id=index * 4 + n) for n in range(4)]
        trace.baseline_coverage = rows
        trace.coverage = lambda rows=rows: rows
    return item, states


def test_original_five_scope_live_and_guarded_RO_bytes_match_without_authority():
    item, _ = graph()
    reader, _, _, actions = prior.retained(item, imported=True)
    report = reader._resource_snapshot()
    assert report == item.sample()
    assert report["positive_complete_import_SGT_DMA_chains"] == 1
    assert all(report[k] is False for k in wire.FALSE.split())
    assert actions[0] == actions[-1] == "full-current"
    assert actions.count("current-authority") > actions.count("read-element")


@pytest.mark.parametrize("fault", ["revoked", "after-read", "object", "corrupt"])
def test_V5_current_or_original_object_loss_during_RO_cannot_return_success(fault):
    item, _ = graph()
    reader, _, control, _ = prior.retained(item, imported=True)
    control["fault"] = fault
    with pytest.raises(ValueError):
        reader._resource_snapshot()


@pytest.mark.parametrize("scope", [2, 3, 4])
def test_private_creator_or_edge_change_between_whole_snapshots_rejects(scope):
    item, _ = graph()
    reader, _, _, _ = prior.retained(item, imported=True)
    original = reader.owner._read_state
    count = []

    def state(fd, size, **kw):
        row = original(fd, size, **kw)
        count.append(fd)
        if len(count) == 10:
            trace = item.traces[scope]
            read = trace._read

            def changed(fd, key, words):
                value = read(fd, key, words)
                if words == 9:
                    # Valid-looking counters are not stable private identity.
                    value = (*value[:3], value[3] + 1, *value[4:])
                return value

            trace._read = changed
        return row

    reader.owner._read_state = state
    with pytest.raises(ValueError):
        reader._resource_snapshot()


@pytest.mark.parametrize("fault", ["history", "coverage", "port", "scope"])
def test_V5_whole_graph_failure_is_sticky_without_rearm_or_owned_port_replacement(fault):
    item, _ = graph()
    original = tuple(item.traces)
    if fault == "history":
        previous = item.traces[4]._history()
        changed = deepcopy(previous)
        changed[1][1] = (*previous[1][1][:3], previous[1][1][3] + 1, *previous[1][1][4:])
        count = []

        def history():
            count.append(1)
            return previous if len(count) == 1 else changed

        item.traces[4]._history = history
    elif fault == "coverage":
        item.traces[4].coverage = lambda: []
    elif fault == "port":
        item.traces[4] = item.traces[3]
    else:
        item.level = 3
    with pytest.raises(ValueError):
        item.sample()
    assert item.failed and not item.closed and item.trace_pins == original
    with pytest.raises(ValueError):
        item.sample()


def test_many_DMA_edges_share_one_original_SGT_without_equal_count_authority():
    item, states = graph()
    state = states[2]
    state.raw[1:6], state.count = [2] * 5, 2
    state.rows[2] = [0x6001, 33, 27, 0x8000, 4, 0xA000, 17, 3, 0]
    state.master[0x6001] = 35
    item.traces[2]._next_key = lambda previous: next(
        (key for key in sorted(state.master) if previous is None or key > previous), None
    )
    report = item.sample()
    assert report["positive_complete_import_SGT_DMA_chains"] == 2
    assert report["resources"][4]["positive_free_returns"] == 1
    reader, _, _, _ = prior.retained(item, imported=True)
    assert reader._resource_snapshot() == report
    assert not report["settlement_authorized"]
