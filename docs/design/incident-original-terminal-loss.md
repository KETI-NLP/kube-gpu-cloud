# 원래 종료 응답 유실: 기록과 제한된 실행 전 비취득 판정

2026-11-08 · 기반 `ff1440b0` · schema068 유지.
[최신 상태](status.md) · [검증](../evidence/incident-original-terminal-loss-2026-11-08.json) ·
[직전 실제 원복](route-interruption-control.md) · [기존 실행 전 검증](incident-pre-native-probe.md).
첫 배포판은 미완료다. 이번 증분은 로컬 제품 구현이며 실제 사고 종결·GPU 수용은 아니다.

## 실제 문제와 적용 경계

같은 cafe3acd/c9fd7a63에서 kubelet 재시작으로 원래 exec 연결이 끊겼다.
이번 읽기에서 Spark와 workstation1의 원래 UID/spec가 일치하는 holder는 둘 다
`Failed/DeadlineExceeded`였다. Spark holder의 새 exec는 실행 전에 거절됐다.
이 상태는 원래 프로세스/namespace/자격 정리나 kernel/cgroup 종료·GPU 반환 증거가 아니다.
사후에 비슷한 cgroup을 새로 잡아 원래 FD의 종료라고 주장하지 않는다.
새 prospective cgroup witness 실험은 적용할 수 없어 제품에 포함하지 않고 비공개 증거에 보존했다.

공식 CLI GET와 읽기 전용 DB 대조에서 같은 사고는 AwaitingFencing이고 중앙35테이블은 접수 뒤와 같다.
GPU예약2·Credit1,020μC Unknown, 영구 attempt retirement와 현재 node launch 격리는 유지한다.
이번 실제 host 쓰기/Pod 삭제·GPU 호출·source 회전·재공급·원자 결정은0이다.

## 종료를 꾸미지 않는 별도 계약

기존 `incident-pre-native-custody/v1`과 `OriginalTerminal`의 exit0/FD/namespace/자격 종료 조건은 유지한다.
새 `incident-original-terminal-loss-custody/v1`은 노드별로 실제 받은 기존 종료 기록 또는
`OriginalTerminalLost`를 명시한다. 유실 노드에는 terminal/terminal_exit_code/terminal SHA를 넣을 수 없다.
`transport_exit_code=0`도 단지 전송 관측이며 원래 종료값이 아니다.
원래 holder namespace/UID·Pod UID·containerd ID·cgroup과 원래 Ready/S1/template/header/head 해시를 보존한다.
이 참조 자체는 원문 검증·종료·재수용·회계 권한이 아니다.

새 보존 event `LostEvidenceOriginalTerminalLossRetained`는 기존 custody 조회와 contributor 심사 제외에 포함된다.
현재 권한·원래 요청/계획 SHA·CAS·멱등성·불변 event와 감사 transaction을 그대로 사용한다.
SQL migration·별도 회계기·새 계정/RBAC는 없다.

## 유실 전용 비취득 판정의 근거

기존 실행 제어의 FIRST 순서를 사용한다. `OriginalGPUHostInstaller.install`은
동일 S1의 HostIntent 내구 commit 후에만 `_start_gpu_host_unit`을 호출한다.
parent→creator→daemon과 native 실행도 이 순서 뒤에 있다.
HostIntent와 영구 launch retirement는 같은 SQLite `BEGIN IMMEDIATE` writer 잠금에서 직렬화된다.
FIRST가 먼저 있으면 retirement는 거절되며, retirement가 먼저 있으면 새 FIRST가 거절된다.

따라서 별도 유실 경로는 다음을 **모두** 요구한다.

- 실행 전 보존한 원래 Ready 전체와 원래 S1 전체 bytes가 불변 custody SHA/크기와 일치한다.
- 제한된 in-memory SQLite의 원래 scope/header와 ZERO head, 실행 event가 없는 완전한 원문을 검증한다.
  부분 로그·빈 조회 응답·새 store는 불가하며 HostIntent가 하나라도 있으면 이 경로는 불가하다.
- 원래 v4 `execution=None`, 준비 template·원래 node/boot/architecture·namespace·원래 root inode/pin과
  현재 비어 있는 같은 root를 함께 확인한다. 원래 Ready actor cgroup은 선언한 Pod UID/container ID와 결속한다.
  이 상관관계는 cgroup 종료나 GPU 권한이 아니다.
