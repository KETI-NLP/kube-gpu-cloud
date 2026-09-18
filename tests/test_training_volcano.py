"""Offline training compiler: full gang envelope, pinned Queue and UID ownership graph."""

import copy
from dataclasses import replace
from uuid import uuid4

import pytest
from gpu_platform_agent.ddp_jobs import DdpConfig, DdpJobs
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.training_volcano import (
    GROUP,
    QUEUE,
    OfflineOnly,
    QueueBinding,
    TrainingPlan,
    bind_group,
    compile_plan,
    validate_graph,
    validate_plan,
    validate_queue,
)
from gpu_platform_evidence import canonical


def uid():
    return str(uuid4())


@pytest.fixture
def setup():
    config = DdpConfig(
        {
            "server": "https://fixture.invalid:6443",
            "ca_file": "/never-read/ca",
            "ca_sha256": "a" * 64,
            "token_file": "/never-read/token",
            "cluster_uid": uid(),
            "namespace": "gpu-platform-dev-p-volcano",
            "namespace_uid": uid(),
            "ranks": [
                {
                    "node_name": "node-" + str(i),
                    "node_uid": uid(),
                    "architecture": arch,
                    "image": "registry.invalid/torch@sha256:" + str(i + 1) * 64,
                }
                for i, arch in enumerate(("amd64", "arm64"))
            ],
        }
    )
    queue = QueueBinding(config["cluster_uid"], config["namespace_uid"], "training", uid())
    return config, queue, uid()


def graph(setup):
    config, queue, attempt = setup
    plan = compile_plan(config, attempt, queue)
    group = plan.body["podgroup"]
    group["metadata"]["uid"] = uid()
    bound = bind_group(plan, group, group["metadata"]["uid"], config=config, queue=queue)
    body = bound.body
    service = body["service"]
    service["metadata"]["uid"] = uid()
    jobs = body["jobs"]
    pods = []
    for job in jobs:
        job["metadata"]["uid"] = uid()
        pod = copy.deepcopy(job["spec"]["template"])
        pod.update(apiVersion="v1", kind="Pod", status={"phase": "Pending"})
        pod["metadata"].update(
            uid=uid(),
            namespace=config["namespace"],
            name=job["metadata"]["name"] + "-pod",
            ownerReferences=[
                {
                    "apiVersion": "batch/v1",
                    "kind": "Job",
                    "name": job["metadata"]["name"],
                    "uid": job["metadata"]["uid"],
                    "controller": True,
                }
            ],
        )
        pods.append(pod)
    pins = {
        "queue": queue,
        "service_uid": service["metadata"]["uid"],
        "job_uids": tuple(j["metadata"]["uid"] for j in jobs),
        "pod_uids": tuple(p["metadata"]["uid"] for p in pods),
    }
    return bound, group, service, jobs, pods, pins


def test_shared_podgroup_minimum_and_architecture_preserve_legacy(setup):
    config, queue, attempt = setup
    before = copy.deepcopy(config.values)
    old = DdpJobs(OfflineOnly(), config).manifest(
        attempt,
        {
            "nodes": 2,
            "gpu_per_node": 1,
            "cpu_millicores_per_node": 2000,
            "memory_bytes_per_node": 4294967296,
        },
        60,
    )
    plan = compile_plan(config, attempt, queue)
    body = plan.body
    assert not body["execution_enabled"] and not body["reservation_created"]
    assert body["podgroup"]["spec"] == {
        "minMember": 2,
        "queue": "training",
        "minResources": {"cpu": "4000m", "memory": "8192Mi", "nvidia.com/gpu": "2"},
    }
    for i, job in enumerate(body["jobs"]):
        template = job["spec"]["template"]
        assert template["metadata"]["annotations"] == {
            GROUP: body["podgroup"]["metadata"]["name"],
            QUEUE: queue.name,
        }
        assert template["spec"]["schedulerName"] == "volcano" and "nodeName" not in template["spec"]
        assert (
            template["spec"]["nodeSelector"]["kubernetes.io/arch"]
            == config["ranks"][i]["architecture"]
        )
        assert (
            template["spec"]["containers"]
            == old["ranks"][i]["spec"]["template"]["spec"]["containers"]
        )
    assert config.values == before
    assert all("schedulerName" not in job["spec"]["template"]["spec"] for job in old["ranks"])
    validate_plan(plan, config, attempt, queue)
    body["execution_enabled"] = True
    assert not plan.body["execution_enabled"]


def test_uid_bound_pending_graph_is_only_observation(setup):
    plan, group, service, jobs, pods, pins = graph(setup)
    result = validate_graph(plan, setup[0], group, service, jobs, pods, **pins)
    assert result["state"] == "GraphObserved" and len(result["ranks"]) == 2
    assert (
        not result["accounting_eligible"]
        and not result["release_verified"]
        and not result["execution_enabled"]
    )
    assert jobs[0]["metadata"]["ownerReferences"][0]["uid"] == group["metadata"]["uid"]


