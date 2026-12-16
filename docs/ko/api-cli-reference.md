# API · CLI · 환경 변수 레퍼런스 (`v4.36.0`)

> **언어 선택**: [English](../reference/api-reference.md) · **한국어**

모든 인증 API는 `Authorization: Bearer <access_token_또는_gp_sk_키>` 헤더를 사용하며, 실시간 OpenAPI 문서는 `GET /api/v1/extensions/docs`에서 확인할 수 있습니다.

---

## 주요 REST · WebSocket · MCP 엔드포인트

| 영역 | 주요 엔드포인트 |
|---|---|
| **클러스터 · 토폴로지 · 인증서** | `GET/POST /api/v1/clusters`, `GET /api/v1/clusters/cert-expiry`, `GET /api/v1/monitor/cluster/topology`, `/services`, `/storage` |
| **스마트 할당 · 스케줄러 · 분산 학습** | `POST /api/v1/allocator/match`, `/allocate`, `POST /api/v1/scheduler/jobs`, `POST /api/v1/scheduler/metrics/compare`, `POST /api/v1/distributed/jobs`, `/failover` |
| **Live Workspace (HTTP + WS)** | `POST /api/v1/workspaces/live`, `POST /session-cookie`, `GET /open[/rest]`, `WS /open[/rest]` |
| **스토리지 · 청크 업로드 · 레지스트리** | `GET/POST/DELETE /api/v1/volumes`, `/files`, `/uploads/init`, `/chunk`, `/complete`, `/presigned-url`, `/api/v1/registries` |
| **노드 태그 · 장비일지 · 연구 과제** | `PUT /api/v1/clusters/{cid}/nodes/{node}/governance`, `GET/PUT /api/v1/equipment-logs/defaults`, `GET /api/v1/equipment-logs/export?fmt=xlsx`, `GET/POST /api/v1/grants`, `GET /api/v1/grants/{code}/report?fmt=xlsx` |
| **자율 운영 · XID · 멀티테넌시 *(Admin)*** | `GET /api/v1/admin/inbox`, `POST /api/v1/clusters/{cid}/nodes/{node}/maintenance`, `GET/POST /api/v1/ops/reconciler/*`, `/alert-channels*`, `/xid-events`, `POST /api/v1/teams/{id}/k8s-isolation`, `GET /api/v1/ops/backup/snapshot` |
| **OpenAI & MCP** | `POST /v1/chat/completions`, `GET /v1/models`, `GET /mcp/info`, `POST /mcp` (82개 도구) |

---

## 주요 환경 변수 (`deploy/prod/start_prod.py`)

| 변수명 | 기본값 | 설명 |
|---|---|---|
| `GPU_PLATFORM_DATABASE_URL` | *(필수)* | PostgreSQL 16 접속 DSN |
| `GPU_PLATFORM_PORT` | `8000` | Control Plane HTTP/HTTPS 포트 |
| `GPU_PLATFORM_UI_ENABLED` | `true` | `false` 설정 시 `/ui` 비활성화(헤드리스 모드) |
| `GPU_PLATFORM_RECONCILER_ENABLED` | `true` | 상시 백그라운드 Reconciler 데몬 활성화 여부 |
| `GPU_PLATFORM_RECONCILER_INTERVAL_SEC` | `60` | Reconciler 자동 실행 주기(초) |
| `GPU_PLATFORM_VAULT_MASTER_KEY` | *(자동 생성)* | kubeconfig 및 Secrets Vault 암호화 마스터 키 |
| `GPU_PLATFORM_TLS_CERTFILE` / `KEYFILE` | *(선택)* | 네이티브 HTTPS 종단용 TLS 인증서·개인키 경로 |

전체 상세 CLI 옵션은 영문 [CLI Reference](../reference/cli-reference.md) 및 [Configuration Reference](../reference/configuration.md)를 참고하세요.
