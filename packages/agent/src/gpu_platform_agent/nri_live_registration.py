"""Bind one NRI runtime source to a currently observed user LWS graph.

The output is owner-private source material, never allocation, fencing, release,
or accounting authority.  Callers must still recheck Kubernetes and node identity
when the canary opens the NRI socket.
"""

import json
import os
import re
import stat
from pathlib import Path
from uuid import UUID, uuid4

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from gpu_platform_evidence import canonical, digest, generate
from gpu_platform_evidence.observation import registration

CONTRACT = "gpu-platform-nri-live-lws-binding/v1"
PROSPECTIVE_CONTRACT = "gpu-platform-nri-prospective-lws-binding/v1"
DNS_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\Z")
PRINCIPAL = re.compile(
    r"system:serviceaccount:([a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?):"
    r"([a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?)\Z"
)
SHA256 = re.compile(r"[a-f0-9]{64}\Z")
CONTAINER_ID = re.compile(r"containerd://([a-f0-9]{64})\Z")
PRIVATE_KEY = re.compile(r"[a-f0-9]{64}\Z")


def _check(value, reason):
    if not value:
        raise ValueError(reason)


def _uuid(value, reason):
    try:
        _check(type(value) is str and str(UUID(value)) == value, reason)
    except (ValueError, TypeError, AttributeError):
        raise ValueError(reason) from None
    return value


def _private_directory(path):
    path = Path(path)
    _check(path.is_absolute() and ".." not in path.parts, "AbsoluteLiveSourceDirectoryRequired")
    try:
        path.mkdir(mode=0o700)
    except FileExistsError as error:
        raise ValueError("LiveSourceDirectoryExists") from error
    info = path.lstat()
    _check(
        stat.S_ISDIR(info.st_mode)
        and info.st_uid == os.geteuid()
        and stat.S_IMODE(info.st_mode) == 0o700,
        "PrivateLiveSourceDirectoryRequired",
    )
    return path


def _write(path, raw):
    descriptor = os.open(
        path,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
        0o600,
    )
    try:
        offset = 0
        while offset < len(raw):
            written = os.write(descriptor, raw[offset:])
            _check(written > 0, "LiveSourceWriteFailed")
            offset += written
        os.fsync(descriptor)
        info = os.fstat(descriptor)
        _check(
            stat.S_ISREG(info.st_mode)
            and info.st_uid == os.geteuid()
            and info.st_nlink == 1
            and stat.S_IMODE(info.st_mode) == 0o600
            and info.st_size == len(raw),
            "PrivateLiveSourceFileRequired",
        )
    finally:
        os.close(descriptor)


def validate_live_source_bundle(binding_raw, registration_raw, private_key_raw):
    """Validate one complete source bundle without creating files or granting authority."""
    try:
        binding = json.loads(binding_raw)
        registered = json.loads(registration_raw)
        private_key = private_key_raw.decode("ascii")
    except (json.JSONDecodeError, UnicodeDecodeError, TypeError) as error:
        raise ValueError("InvalidLiveSourceBundle") from error
    _check(canonical(binding) == binding_raw, "InvalidLiveSourceBundle")
    _check(canonical(registered) == registration_raw, "InvalidLiveSourceBundle")
    _check(
        private_key.endswith("\n") and PRIVATE_KEY.fullmatch(private_key[:-1]),
        "InvalidLiveSourceBundle",
    )
    registration(registered)
    required = {
        "contract",
        "cluster_uid",
        "namespace",
        "group",
        "manifest_sha256",
        "node",
        "pods",
        "accounting_eligible",
        "release_verified",
        "execution_enabled",
    }
    _check(type(binding) is dict, "InvalidLiveSourceBundle")
    prospective = binding.get("contract") == PROSPECTIVE_CONTRACT
    if prospective:
        from gpu_platform_agent.nri_prospective_registration import validate_prospective_binding

        required |= {"observation_phase", "historical_coverage"}
        validate_prospective_binding(binding)
    _check(set(binding) == required, "InvalidLiveSourceBundle")
    source = registered["registration"]
    _check(
        binding["contract"] in {CONTRACT, PROSPECTIVE_CONTRACT}
        and binding["accounting_eligible"] is False
        and binding["release_verified"] is False
        and binding["execution_enabled"] is False
        and source["authority_binding"] == digest(binding)
        and source["scope"]
        == {
            "cluster_uid": binding["cluster_uid"],
            "node_uid": binding["node"]["uid"],
            "boot_id": binding["node"]["boot_id"],
        }
        and registered["pod_uids"] == sorted(row["uid"] for row in binding["pods"])
        and registered["runtime_name"] == "containerd"
        and binding["node"]["runtime"]
        == registered["runtime_name"] + "://" + registered["runtime_version"],
        "InvalidLiveSourceBundle",
    )
    try:
        public = (
            Ed25519PrivateKey.from_private_bytes(bytes.fromhex(private_key[:-1]))
            .public_key()
            .public_bytes(Encoding.Raw, PublicFormat.Raw)
            .hex()
        )
    except ValueError as error:
        raise ValueError("InvalidLiveSourceBundle") from error
    _check(public == source["public_key"], "InvalidLiveSourceBundle")
    return binding, registered, private_key


