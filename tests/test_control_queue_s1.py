"""LOCAL same S1/actor with synthetic GSP interval bytes, never GPU authority."""

# ruff: noqa: F401,F811

import pytest
import test_policy_copy_s1 as policy
import test_unix_registration_s1 as prior
from gpu_platform_agent import rm_history_actor_port as actor
from gpu_platform_agent import runtime_rm_history_capture as m
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected
from test_compact_control_queue_decode import material as compact_material
from test_policy_copy_s1 import (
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
from test_rm_control_queue_decode import material
from test_runtime_rm_history_capture import assert_same_retained_retry, start

pytestmark = pytest.mark.parametrize("installed", [False, policy.V2], indirect=True)


@pytest.fixture(params=[False, True], ids=["v1", "v2"])
def compact(request):
    return request.param


@pytest.fixture
def sensor(installed, monkeypatch, compact):
    _, events, control, capture = policy.sensor.__wrapped__(installed, monkeypatch)
    selected = (
        (lambda scope: compact_material(scope, obligations=((1, 1),) * 574))
        if compact
        else material
    )
    monkeypatch.setattr(policy, "material", selected)
    trace = m._CopyPolicyCapture
    # The fake trace's existing mode is selected at its factory call only.
    coverage = policy.coverage
    mode = m.contract.CONTROL_QUEUE_COMPACT_MODE if compact else m.contract.CONTROL_QUEUE_MODE
    monkeypatch.setattr(policy, "coverage", lambda _: coverage(mode))
    factory = "_CompactControlQueueCapture" if compact else "_ControlQueueCapture"
    monkeypatch.setattr(m, factory, trace)
    monkeypatch.setattr(actor, factory, trace)
    profile = m.CONTROL_QUEUE_COMPACT_PROFILE if compact else m.CONTROL_QUEUE_PROFILE
    value = m.OriginalRMHistoryCapture(capture, profile=profile)
    capture.rm_history = capture.rm_history_pin = value
    append = capture.authority.journal.append

    def committed(kind, *args):
        result = append(kind, *args)
        control["entry"] = value.recorder._entry(value.MODE)
        return result

    monkeypatch.setattr(capture.authority.journal, "append", committed)
    return value, events, control, capture


def test_original_context_COMMIT_before_decode_and_same_Raw_retry(sensor, monkeypatch):
    s = start(sensor)
    original = m.control_queue.decode
    seen = []

    def decode(*args, **kwargs):
        assert "raw" in s.recorder._entry(s.MODE)
        result = original(*args, **kwargs)
        seen.append(result)
        return result

    monkeypatch.setattr(m.control_queue, "decode", decode)
    value = s.retain(expected_head=s.recorder.journal.state()["head"])
    assert len(s.last_client_context.roots) == 1 and s.last_user_task_view is None
    assert s.last_unix_files is s.last_client_context.original
    assert s.last_control_queue.original.copies[0].control_status == 0
    assert len(s.last_control_queue.expected_responses) == 1
    assert not s.last_policy_copy.policy_history.core_controls
    assert not s.last_client_context.complete_Unix_FD_lifetime
    assert_same_retained_retry(sensor, value)
    assert len(seen) == 1 and seen[0] is s.last_control_queue
    s.close(reason="Planned", expected_head=s.recorder.journal.state()["head"])


def test_original_context_Gap_cannot_be_reopened_by_fixed_decoder(sensor, monkeypatch):
    s = start(sensor)
    original = m.control_queue.decode

    def rejected(*a, **kw):
        raise ValueError("TEST generation interpretation")

    monkeypatch.setattr(m.control_queue, "decode", rejected)
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    entry = s.recorder._entry(s.MODE)
    assert entry["end"]["reason"] == "Gap" and entry["cleanup"]["resources_closed"]
    monkeypatch.setattr(m.control_queue, "decode", original)
    assert original(
        dict(
            mode=s.MODE,
            frames=m.contract.decode_frames(s.MODE, entry["raw"]["frames"]),
            status=entry["raw"]["status"],
        ),
        s.scope,
        current=lambda: s.scope,
    ).original.original.roots
    before = list(sensor[1])
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    assert before == sensor[1] and entry == s.recorder._entry(s.MODE)


@pytest.mark.parametrize("failure", ["CAS", "revoked", "fork"])
def test_context_current_CAS_and_fork_boundaries(sensor, monkeypatch, failure):
    prior.test_registration_existing_current_CAS_and_fork_boundaries(sensor, monkeypatch, failure)


@pytest.mark.parametrize("phase", ["GSPDiagnosticRead", "GSPDiagnosticRaw"])
@pytest.mark.parametrize("committed", [False, True])
def test_context_ambiguous_commit_same_Raw_no_rearm(sensor, monkeypatch, phase, committed):
    prior.test_registration_ambiguous_commit_same_Raw_no_rearm_or_resample(
        sensor,
        monkeypatch,
        phase,
        committed,
    )
