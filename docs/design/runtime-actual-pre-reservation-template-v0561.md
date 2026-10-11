# v0.561 — 양 노드 실제 예약 전 template 준비

기준 `58ccd79` / 제품 소스 v0.560 / schema062. [현재 상태](status.md), [검증 기록](../evidence/runtime-actual-pre-reservation-template-v0561-2026-10-12.json), [예약 전 작성기](runtime-pre-reservation-member-preparation-v0560.md)를 잇는다. 제품 소스·native 실행 코드는 변경하지 않았다. P1-O3의 실제 준비 입력을 검사했지만 최초 whole/Owned·GPU·반환·정산 수용은 아니다.

## 실제 수행

효과 전에 같은 보호 Rancher kubeconfig FD/`user-25cp2`, 두 node UID/boot/helper, 격리 system namespace UID, 제품4 Deployment UID/full spec/Ready1·API/DB Pod·Secret hash, 공식 TLS 사용자 Draft1/policy2/Credit·Ready scope3/current placement2를 확인했다. 같은 승인 native13 capability·hostPID·AppArmor Unconfined·RuntimeDefault·NNP·privileged=false·RO host root/RW exact `/var/lib/gpu-platform`·SA token off·Never의 임시 CPU Pod2를 사용했다. label 전용 ingress deny/API TCP8443-only NetworkPolicy2를 먼저 만들었다. hostNetwork/GPU request/제품 rollout/RBAC/DB 변경은 없다.

각 노드에서 실제 설치557/payload705·manifest와 caller/anchor를 검증하고 invoking-thread의 original cgroup-view에 진입했다. 기존 typed private PID1 manager와 original primary stream, kubelet pidfd를 **같은 살아 있는 프로세스**에 보존했다. 원래 FD5/노드 및 actor·library·peer pin을 유지해 각3회 current poll을 수행했다. 실제 ALL-process 반환·allocation/fence 권위를 생성하지 않았다.

현재 AMD source11/ARM2의 원문28/layout29/CNI6/key2/노드, user/pause archive, driver/GPU mapping·infrastructure3/노드를 독립 읽기로 대조했다. 실제 source TLS current는 준비 전8·정리 후8이다. source 등록/빈 ACK/session은 물리 권위가 아니다.

현재 source/caller/layout·자원·기존 승인 정책·두 recipe를 담은 여섯 키 template을 작성했다. 미래 group/Pod selector·Pod name·binding/attempt/deadline/CID를 만들지 않았다. allocation plan nonce와 독립 release session nonce는 operator 계획 값이며 실제 중앙 session/fact가 아니다. 승인된 숫자 사용자·DNS·opaque/security/resource/mount/CDI 정책은 후보 입력이며, 아래 미완료 심사를 생략하지 않는다.

native runc 상태와 shim routing root를 혼동하지 않도록 각 현재 prefix의 `state/native-runc`0700 leaf를 최초 생성·parent fsync했다. 기존29 layout pin은 변경하지 않았다. 같은 Pod의 기존 `/stage` emptyDir에만 private template과 prepared template을 O_EXCL/0600/fsync로 발행했다. v0.560의 검증된 순수 작성기4개 source를 stdin의 임시 입력으로 사용했으며 SHA를 고정했다. 설치557/native ELF를 덮어쓰거나 이를 새 native 실행 출처로 주장하지 않았다. raw token/CA/private key 공급은 없다.

두 실제 root/host 입력 template의 `prepare_template` 및 기존 private-FD `publish(..., prepare=True)` 검사가 통과했다. 네 slot은 빈 문자열이고 selector/name은 없는 원래 detached template 그대로다. 정상 runtime declaration이 아니며 준비 성공/hash가 현재 권한·native readiness가 아니다. 공식 actual group/Pod가 생기면 모든 정적 검사와 원래 중앙/graph/권한/native 심사를 다시 해야 한다.

## 실패·종료·보존

첫 AMD 준비는 host 쓰기 전에 원래 actor의 cgroup 신원 비교에서 거절됐다. holder는 original cgroup namespace에 들어가 있었지만 검사 프로세스는 Pod cgroup namespace에 있어 같은 process의 cgroup path 표현이 달랐다. 이 실패 log/terminal을 보존하고, 새 label에서 기존 승인 `OriginalCgroupView` 진입/원복을 사용했다. PID/start_ticks/UID/executable/ns·원래 핸들 검사를 완화하거나 matching metadata로 새 owner를 채택하지 않았다.

