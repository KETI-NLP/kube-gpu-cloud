# v0.17 전체 rank 독립 복구와 진행률 보고

2026-09-17. 기반 ccae170(v0.16). Python API/CLI 운영을 유지하고, G-02b의 보존 증거 복구와 G-03a의 로컬 SDK 전송·조회 경로를 연결했다. **실제 두 노드 서명 복구는 검증했으며 학습 Pod의 자동 진행률 전송은 아직 구현하지 않았다.** [현재 상태](status.md), [실제 증거](../evidence/ddp-recovery-report-2026-09-17.json).

## 실행 신원과 복구 상태

기존 고정 DDP manifest, CUDA 프로그램, 이미지 digest, 자원·60초 상한을 바꾸지 않는다. agent 관측에 선택 필드 `group`을 추가한다. scope에는 namespace UID, 순서 있는 두 rank의 node name/UID·architecture·image digest, hold_seconds가 들어간다. refs에는 Service UID와 각 Job UID·Pod UID가 들어간다. credential·endpoint·CA 경로는 포함하지 않는다.

중앙 `attempt_group_pins`는 관측된 식별자를 보존한다. 초기 미확정 null/빈 Pod 목록이 채워지는 것은 허용하지만 이후 scope·Service·Job·Pod 교체는 `GroupIdentityConflict`다. 뒤늦은 부분 관측은 기존 pin을 지우지 않는다. 이는 물리 반환 증거를 대신하지 않는다.

`kubernetes-ddp-v1` issuer는 별도 활성 신원과 공개키, 전체 `group_scope`를 등록한다. 단일 노드 issuer로 DDP challenge를 만들 수 없다. 다음 조건이 모두 필요하다.

- desired Cancel, ReleaseUnknown, 열린 조사 사건, 미반환 예약, 실행 grant, 비활성화한 실행 agent.
- 연속 ACK까지 도달한 관측에서 Service와 양 rank Job·각 1개 Pod UID 확인. 기존 v0.16 관측만 있거나 한 rank 생성 결과가 미확정이면 복구를 거절한다.
- issuer의 cluster/namespace/전체 node/image scope와 해당 관측이 일치.

challenge와 서명 body는 version 2이며 version 1 단일 Job 증거로 낮출 수 없다. challenge hash·source hash·issuer revision·10분 만료, 기존 키 철회·별도 승인 규칙을 유지한다. 서명의 기존 domain separation에 더해 서명 본문의 version/backend/challenge/group으로 범위를 고정한다.

[읽기 전용 observer RBAC 예제](../../deploy/ddp-recovery-observer.json)는 기존 DDP identity ClusterRole에 두 node GET 권한을 위임하고 namespace 내 Job/Pod 조회와 named Service GET만 허용한다. 실제 적용 전 새 시험 namespace/RBAC 이름으로 바꾸고 UID·소유 기록을 고정한다.

별도 `recovery-observer` SA의 관측 프로세스는 실행 journal 없이 challenge·고정 config만 사용한다. 양 node UID/Ready, 각 Job UID·고정 manifest·모든 보존 terminal Pod, 마지막 Service UID/spec을 GET으로 확인한다. 신원 확인용 SelfSubjectReview 이외의 쓰기는 금지한다. 한 rank 누락/교체/실행 중/NotReady이면 서명하지 않는다. 각 rank의 종료 시각이 관측 시각 이하인지 검사한다. 원시 snapshot을 0600 파일로 먼저 보존하고 digest가 포함된 증거를 서명한다.

서버는 양 rank refs의 정확한 일치, 서로 다른 Pod 2개, 각각 GPU1/CPU2000m/RAM4Gi의 닫힌 구간을 요구한다. 업로드와 승인 시 현재 원본·권한·만료를 다시 검사한다. 승인자는 요청자 및 issuer 소유자와 달라야 한다. 기존 트랜잭션 안에서 원시 사용량·Credit·quota·hold·조사 사건·operation fencing·감사를 함께 확정한다. 승인 재전송은 하나의 효과다. 잘못된 증거로 Unknown을 강제로 해제하는 API는 없다.

## 보고 API와 데이터

| 경로 | 신원 / 동작 |
|---|---|
| POST `/api/v1/agents/{agent_id}/report-producers` | 해당 agent credential. 자신의 활성 attempt/grant·epoch·rank의 관측된 Pod UID에 producer를 고정한다. |
| POST `/api/v1/report-producers/{producer_id}/reports` | 별도 보고 전용 token. 사용자/agent API를 호출할 수 없다. |
| GET `/api/v1/workloads/{workload_id}/progress` | 현재 사용자·project view 권한. rank별 최신 보고, rank 0 대표 진척, phase ETA. |
| GET `/api/v1/workloads/{workload_id}/reports` | 같은 view 권한. rank·after_seq·limit 기반 최대 200행 페이지. |

