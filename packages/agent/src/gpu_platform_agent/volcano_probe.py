"""Explicit template v2 diagnostic delay, inside the original allocation deadline.

Readiness is diagnostic output only: never release, billing or collective proof.
The fixed delay expires autonomously; there is no remote execution/control endpoint.
"""

from gpu_platform_agent.ddp_training import command as smoke_command

PROFILE = "ddp-volcano-fault-probe-v1"
WAIT_SECONDS = 20


def command(rank, attempt, rendezvous):
    source = smoke_command(rank, rendezvous, 0)
    gate = f"""
# A real CUDA allocation and synchronization precede the diagnostic readiness event.
probe_tensor = torch.ones(1, device="cuda")
torch.cuda.synchronize()
probe_started = time.monotonic()
probe_identity = {{"profile": {PROFILE!r}, "attempt_id": {attempt!r}, "rank": rank,
                  "pod_uid": os.environ["GPU_PLATFORM_POD_UID"], "wait_seconds": {WAIT_SECONDS}}}
print(json.dumps({{**probe_identity, "event": "GPUReady", "monotonic_seconds": probe_started,
                  "at": datetime.datetime.now(datetime.timezone.utc).isoformat()}}), flush=True)
while time.monotonic() - probe_started < {WAIT_SECONDS}:
    time.sleep(min(0.1, max(0, {WAIT_SECONDS} - (time.monotonic() - probe_started))))
print(json.dumps({{**probe_identity, "event": "CollectiveStarting",
                  "monotonic_seconds": time.monotonic(),
                  "at": datetime.datetime.now(datetime.timezone.utc).isoformat()}}), flush=True)
"""
    return source.replace(
        "dist.init_process_group(", gate + "\ndist.init_process_group(", 1
    ).replace('"profile":"ddp-smoke-v1"', f'"profile":"{PROFILE}"')
