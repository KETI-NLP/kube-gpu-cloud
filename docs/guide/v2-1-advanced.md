# Advanced Workflows, Compliance, Carbon FinOps & GitOps

> **English** · [한국어](../ko/advanced-workflows.md)

This guide covers advanced production capabilities: OpenAI Gateway caching & fallback chains, early-stopping hyperparameter sweeps, Confidential GPU / SOC2 bundles, Carbon-Aware FinOps, chaos resilience drills, the 5-line Python SDK, and declarative GitOps CRDs.

---

## 1. OpenAI Gateway Pro (Response Cache, Fallback Chain & Per-Key RPM/TPM)

### Per-Key Rate & Token Quotas
```bash
curl -sS -X POST "$GPU_PLATFORM_URL/api/v1/api-keys" \
  -H "Authorization: Bearer $OIDC_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "rag-production",
    "scopes": ["inference:only"],
    "rpm_limit": 120,
    "tpm_limit": 200000
  }'
```
Exceeding either limit returns `429 KeyQuotaExceeded` with a `Retry-After` header.

### Zero-Cost Response Cache & Model Fallback
- Non-streaming requests with `temperature <= 0.2` hit `PromptResponseCache` on repeated `(model, messages)` pairs — returning **0 GPU calls and 0 microcredits** (`X-GPU-Platform-Cache: HIT`, `X-GPU-Platform-Estimated-Microcredits: 0`, metric `gpu_platform_openai_cache_hits_total`).
- Configure `"fallback_models": ["qwen-7b-fast"]` in `GPU_PLATFORM_OPENAI_BACKENDS_JSON` to fail over automatically when all replicas of a primary model are degraded (`X-GPU-Platform-Fallback-Model`).

---

## 2. Hyperparameter Sweeps (Early Stopping) & Idle GPU Backfill

```bash
# 1) Register a multi-trial hyperparameter sweep
curl -sS -X POST "$GPU_PLATFORM_URL/api/v1/sweeps" \
  -H "Authorization: Bearer $GPU_PLATFORM_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "llama3-lr-sweep",
    "metric_name": "val_loss",
    "goal": "minimize",
    "gpus_per_trial": 2,
    "trials": [{"lr": 1e-4}, {"lr": 3e-4}, {"lr": 1e-2}]
  }'

# 2) Report trial metric (trials >15% worse than median are automatically EarlyStopped -> GPUs reclaimed!)
curl -sS -X POST "$GPU_PLATFORM_URL/api/v1/sweeps/<SWEEP_ID>/report-trial" \
  -H "Authorization: Bearer $GPU_PLATFORM_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"trial_id": "trial-003", "step": 100, "metric_value": 2.9}'

# 3) Plan automated night/idle GPU backfill
gpuctl sweeps backfill --idle-gpus 8
```

---

## 3. Dynamic Workload `NetworkPolicy`, Confidential GPU & 1-Click SOC2/ISO27001 Bundles

```bash
# 1) Generate egress-blocking NetworkPolicy + NVIDIA Confidential Computing (nvidia-cc) overlay
gpuctl compliance netpol \
  --workload-id wl-finance-llm \
  --namespace team-finance \
  --confidential-gpu

# 2) Export a signed SOC2-Type2 or ISO27001 compliance evidence bundle
gpuctl compliance bundle --framework SOC2-Type2 > soc2-evidence-bundle.json
```

---

## 4. Carbon-Aware FinOps & Chaos Resilience Drills

```bash
# Calculate power (kWh), carbon (kgCO2e), and green-region savings for 4x H100 x 10h
gpuctl billing carbon --gpu-sku NVIDIA-H100-80GB --gpus 4 --hours 10 --region kr-seoul

# Run non-destructive control-plane chaos drill (68 DB migrations, platform_ext roundtrip, audit hash-chain, SLO)
gpuctl chaos-drill
```

---

## 5. `gpuctl doctor` Diagnostics & 5-Line Python SDK (`GpuCloud`)

```bash
# Inspect API connectivity, health, version/mode/state store, and live SLO in one command
gpuctl --output table doctor
```

```python
from gpu_platform_client.sdk import GpuCloud

with GpuCloud(url="https://gpu.your-org.internal", api_key="gp_sk_...") as gpu:
    print("Version:", gpu.version()["version"])
    print("SLO Healthy:", gpu.slo()["slo_healthy"])
    print("Chaos Drill:", gpu.run_chaos_drill()["passed"])
```

---

## 6. Declarative Kubernetes GitOps CRDs (ArgoCD / Flux)

`deploy/gpu-platform/crds/gpu-platform-crds.yaml` ships three CRDs under `platform.keti-nlp.io/v1alpha1` (`GpuWorkspace`, `GpuReservation`, `ModelArtifact`):

```bash
kubectl apply -f deploy/gpu-platform/crds/gpu-platform-crds.yaml
kubectl apply -f deploy/gpu-platform/examples/gitops-sample.yaml
```