@pytest.mark.parametrize(
    "mutation",
    [
        "queue",
        "min_member",
        "cpu",
        "scheduler",
        "annotation",
        "rank",
        "node_name",
        "image",
        "enabled",
    ],
)
def test_forged_plan_cannot_bypass_pinned_compiler(setup, mutation):
    config, queue, attempt = setup
    body = compile_plan(config, attempt, queue).body
    spec = body["jobs"][0]["spec"]["template"]
    if mutation == "queue":
        body["queue"]["uid"] = uid()
    elif mutation == "min_member":
        body["podgroup"]["spec"]["minMember"] = 1
    elif mutation == "cpu":
        body["podgroup"]["spec"]["minResources"]["cpu"] = "1m"
    elif mutation == "scheduler":
        spec["spec"]["schedulerName"] = "default-scheduler"
    elif mutation == "annotation":
        spec["metadata"]["annotations"][GROUP] = "other"
    elif mutation == "rank":
        spec["metadata"]["labels"]["gpu-platform.dev/rank"] = "1"
    elif mutation == "node_name":
        spec["spec"]["nodeName"] = "node-0"
    elif mutation == "image":
        spec["spec"]["containers"][0]["image"] = "mutable:latest"
    else:
        body["execution_enabled"] = True
    with pytest.raises(ProtocolError):
        validate_plan(TrainingPlan(canonical(body)), config, attempt, queue)


@pytest.mark.parametrize(
    "mutation",
    [
        "group_uid",
        "owner_uid",
        "job_uid",
        "pod_uid",
        "namespace",
        "scheduler",
        "group",
        "rank",
        "host_network",
        "privileged",
        "capabilities",
        "gpu",
        "node",
    ],
)
def test_changed_graph_or_privilege_is_rejected(setup, mutation):
    plan, group, service, jobs, pods, pins = graph(setup)
    pod = pods[0]
    if mutation == "group_uid":
        group["metadata"]["uid"] = uid()
    elif mutation == "owner_uid":
        pod["metadata"]["ownerReferences"][0]["uid"] = uid()
    elif mutation == "job_uid":
        jobs[0]["metadata"]["uid"] = uid()
    elif mutation == "pod_uid":
        pod["metadata"]["uid"] = uid()
    elif mutation == "namespace":
        pod["metadata"]["namespace"] = "other"
    elif mutation == "scheduler":
        pod["spec"]["schedulerName"] = "default-scheduler"
    elif mutation == "group":
        pod["metadata"]["annotations"][GROUP] = "other"
    elif mutation == "rank":
        pod["metadata"]["labels"]["gpu-platform.dev/rank"] = "1"
    elif mutation == "host_network":
        pod["spec"]["hostNetwork"] = True
    elif mutation == "privileged":
        pod["spec"]["containers"][0]["securityContext"]["privileged"] = True
    elif mutation == "capabilities":
        pod["spec"]["containers"][0]["securityContext"]["capabilities"]["add"] = ["SYS_ADMIN"]
    elif mutation == "gpu":
        pod["spec"]["containers"][0]["resources"]["limits"]["nvidia.com/gpu"] = "2"
    else:
        pod["spec"]["nodeName"] = "unapproved-node"
    with pytest.raises(ProtocolError):
        validate_graph(plan, setup[0], group, service, jobs, pods, **pins)


@pytest.mark.parametrize("value", [0, 61, True, 1.5])
def test_deadline_validation(setup, value):
    with pytest.raises(ProtocolError):
        compile_plan(setup[0], setup[2], setup[1], deadline_seconds=value)


@pytest.mark.parametrize("field", ["cluster_uid", "namespace_uid"])
def test_queue_scope_cannot_be_selected_by_user(setup, field):
    with pytest.raises(ProtocolError):
        compile_plan(setup[0], setup[2], replace(setup[1], **{field: uid()}))


def test_queue_must_be_pinned_and_open(setup):
    queue = setup[1]
    current = {
        "apiVersion": "scheduling.volcano.sh/v1beta1",
        "kind": "Queue",
        "metadata": {"name": queue.name, "uid": queue.uid},
        "status": {"state": "Open"},
    }
    validate_queue(queue, current)
    for state in ("Closed", "Closing", "Unknown", None):
        current["status"]["state"] = state
        with pytest.raises(ProtocolError):
            validate_queue(queue, current)
    current["status"]["state"] = "Open"
    current["metadata"]["uid"] = uid()
    with pytest.raises(ProtocolError):
        validate_queue(queue, current)


def test_missing_rank_or_foreign_queue_cannot_validate(setup):
    plan, group, service, jobs, pods, pins = graph(setup)
    with pytest.raises(ProtocolError):
        validate_graph(plan, setup[0], group, service, jobs[:1], pods, **pins)
    pins["queue"] = replace(pins["queue"], uid=uid())
    with pytest.raises(ProtocolError):
        validate_graph(plan, setup[0], group, service, jobs, pods, **pins)


@pytest.mark.parametrize("queue_name", ["training-", "UPPER", "a/b", "a" * 64, ""])
def test_invalid_queue_name_rejected(setup, queue_name):
    with pytest.raises(ProtocolError):
        replace(setup[1], name=queue_name)
