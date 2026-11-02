# 관측 중 생성된 프로세스의 원래 신원·완전 표 인계

2026-11-03 KST · 기반 `5b66af8b` · v0.829 후속 / schema066 · P1-O3/R2.
[직전 계약](host-cut-join.md) · [검증](../evidence/late-original-cohort-2026-11-03.json).

## 확인한 원인과 구현

같은 개발 workstation1에서 완전 task/file/VMA/task 한 cut의 원인 분류를 했다.
2,955 task 중 mm/VMA 불일치1개는 closing-only 사용자 프로세스였다. 기존 FD/VMA
행이 없고 현재 start tick은 같았으며 PF_KTHREAD는 아니었다. 자기 FD 복구·4 session·
1,134ms를 확인했다. PID/경로/인자/자격/관측 원문을 내보내지 않은 boolean 분류다.
이 결과를 과거 모든 실패 수명의 동일 원인으로 소급하지 않는다.

새 프로세스가 앞선 표 수집 뒤 생겼다면 빈 VMA가 반환 증거도, reader 실패도 아니다.
하지만 누락 자체를 양성으로 허용할 수는 없다. 이번 구현은 closing task에서 확인한
새 TGID leader에 한해서 원래 pidfd를 보유하고, 같은 세 프로그램으로 그 프로세스의
task/file/VMA/task 표를 완전히 읽는다. 대상 pidfd는 메타데이터 참조이지 실행 권한이 아니다.

global closing → targeted opening → targeted closing에서 원래 leader의 정확한
커널 ns-birth/NULL/공유 flags를 대조한다. 기존 closing의 같은 TGID task도 targeted
opening에 같은 신원으로 있어야 한다. pidfd의 현재 Pid·POLLIN·FD identity/CLOEXEC,
link/program identity를 전후 확인한다. 임의 .tid 선택이나 실패한 PID 재개방은 없다.
신원이 바뀌거나 task/표를 잃으면 거절한다. 원래 pidfd와 link는 context 종료 때 닫는다.

대상 cut을 기존 raw stream인 척 합치지 않는다. 각 session/행의 framing과 완전 VMA
count를 독립 검증한 뒤 파생 결과만 결합한다. 앞서 관측한 보호 FD/매핑은 새 표에도
동일하게 남아 있어야 한다. 과거 보호 사실을 삭제하거나 닫힌 사실을 반환으로 바꾸지
않는다. 관측 행 수는 누적 상한, task 수는 기존 상한을 적용한다. 권한 뒤의 두 번째
완전 cut·GPU holder 동등성·최종 기존 권한/current·단회 finish 계약은 그대로다.

한 cut의 새 cohort는 최대16개이며 전체45초 기한을 공유한다. 원래 세 metadata
프로그램·global link3개를 재사용하고 한 cohort의 추가 pidfd1개/link3개만 동시 보유한다.
각 cohort는 순차4 session을 더 사용한다. map/pin/상시 hook0·기존 prefault CPU 버퍼
117,440,624바이트는 유지한다. GPU FD 추출/ioctl·서비스/RBAC/노드 설정 변경이 아니다.

기존 task나 private/NULL mm의 미충족 coverage를 이 경로로 덮지 않는다. 새 leader가
없거나 부분 stream·원래 pidfd 취득 실패·행 수/기한 초과면 거절하며 통과할 때까지
재시도하지 않는다. FD만 뒤늦게 누락되는 별도 경우까지 해결했다고 주장하지 않는다.

