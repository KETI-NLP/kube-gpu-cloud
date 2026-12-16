# `gpuctl` CLI Reference (`v4.36.0`)

> **English** · [한국어](../ko/api-cli-reference.md)

`gpuctl` (also aliased as `gpu-platform`) is the official headless-first CLI for operating every **Kube GPU Cloud** capability without needing a browser.

---

## 1. Global Options

| Option | Environment Variable | Default | Description |
|---|---|---|---|
| `--url <URL>` | `GPU_PLATFORM_URL` | `http://127.0.0.1:8000` | Control Plane API base URL |
| `--api-key <KEY>` | `GPU_PLATFORM_API_KEY` | *(none)* | Headless `gp_sk_...` Scoped API Key (highest precedence) |
| `--token-file <PATH>` | `GPU_PLATFORM_TOKEN_FILE` | `.local/alice.token` | Path to Bearer OIDC token file (`0600`) |
| `--credential-context <PATH>` | `GPU_PLATFORM_CREDENTIAL_CONTEXT` | *(none)* | OIDC credential context file |
| `--output <json\|table>` | - | `json` | Output format (`json` for automation, `table` for humans) |
| `--ca-file <PATH>` | - | *(none)* | Custom private CA bundle |
| `--ca-sha256 <HEX>` | - | *(none)* | Pinned TLS CA SHA-256 fingerprint |
| `--connect-address <IP:PORT>` | - | *(none)* | Loopback TCP connect target while preserving TLS SNI/Host |

---

## 2. Authentication, Contexts & Diagnostics

```bash
# OIDC Device Code or Browser PKCE login (saves 0600 token file)
gpuctl login --issuer <OIDC_URL> --client-id <CLIENT_ID> --flow device|pkce

# Multi-cluster context profiles (~/.gpuctl/contexts.json)
gpuctl context add prod --url https://gpu.your-org.internal
gpuctl context use prod

# Inspect server version, UI mode, state_store_backend, and feature flags
gpuctl version

# 1-click end-to-end health, connectivity, and SLO diagnostic
gpuctl --output table doctor
gpuctl slo
gpuctl whoami
```

---

## 3. Scoped API Keys (`gpuctl keys`)

```bash
gpuctl keys list
gpuctl keys create --name <NAME> --scope inference:only --scope blueprints:read --ttl-days 30
gpuctl keys rotate <KEY_ID>
gpuctl keys revoke <KEY_ID>
```

---

## 4. Workspaces, Blueprints & Quick Runs

```bash
# Interactive GPU workspaces (JupyterLab / VS Code with WebSocket browser proxy)
gpuctl workspaces list [--project-id <PROJECT_UUID>]
gpuctl workspaces create --project-id <PROJECT_UUID> --ide jupyterlab|vscode --gpus 1 --idle-timeout-minutes 30
gpuctl workspaces stop <WORKSPACE_ID>

# Curated workload blueprints
gpuctl blueprints list
gpuctl blueprints preview <BLUEPRINT_ID> [--gpus 2] [--hours 4] [--gpu-sku NVIDIA-H100-80GB]

# 1-click script run, clone & Hugging Face FP8/TP serving deploy
gpuctl run --gpus 2 -- python train.py
gpuctl run --clone <RUN_ID> --gpus 4
gpuctl deploy hf://Qwen/Qwen2.5-72B-Instruct
```

---

## 5. Smart GPU Allocator, Scheduler (APEX v5) & Calendar

```bash
# Physics-based VRAM/TFLOPS GPU sizing & atomic allocation
gpuctl allocate --workload-type finetuning_lora --params-b 14 --objective min_cost --dry-run

# Scheduler partitions, What-If simulation & APEX v5 policy switching
gpuctl scheduler partitions
gpuctl scheduler simulate --total-gpus 8 --free-gpus 4
gpuctl scheduler policy --algorithm apex_v5 --placement bin_pack

# GPU calendar reservations & smart free-slot finder
gpuctl calendar list [--all]
gpuctl calendar availability --gpu-sku NVIDIA-H100-80GB --start-at <ISO8601> --end-at <ISO8601>
gpuctl calendar find-slots --gpus 4 --hours 4 --auto-book
gpuctl calendar book --title <TITLE> --gpu-sku NVIDIA-H100-80GB --gpus 4 --start-at <ISO8601> --end-at <ISO8601>
gpuctl calendar cancel <RESERVATION_ID>
```

