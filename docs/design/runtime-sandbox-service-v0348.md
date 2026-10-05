# v0.348 — 원래 CPU source/control 서비스 수명 조립

2026-10-06 KST, 기준 `ea35cf9`, DB schema062.
[상태](status.md), [남은 작업](../handoff/sol-development/04-remaining-work.md),
[검증](../evidence/runtime-sandbox-service-v0348-2026-10-06.json)을 함께 본다.

## 필수 설치 조립

v0.347의 pre-CID typed installer → original Publish의 concrete reader 연결을 운영 수명 객체로 조립한다.
`OriginalSandboxService`는 기존 preparation/creation lease·factory·image/OCI/native policy·원래 controller/
creator/daemon kernel handle과 명시 layout을 모두 요구한다. 원래 creator PID/boot/namespace/UID/GID,
held daemon·현재 preparation을 대조하며 새로운 프로세스/namespace·authority/journal/key/accountant를
만들지 않는다. preparation의 중앙 current/기존 usage/release·원장/Credit 경로는 그대로다.

설치자가 소유한 private directory에서 native/launch/source/enroll 네 개의 fixed-name Unix seqpacket
listener를 같은 기존 lease 안에 만든다. 기존 inode가 있으면 bind가 원자 거절하며 unlink/rebind/adopt/
request-selected 경로가 없다. pin/own PID/immutable composition을 재검사한다. 부분 실패는 새 listener
FD만 닫으며 충돌 inode와 이미 생긴 파일을 보존한다. 부분 설치의 파일 정리는 독립 설치자 책임이며
새 객체로 재시도하면 자동으로 이전 설치를 채택하지 않는다.

기존 `OriginalSandboxLaunchInputs`, `OriginalSandboxSourcePlan`, `OriginalDaemonEnrollmentOwner`를
연결한다. 원래 accepted Begin의 CID 뒤에만 동일 bundle-root/CID·사전 shim ELF/namespace 정책의
`OriginalDaemonEndpointReceipt`, member/source owner를 만든다. post-Start Publish는 v0.347의 실제
Connect/held shim·accepted receipt·concrete reader/capture/control 경로를 재사용한다. `client_record()`는
기존 BinaryName receipt schema의 metadata만 반환한다. 실제 receipt 저장·CLI argv·전용 CRI 설치와
이미지/OCI 승인·전역 ordinary CRI writer 배제는 설치자 입력이며 이번 객체가 대신 증명하지 않는다.

## 부모와 비공개 leaf 역할 구분

현재 pinned upstream containerd v2.2.3 `core/runtime/v2/bundle.go`의 NewBundle은 bundle 부모를 0711,
CID 디렉터리를 0700으로 만든다. 기존 `DirectoryPin`의 private 조건을 부모에 적용하면 정상 설치를
거절한다. node의 실제 부모를 chmod하거나 기존 private pin을 완화하지 않는다.

별도 typed `BundleParentPin`은 explicit 부모의 원래 device/inode/owner/mode를 읽기 전용 pin한다.
own UID·directory·0700/0711/0755만 허용하며 group/world writable·boolean/교체·재채택은 거절한다.
이 타입은 bundle_root 역할에만 허용한다. listener/source/enrollment/launch 및 실제 CID/native/root/key
private 역할에는 기존 `DirectoryPin`/0700 조건을 유지한다. pin/서명/Root 접근은 allocation/fence 권위가 아니다.
upstream source SHA와 실제 local 부모/leaf·role 실패 시험은 검증 JSON에 기록한다. native43/cache는 수정하지 않는다.

## 재시작·종료·기존 custody

`start()`는 같은 process-local mutex로 enrollment publish/worker를 직렬화하며 기존 immutable record CAS를
사용한다. `stop_worker()`는 enrollment drain만 수행하고 listener/plan/member를 유지한다. 같은 객체의
worker 재시작은 원래 record bytes/inode를 재사용한다. ACK 유실의 accepted member/attempt도 보존한다.
이 mutex/metadata worker 재시작은 전체 CRI sole creator/fence나 whole manager crash 복구가 아니다.

