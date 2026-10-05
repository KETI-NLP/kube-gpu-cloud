# v0.334 — CPU 최초 custody와 기존 claim/bootstrap/journal 연결

2026-10-05 착수/2026-10-06 KST 검증 기록, 기준 `cf0393f` / v0.333 / DB schema062.
[검증](../evidence/runtime-sandbox-provision-v0334-2026-10-06.json)을 우선한다.
독립 로컬 first factory 구현이다. **source Publish/precreate/launch owner·운영 provider는 아직 미완료**이며
source는 endpoint metadata 보존 후 계속 거절한다. 첫 팀 배포판/실제 pause·GPU 수용이 아니다.

## 계약과 구현

`runtime_sandbox_provision.create_sandbox`는 accepted original sandbox preparation·같은 creator lease,
이미 인증된 held `CRICallerScope`/원래 shim identity, installer 승인 image/config/exact OCI/CRI·원래 bundle/root
pin·ELF hash·기존 key·명시적인 CPU current/clock을 받는다. 요청 PID/argv/metadata/ACK나 일반 callback으로
이 입력들을 만들지 않는다. 원래 caller를 I/O 전후 확인하고 중앙 preparation/graph·CPU permission/ownership/
source/독립 deadline·boot/time·원래 materialized image/spec를 claim 전과 publication 후 재검사한다.
image는 실제 원래 shim과 같은 thread mount namespace에서 검사하며 setns/mount나 host 변경을 하지 않는다.
factory는 mount/추출/OCI rewrite/Connect/native execution/key 생성/실행 권한 기본값을 만들지 않는다.
현재 제한된 CPU OCI와 upstream 기본 pause OCI의 지원 차이는 유지하며 자동 승인하지 않는다.

GPU factory의 `claim_custody`를 추출해 **같은 `initial-custody.json` O_EXCL·0600·file/directory fsync**를 쓴다.
별도 accountant/history/SQL이 아니다. 같은 target/기존 bundle의 두 번째 claim과 다른 journal rebase를 거절한다.
claim·journal·bootstrap 부분 기록, fsync/응답 유실·철회 실패는 원문을 보존한다. rollback/unlink/새 key/새 CID로
우회하지 않는다. 성공도 native effect는 없고, 기존 `RuntimeDispatchAuthority`/guard/`ScopedRunc`와
`SandboxRuntimeHandler`로만 후속 실행한다. GPU allocation/head/device/unit provider를 CPU에 붙이지 않는다.

기존 `runtime-bootstrap.json`/profile/domain/key/서명/publication CAS·writer lock·signed dispatch journal에
닫힌 CPU target/policy 분기를 추가한다. GPU bootstrap 계약은 유지한다. CPU target/member/image/policy record를
strict field/profile로 복원하고 target/policy/CID/receipt/image config/architecture/resources·native custody·원래
shim을 대조한다. CPU의 GPU plan/anchor/source policy는 `null`이며 혼합 record는 거절한다. `null`이 CPU 독립
deadline 검증을 면제하지 않는다. 실제 NewAdmission에는 explicit current가 반드시 그 값을 제공해야 한다.
retained metadata binding은 순수 검사여서 vanished image/config를 Owned 복구의 새 입장 조건으로 만들지 않는다.

`restore`는 CPU에서 **같은 원래 manager의 typed preparation/creator lease**를 필수로 요구한다. GPU head/
deadline provider·새 preparation/PID adoption·fork 상속은 거절한다. 기존 original journal만 열며 생성하지 않는다.
`recovery_only=True`는 양성 fixture current여도 새 Create/Start를 차단한다. Known은 재실행 없이 같은 결과를
유지하고 Unresolved는 계속 reconciliation을 요구한다. Owned/State는 current permission/ownership을 재검사하되
소실된 NewAdmission graph/image/source를 재요구하지 않는다. 같은 root 경쟁 소유자는 기존 flock으로 거절한다.
이것은 **전체 manager crash 뒤 source/held handle 재구성**이나 native 권한 복원 완료가 아니다.

## 시험·증거 수준

새 시험은 실제 로컬 parent/child·pidfd/ELF/image/config·claim/bootstrap/journal과 32경쟁을 사용한다.
중앙/Pod/LWS/TLS/boot·CPU 권한/독립 OS deadline·network/image 정책은 명시적인 fixture다. C ELF는 runc가
아니고 container/pause/GPU·물리 반환·정산을 증명하지 않는다. 보완 전 시험 실패와 focused 실행은 최종 합계에
더하지 않는다. final fixed source·비중복 related shard terminal/JUnit/hash·전체 수집만·static·fresh offline·
보호 자료·프로세스 종료 검사는 연결된 증거를 따른다. 전체 테스트 수집은 전체 실행/통과가 아니다.
최종 고정 source8의 관련40파일 수집/실행/통과는 **1,609/1,609/1,609**, 실패/오류/건너뜀0이다.
277/170/232/142/445/165/178 모두 terminal exit0다. 전체361파일8,793은 수집만이다.
보완 전35건 중34실패·다음 focused126/125/실패1은 새 fixture 참조/원래 image leaf 경로 오류로 보완했다.
focused47 통과도 더하지 않는다. 새 마지막 mount-view 부정시험2를 포함한 CPU factory49는 최종178에 포함된다.
Ruff/format8/mypy6·fresh offline wheel7/dependency31/console27·wheel-only8module/568payload를 확인했다.
종료 후 이번 pytest/새 /tmp PG/native controlfixture 잔여0·무관한 pytest 관측1/변경0을 확인했다.
SQL001..062/lock·원본11·동결45·역사 원문·모든 native Go/manifests를 보존한다. 새 /tmp PG만 사용하고
보존35DB 기동/migrate·actual pilot/host runtime/node/Secret/GPU/managed DB 변경은 없다.
v0.333 CPU Finish 및 역사 간헐 실패의 원인은 미확정이다. 이번 독립 factory 구현/통과로 RC gate를 면제하지 않는다.

## 다음 필수 구현·검증

P1-O3 original post-Start endpoint/원래 image archive/config/OCI → post-mount CPU 최초 caller authorizer·deferred
inputs → 같은 first factory와 precreate/control/launch owner·source Publish를 조립한다. 원래 held handle/namespace/
creator lease를 유지하고 claim 이후 ACK·응답 유실/권한 철회/경쟁/재시작을 검증한다. concrete CPU permission/
독립 OS deadline/kernel custody·original manager 전체 복구/역사 실패 RC 부하·지연 → actual GPU allocation/
effect/result/Open·사용자 LWS 비영 정산/다중 노드/진척·ETA/중지·drain → 같은 offline P2 공식 API/CLI/worker
여정 → P3 장애/upgrade/backup/restore/RPO/RTO·고정 전체 RC가 남는다. 동일 범위 승인은 반복하지 않는다.
