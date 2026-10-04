# 사용자 실행의 OS 절대 기한과 native 확인

2026-10-04 KST, 기준 `27cdb75`, 개발 증분 v0.282다.
[검증 기록](../evidence/systemd-deadline-v0282-2026-10-04.json), [최신 상태](status.md),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.
기존 [native dispatch custody](runtime-dispatch-journal-v0281.md)에 붙일 OS 기한 계획과 typed D-Bus 확인을 구현했다.
개발 호스트에서 호출 프로그램 종료 뒤 CPU 자식까지 원래 기한에 종료되는 것을 수용했다.
**실제 node/container/GPU allocation·fence·물리 반환·사용자 정산의 수용은 아니다.**

## 원래 기한을 유지하는 계획

DeadlinePlan은 기존 RuntimeTarget과 원래 WorkloadBinding.deadline을 사용한다. target·generation·anchor SHA·
diagnostic 여부의 SHA로 guardian service, stop helper service, calendar timer의 고유 이름을 정한다.
원래 issued_at/start_before 안에서만 생성 argv를 제공하며 restart 시 새 기한을 계산하지 않는다.
임의 argv·shell·부모 비밀 환경·이름 교체를 받지 않는다. 생성·권한 부여·회계는 이 모듈이 수행하지 않는다.
실제 설치는 기존 내구 intent/receipt·current ownership·known identity 복구에 연결해야 한다.

guardian은 Type=exec, KillMode=control-group, SIGKILL, SendSIGKILL=yes, Restart=no이며 cgroup을 delegate한다.
anchor bytes·소유/실행 mode·SHA를 확인하고 env -i로 고정 명령을 렌더링한다. production anchor는 /usr/bin/sleep이며
diagnostic만 private CPU fixture ELF를 받는다. RuntimeMaxSec는 상대 fallback이지 원래 절대 기한의 증거가 아니다.
시작 오버헤드만큼 fallback 시각이 달라질 수 있다.

