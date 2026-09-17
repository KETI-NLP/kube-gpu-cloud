"""Opt-in two-node DDP process journeys in a separately bootstrapped development scope."""

import argparse
import base64
import json
import os
import ssl
import subprocess
import sys
import time
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

import psycopg
from gpu_platform.domain.accounting import union_ms
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.ddp_jobs import DdpConfig, DdpJobs
from gpu_platform_agent.journal import milliseconds
from gpu_platform_agent.kubernetes_http import KubernetesError, KubernetesHTTPS, NoRedirect
from gpu_platform_agent.main import Transport, cycle
from psycopg.rows import dict_row
from validate_gpu_live import PROJECT, ROOT, LiveRun, save


def crash_after_create(here, url):
    config = DdpConfig(json.loads((here / "execution-config.json").read_text()))
    remote = KubernetesHTTPS(config)

    class Crash:
        def request(self, method, path, body=None, *, patch=False):
            response = remote.request(method, path, body, patch=patch)
            if (
                method == "POST"
                and path.endswith("/jobs")
                and body["metadata"]["name"].endswith("-r1")
            ):
                save(
                    here / "ddp-crash.json",
                    {
                        "name": response["metadata"]["name"],
                        "uid": response["metadata"]["uid"],
                        "at": datetime.now(UTC).isoformat(),
                    },
                )
                os._exit(73)
            return response

    directory = here / "agent"
    identity = json.loads((directory / "identity.json").read_text())
    with CpuJournal(directory, DdpJobs(Crash(), config)) as journal:
        cycle(
            journal,
            Transport(url, identity["agent_id"], (directory / "agent.token").read_text().strip()),
        )


def training_results(text):
    # Native NCCL stdio may flush a partial line before Python's JSON write.
    # Decode only the fixed report marker, without assuming it begins a log line.
    marker = '{"profile": "ddp-smoke-v1"'
    start = 0
    results = []
    while (start := text.find(marker, start)) >= 0:
        result, consumed = json.JSONDecoder().raw_decode(text[start:])
        results.append(result)
        start += consumed
    return results


