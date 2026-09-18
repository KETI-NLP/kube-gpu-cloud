# v0.48 할당 생애주기·내구 callback 구현 계약

2026-09-18. [v2 설계](allocation-lifecycle-v2-design.md)의 M-01~03을 로컬 Python 구현·시험으로 연결했다. 실제 노드 source·transport·중앙 등록/ACK·사용량 발행은 다음 범위다. 학습과 추론의 공통 할당 모델이며 특정 scheduler에 의존하지 않는다.

## 구현과 모듈 경계

- [evidence 모델](../../packages/evidence/src/gpu_platform_evidence/allocation_lifecycle.py): 불변 NodeScope/SourceRegistration/AllocationIdentity/ClaimBinding/RuntimeBinding, allocation/runtime/release 세 축, fixture evidence 조합 검사. 서버/DB/Kubernetes 의존성이 없다.
- [agent callback inbox](../../packages/agent/src/gpu_platform_agent/callback_inbox.py): CallbackRequest/CallbackSource port, canonical request/response, source epoch/revision별 SQLite 내구 저장소. source apply/lookup을 주입하며 runtime 동작을 직접 구현하지 않는다.
- [모델 시험](../../tests/test_allocation_lifecycle.py)과 [내구·경쟁 시험](../../tests/test_callback_inbox.py): 실제 로컬 SQLite·프로세스 종료·동시 호출을 검증한다. 실제 GPU 또는 NRI callback 실측으로 계산하지 않는다.

제품 의존성·기존 v1 서명/CLI·OpenAPI·중앙 schema031·학습 adapter·Credit 원장은 변경하지 않았다. Python API로 재사용할 내부 라이브러리다. 새로운 공개 REST/CLI 명령은 이번 범위에 넣지 않았다.

## M-01 데이터·상태

AllocationIdentity는 container ID를 요구하지 않는다. 한 full GPU UUID·한 Pod/rank/container name을 고정하며, runtime 생성 후 별도 RuntimeBinding을 붙인다. 동일 container ID 또는 restart generation을 다른 내용으로 덮어쓰지 않는다. 시작 전 callback은 StartRequested이고 PostStart가 있어야 RunningObserved다. stop/remove는 해당 generation만 종료한다.

이전 runtime이 Running/StartRequested/AbsentUnproven/Gap인 상태에서 새 generation이 나타나면 그 기록을 보존하고 할당을 Quarantined로 둔다. callback 누락/역순/충돌과 reconcile에서 처음 발견한 상태는 Unknown이며 과거 시작 시각을 만들지 않는다. 이벤트 sequence는 이 로컬 모델에서 **authority는 allocation별, runtime은 binding별**이다. source 전체 session/sequence를 이 스트림으로 변환하고 원본 전체 순서와 대조하는 일은 P-01/M-04의 책임이다.

`admit_identity`는 보존 상태 집합을 입력받는 순수 fixture 검사다. 같은 node UID/device의 과거 boot도 사용 중으로 본다. 모델의 완전한 fixture 반환 검토를 통과한 경우에만 fixture 장치 재사용을 표현할 수 있다. 실제 quota를 반환하는 함수가 아니다. 전체 Claim의 복수 Pod 소유나 Claim UID의 다른 할당 세대 재사용은 거절한다. 현재 ClaimBinding은 검증된 참조를 입력받는 모델이며 실제 Kubernetes reservedFor/Pod claim 참조/배치 검증 adapter는 아직 없다.

## M-02 callback 내구·재전송

source+epoch+allocation ID/generation+verb를 operation key로 삼는다. authority의 안정적인 callback ID도 본문에 고정하여 같은 key의 다른 요청은 Conflict다. runtime callback은 source가 부여한 session/sequence ID를 key에 추가한다. JSON key 순서의 차이는 canonical 인코딩 단계에서 해소해야 하며 wire는 canonical object만 받는다.

1. Intent를 commit한 뒤 Dispatch를 commit한다. 그 뒤에만 source.apply를 호출한다.
2. 같은 요청의 Result가 있으면 저장된 응답 bytes를 그대로 반환한다. 새로운 호출·결과 재생성은 없다.
3. Dispatch만 남았으면 source.lookup만 호출한다. 조회 결과가 없거나 조회가 실패하면 효과의 성공/실패를 추측하지 않는다.
4. Intent까지만 남았다면 최초 Dispatch/apply가 가능하다. dispatch 이후 효과 호출 직전 죽은 경우도 재apply하지 않는다.
5. effect 이후 Result 저장 실패는 Dispatch 상태를 남긴다. 독립 source의 내구 결과를 조회하여 복구한다.
6. 같은 key의 다른 본문이나 잘못된 결과의 binding은 Conflict를 append하고 inbox 전체를 격리한다. 과거 결과는 snapshot에서 보존한다.

