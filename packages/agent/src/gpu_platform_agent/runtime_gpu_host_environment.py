"""Explicit trusted host entry envelope; OS preparation is NEVER GPU authority.

Reuse the original cgroup-view custody/restore primitive. No namespace discovery,
mount, credential copy, callback provider, new S1 or new accounting path.
"""

import json

from gpu_platform_evidence import canonical
from gpu_platform_evidence.node_observation import shape

from gpu_platform_agent.runtime_cgroup_view import OriginalCgroupView, OriginalCgroupViewPolicy
from gpu_platform_agent.runtime_gpu_host_plan import check

PROFILE = "gpu-platform-original-gpu-host-environment/v1"


def inputs(value):
    from gpu_platform_agent.runtime_gpu_host_runtime import (
        BOOTSTRAP_STARTUP_PROFILE,
        _startup_inputs,
    )

    value = json.loads(canonical(value))
    shape(value, "profile startup cgroup_view")
    check(value["profile"] == PROFILE)
    startup, options = _startup_inputs(value["startup"])
    check(startup.get("profile") == BOOTSTRAP_STARTUP_PROFILE)
    declared = startup["journal"]["host_bootstrap"]
    scope = value["cgroup_view"]
    shape(scope, "boot_id manager_sha256 namespace")
    check(type(scope["namespace"]) is list and len(scope["namespace"]) == 2)
    policy = OriginalCgroupViewPolicy(
        scope["boot_id"], scope["manager_sha256"], tuple(scope["namespace"])
    )
    check(policy.boot_id == declared["target"]["boot_id"])
    check(policy.manager_sha256 == startup["manager"]["manager_sha256"])
    return startup, options, policy


def enter(startup, policy, *, admission, transport_handoff=None):
    """Before any writable S1/manager/workers; Owned cleanup needs no token."""
    check(type(policy) is OriginalCgroupViewPolicy and type(admission) is bool)
    check(admission or transport_handoff is None)
    if admission:
        from gpu_platform_agent.runtime_gpu_host_bootstrap import OriginalGPUNodeBootstrap

        # Fresh subject/access/UID/boot BEFORE the namespace effect. Startup
        # constructs its own retained concrete port and rechecks AFTER entry.
        kwargs = (
            dict(transport_handoff=transport_handoff, transport_entry_only=True)
            if transport_handoff is not None
            else {}
        )
        OriginalGPUNodeBootstrap(
            startup["journal"]["host_bootstrap"], startup["bootstrap_credentials"], **kwargs
        )
    view = OriginalCgroupView(policy)
    view.__enter__()
    return view
