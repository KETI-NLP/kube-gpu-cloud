# v0.164 S1 pilot system·trial 두 namespace 신원 범위

2026-09-23 KST, 기반 `5c753b4`, schema057. [v0.163 단일 namespace
확인 포트](nri-s1-pilot-target-probe.md)는 과거 후보의 실제 범위인 system·trial
두 namespace 중 하나만 검증한다. 이번에는 기존 v1 target 입력·반환 필드를
유지하면서 `gpu-platform-nri-s1-pilot-target/v2`를 추가했다. v2는
`namespace`/`namespace_uid` 대신 `system_namespace`/`system_namespace_uid`와
`trial_namespace`/`trial_namespace_uid`를 정확히 요구한다.

target 입력에서 두 namespace의 이름·UID 중복과 `default`·`kube-system`·
`kube-public`·`kube-node-lease` 지정을 거부한다. 지정 kubeconfig의 endpoint·
CA·inline token 방식 확인 후 `kube-system`, system namespace, trial namespace,
Node의 정확한 GET만 두 회차 수행한다. 각 namespace UID·삭제 시각과 Node
UID·boot/runtime/Ready/cordon을 전후 대조한다. 한 namespace의 403·UID
변경을 다른 namespace의 성공이나 404로 대체하지 않는다. 파일 descriptor
고정과 owner-only/단일 파일 경계는 v0.163을 따른다.

이 결과는 **두 namespace의 순간 신원 조회**이지 namespace 격리·Pod
비점유·PSA/NetworkPolicy/admission, host NRI 영향, 설치 주체의 CREATE
권한 또는 GPU allocation/fence가 아니다. 특히 H200 기존 공유 namespace
`p-keti-airc-h200-128`에 S1 객체를 배포해도 된다는 뜻이 아니다. 과거 S1
10객체 renderer/reviewer는 아직 `local/workstation1`·고정 namespace에 묶여
있어 v2 target을 곧바로 설치 manifest로 변환하지 않는다. live 시도 전
전용 system/trial namespace와 비공유 정확한 node/host, 자격/RBAC·PSA·
NetworkPolicy, managed DB·registry, host 변경·rollback을 확정해야 한다.

[검증 JSON](../evidence/nri-s1-pilot-two-namespace-scope-2026-09-23.json):
신규 target 시험 33건+기존 고정 대상 23건, **56/56 통과**(경고2).
전체 **4,444건 수집만** 했다. 실제 cluster/host/DB/GPU/회계 변경 0,
S1 `NotReadyForApproval`, P1-O3/V1/V2·P2·P3 미수용이다.