검증 후 **원래 두 holder를 정상 close**하고 FD 종료·invoking-thread cgroup namespace 원복·다른 namespace 보존·원래 child exit0을 확인했다. 따라서 현재 native lifetime이 살아 있다고 주장하지 않는다. 이번 Pod2/NetworkPolicy2만 원래 UID/RV 조건으로 정리하고 독립 GET로 정확한4개 부재를 확인했다. private template 원본은 개발 호스트의 보호 `/tmp` 증거에 보존했다. Pod/emptyDir 부재나 socket 부재를 소거/물리 반환으로 해석하지 않는다.

새 `native-runc` leaf2는 삭제하지 않고 원래 inode/owner/mode·빈 상태로 보존했다. 정리 후 기존29 layout·키2/노드·설치557·source current8·빈 raw/ACK/session 및 S1 journal을 재검사했다. 제품4 UID/full spec/Ready1·API/DB Pod·Secret/node/helper, Draft1/policy2/Credit·같은 scope3/placement2를 공식 TLS로 재확인했다. scope-worker 원래 Pod 보존은 주장하지 않는다. managed pilot의 `gp_api` verify-full/password·Repeatable Read READ ONLY에서 group/예약/hold/authority/fact/usage/ledger0을 확인했다. 보존35DB·수동 SQL·Unknown/Credit/slot 해제는 없다.

## 시험 수준

이번 실제 수용은 original holder2·current poll6·예약 전 template API 발행2·정상 종료/원복2·UID 정리/독립 부재4다. **이번 pytest 수집/실행/통과는 모두0**이다. 제품 source1519/native70은 v0.560과 동일하며 직전 관련1,152 통과/전체16,174 수집만 기록을 hash로 연결할 뿐 새 통과로 재표시하지 않는다. 문서 변경에는 design/OpenAPI/CRI descriptor/diff·링크/비밀 검토를 수행한다. SQL001..062/uv.lock63·원본11/frozen45/서명 이력·직전29증거/private4224를 보존 검증한다.

## 남은 필수 조건·다음 개발과 시험

후보 template은 구조상 완전하고 정적 검사를 통과했지만 **actual CRI/OCI byte equivalence와 의미 호환성은 미검증**이다. 특히 실제 배포판의 kubelet/feature/config에 맞는 DNS·security/resource·mount/CDI 및 transport custody를 독립적으로 확정해야 한다. [Kubernetes v1.35.0 sandbox](https://github.com/kubernetes/kubernetes/blob/v1.35.0/pkg/kubelet/kuberuntime/kuberuntime_sandbox.go), [resource 계산](https://github.com/kubernetes/kubernetes/blob/v1.35.0/pkg/kubelet/kuberuntime/kuberuntime_container_linux.go), [security 변환](https://github.com/kubernetes/kubernetes/blob/v1.35.0/pkg/kubelet/kuberuntime/security_context.go), [DNS 구성](https://github.com/kubernetes/kubernetes/blob/v1.35.0/pkg/kubelet/network/dns/dns.go)은 후보 작성의 참고이지 현재 RKE2 binary/feature 일치 증거가 아니다. received CRI/Pod를 나머지 정책으로 채택해서는 안 된다.

operator/Kubernetes token·CA 경로는 후보의 선언일 뿐 아직 live transport 공급/custody 수용이 아니다. 종료한 actor/caller namespace·private FD metadata나 copied template을 미래 original owner로 재사용할 수 없다. 다음 original parent에서 실제 caller/current 입력을 다시 작성하고 원래 SELF/manager/primary/kubelet 핸들을 최초 실행과 Owned 수명 내내 유지해야 한다. 이미 준비한 native root는 원래 pin·빈 상태·현재 설치를 재검사할 수 있지만 이것도 권위/실행 재시작 채택이 아니다.

다음 **P1-O3**은 같은 Ready scope3(`d6554cc2-8358-4da8-824d-382bb528c0e7`, 만료 `2026-10-12T14:21:25.133645Z`)/placement2/설치557/source11·2에서 actual CRI/OCI 독립 정책·live transport를 완료하고, 한 original lifetime에서 예약 전 검사→공식 actual group/Pod→기존 first whole/Owned·조건부 원복→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드를 수용한다. 그 뒤 같은 설치 P2 사용자/복구→P3 운영/runbook·RC/전수 회귀다. 준비 없이 예약하거나 scope/source 공급을 반복하지 않고 선택 기능을 추가하지 않는다. **첫 팀 사용 배포판은 미완료**다.
