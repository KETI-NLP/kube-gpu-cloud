# 실제 중앙 준비·경로 거절 복구와 예약 전 정책 집합 검사

2026-10-31 · 기준 `5025ba35` / v0.829 후속 / schema066.
[검증](../evidence/operating-route-admission-current-2026-10-31.json).

두 노드의 원래 준비 수명에서 **실제 중앙 reserve/prepare와 경로 정책 CAS3개**까지 진행했다.
경로 등록은 gateway API 계정의 읽기 권한 누락으로 거절됐고 시작 요청은 하지 않았다.
누락 권한과 별도로 확인한 중복 client 정책 구성을 보완했다.
**사용자 LWS/GPU 실행·NRI 원문 연결·독립 반환·비영 정산의 수용은 아직 아니다.**

## 실제 시도와 중앙의 미전송 취소

현재 cluster/subject·두 node/helper/boot·pilot·quota·원래 정책을 확인했다.
완료한933 설치/FIRST/cache/mount·현재 두 관측 이미지·native14 범위를 재사용했다.
보존 route 슬롯과 namespace webhook coverage·비구속 quota/Credit 확인을 단기 자격 발급 전에
마쳤다. 새 holder2/exact egress2·각 TLS3peer 검증 후600초 자격과 원래 packet2를 전달했다.
두 원래 bootstrap/S1 metadata/미래 Go child 이미지 준비를 수용하고 같은 FD/부모를 유지했다.
workstation1의 준비가 더 오래 걸렸으나 같은 handle로 관찰했고 재전송/재시작하지 않았다.

기존 중앙 API로 Draft `b82a1639-bccb-4102-9bce-333ed9d4e718`을 reserve1/prepare1했다.
실제 Group은 `7aedd0cd-6c72-408e-b00e-e3792c99942d`다.
원래 UID/RV 조건으로 실제 Group에 맞춘 NetworkPolicy3개를 적용했다.
route 등록1회가 `ServingScopeUnavailable`/503이었다. route 성공 응답과 start intent는 없고
원래 sequence의 activated/started 집합도 비어 있었다. NRI source/epoch/publisher 생성0이다.
이 시도는 수정 전 admission 함수의 실제 결과이며, 수정 후 전체 실행 성공으로 표시하지 않는다.

중앙 이벤트는 `Prepared`와 `StopRequested(reason=TimedOut)` 두 개다.
기존 worker는 start-before30초 만료 시 **중앙 unissued 검사**를 거쳐 미전송 Group을
Stopped로 전이했다. 이 검사는 Pending/Preparing/Held·미발행 command·usage/ledger/
execution object 부재 등을 중앙 transaction에서 확인한다. 단순 timeout/Pod404로
Unknown을 환불한 것이 아니다. 운영자가 보낸 정상 stop1회는 이미 Stopped여서
`AlreadyStopped`/409로 거절됐다. 재전송·SQL·임의 해제는 없었다.

실제 최종 상태는 배포 rev4/Stopped·reservation_active=false, Group Stopped·lws_uid=null·
reservation_released=true·**release_verified=false**다. 해당 hold의 초기180 microcredits는
Released·finalized0이며 source/latest_report는 없다. 이는 미전송 예산 취소이지 비영 정산이나
GPU 반환 증거가 아니다. 과거 다른 Unknown/hold/slot을 변경하거나 새 프로젝트로 우회하지 않았다.

두 원래 port에 close를 각1회 요청하고 `NativeExecutionCredentialsClosed`·exec exit0 둘을
확인했다. 원래 FD 종료/namespace 복원/자격 제거=true,
no_runtime_attempt=true·no_S1_or_GPU_effects=false·normal_route_restoration_checked=false다.
자기 holder2/egress2만 UID/RV 정리·노드의 해당 Pod mount 부재/빈 stage 확인·두 S1 원래
header/head/operations0 readonly 보존까지 완료했다. API 부재/빈 S1/종료를 물리 권위로 올리지 않는다.

