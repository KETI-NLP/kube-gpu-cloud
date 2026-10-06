# v0.367 — 원래 store 쓰기 전 동일 Pod/LWS 검사

2026-10-06 KST, 기준 `d620539`, DB schema062.
[검증](../evidence/runtime-prestore-member-graph-v0367-2026-10-06.json).

## 순서 보정과 기존 계약

기존 original graph는 원래 daemon receipt를 받은 뒤 실제 Pod/LWS의 소유자·spec을 검증했다.
receipt 이전 `current()`는 original identity/policy/transport만 검사하므로 원래 CNI metadata 결합
시점에는 중앙 권한 검사만 있었다. 실제 member가 잘못되면 snapshot/store 뒤에야 거절될 수 있었다.
새 권한 조건 대신 동일 검사를 앞에서도 재사용한다. 새 CID·receipt·Ready·allocator·회계기는 없다.

`OriginalMemberGraph._member_graph(pod_name)`는 기존 accepted graph의 검사를 그대로 추출한다.
namespace/cluster UID·node UID/architecture·RuntimeClass UID/handler·LWS UID/spec/rank template·
Pod UID/name/labels/node·engine image/spec·금지 host flags·LWS environment projection·stateful
소유자 사슬·Pod/LWS 재읽기를 유지한다. accepted `current()`도 이 동일 함수를 호출한다.

`before_store(pod_name)`는 아직 attempted/receipt/CID 결합이 없는 `SandboxMemberTarget`만
검사한다. original policy/transport를 전후 대조하고 실제 graph를 조회하되 attempted/receipt를
만들지 않는다. Pending Pod를 허용하며 Ready를 새로 요구하지 않는다. graph 자체는 신원 검사이고
native/allocation/fence 권한이나 creation lease가 아니다.

`OriginalSandboxMemberPreparation.before_store`는 기존 **same creator lease → metadata mutex**
순서 안에서 중앙/current 검사 → 동일 graph 검사 → 중앙/current 검사를 수행한다. 실패하면 두
lock을 놓기 전에 준비를 lost로 소모한다. 실제 객체를 고쳐도 새 admission으로 되살리지 않는다.
구체 original graph만 허용하며 기존 signed Owned 복구는 이 fresh 경로를 사용하지 않는다.
기존 accept/current/복구 methods·immutable composition/policy·중앙 회계는 변경하지 않는다.

`OriginalSandboxCNI.bind`는 닫힌 original metadata 검증 뒤 이 검사를 호출하고 그 다음 원래 netns
FD/CID를 결합한다. 이전 선행 중앙 검사는 위 wrapper로 옮기고 FD IO 뒤 기존 current/중앙 검사는
유지한다. 실패는 준비를 소모할 뿐 CNI namespace·native task·Unknown/Credit을 삭제/해제하지 않는다.

원래 v5 Go hook은 MkdirAll/NewSnapshot/NewContainer/NewTask 전에 Python producer를 호출한다.
그러나 **그 이전 CNI/netns 생성은 이미 있을 수 있다**. 이번 검사는 store 쓰기 전 검사이지 모든
daemon 효과 전 검사나 자동 CNI cleanup/fence가 아니다. 응답 유실/부분 원문·native/Owned 복구는
기존 source/서명 경로를 그대로 사용한다. RPC IO 중 metadata mutex를 보유하는 새 context는 없다.
Go/native pair·protobuf·CRI client·launcher·OS unit·signed key/journal은 추가하지 않는다.

## 실제 pilot의 독립 증거 대조

07:36:56 UTC의 actual 검사는 현재 cluster/subject·namespace·두 node UID/boot/Ready·API Pod
UID/image350·exec 권한을 전후 확인한 읽기 전용 검사다. 기존 API 역할과 verify-full TLS/password·
READ ONLY 거래 및 API TLS live/ready200만 사용했다. credential 출력/회전·DML·새 Pod·host 변경·
보존35DB 시작/migrate는 없다. 실제 runtime grant endpoint의 수용 결과가 아니다.

