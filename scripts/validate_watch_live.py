"""Opt-in native watch using fresh CPU UIDs, a dedicated watcher, and real kubectl."""

import argparse
import json
import subprocess
import threading
import time
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import httpx
from gateway_live_scope import Scope, scope_manifests
from gpu_platform_agent.cpu_journal import CpuJournal
from validate_gateway_live import Journey, isolated_reply, wait_for


class WatchScope(Scope):
    reader_account = "access-watcher"

    def manifests(self):
        result = json.loads(
            json.dumps(scope_manifests(self.namespace, self.tag)).replace(
                "access-reader", "access-watcher"
            )
        )
        for _, body in result:
            if body["kind"] == "Role" and body["metadata"]["name"] == self.reader_account:
                for rule in body["rules"]:
                    assert rule["resources"] in (["pods"], ["jobs"])
                    rule["verbs"].append("watch")
        return result

    def reader(self, identity):
        return {**super().reader(identity), "contract": "restricted-watch-v2"}


class WatchJourney(Journey):
    def endpoint(self, who):
        return (
            f"{self.url}/kubernetes/{self.leases[who]['id']}/attempts/"
            f"{self.views[who]['attempt_id']}/apis/batch/v1/namespaces/{self.scope.namespace}/jobs"
        )

    def headers(self, who):
        return {
            "Authorization": "Bearer "
            + self.clients[who].issue_cluster_credential(self.leases[who]["id"])["token"]
        }

    def get(self, who, headers, **params):
        return httpx.get(
            self.endpoint(who),
            headers=headers,
            params=params,
            verify=self.verify,
            trust_env=False,
            timeout=10,
        )

    def listing(self, who, headers):
        response = self.get(who, headers)
        assert response.status_code == 200, "list failed"
        isolated_reply(response.json(), self.objects[who]["job"]["metadata"]["uid"])
        return response.json()["metadata"]["resourceVersion"]

    def observe(self, who, headers, cursor, seconds):
        state = SimpleNamespace(
            values=[], errors=[], opened=threading.Event(), done=threading.Event()
        )

        def read():
            try:
                with httpx.Client(
                    verify=self.verify, trust_env=False, timeout=seconds + 5
                ) as client:
                    with client.stream(
                        "GET",
                        self.endpoint(who),
                        headers=headers,
                        params={
                            "watch": "true",
                            "resourceVersion": cursor,
                            "allowWatchBookmarks": "true",
                            "timeoutSeconds": seconds,
                        },
                    ) as response:
                        assert response.status_code == 200
                        state.opened.set()
                        for line in response.iter_lines():
                            state.values.append(json.loads(line))
            except Exception as error:
                state.errors.append(type(error).__name__)
            finally:
                state.done.set()

        state.thread = threading.Thread(target=read)
        state.thread.start()
        assert state.opened.wait(5), "watch did not open"
        return state

    def finish(self, state):
        state.thread.join(35)
        assert not state.thread.is_alive() and not state.errors

    def modify(self, marker):
        job = self.objects["alice"]["job"]
        path = f"/apis/batch/v1/namespaces/{self.scope.namespace}/jobs/{job['metadata']['name']}"
        current = self.scope.call("GET", path)
        assert (
            current["metadata"]["uid"] == job["metadata"]["uid"]
            and current["status"].get("succeeded") == 1
        )
        response = self.scope.admin.patch(
            path.lstrip("/"),
            headers={"Content-Type": "application/json-patch+json"},
            json=[
                {"op": "test", "path": "/metadata/uid", "value": job["metadata"]["uid"]},
                {
                    "op": "test",
                    "path": "/metadata/resourceVersion",
                    "value": current["metadata"]["resourceVersion"],
                },
                {
                    "op": "add",
                    "path": "/metadata/annotations/gpu-platform.dev~1watch-check",
                    "value": marker,
                },
            ],
        )
        assert response.status_code == 200, "test annotation failed"

    def access(self):
        admin = self.clients["operator"]
        provider = admin.change_reader_provider("verify", 0, "dedicated native watcher", "verify")
        assert provider["proof"]["permission_checks"] == 23
        admin.change_reader_provider("activate", provider["revision"], "activate", "activate")
        admin.activate_cluster_issuer(0, "native watch", "issuer")
        self.leases = {who: self.lease(who) for who in ("alice", "bob")}
        before = self.snapshot()
        headers = self.headers("alice")
        cursor = self.listing("alice", headers)
        assert cursor.startswith("gw2.")
        assert (
            self.get("bob", self.headers("bob"), watch="true", resourceVersion=cursor).status_code
            == 410
        )
        for marker in ("list-to-watch", "reconnect"):
            self.modify(marker)
            state = self.observe("alice", headers, cursor, 2)
            self.finish(state)
            changes = [v for v in state.values if v["type"] == "MODIFIED"]
            assert changes and all(
                v["object"]["metadata"]["uid"] == self.objects["alice"]["job"]["metadata"]["uid"]
                for v in changes
            )
            cursor = changes[-1]["object"]["metadata"]["resourceVersion"]
        self.stage("native-list-watch-reconnect", foreign_cursor_status=410, permission_checks=23)
        self.kubectl_watch()
        cursor = self.listing("alice", headers)
        state = self.observe("alice", headers, cursor, 30)
        try:
            lease = self.leases["alice"]
            admin.change_access_lease(
                lease["id"],
                "revoke",
                {"reason": "connected native revoke"},
                lease["revision"],
                "revoke",
            )
            started = time.monotonic()
            assert state.done.wait(2), "revocation exceeded local gate"
            self.stage(
                "native-connected-revoke", close_seconds=time.monotonic() - started, gate_seconds=2
            )
        finally:
            self.finish(state)
        headers = self.headers("bob")
        old = self.listing("bob", headers)
        self.stop(self.api_process)
        self.start_api()
        assert self.get("bob", headers, watch="true", resourceVersion=old).status_code == 410
        state = self.observe("bob", headers, self.listing("bob", headers), 10)
        try:
            with CpuJournal(self.here / "agent", self.backend, inventory=True) as journal:
                journal.cleanup(self.views["bob"]["attempt_id"])
            wait_for(
                lambda: self.backend.api.request("GET", self.backend.jobs)["items"],
                lambda rows: all(
                    j["metadata"]["uid"] != self.objects["bob"]["job"]["metadata"]["uid"]
                    for j in rows
                ),
                20,
            )
            replacement = self.scope.replace_job(self.objects["bob"]["job"])
        finally:
            self.finish(state)
        assert any(v["type"] == "DELETED" for v in state.values)
        assert replacement["metadata"]["uid"] not in json.dumps(state.values)
        self.stage(
            "native-restart-uid-replacement",
            restart_status=410,
            old_uid=self.objects["bob"]["job"]["metadata"]["uid"],
            new_uid=replacement["metadata"]["uid"],
            deleted=True,
            replacement_excluded=True,
        )
        assert self.snapshot() == before
        self.record["accounting"] = before
        with CpuJournal(self.here / "agent", self.backend, inventory=True) as journal:
            journal.cleanup(self.views["alice"]["attempt_id"])
        self.record["finished_at"] = datetime.now(UTC)
        self.stage("native-watch-acceptance-complete", accounting_unchanged=True)

    def kubectl_watch(self):
        config = self.here / "alice-cluster.yaml"
        self.cli(
            "alice",
            "cluster",
            "access",
            "kubeconfig",
            self.leases["alice"]["id"],
            self.views["alice"]["attempt_id"],
            "--file",
            str(config),
        )
        command = [
            "kubectl",
            "--kubeconfig",
            str(config),
            "--cache-dir",
            str(self.here / "cache"),
            "--request-timeout=5s",
            "get",
            "jobs",
            "--watch",
            "--output-watch-events",
            "-o",
            "json",
        ]
        process = subprocess.Popen(
            command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )
        self.processes.append(process)
        time.sleep(2)
        self.modify("kubectl-watch")
        stdout, stderr = process.communicate(timeout=12)
        decoder, values, pending = json.JSONDecoder(), [], stdout.strip()
        while pending:
            value, end = decoder.raw_decode(pending)
            values.append(value)
            pending = pending[end:].lstrip()
        assert any(v.get("type") == "MODIFIED" for v in values), "kubectl native event missing"
        assert all(
            v["object"]["metadata"]["uid"] == self.objects["alice"]["job"]["metadata"]["uid"]
            for v in values
        )
        (self.here / "kubectl-events.json").write_text(json.dumps(values, indent=2) + "\n")
        assert "gpc1." not in stdout + stderr and all(
            t not in stdout + stderr for t in self.tokens.values()
        )
        self.stage("actual-kubectl-list-watch", modified=True, exit=process.returncode)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kubeconfig", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args()
    here = args.directory.resolve()
    if len(str(here / "postgres/socket/.s.PGSQL.5432").encode()) > 107:
        parser.error("choose shorter fresh --directory")
    here.mkdir(parents=True, mode=0o700, exist_ok=False)
    scope = WatchScope(args.kubeconfig, here)
    scope.namespace = scope.namespace.replace("v033", "v035")
    scope.record["namespace"] = scope.namespace
    journey = None
    try:
        scope.prepare()
        journey = WatchJourney(scope)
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