producer 등록 입력: id, attempt_id, epoch, rank, pod_uid, boot_id, token_digest. SDK 실행 전에 로컬에서 32바이트 이상 난수 token을 생성하고 원문은 0600 파일에 보관한다. 중앙에는 SHA-256 digest만 등록한다. audience는 progress-report이며 grant 생성 시각+remaining_ms+30초에 만료한다. agent 비활성화와 attempt epoch 변경을 매 POST마다 검사한다. 같은 등록 내용 재전송은 같은 producer를 반환하고 다른 boot/token/Pod로 교체하면 충돌이다. 이번 고정 profile은 rank당 producer 1개이며 새 boot 재등록/임의 재개는 지원하지 않는다.

`report_producers`와 `progress_reports`는 append-only다. 보고는 schema_version=1, attempt_id, epoch, producer_boot_id, rank, seq, phase_revision, phase, unit(step/epoch/sample/token), completed, total|null, observed_at을 갖는다. received_at은 중앙 DB 시각이다. bool을 정수로 받지 않으며 수치·문자 길이·시각·scope를 검증한다. producer당 최대 10,000건, phase_revision도 1~10,000이다.

seq는 1부터 연속 증가한다. 같은 seq/정규화된 body는 duplicate ACK, 다른 body는 409다. 누락된 seq를 건너뛰는 보고는 `ReportSequenceGap`으로 재전송을 요구한다. ACK 전에 원장 행이 commit되며 최신 값은 seq 순서다. phase_revision은 최초 1, 변경 시 +1이다. 같은 phase에서는 completed 감소와 phase/unit/total 변경을 거절한다. 관측 시각은 등록 시각-1초 이후, 수신 시각+1초 이하이고 이전 보고보다 역행할 수 없다. 지연된 보고 자체는 만료 전 저장할 수 있지만 ETA는 stale로 처리한다. terminal 직후 도착한 보고는 credential 만료 전까지 이력 보존이 가능하며 실행 상태를 되돌리지 않는다.

## SDK·relay와 ETA

`gpu_platform_sdk.ReportSpool`은 표준 라이브러리 SQLite 기반이다. producer identity를 파일에 고정하고 seq·미확인 보고를 commit한 후 전송한다. 기본 8MiB, 최대 10,000건으로 제한하며 가득 차면 `BufferError`로 알린다. 조용히 유실시키지 않는다. 프로세스 재시작 후 같은 identity로 열어 미확인 보고를 다시 보낸다. 잘못된 ACK·HTTP 오류 때 보존하며, 높은 ACK 값이 와도 실제 응답받은 행만 삭제한다.

`gpu-platform-report-relay`는 별도 프로세스로 이 spool을 중앙 loopback API에 전송한다. 실행 agent credential과 명령/중지 journal을 사용하지 않는다. HTTP redirect/proxy 및 loopback 외 origin은 거절한다. 이는 개발 호스트의 로컬 SDK 전송이며, cluster Pod→agent 네트워크 relay와 credential 전달은 다음 G-03b다. `report_delivery=false`, `report_relay=experimental-local-spool`, `progress_query=true`, `phase_eta=true`로 구분한다. `reporting.required=true`와 미보고 강제 중지는 계속 거절한다.

CLI:

```bash
# config에는 token 원문 대신 digest와 고정 attempt/Pod/rank/boot 정보를 넣는다.
.venv/bin/gpuctl --token-file AGENT_TOKEN_FILE agent report-producer AGENT_ID PRODUCER_JSON
.venv/bin/gpu-platform-report-relay --identity REPORT_IDENTITY_JSON \
  --token-file REPORT_TOKEN_FILE --spool REPORTS_SQLITE --url http://127.0.0.1:8000
.venv/bin/gpuctl workload progress WORKLOAD_ID
.venv/bin/gpuctl workload reports WORKLOAD_ID --rank 0 --after-seq 0 --limit 50
```

SDK 사용 시 등록 응답을 받은 뒤 identity의 producer_id/attempt_id/epoch/rank/producer_boot_id를 저장한다.

```python
from gpu_platform_sdk import ReportSpool

with ReportSpool("reports.sqlite", identity) as reports:
    reports.report(completed=step, total=100, phase="train", phase_revision=1)
```

