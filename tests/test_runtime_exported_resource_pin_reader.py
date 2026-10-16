"""Six original guarded map scopes: LOCAL ports, not real hook or return proof."""

from types import SimpleNamespace

import pytest
import test_runtime_imported_resource_pin_reader as imported
import test_runtime_resource_pin_reader as prior
import test_runtime_rm_export_private as exported
from gpu_platform_agent import runtime_rm_export_private as native
from gpu_platform_agent.runtime_rm_imported_resource_graph import assemble
from gpu_platform_evidence import runtime_rm_export_private as wire


def reader():
    item, states = imported.graph()
    # Seed real TEST generations in both page scopes too, so a same-count
    # history mutation actually touches a row rather than an empty map.
    for index in range(2):
        item.traces[index], states[index] = exported.prior.reader("rm_system_pages")
    export, state = exported.reader()
    graph = SimpleNamespace(traces=[*item.traces, export])
    value, _, control, actions = prior.retained(graph, imported=True, exported=True)
    return value, graph, [*states, state], control, actions


def test_original_six_histories_twice_match_import_and_export_reports_without_authority():
    value, graph, _, _, actions = reader()
    result = value._resource_snapshot()
    expected = dict(
        RM_resources=assemble([tr._history() for tr in graph.traces[:5]]),
        RM_exports=native.report(graph.traces[5]._history()),
    )
    assert result == expected
    wire.validate(result["RM_exports"])
    assert result["RM_exports"]["positive_same_generation_private_free_returns"] == 1
    assert all(result["RM_exports"][key] is False for key in wire.FALSE.split())
    assert actions[0] == actions[-1] == "full-current"
    assert actions.count("current-authority") > actions.count("read-element")
    assert "pointer" not in str(result) and "0x6000" not in str(result)


@pytest.mark.parametrize("fault", ["revoked", "after-read", "object", "corrupt"])
def test_V6_RO_cannot_return_success_after_current_or_original_map_loss(fault):
    value, _, _, control, _ = reader()
    control["fault"] = fault
    with pytest.raises(ValueError):
        value._resource_snapshot()


@pytest.mark.parametrize("scope", range(6))
def test_V6_same_counts_do_not_hide_private_history_change_between_whole_snapshots(scope):
    value, _, states, _, _ = reader()
    raw = value.owner._read_state
    calls = []

    def changed(fd, size, **kw):
        result = raw(fd, size, **kw)
        calls.append(fd)
        if len(calls) == 12:
            # Each private scope remains internally valid with identical
            # counters/phase. Only the TWO whole snapshots expose the change.
            state = states[scope]
            pointer = state.rows[1][0]
            stamp = state.master.pop(pointer)
            state.rows[1][0] = pointer + 0x100000
            state.master[pointer + 0x100000] = stamp
        return result

    value.owner._read_state = changed
    with pytest.raises(ValueError):
        value._resource_snapshot()


def test_private_export_report_reuses_the_shared_generation_decoder_without_serializing_keys():
    value, graph, states, _, _ = reader()
    row = states[5]
    row.rows[1][7] = 1  # An import-like resource kind cannot enter private metadata.
    with pytest.raises(ValueError):
        value._resource_snapshot()
    assert graph.traces[5].MODE == "rm_exported_private"
