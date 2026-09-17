"""Bounded Pod-log collector. Independent process/storage from execution control."""

import argparse
import fcntl
import hashlib
import json
import os
import secrets
import sqlite3
import time
from pathlib import Path
from urllib.error import URLError

from gpu_platform_sdk.checkpoint_reporting import CHECKPOINT_REPORT_MARKER, checkpoint_progress
from gpu_platform_sdk.spool import ReportSpool
from gpu_platform_sdk.wire import MARKER, wire_identity

from gpu_platform_agent.cpu_jobs import LABEL
from gpu_platform_agent.ddp_jobs import RANK, DdpConfig, DdpJobs
from gpu_platform_agent.journal import ProtocolError, digest
from gpu_platform_agent.kubernetes_http import KubernetesError, KubernetesHTTPS
from gpu_platform_agent.main import Transport
from gpu_platform_agent.report_relay import ReportTransport


def profile_contract(profile, checkpoint=None):
    if profile == "pod-log-v1" and checkpoint is None:
        return {"baseline": 0, "end": 3, "total": 3}
    if profile == "pod-log-v2" and checkpoint:
        return checkpoint_progress(checkpoint["mode"])
    raise ProtocolError("unsupported report/checkpoint combination")


def frames(text, attempt, pod_uid, rank, *, profile="pod-log-v1", checkpoint=None):
    contract = profile_contract(profile, checkpoint)
    marker = CHECKPOINT_REPORT_MARKER if profile == "pod-log-v2" else MARKER
    frame_profile = "ddp-checkpoint-v4" if profile == "pod-log-v2" else "ddp-report-v2"
    if len(text.encode()) >= 262144:
        raise ProtocolError("log size limit reached; completeness unknown")
    identity = wire_identity(attempt, pod_uid, rank)
    result = []
    start = 0
    while (start := text.find(marker, start)) >= 0:
        frame, consumed = json.JSONDecoder().raw_decode(text[start + len(marker) :])
        if (
            not isinstance(frame, dict)
            or set(frame) != {"profile", "pod_uid", "report"}
            or frame["profile"] != frame_profile
            or frame["pod_uid"] != pod_uid
        ):
            raise ProtocolError("foreign report frame")
        body = frame["report"]
        if (
            not isinstance(body, dict)
            or any(body.get(k) != v for k, v in identity.items() if k != "producer_id")
            or body.get("total") != contract["total"]
            or body.get("completed") != contract["baseline"] + body.get("seq", 0) - 1
        ):
            raise ProtocolError("foreign or invalid fixed-profile progress")
        result.append(body)
        if len(result) > contract["end"] - contract["baseline"] + 1:
            raise ProtocolError("fixed-profile report count exceeded")
        start += len(marker) + consumed
    return identity, result


def validate_pod_source(backend, pod, part, rank, uid):
    meta = pod["metadata"]
    spec = pod["spec"]
    expected = part["manifest"]["spec"]["template"]["spec"]
    if (
        meta["uid"] != uid
        or meta.get("labels", {}).get(LABEL) != part["manifest"]["metadata"]["labels"][LABEL]
        or meta.get("labels", {}).get(RANK) != str(rank)
        or not any(
            o.get("uid") == part["job_uid"]
            and o.get("kind") == "Job"
            and o.get("controller") is True
            for o in meta.get("ownerReferences", [])
        )
        or not backend.ranks[rank].valid_pod_spec(expected, spec)
    ):
        raise ProtocolError("Pod source identity/spec changed")