Unknown 원래 실행은 `user-lws-v1`이다. group은 ApiAbsent, workload desired Cancel/gen2이며
2026-09-30의 시작·종료 기한이 지났다. 같은 attempt의 allocation snapshot·release fact·observation
link는 모두0이다. 중앙 allocation/release source·registration·session·snapshot/fact 및 usage/release
candidate provenance도0이다. 예약/Credit Released4/Unknown1씩·노출 tenant1·usage/ledger0다.
없는 과거 독립 출처를 새 source로 소급 증명할 수 없다. 404/기한/Cancel을 반환으로 바꾸지 않으며
SQL/timeout/새 tenant·project 우회나 새 journal/positive provider를 만들지 않는다.

07:57:25 UTC에는 기존 read-only helper의 정확한 UID/image/restart/RO mount를 전후 대조하여
두 node의 지정 `/var/lib/gpu-platform/runtime-custody` 경로 메타데이터만 읽었다. workstation1은
parent가 있지만 custody가 없고, spark는 전용 parent 자체가 없다. key·journal·원문 내용은 읽지
않았다. 지정 경로 부재는 다른 경로/작업의 부재·물리 반환·fence 증거가 아니다.
첫 helper Python 부재로 child가 시작되지 않았고 다음 stat은 workstation1 부재만 확인한 뒤 spark의
parent 부재를 잘못 실패 처리했다. 두 original terminal/원문 보존 뒤 패키지 설치 없이 동일 stat의
parent 부재 결과를 기록했다. node exec 시도 총5회·최종 metadata 읽기2회이며 helper spec/권한/
mount 변경·setns/chroot/ptrace/host 쓰기·native/OS/GPU 작업은0이다.

모든 과거 Unknown 해제를 새 목표 완료 조건으로 추가하지 않는다. 다만 현재 같은 tenant의 기존
Credit 노출 보호는 유지한다. actual image350/source235b910·node 설치payload9b8e9c8/site-packages·
v365 pair/root/state/log/receipt는 그대로다. 로컬 최신 wheel을 actual runtime 설치로 올리지 않는다.

## 검증 기록

최종 `/tmp/gp367final.iBJOuzKQ` source5 고정·관련13파일/5shard **429 수집/429 실행/429 통과**다.
graph145/source89/member51/current52/release92이며 실패/오류/건너뜀0이다. 신규20은 Pending/
receipt 없는 사전검사·bad graph8·IO 중 Pod/LWS drift2·policy/404/중앙 철회/Owned 복구·32경쟁·
bad name/legacy target·CNI 사전 거절3이다. 기존 local Go store transport/worker restart/응답 유실/
경쟁·중앙 회계 시험을 재사용한다. 중앙/TLS/Pod 정책은 TEST fixture이며 actual 권위가 아니다.

전체390파일 **9,643 수집만**·전체 RC 실행/통과0이다. static5/mypy3(import skip)·fresh offline
7wheel/31dependency/27console/585payload·wheel-only 동일3module·보호63/11/45/native61/manifests/
history·own fixture 잔여0를 확인했다. unrelated pytest1은 변경하지 않았다. 이번 Go/native 변경·
새 pair 빌드/ARM 실행0이며 v365 native race95/95·actual ingress는 이전 동일 Go 증거다.

최초90/90·첫429/429·첫 mypy의 OriginalMemberGraph/_OwnedReceipt union 오류 원문은 보존했다.
모든 original 429 terminal 뒤 구체 graph 검사로 보정하고 최종 소스에서429를 다시 실행했다.
초기 통과 합산0다. AST 검토로 Pod name 변수 치환 외 모든 graph 기준·기존 preparation/Owned
methods·CNI 후검사·source/native/OS/중앙 경로 보존을 확인했다.

## 다음 필수 개발·시험

P1-O3: original 실행의 독립 source/signed Owned 복구·현재 중앙 권한 대조와 같은 적격 사용자 LWS의
v5 ingress/lease/CNI/native/OS/signed first 연결이 남는다. full CPU·absolute deadline·단절·전체
manager 복원·철회·경쟁·부하 → 실제 GPU allocation/fence·같은 LWS 비영 중앙 usage/release/Credit
정산·멀티노드·진척/ETA/중지/drain → 동일 offline P2 공식 API/CLI/worker 여정 → 실제 P3 복구/
RPO/RTO·고정 전체 RC 순서다. 같은 승인 반복·선택 기능 추가 없음이며 첫 배포판은 미완료다.
