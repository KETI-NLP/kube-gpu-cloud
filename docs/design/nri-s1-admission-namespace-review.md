# S1 Namespace·PSA 경계 읽기 전용 검토 — v0.132

2026-09-22 KST. [v0.131 대상 pin](nri-s1-target-identity-contract.md)을 재사용하고 S1의 두 정확한
Namespace `gpu-platform-source-system1`·`gpu-platform-source-trial1`만 추가 GET한다. 첫 cluster/node
UID·boot·Ready가 과거 등록 기준과 맞을 때에만 조회하고, 마지막에 cluster/node를 재조회해 중간 UID·boot·
runtime·Ready 변화를 거절한다. `kubectl --raw`의 정확한 Namespace 404만 부재로 정규화하고 403·네트워크·
다른 응답은 실패로 둔다. 원본 객체·credential·stderr를 기록하지 않고 UID/삭제/PSA `enforce` 라벨만
축약한다. 이 시점 snapshot은 재조회 직후의 변화까지 막는 lock이나 설치 권한이 아니다.

실제 지정 `local` 대상의 6개 읽기 요청에서 cluster `6ed4093c-ef08-4bab-947c-d60283ac91d1`,
workstation1 `cc37d04e-4cc6-4613-b278-7b1f5ee6bea2`, boot
`b75565e4-29cf-4559-a17b-90371d0f177d`는 전후 일치·Ready였다. 두 S1 Namespace는 모두 404로
부재였다. 따라서 기존 이름 충돌이 없다는 시점 관측만 가능하며 새 Namespace의 PSA 기본 정책,
DaemonSet/Job 실제 Pod admission, ServiceAccount/RBAC 및 생성 가능성은 확인되지 않았다.

현재 후보의 관측기 DaemonSet은 `/run/nri/nri.sock` 읽기 전용과 source journal 쓰기 가능 hostPath를
요구한다. [Kubernetes v1.35 Pod Security Standards](https://v1-35.docs.kubernetes.io/docs/concepts/security/pod-security-standards/)의
Baseline은 hostPath를 금지하고 Restricted도 그 제한을 포함한다. [동일 버전 PSA 문서](https://v1-35.docs.kubernetes.io/docs/concepts/security/pod-security-admission/)에
따라 namespace `enforce` 라벨·기본값·면제 및 실제 생성 Pod 평가를 구분해야 한다. 이는 문서상의
정책 제약이지 이 클러스터의 admission 판정이 아니다. 후보 Namespace는 라벨을 선언하지 않는다.
오프라인 reviewer는 Namespace metadata에 임의 PSA/기타 라벨·주석이 추가되면 거절하도록 강화했고
`namespace_psa_policy_undeclared`와 hostPath 제약을 명시한다. 자동으로 `privileged`를 지정하지 않는다.
그런 라벨/면제는 해당 namespace의 hostPath 허용 범위와 다른 workload에 미치는 영향·권한을 별도
검토해야 한다.

실제 운영자 kubeconfig mode `0664`는 owner-only가 아니다. 파일 변경 없이 위험으로 보존한다.
host NRI socket/journal·kubelet 설정·다른 workload의 시작 지연, 이미지 pull 가능 digest/전체 OCI·OS
SBOM, 현재 자격 주체/CREATE·server dry-run/정확한 PSA 기본값, 생성 UID/rollback은 미검증이다.
실제 POST/DELETE·host 변경·기존 DB·중앙 usage/release·원장·Credit 변경은 0이다. S1은 계속
`NotReadyForApproval`이고 P1-O3/V1/V2의 독립 allocation/fence/물리 반환·정산 수용과 별개다.

[검증 JSON](../evidence/nri-s1-admission-namespace-2026-09-22.json)에 로컬 합성 시험과 실제 읽기를
분리했다. 다음은 이미지의 registry pull digest·전체 SBOM과 대상 PSA 기본값/정확한 RBAC·host 권한을
증거로 확보하고 영향·승인 범위에 대조하는 것이다. CREATE 권한이 필요한 server dry-run은 GET-only
확인의 연장이 아니다.
