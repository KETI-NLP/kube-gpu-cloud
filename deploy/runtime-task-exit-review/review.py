"""Project exact main-task events from the current RKE2 containerd log."""

import base64
import hashlib
import json
import os
import re
import stat
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

PREFIX = re.compile(rb'^time="([^"]+)" level=info msg=("(?:[^"\\]|\\.)*")(?: |$)')
EXIT = re.compile(
    r'(?:received container exit event|TaskExit event) +container_id:"([0-9a-f]{64})" +'
    r'id:"([0-9a-f]{64})" +pid:([0-9]+) +(?:exit_status:([0-9]+) +)?'
    r"exited_at:\{seconds:([0-9]+)(?: +nanos:([0-9]+))?\}"
)


def timestamp_ns(value):
    match = re.fullmatch(
        r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.(\d{1,9}))?(Z|[+-]\d\d:\d\d)", value
    )
    if not match:
        raise ValueError("InvalidTimestamp")
    whole = datetime.fromisoformat(match[1] + match[3])
    delta = whole - datetime(1970, 1, 1, tzinfo=UTC)
    return (delta.days * 86400 + delta.seconds) * 10**9 + int((match[2] or "").ljust(9, "0"))


def read_events(stream, member):
    cid = member["containerID"]
    if not re.fullmatch(r"[0-9a-f]{64}", cid):
        raise ValueError("InvalidContainerID")
    start = timestamp_ns(member["startedAt"])
    end = timestamp_ns(member["until"])
    if start >= end:
        raise ValueError("InvalidInterval")
    selected = {}
    for line in stream:
        if cid.encode() not in line:
            continue
        parsed = PREFIX.match(line)
        if not parsed:
            continue
        logged = timestamp_ns(parsed[1].decode())
        if not start <= logged <= end:
            continue
        message = json.loads(parsed[2])
        if message == f'StartContainer for "{cid}"':
            key = "startRequested"
            data = {}
        elif message == f'StartContainer for "{cid}" returns successfully':
            key = "startRPC"
            data = {}
        elif message == f'StopContainer for "{cid}" returns successfully':
            key = "stopRPC"
            data = {}
        else:
            event = EXIT.fullmatch(message)
            if not event or event[1] != cid or event[2] != cid:
                continue
            pid, code, seconds, nanos = (int(v or 0) for v in event.groups()[2:])
            if not (
                0 < pid
                and 0 <= code <= 255
                and 0 <= nanos < 10**9
                and start <= seconds * 10**9 + nanos <= end
            ):
                continue
            key = "taskExit"
            data = dict(pid=pid, exitCode=code, unixSeconds=seconds, nanos=nanos)
            previous = selected.get(key)
            if previous and any(previous[k] != v for k, v in data.items()):
                raise ValueError("ConflictingTaskExits")
        if key in {"startRequested", "startRPC"} and key in selected:
            if selected[key]["lineSHA256"] != hashlib.sha256(line).hexdigest():
                raise ValueError("AmbiguousContainerStart")
        selected.setdefault(
            key,
            dict(**data, loggedAt=parsed[1].decode(), lineSHA256=hashlib.sha256(line).hexdigest()),
        )
    return selected


def task_runtime_window(events):
    """Bracket the main task start within its successful CRI call, on the exit clock."""
    if not {"startRequested", "startRPC", "taskExit"} <= events.keys():
        return None
    before = timestamp_ns(events["startRequested"]["loggedAt"])
    after = timestamp_ns(events["startRPC"]["loggedAt"])
    exit_event = events["taskExit"]
    ended = exit_event["unixSeconds"] * 10**9 + exit_event["nanos"]
    if not before <= after <= ended:
        return None
    return dict(
        startRequestNS=before,
        startConfirmedNS=after,
        taskExitNS=ended,
        minimumRuntimeNS=ended - after,
        maximumRuntimeNS=ended - before,
    )


