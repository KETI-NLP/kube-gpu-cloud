import base64
import hashlib
import io
import json
import runpy
import subprocess
from pathlib import Path

import pytest
from gpu_platform_evidence import device_checkpoint

review = runpy.run_path(
    str(Path(__file__).resolve().parents[1] / "deploy/runtime-task-exit-review/review.py")
)
cid = "a" * 64
member = {"containerID": cid, "startedAt": "2026-12-02T23:44:33Z", "until": "2026-12-02T23:47:43Z"}
event = f'received container exit event container_id:"{cid}" id:"{cid}" pid:214 exit_status:143 exited_at:{{seconds:1796255110 nanos:675293015}}'


def line(msg, time="2026-12-03T08:45:12+09:00", level="info"):
    return f'time="{time}" level={level} msg={json.dumps(msg)}\n'.encode()


def test_main_task_and_stop_agree_across_timezones():
    stop = f'StopContainer for "{cid}" returns successfully'
    events = review["read_events"]([line(stop), line(event), line(event)], member)
    assert set(events) == {"taskExit", "stopRPC"}
    assert events["taskExit"]["exitCode"] == 143
    assert set(review["read_events"]([line(stop)], member)) == {"stopRPC"}


@pytest.mark.parametrize(
    "other",
    [
        line(event.replace(' id:"' + cid, ' id:"' + "b" * 64)),
        line("failed to handle " + event),
        line(event, level="error"),
        line(event, time="2026-12-03T08:55:00+09:00"),
        line(event.replace("1796255110", "100")),
    ],
)
def test_other_tasks_failures_or_out_of_window_do_not_count(other):
    assert review["read_events"]([other], member) == {}


def test_conflicting_main_task_exits_are_rejected():
    with pytest.raises(ValueError, match="ConflictingTaskExits"):
        review["read_events"]([line(event), line(event.replace("143", "1"))], member)


def test_only_enrolled_assignment_counts_leave_the_node():
    gpu = "GPU-a"
    other_pod = "05506cc5-8cc9-4458-98e2-e84b8ae33210"
    entry = dict(
        PodUID=other_pod,
        ContainerName="another-workload",
        ResourceName="nvidia.com/gpu",
        DeviceIDs={"0": [gpu]},
        AllocResp="dGVzdA==",
    )
    data = dict(PodDeviceEntries=[entry], RegisteredDevices={"nvidia.com/gpu": [gpu]})
    sample = dict(Data=data, Checksum=device_checkpoint.checksum(data))

    def project(v):
        return review["checkpoint_sample"](
            io.BytesIO(json.dumps(v).encode()),
            dict(podUID="f116ecac-d88b-480f-9097-8db9594e5a21", deviceUUID=gpu),
            device_checkpoint,
        )

    result = project(sample)
    assert result["registeredDevice"] and result["matchingDeviceAssignments"] == 1
    assert result["originalPodAssignments"] == 0
    assert all(
        private not in str(result) for private in (other_pod, "another-workload", "dGVzdA==")
    )
    with pytest.raises(ValueError):
        project(sample | {"Checksum": 0})


