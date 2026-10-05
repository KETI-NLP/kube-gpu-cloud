# v0.342 — CPU native State·원래 process·현재 권한 연결

2026-10-06 KST, 기준 `45570b5` / DB schema062.
[검증](../evidence/runtime-sandbox-process-v0342-2026-10-06.json)을 함께 확인한다.

## 같은 최초·복구 경로

OS plan이 있는 새 CPU first factory는 handler를 만들기 전에 `SandboxNativeCurrentReader`를 붙인다.
기존 중앙 `CentralRuntimePermissions`의 안쪽에 구성하므로 중앙 AND/current operator/source/독립 native
deadline/fence 경계를 바꾸지 않는다. 서명된 원래 member/daemon receipt/CID/OCI/image/policy/custody의
target을 재사용한다. bootstrap 복구는 marked Create의 같은 reader를 복구하며 legacy raw/shape를 보존한다.
새 API/SQL/key/회계기·양성 native provider·자격은 만들지 않는다.

성공한 원래 `ScopedRunc` Create의 code-zero readback에서만 State를 조회한다. 같은 creator lease와
dispatch mutex 아래 exact CID/bundle·`created` PID·실제 kernel incarnation·정확한 child cgroup2 inode를
대조하고 pidfd/cgroup FD를 보유한다. 기존 signed journal의 필수 process marker → `SandboxProcess`
원문 → Create receipt 순서다. 실패한 native exit는 성공 process로 채택하지 않는다. 관측 callback은
원장을 쓰지 않으며, State의 최종 current 검사를 통과한 뒤 같은 Create 경로에서 원문을 기록한다.

Create 성공 뒤와 새 Start는 원래 서명 원문·현재 State PID·held pidfd·정확한 cgroup inode/path를 대조한다.
복구에서 새 State를 genesis로 capture하지 않는다. PID 재사용/boot/cgroup/namespace 변경·원문 유실은
신규 실행을 거절한다. runc init의 정상 exec/reparent와 immutable incarnation을 구분하며 관측을 실행 파일
승인으로 사용하지 않는다. OCI/image 승인과 독립 OS 집행은 기존 separate guard/provider의 책임이다.

## 순환·Known·Owned·실패

State의 현재 권한은 mandatory original privileged reader와 중앙 검사를 사용한다. 내부 State는 자신의
permission을 다시 State에서 구하지 않는다. thread-local bounded frame과 reader pin이 의도하지 않은
재귀/reader 교체를 거절한다. State I/O 뒤 원래 current 권한을 다시 읽고 원래 process를 대조한다.
State/서명/UID/cgroup/ACK는 source·독립 deadline·native permission·GPU allocation을 mint하지 않는다.

Known Create/Start replay와 Owned terminate/kill/delete는 live process나 NewAdmission/source를 요구하지
않는다. current permission/ownership·원래 target/custody/이력은 계속 필요하다. 원문/receipt 응답 유실은
원래 Unresolved를 보존한다. 다음 owner가 새 PID/새 genesis/새 claim을 채택하거나 Create를 재실행하지 않는다.
PID exit·stopped·404·cgroup 누락은 physical return/fence/정산이나 Unknown/Credit/slot 해제가 아니다.

## 검증 수준과 남은 필수 조건

고정 source10·관련17파일/5개 비중복 shard의 최종 수집/실행/통과는 **682/682/682**이며
실패/오류/건너뜀0다. core332/OS64/kernel46/State140/first100 모두 terminal exit0며 새28은 State에
포함한다. 전체370파일 **9,065건은 수집만**이다. 초기64/48/TEST 호출 이름 실패16과 보완28통과는
private 원문 보존·최종 합계 제외다. Ruff/format10/mypy7·offline7wheel/31dependency/27console·fresh
wheel-only10module/574payload와 process contract5module·보호/문서를 확인한다. 같은 actual fixture
host의 이번 pytest/새 /tmp PG/native 잔여0·무관한 pytest 관측1/변경0이다.

관련 실패/경쟁/재시작·실제 read-only kernel pidfd·fresh offline·보호·문서 결과는 연결된 검증 원문을 따른다.
전체 수집과 실제 실행/통과를 분리한다. positive CPU child/OS/권한/Pod/TLS는 TEST fixture이며 실제
pause/runc·OS 설치·독립 집행·pilot/GPU 수용을 주장하지 않는다. 보존35DB·actual host unit/cgroup/node/
GPU/Secret/managed DB 변경은 없다.

첫 팀 배포판은 미완료다. 다음 P1-O3는 mandatory native permission/ownership/독립 OS enforcement의
실제 producer를 이 same first/restore reader에 연결하고 실제 client lifetime·manager 복구·철회/부하·
자연 Begin/Finish 실패를 검증한다. actual GPU allocation/fence/Open·사용자 LWS 비영 정산·다중 노드
학습/추론/진척·ETA/중지/drain → 같은 offline P2 공식 API/CLI/worker 여정 → P3 실제 장애/upgrade/
backup/restore/RPO/RTO·고정 전체 RC는 그대로 필수다. 이 필수 dependency 완료를 전체 provider/GPU/배포
완료로 축소 해석하지 않으며, 같은 승인이나 완료한 최초 process 연결을 반복하지 않는다.
