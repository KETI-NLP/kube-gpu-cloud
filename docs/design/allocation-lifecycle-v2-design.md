# 할당 생애주기 v2 — 후속 Python 구현 계약

2026-09-18 / R-04c2b2b3-model. **v0.48에서 M-01~03의 로컬 모델·callback 저장·capability 조합을 구현했다.** [구현 범위와 검증](allocation-lifecycle-v2-contract.md)을 따른다. 나머지 live port/원본·중앙 계약은 설계다. [source 검토](allocation-source-review.md)에서 발견한 container ID 선행 조건·Claim/Pod 복수 참조·callback 재전송 문제를 해소한다. [v0.46](boundary-journal-contract.md)의 synthetic wire/CLI는 그대로 유지하고 별도 schema/domain으로 구현한다.

## 문제와 범위

v0.46 Intent는 container ID를 필수로 받고 apply 이후 lookup만 수행한다. 실제 장치 할당은 container 생성 전에 발생할 수 있으며 kubelet은 prepare RPC를 자체 재호출한다. 같은 Pod/container name도 여러 runtime ID를 가질 수 있다. 따라서 v1의 container_id를 null로 완화하거나 기존 서명 검사를 우회해서 live profile로 전환하지 않는다.

첫 구현 범위는 full GPU 한 개·공유 없음·한 allocation의 소유 rank/Pod 하나다. 여러 container generation의 기록은 가능하되 동시에 둘 이상 실행 중이면 격리한다. resource 재사용은 새 allocation generation으로 표현한다. MIG/MPS/time slicing, admin access, VFIO, 한 Claim의 여러 Pod 참조는 초기 실행 profile에서 거절한다. 모르는 상태를 false로 축약하지 않는다.

## 데이터 모델

| 객체 | 필드/불변 규칙 |
|---|---|
| SourceRegistration | source_id/epoch, profile/build digest, cluster/node UID/boot, signing key, capability set, authority_binding, 등록 revision·철회 시각; 최초에는 모두 fixture 또는 observation-only |
| AllocationIdentity | allocation_id/generation, group/attempt/rank, Pod UID/container name, resource name/full GPU UUID; DRA 후보는 claim namespace/name/UID·allocation 결과 hash 추가 |
| RuntimeBinding | allocation_id, sandbox ID, container ID, restart generation, runtime handler, node UID/boot, 원본 근거 hash; 생성 후 추가되는 별도 불변 관계 |
| ProviderOperation | source+epoch+allocation generation+verb+canonical request hash, durable intent/dispatch/result; 중복 요청은 같은 receipt, 같은 identity의 다른 본문은 Conflict |
| AuthorityFact | source sequence/head, event_id, allocation identity, 사실 kind, source time/clock evidence, receipt raw hash, causal references; 운영 profile 확정 전 청구 timestamp로 변환 금지 |
| ObservationFact | 연결 session/sequence, runtime binding, callback 종류·projection·received_at, source timestamp(있는 경우), origin=callback/reconcile; allocation 시각 필드를 합성하지 않음 |
| FenceProof | 범위별 durable launch epoch/tombstone, 차단 적용 시점/확인 근거, deadline 상태, 재시작·source 부재 우회 검증; 별도 관리 신원 |
| ReleaseAssessment | 원본 authority 종료 + 모든 runtime binding 종료/누락 조사 + 같은 scope의 FenceProof + 현재 source/boot/철회/freshness; True/False/Unknown 및 reason 목록 |
| CentralReceipt | source/epoch/sequence/head/raw hash·등록 revision을 한 transaction에 저장한 ACK. source ACK/보존과 quota/Credit 반환을 분리 |

RuntimeBinding은 containerID를 알게 된 시점의 사실이며 AllocationIdentity를 수정하지 않는다. Bind 시 과거 Open 시간을 새 container에 소급 귀속하지 않는다. 생성 실패로 container ID가 끝내 없더라도 allocation·실패/조사 이력은 남는다. 과거 snapshot에서 처음 본 실행은 `RecoveredUnproven`으로 저장한다.

## Port와 권한 분리

| Python port | 호출/결과 | 금지 |
|---|---|---|
| AllocationAuthority | `prepare(identity, operation)`, `lookup(operation)`, `request_release(identity, operation)` → 원본 authority receipt | NRI/PodResources 상태를 authority 응답으로 사용 |
| RuntimeLifecycleSource | `events(cursor)`, `reconcile(scope)` → callback/현재 상태 projection | `open/close`, Credit 반환, runtime mutation |
| LaunchFenceAuthority | `fence(scope, epoch, deadline)`, `inspect_fence(scope)` → 실제 적용/내구 증거 또는 Unknown | 사용자 annotation만으로 우회 가능한 차단을 Verified로 표시 |
| ReleaseWitness | `assess(identity, bindings, authority_receipt, fence)` → 독립 검토 결과 | API404/프로세스 목록 하나/서명자 분리만으로 전체 true |
| BoundaryInbox | `append(source, expected_head, raw, registration_revision)` → receipt/duplicate/conflict | ACK 시 usage/hold를 자동 변경 |

