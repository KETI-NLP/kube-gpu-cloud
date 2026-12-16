# AI App Developer Guide

> **English** · [한국어](../ko/ai-developer-guide.md)

This guide shows backend and AI application engineers how to issue **least-privilege Scoped API Keys (`gp_sk_...`)** and call internal vLLM/SGLang models, multi-tenant LoRA adapters, and built-in PII guardrails by changing **just 2 lines** in standard OpenAI SDK code.

---

## 1. Issue, Rotate & Revoke Scoped API Keys

Never embed personal OIDC tokens in application servers. Issue dedicated service keys with narrow scopes and finite TTLs:

```bash
# Create an inference-only key valid for 30 days
# (Plaintext key is shown once; only its SHA-256 hash is persisted)
gpuctl keys create \
  --name "customer-support-bot" \
  --scope inference:only \
  --ttl-days 30
```

Example response:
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

### Zero-Downtime Rotation & Immediate Revocation
```bash
# List keys (plaintext secrets are never returned again)
gpuctl --output table keys list

# 1-step rotation (immediately revokes the old key and issues a replacement with identical scopes)
gpuctl keys rotate <KEY_ID>

# Immediate revocation on suspected leak (all API/OpenAI calls fail immediately with 401/403)
gpuctl keys revoke <KEY_ID>
```

---

## 2. OpenAI SDK Integration (Python & TypeScript)

### Python (`openai` official SDK)
```python
from openai import OpenAI

client = OpenAI(
    base_url="https://gpu.example.internal/v1",
    api_key="gp_sk_9a31e7c0...",
)

# 1) List available served models
models = client.models.list()
print([m.id for m in models.data])

# 2) Streaming chat completion
stream = client.chat.completions.create(
    model="llama-3-8b",
    messages=[
        {"role": "system", "content": "You are an internal engineering documentation assistant."},
        {"role": "user", "content": "Summarize Kubernetes DRA benefits in 3 bullet points."},
    ],
    stream=True,
)
for chunk in stream:
    if chunk.choices and chunk.choices[0].delta.content:
        print(chunk.choices[0].delta.content, end="", flush=True)

# 3) Embeddings
emb = client.embeddings.create(
    model="bge-m3",
    input=["Kube GPU Cloud enterprise platform"],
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

## 3. Multi-Tenant LoRA & Prefix-Cache KV Routing

Serve dozens of team fine-tuned LoRA adapters on top of a shared base model GPU using the `base-model:adapter-name` syntax:

```python
resp = client.chat.completions.create(
    model="llama-3-8b:legal-v2",  # Base model + team LoRA adapter
    messages=[
        {"role": "system", "content": "Long internal contract context..."},
        {"role": "user", "content": "Explain Section 12 liability limits."},
    ],
)
```

The gateway automatically provides and surfaces headers for:
- **Prefix-Cache-Aware Rendezvous Hashing**: Consistently routes identical system + initial prompt prefixes to the same vLLM/SGLang replica to maximize KV-cache hits and minimize TTFT (`X-GPU-Platform-Replica-Url`, `X-GPU-Platform-Prefix-Hash`).
- **Circuit-Breaker Failover**: Automatically shifts traffic to healthy replicas when an upstream replica degrades.
- **Per-Adapter Billing Attribution**: Tracks LoRA surcharges and token counts independently (`X-GPU-Platform-LoRA-Adapter`).
- **Scale-to-Zero Cold Wake**: Automatically wakes idle 0-replica models upon incoming request.

---

## 4. Built-In PII & Secret Guardrails

Prompts containing accidental **AWS Access Keys, API secrets (`sk-...`), PEM private keys, JWTs, email addresses, national IDs, or phone numbers** are sanitized before leaving your network boundary.

| Mode (`GPU_PLATFORM_PII_GUARDRAIL_MODE`) | Behavior | Response Header / Metric |
|---|---|---|
| `redact` *(default)* | Replaces sensitive matches with `[REDACTED:<TYPE>]` and forwards safely | `X-GPU-Platform-Guardrail-Redactions: <count>` |
| `block` | Rejects matching requests immediately with `400 GuardrailBlocked` | Increments `gpu_platform_guardrail_redactions_total` |
| `off` | Disables prompt inspection | - |

---

## 5. Recommended Scope Combinations

| Use Case | Recommended Scopes |
|---|---|
| Chatbot / RAG inference service | `inference:only` |
| CI/CD model registration & node cache pre-warming | `artifacts:read`, `artifacts:write` |
| FinOps / observability dashboard integration | `billing:read`, `monitoring:read`, `telemetry:read` |
| Automated training submission agent | `blueprints:read`, `calendar:book`, `workloads:submit`, `telemetry:write` |
