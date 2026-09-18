# v0.41 — 추론 GroupAttempt와 전용 실행 명령

2026-09-18 / R-04c2b1. [예약 계약](serving-reservations-contract.md)의 미전송 예약을 새 실행 주체로 원자 전환한다. 현재 범위는 내부 admission·명령 journal·LWS adapter·중지·구조 관측·조회다. 공개 활성화와 실제 모델 엔진 수용, 할당 회계·독립 반환 증명은 후속이다. 기본 `DisabledServingLaunch`는 Create 전에 거절한다. 일반 worker는 그룹의 기한/철회를 대조하며 serving 외부 I/O를 실행하지 않는다.

## 경계와 데이터

Python application service는 UnitOfWork 및 serving repository/runtime/launch-authority port를 사용한다. PostgreSQL repository는 지속 상태와 원자 변경을 담당하고 LWS runtime adapter는 cluster I/O를 담당한다. 기존 batch outbox·agent 명령은 재사용하지 않는다. 실제 production launch authority와 독립 serving worker 프로세스의 설정/운영 진입점은 아직 없다. 테스트의 `FixtureLaunch`는 합성 I/O 시험 전용이다.

schema030은 다음을 추가한다.001~029는 변경하지 않는다. 업그레이드는 API/worker 중지 후 수행하는 기존 계약을 따른다. old/new worker 동시 실행과 downgrade는 지원하지 않는다.

| 객체 | 고정 정보와 변경 규칙 |
|---|---|
| 새 workload/attempt | `coordinator=serving-lws`, `execution_mode=kubernetes-serving-experimental`, Credit enforced, agent 없음. 기존 reservation-only 주체의 coordinator를 바꾸지 않음 |
| serving_groups | deployment/workload/attempt 각각 unique. tenant/project 복합 FK. binding·compiled manifest·start_before·deadline 불변. lws_uid는 최초 한 번만 결합 |
| serving_commands | group별 Create/Delete 최대 하나씩. Ready/Issued/Done/Unknown/Cancelled, lease_epoch, lease_until. Create 불확실성 이후 재발급 금지 |
| serving_group_events | 추가 전용 position cursor. Prepared/CommandIssued/CommandUnknown/LeaseExpired/CommandReceipt/UidGraphObserved/StopRequested |

binding은 tenant/project/pool/cluster UID·namespace 이름/UID·scope UUID·Queue 이름/UID·서로 다른 두 노드 이름/UID/architecture를 고정한다. 이는 엔진 수용 증거가 아니다. credential은 binding/manifest/event에 저장하지 않는다. compiler는 기존 고정 qwen profile·digest image·2-rank TP1/PP2 명세를 사용한다. 모델·image·설계 출처는 [기존 통합 계약](volcano-lws-integration.md)과 [실제 수용 실행기 계약](inference-trial-contract.md)을 따른다.

compiled manifest를 admission 시 영구 저장한다. 소프트웨어가 업그레이드돼 compiler 결과가 달라져도 원래 그룹의 소유권/삭제 hash를 재계산해 바꾸지 않는다. rank마다 공통 process guard·고정 absolute deadline과 Pod IP 기반 VLLM_HOST_IP를 포함한다. guard는 패키지에 포함되며 기존 시험 스크립트는 이를 재사용한다. process guard는 물리 GPU 반환 증명이나 노드 단절 fencing이 아니다.

## 원자 수용과 정책

내부 `ServingGroupService.prepare(credential, deployment_id, revision, binding, key)`만 존재한다. 공개 reserve/prepare/activate API는 없다.

1. 호출자의 owner/manager 권한과 원래 owner의 현재 submit 권한을 확인한다. tenant Credit guard → deployment → 이전 workload/attempt 및 quota 순으로 잠근다. revision·멱등 key·원래 권한 철회 이력·기존30초 시작 창을 검사한다.
2. 기존 예약이 미전송/Held임을 확인한다. 기존 workload를 Cancel/Finished로 처리하고 quota/Credit 보류를 반환한다.
3. 새 serving-lws workload/attempt에 기존 공통 admission의6quota·4Credit budget·계정 검사를 적용한다. 현재 가격 snapshot·새 grant를 만들고 그룹·불변 manifest·Ready Create·감사·멱등 응답을 같은 트랜잭션에 기록한다.
4. 어느 단계든 실패하면 이전 반환과 신규 예약을 함께 rollback한다. 반환/재예약 사이에 다른 승인 요청이 잔액을 가져갈 수 없다. 기존 예약과 새 주체를 합산해 이중 사용량을 만들지 않는다.

