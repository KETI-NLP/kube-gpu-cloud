# 실제 제한 native 자격·예약 전 원본 준비 — v0.569

기준 `1d545ab` / schema062. [직전 SELF/빈 parent 정리](runtime-original-live-custody-empty-parent-v0568.md), [검증](../evidence/runtime-native-pre-reservation-custody-v0569-2026-10-12.json), [최신 상태](status.md). 이번은 P1-O3의 실제 제한 native 자격과 현재 입력을 연결한 예약 전 준비다. 실제 사용자 CRI·GPU·독립 반환·비영 정산 수용이 아니다. 제품/시험 소스는 변경하지 않았다.

## 기존 계약과 실제 권한

설치 source566/payload706·AMD source12/ARM3, 같은 Ready scope3/placement2/Draft1/policy2를 재사용했다. 기존 `_Custody`, `OriginalCgroupView`, 원래 PID1 manager/primary stream·kernel peer pidfd·kubelet pidfd, `KubernetesHTTPS`, compiler의 template/resource/kubelet 작성기만 사용했다. 새로운 profile/source/권위 journal·회계기는 없다. 중앙 usage/release·원장·Credit와 현재 권한/CAS/멱등성/불변 이력/원자 회계·감사는 변경하지 않았다.

control 자격은 기존 승인한 Rancher `user-25cp2`/`10.1.92.12:443`이고 restricted executor 자격과 분리했다. 실행 자격은 같은 trial namespace의 원래 `agent-execution` SA UID를 확인한 뒤 발급한 600초 TokenRequest다. JWT metadata는 권위가 아니며 실제 native TLS의 SSR에서 정확한 실행 principal을 확인했다. 토큰 갱신·FD 교체·새 RBAC/Secret·사용자에게 control 자격 전달은 없다. raw 자격은 보호된 stdin을 통해 같은 격리 system namespace의 private emptyDir에만 전달했으며 host 영구 token 파일에 저장하지 않았다.

양 노드에서 실제 SSAR22(허용8/거절14)·지정 GET5를 수용했다. namespace/node/RuntimeClass 및 자기 namespace Pod/StatefulSet/LWS GET의 기존 허용과 Secret·다른 대상·list/watch/write 거절을 확인했다. 이 GET-only 자격을 bootstrap Pod create 자격으로 사용하지 않았다. 네트워크는 기존 product8443/Rancher443와 **같은 클러스터** native Service `10.43.0.1:443`, DNAT endpoint `10.1.92.12:6443`에만 한정했다. 이는 기존 승인 목적의 정확한 전송 경로이며 다른 목적지나 권한을 추가하지 않았다.

같은 승인 native13·hostPID/AppArmor Unconfined·RO host root/RW exact platform-parent의 CPU Pod2/NetworkPolicy2를 사용했다. privileged/hostNetwork/자동 SA token/GPU request는 없다. 실제 kubelet route/signal/pause·containerd 교체·CNI ADD/DEL·BPF·GPU·사용자 group/reserve는 실행하지 않았다.

## 원래 수명과 현재 입력 작성

각 original actor가 같은 credential/environment FD·manager stream·primary/kernel peer·kubelet pidfd를 유지했다. 현재 설치 manifest/layout, 원래 node/boot와 exact native13 envelope를 확인했고, 두 번의 current poll에서 같은 원본 hash/FD와 native SSR를 재검사했다. 이번에는 SELF 배치나 S1/daemon을 기동하지 않았다. 직전 v568의 성공한 SELF/닫힌 actor를 이번 owner로 채택하지 않았다.

봉인된 과거 template는 **작성 정책 재료**일 뿐 현재 authority가 아니다. 현재 설치·runtime config·source/permission·한정 native transport·caller namespace·plugin/infrastructure/GPU mapping을 다시 연결하고 독립 kubelet configz/MemoryQoS·hugepage/swap/OOM·SELinux·보안/DNS/mount 입력으로 기존 pure 작성기를 실행했다. `prepare_template` 재검사와 private-FD 발행까지 통과했다. 실제 미래 group/Pod selector/name·binding/deadline/container ID는 만들지 않았다. 네 빈 member slot과 임의 nonce/prepared hash는 allocation/fence/정산 권위가 아니다.

