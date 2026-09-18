"""Bounded fault injection at the existing Kubernetes adapter boundary.

This is a development harness, never an alternative product executor. A response
is suppressed after the real server confirms a create; payloads/tokens are not logged.
"""

import json
import os
import time
from datetime import UTC, datetime

from gpu_platform_agent.journal import ProtocolError

SCENARIOS = (
    "rank0-loss",
    "rank1-loss",
    "podgroup-response-loss",
    "rank0-response-loss",
    "agent-worker-restart",
)


def durable(path, value):
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w") as stream:
        json.dump(value, stream, indent=2, default=str)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


class FaultAPI:
    def __init__(self, api, here, scenario, exit_process=os._exit):
        if scenario not in SCENARIOS:
            raise ValueError("unknown fault scenario")
        self.api, self.here, self.scenario = api, here, scenario
        self.exit_process = exit_process
        self.marker = here / (scenario + "-injection.json")
        self.trace = here / (scenario + "-effects.jsonl")

    def append(self, value):
        with self.trace.open("a") as stream:
            stream.write(json.dumps({**value, "at": datetime.now(UTC).isoformat()}) + "\n")
            stream.flush()
            os.fsync(stream.fileno())

    def request(self, method, path, body=None, *, patch=False):
        effect = method in {"PATCH", "DELETE"} or (
            method == "POST" and path.endswith(("/jobs", "/podgroups", "/services"))
        )
        event = {
            "method": method,
            "path": path,
            "name": (body or {}).get("metadata", {}).get("name")
            if isinstance(body, dict)
            else None,
        }
        if effect:
            self.append({**event, "stage": "dispatch"})
        obj = self.api.request(method, path, body, patch=patch)
        if effect:
            self.append(
                {**event, "stage": "response", "uid": (obj or {}).get("metadata", {}).get("uid")}
            )
        target = (
            (
                self.scenario == "podgroup-response-loss"
                and path.endswith("/podgroups")
                or self.scenario == "rank0-response-loss"
                and path.endswith("/jobs")
                and event["name"].endswith("-r0")
                or self.scenario == "agent-worker-restart"
                and path.endswith("/jobs")
                and event["name"].endswith("-r1")
            )
            if method == "POST"
            else False
        )
        if target and not self.marker.exists():
            uid = (obj or {}).get("metadata", {}).get("uid")
            if not uid:
                raise ProtocolError("confirmed create UID required before injection")
            durable(
                self.marker,
                {
                    **event,
                    "uid": uid,
                    "at": datetime.now(UTC).isoformat(),
                    "kind": "process-exit-73"
                    if self.scenario == "agent-worker-restart"
                    else "confirmed-response-suppressed",
                },
            )
            if self.scenario == "agent-worker-restart":
                self.exit_process(73)
            raise OSError("injected create response loss")
        return obj


def deletion_request(namespace, attempt, rank, jobs, pods):
    """Only a pinned, running rank Pod of this attempt may be removed."""
    if rank not in {0, 1}:
        raise ValueError("rank0 or rank1 required")
    name = f"gp-{attempt}-r{rank}"
    selected_jobs = [j for j in jobs if j["metadata"]["name"] == name]
    if len(selected_jobs) != 1:
        raise ValueError("one matching Job required")
    job = selected_jobs[0]
    candidates = [
        p for p in pods if p["metadata"].get("labels", {}).get("gpu-platform.dev/rank") == str(rank)
    ]
    if len(candidates) != 1:
        raise ValueError("one matching rank Pod required")
    pod = candidates[0]
    meta = pod["metadata"]
    owners = meta.get("ownerReferences", [])
    if not (
        job["metadata"].get("namespace") == namespace
        and meta.get("namespace") == namespace
        and meta.get("labels", {}).get("gpu-platform.dev/attempt") == attempt
        and meta.get("uid")
        and meta.get("resourceVersion")
        and not meta.get("deletionTimestamp")
        and pod.get("status", {}).get("phase") == "Running"
        and pod.get("spec", {}).get("nodeName")
        and len(owners) == 1
        and owners[0].get("uid") == job["metadata"]["uid"]
        and owners[0].get("controller") is True
        and owners[0].get("kind") == "Job"
        and owners[0].get("name") == name
    ):
        raise ValueError("running attempt/rank identity mismatch")
    return f"/api/v1/namespaces/{namespace}/pods/{meta['name']}", {
        "apiVersion": "v1",
        "kind": "DeleteOptions",
        "gracePeriodSeconds": 1,
        "preconditions": {"uid": meta["uid"], "resourceVersion": meta["resourceVersion"]},
    }


