"""Opt-in v4 checkpoint/report/lineage integration and collector crash recovery."""

import argparse
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

import psycopg
from gpu_platform_sdk.checkpoint_reporting import checkpoint_progress
from psycopg.rows import dict_row
from validate_checkpoints_live import CheckpointRun
from validate_ddp_live import DdpRun
from validate_gpu_live import ROOT, save
from validate_pod_reports_live import ReportingRun


class CheckpointReportingRun(CheckpointRun, ReportingRun):
    spec_path = ROOT / "examples/ddp-checkpoint-report-workload.json"

    def collect_process(self, expected=None):
        return ReportingRun.collect_process(self, expected)

    def start_execution(self):
        with (self.here / "execution-agent.log").open("a") as log:
            self.execution = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "gpu_platform_agent.main",
                    "run",
                    "--directory",
                    str(self.directory),
                    "--kubernetes-config",
                    str(self.here / "execution-config.json"),
                    "--url",
                    self.url,
                ],
                cwd=ROOT,
                stdout=log,
                stderr=log,
            )
        self.processes.append(self.execution)

    def stop_execution(self):
        if self.execution.poll() is None:
            self.execution.terminate()
            self.execution.wait(10)

    def agent(self, crash=False, attempt=None):
        if attempt:
            return DdpRun.agent(self, crash, attempt)
        assert self.execution.poll() is None, "independent execution agent stopped"
        self.report_cycle()

    def stage(self, name, submitted=None):
        self.outage = name == "restore"
        self.injected = False
        self.report_checks = {"snapshots": [], "progress": [], "outage": self.outage}
        registry = self.directory / "pod-reports/registry.sqlite"
        self.excluded_report_attempts = set()
        if registry.exists():
            with sqlite3.connect(f"file:{registry}?mode=ro", uri=True) as c:
                self.excluded_report_attempts = {
                    json.loads(row[0])["attempt_id"]
                    for row in c.execute("SELECT identity FROM producers")
                }
        self.start_execution()
        try:
            record = super().stage(name, submitted)
            assert not self.outage or self.injected
            return record
        finally:
            self.stop_execution()
            save(self.here / (self.label + name + "-report-observations.json"), self.report_checks)

    def finish_cleanup(self, record, output):
        self.stop_execution()
        snapshot = self.collect_process()
        aid, wid = record["final"]["attempt_id"], record["final"]["id"]
        contract = checkpoint_progress(record["scenario"])
        ranks = [r for r in snapshot["items"] if r["attempt_id"] == aid]
        count = contract["end"] - contract["baseline"] + 1
        assert len(ranks) == 2 and all(
            r["complete"] and not r["pending"] and r["collected_seq"] == count for r in ranks
        )
        with psycopg.connect(self.db.dsn, row_factory=dict_row) as c:
            reports = c.execute(
                "SELECT p.rank,r.seq,r.body FROM control.progress_reports r JOIN control.report_producers p ON p.id=r.producer_id WHERE p.attempt_id=%s ORDER BY p.rank,r.seq",
                (aid,),
            ).fetchall()
            revoked = c.execute(
                "SELECT count(*) AS n FROM control.report_revocations v JOIN control.report_producers p ON p.id=v.producer_id WHERE p.attempt_id=%s",
                (aid,),
            ).fetchone()["n"]
        assert len(reports) == count * 2 and revoked == 2
        assert [r["body"]["completed"] for r in reports] == list(
            range(contract["baseline"], contract["end"] + 1)
        ) * 2
        with sqlite3.connect(self.directory / "pod-reports/registry.sqlite") as c:
            assert all(
                token is None
                for identity, token in c.execute("SELECT identity,token FROM producers")
                if json.loads(identity)["attempt_id"] == aid
            )
        page = self.cli("workload", "reports", wid, "--rank", "0", "--limit", "2", actor="alice")
        assert len(page["items"]) == 2 and page["next_after_seq"] == 2
        progress = self.cli("workload", "progress", wid, actor="alice")
        assert (
            progress["execution_progress"]["completed_this_attempt"]
            == contract["end"] - contract["baseline"]
        )
        lineage = self.cli("workload", "lineage", wid, actor="alice")
        assert not lineage["totals"]["provisional"]
        if record["scenario"] == "restore":
            assert len(lineage["items"]) == 2
            assert lineage["totals"]["original_limit_ms"] == 60000
            assert lineage["items"][1]["baseline_step"] == 2
            assert int(lineage["totals"]["charged_microcredits"]) == int(
                lineage["totals"]["settled_gpu_ms"]
            )
            parent = lineage["root_workload_id"]
            parent_view = self.cli("workload", "lineage", parent, actor="alice")
            assert (
                parent_view["items"] == lineage["items"]
                and parent_view["totals"] == lineage["totals"]
            )
        self.report_checks.update(
            reports=reports,
            revoked=revoked,
            tokens_removed=True,
            page=page,
            final_progress=progress,
        )
        record["pod_reports"] = self.report_checks
        record["lineage"] = lineage
        save(output, record)
        DdpRun.finish_cleanup(self, record, output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--kubeconfig", type=Path, required=True)
    parser.add_argument("--label", default="")
    parser.add_argument("--template-version", type=int, choices=[4, 5], default=4)
    args = parser.parse_args()
    runner = CheckpointReportingRun(args.directory, args.kubeconfig)
    runner.label = args.label
    if args.template_version == 5:
        runner.spec_path = ROOT / "examples/ddp-checkpoint-clusterip-workload.json"
    try:
        runner.open()
        runner.run_checkpoint()
    finally:
        runner.close()


if __name__ == "__main__":
    main()
