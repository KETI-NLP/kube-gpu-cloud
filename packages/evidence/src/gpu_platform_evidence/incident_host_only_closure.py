"""Replay the bounded host bootstrap and positive teardown, without agent imports."""

import re

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import ZERO, require, sha, shape

PROFILE = "incident-host-only-systemd-session-stop/v1"
PHASES = (
    "HostIntent",
    "HostKnown",
    "HostIntent",
    "HostKnown",
    "HostDaemonIntent",
    "HostDaemonKnown",
    "HostDaemonStopIntent",
    "HostDaemonExited",
    "NodeParentStopIntent",
    "NodeParentStopJob",
    "NodeParentStopResult",
)


def process(value, boot):
    shape(value, "boot_id cgroup executable_sha256 gid namespaces parent_pid pid start_ticks uid")
    require(value["boot_id"] == boot)
    require(type(value["uid"]) is type(value["gid"]) is int and value["uid"] == value["gid"] == 0)
    require(type(value["pid"]) is int and value["pid"] > 0)
    require(type(value["parent_pid"]) is int and value["parent_pid"] >= 0)
    require(type(value["start_ticks"]) is int and value["start_ticks"] >= 0)
    sha(value["executable_sha256"])
    require(type(value["cgroup"]) is str and value["cgroup"].startswith("/"))
    require(type(value["namespaces"]) is list and len(value["namespaces"]) == 3)
    for pair in value["namespaces"]:
        require(
            type(pair) is list and len(pair) == 2 and all(type(x) is int and x > 0 for x in pair)
        )


def bootstrap_prefix(events, scope, expected_head, phases):
    require(len(events) == len(phases))
    previous, bodies = ZERO, []
    for index, (event_seq, body, before, after) in enumerate(events, 1):
        require(event_seq == index and before == previous)
        require(body["phase"] == phases[index - 1])
        require(digest({"body": body, "previous_hash": before}) == after)
        previous = after
        bodies.append(body)
    require(previous == expected_head and previous != ZERO)
    plan = bodies[0]["plan"]
    shape(
        plan,
        "attempt_id boot_id cluster_uid controller init manifest_digest node_uid profile termination_profile",
    )
    require(plan["profile"] == "gpu-platform-original-gpu-host-install/v2")
    require(plan["termination_profile"] == "creator-term-only-v1")
    require(
        all(
            plan[key] == scope[key]
            for key in ("attempt_id", "boot_id", "cluster_uid", "manifest_digest", "node_uid")
        )
    )
    require(all(row["plan"] == plan for row in bodies))
    boot = plan["boot_id"]
    for name in ("init", "controller"):
        process(plan[name], boot)
    require(plan["init"]["pid"] == 1 and plan["init"]["parent_pid"] == 0)
    require(
        plan["controller"]["pid"] > 1
        and plan["controller"]["namespaces"][1:] == plan["init"]["namespaces"][1:]
    )
    require(
        plan["init"]["executable_sha256"] == scope["host_bootstrap"]["manager"]["manager_sha256"]
    )
    node = {key: scope[key] for key in ("cluster_uid", "node_uid", "boot_id")}
    parent = (
        "system-gpugpu"
        + digest({"profile": "runtime-gpu-managed-parent/v1", "scope": node})
        + ".slice"
    )
    creator = "gp-gpucreator" + digest(plan) + ".scope"
    parent_group = "/system.slice/" + parent
    creator_group = parent_group + "/" + creator
    for row, role in zip(bodies[:4], ("parent", "parent", "creator", "creator"), strict=True):
        shape(row, "operation phase plan response")
        require(row["operation"] == role)
    require(bodies[0]["response"] is bodies[2]["response"] is None)
    for row, unit, group in (
        (bodies[1], parent, parent_group),
        (bodies[3], creator, creator_group),
    ):
        result = row["response"]
        shape(
            result,
            "cgroup cgroup_identity invocation unit" + (" controller" if unit == creator else ""),
        )
        require(result["unit"] == unit and result["cgroup"] == group)
        require(
            re.fullmatch(r"[0-9a-f]{32}", result["invocation"]) is not None
            and result["invocation"] != "0" * 32
        )
        pin = result["cgroup_identity"]
        shape(pin, "device inode owner group mode")
        require(all(type(x) is int and x >= 0 for x in pin.values()))
        require(pin["inode"] > 0 and pin["owner"] == pin["group"] == 0)
        require(pin["mode"] & 0o170022 == 0o040000)
    require(bodies[1]["response"]["invocation"] != bodies[3]["response"]["invocation"])
    owner = bodies[3]["response"]["controller"]
    require(owner == dict(plan["controller"], cgroup=creator_group))
    return bodies, plan, owner, parent_group, parent