class Collector:
    def __init__(self, directory, config, api, *, max_bytes=32 * 1024 * 1024):
        self.directory, self.config, self.api = Path(directory), config, api
        self.backend = DdpJobs(api, config)
        self.root = self.directory / "pod-reports"
        self.root.mkdir(mode=0o700, exist_ok=True)
        if self.root.is_symlink() or self.root.stat().st_mode & 0o077:
            raise ProtocolError("private collector directory required")
        self.lock = (self.root / "writer.lock").open("a+")
        try:
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            path = self.root / "registry.sqlite"
            fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o600)
            os.close(fd)
            if path.is_symlink() or path.stat().st_mode & 0o077:
                raise ProtocolError("private collector registry required")
            self.c = sqlite3.connect(path)
            self.c.row_factory = sqlite3.Row
            self.c.execute("PRAGMA synchronous=FULL")
            self.c.execute("PRAGMA secure_delete=ON")
            with self.c:
                self.c.execute(
                    "CREATE TABLE IF NOT EXISTS producers(id TEXT PRIMARY KEY,identity TEXT NOT NULL,pod_uid TEXT NOT NULL,token TEXT,state TEXT NOT NULL DEFAULT 'Healthy',status_seq INTEGER NOT NULL DEFAULT 0,registered INTEGER NOT NULL DEFAULT 0,complete INTEGER NOT NULL DEFAULT 0)"
                )
                columns = {r[1] for r in self.c.execute("PRAGMA table_info(producers)")}
                if "profile" not in columns:
                    self.c.execute(
                        "ALTER TABLE producers ADD COLUMN profile TEXT NOT NULL DEFAULT 'pod-log-v1'"
                    )
                if "progress_contract" not in columns:
                    self.c.execute("ALTER TABLE producers ADD COLUMN progress_contract TEXT")
            self.max_bytes = max_bytes
        except BaseException:
            self.lock.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.c.close()
        self.lock.close()

    def registry(self, identity, pod_uid, profile="pod-log-v1", contract=None):
        uid = identity["producer_id"]
        row = self.c.execute("SELECT * FROM producers WHERE id=?", (uid,)).fetchone()
        if row:
            if (
                json.loads(row["identity"]) != identity
                or row["pod_uid"] != pod_uid
                or row["profile"] != profile
                or (json.loads(row["progress_contract"]) if row["progress_contract"] else None)
                != contract
            ):
                raise ProtocolError("collector identity conflict")
            return row
        if self.c.execute("SELECT count(*) FROM producers").fetchone()[0] >= 100:
            raise BufferError("collector producer limit reached")
        with self.c:
            self.c.execute(
                "INSERT INTO producers(id,identity,pod_uid,token,profile,progress_contract) VALUES (?,?,?,?,?,?)",
                (
                    uid,
                    json.dumps(identity, sort_keys=True),
                    pod_uid,
                    secrets.token_urlsafe(32),
                    profile,
                    json.dumps(contract) if contract else None,
                ),
            )
        return self.c.execute("SELECT * FROM producers WHERE id=?", (uid,)).fetchone()

    def status(self, uid, state):
        with self.c:
            self.c.execute(
                "UPDATE producers SET state=?,status_seq=status_seq+1 WHERE id=?", (state, uid)
            )

    def validate_pod(self, pod, part, rank, uid):
        validate_pod_source(self.backend, pod, part, rank, uid)

    def collect(self):
        # Read-only snapshot: never takes the execution journal's writer lock or changes it.
        journal = self.directory / "journal.sqlite3"
        with sqlite3.connect(journal.as_uri() + "?mode=ro", uri=True) as source:
            binding = source.execute("SELECT value FROM meta WHERE key='cpu_config'").fetchone()
            if not binding or binding[0] != digest(self.config.values):
                raise ProtocolError("execution configuration mismatch")
            rows = source.execute(
                "SELECT attempt_id,state FROM executions ORDER BY rowid DESC LIMIT 50"
            ).fetchall()
        self.backend.preflight()
        for attempt, raw in rows:
            state = json.loads(raw)
            profile = state.get("manifest", {}).get("report_profile")
            if profile not in {"pod-log-v1", "pod-log-v2"}:
                continue
            checkpoint = state["manifest"].get("checkpoint")
            contract = profile_contract(profile, checkpoint)
            expected_count = contract["end"] - contract["baseline"] + 1
            for rank, part in enumerate(state.get("ranks", [])):
                if not part.get("job_uid") or len(part.get("pod_uids", [])) != 1:
                    continue
                pod_uid = part["pod_uids"][0]
                identity = wire_identity(attempt, pod_uid, rank)
                row = self.registry(
                    identity, pod_uid, profile, contract if profile == "pod-log-v2" else None
                )
                if row["complete"]:
                    continue
                uid = identity["producer_id"]
                try:
                    if (
                        sum(p.stat().st_size for p in self.root.iterdir() if p.is_file())
                        >= self.max_bytes
                    ):
                        raise BufferError("collector disk budget reached")
                    pods = self.backend.ranks[rank].list_pods()
                    pod = next((p for p in pods if p["metadata"]["uid"] == pod_uid), None)
                    if not pod:
                        raise ProtocolError("retained source Pod missing")
                    self.validate_pod(pod, part, rank, pod_uid)
                    path = f"/api/v1/namespaces/{self.config['namespace']}/pods/{pod['metadata']['name']}"
                    before = self.api.request("GET", path)
                    self.validate_pod(before, part, rank, pod_uid)
                    text = self.api.logs(
                        self.config["namespace"], pod["metadata"]["name"], expected_container(part)
                    )
                    after = self.api.request("GET", path)
                    self.validate_pod(after, part, rank, pod_uid)
                    _, reports = frames(
                        text, attempt, pod_uid, rank, profile=profile, checkpoint=checkpoint
                    )
                    with ReportSpool(self.root / (uid + ".sqlite"), identity) as spool:
                        for body in reports:
                            spool.accept(body)
                        head = int(
                            spool.c.execute("SELECT value FROM meta WHERE key='head'").fetchone()[0]
                        )
                    terminal = after.get("status", {}).get("phase") in {"Succeeded", "Failed"}
                    self.status(
                        uid, "InvalidEvidence" if terminal and head != expected_count else "Healthy"
                    )
                except (KubernetesError, URLError, OSError):
                    self.status(uid, "LogsUnavailable")
                except BufferError:
                    self.status(uid, "CapacityExceeded")
                except (ProtocolError, ValueError, KeyError, TypeError):
                    self.status(uid, "InvalidEvidence")

    def deliver(self, control, send_factory):
        errors = 0
        for row in self.c.execute(
            "SELECT * FROM producers WHERE complete=0 ORDER BY id LIMIT 100"
        ).fetchall():
            identity = json.loads(row["identity"])
            uid = row["id"]
            try:
                if not row["registered"]:
                    result = control.request(
                        "/report-producers",
                        {
                            "id": uid,
                            "attempt_id": identity["attempt_id"],
                            "epoch": identity["epoch"],
                            "rank": identity["rank"],
                            "pod_uid": row["pod_uid"],
                            "boot_id": identity["producer_boot_id"],
                            "token_digest": hashlib.sha256(row["token"].encode()).hexdigest(),
                            "source": "kubernetes-checkpoint-log-v1"
                            if row["profile"] == "pod-log-v2"
                            else "kubernetes-pod-log-v1",
                        },
                    )
                    if result["id"] != uid:
                        raise ProtocolError("registration identity mismatch")
                    with self.c:
                        self.c.execute("UPDATE producers SET registered=1 WHERE id=?", (uid,))
                with ReportSpool(self.root / (uid + ".sqlite"), identity) as spool:
                    spool.deliver(send_factory(row["token"]))
                    head = int(
                        spool.c.execute("SELECT value FROM meta WHERE key='head'").fetchone()[0]
                    )
                    contract = (
                        json.loads(row["progress_contract"])
                        if row["progress_contract"]
                        else {"baseline": 0, "end": 3}
                    )
                    expected_count = contract["end"] - contract["baseline"] + 1
                    complete = (
                        head == expected_count and not spool.pending() and row["state"] == "Healthy"
                    )
                status = {
                    "seq": row["status_seq"],
                    "state": "Complete" if complete else row["state"],
                    "collected_seq": head,
                }
                control.request("/report-producers/" + uid + "/collection", status)
                if complete:
                    result = control.request("/report-producers/" + uid + ":revoke", {})
                    if result.get("revoked") is not True:
                        raise ProtocolError("revocation acknowledgement missing")
                    with self.c:
                        self.c.execute(
                            "UPDATE producers SET complete=1,state='Complete',token=NULL WHERE id=?",
                            (uid,),
                        )
            except (URLError, OSError, ProtocolError, ValueError, KeyError):
                errors += 1
        return errors

    def snapshot(self):
        items = []
        for row in self.c.execute(
            "SELECT id,identity,pod_uid,state,complete FROM producers ORDER BY id"
        ):
            identity = json.loads(row["identity"])
            with ReportSpool(self.root / (row["id"] + ".sqlite"), identity) as spool:
                pending = len(spool.pending())
                head = int(spool.c.execute("SELECT value FROM meta WHERE key='head'").fetchone()[0])
            items.append(
                {
                    "producer_id": row["id"],
                    "attempt_id": identity["attempt_id"],
                    "rank": identity["rank"],
                    "pod_uid": row["pod_uid"],
                    "state": row["state"],
                    "complete": bool(row["complete"]),
                    "collected_seq": head,
                    "pending": pending,
                }
            )
        return {"items": items}


