# GSP 할당 요청 출처 — 수동 핸들 seed 없는 제한 포착

v0.757 추가: [커널 RM 완료 witness](rm-kernel-dispatch-witness.md)는 mutable user readback이 아닌 trace 가능한 OS wrapper 본문의 RM CALL 직후+1492에서 kernel scalar를 읽는 별도 내부 component다. 실제 자기 native root의 status0/handle 일치를 확인했지만 원래 source/S1·세대·연속 inventory/physical 권위는 아니다. 아래 user-buffer/core notrace 경로 제외는 유지하며 단일 요청 witness를 전체 이력으로 승격하지 않는다.

v0.753 보정: [실제 제한 수집과 NV01_ROOT 해석](gsp-root-request-actual-capture.md)을 우선한다. 승인 대기는 해소됐고 실제 첫 요청에서 parent/object/class 모두0의 root 형태를 확인했다. decoder는 이 닫힌 형태만 추가 보존하며 성공 allocation·GPU object/generation·source/physical/회계 권위는 여전히 false다. 아래 v737의 로컬 구현/당시 미수용 경계와 시험 수는 이력이다.

2026-10-19 KST·v0.737·schema062. [기존 Free 수집](gsp-free-native-capture.md)의 다음 **P1-O3/R2** 증분이다. [검증 원문](../evidence/gsp-allocation-origin-2026-10-19.json). 원래 cgroup이 발행한 요청에서 핸들을 얻는 로컬 primitive까지 구현했다. **실제 사용자 할당 신원 인증·성공 allocation·전체 inventory·physical profile·중앙 정산 수용은 아니다.**

## 실제 환경 대조와 경로 선택

기존 승인 helper에서 현재 cluster/node UID·같은 Spark boot·kernel7.0.0-1019-nvidia·module build/srcversion·helper UID/ready/restart/image를 전후 대조했다. 읽기 전용 GET6+exec1 및 별도 node 확인1이며 새 hook·kernel payload read·GPU ioctl·권한/host 변경0이다. `os_mem_copy/os_alloc_mem/os_free_mem`은 양성이고 `rm_ioctl/RmIoctl`은 현재 ftrace 목록에 없다. CONFIG_KPROBE_EVENTS_ON_NOTRACE도 false다. 이 직접 RM core hook 후보는 제외하고 보호 설정을 바꾸지 않았다.

공개580 source8파일은 고정 archive SHA `f30d4c20feda9f570a69084573a72423067e1e2d46c50ca58c391664872a9e01`의 원문과 바이트 대조했다. `nvidia_ioctl`은 user 인자를 kernel `arg_copy`로 옮긴 뒤 RM에 전달하고, 처리 후 다시 user로 복사·해제한다. 현재 `nvidia_unlocked_ioctl` 자체는 관측 목록에 있지만, 반환 시 **mutable user buffer만 다시 읽는 방식은 kernel 결과의 독립 출처가 아니다.** 자기 metadata root probe나 이 경로를 원래 사용자 source 인증으로 승격하지 않는다.

대신 원문 `rpcRmApiAlloc_GSP`가 쓰는 GSP function103의 queue TX copy 경계를 사용한다. 앞선 고정 공개 signed ARM64 ELF29명령/RELA4·TX CALL292/LR296·첫 element x19/port 계약을 다시 대조했다. 새 core hook/private 구조 탐색·NVML ALL fallback은 없다. 이 판단은 실제 eligibility 근거이지 새 observer 부착·메모리 수집 승인이 아니다.

## 구현 계약

[새 모듈](../../packages/agent/src/gpu_platform_agent/gsp_allocation_origin.py)과 [시험](../../tests/test_gsp_allocation_origin.py)은 다음을 함께 구현한다.

- Scope에는 원래 cluster/node/boot/source/execution/capture epoch/revision·cgroup ID/level·send base만 있다. client/parent/object/class/actor를 수동 seed로 넣지 않는다. 이 입력은 아직 미인증 label이며 실제 loader가 기존 원래 S1/NRI/cgroup custody와 대조해야 한다.
- 실제 BPF helper123의 **ancestor cgroup ID**를 읽기 전후 검사하도록 생성한다. 원래 subtree 밖·다른 caller·CC AAD·후속 element·잘못된 길이는 read0, 원래 subtree의 다른 RPC는 function4byte만 읽고 보존0이다. issuer의 pid_tgid는 helper14에서 취득한다. 이 값은 **요청 발행자**이지 공유 client/object 소유권의 인증이 아니다.
- 선택103은 queue48+RPC32+metadata32, **prefix112byte만** 읽는다. entry는4+60+48, return112, 합224byte다. `params[]`가 시작하는112 이후의 사용자 직렬화 인자는 크기와 무관하게 읽지 않는다. count/length/paramsSize/flags/status는 관측 값으로 보존하며 부분 prefix로 전체 checksum을 통과시켰다고 하지 않는다.
- 새328byte private map은 disarmed/epoch 고정이다. 읽기 전후 scope hash/arm/epoch와 현재 callback을 대조한다. 진입/반환은 같은 worker와 destination/112byte 전체 일치로 묶고 `0→1→2` CAS·sticky GAP·중첩 깊이8·64bit 신원을 유지한다. prefix가[-128,-16)을 쓰므로 worker 임시는[-152,-136)에 분리했다. 잘못된 반환·읽기 실패·경쟁·유실/재시작·철회는 자동 복구/timeout 해제하지 않는다.
- **완료한 한 요청은 동결**한다. 다음 driver RPC 전 userspace detach를 끝내야 하는 경주를 요구하지 않고, 이후 traffic은 이 기록을 덮어쓰거나 새 generation으로 재귀속하지 못한다. 완료 전 모호한 중첩/경쟁의 GAP은 그대로다. 이는 연속 allocation inventory가 아니며 이후 이력·miss·재사용 세대를 증명하지 않는다. 재arm/rebind/reset API도 없다.
- 결과/Scope repr는 pointer·핸들·raw를 숨긴다. source 인증/checksum/성공 allocation/generation/physical/회계 boolean은 **불변 false**다. TX의 status0·복사 반환·원래 cgroup 일치만으로 firmware 완료·allocation 성공을 추정하지 않는다. 기존 Free seed로 후보를 연결하더라도 generation/현재성/물리 권위가 생기는 것은 아니다.

