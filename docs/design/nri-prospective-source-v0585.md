# CID 이전의 prospective NRI source — v0.585

기준 `a3f419a` / schema062. [사전 node pin·시작 순서](nri-prior-node-pin-v0584.md)를 구현에 연결했다. [검증](../evidence/nri-prospective-source-v0585-2026-10-12.json)은 로컬 TEST graph/peer·새 /tmp PostgreSQL과 실제 pilot의 읽기 보존을 구분한다. 실제 제품v579/source03df041·a33/payload708·native source8 revision1은 유지했고 새 코드는 **미설치**다. 첫 배포판은 미완료다.

## 계약과 구현

새 `gpu-platform-nri-prospective-lws-binding/v1`은 Submitted group과 실제 caller GET의 namespace/LWS/정확한 두 scheduled Pod UID·rank/name/node·manifest·사전 node name/UID/boot/runtime을 대조한다. node는 Ready·삭제 부재여야 하고 group/Pod 교체·삭제·rank/attempt/manifest drift·graph 밖 node를 거절한다. CID를 만들거나 null placeholder로 넣지 않는다. 기존 `gpu-platform-nri-live-lws-binding/v1`의 Available/Running/Ready/실제 CID 조건은 그대로다.

| 항목 | 기존 live | 새 prospective |
| --- | --- | --- |
| graph 단계 | Available/Running/Ready | Submitted/Pending의 scheduled scope |
| Pod 선언 | 실제 CID 포함 | rank/name/UID/node만, CID 필드 없음 |
| 신원 | 사전 node pin 재검사 | 같은 사전 node pin 재검사 |
| 과거·물리 권위 | 수용하지 않음 | `historical_coverage=false`, 물리 부재/fence/회계/반환/실행 false |

현재 Pod/초기·ephemeral container에서 CID·running/terminated·lastState·restart·ready/started를 관측했으면 prospective 준비를 거절한다. 누락된 status/CID를 허용하는 경우도 **관측 scope일 뿐 NeverAllocated/재실행 차단/과거 미실행 증명이 아니다.** source는 실제 observer가 포착한 이벤트만 다룬다. 초기 Sync/Snapshot·LocalClose/Gap을 역사 Create/Start나 연속성으로 바꾸지 않는다.

기존 공통 FIRST private creator·mode700/600/O_EXCL/fsync·canonical registration·서명key 검증을 재사용했다. 새 계약은 기존 `nri-observation-v2` wire와 Pod UID allowlist·기존 stage/source/원문 outbox·중앙 intake/head/ACK 경로를 사용한다. source 원문·구버전 binding은 덮어쓰지 않고 partial leaf/경쟁 패자는 보존·거절한다. 새 account/endpoint/SQL/native allocation·fence 권위는0이다.

## 공식 private CLI와 호출 책임

`python -m gpu_platform_agent.nri_prospective_registration --check PRIVATE_CONFIG`는 key/leaf를 생성하지 않는다. `--prepare`는 기존 creator로 처음 한 번만 생성하며 기존/partial source를 재생성·채택하지 않는다. config는 owner-private bounded strict JSON으로 `directory`, `cluster_uid`, `build_digest`, `principal`, `snapshot`만 받는다. 두 mode 모두 경로/신원/build/principal·snapshot을 효과 전에 검증하고 오류는 고정 type-only 문자열로 비밀을 숨긴다.

이 CLI는 네트워크 GET이나 source API 등록을 대신하지 않는다. caller는 같은 현재 사용자 group/권한·실제 LWS/Pod UID와 사전 node pin을 공식 API/native GET에서 얻고 stage/socket 직전에도 현재성을 검사해야 한다. TEST/사본 snapshot을 실제 authority로 승격하지 않는다. 미래 Pod UID/CID를 작성하는 API가 아니다.

## 로컬 실패·경쟁·재시작 수용

신규63은 양 노드의 CID 없는 private binding·입력 불변·교체/삭제/이미 live인 graph·status 타입/과거 container 관찰·범위 drift 거절, stage 원래 key/registration의 정확한 재개방, 경쟁 creator1승/기존 leaf 재생성0, 쓰기 중단 partial 보존, history/CID/권위 승격·legacy relabel 거절, CLI 전체 입력 검사를 포함한다.

통합 TEST는 같은 prospective key·기존 wire로 빈 Synchronize 다음 scripted Create/Start callback에서 처음 CID를 얻었다. 기존 sink가 callback ACK 전에 원문을 기록하고, **새 /tmp PostgreSQL 기존 intake**로 Configure/Sync/Create/Start/Gap5개를 전송했다. 첫 중앙 commit 뒤 응답 유실→원래 outbox 재시작→receipt lookup을 사용해 POST 총5/ACK5·두 번째 flush delivered0·중복0·usage/ledger0을 확인했다. 원래 LocalClose Gap과 false 권위를 보존했다. 이는 TEST protocol/local DB 증거이지 실제 클러스터 allocation/반환/정산이 아니다.

최종 관련11파일 **453 수집/실행/통과**·JUnit156.301초·동일 source·failure/error/skip0·경고2다. collection/JUnit **452 literal ID 동일 + 기존 epoch UUID4 parameter1 계약 대응**이며 import 때 random ID가 생기는 그 기존 TEST만 literal 동일이라고 보고하지 않는다. 전체584파일 **16,875 수집만/전수 실행0**이다. 초기94/TEST 필드명1 실패·94/fixture import1 setup 오류·집중95·source drift 관련441은 보존하며 최종453에 합산하지 않는다. 새 /tmp PG는 모두 종료했고 보존35DB 접촉0이다. 이번 mypy는 수정 package2개만 검사하며 전체 script 타입 검사나 v584의 unchanged dependency51오류 수정을 포함하지 않는다.

## 실제 보존과 다음 실행

GET/installed TLS CLI·original RO helper·native DB TLS READ ONLY로 같은 제품4/Secret/Ready13/scope11·node/helper·원래 native source8/epoch·파일 SHA와 기존 두pilot/Unknown hold180 보호를 유지했다. allocation2/release6·Failed/Done만 그대로 있고 observation source/session/batch/archive·group/계량/정산/usage/ledger0이다. 신규 Pod/observer/NRI socket/권한/host/source/key/epoch/GPU/DB 쓰기0이다. SQL/lock63·원본11/frozen45/native70·서명·기존source1,539 중 기존 factory1파일 외·신규 module/TEST2의 현재source1,541·직전53증거/private10,021를 보존했다.

다음은 **같은 v0580/Ready13/native source8 신원**을 유지하면서 이 필요한 parser/stage 보정을 coherent offline 공급에 반영한다. 옛 payload/ELF를 최신으로 재표시하거나 hot patch하지 않는다. 실제 producer/build binding이 바뀌는 경우에만 기존 same-ID CAS로 새 epoch를 연결하고 옛 원문을 보존한다. 또 별도 설치/scope/source ID 준비를 반복하지 않는다. 예약 전 original native custody→같은 설치 공식 Draft/current placement/admission→actual Submitted/scheduled Pod/member→prospective observer/publisher Ready→first Create/Start/GPU·actual raw/headACK/유실·재전송·재시작/current→독립 반환/기존 비영 정산·다중 노드→same P2/P3/RC/최종 전수다. 실제 GPU/관측/정산과 첫 배포판은 미완료다.
