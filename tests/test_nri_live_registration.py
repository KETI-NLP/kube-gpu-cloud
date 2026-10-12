import json
import stat
from copy import deepcopy
from uuid import uuid4

import pytest
from gpu_platform_agent.nri_live_registration import (
    current_lws_snapshot,
    prepare_live_registration,
    validate_live_source_bundle,
)
from gpu_platform_evidence import digest
from gpu_platform_evidence.observation import registration


def inputs(tmp_path):
    node_names = ["workstation1", "spark-6bd6"]
    return {
        "directory": tmp_path / "source",
        "cluster_uid": str(uuid4()),
        "node": {
            "name": node_names[0],
            "uid": str(uuid4()),
            "boot_id": str(uuid4()),
            "runtime": "containerd://2.2.3-k3s1",
        },
        "namespace": {"name": "pilot-user", "uid": str(uuid4())},
        "group": {
            "group_id": str(uuid4()),
            "attempt_id": str(uuid4()),
            "lws_name": "gp-group-one",
            "lws_uid": str(uuid4()),
        },
        "pods": [
            {
                "rank": rank,
                "name": f"gp-group-one-0-{rank}",
                "uid": str(uuid4()),
                "node": node_names[rank],
                "container_id": "containerd://" + str(rank + 1) * 64,
            }
            for rank in range(2)
        ],
        "manifest_sha256": "a" * 64,
        "build_digest": "b" * 64,
        "principal": "system:serviceaccount:pilot-system:boundary-observer1",
    }


def kubernetes_snapshot(values):
    expected_namespace = values["namespace"]
    expected_group = values["group"]
    expected_pods = []
    current_pods = []
    for source in values["pods"]:
        labels = {
            "leaderworkerset.sigs.k8s.io/name": expected_group["lws_name"],
            "leaderworkerset.sigs.k8s.io/worker-index": str(source["rank"]),
            "gpu-platform.dev/group-attempt": expected_group["group_id"],
        }
        base = {
            "apiVersion": "v1",
            "kind": "Pod",
            "metadata": {
                "name": source["name"],
                "namespace": expected_namespace["name"],
                "uid": source["uid"],
                "labels": labels,
            },
            "spec": {"nodeName": source["node"]},
        }
        expected_pods.append(deepcopy(base))
        current = deepcopy(base)
        current["status"] = {
            "phase": "Running",
            "containerStatuses": [
                {
                    "name": "engine",
                    "ready": True,
                    "state": {"running": {"startedAt": "2026-09-27T12:00:00Z"}},
                    "containerID": source["container_id"],
                }
            ],
        }
        current_pods.append(current)
    return {
        "expected_namespace": deepcopy(expected_namespace),
        "expected_group": deepcopy(expected_group),
        "expected_pods": expected_pods,
        "expected_manifest_sha256": values["manifest_sha256"],
        "expected_node": deepcopy(values["node"]),
        "namespace": {
            "apiVersion": "v1",
            "kind": "Namespace",
            "metadata": deepcopy(expected_namespace),
        },
        "lws": {
            "apiVersion": "leaderworkerset.x-k8s.io/v1",
            "kind": "LeaderWorkerSet",
            "metadata": {
                "name": expected_group["lws_name"],
                "namespace": expected_namespace["name"],
                "uid": expected_group["lws_uid"],
                "generation": 1,
                "annotations": {
                    "gpu-platform.dev/group-attempt": expected_group["group_id"],
                    "gpu-platform.dev/manifest-sha256": values["manifest_sha256"],
                },
            },
            "status": {
                "observedGeneration": 1,
                "conditions": [{"type": "Available", "status": "True"}],
            },
        },
        "pods": current_pods,
        "node": {
            "apiVersion": "v1",
            "kind": "Node",
            "metadata": {"name": values["node"]["name"], "uid": values["node"]["uid"]},
            "status": {
                "nodeInfo": {
                    "bootID": values["node"]["boot_id"],
                    "containerRuntimeVersion": values["node"]["runtime"],
                },
                "conditions": [{"type": "Ready", "status": "True"}],
            },
        },
    }


def test_live_lws_registration_is_private_exact_and_non_authoritative(tmp_path):
    values = inputs(tmp_path)
    result = prepare_live_registration(**values)
    source = values["directory"]
    assert stat.S_IMODE(source.stat().st_mode) == 0o700
    assert all(
        stat.S_IMODE((source / name).stat().st_mode) == 0o600
        for name in ("binding.json", "registration.json", "private.key")
    )
    registered = json.loads((source / "registration.json").read_bytes())
    binding = json.loads((source / "binding.json").read_bytes())
    registration(registered)
    assert result["registration_digest"] == digest(registered)
    assert registered["registration"]["authority_binding"] == digest(binding)
    assert registered["pod_uids"] == sorted(row["uid"] for row in values["pods"])
    assert binding["pods"][0]["container_id"] == "1" * 64
    assert binding["accounting_eligible"] is False
    assert result["accounting_eligible"] is False
    assert "private" not in json.dumps(result)
    with pytest.raises(ValueError, match="DirectoryExists"):
        prepare_live_registration(**values)


