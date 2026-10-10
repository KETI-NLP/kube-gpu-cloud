# v0.513 — 같은 Ready scope의 정상 catalog 자격 설치·철회·재설치

기준 `ace786bfbf5fe73f4335df546cff6956af89ea72` / v0.512 / schema062다.
[상태](status.md)와 [검증](../evidence/serving-catalog-scope-access-v0513-2026-10-11.json)을 따른다.
이번은 P1-O3의 실제 control-plane 자격 연결이며 GPU/native 실행·반환·정산 수용이나 첫 배포판 완료가 아니다.
설치 제품은 기존 image512다. scripts/tests만 추가하므로 wheel/image/whole 재공급·제품 rollout을 반복하지 않았다.

## 원인과 변경 범위

v512에서 같은 Draft1·정책2·Ready scope5·placement generation1을 실제로 게시했다.
그런데 설치 API의 catalog subject는 제품 namespace의 `gpu-platform-route` SA였고,
scope의 workload/executor SA나 scope-worker에 설치한 권한은 이 SA의 권한이 아니었다.
실제 dependency GET10 모두403·`ServingScopeUnavailable`은 이 누락을 정확히 거절한 결과다.
노드 전원·H200 유무·Rancher owner 자격을 API에 복사하는 문제로 해석하지 않는다.

[`serving_catalog_scope_access.py`](../../scripts/serving_catalog_scope_access.py)는 기존
[`render_release_pilot_route_rbac.py`](../../scripts/render_release_pilot_route_rbac.py)의
v2/runtime-class GET-only/resource-budget-read canonical 정책과
기존 owner Ready snapshot·exact-path UDS transport·UID pin·조건부 cleanup을 재사용한다.
새 namespace/SA/token transport/profile/회계/SQL이나 새 권한 정책을 만들지 않는다.
범용 cluster-owner/Secret read/Pod exec/node patch 권한은 catalog에 주지 않는다.

승인된 실제 변화는 동일 scope의 canonical RBAC10 설치→원래 UID 철회→새 journal/UID 재설치·최종 보존이다.
execution namespace의 LWS get/create/delete, Pod/StatefulSet 읽기, NetworkPolicy list,
named workload SA·quota·LimitRange get, named DNS/controller/node/Queue/RuntimeClass/webhook 조회만이다.
LWS write 자격의 SSAR 성공은 실제 LWS 생성·CNI packet·GPU allocation/fence 권위가 아니다.
NetworkPolicy write를 추가하지 않는다. 향후 기존 route 준비 절차에서 실제 격리 정책을 결속해야 한다.
DB PVC/제품4/Secret/worker 기존 RBAC/RuntimeClass/host/source·Unknown은 변경하지 않았다.

## 계약·현재성·내구 이력

계획은 기존 owner receipt가 완료됐음을 역사적으로 확인한 뒤 현재 DB의 동일 command Done,
scope Ready, 현재 approver, revision·만료, 원래 scope11 desired projection/UID를 다시 검사한다.
현재 Rancher subject와 cluster/product/execution namespace/route SA UID,
API와 user-worker 두 Deployment의 원래 UID·full spec SHA·실제 route SA 사용을 고정한다.
canonical renderer의 DNS·node2·controller4·webhook2·RuntimeClass UID도 조회한다.
읽기 전후 중앙 snapshot을 대조하고 매 CREATE 전 같은 검사들을 다시 수행한다.
이는 DB와 Kubernetes 사이의 전역 원자 fence나 미래 권한 lease는 아니다.
실제 admission/prepare/worker/native의 기존 현재 권한 재검사는 계속 필요하다.

private700 디렉터리·파일600·O_EXCL/fsync와 flock을 쓴다. 계획 SHA와 renderer를 재생성 대조한다.
전체 RBAC target을 preflight한 뒤 쓰며, CREATE 직전에 path/body/plan SHA intent를 내구 저장한다.
응답 유실 후에는 원래 intent·nonce·정책에 일치하는 현재 객체만 GET으로 확인해 UID를 고정한다.
intent 뒤404는 `CatalogCreateOutcomeUnknown`이며 POST를 다시 보내지 않는다.
기존 pin의 UID 교체·완료 객체 누락·다른 subject/SA/spec/scope/approval/만료는 거절한다.
완료 reopen은 GET-only·POST0/DELETE0이다. `verify`는 불변 이력 검증만 하며 현재 권한은 false다.

철회는 현재 cluster/owner와 원래 정책·path·plan/UID pin을 검증하되
scope 만료·approver 철회·제품/SA 부재 때문에 원래 UID cleanup을 막지 않는다.
모든 남은 target을 먼저 검사하고 Binding을 Role보다 먼저 원래 UID/RV CAS로 DELETE한다.
DELETE intent도 fsync하며 응답 유실 뒤 GET으로 확인한다. 다른 UID는 인수·삭제하지 않는다.
404는 RBAC endpoint 부재만 의미한다. GPU 물리 반환/재실행 차단/정산 권위는 false다.
철회 완료 journal은 CREATE 재허가가 아니다. 재설치는 현재 승인으로 **새 journal과 새 UID**를 만든다.
이전 owner/설치/철회/서명 원문은 유지한다.

## 정상 운영 명령

현재 UID로 canonical v2 route 렌더러를 먼저 실행한다. `--resource-budget-reads`와
`--runtime-class NAME=UID`, 같은 scope·제품·route SA 및 DNS/node/controller/webhook 실제 UID가 필요하다.
plan 파일에 비밀을 넣지 않는다. DB URL 파일은 기존 scope-worker 역할·verify-full TLS이며 stdout에 출력하지 않는다.

