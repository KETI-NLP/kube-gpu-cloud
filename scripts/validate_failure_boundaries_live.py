"""Opt-in GPU0 agent/Kubernetes fault drill in a newly prepared dedicated namespace.

Uses only the scoped execution SA. No central DB, GPU workload or cluster-global
fault is involved. Transport faults are injected at this agent's request boundary.
"""

import argparse
import copy
import json
import time
import urllib.error
from pathlib import Path
from uuid import uuid4

from gpu_platform_agent.cpu_jobs import CpuJobs
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.journal import digest, initialize, iso
from gpu_platform_agent.kubernetes_http import CpuConfig, KubernetesHTTPS
from gpu_platform_agent.main import run_cycle

RESOURCES = {
    "nodes": 1,
    "gpu_per_node": 0,
    "cpu_millicores_per_node": 250,
    "memory_bytes_per_node": 268435456,
}


class Faults:
    def __init__(self, api):
        self.api, self.offline, self.lose_create = api, False, False
        self.created = []

    def request(self, method, path, body=None, *, patch=False):
        if self.offline:
            raise urllib.error.URLError("injected agent-local API disconnect")
        result = self.api.request(method, path, body, patch=patch)
        if method == "POST" and path.endswith("/jobs"):
            self.created.append(result["metadata"]["uid"])
            if self.lose_create:
                self.lose_create = False
                raise TimeoutError("injected response loss after Kubernetes commit")
        return result


class OfflineCentral:
    def request(self, *args):
        raise ConnectionResetError("injected central transport disconnect")


def state(journal, attempt):
    row = journal.c.execute(
        "SELECT state FROM executions WHERE attempt_id=?", (attempt,)
    ).fetchone()
    return json.loads(row[0])