def verify_identity(record, trace):
    """Cross-check confirmed remote effects against the final durable group graph."""
    scenario = record["scenario"]
    state = record["journal"]
    expected_jobs = (
        0 if scenario == "podgroup-response-loss" else 1 if scenario == "rank0-response-loss" else 2
    )
    creates = [r for r in trace if r["method"] == "POST" and r["stage"] == "dispatch"]
    confirmed = [r for r in trace if r["method"] == "POST" and r["stage"] == "response"]
    if len({(r["path"], r["name"]) for r in creates}) != len(creates):
        raise ValueError("duplicate create dispatch")
    if sorted((r["path"], r["name"]) for r in creates) != sorted(
        (r["path"], r["name"]) for r in confirmed
    ):
        raise ValueError("unconfirmed create dispatch")
    actual_jobs = [r for r in confirmed if r["path"].endswith("/jobs")]
    roots = [r for r in confirmed if r["path"].endswith("/podgroups")]
    services = [r for r in confirmed if r["path"].endswith("/services")]
    if (
        len(actual_jobs) != expected_jobs
        or len(roots) != 1
        or roots[0]["uid"] != state["podgroup_uid"]
    ):
        raise ValueError("root/rank count or identity mismatch")
    if (
        len(services) != int(expected_jobs > 0)
        or services
        and services[0]["uid"] != state["service_uid"]
    ):
        raise ValueError("service identity mismatch")
    for row in actual_jobs:
        rank = int(row["name"][-1])
        if row["uid"] != state["ranks"][rank]["job_uid"]:
            raise ValueError("rank UID changed")
    if (
        not state["release_verified"]
        or len(state["ranks"]) != 2
        or not all(
            r["release_verified"]
            or (
                not r.get("create_attempted")
                and not r.get("job_uid")
                and not r.get("pod_uids")
                and not r["allocations"]
            )
            for r in state["ranks"]
        )
    ):
        raise ValueError("partial release")
    injection = record["injection"]
    if scenario in {"podgroup-response-loss", "rank0-response-loss", "agent-worker-restart"}:
        target = (
            state["podgroup_uid"]
            if scenario == "podgroup-response-loss"
            else state["ranks"][int(scenario == "agent-worker-restart")]["job_uid"]
        )
        if injection["uid"] != target:
            raise ValueError("injected UID not recovered")
    else:
        rank = int(scenario[4])
        if (
            injection["preconditions"]["uid"] not in state["ranks"][rank]["pod_uids"]
            or injection["state"] != "Confirmed"
        ):
            raise ValueError("rank loss not confirmed")
    return {
        "root_posts": len(roots),
        "service_posts": len(services),
        "job_posts": len(actual_jobs),
        "unique_confirmed_uids": len({r["uid"] for r in confirmed}),
    }


class RankMonitor:
    """Poll independently of the control cycle so short jobs can be interrupted."""

    def __init__(self, poll, delete, marker, namespace, rank, *, ready=None):
        import threading

        self.poll, self.delete, self.marker = poll, delete, marker
        self.namespace, self.rank = namespace, rank
        self.ready = ready
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.error = None

    def run(self):
        try:
            while not self.stop.is_set() and not self.marker.exists():
                attempt, jobs, pods = self.poll()
                if (
                    attempt
                    and len(pods) == 2
                    and all(p.get("status", {}).get("phase") == "Running" for p in pods)
                ):
                    readiness = self.ready(attempt, pods) if self.ready else None
                    if self.ready and readiness is None:
                        self.stop.wait(0.1)
                        continue
                    path, body = deletion_request(self.namespace, attempt, self.rank, jobs, pods)
                    record = {
                        "kind": "rank-pod-delete",
                        "state": "Dispatching",
                        "path": path,
                        "preconditions": body["preconditions"],
                        "at": datetime.now(UTC).isoformat(),
                        "pods_before": pods,
                        "attempt_id": attempt,
                        "monitor": "independent-pod-poll",
                        **({"gpu_readiness": readiness} if readiness else {}),
                        "dispatch_monotonic_ns": time.monotonic_ns(),
                    }
                    durable(self.marker, record)
                    response = self.delete(path, body)
                    record["response_monotonic_ns"] = time.monotonic_ns()
                    record["response_at"] = datetime.now(UTC).isoformat()
                    record["response_metadata"] = {
                        k: (response or {}).get("metadata", {}).get(k)
                        for k in ("uid", "resourceVersion", "deletionTimestamp")
                    }
                    record["state"] = "Confirmed"
                    durable(self.marker, record)
                    return
                self.stop.wait(0.1)
        except Exception as error:
            self.error = error

    def __enter__(self):
        self.thread.start()
        return self

    def check(self):
        if self.error is not None:
            raise self.error

    def __exit__(self, *args):
        self.stop.set()
        self.thread.join(40)
        if self.thread.is_alive():
            raise RuntimeError("rank monitor failed to stop; retain scope")
        if not any(args):
            self.check()
