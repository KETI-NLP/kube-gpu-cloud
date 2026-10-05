# v0.349 — 서명된 CPU 원래 소유권의 정리 전용 복원

2026-10-06 KST, 기준 `4ddddb9`, DB schema062.
[상태](status.md), [남은 작업](../handoff/sol-development/04-remaining-work.md),
[검증](../evidence/runtime-sandbox-recovery-v0349-2026-10-06.json)을 함께 본다.

## 복구를 막던 의존성

원래 CPU store receipt의 digest만 남기고 원문을 보존하지 않으면 관리자 종료 뒤 같은 소유권을
복원할 수 없다. 기존 preparation 생성자는 중앙 NewAdmission/Pod/source 현재성을 다시 요구하며,
기존 installed reader는 이미 끝난 원래 controller PID를 요구한다. Owned 정리까지 새 실행 준비에
의존시키지 않되, 새 실행의 현재성 조건을 완화하거나 종료된 PID를 새 PID로 재채택하지 않는다.

기존 `runtime_bootstrap.retain`이 같은 key/domain/원자 게시 경로의 서명 body에
`sandbox_source_receipt`를 추가한다. 기존 accepted CPU 원문 bytes의 canonical 동일성, closed store
schema, Pod/namespace/runtime/CID 및 원래 target receipt digest를 대조한다. GPU body에는 허용하지
않는다. 과거 서명 원문을 수정하지 않으며 필드 없는 legacy load/원래 context는 호환된다.
원문 없는 legacy는 새 recovery context로 복원할 수 없다. 새 SQL/key/journal/회계는 없다.
호환 방향은 새 loader의 legacy 읽기다. 이전 strict loader는 새 필드가 있는 body를 거절할 수 있다.
롤백 때 원문을 trim/재서명하지 않고 해당 서명 자료를 읽는 기존 버전의 정리 도구를 보존한다.

## 원문과 실행 권위 분리

`recover_sandbox_preparation`은 기존 load의 signature/root/key/native custody/target 검증 뒤 동일한
`OriginalSandboxMemberPreparation`의 정리 전용 metadata를 만든다. 설치자가 기존 custody lease와
명시 remote를 제공해야 하며 서명된 central origin/kind/ref/peer policy를 바꿀 수 없다. source/Pod/
중앙 prepare HTTP는 호출하지 않는다. 이 metadata의 current/accept/refresh/NewAdmission은 항상
거절한다. 원문과 signature는 소유권 입력이지 현재 native/tenant/GPU 권한 자체가 아니다.

`InstalledSandboxCurrent`는 이 모드에서 설치자가 독립 승인한 명시 `recovery_controller`만 받는다.
실제 held kernel identity와 own PID, Root UID/GID, 동일 boot/PID·user namespace/승인 executable,
실제 현재 thread view 및 기존 native root/binary/private pin/capability 조건을 재검사한다. mount view는
명시 승인 입력으로 구분하되 namespace에 진입하지 않는다. 원래 signed installation/controller/shim
descriptor는 불변이며 새 controller를 그 원문에 덮어쓰지 않는다. 첫 요청/현재 PID 자동 발견은 없다.

기존 signed dispatch journal의 독점 claim/FS writer lock/CAS/현재 중앙 AND 및 원래 lease 안에서만
Known 결과 replay와 Owned 정리를 수행한다. recovery-only mode와 preparation/current composition을
재검사하며 모드·graph·controller 교체는 native I/O 전에 거절한다. create/start/anchor/timer의 새 실행은
금지한다. Unresolved intent는 재실행하지 않고 보존한다. 원래 source·사용자 process·timer가 없어도
Owned 정리는 검토할 수 있지만 현재 정리 권한 철회는 거절한다. GPU 물리 반환/Unknown·Credit·호출
slot 해제는 추론하지 않는다. 기존 usage/release·원장·Credit와 불변 감사 경로는 바꾸지 않는다.


최종 관련 수집/실행/통과 **682/682/682**·실패/오류/건너뜀0·85/178/256/163 모두 원래 terminal exit0다.
source6는 각 shard 동안 고정했고 모두 종료한 뒤 제품1파일의 blank line만 정리해 AST 동일을 확인했다.
TEST 변경0·최종 hash/실행 hash를 분리 보존했고 이후 변조/legacy 집중9도 통과(중복 합계 제외)했다.
Ruff/format6·mypy5·fresh offline7wheel/31dependency/27console·wheel-only578payload/복원 계약과 보호를
확인했다. 같은 fixture host의 이번 pytest/새 /tmp PG/native 잔여0·무관한 pytest 관측1/변경0다.
전체9,305는 최종 수집만이며 실제 Root/GPU/whole manager/전체 RC 수용은 아니다.

## 증거 수준과 다음 수용

신규 시험은 실제 local API/새 /tmp PostgreSQL, 서명/ELF/원문/기존 journal과 TEST Root/controller/
PID1/OS/native 양성을 구분한다. distinct subprocess에서 같은 원문을 source HTTP 없이 metadata로
복원하는 시험은 실제 프로세스지만 실제 Root native controller 재시작은 아니다. 원문 변조/legacy/
origin-kind 변경·중앙 철회·8개 복구 경쟁·Unknown 재시도 금지·모드/graph/controller 교체를 검사한다.
최종 terminal/JUnit/hash·전체 수집만·static/offline/보호 결과와 초기 TEST 실패는 검증 JSON을 따른다.
source/test가 live인 동안 편집하지 않으며 관측 timeout을 terminal/재시작으로 취급하지 않는다.

이번 실제 cluster/host unit·node/helper 권한/Secret/managed DB/GPU/회계 효과 및 보존35DB 기동/migrate는
없다. SQL001..062/uv.lock·원본11·동결45/native43·역사 raw를 보존한다. 실제 PID1 연결 없는 cold restore는
아직 fail-closed이며 임의 reconnect/새 OS engine을 추가하지 않는다. 전체 manager/sole creator/source
crash 복구·실제 CPU native/armed OS의 수용으로 올리지 않는다. v0.348 최초10초 관측 실패의 부하 원인은
미확정이며 실제 부하 수용은 남는다.

다음 P1-O3은 실제 sole creator/source-control 설치, 정상 CRI가 생성한 승인 OCI와 full installed CPU
first/복구 controller·native/absolute OS·client/agent 단절/whole manager crash·자연 Begin/Finish/철회/
경쟁/부하 검증이다. 이어 actual GPU allocation/fence/Open·같은 사용자 LWS 비영 중앙 정산·멀티노드/
진척·ETA/중지/drain → 같은 offline P2 공식 API/CLI/worker → P3 actual 장애/upgrade/backup/restore/
RPO/RTO·고정 전체 RC를 수용해야 한다. 첫 배포판 미완료이며 동일 승인 범위는 읽고 영향과 대조해
진행한다. 이 CPU 소유권 복원을 새로운 tenant/GPU allocation/fence 권위로 사용하지 않는다.
