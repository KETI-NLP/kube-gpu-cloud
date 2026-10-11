"""Stable pre-effect allocation identity; NOT a source fact or grant.

Keep the signed allocation-authority snapshot and its original timestamps
unchanged. This separate digest permits preparing native custody before the
allocation effect. A full snapshot must still be authenticated independently.
"""

from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import sha, shape, uuid

SNAPSHOT = "snapshot-v1"
INTENT = "intent-v2"
PROFILE = "runtime-allocation-intent/v1"
FIELDS = (
    "rank allocation_id generation group_id attempt_id node_uid boot_id pod_uid "
    "container_id device_uuids gpu cpu memory"
)


def check(value):
    if not value:
        raise ValueError("RuntimeAllocationIntentRejected")


def _identity(value):
    for name in ("allocation_id", "group_id", "attempt_id", "node_uid", "boot_id", "pod_uid"):
        uuid(value[name])


def _device_resources(value):
    for name in ("cpu", "memory"):
        check(type(value[name]) is int and 0 < value[name] < 2**63)
    devices = value["device_uuids"]
    check(type(devices) is list and 0 < len(devices) <= 256)
    check(all(type(device) is str and device.startswith("GPU-") for device in devices))
    check(len(set(devices)) == len(devices))
    for device in devices:
        uuid(device[4:])
    check(type(value["gpu"]) is int and value["gpu"] == len(devices))


def resource_plan(value):
    """Closed independent resources only, before a current member is resolved.

    No fabricated attempt/generation/time/Pod binding, and never a grant.
    Full intent validation still checks those original identities later.
    """
    shape(value, "allocation_id device_uuids gpu cpu memory")
    uuid(value["allocation_id"])
    _device_resources(value)
    return value


def _resources(value):
    check(type(value["rank"]) is int and value["rank"] in {0, 1})
    check(type(value["generation"]) is int and 0 < value["generation"] < 2**63)
    _device_resources(value)


def intent_plan(value):
    """Installer's pre-CID plan only; NOT an allocation, source fact or grant."""
    shape(value, FIELDS.replace("container_id ", ""))
    _identity(value)
    _resources(value)
    return value


def intent(value):
    """Closed trusted planned input. No clock, started_at, ended_at or flags."""
    shape(value, FIELDS)
    _identity(value)
    sha(value["container_id"])
    _resources(value)
    return value


def intent_sha256(value):
    return digest({"profile": PROFILE, "allocation": intent(value)})


def snapshot_intent(value):
    """Project an independently verified snapshot, never invent its times."""
    shape(value, FIELDS + " started_at ended_at")
    return intent({name: value[name] for name in FIELDS.split()})


def binding_sha256(value, profile):
    check(type(profile) is str and profile in {SNAPSHOT, INTENT})
    if profile == SNAPSHOT:
        return digest(value)  # Preserve the original v1 byte/digest semantics.
    check(type(value) is dict)
    stable = (
        snapshot_intent(value) if "started_at" in value or "ended_at" in value else intent(value)
    )
    return intent_sha256(stable)
