# v0.18 — 실제 학습 Pod 보고·독립 수집·재전송 계약

2026-09-17. G-03b를 SDK hook → Pod 신원 → 수집기 → 내구 전송 → API/CLI·ETA → 장애/회계 대조까지 연결한다. [v0.17 계약](group-recovery-reporting-contract.md)의 로컬 합성 보고와 구분하며 범용 학습·보고 강제·checkpoint는 다음 범위다.

## 실행과 모듈 경계

`ddp-smoke` template UUID는 기존 `22222222-2222-4222-8222-222222222226`, version **2**다. pool·두 rank·각 GPU1/CPU2000m/RAM4Gi·최대60초·고정 CUDA3 step은 기존 DDP 계약을 따른다. version1의 command/manifest/hash는 그대로다. 신규 `ddp_reporting.py`가 표준 라이브러리 SDK `wire.py`를 포함한 명령을 생성한다. SDK source를 바꾸면 새 template version으로 분리해야 한다. manifest/profile은 독립 group recovery의 재구성·검증에도 포함된다.

현재 제어 API는 개발 호스트 loopback 전용이다. 학습 Pod는 외부 API로 접속하지 않고, stdout의 `GPU_PLATFORM_REPORT_V1 ` frame에 실제 진행률을 쓴다. Pod별 Downward API UID 외 credential/서비스 계정 token은 주입하지 않는다. 수집기는 고정 CA·namespace UID·두 node UID를 검증한 Kubernetes HTTPS 로그 API를 사용한다. Pod UID·Job owner UID·rank/attempt label·실행 명세를 로그 조회 전후 확인한다. 로그 회전/상실에 대한 무손실 보장은 하지 않는다.

`gpu-platform-pod-reports`는 실행 agent와 **별도 OS 프로세스 및 SQLite**다. 실행 journal을 읽기 전용으로 참조하고 실행 writer lock·stop queue를 점유하지 않는다. Kubernetes 접근에는 제한된 실행 SA를 사용하며 수집 경로의 연산은 GET/log와 신원 확인뿐이다. SA 자체의 쓰기 권한까지 별도 제거한 전용 collector 신원은 다음 운영 확장이다. recovery-observer와는 역할·credential을 섞지 않는다.

신규 DDP agent identity/등록은 `report_profile=pod-log-v1`을 광고한다. 이 기능 없는 기존 agent에는 v2를 승인하지 않는다. 기존 identity 파일은 자동 변경하지 않는다. v1은 기존 agent와 계속 호환된다. 중앙 Authorize에 고정 profile을 넣고 group pin에도 보존한다.

## 데이터·API·상태

| 항목 | 계약 |
|---|---|
| producer | attempt/epoch1/rank/Pod UID에서 결정되는 boot UUID 및 producer UUID; rank당1개 |
| frame | profile `ddp-report-v2`, Pod UID, schema1 report; seq1..4, completed0..3, total3, phase_revision1/train/step, aware UTC observed_at |
| source | 기존 `local-spool` / 신규 `kubernetes-pod-log-v1`; 중앙도 신규 source의 고정 step 계약 검사 |
| spool | 외부 frame의 exact body·seq를 저장. ACK 뒤에도 hash를 남겨 같은 seq의 내용 교체 거절 |
| registry | 별도 owner-only SQLite, producer 신원·credential·등록/수집 seq·완료 상태; FULL sync·단일 writer flock |
| collector 상태 | Healthy, LogsUnavailable, InvalidEvidence, CapacityExceeded, Complete |
| 중앙 상태 | `report_collection_status`의 단조 seq·body·received_at. 같은 seq/같은 body는 freshness를 늘리지 않으며 내용 충돌409 |
| 철회 | append-only `report_revocations`; 완료4건 중앙 ACK 후 명시적으로 철회. 반복 철회 효과1회 |

기존 등록·보고·latest/history API에 source/collection을 추가한다. 새 agent 인증 API:

- `POST /api/v1/agents/{agent_id}/report-producers/{producer_id}/collection`: CollectionStatus → producer_id/ack_seq.
- `POST /api/v1/agents/{agent_id}/report-producers/{producer_id}:revoke`: producer_id/revoked.

producer 생성/수집 상태/철회는 소유 agent만 허용한다. 사용자 token과 report token으로 agent control을 호출할 수 없다. 조회는 기존 workload ACL을 적용한다. Complete는 중앙 seq4/completed3/total3 저장 후에만 허용한다. source별 세부 응답은 [OpenAPI](../../api/openapi.json)에 고정한다.

migration015는 agents.report_profile, report_producers.source/not_before, 수집 상태/철회 테이블을 추가한다. **001~014는 변경하지 않는다.** 기존 producer는 local-spool/기존 created_at 시간 하한을 유지한다. 실행 원장·Credit 데이터 형식 변경은 없다.

## 권한·시간·회계

중앙 보고 token은 수집기가 생성해 owner-only registry에 저장하고 digest만 등록한다. token은 해당 producer 보고 endpoint에만 사용한다. 만료는 기존 grant 생성 + remaining + cleanup30초이며 재시작으로 연장되지 않는다. agent 비활성화·epoch 변경·철회·만료는 매 보고 때 재검사한다. 완료 철회 ACK 뒤 registry token을 NULL로 지운다. 이는 논리적 credential 제거이며 저장 장치의 포렌식 삭제 보장은 아니다.

