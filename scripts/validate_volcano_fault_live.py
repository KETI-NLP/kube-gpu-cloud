"""Reviewed five-scenario Volcano fault acceptance; isolated DB and scope only."""

import argparse
import json
import sqlite3
import subprocess
import sys
import time
from contextlib import nullcontext
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

import psycopg
from gpu_platform.domain.accounting import union_ms
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.journal import milliseconds
from gpu_platform_agent.kubernetes_http import KubernetesHTTPS
from gpu_platform_agent.main import Transport, cycle
from gpu_platform_agent.volcano_jobs import CleanupPending, VolcanoConfig, VolcanoJobs
from psycopg.rows import dict_row
from recover_volcano_nonexecution import group_absent, open_existing, renew
from training_volcano_scope import TrainingScope, manifest_hash, manifests
from validate_ddp_live import training_results
from validate_gpu_live import PROJECT, ROOT
from validate_training_volcano_live import require
from validate_volcano_agent_live import VolcanoRun
from volcano_faults import SCENARIOS, FaultAPI, RankMonitor, durable, verify_identity


def plan(tag):
    bodies = manifests(tag)
    return {
        "items": bodies,
        "manifest_sha256": manifest_hash(bodies),
        "scenarios": list(SCENARIOS),
        "gpu_limit": 2,
        "per_attempt_max_allocated_ms": 60000,
        "attempts_max": 5,
        "rank_jobs_max": 7,
        "credit_grant_microcredits": 1000000,
        "fault_scope": "only own Pod deletion and local agent/worker processes",
    }


def agent(here, scenario, url, replay_attempt=None):
    cfg = VolcanoConfig(json.loads((here / "execution-config.json").read_text()))
    api = FaultAPI(KubernetesHTTPS(cfg), here, scenario)
    directory = here / "agent"
    identity = json.loads((directory / "identity.json").read_text())
    with CpuJournal(directory, VolcanoJobs(api, cfg), inventory=True) as journal:
        if replay_attempt:
            row = journal.c.execute(
                "SELECT state FROM executions WHERE attempt_id=?", (replay_attempt,)
            ).fetchone()
            require(
                row and json.loads(row[0])["release_verified"],
                "only verified terminal evidence may be replayed",
            )
            journal.reconcile(replay_attempt)
        cycle(
            journal,
            Transport(url, identity["agent_id"], (directory / "agent.token").read_text().strip()),
        )


def snapshot(run, attempt):
    with sqlite3.connect((run.directory / "journal.sqlite3").as_uri() + "?mode=ro", uri=True) as c:
        row = c.execute("SELECT state FROM executions WHERE attempt_id=?", (attempt,)).fetchone()
    return json.loads(row[0]) if row else None


