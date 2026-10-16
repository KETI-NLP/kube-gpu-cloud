# v0.660 — 원래 부모 관측으로 자기 프로세스 종료 전후 대조

기준 `479b15f` / schema062. 제품 source7b63306/image657과 기존 검증 대상1636개 파일은
변경하지 않았다. [실제/로컬 증거](../evidence/rm-shared-owner-exit-v0660-2026-10-16.json).
이 증분은 P1-O3/R2의 잔여 할당 수명 가설 검증이며 사용자 GPU·물리 반환·정산 수용이 아니다.

## 구현과 경계

직전659의 자기 root/FD 정리 뒤 pending1을 프로세스 종료가 해제하는지 확인하기 위해
`scripts/runtime_rm_shared_owner_probe.py`를 추가했다. 기존 `RMOSBlockTrace`와 공유 sysmem
probe를 재사용한다. 새 source/key·회계기·S1/fact·physical/ALL gate를 만들지 않는다.

원래 부모 observer를 먼저 열고 같은 cgroup의 자기 child를 한 번 생성한다. child는 검토된
동일 provider7개를 메모리에만 로드하고 기존 root2·16KiB NO_MAP sysmem 요청1·duplicate1
실험을 수행한다. 기존 `RMSharedProbeIncomplete`의 부정 결과도 그대로 보고한다.
자기 root/GPU/control FD와 trace를 정리한 뒤 pipe에서 대기한다. 부모는 같은 Popen이
살아 있고 원래 pidfd가 아직 종료를 보고하지 않는 상태에서 같은 map을 읽는다. 그 뒤
정상 종료를 허용하고 **같은 Popen wait0·원래 pidfd POLLIN**을 확인한 후 같은 map을 다시 읽는다.
reap 뒤 POLLHUP이 함께 오는 정상 Linux 응답은 허용하되 POLLIN 없는 신호는 허용하지 않는다.

exit 자체는 GPU 반환 근거가 아니다. 추가 free가 있다 해도 barrier와 post-exit readback 사이의
관측이지 반드시 pidfd 신호 이후의 free라고 주장할 수 없다. 두 시점의 bounded counter·
zero-miss·현재 boot/module/UID/TID/cgroup inode/owner를 검사하고 오류·후퇴·불완전 보고를 거절한다.
host root cgroup 선택·다른 PID/map/session 재채택은 거절한다. timeout은 정리 경로이지 성공이 아니다.
부분 실패·권한 철회에도 자기 Popen/pidfd/pipe/trace만 단회 정리하고 새 관측으로 재시도하지 않는다.

provider 원문 입력은 **신뢰된 운영자의 검토된 설치 소스**다. SHA는 전송 무결성 대조일 뿐
provider 인증이나 권위가 아니다. tenant/public API/CLI에 이 실행 입력을 노출하지 않는다.
고정 Python `-I -B -u`와 상속 library/Python 환경 제거·close_fds를 사용한다.
부모15+child30 일시 trace FD와 자기 CPU child1/pidfd/pipe 외 권한 확대는 없다.
host 파일·mount·Pod/RBAC·상주 observer·GPU VA/channel/mmap/연산/reset·DB/제품 변경은 없다.
단, 기존 자기 sysmem/metadata/일시 BPF 효과는 있으므로 무효과 시험은 아니다.

## 실제 대조 결과

기존 승인 Spark helper의 원래 UID/boot·RO host root·현재 pods/exec 권한·제품 Ready4를 먼저
확인했다. 7.0.0-1019-nvidia/580.178.04 적용과 노드 복귀는 이미 완료된 상태이며 추가
OS/driver/firmware 변경은 하지 않았다. 최초 실행은 설치 prefix에 더 새 S1 module이 없어
**import 단계에서 거절/실험 효과0**이었다. 불필요한 의존을 제거하고 기존 trace backend의
zero-miss 검사를 재사용한 최종 소스를 별도 원문/intent로 실행했다.

| 같은 원래 부모 map의 시점 | 생성 | free 복귀 | pending |
| --- | ---: | ---: | ---: |
| child root·FD 정리 후, child 살아 있음 | 130 | 128 | 2 |
| 같은 child 정상 exit0·원래 pidfd 확인 후 | 130 | 128 | 2 |

child 내부 관측은659와 같은69/68/pending1·root1/1이며 부모는 child의 더 이른 destination
준비 구간부터 관측했다. 따라서 부모 pending2와 child pending1은 서로 다른 시작 범위이고
합산하거나 동일 block이라고 단정하지 않는다. 부모4hook/child8hook의 두 missed 값은0,
오류0·같은 부모 coverage 신원 유지·부모/child trace와 자기 root/FD·pipe/pidfd 정리 완료다.
수명 대조 자체는 terminal0이나 **OS-block balanced=false, 물리/실행/회계 authority=false**다.

이 결과로 종료 시 자동 해제 가설을 수용할 수 없다. 반대로 GPU 누수나 보조 cache라고
단정할 수도 없다. 같은 overapproximation은 pool/preexisting/shared/export/deferred/DMA 전체
반환을 입증하지 않는다. 임의 대기·반복 실행·cache 제외·all-host-heap-zero 새 gate를 추가하지 않는다.

## 로컬 시험·검토·보존

최종 관련9파일 **663 수집/663 실행/663 통과·신규60**·경고2·실패/오류/skip0,
collection/JUnit exact·JUnit3.075초·source1638 전후SHA 일치/기존1636 SHA 불변이다.
새 시험은 실제 CPU Popen/pipe/pidfd를 사용하되 BPF·GPU counter는 TEST 포트다.
철회·현재 cgroup/driver 변경·누락·counter 후퇴·child 조기 종료/비정상 종료·timeout·
잘못된/초과 보고·생성/pidfd 실패·같은 자식 정리/kill·stream 정리 오류를 검증했다.
초기 pidfd HUP/root cgroup 검사 보정 전 실패와 예비48/60 통과는 최종에 합산하지 않는다.
전체 프로젝트 수집/실행은0이며 RC 전수 통과를 주장하지 않는다.

후속 같은 설치의 공식 사용자 API TLS GET으로 Ready4/restart0·runtime15 SHA·기존
Secret non-release/PVC/DB UID·node boot/helper와 ExecutionUnknown6/예약 active·
Unknown180µC/Credit 차단·meter source0/report 없음/release false 보존을 확인했다.
운영 SQL·보존35DB 접촉0, SQL001..062/uv.lock/원본11/동결/서명 원문/민감 dump·oldGap을 보존했다.

## 다음 필수 개발·시험

P1-O3/R2: 종료를 다시 기다리는 대신, 공개 allocator 인자의 크기·제한된 호출 맥락과
정확한 vendor source/build를 대조해 잔여 OS block의 **자원 종류/귀속**을 식별한다.
주소 비출력·기본 bytecode 보존·누락/ABA/실패/경쟁/재시작을 검증하고,
보조 host metadata와 target GPU/shared/export/deferred/DMA 완전성을 구분한다.
증명되지 않은 항목을 제외해 성공시키지 않으며 기존 ALL 조건을 부분 목록으로 대체하지 않는다.

동일 원래 user grant 전 capture/GPU/S1/raw/archive/headACK/current·독립 end/fence/완전
host FD-VMA→기존 중앙 비영 usage/release·원장/Credit→실제 다중노드 학습/추론·진척/ETA·
중지/drain→같은 설치 P2 공식 사용자 여정/복구→P3 장애·복구/runbook/RC·고정 source 전수는 남는다.
첫 팀 사용 배포판은 미완료이며 과거 Unknown/Gap을 소급 해제하지 않는다.
