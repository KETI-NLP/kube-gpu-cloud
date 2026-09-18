"""Resume one expired retained Volcano attempt; never submit or create workloads.

Uses the original SQLite journal and only the explicitly selected PostgreSQL DB.
Central settlement goes through normal agent observations/worker transactions.
"""

import argparse
import json
import os
import sqlite3
import time
from pathlib import Path
from typing import cast

import httpx
import psycopg
from gateway_live_scope import private, save
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.main import Transport, cycle
from gpu_platform_agent.volcano_jobs import CleanupPending, VolcanoConfig, VolcanoJobs
from psycopg.rows import dict_row
from training_volcano_scope import TrainingScope
from validate_gpu_live import PROJECT
from validate_training_volcano_live import require
from validate_volcano_agent_live import VolcanoRun


class RecoveryAPI:
    """Defense in depth: this tool cannot create a Job, PodGroup or Service."""

    def __init__(self, api):
        self.api = api

    def request(self, method, path, body=None, *, patch=False):
        if method == "POST" and not path.endswith("/selfsubjectreviews"):
            raise ProtocolError("recovery forbids new Kubernetes objects")
        return self.api.request(method, path, body, patch=patch)


def group_absent(run, attempt):
    path = f"/apis/scheduling.volcano.sh/v1beta1/namespaces/{run.cfg['namespace']}/podgroups/gp-{attempt}"
    try:
        run.api.request("GET", path)
    except KubernetesError as error:
        if error.status == 404:
            return True
        raise
    return False


def inspect_journal(here, attempt, workload):
    path = here / "agent/journal.sqlite3"
    with sqlite3.connect(path.as_uri() + "?mode=ro", uri=True) as connection:
        rows = connection.execute("SELECT attempt_id,state FROM executions").fetchall()
    require(len(rows) == 1 and rows[0][0] == attempt, "single retained attempt required")
    state = json.loads(rows[0][1])
    require(state["workload_id"] == workload, "workload identity changed")
    require(state["deadline_ms"] < int(time.time() * 1000), "original deadline not expired")
    require(not state["allocations"], "this recovery requires no recorded allocations")
    require(state.get("podgroup_uid") and state.get("service_uid"), "group identities required")
    require(len(state.get("ranks", [])) == 2, "both durable ranks required")
    return state


def renew(scope):
    row = next(
        r
        for r in scope.record["created"]
        if r["kind"] == "ServiceAccount" and r["name"] == "agent-execution"
    )
    require(scope.call("GET", row["path"])["metadata"]["uid"] == row["uid"], "SA replaced")
    response = scope.call(
        "POST",
        row["path"] + "/token",
        {
            "apiVersion": "authentication.k8s.io/v1",
            "kind": "TokenRequest",
            "spec": {"audiences": [], "expirationSeconds": 900},
        },
    )
    require(
        scope.call("GET", row["path"])["metadata"]["uid"] == row["uid"], "SA changed during renewal"
    )
    token = response["status"]["token"]
    temporary = scope.here / "agent-execution.token.renewing"
    private(temporary, token)
    os.replace(temporary, scope.here / "agent-execution.token")
    scope.tokens["agent-execution"] = token
    scope.record["token_expires_at"] = response["status"]["expirationTimestamp"]
    scope.save()