def test_live_source_bundle_revalidates_binding_and_private_key(tmp_path):
    values = inputs(tmp_path)
    prepare_live_registration(**values)
    source = values["directory"]
    binding, registered, private_key = validate_live_source_bundle(
        (source / "binding.json").read_bytes(),
        (source / "registration.json").read_bytes(),
        (source / "private.key").read_bytes(),
    )
    assert registered["registration"]["authority_binding"] == digest(binding)
    assert private_key.endswith("\n")

    changed = json.loads((source / "binding.json").read_bytes())
    changed["execution_enabled"] = True
    with pytest.raises(ValueError, match="InvalidLiveSourceBundle"):
        validate_live_source_bundle(
            json.dumps(changed, sort_keys=True, separators=(",", ":")).encode(),
            (source / "registration.json").read_bytes(),
            (source / "private.key").read_bytes(),
        )
    with pytest.raises(ValueError, match="InvalidLiveSourceBundle"):
        validate_live_source_bundle(
            (source / "binding.json").read_bytes(),
            (source / "registration.json").read_bytes(),
            ("0" * 64 + "\n").encode(),
        )


@pytest.mark.parametrize(
    "mutate,reason",
    [
        (lambda value: value["pods"].pop(), "ExactLiveRanksRequired"),
        (lambda value: value["pods"][1].update({"rank": 0}), "ExactLiveRanksRequired"),
        (lambda value: value["pods"][1].update({"node": "workstation1"}), "ExactLiveRanksRequired"),
        (
            lambda value: value["pods"][0].update({"container_id": "containerd://bad"}),
            "InvalidLiveContainerIdentity",
        ),
        (lambda value: value["node"].update({"runtime": "cri-o://1.0"}), "UnsupportedLiveRuntime"),
        (lambda value: value.update({"principal": "cluster-admin"}), "InvalidLiveSourcePrincipal"),
        (lambda value: value.update({"build_digest": "latest"}), "InvalidLiveBuildDigest"),
    ],
)
def test_live_lws_registration_rejects_incomplete_or_mutated_identity(tmp_path, mutate, reason):
    values = inputs(tmp_path)
    mutate(values)
    with pytest.raises(ValueError, match=reason):
        prepare_live_registration(**values)
    assert not values["directory"].exists()


def test_inputs_are_not_mutated(tmp_path):
    values = inputs(tmp_path)
    original = deepcopy(values["pods"])
    prepare_live_registration(**values)
    assert values["pods"] == original


def test_current_snapshot_rechecks_namespace_lws_node_pods_and_containers(tmp_path):
    values = inputs(tmp_path)
    snapshot = kubernetes_snapshot(values)
    result = current_lws_snapshot(**snapshot)
    assert result["node"] == values["node"]
    assert result["pods"] == sorted(values["pods"], key=lambda row: row["rank"])


@pytest.mark.parametrize("node_name", ["workstation1", "spark-6bd6"])
def test_snapshot_and_private_bundle_use_the_same_prior_node_pin(tmp_path, node_name):
    values = inputs(tmp_path)
    values["node"]["name"] = node_name
    snapshot = kubernetes_snapshot(values)
    before = deepcopy(snapshot)
    current = current_lws_snapshot(**snapshot)
    assert snapshot == before
    assert current["node"] == values["node"]
    result = prepare_live_registration(
        **{**values, "node": current["node"], "pods": current["pods"]}
    )
    binding, registered, _ = validate_live_source_bundle(
        (values["directory"] / "binding.json").read_bytes(),
        (values["directory"] / "registration.json").read_bytes(),
        (values["directory"] / "private.key").read_bytes(),
    )
    assert binding["node"] == snapshot["expected_node"]
    assert registered["registration"]["scope"]["node_uid"] == values["node"]["uid"]
    assert registered["registration"]["scope"]["boot_id"] == values["node"]["boot_id"]
    assert result["execution_enabled"] is result["accounting_eligible"] is False


