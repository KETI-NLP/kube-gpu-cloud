# v0.42 — 서명된 추론 사용 증거와 독립 정산 검토

2026-09-18 / R-04c2b2a. [GroupAttempt 계약](serving-groups-contract.md)의 전용 실행 주체를 기존 사용 구간·원장·Credit에 연결한다. 이번 구현은 **신뢰하도록 등록한 관측자의 서명 증거를 수용하는 중앙 경로**다. 실제 node journal 수집기, 물리 GPU 반환/fencing, 운영용 runtime/provider 승인기는 아직 구현·실측 완료하지 않았다. GPU 시험은 디스크 준비 대기이며 기본 launch authority와 공개 serving은 닫혀 있다.

## 신뢰 경계와 설계 검토

서명은 등록된 키가 해당 JSON을 발행했다는 증거다. JSON의 `allocation_absent=true`, `future_launch_fenced=true`나 journal hash만으로 물리 사실을 독립 검증했다고 주장하지 않는다. 등록자는 관측자의 신원/키와 `serving-node-journal-v1` 계약을 신뢰하는 운영 주체다. 별도 승인자는 서명·전체 rank·기한·최신 중앙 snapshot을 다시 검사한다. 실제 운영 활성화 전에는 이 계약을 만족하는 node/provider 구현과 원시 journal 보존·대조를 실측해야 한다. 현재 등록 API는 그 실측 수용을 대신하지 않는다.

| 검토 항목 | 이번 선택과 보장 | 남은 한계 |
|---|---|---|
| 중복 회계 구현 | 기존 Accounting.record·CreditExecution.sync·quota release 재사용 | 물리 관측의 정확성은 독립 관측자 책임 |
| 출처 혼용 | usage/release/batch recovery의 서명 domain 분리 | 키 배포·실제 관측기 운영 검증은 후속 |
| 권한 분리 | 실행 소유자와 다른 usage/release 관측자, 두 관측자의 서로 다른 키/신원, 관측자/소유자와 다른 요청 관리자, 이들 모두와 다른 승인 관리자 | 독립 신원이 실제로 다른 관리 주체인지 확인하는 운영 절차 필요 |
| 중복·역순 | sequence·previous_hash·immutable rank identity·group lock·멱등 key | 순서 누락은 재전송해야 하며 보고를 건너뛰지 않음 |
| 종료 구간 축소 | 이전 open 보고의 observed_at보다 앞선 종료를 거절 | producer의 UTC 시계·timestamp 표현 안정성 필요 |
| API404 오용 | API 부재 + 폐쇄된 전체2rank + 별도 최신 반환 서명 + 독립 승인 후에만 보류 반환 | API 부재 자체는 node fencing이 아님 |
| 장애 복구 | 감사 실패까지 원자 rollback, 증거·승인 append-only, source 변경/철회 재검사 | 키 교체, 여러 Pod 세대·일반 수동 구간 정정은 미지원 |

## 모듈·데이터

`gpu_platform_evidence.serving`은 server에 의존하지 않는 Ed25519 domain 분리 서명/검증이다. domain의 `serving_metering`은 순수 계약 검증과 AllocationEvidence 변환, application service는 권한/트랜잭션/공통 회계 조정, PostgreSQL adapter는 영구 journal, transport/client/CLI는 운영자의 제출·조회·검토를 담당한다. 새 실행 명령이나 GPU 접근 권한을 이 경로에서 발급하지 않는다.

schema031은 다음 테이블을 추가한다.001~030은 고정하며 기존 그룹·Unknown·원장·잔액을 backfill하거나 종료하지 않는다. 이전 worker와의 동시 실행/다운그레이드는 미지원이며 기존 업그레이드 절차처럼 API/worker 중지 후 migration한다.

| 테이블 | 불변·동시성 규칙 |
|---|---|
| serving_meter_sources | group+kind(usage/release) unique; group 내 owner와 public key 각각 unique. tenant/owner FK. 키/소유권 불변, disabled/revision 철회만 허용 |
| serving_usage_reports | group+sequence PK, group+body_hash unique. source/body/hash/signature 보존. UPDATE/DELETE 금지 |
| serving_settlements | group, 두 source, requester, challenge body/hash/source_hash,10분 기한. append-only |
| serving_release_evidence | settlement당1개 서명 증거와 hash. append-only |
| serving_settlement_decisions | settlement당1회 Approved/Rejected. DB trigger도 독립 승인자·API 부재·첨부 증거를 요구 |

group의 `Settled` 상태를 추가한다. 승인 행 없이 Settled로 바꿀 수 없으며 Settled 이후 group 변경을 금지한다. deployment는 ExecutionUnknown→Stopped가 된다. 미전송 Stopped는 기존대로 보류만 반환한 상태이고, Settled는 등록된 독립 서명/승인 계약을 거친 상태다. group GET은 후자에서 release_verified=true, 두 경우 모두 reservation_released=true를 반환한다. endpoint_ready=false와 serving capability=false는 유지한다.

## 관측자와 사용 보고

