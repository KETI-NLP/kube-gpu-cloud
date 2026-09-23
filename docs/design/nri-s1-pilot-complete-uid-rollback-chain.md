# v0.173 S1 pilot 8객체 UID rollback chain 로컬 완결

2026-09-23 KST, 기반 `291b3fd`, schema057.
[DaemonSet·host 보존·세 번째 DELETE](nri-s1-pilot-daemonset-host-cleanup-and-third-delete.md)
다음에 RoleBinding·ClusterRole·Role·ConfigMap·ServiceAccount의 나머지 다섯
단계를 추가해 8객체 역순 UID rollback 로컬 port를 완결했다. 모든 Kubernetes
호출은 주입 합성 API이며 live transport나 실제 cluster write는 없다.

삭제 순서는 설치 저널과 rollback review가 고정한 다음 8개뿐이다.

1. Job
2. DaemonSet
3. ClusterRoleBinding
4. RoleBinding
5. ClusterRole
6. Role
7. ConfigMap
8. ServiceAccount

사전 준비된 system/trial Namespace는 후보·DELETE 순서에 없고 삭제하지 않는다.
각 단계는 CREATE 응답의 정확한 UID를 `DeleteOptions.preconditions.uid`와
Foreground policy에 유지한다. 현재 주체와 DELETE access, 대상 이름/UID,
cluster·namespace·node UID/boot/runtime을 다시 확인한 뒤 intent를 먼저
fsync하고 한 번만 요청한다. 응답 유실·409·잘못된 성공 응답은 Unknown으로
보존하고 재전송하지 않는다.

세 번째부터 마지막 삭제 후에는 `ObjectAbsence` 이벤트를 별도 delete journal에
기록한다. 삭제된 정확한 kind/namespace/name/UID가 보이지 않고, 모든 남은
객체 UID가 CREATE 저널과 같으며, 전후 cluster identity가 같아야 한다.
저널은 호출자가 준 digest 형식만 믿지 않고 CREATE 응답과 operation prefix에서
남은 UID 목록·개수·digest를 직접 재계산한다. 다음 journal은 앞 journal의
reply, absence evidence, event head가 모두 내구화돼야 생성된다.

다음 DELETE 직전 `inspect_object_absence`를 다시 실행하고 저장된 evidence
digest와 현재 결과를 대조한다. 늦은 이전 이름 replacement, 다음 객체 UID
교체, node/boot/name snapshot drift는 intent 전에 중단한다. 요청 이후
replacement/drift도 후속 snapshot에서 감지하며 이미 기록된 intent/reply를
임의로 재시도하거나 되돌리지 않는다. 8개 journal과 마지막 absence evidence는
프로세스 재시작 후 동일 predecessor head chain으로 다시 검증된다.

마지막 ServiceAccount 부재까지 보존되면 `rollback_chain_complete=true`다.
이는 이 로컬 합성 API에서 설치 후보 8개가 UID 조건부 순서로 사라졌다는
제한된 상태다. API 404·RBAC/설정 객체 부재는 NRI Unix peer FD, observer
process, allocation fence, GPU 물리 반환, Unknown 예약·Credit·호출 slot
해제 또는 usage/release 생성 증거가 아니다. 따라서 마지막에도
`cleanup_complete=false`, `gpu_released=false`이며 기존 중앙 회계 경로를
호출하지 않는다. `child_cleanup_verified` 호환 필드는 유지하지만 generic
단계의 실제 의미는 `cleanup_evidence_verified`와
`predecessor_absence_verified`다.

현재 H200 전용 system/trial namespace·비공유 node, Node/host CRI 접근과
좁은 write 자격, pullable digest, managed DB 범위는 제공되지 않았다. 실제
cluster/host/DB/GPU/회계 변경은 0이다. 다음 필수 단계는 이 정확한 격리
대상과 허용 변경/복구 범위를 현재 probe로 다시 확인하고, 실제 S1 canary의
source 원문·head/ACK/재전송을 기존 중앙 observation→usage/release·원장·
Credit 경로에서 수용하는 것이다. 그 뒤 P2 동일 설치 사용자 여정과 P3
배포·복원 수용을 진행한다.

[검증 JSON](../evidence/nri-s1-pilot-complete-uid-rollback-chain-2026-09-23.json):
관련 13파일 **363/363 통과**(경고2), 전체 **4,554건 수집만** 했다.
S1 `NotReadyForApproval`, P1-O3/V1/V2·P2·P3 미수용이다.
