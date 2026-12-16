# End-to-End Practical Cookbook

> **English** · [한국어](../ko/cookbook.md)

Five copy-pasteable, production-tested recipes you can drop directly into your training loops, RAG services, CI/CD pipelines, and FinOps automation.

---

## Recipe 1. PyTorch Distributed Training + Live Telemetry & Loss Reporting

Report live GPU utilization, VRAM, loss, step, and log lines from your training loop so researchers can compare multi-run loss curves in the UI and the Autonomous Reconciler can distinguish active training from zombie GPUs:

```python
import os
import time
import httpx

API_URL = os.environ["GPU_PLATFORM_URL"].rstrip("/")
API_KEY = os.environ["GPU_PLATFORM_API_KEY"]  # scope: telemetry:write
WORKLOAD_ID = os.environ.get("GPU_WORKLOAD_ID", "train-llama3-lora-01")
PROJECT_ID = os.environ["GPU_PROJECT_ID"]

client = httpx.Client(
    base_url=API_URL,
    headers={"Authorization": f"Bearer {API_KEY}"},
    timeout=5.0,
)

for step in range(1, 501):
    loss = 2.5 / (1.0 + step * 0.02)
    if step % 50 == 0:
        client.post(
            "/api/v1/telemetry/ingest",
            json={
                "workload_id": WORKLOAD_ID,
                "project_id": PROJECT_ID,
                "gpu_util_pct": 94.5,
                "vram_used_mib": 68400,
                "vram_total_mib": 81920,
                "temp_c": 69.0,
                "power_watts": 410.0,
                "loss": round(loss, 4),
                "step": step,
                "hourly_burn_microcredits": 240000,
                "idle_minutes": 0.0,
                "log_line": f"step={step} loss={loss:.4f} throughput=3120 tok/s",
            },
        ).raise_for_status()
    time.sleep(0.01)
```

---

## Recipe 2. Multi-Tenant RAG Backend (OpenAI SDK + LoRA + PII Guardrail Headers)

```python
import os
from openai import OpenAI

client = OpenAI(
    base_url=f"{os.environ['GPU_PLATFORM_URL'].rstrip('/')}/v1",
    api_key=os.environ["GPU_PLATFORM_API_KEY"],  # scope: inference:only
)

def ask_tenant_model(tenant_adapter: str, system_prompt: str, user_query: str) -> dict:
    raw_resp = client.chat.completions.with_raw_response.create(
        model=f"llama-3-8b:{tenant_adapter}",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_query},
        ],
        temperature=0.2,
    )
    completion = raw_resp.parse()
    return {
        "answer": completion.choices[0].message.content,
        "replica": raw_resp.headers.get("X-GPU-Platform-Replica-Url"),
        "prefix_hash": raw_resp.headers.get("X-GPU-Platform-Prefix-Hash"),
        "lora_adapter": raw_resp.headers.get("X-GPU-Platform-LoRA-Adapter"),
        "pii_redactions": int(raw_resp.headers.get("X-GPU-Platform-Guardrail-Redactions", "0")),
        "tokens": {
            "prompt": completion.usage.prompt_tokens if completion.usage else 0,
            "completion": completion.usage.completion_tokens if completion.usage else 0,
        },
    }
```

---

## Recipe 3. Headless CI/CD Model Release (Register Artifact → Pre-Warm GPU Nodes → Preview Cost)

Automate model registration and node cache pre-warming from GitHub Actions or GitLab CI with zero browser interaction:

```bash
#!/usr/bin/env bash
set -euo pipefail

export GPU_PLATFORM_URL="https://gpu.your-org.internal"
# CI Secret: scopes = ["artifacts:read", "artifacts:write", "blueprints:read"]
export GPU_PLATFORM_API_KEY="${CI_GPU_API_KEY}"

MODEL_SHA="$(sha256sum model.safetensors | awk '{print $1}')"

# 1) Register with SHA-256 verification (identical hashes are automatically deduplicated)
ART_ID="$(gpuctl artifacts register \
  --kind model \
  --name llm-8b-ft \
  --version "${GITHUB_REF_NAME}" \
  --source-uri "s3://ml-artifacts/llm-8b-ft/${GITHUB_REF_NAME}" \
  --sha256 "${MODEL_SHA}" \
  --size-gib 15.8 | jq -r '.id')"

# 2) Pre-warm inference GPU node caches to eliminate cold-start latency
gpuctl artifacts sync-nodes "${ART_ID}" \
  --node gpu-infer-01 \
  --node gpu-infer-02

# 3) Log estimated daily cost from blueprint catalog
gpuctl blueprints preview vllm-llama3-8b --gpus 1 --hours 24
```

---

## Recipe 4. HMAC-SHA256 Webhook Receiver & Signature Verifier (Python)

Verify authenticity of `budget.warning`, `gpu.xid_evacuation`, `cost.anomaly`, and `gpu.zombie_detected` outbound events:

```python
import hashlib
import hmac
import os
from fastapi import FastAPI, Header, HTTPException, Request

app = FastAPI()
WEBHOOK_SECRET = os.environ["GPU_WEBHOOK_HMAC_SECRET"].encode("utf-8")

@app.post("/hooks/gpu-platform")
async def receive_event(
    request: Request,
    x_gpu_platform_event: str = Header(default=""),
    x_gpu_platform_signature_256: str = Header(default=""),
):
    raw_body = await request.body()
    expected = "sha256=" + hmac.new(WEBHOOK_SECRET, raw_body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(x_gpu_platform_signature_256, expected):
        raise HTTPException(status_code=401, detail="Invalid HMAC signature")

    event = await request.json()
    print(f"[VERIFIED EVENT] topic={x_gpu_platform_event} id={event.get('id')} data={event.get('data')}")
    return {"accepted": True}
```

---

## Recipe 5. Monthly Automated Department Chargeback CSV & SLO Snapshot

```bash
#!/usr/bin/env bash
set -euo pipefail

export GPU_PLATFORM_URL="https://gpu.your-org.internal"
export GPU_PLATFORM_API_KEY="${FINOPS_READONLY_KEY}"   # scope: billing:read, monitoring:read

LAST_MONTH="$(date -d 'last month' +%Y-%m)"
OUT_FILE="chargeback-${LAST_MONTH}.csv"

gpuctl billing report --month "${LAST_MONTH}" --csv > "${OUT_FILE}"
echo "Saved ${OUT_FILE} ($(wc -l < "${OUT_FILE}") lines)"

# Archive monthly API SLO compliance alongside chargeback
gpuctl slo > "slo-${LAST_MONTH}.json"
```