ETA `positive-window-v1`은 rank 0의 같은 phase/unit/total에 속하는 최근 최대 20개, 관측 시각 30초 window에서 최소 3개 표본의 양수 진행률을 계산한다. `(total-completed) * elapsed / progress_delta`를 초 단위 올림한다. 30초 stale, 표본 부족, total 미상, 양수 속도 없음, 비활성 attempt이면 null+reason이다. phase 완료만 0이다. rank 1 값을 더하지 않으며 workload 전체 완료 예측으로 표현하지 않는다. 미등록 rank는 missing, credential 만료는 expired로 표시한다. rank별 health는 보고 수신 상태이지 DDP collective readiness 증거가 아니다. ETA·보고값은 시간 상한, resource ledger, Credit 차감을 변경하지 않는다.

## 실제 검증과 범위

새 namespace `gpu-platform-dev-p-ddp-v017`에서 기존 고정 이미지로 두 GPU Job 1회를 실행했다. 별도 API/worker/CLI/agent 프로세스, 별도 읽기 전용 observer 프로세스, 다른 승인 신원으로 검증했다. 실행 agent를 중지/비활성화해 중앙 terminal ACK를 유실시키고 Kubernetes에 보존된 양 rank 종료를 독립 관측했다.

- 양 rank CUDA DDP 결과 weights `[1.75,1.75]`, NCCL Socket 로그 확인. 최종 업무 상태 Cancelled는 사용자 취소 의도를 반영하며, 관측자가 학습 성공으로 바꾸지 않는다.
- 원시 원장 2행, GPU 시간 합 50,000ms, elapsed 합집합 26,000ms. hold180,000μC 중 실제50,000μC 확정, 잔여950,000μC, 예약·hold Released 및 회계 대조 consistent.
- 실제 rank 0 Pod UID에 묶은 로컬 **합성** 보고 4건. ACK 유실 후 3건 재전송, 중복 1건의 효과 1회, CLI 페이지, phase ETA13초, phase 변경 후 total 미상/null을 검증했다. 실제 학습 step에서 전송됐다는 의미가 아니다.
- 실행/관측 SA 권한 16검사, Job2·Pod2·Service1 및 준비 자원14개 정리, 양 SA token200→401, 해당 로컬 cluster token·보고 token·서명 개인키 제거, 양 GPU compute process0.
- 새 DB014만 사용했다. 과거4 DB011 및 v0.16 DB012·CPU Unknown 예약은 열거나 변경하지 않았다. 전체 6개 DB pg_ctl status=3(중지).

최종 전체 회귀310개, ruff135파일·mypy100 source·OpenAPI·6개 wheel 검증을 통과했다. 중간 실패 및 재검증 이력은 [개발 증거](development-evidence.md)에 보존한다.

## 후속 티켓과 검증 기준

| 티켓 | 다음 구현 | 종료 기준 |
|---|---|---|
| G-03b | 고정 학습 프로그램→Pod-bound reporter→agent relay, 버전 있는 template/manifest, 짧은 credential 전달·회수 | 실제 두 GPU의 step 이벤트가 API/CLI에서 보이고 rank 0만 집계; 유출/다른 Pod/만료/재생 거절; agent 재시작·중앙 단절 후 중복 없는 전달; 기존 v1 manifest/hash 유지 |
| G-03c | checkpoint staging·완전 shard manifest·다음 attempt restore | 한 shard 누락 시 incomplete; 모델/optimizer/step 검증 후 새 attempt에서 재개, rollback baseline·Credit 귀속 검증 |
| G-02c | node/API partition·late create·orphan fencing·독립 deadline | 불명확한 반환은 Unknown/hold 유지; 복구 전 다른 workload가 해당 GPU를 재할당하지 않음; 실제 단절 시각·종료 증거로 대조 |
| G-04 | 일반 학습 template·데이터·topology/gang adapter | 승인된 image/data/resource 범위와 readiness/실패 전파/공유 저장소를 실제 여러 노드에서 검증 |

원본 요구268행을 완료로 일괄 변경하지 않는다. FR-26/AT-08·17는 보존된 전체 rank 종료 증거의 부분 충족, FR-29/31/34/45 및 AT-07/17은 로컬 전달/조회/ETA의 부분 충족이다. FR-30/32/37/47의 보고 강제·유휴 정책·통합 관측·알림은 이번 구현의 완료 대상으로 계산하지 않는다. AT-51 ETA 오차 분석, 미보고 정책, checkpoint/restore, 분산 추론, 사용자 kubeconfig, OIDC/운영 배포는 미완료다.
