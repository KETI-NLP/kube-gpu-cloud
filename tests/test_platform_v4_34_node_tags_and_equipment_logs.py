"""v4.34.0 Tests: Per-Node Custom Tags, Tag-Targeted Scheduling & Configurable Equipment Usage Logs (i-Tube 22-Col + Custom Templates)."""

from __future__ import annotations

import io
import json
import zipfile

from fastapi.testclient import TestClient
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app


def test_v434_node_tags_equipment_logs_itube_validation_lifecycle_mcp_and_xlsx(h) -> None:
    """E2E test of node tagging, tag-pinned allocator/scheduler, i-Tube validation rules, 2-phase auto-finalize, MCP & .xlsx export."""
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "test-secret-v434-node-tags-itube-32chars!", profile="local"
    )
    client = TestClient(app)

    assert client.get("/version").json()["version"] == "4.36.0"
    ui_html = client.get("/ui").text
    for marker in (
        "page-equipment",
        "nodeGovModal",
        "equipLogModal",
        "v40RequiredTags",
        "schedJobNodeTags",
        "exportItubeXlsxBtn",
    ):
        assert marker in ui_html, f"Missing v4.34.0 UI marker: {marker}"

    # Bootstrap admin & create researcher alice
    r_boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={"username": "admin", "password": "AdminPassword123!", "display_name": "Admin"},
    )
    assert r_boot.status_code in (200, 201), r_boot.text
    admin_hdr = {"Authorization": f"Bearer {r_boot.json()['access_token']}"}

    ru = client.post(
        "/api/v1/users",
        headers=admin_hdr,
        json={
            "username": "alice",
            "password": "UserPassword123!",
            "display_name": "Alice",
            "role": "Researcher",
            "team_id": "keti-nlp",
        },
    )
    assert ru.status_code in (200, 201), ru.text
    alice_tok = client.post(
        "/api/v1/auth/login", json={"username": "alice", "password": "UserPassword123!"}
    ).json()["access_token"]
    alice_hdr = {"Authorization": f"Bearer {alice_tok}"}

    # 1. Admin configures 2 nodes with custom tags & binds i-Tube required policy to `dgx-v1`
    r_ng1 = client.put(
        "/api/v1/clusters/in-cluster-local/nodes/dgx-v1/governance",
        headers=admin_hdr,
        json={
            "tags": ["benchmark", "v100-sxm2", "itube-tracked"],
            "equipment_name": "초거대 AI GPU 서버 V100",
            "equipment_number": "NFEC-2026-V100-01",
            "equipment_type": "주장비",
            "require_equipment_log": True,
            "log_template_id": "tpl-itube-v1",
        },
    )
    assert r_ng1.status_code == 200, r_ng1.text
    assert r_ng1.json()["tags"] == ["benchmark", "v100-sxm2", "itube-tracked"]
    assert r_ng1.json()["require_equipment_log"] is True

    r_ng2 = client.put(
        "/api/v1/clusters/in-cluster-local/nodes/dev-node-02/governance",
        headers=admin_hdr,
        json={"tags": ["dev-sandbox"], "require_equipment_log": False},
    )
    assert r_ng2.status_code == 200, r_ng2.text

    # Non-admin cannot modify node tags (403)
    r_ng_deny = client.put(
        "/api/v1/clusters/in-cluster-local/nodes/dgx-v1/governance",
        headers=alice_hdr,
        json={"tags": ["hacked"]},
    )
    assert r_ng_deny.status_code == 403

    # List node tags
    r_tags = client.get("/api/v1/nodes/tags?cluster_id=in-cluster-local", headers=alice_hdr)
    assert r_tags.status_code == 200
    assert "benchmark" in r_tags.json()["distinct_tags"]

    # 2. Tag-Targeted Smart GPU Allocator match (filters strictly to tagged node)
    override_nodes = [
        {
            "node": "dgx-v1",
            "ready": True,
            "gpus": [
                {
                    "gpu_index": 0,
                    "gpu_sku": "Tesla-V100-SXM2-32GB",
                    "vram_gib": 32,
                    "allocated": False,
                }
            ],
        },
        {
            "node": "dev-node-02",
            "ready": True,
            "gpus": [
                {"gpu_index": 0, "gpu_sku": "NVIDIA-H100-80GB", "vram_gib": 80, "allocated": False}
            ],
        },
    ]
    r_match = client.post(
        "/api/v1/allocator/match",
        headers=alice_hdr,
        json={
            "workload_type": "inference",
            "model_params_b": 7,
            "required_node_tags": ["benchmark", "v100-sxm2"],
            "override_nodes": override_nodes,
        },
    )
    assert r_match.status_code == 200, r_match.text
    assert r_match.json()["matched"] is True
    assert r_match.json()["best_match"]["node"] == "dgx-v1"

    # Unknown tag returns matched=False cleanly
    r_match_none = client.post(
        "/api/v1/allocator/match",
        headers=alice_hdr,
        json={
            "workload_type": "inference",
            "model_params_b": 7,
            "required_node_tags": ["nonexistent-tag"],
            "override_nodes": override_nodes,
        },
    )
    assert r_match_none.status_code == 200 and r_match_none.json()["matched"] is False

    # 3. Equipment Log Enforcement on Scheduler Job submit (Phase 1: missing log -> 422 with i-Tube schema!)
    r_job_miss = client.post(
        "/api/v1/scheduler/jobs",
        headers=alice_hdr,
        json={
            "name": "v100-bench-run",
            "gpus": 1,
            "gpu_sku": "Tesla-V100-SXM2-32GB",
            "required_node_tags": ["benchmark"],
        },
    )
    assert r_job_miss.status_code == 422, r_job_miss.text
    err = r_job_miss.json()["error"]
    assert err["code"] == "EquipmentLogRequired"
    assert err["template_id"] == "tpl-itube-v1"
    assert any(f["key"] == "usage_purpose" for f in err["required_fields"])

    # i-Tube Rule #3 validation: 활용유형 '외부' requires org_name & digits-only biz_reg_no
    r_job_bad_itube = client.post(
        "/api/v1/scheduler/jobs",
        headers=alice_hdr,
        json={
            "name": "v100-bench-bad-biz",
            "gpus": 1,
            "required_node_tags": ["benchmark"],
            "equipment_log": {
                "usage_purpose": "시험",
                "usage_type": "외부",
                "org_name": "테스트기업",
                "biz_reg_no": "123-45-67890",  # hyphens forbidden!
                "disclosure": "Y",
                "detail_content": "· 지원개요: LLM 추론 성능 검증",
            },
        },
    )
    assert r_job_bad_itube.status_code == 422, r_job_bad_itube.text
    assert "biz_reg_no" in str(r_job_bad_itube.json())

    # Valid i-Tube pre-start submission -> creates Job + InProgress Equipment Log + nodeSelector in K8s manifest!
    r_job_ok = client.post(
        "/api/v1/scheduler/jobs",
        headers=alice_hdr,
        json={
            "name": "v100-bench-valid",
            "gpus": 1,
            "required_node_tags": ["benchmark", "v100-sxm2"],
            "equipment_log": {
                "usage_purpose": "시험",
                "usage_type": "내부",
                "industry": "전기전자",
                "disclosure": "Y",
                "detail_content": "· 지원개요: V100 추론 latency 벤치마크\n· 지원내용: TensorRT FP16 측정",
            },
        },
    )
    assert r_job_ok.status_code == 201, r_job_ok.text
    job_doc = r_job_ok.json()
    job_id = job_doc["id"]
    elog_id = job_doc["equipment_log_id"]
    assert job_doc["equipment_log"]["status"] == "InProgress"
    assert job_doc["equipment_log"]["values"]["equipment_name"] == "초거대 AI GPU 서버 V100"
    assert job_doc["equipment_log"]["values"]["equipment_number"] == "NFEC-2026-V100-01"

    # K8s manifest must include nodeSelector for custom tags
    r_mf = client.get(f"/api/v1/scheduler/jobs/{job_id}/k8s-manifest", headers=alice_hdr)
    assert r_mf.status_code == 200
    ns_sel = r_mf.json()["manifest"]["spec"]["template"]["spec"]["nodeSelector"]
    assert ns_sel == {
        "gpu-platform.io/tag-benchmark": "true",
        "gpu-platform.io/tag-v100-sxm2": "true",
    }

    # 4. Phase 2: Completing the job auto-finalizes the Equipment Log with end_date & usage_hours!
    r_comp = client.post(f"/api/v1/scheduler/jobs/{job_id}/complete", headers=admin_hdr, json={})
    assert r_comp.status_code == 200, r_comp.text
    assert r_comp.json()["equipment_logs_finalized"] == 1

    r_logs = client.get("/api/v1/equipment-logs?scope=me", headers=alice_hdr)
    assert r_logs.status_code == 200
    log_row = next(x for x in r_logs.json()["items"] if x["id"] == elog_id)
    assert log_row["status"] == "Completed"
    assert log_row["values"]["end_date"]
    assert float(log_row["values"]["usage_hours"]) >= 0.1

    # i-Tube Rule #7/#8 validation: cross-year or >2 months date range rejected
    r_bad_dates = client.post(
        "/api/v1/equipment-logs",
        headers=alice_hdr,
        json={
            "template_id": "tpl-itube-v1",
            "status": "Completed",
            "values": {
                "usage_purpose": "분석",
                "usage_type": "내부",
                "disclosure": "Y",
                "detail_content": "연도 초과 테스트",
                "start_date": "2025-12-20",
                "end_date": "2026-01-05",
                "usage_hours": 10,
            },
        },
    )
    assert r_bad_dates.status_code == 422 and "동일 연도" in r_bad_dates.text

    # 5. Custom Admin Template creation + binding to node
    r_tpl = client.post(
        "/api/v1/equipment-logs/templates",
        headers=admin_hdr,
        json={
            "name": "KETI 맞춤형 GPU 실험일지",
            "description": "과제번호 필수",
            "fields": [
                {
                    "key": "project_code",
                    "label": "과제번호",
                    "type": "text",
                    "required": True,
                    "stage": "pre_start",
                },
                {
                    "key": "detail_content",
                    "label": "실험내용",
                    "type": "textarea",
                    "required": True,
                    "stage": "pre_start",
                },
            ],
        },
    )
    assert r_tpl.status_code == 201, r_tpl.text
    custom_tpl_id = r_tpl.json()["id"]
    r_bind = client.put(
        "/api/v1/clusters/in-cluster-local/nodes/dev-node-02/governance",
        headers=admin_hdr,
        json={"require_equipment_log": True, "log_template_id": custom_tpl_id},
    )
    assert r_bind.status_code == 200 and r_bind.json()["log_template_id"] == custom_tpl_id

    # 6. Export valid 22-column i-Tube .xlsx workbook & CSV
    r_xlsx = client.get(
        "/api/v1/equipment-logs/export?template_id=tpl-itube-v1&fmt=xlsx&scope=all",
        headers=admin_hdr,
    )
    assert r_xlsx.status_code == 200
    assert "spreadsheetml" in r_xlsx.headers["content-type"]
    with zipfile.ZipFile(io.BytesIO(r_xlsx.content)) as zf:
        sheet_xml = zf.read("xl/worksheets/sheet1.xml").decode("utf-8")
        assert "초거대 AI GPU 서버 V100" in sheet_xml
        assert "NFEC-2026-V100-01" in sheet_xml
        assert "사용기관 사업자등록번호" in sheet_xml

    r_csv = client.get(
        "/api/v1/equipment-logs/export?template_id=tpl-itube-v1&fmt=csv&scope=all",
        headers=admin_hdr,
    )
    assert r_csv.status_code == 200 and "NFEC-2026-V100-01" in r_csv.text

    # 7. MCP Tools: gpu_list_node_tags, gpu_list_equipment_log_templates, gpu_list_equipment_logs
    r_mcp_tags = client.post(
        "/mcp",
        headers=alice_hdr,
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": "gpu_list_node_tags", "arguments": {}},
        },
    )
    assert r_mcp_tags.status_code == 200
    assert (
        "benchmark"
        in json.loads(r_mcp_tags.json()["result"]["content"][0]["text"])["distinct_tags"]
    )

    r_mcp_tpl = client.post(
        "/mcp",
        headers=alice_hdr,
        json={
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {"name": "gpu_list_equipment_log_templates", "arguments": {}},
        },
    )
    assert r_mcp_tpl.status_code == 200
    tpl_ids = [
        t["id"] for t in json.loads(r_mcp_tpl.json()["result"]["content"][0]["text"])["items"]
    ]
    assert "tpl-itube-v1" in tpl_ids and "tpl-basic-lab" in tpl_ids and custom_tpl_id in tpl_ids