def run(here):
    cfg = CpuConfig(json.loads((here / "execution-config.json").read_text()))
    records = json.loads((here / "created.json").read_text())
    expected = next(r for r in records if r["kind"] == "Namespace")
    assert (expected["name"], expected["uid"]) == (cfg["namespace"], cfg["namespace_uid"])
    remote = KubernetesHTTPS(cfg)
    ns = remote.request("GET", "/api/v1/namespaces/" + cfg["namespace"])
    assert ns["metadata"]["annotations"]["gpu-platform.dev/test-run"] == expected["run_id"]
    directory = here / "agent"
    identity = initialize(directory, CpuJobs.runtime)  # refuses reuse
    faults = Faults(remote)
    backend = CpuJobs(faults, cfg)
    backend.preflight()
    evidence = {
        "schema_version": 1,
        "started_at": iso(time.time_ns() // 1000000),
        "namespace": cfg["namespace"],
        "namespace_uid": cfg["namespace_uid"],
        "cluster_uid": cfg["cluster_uid"],
        "gpu_jobs": 0,
        "central_db_used": False,
        "fault_scope": "agent-local request wrapper, not network/node partition",
        "automatic_retries": 0,
        "stages": [],
    }

    def save():
        (here / "result.json").write_text(json.dumps(evidence, indent=2) + "\n")

    def command(attempt, action, generation=1, remaining=60000):
        payload = (
            {}
            if action != "Authorize"
            else {
                "grant_revision": 1,
                "resources": RESOURCES,
                "resource_hash": digest(RESOURCES),
                "remaining_ms": remaining,
                "start_before": iso(time.time_ns() // 1000000 + 30000),
            }
        )
        body = {
            "schema_version": 1,
            "agent_id": identity["agent_id"],
            "source_id": identity["source_id"],
            "cluster_uid": cfg["cluster_uid"],
            "namespace": cfg["namespace"],
            "command_id": str(uuid4()),
            "workload_id": str(uuid4()),
            "attempt_id": attempt,
            "epoch": 1,
            "generation": generation,
            "action": action,
            "payload": payload,
        }
        body["workload_id"] = attempt
        return {"body": body, "body_hash": digest(body)}

    attempt = str(uuid4())
    authorize = command(attempt, "Authorize")
    with CpuJournal(directory, backend, inventory=True) as journal:
        assert not journal.inventory()["issues"]
        assert journal.scope_status()["counts"] == {"jobs": 0, "pods": 0, "services": 0}
        orphan = backend.manifest(str(uuid4()), RESOURCES, 20)
        orphan["spec"]["suspend"] = True  # no Pod or CPU allocation
        orphan = remote.request("POST", backend.jobs, orphan)
        orphan_uid = orphan["metadata"]["uid"]
        evidence["orphan"] = {
            "name": orphan["metadata"]["name"],
            "uid": orphan_uid,
            "suspended": True,
        }
        save()
        assert journal.inventory()["quarantined"]
        journal.apply(command(attempt, "Prepare"))
        journal.apply_batch([authorize])
        assert not faults.created and not state(journal, attempt).get("create_attempted")
        remote.request(
            "DELETE",
            backend.jobs + "/" + orphan["metadata"]["name"],
            {"apiVersion": "v1", "kind": "DeleteOptions", "preconditions": {"uid": orphan_uid}},
        )
        until = time.monotonic() + 20
        while backend.get(backend.jobs + "/" + orphan["metadata"]["name"]) is not None:
            assert time.monotonic() < until
            time.sleep(0.5)
        report = journal.inventory()
        assert report["quarantined"] and not report["issues"]
        journal.clear_quarantine(
            digest(report), "owned suspended drill Job removed by UID; fresh scan empty"
        )
        evidence["stages"].append(
            {
                "name": "orphan-quarantine-review",
                "new_creates_blocked": True,
                "automatic_delete": False,
            }
        )
        faults.lose_create = True
        journal.apply_batch([authorize, authorize])
        saved = state(journal, attempt)
        assert saved["create_attempted"] and not saved["job_uid"] and not saved["release_verified"]
        deadline = saved["deadline_ms"]
        assert len(faults.created) == 1
        faults.offline = True
        journal.apply_batch([command(attempt, "Stop", 2), authorize])
        saved = state(journal, attempt)
        assert saved["desired"] == "Cancel" and not saved["release_verified"]
        evidence["stages"].append(
            {
                "name": "lost-create-offline-stop",
                "job_uid": faults.created[0],
                "release_verified_while_offline": False,
                "deadline_ms": deadline,
            }
        )
        save()
    faults.offline = False
    with CpuJournal(directory, backend, inventory=True) as journal:
        journal.inventory()
        until = time.monotonic() + 60
        while not state(journal, attempt)["release_verified"]:
            assert time.monotonic() < until
            journal.refresh(tolerate_errors=True)
            time.sleep(0.5)
        saved = state(journal, attempt)
        assert saved["deadline_ms"] == deadline and saved["job_uid"] == faults.created[0]
        assert len(faults.created) == 1
        assert all(a["ended_at"] for a in saved["allocations"])
        evidence["stages"].append(
            {
                "name": "restart-reconnect-release",
                "attempt_id": attempt,
                "job_uid": saved["job_uid"],
                "allocations": saved["allocations"],
                "post_count": 1,
                "release_verified": True,
            }
        )
        journal.cleanup(attempt)
        save()
        # Wait for scoped GC before requiring an empty inventory.
        until = time.monotonic() + 20
        while remote.request("GET", backend.pods)["items"]:
            assert time.monotonic() < until
            time.sleep(0.5)
        journal.inventory()
        attempt2 = str(uuid4())
        journal.apply(command(attempt2, "Prepare"))
        journal.apply(command(attempt2, "Authorize", remaining=5000))
        old_pending = copy.deepcopy(journal.pending())
        until = time.monotonic() + 45
        while not state(journal, attempt2)["release_verified"]:
            assert time.monotonic() < until
            assert not run_cycle(journal, OfflineCentral())
            time.sleep(0.5)
        saved = state(journal, attempt2)
        assert saved["stop_reason"] == "TimedOut"
        assert journal.pending()[: len(old_pending)] == old_pending
        evidence["stages"].append(
            {
                "name": "central-disconnect-deadline",
                "attempt_id": attempt2,
                "job_uid": saved["job_uid"],
                "allocations": saved["allocations"],
                "stop_reason": saved["stop_reason"],
                "retained_observations": len(journal.pending()),
                "release_verified": True,
            }
        )
        journal.cleanup(attempt2)
        save()
    assert len(faults.created) == 2
    evidence["execution_jobs"] = 2
    evidence["finished_at"] = iso(time.time_ns() // 1000000)
    save()
    print(
        json.dumps(
            {
                "execution_jobs": 2,
                "suspended_orphan_jobs": 1,
                "gpu_jobs": 0,
                "stages": len(evidence["stages"]),
            }
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", required=True, type=Path)
    run(parser.parse_args().directory.resolve())
