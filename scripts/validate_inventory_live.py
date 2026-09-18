"""Opt-in central inventory journey against a separately prepared CPU-only scope.

Requires a new validation directory (no existing DB/journal/results). Bootstrap and
UID-safe scope teardown are separate operator actions. Failure keeps durable DB,
agent and Kubernetes evidence; this tool never fabricates release or deletes unknowns.
"""

import argparse
import json
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import psycopg
from gpu_platform_agent.cpu_jobs import CpuJobs
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.main import Transport
from psycopg.rows import dict_row
from validate_gpu_live import ALICE, PROJECT, ROOT, TENANT, LiveRun, save

ALLOWANCE = 200000
RESOURCES = {
    "nodes": 1,
    "gpu_per_node": 0,
    "cpu_millicores_per_node": 250,
    "memory_bytes_per_node": 268435456,
}


def require_new(here):
    """Reject reuse before any database is constructed/opened or remote mutation."""
    here = here.resolve()
    for name in ("postgres", "agent", "config.json", "result.json"):
        if (here / name).exists():
            raise ValueError("new validation directory required; existing " + name)
    return here


def reconcile(record):
    """CPU price is one microcredit per 250 millicores per millisecond."""
    ledger, hold, balance = record["ledger"], record["hold"], record["balance"]
    total = sum(int(row["cpu_millicore_ms"]) for row in ledger)
    if not ledger or total <= 0 or any(int(row["gpu_ms"]) != 0 for row in ledger):
        raise ValueError("missing CPU-only allocation evidence")
    # Each allocation uses precisely 250m, so per-segment rounding is exact.
    if any(int(row["cpu_millicore_ms"]) % 250 for row in ledger):
        raise ValueError("unexpected CPU accounting envelope")
    charge = total // 250
    if (
        hold["state"] != "Released"
        or int(hold["finalized_microcredits"]) != charge
        or int(hold["unconsumed_microcredits"]) != 0
        or int(hold["provisional_microcredits"]) != 0
        or int(balance["held_microcredits"]) != 0
        or int(balance["available_microcredits"]) != ALLOWANCE - charge
        or not record["reconciliation"]["consistent"]
        or int(record["usage"]["reserved_cpu_millicores"]) != 0
        or int(record["usage"]["reserved_gpu_units"]) != 0
        or int(record["usage"]["reserved_memory_bytes"]) != 0
    ):
        raise ValueError("CPU quota/Credit reconciliation mismatch")
    return {"cpu_millicore_ms": total, "charged_microcredits": charge, "gpu_ms": 0}


class LoseAck:
    """Lose exactly one committed scope ACK response, never the Kubernetes network."""

    def __init__(self, transport):
        self.transport, self.lost = transport, False

    def request(self, path, body=None):
        reply = self.transport.request(path, body)
        if path.endswith(":ack") and not self.lost:
            self.lost = True
            raise ConnectionResetError("injected inventory ACK response loss")
        return reply


