"""Read-only source validation for explicit legacy DDP and Volcano collectors."""

import copy
import json

from gpu_platform_agent.cpu_jobs import FINALIZER, subset
from gpu_platform_agent.ddp_jobs import DdpConfig, DdpJobs
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.training_volcano import bind_group, check, compile_plan, validate_object
from gpu_platform_agent.volcano_jobs import VolcanoConfig, VolcanoJobs


def configuration(directory, values):
    from gpu_platform_agent.user_training_config import UserTrainingConfig
    from gpu_platform_agent.user_training_jobs import UserTrainingJobs

    runtime = json.loads((directory / "identity.json").read_text()).get("runtime")
    if runtime == UserTrainingJobs.runtime:
        return UserTrainingConfig(values)
    if runtime == VolcanoJobs.runtime:
        return VolcanoConfig(values)
    if runtime == DdpJobs.runtime:
        return DdpConfig(values)
    raise ProtocolError("explicit training runtime required")


def backend(api, config):
    from gpu_platform_agent.user_training_config import UserTrainingConfig
    from gpu_platform_agent.user_training_jobs import UserTrainingJobs

    if isinstance(config, UserTrainingConfig):
        return UserTrainingJobs(api, config)
    return VolcanoJobs(api, config) if isinstance(config, VolcanoConfig) else DdpJobs(api, config)


def preflight(jobs):
    # Closed scheduling queues must not disable collection of already retained evidence.
    if isinstance(jobs, VolcanoJobs):
        DdpJobs.preflight(jobs)
    else:
        jobs.preflight()


def validate_group(jobs, state):
    if not isinstance(jobs, VolcanoJobs):
        return
    if state["manifest"].get("checkpoint"):
        from gpu_platform_agent.volcano_checkpoint import verify_storage

        verify_storage(jobs.api, jobs.config.ddp)
    body = state["manifest"]["plan"]
    plan = compile_plan(
        jobs.config.ddp,
        body["attempt_id"],
        jobs.config.queue,
        deadline_seconds=body["jobs"][0]["spec"]["activeDeadlineSeconds"],
        checkpoint=body.get("checkpoint"),
        fault_probe_profile=body.get("fault_probe_profile"),
    )
    check(plan.body == body, "source compiler plan changed")
    check(
        bool(state.get("podgroup_uid")) and bool(state.get("service_uid")),
        "complete source group required",
    )
    queue = jobs.api.request("GET", jobs.queue_path)
    check(
        queue["metadata"]["uid"] == jobs.config.queue.uid
        and not queue["metadata"].get("deletionTimestamp"),
        "source Queue replaced",
    )
    root = jobs.api.request("GET", jobs.groups + "/" + body["podgroup"]["metadata"]["name"])
    bound = bind_group(
        plan, root, state["podgroup_uid"], config=jobs.config.ddp, queue=jobs.config.queue
    ).body
    check(
        state["manifest"]["ranks"] == bound["jobs"]
        and state["manifest"]["service"] == bound["service"],
        "bound source manifests changed",
    )
    service = jobs.api.request("GET", jobs.services + "/" + bound["service"]["metadata"]["name"])
    validate_object(bound["service"], service, state["service_uid"])
    check(jobs.valid_service(bound["service"], service), "source rendezvous changed")
    for i, part in enumerate(state["ranks"]):
        wanted = copy.deepcopy(bound["jobs"][i])
        check(part["manifest"] == wanted, "source rank manifest changed")
        current = jobs.api.request("GET", jobs.ranks[i].jobs + "/" + wanted["metadata"]["name"])
        if current.get("spec", {}).get("activeDeadlineSeconds") == 1:
            wanted["spec"]["activeDeadlineSeconds"] = 1
        validate_object(wanted, current, part["job_uid"])
        check(
            jobs.ranks[i].valid_pod_spec(
                wanted["spec"]["template"]["spec"], current["spec"]["template"]["spec"]
            ),
            "source rank spec changed",
        )


def validate_pod(jobs, pod, part):
    if not isinstance(jobs, VolcanoJobs):
        return
    expected = part["manifest"]["spec"]["template"]["metadata"]
    meta = pod["metadata"]
    wanted = copy.deepcopy(expected)
    finals = set(wanted.pop("finalizers", []))
    owners = meta.get("ownerReferences", [])
    check(
        meta.get("namespace") == jobs.config["namespace"]
        and subset(wanted, meta)
        and len(owners) == 1
        and owners[0].get("uid") == part["job_uid"]
        and owners[0].get("name") == part["manifest"]["metadata"]["name"]
        and owners[0].get("apiVersion") == "batch/v1"
        and owners[0].get("kind") == "Job"
        and owners[0].get("controller") is True,
        "source Pod group ownership changed",
    )
    current = meta.get("finalizers", [])
    check(
        FINALIZER in current
        and finals <= set(current)
        and set(current) <= finals | {"batch.kubernetes.io/job-tracking"}
        and len(current) == len(set(current)),
        "source Pod finalizers changed",
    )
