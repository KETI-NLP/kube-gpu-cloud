# v0.473 — 공식 first-listener FD 마련과 실제 kubelet ELF 크기 호환 보정

기준 `ac62fc855457f0b4c95c931e9af07e75a63fcf8c`/schema062.
[상태](status.md), [남은 티켓](../handoff/sol-development/04-remaining-work.md),
[검증](../evidence/runtime-kubelet-resources-v0473-2026-10-09.json).
기존 pilot 보존·독립 설치457·제품 image455·새 node capsule471 설치 수용472를 유지한다.
이번 Python 변경은 **local 구현/검증**이며 node471 설치물이 이 새 코드를 포함한다고 표시하지 않는다.

## 기존 실행기 앞의 빠진 FD 연결

v470의 공식 kubelet CLI는 이미 열린 kubelet pidfd/listening FD와 각 pin을 요구했다.
v471/472의 artifact 설치만으로 이 FD가 실제로 마련되는 것은 아니었다.
기존 `runtime_kubelet_command` 안에 명시 **startup v2 first-listener** 계약을 추가했다.
새 실행기/설치기·permission provider·source/key/journal/회계 없이 같은 CLI/원래 실행기를 재사용한다.

| 입력 | 의미 |
| --- | --- |
| v1 `kubelet={fd,identity}`, listener의 FD/descriptor/socket pins | 원래 이미 열린 descriptor를 빌림; 기존 계약 유지 |
| v2 `kubelet={identity}`, `listener={path,parent_pin}` | 명시된 원래 kernel incarnation의 pidfd와 **처음** private socket FD를 마련 |
| 공통 startup/actor/frontend | 기존 v3/v4/host envelope·전체 Pod/member 실행 선언·명시 현재 actor·같은 release 승인 ELF |

v2에는 요청-supplied FD/socket pin·callback/provider·추가 권위 필드를 넣지 않는다.
명시 actor와 kubelet의 전체 PID/parent/start-ticks/boot/UID/GID/executable SHA/cgroup/namespaces를
검토하고 기존 `_Custody`·`KernelProcessHandle`·`DirectoryPin`·`sealed_binary`를 사용한다.
process 이름/labels/첫 연결 PID로 원래 신원을 발견/채택하지 않는다.

현재 private 입력/actor·원래 pidfd·정확한 mode0700 parent·승인 frontend ELF를 검토한 뒤 한 번
AF_UNIX STREAM bind/listen·mode0600·CLOEXEC·실제 nonblocking FD를 마련한다.
새 listener는 원래 native daemon RPC path와 같을 수 없다. **어떤 기존 inode도** bind가 거절한다.
같은 original pidfd/listener를 v1 envelope로 메모리에서 전달하고, 기존 prepare→원래 kubelet 요청→
원래 sealed frontend/service 경로를 따른다. 선행 Run/Create/Start를 수행하지 않는다.

현재 입력·actor/kernel·parent/path/socket/FD identity·Python flag뿐 아니라 실제 O_NONBLOCK을 재검사한다.
원래 peer 종료·FD/leaf 교체·local pin 변화·입력 교체를 새 descriptor나 긍정 권위로 rebase하지 않는다.
기존 불확실 IO 종료의 deny-only ExitStack retention에 같은 원래 FD custody도 포함된다.
정상/실패/부분 실패 모두 **자신의 FD만 닫고 socket leaf는 보존**한다. unlink/rebind/신원 재검색·
새 생성/자동 retry 없음이다. 살아 있는 원래 descriptor의 v1 전달과 원래 signed Owned 복구를 구분한다.
이 경로는 first-listener 준비이며 죽은 원래 listener의 재기동/whole-CRI 복구 수용이 아니다.

## 실제 host에서 발견한 필수 호환성 결함

2026-10-08 **18:31:25 UTC**(한국 날짜 10-09) 원래 주체·두 node UID/boot/helper를 전후 대조하고,
승인된 workstation1 helper/RO host root로 **고정된 파일 경로만** 조회했다. exec 권한을 현재 재검사했다.
전체 containerd config/registry 자격은 복사/출력하지 않았다. hash와 handler/runtime-type/BinaryName만 기록했다.
effective handler는 nvidia/nvidia-cdi/runc/runhcs-wcow-process 네 개이며 scoped handler는 없다.
default_runtime_name은 해당 조회 위치에서 null이라 default를 추정하지 않는다.