def unanswered_daemon(events, scope, expected_head):
    """An unchanged prefix whose final event is a request with no response."""
    bodies, _, _, _, _ = bootstrap_prefix(events, scope, expected_head, PHASES[:5])
    last = bodies[4]
    shape(last, "phase plan request response")
    require(last["request"] == scope["host_bootstrap"]["daemon"] and last["response"] is None)
    return bodies[1]["response"], bodies[3]["response"]


def replay(events, scope, expected_head):
    bodies, plan, owner, parent_group, parent = bootstrap_prefix(
        events, scope, expected_head, PHASES
    )
    boot = plan["boot_id"]
    creator_group = owner["cgroup"]
    declaration = scope["host_bootstrap"]["daemon"]
    for row in bodies[4:8]:
        shape(row, "phase plan request response")
        require(row["request"] == declaration)
    require(bodies[4]["response"] is bodies[6]["response"] is None)
    shape(bodies[5]["response"], "daemon")
    daemon = bodies[5]["response"]["daemon"]
    process(daemon, boot)
    require(
        daemon["pid"] > 1 and daemon["pid"] != owner["pid"] and daemon["parent_pid"] == owner["pid"]
    )
    require(daemon["cgroup"] == creator_group and daemon["namespaces"] == owner["namespaces"])
    require(daemon["executable_sha256"] == declaration["binary_sha256"])
    require(canonical(bodies[7]["response"]) == canonical({"exit_code": 0}))
    operator = bodies[8]["operator"]
    process(operator, boot)
    require(operator["pid"] > 1 and operator["namespaces"][1:] == plan["init"]["namespaces"][1:])
    require(
        operator["cgroup"] != parent_group and not operator["cgroup"].startswith(parent_group + "/")
    )
    for row in bodies[8:]:
        shape(row, "phase plan operator response")
        require(row["operator"] == operator)
    require(bodies[8]["response"] is None)
    shape(bodies[9]["response"], "job")
    job = bodies[9]["response"]["job"]
    match = re.fullmatch(r"/org/freedesktop/systemd1/job/([1-9][0-9]{0,9})", job)
    require(match is not None)
    assert match is not None
    result = bodies[10]["response"]
    require(
        canonical(result) == canonical(dict(id=int(match[1]), job=job, result="done", unit=parent))
    )
    return result


def terminal(value, binding, ready, parent_job):
    shape(value, "stop_intent retire_intent retire_result")
    start, request, result = (
        value[key] for key in ("stop_intent", "retire_intent", "retire_result")
    )
    reference = binding["original"]
    shape(
        start,
        "profile incident_id boot_id cluster_uid node_uid native_attempt_id original_directory S1_head S1_metadata_sha256 parent_job_sha256 bootstrap_sha256 holder keeper_sha256 physical_release_verified settlement_authorized",
    )
    require(
        all(
            start[key] == binding[key]
            for key in ("incident_id", "boot_id", "cluster_uid", "node_uid")
        )
    )
    require(
        all(
            start[key] == reference[key]
            for key in ("native_attempt_id", "S1_head", "S1_metadata_sha256")
        )
    )
    require(start["bootstrap_sha256"] == reference["bootstrap_ready_sha256"])
    require(start["original_directory"] == ready["originals"]["bootstrap_journal"]["directory"])
    require(start["holder"] == reference["original_holder"])
    require(start["profile"] == PROFILE and start["parent_job_sha256"] == digest(parent_job))
    sha(start["keeper_sha256"])
    worker = ready["originals"]["actor"]
    shape(
        request,
        "profile original_stop_sha256 preserved_evidence_sha256 worker_sha256 signal physical_release_verified settlement_authorized",
    )
    require(request["profile"] == PROFILE and request["original_stop_sha256"] == digest(start))
    require(request["preserved_evidence_sha256"] == reference["preserved_evidence_sha256"])
    process(worker, binding["boot_id"])
    worker_sha = digest({"profile": "runtime-cri-shim-incarnation/v1", **worker})
    require(request["worker_sha256"] == worker_sha and request["signal"] == "SIGKILL")
    shape(
        result,
        "profile intent_sha256 original_worker_exited full_session_exit_verified physical_release_verified settlement_authorized",
    )
    require(result["profile"] == PROFILE and result["intent_sha256"] == digest(request))
    require(result["original_worker_exited"] is result["full_session_exit_verified"] is True)
    require(
        all(
            x["physical_release_verified"] is x["settlement_authorized"] is False
            for x in (start, request, result)
        )
    )
    require(digest(result) == reference["retirement_result_sha256"])
    return digest(result)