def expected_container(part):
    return part["manifest"]["spec"]["template"]["spec"]["containers"][0]["name"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--kubernetes-config", type=Path, required=True)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--collect-only", action="store_true")
    args = parser.parse_args()
    try:
        directory = args.directory.resolve()
        config = DdpConfig(json.loads(args.kubernetes_config.read_text()))
        identity = json.loads((directory / "identity.json").read_text())
        token_path = directory / "agent.token"
        if token_path.stat().st_mode & 0o077:
            raise ProtocolError("private agent credential required")
        control = Transport(args.url, identity["agent_id"], token_path.read_text().strip())
        with Collector(directory, config, KubernetesHTTPS(config)) as collector:
            while True:
                collector.collect()
                errors = (
                    0
                    if args.collect_only
                    else collector.deliver(
                        control, lambda token: ReportTransport(args.url, token).send
                    )
                )
                print(json.dumps({**collector.snapshot(), "delivery_errors": errors}), flush=True)
                if args.once:
                    if errors:
                        parser.exit(2)
                    return
                time.sleep(1)
    except KeyboardInterrupt:
        pass
    except (OSError, sqlite3.Error, ProtocolError, ValueError, KeyError, KubernetesError):
        parser.exit(2, "Pod report collection unavailable; durable records retained.\n")


if __name__ == "__main__":
    main()
