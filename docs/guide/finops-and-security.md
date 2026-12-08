# FinOps · 멀티테넌시 · 보안 가이드

이 문서는 조직 관리자, FinOps 담당자, 보안 감사자가 **Kube GPU Cloud**의 조직/팀 RBAC, 공정 배분(Fair-Share), 비용 정산 및 제로 트러스트 보안 기능을 운영하는 방법을 설명합니다.

---

## 1. 조직 → 팀 → 프로젝트 멀티테넌시 & OIDC 그룹 자동 매핑

사용자가 늘어날 때마다 수동으로 권한을 부여하지 말고, 사내 IdP(Okta, Keycloak, Google Workspace)의 `groups` 클레임을 조직·팀 역할에 한 번만 매핑하세요.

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

# 3) 특정 사용자의 OIDC 그룹 목록이 어떤 실효 권한으로 해석되는지 즉시 시뮬레이션
gpuctl orgs oidc-resolve --group okta:ml-researchers --group okta:ml-leads
```

역할 우선순위: `org_admin` > `team_lead` > `researcher` > `viewer`.

---

## 2. 계층적 Fair-Share, 요금표 & 월간 Chargeback

### GPU SKU · 오프피크 · 스팟 · MIG 차등 요금표
```bash
# 현재 적용 중인 요금표 조회 (야간/주말 30% 할인, 스팟 40% 할인)
gpuctl billing rate-card

# 월간 부서/프로젝트별 정산 리포트 (JSON 또는 Excel/ERP용 CSV)
gpuctl billing report --month 2026-12
gpuctl billing report --month 2026-12 --csv > chargeback-2026-12.csv
```

### GPU 낭비 진단(Right-Sizing) & 비용 급증/좀비 GPU 서킷 브레이커
1. **MIG 적정 크기 어드바이저 (`POST /api/v1/finops/efficiency`)**: SM 사용률과 Peak VRAM이 낮은 워크로드를 자동으로 탐지해 `1g.10gb`·`2g.20gb`·`3g.40gb` MIG 다운사이징과 월간 절감 마이크로크레딧을 계산합니다.
2. **비용 급증 & 좀비 GPU 탐지 (`gpuctl telemetry anomalies`)**:
   ```bash
   gpuctl telemetry anomalies --baseline 50000
   ```
   - 시간당 소진액이 기준치의 `2.5x` 이상 급증하면 `CostSpikeAnomaly` + `cost.anomaly` Webhook 발송.
   - GPU 사용률이 `2%` 미만으로 30분 이상 방치되면 `ZombieGpuCircuitBreaker` + `gpu.zombie_detected` Webhook 발송 및 스냅샷·일시정지 권고.

---

## 3. 제로 트러스트 보안 제어 5종

| 보안 계층 | 제어 방식 | 설정 키 |
|---|---|---|
| **운영자 네트워크 격리** | 운영자 경로(`/api/v1/ops/*`, `/audit/export`, `/autopilot/*`, `/credit/grant` 등)에 IPv4/IPv6 CIDR Allowlist 전역 강제 (`403 IpNotAllowed`) | `GPU_PLATFORM_ADMIN_ALLOWED_CIDRS` |
| **컨테이너 공급망 게이트** | 허용 레지스트리 화이트리스트, `:latest` 차단, `@sha256:...` 불변 다이제스트 강제 (`403 ImagePolicyViolation`) | `GPU_PLATFORM_ENFORCE_IMAGE_POLICY=true`, `GPU_PLATFORM_ALLOWED_REGISTRIES` |
| **LLM PII/시크릿 가드레일** | AWS 키·`sk-...`·PEM·JWT·이메일·주민번호·전화번호 자동 마스킹(`redact`) 또는 차단(`block`) | `GPU_PLATFORM_PII_GUARDRAIL_MODE` |
| **최소 권한 API 키** | `gp_sk_...` 원문 1회 발급, SHA-256 해시만 영속 저장, 스코프·프로젝트·TTL 제한, 1-step 회전/폐기 | `gpuctl keys create/rotate/revoke` |
| **변조 방지 SIEM 감사 체인** | 모든 감사 레코드에 이전 해시를 연결한 SHA-256 체인(`X-Audit-Chain-Head`) 생성·검증 및 HMAC-SHA256 SIEM 전송 | `GET /api/v1/audit/export?fmt=ndjson` |

### 감사 해시체인 무결성 검증 예시
```bash
curl -sS -D - "$GPU_PLATFORM_URL/api/v1/audit/export?fmt=ndjson&limit=200" \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```
응답 헤더의 `X-Audit-Chain-Head`가 마지막 레코드의 `event_sha256`과 일치하면 중간 누락·변조가 없음을 암호학적으로 검증할 수 있습니다.