`/var/lib/rancher/rke2/bin/kubelet` 실제 ELF는 **84,279,520 bytes**다.
`/usr/local/bin/rke2`는 124,720,448 bytes·두 파일 모두 기존64MiB metadata 검사 한도를 초과한다.
고정 대체 경로의 파일 부재를 node/GPU 부재나 권한 부족으로 해석하지 않는다.
파일 크기/SHA는 process incarnation·kubelet PID 공급·native/physical/fence/정산 권위가 아니다.

기존 `_inspect`가 이미 허용하는 **128MiB를 고정 kernel transport inspector에만** 적용했다.
실제 kernel boot·pidfd/전체 incarnation·full ELF SHA 검사는 유지한다. 호출자가 size/boot/provider를
선택하지 못하며 **source-policy inspect/ProcessHandle의 기본64MiB는 그대로**다.
관측되는 실제 파일을 무한 크기로 허용하거나 source 권한 한도를 넓히지 않았다.

## 실제 수행한 시험과 보존

관련11파일 **368 수집/실행/통과**·신규47 포함·단일 최종 안정화 실행·fail/error/skip0·146.97초다.
실제 local proc/pidfd·Unix sockets·Go/HTTP2·원래 새 listener의 세 단계·close 후 같은 path 재진입 거절/경쟁/부분 실패·
현재 custody/FD/실제 blocking flag/peer 종료를 시험했다. 실행/source/native/중앙 권한 양성은 **TEST**다.
실제 무해 Python ELF에 sparse trailer를 붙여 node kubelet과 같은84,279,520-byte ELF를 실행했다.
kernel128MiB는 같은 SHA/원래 pidfd로 수용·source64MiB는 거절·128MiB+1은 kernel에서도 거절한다.
이 padded Python ELF는 실제 node kubelet/role/code provenance나 GPU 수용이 아니다.

전체498파일 **13,421 수집만/전수 실행0**·installed node pytest0·PG/API/UoW0·새 /tmp PG parent empty다.
Ruff/format5·changed2 scoped mypy·고정 CRI descriptor·설계/OpenAPI/diff를 검토했다.
초기39pass·크기 보정 전309pass·초기 mypy8진단은 최종 수에 합산하지 않는다. 해당 결과/원문은 보존했다.
보정은 None 타입 분기·실제 FD flag·profile 출력·고정 kernel 크기 경계를 명시했다.
SQL/lock63·원본11/frozen45·native64·중앙 reader/기타 제품/scripts/tests·역사 raw·직전 private71을 보존했다.
실제 activity는 metadata/self-review와 RO Pod exec1뿐·host/resource/GPU/source/credential/DB 변경0이다.

## 다음 필수 개발·실제 수용

1. **P1-O3:** 현재 Python release/pair/capsule과 실제 사전 Pod/member wire·명시된 실제 kubelet
   incarnation을 연결한다. v2 FD 준비를 실제 node routing/primary 수용으로 혼동하지 않는다.
   effective scoped kubelet handler/route·두 architecture 실제 node·CNI/NP를 검증한다.
   부분15-method frontend를 primary로 설치하지 않고 node-global 영향/rollback 범위를 먼저 한정한다.
2. source458의 기존455 manifest binding을 자동 인수하지 않는다. 같은 신규 설치 actual GPU/source
   raw/head-ACK/current·철회/반환→같은 LWS 비영 기존 중앙 usage/release·원장/Credit/claim·멀티노드다.
3. same-install P2 full offline/API·CLI·worker 사용자/실패/재시작→P3 운영/복구/RPO/RTO/RC·전체 회귀다.

NET_ADMIN/NET_RAW 추가 미답변/적용0·전역 RKE2/kubelet/containerd 변경0·보존35DB/기존 pilot/Unknown/
source437/S1/PVC 보존·선택 기능/목표 축소·동일 승인 재질문 없음이다. 첫 배포판은 아직 미완료다.
