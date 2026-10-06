# v0.390 원래 GPU root 설치와 같은 설치기의 복구

2026-10-07 KST, 기준 `d60f371`/개발 v0.390/DB schema062.
[검증](../evidence/runtime-gpu-kernel-install-v0390-2026-10-07.json), [상태](status.md),
[필수 티켓](../handoff/sol-development/04-remaining-work.md),
[이전 routing](runtime-gpu-slice-v0389.md)/[allocator](runtime-gpu-allocation-v0388.md)를 함께 확인한다.

## 설치 계약과 연결

`OriginalGPUKernelInstaller`는 trusted 설치 입력만 받는다. 원래 init pidfd·root/parent cgroup
FD/inode·namespace·cluster/node/boot·creator placement·정확한 전체 승인 GPU major 정책을 검사한다.
parent 생성과 creator placement를 발견/추정하지 않으며 이미 설치·보존되어 있어야 한다.
같은 original creator metadata 잠금→원래 첫 대상 journal 잠금 순서에서만 다음 원문을 추가한다.

`GPUKernelAttempt → BPF LOAD/ATTACH → GPUKernelProgram → current/permission 재검사 → GPUKernelReady`

Attempt는 program 효과 전 내구화하며 원래 parent/policy/creator/daemon/init/namespace에 묶인다.
Program은 정확한 kernel ID/tag/load time/owner/translated size를 보존하고 Ready는 그 동일 Program에만
붙는다. 새 operation/controller API·키/DB/회계기 없이 기존 서명 journal replay의 닫힌 세 kind를 사용한다.
과거 journal의 replay 필드와 권위 flag는 그대로다. pending root 기록에서는 GPUAllocationAttempt도 거절한다.
Ready와 반환값의 allocation/deadline/실행/회계/물리 반환/정산 flag는 모두 false다.

같은 creator에 단일 설치기 reference를 남긴다. 이는 실패 뒤 두 번째 설치기/새 member journal의
재부착을 막는 deny-only reference이지 새로운 allocation 소유 원장이나 grant 출처가 아니다.
GPU claim·source/outbox/head/ACK·중앙 usage/release·원장·Credit 경로는 바꾸지 않는다.
`custody_for()`는 Ready의 원래 program/held FD를 기존 OriginalGPUKernelCustody에 공급하고,
기존 OriginalGPUAllocationIssuer가 별도 member grant→Open→source 원문을 수행한다.
root 설치만으로 원문 allocation을 생성하거나 native launch를 허용하지 않는다.

## 실패와 복구 조건

load 전후/attach 직전 원래 신원·현재 중앙 권한·기한을 재검사한다. 느린 LOAD 동안 권한/기한/신원이
변하면 ATTACH를 하지 않는다. intent 실패도 같은 설치기의 attempted/reference를 지우지 않는다.
ATTACH 응답 유실 또는 Program 미내구화는 **Unknown**이다. 같은 tag의 현재 kernel program을 찾아
채택하거나 새 설치기/creator/journal로 재부착하지 않는다. detach/override/replace/자동 timeout 정리는 없다.

Program 원문이 내구화된 경우에만 그 정확한 program을 fresh current로 검사해 누락된 Ready를
완성할 수 있다. 이 metadata 복구는 LOAD/ATTACH를 반복하지 않는다. 기존 Ready 재조회 역시 효과0이다.
원래 first-member 생성 lease 손실/만료는 새 부착을 막지만, 이미 설치된 node 경계의 Known 조회와
같은 살아 있는 owner가 유지한 다른 member custody 자체를 새 생성으로 취급하지 않는다.
각 새 member의 권한·claim·allocation admission은 기존 issuer가 자신의 대상에서 별도로 검사한다.

metadata worker 복구는 **동일 설치기/owner/원래 held init/root/parent**를 유지하고 `rebind()`로
같은 directory·binding·public key의 원래 journal/대상만 다시 연결한다. ready/program/attempt 세 상태를
구분한다. 전체 owner 또는 held FD 소실 뒤의 복구는 아직 구현하지 않았으며 이 복구로 대체하지 않는다.
Unknown 예약/Credit/slot/과거 Gap은 그대로 유지한다.

## 검증 수준과 host 영향

전용33개 시험은 실제 개발 호스트에서 통과했다. 원래 local pidfd·private OCI/bootstrap·ELF·서명
journal/source outbox는 로컬 증거다. init/root/creator placement·GPU·BPF·OS 양성 proof는 TEST double다.
초기 sandbox33 추가 전29개 중1통과/28 setup 오류는 `/usr`·`/usr/bin` owner65534 투영과 엄격
파일 검사 실패였다. 검사 완화 없이 host에서29/29, 후속 연결/세 복구 상태33/33을 확인했다.
진단 첫 수집은 TEST scripts namespace 누락2오류, namespace 보정 뒤 진단2 setup 오류도 별도 보존한다.
고정 source1,232·관련34파일1,536 수집/실행/통과·실패/오류/skip0이다. 원래 session32764/
Popen2192037..2192040·비중복235/421/605/275·모두 exit0·소스 전후 동일·588.843초다.
전체409파일10,226은 수집만/전체 회귀 실행·통과0이다. 설치/예비/진단 수를 최종에 합산하지 않는다.
고정 소스의 Ruff/format1,063·clean mypy525·보호63/11/45/native62/history와 fresh offline7제품/
31의존성/27entrypoint/601payload·공식 로컬 worker 재시작6/dump restore는 통과했다.
새 /tmp PG만 사용하며 보존35DB/managed DB/실제 클러스터의 설치 수용으로 올리지 않는다.
새 wheel-only157/157·제품 module327은 모두 새 prefix에서 읽었고 개발 제품 경로를 노출하지 않았다.

19:19:32 UTC 새 pilot GET은 원래 UID/boot/helper/RO mount/Ready만 재확인했다. actual exec/설치/
GPU·host·NET·RBAC·DB·Unknown 변경0·보존35DB 접촉0이다. actual image350/payload9b8e9c8/pair365 유지다.
이번에 실제 FD census/driver query를 추가하지 않았다. 기존 FD sample은 과거 관측으로 보존한다.

root gate는 보호 major의 **parent 밖 신규 open**을 막으므로 Operator/plugin/exporter/persistence/
기존 Pod·host GPU 이용자에게 영향을 준다. 이미 열린 FD/context/DMA를 회수하지 않는다.
승인된 hostPID/AppArmor/capabilities/RO host root/RW platform-parent 조합과 이 영향을 대조한 뒤
실제 설치해야 한다. 기존 사용자를 무조건 종료하거나 monitor 예외/broad parent로 우회하지 않는다.
현재는 원래 parent 생성/creator placement와 actual 원문 복구 공급이 없으므로 실제 부착을 하지 않았다.

## 다음 필수 개발·시험

P1-O3의 남은 원래 parent/creator 서비스 설치·placement intent/result·전체 owner 복구를 구현하고,
이 root installer/issuer를 공식 설치/provider에 연결한다. 운영 kubelet ingress·독립 GPU native/OS-current,
전체 driver mapping·FD-export/CUDA/NCCL/Ray·지원 멀티노드 호환성도 아직 필수다.
같은 승인 scope에서 actual 부착/access/우회·기한/철회/race/restart·전체 context 물리 반환을 검증한다.
그 뒤 동일 적격 실행의 기존 중앙 비영 정산/멀티노드→동일 actual P2 공식 offline 여정→P3 장애/
복구/RPO/RTO/고정 RC다. v386 source 반복 시작 안정성 조건도 남긴다. 첫 배포판은 미완료다.
