# GSP Free native capture — 제한 수집 구현과 남은 적격화

2026-10-19 KST·v0.736·schema062. [이전 decoder](gsp-free-copy-decoder.md)에서 이어지는 **P1-O3/R2 로컬 구현**이다. [실행·감사 기록](../evidence/gsp-free-native-capture-2026-10-19.json). 실제 BPF load/attach·host 메모리 수집·사용자GPU/LWS·물리 반환·정산 수용은 이번에 하지 않았다.

## 구현과 발견한 오류

[ARM64 수집 primitive](../../packages/agent/src/gpu_platform_agent/gsp_free_copy_program.py)는 기존 lifecycle `_Program`의 명령/분기/map ABI를 재사용한다. 자체 loader·syscall·hook/FD 생성·profile 등록·journal·DB·회계기는 없다. [시험](../../tests/test_gsp_free_copy_program.py)은 생성한 bytecode를 경계 검사 CPU interpreter에서 실행하며 실제 커널 verifier가 아니다.

공개 signed ELF의 **인수와 호출 의미까지** 다시 대조하면서 이전 TX 분류 오류를 찾았다. v735 모델은 지정 label의 내부 일치만 확인해 발견하지 못했다. 공개 모듈 원문 relocation은 보존하고 decoder/검증기/시험/설명을 보정했다. 이전 통과를 실제 호출 지점 적격성으로 승격하지 않는다. 실제 hook은 아직 부착하지 않아 이 오류의 클러스터 변경은 없다.

| 고정580.178.04 공개 ARM64 ELF | 실제 명령 의미 |
| --- | --- |
| TX `GspMsgQueueSendCommand+292` / LR `+296` | 4096byte queue page copy |
| TX `+500` / LR `+504` | CC의 4byte AAD copy, 수집 제외 |
| RX `GspMsgQueueReceiveStatus+116` / LR `+120` | 4096byte queue page copy |
| 양쪽 copy 시점의 `x19 == 0` | 첫 element만 수집, 후속 page의 Free 모양 데이터 거절 |

