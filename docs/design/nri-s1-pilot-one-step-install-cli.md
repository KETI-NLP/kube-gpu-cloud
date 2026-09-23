# v0.177 S1 pilot receipt-bound 한 객체 설치 CLI

2026-09-23 KST, 기반 `6cc2a95`, schema057.
[v0.176 admission receipt](nri-s1-pilot-admission-receipt.md)를 기존 pinned HTTPS
transport와 CREATE intent/response journal에 연결했다. 새
`gpu-platform-nri-s1-pilot-install-step`은 한 번 호출할 때 다음 객체를 최대
하나만 생성하며, 자동 반복·apply·rollback·회계 경로가 없다.

## 실행 경계

`--execute`는 owner-private registration/target/receipt와 기존 candidate images,
private journal directory, 명시 CA/token, expected subject, 직전
`--expected-event-head`를 요구한다. 처리 순서는 다음과 같다.

1. receipt를 현재 registration·target·manifest·subject에 다시 결합한다.
2. 기존 설치 journal scope의 receipt SHA/subject/attempt를 재검사한다.
3. Unknown intent가 있으면 자격 파일이나 API를 열기 전에 중단한다.
4. 현재 journal head가 caller가 제시한 head와 정확히 같아야 한다.
5. 이미 8개 응답이 있으면 durable history만 반환하고 API에 접촉하지 않는다.
6. 다음 객체가 있을 때만 CA/token을 열고 pinned transport exact scope를 재검사한다.
7. 현재 이름/이전 UID, SelfSubjectReview, 객체별 CREATE access를 재검사한다.
8. 기존 SQLite journal에 intent를 commit한 뒤 non-dry-run POST를 한 번 보낸다.
9. 응답 UID를 journal에 commit하고 현재 GET·사후 신원을 확인한다.

성공 출력의 새 journal head만 다음 호출의 CAS 입력으로 사용할 수 있다. 같은
head로 시작한 경쟁 호출은 하나가 성공한 뒤 다른 하나가 POST 전에 실패한다.
응답 유실은 intent-only Unknown으로 남아 재시작해도 재전송하지 않는다. API
409, 이름/UID 교체, 현재 주체·접근권·Node/namespace/boot drift도 intent 또는
POST 전 가능한 가장 이른 경계에서 중단한다.

## 읽기 전용 복구 상태

같은 CLI의 `--status`는 CA/token이나 expected head 없이 receipt와 local journal만
검증한다. journal hash chain을 한 번 검증한 동일 view에서 head·UID·Unknown을
함께 읽고, `NotStarted`, `Ready`, `UnknownRequestOutcome`, `AlreadyComplete` 중 하나와 현재 head,
내구 응답 UID, 다음 객체를 보고한다. 이 출력은 remote currentness, 설치 승인,
allocation/fence, host/GPU 반환 또는 중앙 회계 증거가 아니다. Unknown은 operator가
보존·조사해야 하며 status만으로 재전송·rollback·Credit/slot 해제가 허용되지 않는다.

8번째 성공의 `create_sequence_complete=true`는 8개 API 응답과 사후 GET이 journal에
보존됐다는 뜻일 뿐 S1 설치 수용이나 물리 GPU 상태가 아니다. rollback은 기존 UID
precondition delete journal을 별도 단계로 실행해야 한다.

집중 **19/19**, S1 관련 29파일(HTTPS transport 포함) **385/385 통과**(경고2)했다.
8단계 재시작, 9번째 무접촉 완료, 응답 유실 Unknown, receipt/subject/manifest/head
drift, scope/권한/이름 충돌, 세 차례 동시 경쟁, read-only status, 실제 pinned HTTPS
port 조합을 합성 시험했다. status는 journal이 없으면 파일을 만들지 않고, 기존
journal은 SQLite read-only mode로 연다. 전체 **4,609건은 수집만** 했다.

현재 H200은 전용 v2 target·두 namespace·비공유 Node·완전한 좁은 권한과 pullable
digest/host rollback 범위가 없어 CLI를 live 실행하지 않았다. 실제 cluster/host/
GPU/managed DB/보존 DB/중앙 회계 변경은 0이다. 다음은 정확한 격리 대상에서 먼저
admission receipt를 만들고, 매 단계 명시 head로 8객체 canary를 진행한 뒤 기존 UID
rollback chain과 source 원문·head/ACK/replay→기존 중앙 usage/release·원장·Credit을
수용하는 것이다. S1 `NotReadyForApproval`, P1-O3/V1/V2·P2·P3 미수용이다.
