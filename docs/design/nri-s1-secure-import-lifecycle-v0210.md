# v0.210 NRI S1 secure import 객체의 내구 수명주기

2026-09-27 KST. [현재 상태](status.md),
[검증 기록](../evidence/nri-s1-secure-import-lifecycle-v0210-2026-09-27.json),
[v0.209 secure import plan](nri-s1-secure-import-plan-v0209.md)을 함께 본다.

## 목적과 완료 범위

v0.209는 exact image 전송/import용 ConfigMap·Secret·NetworkPolicy·Pod 네 객체를 결정적으로 만들었지만,
실제 CREATE 응답 유실·process 재시작·UID 조건 정리를 내구화하지 않았다. 이번 변경은 새
`scripts/nri_s1_secure_import_lifecycle.py`에 한 exact plan/target/attempt/subject 전용 SQLite hash-chain을 추가한다.
CREATE는 plan 순서, DELETE는 역순이며 한 번에 객체 하나만 처리한다. 이 로컬 상태 기계와 API port는 실제 cluster
쓰기 승인이 아니며 이번 단계에서 Kubernetes 객체나 node image를 만들지 않았다.

H200은 이 객체 수명주기, source 신원, raw/head/ACK 및 CPU LWS 기능 검증의 선행 조건이 아니다. 현재 AMD64 pilot
node에서 기능 경계를 검증하고 H200 driver/NCCL·메모리·성능은 H200 target이 생긴 뒤 별도 hardware acceptance로
수행한다.

## 고정 scope와 원문

저널 header는 attempt UUID, 예상 SelfSubjectReview username, plan SHA, cluster/system/trial namespace/node UID,
boot ID, Rancher CA SHA, target 전체 digest 및 네 request SHA를 고정한다. directory0700/file0600·single link를
요구하고 SQLite scope/event UPDATE·DELETE trigger와 이전 event hash를 포함한 chain을 매번 전수 검증한다. 다른
attempt, endpoint/context/CA, UID/boot 또는 plan으로 같은 journal을 열 수 없다.

renderer receipt에도 target CA SHA를 추가했다. `verify_directory(require_current=False)`는 cleanup/restart 때 만료된
전송 certificate의 구조와 hash를 재검증하기 위한 경로다. 새 CREATE에는 계속 current certificate420초 이상이
필수이고, 만료 plan으로 추가 객체를 만들 수 없다. Secret 응답 body나 bearer의 raw/base64/hash는 lifecycle DB와
receipt에 저장하지 않는다.

## CREATE와 응답 유실

CREATE 전후에 pinned HTTPS transport, cluster/system/trial/node UID, node boot/runtime/Ready/pressure와 전체 네 이름의
현재 inventory를 검사한다. mutation 직전 SelfSubjectReview와 객체별 SelfSubjectAccessReview를 다시 수행한다.

`CreateIntent → CreateResponse → CreateCurrent`를 각각 commit한다.

- intent 뒤 POST 응답이 없으면 `UnknownCreateOutcome`이다. 같은 이름을 조회해 임의 채택하거나 POST를 반복하지 않고
  cleanup/receipt도 닫는다.
- CREATE 응답의 UID/resourceVersion이 이미 내구화됐고 그 뒤 GET만 유실되면
  `CreateCurrentUnconfirmed`이다. 별도 read-only reconciliation이 exact UID와 전체 inventory, 전후 target snapshot을
  확인한 때만 `CreateCurrent`를 추가한다. 두 번째 POST는 없다.
- process 재시작과 동시 writer에서도 하나의 intent만 생긴다. 다음 객체는 앞 객체의 current UID가 확정된 뒤에만
  진행한다.

## DELETE와 완료 의미

cleanup은 `Pod → NetworkPolicy → Secret → ConfigMap` 역순이고 journal한 UID를 Kubernetes DeleteOptions
precondition으로 보낸다. DELETE 응답 유실은 같은 UID precondition만 재전송할 수 있다. 재시작 뒤 exact name이
404이면 두 target snapshot과 나머지 전체 inventory를 다시 확인한 뒤 `DeleteAbsence`를 기록한다. 같은 이름의 다른
UID는 삭제하거나 채택하지 않는다. same UID가 `deletionTimestamp`와 함께 남은 정상 Foreground 삭제 구간은 DELETE를
다시 보내지 않고 pending으로 유지하며, 후속 exact404가 확인돼야 absence로 전이한다.

receipt는 알려진 CREATE 모두가 API에서 absent이고 unknown/unconfirmed create/delete가 없을 때만 O_EXCL로 쓴다.
그 의미는 **네 임시 API 객체의 UID-bound cleanup**뿐이다. API404나 Pod 종료는 node image 제거, NRI socket 원복,
GPU 물리 반환, reservation/slot/Credit 해제 또는 중앙 회계 권한이 아니다. snapshot과 receipt의
`node_image_import_verified`, `node_image_removed`, `physical_gpu_release_verified`,
`accounting_or_credit_authority`는 계속 false다. 기존 중앙 usage/release·원장·Credit 경로는 건드리지 않았고 두 번째
회계기를 만들지 않았다.

## 검증과 다음 단계

renderer28+수명주기17의 집중 **45/45**, NRI 전체542+renderer28+TLS transfer15의 고유 관련 **585/585**가
통과했다(경고2). 샌드박스 첫 진단은 Unix socket `sendall` EPERM으로75통과·1오류에서 중단되어 수용에서 제외했고,
동일585건을 socket 허용 환경에서 재실행한 결과만 수용했다. 전체 suite는 **4,977건 수집만** 했으며 최신 전체 실행은
v0.200의4,867/4,867이다. Ruff/format, mypy434 source, compileall을 통과했다. 실제 cluster/host/GPU/DB 변경은0이다.

다음은 actual 실행 직전 current target/helper와 disk budget을 다시 확인하고 새 credential/plan/attempt를 만든 뒤,
exact 4객체와 node containerd image-store 변경 범위를 승인된 실행으로 수행하는 것이다. lifecycle journal로 객체마다
UID를 확정하고 TLS hash ACK 뒤에도 Pod 결과와 node content/ref, fresh no-hostPath non-root smoke를 별도 검증한다.
네 객체를 UID 조건 정리한 뒤 credential을 삭제한다. 그 image digest를 새 CPU LWS/source에 묶고, NRI socket lease는
별도 exact 승인으로 apply→connection→즉시 Restored 후 raw/head/ACK/restart를 기존 중앙 settlement에 연결한다.
