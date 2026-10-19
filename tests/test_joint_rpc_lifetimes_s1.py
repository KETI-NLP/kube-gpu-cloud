"""Actual local S1/SQLite/actor; TEST native producer, no GPU/fence authority."""

# ruff: noqa: F401, F811
import pytest
from gpu_platform_agent import runtime_rm_history_capture as m
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected
from gpu_platform_evidence.runtime_target_driver import V2
from test_runtime_gsp_raw import (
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
    setup,
    target,
)
from test_runtime_joint_history_capture import sensor, start

pytestmark = pytest.mark.parametrize("installed", [False, V2], indirect=True)


def test_replay_only_after_original_Raw_commit_and_same_retry_does_not_resample(
    sensor, monkeypatch
):
    s = start(sensor)
    replay = m.rpc_lifetimes.replay
    seen = []

    def checked(batch):
        raw = s.recorder._entry(s.MODE)["raw"]
        seen.append(raw)
        return replay(batch)

    monkeypatch.setattr(m.rpc_lifetimes, "replay", checked)
    value = s.retain(expected_head=s.recorder.journal.state()["head"])
    events = list(sensor[1])
    result = s.last_rpc_lifetimes
    assert result.unresolved and not result.observed_rpc_lifetimes_closed
    assert not result.physical_authority and not result.accounting_eligible
    assert len(s.last_diagnostic.copies) == 1  # Original raw/decode contract unchanged.
    assert s.retain(expected_head="0" * 64) == value and sensor[1] == events
    assert len(seen) == 2 and seen[0] == seen[1]
    assert s.last_rpc_lifetimes == result
    s.close(reason="Planned", expected_head=s.recorder.journal.state()["head"])


def test_interpreter_exception_keeps_committed_Raw_and_closes_own_resources(sensor, monkeypatch):
    s = start(sensor)

    def fail(batch):
        assert "raw" in s.recorder._entry(s.MODE)
        raise ValueError("TEST interpreter failure after Raw commit")

    monkeypatch.setattr(m.rpc_lifetimes, "replay", fail)
    with pytest.raises(GSPRawRejected, match="^OriginalGSPRawRejected$"):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    entry = s.recorder._entry(s.MODE)
    assert "raw" in entry and entry["end"]["reason"] == "Gap"
    assert entry["cleanup"]["resources_closed"] and s.last_rpc_lifetimes is None
    assert [event for event, _ in sensor[1]].count("sample") == 1