이 단계의 group 최대 시간은870초다.30초 시작 창을 포함해 고정 guard의900초 상한 안에 둔다. 기존 draft의60~1800초 요청 형식은 유지하지만870초 초과 그룹 준비는 거절한다. 기존 예약 시간 상한과 새 실행 기한을 조용히 절삭하지 않는다.

## 상태와 장애 처리

| 상황 | 그룹/배포 상태 | 회계 및 후속 행동 |
|---|---|---|
| 원자 준비 | Pending / ExecutionPending | 새 quota/Credit Held, Create Ready |
| 전송 직전 durable commit | CreateIssued / ExecutionPending | quota/Credit·반환 상태 Unknown. 이후 외부 효과가 있을 수 있음 |
| 유효한 Create UID 응답 | Submitted / Submitted | 신원만 확인. Unknown 유지, endpoint 없음 |
| 전송 오류·응답 유실·lease 만료 | Unknown / ExecutionUnknown | Create 재전송 없음. 자동 환급/종료 시각 없음 |
| 미전송 중지·만료·철회 | Stopped / Stopped | Pending/no UID/명령 전부 Ready/usage 없음/Healthy Held 증명 후 보류만 반환 |
| 전송 이후 중지·만료·철회 | Stopping 또는 Unknown / Stopping 또는 ExecutionUnknown | Cancel 보존. 알려진 LWS UID만 Delete 대상 |
| UID 조건부 삭제 후 API404 | ApiAbsent / ExecutionUnknown | API 객체 부재만 증명. quota/Credit Unknown 유지 |

command lease는30초이며 Create는 단 한 번 Issued로 전환한다. 실제 전송 전에 프로세스가 죽더라도 자동 재전송하지 않는 보수적 보장이다. 유효한 늦은 Create 응답은 같은 command/group/epoch/action일 때만 UID를 결합한다. 중지 의도 또는 기한 만료가 있으면 서비스를 공개하지 않고 삭제 명령으로 연결한다.

Delete는 같은 UID precondition과 foreground 삭제를 사용한다. API가 아직 terminating이면 Unknown으로 보존한다.30초 lease 뒤 epoch를 올려 최대5번까지 재시도하며, 과거 epoch의 ACK는 무효다. 새 이름/다른 UID를 삭제하지 않는다. 재시도 소진 후에도 미확정 보류를 유지한다. Unknown Create에 대해 이름만 보고 객체를 입양하거나 삭제하는 자동 복구는 없다. 검증 가능한 receipt/import·물리 관측 기반 운영 복구가 후속이다.

그룹 탐색은 `(created_at,id)` keyset 페이지와 활성 그룹 partial index를 사용한다. 상위50개의 오래된 Unknown이 뒤쪽 그룹의 만료/철회 검사를 영구 차단하지 않는다. 이벤트는 `(group_id,position)` index로 조회한다. 대규모 worker 처리량·공정성/HA 수용은 아직 측정하지 않았다.

## LWS I/O와 관측

전용 HTTPS transport는 명시적 HTTPS origin·CA SHA256 고정·환경 proxy 미사용·redirect 미추적·소유자 전용 token 파일을 요구한다. JSON object 응답1MiB 상한, 압축 거절,10초 네트워크 timeout과 streaming 경과 시간 검사를 적용한다. 이는 전체 여러 RPC의 단일 wall-clock SLO나 독립 실행 deadline은 아니다. 원격 오류 본문/credential을 그룹 journal에 남기지 않는다.

Create 전에 cluster/namespace UID·scope annotation·Queue UID·node UID/architecture/Ready/pressure/cordon/taint를 확인한다. 이름 GET404 후 한 번 POST하며201·소유 annotation·manifest digest·요청한 명세의 구조를 검사한다. 삭제에는 node/Queue 정상 상태를 요구하지 않고 cluster/namespace/객체 소유권과 UID를 요구한다.