def checkpoint_sample(stream, member, decoder, *, recipient=None):
    raw = stream.read(decoder.MAX_WIRE + 1)
    encoded = decoder.encode(raw)
    inventory = decoder.project(encoded)
    resource = "nvidia.com/gpu"
    entries = [e for e in inventory["entries"] if e["resource_name"] == resource]
    response = decoder.allocation_response(
        encoded, member["podUID"], "engine", member["deviceUUID"]
    )
    response_hash = hashlib.sha256(response).hexdigest() if response is not None else None
    result = dict(
        wireSHA256=hashlib.sha256(raw).hexdigest(),
        checksumVerified=True,
        checkpointMemberAndDeviceUnassigned=decoder.unassigned(
            inventory, member["podUID"], "engine", member["deviceUUID"]
        ),
        engineAllocateResponseSHA256=response_hash,
        registeredDevice=member["deviceUUID"] in inventory["registered"].get(resource, []),
        originalPodAssignments=sum(e["pod_uid"] == member["podUID"] for e in entries),
        matchingDeviceAssignments=sum(member["deviceUUID"] in e["device_ids"] for e in entries),
        resourceAssignments=len(entries),
    )
    if "successor" in member:
        # Only compare the operator's independently identified successor. Do not
        # disclose other Pods or claim that the driver has revoked their handles.
        successor = member["successor"]
        uid, container = successor["podUID"], successor["container"]
        if (
            str(UUID(uid)) != uid
            or uid == member["podUID"]
            or not re.fullmatch(r"[a-z0-9](?:[-a-z0-9]{0,61}[a-z0-9])?", container)
        ):
            raise ValueError("InvalidSuccessor")
        result["expectedSuccessorSoleAssignment"] = (
            result["originalPodAssignments"] == 0
            and decoder.allocation_response(encoded, uid, container, member["deviceUUID"])
            is not None
        )
    if recipient is not None:
        if response is None or response_hash != member["responseSHA256"]:
            raise ValueError("OriginalAllocateResponseChanged")
        if len(response) > 1024:
            raise ValueError("ResponseTooLargeForTerminationRecord")
        ciphertext = subprocess.run(
            [
                "openssl",
                "cms",
                "-encrypt",
                "-binary",
                "-aes-256-gcm",
                "-outform",
                "DER",
                "-recip",
                str(recipient),
            ],
            input=response,
            stdout=subprocess.PIPE,
            check=True,
            timeout=5,
        ).stdout
        result["encryptedResponseCMS"] = base64.b64encode(ciphertext).decode("ascii")
    return result


def main():
    member = json.loads(os.environ["REVIEW"])
    if Path("/proc/sys/kernel/random/boot_id").read_text().strip() != member["boot"]:
        raise ValueError("BootChanged")
    result = dict(member=member, physical_return_verified=False, settlement_authorized=False)
    if os.getenv("CHECKPOINT_ONLY") != "1":
        with Path("/records/containerd.log").open("rb") as log:
            info = os.fstat(log.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
                raise ValueError("UntrustedRuntimeLog")
            if info.st_size > 128 * 1024**2:
                raise ValueError("LogSizeLimit")
            result["events"] = read_events(log, member)
            result["taskRuntimeWindow"] = task_runtime_window(result["events"])
    if "deviceUUID" in member:
        import sys

        sys.path.insert(0, "/reviewlib")
        import device_checkpoint

        with Path("/records/checkpoint").open("rb") as stream:
            result["checkpoint"] = checkpoint_sample(
                stream,
                member,
                device_checkpoint,
                recipient=Path("/reviewlib/recipient.pem")
                if os.getenv("ARCHIVE_RESPONSE") == "1"
                else None,
            )
    output = json.dumps(result)
    if len(output.encode()) > 4096:
        raise ValueError("ResultTooLargeForTerminationRecord")
    Path("/dev/termination-log").write_text(output)


if __name__ == "__main__":
    main()
