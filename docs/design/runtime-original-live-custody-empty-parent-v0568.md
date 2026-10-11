# 실제 원본 자격·SELF 수명과 중지된 빈 parent 정리 — v0.568

기준 `450edc8` / schema062. [직전 설치/current](runtime-coherent-kubelet-host-acceptance-v0567.md)과 [이번 검증](../evidence/runtime-original-live-custody-empty-parent-v0568-2026-10-12.json)을 구분한다. P1-O3 실제 original custody/SELF 연결 및 실행 전 정리 결함 보정이다. full 사용자 CRI·GPU·적격 반환·비영 정산·첫 배포판 수용은 아니다.

## 닫힌 계약과 필요한 보정

기존 `_Custody`, `OriginalCgroupView`, `OriginalGPUNodeBootstrap`, 원래 manager/primary/kubelet handles, `OriginalGPUHostRuntime`, S1와 기존 중앙 usage/release·원장·Credit를 재사용한다. 새 profile·source·권위 journal·회계기는 없다. 같은 scope·현재 subject/권한·UID/boot/Ready·실행 파일·capability envelope를 효과 전에 검사한다. 성공한 과거 metadata나 닫힌 actor/SELF는 다음 실행의 owner가 아니다.

현재 `rootful-cni-v1` daemon을 사용자 실행 전에 정상 중지해도 빈 bootstrap parent 정리는 `metadata-only-v1`만 허용했다. launch 프로필은 member가 실행됐다는 증거가 아니다. 보정은 **정확한 두 프로필**만 허용하며 기존 다음 전제를 모두 유지한다.

- bootstrap header와 원래 daemon request의 정확한 일치, parent/creator/daemon Known, StopIntent와 원래 Exited0.
- host operation 집합은 parent/creator/daemon 및 이 정리 기록뿐이다. sandbox reference·GPU reference·creator stop·root detach 등 추가 이력은 거절한다.
- 같은 boot·PID1 원래 peer/stream·recorded unit/description/invocation/cgroup identity와 현재 `populated 0`을 마지막 PID1 조회 뒤 및 durable intent 뒤에도 재검사한다.
- 원래 Subscribe/StopUnit/JobRemoved를 한 번 유지하고 S1 CAS·불변 hash chain을 사용한다. 응답 유실/Unknown은 새로운 session의 재시도나 부재 추론으로 채우지 않는다.

정리 CLI는 여전히 `execution=None`을 요구한다. 이 경로는 member/GPU parent/creator/root drain의 대체물이 아니다. `GPU_parent_cleanup`, `root_detached`, allocation/fence·physical release·settlement 권위는 계속 false다. CNI namespace나 native root, source 원문은 이 작업으로 제거하지 않는다. 빈 cgroup/Pod 부재를 GPU 반환이나 Credit 해제에 사용하지 않는다.

## 실제 자격과 승인 범위

원래 system namespace의 `s1-admission`을 짧은 TokenRequest와 **native TLS**로 SSR/SSAR13 진단했다. 이 계정은 system Pod create·현재 trial namespace·ARM node 조회를 허용하지 않았다. Rancher 경유 impersonation `can-i` 양성은 이 계정의 native 권위로 채택하지 않았다. 원인은 이 결과만으로 단정하지 않는다. bootstrap guard를 낮추거나 RBAC를 확장하지 않았다.

[기존 실제 승인/수용](runtime-host-environment-v0432.md)의 원래 Rancher control 자격과 `10.1.92.12:443` 목적지를 재사용했다. control subject는 `user-25cp2`; 제품의 restricted execution SA와 다르며 사용자 executor 자격으로 사용하지 않았다. raw 자격은 원래 protected config에서 메모리로 읽어 보호된 stdin으로 같은 격리 system namespace의 private emptyDir에만 전달했다. host 영구 자격 파일·Secret/RBAC 생성/변경·자체 자격 회전은 없다. 제품 API8443/Rancher443 외 목적지를 추가하지 않았다.

같은 승인 native13·hostPID·AppArmor Unconfined·RO host root·RW exact `/var/lib/gpu-platform`의 CPU Pod2/NetworkPolicy2다. privileged/hostNetwork/자동 SA token/GPU request를 추가하지 않았다. 원래 kubelet route·signal·pause, primary 교체, CNI ADD/DEL·BPF·GPU·사용자 group/reserve는 없다. 보존35DB 시작/migrate·수동 SQL·Unknown/Credit/slot 강제 해제도 없다.

