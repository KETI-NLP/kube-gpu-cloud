# v0.461 — 사용자 LWS의 명시 RuntimeClass 읽기 RBAC

기준 `16cbebc77055e3d24a337f6edefa45ca547cf6f5`/schema062.
[검증](../evidence/runtime-route-class-read-v0461-2026-10-08.json), [현재 상태](status.md),
[남은 티켓](../handoff/sol-development/04-remaining-work.md).
독립 신규 설치457 기준을 유지한다. 제품 runtime460은 로컬이며 actual image/node455는 갱신하지 않았다.

## 실제 연결에 필요한 누락

기존 WorkloadBinding의 `runtime_class`는 GPU host execution에서 필수이고,
placement resolver와 UserLwsRuntime은 `/apis/node.k8s.io/v1/runtimeclasses/<name>`을 현재 조회해
UID/handler·deletion·overhead/scheduling을 검사한다. 기존 route RBAC renderer는 이 특정 class GET을
명시할 수 없었다. scope executor의 제한 권한이나 cluster-owner 존재를 제품 route의 named GET으로 대체하지 않는다.

기존 `render_release_pilot_route_rbac.py`에 선택 `--runtime-class NAME=UID`를 추가했다.
지정하면 receipt v2와 `node.k8s.io/runtimeclasses` **정확한 이름 하나/get 하나**를 생성한다.
list/watch/create/patch/delete/다른 class·wildcard 권한을 추가하지 않는다. 표준 binding에서 지원하는 class 이름과 UUID만 허용한다.
자원 정책 조회는 기존 `--resource-budget-reads`를 명시해야 하며 class 지정으로 추가 권한을 자동 선택하지 않는다.
지정하지 않으면 v1 manifest/bindings/receipt의 golden hash와 바이트가 그대로다.

class 이름/UID를 기존 namespace/UID seed에 포함하고 v2의 namespaced Role/Binding·DNS/controller read·
ClusterRole/Binding 전부 별도 이름을 사용한다. 같은 namespace의 보존 legacy route나 재생성된 class의 RBAC를 덮지 않는다.
고정 subject·기존 namespaced 권한·10객체 구성은 유지한다. renderer는 offline private0700/0600/O_EXCL 출력뿐이며 apply하지 않는다.

## 원래 정리와 신원 경계

기존 cleanup이 receipt의 class pin을 동일 renderer에 공급해 정확한 manifest/receipt를 재구성한다.
class UID/contract/get-only marker와 권한 drift는 외부 삭제 전에 거절한다.
기존 current subject/namespace/SA·모든 RBAC UID/privilege·UID/resourceVersion DELETE·불변 history·응답 유실 관측/lock을 재사용한다.
새 RuntimeClass 존재/handler/current admission을 Owned 정리 gate로 추가하지 않는다.
cleanup은 해당 RBAC만 정리하며 RuntimeClass/native/container/hold를 삭제하거나 물리 반환을 인증하지 않는다.

RBAC의 resourceNames는 **이름만** 제한한다. API 서버가 UID를 권한 조건으로 집행하는 것은 아니다.
receipt UID는 원래 입력/별도 custody 이름의 pin이다. 기존 placement/runtime이 실제 GET의 UID/handler를 재검사해야 한다.
class 객체/handler 문자열이 있어도 실제 kubelet→sole creator/native 집행·allocation/fence를 증명하지 않는다.
새 provider/observer/allocator/accountant/SQL/source/key를 만들지 않았다.

## 실제 조회와 시험

12:39:56 UTC 기존 승인 cluster/주체·두 node UID/boot/Ready/helper incarnation을 전후 확인하고
정확한 `gpu-platform-scoped` RuntimeClass 하나를 GET했다. 결과는 **Absent**다.
노드 장애/GPU 부재나 node handler 자체의 전역 부재를 추정하지 않는다. host config/exec·자원/RBAC/DB/GPU 변경0이다.
actual named SA 권한 수용·class 생성·handler 설치·사용자 실행·정산 시험은 하지 않았다.
v460의 추가 NET_ADMIN/NET_RAW 질문도 아직 답변 미수신·적용0이며 기존 세 host capability 승인은 재요청하지 않는다.

신규31·관련5파일 최종 **99 수집/실행/통과**, fail/error/skip0·경고2·JUnit22.170초다.
golden byte/정확한 grant·bad pin·old/new/class 재생성 이름 분리·기존 validator의 UID/handler drift·
32 render 경쟁/no overwrite·공식 별도 CLI·Owned response loss/restart/privilege drift/receipt tamper를 포함한다.
fresh /tmp PostgreSQL·local private 파일/CLI·합성 Kubernetes/class이며 native/GPU 양성이 아니다.
예비51·중간99는 final에 합산하지 않는다. Mypy namespace 매핑과 inferred dict 진단을 보정했다.
Ruff/format4·mypy explicit-package-bases2 통과다. 전체484파일 **12,969 수집만**, 전체/installed 실행0이다.
SQL/lock63·baseline SQL53·원본11·동결45/native62/history·직전 private13 참조 보존·보존35DB 접촉0이다.

## 다음 필수 개발·시험

실제 지원 class와 **두 노드의 kubelet→원래 scoped native handler 연결**을 설치 계약/현재 artifact에 대조한다.
private daemon CLI의 단독 routing 성공을 이 연결이나 LWS GPU 실행 수용으로 표시하지 않는다.
RKE2/global runtime·host network 변경은 기존 세 capability/private prefix 승인에서 추정하지 않으며 구체 변경분을 먼저 한정한다.
새 scope에 current 허용 image/argv/policy/placement/route/group network·actual class UID와 named SA 권한을 공식 경로로 연결한다.
원래 FIRST/pre-pin/native v3·독립 source4→actual root/member/GPU·원문/head-ACK/current·철회/재시작/전체 반환·
같은 LWS 비영 기존 중앙 정산/claim·다중 노드가 남았다. 같은 설치 P2→P3/RC·최종 전체 회귀를 따른다.
기존 Unknown·source437/S1/키/PVC는 보존하고 완료한 설치·빈 source/scope/metadata bootstrap를 반복하지 않는다. 첫 배포판 미완료다.
