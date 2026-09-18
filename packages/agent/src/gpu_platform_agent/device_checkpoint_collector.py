"""Bracket device/runtime sampling with UID-bearing checkpoint and kubelet version reads."""

import time
from pathlib import Path

from gpu_platform_evidence import checkpoint_observation as contract
from gpu_platform_evidence.node_observation import require

from gpu_platform_agent.device_collector import collect as collect_device
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.kubernetes_http import KubernetesError


def failed(code):
    return {
        "error": code,
        **dict.fromkeys(
            "device checkpoint_before checkpoint_after kubelet_before kubelet_after".split()
        ),
    }


def collect(
    binding,
    identity,
    runtime,
    resources,
    gpu,
    checkpoint,
    *,
    boot=lambda: Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
    clock=time.time_ns,
    monotonic=time.monotonic,
):
    contract.scope(binding)
    start, timer = clock(), monotonic()
    try:
        raw = {
            "error": None,
            "kubelet_before": identity.kubelet_version(binding["device"]["runtime"]),
            "checkpoint_before": checkpoint.snapshot(),
        }
        _, _, raw["device"] = collect_device(
            binding["device"],
            identity,
            runtime,
            resources,
            gpu,
            boot=boot,
            clock=clock,
            monotonic=monotonic,
        )
        raw["checkpoint_after"] = checkpoint.snapshot()
        raw["kubelet_after"] = identity.kubelet_version(binding["device"]["runtime"])
        if raw["device"]["error"] is not None:
            raw = failed(raw["device"]["error"])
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
