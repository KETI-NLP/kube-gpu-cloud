# S1 cluster-scope RBAC 이름 경계 — v0.134

2026-09-22 KST. [Namespace·PSA 조회](nri-s1-admission-namespace-review.md)에 후보
`ClusterRole`과 `ClusterRoleBinding`의 정확한 이름 `boundary-observer-scope1` 조회를 더했다.
`scripts/probe_nri_s1_target.py --admission-namespaces --cluster-scope-names`는 명시한
`local` kubeconfig의 endpoint/CA를 pin하고, 첫 cluster/node UID·boot·Ready 확인 후 두
Namespace와 두 cluster-scope 객체를 정확한 경로로 GET한다. 마지막에 cluster/node를 재조회해
UID·boot·runtime·Ready 변경을 거절한다. 정확한 Kubernetes 404만 시점 부재로 취급하고
403·다른 404·불완전/다른 객체 응답은 실패로 둔다. stderr, 원본 객체와 credential은 남기지 않는다.

실제 대상에서 총 8개 API GET(전후 신원 4, 후보 이름 4)을 수행했다. 기존 cluster/node UID와
boot가 전후 일치하고 Ready였다. 두 Namespace, 후보 ClusterRole/Binding은 모두 404였다.
`credential_file_owner_only=false`(mode `0664`)는 여전하다. 이름 부재는 조회 시점의 충돌
여부일 뿐 생성 잠금이나 CREATE·`bind`·`escalate` 권한, API server admission, 실제 SA 권한의
증거가 아니다. Namespace가 없으므로 그 안의 ServiceAccount/ConfigMap/Role/Binding/
DaemonSet/Job 이름·PSA·Pod admission은 검사하지 않았다. [Kubernetes RBAC 문서](https://v1-35.docs.kubernetes.io/docs/reference/access-authn-authz/rbac/)의
역할 생성/바인딩 권한 경계도 후보 manifest의 오프라인 정책 검토와 별도다.

후보 ClusterRole은 `nodes/workstation1:get`, `namespaces/kube-system:get`,
`selfsubjectreviews:create`만 선언하며 ClusterRoleBinding은 S1 전용 ServiceAccount 하나에
묶인다. 그래도 cluster-scope 객체 생성·바인딩 자체가 새 권한이고, SelfSubjectReview는 POST다.
관측기 DaemonSet은 `workstation1`의 NRI socket과 쓰기 가능한 journal hostPath를 요구한다.
실제 NRI 등록은 해당 노드의 다른 컨테이너 lifecycle callback 지연·실패 표면을 만들 수 있고,
journal 선배치·권한/SELinux/AppArmor·중단/UID rollback 검토가 필요하다. 이번에는 host
socket/journal을 열거나 노드 설정을 변경하지 않아 그 영향은 측정하지 않았다. 앞선 CPU Job
pilot 허용 범위가 새 cluster-scope 권한이나 host-level plugin 등록을 자동 포함하지 않는다.

로컬 fake 응답 시험은 이름 충돌·403·형식 불일치·부트 변경을 거절한다. 이것은 합성 시험이며
실제 server CREATE/dry-run 또는 allocation/fence/물리 GPU 반환 권한이 아니다. 실제 POST,
설치/삭제, host/DB/중앙 usage/release·원장·Credit 변경은 0이다. S1 `NotReadyForApproval`,
P1-O3/V1/V2 미수용이다. [검증 JSON](../evidence/nri-s1-cluster-rbac-name-2026-09-22.json)을 따른다.

다음은 승인된 registry pull digest와 독립 전체 이미지 SBOM을 확보하고, 정확한 PSA 기본값,
자격 주체/권한, host socket·journal/타 workload 영향과 중단 범위를 승인에 대조하는 것이다.
CREATE 권한이 필요한 server dry-run이나 실제 S1 canary는 그 뒤 별도 범위에서 검증한다.
