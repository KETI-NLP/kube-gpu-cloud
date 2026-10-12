# NRI handoff의 사전 node pin·최초 관측 순서 — v0.584

기준 `33b0bb5` / schema062. [같은 설치/source8](independent-source-first-acceptance-v0583.md)를 그대로 사용한다. [검증](../evidence/nri-prior-node-pin-v0584-2026-10-12.json)은 로컬 보정/합성 graph와 실제 GET/TLS/RO helper/DB READ ONLY를 분리한다. 실제 제품v579/source03df041·a33/payload708·source revision1×8은 유지했고 이번 보정은 제품/host에 설치하지 않았다. 첫 배포판은 미완료다.

## 구현: 선택한 노드의 사전 신원 재검사

`current_lws_snapshot`이 `workstation1`을 고정하고 현재 GET의 UID/boot/runtime을 이전 pin과 대조하지 않았다. `expected_node={name,uid,boot_id,runtime}`를 필수로 받아 현재 node의 네 필드·Ready·삭제 부재를 확인한다. 선택 노드는 기존 exact 두-rank graph에 포함돼야 하고 current Pod 목록도 정확히2개여야 한다. pin 생략/불완전·잘못된 타입/UUID/runtime은 거절하며 현재 GET에서 새 pin을 자동 채택하거나 workstation1로 fallback하지 않는다.

기존 namespace/LWS UID·annotation/manifest·observedGeneration/Available·Pod UID/rank/attempt/node/Running/Ready/실제 CID 검사는 그대로다. signed live binding의 node4필드·canonical body·기존 profile/wire·observer 권한·중앙 회계는 변경0이다. source/key 생성은 이 검사 이후 기존 private creator에서만 수행한다.

기존 LWS 시험 도구는 `--nri-node`를 이미 고정한 두 rank의 노드 중에서 선택한다. 최초 preflight의 UID/boot/runtime을 별도 `nri_node_pins`에 보관하고 handoff 직전 새 GET을 그 pin에 대조한다. 기존 user-workload binding의 `nodes` wire에는 boot/runtime 필드를 추가하지 않았다. 이 legacy CPU 도구는 자체 namespace를 생성하는 시험기이므로 **이번 같은 설치의 실제 사용자 여정으로 실행하지 않았다.**

## 발견한 필수 시작 순서

현재 live handoff는 Available LWS와 Running/Ready engine의 실제 CID를 요구한다. 따라서 **첫 Create/Start 전에 observer를 준비하는 단계가 아니다.** 이를 무시하고 먼저 실행한 뒤 등록하면 누락한 최초 이벤트를 소급할 수 없다. 원래 observer는 Pod UID allowlist로 범위를 제한하므로, 다음은 실제 Submitted LWS/scheduled Pod UID·사전 node pin에 묶는 **별도 versioned prospective binding**이다. 미래 CID/Pod UID를 invent하지 않고 기존 strict live bundle을 그대로 보존해야 한다. 이후 원래 NRI callback의 실제 CID와 기존 불변 link/current 심사로 연결한다. prospective metadata도 allocation/fence 권위가 아니다.

이는 코드에서 확인한 실행 순서 의존성이지 실제 NRI 수용이나 새 권한 승인이 아니다. source8를 다시 만들거나 먼저 GPU를 실행한 뒤 역사 Start를 backfill하는 방식으로 대체하지 않는다.

## 시험과 실제 보존

신규25는 AMD/ARM 각각 같은 사전 pin→private bundle, 입력 불변·false 권위, node name/UID/boot/runtime 교체/누락/삭제, Pod 목록 추가/누락, 불완전·잘못된 pin, graph 밖 node·pin 없는 fallback 거절을 검증한다. 최종 관련7파일 **262 수집/실행/통과**, JUnit137.177초·동일 source/collection-JUnit literal ID exact·failure/error/skip0·경고2다. 기존 stage/relay/유실·ACK/재시작/outbox 경쟁/node binding 회귀를 포함한다. 집중44는 최종262에 합산하지 않는다. 전체583파일 **16,812 수집만/전수 실행0**이다. 새 /tmp PG 종료·보존35DB 접촉0이다.

실제 현재 scope13·제품4/Secret/API·node UID/boot/runtime/helper·원래 source8/epoch·old/new file SHA를 GET/TLS CLI와 original RO helper로 확인했다. native DB verify-full/password REPEATABLE READ READ ONLY는 같은 allocation2/release6·Failed/Done·scope11, **observation source/session/batch/archive0**·group/계량/정산/usage/ledger0을 확인했다. 기존 두pilot·Unknown hold180/CreditExposureUncertain 보호는 그대로다. 신규 Pod/observer/NRI socket/source/key/epoch/RBAC/host/GPU/DB 쓰기0이다. raw Node annotations/args는 public 증거에 내보내지 않았다.

SQL/lock63·원본11/frozen45/native70·서명 이력·source1,539 중 구현/시험3파일 외·직전52증거/private9,915를 보존했다. 초기 fixture wrapper와 per-arch evidence title lookup은 시험/원격 효과 전에 거절됐고 고정 원본 title로 보정했다. static7종 중 mypy는 **수정 target2파일/`--follow-imports=silent` 범위만** 통과했다. 기본 mypy는 수정하지 않은 의존 script3파일의51오류로 실패했다. 그 실패를 global typecheck 성공으로 보고하지 않는다.

## 다음 개발·시험

**같은 v0580/Ready13/a33/source8**에서 prospective NRI preparation의 versioned 계약·실제 scheduled graph/사전 node pin·CID 미생성·실패/경쟁/재시작을 구현한다. 예약 전 original live native custody→같은 설치의 공식 Draft/current placement/admission→실제 Submitted LWS/scheduled Pod UID/member→prospective observer/publisher Ready→first whole/GPU와 실제 raw/headACK/응답 유실·재전송·재시작/current→독립 native 반환/기존 비영 정산·다중 노드→same P2/P3/RC/최종 전수 순이다. 실제 live/권위/정산은 미완료며 source 재준비/회전·legacy CPU 새 namespace·역사 backfill·선택 기능·같은 승인 재질의로 대체하지 않는다.