@pytest.mark.parametrize(
    "mutate,reason",
    [
        (lambda s: s["node"]["metadata"].update(uid=str(uuid4())), "LiveNodeIdentityChanged"),
        (lambda s: s["node"]["metadata"].update(name="spark-6bd6"), "LiveNodeIdentityChanged"),
        (
            lambda s: s["node"]["status"]["nodeInfo"].update(bootID=str(uuid4())),
            "LiveNodeIdentityChanged",
        ),
        (
            lambda s: s["node"]["status"]["nodeInfo"].update(
                containerRuntimeVersion="containerd://changed"
            ),
            "LiveNodeIdentityChanged",
        ),
        (
            lambda s: s["node"]["metadata"].update(deletionTimestamp="2026-10-12T03:00:00Z"),
            "LiveNodeIdentityChanged",
        ),
        (lambda s: s["node"]["metadata"].pop("uid"), "LiveNodeIdentityChanged"),
        (lambda s: s["node"]["status"]["nodeInfo"].pop("bootID"), "LiveNodeIdentityChanged"),
        (lambda s: s["pods"].append(deepcopy(s["pods"][0])), "LivePodIdentityChanged"),
        (lambda s: s["pods"].pop(), "LivePodIdentityChanged"),
    ],
)
def test_snapshot_rejects_current_node_drift_before_bundle_creation(tmp_path, mutate, reason):
    values = inputs(tmp_path)
    snapshot = kubernetes_snapshot(values)
    mutate(snapshot)
    with pytest.raises(ValueError, match=reason):
        current_lws_snapshot(**snapshot)
    assert not values["directory"].exists()


@pytest.mark.parametrize(
    "pin",
    [None, {}, {"name": "workstation1"}, {"extra": True}, True, "workstation1"],
)
def test_snapshot_requires_complete_explicit_node_pin(tmp_path, pin):
    snapshot = kubernetes_snapshot(inputs(tmp_path))
    snapshot["expected_node"] = pin
    with pytest.raises(ValueError, match="InvalidExpectedLiveNode"):
        current_lws_snapshot(**snapshot)


@pytest.mark.parametrize(
    "field,value",
    [
        ("uid", "invalid"),
        ("boot_id", "invalid"),
        ("name", True),
        ("runtime", True),
        ("runtime", "containerd://"),
        ("runtime", "docker://2"),
    ],
)
def test_snapshot_rejects_invalid_prior_node_pin(tmp_path, field, value):
    snapshot = kubernetes_snapshot(inputs(tmp_path))
    snapshot["expected_node"][field] = value
    with pytest.raises(ValueError, match="InvalidExpectedLiveNode"):
        current_lws_snapshot(**snapshot)


def test_snapshot_cannot_select_unrelated_ready_node(tmp_path):
    snapshot = kubernetes_snapshot(inputs(tmp_path))
    snapshot["expected_node"]["name"] = snapshot["node"]["metadata"]["name"] = "unrelated-node"
    with pytest.raises(ValueError, match="LiveNodeOutsideExpectedGraph"):
        current_lws_snapshot(**snapshot)


def test_snapshot_omitting_pin_is_not_legacy_node_fallback(tmp_path):
    snapshot = kubernetes_snapshot(inputs(tmp_path))
    snapshot.pop("expected_node")
    with pytest.raises(TypeError):
        current_lws_snapshot(**snapshot)


@pytest.mark.parametrize(
    "mutate,reason",
    [
        (
            lambda value: value["namespace"]["metadata"].update({"uid": str(uuid4())}),
            "LiveNamespaceIdentityChanged",
        ),
        (
            lambda value: value["lws"]["status"].update({"observedGeneration": 0}),
            "LiveLWSIdentityChanged",
        ),
        (
            lambda value: value["lws"]["metadata"]["annotations"].update(
                {"gpu-platform.dev/manifest-sha256": "0" * 64}
            ),
            "LiveLWSIdentityChanged",
        ),
        (
            lambda value: value["node"]["status"]["conditions"][0].update({"status": "False"}),
            "LiveNodeIdentityChanged",
        ),
        (
            lambda value: value["pods"][0]["metadata"].update({"uid": str(uuid4())}),
            "LivePodIdentityChanged",
        ),
        (
            lambda value: value["pods"][0]["metadata"].update(
                {"deletionTimestamp": "2026-09-27T12:00:00Z"}
            ),
            "LivePodIdentityChanged",
        ),
        (
            lambda value: value["pods"][0]["status"]["containerStatuses"][0].update(
                {"ready": False}
            ),
            "LivePodIdentityChanged",
        ),
        (
            lambda value: value["pods"][0]["metadata"]["labels"].update(
                {"gpu-platform.dev/group-attempt": str(uuid4())}
            ),
            "LivePodIdentityChanged",
        ),
    ],
)
def test_current_snapshot_rejects_replacement_deletion_or_not_ready(tmp_path, mutate, reason):
    snapshot = kubernetes_snapshot(inputs(tmp_path))
    mutate(snapshot)
    with pytest.raises(ValueError, match=reason):
        current_lws_snapshot(**snapshot)