def open_existing(run):
    require((run.db.data / "PG_VERSION").exists(), "existing incident DB required")
    dsn = run.db.start()
    require(json.loads(run.config.read_text())["database_url"] == dsn, "DB binding changed")
    run.identity = json.loads((run.directory / "identity.json").read_text())
    server = run.start("api")
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        try:
            if httpx.get(run.url + "/health/live", timeout=0.3).status_code == 200:
                return
        except httpx.HTTPError:
            pass
        require(server.poll() is None, "API exited")
        time.sleep(0.1)
    raise ValueError("API startup timed out")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--kubeconfig", type=Path, required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--attempt", required=True)
    parser.add_argument("--workload", required=True)
    args = parser.parse_args()
    here = args.directory.resolve()
    before = inspect_journal(here, args.attempt, args.workload)
    record = {
        "attempt_id": args.attempt,
        "workload_id": args.workload,
        "before_journal": before,
        "new_workload_posts": 0,
    }
    if args.output.exists():
        record = json.loads(args.output.read_text())
        require(
            record["attempt_id"] == args.attempt and record["workload_id"] == args.workload,
            "output identity changed",
        )
    save(args.output, record)
    scope = TrainingScope(args.kubeconfig, here, args.tag)
    run = None
    try:
        scope.restore()
        renew(scope)
        scope.permission_check()
        run = VolcanoRun(here, args.kubeconfig)
        open_existing(run)
        view = run.request("GET", "workloads/" + args.workload)
        require(
            view["attempt_id"] == args.attempt and view["phase"] in {"Stopping", "Finished"},
            "central incident changed",
        )
        record.setdefault("before_central", view)
        save(args.output, record)
        run.worker = run.start("worker")
        backend = VolcanoJobs(RecoveryAPI(run.api), cast(VolcanoConfig, run.cfg))
        transport = Transport(
            run.url, run.identity["agent_id"], (run.directory / "agent.token").read_text().strip()
        )
        with CpuJournal(run.directory, backend, inventory=True) as journal:
            for _ in range(30):
                cycle(journal, transport)
                view = run.request("GET", "workloads/" + args.workload)
                if view["phase"] == "Finished":
                    break
                time.sleep(0.5)
            require(
                view["release_state"] == "ReleaseVerified" and view["phase"] == "Finished",
                "release not verified; retain evidence",
            )
            require(view["time"]["consumed_ms"] == 0, "unexpected usage")
            record["final"] = view
            record["after_journal"] = json.loads(
                journal.c.execute(
                    "SELECT state FROM executions WHERE attempt_id=?", (args.attempt,)
                ).fetchone()[0]
            )
            record["balance"] = run.cli("credit", "balance", PROJECT)
            record["usage"] = run.cli("usage", PROJECT, actor="alice")
            record["reconciliation"] = run.cli("recovery", "reconcile", PROJECT)
            with psycopg.connect(run.db.dsn, row_factory=dict_row) as connection:
                record["hold"] = connection.execute(
                    "SELECT state,initial_microcredits,finalized_microcredits FROM control.credit_holds WHERE attempt_id=%s",
                    (args.attempt,),
                ).fetchone()
                ledger_count = connection.execute(
                    "SELECT count(*) AS n FROM control.ledger WHERE attempt_id=%s", (args.attempt,)
                ).fetchone()
                assert ledger_count is not None
                record["ledger_rows"] = ledger_count["n"]
            require(
                record["hold"]["state"] == "Released"
                and record["hold"]["finalized_microcredits"] == 0
                and record["ledger_rows"] == 0
                and record["usage"]["reserved_gpu_units"] == 0
                and record["reconciliation"]["consistent"],
                "settlement verification failed",
            )
            save(args.output, record)
            for _ in range(30):
                try:
                    journal.cleanup(args.attempt)
                except CleanupPending:
                    time.sleep(0.5)
                    continue
                if (
                    not run.objects("jobs")
                    and not run.objects("pods")
                    and run.service_absent(args.attempt)
                    and group_absent(run, args.attempt)
                ):
                    break
                time.sleep(0.5)
            require(not run.objects("jobs") and not run.objects("pods"), "rank evidence remains")
            record["cleanup"] = {"jobs": 0, "pods": 0, "services": 0, "podgroups": 0}
            save(args.output, record)
        run.close()
        run = None
        scope.cleanup()
        record["scope_cleanup_complete"] = scope.record["cleanup_complete"]
        save(args.output, record)
        print(
            "Retained attempt recovered and scope cleaned; no new workload dispatched", flush=True
        )
    finally:
        if run is not None:
            run.close()
        scope.admin.close()


if __name__ == "__main__":
    main()
