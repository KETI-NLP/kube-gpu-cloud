"""Opt-in two-node CPU/Gloo user-training acceptance. No GPU, PVC or image pull."""

import argparse
import json
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import psycopg
from gateway_live_scope import DIRECT_CA, DIRECT_SERVER, save
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.main import Transport
from gpu_platform_agent.quantities import quantity
from gpu_platform_agent.report_relay import ReportTransport
from gpu_platform_agent.user_training_collector import UserTrainingCollector
from gpu_platform_agent.user_training_config import UserTrainingConfig
from gpu_platform_agent.user_training_jobs import UserTrainingJobs
from gpu_platform_agent.user_training_route import build_route
from training_volcano_scope import TrainingScope
from user_training_live_plan import (
    POOL,
    ROOT,
    bodies,
    dns_addresses,
    plan,
    results,
    scope_id,
    workload,
)
from validate_gpu_live import PROJECT
from validate_lws_live import RANKS
from validate_user_cpu_live import UserRun


def one(conn, statement):
    row = conn.execute(statement).fetchone()
    if row is None:
        raise ValueError("required accounting result missing")
    return row


class UserTrainingScope(TrainingScope):
    def __init__(self, kubeconfig, here, tag):
        super().__init__(kubeconfig, here, tag)
        self.bodies = bodies(tag)

    def preflight(self, stack, *, gpu=False):
        if gpu:
            raise ValueError("CPU-only scope")
        super().preflight(stack, gpu=False)
        dns = self.call(
            "GET", "/api/v1/namespaces/kube-system/services?labelSelector=k8s-app%3Dkube-dns"
        )["items"]
        if len(dns) != 1 or not dns[0]["spec"].get("clusterIP"):
            raise ValueError("one DNS service required")
        self.dns = dns[0]["spec"]["clusterIP"]
        slices = self.call(
            "GET",
            "/apis/discovery.k8s.io/v1/namespaces/kube-system/endpointslices?labelSelector=kubernetes.io%2Fservice-name%3D"
            + dns[0]["metadata"]["name"],
        )["items"]
        self.dns_addresses = dns_addresses(dns[0], slices)
        self.record["dns_binding"] = {
            "service_uid": dns[0]["metadata"]["uid"],
            "slice_uids": [x["metadata"]["uid"] for x in slices],
            "addresses": self.dns_addresses,
        }
        self.record["cpu_capacity"] = []
        for rank in RANKS:
            node = self.call("GET", "/api/v1/nodes/" + rank["node_name"])
            pods = self.call(
                "GET", "/api/v1/pods?fieldSelector=spec.nodeName%3D" + rank["node_name"]
            )["items"]
            active = [
                p for p in pods if p.get("status", {}).get("phase") not in ("Succeeded", "Failed")
            ]
            used = {m: quantity("0") for m in ("cpu", "memory")}
            for pod in active:
                spec = pod["spec"]
                for meter in used:
                    total = sum(
                        quantity(str(c.get("resources", {}).get("requests", {}).get(meter, "0")))
                        for c in spec.get("containers", []) + spec.get("initContainers", [])
                    )
                    used[meter] += max(
                        total,
                        quantity(
                            str(spec.get("resources", {}).get("requests", {}).get(meter, "0"))
                        ),
                    ) + quantity(str(spec.get("overhead", {}).get(meter, "0")))
            for meter, needed in (("cpu", "1"), ("memory", "2Gi")):
                if quantity(node["status"]["allocatable"][meter]) - used[meter] < quantity(needed):
                    raise ValueError("insufficient unrequested CPU/RAM")
            if len(active) + 1 > int(node["status"]["allocatable"]["pods"]):
                raise ValueError("insufficient Pod capacity")
            self.record["cpu_capacity"].append(
                {
                    "node": rank["node_name"],
                    "existing_requests": {k: str(v) for k, v in used.items()},
                }
            )
        self.save()

    def execution(self):
        def uid(kind, name):
            return next(
                r["uid"] for r in self.record["created"] if r["kind"] == kind and r["name"] == name
            )

        values = {
            "server": DIRECT_SERVER,
            "ca_file": str(self.here / "cluster-ca.pem"),
            "ca_sha256": DIRECT_CA,
            "token_file": str(self.here / "agent-execution.token"),
            "cluster_uid": self.record["preflight"]["cluster_uid"],
            "namespace": self.namespace,
            "namespace_uid": self.ns_uid,
            "project_id": PROJECT,
            "pool_id": POOL,
            "scope_id": scope_id(self.tag),
            "service_account": {"name": "workload", "uid": uid("ServiceAccount", "workload")},
            "agent_service_account_uid": uid("ServiceAccount", "agent-execution"),
            "queue": {"name": self.queue, "uid": uid("Queue", self.queue)},
            "ranks": [
                {
                    "rank": i,
                    "name": r["node_name"],
                    "uid": r["node_uid"],
                    "architecture": r["architecture"],
                }
                for i, r in enumerate(RANKS)
            ],
            "network": {
                "profile": "project-private",
                "contract": "attempt-peers-dns-v1",
                "dns_addresses": self.dns_addresses,
            },
            "gpu_class": None,
            "gpu_resource": None,
            "report_profile": "user-training-report-v1",
            "image_pull_policy": "Never",
        }
        return UserTrainingConfig(values).values


