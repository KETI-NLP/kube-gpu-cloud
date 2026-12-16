# Kube GPU Cloud (`KETI-NLP/kube-gpu-cloud`)

> **[Documentation Portal (English)](https://keti-nlp.github.io/kube-gpu-cloud/)** · **[한국어 문서 (Korean Docs)](https://keti-nlp.github.io/kube-gpu-cloud/ko/)** · **[한국어 README](README_KO.md)**

[![Release](https://img.shields.io/badge/release-v4.36.0-blue)](docs/releases/v4.36.0.md)
[![CI Quality](https://github.com/KETI-NLP/kube-gpu-cloud/actions/workflows/ci-quality.yml/badge.svg)](https://github.com/KETI-NLP/kube-gpu-cloud/actions/workflows/ci-quality.yml)
[![Docs](https://img.shields.io/badge/docs-GitHub%20Pages-009688)](https://keti-nlp.github.io/kube-gpu-cloud/)
[![Kubernetes](https://img.shields.io/badge/kubernetes-%3E%3D1.34%20(DRA)-326CE5)](docs/architecture/overview.md)
[![Python](https://img.shields.io/badge/python-3.12-3776AB)](docs/guide/quickstart.md)
[![MCP](https://img.shields.io/badge/MCP-82%20Tools-6366F1)](docs/guide/mcp-ai-agent-guide.md)
[![Helm](https://img.shields.io/badge/helm-deploy%2Fgpu--platform-0F1689)](docs/guide/operator-deployment.md)

**Kube GPU Cloud** is an open-source, enterprise-grade **multi-cluster Kubernetes AI/GPU Cloud Platform**.  
It turns heterogeneous on-premise and hybrid Kubernetes GPU clusters (Blackwell, H200/H100, A100, V100, TITAN RTX, GB10, and CPU-only servers) into a unified, self-service AI compute cloud — combining **APEX v5 mixed CPU+GPU scheduling**, **NVIDIA DRA v1**, **1-click interactive GPU workspaces**, **multi-node distributed training**, **autonomous self-healing operations**, **research grant & i-Tube equipment compliance logging**, and **82 server-native MCP tools** for AI agents.

### Live Web Console Preview (`v4.36.0`)

![Kube GPU Cloud Overview Dashboard (Dark Mode)](docs/assets/images/ui-overview-dark.png)

| Multi-Cluster Fabric Topology & Live Telemetry | Autonomous Ops, Alerts & DCGM XID Self-Healing |
|---|---|
| ![Fabric Topology](docs/assets/images/ui-fabric-topology.png) | ![Autonomous Operations](docs/assets/images/ui-autonomous-ops.png) |

*Full Light & Dark themes and instant English / Korean UI switching included out of the box.*

---

## 1-Minute Production Install

Launch the production Control Plane (**PostgreSQL 16 + Redis 7 + non-root zero-mock Control Plane API/UI/MCP**) with a single command:

```bash
git clone https://github.com/KETI-NLP/kube-gpu-cloud.git
cd kube-gpu-cloud
./install.sh
```

| Mode | Command | Best For |
|---|---|---|
| **Production Docker Compose** | `./install.sh` (uses [`deploy/prod/Dockerfile.prod`](deploy/prod/Dockerfile.prod)) | Connect external Kubernetes GPU clusters via kubeconfig in 60s |
| **Kubernetes Helm Chart** | `./install.sh --mode helm` | Native in-cluster installation (`deploy/gpu-platform`) |
| **Zero-GPU 3-Minute Sandbox** | `docker compose -f docker-compose.demo.yml up --build` | Local laptop evaluation with simulated GPUs & mock vLLM |
| **Headless API / CLI / MCP Only** | `GPU_PLATFORM_UI_ENABLED=false` | Pure API/CLI/MCP deployments with `/ui` disabled (returns `404`) |

Once running, open:
- **Web Console**: `http://localhost:8000/ui` (Register your Kubernetes cluster kubeconfigs, create teams & guardrails, issue API keys)
- **Streamable HTTP MCP**: `http://localhost:8000/mcp` (82 AI agent tools over Bearer API Key — zero local CLI needed)
- **Interactive OpenAPI Docs**: `http://localhost:8000/api/v1/extensions/docs`

---

## Platform Architecture

```mermaid
flowchart LR
    subgraph Clients["Users & AI Agents"]
        UI["Web Console (/ui)<br/>Dark · Light · EN/KO"]
        MCP["AI Agents via MCP (/mcp)<br/>Antigravity · Cursor · Claude · Gemini"]
        CLI["gpuctl CLI / Python SDK<br/>OpenAI-Compatible SDK"]
    end

    subgraph ControlPlane["Kube GPU Cloud Control Plane (v4.36.0)"]
        AUTH["IAM & Governance<br/>RBAC · Teams · Guardrails · 4-Eyes · OIDC"]
        SCHED["APEX v5 Scheduler & Allocator<br/>Mixed CPU+GPU · Node Tags · Calendar · Distributed"]
        STOR["3-Tier Storage & Registry Hub<br/>PVC · S3/NFS · Snapshots · Chunked/SigV4 · OCI"]
        COMPLY["Research Grants & Equipment Logs<br/>Grant Reports · i-Tube 22-Col .xlsx Auto-Log"]
        AUTO["Autonomous Reconciler Daemon<br/>Zombie Reaper · XID Self-Heal · Cert Monitor · Alerts"]
    end

    subgraph DataPlane["Multi-Cluster Kubernetes GPU Data Plane (Zero-SSH)"]
        DRA["NVIDIA DRA v1 & Legacy GPU<br/>Live Topology · NVLink / Ethernet"]
        DIST["Distributed & Serving<br/>PyTorchJob · Volcano · IndexedJob · LWS · vLLM"]
        ISO["Hard Multi-Tenancy<br/>Namespace · NetworkPolicy · ResourceQuota · LimitRange"]
    end

    UI & MCP & CLI --> AUTH
    AUTH --> SCHED & STOR & COMPLY & AUTO
    SCHED & STOR & AUTO --> DRA & DIST & ISO
```

---

## Complete Capability Matrix (`v4.36.0`)

| Domain | Production Capabilities |
|---|---|
| **Multi-Cluster & Observability** | Encrypted kubeconfig registration (`HKDF + HMAC-SHA256`), API URL NAT/port-forward override, X.509 client certificate expiry monitor (`D-30` / `D-7`), live GPU/NVLink/PCIe fabric topology, service placement map, real-time SM/VRAM/thermal/power telemetry. |
| **Scheduling & Compute** | **APEX v5** mixed CPU+GPU scheduler (CPU-only routing, anti-stranding, Fair-Share, aging, 4-Eyes approval), Smart GPU Allocator (5D physics VRAM/TFLOPS/storage matching), visual GPU reservation calendar, custom per-node tags (`benchmark`, `itube-tracked`). |
| **Interactive Workspaces & Experiments** | 1-click live **JupyterLab / VS Code Web / TensorBoard** pods with auto DRA v1 / legacy GPU, **HttpOnly cookie + bidirectional WebSocket tunneling** (`/open/ws`), Git repo auto-clone (`initContainer`), shared Pip/HF cache (`/root/.cache`), air-gapped training loss tracker & multi-run overlay comparison. |
| **Multi-Node Distributed Training** | Generate & deploy **Kubeflow `PyTorchJob`**, **Volcano `Job`**, or CRD-free native K8s **`IndexedJob`** with `torchrun`/DeepSpeed ZeRO-3, NCCL IB/Ethernet tuning, and **Elastic Failover** (`exclude_nodes` + checkpoint resume). |
| **3-Tier Storage & Registries** | Tier-1 ephemeral NVMe, Tier-2 Managed/Adopted K8s PVCs with CSI VolumeSnapshots & restore + TTL GC, Tier-3 S3/MinIO/NFS, Zero-SSH Volume File Browser, **SHA-256 resumable chunked uploads**, **AWS SigV4 presigned URLs**, and multi-cluster OCI Container Registry Hub with `imagePullSecrets` sync. |
| **Research Grants & Equipment Logs** | Research Grant (`과제`) registry & aggregated compliance reports (`.xlsx` / `.csv` / JSON), configurable Equipment Usage Log templates including the official **22-column i-Tube `.xlsx` standard**, 2-phase auto-draft/auto-finalize lifecycle, and per-user default auto-fill profiles. |
| **Autonomous Operations & Self-Healing** | Continuous **Background Reconciler Daemon** (60s loop), **2-Stage Zombie GPU Auto-Reaper** (`keep-alive` exemption), **DCGM XID Hardware Self-Healing** (fatal XID 48/64/74/79/94/95 → auto-cordon, safe-drain, re-queue on healthy nodes, critical alert), **Unified Admin Approval Inbox**, Node `Cordon / Safe Drain / Uncordon`, **Slack/Discord/Signed Webhook alerts**, and SHA-256 signed DR backup snapshots. |
| **Enterprise Security & Multi-Tenancy** | Team monthly credit caps & concurrent GPU quotas, OpenRouter-style reusable Guardrail profiles, Hybrid IAM (`Explicit Deny > Allow`), **Hard Multi-Tenancy K8s Isolation** (`Namespace` + `NetworkPolicy` + `ResourceQuota` + `LimitRange`), OpenAI-compatible inference gateway with PII guardrails. |
| **AI Agent Native (MCP)** | Built-in **Streamable HTTP MCP (`/mcp`)** exposing **82 role-scoped tools** — connect Antigravity, Cursor, Claude Desktop, Windsurf, or Gemini CLI with just a URL and personal `gp_sk_...` key. |

---

## Connect Any AI Agent in 10 Seconds (MCP)

Generate a personal Scoped API Key from `/ui` (**Connect AI Agent**) and paste into your MCP client:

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

See the full [AI Agent & MCP Guide (82 Tools)](docs/guide/mcp-ai-agent-guide.md) for autonomous workflows.

---

## Documentation Guide

| English (Default) | 한국어 (Korean) | Description |
|---|---|---|
| [Documentation Home](docs/index.md) | [한국어 문서 홈](docs/ko/index.md) | Platform overview & role-based navigation |
| [Quickstart (1-Min Install)](docs/guide/quickstart.md) | [빠른 시작 가이드](docs/ko/quickstart.md) | Docker Compose, Helm, and Zero-GPU Sandbox |
| [ML Researcher Guide](docs/guide/researcher-guide.md) | [ML 연구자 가이드](docs/ko/researcher-guide.md) | Smart Allocator, Live Workspaces, Storage, Loss Compare |
| [AI Agent & MCP Guide](docs/guide/mcp-ai-agent-guide.md) | [AI 에이전트 · MCP 가이드](docs/ko/mcp-ai-agent-guide.md) | 82 MCP tools for Cursor, Claude, Antigravity, Gemini CLI |
| [Distributed Training & XID](docs/guide/distributed-training.md) | [분산 학습 & XID 자가 치유](docs/ko/distributed-training.md) | PyTorchJob, Volcano, IndexedJob, Elastic Failover |
| [Research Grants & i-Tube Logs](docs/guide/grants-and-equipment-logs.md) | [연구 과제 & i-Tube 장비일지](docs/ko/grants-and-equipment-logs.md) | Node tags, i-Tube 22-column `.xlsx`, Grant reports |
| [Autonomous Ops & Admin](docs/guide/autonomous-ops.md) | [자율 운영 · 알림 · 유지보수](docs/ko/autonomous-ops.md) | Reconciler daemon, Inbox, Drain, Cert Monitor, Webhooks |
| [Operator Production Deploy](docs/guide/operator-deployment.md) | [프로덕션 배포 · 보안 격리](docs/ko/operator-deployment.md) | TLS, Hard Multi-Tenancy, Kubeconfig, DR Backups |
| [Architecture & Security](docs/architecture/overview.md) | [아키텍처 · 보안 모델](docs/ko/architecture.md) | Control Plane vs Data Plane, Zero-SSH & Threat Model |
| [API & CLI Reference](docs/reference/api-reference.md) | [API · CLI · 설정 레퍼런스](docs/ko/api-cli-reference.md) | REST endpoints, `gpuctl` CLI & environment variables |
| [Release Notes (`v4.36.0`)](docs/releases/v4.36.0.md) | [릴리스 노트 (`v4.36.0`)](docs/releases/v4.36.0.md) | Full changelog from `v1.0.0` to `v4.36.0` |

---

## Contributing & License

Contributions, bug reports, and feature discussions are welcome — see [Contributing Guide](docs/guide/contributing.md).  
Developed by **KETI NLP Lab (`KETI-NLP/kube-gpu-cloud`)**.
