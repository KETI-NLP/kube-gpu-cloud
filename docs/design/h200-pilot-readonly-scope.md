# v0.161 H200 격리 pilot 읽기 전용 범위 대조

2026-09-23 KST, 기반 `fc2eedb`, schema057. 사용자의 H200 클러스터 pilot 승인에
따라 [검증 JSON](../evidence/h200-pilot-readonly-scope-2026-09-23.json)의
읽기 전용 조회와 SelfSubjectAccessReview만 수행했다. 이번 단계에는
Kubernetes 객체 생성·변경·삭제, host NRI socket 연결, managed DB·GPU 작업이 없다.

현재 context는 `5a068f30-1b7c-11f1-9ccf-246e96592200@mlx-kpb4r/p-keti-airc-h200-128`,
API v1.33.4다. 자격 주체는 API 403 응답상
`system:serviceaccount:a-5a068f30-1b7c-11f1-9ccf-246e96592200:default`다.
`kube-system` Namespace GET·Node LIST·Namespace LIST는 403이었다.
`auth can-i get namespaces/kube-system`은 yes를 반환했으나 실제 GET은
403이므로 권한 증거로 승격하지 않는다. context namespace
`p-keti-airc-h200-128`의 UID는 `a9edc4ac-6699-41ea-9d3c-0eb550a91028`이며
조회 시 Pod 842개(16 Running, 9 Pending, 815 Succeeded, 2 Failed),
ResourceQuota 11개가 있었다. NetworkPolicy LIST는 403이어서 격리를
확인하지 못했다. 이는 격리 pilot 전용 namespace라는 근거가 아니다.

SelfSubjectAccessReview에서 새 Namespace·ClusterRole·ClusterRoleBinding·
DaemonSet·Role 생성과 Node GET은 no였다. 기존 context namespace의
Pod·Job CREATE는 yes였지만 공유 namespace의 새 workload를 허용한다는
사실만 뜻한다. 이 권한으로 S1의 10객체 후보를 설치하거나 host-level NRI
관측의 영향·rollback을 검증할 수 없다. 특히 기존 후보는 `local`/
`workstation1` UID·boot·CA·ServiceAccount·hostPath에 고정돼 있으므로
H200 context로 단순 치환하거나 현 Pod CREATE 권한을 설치 승인으로
해석하지 않는다. Node UID/boot/GPU/점유·host socket/journal·다른
workload 영향, pullable registry digest, managed DB 대상은 확인하지 못했다.

다음 필수 단계는 H200에서 사용할 **전용 pilot namespace와 정확한 node/host**,
관리 책임자와 허용 변경·rollback 범위, managed DB·registry 식별자를
확정하는 것이다. 그 범위에 맞는 좁은 조회/생성 권한과 PSA·NetworkPolicy·
NRI socket/journal·타 workload 영향을 사전 대조한 뒤 별도 source/키로
S1 canary를 실행한다. 실제 독립 allocation/fence→중앙 usage/release·원장·
Credit과 두 rank GPU 추론은 그 다음이다. 현재 S1 `NotReadyForApproval`,
P1-O3/V1/V2·P2·P3 미수용을 유지한다. 404·Pod 종료·관측 누락을 물리
GPU 반환이나 fence로 간주하지 않는다.
