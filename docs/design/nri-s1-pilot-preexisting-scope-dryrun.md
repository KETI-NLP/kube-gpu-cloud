# v0.167 S1 pilot 사전 준비 namespace 8객체 개별 dry-run

2026-09-23 KST, 기반 `a2e3ca9`, schema057.
[8객체 후보](nri-s1-pilot-preprovisioned-candidate.md)와
[GET 사전점검](nri-s1-pilot-preexisting-scope-preflight.md)을 전제로 한다.
과거 `local/workstation1` 10객체 dry-run은 변경하지 않았다.

`dry_run_pilot_candidate`는 주입된 API port, 검토된 등록·v2 target·8객체를
입력받는다. 후보·target 검토를 API 접촉 전에 끝내고, 기존 두 namespace와
Node 신원 및 8개 객체 이름을 정확한 GET으로 전후 검사한다. 시작 시 이름
충돌이 있으면 POST하지 않는다. ServiceAccount, ConfigMap, Role, ClusterRole,
RoleBinding, ClusterRoleBinding, DaemonSet, Job 순으로 각각 컬렉션에
`POST ?dryRun=All&fieldValidation=Strict`를 보낸다. 각 응답의 GVK·이름·
namespace를 대조하고 바로 해당 객체 이름을 GET해 404만 이름 부재로
받는다. 403·응답 유실·응답 불일치·존재 객체·UID/boot/runtime 변화는
중단하며 자동 재시도나 보정 DELETE는 없다. dry-run 응답의 임시 UID를
설치 저널·rollback 증거로 기록하지 않는다.

이것은 **개별 객체**의 합성 admission 포트 시험이다. 순서상 선행 객체가
실제로 생성되지 않으므로 여덟 객체의 결합 설치, RBAC/PSA/egress,
controller의 생성 Pod, NRI host socket, 실제 source 원문이나 반환·정산을
검증하지 않는다. Kubernetes server-side dry-run은 저장하지 않는 POST지만
일반 CREATE 권한과 admission/webhook을 통과해야 하므로 실제 cluster 호출도
별도 변경 범위 확인이 필요하다. 반환값은 `install_authorized=false`,
`combined_admission_or_dependency_order_verified=false`,
`generated_uids_recorded=false`다. 404는 물리 GPU 반환·재실행 차단의 증거도
아니다. 중앙 usage/release·원장·Credit 경로는 변경하지 않았다.

현재 H200의 Node GET 403, 전용 system/trial namespace·비공유 node·좁은
자격·managed DB/registry 및 host 영향/복구 범위 미확정 상태에서 live POST는
수행하지 않았다. 다음 필수 단계는 실제 target/자격·영향 대조와 별도 8객체
UID 저널 설치·CAS형 소유 UID rollback 경계를 로컬 구현하고, 범위가
충족된 격리 pilot에서 신원 재검사→admission→S1 canary→독립
allocation/fence→기존 중앙 정산 수용이다.

[검증 JSON](../evidence/nri-s1-pilot-preexisting-scope-dryrun-2026-09-23.json):
관련 6파일 **153/153 통과**(경고2), 전체 **4,482건 수집만** 했다.
실제 cluster/host/DB/GPU·중앙 회계 변경0. S1 `NotReadyForApproval`,
P1-O3/V1/V2·P2·P3 미수용이다.
