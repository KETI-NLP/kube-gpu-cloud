# 단회 kubelet SSH 시험 실패의 안전 진단

2026-11-12 · 기반7459dbd5 · [현재 상태](status.md) · [검증](../evidence/kubelet-ssh-failure-diagnostics-2026-11-12.json).

## 실제 실패와 확인한 범위

운영자의 기존 명령은 `RejectedOrUncertain` 한 줄로 끝났다. 기존 private output에는 check intent와
Spark launch intent/빈 stderr placeholder만 있고 Held/reply/terminal/failure 기록은 없다.
기존 프로그램이 예외의 단계·종류를 남기지 않아 **그 실행의 정확한 실패 원인은 소급 확정할 수 없다.**
비밀번호를 묻기 전처럼 보인다는 관측만으로 SSH 미기동·권한 부족·신호 미전달이나 물리 반환을 단정하지 않는다.
기록 부재를 종료/fence/정산 증거로 쓰지 않으며 소비한 output/attempt는 보존했다.

후속 진단은 원래 재시작 명령을 재생하지 않고 다음을 분리했다.

1. 같은 길이 argv의 로컬 `/usr/bin/true` exit0·고정 Python 코드의 로컬 compile 통과.
2. 기존 Spark 일반 SSH의 `/usr/bin/true`+무의미한 동길이 문자열 단1회 exit0·stderr0바이트.
3. 같은 sudo 경로에서 `/usr/bin/true`만 대상으로 stdin EOF를 보내 prompt와 예상 비밀번호 필요/exit1 확인.
   비밀번호·root wrapper·probe를 보내지 않았고 서비스/권한·GPU/DB 변경은 없다.
4. 실제 SSH를 TEST CPU child로 완전히 바꾼 같은 로컬 인증/control 경로 통과. 실제 비밀번호/원격 수용이 아니다.
5. 별도 새 pre-password 진단 attempt로 **같은 고정 명령**의 prompt→reader 도달을 확인했다.
   reader는 비밀번호를 반환하기 전에 의도적으로 중단했다. prompt41바이트·READY0바이트·SSH exit1이고
   실제 비밀번호/control 대상/재시작 frame 전송은0이다. root READY·실제 재시작 성공으로 표시하지 않는다.
6. 두 노드의 일반 SSH metadata를 다시 읽어 같은 boot·agent/containerd/kubelet PID/start·부모가 그대로임을 확인했다.
   이것도 과거 신호 전달 여부·물리 반환·정산 증명은 아니다.

현재 재현에서 SSH 인증·명령 길이 전달·sudo prompt는 정상이다. 원래 실행의 실패를 이 중 하나로
임의 귀속하거나 더 높은 kubeconfig/root SSH/NOPASSWD가 필요하다고 바꾸지 않는다.

## 구현한 보완

공식 `check_kubelet_ssh_survival`은 닫힌 phase/node·오류 분류/OS errno·원래 Popen 반환/관측한 종료값,
인증 checkpoint/prompt/READY·바이트 수/허용된 진단 태그만 출력한다. 예외 message/filename/argv·비밀번호·원문 stderr는 출력하지 않는다.
인증 경로의 실제 권한 재검사·prompt 단1회·READY 검증·timeout과 같은 handle 규칙은 바꾸지 않는다.

이미 생성한 private output이면 `failure.json`을 O_EXCL/fsync로 보존한다. output 생성 전 실패는
안전한 stdout만 남기며 기존 디렉터리/부분 기록을 채택·수리·덮어쓰지 않는다.
`failure_record_saved=false`는 추가 저장 실패나 생성 전 실패이지 원래 효과 부재 증거가 아니다.

`NotRequestedForThisNode`는 **현재 노드 단계에서** 재시작 frame 쓰기를 아직 시도하지 않았다는 로컬 흐름 정보다.
앞 노드의 시도/효과까지 부정하는 전역 상태가 아니다.
쓰기 시도부터는 `Uncertain`이며 늦은 응답/원문 없이 임의 성공·실패·반환을 확정하지 않는다.
둘 다 과거 실행·다른 프로세스·GPU 반환/할당·원장/Credit·Unknown 해제 권한이 아니다.

검증된 조건을 완화하거나 재시도/다른 자격 fallback을 추가하지 않았다. native/원장/회계/SQL·lock은 그대로다.
CPU 전체 CLI 시험으로 생성 전/생성 후·기동 전/인증·Held 수신/보존·command 쓰기 실패와 정상 종료/내구 검사,
부분 실패 후 같은 output 재실행 거절·불변 failure 이력·오류/인증 텍스트 비밀 비노출을 확인한다.

## 다음 실제 수용

최종 관련16전체파일 **617수집/617실행/617통과**·신규22부분집합·실패/오류/skip/중복0·경고2다.
pytest67.91초/runner68.80초·새 `/tmp` PG 종료/제거·Ruff/format3/mypy2와 보호자료·보존35DB 비기동을 확인했다.
집중70/검토 전617·직전595는 합산하지 않는다. 이전 audit58/원래 실패3파일·이번 audit53을 보존했다.

원래 소비한 명령은 다시 실행하지 않는다. 현재 metadata로 새 단회 plan/attempt/output을 준비했다.
공식 CLI와 순서는 [기존 수명 시험](kubelet-ssh-survival-probe.md) 그대로이고 private shortcut에는 매개변수만 있다.
Spark→workstation1 순차이며 원래 current/신원/단회 pidfd 신호·내구 응답/종료 검사를 모두 유지한다.
실패하면 이제 안전한 단계와 상태를 그대로 보존해 그 지점부터 분석한다. 자동 frame 재전송/전체 서비스 재시작은 없다.

실제 kubelet 독립 수명은 여전히 미수용이다. 이를 닫은 뒤 정상 P1 GPU/raw/headACK/end/fence/비영 정산,
같은 설치 P2 사용자 여정→P3 비영 복원/고정RC·최종 전체 회귀를 진행한다. 첫 배포판은 미완료다.
