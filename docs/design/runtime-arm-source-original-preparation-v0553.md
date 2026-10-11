# v0.553 — ARM FIRST source와 원래 FD 시작 준비의 실제 수용

기준 commit `493991515c1d87caa3ca70b35ebd5c321622ac17` / schema062. [현재 상태](status.md) / [증거](../evidence/runtime-arm-source-original-preparation-v0553-2026-10-11.json). 제품 image523와 실제 양 노드 host source `cf3cd0c / v0.550`을 구분한다. 최신 immutable prefix는 `/var/lib/gpu-platform/runtime-pilot-9c72e6314be6c8ecf355e5361e839bdf`이며 payload703이다.

## 계약과 적용 범위

P1-O3의 남은 첫 시작 준비에만 적용했다. P1-O1/O2나 이미 공급한 CNI/key/archive/host capsule을 반복하지 않았다. 기존 material v1·FIRST source installer·AuthorityRemote의 현재 CAS/멱등성·내구 outbox/current 계약, KernelProcessHandle·PrivateSystemdManager·primary_pin·OriginalCgroupView를 재사용했다. 새 product profile/회계기/권위/수동 SQL은 없다.

현재 subject `user-25cp2`, 기존 cluster/node UID·boot/helper·namespace UID·제품4 UID/spec/Ready1·API/DB Pod·Secret hash, 공식 사용자 Draft1/placement1/Ready scope5/policy2/Credit와 유효 scope를 효과 직전 재검사했다. 기존 승인된 두 pilot 노드와 격리 system namespace/RO host root/RW exact platform parent만 사용했다. scope 만료는 `2026-10-11T15:08:20.940314Z`, 연장0이다. 같은 issuer/key/subject의 1시간 읽기 fixture token2만 발급했으며 제품/Rancher/CNI 자격 회전·RBAC 변경0이다.

## 실제 AMD 원래 연결 준비

임시 CPU Pod1: hostPID·AppArmor Unconfined·NNP1·privileged false·drop ALL·정확한 native13 capability·RO host root·RW exact parent·bounded emptyDir, hostNetwork/자동 서비스계정 토큰/GPU request 없음. capability는 CHOWN/DAC_OVERRIDE/FOWNER/KILL/SETGID/SETUID/SETPCAP/SYS_CHROOT/SYS_PTRACE/SYS_ADMIN/MKNOD/NET_ADMIN/NET_RAW다. 실제 E/P/Bnd mask137114091·I/A0를 기존 GPU/CNI envelope와 대조했다.

설치된 같은 Python process에서 PID1의 원래 manager channel/peer/bus, 원래 kubelet pidfd, 원래 primary STREAM과 SO_PEERPIDFD peer를 유지했다. 독립 kernel/stream FD5의 pin과 같은 actor·원래 PID1/kubelet/primary identity를 한 live exec 세션에서 current2회 확인했다. invocation-thread만 PID1 cgroup namespace에 들어갔고 다른 namespace는 변경하지 않았다. 닫을 때 own FD 종료·원래 namespace 복구·원래 subprocess exit0를 확인했다. 실행 중 observation timeout에 프로세스를 다시 띄우거나 handle을 대체하지 않았다.

이 과정은 READONLY FD 준비다. native caller incarnation·SELF/S1·unit·daemon·first whole/Owned를 만들지 않았으며, 준비 세션을 닫은 뒤 미래 whole의 lifetime을 수용했다고 주장하지 않는다. 실제 최초 기동은 독립 선언을 완성한 trusted parent가 FIRST 전에 원래 연결을 확보하고 whole 동안 유지해야 한다.

양 노드의 anchor `/usr/bin/sleep`, caller interpreter/script shebang/argv-prefix, shim/frontend ELF, PID1/kernel kubelet executable와 namespace, 원래 primary endpoint를 독립 읽기 수집했다. interpreter hash만 code provenance로 보지 않는다. 실제 설치 payload703도 함께 검증한다. ARM의 읽기 입력은 retained native lifetime이나 incoming RPC 승인으로 취급하지 않는다.

## 실제 ARM source FIRST

ARM에는 source material/outbox가 없음을 확인한 뒤 새 source ID/epoch4를 만들었다. allocation / launch_fence / independent_deadline / physical_release는 별도 principal·public key·token·material/source leaf를 쓴다. 최신 ARM manifest·node/device/scope의 binding은 선언 metadata이며 allocation/fence 사실 자체가 아니다.