def test_only_pinned_allocate_response_can_be_archived(tmp_path):
    cert = tmp_path / "recipient.pem"
    key = tmp_path / "recipient.key"
    subprocess.run(
        [
            "openssl",
            "req",
            "-x509",
            "-newkey",
            "rsa:2048",
            "-nodes",
            "-days",
            "1",
            "-subj",
            "/CN=test",
            "-keyout",
            str(key),
            "-out",
            str(cert),
        ],
        check=True,
        capture_output=True,
    )
    pod = "f116ecac-d88b-480f-9097-8db9594e5a21"
    gpu = "GPU-a"

    def collect(raw, pinned):
        data = dict(
            PodDeviceEntries=[
                dict(
                    PodUID=pod,
                    ContainerName="engine",
                    ResourceName="nvidia.com/gpu",
                    DeviceIDs={"0": [gpu]},
                    AllocResp=base64.b64encode(raw).decode(),
                )
            ],
            RegisteredDevices={"nvidia.com/gpu": [gpu]},
        )
        wire = json.dumps(dict(Data=data, Checksum=device_checkpoint.checksum(data))).encode()
        return review["checkpoint_sample"](
            io.BytesIO(wire),
            dict(podUID=pod, deviceUUID=gpu, responseSHA256=pinned),
            device_checkpoint,
            recipient=cert,
        )

    raw = b"private allocation response"
    digest = hashlib.sha256(raw).hexdigest()
    result = collect(raw, digest)
    assert result["engineAllocateResponseSHA256"] == digest
    assert raw.decode() not in str(result)
    encrypted = base64.b64decode(result["encryptedResponseCMS"], validate=True)
    assert (
        subprocess.check_output(
            [
                "openssl",
                "cms",
                "-decrypt",
                "-binary",
                "-inform",
                "DER",
                "-recip",
                str(cert),
                "-inkey",
                str(key),
            ],
            input=encrypted,
        )
        == raw
    )
    with pytest.raises(ValueError, match="OriginalAllocateResponseChanged"):
        collect(raw, "a" * 64)
    large = b"x" * 1025
    with pytest.raises(ValueError, match="ResponseTooLargeForTerminationRecord"):
        collect(large, hashlib.sha256(large).hexdigest())


def test_runtime_window_uses_local_start_ack_and_exact_main_exit():
    prefix = f'StartContainer for "{cid}"'
    request = line(prefix, time="2026-12-02T23:44:33.000000001Z")
    ack = line(prefix + " returns successfully", time="2026-12-03T08:44:33.000000009+09:00")
    rows = review["read_events"]([request, ack, line(event)], member)
    window = review["task_runtime_window"](rows)
    assert window["maximumRuntimeNS"] - window["minimumRuntimeNS"] == 8
    assert window["taskExitNS"] == 1796255110675293015
    assert review["task_runtime_window"](review["read_events"]([ack, line(event)], member)) is None
    with pytest.raises(ValueError, match="AmbiguousContainerStart"):
        review["read_events"]([request, ack, line(prefix), line(event)], member)
    rows["startRPC"] = rows["startRequested"] | {"loggedAt": "2026-12-03T00:00:00Z"}
    assert review["task_runtime_window"](rows) is None


@pytest.mark.parametrize(
    "case,matched",
    [
        ("selected", True),
        ("different_pod", False),
        ("different_container", False),
        ("shared", False),
        ("old_assignment", False),
        ("unregistered", False),
        ("missing_response", False),
    ],
)
def test_checkpoint_identifies_only_the_selected_successor(case, matched):
    gpu = "GPU-a"
    original = "f116ecac-d88b-480f-9097-8db9594e5a21"
    selected = "05506cc5-8cc9-4458-98e2-e84b8ae33210"
    other = "51ec046d-e6dd-47bd-9bb0-80e3b0409a06"
    member = dict(
        podUID=original, deviceUUID=gpu, successor=dict(podUID=selected, container="discovery")
    )
    entry = dict(
        PodUID=selected,
        ContainerName="discovery",
        ResourceName="nvidia.com/gpu",
        DeviceIDs={"0": [gpu]},
        AllocResp="dGVzdA==",
    )
    entries = [entry]
    if case == "different_pod":
        entry["PodUID"] = other
    elif case == "different_container":
        entry["ContainerName"] = "other"
    elif case == "shared":
        entries.append(entry | {"PodUID": other})
    elif case == "old_assignment":
        entries.append(entry | {"PodUID": original, "DeviceIDs": {"0": ["GPU-b"]}})
    elif case == "missing_response":
        entry["AllocResp"] = None
    data = dict(
        PodDeviceEntries=entries,
        RegisteredDevices={"nvidia.com/gpu": [] if case == "unregistered" else [gpu]},
    )
    wire = json.dumps(dict(Data=data, Checksum=device_checkpoint.checksum(data))).encode()
    result = review["checkpoint_sample"](io.BytesIO(wire), member, device_checkpoint)
    assert result["expectedSuccessorSoleAssignment"] is matched
    assert other not in str(result) and "dGVzdA==" not in str(result)
    member["successor"]["podUID"] = original
    with pytest.raises(ValueError, match="InvalidSuccessor"):
        review["checkpoint_sample"](io.BytesIO(wire), member, device_checkpoint)