---

## 6. Artifacts, Storage, Secrets & Telemetry

```bash
# Shared model & dataset registry
gpuctl artifacts list [--kind model|dataset] [--tag <TAG>]
gpuctl artifacts register --kind model --name <NAME> --version <VER> --source-uri hf://... --sha256 <64HEX> --size-gib 15.2
gpuctl artifacts sync-nodes <ARTIFACT_ID> --node <NODE_1> --node <NODE_2>

# Shared RWX volumes, encrypted vault secrets & failure diagnostics
gpuctl volumes create --name hf-cache --size-gib 500
gpuctl secrets set HF_TOKEN --value hf_...
gpuctl diagnose --logs-file err.log

# Live telemetry, logs & zombie/cost anomalies
gpuctl telemetry show <WORKLOAD_ID>
gpuctl telemetry logs <WORKLOAD_ID> --tail 100
gpuctl telemetry anomalies [--baseline 50000]
```

---

## 7. Multi-Cluster Monitoring, Topology & Autonomous Ops

```bash
# Live cluster overview, nodes, GPUs, fabric topology & idle radar
gpuctl monitor clusters
gpuctl monitor overview
gpuctl monitor nodes
gpuctl monitor gpus
gpuctl monitor topology
gpuctl monitor topology-sync --mode auto
gpuctl monitor idle-radar
gpuctl monitor reap-idle --dry-run

# Autonomous Reconciler, execution journal & storage GC
gpuctl reconciler status
gpuctl reconciler run-once
gpuctl execution journal
gpuctl storage stats
gpuctl storage gc --retention-days 30 --dry-run

# Signed DR backup & chaos drill
gpuctl dr export
gpuctl chaos-drill
```

---

## 8. FinOps, Organizations, IAM, Webhooks & MCP Server

```bash
# Billing, rate cards, carbon accounting & monthly chargeback
gpuctl billing rate-card
gpuctl billing report [--month YYYY-MM] [--csv]
gpuctl billing carbon --gpu-sku NVIDIA-H100-80GB --gpus 4 --hours 10 --region kr-seoul

# Users, organizations, teams & Hybrid IAM
gpuctl users list
gpuctl users create --username alice --password '...' --role Researcher --team nlp
gpuctl orgs create --name <ORG_NAME> --gpu-quota 32 --budget 50000000
gpuctl orgs oidc-resolve --group okta:ml-leads --group okta:ml-researchers
gpuctl iam roles
gpuctl iam eval --principal user:alice --action jobs:submit --resource gp:org/keti:queue/train-shared

# Webhooks & DLQ replay
gpuctl webhooks list
gpuctl webhooks create --url <HTTPS_URL> --topic budget.warning --topic gpu.xid_evacuation --hmac-secret <SECRET>
gpuctl webhooks dlq [--all]
gpuctl webhooks replay <DELIVERY_ID>

# Maintenance windows & multi-cluster preflight/bootstrap/fleet
gpuctl maintenance list
gpuctl maintenance schedule --node <NODE> --start-at <ISO8601> --end-at <ISO8601> --reason "driver-upgrade"
gpuctl cluster preflight --kubeconfig <KC> --write-values cluster-values.json
gpuctl cluster bootstrap --kubeconfig <KC> --namespace gpu-platform --apply
gpuctl --output table cluster fleet --target <KC1>::<CTX1> --target <KC2>::<CTX2>

# Launch stdio MCP server (82 tools for Claude / Gemini / Cursor / Codex)
gpuctl mcp-serve
```

---

## 9. Core Workload, Serving, Credit & AccessLease Commands

```bash
gpuctl workload submit / list / show / cancel
gpuctl serving ...            # LeaderWorkerSet serving deploy, metering & DRA settlement
gpuctl credit grant / entries # Credit grants & append-only ledger inspection
gpuctl quota show / update    # Project quota management
gpuctl access lease ...       # Short-lived scoped cluster AccessLease
gpuctl import-slurm train.sbatch --submit   # 1-click Slurm migration
gpuctl training plan-3d --params-b 70       # 3D parallelism (TPxPPxDP+ZeRO) planner
```