[공개 ELF 대조기](../../scripts/verify_gsp_free_decoder_abi.py)는 SHA `b6ec4003f5cebfde5d45c21d94c0929a98bca89a28dd4ca326de32447da47719`·19237726byte·ET_REL/AArch64를 고정한다. 실제 명령29개·이름 있는 RELA edge4개·44byte port wrapper 전체를 확인한다. port는 `W2 <- W3` 뒤 OS copy로 tail branch하며 x19를 바꾸지 않는다. 일반 보존 규칙은 [Arm AAPCS64](https://github.com/ARM-software/abi-aa/blob/main/aapcs64/aapcs64.rst)와 맞지만, **element index 의미는 이 정확한 ELF에서만 확인한 compiler-specific 계약**이다. CALL500/LR504/x20 RAM 변조3개도 실제 공개 ELF 대조에서 거절했다. loaded module/실제 probe 문맥 인증은 별개다.

## 포착과 인증 분리

공유 queue cursor/workspace는 traffic에 따라 변한다. capture 전 그 주소·두 queue 번호·RPC 번호를 수동 seed로 요구하면 private 구조 탐색이나 오래된 값을 신뢰하게 된다. 이번에는 그 요구를 제거하고 **그 TX의 실제 인수에서 관측한 workspace**와 이후 같은 workspace의 RX를 연결한다. queue 번호는 관측 원문이며 RX RPC 번호는 그 TX와 같아야 한다. 관측 번호를 다시 기대 anchor로 넣어 현재성을 자가 인증하지 않는다. 기존 strict decoder의 **독립 기대 queue anchor** 검사는 유지한다.

Seed는 binding·새 epoch·원래 actor label·TX/RX 함수 base뿐이며 모두 아직 미인증 입력이다. hash는 map 재귀속 혼동 방지 label이지 attestation이 아니다. 실제 원래 사용자 LWS allocation→hClient/parent/object/generation 출처가 필요하다. 기존 자기 root metadata probe의 `original_user_allocation_or_S1_or_central_acceptance=False`를 원래 사용자 source로 바꾸지 않는다.

지연/공유 cleanup은 다른 worker/IRQ에서도 발생할 수 있어 원래 TID만 필터하지 않는다. exact LR·첫 element·크기/정렬·Free·대상 tuple을 확인한다. 선택 frame의 진입/반환은 실제 worker에 묶어 다른 worker가 완료할 수 없다. 다음 RX는 다른 worker도 가능하지만 같은 대상/workspace/RPC sequence여야 한다. 원래 actor 귀속은 독립 source 적격화가 여전히 필요하다.

새 map은 epoch 고정 **disarmed**로 시작한다. 재arm/rebind API는 없으며 미래 loader는 원래 신원과 양쪽 owned link 확인 후 새 private map만 사용해야 한다. state400byte, helper는 map lookup/pid_tgid/probe_read_kernel 세 종류뿐이다. 출력·map 등록/교체/삭제 helper·kernel/private-object walk는 없다.

- 다른 caller·CC AAD·후속 element·잘못된 길이: kernel memory read0.
- 첫 page의 다른 RPC: function4byte만 읽고 보존/출력0.
- Free지만 다른 target: function4+target16byte만 읽고 보존/출력0.
- 선택 Free: entry 총96byte(4+16+60+16), return96byte. 나머지 page4000byte는 읽지 않는다. TX/RX 쌍 총384byte 읽기다.

단계는 `0→1(TX pending)→2→3(RX pending)→4` CAS이며 오류는 sticky OR다. entry96byte와 return destination96byte 전체가 같아야 보존한다. OS copy 반환은 NV_STATUS 아닌 destination pointer로 검사한다. 같은 worker 중첩은 깊이8까지, 선택 caller 재진입은 모호하므로 GAP이다. epoch/arm/hash를 읽기 전후 재검사한다. 유실·재시작·경쟁·부분 copy·읽기 오류·철회에 자동 재시도/resync/timeout 해제가 없다.

snapshot은 completed phase·빈 pending/depth/pointer·오류0·현재 binding 전후를 검사하고 기존 decoder로 frame2개를 해석한다. frame/worker는 repr에서 숨기고 live pointer/map은 내보내지 않는다. 불변 결과의 **identity_authenticated/queue_currentness_verified/physical_authority/accounting_eligible는 항상 false**다. 성공 firmware result도 전체 allocation/end/fence/FD-VMA가 아니다. 프레임192byte를 기존 내구 관측 journal/archive에 먼저 보존하고 해석·head/ACK와 연결하는 loader는 아직 없다. 새 journal/회계기를 만들지 않는다.

## 실제 실행한 검증

고정 source1719의 **관련7파일726수집/실행/통과·실패/오류/skip0·warning2·각 명령 actual exit0**다. 신규119와 기존 decoder133이 포함되며 따로 더하지 않는다. LR/CALL·첫 element spoof·4/20/96byte 읽기·worker/IRQ·nested/유실·오염·CAS·철회·현재 reader·재시작·false 권위·64bit 주소·관측 번호 자가 현재성 금지를 시험했다.

전체는 **684파일21796수집만·이번 source 전수 실행0**이다. 이전 c74의21544전수·v735의587·중간 source705/706통과를 최종 source 전수로 옮기지 않는다. 초기 수동 queue/단일TID 설계 결과는 보존하되 채택하지 않는다.

공개 source9 SHA·원문 선언5/checksum·C layout/상수11·합성 C frame2 대조를 새 실행했다. compile/run exit0·stderr0·assert/Wall/Wextra/Werror/ASan·UBSan·LSan 유지다. 공개 ELF29명령/4edge·RAM 제어3은 별도 정적 근거이며 pytest 합산0·실제 ARM64/GPU 수용이 아니다. 이전1717source 중 decoder/검증기/시험3개만 보정했고 나머지1714·동결45/SQL001..062/uv.lock·원본11을 보존했다. raw46참조/JUnit/전체collection/source·ABI 독립 audit actual exit0/chunk `4aa9d0`이다. Ruff/format5파일·mypy3파일·design/원본11·diff check도 exit0다.

## 다음 구현·실제 시험

다음 **P1-O3/R2**는 원래 사용자 allocation/source 신원 취득과 qualified loader다. 새 capability/driver 구조 탐색 없이 지원 인터페이스의 원래 client/object/generation·현재 module/source/boot·epoch를 먼저 확인해야 한다. 기존 자기 root label이나 관측 번호를 인증 authority로 쓰지 않는다.

loader의 로컬 실패·경쟁·재시작 시험과 기존 raw journal/headACK 연결 뒤, 실제 full pt_regs의 x19/원래 LR·entry/kretprobe 순서·owned link/FD 정리·miss/closure를 확인한다. CPU interpreter/공개 ELF로 실제 kernel verifier/full register context/반환 LR을 검증했다고 하지 않는다. 계획 종료와 source 철회도 구분한다. 전역 NVIDIA `os_mem_copy` entry/return과 위4/20/96byte kernel RPC read는 **완료한 V6 추가4hook과 다른 영향**이다. 실제 부착 직전 같은 환경/workload/권한·구체 승인 범위를 대조한다. 실제 부착·보호 core/notrace/ftrace/sysctl 우회는 하지 않았다.

그 뒤 같은 사용자GPU/LWS·원래 source/S1/raw/archive/headACK/current·독립 전체 allocation/end/fence/host FD-VMA·기존 중앙 **비영** usage/release/원장/Credit·지원 다중노드 결과/진척·ETA/중지/drain이다. 이어 동일 설치P2 offline/TLS/분리 DB/migrate→owner bootstrap→check/API·CLI·worker·복구, 고정P3 장애/경쟁/upgrade/민감 backup·restore/source 철회/RPO·RTO/runbook/RC다. 작은 capture 증분으로 목표/종료 기준을 줄이지 않는다.

기존 c74 LOCAL 설치물/이미지·V6 캡슐을 새 source로 재명명하지 않는다. backend/설치 source 안정화 후 새 payload·고정 전수·동일 설치 수용을 수행한다. 문서 증분마다 완료한 V6/OS/전수를 반복하거나 선택 UI·추가 회계기를 만들지 않는다. 이번 실제 host/hook/GPU/DB35/Unknown 변경0이며 제품718/Unknown180/source196/oldGap을 새로 조회·해제한 것이 아니다. 첫 배포판 미완료다.
