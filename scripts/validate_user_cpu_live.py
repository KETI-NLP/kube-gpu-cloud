"""Opt-in four bounded user CPU journeys. New namespace/DB; no GPU or image download."""

import argparse
import json
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import psycopg
from gateway_live_scope import IMAGE, Scope, private, save
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.user_cpu_jobs import UserCpuConfig, UserCpuJobs
from validate_gpu_live import PROJECT, ROOT, LiveRun

POOL = "33333333-3333-4333-8333-333333333336"


class UserScope(Scope):
    def __init__(self, kubeconfig, here):
        super().__init__(kubeconfig, here)
        self.namespace = "gpu-platform-dev-p-user-v073-" + self.tag
        self.scope_id = str(uuid4())
        self.record["namespace"] = self.namespace

    def manifests(self):
        original = json.loads((ROOT / "deploy/cpu-smoke-bootstrap.json").read_text())["items"]
        items = json.loads(
            json.dumps(original)
            .replace("gpu-platform-dev-p-cpu", self.namespace)
            .replace("gpu-platform-dev-cpu-identity", "gp-user-cpu-" + self.tag)
        )
        items = [o for o in items if o["kind"] != "NetworkPolicy"]
        items[0]["metadata"]["annotations"] = {
            "gpu-platform.dev/test-run": self.tag,
            "gpu-platform.dev/workload-scope": self.scope_id,
        }
        for obj in items:
            if obj["kind"] == "Role":
                obj["rules"] += [
                    {
                        "apiGroups": ["networking.k8s.io"],
                        "resources": ["networkpolicies"],
                        "verbs": ["get", "list", "create", "delete"],
                    },
                    {
                        "apiGroups": [""],
                        "resources": ["serviceaccounts"],
                        "resourceNames": ["workload"],
                        "verbs": ["get"],
                    },
                ]
        plural = {
            "Namespace": "namespaces",
            "ServiceAccount": "serviceaccounts",
            "Role": "roles",
            "RoleBinding": "rolebindings",
            "ClusterRole": "clusterroles",
            "ClusterRoleBinding": "clusterrolebindings",
            "ResourceQuota": "resourcequotas",
            "LimitRange": "limitranges",
        }
        return [
            (
                ("/api/v1" if o["apiVersion"] == "v1" else "/apis/" + o["apiVersion"])
                + ("/namespaces/" + self.namespace if "namespace" in o["metadata"] else "")
                + "/"
                + plural[o["kind"]],
                o,
            )
            for o in items
        ]

    def prepare(self):
        self.inspect()
        node = self.call("GET", "/api/v1/nodes/workstation1")
        conditions = {c["type"]: c["status"] for c in node["status"]["conditions"]}
        if any(
            conditions.get(k) != "False" for k in ("DiskPressure", "MemoryPressure", "PIDPressure")
        ) or node.get("spec", {}).get("taints"):
            raise ValueError("node health/scheduling gate failed")
        services = self.call(
            "GET", "/api/v1/namespaces/kube-system/services?labelSelector=k8s-app%3Dkube-dns"
        )["items"]
        if len(services) != 1 or {
            (p.get("protocol", "TCP"), p["port"])
            for p in services[0]["spec"]["ports"]
            if p["port"] == 53
        } != {("TCP", 53), ("UDP", 53)}:
            raise ValueError("unique DNS service not verified")
        dns = services[0]
        self.dns = dns["spec"]["clusterIP"]
        self.record["dns_service"] = {
            "name": dns["metadata"]["name"],
            "uid": dns["metadata"]["uid"],
            "cluster_ip": self.dns,
        }
        save(
            self.here / "plan.json",
            {
                "namespace": self.namespace,
                "manifests": [o for _, o in self.manifests()],
                "jobs": 4,
                "gpu": 0,
                "max_seconds_per_job": 60,
            },
        )
        for path, body in self.manifests():
            self.record["uncertain_create"] = {"path": path, "name": body["metadata"]["name"]}
            self.save()
            obj = self.call("POST", path, body)
            self.record["created"].append(
                {
                    "kind": body["kind"],
                    "path": path + "/" + obj["metadata"]["name"],
                    "uid": obj["metadata"]["uid"],
                }
            )
            self.record["uncertain_create"] = None
            self.save()
        self.ns_uid = self.record["created"][0]["uid"]
        (self.here / "cluster-ca.pem").write_text(self.ca)
        token = self.call(
            "POST",
            f"/api/v1/namespaces/{self.namespace}/serviceaccounts/agent-execution/token",
            {
                "apiVersion": "authentication.k8s.io/v1",
                "kind": "TokenRequest",
                "spec": {"audiences": [], "expirationSeconds": 900},
            },
        )["status"]["token"]
        self.tokens["agent-execution"] = token
        private(self.here / "agent-execution.token", token)
        values = self.execution()
        values.pop("image")

        def uid(name):
            return next(
                o["uid"]
                for o in self.record["created"]
                if o["path"].endswith("/serviceaccounts/" + name)
            )

        values.update(
            image_pull_policy="Never",
            project_id=PROJECT,
            pool_id=POOL,
            scope_id=self.scope_id,
            architecture="amd64",
            service_account={"name": "workload", "uid": uid("workload")},
            agent_service_account_uid=uid("agent-execution"),
            network={
                "profile": "project-private",
                "contract": "attempt-peers-dns-v1",
                "dns_addresses": [self.dns],
            },
        )
        save(self.here / "execution-config.json", values)
        save(
            self.here / "created.json",
            [{"kind": "Namespace", "name": self.namespace, "uid": self.ns_uid, "run_id": self.tag}],
        )


