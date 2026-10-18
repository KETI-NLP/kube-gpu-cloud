# Free TX/RX 진단 세션의 fork 소유권과 재시작 경계

2026-10-19 KST·v0.745·schema062·기준 `d8f61bb`. **P1-O3/R2**의 기존 Free-copy 분석기 재시작 결함 보정이다. [검증 기록](../evidence/gsp-free-session-process-owner-2026-10-19.json)을 따른다. 이 모듈은 offline 진단이며 qualified collector·물리 반환·fence·정산 backend가 아니다. 새 observer/회계기/키/source/epoch/table·host 권한을 만들지 않는다.

## 발견·재현과 최소 변경

`FreeCopySession`은 in-process CAS와 mutex를 사용하지만 PID를 고정하지 않았다. fork된 자식에서 같은 세션의 `state/observe/finish`를 호출하면, 잠금이 비어 있을 때 부모의 미완료 TX를 이어받아 RX를 matched-copies로 만들거나 자체 GAP/상태를 반환했다. 다른 thread가 잠금을 소유한 상태에서 fork하면 자식이 상속된 mutex에서 멈췄다. 기존 원래 S1/observer의 소유권 검사가 이 독립 메모리 세션에도 적용된다고 가정하지 않았다.

실제 로컬 fork6사례로 수정 전에 **6실패**를 재현했다. 그중3개는 잘못된 상속 상태/응답 수용,3개는 bounded pipe 관측 중 상속 잠금 대기였다. TEST가 만든 자기 자식만 정리했으며 원래 제품 프로세스/host actor를 종료하지 않았다. packet/신원/current callback은 합성이므로 실제 사용자 source/커널 수용 증거가 아니다.

원래 생성 PID만 고정하고 `state/observe/finish`에서 **잠금 진입 전** 검사한다. 같은 프로세스의 worker thread는 기존 mutex/CAS를 그대로 공유한다. 현재성 callback 전후에도 PID를 검사해 callback 안에서 fork된 자식이 이미 진행 중인 observe를 계속하지 못하게 했다. foreign 자식의 예외 처리도 GAP·last event·revision을 바꾸지 않고 닫힌 `DiagnosticError: session-owner`로 거절한다. parent는 원래 동일 상태/TX를 유지하고 정상 RX를 처리한다.

자식의 **새** 세션은 만들 수 있지만 이전 TX를 사후 채택하지 않는다. 새 세션에 RX만 주면 기존 `order`→GAP이다. 잠금 재초기화·TX 복구/채택·PID/TID나 source 재결속·새 source/epoch·자동 resync는 없다. immutable `Binding/Copy/FreeRecord/State`, checksum/ABI decoder·frame shape·in-process CAS·정확 재전송·callback error redaction·비권위 flags와 wire schema는 불변이다.

## 검증 범위

신규8건은 실제 fork의 state/observe/finish×locked/unlocked6건과 현재성 callback의 decode 전/후 fork2건이다. 각 child는 callback/상속 상태 변경 없이 즉시 거절되고 fresh child RX는 GAP이며 parent는 계속 matched-copies를 얻는지 확인한다. callback fork는 소유권 검사 이후에 프로세스가 바뀌는 경로까지 확인하지만 임의 signal/namespace 재구성 전부를 보장하는 시험으로 확대하지 않는다.

기존 정상 thread 경쟁·즉시 재전송/stale CAS·응답 유실 재생·순서/sequence/해시/CC/frame·scope 철회/reader 실패·재시작/GAP을 회귀한다. kernel/cgroup/센서·GPU packet은 TEST다. 서명/S1/SQLite/API가 필요한 기존 회귀는 실제 로컬 crypto와 **새 `/tmp` PostgreSQL**만 사용한다. 보존35DB·클러스터·실제 자격은 접근하지 않는다.

## 최종 회귀와 대조

최종 **관련9파일570수집/실행/통과·신규8 포함·실패/오류/skip0·warning19**다. 고정 source1749의98955는e4d30c actual exit0·관련9명령과 수집/Ruff/format/mypy/design/diff6명령 모두0이다. 전체 **702파일22371수집만·최신 전수 실행0**이며 red6실패/집중green141·과거 통과는 가산하지 않는다.

audit189e49 exit0: raw62/JUnit 고유 ID/source1749 전후SHA·이전1747불변/생산1보정/TEST1신규·보존45/원본11/SQL001..062/uv.lock을 대조했다. 동일 PID의 valid/순서/재전송/stale/finish36조건이 old/new에서 같고 FreeCopySession 외 선언 AST가 같다. 이전 실제 ARM의5개 고정 template SHA/명령 수도 동일하므로 재로드하지 않았다.36조건은 CPU 대조이지 실제 fork/ARM 실행 수에 더하지 않는다. audit SHA는 `eb046f0480d266274da063f09bae2806b2c63c6fa11e63b9a9154375143cfb27`다.

이번 실제 cluster/host/helper/추가 hook/GPU/DB35/제품 source/Unknown/정산 조회·변경0이다. 이전 제품718/Unknown180/source196/oldGap 기록을 새 재검증/해제로 표시하지 않는다. 생산 payload가 바뀐 만큼 backend/source가 안정화되면 새 설치물 수용이 필요하며 현재 제품을 최신 source로 재명명하지 않는다.

## 미완료 조건·다음 개발과 시험

추가 os_mem_copy2global hook/328byte map/최대8FD·112byte/control RUN 범위는 이전 턴에 제시했으며 새 답변을 가정하지 않았다. 실제 부착 직전 원래 source/S1/module/현재 권한·helper UID/boot/workload를 다시 확인해야 한다. full pt_regs/x19/LR·CPU/worker/link/miss/철회·FD 정리·기존 raw/headACK/archive의 실제 적격화가 남는다. offline session의 fork 거절을 그 수용으로 바꾸지 않는다.

현재 지원 driver ALL/독립 전체 inventory·원래 allocation/end/fence/host FD-VMA는 별도다. 부분 NVML/RM·복사·FD 정리만으로 반환을 추정하거나 Unknown/oldGap을 해제하지 않는다. 같은 사용자GPU/LWS·기존 중앙 비영 usage/release·원장/Credit·지원 다중노드→동일 설치P2 공식 offline/TLS/분리DB/API·CLI·worker/복구→고정P3/RC·안정 source 전수/달라진 payload/같은 설치 수용 순서를 유지한다. 완료 V6·OS·과거 전수 반복·선택 기능0·첫 배포판 미완료다.
