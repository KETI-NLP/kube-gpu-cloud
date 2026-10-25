"""LOCAL original S1/CAS/holder failure/restart; synthetic GPU, no authority."""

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
from test_rm_root_free_decode import material
from test_runtime_rm_history_capture import start

pytestmark = pytest.mark.parametrize("installed", [False, policy.V2], indirect=True)


@pytest.fixture
def sensor(installed, monkeypatch):
    _, events, control, capture = policy.sensor.__wrapped__(installed, monkeypatch)
    monkeypatch.setattr(policy, "material", material)
    coverage = policy.coverage
    monkeypatch.setattr(policy, "coverage", lambda _: coverage(m.contract.ROOT_FREE_MODE))
    trace = m._CopyPolicyCapture
    monkeypatch.setattr(m, "_RootFreeCapture", trace)
    monkeypatch.setattr(actor, "_RootFreeCapture", trace)
    value = m.OriginalRMHistoryCapture(capture, profile=m.ROOT_FREE_PROFILE)
    capture.rm_history = capture.rm_history_pin = value
    append = capture.authority.journal.append

    def committed(kind, *args):
        result = append(kind, *args)
        control["entry"] = value.recorder._entry(value.MODE)
        return result

    monkeypatch.setattr(capture.authority.journal, "append", committed)
    return value, events, control, capture


def test_Root_Free_decodes_only_same_original_COMMIT_with_real_dispatch_current(
    sensor, monkeypatch
):
    s = start(sensor)
    original = m.root_free.decode
    seen = []

    def decode(raw, scope, *, current):
        assert "raw" in s.recorder._entry(s.MODE)
        assert current.__self__ is s
        assert current.__func__ is m.OriginalRMHistoryCapture._dispatch_scope
        assert current() == scope == s.scope
        value = original(raw, scope, current=current)
        seen.append(value)
        return value

    monkeypatch.setattr(m.root_free, "decode", decode)
    raw = s.retain(expected_head=s.recorder.journal.state()["head"])
    assert s.last_root_free.copies[1].expected_consumer_observed
    root = s.last_root_free.roots[0]
    assert root.lineage is not None
    assert (
        root.lineage.invoking_task_generation
        == s.last_client_context.roots[0].invoking_task_generation
    )
    assert root.lineage.source.private_generation == root.source_private_generation
    close = root.lineage.source.outer_close
    assert any(close is span for span in s.last_root_free.outer_spans)
    assert any(close.original_file is file for file in s.last_client_context.original.files)
    assert not root.lineage.physical_authority
    assert root.matched_responses[0] is s.last_root_free.copies[1]
    assert root.successful_consumed_response_observed
    assert not root.firmware_completion_verified and not root.physical_authority
    assert "typed-firmware-root-free-response-unresolved" in root.unresolved
    assert s.last_root_free.original is s.last_client_context and s.last_user_task_view is None
    assert (
        not s.last_root_free.physical_authority
        and not s.last_root_free.original_source_authenticated
    )
    prior = list(sensor[1])
    original_views = s._decoded_views()
    original_head = s.recorder.journal.state()["head"]
    assert s.retain(expected_head="0" * 64) == raw and sensor[1] == prior
    # Committed Raw replay keeps the FIRST graph, not an equal new decode.
    assert len(seen) == 1 and s.last_root_free is seen[0]
    assert s.recorder.journal.state()["head"] == original_head
    assert all(
        name == old_name and view is old_view
        for (name, view), (old_name, old_view) in zip(
            s._decoded_views(), original_views, strict=True
        )
    )
    s.close(reason="Planned", expected_head=s.recorder.journal.state()["head"])


def test_Root_Free_decoder_failure_cannot_erase_or_reinterpret_original_Gap(sensor, monkeypatch):
    s = start(sensor)
    original = m.root_free.decode

    def reject(*args, **kw):
        raise ValueError("TEST interpretation rejected")

    monkeypatch.setattr(m.root_free, "decode", reject)
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    entry = s.recorder._entry(s.MODE)
    assert entry["end"]["reason"] == "Gap" and entry["cleanup"]["resources_closed"]
    before = list(sensor[1])
    monkeypatch.setattr(m.root_free, "decode", original)
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    assert s.recorder._entry(s.MODE) == entry and sensor[1] == before
