# 트러블슈팅 & 에러 코드 FAQ

> [English](../guide/troubleshooting.md) · **한국어**

자주 만나는 HTTP 상태 코드, 플랫폼 에러 코드, 그리고 `v4.36.0` 운영 환경(Reconciler, WebSocket 워크스페이스, X.509 인증서 만료, 하드 멀티테넌시) 점검 명령어를 정리했습니다.

---

## 1. 에러 코드별 빠른 해결표

| HTTP | Error Code | 원인 | 즉시 해결 방법 |
|---|---|---|---|
| `401` | `Unauthenticated` | Bearer 토큰 누락, 만료된 OIDC 토큰, 또는 잘못된 형식 | `gpuctl login` 재실행 또는 `export GPU_PLATFORM_API_KEY="gp_sk_..."` 확인 |
| `403` | `Forbidden` | 프로젝트 권한 없음, 비관리자의 운영 API 호출, 또는 `gp_sk_...` 키의 스코프 부족/폐기/만료 | `gpuctl keys list`로 스코프·만료 확인 후 필요한 스코프로 키 재발급 |
| `403` | `IpNotAllowed` | 클라이언트 IP가 운영자 CIDR Allowlist(`GPU_PLATFORM_ADMIN_ALLOWED_CIDRS`) 범위 밖 | 사내 VPN/허용 대역에서 접속하거나 Helm `controlPlane.api.security.adminAllowedCidrs` 갱신. 리버스 프록시 뒤라면 `trustProxyHeaders=true` 확인 |
| `403` | `ImagePolicyViolation` | 허용되지 않은 레지스트리, `:latest` 태그, 또는 `@sha256:...` 미고정 이미지 제출 | `POST /api/v1/security/image-policy/evaluate`로 위반 사유 확인 후 허용 레지스트리의 `@sha256:...` 이미지로 변경 |
| `404` | `Not Found` (`/ui`) | 운영자가 헤드리스 모드(`GPU_PLATFORM_UI_ENABLED=false`)로 배포함 | 정상 동작입니다. `gpuctl` CLI, MCP 또는 REST API를 사용하거나, UI가 필요하면 `controlPlane.api.ui.enabled=true`로 재배포 |
| `409` | `ReservationConflict` | 요청한 시간대·SKU의 GPU 캘린더 예약이 클러스터 잔여 용량 초과 | 응답의 `error.details.available_gpus`와 `overlapping_reservation_ids` 확인 후 `gpuctl calendar availability` 조회 |
| `409` | `ArtifactAlreadyExists` | 동일한 `(kind, name, version)` 아티팩트가 이미 등록됨 | 새 `version` 문자열로 등록하거나 기존 아티팩트 조회(`gpuctl artifacts list`) |
| `429` | `RateLimited` | 전역 토큰 버킷 속도 제한 초과 (`Retry-After` 헤더 참고) | 지수 백오프 재시도 적용. 다중 레플리카 환경이면 `GPU_PLATFORM_RATE_LIMIT_RPM`/`BURST` 및 Redis URL 확인 |
| `503` | `DatabaseUnavailable` | PostgreSQL 연결 풀 타임아웃 또는 일시 장애 | `kubectl -n <ns> get pods`, `GET /health/ready`, `/metrics`의 `gpu_platform_db_scrape_ok` 확인 |

---

## 2. 자주 묻는 질문 (FAQ)

### Q1. API Pod를 재시작했는데 API 키나 캘린더 예약이 사라졌어요.
`gpuctl version`을 실행해 `state_store_backend` 값을 확인하세요.
- `"memory"`로 표시되면 영속 저장소가 아직 초기화되지 않은 것입니다.
- **해결**: PostgreSQL에 `init_platform_extensions(dsn, runtime_roles=[...])`로 `platform_ext.kv_records`를 1회 초기화하거나, `GPU_PLATFORM_STATE_STORE_URL=sqlite:///...`를 마운트된 PVC 경로로 지정하세요. 재기동 후 `state_store_backend`가 `"postgres"` 또는 `"sqlite"`로 표시됩니다.

### Q2. Webhook 알림이 Slack/Discord/PagerDuty로 안 왔어요.
1. `GET /api/v1/ops/alerts/channels` 및 `gpuctl webhooks dlq`로 실패 대기(DLQ) 목록과 `last_error` 메시지를 확인합니다.
2. `/metrics`에서 `gpu_platform_webhook_dlq_pending` 메트릭을 확인합니다.
3. 외부 엔드포인트 복구 후 `POST /api/v1/ops/alerts/test` 또는 `gpuctl webhooks replay <DELIVERY_ID>`로 재전송합니다.

### Q3. 특정 노드가 Gang 배치(`/api/v1/placement/plan`)에 안 뽑혀요.
해당 노드에 활성 **유지보수 창(`MaintenanceWindow`)**, **노드 Cordon/Drain**, 또는 **DCGM XID 자가 치유 격리**가 걸려 있는지 확인하세요.
```bash
gpuctl maintenance list
```
`active_excluded_nodes`에 포함된 노드는 유지보수 또는 XID 복구가 끝날 때까지 신규 배치에서 자동 제외됩니다.

### Q4. `/metrics`가 `401`을 반환해요.
운영자가 `GPU_PLATFORM_METRICS_TOKEN`을 활성화한 상태입니다. Prometheus `ServiceMonitor` 또는 `curl` 요청에 `Authorization: Bearer <METRICS_TOKEN>` 헤더를 포함하세요.

### Q5. 자율 리컨사일러(Autonomous Reconciler)가 실행 중인지 어떻게 확인하나요?
`GET /api/v1/ops/reconciler/status`를 호출해 `daemon_running: true`와 `tick_count` 증가를 확인하세요. FastAPI `lifespan`에 내장되어 기동 시 자동 시작되며, 기본 주기는 `GPU_PLATFORM_RECONCILER_INTERVAL_SEC=60`입니다.

### Q6. 워크스페이스 Jupyter/VS Code WebSocket 터미널이 끊기거나 연결되지 않아요.
1. Control Plane 이미지에 `websockets` 패키지가 포함되어 있는지 확인하세요(`deploy/prod/Dockerfile.prod`에 기본 포함).
2. 리버스 프록시(Nginx/Ingress) 앞단이라면 `Upgrade`와 `Connection: upgrade` 헤더가 전달되는지 확인하고, 브라우저에서 `POST /api/v1/workspaces/live/{ws_id}/session-cookie`로 `HttpOnly` 세션 쿠키가 발급되었는지 확인하세요.