[Linux 공개 iterator](https://raw.githubusercontent.com/torvalds/linux/v6.8/kernel/bpf/task_iter.c)는
각 객체 참조를 보유하지만 전체 호스트의 생성/종료를 원자적으로 고정하지 않는다.
이 구현도 순차 metadata 수집이며 연속 fence·allocation·driver backing·물리 반환
권위가 아니다. 기존 중앙 usage/release·원장·Credit와 strict 반환은 변경하지 않았다.

## 검증 기록

최종28전체파일 **1,418수집/1,418실행/1,418통과·신규19**다. 별도collect1,418/실행0과
JUnit ID가 일치한다. 제품 TEST1,410/운영자8·42 SHA·371.81초·경고2종·실패/오류/
skip/중복/잔여PG0·Ruff check/format5파일/mypy 제품2파일이다. 기존 pin36/직전
cut36도 재실행했으며 이전 통과 수를 합산하지 않는다. 현재 프로젝트 전수는 미실행이다.

로컬 실제 CPU 자식/pidfd와 명시 BPF/Root TEST 포트로 전체 인계·종료/PID 재사용·
fdinfo/link 실패·외부 TGID/부분 VMA·보호 사실 소실·누적 행 수/전체 기한·FD 정리를
검증했다. 합성 BPF/Root 포트는 실제 GPU 권위가 아니다. 초기139 중137통과/2실패는
TEST의 fdinfo 내부 FD와 합성 BPF FD 정리 포트의 충돌이다. 보정 후139통과·19개로
확대한 최종 회귀를 구분한다. 첫 전체 시도는 별도 TEST 결함과 샌드박스 환경 오류로
중단해 가산하지 않았으며, 보정 후 고정 소스로 전체28파일을 모두 다시 실행했다.
새 /tmp fixture만 사용했으며 보존35DB는 시작/접근하지 않았다.

## 실제 원래 owner와 남은 조건

같은 승인 W1 boot/helper·system namespace/native14·Memory stage/2611 prefix에서
변경11/불변929의 전체 유효 Python940을 원래 새 owner 메모리에 결속했다. 공개 코드
압축118,102바이트·전체 source/SHA와 불변 root/mode/SHA를 확인했다. 새 node 설치나
source CAS/중앙 rollout이 아니며 기존 native를 바꾸지 않았다.

사전 검사1회는 **59,588ms 뒤 여전히 첫 cut의 mm/VMA coverage 조건에서 거절**했다.
첫 원인 probe의 closing-only 사례를 보정했지만, 이번 owner의 정확한 미충족 task
종류나 targeted 경로 실행 여부까지 수용한 것은 아니다. 같은 코드의 별도 후행 probe는
2,960 task/4 session·1,135ms·mm/VMA 불일치0·자기 FD 복구였다. 다른 수명의 probe
통과를 원래 owner 통과로 대체하거나 전체 문제가 해결됐다고 보고하지 않는다.

원래 journal 불변·slot/claim0·GPU/사용자 호출0·daemon exit0·parent JobRemoved(done)·
Pod/NetworkPolicy2개 UID/RV 정리/Memory0·제어 세션 exit0을 확인했다. 별도 helper의
S1/process/unit/cgroup/route/빈 native root·기존 로그4개 inode/bytes/SHA도 보존했다.
공식 GET4/source6/옛401×4/원문92·Unknown 보류180/청구0/GPU예약2·원래 API/DB/PVC/
Ready3/user-worker0/가드를 보존했다. SQL66/lock/원본11/동결45/이전246 private 참조도
대조했다. GPU/독립 물리 반환/비영 정산·첫 배포판 수용은 아직 아니다.

다음 **P1-O3/R2 원래 owner의 잔여 mm/VMA 수명·coverage 인계**다. 같은 수명 안에서
opening-only/기존/private/NULL mm 등 미충족 종류를 고정된 값 없는 분기로 구분하고,
관측 자료를 잃지 않는 양성 완전 수집을 구현·실패/경쟁/재시작과 실제 원래 인계를
검증한다. 독립 probe/공급을 반복 gate로 만들거나 빈 VMA·누락/Unknown을 허용하지
않는다. 필요한 전체 적용→독립 allocation/fence/반환→실제 GPU/LWS/기존 비영 정산/
다중노드→동일P2→P3/RC/최종 전체 회귀를 유지한다. 추가 routine 승인은 요구하지 않는다.
