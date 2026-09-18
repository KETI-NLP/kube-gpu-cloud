"""Fresh bounded CPU logs acceptance; separate logger identity and explicit grants."""

import argparse
import copy
import json
import threading
import time
from datetime import UTC, datetime
from pathlib import Path

import psycopg
from gateway_live_scope import Scope, private, save
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_client.client import ApiError, Client
from validate_gateway_live import Journey, wait_for
from validate_reader_provider_live import manifests


class LogScope(Scope):
    def manifests(self):
        result = super().manifests()
        extra = json.loads(
            json.dumps(manifests(self.namespace, "gp-access-logger-" + self.tag)[1:]).replace(
                "access-reader", "access-logger"
            )
        )
        for _, body in extra:
            if body["kind"] == "Role":
                body["rules"] = [
                    {"apiGroups": [""], "resources": ["pods"], "verbs": ["get", "list"]},
                    {"apiGroups": [""], "resources": ["pods/log"], "verbs": ["get"]},
                ]
        return result + extra

    def prepare(self):
        super().prepare()
        token = self.call(
            "POST",
            f"/api/v1/namespaces/{self.namespace}/serviceaccounts/access-logger/token",
            {
                "apiVersion": "authentication.k8s.io/v1",
                "kind": "TokenRequest",
                "spec": {"audiences": [], "expirationSeconds": 900},
            },
        )["status"]["token"]
        self.tokens["access-logger"] = token
        private(self.here / "access-logger.token", token)

    def logger(self, identity):
        old = self.reader_account
        self.reader_account = "access-logger"
        try:
            return {**self.reader(identity), "contract": "restricted-log-v1"}
        finally:
            self.reader_account = old

    def replace_pod(self, pod):
        body = {
            "apiVersion": "v1",
            "kind": "Pod",
            "metadata": {"name": pod["metadata"]["name"], "namespace": self.namespace},
            "spec": copy.deepcopy(pod["spec"]),
        }
        body["spec"].pop("nodeName", None)
        body["spec"]["schedulingGates"] = [{"name": "gpu-platform.dev/log-test"}]
        path = f"/api/v1/namespaces/{self.namespace}/pods"
        made = self.call("POST", path, body)
        self.record["replacement"] = {
            "path": path + "/" + made["metadata"]["name"],
            "uid": made["metadata"]["uid"],
        }
        self.save()
        return made


