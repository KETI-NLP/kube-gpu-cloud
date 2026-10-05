# v0.341 — CPU 최초 OS 효과의 원래 kernel 신원 보유·기록

2026-10-06 KST, 기준 `831daa2` / DB schema062.
[검증](../evidence/runtime-sandbox-kernel-capture-v0341-2026-10-06.json)을 함께 확인한다.

## 최초 설치 연결

v0.340의 같은 원장/kernel custody/gate를 실제 최초 CPU OS installer 순서에 연결했다. 새 CPU production
OS install은 opt-out 없이 `Dispatch`에 닫힌 `kernel_identity_profile`을 기록한다. 이미 존재하는 class의
`install()`이 원래 anchor/timer 설치·관측·현재 권한·서명 이력을 한 creator lease 아래 처리한다. 같은 first
authorizer의 기존 anchor→timer 호출이 이 경로를 사용하므로 별도 수동 driver/retainer가 필요하지 않다.
이 연결을 concrete CPU native permission/독립 집행의 실제 수용 완료로 표시하지 않는다.

anchor 명령의 원래 unit invocation을 기존 `Observation`으로 보존한 뒤 현재 권한/원래 source를 재검사한다.
그 **첫 효과의 readback**에서만 `SandboxDeadlineAnchorCustody.capture()`가 MainPID·boot·원래 정확한 cgroup/
ELF·kernel incarnation을 읽고 pidfd/cgroup2 handle을 보유한다. 같은 observation invocation과 kernel 값을
앞뒤로 대조한다. capture는 native 권한을 만들지 않고 restore/Known retry에서는 호출하지 않는다.
timer가 아직 없으므로 `SandboxAnchorSnapshot`은 timer 필드/가짜 invocation 없이 anchor의 닫힌 원문만
표현한다. 기존 signed journal의 `SandboxDeadlineAnchor` 기록 뒤에만 anchor 성공 `Receipt`를 허용한다.

timer 설치는 먼저 그 서명된 원래 anchor snapshot을 대조한다. 같은 프로세스에서는 원래 held object를
재사용하고, 재시작에서는 **그 원래 기록**으로만 incarnation을 다시 검증한다. 관측되지 않은 신원을 새
MainPID 조회로 채우거나 capture를 재실행하지 않는다. 그 뒤 같은 timer의 첫 `Observation` invocation을
원래 anchor와 묶는다. `SandboxDeadlineKernelCustody.from_anchor()`는 성공 검사 뒤 **같은** pidfd/cgroup
handle을 이전한다. 재발급/새 pidfd_open·inode 채택 없이 full custody로 넘기고 원래 holder는 비운다.
기존 `SandboxDeadlineKernel` 기록·현재 kernel/OS metadata/auth 검사가 완료돼야 timer 성공 receipt를 쓴다.
현재 process의 authority가 양쪽 custody 수명을 소유하며 실패/종료 때 held FD를 닫는다.

## 계약·실패·복구 경계

기존 signed replay는 optional intent marker가 있으면 anchor/kernel 원문을 성공 receipt의 필수 조건으로
검증한다. scope/boot/plan/원래 unit invocation/record ID·단일 observation·순서를 닫힌 계약으로 대조한다.
full kernel 원문은 앞서 보존한 원래 anchor 원문과 정확히 같아야 한다. timer intent가 anchor와 다른 profile로
내려갈 수 없으며 기록 없는 성공 receipt와 사후 소급 신원 보완을 거절한다. SQLite 원자 append·불변 sequence/
hash/signature/기존 key를 유지한다. 새 원장 엔진/회계기/SQL migration/중앙 상태 권위를 만들지 않는다.

기존 GPU/legacy raw는 rewrite하지 않고 기존 replay shape/hash를 유지한다. 새 CPU 설치는 항상 marker/
capture를 사용한다. 이전 프로파일의 unfinished anchor에는 새 timer를 조회·보완해 붙이지 않으며, 원래
관측 invocation의 Owned 정리 경로는 유지한다. 완료한 legacy 원장의 독립 native 권한 검사는 완화하지 않는다.
v0.340 manual-snapshot 시험은 명시적인 **과거 unit history fixture**를 주입해 기존 복구 계약을 검사하도록
분리했다. 제품에 legacy opt-out이나 양성 기본값을 추가하지 않는다.

