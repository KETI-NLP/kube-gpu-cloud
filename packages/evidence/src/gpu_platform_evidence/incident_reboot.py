"""Single-use maintenance reboot tickets. Never GPU return or settlement facts."""

from datetime import datetime

from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import require, sha, shape, uuid

PROFILE = "incident-single-use-reboot/v1"
CONSUMED = "LostEvidenceMaintenanceRebootConsumed"
REVOKED = "LostEvidenceMaintenanceRebootRevoked"
EVENTS = (CONSUMED, REVOKED)
ARGV = ("--system", "--no-ask-password", "--no-block", "reboot")
EXECUTABLE = "/usr/bin/systemctl"
LEASE_SECONDS = 60
CEILING = "execution_enabled fencing_verified device_reaccepted historical_usage_verified physical_return_verified reservation_released credit_hold_released settlement_approved".split()


def timestamp(value):
    require(type(value) is str)
    result = datetime.fromisoformat(value)
    offset = result.utcoffset()
    require(result.tzinfo is not None and offset is not None)
    assert offset is not None
    require(offset.total_seconds() == 0)
    return result


def command(value):
    shape(
        value,
        "profile id actor_id maintenance_id maintenance_sha256 node_uid scope_sha256 "
        "journal_sha256 dispatch_head systemctl_sha256 impact_sha256 plan_sha256 "
        "issued_at expires_at ticket_sha256 reason " + " ".join(CEILING),
    )
    require(value["profile"] == PROFILE)
    for name in ("id", "actor_id", "maintenance_id", "node_uid"):
        uuid(value[name])
    for name in (
        "maintenance_sha256",
        "scope_sha256",
        "journal_sha256",
        "dispatch_head",
        "systemctl_sha256",
        "impact_sha256",
        "plan_sha256",
        "ticket_sha256",
    ):
        sha(value[name])
    require(
        0
        < (timestamp(value["expires_at"]) - timestamp(value["issued_at"])).total_seconds()
        <= LEASE_SECONDS
    )
    require(type(value["reason"]) is str and 0 < len(value["reason"]) <= 500)
    require(all(value[name] is False for name in CEILING))
    return value


def live_response(value, query, expected):
    command(expected)
    shape(value, "profile nonce command_sha256 observed_at expires_at dispatch_authorized")
    require(value["profile"] == PROFILE and value["nonce"] == query["nonce"])
    require(value["command_sha256"] == digest(expected))
    require(value["expires_at"] == expected["expires_at"])
    require(
        timestamp(expected["issued_at"])
        <= timestamp(value["observed_at"])
        < timestamp(expected["expires_at"])
    )
    require(value["dispatch_authorized"] is True)
    return value
