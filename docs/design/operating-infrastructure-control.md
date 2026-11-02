# 실제 원래 관리 owner와 인프라 검사 연결·오류 후 Owned 복구

2026-11-02 · 기반 `25178e06` · v0.829 후속 / schema066.
[검증](../evidence/operating-infrastructure-control-2026-11-02.json) ·
[직전 현재 packet 수용](operating-current-native-packet.md).

## 실제로 연결한 범위

직전 준비 프레임과 별도로, 실제 관리 daemon이 만든 원래 owner에 인프라 검사 전체가
연결되는지를 검증했다. 기존 설치의 `OriginalGPUHostRuntime.start`가 parent/creator/
containerd와 진짜 `OriginalDaemonCreator`를 만들고, 같은 프로세스의
`OriginalGPUInfrastructure`가 그 owner·원래 PID1 stream·프로세스/cgroup 핸들·
Kubernetes Pod/container/DaemonSet 신원에 결합했다. 과거 Ready나 일치하는 PID로
owner를 재구성하지 않았다. 두 설치 모듈의 실제 파일 SHA를 실행 전 현재 소스와 대조했다.

같은 개발 전용 workstation1/Spark933/5dc8 prefix에서 각 두 개의 새 수명을 실행했다.
각 인프라3개·Ready/current4·원래 daemon exit0과 parent JobRemoved(done)4를 확인했다.
세 정상 시험 runner는 닫힌 인프라의 current 거절·닫힌 신원 유지와 그 상태에서의
원래 daemon 정상 정리를 확인했다. 두 번째 Spark는 같은 닫힌 owner에 새 인프라 객체를
결합하려는 요청도 실제 거절했다. 현재성 실패를 허가로 바꾸거나 기존 서비스를 중지하지 않았다.

이는 기존 설치 API의 운영자 시험 조합이다. 설치된 사용자 CLI 전체의 바이트 동일 실행이나
P2 사용자 여정 수용이라고 표시하지 않는다. 읽기에는 기존 운영자 bootstrap 자격을 사용했다.
실행 계정의 최소 GET/전체 사전 권한 수용은 직전 자료이며 새 상위 권한을 만들지 않았다.
public 제품/script/TEST·SQL·설치·source 등록 변경0이다.

## 정상 종료와 실제 오류를 구분

시험 runner는 **exit0 세 건/exit1 한 건**이다. 원래 daemon 네 건 모두 exit0과
서명된 S1 종료 이력이 있다. 네 건 모두 정상 runner 성공이라고 보고하지 않는다.

초기 파이프가 닫힌 개발 호스트 controller는 create/launch 전 원래 pidfd로 종료했다.
첫 W1 실제 조합은 새 Memory leaf명을 원래 writer가 거절해 S1/daemon 전에 종료했다.
다음 조합은 private JSON import 위치 오류로 빈 S1 header만 남기고 종료했다.
두 건은 자기 자격3파일씩과 임시2UID씩을 정리했다. 원래 writer 허용 목록을 넓히지 않고
공개 선언을 메모리로 전달·정확한 기존 API import로 보정했다. 빈 S1/실패 원문은 보존했다.

두 번째 W1에서는 owner/인프라 Ready/current 뒤 늦은 시험 전역 변수가 없는 전달 코드가
확인됐고 runner exit1을 관찰했다. 실제 전달 공개 코드의 SHA는 보존한 재구성 코드와 일치한다.
종료 변수 누락은 코드상 결함이지만 해당 runner stderr 원문은 회수하지 못했다.
그 exception event를 직접 관측했다거나 정상 close 증거가 있다고 주장하지 않는다.
실제 근거는 원래 S1의 daemon stop/exited0·시험 runner exit1과 뒤이은 공식 복구다.

같은 원래 임시 Pod에서 현재 S1·원래 프로세스 종료·member 이력0을 확인했다.
bootstrap token/CA를 먼저 제거한 뒤 기존 공식 `--stop-node-parent-host`가 원래 S1의
빈 parent만 정리해 JobRemoved(done)을 반환했다. 새 owner/재발행/현재 생성 권한이나
fresh 인프라 검사를 정리 조건으로 추가하지 않았다. 나머지 자기 파일과 원래2UID를 정리했다.
이는 CPU metadata 오류 후 Owned 정리이며 GPU 반환·정산 복구가 아니다.

## 독립 검증·시험·보존

각 수명 종료/UID 정리 뒤 별도 기존 RO helper에서 원래 S1, 실제 프로세스/단위 종료,
이전 및 이번 로그 inode/SHA 보존·Memory mount/자격 부재·기존 kubelet route·빈 native root를
대조했다. 로그는 노드당 기존2+이번2개로 보존했다. daemon 생성 수명8UID와 daemon 전 실패4UID,
총12개의 임시 Pod/NetworkPolicy를 원래 UID/RV로 정리했고 system quota 사용0이다.
같은 설치의 다음 creator는 실제로 별개 신원이며 이전 핸들이나 S1 attempt를 재사용하지 않았다.

관련8전체파일 **629수집/629실행/629통과·신규0**, 별도 collect-only629/실행0,
실패/오류/skip/중복/잔여 임시PG0·경고2·source15 SHA/동일 test ID를 확인했다.
기존 원래 bootstrap/환경/host/daemon/parent 정리/인프라의 실패·교체·응답 유실/no resend,
동시 읽기·worker 재시작 계약을 포함한다. PID1/GPU 합성 응답은 실제 권위가 아니다.
로컬 PG는 새 `/tmp` fixture만 사용했다. 제품 소스 변경0이므로 이번 Ruff/mypy 재실행0,
현재 프로젝트 전체 수집/전수0이며 과거380/375를 합산하지 않는다.

최종 audit189 참조·직전 audit142 SHA 연결, 공식 CLI GET4·source4 현재revision3/
옛 자격401×4·원래92파일 SHA를 유지했다. Unknown6/활성 예약·보류180/청구0·각 quota GPU2,
제품 API/DB/PVC·중지 worker/gateway0·가드2/지정 GET4와 원문을 보존한다.
SQL001..066·uv.lock·원본11/동결45·보존35DB·중앙/노드933/5dc8 변경0이다.

## 다음 구현·시험과 아직 없는 증거

P1-O3/R2의 **원래 native/전향적 물리 제어 인계**와 실제 실패·경쟁·재시작이 다음이다.
끝난 관리 owner/인프라 연결·packet/설치/FIRST/source CAS/중앙 정렬은 반복하지 않는다.
이번에는 GPU/BPF/NRI·사용자 member/admission·물리 allocation/fence/반환·비영 정산0이다.
새 metadata owner나 종료·API404·관측 누락을 독립 물리 권위로 승격하지 않는다.

유효한 현재 사용자 범위·권한·정상 예산/quota와 적격 제어 증거에서 같은 개발 GPU의
실제 LWS/NRI/raw/archive/headACK·재전송·독립 allocation/반환 심사·기존 중앙 usage/release/
원장/Credit 비영 정산·다중노드를 수용한다. 이후 동일 설치의 P2 공식 API/CLI/worker 여정과
P3 배포/장애/복구/RC 전수가 남았다. 옛 Unknown의 자료 없는 강제 해제·timeout/SQL·
새 DB/물리 별칭/quota 우회·추가 GPU 필수 요구·reset·반복 승인·선택 기능 확대 없이
전체 목표를 유지한다. 첫 배포판은 아직 미완료다.
