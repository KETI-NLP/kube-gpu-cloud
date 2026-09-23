# v0.178 S1 pilot receipt-bound 한 전이 rollback CLI

2026-09-23 KST, 기반 `6483af6`, schema057.
[v0.177 한 객체 설치 CLI](nri-s1-pilot-one-step-install-cli.md)의 완료 journal과
admission receipt를 기존 UID-precondition DELETE·Job/DaemonSet cleanup·API absence
journal에 연결했다. `gpu-platform-nri-s1-pilot-rollback-step`은 한 호출에서 DELETE
하나 또는 cleanup 증거 하나만 내구화하며 자동 반복과 회계 경로가 없다.

## 상태와 CAS

`--status`는 CA/token, Kubernetes, CRI에 접촉하지 않는다. install journal과 존재하는
delete journal을 SQLite read-only mode로 열고 연속 operation index, 현재 event head,
다음 전이를 보고한다. 가능한 상태는 `Delete`, `VerifyJobChildren`,
`VerifyDaemonSetHost`, `VerifyObjectAbsence`, `UnknownDeleteOutcome`,
`AlreadyComplete`이다. 누락된 중간 journal 뒤에 후속 journal이 있으면 corruption으로
중단한다.

`--execute`는 status가 준 `expected-operation-index`와 `expected-event-head`를
자격 파일/API 접촉 전에 CAS한다. 같은 head의 경쟁 호출은 SQLite intent/evidence
transaction에서 하나만 새 전이를 commit한다. DELETE는 현재 target identity,
이전 cleanup currentness, 객체 UID, 현재 주체와 DELETE access를 다시 검사하고 exact
UID precondition intent를 먼저 내구화한 뒤 한 번만 보낸다. 응답 유실·409는
`UnknownDeleteOutcome`으로 남고 재시작해도 재전송하지 않는다.

rollback 순서는 Job, DaemonSet, ClusterRoleBinding, RoleBinding, ClusterRole, Role,
ConfigMap, ServiceAccount이며 Namespace는 삭제하지 않는다. 각 DELETE 다음 호출은
Job child, DaemonSet Pod/CRI/source retention 또는 해당 API 이름 부재를 별도 증거로
내구화한다. DaemonSet 증거와 세 번째 DELETE에는 명시 crictl/CRI endpoint,
runtime socket, source journal root, host UID가 함께 필요하다. 8 DELETE + 8 evidence,
총 16개 명시 호출 뒤 `rollback_chain_complete=true`가 된다.

이 완료는 API UID rollback chain만 뜻한다. CRI에서 observer container가 보이지 않고
runtime socket·source 원문이 보존돼도 Unix peer FD 부재, 물리 GPU 반환, allocation
fence, Unknown 예약·Credit·호출 slot 해제 또는 중앙 정산을 증명하지 않는다.
`cleanup_complete`, `host_or_gpu_release_verified`, 중앙 회계 변경은 계속 false다.

## 현재 H200 재검증

사용자가 pilot 사용을 승인한 뒤 명시 H200 kubeconfig를 다시 읽기 전용으로 확인했다.
client v1.35.3/server v1.33.4로 minor skew 경고가 유지되고 kubeconfig mode는 `0664`다.
현재 주체는 project service account이며 기본 `p-keti-airc-h200-128` Namespace는 Active,
Istio enabled인 기존 공유 범위다. Namespace get/list만 가능하고 Node get/list와
Namespace create는 불가하다. 기본 namespace에서 ConfigMap·Job create/delete만
가능하며 DaemonSet, ServiceAccount, Role/RoleBinding, ClusterRole/Binding의
create/delete는 모두 불가했다.

따라서 전용 두 namespace, 비공유 Node identity, 전체 8객체 좁은 권한, pullable
digest와 host rollback 범위가 없어 admission dry-run이나 CREATE를 실행하지 않았다.
SelfSubjectReview/AccessReview와 exact namespace/version GET만 수행했고 persistent
cluster/host/DB/GPU/회계 변경은 0이다. 사용자 승인 자체를 현재 기술 조건 충족으로
대체하지 않았다.

집중 **12/12**, 최종 S1 관련 30파일(HTTPS 포함) **397/397 통과**(경고2)했다.
기본 sandbox의 첫 확장 실행은 socket `EPERM`으로 355통과·40환경실패였고 동일 명령을
허용 환경에서 재실행해 395/395를 확인한 뒤 parser 2건을 추가했다. 전체 **4,621건은
수집만** 했다. 다음은 조건을 만족하는 격리 target에서 admission→8 CREATE→source
원문/ACK 관측→16 rollback 전이를 실행하고, 독립 allocation/fence 증거만 기존 중앙
usage/release·원장·Credit에 수용하는 것이다. S1 `NotReadyForApproval`,
P1-O3/V1/V2·P2·P3 미수용이다.
