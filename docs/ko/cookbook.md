# 실전 쿡북 (End-to-End Cookbook)

> [English](../guide/cookbook.md) · **한국어**

복사해서 바로 사내 파이프라인·연구 코드에 적용할 수 있는 **5가지 실전 엔드투엔드 레시피**입니다.

---

## 레시피 1. PyTorch 분산 학습 + 실시간 텔레메트리/로그 보고

```python
import os, time, httpx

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

## 레시피 2. 멀티테넌트 RAG 백엔드 (OpenAI SDK + LoRA + PII 가드레일 확인)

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
    }
```

---

## 레시피 3. CI/CD 자동 모델 배포 (아티팩트 등록 → 노드 캐시 워밍 → 비용 검증)

```bash
#!/usr/bin/env bash
set -euo pipefail

export GPU_PLATFORM_URL="https://gpu.your-org.internal"
export GPU_PLATFORM_API_KEY="${CI_GPU_API_KEY}"

MODEL_SHA="$(sha256sum model.safetensors | awk '{print $1}')"

ART_ID="$(gpuctl artifacts register \
  --kind model \
  --name ko-llm-8b \
  --version "${GITHUB_REF_NAME}" \
  --source-uri "s3://ml-artifacts/ko-llm-8b/${GITHUB_REF_NAME}" \
  --sha256 "${MODEL_SHA}" \
  --size-gib 15.8 | jq -r '.id')"

gpuctl artifacts sync-nodes "${ART_ID}" --node gpu-infer-01 --node gpu-infer-02
gpuctl blueprints preview vllm-llama3-8b --gpus 1 --hours 24
```

---

## 레시피 4. HMAC-SHA256 Webhook 수신 & 서명 검증 서버 (Python)

```python
import hashlib, hmac, os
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
    print(f"[VERIFIED EVENT] topic={x_gpu_platform_event} id={event.get('id')}")
    return {"accepted": True}
```

---

## 레시피 5. 매월 1일 부서별 Chargeback CSV 자동 정산 리포트

```bash
#!/usr/bin/env bash
set -euo pipefail

export GPU_PLATFORM_URL="https://gpu.your-org.internal"
export GPU_PLATFORM_API_KEY="${FINOPS_READONLY_KEY}"

LAST_MONTH="$(date -d 'last month' +%Y-%m)"
gpuctl billing report --month "${LAST_MONTH}" --csv > "chargeback-${LAST_MONTH}.csv"
gpuctl slo > "slo-${LAST_MONTH}.json"
```
