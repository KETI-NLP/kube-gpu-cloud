# v0.171 S1 pilot Job 자식 현재성·두 번째 UID DELETE 경계

2026-09-23 KST, 기반 `99d24e8`, schema057.
[첫 Job UID DELETE](nri-s1-pilot-first-uid-delete-port.md) 다음에 Job 자식
Pod 정리 증거와 역순 두 번째 DaemonSet DELETE 경계를 로컬 구현했다.
두 경로 모두 주입 합성 API port만 사용하며 live transport/CLI는 없다.

`verify_job_child_cleanup`은 첫 삭제 reply가 내구화되고 결과가 Unknown이
아닐 때만 실행한다. 호출자 port의 고정 context·endpoint·CA scope를 먼저
대조하고, cluster·system/trial namespace·Node UID/boot/runtime/Ready 및
8객체 이름/UID를 전후 검사한다. 삭제된 Job 이름이 없고 나머지 7객체 UID가
CREATE 저널과 같아야 한다. trial namespace의 모든 Pod를 `limit=100`으로
최대 10페이지 조회하고 continuation을 URL encoding한다. 각 페이지의
`PodList` TypeMeta·namespace·UID·ownerReferences, 동일 resourceVersion,
중복 name/UID 부재를 검사한다. 삭제 Job UID를 owner로 참조하거나 같은
Job 이름을 owner로 둔 Pod는 UID가 달라도 거부한다. 통과한 snapshot은
Job UID, Pod list resourceVersion·페이지/검사 수, 전후 identity digest와
빈 owned UID 목록으로 첫 삭제 저널 hash chain에 불변 보존한다.

두 번째 `S1PilotDeleteJournal(operation_index=1)`은 첫 저널의 reply·child
증거와 정확한 event head가 모두 있을 때만 만들어진다. 대상은 rollback
역순의 DaemonSet이며 기존 CREATE UID-precondition을 보존한다. 실제 DELETE
직전에는 저장된 과거 증거만 믿지 않고 Job 이름·자식 Pod 목록·나머지 UID와
신원을 다시 조회한다. 늦게 나타난 owned Pod가 있으면 intent 기록 전에
중단한다. 그 뒤 기존 주체/DELETE access 재검사, 내구 intent, 1회 요청,
reply·GET·후속 identity 검사 규칙을 재사용한다. 두 번째 요청도 응답 유실·
409·교체 UID에서 자동 재시도하지 않는다.

Kubernetes의 페이지 continuation은 같은 초기 목록 snapshot을 이어가는
용도이지만 이 합성 시험은 실제 API server 일관성을 검증한 것이 아니다.
Job 이름 부재와 owned Pod 0개는 API 자식 inventory 증거일 뿐 host의 NRI
socket 연결·CRI 종료·observer outbox/저널 정리, 물리 GPU 반환, 재실행 차단,
Unknown 예약·Credit·호출 slot 해제 또는 원장 정산 권한이 아니다. 두 번째
DaemonSet 삭제 후 host/DaemonSet Pod cleanup을 검증하지 않았으므로 세 번째
ClusterRoleBinding 삭제는 아직 구현하지 않았다. 사전 준비 namespace는
삭제하지 않는다. 모든 결과에서 `cleanup_complete=false`, `gpu_released=false`다.

현재 H200에는 전용 두 namespace·비공유 node·Node GET과 좁은 write 자격,
registry/managed DB, host NRI 영향·복구 범위가 제공되지 않았다. 실제 cluster/
host/DB/GPU·중앙 회계 접촉은 0이다. 다음 필수 티켓은 DaemonSet 소유 Pod와
host socket/outbox·journal의 독립 정리 증거, 그 현재성에 묶인 세 번째 이후
UID rollback 경계다. 그 뒤 정확한 격리 pilot 승인 범위에서 S1 canary와
독립 source 원문→기존 중앙 usage/release·원장·Credit 수용을 진행한다.

[검증 JSON](../evidence/nri-s1-pilot-job-child-and-second-delete-2026-09-23.json):
관련 9파일 **206/206 통과**(경고2), 전체 **4,535건 수집만** 했다.
S1 `NotReadyForApproval`, P1-O3/V1/V2·P2·P3 미수용이다.
