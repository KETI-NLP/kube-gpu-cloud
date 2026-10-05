# v0.338 — CPU OS deadline·효과 없는 준비/실행 분리

2026-10-06 KST, 기준 `6d17748` / DB schema062.
[검증](../evidence/runtime-sandbox-deadline-install-v0338-2026-10-06.json)을 함께 확인한다.

## 구현한 필수 연결

v0.337의 CPU first factory는 claim 전에 independent deadline current를 요구했지만 기존 OS installer는
이미 있는 signed journal을 요구했다. 양성 fixture나 별도 원장으로 우회하지 않고, **원래 OS plan이 구성된
경로의 효과 없는 준비 custody만** 별도 검증한다. 현재 native permission/ownership·원래 source/boot·clock·
입장 시간·fence·caller/namespace·image/OCI·기존 중앙 권한은 계속 필수다. 여기서는 아직 설치되지 않은
deadline bit만 요구하지 않는다. 기존 native-only CPU 경로는 이전의 전체 admission 검사를 유지한다.
실제 Create/Start의 `validate_current(..., launch=True)`는 바꾸지 않았으며 native independent deadline
bit를 계속 필수로 요구한다. OS metadata나 중앙 응답에서 그 bit를 자동 생성하지 않는다.

기존 `DeadlinePlan`/`SystemdDeadlineReader`/`SystemdDeadlineInstaller`/`RuntimeDeadlineGate`/`OCIDeadline`을
allocation 없는 CPU execution target로 확장했다. CPU에는 production system manager만 허용한다.
service 이름은 원래 member/receipt/CID에서 먼저 할당해 OCI/spec/policy hash의 순환을 피한다. 전체 plan과
custody는 최종 target/spec/policy/anchor hash를 그대로 묶는다. GPU 이름·plan·기존 journal contract는 유지한다.

CPU `SandboxSpec`의 선택 `deadline_parent_group`은 정확한 `/system.slice/<원래 CPU service>`만 받는다.
실제 OCI는 그 아래 `/pause-<원래 CID>`여야 한다. 원래 배포자가 공급한 spec 바이트/hash를 검증하며 자동
rewrite·mount·image extraction을 하지 않는다. legacy `/gpu-platform/pause-<CID>`와 그 원래 policy hash/
record는 유지하지만 OS 구성 경로에 legacy cgroup을 끼워 넣을 수 없다. 숨은 기본 양성 provider도 없다.

trusted factory의 `deadline_anchor_sha256`은 원래 accepted preparation의 같은 typed central remote를 요구한다.
생성한 plan 또는 같은 plan의 명시 typed OS reader가 handler·native custody·기존 signed bootstrap에 함께
묶인다. approved `/usr/bin/sleep`을 claim 전 검증하고 factory 자체는 아직 OS/native 효과를 내지 않는다.
source deferred inputs는 같은 hash/정확한 원래 OCI를 보존한다. 원래 first authorizer는 준비 node/receipt를
먼저 보유한 뒤 같은 creator lease와 kernel caller를 재검사하면서 anchor→timer를 설치하고 native resolver로
진행한다. 설치 실패에도 manager의 원래 node/bootstrap/claim/history를 지우거나 genesis를 재시도하지 않는다.
bound CRI resolver의 NewAdmission은 `invoke()`보다 먼저 실행되므로 같은 installer의 성공 receipts에서 gate를
먼저 연결한다. 매번 원래 OS metadata와 native current를 다시 읽으며 중앙 권한이나 unit 성공에서 독립 bit를 만들지 않는다.

CPU authority는 retained CPU plan이 있을 때만 같은 UNIT operations를 허용한다. legacy CPU에 unit history/
GPU device/allocation provider를 덧붙이지 않는다. 중앙 CPU policy contract에 같은 OS operations를 추가했지만
현재 auth·NewAdmission/Owned·ceiling false·읽기 전용 회계 경계는 그대로다. source 갱신 I/O 뒤 permission/
ownership을 새로 읽는다. 성공한 원래 anchor/timer invocation receipts와 exact production readback이 없으면
새 Create/Start는 거절한다. 이 metadata gate 자체는 independent native authority·물리 반환/fence가 아니다.

bootstrap에는 같은 anchor/plan hash와 CPU policy·credential 없는 원래 central descriptor를 보존한다.
restore는 같은 original preparation/remote·signed plan/reader·같은 journal을 필수로 대조한다. 새 key/원장/
PID adoption·vanished NewAdmission 재입장은 없다. Known은 무재실행, Unresolved는 유지한다. 명시 recovery-only
Owned stop은 원래 관측된 invocation과 현재 권한을 요구하며 사라진 unit/프로세스를 반환 증거로 쓰지 않는다.

## 시험과 증거 수준