- 기존 공식 retirement와 원래 S1의 현재 read lease·immutable flag·쓰기 EPERM·내구 intent/result를 확인한다.
  참조나 서명 fixture로 실제 차단을 대신하지 않는다. 검사 생산자는 immutable 설정/해제를 하지 않는다.
- 현재 기존 release source의 권한/epoch/revision·계획/장치 입력을 재검사하고 별도 자기 context 4KiB
  생성·패턴 검사·free/destroy 결과를 내구 서명 journal에 보존한다. 새 계산은 과거 계산/반환의 증명이 아니다.
- 중앙 최종 소비자는 runtime pin/return/usage/settlement·원장/가격화/청구 행과 호출 slot이 없음을 검사한다.
  기존 실행 효과/slot 또는 유지보수 경로가 있으면 이 분기로 우회하지 않는다.

입력은 `incident-original-terminal-loss-probe/v1`, 네 번째 기록은
`OriginalTerminalLossNonAcquisitionQualified`, 원문 payload는
`incident-original-terminal-loss-non-acquisition-input/v1`이다.
기존 v1 종료 bytes를 생략해 통과시키지 않으며 다른 mode/kind/payload를 교차 사용하지 못한다.
같은 scope 해시·등록 key·서명 chain과 prefix가 네 번째 기록에 결속된다.
진짜 종료를 받은 다른 노드는 기존 v1을 그대로 사용하는 혼합 cohort를 지원한다.

## 재시작·공식 소비자와 회계

기존 pre-native source 위임/조회·agent `plan|run|status`·API/CLI 보존/심사/최종 결정 인터페이스를 사용한다.
유실 mode에서는 `--original-terminal`을 지정하지 않으며, 지정하면 거절한다.
기존 mode에서 네 번째 적격 기록을 만들려면 기존 양의 원래 종료 bytes가 계속 필요하다.

dispatch만 남은 2기록은 OutcomeUnknown이며 재실행하지 않는다.
3기록 뒤 적격 기록 commit/응답 유실은 현재 권한·원본/차단을 재검사해 metadata만 재개한다.
4기록 재생도 GPU를 다시 호출하지 않는다. 현재 권한/원본이 달라지면 멱등 자료가 있어도 새 효과는 거절한다.

별도 최종 cut은 `incident-original-terminal-loss-readmission-input-cut/v1`이며
`original_terminal_loss=true`, `original_terminal_verified=false`,
`pre_native_non_acquisition_verified=true`, `kernel_transition_verified=false`로 구별한다.
기존 독립 관리자·현재 신원/장치/source 재검사·CAS·멱등성·원자 quota/Credit·감사 경로만 사용한다.
contributor는 자기 사건을 심사할 수 없다. 감사 실패는 전체 rollback, 같은 key 재전송은 같은 결과다.
원래 Unknown/Gap·불변 이력/영구 retirement·물리 반환/정상 정산 false는 유지한다.
실제 사고에서 이 cut을 아직 생산·수용하거나 해당 보류를 해제하지 않았다.

## 다음 필수 개발·시험

관련14전체파일369수집/실행/통과·신규48·실패/오류/skip/중복0·경고2·790.40초,
Ruff/format12·mypy10을 확인했다. 새 `/tmp` PG는 종료했고 SQL68/lock/원본11/동결45/내구92와 보존35DB를 유지했다.
초기·중간 실행은 최종 수에 합산하지 않으며 전체 저장소 회귀는 아직이다. 세부 조건과 audit는 연결된 검증 자료를 따른다.

1. 검증된 변경의 offline 공급 후 **같은 c9fd 사고**에 공식 유실 custody→원래 S1 launch 차단/불변 봉인→
   기존 source 현재 자기 context 검증→별도 계정의 기존 원자 사고 결정을 적용한다.
   위 전제 중 하나라도 거절되면 상태를 꾸미지 않고 실제 원인을 처리한다.
2. kubelet 재시작과 독립된 installer 제어 수명/응답 보존을 로컬 실패·경쟁·재시작과 실제 GPU 없는 수명으로 수용한다.
3. 그 뒤 같은 실행의 정상 GPU·독립 원문/headACK·양의 종료/차단·비영 중앙 정산 P1→지원 P1→
   같은 설치 P2→비영 복원/RPO·RTO·고정RC/전체 회귀 P3다. 선택 기능·추가 driver/reset은 하지 않는다.