class InventoryRun(LiveRun):
    runtime = CpuJobs.runtime
    profile = "cpu-smoke"

    def __init__(self, here):
        super().__init__(require_new(here))
        self.backend = CpuJobs(self.api, self.cfg)
        self.backend.preflight()
        self.record = {
            "schema_version": 1,
            "started_at": datetime.now(UTC).isoformat(),
            "namespace": self.cfg["namespace"],
            "namespace_uid": self.cfg["namespace_uid"],
            "cluster_uid": self.cfg["cluster_uid"],
            "gpu_jobs": 0,
            "automatic_retries": 0,
            "central_db": "new schema020 database",
            "fault_scope": "one central inventory ACK response; no network/node partition",
            "stages": [],
        }

    def stage(self, name, **evidence):
        self.record["stages"].append({"name": name, **evidence})
        save(self.here / "result.json", self.record)
        print(name, flush=True)

    def setup_credit(self):
        version = str(uuid4())
        self.request(
            "POST",
            f"credit/rates/{version}:publish",
            {
                "effective_at": "2020-01-01T00:00:00Z",
                "reason": "CPU-only internal validation budget",
                "rates": [
                    {
                        "tier": "inventory-live",
                        "resource_class": meter,
                        "meter": meter,
                        "basis_quantity": "250" if meter == "cpu" else "1",
                        "basis_ms": "1000",
                        "price_microcredits": "1000" if meter == "cpu" else "0",
                    }
                    for meter in ("cpu", "gpu", "memory")
                ],
            },
            revision=0,
            key="rates",
        )
        self.request(
            "PUT",
            f"credit/rate-bindings/{PROJECT}/{self.profile}",
            {
                "version_id": version,
                "tier": "inventory-live",
                "classes": {m: m for m in ("cpu", "gpu", "memory")},
                "cleanup_margin_ms": 30000,
                "reason": "60-second CPU grant plus conservative cleanup hold",
            },
            revision=0,
            key="binding",
        )
        self.cli(
            "credit",
            "grant",
            PROJECT,
            "--amount",
            str(ALLOWANCE),
            "--source",
            "inventory-live",
            "--reason",
            "test internal allowance",
            "--revision",
            "0",
            "--key",
            "grant",
        )
        for scope, target in (
            ("tenant", TENANT),
            ("project", PROJECT),
            ("team", PROJECT),
            ("principal", ALICE),
        ):
            self.cli(
                "credit",
                "budget",
                "set",
                scope,
                target,
                "--limit",
                str(ALLOWANCE),
                "--reason",
                "test budget",
                "--revision",
                "0",
                "--key",
                "budget-" + scope,
            )
        self.cli(
            "credit",
            "enable",
            "--reason",
            "new isolated CPU validation DB",
            "--revision",
            "0",
            "--key",
            "enable",
        )
        save(
            self.here / "credit-setup.json",
            {
                "version_id": version,
                "grant_microcredits": ALLOWANCE,
                "price": "1 microcredit per 250 millicores per millisecond",
                "cleanup_margin_ms": 30000,
            },
        )

    def snapshot(self):
        with psycopg.connect(self.db.dsn, row_factory=dict_row) as c:
            return {
                table: c.execute(f"SELECT * FROM control.{table} ORDER BY 1").fetchall()
                for table in ("reservations", "usage_intervals", "ledger", "credit_holds")
            }

    def show_scope(self):
        return self.cli("agent", "inventory-show", self.identity["agent_id"])

    def wait_empty(self):
        until = time.monotonic() + 25
        while True:
            jobs = self.api.request("GET", self.backend.jobs)["items"]
            pods = self.api.request("GET", self.backend.pods)["items"]
            if not jobs and not pods:
                return
            if time.monotonic() >= until:
                raise TimeoutError("scope still contains Job/Pod evidence; retain for operator")
            time.sleep(0.5)

    def run(self):
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_agent.main",
                "manage-inventory",
                "--directory",
                str(self.directory),
                "--kubernetes-config",
                str(self.here / "execution-config.json"),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert result.returncode == 0, result.stderr
        self.cli(
            "agent",
            "inventory-bind",
            self.identity["agent_id"],
            self.cfg["namespace_uid"],
            "--reason",
            "explicit new CPU scope opt-in",
            "--key",
            "bind",
        )
        self.agent()
        assert self.show_scope()["scan"]["counts"]["jobs"] == 0
        orphan = self.backend.manifest(str(uuid4()), RESOURCES, 20)
        orphan["spec"]["suspend"] = True
        orphan = self.api.request("POST", self.backend.jobs, orphan)
        self.stage(
            "owned-suspended-orphan",
            name_in_cluster=orphan["metadata"]["name"],
            uid=orphan["metadata"]["uid"],
            suspended=True,
        )
        self.agent()
        scope = self.show_scope()
        assert scope["state"] == "Quarantined" and scope["scan"]["issues"]
        assert not self.api.request("GET", self.backend.pods)["items"]
        spec = json.loads((ROOT / "examples/cpu-workload.json").read_text())
        save(self.here / "workload.json", spec)
        item = self.cli(
            "workload",
            "submit",
            str(self.here / "workload.json"),
            "--key",
            "inventory-workload",
            actor="alice",
        )
        self.record["submission"] = item
        self.stage("submitted-while-quarantined", scope=scope)
        # Let Prepare reach Ready and the worker attempt Authorize while quarantined.
        until = time.monotonic() + 25
        while True:
            self.agent()
            with psycopg.connect(self.db.dsn, row_factory=dict_row) as c:
                row = c.execute(
                    "SELECT error FROM control.outbox WHERE action='Authorize' AND workload_id=%s",
                    (item["workload_id"],),
                ).fetchone()
            if row and row["error"] == "InventoryQuarantined":
                break
            assert time.monotonic() < until, "Authorize gate was not exercised"
            time.sleep(0.5)
        jobs = self.api.request("GET", self.backend.jobs)["items"]
        assert [j["metadata"]["uid"] for j in jobs] == [orphan["metadata"]["uid"]]
        self.stage(
            "central-authorize-blocked",
            jobs=1,
            pods=0,
            held_balance=self.cli("credit", "balance", PROJECT),
        )
        self.request(
            "POST",
            f"inventory-scopes/{self.identity['agent_id']}/reviews",
            {"scan_digest": scope["scan_digest"], "reason": "must reject unresolved orphan"},
            revision=scope["revision"],
            key="reject-dirty",
            expected=409,
        )
        self.api.request(
            "DELETE",
            self.backend.jobs + "/" + orphan["metadata"]["name"],
            {
                "apiVersion": "v1",
                "kind": "DeleteOptions",
                "preconditions": {"uid": orphan["metadata"]["uid"]},
            },
        )
        self.wait_empty()
        self.agent()
        scope = self.show_scope()
        assert scope["state"] == "Quarantined" and not scope["scan"]["issues"]
        # Stop the worker at a transaction boundary so scan/review/ACK accounting
        # isolation can be compared without unrelated admission/settlement writes.
        self.worker.terminate()
        self.worker.wait(10)
        before = self.snapshot()
        self.cli(
            "agent",
            "inventory-review",
            self.identity["agent_id"],
            scope["scan_digest"],
            "--revision",
            str(scope["revision"]),
            "--reason",
            "owned orphan removed by UID; fresh empty scan",
            "--key",
            "clear",
        )
        transport = Transport(
            self.url,
            self.identity["agent_id"],
            (self.directory / "agent.token").read_text().strip(),
        )
        lost = LoseAck(transport)
        with CpuJournal(self.directory, self.backend, inventory=True) as journal:
            journal.inventory()
            try:
                journal.inventory_control.sync(lost)
            except ConnectionResetError:
                pass
            assert lost.lost and journal.inventory_control.read("decision") is not None
            assert journal.scope_status()["quarantined"]
            try:
                journal.check_create()
            except ProtocolError:
                pass
            else:
                raise AssertionError("lost receipt opened the local create gate")
        assert self.show_scope()["state"] == "Clear"
        with CpuJournal(self.directory, self.backend, inventory=True) as journal:
            assert not journal.inventory_control.cycle_permit
            journal.inventory()
            journal.inventory_control.sync(transport)
            journal.check_create()
            receipt = journal.inventory_control.read(
                "receipt:" + journal.inventory_control.read("accepted")
            )
        assert self.snapshot() == before
        self.stage(
            "review-lost-ack-restart",
            receipt=receipt,
            accounting_unchanged=True,
            local_gate_closed_before_replay=True,
        )
        self.worker = self.start("worker")
        until = time.monotonic() + 100
        cancelled = False
        transitions = []
        while True:
            self.agent()
            view = self.request("GET", "workloads/" + item["workload_id"], actor="alice")
            if not transitions or transitions[-1] != view["phase"]:
                transitions.append(view["phase"])
            if view["phase"] == "Running" and not cancelled:
                self.record["running_jobs"] = self.api.request("GET", self.backend.jobs)["items"]
                self.record["running_pods"] = self.api.request("GET", self.backend.pods)["items"]
                self.cli(
                    "workload",
                    "cancel",
                    item["workload_id"],
                    "--revision",
                    str(view["revision"]),
                    "--key",
                    "stop",
                    actor="alice",
                )
                cancelled = True
            if view["phase"] == "Finished":
                assert cancelled and view["outcome"] == "Cancelled"
                assert view["release_state"] == "ReleaseVerified"
                break
            assert time.monotonic() < until, "terminal release not verified; preserve evidence"
            time.sleep(0.5)
        attempt = view["attempt_id"]
        self.record.update(
            final=view,
            transitions=transitions,
            usage=self.cli("usage", PROJECT, actor="alice"),
            balance=self.cli("credit", "balance", PROJECT),
            reconciliation=self.cli("recovery", "reconcile", PROJECT),
        )
        with psycopg.connect(self.db.dsn, row_factory=dict_row) as c:
            self.record["ledger"] = c.execute(
                "SELECT gpu_ms,cpu_millicore_ms,memory_byte_ms,segment_start,segment_end "
                "FROM control.ledger WHERE attempt_id=%s ORDER BY segment_start",
                (attempt,),
            ).fetchall()
            self.record["hold"] = c.execute(
                "SELECT state,initial_microcredits,finalized_microcredits,unconsumed_microcredits,"
                "provisional_microcredits FROM control.credit_holds WHERE attempt_id=%s",
                (attempt,),
            ).fetchone()
        self.record["totals"] = reconcile(self.record)
        self.stage("actual-cpu-release-and-credit", totals=self.record["totals"])
        self.agent(attempt=attempt)
        self.wait_empty()
        self.agent()
        self.record["events"] = self.cli("agent", "inventory-events", self.identity["agent_id"])
        self.record["finished_at"] = datetime.now(UTC).isoformat()
        self.stage("jobs-and-pods-cleaned", jobs=0, pods=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args()
    run = InventoryRun(args.directory)
    try:
        run.open()
        run.run()
    finally:
        # Cluster cleanup stays evidence-driven and explicit, including on failure.
        run.close()


if __name__ == "__main__":
    main()