최종 source16·관련49파일/10개 비중복 shard와 전체365파일8,955 **수집만**을 구분한다.
실제 최종 수집/실행/통과·terminal/JUnit/log hash·static/fresh offline/보호/종료는 검증 자료를 따른다.
새 시험의 local API/auth/새 `/tmp` PG·kernel caller/pidfd·C ELF·원래 Go source/Connect·signed journal은
로컬 실제 코드이며 OS busctl/systemd/cgroup·native independent rights·Pod/TLS·TEST rootfs rename은 fixture다.
실제 host systemd unit/cgroup, runc/pause/GPU, 정산 또는 pilot/RC 수용으로 승격하지 않는다.

준비 중 다른 권한/입장 gate 유지·legacy hash/OCI 무변경·중앙 OS policy 무회계·32경쟁 한 효과·
Dispatch/Observation/Receipt 전후 유실·I/O 뒤 철회·boot/clock·원래 invocation/cgroup/timer/helper 교체·
Known/Unresolved 재시작·recovery-only Owned stop·source 첫 설치 순서/부분 유실을 검사한다.
초기 first3/2통과/실패1은 TEST 상수 참조, focused46/38통과/실패8은 TEST 원장 중복 소유6와 source helper
호출 인자2였다. focused2의 source 실패2는 TEST bundle/rootfs policy의 disposable tree rename 뒤 경로였고,
focused3/별도 위치 진단의 성공 경로 실패는 제품 bound CRI admission이 `invoke()`의 gate 연결보다 먼저인
순서 결함이었다. 같은 installer gate를 resolver 전 연결해 보완했다. focused4는 4실행/3통과/1실패이며,
TEST unit 교체가 이미 installer final readback에서 거절돼 Unresolved인 것을 bound 뒤 Known으로 기대한 오류다.
원문을 보존하며 모든 보완 진단과 이전 소스 통과를 최종 합계에 더하지 않는다.
첫 고정49파일 검증은 2,014실행/2,013통과/실패1이었다. 기존 source-launch의 early-exit Go Finish가
기대한 `finished-denied` 대신 `error`를 반환했고 native Create Known은 보존됐다. 초기27건/JUnit/log를
그대로 남긴 뒤 다른 세션 종료 후 같은 source로 전체27건을 별도 경로에서 단독 재검증한다.
재시험 통과만으로 이 Finish 경로의 경쟁/부하 원인이 해결됐다고 선언하지 않는다. 실제 RC에 필요한
원인·반복 부하·client lifetime 검증은 미완료 조건이며 기존 실패를 OS 연결의 성공 증거로 덮어쓰지 않는다.
focused5의4건은 통과했다. 다른 모든 세션 종료 후 같은 source의 launch27 재시험도27통과했다.
재검증 반영 관련 수집/실행/통과는2,014/2,014/2,014·실패/오류/건너뜀0·10shard exit0며 새 OS42는 관련135에
포함한다. 전체8,955건은 수집만이다. Ruff/format16/mypy14·fresh offline wheel7/dependency31/console27·
wheel-only10module/570payload+CPU OS8module·보호/문서 검증을 확인했다.
같은 실제 fixture host(PID1 systemd)의 이번 pytest/새 /tmp PG/native 잔여0·무관한 pytest 관측1/변경0이다.

종료 점검은 실제 fixture를 실행한 같은 escalated host에서 PID namespace/PID1을 확인한 뒤 한다.
ordinary isolated shell 점검을 host-wide 근거로 사용하거나 무관한 프로세스를 종료하지 않는다.
SQL001..062/uv.lock·원본11·동결45·역사 서명 원문·native Go/manifests를 보존한다.
actual pilot/host runtime/node/GPU/Secret/managed DB 변경과 보존35DB 기동/migrate는 없다.

## 다음 필수 개발·실제 수용

이 연결만으로 concrete native CPU current reader 또는 독립 OS 집행의 실제 수용이 완료된 것은 아니다.
다음은 **원래 CPU caller/daemon receipt/CID·native State·kernel cgroup/pidfd·원래 OS invocation과 독립 집행을
읽는 concrete native provider**를 중앙 mask/기존 authority에 연결하고 실패·철회·재시작을 검사하는 것이다.
실제 설치 전 실행 cluster/host와 개발 host, 승인한 대상/OS unit·cgroup 영향·권한을 현재 환경에 대조한다.
새 observer/권한/민감 목적지는 기존 승인과 변경분을 구분하며 동일 범위를 반복 승인받지 않는다.

실제 native reply/caller 수명·원래 manager 전체 복구·역사 Finish/enrollment 실패 RC 부하/지연 → actual GPU
allocation/effect/result/Open·사용자 LWS 비영 정산·다중 노드/진척·ETA/중지/drain → 같은 offline P2 공식
API/CLI/worker 여정 → P3 실제 장애/upgrade/backup/restore/RPO/RTO·고정 전체 RC는 여전히 필수다.
첫 팀 배포판은 미완료이며 완료한 CPU plan/준비·설치 원장 연결을 다시 설계만 반복하지 않는다.
