import json
from pathlib import Path

import pytest
from gpu_platform_evidence.dra_claim import verify_interval, verify_prepared


@pytest.fixture
def original():
    return json.loads((Path(__file__).parent / "fixtures/dra/driver-v0.5.1.json").read_text())


def verify(v):
    return verify_interval(v["checkpoint"], v["identity"], v["publicKey"])


def test_upstream_driver_pair_preserves_ns(original):
    assert (
        verify(original)
        == verify(original)
        == {
            "preparedAt": "2023-11-14T22:13:20.987654321Z",
            "unpreparedAt": "2023-11-14T22:13:23.333333231Z",
            "durationNs": 2345678910,
        }
    )


@pytest.mark.parametrize(
    "change", ["current", "boot", "pod", "key", "reused", "open-only", "swapped"]
)
def test_incomplete_or_different_driver_session(original, change):
    cp, expected = original["checkpoint"], original["identity"]
    history = cp["gpuPlatformClaimLifecycles"][expected["claimUID"]]
    if change == "current":
        cp["v2"]["preparedClaims"] = {expected["claimUID"]: {}}
    elif change == "boot":
        cp["v2"]["nodeBootID"] = expected["podUID"]
    elif change == "pod":
        expected["podUID"] = expected["bootID"]
    elif change == "key":
        original["publicKey"] = "41" * 32
    elif change == "reused":
        history["reused"] = True
    elif change == "open-only":
        del history["unprepared"]
    else:
        history["unprepared"] = history["prepared"]
    with pytest.raises(ValueError):
        verify(original)


def test_pin_original_before_workload_and_at_return(original):
    args = original["identity"], original["publicKey"]
    opening = verify_prepared(original["opened"], *args)
    assert verify_prepared(original["opened"], *args) == opening
    assert (
        verify_interval(
            original["checkpoint"], *args, prepared_signature_sha=opening["preparedSignatureSHA"]
        )["preparedAt"]
        == opening["preparedAt"]
    )
    with pytest.raises(ValueError, match="ObservedOpeningChanged"):
        verify_interval(original["checkpoint"], *args, prepared_signature_sha="00" * 32)


@pytest.mark.parametrize(
    "change", ["terminal", "partial", "pod", "gpu", "result", "signature", "sharing"]
)
def test_open_requires_the_current_signed_exclusive_allocation(original, change):
    cp, identity = original["opened"], original["identity"]
    claim = identity["claimUID"]
    pc = cp["v2"]["preparedClaims"][claim]
    if change == "terminal":
        cp = original["checkpoint"]
    elif change == "partial":
        pc["checkpointState"] = "PrepareStarted"
    elif change == "pod":
        pc["status"]["reservedFor"][0]["uid"] = identity["bootID"]
    elif change == "gpu":
        pc["preparedDevices"][0]["devices"][0]["gpu"]["info"]["uuid"] = "GPU-" + identity["bootID"]
    elif change == "result":
        pc["status"]["allocation"]["devices"]["results"][0]["device"] = "gpu-unknown"
    elif change == "sharing":
        pc["preparedDevices"][0]["configState"]["timeSliceApplied"] = True
    else:
        cp["gpuPlatformClaimLifecycles"][claim]["prepared"]["signature"] = "A" * 86 + "=="
    with pytest.raises(ValueError):
        verify_prepared(cp, identity, original["publicKey"])


def test_capture_retains_opening_and_requires_it_after_restart(original, tmp_path):
    from concurrent.futures import ThreadPoolExecutor

    from gpu_platform_agent.dra_checkpoint_capture import capture

    args = tmp_path, original["identity"], original["publicKey"]
    with pytest.raises(FileNotFoundError):
        capture(*args, "unprepared", original["checkpoint"])
    with ThreadPoolExecutor(max_workers=4) as pool:
        copies = list(pool.map(lambda _: capture(*args, "prepared", original["opened"]), range(8)))
    assert copies == [capture(*args, "prepared")] * 8
    closed = capture(*args, "unprepared", original["checkpoint"])
    assert closed["events"]["prepared"] == copies[0]["events"]["prepared"]
    assert closed == capture(*args, "unprepared")
    with pytest.raises(ValueError):
        capture(tmp_path, original["identity"], "23" * 32, "prepared")
    with pytest.raises(ValueError):
        capture(*args, "prepared", original["checkpoint"])


def test_explicit_checkpoint_cannot_be_interpreted_as_replay(tmp_path):
    from gpu_platform_agent.dra_checkpoint_capture import read_input

    candidate = tmp_path / "checkpoint.json"
    candidate.write_text("null")
    with pytest.raises(ValueError, match="DRAInputObjectRequired"):
        read_input(candidate, 4096)