## 실제 원본 수명과 정리

양 노드 설치 source566/payload706·AMD source12/ARM3, 같은 Ready3/placement2를 사용했다. fresh actor가 원래 자격/환경 FD, PID1 manager stream, kernel primary peer pidfd 및 kubelet pidfd를 같은 프로세스에서 유지했다. namespace entry 전후 bootstrap current, exact native13, SELF의 original placement/held handle, daemon Known과 current poll 각2를 확인했다.

원래 runtime의 daemon StopIntent→같은 Popen/pidfd Exited0→FD 종료/namespace 복원을 확인했다. **검증 SHA의 현재 cleanup module을 메모리에서만** 사용하여 두 노드의 original 빈 parent StopUnit/JobRemoved done을 수용했다. 설치 wheel·capsule manifest·source material은 덮어쓰지 않았다. 이는 보정 코드의 실제 operator 실행이지 최신 wheel의 offline 설치 수용이 아니다. 향후 release 설치물에는 보정 소스를 포함해야 한다.

각 시도가 private emptyDir에 만든 자격 leaf6씩은 SHA·inode/owner/mode/nlink를 확인한 뒤 제거했다. 원래 protected control 자격은 보존하여 필요 시 다시 materialize할 수 있다. CPU Pod/정책은 알려진 UID/RV 조건으로 정리했다. 독립 원래 RO helper가 같은 S1/Exited0/parent job/Unknown false와 source TLS current8, 원문·키·CNI/archive/layout 보존을 확인했다. host의 빈 mountpoint는 보존했다. Pod 부재만으로 자격 제거·GPU 반환을 주장하지 않는다. 현재 actor/SELF session은 CLOSED이며 다시 채택할 수 없다.

첫 시도의 private harness는 이미 entered인 view를 다시 context-enter하여 S1/SELF/daemon 전에 거절됐다. 공식 lifecycle 방식에 맞춰 callback 복원으로 수정하고 별도 fresh actor로 수행했다. 독립 읽기에서 mountpoint 부재를 기대한 오류도 보존하고 실제 빈 mountpoint와 private 자격 제거를 구분했다. 실패를 최종 통과에 합산하거나 제품 current guard를 낮추지 않았다.

## 시험·보존과 미완료 조건

최종 관련9파일 331 수집/실행/통과, fail/error/skip0·경고2·동일 source/전체 collection-JUnit exact다. 두 launch 프로필에 동일 실패·현재 population 경쟁·durable intent 후 drift·16-way CAS·응답 유실·same-listener 지연·fresh restart/Unknown 비채택·readonly replay를 시험했다. 집중112와 source가 변경된 예비300은 최종 수에 합산하지 않는다. 전체575파일 16,503은 **수집만**이고 전수 실행0이다. 전체 수집의 순증은31이다.

source1526 중 기존 제품2/시험1만 변경, 다른1523/native70·SQL001..062/uv.lock63·원본11/frozen45·서명 이력·직전36증거/private5541을 보존한다. 시험은 새 /tmp fixture만 사용하고 자체 PostgreSQL 잔존0을 확인한다. 현재 제품 image523와 host source566를 개발568로 다시 표시하지 않는다. 공식 user TLS/native DB TLS READ ONLY에서 제품4/Secret/API·DB Pod/node/helper·Ready3/placement2/Draft1/policy2/Credit·중앙 group/예약/hold/authority/usage/ledger0을 전후 대조했다.

다음 P1-O3는 같은 설치/source/current scope를 재사용하여 **예약 전에** official actual group/Pod 입력·한정 native Kubernetes/operator 자격을 준비하고, 별도 fresh S1 attempt의 한 original full execution+whole frontend+SELF 수명으로 연결하는 것이다. 완료한 metadata-only 기동/공급은 반복하지 않으며 닫힌 owner나 이미 사용한 S1을 FIRST로 채택하지 않는다. scope 만료 `2026-10-12T14:21:25.133645Z`와 group 제한60초를 임의 연장하지 않는다.

이어서 full actual CRI/OCI·조건부 원복·실제 GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 공식 사용자/복구 → P3 운영/runbook·RC/최종 전수다. 같은 승인 재질의·선택 UI/부가 기능 확대 없이 진행한다. **첫 팀 사용 배포판은 미완료**다.
