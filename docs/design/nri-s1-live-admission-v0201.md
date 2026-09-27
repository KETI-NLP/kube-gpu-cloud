# v0.201 S1 실제 클러스터 admission과 core API 권한 정상화

2026-09-27 KST. [현재 상태](status.md),
[검증 기록](../evidence/nri-s1-live-admission-v0201-2026-09-27.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 목적과 하드웨어 경계

H200이 없는 현재 Rancher local 클러스터에서 P1 source 설치 직전 단계인 고정 target 신원, 최소 권한,
Pod security와 Kubernetes admission을 실제 API로 검증했다. 이 단계는 GPU 연산이나 모델별 성능을 사용하지
않으므로 H200을 요구하지 않는다. `workstation1`의 TITAN RTX와 `spark-6bd6`의 GB10은 현재 기능 pilot
후보이며, H200 driver/NCCL·메모리 규모·성능과 H200 실기종 호환성은 별도 수용 조건으로 남긴다.

대상은 cluster UID `6ed4093c-ef08-4bab-947c-d60283ac91d1`, direct API
`https://10.1.92.12:6443`, CA SHA-256
`9ec55674a2fd95cd13d891b6d19679e6f9dcc80c136076fbc8ab192297b44a86`,
node `workstation1` UID `cc37d04e-4cc6-4613-b278-7b1f5ee6bea2`, boot
`b75565e4-29cf-4559-a17b-90371d0f177d`로 고정했다. LWS controller와 Volcano deployment3은
각 1/1 Ready였다. `workstation2`는 control-plane이고 cordon 상태라 대상에서 제외했다.

## 격리 bootstrap과 실제 주체

두 전용 namespace, admission ServiceAccount, namespace Role/RoleBinding 각2, installer
ClusterRole/Binding, ResourceQuota2, default-deny NetworkPolicy2의 총13개 객체를
`gpu-platform.dev/pilot=v0201`로 생성했다. namespace UID와 모든 bootstrap 객체 UID는 검증 JSON에
기록했다. system namespace는 NRI hostPath 후보의 admission 검사를 위해 PSA enforce privileged,
audit/warn restricted이고, trial namespace는 enforce/audit/warn restricted다. Pod는 만들지 않았고
장기 ServiceAccount token Secret도 없다.

Rancher 관리자 kubeconfig의 `kubectl auth can-i --as`는 차단돼야 할 요청까지 `yes`로 보여 권한
증거에서 제외했다. 대신 TokenRequest로 만든 1시간 토큰을 owner-private `/tmp` 파일로만 보관하고 direct
API에 SelfSubjectReview/AccessReview를 보냈다. 실제 주체는
`system:serviceaccount:gpu-platform-pilot-system-v0201:s1-admission`이었다. 지정 node GET,
system DaemonSet CREATE, trial Job CREATE, candidate RBAC CREATE와 review API만 허용됐다. 다른 node,
trial DaemonSet/Pod, system Secret, Namespace, ClusterRole PATCH와 기존 `admin` ClusterRole DELETE는
거절됐다. 이 토큰·kubeconfig·private key는 출력하거나 Git에 보존하지 않는다.

## 발견한 호환성 결함과 수정

첫 admission 실행은 첫 ServiceAccount에서 `S1PilotCreateAccessDenied`로 fail-closed했다. Kubernetes
SelfSubjectAccessReview는 core API group의 기본값인 빈 문자열을 `omitempty`로 응답에서 생략하지만,
제품은 요청의 `group: ""`와 응답을 사전 그대로 비교했다. 실제 RBAC 응답은 ServiceAccount와 ConfigMap
CREATE를 모두 `allowed: true`로 판정했다.

`_current_authority`는 이제 응답 resourceAttributes가 사전일 때에만 복사하고, 누락된 `group`만 빈 core
group으로 정상화한 뒤 전체 속성을 정확히 비교한다. 비어 있지 않은 apps/RBAC/batch group의 누락·변조나
추가 속성을 허용하지 않는다. 회귀시험은 core group 생략은 수용하고 DaemonSet group을 빈 값으로 바꾼
응답은 거절한다.

DaemonSet과 CPU Job의 Pod securityContext에는 `seccompProfile.type=RuntimeDefault`를 추가했다.
offline reviewer도 exact RuntimeDefault를 요구하며 누락과 `Unconfined`를 모두 거절한다. 기존 non-root,
capability drop, read-only root, no host network/PID/IPC 경계는 그대로다.

## 실제 admission 결과와 한계

수정 뒤 같은 고정 target과 실제 주체로 8개 후보 각각 직전 subject/access를 재검사하고
`?dryRun=All&fieldValidation=Strict` POST를 실행했다. ServiceAccount, ConfigMap, Role, ClusterRole,
RoleBinding, ClusterRoleBinding, DaemonSet, Job의 **8/8**이 통과했다. 전후 cluster/namespace/node UID,
boot와 containerd runtime이 같고 exact-name GET은 모두 404였다. 최종 재조회에서도 후보 객체0, Pod0이며
non-dry-run CREATE와 generated UID 기록은 없다. receipt SHA-256은
`e61c13b1735c3cc4ac119fe11ec25a71db246487ddf21475898a6e325870a6df`이고 owner-private `/tmp`에만 있다.

registration은 현재 device-plugin Pod UID를 scope 형식 검증에 사용한 **preflight-only source**다.
observer image는 로컬 content ID에 고정했지만 registry RepoDigest가 없어 pullable로 수용하지 않았다.
따라서 실제 NRI source, user LWS Pod, allocation/fence/deadline/physical-release 권한, host socket/journal,
원문·head/ACK/replay, GPU 실행과 중앙 accounting은 검증하지 않았다. admission 8/8이나 API404를 물리 GPU
반환·재실행 차단·설치 승인으로 해석하지 않는다.

코드 회귀는 권한·review·dry-run·admission receipt·install·rollback·lifecycle 관련8파일
**148/148 통과**(경고2)했고 Ruff/format760, mypy406, compileall, OpenAPI와 design check가 통과했다.
최신 전체 수집은4,872건이다. 이번 변경 뒤 전체4,872건을 실행한 것은 아니며 v0.200의
4,867/4,867 전체 실행과 구분한다.

현재 host 관측에서 `/run/nri`는 root:root 0700이고 socket은 root:root 0755이며
`/var/lib/gpu-platform`이 없다. UID10001 observer는 현재 접근할 수 없다. Rancher management cluster에서
chmod·host directory 생성·runtime 변경은 수행하지 않았다. 다음 티켓은 pullable multi-arch observer
digest와 UID10001 host 경로를 rollback 가능한 별도 host 변경 범위로 준비한 뒤 한 번의 receipt-bound
canary를 설치하는 것이다. 그 후 동일 LWS의 raw→head/ACK/replay를 기존 observation→usage/release·원장·
Credit 경로에 수용하고, 이어 실제 GPU(P1-V2), 같은 배포 P2 사용자 여정, P3 배포/복원 수용을 진행한다.
