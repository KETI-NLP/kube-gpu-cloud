# v0.559 — 만료 scope에서 같은 사용자 실행 위치의 현재 연결

기준 `061750b` / v0.558 / schema062. [최신 상태](status.md), [검증](../evidence/runtime-current-user-scope-placement-v0559-2026-10-12.json), 기존 [공식 scope owner](user-execution-scope-pilot-v0509.md)·[catalog 권한](serving-catalog-scope-access-v0513.md)·[host/source 수용](runtime-current-gpu-consumer-host-acceptance-v0558.md)을 잇는다. 같은 설치의 실제 control-plane 수용이며 GPU/native/물리 반환·정산 수용은 아니다.

## 현재성과 실행 경계

공식 설치 gpuctl의 TLS 읽기에서 이전 scope `1827ef49-bbf0-4665-8826-0bd7a05005b4`는 만료 후 Absent140이었다. 다른 과거 scope2도 Absent다. managed pilot DB의 gp_api verify-full TLS/password·REPEATABLE READ/READ ONLY 스냅샷에서 활성/Unknown group·serving/general 예약·hold·authority session/fact·usage/ledger는 0이었다. 동일 Draft1·정책 이력1/2·Credit를 검증했다. 이 확인은 보존35DB 조회나 임의 SQL 해제가 아니다.

scope 만료와 namespace/Queue 부재를 물리 GPU 반환·fence로 해석하지 않는다. 그 scope에는 실행/예약 자체가 없음을 별도로 확인했다. 만료 전 Ready 기록이나 과거 Approved placement를 현재 launch 권한으로 재사용하지 않는다. 기존 plan의 만료를 수정하는 API는 없으며 직접 DB 수정·기한 연장도 하지 않았다.

## 공식 새 scope와 같은 placement ID

같은 프로젝트 `e120bd32-e953-49e1-8c0c-732dcc337f89`, node2(workstation1/spark-6bd6), CPU4000m·memory8Gi·GPU2·ephemeral2Gi·Pod8·group1, 기본 Pod CPU100m/memory128Mi/ephemeral64Mi/GPU0를 유지했다. Secret/PVC/PV0·isolated/engine8080·기존 제품 gateway다. 실제 namespace UID가 필요한 DNS/제한 자격/first-start 입력을 고정하기 위한 정상 scope 계획이며 미래 Pod UID/attempt/deadline를 만들어 넣지 않는다.

공식 plan1→apply2→owner prepare/execute/verify→Ready3을 수행했다. scope는 `d6554cc2-8358-4da8-824d-382bb528c0e7`, namespace는 `gpu-platform-p-e120bd32-d6554cc28358`(UID `2499137f-bfe8-472e-b8e5-b99da831db6d`), Queue는 `gp-serve-d6554cc28358`(UID `c6c06f2e-d8a8-4241-ad68-277b0d267505`)다. 만료는 `2026-10-12T14:21:25.133645Z`(한국 시각 10월12일 23:21:25)이며 자동 연장0이다. 이미 수행한 scope를 준비 없이 반복 생성하는 운영 절차가 아니다.

기존 scope-worker의 원래 Deployment UID·full spec·replicas를 CAS로 1→0→1만 변경했다. 원래 ReplicaSet 소속 Pod 실제 부재 확인 뒤 apply를 보내 owner 최초 CREATE 경합을 막았다. owner가 POST11/GET12/DELETE0으로 scope 객체11을 생성했으며 각 create_attempts1이다. 복구 뒤 원래 Deployment UID/full spec/Ready1을 확인했다. worker Pod는 정상적으로 교체됐으므로 원래 Pod UID를 보존했다고 표시하지 않는다. 다른 제품3·API/DB Pod·Secret UID/hash·양 node UID/boot/helper는 유지했다.