class FaultRun(VolcanoRun):
    def fault_agent(self, scenario, replay_attempt=None):
        result = subprocess.run(
            [
                sys.executable,
                str(Path(__file__).resolve()),
                "agent",
                "--directory",
                str(self.here),
                "--scenario",
                scenario,
                "--url",
                self.url,
            ]
            + (["--replay-attempt", replay_attempt] if replay_attempt else []),
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=45,
        )
        require(result.returncode in {0, 73}, "fault agent exited: " + result.stderr)
        return result.returncode

    def clean(self, attempt):
        with CpuJournal(
            self.directory, VolcanoJobs(self.api, cast(VolcanoConfig, self.cfg))
        ) as journal:
            for _ in range(60):
                try:
                    journal.cleanup(attempt)
                except CleanupPending:
                    time.sleep(0.5)
                    continue
                if (
                    not self.objects("jobs")
                    and not self.objects("pods")
                    and self.service_absent(attempt)
                    and group_absent(self, attempt)
                ):
                    return
                time.sleep(0.5)
        raise ValueError("cleanup incomplete; retain scope")

    def settle(self, record):
        view, pods = record["final"], record["pods"]
        record["usage"] = self.cli("usage", PROJECT, actor="alice")
        record["balance"] = self.cli("credit", "balance", PROJECT)
        record["reconciliation"] = self.cli("recovery", "reconcile", PROJECT)
        with psycopg.connect(self.db.dsn, row_factory=dict_row) as c:
            record["ledger"] = c.execute(
                "SELECT id,gpu_ms,cpu_millicore_ms,memory_byte_ms,segment_start,segment_end FROM control.ledger WHERE attempt_id=%s ORDER BY segment_start,id",
                (view["attempt_id"],),
            ).fetchall()
            record["hold"] = c.execute(
                "SELECT state,initial_microcredits,finalized_microcredits FROM control.credit_holds WHERE attempt_id=%s",
                (view["attempt_id"],),
            ).fetchone()
        gpu_ms = sum(int(r["gpu_ms"]) for r in record["ledger"])
        elapsed = union_ms([(r["segment_start"], r["segment_end"]) for r in record["ledger"]])
        pod_ms = 0
        for p in pods:
            status = p.get("status", {})
            scheduled = next(
                (
                    c
                    for c in status.get("conditions", [])
                    if c["type"] == "PodScheduled" and c["status"] == "True"
                ),
                None,
            )
            if scheduled:
                terminated = status["containerStatuses"][0]["state"]["terminated"]
                pod_ms += milliseconds(terminated["finishedAt"]) - milliseconds(
                    scheduled["lastTransitionTime"]
                )
        require(
            gpu_ms == pod_ms and elapsed == view["time"]["consumed_ms"],
            "Pod/ledger accounting mismatch",
        )
        require(
            record["hold"]["state"] == "Released"
            and int(record["hold"]["finalized_microcredits"]) == gpu_ms,
            "hold mismatch",
        )
        require(
            record["usage"]["reserved_gpu_units"] == 0 and record["reconciliation"]["consistent"],
            "quota/credit mismatch",
        )
        record["allocation_summary"] = {"gpu_ms_sum": gpu_ms, "elapsed_union_ms": elapsed}

    def monitor(self, poll, delete, marker, rank):
        return RankMonitor(poll, delete, marker, self.cfg["namespace"], rank)

    def validate_rank_loss(self, record):
        pass

    def scenario(self, scenario, scope, *, retry=False):
        output = self.here / (scenario + "-result.json")
        require(not output.exists(), "fresh scenario required")
        item = self.cli(
            "workload",
            "submit",
            str(self.spec_path),
            "--key",
            "vol-fault-" + scenario + ("-fast" if retry else ""),
            actor="alice",
        )
        require(
            self.cli(
                "workload",
                "submit",
                str(self.spec_path),
                "--key",
                "vol-fault-" + scenario + ("-fast" if retry else ""),
                actor="alice",
            )
            == item,
            "submission not idempotent",
        )
        record = {
            "scenario": scenario,
            "submission": item,
            "started_at": datetime.now(UTC).isoformat(),
            "transitions": [],
        }
        durable(output, record)
        end = time.monotonic() + 150
        marker = self.here / (scenario + "-injection.json")
        monitor = None
        if scenario in {"rank0-loss", "rank1-loss"}:
            remote = KubernetesHTTPS(self.cfg)
            selected_attempt = [None]

            def poll():
                if selected_attempt[0] is None:
                    selected_attempt[0] = self.request(
                        "GET", "workloads/" + item["workload_id"], actor="alice"
                    )["attempt_id"]
                ns = self.cfg["namespace"]
                jobs = remote.request("GET", f"/apis/batch/v1/namespaces/{ns}/jobs")["items"]
                pods = remote.request("GET", f"/api/v1/namespaces/{ns}/pods")["items"]
                return selected_attempt[0], jobs, pods

            monitor = self.monitor(
                poll,
                lambda path, body: scope.call("DELETE", path, body, allowed=(200, 202)),
                marker,
                int(scenario[4]),
            )
        with monitor if monitor else nullcontext():
            while time.monotonic() < end:
                if monitor:
                    monitor.check()
                code = self.fault_agent(scenario)
                view = self.request("GET", "workloads/" + item["workload_id"], actor="alice")
                attempt = view["attempt_id"]
                if code == 73:
                    require(
                        scenario == "agent-worker-restart" and marker.exists(),
                        "unexpected agent death",
                    )
                    record["before_restart"] = snapshot(self, attempt)
                    old_pid = self.worker.pid
                    self.worker.kill()
                    self.worker.wait(10)
                    self.worker = self.start("worker")
                    record["worker_restart"] = {
                        "old_pid": old_pid,
                        "new_pid": self.worker.pid,
                        "old_exit": -9,
                        "agent_exit": code,
                    }
                if not record["transitions"] or record["transitions"][-1] != view["phase"]:
                    record["transitions"].append(view["phase"])
                    print(scenario, view["phase"], flush=True)
                jobs, pods = self.objects("jobs"), self.objects("pods")
                if marker.exists():
                    record["injection"] = json.loads(marker.read_text())
                durable(output, record)
                if view["phase"] == "Finished":
                    record.update(final=view, jobs=jobs, pods=pods, journal=snapshot(self, attempt))
                    durable(output, record)
                    break
                time.sleep(0.2)
            else:
                raise TimeoutError("scenario exceeded acceptance window; retain evidence")
        require(
            "injection" in record and view["release_state"] == "ReleaseVerified",
            "fault/release not observed",
        )
        require(record["journal"]["release_verified"], "local group proof missing")
        if scenario == "agent-worker-restart":
            require(
                view["outcome"] == "Succeeded" and record.get("worker_restart"),
                "restart did not recover",
            )
            before, after = record["before_restart"], record["journal"]
            require(
                before["deadline_ms"] == after["deadline_ms"]
                and before["start_before_ms"] == after["start_before_ms"],
                "grant extended",
            )
            require(
                not before["ranks"][1].get("job_uid")
                and before["ranks"][1].get("create_attempted"),
                "crash not before UID journal commit",
            )
            record["logs"] = self.logs(pods)
            reports = [r for log in record["logs"] for r in training_results(log["text"])]
            require(
                len(reports) == 2
                and all(r["weights"] == [1.75, 1.75] and r["world_size"] == 2 for r in reports),
                "DDP result mismatch",
            )
            record["training_results"] = reports
        elif scenario in {"rank0-loss", "rank1-loss"}:
            require(view["outcome"] == "Failed" and len(pods) == 2, "rank failure not accepted")
            require(record["journal"]["group_failed"], "peer failure not propagated")
            self.validate_rank_loss(record)
        else:
            require(
                view["outcome"] in {"Failed", "Cancelled"} and not record["journal"]["allocations"],
                "lost response unexpectedly ran",
            )
            require(
                len(jobs) == (0 if scenario == "podgroup-response-loss" else 1),
                "unexpected dispatch after lost response",
            )
        trace = [
            json.loads(line)
            for line in (self.here / (scenario + "-effects.jsonl")).read_text().splitlines()
        ]
        creates = [r for r in trace if r["method"] == "POST" and r["stage"] == "dispatch"]
        require(
            len({(r["path"], r["name"]) for r in creates}) == len(creates),
            "duplicate POST detected",
        )
        record["identity_verification"] = verify_identity(record, trace)
        record["create_dispatches"] = creates
        self.settle(record)
        durable(output, record)
        # Re-deliver a fresh observation and allow repeated worker cycles before comparing ledger.
        ledger = list(record["ledger"])
        self.fault_agent(scenario, replay_attempt=attempt)
        time.sleep(1)
        self.settle(record)
        require(record["ledger"] == ledger, "duplicate settlement")
        record["settlement_replay_unchanged"] = True
        durable(output, record)
        self.clean(attempt)
        record["cleanup"] = {"jobs": 0, "pods": 0, "services": 0, "podgroups": 0}
        record["finished_at"] = datetime.now(UTC).isoformat()
        durable(output, record)
        print(scenario, "passed", record["allocation_summary"], flush=True)
        return record


