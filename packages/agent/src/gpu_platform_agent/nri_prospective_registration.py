"""Scope future NRI observations to actual scheduled Pod UIDs, never future CIDs.

Pending/no observed CID is API metadata, NOT proof that no allocation/launch has
occurred. This source covers only events actually captured by its observer; an
initial Sync/Snapshot or missing callback never backfills historical Create/Start.
The existing post-start live binding and central accounting remain unchanged.
"""

import argparse
import json
import re
import sys
from uuid import UUID, uuid5

from gpu_platform_evidence import canonical

from gpu_platform_agent.nri_live_registration import (
    DNS_LABEL,
    PRINCIPAL,
    PROSPECTIVE_CONTRACT,
    SHA256,
    _check,
    _seal_registration,
    _uuid,
)
from gpu_platform_agent.scoped_runc import file_bytes, opened, path_parts
from gpu_platform_agent.strict_json import decode_json


def _object(value, reason):
    _check(type(value) is dict, reason)
    return value


def _conditions(value, reason):
    _check(type(value) is list and all(type(c) is dict for c in value), reason)
    return value


def validate_prospective_binding(binding):
    """Validate the distinct declared scope; not native or historical authority."""
    reason = "InvalidProspectiveBinding"
    _check(
        type(binding) is dict
        and set(binding)
        == {
            "contract",
            "cluster_uid",
            "namespace",
            "group",
            "manifest_sha256",
            "node",
            "pods",
            "observation_phase",
            "historical_coverage",
            "accounting_eligible",
            "release_verified",
            "execution_enabled",
        }
        and binding["contract"] == PROSPECTIVE_CONTRACT
        and binding["observation_phase"] == "Scheduled"
        and binding["historical_coverage"] is False
        and all(
            binding[k] is False
            for k in ("accounting_eligible", "release_verified", "execution_enabled")
        ),
        reason,
    )
    _uuid(binding["cluster_uid"], reason)
    _check(
        type(binding["manifest_sha256"]) is str and SHA256.fullmatch(binding["manifest_sha256"]),
        reason,
    )
    for value, keys in (
        (binding["namespace"], {"name", "uid"}),
        (binding["node"], {"name", "uid", "boot_id", "runtime"}),
    ):
        _check(type(value) is dict and set(value) == keys, reason)
        _check(type(value["name"]) is str and DNS_LABEL.fullmatch(value["name"]), reason)
        _uuid(value["uid"], reason)
    node = binding["node"]
    _uuid(node["boot_id"], reason)
    _check(
        type(node["runtime"]) is str
        and re.fullmatch(r"containerd://[a-zA-Z0-9][a-zA-Z0-9.+_-]{0,127}", node["runtime"]),
        reason,
    )
    group = binding["group"]
    _check(
        type(group) is dict and set(group) == {"group_id", "attempt_id", "lws_name", "lws_uid"},
        reason,
    )
    for field in ("group_id", "attempt_id", "lws_uid"):
        _uuid(group[field], reason)
    _check(type(group["lws_name"]) is str and DNS_LABEL.fullmatch(group["lws_name"]), reason)
    pods = binding["pods"]
    _check(type(pods) is list and len(pods) == 2, reason)
    for pod in pods:
        _check(type(pod) is dict and set(pod) == {"rank", "name", "uid", "node"}, reason)
        _check(type(pod["rank"]) is int and pod["rank"] in (0, 1), reason)
        for field in ("name", "node"):
            _check(type(pod[field]) is str and DNS_LABEL.fullmatch(pod[field]), reason)
        _uuid(pod["uid"], reason)
    _check(
        [p["rank"] for p in pods] == [0, 1]
        and len({p["uid"] for p in pods})
        == len({p["name"] for p in pods})
        == len({p["node"] for p in pods})
        == 2
        and node["name"] in {p["node"] for p in pods},
        reason,
    )
    return binding