현재 prefix `state/native-runc`0700의 없던 leaf2를 원래 state pin 검사 뒤 mkdir/fsync했다. 원래 pin과 빈 상태로 보존했다. shim routing root와 혼합하거나 옛 prefix의 native-root를 채택하지 않았다. 이 디렉터리 생성은 native runc/OCI 실행 성공이 아니다. 다음 실제 실행은 이 task-owned root의 정확한 pin·빈 상태를 현재 다시 검사해야 한다.

## 종료·독립 확인·실패 기록

원래 제한 토큰 만료 전에 같은 원본 세션에 close를 전달했다. 두 원래 Popen exit0·FD 종료·cgroup namespace 복원을 확인한 뒤 자기 stage leaf7씩(자격5·환경1·template1)의 정확한 SHA/inode/owner/mode를 대조해 제거했다. 임시 Pod/정책은 원래 UID/RV로 조건부 정리했다. native-root·원문·키·CNI/archive·직전 S1은 보존했다. 별도 RO helper가 stage empty, 임시 Pod/정책 부재, native-root의 같은 pin/empty, 직전 S1 이력·Unknown false를 확인했다. old installed reader가 v568 rootful stop 이력을 이해하도록 봉인한 현재 cleanup module을 메모리에서만 사용한 RO 읽기다. 설치 wheel 덮어쓰기는 없다.

source current TLS8·원문28/layout29/키/CNI/archive와 공식 사용자 API/CLI TLS의 같은 Draft/scope/placement/policy/Credit를 재확인했다. 제품4/Secret/API·DB Pod/node/helper와 native DB TLS READ ONLY의 중앙 group/예약/hold/authority/usage/ledger0도 유지됐다. Pod 부재·원문/ACK0·빈 root나 종료한 actor를 GPU 물리 반환으로 해석하지 않는다. 세션은 CLOSED이며 재채택할 수 없다.

private harness의 cleanup 인자 순서 오류는 실행 효과 전에 거절됐고 정확한 원래 인자로 정리했다. 사용자 post-read의 exclusive 출력 충돌은 최초 파일을 보존하는 guard가 거절한 것이다. post-read만 별도 output으로 기록했다. 자격 교체·수명 재시작·current guard 완화나 Unknown 강제 해제는 없다. 실패는 최종 시험 통과에 합산하지 않는다.

## 시험·보존·다음 필수 티켓

같은 변경 없는 source의 관련6파일 **192 수집/실행/통과**, fail/error/skip0·경고2다. template 정책/자원/보안 입력 변조·수명/원래 FD 변경·실패 drain·경쟁·반복 실행 거절·HTTPS 신원 등의 기존 회귀를 실행했다. 로컬 native/backend 양성은 TEST이며 실제 allocation/fence 권위가 아니다. 전체575파일 **16,503은 수집만**, 전수 실행0이다. 정확한 고유 case/JUnit·source SHA·실행 시간·정적 검토는 연결된 증거가 기준이다. 관련 fixture는 새 /tmp만 사용했으며 자체 PostgreSQL 잔존0이다.

source1526/native70·SQL001..062/uv.lock63·원본11/frozen45·서명 이력·직전37증거/private5727을 보존한다. 제품 image523·host source566/payload706을 개발569로 표시하지 않는다. source CAS/FIRST/raw/ACK 쓰기·보존35DB 시작/migrate·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

다음 P1-O3는 같은 설치/source/scope/placement에서 **공식 actual group/Pod member wire**를 예약 전 준비한 수명에 연결하고, fresh original full execution/SELF/whole 및 원래 kubelet의 checked 전환·실패 원복을 수행한다. 현재 세션은 준비 전용 poll/close 계약이므로 실행 중 코드 수정으로 기동 모드로 바꾸지 않았다. 닫힌 세션/S1 인수, 완료한 metadata 기동·작성기·공급 반복, 제한60초/현재 scope 만료의 임의 연장은 하지 않는다. 다음 실행에서는 전환/리스너·member 생성 순서와 원래 rollback을 먼저 연결해 실제 whole/GPU로 진행한다.

이후 실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 usage/release·원장/Credit 정산·다중 노드 → 같은 설치 P2 공식 사용자/복구 → P3 운영/runbook·RC/최종 전수다. 같은 승인 재질의·선택 기능 확대 없이 진행한다. **첫 팀 사용 배포판은 미완료**다.