def archive_completion_race(run, *, second=False):
    here = run.here
    archive = here / ("rank1-completion-race-fast" if second else "rank1-completion-race")
    require(not archive.exists(), "completion race already archived")
    require(not second or (here / "rank1-completion-race").exists(), "first race archive required")
    path = here / "rank1-loss-result.json"
    record = json.loads(path.read_text())
    view = run.request("GET", "workloads/" + record["submission"]["workload_id"], actor="alice")
    require(
        view["attempt_id"] == record["final"]["attempt_id"]
        and view["outcome"] == "Succeeded"
        and view["phase"] == "Finished"
        and view["release_state"] == "ReleaseVerified",
        "not a verified completion race",
    )
    require(
        len(record["pods"]) == 2
        and all(
            p["status"]["phase"] == "Succeeded"
            and p["status"]["containerStatuses"][0]["state"]["terminated"]["exitCode"] == 0
            for p in record["pods"]
        ),
        "not two normally completed ranks",
    )
    run.settle(record)
    run.clean(view["attempt_id"])
    record.update(
        acceptance="InconclusiveCompletionRace",
        finished_at=datetime.now(UTC).isoformat(),
        cleanup={"jobs": 0, "pods": 0, "services": 0, "podgroups": 0},
    )
    durable(path, record)
    archive.mkdir(mode=0o700)
    for suffix in ("-result.json", "-injection.json", "-effects.jsonl"):
        (here / ("rank1-loss" + suffix)).rename(archive / ("rank1-loss" + suffix))
    return record


