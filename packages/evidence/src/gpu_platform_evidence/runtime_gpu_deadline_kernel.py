"""Original managed GPU deadline kernel identity, never a return/current grant."""

import re

from gpu_platform_evidence.node_observation import require, shape
from gpu_platform_evidence.runtime_sandbox_kernel import identity, pin

PROFILE = "runtime-gpu-deadline-kernel/v1"
ANCHOR_PROFILE = "runtime-gpu-deadline-anchor/v1"


def _identity(value):
    identity(value)  # Same strict pid/birth/boot/root/cgroup/namespace field grammar.
    require(
        re.fullmatch(
            r"/system\.slice/system-gpugpu[0-9a-f]{64}\.slice/[a-zA-Z0-9_-]+\.service",
            value["anchor"]["cgroup"],
        )
        is not None
    )


def anchor_snapshot(value):
    shape(value, "profile plan_sha256 target_sha256 service_invocation anchor cgroup")
    require(value["profile"] == ANCHOR_PROFILE)
    pin(value["service_invocation"])
    _identity(value)


def snapshot(value):
    shape(
        value, "profile plan_sha256 target_sha256 service_invocation timer_invocation anchor cgroup"
    )
    require(value["profile"] == PROFILE)
    pin(value["service_invocation"])
    pin(value["timer_invocation"])
    require(value["service_invocation"] != value["timer_invocation"])
    _identity(value)
