# v0.809 — 원래 Unix REGISTER_FD 연결 관측

기준 `4ddcc09`/v0.808/schema062. [이전 미관측 Free 계약](unobserved-native-free.md)의 0x202/REGISTER_FD 잔여를 이어 구현했다. [검증 기록](../evidence/original-unix-registration-2026-10-20.json)의 실제 Spark 구성요소 수집과 LOCAL 합성 S1/전송 시험을 구분한다. 첫 배포판 전체 수용은 아니다.

## 공개 ABI와 관측 범위

정확한 NVIDIA580.178.04 공개 archive7파일과 실제 ARM64 module/objdump를 대조했다. `nvidia_unlocked_ioctl`의 기존 원래 `rm_ioctl` call/return 지점(+1488/+1492)에서 x2는 원래 `nv_file_private_t`다. `nv_linux_file_private_t`의 첫 필드와 일치한다. 공개 구조체 본문으로 LOCAL/실제 ARM64 `cc -fsyntax-only` 정적 단언7개를 통과했다. sizeof(nvfp)=120, ctl_nvfp=88, ctl_nvfp_priv=96, register_or_refcount=104이며 포인터8·signed int4다. 새 패키지 설치나 커널/드라이버 변경은 없다.

정확한 root class0x41/control0x202/40바이트 조회를 기존 Core 분류에 추가한다. 성공·입력 불변·원래 관측 live resource 조건은 기존과 같다. 공개 payload의 `szName` 포인터를 역참조하거나 GPU/FD 신원으로 채택하지 않는다. 전역 READS는 늘리지 않는다.

Unix0xc9 REGISTER_FD는 별도의 signed int4 selector이며 parameter status가 없다. 공개 성공 경로는 API lock에서 원래 child의 ctl_nvfp/held file을 설정하고 NONE→REGISTERED(2)로 전이한다. `nvidia_close` 반환 뒤에도 지연 참조 정리가 가능하다. 따라서 성공한 등록 상태나 close 반환만으로 FD 수명·참조 해제·물리 반환을 주장하지 않는다.

## 명시 mode와 원문 계약

명시 profile `runtime-original-rm-unix-registration-1024/v1`/mode `rm-native-task-unix-registration-1024`만 새 관측을 사용한다. 기존 actor·같은 원래 S1 journal·Raw COMMIT 후 해석·v2 조각 전송/archive/headACK 경로를 재사용한다. 새 source 신원·수신자·회계기·별도 영속 권위는 만들지 않는다. 제품 설치나 기본 profile을 자동 교체하지 않는다.

원래 actor의 기존 `_compiled_profile`은 정확한 kernel/module SHA·loaded build ID·srcversion을 검증한다. 새 mode가 이를 우회하거나 임의의 R580 build를 승인하지 않는다. 아래 실제 구성요소 수집도 같은 pin과 현재 환경을 재검사했다.

기존33 hook/57 map/observer FD159/Raw22frame255440byte를 유지한다. **private active HASH 값만32→64바이트**, capacity1024에서 +32768byte, map value 합계794560byte(커널 오버헤드 제외)다. 정확한 capture 타입과 private shape를 생성 전·현재성 검사 때 재검사한다. 옛 모드의 active 값32와 BPF/wire/reference는 유지한다.

entry는 해당 호출의 x2 원래 kernel nvfp와 원래 kernel arg-copy만 읽고 private active 행에 selector/child/entry snapshot을 둔다. return은 동일 worker·원래 active/argcopy·동일 selector32비트·scope/task generation·entry phase를 검증한다. user 포인터 역참조·나중 FD lookup·빠진 객체 채택·전역 FD/object map은 없다. read 실패·누락·입력 변경·현재성/CAS·closed Gap은 기존 실패 경로로 남는다.

원문 descriptor tag4는 다음8 word다. 실제 FD 숫자와 kernel 포인터 값은 내보내지 않는다.

| word | 의미 |
| --- | --- |
| 0 | selector 분류: -1/비음수/다른 음수; FD 신원 아님 |
| 1/2 | entry ctl 포인터 존재 여부 / 공개 type enum |
| 3/4 | return ctl 포인터 존재 여부 / 공개 type enum |
| 5 | bit0 ctl 포인터 경계값 일치, bit1 held file 경계값 일치, bit2 type 일치, bit3/4 entry/return held file 존재 |
| 6/7 | tag4 / 기존 phase entry1→return2 |