def current_lws_snapshot(
    *,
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
    """Recheck the caller's prior node pin, never adopt a fresh GET as that pin."""
    _check(
        type(expected_namespace) is dict
        and set(expected_namespace) == {"name", "uid"}
        and type(expected_group) is dict
        and set(expected_group) == {"group_id", "attempt_id", "lws_name", "lws_uid"}
        and type(expected_pods) is list
        and len(expected_pods) == 2,
        "InvalidExpectedLiveGraph",
    )
    _check(
        type(expected_manifest_sha256) is str
        and SHA256.fullmatch(expected_manifest_sha256) is not None,
        "InvalidExpectedLiveGraph",
    )
    _check(
        type(expected_node) is dict
        and set(expected_node) == {"name", "uid", "boot_id", "runtime"}
        and type(expected_node["name"]) is str
        and DNS_LABEL.fullmatch(expected_node["name"]) is not None
        and type(expected_node["runtime"]) is str
        and expected_node["runtime"].startswith("containerd://")
        and len(expected_node["runtime"]) > len("containerd://"),
        "InvalidExpectedLiveNode",
    )
    _uuid(expected_node["uid"], "InvalidExpectedLiveNode")
    _uuid(expected_node["boot_id"], "InvalidExpectedLiveNode")
    try:
        namespace_meta = namespace["metadata"]
        lws_meta = lws["metadata"]
        node_meta = node["metadata"]
        node_info = node["status"]["nodeInfo"]
        conditions = {row["type"]: row["status"] for row in node["status"]["conditions"]}
        _check(
            namespace.get("apiVersion") == "v1"
            and namespace.get("kind") == "Namespace"
            and namespace_meta.get("name") == expected_namespace["name"]
            and namespace_meta.get("uid") == expected_namespace["uid"]
            and namespace_meta.get("deletionTimestamp") is None,
            "LiveNamespaceIdentityChanged",
        )
        _check(
            lws.get("apiVersion") == "leaderworkerset.x-k8s.io/v1"
            and lws.get("kind") == "LeaderWorkerSet"
            and lws_meta.get("name") == expected_group["lws_name"]
            and lws_meta.get("namespace") == expected_namespace["name"]
            and lws_meta.get("uid") == expected_group["lws_uid"]
            and lws_meta.get("deletionTimestamp") is None
            and lws_meta.get("annotations", {}).get("gpu-platform.dev/group-attempt")
            == expected_group["group_id"]
            and lws_meta.get("annotations", {}).get("gpu-platform.dev/manifest-sha256")
            == expected_manifest_sha256
            and lws["status"].get("observedGeneration") == lws_meta.get("generation")
            and any(
                row.get("type") == "Available" and row.get("status") == "True"
                for row in lws["status"]["conditions"]
            ),
            "LiveLWSIdentityChanged",
        )
        _check(
            node.get("apiVersion") == "v1"
            and node.get("kind") == "Node"
            and node_meta.get("name") == expected_node["name"]
            and node_meta.get("uid") == expected_node["uid"]
            and node_meta.get("deletionTimestamp") is None
            and conditions.get("Ready") == "True"
            and node_info.get("bootID") == expected_node["boot_id"]
            and node_info.get("containerRuntimeVersion") == expected_node["runtime"],
            "LiveNodeIdentityChanged",
        )
        expected = {
            int(row["metadata"]["labels"]["leaderworkerset.sigs.k8s.io/worker-index"]): {
                "name": row["metadata"]["name"],
                "uid": row["metadata"]["uid"],
                "node": row["spec"]["nodeName"],
            }
            for row in expected_pods
        }
        _check(set(expected) == {0, 1}, "InvalidExpectedLiveGraph")
        _check(
            expected_node["name"] in {row["node"] for row in expected.values()},
            "LiveNodeOutsideExpectedGraph",
        )
        _check(type(pods) is list and len(pods) == 2, "LivePodIdentityChanged")
        current = []
        for pod in pods:
            meta = pod["metadata"]
            labels = meta["labels"]
            rank = int(labels["leaderworkerset.sigs.k8s.io/worker-index"])
            statuses = [
                row for row in pod["status"]["containerStatuses"] if row["name"] == "engine"
            ]
            identity = expected.get(rank)
            _check(
                pod.get("apiVersion") == "v1"
                and pod.get("kind") == "Pod"
                and identity is not None
                and meta.get("name") == identity["name"]
                and meta.get("namespace") == expected_namespace["name"]
                and meta.get("uid") == identity["uid"]
                and meta.get("deletionTimestamp") is None
                and pod["spec"].get("nodeName") == identity["node"]
                and labels.get("leaderworkerset.sigs.k8s.io/name") == expected_group["lws_name"]
                and labels.get("gpu-platform.dev/group-attempt") == expected_group["group_id"]
                and pod["status"].get("phase") == "Running"
                and len(statuses) == 1
                and statuses[0].get("ready") is True
                and type(statuses[0].get("state", {}).get("running")) is dict
                and CONTAINER_ID.fullmatch(statuses[0].get("containerID", "")) is not None,
                "LivePodIdentityChanged",
            )
            current.append(
                {
                    "rank": rank,
                    "name": meta["name"],
                    "uid": meta["uid"],
                    "node": pod["spec"]["nodeName"],
                    "container_id": statuses[0]["containerID"],
                }
            )
    except (KeyError, TypeError, ValueError, AttributeError) as error:
        if isinstance(error, ValueError) and str(error).startswith("Live"):
            raise
        raise ValueError("InvalidLiveKubernetesSnapshot") from error
    _check({row["rank"] for row in current} == {0, 1}, "LivePodIdentityChanged")
    return {
        "node": {
            "name": node_meta["name"],
            "uid": node_meta["uid"],
            "boot_id": node_info["bootID"],
            "runtime": node_info["containerRuntimeVersion"],
        },
        "pods": sorted(current, key=lambda row: row["rank"]),
    }


def prepare_live_registration(
    directory,
    *,
    cluster_uid,
    node,
    namespace,
    group,
    pods,
    manifest_sha256,
    build_digest,
    principal,
):
    """Seal a fresh registration around one live, exact two-rank LWS graph."""
    _uuid(cluster_uid, "InvalidLiveClusterIdentity")
    _check(
        type(node) is dict and set(node) == {"name", "uid", "boot_id", "runtime"},
        "InvalidLiveNodeIdentity",
    )
    _check(DNS_LABEL.fullmatch(node["name"]) is not None, "InvalidLiveNodeIdentity")
    _uuid(node["uid"], "InvalidLiveNodeIdentity")
    _uuid(node["boot_id"], "InvalidLiveNodeIdentity")
    runtime = node["runtime"].split("containerd://", 1)
    _check(len(runtime) == 2 and runtime[0] == "" and runtime[1], "UnsupportedLiveRuntime")
    _check(
        type(namespace) is dict
        and set(namespace) == {"name", "uid"}
        and DNS_LABEL.fullmatch(namespace["name"]) is not None,
        "InvalidLiveNamespaceIdentity",
    )
    _uuid(namespace["uid"], "InvalidLiveNamespaceIdentity")
    _check(
        type(group) is dict and set(group) == {"group_id", "attempt_id", "lws_name", "lws_uid"},
        "InvalidLiveLWSIdentity",
    )
    for key in ("group_id", "attempt_id", "lws_uid"):
        _uuid(group[key], "InvalidLiveLWSIdentity")
    _check(DNS_LABEL.fullmatch(group["lws_name"]) is not None, "InvalidLiveLWSIdentity")
    _check(type(pods) is list and len(pods) == 2, "ExactLiveRanksRequired")
    normalised = []
    for pod in pods:
        _check(
            type(pod) is dict
            and set(pod) == {"rank", "name", "uid", "node", "container_id"}
            and type(pod["rank"]) is int
            and pod["rank"] in {0, 1}
            and DNS_LABEL.fullmatch(pod["name"]) is not None
            and DNS_LABEL.fullmatch(pod["node"]) is not None,
            "InvalidLivePodIdentity",
        )
        _uuid(pod["uid"], "InvalidLivePodIdentity")
        match = CONTAINER_ID.fullmatch(pod["container_id"])
        if match is None:
            raise ValueError("InvalidLiveContainerIdentity")
        normalised.append({**pod, "container_id": match.group(1)})
    _check(
        {pod["rank"] for pod in normalised} == {0, 1}
        and len({pod["uid"] for pod in normalised}) == 2
        and len({pod["node"] for pod in normalised}) == 2
        and any(pod["node"] == node["name"] for pod in normalised),
        "ExactLiveRanksRequired",
    )
    _check(SHA256.fullmatch(manifest_sha256) is not None, "InvalidLiveManifestDigest")
    _check(SHA256.fullmatch(build_digest) is not None, "InvalidLiveBuildDigest")
    _check(PRINCIPAL.fullmatch(principal) is not None, "InvalidLiveSourcePrincipal")

    binding = {
        "contract": CONTRACT,
        "cluster_uid": cluster_uid,
        "namespace": namespace,
        "group": group,
        "manifest_sha256": manifest_sha256,
        "node": node,
        "pods": sorted(normalised, key=lambda row: row["rank"]),
        "accounting_eligible": False,
        "release_verified": False,
        "execution_enabled": False,
    }
    return _seal_registration(directory, binding, build_digest, principal)


def _seal_registration(directory, binding, build_digest, principal, *, source_id=None):
    """Share the original exclusive private creator; no epoch repair/adoption."""
    binding = json.loads(canonical(binding))
    node = binding["node"]
    runtime = node["runtime"].split("containerd://", 1)
    private, public = generate()
    registered = {
        "registration": {
            "source_id": source_id if source_id is not None else str(uuid4()),
            "epoch": str(uuid4()),
            "revision": 1,
            "profile": "nri-observation-v2",
            "build_digest": build_digest,
            "public_key": public,
            "principal": principal,
            "scope": {
                "cluster_uid": binding["cluster_uid"],
                "node_uid": node["uid"],
                "boot_id": node["boot_id"],
            },
            "authority_binding": digest(binding),
            "devices": [],
            "capabilities": ["runtime_events"],
            "revoked": False,
        },
        "pod_uids": sorted(pod["uid"] for pod in binding["pods"]),
        "runtime_name": "containerd",
        "runtime_version": runtime[1],
    }
    registration(registered)
    path = _private_directory(directory)
    _write(path / "binding.json", canonical(binding))
    _write(path / "registration.json", canonical(registered))
    _write(path / "private.key", (private + "\n").encode())
    parent = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        os.fsync(parent)
    finally:
        os.close(parent)
    return {
        "source_id": registered["registration"]["source_id"],
        "epoch": registered["registration"]["epoch"],
        "registration_digest": digest(registered),
        "authority_binding": registered["registration"]["authority_binding"],
        "pod_uids": registered["pod_uids"],
        "directory": str(path),
        "accounting_eligible": False,
        "release_verified": False,
        "execution_enabled": False,
    }
