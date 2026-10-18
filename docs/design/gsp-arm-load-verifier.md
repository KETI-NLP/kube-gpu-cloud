# GSP ARM verifier 실제 거절과 Free 복귀 CFG 보정

2026-10-19 KST·v0.744·schema062·기준 `f5af639`. **P1-O3/R2**의 실제 커널 load-only 적격화다. [봉인 검증 기록](../evidence/gsp-arm-load-verifier-2026-10-19.json)을 따른다. 완료된 V6 전달·설치·추가4hook/owner-loss·OS·과거 전수를 반복하지 않았다. 실제 hook 수집·사용자 GPU·독립 전체 inventory·물리 반환·중앙 정산 수용은 아니다.

## 현재 환경·권한·영향 대조

제한 Kubernetes metadata와 기존 승인 helper의 읽기 전용 exec로 현재 환경을 대조했다. cluster UID `6ed4093c-ef08-4bab-947c-d60283ac91d1`, 제품 namespace UID `e34a1ccf-4afa-4200-ab54-66fa58582259`, Spark node UID `3b7cf6ae-2634-45f6-9296-55f72f24035e`, boot `740756ad-e5bb-4547-8f43-85c3dba85604`가 이전과 같았다. 원래 helper UID `5a209c69-1b17-49fe-bf2c-6e3d564e8750`는 Running/restart2였다. 세 노드는 전후 Ready이며 UID/boot가 같았다.

실제 exec의 ARM64 kernel은 `7.0.0-1019-nvidia`, loaded NVIDIA module version은 `580.178.04`, online CPU는0..19였다. 기존 privileged helper의 effective/bounding capability는 `000001ffffffffff`, NoNewPrivs/Seccomp는0이었다. 이는 새 capability/RBAC 부여가 아니며 module 전체 SHA/build나 실제 GPU 유휴·할당 반환 검증도 아니다. Spark Pod의 제한 GPU limit 목록에는 명시적 GPU 요청이 없었지만 숨은 host 실행·전체 GPU 부재를 추정하지 않았다. Secret/env/사용자 payload·host ELF 원문·kernel 주소는 조회·반출하지 않았다.

이번 actual 변경은 **부착하지 않는** BPF ARRAY map/create와 고정 KPROBE/socket-filter program/load뿐이다. 합성 UUID/epoch/actor/cgroup·비실제 함수 상수를 사용해 정확한 현재 emitter의5개 template을 만들고 map-FD relocation만 교체했다. 프로그램을 attach하거나 RUN하지 않았으므로 cgroup helper·kernel-memory read 명령은 실행되지 않았다. 원래 S1/observer/사용자 실행으로 합성 scope를 위장하지 않는다.

한 번에 map1/program최대1, peak2FD만 소유했고 매번 역순으로 닫은 뒤 `/proc/self/fd`의 동일 집합 복원을 확인했다. 초기5·거절 원인 진단1·보정1의 map/create7과 program/load7, 총 소유FD12다. attach/perf/link/핀/map-update/control RUN·GPU 작업·host 파일 저장/설치·권한/OS/driver/DB 변경은0이다. verifier 원문은 원격 메모리에서만 처리하고 bytes/SHA·닫힌 오류 분류·명령 번호만 출력했다.

## 실제 실패·재현·최소 보정

| 고정 프로그램 | 명령 수 | 실제 ARM load |
| --- | ---: | --- |
| 원래 요청 entry | 197 | 수용 |
| 원래 요청 return | 175 | 수용 |
| 원래 요청 arm control | 180 | 수용, RUN하지 않음 |
| Free entry | 222 | 수용 |
| Free return 보정 전 | 187 | errno22, unreachable insn182 |
| Free return 보정 후 | 186 | 수용 |

처음5개 중4개만 수용됐고 전체 wrapper exit0은 **진단 수집 성공**이었다. 실패한1개를 같은 load-only 조건으로 한 번 진단해 동일 log SHA와 unreachable182를 확인했다. 로컬 CFG 회귀도 같은182를 재현했다. event CPU interpreter는 실행되는 경로만 따라가서 이 dead instruction을 놓쳤다. 이전 CPU 통과를 실제 verifier 성공으로 소급하지 않는다.

`gsp_free_copy_program.instructions()`의 return 말미는 이미 모든 경로가 exit/error로 분기하는데 공통 마지막 jump가 하나 더 있었다. 마지막 jump를 entry에만 남겼다. helper/공개 ABI/읽기 범위·원래 scope/세대·CAS/phase·sticky error·권한/회계 조건을 바꾸지 않았다. 동일 현재 kernel/helper/boot에서 보정된 return만 재로드해 수용을 확인했고, 변경하지 않은 나머지4개를 불필요하게 재실행하지 않았다.

