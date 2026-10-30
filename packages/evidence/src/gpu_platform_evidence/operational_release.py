"""Operational device ownership return, explicitly NOT physical backing proof.

These retained claims require an independently registered original producer and
central review. Validation/signature/ACK alone cannot settle or free a claim.
The four receipt digests identify the SAME allocation's immutable evidence;
their live provenance is the producer/reviewer's responsibility, not this parser.
"""

from datetime import datetime

from gpu_platform_evidence.node_observation import require, sha, shape

CAPABILITY = "operational_release"
PROFILE = "operational-release-v1"
BASIS = "exclusive-device-ownership/v1"
RECEIPTS = (
    "allocation_close_sha256",
    "runtime_end_sha256",
    "launch_fence_sha256",
    "ownership_release_sha256",
)


def evidence(value, allocation, observed_at):
    """Closed positive operational claims; no alias of physical-release-v1."""
    from gpu_platform_evidence.allocation_authority import timestamp

    shape(
        value,
        "basis released_at checked_at allocation_close_sha256 runtime_end_sha256 "
        "launch_fence_sha256 ownership_release_sha256 execution_ended "
        "future_launch_fenced device_ownership_released physical_backing_verified",
    )
    require(value["basis"] == BASIS)
    require(allocation["gpu"] > 0 and allocation["device_uuids"])
    for name in RECEIPTS:
        sha(value[name])
        require(value[name] != "0" * 64)
    require(
        value["execution_ended"] is True
        and value["future_launch_fenced"] is True
        and value["device_ownership_released"] is True
        and value["physical_backing_verified"] is False
    )
    timestamp(value["released_at"])
    timestamp(value["checked_at"])
    require(
        value["released_at"] == allocation["ended_at"]
        and datetime.fromisoformat(value["released_at"])
        <= datetime.fromisoformat(value["checked_at"])
        <= datetime.fromisoformat(observed_at)
    )
