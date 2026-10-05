# v0.346 — 원래 controller와 실행 worker의 view 연결

2026-10-06 KST, 기준 `e893e8a`, DB schema062.
[상태](status.md), [남은 작업](../handoff/sol-development/04-remaining-work.md),
[검증](../evidence/runtime-original-worker-view-v0346-2026-10-06.json)을 함께 본다.

## 계약과 구현

최초 CPU factory는 실제 invoking thread의 mount namespace가 인증한 원래 shim의 view인지 검사한다.
반면 설치된 current reader와 PID1 transport는 controller main thread의 view만 허용했다. 두 원래 view가
다른 설치에서는 이 두 조건을 동시에 만족할 수 없었다. v0.345의 실제 helper/PID1 view 차이와 구분한다.
이번 worker/controller 차이는 실행 경로의 계약 대조와 로컬 fixture로 검증하며 새 실제 node 관측을 주장하지 않는다.

`InstalledSandboxCurrent(..., original_shim=original)`은 명시적인 installer 입력이다. 최초 incoming caller에서
값을 채우거나 현재 namespace를 재채택하지 않는다. 같은 boot/PID/user namespace를 요구하고 원래 controller
전체 kernel incarnation과 실제 Root thread UID/GID·capability·native ELF/root/bundle pin은 그대로 대조한다.
별도 worker mount view는 이 미리 지정한 full shim identity의 view에 한해서만 허용한다.
기존 reader는 입력을 생략하면 controller-only rule을 그대로 유지한다.

최초 factory는 기존 held caller 인증·원래 mounted view 검사 뒤, OS 연결 전에 preapproved shim과 정확히
대조한다. `PrivateSystemdManager`에 같은 controller/worker 입력을 넘기고 동일 Root PID1 stream·peer pidfd·
library ELF·closed unit/property query를 유지한다. 승인된 두 view 사이여도 한 OS 응답/부재 응답이나 current
source/OS I/O 전후 view가 달라지면 거절한다. 새 소켓 재접속·namespace 진입·host mount 변경은 없다.

기존 bootstrap은 이미 원래 full `original_shim`을 서명한다. 별도 view를 쓰는 descriptor에만
`worker_sha256` 참조를 추가해 이 같은 신원에 결합한다. 두 번째 신원 원장·key·회계기를 만들지 않는다.
load는 닫힌 shape와 참조 일치를 검사하고 restore는 원래 descriptor와 installer 입력을 OS 연결 전에 비교한다.
생략/교체/새 PID·start/boot·namespace 재채택은 거절한다. legacy descriptor는 새 필드를 요구하지 않는다.

Known/Owned는 이미 끝난 shim/user PID·새 source·armed timer를 다시 NewAdmission 조건으로 요구하지 않는다.
원래 controller view의 현재 권한·소유권으로 기존 이력과 정리를 재사용하며 원래 Unresolved는 보존한다.
현재 중앙 AND·creator lease·CAS/멱등성·usage/release·원장·Credit·Unknown 경계는 변경하지 않는다.

## 검증과 수용 경계

새 시험은 서로 다른 view의 최초 CPU 준비·기한 설치·Create/Start·같은 서명 복구·controller Owned 정리,
사전 신원 불일치·복구 입력 생략/교체·동일 연결·view/peer 손실·부재 응답 중 교체를 포함한다.
actual local kernel caller/pidfd·Unix/OS codec·API/새 `/tmp` PG·ELF·서명 journal과 TEST Root/capability/
PID1/unit/native 권한 양성을 구분한다. 실제 rootful runc/pause·독립 OS 집행·GPU/pilot 수용이 아니다.

source6·관련15파일/4개 비중복 shard·전체372파일의 collection과 실제 최종 terminal/JUnit/hash,
static·fresh offline install·wheel-only·보호/문서·같은 fixture host 종료 결과는 검증 JSON을 따른다.
초기 집중 시험의 TEST 예외 이름2와 hook 위치1, 이전 해당 파일 전체 실행의 closed TEST DB 검사2와
미연결 gate hook1 오류는 보존하고 해당 결과를 최종 합계에서 제외한다. 제품4는 처음 고정한 뒤 그대로다.
TEST-only 보완 파일52건을 전체 재실행하며, 나머지629는 제품/해당 시험 source hash와 원래 terminal/JUnit/
log를 대조해 사용한다. 서로 다른 전체 TEST snapshot을 하나의 동일 snapshot으로 표시하지 않는다.
원래 시험이 terminal에 도달한 뒤에만 TEST를 보완했고 최종 source live 시험 중 편집/중복 재시작은 없다.
클러스터 접촉/host unit/cgroup·namespace 진입·node/helper/권한·Secret/managed DB/GPU 효과는 없다.
보존35DB는 시작/migrate하지 않고 SQL001..062/lock·원본11·동결45/native43·역사 raw를 보존한다.

최종 관련681/681/681·실패/오류/건너뜀0·원래96/226/307과 보완52 terminal exit0다. 제품4/해당 시험
source hash를 대조하며 초기 해당 파일50/집중5는 중복 합산하지 않는다. 전체372파일9,224는 수집만이다.
static6/4·fresh offline7wheel/31dependency/27console·wheel-only576payload/계약4module·보호/문서와 같은
fixture host의 이번 pytest/새 /tmp PG/native 잔여0·무관한 pytest 관측1/변경0을 확인했다.

## 다음 필수 작업

P1-O3의 원래 source/control lifetime을 실제 sole creator/installer와 조립한다. metadata RLock나 callable
lease를 ordinary CRI 경쟁·writer·철회를 포괄하는 실제 sole creator 권위로 간주하지 않는다. 실제 CPU
native/armed absolute OS·client/agent 단절·원래 manager 재개·자연 Begin/Finish·경쟁/부하 수용은 남아 있다.
이번 view 계약은 namespace 진입 구현이나 whole-manager crash 복구를 대신하지 않는다.
다음 actual GPU allocation/fence/Open·사용자 LWS 비영 중앙 정산·멀티노드/진척·ETA/중지/drain → 같은
offline P2 공식 API/CLI/worker → P3 actual 장애/upgrade/backup/restore/RPO/RTO·고정 전체 RC다.
첫 팀 배포판은 미완료다. 동일 범위의 승인은 반복하지 않는다.