RuntimeLifecycleSource 구현체에는 CRI kill·GPU reset·권한 토큰 발급 기능을 넣지 않는다. 실행 소유자와 source/witness 신원 분리는 기존 [v0.42](serving-metering-contract.md)를 이어받는다. source profile별 capabilities는 중앙 등록 때 운영자가 검증한 값과 구현 고정 상한의 교집합이다. client가 JSON의 `capability=true`만 제출하여 권한을 얻을 수 없다.

NRI adapter는 `runtime_events=observed`, 나머지 allocation_authority/launch_fence/independent_deadline/physical_release/accounting_publish=false로 시작한다. DRA backend도 install 성공으로 이 값을 모두 true로 바꾸지 않는다. source revocation은 증거 보존을 막지 않지만 새 실행·정산 발행을 차단한다.

```mermaid
flowchart LR
    P[Python 정책·source 등록] --> A[AllocationAuthority]
    A --> F[할당 원본·세대]
    R[RuntimeLifecycleSource] --> B[컨테이너별 Binding·관측]
    L[LaunchFenceAuthority] --> W[ReleaseWitness]
    F --> W
    B --> W
    W --> V[반환 검토 결과]
    F --> I[중앙 raw·head·ACK]
    V --> G[실제 authority 수용 gate]
    G --> C[기존 사용량·quota·Credit 정산]
```

위 연결은 후속 목표다. 관측 사실과 ACK만으로 정산 gate를 통과하지 않는다.

## 상태·순서 규칙

상태 하나에 모든 의미를 섞지 않고 세 축으로 저장한다.

| 축 | 상태 |
|---|---|
| allocation | IntentRecorded / DispatchedUnknown / PreparedByAuthority / ReleaseRequested / ReleasedByAuthority / Quarantined |
| runtime binding 각각 | AbsentUnproven / CreatedObserved / StartRequested / RunningObserved / StoppedObserved / RemovedObserved / Gap |
| release assessment | Pending / Verified / Rejected / Unknown |

`PreparedByAuthority`는 profile이 정의한 사실이며 GPU 계산 시작과 동의어가 아니다. `ReleasedByAuthority`도 독립 반환 승인이 아니다. 최종 `ReleaseVerified`는 프로세스/모든 generation/재실행 차단/원본 종료·현재 신뢰 조건을 만족해야 한다. 위 조건의 관측 시각 최대값을 청구 종료로 자동 계산하지 않는다. 선택된 실제 authority profile이 확정한 시작/끝이 없으면 usage publisher는 거절한다.

1. Prepare 전에 container ID가 없어도 의도를 저장한다. authority 원본과 runtime binding을 나중에 연결하며 초기 source/generation이 바뀌면 기존 의도와 합치지 않는다.
2. Start callback만 있으면 StartRequested다. task 실패/응답 유실·POST_START 누락을 Running/종료로 추측하지 않는다.
3. 같은 Pod/container name의 새 runtime ID는 새 RuntimeBinding이다. 기존 running generation이 불명확하면 새 generation에 실행 허가를 내주지 않는다.
4. stop/remove는 해당 runtime generation의 사실이다. 다른 generation·별도 host process·kubelet allocation 반환을 함께 종료하지 않는다.
5. reconnect Synchronize는 현재 상태만 저장한다. 누락된 callback 시각·중간 실행·과거 Open/Close를 재생성하지 않는다.
6. node reboot는 새 source epoch가 필요한 조사 경계다. 이전 boot의 서명·holds는 유지하며 자동 반환하지 않는다.

## 효과 재시도와 callback 멱등

v0.46의 발행 후 lookup-only는 기본값이다. 운영 source가 추가 재시도를 허용하려면 profile이 **source 내부의 durable operation key/결과 재조회/중복 적용 억제**를 검증해야 한다. DRA의 RPC 재호출 요구와 제품의 임의 재apply는 다르다.

CallbackInbox는 먼저 요청 key/hash와 intent를 저장한다. 이미 완료된 같은 요청이면 저장된 응답을 재전송한다. 처리 중이거나 응답이 유실됐으면 실제 source 결과/원본 상태를 조사하며 새 operation ID를 만들지 않는다. 반복 NodePrepare/NodeUnprepare가 같은 Claim UID를 쓴다고 해서 다른 allocation generation까지 같은 동작으로 합치지 않는다. 이후 동일 Claim 재사용은 명시 세대 정책이 없으면 거절한다.