신규 `test_gsp_program_cfg.py`는 LD_IMM64 두 word와 조건 양쪽 edge를 구분하는 **TEST 전용** CFG 탐색이다.5개 template의 도달 가능성과 entry/return 뒤 dead instruction 변조2건을 검사한다. production loader에 우회 validator나 새 backend를 추가하지 않았다. 초기 **1실패/6통과**, 보정 후 집중7통과는 최종 관련 회귀에 가산하지 않는다.

로컬 command 작성 오류도 보존했다. 최초 helper jsonpath의 newline escape 오류1건 뒤 읽기 형식만 수정했고, 첫 verifier wrapper는 로컬 argv NUL 때문에 remote exec 전에 중단됐다. 두 오류를 실제 kernel 실패나 성공으로 세지 않는다. 앞서 완료한 UID/boot 조회·정상 writer/로그를 덮어쓰지 않았다.

## 최종 로컬 회귀와 독립 대조

최종 **관련10파일530수집/실행/통과·신규7 포함·실패/오류/skip0·warning21**이다. source1748을 고정한 runner85289는9562a4 actual exit0이며 관련10명령과 수집/Ruff/format/mypy/design/diff6명령 모두0이다. 전체 **701파일22363은 수집만·최신 전수 실행0**이다. 초기 red6/집중green7·과거 통과는 최종 수에 더하지 않는다. kernel/센서/전송은 로컬 TEST이며 서명/S1/SQLite·필요한 API는 실제 새 `/tmp` PostgreSQL이다. 실제 ARM load7회는 pytest530과 별도다.

audit211b7f actual exit0으로 raw123참조/JUnit 고유 ID/source1748 전후SHA·이전1746불변/생산1보정/TEST1신규·보존45/원본11/SQL001..062/uv.lock을 대조했다.32개의 서로 다른 seed에서 old/new entry bytes 동일, reachable CFG64비교가 동일하고 old return의 dead182만 제거됐다. 이는 CPU 정적 대조이지32회의 실제 ARM 실행이 아니다. 실제 수용5template SHA/명령 수가 최신 emitter와 같았다. audit SHA는 `4217266bd3832b950f3047a774146b96b1747534dd7c2b411cbde5eb6aa8a226`이다.

Kubernetes terminal16개 중15개 성공·jsonpath 오류1개를 보존했다. wrapper NUL은 exec 전 실패라 이16개에 포함하지 않는다. 완료한85289/실제 helper/load writer·같은 O_EXCL 출력을 재실행하지 않는다. 제품 설치물을 최신 코드로 재명명하거나 새 capsule/소스 회전을 하지 않았다.

## 남은 실제 수용과 다음 개발·시험

1. **P1-O3/R2:** load-only로 해소된 verifier CFG 조건을 반복하지 않는다. 다음 actual은 원래 source/S1/module custody를 갖춘 os_mem_copy entry/return2global event·전용328byte map·arm control/최대8관측FD·첫 요청112byte 전후의 제한 관측이다. global 고빈도 dispatch 부하, full pt_regs/x19/LR·원래 CPU/worker·link/miss/종료/철회·FD 정리와 기존 raw/headACK/archive를 확인해야 한다. 이는 완료 V6의 dma_buf_export/kfree4hook과 다른 영향이므로 추가 범위를 명시적으로 대조한다. 이번에는 부착/RUN하지 않았으며 추가 범위 답변을 임의로 가정하지 않는다. params[]/비소유 raw 보존·notrace 보호 우회는 없다.
2. [현재 지원 driver ALL 실패](pre-reserve-driver-status-v0728.md)는 별도다. 이번에는 loaded module version만 재확인했고 NVML ALL matrix를 재실행하지 않았다. 과거 root ALL3/status2를 새 조회로 표시하지 않는다. 부분 모드 합집합·RM USER-only·이번 verifier/복사 성공으로 필수 전체 inventory·독립 현재성/완료·fence를 대체하지 않는다. 새 source/예약을 반복해 Unknown을 늘리거나 다른 프로젝트로 우회하지 않는다.
3. 같은 사용자 GPU/LWS·독립 whole allocation/end/fence/host FD-VMA·기존 중앙 **비영** usage/release/원장/Credit·지원 다중노드→동일 설치P2 offline/TLS/분리DB/공식 API·CLI·worker·제한 자격/복구→고정P3 장애/upgrade/backup·restore/source 회수/RPO·RTO/runbook/RC가 남는다. 안정 source 고정 후 전체 회귀·달라진 payload/같은 설치 수용을 진행한다.

기존 schema/SQL001..062/uv.lock·원본11/보존45와 역사 원문은 보존한다. 보존35DB·제품718/Unknown180/source196/oldGap 본체는 이번 새 조회·변경·해제0이며 중앙 회계기는 추가하지 않는다. 첫 배포판은 미완료다.