SQLite DELETE journal/synchronous EXTRA, 불변 identity/event trigger, hash chain, owner-only 디렉터리/파일, OS flock와 thread lock을 사용한다. 동일 inbox에 대한 20개 thread/20개 독립 spawn 프로세스가 같은 요청을 보내도 apply는 한 번이다. 효과 호출 중에는 DB transaction을 열지 않지만 source 단위 writer lock은 유지한다. 현재 이력 검증은 전체 journal을 순회하므로 운영 처리율/지연 최적화가 완료된 저장소가 아니다. 느린 callback에 대한 live NRI 지연 예산은 아직 검증하지 않았다.

저장 상한은 event10,000개, 원시 request/response 각각64KiB, 이력64MiB다. 기존 source epoch/revision과 다른 등록으로 재개방하지 않는다. 읽기 snapshot은 실행·정산의 권한을 부여하지 않는다. root/같은 사용자에 의한 전체 유효 DB rollback 방어, 중앙 trusted head/ACK·GC·source 등록 갱신은 M-04 이후다. 이 로컬 chain은 v1의 서명 envelope를 대체하지 않는다.

재시도 허용 flag는 제공하지 않는다. 현재 고정 profile 중 durable source 재apply를 검증한 것은 없으므로 기본 lookup-only다. DRA의 반복 RPC를 연결할 때에도 Claim UID만으로 다른 세대를 합치거나 새 operation으로 재발행하면 안 된다. inbox는 operation 저장소이며 장치 admission 검사를 대체하지 않는다. 실제 authority adapter는 승인된 identity와 원자적인 device ownership을 검증한 뒤 이 port를 호출해야 한다.

## M-03 권한·반환 조합

capability는 구현 고정 상한 이하만 등록할 수 있다. observation profile은 allocation/physical release/deadline/accounting capability를 주장할 수 없다. 등록 fingerprint는 scope·revision·epoch·build/key·principal·authority binding·device 집합·capability·revocation을 포함한다. 사용자 JSON을 source 등록 API로 수용하지 않는다. 현재 등록은 신뢰된 로컬 Python 호출자가 주입하는 fixture 값이다.

반환 검토는 같은 allocation/scope, 현재 네 등록의 fingerprint, authority 최종 event와 모든 runtime head, 모든 generation의 종료, freshness·실제 차단/deadline·프로세스 부재에 관한 입력을 대조한다. authority/observer/fence/witness의 source ID·principal·public key가 모두 달라야 하며 authority binding은 같아야 한다. 일부 generation 누락·boot/revision/epoch 변경·철회·근거 부족은 Unknown이다. 재평가 가능한 assessment_issues와 구조적 이력의 issues를 분리하여 새 freshness 근거로 검토를 재개할 수 있지만 과거 Gap/충돌을 지우지는 않는다. 새로운 authority/runtime 사실이 생기면 이전 검토를 Pending으로 돌리고 새 head에 대한 검토를 요구한다.

이 입력이 실제 source에 의해 검증되었다는 운영 인증은 아직 없다. 모든 조건을 갖춘 **fixture**만 모델의 release=Verified가 된다. 그때도 `release_verified`, `accounting_eligible`, `execution_enabled`는 항상 false다. 실제 서명 원본/parser/provider 검증·독립 deadline·물리 반환의 수용 없이 이 모델을 공개 실행·Credit 해제에 사용할 수 없다.

## 검증과 다음 묶음

신규80개 시험: 모델51개, inbox29개. container 생성 전 prepare, 실패/복수 generation, GPU 경쟁, Claim 공유/재사용, 권한 상한, 네 source 각각 revision/epoch/boot/철회, 독립 주체·모든 generation coverage를 검사했다. 실제 process 종료6지점(Intent/Dispatch/effect 전후/Result 전후), DB 저장 실패3지점, 20동시 process/thread, 응답 유실·재개방·payload 충돌·불변 저장도 검증했다. 전체 회귀·정적 검사·패키지 결과는 [실행 증거](../evidence/allocation-lifecycle-v2-2026-09-18.json)에 기록한다.

다음은 P-01 Python NRI/ttrpc fake-peer 적합성과 M-04 raw/head/현재 registration/ACK 계약을 한 묶음으로 이어간다. P-02 실제 image/manifest·권한·rollback 검토 전 live NRI 등록은 하지 않는다. [학습 Volcano 통합](volcano-training-integration.md)은 별도 명시 티켓으로 유지한다. 클러스터 GPU 시험은 fresh preflight와 기존 공간 준비 조건을 따른다.
