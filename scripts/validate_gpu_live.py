"""Opt-in development GPU smoke journeys. Requires a prepared, dedicated test namespace.

All credentials/config/evidence live in the explicit directory; existing DBs are never used.
Normal paths run the real API, worker, CLI and agent in separate OS processes.
The lost-create scenario kills its agent after Kubernetes POST succeeds, before journal ACK.
"""

import argparse
import base64
import hashlib
import json
import os
import secrets
import socket
import ssl
import subprocess
import sys
import time
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import httpx
import psycopg
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.gpu_jobs import GpuJobs
from gpu_platform_agent.journal import initialize
from gpu_platform_agent.kubernetes_http import CpuConfig, KubernetesHTTPS, NoRedirect
from gpu_platform_agent.main import Transport, cycle
from local_postgres import LocalPostgres
from psycopg.rows import dict_row

ROOT = Path(__file__).resolve().parents[1]
PROJECT = "11111111-1111-4111-8111-111111111111"
ALICE = "11111111-1111-4111-8111-111111111112"
BOB = "11111111-1111-4111-8111-111111111113"
TENANT = "11111111-1111-4111-8111-111111111110"


def save(path, value):
    path.write_text(json.dumps(value, indent=2, default=str) + "\n")


def private(path, value):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(value)


def kill_after_create(here, url):
    cfg = CpuConfig(json.loads((here / "execution-config.json").read_text()))
    remote = KubernetesHTTPS(cfg)

    class Crash:
        def request(self, method, path, body=None, *, patch=False):
            result = remote.request(method, path, body, patch=patch)
            if method == "POST" and path.endswith("/jobs"):
                save(
                    here / "crash-after-create.json",
                    {"uid": result["metadata"]["uid"], "at": datetime.now(UTC).isoformat()},
                )
                os._exit(73)  # intentional process crash after effect; no journal/context cleanup
            return result

    directory = here / "agent"
    identity = json.loads((directory / "identity.json").read_text())
    with CpuJournal(directory, GpuJobs(Crash(), cfg)) as journal:
        cycle(
            journal,
            Transport(url, identity["agent_id"], (directory / "agent.token").read_text().strip()),
        )