관측은 실제 typed-list의 LWS→StatefulSet→Pod controller owner UID chain을 사용하며 관측 전후 LWS UID/generation을 대조한다. 정상 startup의1Pod→2Pod는 교체로 판정하지 않는다.2Pod 기준점을 저장한 이후 새 Pod UID 또는2개 초과 Pod를 관측하면 Cancel/삭제로 연결한다. 빈/부분 snapshot이 기준점을 지우지 않는다. Pod 생성 초기에 두 Pod 기준점이 생기기 전의 모든 재시작을 감지한다는 보장은 없다.

`GroupReady`는 구조 상태다. kernel·모델 파일·rank 실행·추론 응답의 성공, 정확한 GPU 할당 시작/종료, endpoint readiness를 뜻하지 않는다. 관측은 endpoint_ready=false이며 usage interval/원장/환급을 작성하지 않는다.

실제 활성화 전에 전용 namespace·Queue·RBAC·NetworkPolicy·invocation Secret·현재 예산 및 검증된 엔진/cluster binding·독립 deadline/전체 rank 반환 증거를 제공하고 검증할 authority가 필요하다. 현재 adapter가 이 자원들을 자동 설치하거나 그 수용을 증명하지 않는다. 기본 gate를 우회해 실제 클러스터에서 synthetic authority를 사용하지 않는다.

## API/CLI

프로젝트 view 권한 및 현재 신원 검사는 기존 계약을 따른다. 다른 tenant/project는404다. 새 GET 경로는 `/api/v1/serving-deployments/{id}/group`과 `/group/events`다. 이벤트 query는 `after_position>=0`, `1<=limit<=200`이며 next_after_position을 반환한다. 조회 결과에서 compiled_manifest는 제외한다. `reservation_released`는 미전송 반환 여부, `release_verified=false`는 물리 반환 미검증을 표현한다.

```bash
.venv/bin/gpuctl serving group DEPLOYMENT_ID
.venv/bin/gpuctl serving group-events DEPLOYMENT_ID --limit 50 --after-position 0
.venv/bin/gpuctl serving stop DEPLOYMENT_ID --revision REVISION --reason "stop" --key stop-001
```

기존 deployment get/list/stop은 새 상태를 표현한다. `execution_enabled=false`, serving capability=false, endpoint=null은 유지한다. 상세 그룹/이벤트 조회는 실행 권한을 부여하지 않는다.

## 검증·요구 추적과 다음 티켓

| 요구/티켓 | 이번 증거 | 남은 수용 기준 |
|---|---|---|
| FR-02/03/05/26·R-04c2b1 | 현재 권한·원자 멱등·revision·audit rollback, batch 명령 격리, 기본 launch 거절 | 운영 authority/신원 및 실제 모든 실행 경로 |
| FR-07/14/15/16·R-04c2b1 | 이전 보류 반환/새 예약 원자 전환, 기한/철회·Unknown 보존, DB crash/late ACK | 실제 전체 rank 할당·독립 deadline·정수 usage/Credit 정산 |
| FR-49/50/87·UR-02 | 고정2-rank manifest·LWS 전용 전송/UID 삭제·Pod 교체 관측, 조회 API/client/CLI | 실제 GPU 모델·인증·두 노드 복구·가용 endpoint |
| NFR-01/02/03·장애 복구 |4worker 경합·Create 응답 유실·Delete5회 상한·epoch·TLS·업그레이드 보존 | 운영 부하/HA 및 runtime/controller/node 장애 실측 |

구체 테스트는 [그룹 통합 테스트](../../tests/test_serving_groups.py), [로컬 TLS](../../tests/test_serving_runtime_https.py), 기존 inference trial·reservation·Credit·batch/upgrade 회귀다. 결과·환경 관측은 [검증 기록](../evidence/serving-groups-2026-09-18.json)에 기록한다. 전체 요구 완료로 환산하지 않는다.

다음 R-04c2b2는 accepted runtime binding/전용 provider 권한 및 namespace 정책 검증·Pod/container/node UID별 실제 할당 증거·누락/중복/역순/단절의 Unknown 유지·전체 rank 종료/fencing·공통 정산 연결이다. CPU/합성 증거로 GPU 반환을 대체하지 않는다. R-04b-GPU는 workstation1 공간 준비 후 기존 실행기의 실제 두 노드 모델/복구 수용이다. R-04c3은 invocation audience·gateway·withdrawal/drain·독립 deadline이며, 이 gate들을 통과한 뒤 공개 serving을 연다.
