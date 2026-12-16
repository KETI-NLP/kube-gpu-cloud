"""v4.36.0 Tests: Tracks A + B + C — Autonomous Reconciler, Real Outbound Alert Webhooks,
Live Workspace WebSocket Tunneling, Multi-Node Distributed Training (PyTorchJob/Volcano/IndexedJob),
DCGM XID Hardware Self-Healing, Resumable Chunked + SigV4 Presigned Volume Transfers,
Hard Multi-Tenancy K8s Isolation, Production Entrypoint & Modular UI Assets.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app
from starlette.websockets import WebSocketDisconnect


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def test_v436_autonomous_reconciler_ws_distributed_xid_uploads_and_multitenancy(h) -> None:
    init_platform_extensions(h.dsn)
    app = create_app(h.service, h.db.run, "test-secret-v436-tracks-abc-32chars!", profile="local")
    client = TestClient(app)

    # 0. Version, modular JS asset, strict CSP & dedicated production container files
    assert client.get("/version").json()["version"] == "4.36.0"
    r_ui = client.get("/ui")
    assert r_ui.status_code == 200
    assert "script-src 'self' 'unsafe-inline'" in r_ui.headers.get("content-security-policy", "")
    for marker in (
        "/ui/assets/v436-ops-module.js",
        "reconcilerPanel",
        "alertChannelsPanel",
        "xidSelfHealPanel",
        "distTrainingPanel",
        "teamIsoPanel",
        "genVolPresignedBtn",
    ):
        assert marker in r_ui.text, f"Missing v4.36.0 UI marker: {marker}"

    r_js = client.get("/ui/assets/v436-ops-module.js")
    assert r_js.status_code == 200
    assert "v436OpsModule" in r_js.text

    root = _repo_root()
    assert (root / "deploy" / "prod" / "start_prod.py").is_file()
    assert (root / "deploy" / "prod" / "Dockerfile.prod").is_file()
    assert "Dockerfile.prod" in (root / "docker-compose.yml").read_text(encoding="utf-8")

    # Bootstrap admin + researchers alice & bob
    r_boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={"username": "admin", "password": "AdminPassword123!", "display_name": "Admin"},
    )
    assert r_boot.status_code in (200, 201), r_boot.text
    admin_hdr = {"Authorization": f"Bearer {r_boot.json()['access_token']}"}

    for uname in ("alice", "bob"):
        ru = client.post(
            "/api/v1/users",
            headers=admin_hdr,
            json={
                "username": uname,
                "password": "UserPassword123!",
                "display_name": uname.title(),
                "role": "Researcher",
                "team_id": "keti-nlp",
            },
        )
        assert ru.status_code in (200, 201), ru.text
    alice_tok = client.post(
        "/api/v1/auth/login", json={"username": "alice", "password": "UserPassword123!"}
    ).json()["access_token"]
    bob_tok = client.post(
        "/api/v1/auth/login", json={"username": "bob", "password": "UserPassword123!"}
    ).json()["access_token"]
    alice_hdr = {"Authorization": f"Bearer {alice_tok}"}

    # ── TRACK A1: Real Outbound Webhook Receiver + HMAC-SHA256 Signing ───

    received_webhooks: list[dict[str, Any]] = []

    class _WebhookSink(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def do_POST(self) -> None:  # noqa: N802
            n = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(n)
            received_webhooks.append(
                {
                    "sig": self.headers.get("X-GPU-Platform-Signature", ""),
                    "raw": raw,
                    "json": json.loads(raw.decode("utf-8")),
                }
            )
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")

    sink_srv = HTTPServer(("127.0.0.1", 0), _WebhookSink)
    sink_port = sink_srv.server_address[1]
    sink_thread = threading.Thread(target=sink_srv.serve_forever, daemon=True)
    sink_thread.start()

    try:
        secret_key = "whsec_keti_prod_999"
        r_ch = client.post(
            "/api/v1/ops/alert-channels",
            headers=admin_hdr,
            json={
                "name": "#gpu-ops-slack",
                "channel_type": "slack",
                "webhook_url": f"http://127.0.0.1:{sink_port}/hook",
                "signing_secret": secret_key,
                "events": ["*"],
            },
        )
        assert r_ch.status_code == 201, r_ch.text
        ch_id = r_ch.json()["id"]
        assert r_ch.json()["has_signing_secret"] is True

        # Non-admin forbidden
        assert client.get("/api/v1/ops/alert-channels", headers=alice_hdr).status_code == 403

        # Live real HTTP delivery (dry_run=False)
        r_test = client.post(
            f"/api/v1/ops/alert-channels/{ch_id}/test",
            headers=admin_hdr,
            json={"dry_run": False},
        )
        assert r_test.status_code == 200, r_test.text
        assert r_test.json()["delivered"] is True
        assert r_test.json()["status_code"] == 200
        assert len(received_webhooks) == 1
        expected_sig = (
            "sha256="
            + hmac.new(secret_key.encode(), received_webhooks[0]["raw"], hashlib.sha256).hexdigest()
        )
        assert received_webhooks[0]["sig"] == expected_sig
        assert "blocks" in received_webhooks[0]["json"]  # Slack Block Kit format!

        # ── TRACK A2: Autonomous Background Reconciler + DR Backup Snapshot ─

        r_cfg = client.put(
            "/api/v1/ops/reconciler/config",
            headers=admin_hdr,
            json={"interval_seconds": 30, "reap_zombies": True, "gc_expired_volumes": True},
        )
        assert r_cfg.status_code == 200 and r_cfg.json()["interval_seconds"] == 30

        r_tick = client.post(
            "/api/v1/ops/reconciler/tick", headers=admin_hdr, json={"dry_run": True}
        )
        assert r_tick.status_code == 200, r_tick.text
        assert "zombie_reaper" in r_tick.json()["actions"]

        r_st = client.get("/api/v1/ops/reconciler/status", headers=admin_hdr)
        assert r_st.status_code == 200 and r_st.json()["total_ticks"] >= 1

        r_bak = client.get("/api/v1/ops/backup/snapshot", headers=admin_hdr)
        assert r_bak.status_code == 200
        bak = r_bak.json()
        assert len(bak["sha256"]) == 64
        # Ensure webhook signing_secret is redacted in backup export!
        exported_chs = bak["namespaces"]["v4_36_alert_channels"]
        assert exported_chs and exported_chs[0]["signing_secret"] == "[REDACTED]"

        # ── TRACK A3: Live Workspace Session Cookie + Bidirectional WebSocket Tunnel ─

        r_ws = client.post(
            "/api/v1/workspaces/live",
            headers=alice_hdr,
            json={"name": "alice-ws-ide", "ide": "vscode", "gpus": 1, "dry_run": True},
        )
        assert r_ws.status_code in (200, 201), r_ws.text
        ws_id = r_ws.json()["id"]

        # Issue HttpOnly cookie & verify cookie-only HTTP open succeeds
        r_ck = client.post(f"/api/v1/workspaces/live/{ws_id}/session-cookie", headers=alice_hdr)
        assert r_ck.status_code == 200
        assert "gp_ws_token" in r_ck.cookies
        r_open_ck = client.get(
            f"/api/v1/workspaces/live/{ws_id}/open", cookies={"gp_ws_token": alice_tok}
        )
        assert r_open_ck.status_code == 200 and "WebSocket Tunnel Endpoint Ready" in r_open_ck.text

        # Owner WebSocket bidirectional tunnel succeeds
        with client.websocket_connect(
            f"/api/v1/workspaces/live/{ws_id}/open/ws?token={alice_tok}"
        ) as ws:
            ready_msg = ws.receive_json()
            assert ready_msg["type"] == "ws_tunnel_ready"
            assert ready_msg["workspace_id"] == ws_id
            ws.send_text("nvidia-smi")
            echo_msg = ws.receive_json()
            assert echo_msg["type"] == "ws_echo" and echo_msg["payload"] == "nvidia-smi"
            ws.send_text("close")

        # Non-owner Bob WebSocket connection is strictly forbidden (4403)
        with pytest.raises(WebSocketDisconnect) as exc_ws:
            with client.websocket_connect(
                f"/api/v1/workspaces/live/{ws_id}/open/ws?token={bob_tok}"
            ) as ws_bob:
                ws_bob.receive_json()
        assert exc_ws.value.code == 4403

        # ── TRACK B1: Multi-Node Distributed Training + Elastic Failover ────

        r_dj1 = client.post(
            "/api/v1/distributed/jobs",
            headers=alice_hdr,
            json={
                "name": "llama3-70b-fsdp",
                "backend": "pytorchjob",
                "framework": "torchrun_fsdp",
                "nnodes": 2,
                "gpus_per_node": 4,
                "interconnect": "infiniband",
                "checkpoint_pvc": "team-ckpts",
                "entrypoint": "train.py --lr 1e-5",
                "dry_run": True,
            },
        )
        assert r_dj1.status_code == 201, r_dj1.text
        dj1 = r_dj1.json()
        assert dj1["total_gpus"] == 8
        assert dj1["manifests"]["workload"]["kind"] == "PyTorchJob"
        envs = dj1["manifests"]["workload"]["spec"]["pytorchReplicaSpecs"]["Master"]["template"][
            "spec"
        ]["containers"][0]["env"]
        assert {"name": "NCCL_IB_DISABLE", "value": "0"} in envs
        assert "--resume_from_checkpoint=/checkpoints/latest" in dj1["launch_command"]

        # Elastic node failover excludes failed_node in regenerated manifest
        r_fo = client.post(
            f"/api/v1/distributed/jobs/{dj1['id']}/failover",
            headers=alice_hdr,
            json={"failed_node": "gpu-node-02", "reason": "XID 79"},
        )
        assert r_fo.status_code == 200, r_fo.text
        assert r_fo.json()["restart_generation"] == 1
        assert "gpu-node-02" in r_fo.json()["exclude_nodes"]
        assert r_fo.json()["status"] == "ElasticResuming"

        # Volcano Gang Job & Native K8s IndexedJob
        r_volc = client.post(
            "/api/v1/distributed/jobs",
            headers=alice_hdr,
            json={
                "name": "volcano-gang",
                "backend": "volcano",
                "nnodes": 4,
                "gpus_per_node": 2,
                "dry_run": True,
            },
        )
        assert (
            r_volc.status_code == 201
            and r_volc.json()["manifests"]["workload"]["spec"]["minAvailable"] == 4
        )

        r_idx = client.post(
            "/api/v1/distributed/jobs",
            headers=alice_hdr,
            json={
                "name": "native-idx",
                "backend": "indexed_job",
                "nnodes": 2,
                "gpus_per_node": 1,
                "dry_run": True,
            },
        )
        assert (
            r_idx.status_code == 201
            and r_idx.json()["manifests"]["workload"]["spec"]["completionMode"] == "Indexed"
        )

        # ── TRACK B2: DCGM XID Hardware Self-Healing (Auto-Drain + Re-Queue + Live Alert) ─

        r_sj = client.post(
            "/api/v1/scheduler/jobs",
            headers=alice_hdr,
            json={"name": "pretrain-xid-victim", "gpus": 1},
        )
        assert r_sj.status_code in (200, 201), r_sj.text
        sj_id = r_sj.json()["id"]
        sched = app.state.scheduler_engine
        with sched._lock:
            doc = sched._store.get("v2_3_priority_queue", sj_id)
            doc["state"] = "Running"
            doc["assigned_nodes"] = ["gpu-node-07"]
            sched._store.put("v2_3_priority_queue", sj_id, doc, tenant_id=doc["tenant_id"])

        r_xid = client.post(
            "/api/v1/ops/xid-events",
            headers=admin_hdr,
            json={
                "cluster_id": "in-cluster-local",
                "node_name": "gpu-node-07",
                "gpu_index": 3,
                "xid_code": 48,
                "auto_heal": True,
            },
        )
        assert r_xid.status_code == 201, r_xid.text
        xres = r_xid.json()
        assert xres["severity"] == "fatal"
        assert xres["auto_healed"] is True
        assert xres["maintenance_receipt"]["cordoned"] is True
        assert sj_id in xres["requeued_job_ids"]
        requeued_doc = sched._store.get("v2_3_priority_queue", sj_id)
        assert requeued_doc["state"] == "Queued"
        assert "gpu-node-07" in requeued_doc["exclude_nodes"]
        # Real Slack webhook alert fired automatically!
        assert xres["alerts_sent"] >= 1
        assert len(received_webhooks) >= 2

        # ── TRACK B3: Resumable Chunked Upload (SHA-256) + AWS SigV4 Presigned URL ─

        r_vol = client.post(
            "/api/v1/volumes",
            headers=alice_hdr,
            json={
                "name": "alice-large-data",
                "tier": "pvc_managed",
                "size_gib": 50,
                "access_mode": "RWX",
            },
        )
        assert r_vol.status_code in (200, 201), r_vol.text
        vol_id = r_vol.json()["id"]

        payload_bytes = b"A" * 1024 + b"B" * 1024 + b"C" * 512
        r_init = client.post(
            f"/api/v1/volumes/{vol_id}/uploads/init",
            headers=alice_hdr,
            json={
                "path": "datasets/shards/shard-001.bin",
                "total_size_bytes": len(payload_bytes),
                "chunk_size_bytes": 1024,
            },
        )
        assert r_init.status_code == 201, r_init.text
        upl_id = r_init.json()["upload_id"]
        assert r_init.json()["total_chunks"] == 3

        # Bad SHA-256 rejected with 400
        assert (
            client.put(
                f"/api/v1/volumes/{vol_id}/uploads/{upl_id}/chunk?index=0&sha256=deadbeef",
                headers=alice_hdr,
                content=payload_bytes[:1024],
            ).status_code
            == 400
        )

        # Upload all 3 chunks cleanly
        for idx, chunk in enumerate(
            (payload_bytes[:1024], payload_bytes[1024:2048], payload_bytes[2048:])
        ):
            csha = hashlib.sha256(chunk).hexdigest()
            rc = client.put(
                f"/api/v1/volumes/{vol_id}/uploads/{upl_id}/chunk?index={idx}&sha256={csha}",
                headers=alice_hdr,
                content=chunk,
            )
            assert rc.status_code == 200, rc.text

        r_done = client.post(
            f"/api/v1/volumes/{vol_id}/uploads/{upl_id}/complete", headers=alice_hdr
        )
        assert r_done.status_code == 200, r_done.text
        assert r_done.json()["sha256"] == hashlib.sha256(payload_bytes).hexdigest()
        assert r_done.json()["size_bytes"] == len(payload_bytes)

        # Verify assembled file is visible in Volume File Browser
        r_fls = client.get(f"/api/v1/volumes/{vol_id}/files", headers=alice_hdr)
        assert any(f["path"] == "datasets/shards/shard-001.bin" for f in r_fls.json()["files"])

        # Presigned S3 SigV4 URL + Zero-SSH PVC Transfer Gateway Pod
        r_pre = client.post(
            f"/api/v1/volumes/{vol_id}/presigned-url",
            headers=alice_hdr,
            json={
                "path": "checkpoints/step-5000.tar.zst",
                "method": "PUT",
                "expires_seconds": 1800,
            },
        )
        assert r_pre.status_code == 200, r_pre.text
        assert "X-Amz-Algorithm=AWS4-HMAC-SHA256" in r_pre.json()["presigned"]["url"]
        assert "X-Amz-Signature=" in r_pre.json()["presigned"]["url"]
        assert r_pre.json()["pvc_gateway_pod_manifest"]["kind"] == "Pod"

        # ── TRACK C: Hard Multi-Tenancy K8s Isolation Bundle ────────────────

        assert (
            client.post(
                "/api/v1/teams/keti-nlp/k8s-isolation", headers=alice_hdr, json={}
            ).status_code
            == 403
        )
        r_iso = client.post(
            "/api/v1/teams/keti-nlp/k8s-isolation",
            headers=admin_hdr,
            json={
                "max_gpus": 16,
                "max_cpu_cores": 128,
                "max_storage_gib": 4000,
                "pod_security_level": "restricted",
            },
        )
        assert r_iso.status_code == 201, r_iso.text
        iso = r_iso.json()
        assert iso["namespace"] == "gp-team-keti-nlp"
        assert (
            iso["manifests"]["namespace"]["metadata"]["labels"][
                "pod-security.kubernetes.io/enforce"
            ]
            == "restricted"
        )
        assert iso["manifests"]["network_policy"]["metadata"]["name"] == "deny-cross-tenant-ingress"
        assert iso["manifests"]["resource_quota"]["spec"]["hard"]["requests.nvidia.com/gpu"] == "16"
        assert iso["manifests"]["limit_range"]["kind"] == "LimitRange"

        # ── MCP 82 Tools Check ──────────────────────────────────────────────
        r_mcp = client.post(
            "/mcp",
            headers=admin_hdr,
            json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
        )
        assert r_mcp.status_code == 200
        tnames = {t["name"] for t in r_mcp.json()["result"]["tools"]}
        for expected_tool in (
            "gpu_reconciler_status",
            "gpu_reconciler_tick",
            "gpu_alert_channels",
            "gpu_launch_distributed_job",
            "gpu_report_xid_event",
            "gpu_volume_presigned_url",
            "gpu_provision_team_isolation",
            "gpu_backup_export",
        ):
            assert expected_tool in tnames, f"Missing v4.36.0 MCP tool: {expected_tool}"
    finally:
        sink_srv.shutdown()
        sink_srv.server_close()