class DdpRun(LiveRun):
    config_type = DdpConfig
    runtime = DdpJobs.runtime
    profile = "ddp-smoke"

    def recovery_issuer_scope(self):
        return {
            "backend": "kubernetes-ddp-v1",
            **{k: self.cfg[k] for k in ("cluster_uid", "namespace", "namespace_uid")},
            "node_uid": self.cfg["ranks"][0]["node_uid"],
            "group_scope": {
                "namespace_uid": self.cfg["namespace_uid"],
                "ranks": self.cfg["ranks"],
                "hold_seconds": self.cfg.values.get("hold_seconds", 0),
            },
        }

    def objects(self, kind):
        group = "/apis/batch/v1" if kind == "jobs" else "/api/v1"
        return self.api.request("GET", f"{group}/namespaces/{self.cfg['namespace']}/{kind}")[
            "items"
        ]

    def logs(self, pods):
        assert self.kubeconfig
        logs = []
        for pod in pods:
            result = subprocess.run(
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
            logs.append(
                {
                    "pod_uid": pod["metadata"]["uid"],
                    "rank": pod["metadata"]["labels"]["gpu-platform.dev/rank"],
                    "available": result.returncode == 0
                    and not result.stdout.startswith("unable to retrieve container logs"),
                    "text": result.stdout,
                }
            )
        return logs

    def inject_rank_failure(self, jobs, pods):
        # Read operator config in memory, never pass it into the execution agent.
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
        cfg = json.loads(raw.stdout)
        cluster = cfg["clusters"][0]["cluster"]
        token = cfg["users"][0]["user"]["token"]
        http = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),
            NoRedirect(),
            urllib.request.HTTPSHandler(
                context=ssl.create_default_context(
                    cadata=base64.b64decode(cluster["certificate-authority-data"]).decode()
                )
            ),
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
        pod = next(p for p in pods if p["metadata"]["labels"]["gpu-platform.dev/rank"] == "1")
        job = next(j for j in jobs if j["metadata"]["name"].endswith("-r1"))
        assert pod["status"]["phase"] == "Running" and any(
            o["uid"] == job["metadata"]["uid"] for o in pod["metadata"]["ownerReferences"]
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
            "injection": "rank1 UID/resourceVersion-bound Pod deletion, grace1",
        }

    def run(self, scenario, resume=False):
        output = self.here / (scenario + "-result.json")
        assert resume or not output.exists(), "existing scenario requires explicit resume"
        previous = json.loads(output.read_text()) if resume else None
        assert previous is None or "finished_at" not in previous, "completed evidence is immutable"
        if previous and "allocation_summary" in previous:
            view = self.request(
                "GET", "workloads/" + previous["submission"]["workload_id"], actor="alice"
            )
            assert view["phase"] == "Finished" and view["release_state"] == "ReleaseVerified"
            assert view["attempt_id"] == previous["final"]["attempt_id"]
            assert previous["hold"]["state"] == "Released"
            assert (
                int(previous["hold"]["finalized_microcredits"])
                == previous["allocation_summary"]["gpu_ms_sum"]
            )
            assert view["time"]["consumed_ms"] == previous["allocation_summary"]["elapsed_union_ms"]
            previous.setdefault("resumes", []).append(
                {
                    "at": datetime.now(UTC).isoformat(),
                    "stage": "terminal cleanup only; original evidence retained",
                }
            )
            self.finish_cleanup(previous, output)
            return
        spec = json.loads(
            getattr(self, "spec_path", ROOT / "examples/ddp-workload.json").read_text()
        )
        spec_path = self.here / "workload.json"
        save(spec_path, spec)
        item = self.cli(
            "workload", "submit", str(spec_path), "--key", "ddp-" + scenario, actor="alice"
        )
        assert (
            self.cli(
                "workload", "submit", str(spec_path), "--key", "ddp-" + scenario, actor="alice"
            )
            == item
        )
        record = previous or {
            "scenario": scenario,
            "submission": item,
            "started_at": datetime.now(UTC).isoformat(),
            "transitions": [],
        }
        if previous:
            record.setdefault("resumes", []).append(datetime.now(UTC).isoformat())
        save(output, record)
        deadline = time.monotonic() + 150
        while True:
            assert time.monotonic() < deadline, "retain group journal and reservation after timeout"
            if scenario == "lost-create" and not (self.here / "ddp-crash.json").exists():
                result = subprocess.run(
                    [
                        sys.executable,
                        str(Path(__file__).resolve()),
                        "--directory",
                        str(self.here),
                        "--scenario",
                        "agent-crash",
                        "--url",
                        self.url,
                    ],
                    capture_output=True,
                    text=True,
                    timeout=45,
                )
                assert result.returncode in {0, 73}, result.stderr
                if result.returncode == 73:
                    record["crash"] = json.loads((self.here / "ddp-crash.json").read_text())
                    self.worker.terminate()
                    self.worker.wait(10)
                    self.worker = self.start("worker")
            else:
                self.agent()
            view = self.request("GET", "workloads/" + item["workload_id"], actor="alice")
            if not record["transitions"] or record["transitions"][-1] != view["phase"]:
                record["transitions"].append(view["phase"])
                print(scenario, view["phase"], flush=True)
            jobs, pods = self.objects("jobs"), self.objects("pods")
            if (
                view["phase"] == "Running"
                and len(pods) == 2
                and all(p["status"]["phase"] == "Running" for p in pods)
                and "injection" not in record
                and scenario in {"cancel", "failed-rank", "recovery"}
            ):
                record["before_stop"] = {
                    "usage": self.cli("usage", PROJECT, actor="alice"),
                    "balance": self.cli("credit", "balance", PROJECT),
                    "pods": pods,
                }
                assert record["before_stop"]["usage"]["reserved_gpu_units"] == 2
                if scenario in {"cancel", "recovery"}:
                    if scenario == "recovery":
                        from report_probe import probe

                        record["report_probe"] = probe(self, view, pods)
                    self.cli(
                        "workload",
                        "cancel",
                        item["workload_id"],
                        "--revision",
                        str(view["revision"]),
                        "--key",
                        "cancel-ddp",
                        actor="alice",
                    )
                    record["injection"] = {"kind": "API cancel after both Pods Running"}
                    if scenario == "recovery":
                        save(output, record)
                        record["recovery"] = self.recover(item["workload_id"])
                        # The disabled central agent remains fenced. Refresh retained terminal
                        # K8s evidence locally only, so cleanup uses the ordinary UID-safe path.
                        with CpuJournal(self.directory, DdpJobs(self.api, self.cfg)) as journal:
                            journal.refresh()
                        view = self.request(
                            "GET", "workloads/" + item["workload_id"], actor="alice"
                        )
                        jobs, pods = self.objects("jobs"), self.objects("pods")
                else:
                    record["injection"] = self.inject_rank_failure(jobs, pods)
            save(output, record)
            if view["phase"] == "Finished":
                record.update(final=view, jobs=jobs, pods=pods, logs=self.logs(pods))
                save(output, record)
                break
            time.sleep(0.3)
        assert view["release_state"] == "ReleaseVerified"
        expected = (
            "Cancelled"
            if scenario in {"cancel", "recovery"}
            else "Failed"
            if scenario == "failed-rank"
            else "Succeeded"
        )
        assert view["outcome"] == expected, view
        assert len(jobs) == len(pods) == 2
        assert {p["spec"]["nodeName"] for p in pods} == {r["node_name"] for r in self.cfg["ranks"]}
        assert len({p["metadata"]["uid"] for p in pods}) == 2
        for pod in pods:
            rank = int(pod["metadata"]["labels"]["gpu-platform.dev/rank"])
            assert pod["spec"]["containers"][0]["image"] == self.cfg["ranks"][rank]["image"]
            assert pod["status"]["containerStatuses"][0]["state"]["terminated"]["finishedAt"]
        if scenario in {"normal", "normal-socket", "lost-create"}:
            results = []
            for log in record["logs"]:
                results.extend(training_results(log["text"]))
            assert len(results) == 2 and {r["rank"] for r in results} == {0, 1}, record["logs"]
            assert all(r["world_size"] == 2 and r["weights"] == [1.75, 1.75] for r in results)
            assert len({r["torch"] for r in results}) == 1
            record["training_results"] = results
            if scenario == "normal-socket":
                assert all("Using network Socket" in log["text"] for log in record["logs"])
        if scenario == "lost-create":
            assert record["crash"]["uid"] in {j["metadata"]["uid"] for j in jobs}
        record["usage"] = self.cli("usage", PROJECT, actor="alice")
        record["balance"] = self.cli("credit", "balance", PROJECT)
        record["reconciliation"] = self.cli("recovery", "reconcile", PROJECT)
        assert record["usage"]["reserved_gpu_units"] == 0 and record["reconciliation"]["consistent"]
        with psycopg.connect(self.db.dsn, row_factory=dict_row) as c:
            record["ledger"] = c.execute(
                "SELECT gpu_ms,cpu_millicore_ms,memory_byte_ms,segment_start,segment_end FROM control.ledger WHERE attempt_id=%s ORDER BY segment_start",
                (view["attempt_id"],),
            ).fetchall()
            record["hold"] = c.execute(
                "SELECT state,initial_microcredits,finalized_microcredits FROM control.credit_holds WHERE attempt_id=%s",
                (view["attempt_id"],),
            ).fetchone()
        gpu_ms = sum(int(r["gpu_ms"]) for r in record["ledger"])
        interval_union = union_ms(
            [(r["segment_start"], r["segment_end"]) for r in record["ledger"]]
        )
        record["allocation_summary"] = {"gpu_ms_sum": gpu_ms, "elapsed_union_ms": interval_union}
        assert (
            record["hold"]["state"] == "Released"
            and record["hold"]["finalized_microcredits"] == gpu_ms
        )
        assert record["hold"]["initial_microcredits"] == 180000
        pod_ms = sum(
            milliseconds(p["status"]["containerStatuses"][0]["state"]["terminated"]["finishedAt"])
            - milliseconds(
                next(
                    c["lastTransitionTime"]
                    for c in p["status"]["conditions"]
                    if c["type"] == "PodScheduled" and c["status"] == "True"
                )
            )
            for p in pods
        )
        assert gpu_ms == pod_ms and 0 < interval_union <= gpu_ms
        assert view["time"]["consumed_ms"] == interval_union and not view["time"]["provisional"]
        save(output, record)
        self.finish_cleanup(record, output)

    def service_absent(self, attempt):
        try:
            self.api.request(
                "GET", f"/api/v1/namespaces/{self.cfg['namespace']}/services/gp-{attempt}-rdzv"
            )
        except KubernetesError as error:
            if error.status == 404:
                return True
            raise
        return False

    def finish_cleanup(self, record, output):
        attempt = record["final"]["attempt_id"]
        self.agent(attempt=attempt)
        for _ in range(60):
            if (
                not self.objects("jobs")
                and not self.objects("pods")
                and self.service_absent(attempt)
            ):
                break
            time.sleep(0.5)
        assert (
            not self.objects("jobs") and not self.objects("pods") and self.service_absent(attempt)
        )
        record.update(
            cleanup={"jobs": 0, "pods": 0, "owned_services": 0},
            finished_at=datetime.now(UTC).isoformat(),
        )
        save(output, record)
        print(record["scenario"], "passed", record["allocation_summary"], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument(
        "--scenario",
        choices=[
            "normal",
            "normal-socket",
            "cancel",
            "failed-rank",
            "lost-create",
            "recovery",
            "agent-crash",
        ],
        required=True,
    )
    parser.add_argument("--kubeconfig", type=Path)
    parser.add_argument("--url")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    if args.scenario == "agent-crash":
        crash_after_create(args.directory, args.url)
        return
    runner = DdpRun(args.directory, args.kubeconfig)
    try:
        runner.open()
        runner.run(args.scenario, args.resume)
    finally:
        runner.close()


if __name__ == "__main__":
    main()
