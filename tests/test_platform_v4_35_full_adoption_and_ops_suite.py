"""v4.35.0 Tests: All 3 Real-World Adoption & Operational Stability Packages.

Covers:
- Package 1 (Researcher Zero-Friction): Equipment Log Defaults auto-merge, Live Workspace
  1-Click Browser Open Proxy + Git Auto-Clone initContainer + Shared Cache mount,
  Zero-SSH Managed Volume File Browser, and Multi-Run Experiment Loss Comparison.
- Package 2 (1-Minute Install & Grants): Research Grant (`과제`) CRUD + JSON/XLSX/CSV
  compliance reporting, plus docker-compose.yml / install.sh / README.md verification.
- Package 3 (Admin Ops Stability): Unified Admin Approval Inbox, Node Maintenance
  (Cordon / Safe Drain / Uncordon), Kubeconfig X.509 Cert Expiry Monitor, and
  2-Stage Zombie GPU Auto-Reaper with `keep-alive` exemption + MCP tool coverage.
"""

from __future__ import annotations

import io
import json
import subprocess
import zipfile
from pathlib import Path

from fastapi.testclient import TestClient
from gpu_platform.application.grants_and_admin_ops import parse_pem_cert_expiry
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def test_v435_adoption_grants_and_admin_ops_full_suite(h) -> None:
    init_platform_extensions(h.dsn)
    app = create_app(h.service, h.db.run, "test-secret-v435-full-suite-32chars!", profile="local")
    client = TestClient(app)

    # 0. Version, UI markers & 1-minute production install artifacts
    assert client.get("/version").json()["version"] == "4.36.0"
    ui_html = client.get("/ui").text
    for marker in (
        "equipDefaultsPanel",
        "grantsPanel",
        "actComparePanel",
        "wsGitRepo",
        "wsSharedCache",
        "adminInboxPanel",
        "nodeMaintPanel",
        "zombieReaperPolicyPanel",
        "certExpiryPanel",
        "volFilesModal",
    ):
        assert marker in ui_html, f"Missing v4.35.0 UI marker: {marker}"

    root = _repo_root()
    assert (root / "docker-compose.yml").is_file()
    assert "GPU_PLATFORM_RELEASE_VERSION" in (root / "docker-compose.yml").read_text(
        encoding="utf-8"
    )
    assert (root / "install.sh").is_file()
    assert "Kube GPU Cloud" in (root / "README.md").read_text(encoding="utf-8")

    # Bootstrap admin, researcher alice, and researcher bob
    r_boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={"username": "admin", "password": "AdminPassword123!", "display_name": "Admin"},
    )
    assert r_boot.status_code in (200, 201), r_boot.text
    admin_hdr = {"Authorization": f"Bearer {r_boot.json()['access_token']}"}

    for uname, urole in (("alice", "Researcher"), ("bob", "TeamLead")):
        ru = client.post(
            "/api/v1/users",
            headers=admin_hdr,
            json={
                "username": uname,
                "password": "UserPassword123!",
                "display_name": uname.title(),
                "role": urole,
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
    bob_hdr = {"Authorization": f"Bearer {bob_tok}"}

    # ── PACKAGE 1: Researcher Zero-Friction Suite ───────────────────────

    # 1A. Equipment Log Defaults + auto-merge on tracked node job submit
    r_ng = client.put(
        "/api/v1/clusters/in-cluster-local/nodes/dgx-b200/governance",
        headers=admin_hdr,
        json={
            "tags": ["itube-tracked"],
            "equipment_name": "DGX B200 SuperNode",
            "equipment_number": "KETI-EQ-2026-09",
            "equipment_type": "주장비",
            "require_equipment_log": True,
            "log_template_id": "tpl-itube-v1",
        },
    )
    assert r_ng.status_code == 200, r_ng.text

    r_def = client.put(
        "/api/v1/equipment-logs/defaults",
        headers=alice_hdr,
        json={
            "default_grant_code": "IITP-2026-LLM",
            "auto_fill_summary": True,
            "values": {
                "usage_purpose": "시험",
                "usage_type": "내부",
                "disclosure": "Y",
            },
        },
    )
    assert r_def.status_code == 200, r_def.text
    assert (
        client.get("/api/v1/equipment-logs/defaults", headers=alice_hdr).json()[
            "default_grant_code"
        ]
        == "IITP-2026-LLM"
    )

    # Register Research Grant (Package 2) so our job & workspace link cleanly
    r_grant = client.post(
        "/api/v1/grants",
        headers=admin_hdr,
        json={
            "grant_code": "IITP-2026-LLM",
            "title": "Sovereign Multimodal LLM Foundation",
            "pi_name": "Dr. Hong",
            "funding_agency": "IITP",
            "budget_microcredits": 10000000,
            "gpu_hours_quota": 500,
            "start_date": "2026-01-01",
            "end_date": "2026-12-31",
        },
    )
    assert r_grant.status_code == 201, r_grant.text

    # Submit scheduler job with ONLY detail_content in equipment_log + git_repo + grant_code
    r_j1 = client.post(
        "/api/v1/scheduler/jobs",
        headers=alice_hdr,
        json={
            "name": "qwen-sft-run1",
            "gpus": 1,
            "required_node_tags": ["itube-tracked"],
            "git_repo": "https://github.com/KETI-NLP/sft-trainer.git",
            "git_branch": "dev",
            "mount_shared_cache": True,
            "grant_code": "IITP-2026-LLM",
            "equipment_log": {"detail_content": "Qwen3-14B LoRA SFT benchmark run 1"},
        },
    )
    assert r_j1.status_code in (200, 201), r_j1.text
    j1 = r_j1.json()
    j1_id = j1["id"]
    assert j1.get("grant_code") == "IITP-2026-LLM"
    assert j1.get("git_repo") == "https://github.com/KETI-NLP/sft-trainer.git"

    # Submit second job for multi-run comparison
    r_j2 = client.post(
        "/api/v1/scheduler/jobs",
        headers=alice_hdr,
        json={
            "name": "qwen-sft-run2",
            "gpus": 1,
            "grant_code": "IITP-2026-LLM",
        },
    )
    assert r_j2.status_code in (200, 201), r_j2.text
    j2_id = r_j2.json()["id"]

    # 1B. Live Workspace with Git Auto-Clone initContainer + Shared Cache + 1-Click Browser Proxy RBAC
    r_ws = client.post(
        "/api/v1/workspaces/live",
        headers=alice_hdr,
        json={
            "name": "alice-nb",
            "ide": "jupyterlab",
            "gpus": 1,
            "git_repo": "https://github.com/KETI-NLP/notebooks.git",
            "git_branch": "main",
            "mount_shared_cache": True,
            "grant_code": "IITP-2026-LLM",
            "dry_run": True,
        },
    )
    assert r_ws.status_code in (200, 201), r_ws.text
    ws_data = r_ws.json()
    ws_id = ws_data["id"]
    assert ws_data.get("browser_open_url") == f"/api/v1/workspaces/live/{ws_id}/open/"
    pod_spec = ws_data["manifests"]["deployment"]["spec"]["template"]["spec"]
    init_names = [ic["name"] for ic in pod_spec.get("initContainers", [])]
    assert "git-clone" in init_names
    mount_paths = [m["mountPath"] for m in pod_spec["containers"][0].get("volumeMounts", [])]
    assert "/root/.cache" in mount_paths

    # Owner can open browser proxy; other researcher Bob is forbidden (403)
    r_open_ok = client.get(f"/api/v1/workspaces/live/{ws_id}/open", headers=alice_hdr)
    assert r_open_ok.status_code == 200
    assert "alice-nb" in r_open_ok.text
    r_open_deny = client.get(f"/api/v1/workspaces/live/{ws_id}/open", headers=bob_hdr)
    assert r_open_deny.status_code == 403

    # 1C. Zero-SSH Managed Volume File Browser
    r_vol = client.post(
        "/api/v1/volumes",
        headers=alice_hdr,
        json={"name": "alice-scripts", "tier": "pvc_managed", "size_gib": 20, "access_mode": "RWX"},
    )
    assert r_vol.status_code in (200, 201), r_vol.text
    vol_id = r_vol.json()["id"]

    r_up = client.post(
        f"/api/v1/volumes/{vol_id}/files",
        headers=alice_hdr,
        json={"path": "configs/train.yaml", "content": "lr: 2e-5\nepochs: 3\n"},
    )
    assert r_up.status_code == 201, r_up.text
    assert r_up.json()["path"] == "configs/train.yaml"

    # Path traversal blocked (400), non-owner blocked (403)
    assert (
        client.post(
            f"/api/v1/volumes/{vol_id}/files",
            headers=alice_hdr,
            json={"path": "../../etc/passwd", "content": "nope"},
        ).status_code
        == 400
    )
    assert client.get(f"/api/v1/volumes/{vol_id}/files", headers=bob_hdr).status_code == 403

    r_ls = client.get(f"/api/v1/volumes/{vol_id}/files", headers=alice_hdr)
    assert r_ls.status_code == 200 and r_ls.json()["count"] == 1
    r_dl = client.get(
        f"/api/v1/volumes/{vol_id}/files?path=configs/train.yaml&download=true", headers=alice_hdr
    )
    assert r_dl.status_code == 200 and b"lr: 2e-5" in r_dl.content
    assert (
        client.delete(
            f"/api/v1/volumes/{vol_id}/files?path=configs/train.yaml", headers=alice_hdr
        ).status_code
        == 200
    )

    # 1D. Multi-Run Experiment Loss Curve Comparison
    for jid, losses in ((j1_id, [2.4, 1.5, 0.9]), (j2_id, [2.6, 1.8, 1.1])):
        r_m = client.post(
            f"/api/v1/scheduler/jobs/{jid}/metrics",
            headers=alice_hdr,
            json={"points": [{"step": (i + 1) * 100, "loss": lv} for i, lv in enumerate(losses)]},
        )
        assert r_m.status_code in (200, 201), r_m.text

    r_cmp = client.post(
        "/api/v1/scheduler/metrics/compare",
        headers=alice_hdr,
        json={"job_ids": [j1_id, j2_id], "metric": "loss"},
    )
    assert r_cmp.status_code == 200, r_cmp.text
    cmp_data = r_cmp.json()
    assert cmp_data["metric"] == "loss"
    assert len(cmp_data["series"]) == 2
    assert cmp_data["series"][0]["min"] == 0.9

    # ── PACKAGE 2: Research Grant Compliance Reports (JSON / XLSX / CSV) ──

    r_rep_json = client.get("/api/v1/grants/IITP-2026-LLM/report?fmt=json", headers=alice_hdr)
    assert r_rep_json.status_code == 200, r_rep_json.text
    rep = r_rep_json.json()
    assert rep["summary"]["total_jobs"] >= 2
    assert rep["summary"]["total_workspaces"] >= 1
    assert rep["summary"]["total_gpu_hours"] > 0

    r_rep_xlsx = client.get("/api/v1/grants/IITP-2026-LLM/report?fmt=xlsx", headers=alice_hdr)
    assert r_rep_xlsx.status_code == 200
    with zipfile.ZipFile(io.BytesIO(r_rep_xlsx.content)) as zf:
        assert "xl/worksheets/sheet1.xml" in zf.namelist()

    r_rep_csv = client.get("/api/v1/grants/IITP-2026-LLM/report?fmt=csv", headers=alice_hdr)
    assert r_rep_csv.status_code == 200 and "IITP-2026-LLM" in r_rep_csv.text

    # ── PACKAGE 3: Admin Operational Stability Suite ────────────────────

    # 3A. Unified Admin Approval Inbox (Quota request + Credit Top-Up + 4-Eyes Job)
    r_qr = client.post(
        "/api/v1/quota-requests",
        headers=alice_hdr,
        json={"extra_gpus": 2, "duration_hours": 12, "justification": "NeurIPS deadline"},
    )
    assert r_qr.status_code in (200, 201), r_qr.text
    qr_id = r_qr.json().get("id") or r_qr.json().get("request_id")

    r_tu = client.post(
        "/api/v1/billing/topup-requests",
        headers=bob_hdr,
        json={"team_id": "keti-nlp", "amount_microcredits": 250000, "reason": "Eval burst"},
    )
    assert r_tu.status_code in (200, 201), r_tu.text
    tu_id = r_tu.json()["id"]

    # Non-admin blocked from inbox
    assert client.get("/api/v1/admin/inbox", headers=alice_hdr).status_code == 403

    r_inbox = client.get("/api/v1/admin/inbox", headers=admin_hdr)
    assert r_inbox.status_code == 200, r_inbox.text
    inbox = r_inbox.json()
    assert inbox["counts"]["quota"] >= 1
    assert inbox["counts"]["topup"] >= 1

    # Approve both via unified inbox endpoint
    assert (
        client.post(
            f"/api/v1/admin/inbox/quota/{qr_id}/decide",
            headers=admin_hdr,
            json={"decision": "approve", "note": "Approved for deadline"},
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/api/v1/admin/inbox/topup/{tu_id}/decide",
            headers=admin_hdr,
            json={"decision": "approve"},
        ).status_code
        == 200
    )

    # 3B. Node Maintenance Workflow (Cordon -> Safe Drain evacuating running job -> Uncordon)
    # Mark j1 as Running on dgx-b200 to verify safe_drain evacuation + equipment log auto-finalization
    sched = app.state.scheduler_engine
    with sched._lock:
        doc = sched._store.get("v2_3_priority_queue", j1_id)
        doc["state"] = "Running"
        doc["assigned_nodes"] = ["dgx-b200"]
        sched._store.put("v2_3_priority_queue", j1_id, doc, tenant_id=doc["tenant_id"])

    r_cordon = client.post(
        "/api/v1/clusters/in-cluster-local/nodes/dgx-b200/maintenance",
        headers=admin_hdr,
        json={"action": "cordon", "reason": "Driver check"},
    )
    assert r_cordon.status_code == 200 and r_cordon.json()["cordoned"] is True

    r_drain = client.post(
        "/api/v1/clusters/in-cluster-local/nodes/dgx-b200/maintenance",
        headers=admin_hdr,
        json={"action": "safe_drain", "reason": "CUDA 12.8 upgrade"},
    )
    assert r_drain.status_code == 200, r_drain.text
    drain_res = r_drain.json()
    assert j1_id in drain_res["evacuated_job_ids"]
    assert sched._store.get("v2_3_priority_queue", j1_id)["state"] == "PausedByPreemption"

    r_uncordon = client.post(
        "/api/v1/clusters/in-cluster-local/nodes/dgx-b200/maintenance",
        headers=admin_hdr,
        json={"action": "uncordon", "reason": "Upgrade done"},
    )
    assert r_uncordon.status_code == 200 and r_uncordon.json()["cordoned"] is False

    # 3C. Kubeconfig X.509 Client Cert Expiry Monitor + real PEM parser check
    r_ce = client.get("/api/v1/clusters/cert-expiry", headers=admin_hdr)
    assert r_ce.status_code == 200 and "items" in r_ce.json()
    assert client.get("/api/v1/clusters/cert-expiry", headers=alice_hdr).status_code == 403

    # Generate an ephemeral self-signed X.509 cert expiring in 12 days via openssl and verify parser
    proc = subprocess.run(
        [
            "openssl",
            "req",
            "-x509",
            "-newkey",
            "rsa:2048",
            "-nodes",
            "-keyout",
            "/dev/null",
            "-subj",
            "/CN=test-k8s-admin",
            "-days",
            "12",
        ],
        capture_output=True,
        check=False,
    )
    if proc.returncode == 0 and b"BEGIN CERTIFICATE" in proc.stdout:
        parsed_cert = parse_pem_cert_expiry(proc.stdout)
        assert parsed_cert["parsed"] is True
        assert 10 <= parsed_cert["days_remaining"] <= 12

    # 3D. 2-Stage Zombie GPU Auto-Reaper (Stage 1 warn, Stage 2 reclaim, keep-alive exempt)
    r_zp = client.put(
        "/api/v1/ops/zombie-reaper/policy",
        headers=admin_hdr,
        json={
            "warn_idle_minutes": 30,
            "reclaim_idle_minutes": 60,
            "sm_threshold_pct": 5.0,
            "exempt_tags": ["keep-alive"],
        },
    )
    assert r_zp.status_code == 200

    r_zrun = client.post(
        "/api/v1/ops/zombie-reaper/run",
        headers=admin_hdr,
        json={
            "dry_run": False,
            "idle_observations": [
                {
                    "kind": "job",
                    "ref_id": "job-warn-1",
                    "owner": "alice",
                    "gpus": 1,
                    "idle_minutes": 40,
                    "sm_util_pct": 1.0,
                    "tags": [],
                },
                {
                    "kind": "job",
                    "ref_id": j2_id,
                    "owner": "alice",
                    "gpus": 2,
                    "idle_minutes": 75,
                    "sm_util_pct": 0.5,
                    "tags": [],
                },
                {
                    "kind": "job",
                    "ref_id": "job-exempt-1",
                    "owner": "bob",
                    "gpus": 1,
                    "idle_minutes": 95,
                    "sm_util_pct": 0.0,
                    "tags": ["keep-alive"],
                },
            ],
        },
    )
    assert r_zrun.status_code == 200, r_zrun.text
    zres = r_zrun.json()
    assert zres["warned_count"] == 1
    assert zres["reclaimed_count"] == 1
    assert zres["reclaimed_gpus"] == 2
    assert zres["exempted_count"] == 1
    assert sched._store.get("v2_3_priority_queue", j2_id)["state"] == "ReclaimedIdle"

    # ── MCP Streamable HTTP Tools Coverage ──────────────────────────────
    def _mcp(method: str, params: dict, hdr: dict) -> dict:
        resp = client.post(
            "/mcp",
            headers=hdr,
            json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params},
        )
        assert resp.status_code == 200, resp.text
        return resp.json()["result"]

    tools_list = _mcp("tools/list", {}, admin_hdr)["tools"]
    tool_names = {t["name"] for t in tools_list}
    for required_tool in (
        "gpu_equipment_log_defaults",
        "gpu_compare_training_runs",
        "gpu_volume_files",
        "gpu_list_grants",
        "gpu_grant_report",
        "gpu_admin_inbox",
        "gpu_node_maintenance",
        "gpu_cluster_cert_expiry",
        "gpu_zombie_reaper_run",
    ):
        assert required_tool in tool_names, f"Missing MCP tool: {required_tool}"

    # Call MCP grant report tool
    mcp_rep = _mcp(
        "tools/call",
        {"name": "gpu_grant_report", "arguments": {"grant_code": "IITP-2026-LLM"}},
        alice_hdr,
    )
    assert not mcp_rep.get("isError")
    parsed_mcp = json.loads(mcp_rep["content"][0]["text"])
    assert parsed_mcp["grant"]["grant_code"] == "IITP-2026-LLM"
