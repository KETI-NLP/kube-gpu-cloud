# FinOps, Multi-Tenancy & Zero-Trust Security Guide

> **English** · [한국어](../ko/finops-and-security.md)

This guide explains how org admins, FinOps leads, and security auditors operate **Kube GPU Cloud `v4.36.0`** multi-tenancy, Hard Kubernetes Namespace Isolation, Fair-Share billing, Research Grant chargeback, and zero-trust controls.

---

## 1. Org → Team → Project Multi-Tenancy & Hard Isolation

### OIDC Group-to-Role Auto-Mapping
Avoid manual per-user permission grants by mapping IdP (`Okta`, `Keycloak`, `Google Workspace`) `groups` claims once:

```bash
# 1) Create an organization with GPU quota and budget
gpuctl orgs create --name "AI-Research-Division" --gpu-quota 64 --budget 50000000

# 2) Map an OIDC group to a platform role
curl -sS -X POST "$GPU_PLATFORM_URL/api/v1/orgs/oidc-mappings" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "oidc_group": "okta:ml-leads",
    "role": "team_lead",
    "org_id": "<ORG_ID>",
    "team_id": "<TEAM_ID>",
    "project_ids": ["<PROJECT_UUID>"]
  }'

# 3) Simulate effective permissions for a user's OIDC groups
gpuctl orgs oidc-resolve --group okta:ml-researchers --group okta:ml-leads
```

Role precedence: `org_admin` > `team_lead` > `researcher` > `viewer`.

### Hard Multi-Tenancy 4-Object K8s Isolation Bundle (`v4.36.0`)
Provision hard tenant isolation per team with a single API call or UI action. The platform generates and applies a 4-object bundle — `Namespace` + default-deny cross-tenant `NetworkPolicy` + `ResourceQuota` (GPU/CPU/RAM hard cap) + `LimitRange`:

```bash
curl -sS -X POST "$GPU_PLATFORM_URL/api/v1/security/tenant-isolation/provision" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"team_id": "nlp-lab", "cluster_id": "local", "gpu_limit": 8, "cpu_limit": "64", "memory_limit": "256Gi"}'
```

---

## 2. Hierarchical Fair-Share, Rate Cards & Monthly Chargeback

### SKU, Off-Peak, Spot & MIG Rate Cards
```bash
# Inspect active rate card (30% off-peak night/weekend discount, 40% spot discount)
gpuctl billing rate-card

# Generate monthly department/project chargeback (JSON or ERP-ready CSV)
gpuctl billing report --month 2026-12
gpuctl billing report --month 2026-12 --csv > chargeback-2026-12.csv
```

- **Research Grant (`과제`) Exports**: Export grant-linked GPU/CPU usage, costs, and verified equipment logs as `.xlsx`, `.csv`, or `JSON` via `GET /api/v1/grants/{grant_code}/report`.
- **MIG Right-Sizing Advisor (`POST /api/v1/finops/efficiency`)**: Flags workloads with low SM utilization and peak VRAM, recommending `1g.10gb`, `2g.20gb`, or `3g.40gb` MIG slices and projected monthly savings.
- **2-Stage Zombie GPU Auto-Reaper & Cost-Spike Circuit Breaker**:
  ```bash
  gpuctl telemetry anomalies --baseline 50000
  ```
  - Hourly burn exceeding `2.5×` baseline triggers `CostSpikeAnomaly` + `cost.anomaly` webhook.
  - GPUs idle (`util < 2%`) for 30+ minutes trigger a Stage-1 warning alert; at 60+ minutes, the Autonomous Reconciler safely checkpoints and reclaims the GPU automatically.

---

## 3. Five Zero-Trust Security Controls

| Security Layer | Enforcement Mechanism | Configuration Key |
|---|---|---|
| **Operator Network Isolation** | Global IPv4/IPv6 CIDR allowlist on operator paths (`/api/v1/ops/*`, `/audit/export`, `/credit/grant`) returning `403 IpNotAllowed` | `GPU_PLATFORM_ADMIN_ALLOWED_CIDRS` |
| **Container Supply-Chain Gate** | Enforces allowed registry prefixes, blocks `:latest`, requires immutable `@sha256:...` digests (`403 ImagePolicyViolation`) | `GPU_PLATFORM_ENFORCE_IMAGE_POLICY=true`, `GPU_PLATFORM_ALLOWED_REGISTRIES` |
| **LLM PII & Secret Guardrails** | Automatically `redact`s or `block`s AWS keys, `sk-...`, PEM private keys, JWTs, emails, national IDs, and phone numbers | `GPU_PLATFORM_PII_GUARDRAIL_MODE` |
| **Scoped API Keys & Encrypted Vault** | `gp_sk_...` SHA-256 hash-only persistence + Fernet/AES-256 encryption for stored kubeconfigs and secrets | `GPU_PLATFORM_SECRETS_KEY` |
| **Tamper-Evident SIEM Hash Chain** | SHA-256 chained audit records (`X-Audit-Chain-Head`) + HMAC-SHA256 SIEM delivery | `GET /api/v1/audit/export?fmt=ndjson` |

### Verifying Audit Hash-Chain Integrity
```bash
curl -sS -D - "$GPU_PLATFORM_URL/api/v1/audit/export?fmt=ndjson&limit=200" \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```
Matching the `X-Audit-Chain-Head` response header against the final record's `event_sha256` cryptographically proves zero omissions or tampering.
