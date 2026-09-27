# v0.211 NRI S1 secure import의 pinned 한 객체 실행기

2026-09-27 KST. [현재 상태](status.md),
[검증 기록](../evidence/nri-s1-secure-import-step-v0211-2026-09-27.json),
[v0.210 lifecycle](nri-s1-secure-import-lifecycle-v0210.md)을 함께 본다.

## 목적과 범위

v0.210은 네 객체의 durable lifecycle port를 구현했지만 actual operator가 pinned Kubernetes transport와 journal
event-head CAS를 직접 조립해야 했다. 이번 변경은 `scripts/nri_s1_secure_import_lifecycle.py` CLI에
`--execute-create`, `--reconcile-create`, `--execute-delete`를 추가해 한 호출에서 외부 효과를 최대 한 번만 수행한다.
이 구현과 시험은 actual cluster 승인이나 node image import가 아니다. 이번 단계의 cluster/host/GPU/DB 변경은0이다.

H200은 이 transport/lifecycle/source 기능의 선행 조건이 아니다. 현재 AMD64 pilot에서 P1 기능을 진행하고 H200
driver/NCCL·메모리·성능은 별도 hardware acceptance로 남긴다.

## 실행 전 gate

실행기는 다음 순서를 강제한다.

1. `--initialize`로 이미 만든 owner-private journal DB가 있어야 한다. execute가 journal을 암묵 생성하지 않는다.
2. operator가 credential-free `--status`에서 읽은 exact 64hex event head를 `--expected-event-head`로 제공한다.
3. target과 CA SHA를 고정한 `PilotTLSConfig`, owner-private token으로 매 step마다 새 no-proxy/no-redirect HTTPS
   transport를 만든다.
4. 아직 mutation 불가능한 transport로 cluster/system/trial namespace UID와 node UID/boot/runtime/Ready/pressure를
   두 번 읽는다. 두 snapshot이 exact match일 때만 `scope_verified=true`로 승격한다.
5. action port가 target/inventory를 다시 읽고, 실제 CREATE/DELETE 직전에 SelfSubjectReview와 객체별
   SelfSubjectAccessReview를 수행한다.
6. 처음 operator가 확인한 head는 intent/absence event를 append하는 같은 SQLite transaction에서 다시 CAS한다.

두 target snapshot 사이 node boot가 바뀌거나 stale head이면 API POST/DELETE 전에 실패한다. execute action과
CA/token/head 중 하나라도 없으면 CLI parse 단계에서 닫힌다. 실행 결과에는 target snapshot digest와 safe object UID,
전후 event head만 있고 token이나 Secret body는 없다.

## 한 단계 의미

- `--execute-create`: current certificate가 유효한 exact 다음 객체 하나에만 intent→POST→safe response→current를
  수행한다. 반환 성공이면 `actual_create_issued=true`지만 node image import는 여전히 false다.
- `--reconcile-create`: POST response UID가 내구화되고 follow-up GET만 유실된 상태를 read-only inventory로 확인해
  `CreateCurrent`만 append한다. 새 POST는 없다.
- `--execute-delete`: cleanup plan의 다음 역순 UID 하나만 처리한다. same UID terminating 상태는 DELETE를 재발행하지
  않고, 응답 유실 뒤 exact404이면 absence만 append한다. `actual_delete_issued`는 실제 DELETE가 호출된 성공 응답에서만
  true다.

API404, Pod 종료, 네 bootstrap 객체 정리는 node image 제거, GPU 물리 반환, fence, reservation/slot/Credit 또는
중앙 정산 근거가 아니다. step 결과의 node image·physical/GPU release·accounting authority flag는 항상 false다.
기존 중앙 usage/release·원장·Credit 경로는 변경하지 않았다.

## 검증과 다음 단계

renderer28+lifecycle20의 집중 **48/48**, NRI 전체545+renderer28+TLS transfer15의 고유 관련 **588/588**이
통과했다(경고2). 전체 suite는 **4,980건 수집만** 했으며 최신 전체 실행은 v0.200의4,867/4,867이다. Ruff/format,
mypy434 source, compileall을 통과했다. 시험은 합성 Kubernetes transport와 local private SQLite이고 actual cluster,
node image, host, GPU, DB/회계 접촉은0이다.

다음은 actual 직전 current target/helper/disk와 정확한 영향 범위를 다시 대조하고 새 credential/plan/attempt를 만든
뒤, operator가 각 status head를 확인하며 ConfigMap→Secret→NetworkPolicy→Pod를 한 단계씩 실행하는 것이다. TLS hash
ACK와 Pod 성공 뒤에도 node content/ref 및 fresh no-hostPath non-root smoke를 별도로 검증한다. 이어 역순 UID cleanup과
credential 삭제를 완료하고 새 CPU LWS/source에 digest를 묶는다. NRI socket lease는 별도 exact 승인으로
apply→connection→즉시 Restored 후 raw/head/ACK/restart를 기존 중앙 settlement에 연결한다.
