"""Pinned rank-local PVC bindings for the fixed checkpoint template."""

import re
from uuid import UUID

from gpu_platform_sdk.checkpoint_v1 import digest, validate_manifest

from gpu_platform_agent.journal import ProtocolError


def validate_storage(storage):
    if (
        set(storage) != {"profile", "ranks"}
        or storage["profile"] != "rank-pvc-v1"
        or len(storage["ranks"]) != 2
    ):
        raise ProtocolError("invalid checkpoint storage profile")
    for row in storage["ranks"]:
        if set(row) != {"claim_name", "claim_uid", "volume_name", "volume_uid"}:
            raise ProtocolError("invalid storage binding fields")
        for key in ("claim_uid", "volume_uid"):
            UUID(row[key])
        for key in ("claim_name", "volume_name"):
            if not re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,252}", row[key]):
                raise ProtocolError("invalid storage resource name")
    if any(
        len({r[k] for r in storage["ranks"]}) != 2
        for k in ("claim_name", "claim_uid", "volume_name", "volume_uid")
    ):
        raise ProtocolError("distinct rank volumes required")


def binding(config):
    return digest(
        {k: config[k] for k in ("cluster_uid", "namespace_uid", "ranks", "checkpoint_storage")}
    )


def verify_storage(api, config):
    storage = config.values.get("checkpoint_storage")
    if not storage:
        raise ProtocolError("checkpoint storage not configured")
    validate_storage(storage)
    for row in storage["ranks"]:
        claim = api.request(
            "GET",
            f"/api/v1/namespaces/{config['namespace']}/persistentvolumeclaims/{row['claim_name']}",
        )
        volume = api.request("GET", "/api/v1/persistentvolumes/" + row["volume_name"])
        if (
            claim["metadata"]["uid"] != row["claim_uid"]
            or claim["status"]["phase"] != "Bound"
            or claim["spec"]["volumeName"] != row["volume_name"]
            or claim["spec"]["accessModes"] != ["ReadWriteOnce"]
            or volume["metadata"]["uid"] != row["volume_uid"]
            or volume["spec"]["claimRef"]["uid"] != row["claim_uid"]
            or volume["spec"]["claimRef"]["namespace"] != config["namespace"]
            or volume["spec"]["csi"]["driver"] != "driver.longhorn.io"
            or volume["spec"].get("volumeMode", "Filesystem") != "Filesystem"
        ):
            raise ProtocolError("checkpoint PVC/PV identity or binding changed")


def validate_execution(context, config):
    if context.get("mode") not in {"baseline", "save", "restore"}:
        raise ProtocolError("invalid checkpoint execution mode")
    keys = {"mode", "restore"} if context["mode"] == "restore" else {"mode"}
    if set(context) != keys:
        raise ProtocolError("invalid checkpoint execution fields")
    if context["mode"] == "restore":
        validate_manifest(context["restore"])
        if context["restore"]["binding_digest"] != binding(config):
            raise ProtocolError("checkpoint storage/node/image scope changed")
