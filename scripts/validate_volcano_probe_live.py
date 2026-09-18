"""One explicitly reviewed template-v2 rank1 fault attempt in a fresh scope."""

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

from gpu_platform_agent.journal import initialize
from gpu_platform_agent.volcano_probe import PROFILE, WAIT_SECONDS
from recover_volcano_nonexecution import open_existing, renew
from training_volcano_scope import TrainingScope, manifest_hash, manifests
from validate_gpu_live import PROJECT, ROOT
from validate_training_volcano_live import require
from validate_volcano_fault_live import FaultRun, close_review_flags
from volcano_faults import RankMonitor, deletion_request, durable, verify_identity


def readiness(attempt, pods, logs):
    """Bind both diagnostic events to current rank Pod UIDs. Never release evidence."""
    result = []
    for rank in (0, 1):
        candidates = [
            p
            for p in pods
            if p["metadata"].get("labels", {}).get("gpu-platform.dev/rank") == str(rank)
        ]
        if len(candidates) != 1:
            return None
        pod = candidates[0]
        meta = pod["metadata"]
        if meta.get("deletionTimestamp") or pod.get("status", {}).get("phase") != "Running":
            return None
        matched = [
            log
            for log in logs
            if log["pod_uid"] == meta["uid"] and log["rank"] == str(rank) and log["available"]
        ]
        if len(matched) != 1:
            return None
        events = []
        for line in matched[0]["text"].splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if isinstance(event, dict) and event.get("profile") == PROFILE:
                events.append(event)
        ready = [e for e in events if e.get("event") == "GPUReady"]
        if (
            len(ready) != 1
            or any(e.get("event") == "CollectiveStarting" for e in events)
            or ready[0].get("attempt_id") != attempt
            or ready[0].get("pod_uid") != meta["uid"]
            or type(ready[0].get("rank")) is not int
            or ready[0]["rank"] != rank
            or ready[0].get("wait_seconds") != WAIT_SECONDS
        ):
            return None
        result.append(ready[0])
    return {
        "events": result,
        "observed_at": datetime.now(UTC).isoformat(),
        "source": "own-pod-logs",
    }


def plan(tag):
    bodies = manifests(tag)
    return {
        "items": bodies,
        "manifest_sha256": manifest_hash(bodies),
        "scenario": "rank1-loss",
        "profile": PROFILE,
        "template_version": 2,
        "gpu_limit": 2,
        "attempts_max": 1,
        "rank_jobs_max": 2,
        "per_attempt_max_allocated_ms": 60000,
        "wait_seconds": WAIT_SECONDS,
        "credit_grant_microcredits": 1000000,
        "fault_scope": "own rank1 Pod UID/RV DELETE after both GPUReady; no exec",
    }


class ProbeRun(FaultRun):
    spec_path = ROOT / "examples/ddp-volcano-fault-probe.json"

    def open(self, *, start_worker=True):
        require(not self.directory.exists(), "fresh opt-in identity required")
        initialize(self.directory, self.runtime, fault_probe_profile="gpu-ready-delay-v1")
        super().open(start_worker=start_worker)

    def monitor(self, poll, delete, marker, rank):
        def ready(attempt, pods):
            # Read-only operator log access; no agent/workload RBAC expansion.
            return readiness(attempt, pods, self.logs(pods))

        def pinned_poll():
            attempt, jobs, pods = poll()
            if len(pods) == 2 and all(p.get("status", {}).get("phase") == "Running" for p in pods):
                for r in (0, 1):
                    deletion_request(self.cfg["namespace"], attempt, r, jobs, pods)
            return attempt, jobs, pods

        return RankMonitor(pinned_poll, delete, marker, self.cfg["namespace"], rank, ready=ready)

    def validate_rank_loss(self, record):
        injection = record["injection"]
        require(
            len(injection.get("gpu_readiness", {}).get("events", [])) == 2,
            "both GPUReady events required",
        )
        require(
            injection["response_monotonic_ns"] >= injection["dispatch_monotonic_ns"],
            "invalid request timing",
        )
        record["logs"] = self.logs(record["pods"])
        target = next(
            p for p in record["pods"] if p["metadata"]["uid"] == injection["preconditions"]["uid"]
        )
        terminal = target["status"]["containerStatuses"][0]["state"]["terminated"]
        require(terminal["exitCode"] != 0, "completion race is not fault acceptance")
        target_log = next(
            log for log in record["logs"] if log["pod_uid"] == target["metadata"]["uid"]
        )
        require(
            all(
                p["status"]["containerStatuses"][0]["state"].get("terminated")
                for p in record["pods"]
            ),
            "peer terminal evidence required",
        )
        record["fault_acceptance"] = {
            "target_exit_code": terminal["exitCode"],
            "target_finished_at_node": terminal["finishedAt"],
            "api_acceptance_is_not_termination": True,
            "both_gpu_ready": True,
            "pre_delete_readiness_gate": "Passed",
            "target_collective_start_at_terminal": (
                "Observed" if '"CollectiveStarting"' in target_log["text"] else "NotObserved"
            )
            if target_log["available"]
            else "UnknownLogsUnavailable",
        }


