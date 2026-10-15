"""Explicit 580 RM USER-client observation, never global kernel quiescence.

Not NVML ALL/v1 or a physical-release input. Original ownership/current binds
these bytes to S1 only. Completeness for physical release remains unproven.
"""

from gpu_platform_evidence import digest
from gpu_platform_evidence.allocation_lifecycle import NodeScope
from gpu_platform_evidence.node_observation import require, sha, shape, uuid

PROFILE = "gpu-platform-original-rm-user-clients/v1"
INVENTORY = "runtime-gpu-driver-rm-user-clients/v1"
PROBE = "gpu-platform-rm-user-client-probe/v1"
DRIVER = "580.178.04"
ABI = dict(
    Alloc=32,
    Control=32,
    Free=16,
    Root=120,
    Device=56,
    Subdevice=4,
    Attached=128,
    IdInfo=32,
    Gid=268,
    Info=8,
    Infos=564,
    Pids=3812,
    PidInfo=72,
    PidInfos=14408,
)


def number(value, minimum, maximum):
    require(type(value) is int and minimum <= value <= maximum)


def declaration(value):
    shape(value, "profile scope driver_version probe_sha256 gpu_uuid")
    require(value["profile"] == PROFILE and value["driver_version"] == DRIVER)
    shape(value["scope"], "cluster_uid node_uid boot_id")
    NodeScope(**value["scope"])
    sha(value["probe_sha256"])
    require(type(value["gpu_uuid"]) is str and value["gpu_uuid"].startswith("GPU-"))
    uuid(value["gpu_uuid"][4:])


def observation(value):
    shape(
        value,
        "profile boot_id driver_version gpu_uuid ABI query_class observer_pid user_clients MIG_mode internal_kernel_clients_included metadata_session_closed physical_or_execution_or_accounting_authority",
    )
    require(value["profile"] == PROBE and value["driver_version"] == DRIVER)
    uuid(value["boot_id"])
    require(type(value["gpu_uuid"]) is str and value["gpu_uuid"].startswith("GPU-"))
    uuid(value["gpu_uuid"][4:])
    shape(value["ABI"], " ".join(ABI))
    require(all(type(value["ABI"][k]) is int and value["ABI"][k] == v for k, v in ABI.items()))
    require(type(value["query_class"]) is int and value["query_class"] == 0x2080)
    number(value["observer_pid"], 1, 2**31 - 1)
    require(type(value["MIG_mode"]) is int and value["MIG_mode"] in (0, 2))
    require(value["internal_kernel_clients_included"] is False)
    require(value["physical_or_execution_or_accounting_authority"] is False)
    require(value["metadata_session_closed"] is True)
    rows = value["user_clients"]
    require(type(rows) is list and 0 < len(rows) < 950)
    for row in rows:
        shape(row, "pid memory start_ticks")
        number(row["pid"], 1, 2**31 - 1)
        number(row["start_ticks"], 1, 2**64 - 1)
        require(type(row["memory"]) is list and len(row["memory"]) == 6)
        for v in row["memory"]:
            number(v, 0, 2**64 - 2)
    pids = [r["pid"] for r in rows]
    require(pids == sorted(set(pids)) and value["observer_pid"] in pids)


def inventory(value):
    shape(
        value, "profile declaration mapping_sha256 observer_pid observer_sha256 observation devices"
    )
    require(value["profile"] == INVENTORY)
    declaration(value["declaration"])
    observation(value["observation"])
    for k in ("mapping_sha256", "observer_sha256"):
        sha(value[k])
    number(value["observer_pid"], 1, 2**31 - 1)
    q, d = value["observation"], value["declaration"]
    require(q["observer_pid"] == value["observer_pid"])
    require(q["gpu_uuid"] == d["gpu_uuid"] and q["boot_id"] == d["scope"]["boot_id"])
    require(q["driver_version"] == d["driver_version"])
    require(type(value["devices"]) is list and len(value["devices"]) == 1)
    node = value["devices"][0]
    shape(node, "uuid major minor")
    require(node["uuid"] == d["gpu_uuid"])
    require(type(node["major"]) is type(node["minor"]) is int)
    require(node["major"] == 195 and node["minor"] == 0)


def user_clients_clear(value, infrastructure, *, creator_sha256):
    """USER clients only. Kernel end/fence/source must be established separately.

    No global pending-work, framebuffer-free or internal/kernel-client absence
    is asserted. Same original kernel inspection is mandatory on both sides.
    """
    from gpu_platform_evidence.runtime_gpu_infrastructure import declaration as participants

    inventory(value)
    participants(infrastructure)
    require(value["declaration"]["scope"] == infrastructure["scope"])
    require(value["observer_sha256"] == creator_sha256)
    device = value["devices"][0]
    for row in value["observation"]["user_clients"]:
        require(all(v == 0 for v in row["memory"]))
        if row["pid"] == value["observer_pid"]:
            continue
        matches = [m for m in infrastructure["participants"] if m["process"]["pid"] == row["pid"]]
        require(len(matches) == 1)
        require(matches[0]["process"]["start_ticks"] == row["start_ticks"])
        require([device["major"], device["minor"]] in matches[0]["devices"])
    return digest(value)


RECORD = "runtime-original-rm-driver-observation/v1"


def record_id(binding, value):
    return digest(dict(scope=binding, kind="GPUDriverObservation", payload=value))


def validate_record(value, binding, opened):
    shape(
        value,
        "profile target_sha256 inventory accounting_eligible release_verified settlement_authorized execution_enabled physical_release_verified",
    )
    require(value["profile"] == RECORD and value["target_sha256"] == binding["target_sha256"])
    require(opened is not None)
    inventory(value["inventory"])
    observed = value["inventory"]
    require(
        observed["declaration"]["scope"]
        == {k: binding[k] for k in ("cluster_uid", "node_uid", "boot_id")}
    )
    require(observed["observer_sha256"] == opened["boundary"]["creator_sha256"])
    require(
        {d["uuid"] for d in observed["devices"]}
        == set(opened["snapshot"]["allocation"]["device_uuids"])
    )
    require(
        all(
            value[k] is False
            for k in (
                "accounting_eligible",
                "release_verified",
                "settlement_authorized",
                "execution_enabled",
                "physical_release_verified",
            )
        )
    )
