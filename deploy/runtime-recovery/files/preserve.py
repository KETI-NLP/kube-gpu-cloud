"""Entry point for a one-shot Helm recovery Job, in the original host view."""

import hashlib
import json
import os
import re
import sys
from pathlib import Path

from gpu_platform_agent.runtime_kubelet_route import read_at
from gpu_platform_agent.scoped_runc import opened
from gpu_platform_evidence.node_observation import require, sha, shape, uuid

raw = sys.stdin.buffer.readline(32769)
require(len(raw) <= 32768 and raw.endswith(b"\n"))
value = json.loads(raw)
verify = "preservedEvidenceSHA" in value
closed_stream = "closedStream" in value
fence_original = "fenceOriginal" in value
probe_original = "probeOriginal" in value
interrupted = "interruptedOriginal" in value
require(sum((verify, closed_stream, fence_original, probe_original, interrupted)) <= 1)
shape(
    value,
    "node bootID prefix manifestSHA incidentID nativeAttemptID bootstrapSHA S1Head "
    + (
        "preservedEvidenceSHA"
        if verify
        else "closedStream"
        if closed_stream
        else "fenceOriginal"
        if fence_original
        else "probeOriginal"
        if probe_original
        else "interruptedOriginal"
        if interrupted
        else "holder"
    ),
)
require(os.getresuid() == os.getresgid() == (0, 0, 0))
require(Path("/etc/hostname").read_text().strip() == value["node"])
for key in ("bootID", "nativeAttemptID", "incidentID"):
    uuid(value[key])
for key in ("manifestSHA", "bootstrapSHA", "S1Head"):
    sha(value[key])
require(Path("/proc/sys/kernel/random/boot_id").read_text().strip() == value["bootID"])
require(re.fullmatch(r"/var/lib/gpu-platform/runtime-pilot-[a-f0-9]{32}", value["prefix"]))
prefix = Path(value["prefix"])
with opened(str(prefix), directory=True) as root:
    require(hashlib.sha256(read_at(root, "manifest.json")[0]).hexdigest() == value["manifestSHA"])

session = prefix / "state" / ("service-control-" + value["nativeAttemptID"].replace("-", ""))
with opened(str(session), directory=True) as directory:
    replies = [
        name for name in os.listdir(directory) if re.fullmatch(r"reply-[0-9]{5}\.json", name)
    ]
    require(0 < len(replies) <= 128)
    matches = []
    for name in replies:
        reply, _ = read_at(directory, name)
        if hashlib.sha256(reply).hexdigest() == value["bootstrapSHA"]:
            matches.append(reply)
(raw_ready,) = matches
source = sys.stdin.buffer.read(65537)
require(0 < len(source) <= 65536)
module = {}
exec(compile(source, "incident_host_session_stop.py", "exec"), module)
if interrupted:
    from gpu_platform_agent.incident_interrupted_session import finish

    spec = value["interruptedOriginal"]
    require(spec["incident_id"] == value["incidentID"] and spec["S1_head"] == value["S1Head"])
    result = finish(raw_ready, spec)
elif probe_original:
    from runpy import run_path

    from gpu_platform_evidence.incident_pre_native_closure import document

    probe = dict(value["probeOriginal"])
    plan_only = probe.pop("planOnly", False)
    require(type(plan_only) is bool)
    result = run_path("/usr/local/share/probe_original.py")["probe_original"](
        probe, document(raw_ready), raw_ready, plan_only=plan_only
    )
elif fence_original:
    from runpy import run_path

    from gpu_platform_evidence.incident_pre_native_closure import document

    result = run_path("/usr/local/share/fence_original.py")["fence_original"](
        value["fenceOriginal"], document(raw_ready), raw_ready
    )
elif closed_stream:
    from gpu_platform_agent.incident_systemd_session import (
        empty_native_root,
        observe_stream,
        route_inactive,
    )
    from gpu_platform_agent.runtime_gpu_host_runtime import _configured
    from gpu_platform_evidence import digest
    from gpu_platform_evidence.incident_pre_native_closure import document

    require(value["closedStream"] is True)
    ready = document(raw_ready)
    original, *_ = _configured(ready["originals"]["startup"], readonly=True)
    try:
        require(original.header["attempt_id"] == value["nativeAttemptID"])
        route_inactive(
            ready,
            dict(
                native_attempt_id=value["nativeAttemptID"],
                boot_id=value["bootID"],
                node_uid=original.header["node_uid"],
                cluster_uid=original.header["cluster_uid"],
            ),
        )
        empty_native_root(ready)
        proof = observe_stream(original, raw_ready)
        result = dict(
            stream_exit_verified=True,
            stream_exit_sha256=digest(proof),
            proof=proof,
            physical_release_verified=False,
            settlement_authorized=False,
        )
    finally:
        original.close()
elif verify:
    result = module["verify_archived_exit"](
        raw_ready, value["incidentID"], value["S1Head"], value["preservedEvidenceSHA"]
    )
else:
    result = module["preserve_session"](
        raw_ready, value["holder"], value["incidentID"], value["S1Head"]
    )
print(json.dumps(result))
