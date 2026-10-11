"""Closed API-origin kubelet diagnostics, never currentness or CNI authority.

Normalize comparison copies ONLY. Received/canonical RPCs and full API Pod
snapshots remain unchanged in original custody and effect-time race checks.
No clock, I/O, wildcard, metadata discovery or incoming policy adoption.
"""

import re
from datetime import datetime

from gpu_platform_evidence.node_observation import require
from gpu_platform_evidence.runtime_cri_wire import (
    message,
    sandbox_opaque,
    sandbox_opaque_policy,
)

PROFILE = "gpu-platform-kubelet-api-local-annotations/v1"
LOCAL = frozenset({"kubernetes.io/config.seen", "kubernetes.io/config.source"})
RESULT = frozenset(
    {
        "cni.projectcalico.org/containerID",
        "cni.projectcalico.org/podIP",
        "cni.projectcalico.org/podIPs",
    }
)
_STAMP = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
    r"(?:\.[0-9]{1,9})?(?:Z|[+-][0-9]{2}:[0-9]{2})"
)


def policy(value):
    require(type(value) is dict and value == {"profile": PROFILE})


def runtime_annotations(value, approval, *, approved=False):
    """Only two authenticated kubelet-local keys; no CNI results in first Run."""
    policy(approval)
    require(type(value) is dict and type(approved) is bool)
    require(all(type(k) is str and type(v) is str for k, v in value.items()))
    require(not RESULT.intersection(value))
    if approved:
        require(not LOCAL.intersection(value))
    else:
        require(LOCAL <= value.keys() and value["kubernetes.io/config.source"] == "api")
        stamp = value["kubernetes.io/config.seen"]
        require(_STAMP.fullmatch(stamp) is not None)
        parsed = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        require(parsed.tzinfo is not None)
        if not stamp.endswith("Z"):
            require(int(stamp[-5:-3]) <= 23 and int(stamp[-2:]) <= 59)
    return {k: v for k, v in value.items() if k not in LOCAL}


def api_annotations(value, approval):
    """Three exact post-CNI result keys on API side only; never network inputs.

    The original full Pod snapshot is still required unchanged before/after
    validation. Runtime requests containing these keys are rejected, not erased.
    """
    policy(approval)
    require(type(value) is dict and not LOCAL.intersection(value))
    require(all(type(k) is str and type(v) is str for k, v in value.items()))
    return {k: v for k, v in value.items() if k not in RESULT}


def residue(raw, approval, *, approved=False):
    """Canonical derived opaque comparison, not a modified transport request."""
    policy(approval)
    require(type(approved) is bool)
    opaque = sandbox_opaque_policy(raw) if approved else sandbox_opaque(raw)
    request = message("RunPodSandboxRequest").FromString(opaque)
    annotations = runtime_annotations(dict(request.config.annotations), approval, approved=approved)
    request.config.annotations.clear()
    request.config.annotations.update(annotations)
    # Reuse the original empty-config canonicalization; no transport rewrite.
    return sandbox_opaque(request.SerializeToString(deterministic=True))