같은 placement profile ID `db5d581c-7536-4759-9bc3-8c438e9dc0e9`를 유지하고 공식 publication CAS generation1→2로 새 scope의 namespace/Queue/workload SA/default-deny/quota/LimitRange UID와 원래 node2/RuntimeClass UID·DNS를 연결했다. 과거 generation1을 삭제·덮어쓰지 않았다. publication exact replay, 일반 사용자 Forbidden, stale generation RevisionMismatch, 같은 키·다른 body IdempotencyConflict를 실제 검증했다. 현재 placement-check는 dependency observed=true이고 reservation_created/execution_enabled/admission_authorized=false다. 실제 사용자 Draft는 여전히 Draft1이며 reserve/start를 수행하지 않았다.

## 현재 제한 권한과 원래 UID 정리

기존 공식 named reconcile 정책4만 새 scope-worker에 설치했다. named namespace/Queue 및 같은 quota/LimitRange GET/DELETE이며 CREATE/bind/escalate/wildcard/Secret/Pod/node 권한을 확장하지 않는다. canonical renderer와 serving_catalog_scope_access로 기존 route SA에 같은 범위의 catalog RBAC10을 설치했다. 해당 namespace LWS GET/CREATE/DELETE·Pod/StatefulSet 읽기·NetworkPolicy list·named SA/quota/LimitRange 및 DNS/controller/node/Queue/RuntimeClass/webhook 조회다. NetworkPolicy write나 cluster-owner 자격 복사는 없다. 두 설치의 completed reopen은 POST0/DELETE0이다.

새 scope의 executor/workload SA 원래 UID로 600초 TokenRequest2를 발급하고 native TLS SSR/SSAR15를 검사했다. 토큰은 private stdin과 임시 /dev/shm만 사용하고 파일을 정리했다. 사용자/worker/host config에 발급 자격을 넣거나 지속 복사하지 않았다. 복구된 실제 scope-worker의 projected SA 자격도 SSR1·GET11·허용22/거절6을 검증했다. SSAR 합계43이며 실제 group/GPU/native grant를 뜻하지 않는다. 기존 kube-system GET-only ClusterRole/Binding2의 원래 UID·정책은 재설치 없이 보존했다.

이미 Absent인 이전 scope의 named target4/catalog target10은 별도 metadata 사본에서 공식 revoke했다. 살아 있던 named ClusterRole/Binding2와 catalog8만 원래 UID(해당 catalog는 RV도) 조건부 삭제했다. 나머지 namespace 자원2/2는 이미 없었다. 모든 target 부재를 읽어 확인했지만 부재를 GPU 반환으로 해석하지 않는다. 과거 plan/receipt/grant/intent 원문과 sealed private 참조는 수정하지 않았다. 원래 scope·placement 이력/프로젝트/예약/원장/Credit는 우회·강제 해제하지 않는다.

## 반복 가능한 공식 운영 절차

개인 driver가 권한·회계를 대체하는 절차가 아니다. 운영자는 다음 기존 공식 명령을 현재 원래 UID와 제한 범위로 사용한다. credential 파일 원문은 출력하지 않는다.

1. `gpuctl serving scopes`, 현재 Draft/policy/placement/Credit를 읽는다. 활성/Unknown 실행·예약이 있으면 새 scope/project로 우회하지 않고 기존 recovery/usage/release 절차를 따른다.
2. 같은 범위의 `scope-plan`을 고유 키로 게시한다. scope-worker를 원래 UID/full spec/replicas CAS로 잠시 멈추고 원래 소속 Pod 실제 부재를 확인한 뒤 `scope-apply`를 보낸다.
3. `scripts/run_release_pilot_scope_operator.py prepare → execute → verify`를 같은 managed pilot의 분리 scope-worker DB 역할·verify-full TLS와 원래 Rancher FD로 수행한다. worker를 원래 spec으로 CAS 복구하고 Ready를 읽는다.
4. `scripts/scope_worker_reconcile_access.py prepare → execute → verify`, `scripts/render_release_pilot_route_rbac.py`의 현재 UID canonical 렌더와 `scripts/serving_catalog_scope_access.py prepare → execute → verify`로 필요한 제한 자격만 연결한다. 현재 native SSR/SSAR와 completed GET-only reopen을 확인한다.
5. `gpuctl serving placement-publish`를 **같은 profile ID·현재 generation CAS**로 게시하고 `placement-check`로 실제 dependencies를 확인한다. 이 단계의 check는 예약/실행 허가가 아니다.
6. 만료 scope의 잔여 권한은 원래 불변 custody metadata와 UID/RV로 공식 revoke한다. 과거 이력을 보존하고 정리의 GET/404를 물리 반환 증거로 사용하지 않는다.
7. 한 retained original manager/primary/kubelet lifetime과 독립 actual native recipes를 준비한 뒤 공식 actual group/Pod selector로 기존 compiler/first-start를 연결한다. source/current permission을 효과 직전에 재검사한다.

