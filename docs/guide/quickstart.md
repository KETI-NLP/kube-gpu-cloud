# 1-Minute Quickstart Guide

> **Language**: **English** · [한국어 (Korean)](../ko/quickstart.md)

Get **Kube GPU Cloud `v4.36.0`** running in under 60 seconds using Docker Compose (recommended for connecting external Kubernetes GPU clusters), Helm (in-cluster deployment), or the Zero-GPU Sandbox.

---

## Option 1: 1-Minute Production Docker Compose (Recommended)

This launches **PostgreSQL 16 + Redis 7 + the dedicated zero-mock Production Control Plane** (`deploy/prod/Dockerfile.prod`) with the Autonomous Reconciler daemon enabled by default.

```bash
git clone https://github.com/KETI-NLP/kube-gpu-cloud.git
cd kube-gpu-cloud
./install.sh
```

What `./install.sh` does automatically:
1. Generates a `0600`-permission `.env` file with random PostgreSQL credentials and a 256-bit `GPU_PLATFORM_VAULT_MASTER_KEY`.
2. Builds and starts the stack via `docker compose up -d --build`.
3. Waits until `http://127.0.0.1:8000/livez` responds healthy.

Custom port example:
```bash
./install.sh --port 8080
```

---

## Option 2: Kubernetes Helm Chart

Install directly into your active `kubectl` cluster:

```bash
./install.sh --mode helm --namespace gpu-platform
```

Or customize values with Helm directly:
```bash
helm upgrade --install kube-gpu-cloud ./deploy/gpu-platform \
  --namespace gpu-platform --create-namespace \
  --set controlPlane.api.ui.enabled=true
```

---

## Option 3: Zero-GPU 3-Minute Local Sandbox

Test the full UI, scheduler, FinOps ledger, and OpenAI Gateway on a laptop without GPUs:

```bash
docker compose -f docker-compose.demo.yml up --build
```

---

## First-Time Setup Walkthrough (3 Minutes)

1. **Open `/ui`**: Navigate to `http://localhost:8000/ui`. On first boot (`has_users: false`), the **PlatformSuperAdmin** setup wizard appears automatically.
2. **Register Kubernetes GPU Cluster(s)**: Go to **Administration → Clusters (Kubeconfig)**, upload or paste your kubeconfig YAML/JSON, click **Test Connection First**, and click **+ Register Cluster**.
   - *Behind NAT or router port-forwarding?* Fill in **API Server URL Override** (e.g. `https://<public-ip>:26443`) and check **Skip TLS Verify (NAT / Port-Forward)**.
   - Credentials are encrypted at rest with `HKDF-SHA256 + HMAC-SHA256` and never re-exposed.
3. **Create Teams, Guardrails & Users**: Go to **Administration → Users & Directory** to create teams with monthly budgets and concurrent GPU quotas, attach reusable OpenRouter-style Guardrail profiles, and invite researchers.
4. **Connect Your AI Agent (Optional)**: Go to **Connect AI Agent (MCP)**, generate a personal `gp_sk_...` API key, and copy the one-click MCP JSON snippet.

---

## Headless Mode (API / CLI / MCP Only)

To disable the browser Web Console completely (`GET /ui` returns `404`), set:
```bash
GPU_PLATFORM_UI_ENABLED=false
```
All REST APIs, `gpuctl` CLI commands, Python SDK calls, and the 82-tool `/mcp` endpoint continue operating at 100% capability.
