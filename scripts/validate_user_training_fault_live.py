"""Opt-in bounded CPU training lifecycle matrix with live reporting and Credit."""

import argparse
import json
import sqlite3
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import psycopg
from gateway_live_scope import save
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.main import Transport
from gpu_platform_agent.report_relay import ReportTransport
from gpu_platform_agent.user_training_collector import UserTrainingCollector
from gpu_platform_agent.user_training_jobs import UserTrainingJobs
from gpu_platform_agent.user_training_route import build_route
from user_training_fault_plan import CASES, fault_workload, plan
from validate_user_training_live import TrainingRun, UserTrainingScope, one


class FaultRun(TrainingRun):
    selected_cases = list(CASES)

    def restart_ready(self, attempt, pods, row):
        if row["execution"]["phase"] != "Running":
            return False
        with sqlite3.connect(
            (self.directory / "journal.sqlite3").as_uri() + "?mode=ro", uri=True
        ) as conn:
            found = conn.execute(
                "SELECT state FROM executions WHERE attempt_id=?", (attempt,)
            ).fetchone()
        if not found:
            return False
        state = json.loads(found[0])
        return (
            len(state.get("ranks", [])) == 2
            and all(r.get("activation_observed") for r in state["ranks"])
            and sorted(state["pod_uids"]) == sorted(p["metadata"]["uid"] for p in pods)
        )

    def run(self):
        self.configure()
        record: dict[str, Any] = {
            "accepted": False,
            "started_at": datetime.now(UTC).isoformat(),
            "cases": [],
        }
        save(self.here / "fault-result.json", record)
        control = Transport(
            self.url,
            self.identity["agent_id"],
            (self.directory / "agent.token").read_text().strip(),
        )
        for case in self.selected_cases:
            expected = CASES[case]
            path = self.here / (case + ".json")
            save(path, fault_workload(case))
            row = self.cli(
                "user-workload", "submit", str(path), "--key", "submit-" + case, actor="alice"
            )
            row = self.cli(
                "user-workload",
                "start",
                row["id"],
                "--revision",
                "1",
                "--key",
                "start-" + case,
                actor="alice",
            )
            attempt = row["execution"]["attempt_id"]
            agent = self.start_agent()
            acted = False
            before_uids = None
            progress_samples = []
            end = time.monotonic() + 130
            with UserTrainingCollector(self.directory, self.cfg, self.api) as collector:
                while time.monotonic() < end:
                    self.capture_source(case)
                    pods = json.loads((self.here / f"target-{case}-pods.json").read_text())
                    running = len(pods) == 2 and all(
                        p.get("status", {}).get("phase") == "Running" for p in pods
                    )
                    if (
                        running
                        and not acted
                        and case == "restart"
                        and self.restart_ready(attempt, pods, row)
                    ):
                        before_uids = sorted(p["metadata"]["uid"] for p in pods)
                        agent.kill()
                        agent.wait(10)
                        save(
                            self.here / "restart-action.json",
                            {
                                "signal": "SIGKILL",
                                "pod_uids": before_uids,
                                "at": datetime.now(UTC).isoformat(),
                            },
                        )
                        time.sleep(2)
                        agent = self.start_agent()
                        acted = True
                    collector.collect()
                    errors = collector.deliver(
                        control, lambda token: ReportTransport(self.url, token).send
                    )
                    snapshot = collector.snapshot()
                    save(self.here / (case + "-collection.json"), snapshot)
                    row = self.request("GET", "user-workloads/" + row["id"], actor="alice")
                    progress = self.request(
                        "GET", "user-workloads/" + row["id"] + "/progress", actor="alice"
                    )
                    progress_samples.append(
                        {
                            "phase": row["execution"]["phase"],
                            "delivery_errors": errors,
                            "progress": progress,
                        }
                    )
                    save(self.here / (case + "-progress.json"), progress_samples)
                    record["last_observed"] = row
                    save(self.here / "fault-result.json", record)
                    if (
                        running
                        and not acted
                        and case == "cancel"
                        and len(progress["ranks"]) == 2
                        and all(r.get("latest") for r in progress["ranks"])
                    ):
                        row = self.cli(
                            "user-workload",
                            "cancel",
                            row["id"],
                            "--revision",
                            str(row["revision"]),
                            "--key",
                            "cancel-live",
                            "--reason",
                            "bounded CPU lifecycle acceptance",
                            actor="alice",
                        )
                        acted = True
                    if row["execution"]["phase"] == "Finished":
                        break
                    time.sleep(1)
                agent.terminate()
                agent.wait(10)
                ex = row["execution"]
                if (
                    ex["phase"] != "Finished"
                    or ex["outcome"] != expected
                    or ex["release_state"] != "ReleaseVerified"
                ):
                    raise ValueError("retain source: unexpected lifecycle/release result")
                if case in {"cancel", "restart"} and not acted:
                    raise ValueError("required action was not exercised")
                self.capture_source(case)
                pods = self.api.request("GET", f"/api/v1/namespaces/{self.cfg['namespace']}/pods")[
                    "items"
                ]
                jobs = self.api.request(
                    "GET", f"/apis/batch/v1/namespaces/{self.cfg['namespace']}/jobs"
                )["items"]
                save(self.here / (case + "-terminal.json"), {"pods": pods, "jobs": jobs})
                if len(pods) != 2 or len(jobs) != 2:
                    raise ValueError("exactly two retained ranks required")
                if {p["spec"]["nodeName"] for p in pods} != {"workstation1", "spark-6bd6"}:
                    raise ValueError("distinct expected worker nodes required")
                sources = [
                    json.loads(
                        (self.here / ("source-" + p["metadata"]["uid"] + ".json")).read_text()
                    )["logs"]
                    for p in pods
                ]
                if any("USER_CPU_FAULT_READY " not in text for text in sources):
                    raise ValueError("both actual Gloo collective markers required")
                if case == "restart" and any(
                    "USER_CPU_FAULT_COMPLETE " not in text for text in sources
                ):
                    raise ValueError("restart completion markers missing")
                if case == "rank-failure" and not any(
                    "deliberate user rank1 failure" in text for text in sources
                ):
                    raise ValueError("deliberate rank exception not observed")
                if case == "deadline" and not any(
                    c.get("reason") == "DeadlineExceeded" and c.get("status") == "True"
                    for j in jobs
                    for c in j.get("status", {}).get("conditions", [])
                ):
                    raise ValueError("native deadline evidence missing")
                if before_uids and before_uids != sorted(p["metadata"]["uid"] for p in pods):
                    raise ValueError("agent restart replaced a Pod")
                collector.collect()
                if collector.deliver(control, lambda token: ReportTransport(self.url, token).send):
                    raise ValueError("report delivery unresolved")
                own = [i for i in collector.snapshot()["items"] if i["attempt_id"] == attempt]
                if len(own) != 2 or any(i["pending"] or i["collected_seq"] < 1 for i in own):
                    raise ValueError("missing acknowledged source reports")
                for item in own:
                    if item["lifecycle"] == "Active":
                        if case == "restart":
                            raise ValueError("normal completion stream not sealed")
                        collector.lifecycle.prepare(
                            item["producer_id"],
                            "Quarantined",
                            "terminal CPU fault source archived without complete seal",
                        )
                        collector.lifecycle.finish(item["producer_id"], control)
                own = [i for i in collector.snapshot()["items"] if i["attempt_id"] == attempt]
                save(self.here / (case + "-retirement.json"), own)
                with CpuJournal(
                    self.directory, UserTrainingJobs(self.api, self.cfg), inventory=True
                ) as journal:
                    saved = json.loads(
                        journal.c.execute(
                            "SELECT state FROM executions WHERE attempt_id=?", (attempt,)
                        ).fetchone()[0]
                    )
                    save(self.here / (case + "-journal.json"), saved)
                    for _ in range(40):
                        try:
                            journal.cleanup(attempt)
                            break
                        except (ProtocolError, KubernetesError):
                            time.sleep(0.5)
                    else:
                        raise ValueError("terminal cleanup unresolved")
                record["cases"].append(
                    {
                        "case": case,
                        "execution": ex,
                        "pod_uids": sorted(p["metadata"]["uid"] for p in pods),
                        "report_retirement": own,
                        "restart_preserved_uids": before_uids is not None,
                        "training_stop_cause": saved.get("training_stop_cause"),
                    }
                )
                save(self.here / "fault-result.json", record)
                print(
                    case
                    + ": "
                    + expected
                    + "/ReleaseVerified; reports archived and scope jobs cleaned",
                    flush=True,
                )
        with psycopg.connect(self.db.dsn) as c:
            holds = c.execute(
                "SELECT state,unconsumed_microcredits,provisional_microcredits,finalized_microcredits FROM control.credit_holds"
            ).fetchall()
            if len(holds) != len(self.selected_cases) or any(
                s != "Released" or u != 0 or p != 0 for s, u, p, _ in holds
            ):
                raise ValueError("unreleased Credit hold")
            credit = sum(h[3] for h in holds)
            charge = abs(
                one(
                    c,
                    "SELECT coalesce(sum(amount_microcredits),0) FROM control.credit_postings WHERE kind='Charge'",
                )[0]
            )
            usage = one(c, "SELECT sum(cpu_millicore_ms),sum(gpu_ms) FROM control.ledger")
            if (
                credit <= 0
                or credit != charge
                or usage[0] <= 0
                or usage[1] != 0
                or one(c, "SELECT count(*) FROM control.reservations WHERE state<>'Released'")[0]
            ):
                raise ValueError("accounting mismatch")
            record.update(credit_microcredits=credit, cpu_millicore_ms=usage[0], gpu_ms=usage[1])
        record.update(accepted=True, finished_at=datetime.now(UTC).isoformat())
        save(self.here / "fault-result.json", record)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory", type=Path, required=True)
    p.add_argument("--tag", required=True)
    p.add_argument("--kubeconfig", type=Path)
    p.add_argument("--stack-record", type=Path)
    p.add_argument("--execute", action="store_true")
    p.add_argument("--expected-plan-sha256")
    p.add_argument("--case", choices=list(CASES), action="append")
    args = p.parse_args()
    reviewed = plan(args.tag, args.case)
    if args.execute and (
        reviewed["sha256"] != args.expected_plan_sha256
        or not args.kubeconfig
        or not args.stack_record
    ):
        p.error("explicit kubeconfig, stack record and exact plan SHA required")
    args.directory.mkdir(mode=0o700, parents=False, exist_ok=False)
    save(args.directory / "plan.json", reviewed)
    if not args.execute:
        print(json.dumps({"sha256": reviewed["sha256"], "bounds": reviewed["body"]["bounds"]}))
        return
    scope = UserTrainingScope(args.kubeconfig, args.directory.resolve(), args.tag)
    run = None
    accepted = False
    try:
        scope.preflight(json.loads(args.stack_record.read_text()))
        scope.prepare()
        cfg = json.loads((args.directory / "execution-config.json").read_text())
        save(
            args.directory / "route.json",
            build_route(cfg, (datetime.now(UTC) + timedelta(minutes=15)).isoformat()),
        )
        run = FaultRun(args.directory.resolve())
        run.selected_cases = args.case or list(CASES)
        run.open()
        run.run()
        accepted = True
    finally:
        if run:
            run.close()
        if accepted:
            scope.cleanup()
        else:
            scope.record["retained_after_failure"] = True
            scope.save()


if __name__ == "__main__":
    main()