class TrainingRun(UserRun):
    config_type = UserTrainingConfig
    runtime = UserTrainingJobs.runtime
    profile = "user-torchrun"

    @staticmethod
    def rate_price(meter):
        return "3600" if meter == "cpu" else "0"

    def cli(self, *args, actor="operator"):
        if args[:2] == ("agent", "register"):
            args = (*args, "--routing", str(self.here / "route.json"))
        return super().cli(*args, actor=actor)

    def configure(self):
        with CpuJournal(
            self.directory, UserTrainingJobs(self.api, self.cfg), inventory=True
        ) as journal:
            report = journal.inventory()
            save(self.here / "initial-inventory.json", report)
            if report["issues"] or report["quarantined"] or not report["scan_complete"]:
                raise ValueError("empty verified inventory required before submission")
        policy = json.loads((ROOT / "examples/user-workloads/policy.json").read_text())
        policy.update(
            project_id=PROJECT,
            pool_id=POOL,
            allowed_registries=["nvcr.io"],
            storage_grants=[
                {"storage_id": storage_id, "writable": True}
                for storage_id in sorted(
                    {
                        item["storage_id"]
                        for item in self.cfg.values.get("references", {}).get("storage", [])
                    }
                )
            ],
            secret_grants=[],
        )
        self.request(
            "PUT",
            "user-workload-policies",
            {"policy": policy, "enabled": True, "reason": "bounded CPU/Gloo acceptance"},
            revision=0,
            key="policy",
        )
        version = str(uuid4())
        self.request(
            "POST",
            f"credit/rates/{version}:publish",
            {
                "effective_at": "2020-01-01T00:00:00Z",
                "reason": "CPU internal budget test",
                "rates": [
                    {
                        "tier": "cpu-test",
                        "resource_class": m,
                        "meter": m,
                        "basis_quantity": "1",
                        "basis_ms": "3600000",
                        "price_microcredits": self.rate_price(m),
                    }
                    for m in ("gpu", "cpu", "memory")
                ],
            },
            revision=0,
            key="cpu-rate",
        )
        self.request(
            "PUT",
            f"credit/rate-bindings/{PROJECT}/user-torchrun",
            {
                "version_id": version,
                "tier": "cpu-test",
                "classes": {m: m for m in ("gpu", "cpu", "memory")},
                "cleanup_margin_ms": 30000,
                "reason": "CPU usage charges",
            },
            revision=1,
            key="cpu-binding",
        )

    def capture_source(self, target):
        # Preserve launcher/DNS errors before deadline deletion makes logs unavailable.
        try:
            pods = self.api.request("GET", f"/api/v1/namespaces/{self.cfg['namespace']}/pods")[
                "items"
            ]
            save(self.here / f"target-{target}-pods.json", pods)
            for pod in pods:
                try:
                    logs = self.api.logs(self.cfg["namespace"], pod["metadata"]["name"], "workload")
                    if not logs.startswith("unable to retrieve container logs"):
                        save(
                            self.here / ("source-" + pod["metadata"]["uid"] + ".json"),
                            {
                                "pod_uid": pod["metadata"]["uid"],
                                "node": pod["spec"].get("nodeName"),
                                "logs": logs,
                            },
                        )
                except KubernetesError:
                    pass  # Pending Pod has no logs; this never counts as successful reporting.
        except KubernetesError:
            pass

    def run(self, scenario=None, resume=False):
        self.configure()
        record = {
            "started_at": datetime.now(UTC).isoformat(),
            "scope": self.cfg["namespace"],
            "gpu_jobs": 0,
            "pvc": 0,
            "cases": [],
            "accepted": False,
        }
        save(self.here / "training-result.json", record)
        for target in (2, 3):
            spec = workload(target)
            path = self.here / f"target-{target}.json"
            save(path, spec)
            row = self.cli(
                "user-workload", "submit", str(path), "--key", f"submit-{target}", actor="alice"
            )
            row = self.cli(
                "user-workload",
                "start",
                row["id"],
                "--revision",
                "1",
                "--key",
                f"start-{target}",
                actor="alice",
            )
            agent = self.start_agent()
            end = time.monotonic() + 110
            captured = 0.0
            while time.monotonic() < end:
                row = self.request("GET", "user-workloads/" + row["id"], actor="alice")
                record["last_observed"] = row
                save(self.here / "training-result.json", record)
                if time.monotonic() - captured >= 2:
                    self.capture_source(target)
                    captured = time.monotonic()
                if row["execution"]["phase"] == "Finished":
                    break
                time.sleep(0.5)
            agent.terminate()
            agent.wait(10)
            if (
                row["execution"]["phase"] != "Finished"
                or row["execution"]["outcome"] != "Succeeded"
                or row["execution"]["release_state"] != "ReleaseVerified"
            ):
                raise ValueError("retain source: two-rank successful release not verified")
            pods = self.api.request("GET", f"/api/v1/namespaces/{self.cfg['namespace']}/pods")[
                "items"
            ]
            logs = [
                self.api.logs(self.cfg["namespace"], p["metadata"]["name"], "workload")
                for p in pods
            ]
            save(self.here / f"target-{target}-logs.json", logs)
            numerical = results(logs, target)
            if {p["spec"]["nodeName"] for p in pods} != {r["node_name"] for r in RANKS}:
                raise ValueError("both distinct nodes required")
            control = Transport(
                self.url,
                self.identity["agent_id"],
                (self.directory / "agent.token").read_text().strip(),
            )
            with UserTrainingCollector(self.directory, self.cfg, self.api) as collector:
                collector.collect()
                if collector.deliver(control, lambda token: ReportTransport(self.url, token).send):
                    raise ValueError("retain source: reports not delivered")
                collected = collector.snapshot()
                save(self.here / f"target-{target}-collection.json", collected)
                own = [
                    i
                    for i in collected["items"]
                    if i["attempt_id"] == row["execution"]["attempt_id"]
                ]
                if len(own) != 2 or any(
                    i["lifecycle"] != "Retired" or i["collected_seq"] != 4 for i in own
                ):
                    raise ValueError("retain source: report completion not verified")
            progress = self.cli("user-workload", "progress", row["id"], actor="alice")
            save(self.here / f"target-{target}-progress.json", progress)
            with CpuJournal(
                self.directory, UserTrainingJobs(self.api, self.cfg), inventory=True
            ) as journal:
                for _ in range(40):
                    try:
                        journal.cleanup(row["execution"]["attempt_id"])
                        break
                    except (ProtocolError, KubernetesError):
                        time.sleep(0.5)
                else:
                    raise ValueError("retain scope: terminal cleanup unresolved")
            record["cases"].append(
                {
                    "submission_id": row["id"],
                    "execution": row["execution"],
                    "results": numerical,
                    "pods": [
                        {"uid": p["metadata"]["uid"], "node": p["spec"]["nodeName"]} for p in pods
                    ],
                }
            )
            save(self.here / "training-result.json", record)
            print(f"CPU target={target}: both ranks and SDK reports confirmed", flush=True)
        with psycopg.connect(self.db.dsn) as c:
            if one(c, "SELECT count(*) FROM control.reservations WHERE state<>'Released'")[0]:
                raise ValueError("reservation remains")
            holds = c.execute(
                "SELECT state,unconsumed_microcredits,provisional_microcredits,finalized_microcredits FROM control.credit_holds"
            ).fetchall()
            if len(holds) != 2 or any(s != "Released" or u != 0 or p != 0 for s, u, p, _ in holds):
                raise ValueError("Credit hold not finalized")
            credit = sum(h[3] for h in holds)
            charge = abs(
                one(
                    c,
                    "SELECT coalesce(sum(amount_microcredits),0) FROM control.credit_postings WHERE kind='Charge'",
                )[0]
            )
            usage = one(c, "SELECT sum(cpu_millicore_ms),sum(gpu_ms) FROM control.ledger")
            if credit <= 0 or charge != credit or usage[0] <= 0 or usage[1] != 0:
                raise ValueError("CPU Credit/ledger mismatch")
            record.update(credit_microcredits=credit, cpu_millicore_ms=usage[0], gpu_ms=usage[1])
        record.update(accepted=True, finished_at=datetime.now(UTC).isoformat())
        save(self.here / "training-result.json", record)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory", type=Path, required=True)
    p.add_argument("--tag", required=True)
    p.add_argument("--kubeconfig", type=Path)
    p.add_argument("--stack-record", type=Path)
    p.add_argument("--execute", action="store_true")
    p.add_argument("--expected-plan-sha256")
    args = p.parse_args()
    reviewed = plan(args.tag)
    if args.execute and args.expected_plan_sha256 != reviewed["sha256"]:
        p.error("execute requires the exact reviewed plan SHA-256")
    args.directory.mkdir(mode=0o700, parents=False, exist_ok=False)
    save(args.directory / "plan.json", reviewed)
    if not args.execute:
        print(
            json.dumps(
                {
                    "sha256": reviewed["sha256"],
                    "bootstrap_objects": len(reviewed["body"]["bootstrap"]),
                    "bounds": reviewed["body"]["bounds"],
                }
            )
        )
        return
    if not args.kubeconfig or not args.stack_record:
        p.error("execute requires explicit kubeconfig and stack record")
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
        run = TrainingRun(args.directory.resolve())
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
