# `gpuctl` CLI 전체 레퍼런스

`gpuctl` (또는 `gpu-platform`)는 브라우저 UI 없이도 Kube GPU Cloud의 모든 기능을 제어할 수 있는 공식 CLI입니다.

---

## 1. 전역 옵션 (Global Options)

| 옵션 | 환경 변수 | 기본값 | 설명 |
|---|---|---|---|
| `--url <URL>` | `GPU_PLATFORM_URL` | `http://127.0.0.1:8000` | Control Plane API 엔드포인트 |
| `--api-key <KEY>` | `GPU_PLATFORM_API_KEY` | *(없음)* | 헤드리스 `gp_sk_...` Scoped API Key (최우선 적용) |
| `--token-file <PATH>` | `GPU_PLATFORM_TOKEN_FILE` | `.local/alice.token` | Bearer OIDC 토큰 파일 경로 |
| `--credential-context <PATH>` | `GPU_PLATFORM_CREDENTIAL_CONTEXT` | *(없음)* | OIDC 자격 컨텍스트 파일 |
| `--output <json\|table>` | - | `json` | 출력 형식 (`json` 스크립트용 / `table` 사람 가독성용) |
| `--ca-file <PATH>` | - | *(없음)* | 사설 CA 인증서 파일 |
| `--ca-sha256 <HEX>` | - | *(없음)* | 고정(Pinned) TLS CA SHA-256 지문 |
| `--connect-address <IP:PORT>` | - | *(없음)* | URL Host/SNI를 유지한 루프백 TCP 연결 |

---

## 2. 인증 & 상태 진단

```bash
# OIDC Device Code 또는 브라우저 PKCE 로그인 (0600 토큰 파일 저장)
gpuctl login --issuer <OIDC_URL> --client-id <CLIENT_ID> --flow device|pkce

# 서버 버전, 동작 모드(full/headless), 영속 백엔드(postgres/sqlite/memory), 기능 목록
gpuctl version

# 실시간 API 가용성 SLO · P95 지연 · 에러 버짓
gpuctl slo

# 현재 인증된 사용자 및 권한 확인
gpuctl whoami
```

---

## 3. Scoped API Keys (`gpuctl keys`)

```bash
gpuctl keys list
gpuctl keys create --name <NAME> --scope inference:only --scope blueprints:read --ttl-days 30
gpuctl keys rotate <KEY_ID>
gpuctl keys revoke <KEY_ID>
```

---

## 4. 워크스페이스 & 블루프린트 (`gpuctl workspaces`, `gpuctl blueprints`)

```bash
# 원클릭 GPU 워크스페이스
gpuctl workspaces list [--project-id <PROJECT_UUID>]
gpuctl workspaces create --project-id <PROJECT_UUID> --ide jupyterlab|vscode --gpus 1 --idle-timeout-minutes 30
gpuctl workspaces stop <WORKSPACE_ID>

# 검증된 워크로드 블루프린트 앱스토어
gpuctl blueprints list
gpuctl blueprints preview <BLUEPRINT_ID> [--gpus 2] [--hours 4] [--gpu-sku NVIDIA-H100-80GB]
```

---

## 5. GPU 캘린더 예약 (`gpuctl calendar`)

```bash
gpuctl calendar list [--all]
gpuctl calendar availability --gpu-sku NVIDIA-H100-80GB --start-at <ISO8601> --end-at <ISO8601>
gpuctl calendar book --title <TITLE> --gpu-sku NVIDIA-H100-80GB --gpus 4 --start-at <ISO8601> --end-at <ISO8601>
gpuctl calendar cancel <RESERVATION_ID>
```

---

## 6. 공유 모델·데이터셋 레지스트리 (`gpuctl artifacts`)

```bash
gpuctl artifacts list [--kind model|dataset] [--tag <TAG>]
gpuctl artifacts register --kind model --name <NAME> --version <VER> --source-uri hf://... --sha256 <64HEX> --size-gib 15.2
gpuctl artifacts sync-nodes <ARTIFACT_ID> --node <NODE_1> --node <NODE_2>
```

---

## 7. 텔레메트리 · 로그 · 이상 탐지 (`gpuctl telemetry`)

```bash
gpuctl telemetry show <WORKLOAD_ID>
gpuctl telemetry logs <WORKLOAD_ID> --tail 100
gpuctl telemetry anomalies [--baseline 50000]
```

---

## 8. 과금 · 조직 · 운영 (`gpuctl billing`, `orgs`, `webhooks`, `maintenance`, `cluster`)

```bash
# 요금표 및 월간 Chargeback 리포트
gpuctl billing rate-card
gpuctl billing report [--month YYYY-MM] [--csv]

# 조직 및 OIDC 그룹 권한 해석
gpuctl orgs list
gpuctl orgs create --name <ORG_NAME> --gpu-quota 32 --budget 50000000
gpuctl orgs oidc-resolve --group okta:ml-leads --group okta:ml-researchers

# Webhook & Dead-Letter Queue (DLQ)
gpuctl webhooks list
gpuctl webhooks create --url <HTTPS_URL> --topic budget.warning --topic cost.anomaly --hmac-secret <SECRET>
gpuctl webhooks delete <SUB_ID>
gpuctl webhooks dlq [--all]
gpuctl webhooks replay <DELIVERY_ID>

# 유지보수 창
gpuctl maintenance list
gpuctl maintenance schedule --node <NODE> --start-at <ISO8601> --end-at <ISO8601> --reason "driver-upgrade"

# 멀티클러스터 사전 진단 · 부트스트랩 · 플릿 집계
gpuctl cluster preflight --kubeconfig <KC> --write-values cluster-values.json
gpuctl cluster bootstrap --kubeconfig <KC> --namespace gpu-platform --apply
gpuctl --output table cluster fleet --target <KC1>::<CTX1> --target <KC2>::<CTX2>
```

---

## 9. 코어 워크로드 · 서빙 · 크레딧 · 접근 리스

```bash
gpuctl workload submit / list / show / cancel
gpuctl serving ...            # LeaderWorkerSet 서빙 배포·정산·DRA 증명
gpuctl credit grant / entries # 크레딧 부여 및 원장 조회
gpuctl quota show / update    # 프로젝트 쿼터 관리
gpuctl access lease ...       # 단기 범위 한정 클러스터 접근 리스(AccessLease)
```
