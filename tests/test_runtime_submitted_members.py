"""DTO translation only: every Pod/boot/group is synthetic, never authority."""

import copy
from uuid import uuid4

import pytest
from gpu_platform_contracts.workload_bindings import WorkloadBinding
from test_workload_compiler import fixture

from scripts.runtime_first_kubelet import submitted_members


@pytest.fixture
def submitted():
    runtime = WorkloadBinding.model_validate(fixture(training=True)[2]).model_dump(mode="json")
    group = dict(
        id=str(uuid4()),
        state="Submitted",
        lws_uid=str(uuid4()),
        attempt_id=runtime["attempt_id"],
        binding=dict(
            cluster_uid=runtime["cluster_uid"],
            namespace=runtime["namespace"]["name"],
            namespace_uid=runtime["namespace"]["uid"],
            user_runtime=runtime,
            ranks=[
                dict(node_name=n["name"], node_uid=n["uid"], architecture=n["architecture"])
                for n in runtime["nodes"]
            ],
        ),
    )
    pods = [
        dict(
            apiVersion="v1",
            kind="Pod",
            metadata=dict(
                name="actual-observed-" + str(n["rank"]),
                uid=str(uuid4()),
                namespace=runtime["namespace"]["name"],
                labels={
                    "gpu-platform.dev/group-attempt": group["id"],
                    "gpu-platform.dev/role": "leader" if n["rank"] == 0 else "worker",
                },
            ),
            spec=dict(nodeName=n["name"]),
            status=dict(phase="Pending"),
        )
        for n in runtime["nodes"]
    ]
    return group, pods, {n["uid"]: str(uuid4()) for n in runtime["nodes"]}


def test_real_dto_shape_uses_ranks_and_runtime_nodes_not_nonexistent_binding_nodes(submitted):
    group, pods, boots = submitted
    before = copy.deepcopy(submitted)
    members = submitted_members(group, list(reversed(pods)), boots)
    assert submitted == before and "nodes" not in group["binding"]
    for rank, member in enumerate(members):
        assert member == dict(
            pod_name=pods[rank]["metadata"]["name"],
            member_selector=dict(
                group_id=group["id"],
                cluster_uid=group["binding"]["cluster_uid"],
                node_uid=group["binding"]["ranks"][rank]["node_uid"],
                boot_id=boots[group["binding"]["ranks"][rank]["node_uid"]],
                pod_uid=pods[rank]["metadata"]["uid"],
                rank=rank,
            ),
        )
        assert "binding" not in member and "execution_enabled" not in member


@pytest.mark.parametrize(
    "fault",
    [
        "preparing",
        "unknown",
        "missing-lws",
        "invalid-lws",
        "attempt",
        "namespace",
        "namespace-uid",
        "cluster",
        "rank-name",
        "rank-uid",
        "rank-arch",
        "pod-namespace",
        "pod-uid",
        "duplicate",
        "missing",
        "deleting",
        "unscheduled",
        "wrong-node",
        "wrong-role",
        "terminal",
        "pod-unknown",
        "boot-missing",
        "boot-extra",
        "boot-invalid",
        "foreign-group",
    ],
)
def test_observed_translation_rejects_inconsistent_or_incomplete_inputs(submitted, fault):
    group, pods, boots = submitted
    binding = group["binding"]
    if fault in {"preparing", "unknown"}:
        group["state"] = fault.title()
    elif fault == "missing-lws":
        group["lws_uid"] = None
    elif fault == "invalid-lws":
        group["lws_uid"] = "invalid"
    elif fault == "attempt":
        group["attempt_id"] = str(uuid4())
    elif fault in {"namespace", "namespace-uid", "cluster"}:
        key = {
            "namespace": "namespace",
            "namespace-uid": "namespace_uid",
            "cluster": "cluster_uid",
        }[fault]
        binding[key] = "different" if fault == "namespace" else str(uuid4())
    elif fault.startswith("rank-"):
        key = {"rank-name": "node_name", "rank-uid": "node_uid", "rank-arch": "architecture"}[fault]
        binding["ranks"][0][key] = "arm64" if fault == "rank-arch" else str(uuid4())
    elif fault == "pod-namespace":
        pods[0]["metadata"]["namespace"] = "different"
    elif fault == "pod-uid":
        pods[0]["metadata"]["uid"] = "invalid"
    elif fault == "duplicate":
        pods.append(copy.deepcopy(pods[0]))
    elif fault == "missing":
        pods.pop()
    elif fault == "deleting":
        pods[0]["metadata"]["deletionTimestamp"] = "2026-10-12T00:00:00Z"
    elif fault in {"unscheduled", "wrong-node"}:
        pods[0]["spec"]["nodeName"] = "" if fault == "unscheduled" else "different"
    elif fault == "wrong-role":
        pods[0]["metadata"]["labels"]["gpu-platform.dev/role"] = "worker"
    elif fault == "terminal":
        pods[0]["status"]["phase"] = "Failed"
    elif fault == "pod-unknown":
        pods[0]["status"]["phase"] = "Unknown"
    elif fault == "boot-missing":
        boots.pop(next(iter(boots)))
    elif fault == "boot-extra":
        boots[str(uuid4())] = str(uuid4())
    elif fault == "boot-invalid":
        boots[next(iter(boots))] = "invalid"
    else:
        pods[0]["metadata"]["labels"]["gpu-platform.dev/group-attempt"] = str(uuid4())
    with pytest.raises((ValueError, KeyError)):
        submitted_members(group, pods, boots)


def test_unrelated_namespace_pods_do_not_invent_members_or_mutate_original_inputs(submitted):
    group, pods, boots = submitted
    unrelated = copy.deepcopy(pods[0])
    unrelated["metadata"]["labels"]["gpu-platform.dev/group-attempt"] = str(uuid4())
    expected = submitted_members(group, pods, boots)
    assert submitted_members(group, pods + [unrelated], boots) == expected
