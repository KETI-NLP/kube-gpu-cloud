# S1 NRI source의 현재 신원·오프라인 후보 검토 — v0.123

2026-09-22. [로컬 canary](nri-canary-preflight-contract.md)의 등록 전 경계를 현재 Kubernetes 신원 조회로 강화하고, 설치 후보의 위험 표면을 **오프라인에서 거절**하는 코드다. 실제 NRI plugin 등록·cluster/host 쓰기는 하지 않았다.

이 S1 포트는 `workstation1`과 `system:serviceaccount:gpu-platform-source-system1:boundary-observer1`만 허용한다. 다른 node 또는 SA는 별도 범위 검토 없이는 구성할 수 없다.

`SourceIdentity.connect`는 명시 HTTPS origin·CA SHA256·token 경로·기대 ServiceAccount principal·node 이름을 요구하고 기존 TLS transport를 사용한다. `verify`는 SelfSubjectReview로 호출 주체를 확인한 뒤 `kube-system` Namespace UID와 지정 Node UID·이름·Ready·runtime 종류·boot ID를 조회한다. 로컬 `/proc` boot ID를 조회 전후 대조하고 등록의 cluster/node/boot와 모두 맞아야 `open_source`가 key/outbox를 열 수 있다. 조회 실패·토큰 교체·node 삭제/비Ready·boot 교체는 등록 전에 중단된다. 이 스냅샷은 일회성 시작 전 대조이며 이후 지속 현재성, allocation/fence·물리 반환의 권한은 아니다. 테스트의 fake API 결과는 실제 클러스터 증거가 아니다.

이 신원 조회에는 기존 S1 초안의 `nodes/workstation1 get` 외에 `namespaces/kube-system get`과 `selfsubjectreviews create`가 필요하다. 후자는 자기 주체 확인 요청이지만 POST이며 workload 변형은 하지 않는다. ServiceAccount token 자동 mount와 API egress/TLS가 필요하다. 이는 **기존 승인 권한에 포함됐다는 주장이 아니라 새 배포 영향**이다. 실제 RBAC 권한·Pod Security Admission·socket owner/mode·SELinux/AppArmor와 API 접근 가능성은 현재 node에서 확인하지 않았다.

`nri_s1_review.review_candidate`는 JSON 후보의 상한10객체, namespace/SA/ConfigMap pin, node1 `metadata.name` affinity, digest 이미지, socket `Socket`와 사전 생성된 source journal `Directory` 두 hostPath, 최소 RBAC, 비privileged container, GPU0·gate·300초 Job을 점검한다. 검사 후에도 `apply_authorized=false`, `uid_guarded_rollback_ready=false`이며 보고서의 rollback 이름 목록에는 실제 UID가 없다. 이미지 digest의 존재·SBOM/실행 진입점, 개인키·registration의 host 선배치·owner, 소켓 접근, namespace Pod Security Admission, 생성 전 객체 이름 충돌, 실제 Job UID/gate 제거, API server dry-run 및 타 workload 지연은 검증하지 않는다. 특히 hostPath를 쓰려면 해당 namespace의 Pod Security 정책과 host journal 생성 영향이 별도 승인 대상이다.

시험 후보는 합성 JSON이고 Kubernetes가 수용한 manifest가 아니다. 정책 검토 통과만으로 설치하지 않는다. 실제 render/image/권한·UID 기록/중단·롤백을 완성해 영향 범위를 현 승인과 대조한 다음 S1 canary를 판단한다. S3 allocation/fence/full release와 중앙 usage/release·원장·Credit는 변경하지 않는다.