def current_scheduled_lws_snapshot(
    *,
    cluster_uid,
    group_state,
    expected_namespace,
    expected_group,
    expected_pods,
    expected_manifest_sha256,
    expected_node,
    namespace,
    lws,
    pods,
    node,
):
    """Recheck current scheduled identities; does not infer physical absence."""
    values = json.loads(
        canonical(
            dict(
                cluster_uid=cluster_uid,
                group_state=group_state,
                expected_namespace=expected_namespace,
                expected_group=expected_group,
                expected_pods=expected_pods,
                expected_manifest_sha256=expected_manifest_sha256,
                expected_node=expected_node,
                namespace=namespace,
                lws=lws,
                pods=pods,
                node=node,
            )
        )
    )
    (
        cluster_uid,
        group_state,
        expected_namespace,
        expected_group,
        expected_pods,
        expected_manifest_sha256,
        expected_node,
        namespace,
        lws,
        pods,
        node,
    ) = (
        values[k]
        for k in (
            "cluster_uid",
            "group_state",
            "expected_namespace",
            "expected_group",
            "expected_pods",
            "expected_manifest_sha256",
            "expected_node",
            "namespace",
            "lws",
            "pods",
            "node",
        )
    )
    reason = "ScheduledGraphChanged"
    _check(group_state == "Submitted", reason)
    # Validate all declaration fields before inspecting/creating any source.
    proposed = dict(
        contract=PROSPECTIVE_CONTRACT,
        cluster_uid=cluster_uid,
        namespace=expected_namespace,
        group=expected_group,
        node=expected_node,
        manifest_sha256=expected_manifest_sha256,
        pods=expected_pods,
        observation_phase="Scheduled",
        historical_coverage=False,
        accounting_eligible=False,
        release_verified=False,
        execution_enabled=False,
    )
    validate_prospective_binding(proposed)
    _check(
        type(namespace) is dict
        and namespace.get("apiVersion") == "v1"
        and namespace.get("kind") == "Namespace",
        reason,
    )
    meta = _object(namespace.get("metadata", {}), reason)
    _check(
        {k: meta.get(k) for k in ("name", "uid")} == expected_namespace
        and not meta.get("deletionTimestamp"),
        reason,
    )
    _check(
        type(lws) is dict
        and lws.get("apiVersion") == "leaderworkerset.x-k8s.io/v1"
        and lws.get("kind") == "LeaderWorkerSet",
        reason,
    )
    meta = _object(lws.get("metadata", {}), reason)
    _check(
        meta.get("name") == expected_group["lws_name"]
        and meta.get("uid") == expected_group["lws_uid"]
        and meta.get("namespace") == expected_namespace["name"]
        and not meta.get("deletionTimestamp"),
        reason,
    )
    annotations = _object(meta.get("annotations", {}), reason)
    _check(
        annotations.get("gpu-platform.dev/group-attempt") == expected_group["group_id"]
        and annotations.get("gpu-platform.dev/manifest-sha256") == expected_manifest_sha256,
        reason,
    )
    _check(
        not any(
            c.get("type") == "Available" and c.get("status") == "True"
            for c in _conditions(
                _object(lws.get("status", {}), reason).get("conditions", []), reason
            )
        ),
        "ScheduledGraphAlreadyLive",
    )
    _check(
        type(node) is dict and node.get("apiVersion") == "v1" and node.get("kind") == "Node", reason
    )
    meta = _object(node.get("metadata", {}), reason)
    node_status = _object(node.get("status", {}), reason)
    info = _object(node_status.get("nodeInfo", {}), reason)
    _check(
        dict(
            name=meta.get("name"),
            uid=meta.get("uid"),
            boot_id=info.get("bootID"),
            runtime=info.get("containerRuntimeVersion"),
        )
        == expected_node
        and not meta.get("deletionTimestamp")
        and any(
            c.get("type") == "Ready" and c.get("status") == "True"
            for c in _conditions(node_status.get("conditions", []), reason)
        ),
        reason,
    )
    _check(type(pods) is list and len(pods) == 2, reason)
    current = []
    for pod in pods:
        _check(
            type(pod) is dict and pod.get("apiVersion") == "v1" and pod.get("kind") == "Pod", reason
        )
        meta = _object(pod.get("metadata", {}), reason)
        labels = _object(meta.get("labels", {}), reason)
        status = _object(pod.get("status", {}), reason)
        rank = labels.get("leaderworkerset.sigs.k8s.io/worker-index")
        _check(type(rank) is str and rank in ("0", "1"), reason)
        value = dict(
            rank=int(rank),
            name=meta.get("name"),
            uid=meta.get("uid"),
            node=_object(pod.get("spec", {}), reason).get("nodeName"),
        )
        _check(
            value == expected_pods[int(rank)]
            and meta.get("namespace") == expected_namespace["name"]
            and not meta.get("deletionTimestamp")
            and labels.get("leaderworkerset.sigs.k8s.io/name") == expected_group["lws_name"]
            and labels.get("gpu-platform.dev/group-attempt") == expected_group["group_id"],
            reason,
        )
        _check(status.get("phase") == "Pending", "ScheduledGraphAlreadyLive")
        for field in ("containerStatuses", "initContainerStatuses", "ephemeralContainerStatuses"):
            containers = status.get(field, [])
            _check(type(containers) is list, reason)
            for container in containers:
                _check(
                    type(container) is dict
                    and type(container.get("containerID", "")) is str
                    and container.get("containerID", "") == ""
                    and container.get("ready", False) is False
                    and container.get("started", False) is False
                    and type(container.get("restartCount", 0)) is int
                    and container.get("restartCount", 0) == 0
                    and type(container.get("state", {})) is dict
                    and set(container.get("state", {})) <= {"waiting"}
                    and type(container.get("lastState", {})) is dict
                    and not container.get("lastState", {}),
                    "ScheduledContainerAlreadyObserved",
                )
        current.append(value)
    _check(sorted(current, key=lambda p: p["rank"]) == expected_pods, reason)
    return dict(
        cluster_uid=cluster_uid,
        namespace=expected_namespace,
        group=expected_group,
        manifest_sha256=expected_manifest_sha256,
        node=expected_node,
        pods=expected_pods,
        observation_phase="Scheduled",
        historical_coverage=False,
        physical_absence_or_fence_proved=False,
    )


