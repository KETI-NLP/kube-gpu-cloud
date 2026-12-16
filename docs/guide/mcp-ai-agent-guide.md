# AI Agent & MCP Guide (82 Server-Native Tools)

> **Language**: **English** · [한국어 (Korean)](../ko/mcp-ai-agent-guide.md)

Kube GPU Cloud includes a **server-native Streamable HTTP MCP endpoint (`POST /mcp`, `GET /mcp/info`)**.  
Every tool executes in-process with the caller's exact Bearer token (`gp_sk_...`), enforcing full RBAC scopes, team budgets, per-cluster permissions, guardrail profiles, and equipment-log requirements — with **zero local CLI installation required**.

---

## 10-Second Client Setup

1. Sign in to `/ui` and open **Connect AI Agent (MCP)**.
2. Click **Generate Agent API Key** to mint a role-scoped personal key (`gp_sk_...`).
3. Add the configuration to your MCP client:

### Antigravity / Cursor / Windsurf (Streamable HTTP)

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

### Claude Desktop (`stdio` bridge via `gpuctl`)

```json
{
  "mcpServers": {
    "kube-gpu-cloud": {
      "command": "gpuctl",
      "args": ["mcp-serve"],
      "env": {
        "GPU_PLATFORM_BASE_URL": "http://localhost:8000",
        "GPU_PLATFORM_API_KEY": "gp_sk_your_personal_key"
      }
    }
  }
}
```

---

## Recommended Autonomous Agent Workflow

1. **Discover Hardware & Storage**: Call `gpu_list_clusters`, `gpu_cluster_topology`, and `gpu_cluster_storage` to inspect live GPU models, VRAM, interconnect (NVLink vs Ethernet), node tags, and free GiB.
2. **Physics-Based GPU Matching & Allocation**: Call `gpu_smart_match_gpu` (dry-run) to inspect top scored candidates, then `gpu_smart_allocate_gpu` to atomically claim the optimal GPU.
3. **Submit Jobs, Distributed Runs & Workspaces**:
   - Single/batch GPU or CPU-only jobs: `gpu_submit_scheduler_job` (supports `git_repo`, `mount_shared_cache`, `required_node_tags`, `grant_code`, `volume_mounts`).
   - Multi-node distributed training: `gpu_launch_distributed_job` (`pytorchjob`, `volcano`, `indexed_job`).
   - Interactive IDE pods: `gpu_launch_workspace` (`jupyterlab`, `vscode`, `tensorboard`).
4. **Monitor, Debug & Compare**: Inspect Zero-SSH logs via `gpu_get_pod_logs`, diagnose OOM/NCCL errors via `gpu_diagnose_failure`, and compare runs via `gpu_compare_training_runs`.
5. **Equipment Logs & Clean Release**: Save defaults once with `gpu_equipment_log_defaults`, release claims via `gpu_release_gpu_allocation` (auto-finalizing i-Tube equipment logs), and generate project reports via `gpu_grant_report`.

---

## Key MCP Tool Categories (82 Tools Total)

| Category | Representative Tools |
|---|---|
| **Discovery & Topology** | `gpu_list_clusters`, `gpu_cluster_topology`, `gpu_cluster_services`, `gpu_cluster_storage`, `gpu_list_node_tags` |
| **Smart Allocation & Scheduling** | `gpu_smart_match_gpu`, `gpu_smart_allocate_gpu`, `gpu_release_gpu_allocation`, `gpu_submit_scheduler_job`, `gpu_scheduler_simulate`, `gpu_queue_explain`, `gpu_estimate_job_cost` |
| **Workspaces, Metrics & Files** | `gpu_launch_workspace`, `gpu_workspace_connect_profile`, `gpu_job_training_metrics`, `gpu_compare_training_runs`, `gpu_volume_files`, `gpu_volume_presigned_url` |
| **Distributed Training & AI Apps** | `gpu_launch_distributed_job`, `gpu_plan_3d_parallel`, `gpu_plan_grpo`, `gpu_deploy_hf_model`, `gpu_pack_serving_models`, `gpu_deploy_app`, `gpu_migrate_slurm` |
| **Grants & Equipment Logs** | `gpu_equipment_log_defaults`, `gpu_list_equipment_log_templates`, `gpu_submit_equipment_log`, `gpu_finalize_equipment_log`, `gpu_list_grants`, `gpu_grant_report` |
| **Autonomous Admin Ops (`ops:admin`)** | `gpu_admin_inbox`, `gpu_node_maintenance`, `gpu_cluster_cert_expiry`, `gpu_zombie_reaper_run`, `gpu_reconciler_status`, `gpu_reconciler_tick`, `gpu_alert_channels`, `gpu_report_xid_event`, `gpu_provision_team_isolation`, `gpu_backup_export` |

To inspect the complete live tool schemas at any time, query `GET /mcp/info` or invoke JSON-RPC `tools/list` on `POST /mcp`.
