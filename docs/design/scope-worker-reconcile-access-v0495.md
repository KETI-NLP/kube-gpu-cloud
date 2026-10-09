# v0.495 — 이름 한정 worker 권한의 공식 내구 설치·원래 UID 철회

기준 `fc98e8e` / v0.494 / schema062다. 전체 P1/P2/P3·독립 신규 설치/기존 pilot 보존 기준을 유지한다.
v494의 원래 worker 신원 GET-only 실제 수용은 완료됐으며 반복하지 않는다.
다음 worker lifetime 수용에 필요한 v492 `worker-access`는 정책 파일 생성만 제공했다.
임시 수동 RBAC 적용/개인 driver 대신 공식 설치·응답 유실 재개·원래 UID 철회 경로를 제공한다.
server/agent/native·SQL·uv.lock·중앙 usage/release/원장/Credit 경로를 변경하지 않는다.

## 계약·기존 경로 재사용

`scripts/scope_worker_reconcile_access.py prepare/execute/verify/revoke`가
[v492 이름 한정 정책](scope-worker-named-access-v0492.md)과
[v493 내구 pin/원래 UID 처리](scope-worker-identity-v0493.md)를 재사용한다.
새 scope/command·DB 상태 권위·회계·source/provider·worker CREATE 권한을 만들지 않는다.

`prepare`는 기존 owner의 완료된 Apply receipt와 원래 `worker-access.json`의 정확한 List 정책을 읽는다.
현재 DB 승인자/revision·TTL·Ready/Done·superseding command 부재·불변 계획·원래 11개 UID/desired projection,
cluster/현재 owner subject·제품 namespace/SA/Deployment의 명시 UID/spec/할당 SA를 확인한다.
신원은 subject 확인 전후에 다시 읽는다. 현재 중앙 snapshot은 마지막에도 재검사한다.
별도 private0700 디렉터리에 새 nonce와 닫힌 plan을 O_EXCL·file/directory fsync로 먼저 보존한다.
원래 owner plan/receipt/worker-access 파일은 덮어쓰지 않는다.

`execute`는 네 객체를 기존 owner UDS proxy의 정확한 경로로 생성한다.
ClusterRole/Binding 및 scope 내부 Role/Binding·원래 정책의 GET/DELETE만이다.
cluster 신원 `kube-system`은 별도 GET-only·CREATE/bind/escalate/wildcard/Secret/Pod/node/LWS 실행 권한0이다.
각 생성 전과 완료 전 current DB/owner/worker/11개 object를 다시 확인한다.
GET 부재 직후에도 POST 전에 재검사해 그 사이의 승인 철회를 거절한다.
생성 응답 유실은 원래 nonce/namespace/label/정책/subject가 일치하는 GET으로만 복구한다.
UID는 canonical UUID로 검증하며, 원래 pin이 이미 있으면 그 UID와도 같아야 한다.
원래 pin이 있는 UID가 사라지거나 교체되면 재생성하지 않는다.
완료 receipt 재개는 GET-only이며 현재 권한/TTL 검사도 유지한다. receipt만으로 만료 후 사용을 허용하지 않는다.

`verify`는 네 원래 pin/UUID/plan/receipt digest를 읽는 역사적 확인뿐이다. 현재 authorization/lease/실행 권위가 아니다.
pin 누락이나 partial 원문을 자동 복구/덮어쓰지 않는다.
`revoke`는 현재 Kubernetes owner 권한/cluster를 사용해 binding들→role들의 원래 UID만 조건부 삭제한다.
이미 줄 권한을 제거하는 경로를 Ready/TTL/DB 가용성/worker 존재에 묶지 않는다.
DB 접속은 없으며 scope namespace 제거로 namespaced 권한이 사라졌어도 원래 cluster 권한 정리를 계속할 수 있다.
pin 없는 유실 생성은 원래 nonce/정확 정책을 먼저 확인해야 한다. foreign nonce를 삭제하지 않는다.
pin이 있는 원래 UID의 정책 변조는 철회할 수 있지만 다른 UID는 건드리지 않는다.
DELETE 응답 유실은 동일 path GET으로 RBAC 부재만 확인한다. GPU 반환/Unknown/Credit/slot 해제 증거가 아니다.
철회 frame 이후 같은 plan의 execute는 되살림을 거절한다. 재설치는 별도 명시 prepare/new plan이다.

## 공식 명령