def compact_install_ids(request_uid, node_uid):
    """Public names for one node of one S1 request, available before scheduling."""
    _uuid(request_uid, "InvalidS1RequestUID")
    _uuid(node_uid, "InvalidLiveNodeIdentity")
    ticket = UUID(request_uid)
    return {
        purpose: str(uuid5(ticket, f"compact-observer/{node_uid}/{purpose}"))
        for purpose in ("source", "publisher")
    }


def prepare_prospective_registration(
    directory, *, cluster_uid, build_digest, principal, s1_request_uid=None, **snapshot
):
    """FIRST-only sealed source, scoped to real scheduled identities from caller GETs."""
    path_parts(str(directory))
    _uuid(cluster_uid, "InvalidLiveClusterIdentity")
    _check(type(build_digest) is str and SHA256.fullmatch(build_digest), "InvalidLiveBuildDigest")
    _check(type(principal) is str and PRINCIPAL.fullmatch(principal), "InvalidLiveSourcePrincipal")
    current = current_scheduled_lws_snapshot(cluster_uid=cluster_uid, **snapshot)
    binding = dict(
        contract=PROSPECTIVE_CONTRACT,
        cluster_uid=cluster_uid,
        namespace=current["namespace"],
        group=current["group"],
        manifest_sha256=current["manifest_sha256"],
        node=current["node"],
        pods=current["pods"],
        observation_phase="Scheduled",
        historical_coverage=False,
        accounting_eligible=False,
        release_verified=False,
        execution_enabled=False,
    )
    validate_prospective_binding(binding)
    source = None
    if s1_request_uid is not None:
        source = compact_install_ids(s1_request_uid, current["node"]["uid"])["source"]
    return {
        **_seal_registration(directory, binding, build_digest, principal, source_id=source),
        "binding_contract": PROSPECTIVE_CONTRACT,
        "observation_phase": "Scheduled",
        "historical_coverage": False,
        "physical_absence_or_fence_proved": False,
    }


def main(argv=None):
    """Private snapshot CLI only; caller must obtain current authorized GETs.

    Check never generates a key. Prepare is FIRST-only and never reconstructs a
    partial/existing source. Input snapshots/fixtures are not physical authority.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument("--check", metavar="PRIVATE_CONFIG")
    actions.add_argument("--prepare", metavar="PRIVATE_CONFIG")
    args = parser.parse_args(argv)
    try:
        with opened(args.check or args.prepare, directory=False) as fd:
            config = decode_json(file_bytes(fd, 65536), "prospective NRI config")
        _check(
            type(config) is dict
            and set(config)
            == {"directory", "cluster_uid", "build_digest", "principal", "snapshot"},
            "InvalidProspectiveConfig",
        )
        _check(type(config["snapshot"]) is dict, "InvalidProspectiveConfig")
        _check(type(config["directory"]) is str, "InvalidProspectiveConfig")
        path_parts(config["directory"])
        _uuid(config["cluster_uid"], "InvalidLiveClusterIdentity")
        _check(
            type(config["build_digest"]) is str and SHA256.fullmatch(config["build_digest"]),
            "InvalidLiveBuildDigest",
        )
        _check(
            type(config["principal"]) is str and PRINCIPAL.fullmatch(config["principal"]),
            "InvalidLiveSourcePrincipal",
        )
        if args.check:
            result = current_scheduled_lws_snapshot(
                cluster_uid=config["cluster_uid"], **config["snapshot"]
            )
        else:
            result = prepare_prospective_registration(
                config["directory"],
                cluster_uid=config["cluster_uid"],
                build_digest=config["build_digest"],
                principal=config["principal"],
                **config["snapshot"],
            )
        print(json.dumps(result, sort_keys=True))
        return 0
    except Exception:
        print("NriProspectiveSourceRejected", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