`close()`는 accepted work를 timeout/cancel하지 않고 기존 owner/plan을 drain한 뒤 자기 listener FD만 닫는다.
socket/record는 보존하며 빌려온 creator/daemon handle·기존 bind된 native authority/manager custody는
닫지 않는다. source의 unbound reader만 기존 callback이 정리한다. foreign PID는 inherited lock 전에 거절한다.
404/absence/Finish/EOF/ACK·timeout은 GPU 반환·재실행 차단·Unknown/Credit/호출 slot 해제 근거가 아니다.

## 검증과 미수용 조건

신규25건은 actual local original Go Begin/Publish/Finish·kernel pidfd/listener·store bytes/ELF/기존 signed
native journal와 TEST Root/capability/controller·central/Pod/native 양성을 구분한다. 전용 부모 mode 0711/
0755·leaf private·writable/역할/신원 교체 거절, 부분 socket 충돌/FD, 32 start 경쟁, ACK 유실, 같은 worker
재시작, bound custody 보존을 검사한다. 실제 Root runc/pause/OS unit/GPU 실행 양성은 아니다.

초기9 통과, 다음13/12/TEST 예외 기대1실패, 보완 집중1 및 최종 보완 집중26은 최종 회귀에 합산하지 않는다.
보완 전 고정 source2의 관련242/241/1실패를 원문 보존한다. owner shard의 지연 사례에서 TEST 10초
관측 assert 뒤 normal Finish가 누락되어 teardown이 drain에 멈췄다. 정확한 own Go PID/경로를 대조한 뒤
metadata Finish만 전달해 원래 session을 terminal로 마쳤다. TEST finally는 이제 항상 native/source metadata
Finish를 보낸다. 최초 10초 관측 실패의 부하 원인은 확정하지 않았으며 재통과를 원인 해결 증거로 올리지 않는다.
제품 handshake/current/실행 제한은 늘리지 않았다. actual 부하 수용에는 이 재현/진단도 포함한다.

최종 source3·관련9파일/4개 비중복 shard254 수집과 전체374파일9,272 수집만을 실제 terminal/JUnit/hash와
구분한다. 최종 실행/static/fresh offline/보호/문서/같은 fixture host 종료 결과는 검증 JSON을 따른다.
모든 원래 pytest가 terminal인 뒤에만 source를 보완했다. 관련 live source 편집·관측 timeout 재시작은 없다.
현재 pilot original UID/boot/Ready/helper/readOnly mount를 metadata 읽기 전용으로 대조했다. 이번 node exec,
host unit/namespace·node/helper 권한·Secret/managed DB/GPU·중앙 회계/Unknown 효과0·보존35DB 기동/migrate0다.
SQL001..062/uv.lock·원본11·동결45/native43·역사 raw를 보존한다.

최종 관련 수집/실행/통과254/254/254·실패/오류/건너뜀0·48/81/73/52 원래 terminal exit0다.
source3 동일 고정본의 새25를 포함하며 초기/집중 결과는 제외한다. Ruff/format3·mypy1·fresh offline
7wheel/31dependency/27console·wheel-only578payload/서비스·부모 pin 계약·보호와 같은 fixture host의 이번
pytest/새 /tmp PG/native 잔여0·무관한 pytest 관측0/변경0을 확인했다. 전체9,272는 수집만이다.

다음 P1-O3은 이 조립의 actual sole creator/source-control 설치 및 CPU native/armed absolute OS·client/agent
단절·원래 manager 재개/전체 crash 복구·자연 Begin/Finish/철회/경쟁/부하 수용이다. actual GPU allocation/
fence/Open·같은 사용자 LWS 비영 중앙 정산·멀티노드/진척·ETA/중지/drain → 같은 offline P2 공식 API/CLI/
worker → P3 actual 장애/upgrade/backup/restore/RPO/RTO·고정 전체 RC가 필수다. 첫 팀 배포판은 미완료다.
같은 승인 범위는 현재 대상과 구체적인 영향/수명/rollback을 대조해 진행하며 반복 승인하지 않는다.
