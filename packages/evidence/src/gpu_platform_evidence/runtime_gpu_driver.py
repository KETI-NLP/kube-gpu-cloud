"""Closed ALL-process driver metadata; replay is NOT live return authority."""

import re

from gpu_platform_evidence import digest
from gpu_platform_evidence.allocation_lifecycle import NodeScope
from gpu_platform_evidence.node_observation import require, sha, shape, uuid

PROFILE = "gpu-platform-original-nvml-all-processes/v1"
INVENTORY = "runtime-gpu-driver-all-inventory/v1"
PRECLOSE = "runtime-gpu-preclose-driver-witness/v1"


def physical_architecture(value):
    """Fresh ALL backend eligibility, not replayed physical/return authority.

    NVML documents the process-detail API for Hopper or newer fully supported
    devices. A successful call on an older GPU is NOT complete coverage. This
    backend qualifies the pinned SDK's Hopper=9/Blackwell=10 only; unknown or
    future IDs need explicit qualification, not an ordinal >= comparison.
    RM diagnostics and retained wire formats are unchanged.
    """
    require(type(value) is int and value in {9, 10})


def declaration(value):
    from gpu_platform_evidence import runtime_rm_driver as rm

    if type(value) is dict and value.get("profile") == rm.PROFILE:
        return rm.declaration(value)
    shape(value, "profile scope library library_sha256 driver_version")
    require(value["profile"] == PROFILE)
    shape(value["scope"], "cluster_uid node_uid boot_id")
    NodeScope(**value["scope"])
    require(
        type(value["library"]) is str
        and value["library"].startswith("/usr/lib/")
        and len(value["library"]) <= 4096
        and all(p not in {"", ".", ".."} for p in value["library"].split("/")[1:])
        and "\0" not in value["library"]
    )
    sha(value["library_sha256"])
    require(
        type(value["driver_version"]) is str
        and re.fullmatch(r"[0-9]{1,4}(?:\.[0-9]{1,4}){1,3}", value["driver_version"])
    )


def physical_declaration(value):
    declaration(value)
    require(value["profile"] == PROFILE)  # RM diagnostics cannot enable release execution.


def inventory(value):
    shape(value, "profile declaration mapping_sha256 observer_pid observer_sha256 mode devices")
    require(value["profile"] == INVENTORY and value["mode"] == 3 and type(value["mode"]) is int)
    physical_declaration(value["declaration"])
    for name in ("mapping_sha256", "observer_sha256"):
        sha(value[name])
    number(value["observer_pid"], 1, 2**31 - 1)
    devices = value["devices"]
    require(type(devices) is list and 0 < len(devices) <= 64)
    pairs = []
    for device in devices:
        shape(device, "uuid major minor processes")
        require(type(device["uuid"]) is str and device["uuid"].startswith("GPU-"))
        uuid(device["uuid"][4:])
        number(device["minor"], 0, 254)
        number(device["major"], 1, 2**20 - 1)
        pairs.append((device["uuid"], device["minor"]))
        rows = device["processes"]
        require(type(rows) is list and len(rows) <= 4096)
        pids = []
        for row in rows:
            shape(row, "pid used_memory gpu_instance compute_instance protected_memory")
            number(row["pid"], 1, 2**31 - 1)
            for name in ("used_memory", "protected_memory"):
                # UINT64_MAX means unavailable, NOT zero/complete evidence.
                number(row[name], 0, 2**64 - 2)
            for name in ("gpu_instance", "compute_instance"):
                require(type(row[name]) is int and row[name] == 2**32 - 1)
            pids.append(row["pid"])
        require(pids == sorted(set(pids)))
    require(pairs == sorted(pairs))
    require(len({p[0] for p in pairs}) == len({p[1] for p in pairs}) == len(pairs))


def number(value, minimum, maximum):
    require(type(value) is int and minimum <= value <= maximum)


def quiescent(value, infrastructure, *, creator_sha256):
    """Closed retained bytes only; concrete issuer must sample ORIGINAL OS.

    This classifies comprehensive ALL process ownership, not global framebuffer
    free bytes (NUMA/SoC memory is OS-managed). Kernel end/FD/VMA/root custody
    and independent current source/claim are required by the release producer.
    """
    from gpu_platform_evidence.runtime_gpu_infrastructure import declaration as participants

    inventory(value)
    participants(infrastructure)
    require(value["declaration"]["scope"] == infrastructure["scope"])
    require(value["observer_sha256"] == creator_sha256)
    for device in value["devices"]:
        for row in device["processes"]:
            require(row["used_memory"] == row["protected_memory"] == 0)
            if row["pid"] == value["observer_pid"]:
                continue  # Concrete original creator, never a discovered PID.
            matches = [
                m for m in infrastructure["participants"] if m["process"]["pid"] == row["pid"]
            ]
            require(len(matches) == 1)
            require([device["major"], device["minor"]] in matches[0]["devices"])
    return digest(value)


def preclose_witness(value, binding, opened):
    """Retained before Close, never reconstructed from a later empty census."""
    shape(value, "profile inventory infrastructure")
    require(value["profile"] == PRECLOSE and opened is not None)
    observed = value["inventory"]
    quiescent(
        observed, value["infrastructure"], creator_sha256=opened["boundary"]["creator_sha256"]
    )
    require(
        observed["declaration"]["scope"]
        == {k: binding[k] for k in ("cluster_uid", "node_uid", "boot_id")}
    )
    require(
        set(opened["snapshot"]["allocation"]["device_uuids"])
        <= {d["uuid"] for d in observed["devices"]}
    )


def same_preclose_driver(witness, inventory, infrastructure):
    """Same original provider/policy; harmless foreign-host census churn is OK."""
    original = witness["inventory"]
    require(
        all(
            original[k] == inventory[k]
            for k in ("declaration", "mapping_sha256", "observer_pid", "observer_sha256")
        )
    )
    require(witness["infrastructure"] == infrastructure)
