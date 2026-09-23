# v0.172 S1 pilot DaemonSet·host 보존 확인과 세 번째 UID DELETE 경계

2026-09-23 KST, 기반 `9da579c`, schema057.
[Job 자식·두 번째 DELETE](nri-s1-pilot-job-child-and-second-delete.md) 다음에
DaemonSet 자식 Pod, node CRI container, runtime socket, source attempt/outbox
보존 상태를 결합하고 역순 세 번째 ClusterRoleBinding DELETE를 허용하는
로컬 경계를 구현했다. Kubernetes API, CRI, host filesystem은 모두 주입
port/임시 fixture이며 live cluster나 host에서 실행하지 않았다.

두 번째 삭제 reply가 내구화되고 Unknown이 아닐 때
`verify_daemonset_cleanup`을 실행한다. 고정 context·endpoint·CA 및 cluster·
두 namespace·Node UID/boot/runtime/Ready와 남은 6객체 UID를 전후 재검사한다.
system namespace PodList를 페이지당 100개, 최대 10페이지/1,000개로 제한하고
같은 resourceVersion과 고유 name/UID를 요구한다. 삭제 DaemonSet UID 또는
같은 이름의 ownerReference가 하나라도 남아 있으면 중단한다.

`S1HostCleanupReader`는 같은 node boot에서 공용 `CrictlReader`의 namespace
label filter를 사용해 최대 1,024 container만 읽는다. system namespace에서
`boundary-observer1-*` Pod의 container가 하나라도 남아 있으면 중단한다. CRI
version/name도 대조한다. 이는 bounded CRI view이고 containerd 내부 전체
process/Unix FD forensic 증거는 아니다.

runtime 소유 `/run/nri/nri.sock`은 삭제하거나 연결하지 않고 `lstat`으로
socket과 inode metadata가 유지됨을 확인한다. source ID별 journal은 owner-only
directory, 등록 원문, 읽지 않는 private key metadata를 검사한다. canary가
실행되지 않았다면 attempt와 outbox가 모두 없어야 하고, 실행됐다면 둘 다
있어야 한다. attempt 원문은 정확히 `single-attempt\n`이어야 한다.

실행된 outbox는 생성/수정 없이 owner-private 단일 SQLite 파일을 이미 연
descriptor의 `/proc/self/fd` 경로로 `mode=ro&immutable=1` 조회한다. journal/
WAL/SHM sidecar 부재, 파일 크기와 page count, exact schema, integrity/FK,
등록 scope, 서명 envelope·session hash chain, ACK 결합을 검사하고 DB SHA256과
건수만 보고한다. private key와 비밀 자격은 읽거나 출력하지 않는다. 검사
전후 inode/size/mtime 변경도 거부한다.

두 번째 삭제 저널에는 DaemonSet UID, Pod snapshot, cluster identity digest,
host evidence digest, `NeverAttempted` 또는 `AttemptedRetained`, outbox digest,
빈 owner/container 상태를 hash chain으로 불변 보존한다. 세 번째
`S1PilotDeleteJournal(operation_index=2)`은 이 reply/evidence/head가 모두
있어야 생성된다. ClusterRoleBinding UID DELETE intent 직전 Pod·CRI·host
보존 상태를 다시 읽으므로 뒤늦은 observer container는 intent 전에 중단한다.
그 뒤 기존 현재 주체/DELETE access, UID CAS, 1회 요청, 내구 reply와 전후
신원 검사를 재사용한다. 응답 유실/409/교체 UID는 재전송하지 않는다.

Pod/CRI container 부재만으로 Unix socket peer FD 부재를 증명하지 않으므로
`nri_client_connection_absence_verified=false`다. API 404, Pod/CRI 부재,
socket 보존, outbox 무결성 중 어느 것도 GPU 물리 반환·allocation fence·
Unknown 예약·Credit·호출 slot 해제·usage/release 생성 권한이 아니다. 모든
결과에서 `cleanup_complete=false`, `gpu_released=false`이며 기존 중앙 회계
경로를 호출하지 않는다. 이번 세 번째 삭제는 observer의 cluster-scoped RBAC
철회일 뿐이다. 합성 fixture는 live host 검증이 아니다.

현재 H200에는 전용 두 namespace·비공유 node, Node GET/host CRI와 좁은 write
자격, pullable digest, managed DB 범위가 없다. 실제 cluster/host/DB/GPU/
회계 변경은 0이다. 다음은 ClusterRoleBinding 부재 현재성에 묶인 RoleBinding·
ClusterRole·Role·ConfigMap·ServiceAccount의 나머지 UID rollback을 같은
내구/재시작 경계로 완결한다. 그 뒤 정확한 격리 대상에서 S1 canary와 독립
source 원문→기존 중앙 usage/release·원장·Credit 수용을 수행한다.

[검증 JSON](../evidence/nri-s1-pilot-daemonset-host-cleanup-and-third-delete-2026-09-23.json):
관련 12파일 **355/355 통과**(경고2), 전체 **4,546건 수집만** 했다.
S1 `NotReadyForApproval`, P1-O3/V1/V2·P2·P3 미수용이다.