owner CLI의 native DB 연결에는 이전과 같은 loopback→현재 API exec stdio→같은 PostgreSQL Service byte tunnel을 사용했다. native TLS/HBA/password는 그대로이며 원격 listener/별도 TLS termination/SQL retry0이다. 작업 후 원래 pidfd/argv/starttime의 relay만 종료하고 terminal·port 폐쇄를 확인했다. 제품/host 프로세스를 종료하지 않았다.

## 시험·실패·보존·다음 티켓

고유 관련14파일264 수집/실행/통과(202+62), 신규0·fail/error/skip0·경고4·697.90초다. 두 실행의 동일 source1518, 중복 없는 case ID, 전체 collection↔JUnit exact를 검증했다. 전체568파일16,121은 수집만이며 전수 실행0이다. 실패/경쟁/응답 유실/재시작/현재 권한·만료/CAS/멱등성·철회 시험과 실제 pilot 확인을 합산하지 않는다.

첫 local sandbox 실행의 1fail/81pass/120error는 PostgreSQL/UDS socket 권한 거절이며 최종 통과에 합산0이다. 고유 새 /tmp fixture의 허용된 socket 실행은 모두 통과했고 DB 종료/자체 잔존0이다. 첫 worker 부재 조회는 아직 부재가 확인되지 않아 apply 전에 거절했다. pause 효과를 반복하지 않고 현재 부재를 읽은 뒤 진행했다. 첫 relay 참조 날짜 경로 오류는 로컬 파일 읽기에서 종료됐고 연결/외부 효과0이다. 원래 guard를 낮추거나 Pod를 강제 삭제하지 않았다.

source1518/native70/SQL001..062/uv.lock63/원본11/동결45/서명 이력·직전532..558 증거27/private3791을 대조했다. 제품 코드·시험 추가0이며 현재 image523와 v558에서 설치한 host557/payload705/AMD source11·ARM2를 구분한다. 이번 host 읽기/source TLS current8을 새로 수행한 기록은 아니다. 완료 capsule/CNI/key/archive 공급·source CAS/FIRST를 반복하지 않았다. 새 host/native daemon/BPF/kubelet signal/CNI ADD/DEL/GPU/group/예약0·보존35DB 시작/migrate·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

다음 P1-O3는 Ready3·current placement2·설치557/source11·2를 그대로 사용해 독립 actual recipes와 공식 실제 group/Pod selector·한 retained first whole/Owned 및 조건부 원복을 잇는 것이다. 효과 직전 환경·권한·scope/source 현재성·UID/boot/host 영향을 같은 승인과 대조하며 재승인을 반복하지 않는다. 실제 GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 중앙 usage/release/원장/Credit 비영 정산·다중 노드가 미완료다. 이어 같은 설치 P2 사용자/복구→P3 운영/runbook·RC/최종 전수다. 선택 UI/부가 기능이나 종료 조건 확대 없이 첫 팀 사용 배포판을 완결하며, 이 증분을 배포판 완료로 표시하지 않는다.
