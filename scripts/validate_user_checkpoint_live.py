"""Explicit CPU user checkpoint acceptance; fresh scope/DB, no GPU or host changes."""

import argparse
import json
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

import psycopg
from gateway_live_scope import save
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.main import Transport
from gpu_platform_agent.report_relay import ReportTransport
from gpu_platform_agent.user_checkpoint_collector import submit as commit_checkpoint
from gpu_platform_agent.user_training_collector import UserTrainingCollector
from gpu_platform_agent.user_training_config import UserTrainingConfig
from gpu_platform_agent.user_training_jobs import UserTrainingJobs
from gpu_platform_agent.user_training_route import build_route
from user_checkpoint_live_plan import bootstrap, plan, results, spec, storage_id
from validate_lws_live import RANKS
from validate_user_training_live import TrainingRun, UserTrainingScope, one
from volcano_checkpoint_scope import CheckpointScope


class UserCheckpointScope(CheckpointScope, UserTrainingScope):
    def __init__(self, kubeconfig, here, tag):
        super().__init__(kubeconfig, here, tag)
        self.bodies = bootstrap(tag)

    def execution(self):
        values = UserTrainingScope.execution(self)
        if self.storage:
            values.update(
                checkpoint_profile="user-checkpoint-v1",
                references={
                    "storage": [
                        {
                            "storage_id": storage_id(self.tag),
                            "rank": rank,
                            "claim": {"name": row["claim_name"], "uid": row["claim_uid"]},
                            "volume": {"name": row["volume_name"], "uid": row["volume_uid"]},
                            "access_mode": "ReadWriteOnce",
                            "writable": True,
                        }
                        for rank, row in enumerate(self.storage["ranks"])
                    ],
                    "secrets": [],
                },
            )
        return UserTrainingConfig(values).values

    def configure_storage(self):
        save(self.here / "execution-config.json", self.execution())


