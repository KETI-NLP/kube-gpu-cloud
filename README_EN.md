# Kube GPU Cloud (`KETI-NLP/kube-gpu-cloud`)

> **[한국어 문서 (Korean README)](README.md)** · **[Documentation Portal (GitHub Pages)](https://keti-nlp.github.io/kube-gpu-cloud/)**

[![Release](https://img.shields.io/badge/release-v4.13.0-blue)](docs/releases/v4.13.0.md)
[![CI Quality](https://github.com/KETI-NLP/kube-gpu-cloud/actions/workflows/ci-quality.yml/badge.svg)](https://github.com/KETI-NLP/kube-gpu-cloud/actions/workflows/ci-quality.yml)
[![Docs](https://img.shields.io/badge/docs-GitHub%20Pages-009688)](https://keti-nlp.github.io/kube-gpu-cloud/)
[![Kubernetes](https://img.shields.io/badge/kubernetes-%3E%3D1.34%20(DRA)-326CE5)](docs/architecture/overview.md)
[![Python](https://img.shields.io/badge/python-3.12-3776AB)](docs/guide/quickstart.md)
[![Helm](https://img.shields.io/badge/helm-deploy%2Fgpu--platform-0F1689)](docs/guide/operator-deployment.md)

**Kube GPU Cloud** is an open-source, enterprise **Shared GPU Cloud Platform on Kubernetes**.  
It transforms on-premise and hybrid Kubernetes GPU clusters into a multi-tenant AI cloud with **NVIDIA DRA**, **Volcano Gang Scheduling**, **LeaderWorkerSet Serving**, **OpenAI-compatible LLM Gateway**, **MIG/Fractional Slicing**, **Append-Only Credit Accounting**, **Zero-SSH Operations**, and **Optional Headless CLI/API Mode**.

---

## Why Kube GPU Cloud?

- **Headless-First (Optional Browser UI)**: Disable `/ui` completely (`GPU_PLATFORM_UI_ENABLED=false`) for zero-HTML CLI/API-only deployments, or enable the built-in zero-dependency Web Console with OIDC PKCE SSO.
- **Drop-In OpenAI Gateway Pro**: `/v1/chat/completions`, `/v1/embeddings`, **50%-discounted asynchronous `/v1/batches`**, Prefix-Cache Rendezvous routing, Multi-Tenant LoRA (`base:adapter`), **distributed Redis cross-replica Prompt Response Caching & Per-Key RPM/TPM quotas**, **Canary/Shadow A-B Model Routing**, Model Fallback Chains, Scale-to-Zero, and PII/Secret Guardrails.
- **Autonomous GitOps, Diagnostics & AI-Agent Control**: Live GitOps CRD Reconciler (`GpuWorkspace`, `GpuReservation`, `ModelArtifact`), **GPU Micro-Profiling Bottleneck Auto-Diagnostics** (DataLoader I/O vs NCCL vs VRAM), **Zero-Dependency JSON-RPC 2.0 MCP Server** (`gpuctl mcp-serve`) for Claude/Gemini/Cursor, Authenticated Workspace Reverse Proxy (`/workspaces/{id}/proxy/`), **3-Minute Zero-GPU Local Sandbox** (`docker compose -f docker-compose.demo.yml up --build`), and LangChain / ExperimentTracker ecosystem adapters.
- **Human-Centered UI/UX Visual Overhaul (`v4.13.0`)**: Screenshot-driven visual & ergonomics polish across all console screens: single-line non-wrapping topbar search, right Copilot sidebar collapsed by default (+320px wider canvas), symmetrical 5-column KPI row, zero-overlap responsive Fabric Topology SVG, above-the-fold `Connect AI Agent (MCP)` Step 2 JSON with auto-hidden revoked/session keys (`#showAllMcpKeysChk`), explicitly labeled `Smart GPU Allocator` form grid, 3-column scrollable `Services & Storage` node cards, `Users` multi-cluster badge column + single-row actions, and expanded Korean/English `I18N`.
- **Multi-Cluster Per-Cluster RBAC, Loading Spinners/Toast UX & Remote Fail-Fast (`v4.12.0`)**: User & Guardrail `allowed_clusters` allowlists plus per-cluster role overrides (`cluster_roles`, e.g., `Prod=Viewer`, `Dev=Researcher`, `Deny`) enforced across `/api/v1/clusters` filtering, monitoring, allocator, scheduler, and Remote HTTP `/mcp` (`403 ClusterAccessDenied`); top-right Toast Notification Center (`#toastContainer`), inline button loading spinners (`withBusyButton`), `3.5s` remote cluster Fail-Fast, and Helm `networkPolicy.externalClustersEgressCidrs`.
- **True Multi-Cluster Remote Kubeconfig Polling & Strict Guardrail Closure (`v4.11.0`)**: Switching `#globalClusterSelect` (`?cluster_id=<id>`) or passing `cluster_id` to Remote HTTP MCP (`gpu_cluster_topology`, `gpu_cluster_services`, `gpu_cluster_storage`, `gpu_get_pod_logs`) live-polls Topology, Services Placement, Storage, and Zero-SSH Pod Logs directly from any registered encrypted `kubeconfig` cluster; enforces cross-engine `max_concurrent_gpus` (`403 GuardrailViolation`) and automatic-spend `personal_budget_microcredits` (`402 BudgetCapExceeded`, including zero-cost bypass prevention).
- **3-Layer Team, OpenRouter-Style Guardrails & Modal-Based User Governance (`v4.10.0`)**: Reusable OpenRouter-style Guardrail Profiles (`/api/v1/guardrails/profiles`, 3 built-in presets + custom max GPUs/job, allowed GPU SKUs, max duration, monthly budget, blocked dangerous MCP tools & urgent expedite toggle) and Team Monthly Budgets (`/api/v1/teams/governance`), enforced live across `SmartGpuAllocator`, `Scheduler`, and Remote HTTP `POST /mcp` (`403 GuardrailViolation` / `402 BudgetCapExceeded`); unified 3-tab modal-based **`Users, Teams & Guardrails`** UI hub (`#createUserModal`, `#editUserModal`, `#teamModal`, `#guardrailModal`).
- **Role-Aware Admin/User Lifecycle UX, Self-Service Password Change & 1-Click Welcome Invites (`v4.9.0`)**: Automatic role-aware sidebar (hides `Administration` for non-admin researchers to prevent `403` dead-ends), persona-tailored Overview banners & checklists (Admin Day-0 vs Researcher Day-1), self-service `POST /api/v1/auth/change-password` + clickable bottom-left **My Account & Security** modal (`#accountModal`), Admin `🎲 Gen PW` + **1-Click Copy User Welcome Invite** card (`#userWelcomeInviteCard`), in-page **My Active Personal API Keys** table (Rotate/Revoke) inside `Connect AI Agent (MCP)`, and full KO/EN `i18n` + `⌘K` Quick Action parity.
- **Multi-Cluster Kubeconfig Registration, Self-Service User API Keys & Remote Streamable HTTP MCP (`v4.8.0`)**: Upload/paste `kubeconfig` YAML/JSON via UI (`Clusters`), API (`/api/v1/clusters/*`), or CLI (`gpuctl clusters add`) with live pre-save K8s connectivity probe and HKDF+HMAC encrypted credential storage; self-service personal API key minting for every non-admin user strictly bounded to their role scopes (`403 PrivilegeEscalationDenied` guard); server-native Remote Streamable HTTP MCP (`POST /mcp`, `GET /mcp/info`) with rich agent workflow `instructions` and expanded tools (`gpu_list_clusters`, `gpu_cluster_topology`, `gpu_cluster_services`, `gpu_cluster_storage`, `gpu_get_pod_logs`, `gpu_smart_match_gpu`, `gpu_release_gpu_allocation`, `gpu_submit_scheduler_job`); and 1-click **`Connect AI Agent (MCP)`** UI hub generating copy/downloadable configs for Antigravity, Cursor, Claude Desktop, Gemini CLI, and `gpuctl`.
- **Visual GPU Reservation Calendar, Live Queue/Approval Board & Zero-SSH Pod Log Viewer (`v4.7.0`)**: 3-View Interactive GPU Calendar (**Week Timeline** with 30% Off-Peak night bands & click-empty-slot booking, **Month Grid**, **List View**) + integrated 1-click **Smart Free Slots**, **Live Scheduler Queue & 1-Click Approval/Reject/Expedite Board**, **Zero-SSH Read-Only Pod Log Viewer** (`GET /api/v1/cluster-monitor/pods/{namespace}/{pod}/logs` with tail/filter/copy directly from `Services & Storage`), Zero-Raw-JSON visual cards across all pages, auto-synced real cluster GPU SKUs (`NVIDIA-GB10`, `NVIDIA-TITAN-RTX`), and Overview live infra summary bar.
- **Cluster Services Placement Map, Real Storage/DiskPressure & Storage-Aware Scheduling (`v4.6.0`)**: Live K8s service discovery & physical node placement board (`/api/v1/cluster-monitor/services`), real Longhorn disk capacity / `DiskPressure` alerts / PVC & orphan PV radar (`/api/v1/cluster-monitor/storage`), and `SmartGpuAllocator` GPU + CPU + RAM + Storage GiB capacity enforcement.
- **Topology-Aware Smart Scheduling & Per-Server / Per-GPU Grafana Drill-Down (`v4.5.0`)**: Calm Prometheus/Grafana default `30s` cadence (`Manual/15s/30s/1m/5m`, `15m/1h/6h/24h` windows) with per-node & per-GPU time-series history (`GET /api/v1/cluster-monitor/nodes/{node}/history`) and click-to-drill-down GPU charts; real `nvidia-smi topo -m` + DRA `pcieRoot`/`numaNode` + sysfs RDMA/NIC discovery directly wired into `SmartGpuAllocator` (`NV18 > NV4 > PIX > PXB > PHB > SYS` optimal gang selection + real `NVIDIA-GB10`, `NVIDIA-TITAN-RTX`, `B200`, `RTX 5090` profiles).
- **Real Live K8s + DRA + DCGM Hardware Telemetry & Commercial UX/UI Overhaul (`v4.4.0`)**: Live in-cluster polling of Kubernetes Nodes, NVIDIA DRA `ResourceSlices`/`ResourceClaims`, `metrics-server`, and `nvidia-dcgm-exporter` pod proxy with transparent **`● LIVE K8S + DRA + DCGM`** vs **`⚠ SIMULATED DEMO`** badges; Grafana-style hover crosshair tooltips on all 5 charts; 1-click action tables & visual cards replacing raw JSON dumps; Quickstart onboarding checklist, persisted KO/EN i18n, password eye toggles, 1-click API key copy, and arrow-key `⌘K` Command Palette with Quick Actions.
- **Live Streaming Telemetry, Visual Fabric Topology Graph & Grouped Console (`v4.3.0`)**: **Zero-Click Grafana/Prometheus-Style SSE Streaming** upon cluster selection (`/api/v1/cluster-monitor/stream/telemetry`, symmetrical 2×2 + IB/NVLink throughput charts, `5m/15m/1h` windows), **Interactive SVG Fabric Topology Diagram** (Inter-Node `InfiniBand NDR 400G RDMA` vs `Ethernet 100G` links + Intra-Node `NVSwitch 900GB/s` / Pairwise `NVLink 600GB/s` / Dual-NUMA `PCIe Gen5` wiring + `nvidia-smi topo -m` Matrix), and **Collapsible Accordion Sidebar with 11 Focused Sub-Pages** (`gpuctl monitor clusters`, **246 Extension APIs**).
- **Auto-Onboarding Auth Gate, Interactive Cluster Topology & Real-Time Monitoring (`v4.2.0`)**: **Instant First-Time Admin Setup Wizard & Login Gate** on `/ui` boot (with password confirmation), **Interactive Cluster Topology Map** (`Cluster → Zone/Rack → Node → GPU/NVLink/MIG/Pod` with live Smart Allocator & K8s sync via `/api/v1/cluster-monitor/topology|sync` & `gpuctl monitor topology`), and **Zero-CDN 4-Chart Real-Time Telemetry Monitoring** (SM%, VRAM, Thermal/Power, Allocation/Warnings/Queue with `5s/15s/30s` auto-refresh, **244 Extension APIs**).
- **Enterprise 3-Pane Console & User/IAM Hub (`v4.1.0`)**: **GCP/Azure/Notion-inspired 3-Pane `/ui` Console** (Light & Dark themes, 8-view Left Domain Sidebar, Collapsible Right Sidebar with AI Copilot Chat, Live SSE Feed & JSON Inspector, Dedicated Login Modal) + **PBKDF2 Local User Accounts, Role-Scoped Sessions & RBAC User Directory** (`/api/v1/auth/*`, `/api/v1/users/*`, `gpuctl users`, **242 Extension APIs**).
- **Intelligent Auto-Allocator & Real Execution Engine (`v4.0.0`)**: **Unified Workload Physics Estimator & Live Best-Fit Auto-GPU Allocator** (calculates exact VRAM/TFLOPS/HBM requirements from model/workload specs or explicit requests, rejects unhealthy/XID/overheated/cordoned GPUs, picks optimal MIG slices / full GPUs / NVLink gangs, atomically claims & releases live cluster inventory via API, `gpuctl allocate`, MCP `gpu_smart_allocate_gpu`, and Copilot), **Zero-SSH Real Kubernetes Execution Actuator (`apply`/`evict-pod`/`journal`)**, **Real Upstream Inference Proxy Bridge (vLLM/TEI/Whisper/Flux/Eval)**, and **`platform_ext` Composite Index & Retention GC (234 Extension APIs)**.
- **Freedom, Versatility & Everyday Power (`v3.7.0`)**: **No-Code IF-THEN Event Automation Rules**, **Custom Org/Team Blueprint Studio**, **In-House AI Demo App Hosting (Gradio/Streamlit/ComfyUI/FastAPI with Scale-to-Zero)**, **Distributed GPU Batch Map-Reduce Pipelines (OCR/Whisper/Embeddings/Synthetic Data)**, **Multi-Model VRAM Bin-Packing (up to 75% GPU savings) & Dynamic LoRA LRU Pool**, **TTL Shareable Snapshots & 1-Click Fork**, **Calendar Smart Free-Slot Finder**, and **Official SHA-256 Cost-Center Monthly Invoices & 4-Eyes Credit Top-Up Requests (223 Extension APIs)**.
- **Everyday UX & Zero-Friction Developer Suite (`v3.6.0`)**: **Role-Based 5-Tab `/ui` Console + `Ctrl+K` Command Palette + Instant KO/EN i18n Toggle**, **Air-Gapped Natural-Language Copilot (`gpuctl ask` in Korean/English)**, **Smart Submit Cost & Carbon Advisor (`gpuctl estimate`: Fastest vs Off-Peak 30% vs Spot 40% + Team Budget check)**, **Zero-SSH IDE Connect Profiles (`gpuctl connect`: VS Code Remote / Cursor / `.devcontainer.json` / `kubectl port-forward`)**, **Checkpoint Catalog, Retention Pruner (`keep_last`+`keep_best`), 1-Click Resume & Model Promotion**, and **1-Click 6-Resource Team Onboarding Bootstrapper (`gpuctl init-team`, 201 Extension APIs)**.
- **Autonomous Telemetry Ops, Researcher Migration & Eval Harness (`v3.5.0`)**: **Zero-SSH Live Telemetry Collector (Helm CronJob) & Live NOC SSE Stream (`/api/v1/cluster-monitor/stream` + `/ui` Auto-Refresh)**, **Idle-GPU Auto-Reaper (integrated with `BackgroundReconcilerDaemon`)**, **Team/Project Monthly Hard Budget Caps (`402` Block or `downgrade_to_spot`) & Daily Cluster Ops Digest**, **1-Click Slurm `#SBATCH` Script Migration (`gpuctl import-slurm` → Volcano/QuickRun)**, **Deterministic SHA-256 Environment Recipes (Dockerfile + Rootless Kaniko Job)**, **Model & Prompt A/B Eval Harness + Canary Promotion Gate**, and **Helm `values.schema.json` & All-Green CI (193 Extension APIs)**.
- **Live Cluster Monitoring & Observability Console (`v3.4.0`)**: **Unified Node & GPU Telemetry Ingest + DCGM Prometheus Merge (`/api/v1/cluster-monitor/*`)**, **In-Cluster Read-Only K8s Node Poller (`/poll-k8s`)**, **Allocated-but-Idle GPU Zombie Radar (`/idle-radar` + hourly microcredit waste estimation)**, **Built-In Alert Center (`Active → Acknowledged → Resolved` + Notification dispatch)**, **120-Point Time-Series History & 5 Prometheus Cluster Gauges**, **Optional `/ui` Node×GPU Heatmap & Inline SVG Sparkline Console**, **`gpuctl monitor` / Python & TypeScript SDK / 3 MCP Tools**, and **Unified Scoped API Key (`gp_sk_...`) Parity across `v1.1`–`v1.3` (180 Extension APIs)**.
- **Multimodal Streaming, Live Reconciler & Enterprise Hardening (`v3.3.0`)**: **Native Anthropic `/v1/messages` SSE Streaming**, **Multimodal Whisper (`/v1/audio/transcriptions`) & Flux/SDXL (`/v1/images/generations`) Gateway**, **Autonomous `BackgroundReconcilerDaemon`** (auto-expiring temporary quotas + triggering due GPU CronJobs + Autopilot ticks), **Upgraded 14-Panel Helm Grafana v3.3 Dashboard & Prometheus Alerts**, **Cross-Tenant Penetration & Concurrent Load Verification**, and **346/346 All-Version (`v1.1`–`v3.3`) Certified Regression Suite (169 Extension APIs)**.
- **LLMOps Data Flywheel, AI Governance & Capacity OS (`v3.2.0`)**: **Versioned Prompt Registry (Production/Canary rollback)**, **Production LLM Traces + Feedback → 1-Click SFT/DPO/GRPO Dataset Export**, **AI Agent Tool-Call Security Guardrails (Allow/Deny/HITL + Regex Blocking)**, **JSON Schema Validator/Repair & Stateful `/v1/responses`**, **Pre-Training Dataset PII & Dedup Auditor + End-to-End Model-Data Lineage Graph**, **Green-Window GPU CronJobs**, **Hardware Buy-vs-Burst Capacity ROI Planner**, **HMAC-Signed Tenant DR Export/Restore**, **Zero-Auth Public `/status` Page**, and **Zero-Dependency TypeScript SDK (`sdks/typescript`)**.
- **Commercial DX & Ergonomics (`v3.1.0`)**: **1-Click `gpuctl run`/Clone**, **1-Click `gpuctl deploy hf://...`** (auto VRAM/FP8/TP sizing + live `/v1` registration), **`gpuctl context` & `gpuctl top`**, **Shared Persistent Volumes (RWX + Snapshots)**, **Encrypted Secrets Vault + Automatic Log Redaction**, **Failed Job Root-Cause Auto-Diagnoser (`CUDA OOM`/`XID`/`NCCL`/`NaN` → fix command)**, **Anthropic `/v1/messages` + RAG `/v1/rerank` + API Key Hard Budget Cap (`402`)**, **Air-Gapped Experiment Tracker & Run Diff**, **Personal Notification Subscriptions**, **4-Eyes Self-Service Temporary Quota Requests**, **Executive FinOps Summary**, and **145-Route Extensions OpenAPI Explorer (`/api/v1/extensions/docs`) + `/ui` LLM Playground**.
- **Autonomous AI Operating System (`v3.0.0`)**: **Live NVIDIA DCGM Prometheus Parser → Kubernetes Node Cordon/Taint Actuation Bridge**, **GRPO/PPO-RLHF Multi-Role Colocation Planner**, **Model Factory Benchmark Gate → Automatic Canary Promotion**, **Warm Isolated Agent Sandbox Pool (Egress-Blocked, Sub-Second Acquire)**, **Optional `/ui` v3.0 Interactive Control Center (3D/GRPO, What-If & IAM Simulators, 4-Eyes Approval Inbox)**, **Bidirectional ChatOps (Slack/Discord Slash Commands & 4-Eyes Buttons)**, **Multi-Cluster Federation Global Job Router (Dataset Locality + Tariff + Carbon)**, and **Automated Python Wheel + GHCR Helm OCI Publishing**.
- **Paper-Grade AI Systems Algorithms (`v2.5.0`)**: **KV-Cache Pressure + Prefix + P/D Disaggregated Routing (DistServe/Splitwise)**, **Multilingual Semantic Prompt Similarity Cache**, **TTFT/TPOT Holt Predictive Autoscaler**, **Auto 3D Parallelism (`TP×PP×DP+ZeRO`) VRAM/MFU Planner**, **Pollux Goodput Elastic Scaler**, **Young-Daly Optimal Checkpoint Interval**, **Carbon & TOU Tariff Temporal Shifting**, **SkyPilot Expected-Cost Spot Arbitrage**, and **CUSUM/MAD Pre-Failure Drift & Loss-Spike Detection**.
- **Intelligent Pluggable Scheduler & Hybrid IAM (`v2.4.0`)**: 10 scheduling algorithms (`FIFO`, `Priority`, `DRF`, `Fair-Share Decay`, `SJF Fast-Lane`, **`EASY Backfill`**, **`Tiresias 2D-LAS`**, **`Deadline EDF`**, **`Gavel Heterogeneity Affinity`**, **`Multifactor`**) + **What-If Policy Simulator**; **Slurm-Style Partitions**; **Scoped Preemption (`spot → borrowed → own_team → cross_team`)**; **4-Eyes Self-Approval Protection**; and **Hybrid IAM (7 Preset Managed Roles + AWS-Style Custom Policies with `Explicit Deny > Allow > Default Deny`, ABAC & Permission Boundaries)**.
- **Maximize Cluster GPU Utilization**: Hierarchical Fair-Share borrow/reclaim, Advance GPU Calendar Reservations, NVIDIA MIG/MPS slicing, NVLink/InfiniBand/Model-Cache Gang placement, Hyperparameter Sweeps with Median Early-Stopping, Idle GPU Backfill, and Elastic Training scaling.
- **Enterprise FinOps & Carbon Sustainability**: Dynamic GPU SKU/Off-Peak/Spot/MIG Rate Cards, Monthly Chargeback CSV/JSON, MIG Right-Sizing Advisor, Cost-Spike & Zombie-GPU Circuit Breakers, and Regional Carbon/Energy (`kWh`, `kgCO2e`) FinOps reporting.
- **Zero-Trust Security & Compliance**: Zero-SSH Kubernetes/Helm operations, Least-Privilege 5-Role PostgreSQL separation, Operator CIDR IP Allowlist middleware, Container Image Supply-Chain Gate (`@sha256` pinning), Dynamic per-workload `NetworkPolicy` + NVIDIA Confidential GPU overlays, SHA-256 tamper-evident SIEM Audit Chains, and 1-Click signed SOC2/ISO27001 Compliance Bundles.
- **GitOps & Autonomous Operations**: Declarative Kubernetes CRDs (`GpuWorkspace`, `GpuReservation`, `ModelArtifact`), PostgreSQL `platform_ext` multi-replica durability (+ SQLite WAL), DCGM XID self-healing, Maintenance Window checkpoint-safe drains, HMAC Webhook Retry/DLQ, Chaos Resilience Drills, and Hybrid On-Prem → Cloud Bursting.

---

## 60-Second Quickstart

### 1) Install CLI & High-Level Python SDK
```bash
git clone https://github.com/KETI-NLP/kube-gpu-cloud.git
cd kube-gpu-cloud
pip install -e packages/contracts -e packages/client -e packages/cli

export GPU_PLATFORM_URL="https://gpu.your-org.internal"
export GPU_PLATFORM_API_KEY="gp_sk_..."

gpuctl doctor          # 1-command connectivity, auth, storage & SLO diagnostics
gpuctl version         # Inspect release version, full/headless mode, and features
```

### 2) Use the 5-Line Python SDK (`GpuCloud`)
```python
from gpu_platform_client.sdk import GpuCloud

with GpuCloud() as gpu:
    print(gpu.version()["version"], gpu.slo()["slo_healthy"])
    bundle = gpu.export_compliance_bundle(framework="SOC2-Type2")
    carbon = gpu.carbon_report([{"workload_id": "train-1", "gpu_sku": "NVIDIA-H100-80GB", "gpus": 4, "duration_hours": 8}])
    print("Bundle SHA-256:", bundle["bundle_sha256"], "CO2e (kg):", carbon["total_carbon_kg_co2e"])
```

### 3) Call In-House LLMs with the Official OpenAI SDK
```python
from openai import OpenAI

client = OpenAI(base_url="https://gpu.your-org.internal/v1", api_key="gp_sk_...")
resp = client.chat.completions.create(
    model="llama-3-8b:finance-lora",
    temperature=0.0,  # Enables zero-cost prompt response caching on repeat queries!
    messages=[{"role": "user", "content": "Summarize our GPU utilization."}],
)
print(resp.choices[0].message.content)
```

### 4) Deploy on Any Kubernetes Cluster (`>= 1.34`) via Helm
```bash
gpuctl cluster preflight --kubeconfig ~/.kube/config --write-values cluster-values.json

helm install kube-gpu-cloud deploy/gpu-platform \
  -n gpu-platform --create-namespace \
  -f cluster-values.json \
  --set image.tag=v3.3.0 \
  --set controlPlane.api.ui.enabled=true   # Set false for Headless API/CLI-only mode
```

---

## Documentation Index

- **Guides**: [Quickstart](docs/guide/quickstart.md) · [ML Researcher](docs/guide/researcher-guide.md) · [AI Developer](docs/guide/ai-developer-guide.md) · [End-to-End Cookbook](docs/guide/cookbook.md) · [Scheduler & Hybrid IAM](docs/guide/iam-and-scheduler.md) · [v2.1 Advanced Features](docs/guide/v2-1-advanced.md) · [Operator Deployment](docs/guide/operator-deployment.md) · [FinOps & Security](docs/guide/finops-and-security.md) · [Troubleshooting](docs/guide/troubleshooting.md) · [Contributing](docs/guide/contributing.md)
- **Architecture & Security**: [System Architecture](docs/architecture/overview.md) · [Security Model & Threat Mitigations](docs/architecture/security-model.md)
- **References**: [`gpuctl` CLI](docs/reference/cli-reference.md) · [REST & OpenAI API](docs/reference/api-reference.md) · [Environment & Helm Config](docs/reference/configuration.md)
- **GitOps CRDs**: [CRDs (`platform.keti-nlp.io/v1alpha1`)](deploy/gpu-platform/crds/gpu-platform-crds.yaml) · [ArgoCD/Flux Sample](deploy/gpu-platform/examples/gitops-sample.yaml)
- **Zero-GPU Sandbox**: [docker-compose.demo.yml](docker-compose.demo.yml) (`docker compose -f docker-compose.demo.yml up --build`)
- **Releases**: [v3.3.0](docs/releases/v3.3.0.md) · [v3.2.0](docs/releases/v3.2.0.md) · [v3.1.0](docs/releases/v3.1.0.md) · [v3.0.0](docs/releases/v3.0.0.md) · [v2.5.0](docs/releases/v2.5.0.md) · [v2.4.0](docs/releases/v2.4.0.md) · [v2.3.0](docs/releases/v2.3.0.md) · [v2.2.0](docs/releases/v2.2.0.md) · [v2.1.0](docs/releases/v2.1.0.md) · [v2.0.0](docs/releases/v2.0.0.md) · [v1.5.0](docs/releases/v1.5.0.md) · [v1.4.0](docs/releases/v1.4.0.md) · [v1.3.0](docs/releases/v1.3.0.md) · [v1.2.0](docs/releases/v1.2.0.md) · [v1.1.0](docs/releases/v1.1.0.md) · [v1.0.0](docs/releases/v1.0.0.md)