```sh
python scripts/serving_catalog_scope_access.py prepare \
  --directory /tmp/NEW-PRIVATE-CATALOG-INSTALL \
  --kubeconfig /tmp/PRIVATE-KUBECONFIG \
  --database-url-file /tmp/PRIVATE-SCOPE-WORKER-DB-URL \
  --owner-directory /tmp/ORIGINAL-COMPLETED-OWNER \
  --route-directory /tmp/CURRENT-CANONICAL-ROUTE \
  --api-deployment-uid CURRENT-API-UID \
  --user-worker-deployment-uid CURRENT-USER-WORKER-UID
python scripts/serving_catalog_scope_access.py execute \
  --directory /tmp/NEW-PRIVATE-CATALOG-INSTALL \
  --kubeconfig /tmp/PRIVATE-KUBECONFIG \
  --database-url-file /tmp/PRIVATE-SCOPE-WORKER-DB-URL
python scripts/serving_catalog_scope_access.py verify \
  --directory /tmp/NEW-PRIVATE-CATALOG-INSTALL
python scripts/serving_catalog_scope_access.py revoke \
  --directory /tmp/NEW-PRIVATE-CATALOG-INSTALL --kubeconfig /tmp/PRIVATE-KUBECONFIG
```

실제 pilot은 로컬 개발 호스트와 구분한다. 신규 제품 namespace는
`gpu-platform-pilot-release-v0457`, scope는 `1827ef49-bbf0-4665-8826-0bd7a05005b4`/Ready5다.
만료 `2026-10-11T15:08:20.940314Z`·사용자60초 상한을 늘리지 않았다.
API와 user-worker의 현재 catalog 자격을 직접 사용했으며 owner 자격을 제품에 전달하지 않았다.
실제 owner DB 조회는 원래 TLS 바이트를 pinned API/DB Pod stdio relay로 전달했다.
비밀 stdout/commit·TLS termination·SQL 재전송·DB 수동 편집은 없다.
임시 relay는 원래 process/pidfd로 종료하고 listener 폐쇄를 확인한다.
분리된 gp_api 검증은 verify-full/password/TLS·REPEATABLE READ/READ ONLY를 사용했다.
기존 pilot/보존35DB 접속·시작·migrate는0이다.

## 로컬·실제 시험과 다음 조건

신규31 시험은 private 계획/owner 보존·현재 승인/만료/scope11/dependency/consumer/SA 변경 거절,
late approver 철회·CREATE 응답 유실/Unknown 부재/foreign/UID·정책·nonce 교체,
intent/pin 변조·잠금/경쟁·DELETE RV 경합/응답 유실·원래 UID 철회·새 journal 재설치를 다룬다.
native 객체는 TEST 모델이며 fresh `/tmp` PostgreSQL만 실제 DB다. 합성 fixture는 cluster authority가 아니다.
최종 고정 소스의 관련 실행 수와 전체 **수집만**의 수는 검증 JSON에 분리했다.
관련10파일 **256 수집/실행/통과**·신규31·439.45초·fail/error/skip0·경고2다.
전체534파일 **14,629 수집만/전수 실행0**·fresh `/tmp` PG 종료/제거·installed pytest0이다.
source1453/기존1451/native70·SQL/lock63·원본11/frozen45·서명 이력·직전private258 SHA는 보존했다.
초기 sandbox PG 시작 실패와 잘못 지정한 시험 파일명/exit4는 실패 원문으로 유지·최종 통과 수에 합산하지 않는다.

실제 첫 설치 POST10·완료 reopen POST0/DELETE0·API/user-worker 각각 GET10=200/SSAR10이다.
원래 UID DELETE10·철회 reopen DELETE0 뒤 각각 GET10=403·LWS SSAR 거절 및
같은 placement-check `ServingScopeUnavailable`을 확인했다. 재설치 POST10·새 UID10은 최종 보존한다.
같은 placement generation1은 다시 check 성공하며 예약·실행·admission 권한은 false다.
실제 경쟁 reopen 하나는 flock/BlockingIOError로 쓰기 전 거절·다른 하나는 GET-only로 완료한다.
동일 Draft1/정책2/Ready5/placement1/Credit, 기존 source4 revision4/불변 등록16과
예약/group/workload/hold/authority session/fact/usage/ledger0을 유지했다.
제품 image512/UID/full spec/Ready1·두 node boot/helper·Secret hash는 보존 검사로 대조한다.

다음 P1-O3는 이미 완료한 image 공급/배치 게시/catalog 설치를 다시 반복하지 않고,
같은 Draft의 실제 group/attempt/Pod UID와 authenticated full Run/Create 최초 순서를 해결한다.
미래 wire/UID를 fixture로 채우거나 native guard를 삭제하지 않는다.
완전 입력→coherent whole/current source 결속→승인 workstation1 한 node checked 전환/first whole/조건부 원복,
양 arch 실제 CNI/NetworkPolicy·지원 GPU·독립 raw/headACK/current/반환·기존 비영 usage/release·원장·Credit 정산/멀티노드,
같은 P2 설치/사용자·장애·재시작→P3 배포/복구/RC·최종 전수 회귀가 남는다.
선택 UI·새 회계·범용 권한·Unknown 강제 해제·종료 조건 축소는 없다.