기존 bytecode emitter·map guard와 CPU interpreter를 재사용했다. 공통 guard 분리 전후의 **Free entry/return bytecode 및 initial state는 바이트 동일**함을 fd7cac6 원문과 독립 대조했다. 새 loader/syscall·profile 등록·journal·회계기·중앙 usage/release 변경은 없다. 향후 내구 원문/ACK는 기존 observation/archive/journal을 재사용한다.

## 실제 시험과 보존

최종 고정 source1721에서 **8파일821수집/실행/통과·신규95 포함·실패/오류/skip0·warning2·각 명령 actual exit0**다. original cgroup 전후 변경/외부 issuer·metadata discovery·후속 page/CC·다른 RPC4byte·미완성/유실·읽기 오류·nested/경쟁/CAS·철회·재시작·단일 요청 동결·민감 params 미수집·false 권위를 시험했다. 기존 Free119/decoder133도 포함되며 따로 더하지 않는다.

전체는 **685파일21891수집만·이번 source 전수 실행0**이다. 이전 source21544 전수·v736의726·이 증분의 중간198/821을 최신 source 통과로 합산하지 않는다. 최초198시험의176통과/22실패는 새 TEST가 공용 helper의 `seed.binding` 기본 callback을 쓴 오류였고 새 TEST의 Scope callback으로 고쳤다. Ruff callback loop binding 오류도 TEST만 보정했다. 최초 audit-fixed의 포괄 경로 치환이 이전 manifest 경로까지 바꾼 오류는 보존하고, ROOT 출력만 한정한 v2 감사로 대조했다. 제품 실패를 통과로 소급하지 않는다.

공개 원문 `rpc_gsp_rm_alloc_v03_00` 선언을 수정 없이 C 컴파일해 크기32/각 offset/params[]32/function103의 static assertion11개와 합성 prefix1개를 대조했다. compile/run exit0·stderr0·assert/Wall/Wextra/Werror/ASan·UBSan·LSan 유지다. C와 Python metadata가 같고 params112 이후 수집0이며 실제 ARM64/GPU/firmware 시험이 아니다. 공개 ELF 대조도 실제 loaded probe 문맥 검증이 아니다. raw45참조/JUnit/collection/source·Free 바이트 동등성/실제 읽기 환경을 독립 audit `d77507` actual exit0으로 확인했다. 이전1719source 중 guard/TEST helper2개만 보정·1717불변·신규2이며 동결45/SQL001..062/uv.lock·원본11은 보존했다.

## 다음 개발·실제 수용

다음 **P1-O3/R2**는 이 prospective issuer/handle 포착과 기존 Free 수집을 **원래 source/S1/cgroup custody의 qualified loader**로 연결하는 것이다. 양쪽 owned link·miss/closure·실제 full pt_regs/x19/원래 LR·실제 verifier/FD 정리·현재 source 철회/계획 종료를 구분하고, 해석 전에 기존 내구 raw journal/archive/headACK로 보존·응답 유실/재전송/재시작 시험을 연결한다. 원래 발행자→공유 handle 소유권과 성공 allocation/재사용 generation, 독립 queue 현재성·완전 이력은 여전히 별도 입증해야 한다. 단일 요청 witness를 완전 inventory로 확대하지 않는다.

실제 부착 전 현재 workload/환경/원래 권한과 영향 범위를 다시 대조한다. 전역 NVIDIA OS-copy entry/return·cgroup helper·선택112byte metadata는 완료한 V6 추가4hook과 다르다. 새 권한/notrace/protection 우회·host 변경·설치를 이 로컬 통과로 실행하지 않았다. 이어 같은 사용자GPU/LWS·원래 source/S1/raw/current·독립 전체 allocation/end/fence/host FD-VMA·기존 중앙 **비영** usage/release/원장/Credit·지원 다중노드 결과/진척·ETA/중지/drain→동일 설치P2 offline/TLS/분리DB/migrate→owner bootstrap→check/API·CLI·worker·복구→고정P3 장애/경쟁/upgrade/민감 backup·restore/source 철회/RPO·RTO/runbook/RC다.

제품718/Unknown180/source196/oldGap은 새로 조회·해제하지 않았고 DB35 접근0이다. 과거 Gap 소급·새 프로젝트/예산 우회·중복 회계기/선택 UI 없이 첫 배포판 목표를 유지한다. 기존 c74 설치물·V6/OS/완료 전수를 반복/최신 source로 재명명하지 않는다. backend/설치 source 고정 후 새 payload·전수·같은 설치 수용이 필요하다. 첫 배포판 미완료다.
