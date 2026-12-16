# AI 에이전트 & MCP 가이드 (82개 서버 내장 도구)

> **언어 선택**: [English](../guide/mcp-ai-agent-guide.md) · **한국어**

Kube GPU Cloud는 **서버 내장 Streamable HTTP MCP 엔드포인트(`POST /mcp`, `GET /mcp/info`)** 를 제공합니다.  
호출자의 `Authorization: Bearer gp_sk_...` 개인 API 키 권한으로 모든 도구가 인프로세스 실행되므로, 별도 CLI 설치 없이도 RBAC·팀 예산·클러스터 권한·가드레일·장비일지 규칙이 100% 동일하게 적용됩니다.

---

## 10초 에이전트 연결 방법

1. 웹 콘솔 `/ui` → **AI 에이전트 연결 (MCP)** 이동
2. **에이전트 API 키 발급** 클릭하여 본인 권한 범위 내 `gp_sk_...` 키 발급
3. 사용 중인 AI 에이전트 설정에 아래 JSON 붙여넣기:

```json
{
  "mcpServers": {
    "kube-gpu-cloud": {
      "url": "http://localhost:8000/mcp",
      "headers": {
        "Authorization": "Bearer gp_sk_your_personal_key"
      }
    }
  }
}
```

> Claude Desktop 등 `stdio` 전용 클라이언트는 `gpuctl mcp-serve` 브리지를 사용할 수 있습니다.

---

## AI 에이전트 권장 자율 실행 순서

1. **자원·스토리지 탐색**: `gpu_list_clusters` → `gpu_cluster_topology` → `gpu_cluster_storage`로 가용 GPU, VRAM, 네트워크(NVLink/Ethernet), 노드 태그 및 디스크 여유량 확인
2. **최적 GPU 매칭 및 할당**: `gpu_smart_match_gpu`로 드라이런 확인 후 `gpu_smart_allocate_gpu`로 원자적 할당
3. **작업 · 분산 학습 · 워크스페이스 실행**: `gpu_submit_scheduler_job`, `gpu_launch_distributed_job`, `gpu_launch_workspace`
4. **모니터링 · 로그 진단 · 실험 비교**: `gpu_get_pod_logs`, `gpu_diagnose_failure`, `gpu_compare_training_runs`
5. **장비일지 자동입력 & 자원 반납**: `gpu_equipment_log_defaults`로 기본값 저장, 완료 후 `gpu_release_gpu_allocation` 호출(장비일지 자동 마감), `gpu_grant_report`로 과제 리포트 조회

---

## 주요 MCP 도구 카테고리 (총 82개)

| 분류 | 대표 도구 |
|---|---|
| **클러스터 탐색 & 토폴로지** | `gpu_list_clusters`, `gpu_cluster_topology`, `gpu_cluster_services`, `gpu_cluster_storage`, `gpu_list_node_tags` |
| **스마트 할당 & 스케줄링** | `gpu_smart_match_gpu`, `gpu_smart_allocate_gpu`, `gpu_release_gpu_allocation`, `gpu_submit_scheduler_job`, `gpu_scheduler_simulate`, `gpu_estimate_job_cost` |
| **워크스페이스 · 메트릭 · 파일** | `gpu_launch_workspace`, `gpu_job_training_metrics`, `gpu_compare_training_runs`, `gpu_volume_files`, `gpu_volume_presigned_url` |
| **분산 학습 & LLM 서빙** | `gpu_launch_distributed_job`, `gpu_plan_3d_parallel`, `gpu_plan_grpo`, `gpu_deploy_hf_model`, `gpu_pack_serving_models`, `gpu_migrate_slurm` |
| **연구 과제 & 장비일지** | `gpu_equipment_log_defaults`, `gpu_list_equipment_log_templates`, `gpu_submit_equipment_log`, `gpu_finalize_equipment_log`, `gpu_list_grants`, `gpu_grant_report` |
| **관리자 자율 운영 (`ops:admin`)** | `gpu_admin_inbox`, `gpu_node_maintenance`, `gpu_cluster_cert_expiry`, `gpu_zombie_reaper_run`, `gpu_reconciler_status`, `gpu_reconciler_tick`, `gpu_alert_channels`, `gpu_report_xid_event`, `gpu_provision_team_isolation`, `gpu_backup_export` |
