"""Synthetic local SDK/relay acceptance on real bound Pod IDs, not training telemetry."""

import hashlib
import json
import secrets
import subprocess
import sys
import time
from uuid import uuid4

from gpu_platform_agent.report_relay import ReportTransport
from gpu_platform_sdk import ReportSpool
from validate_gpu_live import ROOT, private, save


def probe(run, view, pods):
    rank0 = next(p for p in pods if p["metadata"]["labels"]["gpu-platform.dev/rank"] == "0")
    token = secrets.token_urlsafe(32)
    values = {
        "id": str(uuid4()),
        "attempt_id": view["attempt_id"],
        "epoch": 1,
        "rank": 0,
        "pod_uid": rank0["metadata"]["uid"],
        "boot_id": str(uuid4()),
        "token_digest": hashlib.sha256(token.encode()).hexdigest(),
    }
    path = run.here / "report-producer.json"
    save(path, values)
    registration = run.cli(
        "agent", "report-producer", run.identity["agent_id"], str(path), actor="agent/agent"
    )
    identity = {
        "producer_id": values["id"],
        "attempt_id": values["attempt_id"],
        "epoch": 1,
        "rank": 0,
        "producer_boot_id": values["boot_id"],
    }
    save(run.here / "report-identity.json", identity)
    private(run.here / "report-r0.token", token)
    spool_path = run.here / "reports.sqlite"
    with ReportSpool(spool_path, identity) as spool:
        first = spool.report(0, 10, phase="relay-probe")
        time.sleep(1)
        spool.report(1, 10, phase="relay-probe")
        time.sleep(1)
        spool.report(2, 10, phase="relay-probe")
        # Server accepted it, but SDK has not committed its ACK. Relay must safely replay it.
        ReportTransport(run.url, token).send(values["id"], first)
        assert len(spool.pending()) == 3

    def relay():
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_agent.report_relay",
                "--identity",
                str(run.here / "report-identity.json"),
                "--token-file",
                str(run.here / "report-r0.token"),
                "--spool",
                str(spool_path),
                "--url",
                run.url,
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=20,
        )
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)

    delivered = relay()
    assert delivered == {"delivered": 3, "remaining": 0}
    result = run.cli("workload", "progress", view["id"], actor="alice")
    assert result["progress"]["completed"] == 2 and result["eta"]["reason"] == "estimated"
    assert result["eta"]["seconds"] > 0
    history = run.cli("workload", "reports", view["id"], "--limit", "2", actor="alice")
    assert history["next_after_seq"] == 2
    with ReportSpool(spool_path, identity) as spool:
        spool.report(0, None, phase="unknown-total-probe", phase_revision=2)
    assert relay() == {"delivered": 1, "remaining": 0}
    unknown = run.cli("workload", "progress", view["id"], actor="alice")
    assert unknown["eta"]["reason"] == "unknown-total"
    return {
        "source": "synthetic-local-sdk; not emitted by training Pods",
        "registration": registration,
        "lost_ack_replay": delivered,
        "progress": result,
        "history_page": history,
        "unknown_total": unknown,
    }
