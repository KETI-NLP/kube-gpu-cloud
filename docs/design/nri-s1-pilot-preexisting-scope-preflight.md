# v0.166 S1 pilot 사전 준비 namespace 읽기 전용 사전점검

2026-09-23 KST, 기반 `231b9fa`, schema057.
[8객체 오프라인 후보](nri-s1-pilot-preprovisioned-candidate.md)는 사전 준비된
system·trial namespace 두 개를 전제로 한다. 이번에는 기존 과거 10객체
`inspect_cluster`를 변경하지 않고 `inspect_pilot_cluster`를 추가했다.
명시 v2 target·source 등록·8객체 reviewer를 먼저 통과하지 못하면 API에
접촉하지 않는다.

호출자가 제공한 API port에서 정확한 `kube-system`, system/trial namespace,
Node를 GET해 이름·UID·삭제 시각과 node boot/runtime·Ready·cordon을 검사한다.
그 뒤 8개 후보 객체의 정확한 경로만 GET하고 같은 네 identity GET을 다시 한다.
404는 해당 시점의 이름 부재로만 취급하며 다른 상태, 특히 403은 그대로
실패한다. 기존 이름이 있으면 UID를 충돌 목록에 남기되 자동 덮어쓰기나
삭제를 하지 않는다. 두 조회 사이 UID/boot/runtime이 달라지면 snapshot을
반환하지 않는다. 전체 성공 결과에서도 `install_authorized=false`,
`namespace_isolation_verified=false`, API endpoint/CA 및 실제 source 등록·
credential 주체·RBAC/PSA/egress 검증은 false다. 합성 API port의 응답을
실제 allocation/fence·GPU 반환 권한으로 승격하지 않는다.

이는 GET-only 로컬 port이며 현재 H200의 Node GET 403, 전용 두 namespace·
비공유 node 미제공, managed DB/registry·host 영향 미확정 상태에서 live
호출하지 않았다. 구 과거 preflight/dry-run/install journal/rollback은 여전히
10객체 `workstation1` 경계다. 다음에는 사전 준비 namespace의 8객체
server-side admission dry-run과 UID 기반 설치·rollback 경계를 별도로
대조해야 하며, 그 전 `kubectl apply`나 host socket 등록은 하지 않는다.

[검증 JSON](../evidence/nri-s1-pilot-preexisting-scope-preflight-2026-09-23.json):
초기 pilot 단독 시험은 전후 GET 수의 잘못된 시험 기대값으로 8통과·1실패였고,
기대값 수정 후 pilot 12/12, 관련 6파일 **142/142 통과**(경고2)했다.
전체 **4,471건은 수집만** 했다. 실제 cluster/host/DB/GPU·중앙 회계 변경0,
S1 `NotReadyForApproval`, P1-O3/V1/V2·P2·P3 미수용이다.