정책 관리자가 group별 usage/release 관측자를 등록한다. 관측자 owner는 활성 상태이며 실행 소유자·등록자와 달라야 한다. 두 관측자는 같은 신원/키를 공유하지 못한다. 관측자 철회는 revision CAS와 감사를 기록하며 과거 증거를 지우지 않는다. 현재 버전은 같은 group의 키 교체/재활성화를 허용하지 않는다.

보고 업로드는 해당 source owner 또는 정책 관리자만 가능하다. 관측자에게 프로젝트 일반 조회나 관리자 권한을 자동으로 주지 않는다. 필요한 scope/challenge JSON은 운영자가 별도 전달할 수 있다. private signing key는 서버·CLI 요청·DB에 저장하지 않는다. 일반 프로젝트 view 권한은 공개 키·최신 보고·hold·검토 이력을 조회할 수 있다.

usage 서명 domain은 `gpu-platform:serving-usage:v1` 뒤 NUL이다. body는 다음 정확한 필드만 허용하며 서명 JSON을 timestamp 표기까지 그대로 보존한다. canonical JSON은32KiB 이하, sequence는1~10000이다.

| 필드 | 계약 |
|---|---|
| schema_version / kind | 정수1 / serving-usage |
| group_id / source_id / source_revision | 현재 그룹·등록된 usage source와 정확히 일치 |
| sequence / previous_hash |1부터 연속, 첫 hash는64개의0, 이후 직전 body hash |
| context_hash | group/workload/attempt/LWS UID + binding + 저장된 manifest hash의 digest |
| observed_at | 명시적 UTC, source 등록 이후, 서버 now+1초 이내, 이전 보고보다 빠르지 않음 |
| ranks |1~2개 누적 snapshot. rank0/1·node UID·Pod UID·containerd ID·GPU1/CPU2000m/RAM8GiB·started_at·ended_at |

관측된 LWS owner UID graph 전체의 고유 Pod가 정확히2개여야 한다. 보고 Pod는 그 집합 안에 있어야 하고 rank/node/container/자원/start는 최초 수용 이후 바꿀 수 없다. 누적 보고에서 이전 rank를 누락하지 않는다. 이미 닫힌 구간의 end를 바꾸거나 다시 열 수 없다. open 구간의 종료는 이전 긍정 관측 시각 이후여야 한다. 시작은 grant와 Create 발급 journal 시각 이후, 종료는 해당 보고의 observed_at 이전이다. 상한 초과 실측 구간을 grant 길이로 잘라 청구량을 줄이지 않는다.

같은 sequence·body hash·서명의 재전송은 이전 receipt를 반환한다. 같은 sequence의 다른 내용, 이전 hash 불일치, 순서 건너뜀, 다른 group/source·node/Pod·container, 잘못된 자원형·비UTC 시각·미지 필드는 거절한다. 올바른 첫2Pod 이후 교체 Pod가 관측되면 전체 graph가2개를 넘으므로 이 버전에서 자동 정산하지 않는다. 다세대 실행 복구는 후속 계약이다.

보고 수용 트랜잭션은 현재 신원 → tenant Credit guard → deployment/group/workload → reservation bucket 순서로 잠근다. 증거 검사·공통 usage interval/닫힌 구간 원장·Credit 가격 계산·보고 journal·이벤트·멱등 응답·감사를 함께 commit한다. open 구간은 잠정량이고 원장을 만들지 않는다. 닫힌 구간은 기존 UTC 월 분할·정수 자원시간·고정 가격/분수 반올림 규칙으로 차감한다. **닫힌 보고만으로 quota나 Credit hold를 반환하지 않는다.** Unknown은 독립 반환 승인 전까지 유지하며 기존 tenant의 불확실한 노출 차단 정책도 그대로 적용한다.

## 독립 반환 검토

1. 실행 중지는 기존 API로 요청한다. group은 ApiAbsent, workload는 Cancel/ReleaseUnknown, Create/Delete 명령은 둘 다 Done이어야 한다. 마지막 보고에 최초 전체2rank의 종료가 포함되고 현재 graph와 일치해야 한다.
2. 관측자·실행 소유자와 다른 관리자가 현재 deployment revision으로 settlement challenge를 요청한다. challenge는 두 source의 revision, 마지막 보고 hash/sequence/관측 시각, 고정 할당, context, generation, 명령 상태를 묶고10분만 유효하다.
3. release source는 `gpu-platform:serving-release:v1` 뒤 NUL domain으로 별도 body에 서명한다. challenge hash·source revision·observed_at, 같은 cluster/namespace/LWS의 API 부재 확인 시각/hash, **각 rank의 node/Pod/container·동일 released_at·node journal epoch/sequence/hash·확인 시각**이 필요하다. allocation_absent/process_absent/future_launch_fenced/all_allocations_enumerated는 모두 실제 확인에 근거한 true여야 한다. 확인 시각은 challenge와 마지막 usage 관측 이후다. 원시 journal 내용은 현재 중앙 API에 첨부하지 않으며, hash가 가리키는 원본 보존·실제 대조는 후속 provider 수용의 필수 조건이다.
4. 제출은 증거만 저장한다. 최종 관리자는 요청자·실행 소유자·두 관측자와 달라야 한다. 현재 요청자 관리자 권한, 두 source의 활성 상태, challenge 만료, 원본 snapshot hash, 서명을 재검사한다. 중간에 새 usage 보고가 수용되면 기존 challenge를 승인할 수 없다.
5. 승인 트랜잭션에서 전체 closed interval과 기존 원장을 다시 대조하고 공통 Credit sync, quota release, hold release, attempt Finished/ReleaseVerified, 불변 승인 행, group Settled/deployment Stopped, 조사 복구(있는 경우), 이벤트·감사를 함께 commit한다. 이 단계에서 새로운 종료 시각을 생성하지 않는다. 실패하면 모두 rollback한다. 거절은 검토 결과만 보존하며 미확정 보류는 유지한다.