def finalize(run, record):
    """Finish a proven terminal incident without creating a new workload or grant."""
    view = run.request("GET", "workloads/" + record["submission"]["workload_id"], actor="alice")
    require(
        view["attempt_id"] == record["final"]["attempt_id"]
        and view["phase"] == "Finished"
        and view["outcome"] == "Failed"
        and view["release_state"] == "ReleaseVerified",
        "terminal incident changed",
    )
    attempt = view["attempt_id"]
    record["final"] = view
    # Re-read actual retained terminal objects; never synthesize an exit from a log event.
    current = run.objects("pods")
    require(
        {p["metadata"]["uid"] for p in current} == {p["metadata"]["uid"] for p in record["pods"]},
        "Pod identity changed",
    )
    record["pods"] = current
    run.validate_rank_loss(record)

    def trace():
        return [
            json.loads(line)
            for line in (run.here / "rank1-loss-effects.jsonl").read_text().splitlines()
        ]

    record["identity_verification"] = verify_identity(record, trace())
    run.settle(record)
    ledger = record["ledger"]
    run.fault_agent("rank1-loss", replay_attempt=attempt)
    import time

    time.sleep(1)
    run.settle(record)
    require(record["ledger"] == ledger, "duplicate settlement")
    require(
        verify_identity(record, trace()) == record["identity_verification"],
        "new create during finalization",
    )
    record["settlement_replay_unchanged"] = True
    durable(run.here / "rank1-loss-result.json", record)
    run.clean(attempt)
    record["cleanup"] = {"jobs": 0, "pods": 0, "services": 0, "podgroups": 0}
    record["finished_at"] = datetime.now(UTC).isoformat()
    durable(run.here / "rank1-loss-result.json", record)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["plan", "run", "resume-finalize"])
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--kubeconfig", type=Path)
    parser.add_argument("--stack-record", type=Path)
    args = parser.parse_args()
    here = args.directory.resolve()
    expected = plan(args.tag)
    if args.mode == "plan":
        here.mkdir(parents=True, mode=0o700, exist_ok=False)
        durable(here / "plan.json", expected)
        print(expected["manifest_sha256"])
        return
    require(
        args.kubeconfig is not None and args.stack_record is not None, "explicit cluster required"
    )
    require(json.loads((here / "plan.json").read_text()) == expected, "plan changed")
    resume = args.mode == "resume-finalize"
    require(
        resume or (not (here / "scope.json").exists() and not (here / "postgres").exists()),
        "fresh scope/DB required",
    )
    scope = TrainingScope(args.kubeconfig, here, args.tag)
    run, complete = None, False
    try:
        if resume:
            # No resubmission or remigration: complete only the stored terminal incident.
            result = json.loads((here / "rank1-loss-result.json").read_text())
            require(
                result.get("final", {}).get("phase") == "Finished"
                and result["final"]["outcome"] == "Failed"
                and result["final"]["release_state"] == "ReleaseVerified"
                and result.get("injection", {}).get("state") == "Confirmed",
                "only the same verified failed incident may be finalized",
            )
            scope.restore()
            renew(scope)
            run = ProbeRun(here, args.kubeconfig)
            open_existing(run)
            run.worker = run.start("worker")
            result = finalize(run, result)
        else:
            scope.preflight(json.loads(args.stack_record.read_text()), gpu=True)
            scope.prepare()
            scope.permission_check()
            run = ProbeRun(here, args.kubeconfig)
            run.open()
            result = run.scenario("rank1-loss", scope)
        durable(
            here / "summary.json",
            {
                "scenario": result["scenario"],
                "attempt_id": result["final"]["attempt_id"],
                "fault_acceptance": result["fault_acceptance"],
                "allocation_summary": result["allocation_summary"],
                "balance": run.cli("credit", "balance", PROJECT),
            },
        )
        scope.record["gpu_jobs"] = 2
        complete = True
    except BaseException as error:
        scope.record["error_type"] = type(error).__name__
        scope.record["retained_for_review"] = True
        scope.save()
        raise
    finally:
        if run:
            run.close()
        try:
            if complete:
                scope.cleanup()
                close_review_flags(scope.record)
                scope.save()
        finally:
            scope.admin.close()


if __name__ == "__main__":
    main()