별도 OnCalendar timer가 원래 UTC deadline을 지정한다. AccuracySec=1us, RandomizedDelaySec=0, Persistent=yes이며
oneshot helper가 exact guardian을 stop한다. 이미 active인 service는 timer 발화만으로 restart되지 않으므로 helper를
분리했다. [systemd v255 timer 계약](https://raw.githubusercontent.com/systemd/systemd/v255/man/systemd.timer.xml)을 따른다.
guardian 시작과 timer 생성은 원자적이지 않다. 양쪽의 완전한 확인 전에는 사용자 launch를 허용하면 안 된다.
그 사이 호출자가 죽으면 중립 CPU anchor만 유한 RuntimeMaxSec로 남고 사용자 container는 아직 없어야 한다.

## native 확인과 권한의 구분

SystemdDeadlineReader는 고정 busctl 주소와 GetUnit/get-property만 사용한다. unique finite JSON·정확한 D-Bus
signature·signed i32·u32/u64·InvocationID 16byte·ExecStart/calendar 내부 row까지 coercion 없이 확인한다.
exact Id·InvocationID·node boot와 anchor SHA를 전후 검사한다. 전체 cgroup KillMode·SIGKILL·finite RuntimeMax·
Type/Delegate·고정 ExecStart, timer의 exact original next deadline/비주기 calendar·accuracy/wake, helper의
oneshot/no-restart/고정 명령/제한 시간을 확인한다. 교체된 unit·다른 boot·잘못된 type·기한 이후·원문 변경·읽기
실패는 고정 SystemdDeadlineRejected다. unit 부재를 물리 반환 또는 성공으로 변환하지 않는다.

diagnostic은 user manager/WakeSystem=no이며 production_OS_timer_metadata_current도 false다.
production 계획은 system manager/WakeSystem=yes를 요구하지만 metadata만으로 실제 집행을 증명하지 않는다.
독립 deadline·allocation·physical release·settlement flag는 항상 false다. production bool은 OS 설정의 현재 일치만
뜻하며 guard의 independent_deadline_current로 직접 변환하면 안 된다.

calendar는 잘못된 wall clock에 영향을 받고 WakeSystem은 실제 권한/hardware가 필요하다. AccuracySec=1us는
hard realtime 종료 보장이 아니다. suspend/clock fault·manager 장애·reboot와 실제 process 소유는 별도 수용이 필요하다.
[timer 계약](https://raw.githubusercontent.com/systemd/systemd/v255/man/systemd.timer.xml),
[전체 cgroup 종료 계약](https://raw.githubusercontent.com/systemd/systemd/v255/man/systemd.kill.xml),
[RuntimeMaxSec 계약](https://raw.githubusercontent.com/systemd/systemd/v255/man/systemd.service.xml)을 참고한다.
현재 pathname SHA와 ExecStart 일치가 이미 실행 중인 ELF inode/bytes의 동일성을 증명하지도 않는다.
OCI cgroupsPath·current process/exe identity·모든 generation을 실제 allocation에 연결하는 검증은 남는다.

## 실제 개발 호스트 CPU 시험

실제 host PID1/systemd255.4-1ubuntu8.17·cgroup v2·user1000 bus를 확인했다. sandbox의 PID1/bus 제한을 host 장애로
해석하지 않았다. 두 클러스터 노드의 환경을 개발 호스트 사실로 대체하지 않는다. 명시적 opt-in probe와 C fixture만
추가했으며 pytest 자동 실행은 unit을 만들지 않는다.

최종 source 시험은 고유 transient user unit3개와 CPU process2개만 만들었다. child는 setsid로 다른 process group에
있지만 같은 cgroup에 남는다. controller가 원래25초 deadline 전에 종료한 뒤 원래 PID의 pidfd2개에서 종료와 보유한
cgroup.events FD의 populated0을 확인했다. helper는 exit0/success이며 종료 timestamp는 deadline보다29,395us 늦었다.
pidfd 관측 지연26,724us는 단일 측정이지 SLA/실시간 상한이 아니다. known invocation만 stop하고 최종3개 unit의
LoadState=not-found를 확인했다. 이 부재 자체는 GPU 반환 증거가 아니다. owned Persistent timer stamp2개는 보존한다.
새 host daemon·기존 서비스/global config 변경은 없다. 선행 실제 CPU 시험1회는 최종 source 수에 합산하지 않는다.

신규70·최종11파일 수집/실행/통과480/480/480·62.94초·exit0·실패/오류/건너뜀0·경고2다.
전체6,563건은1.56초 수집만이며 전체 회귀/RC 수용이 아니다. 초기49통과/JSON 예외형3실패는 ProtocolError를 고정
DeadlineError로 변환하여 보정했다. 중간52통과도 합산하지 않는다. unit/boot·anchor 변경·기한/restart·주기 calendar·
중첩 type·helper/guardian 변조와 기존 guard/journal·32경쟁/Known/Unresolved·usage/release/outbox/relay/LWS를 회귀했다.
Ruff/format3·mypy1을 통과했다.

SQL/lock63·원본11·동결45·원래 capture receipt/journal·raw/key/outbox/Gap/Unknown을 보존했다.
cluster/node/config/socket·GPU·managed DB·원래 Secret/key·중앙 회계 변경0이다. 새 /tmp PostgreSQL fixture만 쓰고
보존35DB 기동/migrate0이다. package v0.263·actual image v0.259/schema062를 유지하며 agent 모듈1개는 미배포다.
private JUnit/수집 요약/최종 CPU 결과·보존 감사는 /tmp/gp282.RBsVwY에 보존한다.

## 다음 필수 구현과 시험

P1-O3의 다음은 기존 custody/head와 실제 allocation/source current reader 연결, CPU OCI Create/Start의 exact
cgroupsPath/process/exe 검증이다. launch 전 timer 확인을 같은 custody에 묶고 직접 우회·단절/restart·manager 장애·
원래 기한·모든 generation을 시험한다. user manager diagnostic을 production 집행기로 배포하지 않는다.
실제 node system manager/boot·anchor/runtime root/spec·handler 지속성/권한/config/reload/rollback 영향을 기존
격리 pilot 승인과 대조한다. 같은 승인 질문·완료한 읽기/ACK/설치를 반복하지 않는다.
이어 실제 GPU 전체 반환·LWS 현재성·같은 실행의 기존 중앙 비영 정산·지원 GPU 다중 노드·동일 설치 P2/P3·고정
source 전체 RC를 수용한다. 새 중앙 권위·회계기·SQL·선택 UI를 만들지 않는다. 첫 배포판은 미완료다.