Dispatch/Observation/anchor 또는 kernel 원문/Receipt 전후 publication 유실은 이미 쓴 원문과 실제 unit
관측을 보존하고 Unresolved를 유지한다. 같은 role retry는 원래 Known을 읽거나 Unresolved로 거절하며
명령/capture를 다시 하지 않는다. source/NewAdmission을 잃어도 현재 Owned 권한과 **원래** 관측 unit
invocation이 있는 정리는 가능하다. 신원 없음·404·PID exit·unit 종료·timeout은 물리 반환/fence/Unknown/
Credit/호출 slot 해제가 아니다. kernel 기록/성공 unit receipt에서 독립 deadline bit를 만들지 않는다.

`CurrentSandboxRuntime`의 현재 native permission/ownership/source/independent deadline/clock/fence와
중앙 AND mask는 그대로다. kernel·source ACK·원장 서명만으로 GPU allocation 또는 실제 CPU 실행 권한을
공급하지 않는다. 모든 새 kernel readback의 allocation/독립 집행/물리 반환/정산 ceiling은 false다.

## 검증 수준

고정 source9·관련11파일/3개 비중복 shard와 전체369파일 **9,037 수집만**을 구분한다. 실제 최종 수집/실행/
통과·terminal/JUnit/log/source hash·static/fresh offline/보호/같은 actual fixture host 종료는 검증을 따른다.
초기 `/tmp/gp341.WD4CP8AM` focused55는 통과했고 새 focused14는10통과/실패4였다. TEST가 기존
`stop_deadline`을 `stop_deadline_unit`으로 잘못 호출한 것이 원인이다. 제품 경계 변경 없이 TEST 호출만 고친
focused4는4통과다. 초기 원문은 보존하며 경합 확인 보강 전 진단/보완 결과를 최종 합계에 더하지 않는다.

local API/현재 auth/새 `/tmp` PG·원래 caller/pidfd/Go/approved ELF·기존 signed journal은 로컬 실제 코드다.
기존 kernel46의 실제 cgroup2 root read-only/pidfd 검사를 함께 실행하지만 **CPU unit/anchor 전체 capture 양성
조립은 명시 fixture**다. TEST projection·fake handle·busctl/OS/native rights/Pod/TLS를 실제 설치 권위로
올리지 않는다. 기존 source first-authorizer 시험도 같은 installer를 통해 automatic capture/원래 이력을 검사한다.
원래 history/핸들 이전·32경쟁 한 capture/한 효과·중복 Known·anchor→timer 사이 재시작·원래 PID/inode 교체/
종료·원문 publication 전후 유실·current auth 철회·누락된 원문으로 성공 receipt 작성 거절·Owned stop을 검사한다.
최종 관련 수집/실행/통과는 **442/442/442**, 실패/오류/건너뜀0·332/64/46 모두 terminal exit0다.
새14는 합계에 포함한다. Ruff/format9/mypy5·fresh offline wheel7/dependency31/console27·wheel-only
10module/572payload+anchor contract4module·보호/문서를 확인했다. 같은 actual fixture host(PID1 systemd)의
이번 pytest/새 /tmp PG/native 잔여0·무관한 pytest 관측1/변경0이다. 전체9,037건은 실행 성공이 아닌 수집만이다.

실제 host systemd unit/cgroup·cluster/node/GPU/Secret/managed DB 변경0·보존35DB 기동/migrate0다.
SQL001..062/uv.lock·원본11·동결45·역사 raw·native Go/manifests를 보존한다. 개발 host kernel 시험을 실제
pilot/지원 GPU/독립 OS 집행/배포 RC 수용으로 표시하지 않는다. 자연 Begin/Finish 원인도 해결한 것으로 소급하지 않는다.

## 다음 필수 개발·실제 수용

다음 P1-O3는 원래 caller/daemon receipt/CID·native State와 CPU permission/ownership/source의 concrete
reader 조립이다. State 조회와 guard current 재귀를 분리하고 이번 automatic original kernel custody를 실제
독립 OS 집행과 함께 검증한다. 별도 원장/임의 긍정 bit 없이 현재 권한·실패/철회/경쟁/재시작/Owned 정리를
검사한다. 실제 client lifetime/원래 manager 복구/자연 Begin·Finish 진단/RC 반복 부하는 필수다.

actual GPU allocation/effect/result/Open·사용자 LWS 비영 정산·다중 노드/진척·ETA/중지/drain → 같은
offline P2 공식 API/CLI/worker 여정 → P3 실제 장애/upgrade/backup/restore/RPO/RTO·고정 전체 RC를 이어간다.
첫 팀 배포판은 미완료다. 실제 OS 작업 전 현재 host/cluster·권한·unit/cgroup·민감 목적지 변경분을 승인 범위와
대조하며, 이미 승인한 동일 범위의 작업이나 완료한 최초 kernel capture 연결은 반복하지 않는다.