## 원인과 구현

gateway API의 **자체 projected 계정**으로 정확한 HTTP 상태를 확인했다.
자기 namespace의 NetworkPolicy LIST가403이었다. 기존 route 검증은 해당 namespace의
완전한 정책 집합을 읽어 검사한다. 관리자 kubeconfig의 높은 권한이나 GPU 종류 문제가 아니다.
탐색용 quota/LimitRange LIST403은 실제 계약의 지정 GET과 다르므로 필요한 권한으로 확대하지 않았다.

`release_pilot_serving_gateway.network_policy_read_rule()`은 해당 namespace의
`networking.k8s.io/networkpolicies` **get/list 두 verb만** 작성한다.
새 설치의 기존 Role에 이 규칙을 포함한다. `network_policy_reads(plan)`은 기존 설치용
별도 Role/RoleBinding2를 같은 gateway namespace·기존 route SA에만 작성한다.
실제 보완은 기존 create-only Installer의 별도 불변 journal로 수행해 원래 Role/Binding/
설치 receipt를 수정하지 않았다. 현재 namespace/SA/API Pod UID·full spec·원래 node/peer/
operator 권한과 기존 승인 영향을 대조했다. watch/변경·Secret/exec·ClusterRole·host 권한을
추가하지 않았다. 실제 자체 자격으로 **필요 의존 GET25개=200**, NetworkPolicy SSAR는
get/list2허용·watch/create/update/patch/delete/deletecollection6거절을 확인했다.

또한 이번 client 슬롯을 기존 `gateway-client`와 별도로 만든 구성에는 정책이2개 남았다.
이는 기존 exact policy-set 계약이 요구하는1개와 다르다. 이 두 번째 문제는 실제 inventory와
기존 verifier/새 fixture 시험으로 확인했으며 **두 번째 route POST 실패를 실행한 것은 아니다**.
이미 존재하는 bootstrap client 정책 자체를 원래 UID/spec의 CAS 대상으로 사용해야 한다.
검사를 풀거나 bootstrap allow 정책을 추가 허용 목록에 넣지 않았다.

`admit_user_serving.check_policy_slots()`를 placement/webhook 확인 뒤 **첫 reserve 전**에
연결했다. 현재 namespace UID/Active와 완전한 NetworkPolicyList·UID/이름/중복/삭제 상태·
사전 검토 spec hash를 확인한다. 사용자 namespace는 선택 route 정책과 기존 pinned baseline만,
gateway namespace는 선택 client1개만 허용한다. 새 Group/Pod/미래 UID를 만들지 않는다.
이는 GET-only 사전 검사이지 lease/캐시된 입장 권위가 아니다. 이후 각 효과의 원래 current,
UID/RV CAS 및 서버의 실제 Group 전체 정책 검사는 그대로이며 경합을 숨기지 않는다.
기존 모델 사전과 새 inventory 사전의 타입도 명시했다. 별도 권위/회계기는 없다.

## 실제 보완·보존한 다음 입력

실제 Stopped/미전송 이력과 두 원래 exit0을 확인한 뒤, 자기 사용자 정책2개만 UID/RV/
full-spec test·server dry-run·CAS로 원래 deny-only 슬롯에 복원했다.
이번에 잘못 추가한 자기 client 정책1개만 원래 UID/RV로 삭제했다.
**기존 `gateway-client` UID/spec은 변경하지 않았다.** 다음 route pin은 이 원래 client를
가리킨다. 보정 후 공개 GET-only 함수로 사용자 정책3/default baseline 포함·gateway 정책1 및
webhook coverage를 실제 확인했다. 원래 system 정책3·Failed Pod·quota spec/used0·pilot은 유지다.
추가한 읽기 전용 Role/Binding2와 사용자 슬롯2·namespace 라벨은 보존한다.