기존 official material v1 CLI로 prepare→CAS expected0/current1 register→동일 material exact replay→FIRST initialize→current reopen4를 수행했다. 빈 retained=ACK0·central session0, execution/accounting/release false를 확인했다. stale expected0 CAS4는 HTTP412이고 추가 변경0이다. AMD source10의 ID/epoch/파일을 재회전하지 않았다.

ARM 새 material/source file28·새 공개 CA1을 내구 parent에 보존했다. operator는 임시 emptyDir에만 두었고 raw key/token을 출력·공개 증거에 넣지 않았다. 과거 Unknown/Gap을 새 source로 소급 증명하지 않았다.

## 정리 후 독립 확인

각 Pod는 ingress deny와 현재 API service/Pod IP TCP8443-only 정책을 사용했다. AMD native13 준비 Pod1과 ARM 기존 installer3cap Pod1·정책2를 원래 UID precondition으로 정리했다. 독립 GET로 정확한 임시 자원4의 부재를 확인했다. source/CA/key/archive/PVC는 삭제하지 않았다.

원래 helper로 실제 current TLS8(AMD revision10 / ARM revision1)·빈 outbox/session0을 검증했다. AMD 원문287/ARM28·옛 capsule16/12·각 layout29/CNI6/native key2·archive inode/full SHA·기존 parent pin과 기록된 leaf/빈 stage만의 차이를 확인했다. 제품4/Secret/API·DB Pod·양 node UID/boot/helper와 공식 사용자/scope/policy/Credit before/after 유지다. balance.as_of만 읽기 시각 전진이다.

Pod 부재·FD close·빈 ACK·node GET는 물리 GPU 반환, 재실행 fence 또는 중앙 정산 권위가 아니다.

## 실패·시험·보존

효과 전 private ARM 이미지 대조가 substring 치환으로 제품 image 검사까지 바꿔 거절된 원문을 보존했다. installer만 좁게 대조한 새 driver는 통과했다. ARM private 전체-stat 동등성 검사는 RO hash 읽기에서 거절됐다. 실패 당시 시간 필드 변화는 원문만으로 소급 증명하지 않는다. 새 driver는 기존 file_identity(dev/inode/owner/mode/nlink/size/mtime/ctime)로 검증했고 통과했다. 제품 guard나 노드 permission을 변경하지 않았다. AMD frontend 이름·kubelet 파일 최대 크기·기존 root-group primary endpoint의 초기 probe 실패도 보존했다. 기존 kernel 정책의 128MiB 한계와 root-group endpoint를 이용했으며 chmod/권한 확장은 없다. 실패를 성공 합계에 넣지 않았다.

관련13파일669 수집/실행/통과, 신규0, fail/error/skip0, warnings7, 354.98초. 동일 source pin1504와 고유 case·전체 collection/JUnit exact를 검증했다. 테스트는 새 `/tmp` fixture이고 PostgreSQL 종료/자체 잔존0이다. 전체563파일15,989는 collection-only, 전수 실행0이다.

SQL001..062/uv.lock63·native70·원본11 hash·동결45·서명 역사/원문·직전532..552 증거21/private2602를 보존했다. product/test source 변경0, 보존35DB 시작·migrate·수동 SQL·old product API/DB 접촉0이다. 기존 scope snapshot의 old namespace UID metadata GET-only는 구분한다.

## 다음 필수 개발·시험

P1-O3: 독립 ARM infrastructure와 actual first-start/native recipes→공식 actual group/Pod selector→원래 manager/primary/kubelet FD를 실제 checked first whole/Owned 동안 유지·조건부 원복→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 중앙 usage/release·원장·Credit 비영 정산·다중 노드다. AMD source10/ARM1·기존 compiler/CNI/key/archive는 재사용하며 완료한 공급·FIRST·진단 준비를 반복하지 않는다.

이후 동일 설치 P2 공식 API/CLI/worker 사용자·제한 자격·중지/정산/재시작 복구, P3 지원 범위 고정·장애/upgrade/backup-restore·운영 runbook/RC·최종 전수 실행을 수용한다. 첫 배포판은 미완료다. 선택 기능 추가·Unknown 강제 해제·새 프로젝트 우회·fixture를 실제 권위로 해석하지 않는다.
