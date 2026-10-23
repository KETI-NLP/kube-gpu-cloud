"""LOCAL S1/actor/current and exact new Raw; kernel/GPU ports are TEST."""

# ruff: noqa: F401,F811
import pytest
import test_policy_copy_s1 as policy
import test_runtime_rm_history_capture as prior
from gpu_platform_agent import rm_history_actor_port as actor
from gpu_platform_agent import runtime_rm_history_capture as m
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected
from test_joint_history_transport import coverage
from test_rm_vma_custody_decode import material
from test_root_free_s1 import (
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
from test_root_free_s1 import (
    sensor as parent_sensor,
)
from test_runtime_rm_history_capture import start

pytestmark = pytest.mark.parametrize("installed", [False, policy.V2], indirect=True)


@pytest.fixture
def sensor(installed, monkeypatch):
    _, events, control, capture = parent_sensor.__wrapped__(installed, monkeypatch)
    monkeypatch.setattr(policy, "material", material)
    monkeypatch.setattr(policy, "coverage", lambda _: coverage(m.contract.VMA_CUSTODY_MODE))
    trace = m._RootFreeCapture
    monkeypatch.setattr(m, "_VMACapture", trace)
    monkeypatch.setattr(actor, "_VMACapture", trace)
    value = m.OriginalRMHistoryCapture(capture, profile=m.VMA_CUSTODY_PROFILE)
    capture.rm_history = capture.rm_history_pin = value
    append = capture.authority.journal.append

    def committed(kind, *args):
        result = append(kind, *args)
        control["entry"] = value.recorder._entry(value.MODE)
        return result

    monkeypatch.setattr(capture.authority.journal, "append", committed)
    return value, events, control, capture


def test_new_tables_decoded_only_after_original_COMMIT_no_resample_on_retry(sensor, monkeypatch):
    s = start(sensor)
    decode = m.vma_custody.decode
    seen = []

    def decoded(raw, scope, *, current):
        assert "raw" in s.recorder._entry(s.MODE)
        assert current.__self__ is s and current() == s.scope == scope
        value = decode(raw, scope, current=current)
        seen.append(value)
        return value

    monkeypatch.setattr(m.vma_custody, "decode", decoded)
    raw = s.retain(expected_head=s.recorder.journal.state()["head"])
    assert s.last_vma_custody is seen[-1] and s.last_vma_custody.original is s.last_root_free
    assert s.last_vma_custody.mmaps.files is s.last_unix_files.files
    assert s.last_user_task_view is None and not s.last_vma_custody.physical_authority
    before = list(sensor[1])
    assert s.retain(expected_head="0" * 64) == raw and sensor[1] == before
    s.close(reason="Planned", expected_head=s.recorder.journal.state()["head"])


@pytest.mark.parametrize("committed", [False, True])
def test_Raw_response_loss_keeps_exact_original_bytes_and_never_rearms(
    sensor, monkeypatch, committed
):
    prior.test_commit_uncertainty_never_reinstalls_rearms_reseals_or_resamples(
        sensor, monkeypatch, "GSPDiagnosticRaw", committed
    )


def test_revocation_after_read_keeps_new_Raw_and_original_ScopeLost(sensor, monkeypatch):
    prior.test_revocation_after_read_keeps_original_Raw_ScopeLost_and_owned_cleanup(
        sensor, monkeypatch
    )


def test_stale_CAS_never_consumes_new_read_or_seal(sensor):
    prior.test_stale_CAS_cannot_consume_Read_seal_or_close_live_history(sensor)


def test_decoder_failure_keeps_original_Raw_Gap_and_cannot_reopen(sensor, monkeypatch):
    s = start(sensor)

    def fail(*a, **kw):
        raise ValueError("TEST VMA decode")

    monkeypatch.setattr(m.vma_custody, "decode", fail)
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    entry = s.recorder._entry(s.MODE)
    assert (
        "raw" in entry and entry["end"]["reason"] == "Gap" and entry["cleanup"]["resources_closed"]
    )
    before = list(sensor[1])
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    assert sensor[1] == before
