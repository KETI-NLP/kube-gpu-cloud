"""LOCAL synthetic close bytes in same original S1, never physical authority."""

# ruff: noqa: F401,F811

import pytest
import test_policy_copy_s1 as policy
from gpu_platform_agent import rm_history_actor_port as actor
from gpu_platform_agent import runtime_rm_history_capture as m
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected
from test_control_queue_s1 import (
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
    test_context_ambiguous_commit_same_Raw_no_rearm,
    test_context_current_CAS_and_fork_boundaries,
)
from test_rm_close_span_decode import material
from test_runtime_rm_history_capture import assert_same_retained_retry, start

pytestmark = pytest.mark.parametrize("installed", [False, policy.V2], indirect=True)


@pytest.fixture
def sensor(installed, monkeypatch):
    _, events, control, capture = policy.sensor.__wrapped__(installed, monkeypatch)
    monkeypatch.setattr(policy, "material", material)
    coverage = policy.coverage
    monkeypatch.setattr(policy, "coverage", lambda _: coverage(m.contract.CLOSE_SPAN_MODE))
    trace = m._CopyPolicyCapture
    monkeypatch.setattr(m, "_CloseSpanCapture", trace)
    monkeypatch.setattr(actor, "_CloseSpanCapture", trace)
    value = m.OriginalRMHistoryCapture(capture, profile=m.CLOSE_SPAN_PROFILE)
    capture.rm_history = capture.rm_history_pin = value
    append = capture.authority.journal.append

    def committed(kind, *args):
        result = append(kind, *args)
        control["entry"] = value.recorder._entry(value.MODE)
        return result

    monkeypatch.setattr(capture.authority.journal, "append", committed)
    return value, events, control, capture


def test_same_original_Raw_COMMIT_precedes_close_interpretation_and_retry(sensor, monkeypatch):
    s = start(sensor)
    original = m.close_span.decode
    seen = []

    def decode(*args, **kw):
        assert "raw" in s.recorder._entry(s.MODE)
        result = original(*args, **kw)
        seen.append(result)
        return result

    monkeypatch.setattr(m.close_span, "decode", decode)
    raw = s.retain(expected_head=s.recorder.journal.state()["head"])
    assert len(s.last_close_spans.spans) == 2 and len(s.last_control_queue.unbound_events) == 574
    assert s.last_close_spans.original is s.last_control_queue
    assert (
        not s.last_close_spans.physical_authority
        and not s.last_close_spans.firmware_completion_verified
    )
    assert_same_retained_retry(sensor, raw)
    assert len(seen) == 1 and seen[0] is s.last_close_spans
    s.close(reason="Planned", expected_head=s.recorder.journal.state()["head"])


def test_Gap_remains_immutable_after_interpretation_recovers(sensor, monkeypatch):
    s = start(sensor)
    original = m.close_span.decode

    def reject(*args, **kw):
        raise ValueError("TEST close decoder rejected")

    monkeypatch.setattr(m.close_span, "decode", reject)
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    entry = s.recorder._entry(s.MODE)
    assert entry["end"]["reason"] == "Gap" and entry["cleanup"]["resources_closed"]
    monkeypatch.setattr(m.close_span, "decode", original)
    assert original(
        dict(
            mode=s.MODE,
            frames=m.contract.decode_frames(s.MODE, entry["raw"]["frames"]),
            status=entry["raw"]["status"],
        ),
        s.scope,
        current=lambda: s.scope,
    ).spans
    before = list(sensor[1])
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    assert sensor[1] == before and entry == s.recorder._entry(s.MODE)