decoder는 정확한 cmd/size/kind0/tag/phase·범위·일치 bit 모순을 검사한다. 성공에는 비음수 selector, (ctl없음,type0,held없음)→(ctl있음,type2,held있음), 세 경계값 모두 불일치를 요구한다. 실패는 성공 상태로 승격하지 않으며 실패 중 경계값 변경도 unresolved로 남긴다. **경계값 일치는 사이 구간의 무변경/alias 부재를 증명하지 않는다.**

같은 원래 task generation에 연결하되 source/target FD birth/generation·close/deferred/held file 수명·registered clientOSInfo/cached ProcID는 항상 미해결이다. `FD_generation_established`, `complete_Unix_FD_lifetime`, source 인증·physical/accounting 권위는 false다. 기존 native kind0/opaque 이력은 지우지 않는다. 이전 decoder로 보낼 때 tag4만 로컬 파생 뷰에서 마스킹하며, COMMIT된 원문은 수정하지 않는다. 옛 Raw에는 이 snapshot을 소급 추가할 수 없다.

## 검증과 실제 관측의 한계

LOCAL model/신규 `/tmp` PostgreSQL 시험은 실패·scope/task 경쟁·selector 변경·잘못된 private shape/타입·원문 COMMIT 순서·CAS/철회·commit 불확실성·fork·닫힌 Gap·ACK 유실·키 없는 재시작·동시 중복·비영 Credit hold/예약/quota 불변을 다룬다. 준비 실패와 최종 고정 source 시험은 별도로 기록한다. 전체 회귀 실행으로 표현하지 않는다.

검토에서 TEST VM의 `state` setter가 원문 bytes 속성을 가려 다른 worker 실패 시험이 형식 검사만으로도 통과할 수 있음을 찾았다. 유효한 원문 projection으로 생산 decoder의 정확한 `rm-windows-gap` 거절을 독립 확인하고, setter 이름과 시험의 거절 지점을 보강했다. 원래 실행은 소스 변경 없이 종료·보존하고, 최종 TEST 보강 source에서 관련 회귀를 새로 실행한다. 생산 구현·실제 캡처 source는 보강 전후 동일하다. 준비 실행을 최종 통과 수에 합산하지 않는다.

새 실제 Spark 수집은 같은 승인 cluster/node/helper/boot/module·권한/mount를 확인하고, 소유 임시 cgroup2GiB/64PID와 UID65532/caps0 CUDA16KiB만 사용했다. 원래 pidfd를 GPU 전에 보유하고 positive exit/exit0 후 private Raw file+directory fsync ACK를 받았다. 33hook/57map/FD159, native404/task4, CUDA25(0:22/예상pending600:3), probe miss0, tag4 등록9건을 수집했다. 등록 invocation18/27/49/192/231/266/269/272/275의 상태 전이는 모두 위 성공 형태다. 자기 FD/cgroup/controller/sibling 복원과 정확한 자기 빈 cgroup 제거, 제품6/image718·설치770파일/46regular/22prefix 보존을 확인했다.

같은 원문에서 Core7(8..13/17)·copied 정책2·native reference2/퇴역 확정0이다. 미관측 Free15의 의무1/missing-object1, 외부 수신자2·opaque-or-failed63·후속 uncertain321과 **다음 미분류 call21/control0x801402/3바이트**를 유지한다. 등록9건을 완전한 FD 수명으로 해석하지 않고 기존 opaque 이력도 보존한다. system/contiguous/DMA의 native release 표시와 프로세스 종료/private ACK는 제품 source/S1·중앙 ACK·전체 GPU·물리/fence·사용자 정산 수용이 아니다.

## 다음 필수 개발·시험

P1-O3/R2-A: 원래 Unix FD generation/open-close/held reference/deferred cleanup·clientOSInfo/cached ProcID·OS-event/map을 연결하고 정확한0x801402 계약을 대조한다. 실패·rollback·동시 등록/close·FD 재사용·재시작·현재성·필요한 새 실제 관측을 시험한다. 이미 등록 연결9건이 관측됐다는 이유로 완료된 작업을 재시도하거나, 전체 수명·물리 반환 차단을 약화하지 않는다.

이어 공식 같은 설치 source/S1/내구 Raw/headACK·원래 사용자 cut/pidfd 종료 → 독립 전체 allocation/end/fence → 동일 사용자 LWS 비영 중앙 usage/release·원장·Credit/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전체 회귀다. DB35·SQL/timeout Unknown 우회·새 회계기·선택 기능 확대는 없다. 첫 팀 사용 배포판은 미완료다.
