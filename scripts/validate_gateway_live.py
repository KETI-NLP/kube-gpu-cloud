"""Opt-in real two-user CPU/UID/kubectl acceptance, in a fresh dedicated scope."""

import argparse
import hashlib
import json
import secrets
import shutil
import socket
import ssl
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import httpx
import psycopg
from gateway_live_scope import ROOT, Scope, private, save
from gpu_platform.adapters.postgres.bootstrap import ALICE, BOB, PROJECT, TENANT, seed
from gpu_platform.adapters.postgres.database import migrate
from gpu_platform_agent.cpu_jobs import CpuJobs
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.journal import initialize
from gpu_platform_agent.kubernetes_http import CpuConfig, KubernetesHTTPS
from gpu_platform_client.client import ApiError, Client
from local_postgres import LocalPostgres
from psycopg.rows import dict_row


def wait_for(read, predicate, seconds=90):
    until = time.monotonic() + seconds
    while True:
        value = read()
        if predicate(value):
            return value
        if time.monotonic() >= until:
            raise TimeoutError("bounded acceptance condition not reached")
        time.sleep(0.5)


def isolated_reply(result, allowed_uid):
    items = result["items"]
    if len(items) != 1 or items[0]["metadata"]["uid"] != allowed_uid:
        raise ValueError("UID isolation failed")
    if any(k in items[0] for k in ("spec", "data")):
        raise ValueError("private object fields exposed")