Stopped 배포를 Draft로 되돌리거나 같은 creation key replay로 부활시키지 않았다.
기존 API 계약에는 이 terminal intent의 재시작/수정이 없으므로, 같은 프로젝트·pool·정책·
프로그램·각1GPU/1CPU/1Gi/60초의 후속 불변 Draft를 공식 API로 준비했다.
새 실제 배포 `a3c6ce13-a3e9-49f3-8658-818b6a7e3561`은 **Draft rev1/미예약**,
새 실제 placement `83711072-4625-47f2-8499-ab4a5233eba1`은 generation1이다.
같은 원래 runtime scope/pin/gateway를 유지한 현재 placement-check를 통과했다.
이는 준비일 뿐 native owner/새 source/예약/실행/물리 권위가 아니다. 이전 Stopped와 hold 이력은 보존했다.

## 시험과 증거 수준

최종 동일4,667 소스 SHA에서 관련10전체파일은 소스/별도 기존933 설치 환경 각각
**362수집/362실행/362통과**, JUnit 사례 일치·실패/오류/skip/잔여 TMP PG0·합산0이다.
네트워크/입장4파일189·원래 driver/실패 복구3파일81·gateway/catalog/RBAC3파일92의 합이다.
신규25는 읽기 규칙/범위·원래 create-only replay/UID·rules drift·기존 verifier의403/추가 정책
거절12와 예약 전 거절/재시작3·inventory 정상/변조10이다.
전체 **33,711은 수집만/전수 실행0**·기존33,686 ID 유지·추가25다.
Ruff/format4·원래 package map의 scoped mypy2·diff를 통과했다. Go 시험/새 build/import/host 설치0이다.

예비85통과는 최종에 합산하지 않았다. 이후4파일의 양 환경189실행/188통과/1실패는
더 이른 hash 거절을 예약 후로 기대한 TEST 하나였고, 타입 명시/그 기대값 수정 중 소스도 바뀌었다.
그 실행과 중간 혼합 SHA 묶음은 최신 통과로 쓰지 않았다. 마지막 소스를 다시 고정해 전체10파일을
각각 새로 실행한 결과만 최종362로 기록했다. 검사·시간·권한을 완화하거나 실패 사례를 제외하지 않았다.
진단 wrapper의 모델 import/옛 catalog 경로 오류도 별도 보존했고 실제 native/admission을 재시도하지 않았다.

audit351·직전285/이전330·291·198·184·288·781 SHA와 참조를 대조했다.
SQL001..066/uv.lock/원본11/동결45/역사적 서명 원문·제품933/ceaac SHA·source/key/epoch는 유지다.
보존35DB 미접촉·로컬 DB는 새 `/tmp`만 사용했다. 자격/Secret/키/원문/private packet/DB를
출력·커밋하지 않았다. private metadata·원래 operator transcript와 S1 이력은 보존한다.

## 다음 필수 개발·시험

P1-O3/R2는 위 **새 Draft/placement**와 보정 route pin을 사용한다.
현재 읽기 권한/정확한 정책 inventory·namespace coverage·source/pin/공간을 자격 발급 전에 확인하고,
새 명시적 원래 양쪽 startup → 기존 reserve/prepare/실제 client UID CAS/route/start → LWS/member →
NRI raw/headACK/current·응답 유실/재전송/재시작 → 원래 native bind/activation/Run·GPU/사용자 TLS·
독립 allocation/반환·기존 비영 원자 정산·지원 다중노드를 실제 수용한다.
현재30초/60초 계약은 유지한다. 미측정 단계를 불가능하다고 단정하거나 시간 연장으로 우회하지 않는다.
완료 설치/이미지/권한 보완을 반복하거나 닫힌 FD·만료 packet·옛 S1·Stopped intent를 채택하지 않는다.
이후 동일P2 공식 사용자 여정 → P3 배포/장애/복구/RC·최종 전수는 잔여다.
**첫 배포판 미완료·physical_backing_verified=false**다.
