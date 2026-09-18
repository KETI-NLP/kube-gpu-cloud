"""Cross-observe CRI, PodResources, NVIDIA and PID identity inside one bounded time window."""

import time
from pathlib import Path

from gpu_platform_evidence import device_observation as contract
from gpu_platform_evidence.node_observation import require

from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.kubernetes_http import KubernetesError


def failed(code):
    return {
        "error": code,
        **dict.fromkeys(
            "runtime podresources_before podresources_after gpu_before gpu_after".split()
        ),
    }


def collect(
    binding,
    identity,
    runtime,
    resources,
    gpu,
    *,
    boot=lambda: Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
    clock=time.time_ns,
    monotonic=time.monotonic,
):
    contract.scope(binding)
    start, timer = clock(), monotonic()
    target = binding["runtime"]
    try:
        node = {"error": None, "boot_before": boot(), "before": identity.snapshot(target)}
        raw = {
            "error": None,
            "runtime": node,
            "podresources_before": resources.snapshot(),
            "gpu_before": gpu.snapshot(),
        }
        node["runtime"] = runtime.version()
        node["containers"] = runtime.containers(target)
        node["statuses"] = [runtime.status(c["id"]) for c in node["containers"]]
        raw["podresources_after"], raw["gpu_after"] = resources.snapshot(), gpu.snapshot()
        node["after"], node["boot_after"] = identity.snapshot(target), boot()
        contract.derive(binding, raw)
        if monotonic() - timer > 30:
            raw = failed("ObservationTooSlow")
    except (OSError, TimeoutError, KubernetesError):
        raw = failed("SourceUnavailable")
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError, ProtocolError):
        raw = failed("SourceInvalid")
    end = clock()
    require(0 < start <= end < 2**63)
    if end - start > 30 * 10**9 and raw["error"] is None:
        raw = failed("ObservationTooSlow")
    return start, end, raw