launch-ready 같은 project의 현재 scope를 기존 owner `prepare/execute/verify`로 먼저 구성하고
기존 `worker-access`를 발행한 뒤 아래 명령을 사용한다. 실제 적용은 그 당시 대상/권한/영향과 기존 승인을 대조한다.

```sh
python scripts/scope_worker_reconcile_access.py prepare \
  --owner-directory /tmp/private-owner-completed --directory /tmp/private-named-access \
  --kubeconfig /tmp/private-kubeconfig --database-url-file /tmp/private-db-url \
  --worker-namespace gpu-platform-pilot-release-v0457 \
  --worker-namespace-uid <현재-namespace-UID> \
  --worker-service-account-uid <현재-SA-UID> --worker-deployment-uid <현재-Deployment-UID>
python scripts/scope_worker_reconcile_access.py execute \
  --directory /tmp/private-named-access --kubeconfig /tmp/private-kubeconfig \
  --database-url-file /tmp/private-db-url
python scripts/scope_worker_reconcile_access.py verify --directory /tmp/private-named-access
python scripts/scope_worker_reconcile_access.py revoke \
  --directory /tmp/private-named-access --kubeconfig /tmp/private-kubeconfig
```

owner 자격/DB URL을 worker/Secret에 복사하지 않는다. 새 DB 계획/CAS/worker 상태 변경·수동 SQL DML0이다.
현재 설치 image455/API/worker·v490 native 공급과 이번 로컬 CLI 검증 수준은 구분한다.
추가 SETPCAP/NET·새 scope/RBAC 실제 설치·native/GPU/비영 중앙 정산 수용은 이번 구현으로 자동 완료되지 않는다.

## 실제 시험·보존·다음

관련7파일 **149 수집/실행/통과**(신규32·289.66초·fail/error/skip0·경고2)다.
전체523파일 **14,259 수집만/전수 실행0**이다. 새 `/tmp` PostgreSQL만 사용했고 종료 후 parent empty다.
초기28 통과/103.03초는 그때의 소스 수준이며 최종149에 중복 가산하지 않는다.
최종 고정 소스에는 subject 검사 중 worker 변경 재검사·grant GET 중 중앙 철회·유실 후 foreign nonce 정리 거절·receipt UID shape 추가 시험이 포함된다.
첫 Ruff unused import는 제거했다. 첫 GET-only driver는 grant 반복문의 `pin`이 credential fstat 변수를 덮어써 마지막 비교에서 실패했다.
원래 driver/초기 검토를 보존하고 별도 변수로 교정했다. 제품 guard 완화·실제 mutation 재시도0이다.
최종 실제 GET-only 제품4 UID/spec/Ready1·원래 node UID/boot/helper·pilot8 full hash·v494 최종 GET-only2 UID/policy를 확인했다.
이번 새 scope/권한/DB/Pod/host/GPU 변경0이며 CLI의 TEST 수용을 실제 authorization/worker lifetime 수용으로 표시하지 않는다.
source1437 중 신규 script/test2·다른1435/native70·SQL/lock63·원본11/frozen45/history·v494 공개 및 private59 SHA 보존이다.
private `/tmp/gp495.t7v9CjUG`와 [검증](../evidence/scope-worker-reconcile-access-v0495-2026-10-09.json)을 참조한다.

다음 P1-O3는 launch-ready 같은 project 정상 scope의 owner 최초 구성/worker-access 발행→이번 공식 CLI 실제 설치/원래 worker 관측·UID 정리/철회다.
그 준비에는 fresh held original FD/native startup/whole route/RuntimeClass·양 arch CNI/NP·현재 host 영향/backup/rollback/추가 SETPCAP/NET 승인 대조가 필요하다.
GET-only2 승인으로 새 DELETE 범위나 추가 host capability를 자동 확대하지 않는다. 동일하게 이미 승인된 SYS/mount 등은 재질문하지 않는다.
scope TTL을 먼저 소모하거나 옛 Ready/회수된 scope를 재사용하지 않는다.
지원 GPU/독립 원문/archive/head-ACK/재전송/current/철회·물리 반환→같은 사용자 LWS 비영 기존 정산/Credit/claim·멀티노드,
같은 설치 P2 사용자 여정·P3 배포/복구/RC·최종 전체 회귀가 남았다. 첫 배포판 미완료·목표 축소/선택 기능/완성 날짜 추정0이다.
