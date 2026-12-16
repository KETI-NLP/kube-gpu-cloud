# 무인 자율 운영 · 알림 · 관리자 운영 안정성

> **언어 선택**: [English](../guide/autonomous-ops.md) · **한국어**

관리자 전용 **모니터링 → 경보 · 운영 (`Alerts & Ops`)** 화면에서 24/7 무인 운영 및 장애 대응 기능을 제어합니다.

---

## 1. 상시 백그라운드 Reconciler 데몬

FastAPI `lifespan`에 직결된 `AutonomousReconcilerLoop`가 기본 **60초 주기**로 아래 4가지 루프를 자동 실행합니다 (`GET /api/v1/ops/reconciler/status`, `POST /api/v1/ops/reconciler/tick`):
1. **2단계 좀비 GPU 자동 회수기**: SM 사용률이 `5%` 이하인 유휴 GPU에 대해 1단계(30분 경고) → 2단계(60분 자동 체크포인트 + GPU 회수 + 장비일지 마감). `keep-alive`·`interactive-debug` 태그 작업은 회수 예외.
2. **만료 볼륨 TTL GC**: TTL이 지난 미사용 볼륨 자동 정리.
3. **Kubeconfig X.509 인증서 만료 모니터**: 등록된 모든 클러스터 클라이언트 인증서를 파싱(`GET /api/v1/clusters/cert-expiry`)하여 **D-30(경고)** / **D-7(위험)** 알림 발송.
4. **K8s Job 완료 동기화 & 장비일지 자동 마감**.

---

## 2. 외부 알림 채널 (Slack · Discord · HMAC 서명 Webhook)

`/api/v1/ops/alert-channels*`를 통해 Slack Block Kit, Discord Embed, 범용 Webhook을 등록할 수 있으며 `signing_secret` 설정 시 `X-GPU-Platform-Signature: sha256=...` 서명과 재시도, 전송 감사 로그를 제공합니다.

---

## 3. 통합 Admin 승인 인박스 & 노드 유지보수

- **통합 승인 인박스** (`GET /api/v1/admin/inbox`, `POST /api/v1/admin/inbox/{kind}/{id}/decide`): 4-Eyes 승인 대기 Job · GPU 쿼터 증설 요청 · 팀 크레딧 충전 요청을 한 화면에서 원클릭 승인/거절.
- **노드 유지보수** (`POST /api/v1/clusters/{cid}/nodes/{node}/maintenance`):
  - `cordon`: K8s 노드 `spec.unschedulable=true` 패치
  - `safe_drain`: Cordon + 실행 중 Job 체크포인트 대피(`PausedByPreemption`) + 미완료 장비일지 자동 마감
  - `uncordon`: 스케줄링 복귀

---

## 4. 서명된 DR 논리 백업 스냅샷

`GET /api/v1/ops/backup/snapshot`으로 팀·가드레일·노드 태그·장비일지·연구 과제·알림 채널 설정을 시크릿 마스킹(`[REDACTED]`) + SHA-256 무결성 해시와 함께 JSON으로 내보냅니다.
