# FinOps · 멀티테넌시 · 보안 가이드

> [English](../guide/finops-and-security.md) · **한국어**

조직 관리자, FinOps 담당자, 보안 감사자가 **Kube GPU Cloud `v4.36.0`**의 조직/팀 RBAC, 하드 멀티테넌시 격리, 공정 배분(Fair-Share), 과제별 비용 정산 및 제로 트러스트 보안 기능을 운영하는 방법입니다.

---

## 1. 조직 → 팀 → 프로젝트 멀티테넌시 & 하드 네임스페이스 격리

### OIDC 그룹 자동 매핑
```bash
# 1) 조직 생성
gpuctl orgs create --name "AI-Research-Division" --gpu-quota 64 --budget 50000000

# 2) OIDC 그룹 -> 역할 매핑 (REST API)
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

# 3) 실효 권한 시뮬레이션
gpuctl orgs oidc-resolve --group okta:ml-researchers --group okta:ml-leads
```

### Kubernetes 4종 하드 멀티테넌시 격리 (`v4.36.0`)
팀별 전용 네임스페이스를 원클릭으로 프로비저닝하면 `Namespace` + `NetworkPolicy`(팀 간 트래픽 기본 차단) + `ResourceQuota`(GPU/CPU/메모리 상한) + `LimitRange`(기본 리소스 경계) 4종 번들이 자동 적용됩니다.

```bash
curl -sS -X POST "$GPU_PLATFORM_URL/api/v1/security/tenant-isolation/provision" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"team_id": "nlp-lab", "cluster_id": "local", "gpu_limit": 8, "cpu_limit": "64", "memory_limit": "256Gi"}'
```

---

## 2. 계층적 Fair-Share, 요금표 & 월간 Chargeback

```bash
# 현재 적용 중인 요금표 조회 (야간/주말 30% 할인, 스팟 40% 할인)
gpuctl billing rate-card

# 월간 부서/프로젝트별 정산 리포트 (JSON 또는 Excel/ERP용 CSV)
gpuctl billing report --month 2026-12
gpuctl billing report --month 2026-12 --csv > chargeback-2026-12.csv
```

- **연구 과제(Grant) 정산**: 과제별 GPU/CPU 사용량·비용·장비일지 증빙을 `.xlsx` / `.csv` / `JSON`으로 원클릭 추출할 수 있습니다 (`GET /api/v1/grants/{grant_code}/report`).
- **MIG 적정 크기 어드바이저 (`POST /api/v1/finops/efficiency`)**: SM 사용률과 Peak VRAM이 낮은 워크로드에 `1g.10gb`·`2g.20gb`·`3g.40gb` MIG 다운사이징과 절감액을 계산합니다.
- **2단계 좀비 GPU 자동 회수**: 자율 리컨사일러가 30분 이상 유휴(`util < 2%`) GPU에 1차 경고를 보내고, 60분 이상 지속 시 체크포인트 보존 후 자동 회수합니다.

---

## 3. 제로 트러스트 보안 제어 5종

| 보안 계층 | 제어 방식 | 설정 키 |
|---|---|---|
| **운영자 네트워크 격리** | 운영자 경로(`/api/v1/ops/*`, `/audit/export`, `/credit/grant` 등)에 IPv4/IPv6 CIDR Allowlist 강제 (`403 IpNotAllowed`) | `GPU_PLATFORM_ADMIN_ALLOWED_CIDRS` |
| **컨테이너 공급망 게이트** | 허용 레지스트리 화이트리스트, `:latest` 차단, `@sha256:...` 불변 다이제스트 강제 | `GPU_PLATFORM_ENFORCE_IMAGE_POLICY=true` |
| **LLM PII/시크릿 가드레일** | AWS 키·`sk-...`·PEM·JWT·이메일·주민번호·전화번호 자동 마스킹(`redact`) 또는 차단(`block`) | `GPU_PLATFORM_PII_GUARDRAIL_MODE` |
| **최소 권한 API 키 & 암호화 금고** | `gp_sk_...` SHA-256 해시 저장 + Fernet/AES-256 kubeconfig·시크릿 암호화 | `GPU_PLATFORM_SECRETS_KEY` |
| **변조 방지 SIEM 감사 체인** | SHA-256 체인(`X-Audit-Chain-Head`) 검증 및 HMAC-SHA256 SIEM 전송 | `GET /api/v1/audit/export?fmt=ndjson` |