노드 journal의 실제 수집·fence 실행/독립성은 아직 시험하지 않았다. 이 문서와 합성 테스트의 true 값/서명으로 실제 GPU 반환 실측을 대체하지 않는다. 현재 계층은 앞으로 검증된 관측기를 연결할 중앙 계약이며 production launch gate를 열지 않는다.

## API·CLI와 운영 흐름

모든 경로는 `/api/v1/serving-deployments/{id}` 아래다. mutation은 Idempotency-Key와 If-Match를 요구한다. source 등록 revision0, source 철회는 source revision, usage는 직전 sequence, settlement 요청은 deployment revision, 증거 제출은 settlement revision1, 승인/거절은 현재 settlement revision을 사용한다.

| 경로/동작 | CLI |
|---|---|
| GET /metering | `gpuctl serving metering ID` |
| POST /meter-sources | `gpuctl serving meter-source-register ID source.json --key KEY` |
| POST /meter-sources/{source}:revoke | `gpuctl serving meter-source-revoke ID SOURCE --revision REV --reason REASON --key KEY` |
| POST /usage-reports | `gpuctl serving usage-upload ID evidence.json --revision LAST_SEQ --key KEY` |
| POST /settlements | `gpuctl serving settlement-open ID --revision DEPLOYMENT_REV --reason REASON --key KEY` |
| GET /settlements / GET /settlements/{request} | `gpuctl serving settlement-list ID` / `settlement-get ID REQUEST` |
| POST /settlements/{request}/evidence | `gpuctl serving settlement-evidence ID REQUEST evidence.json --revision 1 --key KEY` |
| POST /settlements/{request}:decide | `gpuctl serving settlement-decide ID REQUEST --decision Approved --revision 2 --reason REASON --key KEY` |

source.json은 id/owner_id/kind/public_key/contract/reason을, evidence.json은 body/signature/reason을 담는다. 실제 관측기가 만든 증거를 전달하는 흐름이며 CLI에서 물리 종료를 주장하는 값이나 서명을 자동으로 만들지 않는다. 검토 목록은 UUID cursor·limit1~200을 사용한다. Python client는 각 동작을 제공하며 UI는 필요하지 않다.

## 검증·요구 추적

| 요구 | 이번 부분 증거 | 미완료 |
|---|---|---|
| FR-02/03/05/26·NFR-01/03 | source/관리자 분리, 현재 권한·철회, scope·CAS·멱등·감사 rollback, 같은 sequence 경합 | 운영 OIDC·실제 관측자 신원/키 배포 |
| FR-07/14/15/16 |2rank open/closed 자원시간·중복0·종료 축소/누락 방지·초과 시간 차감·Unknown 유지·원자 보류 반환 | 실제 GPU 할당 시간/물리 fencing/과금 수용 |
| FR-49/50/87·UR-02 | 기존 serving group·API/client/CLI·정산 상태 연결 | 실제 분산 모델·runtime/provider authority·invocation gateway |
| 복구·업그레이드 | schema030 group/Unknown/Credit 보존,31 재적용, 서명/과거 보고/승인 불변, late worker로 정산 재개방 방지 | raw journal 보존·실제 node/API 단절·다세대 복구 |

구체 테스트는 [정산 통합 테스트](../../tests/test_serving_metering.py), 기존 serving/batch/Credit/복구/업그레이드 전체 회귀다. 최종 수치는 [검증 JSON](../evidence/serving-metering-2026-09-18.json)을 따른다. 합성 journal의 수용과 실제 물리 관측의 수용을 구분한다.

다음 R-04c2b2b는 실제 node allocation journal·독립 fence witness의 읽기 수집/서명·원본 보존, 전용 provider 신원/권한·namespace 정책과 accepted runtime/profile binding이다. 실행·관측·제어 단절 상태에서 정확한 구간과 재시작 억제를 검증한 뒤 이번 중앙 경로와 실제 정산 여정을 연결한다. R-04b-GPU 공간 준비/고정 모델 수용, R-04c3 gateway/audience/withdrawal/drain·독립 deadline도 남는다.
