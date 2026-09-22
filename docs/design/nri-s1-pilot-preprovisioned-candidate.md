# v0.165 사전 준비된 S1 pilot namespace용 8객체 검토 후보

2026-09-23 KST, 기반 `f4f771e`, schema057. [두 namespace 신원 계약](nri-s1-pilot-two-namespace-scope.md)의
v2 target은 이미 존재하는 system·trial namespace의 UID를 요구한다. 따라서 과거
`local/workstation1`의 Namespace 생성2개를 단순히 H200 이름으로 치환한
10객체 후보는 충돌한다. 이번 독립 로컬 구현은 **관리자가 두 전용 namespace를
사전 준비한다는 가정**의 별도 8객체 검토안이다.

`render_candidate(..., pilot_target=v2)`와 CLI `--pilot-target-file`은
owner-only target·source registration의 cluster UID·node UID·boot 일치를
확인한 뒤 ServiceAccount·ConfigMap·DaemonSet·Role·RoleBinding·ClusterRole·
ClusterRoleBinding·CPU Job 한 개씩만 만든다. Namespace CREATE는 없으며
검토 결과의 rollback 후보에도 Namespace DELETE가 없다. 기존 v1/과거
10객체 기본 출력은 그대로다. 새 후보의 DaemonSet/Job은 같은 명시 node
affinity, trial Role은 Pod get/list/watch만, ClusterRole은 해당 Node GET·
`kube-system` GET·SelfSubjectReview CREATE만 가진다. HostPath는 기존
NRI socket와 source 전용 journal 둘만, CPU Job은 GPU0·scheduling gate·
300초 상한을 유지한다. renderer는 `review_only=true`, reviewer는
`apply_authorized=false`와 UID-guard rollback 미준비를 고정한다.

이는 합성 v2 target으로 만든 **오프라인 후보**다. 현재 H200에는 두 전용
namespace·비공유 node 및 Node GET 권한이 확인되지 않았고, 기존 S1
preflight/dry-run/install journal/rollback 포트는 여전히 과거 10객체·
`workstation1`에 고정돼 있다. 따라서 이 8객체 bundle을 그 포트에 넣거나
`kubectl apply`하지 않는다. 실제 진행 전 namespace UID·PSA/NetworkPolicy·
이름 충돌, 관리 자격/RBAC, image pull digest·license/CVE, host NRI socket/
journal·타 workload 영향·rollback, managed DB를 현재 대상에서 다시 대조해야
한다. 404·Pod 종료·관측 누락은 물리 반환/재실행 fence 증거가 아니다.

[검증 JSON](../evidence/nri-s1-pilot-preprovisioned-candidate-2026-09-23.json):
관련 5개 시험 파일 **97/97 통과**(경고2). 첫 샌드박스 실행은 AF_UNIX bind
차단으로 기존 host 시험 11건 실패·85건 통과했고, 해당 시험을 허용된
로컬 범위에서 재실행한 뒤 최종 변경 전체 97건을 통과했다. 전체 **4,459건은 수집만** 했다.
실제 cluster/host/DB/GPU·중앙 회계 변경 0, S1 `NotReadyForApproval`,
P1-O3/V1/V2·P2·P3 미수용이다.
