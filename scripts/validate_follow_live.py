"""Opt-in v0.34 sampled follow using fresh real CPU UIDs and dedicated test identities."""

import argparse
import json
import subprocess
import sys
import threading
import time
from datetime import UTC, datetime
from pathlib import Path

from gateway_live_scope import Scope
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_client.client import ApiError, Client
from validate_gateway_live import Journey, isolated_reply, wait_for


class FollowJourney(Journey):
    def access(self):
        admin = self.clients["operator"]
        provider = admin.change_reader_provider("verify", 0, "real follow reader", "verify")
        admin.change_reader_provider("activate", provider["revision"], "activate", "activate")
        admin.activate_cluster_issuer(0, "follow acceptance", "issuer")
        leases = {who: self.lease(who) for who in ("alice", "bob")}
        alice, bob = self.views["alice"], self.views["bob"]
        with Client(self.url, self.tokens["alice"], verify=self.verify) as client:
            values = list(
                client.follow_cluster_objects(leases["alice"]["id"], alice["attempt_id"], "pods", 3)
            )
            assert values[-1]["type"] == "end"
            for value in values[:-1]:
                isolated_reply(value, self.objects["alice"]["pod"]["metadata"]["uid"])
            try:
                list(
                    client.follow_cluster_objects(
                        leases["alice"]["id"], bob["attempt_id"], "pods", 1
                    )
                )
            except ApiError as error:
                assert error.status == 404
            else:
                raise AssertionError("other owner followed")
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
                str(self.here / "bob.token"),
                "cluster",
                "access",
                "follow",
                leases["bob"]["id"],
                bob["attempt_id"],
                "jobs",
                "--seconds",
                "2",
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        assert result.returncode == 0, "CLI follow failed"
        assert "gpc1." not in result.stdout and all(
            t not in result.stdout + result.stderr for t in self.tokens.values()
        )
        raw = [json.loads(line) for line in result.stdout.splitlines()]
        assert raw[-1]["type"] == "end"
        for value in raw[:-1]:
            isolated_reply(value, self.objects["bob"]["job"]["metadata"]["uid"])
        self.stage(
            "follow-owner-and-cli",
            alice_frames=len(values),
            bob_cli_frames=len(raw),
            other_owner_status=404,
        )
        self.connected(leases)

    def observe(self, who, lease, resource, seconds, values, errors, first, empty, finished):
        try:
            with Client(self.url, self.tokens[who], verify=self.verify) as client:
                for value in client.follow_cluster_objects(
                    lease["id"], self.views[who]["attempt_id"], resource, seconds
                ):
                    values.append(value)
                    if value["type"] == "snapshot":
                        first.set()
                        if not value["items"]:
                            empty.set()
        except ApiError as error:
            errors.append(error.code)
        finally:
            finished.set()

    def connected(self, leases):
        before = self.snapshot()
        values, errors = [], []
        first, empty, finished = threading.Event(), threading.Event(), threading.Event()
        thread = threading.Thread(
            target=self.observe,
            args=("alice", leases["alice"], "pods", 30, values, errors, first, empty, finished),
        )
        thread.start()
        try:
            assert first.wait(8)
            lease = leases["alice"]
            self.clients["operator"].change_access_lease(
                lease["id"],
                "revoke",
                {"reason": "connected follow revoke"},
                lease["revision"],
                "follow-revoke",
            )
            begin = time.monotonic()
            assert finished.wait(2), "follow revoke exceeded local 2s gate"
            elapsed = time.monotonic() - begin
            assert errors == ["StreamInterrupted"]
            assert all(v["type"] != "end" for v in values)
            self.stage(
                "connected-follow-revocation",
                first_close_seconds=elapsed,
                gate_seconds=2,
                snapshot_frames=len(values),
            )
        finally:
            thread.join(35)
            assert not thread.is_alive()
        values, errors = [], []
        first, empty, finished = threading.Event(), threading.Event(), threading.Event()
        thread = threading.Thread(
            target=self.observe,
            args=("bob", leases["bob"], "jobs", 15, values, errors, first, empty, finished),
        )
        thread.start()
        try:
            assert first.wait(8)
            with CpuJournal(self.here / "agent", self.backend, inventory=True) as journal:
                journal.cleanup(self.views["bob"]["attempt_id"])
            wait_for(
                lambda: self.backend.api.request("GET", self.backend.jobs)["items"],
                lambda items: all(
                    j["metadata"]["uid"] != self.objects["bob"]["job"]["metadata"]["uid"]
                    for j in items
                ),
                20,
            )
            replacement = self.scope.replace_job(self.objects["bob"]["job"])
            empty.clear()
            assert empty.wait(5)
            assert finished.wait(18) and not errors
            assert values[-1]["type"] == "end"
            assert all(replacement["metadata"]["uid"] not in json.dumps(v) for v in values)
            self.stage(
                "connected-follow-uid-replacement",
                old_uid=self.objects["bob"]["job"]["metadata"]["uid"],
                new_uid=replacement["metadata"]["uid"],
                empty_observed=True,
                frames=len(values),
            )
        finally:
            thread.join(35)
            assert not thread.is_alive()
        assert self.snapshot() == before
        self.record["accounting"] = before
        self.stage("follow-accounting-unchanged", unchanged=True)
        with CpuJournal(self.here / "agent", self.backend, inventory=True) as journal:
            journal.cleanup(self.views["alice"]["attempt_id"])
        self.record["finished_at"] = datetime.now(UTC)
        self.stage("follow-acceptance-complete")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kubeconfig", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args()
    here = args.directory.resolve()
    if len(str(here / "postgres/socket/.s.PGSQL.5432").encode()) > 107:
        parser.error("choose a shorter fresh --directory")
    here.mkdir(parents=True, mode=0o700, exist_ok=False)
    scope = Scope(args.kubeconfig, here)
    scope.namespace = scope.namespace.replace("v033", "v034")
    scope.record["namespace"] = scope.namespace
    journey = None
    try:
        scope.prepare()
        journey = FollowJourney(scope)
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