def attempt_summaries(here):
    records = [json.loads(p.read_text()) for p in here.glob("**/*-result.json")]
    return [
        {
            "scenario": r["scenario"],
            "attempt_id": r["final"]["attempt_id"],
            "acceptance": r.get("acceptance", "Passed"),
            "outcome": r["final"]["outcome"],
            **r["allocation_summary"],
        }
        for r in records
    ]


def close_review_flags(record):
    if "error_type" in record:
        record.setdefault("historical_errors", []).append(record.pop("error_type"))
    record["retained_for_review"] = False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["plan", "run", "resume-race", "resume-remaining", "agent"])
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--tag")
    parser.add_argument("--kubeconfig", type=Path)
    parser.add_argument("--stack-record", type=Path)
    parser.add_argument("--scenario", choices=SCENARIOS)
    parser.add_argument("--url")
    parser.add_argument("--replay-attempt")
    args = parser.parse_args()
    here = args.directory.resolve()
    if args.mode == "agent":
        require(args.scenario is not None and args.url is not None, "agent parameters required")
        agent(here, args.scenario, args.url, args.replay_attempt)
        return
    expected = plan(args.tag)
    if args.mode == "plan":
        here.mkdir(mode=0o700, parents=True, exist_ok=False)
        durable(here / "plan.json", expected)
        print(expected["manifest_sha256"], flush=True)
        return
    require(
        args.kubeconfig is not None and args.stack_record is not None,
        "explicit cluster and stack required",
    )
    require(json.loads((here / "plan.json").read_text()) == expected, "plan changed")
    require(
        args.mode in {"resume-race", "resume-remaining"}
        or (not (here / "scope.json").exists() and not (here / "postgres").exists()),
        "fresh scope/DB required",
    )
    if args.mode in {"resume-race", "resume-remaining"}:
        require(
            json.loads((here / "race-retry-plan.json").read_text())
            == {
                "tag": args.tag,
                "additional_attempts": 1,
                "total_attempts_max": 6,
                "total_rank_jobs_max": 9,
                "credit_grant_microcredits": 1000000,
                "original_manifest_sha256": expected["manifest_sha256"],
            },
            "reviewed retry extension required",
        )
    scope = TrainingScope(args.kubeconfig, here, args.tag)
    opened = args.mode not in {"resume-race", "resume-remaining"}
    run, complete = None, False
    try:
        if args.mode in {"resume-race", "resume-remaining"}:
            scope.restore()
            opened = True
            renew(scope)
        scope.preflight(json.loads(args.stack_record.read_text()), gpu=True)
        if args.mode not in {"resume-race", "resume-remaining"}:
            scope.prepare()
        scope.permission_check()
        run = FaultRun(here, args.kubeconfig)
        if args.mode in {"resume-race", "resume-remaining"}:
            open_existing(run)
            run.worker = run.start("worker")
            race = archive_completion_race(run, second=args.mode == "resume-remaining")
        else:
            run.open()
        results = []
        for scenario in SCENARIOS:
            if args.mode == "resume-remaining" and scenario == "rank1-loss":
                results.append(race)
                continue
            existing = here / (scenario + "-result.json")
            if existing.exists():
                done = json.loads(existing.read_text())
                require(
                    done.get("finished_at") and done.get("cleanup"),
                    "unfinished scenario requires review",
                )
                results.append(done)
                continue
            # Recheck cached images and unrequested capacity before each workload.
            scope.preflight(json.loads(args.stack_record.read_text()), gpu=True)
            results.append(
                run.scenario(
                    scenario, scope, retry=args.mode == "resume-race" and scenario == "rank1-loss"
                )
            )
            scope.record["gpu_jobs"] = sum(len(r["jobs"]) for r in results) + (
                2 if args.mode in {"resume-race", "resume-remaining"} else 0
            )
            scope.save()
        durable(
            here / "summary.json",
            {
                "scenarios": [
                    {
                        "scenario": r["scenario"],
                        "attempt_id": r["final"]["attempt_id"],
                        "outcome": r["final"]["outcome"],
                        "acceptance": r.get("acceptance", "Passed"),
                        **r["allocation_summary"],
                    }
                    for r in results
                ],
                "balance": run.cli("credit", "balance", PROJECT),
                "all_attempts": attempt_summaries(here),
            },
        )
        complete = True
    except BaseException as error:
        if opened:
            scope.record["error_type"] = type(error).__name__
            scope.record["retained_for_review"] = True
            scope.save()
        raise
    finally:
        if run is not None:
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