class LogJourney(Journey):
    def start_api(self):
        config = json.loads(self.config.read_text())
        if "log_provider" not in config:
            config["log_provider"] = self.scope.logger(
                {k: self.identity[k] for k in ("agent_id", "source_id")}
            )
            save(self.config, config)
        super().start_api()

    def setup(self):
        super().setup()
        admin = self.clients["operator"]
        proof = admin.change_reader_provider("verify", 0, "reader", "reader-verify")
        admin.change_reader_provider("activate", proof["revision"], "reader", "reader-active")
        proof = admin.change_log_provider("verify", 0, "explicit dedicated logger", "log-verify")
        assert proof["proof"]["permission_checks"] == 23
        admin.change_log_provider("activate", proof["revision"], "logger", "log-active")
        admin.activate_cluster_issuer(0, "log acceptance", "issuer")
        self.leases = {who: self.lease(who, "workload-log-reader") for who in ("alice", "bob")}
        self.observer = self.lease("alice", "workload-observer")
        self.stage("explicit-log-grants-ready", permission_checks=23)

    def execute(self):
        errors = []

        def connected():
            try:
                wait_for(lambda: getattr(self, "items", None), bool, 10)
                view = wait_for(
                    lambda: self.clients["alice"].workload(self.items["alice"]["workload_id"]),
                    lambda v: v["phase"] == "Running",
                    30,
                )
                evidence = wait_for(
                    lambda: self.clients["alice"].access_objects(
                        self.leases["alice"]["id"], view["attempt_id"]
                    ),
                    lambda v: any(e["resource"] == "pods" for e in v["items"]),
                    10,
                )
                uid = next(e["object_uid"] for e in evidence["items"] if e["resource"] == "pods")
                wait_for(
                    lambda: self.backend.api.request("GET", self.backend.pods)["items"],
                    lambda rows: any(
                        p["metadata"]["uid"] == uid
                        and any(
                            status.get("name") == "cpu" and status.get("state", {}).get("running")
                            for status in p.get("status", {}).get("containerStatuses", [])
                        )
                        for p in rows
                    ),
                    10,
                )
                self.running_revoke(view, uid)
            except BaseException as error:
                errors.append(type(error).__name__)
                self.record["running_log_failure"] = (
                    str(error) if isinstance(error, AssertionError) else type(error).__name__
                )

        thread = threading.Thread(target=connected)
        thread.start()
        try:
            super().execute()
        finally:
            thread.join(45)
        assert not thread.is_alive() and not errors, errors

    def running_revoke(self, view, uid):
        import asyncio

        import httpx
        from gpu_platform.adapters.object_provider import KubernetesObjectProvider, ProviderConfig
        from gpu_platform.adapters.pod_logs import log_chunks

        config = json.loads(self.config.read_text())
        provider = KubernetesObjectProvider(ProviderConfig.load(config["log_provider"]))
        ns = self.scope.namespace
        pod = next(
            p
            for p in self.backend.api.request("GET", self.backend.pods)["items"]
            if p["metadata"]["uid"] == uid
        )
        path = f"/api/v1/namespaces/{ns}/pods/{pod['metadata']['name']}/log"
        with httpx.Client(verify=provider._context, trust_env=False, timeout=5) as client:
            response = client.get(
                provider.config.server + path,
                params={
                    "container": "cpu",
                    "follow": "false",
                    "tailLines": 100,
                    "limitBytes": 262145,
                    "previous": "false",
                    "insecureSkipTLSVerifyBackend": "false",
                },
                headers={
                    "Authorization": "Bearer " + provider._token.decode(),
                    "Accept": "*/*",
                    "Accept-Encoding": "identity",
                },
            )
            self.stage(
                "logger-upstream-probe",
                status=response.status_code,
                content_type=response.headers.get("content-type"),
                encoding=response.headers.get("content-encoding"),
                cpu_marker_present=b"cpu-smoke" in response.content
                if response.status_code == 200
                else False,
                response_bytes=len(response.content),
            )
        started = time.monotonic()
        for path in [
            "/api/v1/namespaces/kube-system",
            f"/api/v1/namespaces/{ns}",
            f"/api/v1/namespaces/{ns}/pods?limit=1000",
            "/api/v1/namespaces/kube-system",
            f"/api/v1/namespaces/{ns}",
        ]:
            provider.get(path)
        self.stage("logger-identity-read-timing", five_reads_seconds=time.monotonic() - started)

        async def read():
            return b"".join(
                [v async for v in log_chunks(provider, pod["metadata"]["name"], "cpu", False, 100)]
            )

        raw = asyncio.run(read())
        assert b"cpu-smoke" in raw, "dedicated transport did not read known CPU marker"
        observed, done = threading.Event(), threading.Event()
        result, errors = [], []
        lease = self.leases["alice"]

        def consume():
            try:
                with Client(self.url, self.tokens["alice"], verify=self.verify) as client:
                    for frame in client.pod_logs(lease["id"], view["attempt_id"], uid, True):
                        result.append(frame)
                        if frame["type"] == "chunk":
                            observed.set()
            except ApiError as error:
                errors.append(error.code)
            finally:
                done.set()

        thread = threading.Thread(target=consume)
        thread.start()
        try:
            assert observed.wait(8), (
                f"no running CPU log; errors={errors}; frame_types={[v['type'] for v in result]}"
            )
            assert "cpu-smoke" in "".join(f.get("text", "") for f in result)
            self.clients["operator"].change_access_lease(
                lease["id"],
                "revoke",
                {"reason": "connected log revoke"},
                lease["revision"],
                "revoke-log",
            )
            start = time.monotonic()
            assert done.wait(2), "log revoke exceeded local 2s gate"
            elapsed = time.monotonic() - start
            assert errors == ["LogInterrupted"] and all(f["type"] != "end" for f in result)
            self.stage("running-cpu-log-revoke", close_seconds=elapsed, gate_seconds=2)
        finally:
            thread.join(35)
            assert not thread.is_alive()

    def access(self):
        before = self.snapshot()
        bob = self.views["bob"]
        uid = self.objects["bob"]["pod"]["metadata"]["uid"]

        def read(who, lease, view, pod):
            return list(self.clients[who].pod_logs(lease["id"], view["attempt_id"], pod))

        data = read("bob", self.leases["bob"], bob, uid)
        assert data[-1]["reason"] == "SourceClosed" and "cpu-smoke" in "".join(
            x.get("text", "") for x in data
        )
        cli = self.cli(
            "bob", "cluster", "access", "logs", self.leases["bob"]["id"], bob["attempt_id"], uid
        )
        assert cli[-1]["type"] == "end"
        for who, lease, view, pod, status in [
            (
                "alice",
                self.observer,
                self.views["alice"],
                self.objects["alice"]["pod"]["metadata"]["uid"],
                403,
            ),
            (
                "bob",
                self.leases["bob"],
                self.views["alice"],
                self.objects["alice"]["pod"]["metadata"]["uid"],
                404,
            ),
        ]:
            try:
                read(who, lease, view, pod)
            except ApiError as error:
                assert error.status == status
            else:
                raise AssertionError("unauthorized log read")
        delegated = self.lease("alice", "project-log-reader")
        assert read("alice", delegated, bob, uid)[-1]["type"] == "end"
        self.stage(
            "cpu-logs-cli-owner-delegation",
            observer_status=403,
            other_owner_status=404,
            project_explicit=True,
        )
        with CpuJournal(self.here / "agent", self.backend, inventory=True) as journal:
            journal.cleanup(bob["attempt_id"])
        wait_for(
            lambda: self.backend.api.request("GET", self.backend.pods)["items"],
            lambda rows: all(p["metadata"]["uid"] != uid for p in rows),
            20,
        )
        replacement = self.scope.replace_pod(self.objects["bob"]["pod"])
        try:
            read("bob", self.leases["bob"], bob, uid)
        except ApiError as error:
            assert error.status == 404
        else:
            raise AssertionError("replacement inherited log access")
        self.stage(
            "same-name-pod-uid-isolation",
            old_uid=uid,
            new_uid=replacement["metadata"]["uid"],
            status=404,
            scheduling_gated=True,
        )
        assert before == self.snapshot()
        self.record["accounting"] = before
        with psycopg.connect(self.pg.dsn) as conn:
            count = conn.execute(
                "SELECT count(*) FROM control.audit WHERE action='cluster.logs.open'"
            ).fetchone()[0]
            assert count >= 4
            self.record["log_open_audit_count"] = count
        with CpuJournal(self.here / "agent", self.backend, inventory=True) as journal:
            journal.cleanup(self.views["alice"]["attempt_id"])
        self.record["finished_at"] = datetime.now(UTC)
        self.stage("logs-acceptance-complete", accounting_unchanged=True)

    def cli(self, who, *args):
        # Parent CLI helper expects one JSON document; log output is NDJSON.
        if "logs" not in args:
            return super().cli(who, *args)
        import subprocess
        import sys

        result = subprocess.run(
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
        assert result.returncode == 0, "log CLI failed"
        assert "gpc1." not in result.stdout + result.stderr and all(
            t not in result.stdout + result.stderr for t in self.tokens.values()
        )
        return [json.loads(line) for line in result.stdout.splitlines()]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kubeconfig", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args()
    here = args.directory.resolve()
    if len(str(here / "postgres/socket/.s.PGSQL.5432").encode()) > 107:
        parser.error("use shorter fresh path")
    here.mkdir(parents=True, mode=0o700, exist_ok=False)
    scope = LogScope(args.kubeconfig, here)
    scope.namespace = scope.namespace.replace("v033", "v036")
    scope.record["namespace"] = scope.namespace
    journey = None
    try:
        scope.prepare()
        journey = LogJourney(scope)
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
    assert set(scope.record["revoked_sa_statuses"].values()) == {401}


if __name__ == "__main__":
    main()
