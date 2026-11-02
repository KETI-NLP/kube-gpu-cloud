# 완전 task/file/VMA cut 결합과 권한 검사 뒤 재관측

2026-11-03 KST · 기반 `203e01a9` · v0.829 후속 / schema066 · P1-O3/R2.
[직전 pin 구현](sealed-executable-pin.md) · [검증](../evidence/host-cut-join-2026-11-03.json).

## 구현한 계약

기존 관측은 첫 task 목록에 모든 뒤따르는 file/VMA 행이 속하고, 권한 검사 뒤에도
전체 task 목록이 같아야 했다. 정상 생성·종료까지 거절했지만 그것이 연속적인 전체
호스트 snapshot을 보증하는 것도 아니었다. 이번 구현은 관련 없는 task 목록 동결을
없애고 **각각 완전하게 해석한 두 관측 cut**을 권한 검사 전후로 배치한다.

각 cut은 task A → file → VMA → task B 순서다. 모든 원문 행의 framing/session/seq/
중복·PID/TID/ns-birth·VMA 범위/count를 읽는다. file/VMA decoding을 첫 task 목록만으로
거절하지 않고, 두 task cut을 읽은 뒤 모든 행을 결합한다. 양쪽에 있는 같은 task의
birth/NULL/공유 flags가 달라지면 거절한다. 행의 birth 불일치·다른 TGID의 같은 TID도
거절하며 어떤 미결합 행도 필터링해 버리지 않는다.

두 task cut 모두에 없는 task 행은 자기 FD 표와 완전한 VMA 표가 **둘 다 양성**일
때만 direct-only metadata로 보존한다. NULL/빈 표/leader 공유를 추정하지 않는다.
알려진 공유 표는 양성 포인터 동등성으로만 확장한다. 빈 FD는 기존 strict positive
empty reader를 계속 요구하고, mm가 있는 표의 빈 VMA iterator를 양성으로 만들지 않는다.

GPU 보유자는 closing task 신원이 있어야 한다. 기존 허용 주체·cgroup·현재 권한은
그대로 심사한다. 권한 검사 뒤 두 번째 완전 cut에서 GPU 보유자/FD/매핑/birth/공유 신원이
추가·소실·변경되면 거절한다. 각 cut에 나타난 task/table을 양성으로 완전 해석한 뒤
비GPU task의 집합 변화만 허용한다. 첫 cut의 자료도 없던 일로 지우지 않으며,
마지막 기존 보호 holder의 stat/cgroup/current 재검사도 유지한다.
finish 실패는 그 단회 시도를 소비하므로 정상 결과가 나올 때까지 재수집하지 않는다.

program/link 각3·map/pin0·같은117,440,624바이트 prefault CPU 버퍼는 유지한다.
file/VMA iterator는 각2회로 같고 task iterator만2회에서4회로 늘어 총8 session이다.
모두 자기 수명의 읽기 전용 metadata 관측이며 상시 hook·GPU ioctl/FD 추출·노드/서비스/
권한 변경이 아니다. 읽기/부분/불완전 관측 실패 뒤 다른 reader로 우회하지 않는다.