class UserRun(LiveRun):
    config_type = UserCpuConfig
    runtime = UserCpuJobs.runtime
    profile = "user-container"

    def run(self):
        policy = json.loads((ROOT / "examples/user-workloads/policy.json").read_text())
        policy.update(
            project_id=PROJECT,
            pool_id=POOL,
            allowed_registries=["nvcr.io"],
            storage_grants=[],
            secret_grants=[],
        )
        self.request(
            "PUT",
            "user-workload-policies",
            {"policy": policy, "enabled": True, "reason": "bounded CPU acceptance"},
            revision=0,
            key="policy",
        )
        version = str(uuid4())
        self.request(
            "POST",
            f"credit/rates/{version}:publish",
            {
                "effective_at": "2020-01-01T00:00:00Z",
                "reason": "CPU internal allowance test",
                "rates": [
                    {
                        "tier": "cpu-test",
                        "resource_class": m,
                        "meter": m,
                        "basis_quantity": "1",
                        "basis_ms": "3600000",
                        "price_microcredits": "3600" if m == "cpu" else "0",
                    }
                    for m in ("gpu", "cpu", "memory")
                ],
            },
            revision=0,
            key="cpu-rate",
        )
        self.request(
            "PUT",
            f"credit/rate-bindings/{PROJECT}/user-container",
            {
                "version_id": version,
                "tier": "cpu-test",
                "classes": {m: m for m in ("gpu", "cpu", "memory")},
                "cleanup_margin_ms": 30000,
                "reason": "nonzero CPU price",
            },
            revision=1,
            key="cpu-binding",
        )
        result = {
            "started_at": datetime.now(UTC).isoformat(),
            "scope": self.cfg["namespace"],
            "gpu_jobs": 0,
            "programs": [],
        }
        save(self.here / "user-result.json", result)
        for _index, (name, program, seconds) in enumerate(
            [
                (
                    "sum",
                    "import os; print('sum=' + str(sum(range(10))) + ':' + os.environ['INPUT'], flush=True)",
                    60,
                ),
                (
                    "json",
                    "import json; print(json.dumps({'squares':[x*x for x in range(5)]}), flush=True)",
                    60,
                ),
                ("cancel", "import time; print('cancel-ready', flush=True); time.sleep(120)", 60),
                ("timeout", "import time; print('timeout-ready', flush=True); time.sleep(120)", 8),
            ]
        ):
            spec = json.loads((ROOT / "examples/user-workloads/batch.json").read_text())
            spec.update(
                project_id=PROJECT,
                argv=["python3", "-c", program],
                environment=[{"name": "INPUT", "value": "literal $(HOME)"}],
                storage_refs=[],
                working_directory="/tmp",
                max_allocated_seconds=seconds,
                images=[{"architecture": "amd64", "reference": IMAGE}],
            )
            spec["resources"].update(
                pool_id=POOL, cpu_millicores_per_node=250, memory_bytes_per_node=268435456
            )
            file = self.here / (name + "-spec.json")
            save(file, spec)
            submitted = self.cli(
                "user-workload", "submit", str(file), "--key", "submit-" + name, actor="alice"
            )
            row = self.cli(
                "user-workload",
                "start",
                submitted["id"],
                "--revision",
                "1",
                "--key",
                "start-" + name,
                actor="alice",
            )
            self.spawn_agent = self.start_agent()
            end, cancelled = time.monotonic() + 100, False
            while time.monotonic() < end:
                row = self.request("GET", "user-workloads/" + row["id"], actor="alice")
                execution = row["execution"]
                if name == "cancel" and execution["phase"] == "Running" and not cancelled:
                    row = self.cli(
                        "user-workload",
                        "cancel",
                        row["id"],
                        "--revision",
                        str(row["revision"]),
                        "--key",
                        "cancel",
                        "--reason",
                        "bounded acceptance",
                        actor="alice",
                    )
                    cancelled = True
                if execution["phase"] == "Finished":
                    break
                time.sleep(0.5)
            result["last_observed"] = row
            save(self.here / "user-result.json", result)
            assert row["execution"]["phase"] == "Finished", "user execution did not finish"
            assert (
                row["execution"]["outcome"]
                == {
                    "sum": "Succeeded",
                    "json": "Succeeded",
                    "cancel": "Cancelled",
                    "timeout": "TimedOut",
                }[name]
            ), row["execution"]
            assert not row["reservation_active"]
            self.spawn_agent.terminate()
            self.spawn_agent.wait(10)
            pods = self.api.request("GET", f"/api/v1/namespaces/{self.cfg['namespace']}/pods")[
                "items"
            ]
            logs = [
                self.api.logs(self.cfg["namespace"], p["metadata"]["name"], "workload")
                for p in pods
            ]
            save(self.here / (name + "-logs.json"), logs)
            if name == "sum":
                assert any("sum=45:literal $(HOME)" in value for value in logs)
            if name == "json":
                assert any('"squares": [0, 1, 4, 9, 16]' in value for value in logs)
            with CpuJournal(
                self.directory, UserCpuJobs(self.api, self.cfg), inventory=True
            ) as journal:
                for _ in range(30):
                    try:
                        journal.cleanup(row["execution"]["attempt_id"])
                        break
                    except (ProtocolError, KubernetesError):
                        time.sleep(0.5)
                else:
                    raise RuntimeError("terminal cleanup unresolved")
            result["programs"].append(
                {"name": name, "submission_id": row["id"], **row["execution"]}
            )
            save(self.here / "user-result.json", result)
            print(name + ": " + row["execution"]["outcome"], flush=True)
        with psycopg.connect(self.db.dsn) as c:
            assert (
                c.execute(
                    "SELECT count(*) FROM control.reservations WHERE state<>'Released'"
                ).fetchone()[0]
                == 0
            )
            holds = c.execute(
                "SELECT state,unconsumed_microcredits,provisional_microcredits,finalized_microcredits FROM control.credit_holds"
            ).fetchall()
            assert len(holds) == 4 and all(
                s == "Released" and remaining == provisional == 0
                for s, remaining, provisional, _ in holds
            )
            result["credit_microcredits"] = sum(row[3] for row in holds)
            assert result["credit_microcredits"] > 0
            assert (
                abs(
                    c.execute(
                        "SELECT sum(amount_microcredits) FROM control.credit_postings WHERE kind='Charge'"
                    ).fetchone()[0]
                )
                == result["credit_microcredits"]
            )
            result["usage"] = c.execute(
                "SELECT sum(cpu_millicore_ms),sum(gpu_ms) FROM control.ledger"
            ).fetchone()
        result["finished_at"] = datetime.now(UTC).isoformat()
        save(self.here / "user-result.json", result)

    def start_agent(self):
        import subprocess
        import sys

        with (self.here / "user-agent.log").open("a") as output:
            proc = subprocess.Popen(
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
                stdout=output,
                stderr=output,
            )
        self.processes.append(proc)
        return proc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--kubeconfig", type=Path, required=True)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    if not args.execute:
        print(
            "Plan: 9 fresh namespace/RBAC/quota objects; 4 sequential Jobs + NetworkPolicies; GPU0; CPU250m/RAM256Mi/job; <=60s/job. Explicit --execute required."
        )
        return
    args.directory.mkdir(mode=0o700, parents=False, exist_ok=False)
    scope = UserScope(args.kubeconfig, args.directory.resolve())
    run = None
    try:
        scope.prepare()
        run = UserRun(args.directory.resolve())
        run.open()
        run.run()
    finally:
        if run is not None:
            run.close()
        scope.cleanup()


if __name__ == "__main__":
    main()