class Journey:
    def __init__(self, scope):
        self.scope, self.here = scope, scope.here
        self.processes = []
        self.tokens = {k: secrets.token_urlsafe(32) for k in ("alice", "bob", "operator")}
        self.record = {
            "started_at": datetime.now(UTC),
            "cpu_jobs": 2,
            "gpu_jobs": 0,
            "stages": [],
            "scope": scope.namespace,
            "settled": False,
            "revocation_gate_seconds": 2,
            "faults": "local API/DB process stop; not node/network partition",
        }
        self.pg = LocalPostgres(self.here / "postgres")
        self.db_running = False
        self.clients = {}

    def stage(self, name, **value):
        self.record["stages"].append({"name": name, **value})
        save(self.here / "result.json", self.record)
        print(name, flush=True)

    def spawn(self, name, args):
        with (self.here / (name + ".log")).open("a") as log:
            process = subprocess.Popen(
                [sys.executable, "-m", *args], cwd=ROOT, stdout=log, stderr=log
            )
        self.processes.append(process)
        return process

    @staticmethod
    def stop(process):
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(12)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(5)

    def start_api(self):
        self.api_process = self.spawn(
            "api",
            [
                "gpu_platform.entrypoints.main",
                "api",
                "--config",
                str(self.config),
                "--port",
                str(self.port),
            ],
        )

        def live():
            try:
                return (
                    httpx.get(
                        self.url + "/health/live", verify=self.verify, trust_env=False, timeout=0.5
                    ).status_code
                    == 200
                )
            except httpx.HTTPError:
                return False

        wait_for(live, bool, 20)

    def cli(self, who, *args):
        run = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_cli.main",
                "--url",
                self.url,
                "--ca-file",
                str(self.here / "gateway.pem"),
                "--token-file",
                str(self.here / (who + ".token")),
                *args,
            ],
            capture_output=True,
            text=True,
            timeout=40,
        )
        if run.returncode:
            raise RuntimeError("product CLI failed: " + str(run.returncode))
        if "gpc1." in run.stdout or any(t in run.stdout for t in self.tokens.values()):
            raise ValueError("credential printed")
        return json.loads(run.stdout)

    def kube(self, config, *args, success=True):
        r = subprocess.run(
            [
                "kubectl",
                "--kubeconfig",
                str(config),
                "--cache-dir",
                str(self.here / "cache"),
                "--request-timeout=10s",
                *args,
            ],
            capture_output=True,
            text=True,
            timeout=40,
        )
        if (r.returncode == 0) != success:
            raise RuntimeError("kubectl outcome mismatch: " + r.stderr[:400])
        if "gpc1." in r.stdout + r.stderr or any(
            t in r.stdout + r.stderr for t in self.tokens.values()
        ):
            raise ValueError("credential printed")
        return json.loads(r.stdout) if success else {"exit": r.returncode}

    def snapshot(self):
        with psycopg.connect(self.pg.dsn, row_factory=dict_row) as c:
            return {
                t: c.execute("SELECT * FROM control." + t + " ORDER BY 1").fetchall()
                for t in (
                    "reservations",
                    "usage_intervals",
                    "ledger",
                    "credit_holds",
                    "investigations",
                )
            }

    def setup(self):
        dsn = self.pg.start()
        self.db_running = True
        migrate(dsn)
        seed(dsn, self.tokens, "local")
        for who, token in self.tokens.items():
            private(self.here / (who + ".token"), token)
        self.identity = initialize(self.here / "agent", CpuJobs.runtime)
        self.cfg = CpuConfig(self.scope.execution())
        save(self.here / "execution-config.json", self.cfg.values)
        self.backend = CpuJobs(KubernetesHTTPS(self.cfg), self.cfg)
        self.backend.preflight()
        with CpuJournal(self.here / "agent", self.backend, inventory=True) as journal:
            journal.inventory_control.enable()
        subprocess.run(
            [
                "openssl",
                "req",
                "-x509",
                "-newkey",
                "rsa:2048",
                "-nodes",
                "-days",
                "1",
                "-subj",
                "/CN=localhost",
                "-addext",
                "subjectAltName=IP:127.0.0.1",
                "-keyout",
                str(self.here / "gateway.key"),
                "-out",
                str(self.here / "gateway.pem"),
            ],
            capture_output=True,
            check=True,
            timeout=20,
        )
        (self.here / "gateway.key").chmod(0o600)
        private(self.here / "cluster.key", secrets.token_bytes(32).hex())
        # Signer uses exactly 32 raw bytes, not the textual token files.
        (self.here / "cluster.key").write_bytes(secrets.token_bytes(32))
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            self.port = listener.getsockname()[1]
        self.url = f"https://127.0.0.1:{self.port}"
        self.verify = ssl.create_default_context(cafile=str(self.here / "gateway.pem"))
        self.config = self.here / "config.json"
        save(
            self.config,
            {
                "profile": "local",
                "database_url": dsn,
                "cursor_secret": secrets.token_urlsafe(48),
                "reader_provider": self.scope.reader(
                    {k: self.identity[k] for k in ("agent_id", "source_id")}
                ),
                "cluster_issuer": {
                    "issuer_id": str(uuid4()),
                    "epoch": str(uuid4()),
                    "key_file": str(self.here / "cluster.key"),
                },
                "gateway_tls": {
                    "origin": self.url,
                    "ca_file": str(self.here / "gateway.pem"),
                    "cert_file": str(self.here / "gateway.pem"),
                    "key_file": str(self.here / "gateway.key"),
                },
            },
        )
        self.config.chmod(0o600)
        self.start_api()
        self.clients = {
            who: Client(self.url, token, verify=self.verify, timeout=15)
            for who, token in self.tokens.items()
        }
        admin = self.clients["operator"]
        admin.request(
            "PUT",
            f"/api/v1/projects/{PROJECT}/memberships/{BOB}",
            json={"active": True, "role": "researcher", "reason": "two users in same test project"},
            headers={"If-Match": '"0"', "Idempotency-Key": "bob-member"},
        )
        admin.register_agent(
            {
                "id": self.identity["agent_id"],
                "source_id": self.identity["source_id"],
                "project_id": str(PROJECT),
                "cluster_uid": self.cfg["cluster_uid"],
                "namespace": self.cfg["namespace"],
                "token_digest": hashlib.sha256(
                    (self.here / "agent/agent.token").read_bytes()
                ).hexdigest(),
                "runtime": CpuJobs.runtime,
                "reason": "two-user CPU acceptance",
            },
            "register",
        )
        admin.bind_inventory(
            self.identity["agent_id"], self.cfg["namespace_uid"], "fresh scope", "bind"
        )
        self.agent = self.spawn(
            "agent",
            [
                "gpu_platform_agent.main",
                "run",
                "--directory",
                str(self.here / "agent"),
                "--backend",
                CpuJobs.runtime,
                "--kubernetes-config",
                str(self.here / "execution-config.json"),
                "--url",
                self.url,
                "--ca-file",
                str(self.here / "gateway.pem"),
            ],
        )
        scope = wait_for(
            lambda: admin.inventory_scope(self.identity["agent_id"]),
            lambda x: x.get("scan_digest") is not None,
            20,
        )
        admin.review_inventory(
            self.identity["agent_id"],
            scope["scan_digest"],
            scope["revision"],
            "empty dedicated scope",
            "review",
        )
        wait_for(
            lambda: admin.inventory_scope(self.identity["agent_id"]),
            lambda x: x["state"] == "Clear",
            20,
        )
        self.credits()
        self.worker = self.spawn(
            "worker", ["gpu_platform.entrypoints.main", "worker", "--config", str(self.config)]
        )
        self.stage("tls-agent-and-inventory-ready", agent_id=self.identity["agent_id"])

    def credits(self):
        admin = self.clients["operator"]
        version = str(uuid4())
        admin.publish_credit_rates(
            version,
            {
                "effective_at": "2020-01-01T00:00:00Z",
                "reason": "internal CPU test budget",
                "rates": [
                    {
                        "tier": "access-test",
                        "resource_class": meter,
                        "meter": meter,
                        "basis_quantity": "250" if meter == "cpu" else "1",
                        "basis_ms": "1000",
                        "price_microcredits": "1000" if meter == "cpu" else "0",
                    }
                    for meter in ("cpu", "gpu", "memory")
                ],
            },
            0,
            "rates",
        )
        admin.set_credit_binding(
            PROJECT,
            "cpu-smoke",
            {
                "version_id": version,
                "tier": "access-test",
                "classes": {m: m for m in ("cpu", "gpu", "memory")},
                "cleanup_margin_ms": 30000,
                "reason": "bounded CPU test",
            },
            0,
            "binding",
        )
        admin.grant_credit(
            {
                "project_id": str(PROJECT),
                "amount_microcredits": "400000",
                "source": "access-test",
                "reason": "internal allowance",
            },
            0,
            "grant",
        )
        for scope, target in (
            ("tenant", TENANT),
            ("project", PROJECT),
            ("team", PROJECT),
            ("principal", ALICE),
            ("principal", BOB),
        ):
            admin.set_credit_budget(
                scope,
                target,
                {"limit_microcredits": "400000", "reason": "internal test limit"},
                0,
                "budget-" + scope + str(target),
            )
        admin.enable_credit_enforcement("disposable two-user test", 0, "enable")

    def execute(self):
        spec = json.loads((ROOT / "examples/cpu-workload.json").read_text())
        self.items = {who: self.clients[who].submit(spec, who + "-cpu") for who in ("alice", "bob")}
        self.views = wait_for(
            lambda: {
                who: self.clients[who].workload(item["workload_id"])
                for who, item in self.items.items()
            },
            lambda rows: all(r["phase"] == "Finished" for r in rows.values()),
            100,
        )
        assert all(r["release_state"] == "ReleaseVerified" for r in self.views.values())
        assert all(r["outcome"] == "Succeeded" for r in self.views.values())
        self.stop(self.agent)
        self.stop(self.worker)
        self.record["settled"] = True
        self.record["workloads"] = self.views
        self.objects = {}
        jobs = self.backend.api.request("GET", self.backend.jobs)["items"]
        pods = self.backend.api.request("GET", self.backend.pods)["items"]
        for who, view in self.views.items():
            job = next(j for j in jobs if j["metadata"]["name"] == "gp-" + view["attempt_id"])
            pod = next(
                p
                for p in pods
                if any(
                    r.get("uid") == job["metadata"]["uid"]
                    for r in p["metadata"].get("ownerReferences", [])
                )
            )
            self.objects[who] = {"job": job, "pod": pod}
        with psycopg.connect(self.pg.dsn, row_factory=dict_row) as c:
            self.record["execution_evidence"] = c.execute(
                "SELECT attempt_id,resource,object_uid,job_uid,observation_seq FROM control.execution_objects ORDER BY attempt_id,resource"
            ).fetchall()
        assert len(self.record["execution_evidence"]) == 4
        accounting = self.snapshot()
        charge = sum(int(row["cpu_millicore_ms"]) for row in accounting["ledger"]) // 250
        balance = self.clients["operator"].credit_balance(PROJECT)
        assert charge > 0 and all(int(r["gpu_ms"]) == 0 for r in accounting["ledger"])
        assert len(accounting["credit_holds"]) == 2 and all(
            r["state"] == "Released" for r in accounting["credit_holds"]
        )
        assert sum(int(r["finalized_microcredits"]) for r in accounting["credit_holds"]) == charge
        assert int(balance["available_microcredits"]) == 400000 - charge
        self.record["credit_reconciliation"] = {"charged_microcredits": charge, "balance": balance}

        self.stage("two-real-cpu-workloads-finished", workload_states=self.views)

    def lease(self, who, profile="workload-observer", ttl=300):
        user, admin = self.clients[who], self.clients["operator"]
        values = {
            "project_id": str(PROJECT),
            **{k: self.identity[k] for k in ("agent_id", "source_id")},
            "cluster_uid": self.cfg["cluster_uid"],
            "namespace_uid": self.cfg["namespace_uid"],
            "profile": profile,
            "ttl_seconds": ttl,
            "reason": "real object isolation",
        }
        key = who + profile
        row = user.request_access_lease(values, key)
        row = admin.change_access_lease(
            row["id"], "approve", {"reason": "explicit test approval"}, row["revision"], key
        )
        assert user.provision_cluster_session(
            row["id"], 0, row["revision"], "activate owner session", key
        )["active"]
        return row

    def access(self):
        admin = self.clients["operator"]
        verified = admin.change_reader_provider("verify", 0, "dedicated real reader", "verify")
        assert admin.change_reader_provider(
            "activate", verified["revision"], "activate", "activate"
        )["active"]
        assert admin.activate_cluster_issuer(0, "separate cluster issuer", "issuer")["active"]
        leases = {who: self.lease(who, ttl=60 if who == "bob" else 300) for who in ("alice", "bob")}
        before = self.snapshot()
        configs = {}
        creds = {}
        for who in ("alice", "bob"):
            lease, view = leases[who], self.views[who]
            configs[who] = self.here / (who + "-cluster.yaml")
            self.cli(
                who,
                "cluster",
                "access",
                "kubeconfig",
                lease["id"],
                view["attempt_id"],
                "--file",
                str(configs[who]),
            )
            isolated_reply(
                self.kube(configs[who], "get", "pods", "-o", "json"),
                self.objects[who]["pod"]["metadata"]["uid"],
            )
            isolated_reply(
                self.kube(configs[who], "get", "jobs", "-o", "json"),
                self.objects[who]["job"]["metadata"]["uid"],
            )
            other = "bob" if who == "alice" else "alice"
            self.kube(
                configs[who],
                "get",
                "job",
                self.objects[other]["job"]["metadata"]["name"],
                "-o",
                "json",
                success=False,
            )
            creds[who] = self.clients[who].issue_cluster_credential(lease["id"])
            for path in (
                f"/kubernetes/{lease['id']}/attempts/{self.views[other]['attempt_id']}/api",
            ):
                response = self.clients[who].http.get(
                    path, headers={"Authorization": "Bearer " + creds[who]["token"]}
                )
                assert response.status_code == 404
        self.stage(
            "kubectl-two-owner-isolation", actual_pods=2, actual_jobs=2, other_attempt_status=404
        )
        delegated = self.lease("alice", "project-observer")
        delegated_file = self.here / "delegated-cluster.yaml"
        self.cli(
            "alice",
            "cluster",
            "access",
            "kubeconfig",
            delegated["id"],
            self.views["bob"]["attempt_id"],
            "--file",
            str(delegated_file),
        )
        isolated_reply(
            self.kube(delegated_file, "get", "pods", "-o", "json"),
            self.objects["bob"]["pod"]["metadata"]["uid"],
        )
        self.stage("explicit-project-observer", delegated_lease_id=delegated["id"])
        # Existing issued token must fail during DB stop and survive a normal API restart.
        path = (
            f"/kubernetes/{leases['alice']['id']}/attempts/{self.views['alice']['attempt_id']}/api"
        )
        headers = {"Authorization": "Bearer " + creds["alice"]["token"]}
        self.pg.stop()
        self.db_running = False
        try:
            denied = self.clients["alice"].http.get(path, headers=headers)
            assert denied.status_code == 503
        finally:
            self.pg.start()
            self.db_running = True
        self.stop(self.api_process)
        self.start_api()
        assert self.clients["alice"].http.get(path, headers=headers).status_code == 200
        self.stage("db-outage-api-restart", db_down_status=503, same_token_after_restart_status=200)
        # Numeric gate concerns new requests after revoke ACK, not an in-flight byte cutoff.
        admin.change_access_lease(
            delegated["id"],
            "revoke",
            {"reason": "measure revoke"},
            delegated["revision"],
            "revoke-delegated",
        )
        begin = time.monotonic()
        self.kube(delegated_file, "get", "pods", "-o", "json", success=False)
        elapsed = time.monotonic() - begin
        assert elapsed <= self.record["revocation_gate_seconds"]
        self.stage("revocation-cli-gate", first_denial_seconds=elapsed, gate_seconds=2)
        expiry = datetime.fromisoformat(creds["bob"]["expires_at"].replace("Z", "+00:00"))
        while datetime.now(UTC) <= expiry:
            time.sleep(min(0.5, max(0.01, (expiry - datetime.now(UTC)).total_seconds())))
        bob_path = (
            f"/kubernetes/{leases['bob']['id']}/attempts/{self.views['bob']['attempt_id']}/api"
        )
        assert (
            self.clients["bob"]
            .http.get(bob_path, headers={"Authorization": "Bearer " + creds["bob"]["token"]})
            .status_code
            == 401
        )
        self.kube(configs["bob"], "get", "pods", "-o", "json", success=False)
        self.stage("natural-expiry", expired_token_status=401, expired_lease_exec_denied=True)
        # Genuine UID replacement, after completed work is settled and journal cleanup succeeds.
        with CpuJournal(self.here / "agent", self.backend, inventory=True) as journal:
            journal.cleanup(self.views["alice"]["attempt_id"])
        wait_for(
            lambda: self.backend.api.request("GET", self.backend.jobs)["items"],
            lambda jobs: all(
                j["metadata"]["uid"] != self.objects["alice"]["job"]["metadata"]["uid"]
                for j in jobs
            ),
            20,
        )
        replacement = self.scope.replace_job(self.objects["alice"]["job"])
        assert replacement["metadata"]["uid"] != self.objects["alice"]["job"]["metadata"]["uid"]
        assert self.kube(configs["alice"], "get", "jobs", "-o", "json")["items"] == []
        self.kube(
            configs["alice"],
            "get",
            "job",
            replacement["metadata"]["name"],
            "-o",
            "json",
            success=False,
        )
        self.stage(
            "same-name-new-uid-denied",
            old_uid=self.objects["alice"]["job"]["metadata"]["uid"],
            new_uid=replacement["metadata"]["uid"],
            suspended=True,
        )
        for _ in range(11):
            try:
                self.clients["alice"].issue_cluster_credential(leases["alice"]["id"])
            except ApiError as error:
                assert error.status == 429
                break
        else:
            raise AssertionError("issuance rate limit missing")
        assert self.snapshot() == before
        self.record["accounting"] = before
        self.stage("rate-limit-and-accounting", issuance_status=429, accounting_unchanged=True)
        with CpuJournal(self.here / "agent", self.backend, inventory=True) as journal:
            journal.cleanup(self.views["bob"]["attempt_id"])
        self.record["finished_at"] = datetime.now(UTC)
        self.stage("acceptance-complete")

    def close(self):
        for process in reversed(self.processes):
            self.stop(process)
        for client in self.clients.values():
            client.close()
        if self.db_running:
            self.pg.stop()
            self.db_running = False
        for path in (
            self.here / "agent/agent.token",
            self.here / "gateway.key",
            self.here / "cluster.key",
            *(self.here / (who + ".token") for who in self.tokens),
        ):
            path.unlink(missing_ok=True)
        if self.record.get("finished_at") and self.record["settled"]:
            shutil.rmtree(self.pg.root)
            self.record["temporary_database_removed"] = True
        else:
            self.record["failure_database_retained_stopped"] = self.pg.data.exists()
        save(self.here / "result.json", self.record)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kubeconfig", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args()
    here = args.directory.resolve()
    if len(str(here / "postgres/socket/.s.PGSQL.5432").encode()) > 107:
        parser.error(
            "--directory is too long for the PostgreSQL Unix socket; choose a shorter path"
        )
    here.mkdir(parents=True, mode=0o700, exist_ok=False)
    scope = Scope(args.kubeconfig, here)
    journey = None
    try:
        scope.prepare()
        journey = Journey(scope)
        journey.setup()
        journey.execute()
        journey.access()
    except BaseException as error:
        if journey:
            journey.record["error_type"] = type(error).__name__
        raise
    finally:
        try:
            if journey:
                journey.close()
        finally:
            scope.cleanup()
    assert not scope.record["remaining"] and not scope.record.get("cleanup_errors")
    assert all(v == 401 for v in scope.record["revoked_sa_statuses"].values())


if __name__ == "__main__":
    main()