단절 중 먼저 발생한 Pod 보고를 수신하기 위해 source의 observed_at 하한은 grant 생성 시각으로 고정한다. 원래 만료 전이며 중앙에 Pod pin이 있으면 terminal/cancelled attempt도 보관 보고를 등록할 수 있다. 새로운 실행 승인이나 usage interval을 만들지 않는다. 만료 뒤 backlog 자동 연장/재발급은 지원하지 않는다.

진행률은 rank0 global 값을 사용하며 rank별 수집 상태를 함께 표시한다. 수집 실패 또는30초 이상 상태 정체는 `collector-unavailable`/ETA null이다. 완료된 peer의 정상 credential 회수는 진행 중인 rank0 ETA를 막지 않는다. 실제 phase 완료의0과 attempt 비활성의null을 구별한다. 보고나 ETA는 quota·Credit·시간 제한·물리 반환 판정의 근거가 아니다. `reporting.required=true`는 계속 거절한다.

## 장애·상한

| 장애 | 처리 / 검증 |
|---|---|
| 중앙 API 단절 | 로그 수집과 별도 spool 유지; 전송 실패 반환. 실행 agent·Pod 종료는 별도 경로 |
| 중앙 commit 직후 수집기 강제 종료 | spool의 미확인 건을 재전송; 중앙 동일 seq/hash ACK; 원장 효과 추가 없음 |
| 로그 API503/Pod 교체/owner·spec 불일치 | LogsUnavailable 또는 InvalidEvidence, ETA null; 실행 journal/usage 불변 |
| 틀린 seq/내용 충돌/불완전 frame | 신뢰하지 않고 오류 상태, 이미 보관한 자료 유지 |
| 로그 제한 | 요청/응답262,144bytes 경계 도달 시 완전성 불명으로 거절; 고정4frame만 허용 |
| 저장소 제한 | spool8MiB/collector32MiB/producer100개/최근 execution50개. 자동 GC 없음; 누적 한도에 도달하면 운영 확인 필요 |
| 완료 ACK 또는 철회 ACK 유실 | 등록/보고/상태/철회 재시도; 철회 ACK 전 local token 유지 |
| credential 만료/로그 삭제 | 복구 불가 원인을 남김. 임의 시각·보고 합성/권한 연장 금지 |

Job cleanup 전에 collector Complete/중앙8건을 확인한다. 보관 로그가 사라지면 재수집 불가하므로 오류 상태에서는 원시 자료를 유지한다. 재시작 명령은 동일 directory/동일 config로 실행한다. 중앙 API와 kubeconfig를 Pod에 노출하지 않는다.

## 실행·검증

명시적으로 준비한 **새 시험 범위**에서 `examples/ddp-report-workload.json`을 제출한다. 운영용 설치 지침이 아니다.

```bash
.venv/bin/gpu-platform-pod-reports \
  --directory /absolute/new-run/agent \
  --kubernetes-config /absolute/new-run/execution-config.json \
  --url http://127.0.0.1:8000
.venv/bin/gpuctl workload progress WORKLOAD_ID
.venv/bin/gpuctl workload reports WORKLOAD_ID --rank 0 --limit 2
```

`--once`는 한 회 수집·전송, `--collect-only`는 수집만 한다. 종료2이면 자료가 남았는지 snapshot/collector 상태를 확인한다. 오래된 시험 SA를 재사용하지 않는다.

자동 시험: `tests/test_pod_reports.py`, `test_progress_reporting.py`, `test_group_recovery.py`, `test_kubernetes_https.py`. 실제 여정: `scripts/validate_pod_reports_live.py` (정상 / `--outage`), 기존 DDP 실행·Credit·UID-safe cleanup 검사를 재사용한다. 실측 결과와 마지막 전체 회귀는 [개발 증거](development-evidence.md)에 기록한다.

## 요구 추적·다음 티켓

| 연결 | 이번 근거 | 아직 남은 수용 조건 |
|---|---|---|
| FR-20/23/29/35, AT-03/07/32 | 실제 두 아키텍처 CUDA step hook, Pod/manifest pin, seq 재전송 | 범용 Trainer/template·임의 workload SDK |
| FR-30/32, AT-07/51 | 수집기 상태와 실행 상태 분리·단절 진단 | mandatory 보고 정책·유휴/정지 판단·고의 미보고 처리 |
| FR-31/34, AT-07/13/30 | API/CLI·phase ETA/null·history | ETA 오차 평가·대기/전체 작업 ETA |
| FR-07/14/15, UR-02 | 보고 단절과 Credit/회계 독립, 실제 allocation 합 대조 | 독립 deadline·물리 지출 상한·운영 부하 |
| G-03c / FR-24/25, AT-33/44/52 | 다음 묶음: 저장소 실측→shard/manifest commit→model/optimizer/step/RNG 복구→새 attempt/Credit 귀속 | 저장 중 crash·누락/교체 shard 거절, 실제2노드 restore 기준 비교 |

원본 요구268행을 보존하며 부분 증거를 전체 요구 완료로 올리지 않는다. 이후 G-02c partition/late-create/orphan/독립 deadline, 추론·OIDC·제한 kubeconfig·배포 gate도 남는다.