DRA 요청의 Claim UID만으로 “현재 Pod가 내 rank”라고 판단하지 않는다. API의 owner/reservedFor·Pod UID·container resource claim 참조·node placement·중앙 attempt를 함께 검증한다. 변경 중이면 Conflict/Unknown을 남긴다. 응답 성공·checkpoint에서 Claim 없음만으로 과거 사용 종료 시각을 발행하지 않는다.

## 원본·전송·장애 복구

NRI는 args/env/annotations까지 전달할 수 있으므로 권한이 큰 local socket이다. 초기 collector는 크기 제한을 둔 parser로 UID/container/runtime/장치에 필요한 allowlist projection만 영속화하고 args/env/token/임의 annotation 값을 버린다. projection임을 wire 계약에 표시하고 전체 원본 wire 보존을 주장하지 않는다. SHA만 남긴 데이터를 나중에 원문 검증 가능한 자료로 표시하지 않는다.

central 수신은 source 등록/키/epoch/node UID/boot, exact sequence/previous head, raw hash, 현재 source revision을 검사한다. 늦게 도착한 유효 원본 보관과 “현재 실행을 허가할 만큼 fresh함”을 별도로 판정한다. gap/conflict/revocation은 ACK 상태와 조사 상태에 남긴다. GC는 중앙 durable ACK·보존 기간·조사 hold를 모두 만족해야 한다. quota/Credit 반환은 기존 독립 정산 transaction을 재사용한다.

경계 이력 DB 실패는 source가 새 권한을 발급하기 전에 차단돼야 한다. 이미 발생한 effect의 응답 저장 실패는 Unknown으로 남긴다. 관측 전용 NRI plugin은 장애 시 증거 단절을 명시하고 권한 source로 동작하지 않는다. callback 오류/느림이 다른 workload에 미칠 영향은 source 설치 수용에서 별도 측정한다. 시간 제한의 실제 강제 집행은 monotonic deadline·launch 차단·kill 결과 재조회까지 검증한 enforcer에만 배정한다.

## 첫 구현 묶음과 검증 기준

| 티켓 | 구현물 | 통과 기준 |
|---|---|---|
| M-01 | v2 typed identity·binding·capability·세 축 reducer | container ID 없이 Prepare, 생성 실패, 두 generation/충돌, full-device 경쟁을 표현; 기존 v1 서명 재생 불변 |
| M-02 | Python callback inbox·cached receipt·resume port | 같은 callback20회/동시 처리에도 operation1개; effect 전후 crash·result 저장 실패·다른 payload/세대 재사용 격리; DRA 재호출과 lookup-only 구분 |
| M-03 | authority/observation/fence/release 조합 validator | capability 권한 주입·source 철회·새 boot·독립 신원 미충족·한 generation 누락에 usage/반환 거절 |
| M-04 | 단일 writer raw/ACK 보존 계약·API/client/CLI 설계 고정 | raw 없는 hash·역순·중복 충돌·tail rollback·late receipt를 분리; ACK 후에도 hold 유지 |
| P-01 | Python NRI0.11/ttrpc 관측 transport 적합성 | 개발 호스트의 fake peer로 Configure/Register/Synchronize/StateChange·부분 frame·multiplex·timeout·EOF/재접속·크기 한도·민감 필드 제거 검증; live socket 등록0 |
| P-02 | image/manifest 및 [S1 설치 bundle](allocation-source-install-review.md) | amd64/arm64 digest·권한/자원 수·exact diff·도구·실패/삭제 UID guard가 재현 가능해야 설치 검토 가능 |

M-01~03의 로컬 구현·시험은 v0.48에서 완료했다. 실제 authority/transport를 연결하는 후속 구현과 구분한다. P-01은 transport 실험이며 GPU authority 구현 완료가 아니다. 실제 외부 배포 전 P-02의 구체 결과를 검토한다. 중앙 실제 usage publisher의 활성화는 authority/fence 전체 수용에 종속되지만 v2 순수 모델·inbox 구현은 설치 승인을 기다릴 필요가 없다.

## 요구사항 추적

| 요구 | 추가 설계 근거 | 미완료 수용 |
|---|---|---|
| FR-02/03/05·NFR-03 | source별 capability 상한·등록 revision·신원/키/epoch·host socket 권한 분리 | 운영 OIDC·실제 source 신원/우회 방어 |
| FR-07/14/15/26·NFR-01 | 의도/효과·callback 멱등·다세대·단절/재부팅·독립 deadline 경계 | 실제 runtime/노드 장애·복구 |
| FR-16·UR-02 | allocation vs runtime 시간 분리, Unknown/hold, publisher gate | 실제 시작/끝·정수 quota/Credit 수용 |
| FR-49/50/87 | group/attempt/rank↔allocation↔복수 runtime binding | 실제 다노드 모델·복구·invocation |

원본268개 요구의 완료 상태는 변경하지 않는다. 선택형 UI는 이 headless API/CLI 모델의 소비자이며 source 권한/증거 검사를 우회하지 않는다.
