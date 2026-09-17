"""Opt-in template-v2 DDP reporting, outage and process-crash acceptance."""

import argparse
import json
import os
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import httpx
import psycopg
from gpu_platform_agent.ddp_jobs import DdpConfig
from gpu_platform_agent.kubernetes_http import KubernetesHTTPS
from gpu_platform_agent.main import Transport
from gpu_platform_agent.pod_reports import Collector
from gpu_platform_agent.report_relay import ReportTransport
from psycopg.rows import dict_row
from validate_ddp_live import DdpRun
from validate_gpu_live import ROOT, save


def crash_after_report(here, url):
    directory = here / "agent"
    cfg = DdpConfig(json.loads((here / "execution-config.json").read_text()))
    identity = json.loads((directory / "identity.json").read_text())
    control = Transport(url, identity["agent_id"], (directory / "agent.token").read_text().strip())

    def sender(token):
        def send(producer, body):
            ReportTransport(url, token).send(producer, body)
            os._exit(73)  # central commit succeeded; local spool ACK was never persisted

        return send

    with Collector(directory, cfg, KubernetesHTTPS(cfg)) as collector:
        collector.deliver(control, sender)


class ReportingRun(DdpRun):
    spec_path = ROOT / "examples/ddp-report-workload.json"

    def run_reports(self, outage):
        self.outage = outage
        self.injected = False
        self.report_checks = {"snapshots": [], "progress": [], "outage": outage}
        self.run("normal-socket" if outage else "normal")
        assert not outage or self.injected

    def collect_process(self, expected=0):
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_agent.pod_reports",
                "--directory",
                str(self.directory),
                "--kubernetes-config",
                str(self.here / "execution-config.json"),
                "--url",
                self.url,
                "--once",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=40,
        )
        assert result.returncode in ({0, 2} if expected is None else {expected}), (
            result.returncode,
            result.stderr,
            result.stdout,
        )
        snapshot = json.loads(result.stdout)
        self.report_checks["snapshots"].append(snapshot)
        return snapshot

    def agent(self, crash=False, attempt=None):
        result = super().agent(crash, attempt)
        if attempt:
            return result
        self.report_cycle()
        return result

    def report_items(self, snapshot):
        excluded = getattr(self, "excluded_report_attempts", set())
        return [r for r in snapshot["items"] if r["attempt_id"] not in excluded]

    def report_cycle(self):
        snapshot = self.collect_process()
        active = [r for r in self.report_items(snapshot) if not r["complete"]]
        if self.outage and not self.injected and any(r["collected_seq"] >= 1 for r in active):
            self.injected = True
            # Stop only this harness's API/worker; Pods and separate collector keep running.
            server = next(p for p in self.processes if p.poll() is None and "api" in p.args)
            for p in (server, self.worker):
                p.terminate()
                p.wait(10)
            for _ in range(4):
                time.sleep(2)
                offline = self.collect_process(expected=2)
            assert any(r["pending"] for r in self.report_items(offline))
            self.report_checks["offline_pending"] = sum(
                r["pending"] for r in self.report_items(offline)
            )
            server = self.start("api")
            deadline = time.monotonic() + 15
            while True:
                try:
                    if httpx.get(self.url + "/health/live", timeout=0.3).status_code == 200:
                        break
                except httpx.HTTPError:
                    pass
                assert server.poll() is None and time.monotonic() < deadline
                time.sleep(0.1)
            self.worker = self.start("worker")
            child = subprocess.run(
                [
                    sys.executable,
                    str(Path(__file__).resolve()),
                    "--directory",
                    str(self.here),
                    "--crash",
                    "--url",
                    self.url,
                ],
                cwd=ROOT,
                capture_output=True,
                timeout=30,
            )
            assert child.returncode == 73, child.stderr
            self.report_checks["crash_after_central_commit_exit"] = child.returncode
            snapshot = self.collect_process()
        for aid in {r["attempt_id"] for r in self.report_items(snapshot)}:
            with psycopg.connect(self.db.dsn) as c:
                wid = str(
                    c.execute(
                        "SELECT workload_id FROM control.attempts WHERE id=%s", (aid,)
                    ).fetchone()[0]
                )
            self.report_checks["progress"].append(
                self.cli("workload", "progress", wid, actor="alice")
            )

    def finish_cleanup(self, record, output):
        snapshot = self.collect_process()
        aid, wid = record["final"]["attempt_id"], record["final"]["id"]
        ranks = [r for r in snapshot["items"] if r["attempt_id"] == aid]
        assert len(ranks) == 2 and all(r["complete"] and not r["pending"] for r in ranks)
        with psycopg.connect(self.db.dsn, row_factory=dict_row) as c:
            reports = c.execute(
                "SELECT p.rank,r.seq,r.body FROM control.progress_reports r JOIN control.report_producers p ON p.id=r.producer_id WHERE p.attempt_id=%s ORDER BY p.rank,r.seq",
                (aid,),
            ).fetchall()
            revoked = c.execute(
                "SELECT count(*) AS n FROM control.report_revocations v JOIN control.report_producers p ON p.id=v.producer_id WHERE p.attempt_id=%s",
                (aid,),
            ).fetchone()["n"]
        assert len(reports) == 8 and revoked == 2
        assert [r["body"]["completed"] for r in reports] == [0, 1, 2, 3] * 2
        with sqlite3.connect(self.directory / "pod-reports/registry.sqlite") as c:
            assert (
                c.execute("SELECT count(*) FROM producers WHERE token IS NOT NULL").fetchone()[0]
                == 0
            )
        page = self.cli("workload", "reports", wid, "--rank", "0", "--limit", "2", actor="alice")
        assert len(page["items"]) == 2 and page["next_after_seq"] == 2
        self.report_checks.update(reports=reports, revoked=revoked, tokens_removed=True, page=page)
        record["pod_reports"] = self.report_checks
        save(output, record)
        super().finish_cleanup(record, output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--kubeconfig", type=Path)
    parser.add_argument("--outage", action="store_true")
    parser.add_argument("--crash", action="store_true")
    parser.add_argument("--url")
    args = parser.parse_args()
    if args.crash:
        crash_after_report(args.directory, args.url)
        return
    runner = ReportingRun(args.directory, args.kubeconfig)
    try:
        runner.open()
        runner.run_reports(args.outage)
    finally:
        runner.close()


if __name__ == "__main__":
    main()
