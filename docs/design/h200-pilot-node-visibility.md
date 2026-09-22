# v0.162 H200 pilot 노드 가시성 대조

2026-09-23 KST, 기반 `d2a2623`, schema057. [앞선 권한 대조](h200-pilot-readonly-scope.md)에
이어 같은 context와 namespace를 읽기 전용으로 조회했다. workload 이름을 제외한
집계 [검증 JSON](../evidence/h200-pilot-node-visibility-2026-09-23.json)을 남긴다.
Kubernetes 객체·host·managed DB·GPU·중앙 회계 변경은 없었다.

`p-keti-airc-h200-128`에서 실행 중인 Pod 16개 중 15개가 서로 다른
`h200-*` 노드에 있으며 각각 `nvidia.com/gpu: 8`을 요청했다. 나머지 한
Pod는 CPU 노드에 있고 GPU 요청이 없었다. 따라서 **현재 namespace에서
보이는 그 15개 H200 노드를 빈 pilot 노드로 간주할 근거는 없다**. 이는
Pod의 선언적 요청 합계이지 실제 GPU 점유·node allocatable·다른 namespace의
workload 또는 클러스터 전체 여유 GPU의 측정은 아니다. Pod 종료·API 404·
관측 누락으로 물리 반환을 추정하지 않는다.

`auth can-i get nodes/h200-03-w-4109`는 `no`였고 해당 Node 실제 GET도
403이었다. Node UID·boot·allocatable·host NRI 상태와 다른 노드의 존재를
확인할 수 없다. 현재 namespace ResourceQuota 11개 중 GPU 필드가 있는
`test-zone-quota`의 `requests.nvidia.com/gpu` hard/used는 모두 0이다.
그 quota가 어떤 Pod에 적용되는지 확정하지 못했으므로 이를 namespace
전체의 GPU 여유 또는 admission 결과로 해석하지 않는다.

사용자가 H200 격리 pilot을 승인했어도 현재 공유 namespace와 자격으로
host-level S1 canary를 설치하면 기존 workload에 영향을 줄 수 있다.
전용 pilot namespace 및 격리된 정확한 node/host, 그 노드의 조회·설치
주체/RBAC, PSA·NetworkPolicy, host socket/journal·rollback 범위,
managed DB와 pullable registry digest를 먼저 확정해야 한다. 그런 대상이
확인되면 해당 범위에서 S1 공급망/license/CVE·권한·host 영향 검토 후
canary→실제 독립 allocation/fence→중앙 usage/release·원장·Credit을
검증한다. 그 전 S1 `NotReadyForApproval`, P1-O3/V1/V2·P2·P3 미수용이다.

제품 코드는 변하지 않았다. 이번 단계 제품 시험 0건이며, 최신 전수 시험은
v0.160의 로컬 4,411/4,411 통과다. 합성 증거를 실제 allocation/fence
권한으로 승격하지 않는다.