class LiveRun:
    config_type = CpuConfig
    runtime = GpuJobs.runtime
    profile = "gpu-smoke"

    def __init__(self, here, kubeconfig=None):
        self.kubeconfig = kubeconfig
        self.here = here.resolve()
        # Refuse known historical DB roots and require separately prepared current scope.
        if self.here in {ROOT / ".local", ROOT / ".local/cpu-live"}:
            raise ValueError("dedicated new validation directory required")
        self.cfg = self.config_type(json.loads((here / "execution-config.json").read_text()))
        created = json.loads((here / "created.json").read_text())
        namespaces = [row for row in created if row["kind"] == "Namespace"]
        if len(namespaces) != 1 or (namespaces[0]["name"], namespaces[0]["uid"]) != (
            self.cfg["namespace"],
            self.cfg["namespace_uid"],
        ):
            raise ValueError("prepared test namespace record does not match execution config")
        self.api = KubernetesHTTPS(self.cfg)
        namespace = self.api.request("GET", "/api/v1/namespaces/" + self.cfg["namespace"])
        if (
            namespace["metadata"]["uid"] != namespaces[0]["uid"]
            or namespace["metadata"].get("annotations", {}).get("gpu-platform.dev/test-run")
            != namespaces[0]["run_id"]
        ):
            raise ValueError("live namespace is not the prepared validation run")
        self.directory = here / "agent"
        self.db = LocalPostgres(here / "postgres")
        self.processes = []
        self.config = here / "config.json"
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            self.port = listener.getsockname()[1]
        self.url = f"http://127.0.0.1:{self.port}"

    def start(self, kind):
        with (self.here / (kind + ".log")).open("a") as log:
            process = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "gpu_platform.entrypoints.main",
                    kind,
                    "--config",
                    str(self.config),
                    "--port",
                    str(self.port),
                ],
                cwd=ROOT,
                stdout=log,
                stderr=log,
            )
        self.processes.append(process)
        return process

    def request(
        self, method, path, body=None, *, actor="operator", revision=None, key=None, expected=200
    ):
        headers = {
            "Authorization": "Bearer " + (self.here / (actor + ".token")).read_text().strip()
        }
        if revision is not None:
            headers["If-Match"] = f'"{revision}"'
        if key:
            headers["Idempotency-Key"] = key
        response = httpx.request(
            method, self.url + "/api/v1/" + path, json=body, headers=headers, timeout=15
        )
        assert response.status_code == expected, (path, response.status_code, response.text)
        return response.json()

    def cli(self, *args, actor="operator"):
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_cli.main",
                "--url",
                self.url,
                "--token-file",
                str(self.here / (actor + ".token")),
                *args,
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=20,
        )
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)

    def open(self, *, start_worker=True):
        dsn = self.db.start()
        if self.config.exists():
            assert json.loads(self.config.read_text())["database_url"] == dsn
        else:
            private(
                self.config,
                json.dumps(
                    {
                        "profile": "local",
                        "database_url": dsn,
                        "cursor_secret": secrets.token_urlsafe(48),
                    }
                ),
            )
        subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform.entrypoints.main",
                "init",
                "--config",
                str(self.config),
            ],
            check=True,
            capture_output=True,
        )
        if not self.directory.exists():
            initialize(self.directory, self.runtime)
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
        self.identity = json.loads((self.directory / "identity.json").read_text())
        self.cli(
            "agent",
            "register",
            str(self.directory),
            "--project",
            PROJECT,
            "--cluster-uid",
            self.cfg["cluster_uid"],
            "--namespace",
            self.cfg["namespace"],
            "--key",
            "gpu-live-register",
            "--reason",
            "isolated real " + self.profile + " validation",
        )
        if not (self.here / "credit-setup.json").exists():
            self.setup_credit()
        if start_worker:
            self.worker = self.start("worker")

    def setup_credit(self):
        version = str(uuid4())
        rates = {
            "effective_at": "2020-01-01T00:00:00Z",
            "reason": "test-only internal price",
            "rates": [
                {
                    "tier": "live-test",
                    "resource_class": m,
                    "meter": m,
                    "basis_quantity": "1",
                    "basis_ms": "3600000",
                    "price_microcredits": "3600000" if m == "gpu" else "0",
                }
                for m in ("gpu", "cpu", "memory")
            ],
        }
        self.request("POST", f"credit/rates/{version}:publish", rates, revision=0, key="rates")
        self.request(
            "PUT",
            f"credit/rate-bindings/{PROJECT}/{self.profile}",
            {
                "version_id": version,
                "tier": "live-test",
                "classes": {"gpu": "gpu", "cpu": "cpu", "memory": "memory"},
                "cleanup_margin_ms": 30000,
                "reason": "isolated live test",
            },
            revision=0,
            key="binding",
        )
        self.cli(
            "credit",
            "grant",
            PROJECT,
            "--amount",
            "1000000",
            "--source",
            "live-test",
            "--reason",
            "test internal allowance",
            "--revision",
            "0",
            "--key",
            "grant",
        )
        for scope, target in [
            ("tenant", TENANT),
            ("project", PROJECT),
            ("team", PROJECT),
            ("principal", ALICE),
        ]:
            self.cli(
                "credit",
                "budget",
                "set",
                scope,
                target,
                "--limit",
                "1000000",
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
            "new isolated DB with no legacy unknown",
            "--revision",
            "0",
            "--key",
            "enable",
        )
        save(
            self.here / "credit-setup.json",
            {
                "version_id": version,
                "grant_microcredits": "1000000",
                "price": "1 microcredit per allocated GPU millisecond",
                "scopes": ["tenant", "project", "team", "principal"],
            },
        )

    def agent(self, crash=False, attempt=None):
        if crash:
            args = [
                str(Path(__file__).resolve()),
                "--directory",
                str(self.here),
                "--scenario",
                "agent-crash",
                "--url",
                self.url,
            ]
        else:
            args = [
                "-m",
                "gpu_platform_agent.main",
                "cleanup" if attempt else "run",
                "--directory",
                str(self.directory),
                "--kubernetes-config",
                str(self.here / "execution-config.json"),
                "--url",
                self.url,
                "--once",
            ]
            if attempt:
                args += ["--attempt", attempt]
        result = subprocess.run(
            [sys.executable, *args], cwd=ROOT, capture_output=True, text=True, timeout=45
        )
        assert result.returncode in ({0, 73} if crash else {0}), result.stderr
        return result.returncode

    def fail_pod(self, attempt):
        if not self.kubeconfig:
            raise ValueError("failed-pod requires explicit test operator kubeconfig")
        pods = self.api.request("GET", f"/api/v1/namespaces/{self.cfg['namespace']}/pods")["items"]
        job = self.api.request(
            "GET", f"/apis/batch/v1/namespaces/{self.cfg['namespace']}/jobs/gp-{attempt}"
        )
        assert len(pods) == 1
        if pods[0]["status"]["phase"] != "Running":
            return None
        pod = pods[0]
        assert any(
            owner["uid"] == job["metadata"]["uid"] for owner in pod["metadata"]["ownerReferences"]
        )
        raw = subprocess.run(
            [
                "kubectl",
                "--kubeconfig",
                str(self.kubeconfig),
                "--context",
                "local",
                "config",
                "view",
                "--minify",
                "--raw",
                "-o",
                "json",
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=15,
        )
        config = json.loads(raw.stdout)
        cluster = config["clusters"][0]["cluster"]
        token = config["users"][0]["user"]["token"]
        ca = base64.b64decode(cluster["certificate-authority-data"])
        http = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),
            NoRedirect(),
            urllib.request.HTTPSHandler(context=ssl.create_default_context(cadata=ca.decode())),
        )

        def admin(method, path, body=None):
            req = urllib.request.Request(
                cluster["server"] + path,
                method=method,
                data=json.dumps(body).encode() if body else None,
                headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
            )
            with http.open(req, timeout=10) as response:
                return json.load(response)

        assert (
            admin("GET", "/api/v1/namespaces/kube-system")["metadata"]["uid"]
            == self.cfg["cluster_uid"]
        )
        assert (
            admin("GET", "/api/v1/namespaces/" + self.cfg["namespace"])["metadata"]["uid"]
            == self.cfg["namespace_uid"]
        )
        admin(
            "DELETE",
            f"/api/v1/namespaces/{self.cfg['namespace']}/pods/{pod['metadata']['name']}",
            {
                "apiVersion": "v1",
                "kind": "DeleteOptions",
                "gracePeriodSeconds": 1,
                "preconditions": {
                    "uid": pod["metadata"]["uid"],
                    "resourceVersion": pod["metadata"]["resourceVersion"],
                },
            },
        )
        return {
            "pod_uid": pod["metadata"]["uid"],
            "job_uid": job["metadata"]["uid"],
            "injection": "UID-bound Pod DELETE with grace 1s; no platform cancellation",
        }

    def run(self, scenario, resume=False):
        output = self.here / (scenario + "-result.json")
        assert resume or not output.exists(), (
            "one-shot scenario; pass --resume only for unfinished evidence"
        )
        previous = json.loads(output.read_text()) if resume else None
        assert previous is None or "finished_at" not in previous, "completed evidence is immutable"
        spec = json.loads((ROOT / "examples/gpu-workload.json").read_text())
        spec_path = self.here / "workload.json"
        save(spec_path, spec)
        item = self.cli(
            "workload", "submit", str(spec_path), "--key", "live-" + scenario, actor="alice"
        )
        assert (
            self.cli(
                "workload", "submit", str(spec_path), "--key", "live-" + scenario, actor="alice"
            )
            == item
        )
        record = {
            "scenario": scenario,
            "started_at": datetime.now(UTC).isoformat(),
            "submission": item,
            "transitions": [],
            "agent_process_starts": 0,
        }
        if previous:
            assert previous["submission"] == item
            record = previous
            record.setdefault("resumes", []).append(
                {
                    "at": datetime.now(UTC).isoformat(),
                    "reason": "resume interrupted validation; original intent retained",
                }
            )
        save(output, record)
        print("submitted", scenario, item["workload_id"], flush=True)
        deadline = time.monotonic() + 130
        stopped = False
        while True:
            assert time.monotonic() < deadline, (
                "scenario deadline exceeded; retain evidence and reservation"
            )
            crash = (
                scenario == "lost-create" and not (self.here / "crash-after-create.json").exists()
            )
            code = self.agent(crash=crash)
            record["agent_process_starts"] += 1
            if code == 73:
                record["process_crash_after_create"] = json.loads(
                    (self.here / "crash-after-create.json").read_text()
                )
                self.worker.terminate()
                self.worker.wait(10)
                self.worker = self.start("worker")
                record["worker_restarted"] = True
            view = self.request("GET", "workloads/" + item["workload_id"], actor="alice")
            if not record["transitions"] or record["transitions"][-1] != view["phase"]:
                record["transitions"].append(view["phase"])
                print(scenario, view["phase"], flush=True)
            if view["phase"] == "Running" and not stopped and scenario in {"cancel", "recovery"}:
                record["before_stop_usage"] = self.cli("usage", PROJECT, actor="alice")
                record["before_stop_balance"] = self.cli("credit", "balance", PROJECT)
                self.cli(
                    "workload",
                    "cancel",
                    item["workload_id"],
                    "--revision",
                    str(view["revision"]),
                    "--key",
                    "stop-" + scenario,
                    actor="alice",
                )
                stopped = True
                if scenario == "recovery":
                    record["recovery"] = self.recover(item["workload_id"])
                    view = self.request("GET", "workloads/" + item["workload_id"], actor="alice")
            if view["phase"] == "Running" and not stopped and scenario.startswith("failed-pod"):
                record["fault"] = self.fail_pod(view["attempt_id"])
                stopped = record["fault"] is not None
            save(output, record)
            if view["phase"] == "Finished":
                assert view["release_state"] == "ReleaseVerified"
                expected = (
                    {"Cancelled", "Succeeded"}
                    if resume
                    else {
                        "Cancelled"
                        if scenario in {"cancel", "recovery"}
                        else "Failed"
                        if scenario.startswith("failed-pod")
                        else "Succeeded"
                    }
                )
                assert view["outcome"] in expected, view
                record["final"] = view
                break
            time.sleep(0.3)
        attempt = view["attempt_id"]
        record["job"] = self.api.request(
            "GET", f"/apis/batch/v1/namespaces/{self.cfg['namespace']}/jobs/gp-{attempt}"
        )
        record["pods"] = self.api.request(
            "GET", f"/api/v1/namespaces/{self.cfg['namespace']}/pods"
        )["items"]
        if self.kubeconfig:
            logs = []
            for pod in record["pods"]:
                response = subprocess.run(
                    [
                        "kubectl",
                        "--kubeconfig",
                        str(self.kubeconfig),
                        "--context",
                        "local",
                        "--request-timeout=10s",
                        "logs",
                        "-n",
                        self.cfg["namespace"],
                        pod["metadata"]["name"],
                        "--limit-bytes=65536",
                    ],
                    capture_output=True,
                    text=True,
                    timeout=15,
                )
                assert response.returncode == 0, "failed to preserve test Pod logs"
                logs.append(
                    {
                        "pod_uid": pod["metadata"]["uid"],
                        "available": not response.stdout.startswith(
                            "unable to retrieve container logs"
                        ),
                        "text": response.stdout,
                    }
                )
            record["logs"] = logs
        record["usage"] = self.cli("usage", PROJECT, actor="alice")
        record["balance"] = self.cli("credit", "balance", PROJECT)
        record["reconciliation"] = self.cli("recovery", "reconcile", PROJECT)
        assert record["usage"]["reserved_gpu_units"] == 0 and record["reconciliation"]["consistent"]
        with psycopg.connect(self.db.dsn, row_factory=dict_row) as c:
            record["ledger"] = c.execute(
                "SELECT gpu_ms,cpu_millicore_ms,memory_byte_ms,segment_start,segment_end FROM control.ledger WHERE attempt_id=%s ORDER BY segment_start",
                (attempt,),
            ).fetchall()
            record["hold"] = c.execute(
                "SELECT state,initial_microcredits,finalized_microcredits,unconsumed_microcredits,provisional_microcredits FROM control.credit_holds WHERE attempt_id=%s",
                (attempt,),
            ).fetchone()
            total = sum(int(r["gpu_ms"]) for r in record["ledger"])
            assert (
                total > 0
                and record["hold"]["state"] == "Released"
                and record["hold"]["finalized_microcredits"] == total
            )
        if scenario == "lost-create":
            assert record["process_crash_after_create"]["uid"] == record["job"]["metadata"]["uid"]
        save(output, record)
        # Recovery approval deliberately does not update the execution agent journal.
        # After preserving independent proof, refresh locally without submitting stale observations.
        if scenario == "recovery":
            with CpuJournal(self.directory, GpuJobs(self.api, self.cfg)) as journal:
                journal.refresh()
        self.agent(attempt=attempt)
        for _ in range(40):
            jobs = self.api.request(
                "GET", f"/apis/batch/v1/namespaces/{self.cfg['namespace']}/jobs"
            )["items"]
            pods = self.api.request("GET", f"/api/v1/namespaces/{self.cfg['namespace']}/pods")[
                "items"
            ]
            if not jobs and not pods:
                break
            time.sleep(0.5)
        assert not jobs and not pods
        record.update(cleanup={"jobs": 0, "pods": 0}, finished_at=datetime.now(UTC).isoformat())
        save(output, record)
        print(scenario, "passed; GPU-ms =", total, "and Credit μC =", total, flush=True)

    def recovery_issuer_scope(self):
        return {
            "backend": "kubernetes-job-v1",
            **{k: self.cfg[k] for k in ("cluster_uid", "namespace", "namespace_uid", "node_uid")},
        }

    def recover(self, workload):
        self.request(
            "PATCH",
            "agents/" + self.identity["agent_id"],
            {
                "disabled": True,
                "reason": "stop failed execution agent during independent observation",
            },
            revision=1,
            key="disable",
        )
        deadline = time.monotonic() + 85
        while True:
            view = self.request("GET", "workloads/" + workload)
            pods = self.api.request("GET", f"/api/v1/namespaces/{self.cfg['namespace']}/pods")[
                "items"
            ]
            if (
                view["release_state"] == "ReleaseUnknown"
                and pods
                and all(p["status"]["phase"] in {"Succeeded", "Failed"} for p in pods)
            ):
                break
            assert time.monotonic() < deadline
            time.sleep(0.5)
        # Freeze worker observation mutations while a source-bound challenge is reviewed.
        self.worker.terminate()
        self.worker.wait(10)
        case = self.cli("investigation", "show", workload)
        before = self.cli("credit", "balance", PROJECT)
        self.request(
            "PATCH",
            "principals/" + BOB,
            {
                "disabled": False,
                "policy_admin": True,
                "reason": "second reviewer in isolated development DB",
            },
            revision=1,
            key="reviewer",
        )
        owner = uuid4()
        with psycopg.connect(self.db.dsn) as c:
            c.execute(
                "INSERT INTO control.principals(id,tenant_id,subject,token_hash) VALUES (%s,%s,%s,%s)",
                (
                    owner,
                    TENANT,
                    "live-independent-observer",
                    hashlib.sha256(secrets.token_bytes(32)).hexdigest(),
                ),
            )
        keyfile = self.here / "observer-private.key"
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_agent.recovery_observer",
                "keygen",
                "--key-file",
                str(keyfile),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        public = json.loads(result.stdout)["public_key"]
        issuer = {
            "id": str(uuid4()),
            "project_id": PROJECT,
            "owner_id": str(owner),
            "public_key": public,
            "reason": "independent real Kubernetes observer",
            **self.recovery_issuer_scope(),
        }
        self.request("POST", "recovery/issuers", issuer, revision=0, key="issuer")
        challenge = self.cli(
            "recovery",
            "challenge",
            workload,
            "--issuer",
            issuer["id"],
            "--reason",
            "lost terminal observations",
            "--revision",
            "2",
            "--key",
            "challenge",
        )
        save(self.here / "challenge.json", challenge)
        output = self.here / "independent-evidence.json"
        subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_agent.recovery_observer",
                "collect",
                "--key-file",
                str(keyfile),
                "--config",
                str(self.here / "observer-config.json"),
                "--challenge",
                str(self.here / "challenge.json"),
                "--output",
                str(output),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        self.cli(
            "recovery",
            "evidence",
            challenge["id"],
            str(output),
            "--revision",
            "1",
            "--key",
            "evidence",
        )
        args = (
            "recovery",
            "decide",
            challenge["id"],
            "--decision",
            "Approved",
            "--reason",
            "verified separate observer evidence",
            "--revision",
            "2",
            "--key",
            "approve",
        )
        approved = self.cli(*args, actor="bob")
        assert self.cli(*args, actor="bob") == approved
        assert self.cli("investigation", "show", workload)["state"] == "Recovered"
        return {
            "case_before": case,
            "balance_before": before,
            "challenge_id": challenge["id"],
            "issuer_id": issuer["id"],
            "approval": approved,
            "independent_evidence": json.loads(output.read_text()),
        }

    def close(self):
        for process in self.processes:
            if process.poll() is None:
                process.terminate()
                process.wait(10)
        self.db.stop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument(
        "--scenario",
        choices=[
            "normal",
            "normal-confirmed",
            "cancel",
            "lost-create",
            "recovery",
            "failed-pod",
            "failed-pod-retry",
            "agent-crash",
        ],
        required=True,
    )
    parser.add_argument("--url")
    parser.add_argument(
        "--kubeconfig",
        type=Path,
        help="operator credential for test logs and explicit failed-pod UID-bound fault injection",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="resume an unfinished scenario using its existing idempotency key",
    )
    args = parser.parse_args()
    if args.scenario == "agent-crash":
        kill_after_create(args.directory, args.url)
        return
    runner = LiveRun(args.directory, args.kubeconfig)
    try:
        runner.open()
        runner.run(args.scenario, resume=args.resume)
    finally:
        runner.close()


if __name__ == "__main__":
    main()
