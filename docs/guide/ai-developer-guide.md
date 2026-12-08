# AI 앱 개발자 가이드 (AI Developer Guide)

이 가이드는 백엔드·AI 애플리케이션 개발자가 **최소 권한 Scoped API Key(`gp_sk_...`)**를 발급받아, 기존 **OpenAI SDK 코드에서 단 2줄만 바꿔** 사내 vLLM/SGLang 모델·LoRA 어댑터·PII 가드레일을 안전하게 호출하는 방법을 설명합니다.

---

## 1. 최소 권한 Scoped API Key 발급 및 회전

개인 OIDC 토큰을 애플리케이션 서버에 넣지 마세요. 필요한 스코프만 담은 서비스 전용 API 키를 발급합니다.

```bash
# 추론 전용(inference:only) 30일 만료 키 생성 (원문 키는 생성 시 1회만 표시, 서버에는 SHA-256 해시만 저장)
gpuctl keys create \
  --name "customer-support-bot" \
  --scope inference:only \
  --ttl-days 30
```

응답 예시:
```json
{
  "id": "4c2f9c0a-...",
  "name": "customer-support-bot",
  "prefix": "gp_sk_9a31e7c0",
  "scopes": ["inference:only"],
  "expires_at": "2027-01-07T05:00:00+00:00",
  "api_key": "gp_sk_9a31e7c0..."
}
```

### 무중단 키 회전 및 즉시 폐기
```bash
# 목록 조회 (평문 키는 절대 재노출되지 않음)
gpuctl --output table keys list

# 1-Step 키 회전 (기존 키 즉시 폐기 + 동일 스코프 신규 키 발급)
gpuctl keys rotate <KEY_ID>

# 유출 의심 시 즉시 폐기 (모든 API/OpenAI 호출 즉시 401/403 차단)
gpuctl keys revoke <KEY_ID>
```

---

## 2. OpenAI SDK 연동 (Python / TypeScript)

### Python (`openai` 공식 패키지)
```python
from openai import OpenAI

client = OpenAI(
    base_url="https://gpu.example.internal/v1",
    api_key="gp_sk_9a31e7c0...",
)

# 1) 사용 가능한 모델 목록 조회
models = client.models.list()
print([m.id for m in models.data])

# 2) 채팅 완성 (스트리밍 지원)
stream = client.chat.completions.create(
    model="llama-3-8b",
    messages=[
        {"role": "system", "content": "당신은 사내 기술 문서 도우미입니다."},
        {"role": "user", "content": "Kubernetes DRA의 장점을 3줄로 요약해줘."},
    ],
    stream=True,
)
for chunk in stream:
    if chunk.choices and chunk.choices[0].delta.content:
        print(chunk.choices[0].delta.content, end="", flush=True)

# 3) 임베딩 생성
emb = client.embeddings.create(
    model="bge-m3",
    input=["Kube GPU Cloud 오픈소스 플랫폼"],
)
print(len(emb.data[0].embedding))
```

### Node.js / TypeScript
```ts
import OpenAI from "openai";

const client = new OpenAI({
  baseURL: "https://gpu.example.internal/v1",
  apiKey: process.env.GPU_PLATFORM_API_KEY,
});

const completion = await client.chat.completions.create({
  model: "llama-3-8b",
  messages: [{ role: "user", content: "Hello from TypeScript!" }],
});
console.log(completion.choices[0].message.content);
```

---

## 3. 멀티테넌트 LoRA & Prefix-Cache KV 라우팅

하나의 베이스 모델 GPU 위에서 여러 팀의 파인튜닝 어댑터를 `base-model:adapter-name` 문법으로 바로 호출할 수 있습니다.

```python
resp = client.chat.completions.create(
    model="llama-3-8b:legal-ko-v2",  # 베이스 모델 + LoRA 어댑터
    messages=[
        {"role": "system", "content": "긴 사내 계약서 컨텍스트..."},
        {"role": "user", "content": "제12조 위약금 조항을 설명해줘."},
    ],
)
```

게이트웨이는 다음을 자동으로 수행하고 응답 헤더로 알려줍니다:
- **Prefix-Cache 인지 Rendezvous 해싱**: 동일한 시스템+첫 질문 프리픽스를 항상 같은 vLLM/SGLang 레플리카로 라우팅해 KV-Cache 히트율과 TTFT(첫 토큰 지연)를 극대화합니다 (`X-GPU-Platform-Replica-Url`, `X-GPU-Platform-Prefix-Hash`).
- **서킷 브레이커 페일오버**: 특정 레플리카가 오류를 반환하면 즉시 정상 레플리카로 자동 전환합니다.
- **LoRA 과금·귀속 분리**: 어댑터별 추가 요율과 토큰 사용량이 독립 집계됩니다 (`X-GPU-Platform-LoRA-Adapter`).
- **Scale-to-Zero 자동 기동**: 유휴 축소(0 레플리카) 상태의 모델도 요청이 들어오면 자동 기동 후 응답합니다.

---

## 4. 내장 PII / 시크릿 가드레일

앱 사용자가 프롬프트에 실수로 **AWS Access Key, API 키(`sk-...`), PEM 개인키, JWT, 이메일, 주민등록번호, 전화번호**를 입력해도 업스트림 LLM에 전송되기 전에 자동 보호합니다.

| 모드 (`GPU_PLATFORM_PII_GUARDRAIL_MODE`) | 동작 | 응답 헤더 / 메트릭 |
|---|---|---|
| `redact` *(기본값)* | 민감 패턴을 `[REDACTED:<TYPE>]`로 마스킹 후 안전 전달 | `X-GPU-Platform-Guardrail-Redactions: <건수>` |
| `block` | 민감 정보 포함 요청을 즉시 `400 GuardrailBlocked`로 차단 | `gpu_platform_guardrail_redactions_total` 증가 |
| `off` | 검사 비활성화 | - |

---

## 5. 스코프(Scope) 설계 가이드

| 용도 | 권장 스코프 조합 |
|---|---|
| 챗봇 · RAG 추론 앱 | `inference:only` |
| CI/CD 모델 등록 & 캐시 워밍 파이프라인 | `artifacts:read`, `artifacts:write` |
| FinOps / 모니터링 대시보드 연동 | `billing:read`, `monitoring:read`, `telemetry:read` |
| 자동화 학습 제출 에이전트 | `blueprints:read`, `calendar:book`, `workloads:submit`, `telemetry:write` |