[Linux 공개 iterator 구현](https://raw.githubusercontent.com/torvalds/linux/v6.8/kernel/bpf/task_iter.c)의
task/file/mm 보유 참조와 완전 framing을 이용한다. 순차 관측을 원자적 전체 호스트 수명
증명으로 승격하지 않으며, 독립 allocation/fence/driver·물리 반환 심사를 대신하지 않는다.
기존 strict 반환·중앙 usage/release·원장·Credit 경로는 변경하지 않았다.

## 관련 시험

최종27전체파일 **1,399수집/1,399실행/1,399통과·신규36**이다. 이전 pin TEST36도
포함해 재실행했으며 이전1,327/592를 더하지 않는다. 별도collect1,399/실행0과 JUnit
ID가 일치한다. 실패/오류/skip/중복/잔여PG0·41 SHA·369.57초·경고2종이다.
Ruff check/format5파일·mypy 제품2파일을 통과했다. 현재 프로젝트 전체 수집/전수0다.

신규 TEST는 opening-only/closing-only/direct-only·공유/자기 표·생성/종료/두 cut 사이
task 교체·GPU 보유자 추가/소실·PID 재사용·부분 VMA/빈 FD·단회 finish 실패를 검사한다.
8개 capture/실제 decoding 경로를 통과하는 합성 커널 스트림도 사용한다. root/BTF/커널
응답 fixture는 실제 allocation/클러스터 권위가 아니다. 초기119 중115통과/4실패는
합성 클래스에 새 `_cut` 진단 포트가 없던 TEST 결함이다. 이를 명시 보정한120통과와
확대한123통과는 예비 기록이며 최종에 합산하지 않는다.

## 실제 W1 단회 검증과 한계

같은 개발 W1 boot/helper·system namespace·native14·Memory stage·2611 prefix와
원래 API/DB/인프라를 대조했다. 기존933 설치 중 불변929파일의 root/mode/SHA와 변경11
모듈의 전체 원문/SHA를 확인한 유효 Python940을 원래 새 owner에서 실행했다.
실제 node 설치/source 회전/중앙 rollout은 아니며 기존 native를 바꾸지 않았다.

사전 검사1회는 **59,308ms 뒤 거절**했다. 이전 opening-task membership decoding
조건을 지나 첫 cut의 `assemble_cut`에서 **Task.mm flags와 VMA count coverage 일치
조건**에 도달했다. ns-birth 재사용, 정상 생성/종료, iterator 공유/개별 mm coverage 중
정확한 원인은 이번 bounded code/line 진단만으로 확정하지 않는다. 누락을 비GPU나
물리 반환으로 해석하지 않았고, finish/FD 허용 심사에는 아직 도달하지 않았다.

자기 스레드의 고정 code identity 계측은 ELF hash5,044회/누적42.587초·kernel identity
2,814회/4.765초·global collect0.607초다. 직전의 같은 identity 호출 수24.540초 및
전체78.342초와 구분해 기록하지만, 소스/관측 대상이 다른 단회 실패 수명의 비교이므로
통제된 성능 수용이나 pin만의 개선율로 발표하지 않는다. inclusive 시간은 합산 금지다.

원래 journal 불변·root slot/claim0·GPU/사용자 호출0을 확인했다. 원래 daemon exit0/
parent JobRemoved(done)·Pod/NetworkPolicy2개 UID/RV 정리/Memory0 뒤 별도 helper에서
S1/process/unit/cgroup/route/빈 native root와 이전 로그3개 inode/bytes/SHA 보존을
검증했다. 공식GET4/source6·옛401×4/원문92·Unknown 보류180/청구0/GPU예약2·원래
API/DB/PVC/Ready3/user-worker0/가드를 보존했다. SQL66/lock/원본11/동결45·보존35DB와
직전 private audit173참조를 보존·대조했다. 이번 private audit는73참조다.

## 다음 필수 작업

**P1-O3/R2: mm flags–VMA coverage 일치 실패를 원래 task 수명과 대조해 보정**한다.
새 task/종료·NULL/개별·공유 mm와 iterator 생략 조건을 구분하고, 필요한 원래 참조의
양성 완전 수집·실패/경쟁/재시작을 검증한다. 원인 미확정 상태로 mm 검사 삭제·빈 VMA
허용·PID 재개방/누락 fallback·비GPU whitelist를 넣지 않는다. 이전 membership 거절
위치를 지났다는 사실을 실제 owner admission 완료로 표시하지 않는다.

변경 전체의 필요한 공급/실제 적용과 같은 원래 owner/native 인계에 묶고, 독립
allocation/fence/반환→실제 GPU/LWS/관측·기존 비영 정산/다중노드→동일 설치P2→P3/RC와
최종 전체 회귀로 이어간다. 완료 공급/단독 CPU 관측을 다시 독립 gate로 반복하지 않는다.
Unknown SQL/timeout/별칭·quota 우회·중복 회계기·선택 확대 없이 첫 배포판을 완결한다.
