# Kube GPU Cloud Documentation (`v4.36.0`)

> **Language**: **English (Default)** · [한국어 문서 (Korean)](ko/index.md)

**Kube GPU Cloud** (`KETI-NLP/kube-gpu-cloud`) is an open-source, multi-cluster **Enterprise Kubernetes AI/GPU Cloud Platform**.  
It provides a unified, zero-SSH Control Plane across heterogeneous GPU & CPU clusters (Blackwell, H200/H100, A100, V100, TITAN RTX, GB10, and CPU-only nodes) with:

- **APEX v5 Mixed CPU+GPU Scheduler** & **NVIDIA DRA v1** auto-detection
- **1-Click Live GPU Workspaces** (JupyterLab, VS Code Web, TensorBoard) with **WebSocket tunneling**, Git auto-clone & shared Pip/HF cache
- **Multi-Node Distributed Training** (`PyTorchJob`, `VolcanoJob`, CRD-free `IndexedJob`) with NCCL tuning & Elastic Failover
- **3-Tier Storage & Registry Hub** (NVMe, Managed/Adopted PVCs + CSI Snapshots, S3/MinIO/NFS, Zero-SSH File Browser, SHA-256 Chunked Upload & AWS SigV4 Presigned URLs)
- **Research Grants (`과제`) & i-Tube 22-Column Equipment Logs (`.xlsx`)** with node custom tags & auto-fill default profiles
- **Autonomous Reconciler Daemon** (60s loop), **DCGM XID Hardware Self-Healing**, **2-Stage Zombie GPU Auto-Reaper**, **Unified Admin Approval Inbox**, **Cert Expiry Monitor** & **Slack/Discord/Signed Webhooks**
- **Hard Multi-Tenancy K8s Isolation** (`Namespace` + `NetworkPolicy` + `ResourceQuota` + `LimitRange`)
- **82 Streamable HTTP MCP Tools (`/mcp`)** for autonomous AI agents

---

## Live Console Showcase

![Kube GPU Cloud Overview (Dark Theme)](assets/images/ui-overview-dark.png)

| Clean Light Theme | Multi-Cluster Fabric Topology | Autonomous Reconciler & XID Self-Healing |
|---|---|---|
| ![Overview Light](assets/images/ui-overview-light.png) | ![Fabric Topology](assets/images/ui-fabric-topology.png) | ![Autonomous Ops](assets/images/ui-autonomous-ops.png) |

---

## Choose Your Path

| Role | Start Here | What You Will Accomplish |
|---|---|---|
| **Platform Admin / Operator** | [1-Minute Quickstart](guide/quickstart.md) → [Production Deployment](guide/operator-deployment.md) | Deploy Control Plane (`./install.sh`), register cluster kubeconfigs, isolate teams, enable alerts & DR backups |
| **ML / AI Researcher** | [ML Researcher Guide](guide/researcher-guide.md) → [Distributed Training](guide/distributed-training.md) | Auto-match GPUs, launch JupyterLab/VS Code pods, upload datasets, compare loss curves, run multi-node FSDP/DeepSpeed |
| **AI Agent User (MCP)** | [AI Agent & MCP Guide](guide/mcp-ai-agent-guide.md) | Connect Antigravity, Cursor, Claude Desktop, or Gemini CLI to `/mcp` with a personal `gp_sk_...` key |
| **Lab / Grant Manager** | [Research Grants & i-Tube Logs](guide/grants-and-equipment-logs.md) | Tag nodes (`itube-tracked`, `benchmark`), collect auto-filled usage logs, export official `.xlsx` grant reports |
| **SRE / Cluster Ops** | [Autonomous Ops & Self-Healing](guide/autonomous-ops.md) | Configure 60s Reconciler daemon, XID auto-drain, 2-stage zombie reaper, approval inbox & cert alerts |

---

## 1-Minute Quickstart

```bash
git clone https://github.com/KETI-NLP/kube-gpu-cloud.git
cd kube-gpu-cloud
./install.sh
```

Open **`http://localhost:8000/ui`** to sign in, register your Kubernetes cluster kubeconfig(s), and start allocating GPUs.  
For Kubernetes Helm installation, run `./install.sh --mode helm`. For a zero-GPU laptop demo, run `docker compose -f docker-compose.demo.yml up --build`.