class CheckpointRun(TrainingRun):
    tag: str

    def workload_spec(self, mode):
        return spec(self.tag, mode)

    @staticmethod
    def numerical_results(logs, mode):
        return results(logs, mode)

    @staticmethod
    def check_accounting(usage, credit, charge):
        if credit <= 0 or credit != charge or usage[0] <= 0 or usage[1] != 0:
            raise ValueError("Credit/CPU ledger mismatch")

    def open(self, **kwargs):
        if self.directory.exists() or self.db.data.exists():
            raise ValueError("fresh checkpoint DB and agent required")
        super().open(**kwargs)

    def stage(self, mode, row=None):
        if row is None:
            path = self.here / (mode + "-spec.json")
            save(path, self.workload_spec(mode))
            row = self.cli("user-workload", "submit", str(path), "--key", mode, actor="alice")
        row = self.cli(
            "user-workload",
            "start",
            row["id"],
            "--revision",
            str(row["revision"]),
            "--key",
            mode + "-start",
            actor="alice",
        )
        agent = self.start_agent()
        control = Transport(
            self.url,
            self.identity["agent_id"],
            (self.directory / "agent.token").read_text().strip(),
        )
        try:
            end, captured = time.monotonic() + 120, 0.0
            with UserTrainingCollector(self.directory, self.cfg, self.api) as collector:
                while time.monotonic() < end:
                    row = self.request("GET", "user-workloads/" + row["id"], actor="alice")
                    save(self.here / (mode + "-last.json"), row)
                    if time.monotonic() - captured >= 2:
                        self.capture_source(mode)
                        collector.collect()
                        collector.deliver(
                            control, lambda token: ReportTransport(self.url, token).send
                        )
                        captured = time.monotonic()
                    if row["execution"]["phase"] == "Finished":
                        break
                    time.sleep(0.5)
        finally:
            agent.terminate()
            agent.wait(10)
        execution = row["execution"]
        if (execution["phase"], execution["outcome"], execution["release_state"]) != (
            "Finished",
            "Succeeded",
            "ReleaseVerified",
        ):
            raise ValueError("retain source: successful two-rank release required")
        pods = self.api.request("GET", f"/api/v1/namespaces/{self.cfg['namespace']}/pods")["items"]
        if len(pods) != 2 or {p["spec"]["nodeName"] for p in pods} != {
            r["node_name"] for r in RANKS
        }:
            raise ValueError("both distinct worker Pods required")
        logs = [
            self.api.logs(self.cfg["namespace"], p["metadata"]["name"], "workload") for p in pods
        ]
        save(self.here / (mode + "-logs.json"), logs)
        values = self.numerical_results(logs, mode)
        with UserTrainingCollector(self.directory, self.cfg, self.api) as collector:
            collector.collect()
            if collector.deliver(control, lambda token: ReportTransport(self.url, token).send):
                raise ValueError("report delivery unresolved")
            own = [
                i
                for i in collector.snapshot()["items"]
                if i["attempt_id"] == execution["attempt_id"]
            ]
            expected = 5 if mode == "baseline" else 3
            if len(own) != 2 or any(
                i["lifecycle"] != "Retired" or i["collected_seq"] != expected for i in own
            ):
                raise ValueError("SDK report ACK/retirement mismatch")
            save(self.here / (mode + "-collection.json"), own)
        if mode != "baseline":
            receipt = commit_checkpoint(
                self.directory, self.cfg, self.api, control, execution["attempt_id"]
            )
            save(self.here / (mode + "-checkpoint-commit.json"), receipt)
            checkpoint = self.cli("user-workload", "checkpoints", row["id"], actor="alice")
            if checkpoint["state"] != "Restorable":
                raise ValueError("checkpoint rank barrier not Restorable")
            save(self.here / (mode + "-checkpoint.json"), checkpoint)
        record = {
            "submission": row,
            "values": values,
            "pods": [{"uid": p["metadata"]["uid"], "node": p["spec"]["nodeName"]} for p in pods],
        }
        save(self.here / (mode + "-result.json"), record)
        with CpuJournal(
            self.directory, UserTrainingJobs(self.api, self.cfg), inventory=True
        ) as journal:
            for _ in range(40):
                try:
                    journal.cleanup(execution["attempt_id"])
                    break
                except (ProtocolError, KubernetesError):
                    time.sleep(0.5)
            else:
                raise ValueError("terminal cleanup unresolved")
        print(mode + ": two ranks, reports, release and numerical result verified", flush=True)
        return record

    def run(self, scenario=None, resume=False):
        if scenario is not None or resume:
            raise ValueError("fresh bounded checkpoint journey only")
        self.configure()
        baseline = self.stage("baseline")
        saved = self.stage("save")
        source = saved["submission"]
        child = self.request(
            "POST",
            f"user-workloads/{source['id']}:restore",
            {"reason": "explicit user checkpoint continuation"},
            actor="alice",
            revision=source["revision"],
            key="restore",
        )
        save(self.here / "restore-intent.json", child)
        if child["execution_started"] or not 0 < child["remaining_ms"] < 60000:
            raise ValueError("remaining lifetime or explicit admission violated")
        restored = self.stage("restore", child["submission"])
        if {p["uid"] for p in saved["pods"]} & {p["uid"] for p in restored["pods"]}:
            raise ValueError("restore did not use new Pods")
        if [r["weight"] for r in baseline["values"]] != [r["weight"] for r in restored["values"]]:
            raise ValueError("restored model differs from uninterrupted baseline")
        with psycopg.connect(self.db.dsn) as conn:
            if one(conn, "SELECT count(*) FROM control.reservations WHERE state<>'Released'")[0]:
                raise ValueError("reservation remains")
            holds = conn.execute(
                "SELECT state,unconsumed_microcredits,provisional_microcredits,finalized_microcredits FROM control.credit_holds"
            ).fetchall()
            if len(holds) != 3 or any(s != "Released" or u or p for s, u, p, _ in holds):
                raise ValueError("Credit holds not finalized")
            credit = sum(r[3] for r in holds)
            charge = abs(
                one(
                    conn,
                    "SELECT coalesce(sum(amount_microcredits),0) FROM control.credit_postings WHERE kind='Charge'",
                )[0]
            )
            usage = one(conn, "SELECT sum(cpu_millicore_ms),sum(gpu_ms) FROM control.ledger")
            self.check_accounting(usage, credit, charge)
        save(
            self.here / "summary.json",
            {
                "accepted": True,
                "finished_at": datetime.now(UTC).isoformat(),
                "gpu_ms": usage[1],
                "cpu_millicore_ms": usage[0],
                "credit_microcredits": credit,
                "holds_released": 3,
                "remaining_ms": child["remaining_ms"],
                "cases": [baseline, saved, restored],
            },
        )


def main(
    *, scope_type=UserCheckpointScope, run_type=CheckpointRun, make_plan=plan, description=__doc__
):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--expected-plan-sha256")
    parser.add_argument("--kubeconfig", type=Path)
    parser.add_argument("--stack-record", type=Path)
    args = parser.parse_args()
    reviewed = make_plan(args.tag)
    if args.execute and (
        args.expected_plan_sha256 != reviewed["sha256"]
        or not args.kubeconfig
        or not args.stack_record
    ):
        parser.error("execution requires exact plan hash, kubeconfig and stack record")
    here = args.directory.resolve()
    here.mkdir(mode=0o700, parents=False, exist_ok=False)
    save(here / "plan.json", reviewed)
    if not args.execute:
        print(json.dumps({"sha256": reviewed["sha256"], "bounds": reviewed["body"]["bounds"]}))
        return
    scope = scope_type(args.kubeconfig, here, args.tag)
    run, accepted = None, False
    try:
        scope.preflight(json.loads(args.stack_record.read_text()))
        scope.prepare_storage()
        scope.probe_all()
        cfg = scope.execution()
        save(
            here / "route.json",
            build_route(cfg, (datetime.now(UTC) + timedelta(minutes=15)).isoformat()),
        )
        run = run_type(here)
        run.tag = args.tag
        run.open()
        run.run()
        scope.record["gpu_jobs"] = (
            reviewed["body"]["bounds"]["training_rank_jobs"]
            if reviewed["body"]["bounds"]["gpu"]
            else 0
        )
        scope.save()
        accepted = True
    finally:
        try:
            if run:
                run.close()
            if accepted:
                scope.cleanup()
            else:
                scope.record["retained_after_failure"] = True
                scope.save()
        finally:
            scope.admin.close()


if __name__ == "__main__":
    main()
