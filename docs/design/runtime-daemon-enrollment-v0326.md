# v0.326 — 원래 Pod UID 계획에서 실제 CID를 같은 member에 고정

2026-10-05 KST, 기준 `46d2559`, DB schema062. P1-O3/R2/R5의 로컬 구현 증분이다.
최종 수·terminal·source/artifact hash는 [검증](../evidence/runtime-daemon-enrollment-v0326-2026-10-05.json)을
우선한다. 운영 native provider/전체 installer·sandbox/app 분리·전체 manager crash 복구·실제 GPU 수용은 남는다.

## 생성 전 순환 제거

원래 CRI가 container store에 CID를 만든 뒤 TaskManager의 `Begin`이 실행된다. 기존 per-CID source record를
그보다 먼저 설치하려면 아직 없는 CID를 알아야 하는 순환이 있었다. 이제 독립 설치자가 원래 승인된 Pod UID에
`OriginalDaemonMemberPlan`을 설치하고 원래 store의 receipt로 CID를 늦게 고정한다. RPC의 Pod labels/CID만으로
member를 승인하거나 fake CID/bundle을 만들지 않는다. 중앙 준비 자료·현재 LWS/Pod graph·original creator lease·
기존 native factory/current/claim/journal/usage·release/원장/Credit을 그대로 사용한다.

계획은 기존 intent-v2와 같은 closed identity/resources이되 `container_id`만 없다. rank 0/1·실제 node UID와
Pod UID·boot·group/allocation·resource/device plan을 독립 입력으로 검사한다. 계획은 signed allocation/source fact/
fence 권위가 아니다. `build_member`/`creation_lease`/creator/daemon kernel handles는 필수 원래 installer 입력이다.
default-positive callback·새 key/allocator/fence/journal/SQL/console/회계기는 없다. builder는 typed target과 detached
원래 intent만 받고 정확한 기존 member/owner·같은 lease/handles·canonical allocation을 반환해야 한다.

## 두 closed record와 실제 통신

고정 source root 아래 `enrollment/k8s.io/<PodUID>.json`은 독립 Pod UID routing record다.
profile은 `gpu-platform-runtime-daemon-enrollment-client/v1`, exact 11 fields이며 CID/bundle이 없다.
기존 per-CID source record는 기존 profile/exact 12 fields/원래 bundle을 유지한다. 두 schema의 교차 사용,
extra/missing/null/duplicate/noncanonical bytes는 거절한다. namespace/root private0700·record immutable CAS/fsync·
endpoint socket0600/parent·original kernel incarnation/ELF/namespaces·SO_PEERCRED/SO_PEERPIDFD 검사를 재사용한다.
새 노드 서비스를 설치하거나 host observer/RBAC/Secret을 변경한 것은 아니다.

`LocalSource.Begin`은 같은 original container/sandbox store를 먼저 읽는다. 기존 CID record가 있으면 반드시
원래 `OpenPinned`를 사용한다. empty/stale/symlink/directory/unsafe existing record는 enrollment fallback을 허용하지
않는다. 정확한 leaf의 ENOENT만 고정 Pod UID declaration lookup으로 연결되며, absence 자체는 실행 권한이 아니다.

enrollment protocol `gpu-platform-runtime-daemon-enrollment/v1`의 query는 exact 5 fields이고 응답은 exact 7 fields다.
원래 store를 I/O 전후 다시 읽고 request digest·scope·state·source record/target SHA를 검사한다. ACK의 source SHA와
다음 normal `OpenPinned`가 실제 읽은 원래 record hash가 같아야 한다. 그 뒤 필수 source v3 Begin/Current/Publish와
원래 graph/current/factory 경로를 그대로 거친다. ACK/target SHA/pidfd는 allocation/fence/물리 반환 권위가 아니다.

## 한 시도·잠금·손실·수명

plan은 builder/IO 전에 attempted/receipt를 고정한다. 같은 creator lease에서 실제 CID intent/typed RuntimeTarget을
만들고 기존 `OriginalDaemonMember.enroll`로 original graph를 한 번 accept한다. 정상 Begin은 정확한 canonical
receipt와 현재 graph를 다시 확인한다. 변경된 CID/store fingerprint·builder/정책 변조·current 철회는 재조립하지 않는다.
publication은 member mutex → 같은 creator lease → 원래 record CAS 순서다. source worker는 최초 graph accept와
lease 해제 뒤 시작한다. idle transport는 metadata/held handles만 검사하고 state-changing 요청은 full current를 유지한다.

32 concurrent same-plan metadata 요청은 한 builder와 같은 record bytes/inode/ACK로 끝난다. metadata ACK가
유실돼도 이미 durable source record가 있으면 다음 정상 Begin은 그 **같은 member**를 사용한다. 이미 Begin이
수락된 뒤 응답 유실은 기존 한 시도를 보존하며 새 session/member 채택을 허용하지 않는다. 실패한 builder/graph는
소진된 plan을 원래대로 남긴다. 기록을 삭제/재작성하거나 CID를 교체하지 않는다.

listener worker 교체는 installation-held 원래 listener·kernel handles·**같은 plan 객체**를 유지할 때만 시험했다.
fresh plan 재생성/whole-manager crash 복구를 인증한 것이 아니다. installer는 원래 listeners/current/native providers/
custody를 보유하고 Known/Unresolved는 기존 signed bootstrap/journal 복구로 연결해야 한다. `close`는 accepted work를
drain하고 자기 duplicate를 닫을 뿐 원문/record/bundle/history/Unknown·예약/Credit/호출 slot을 해제하지 않는다.
404/Pod 종료/관측 누락/timeout도 물리 반환이나 재실행 차단 근거가 아니다.

## 검증과 남은 필수 구현

최종 고정 source9·관련21파일 수집/실행/통과633/633/633·실패/오류/건너뜀0이다.
비중복231/170/232는 각각 terminal exit0·경고2/3/4이고 전체354파일8,507은 수집만이다.
native5package race 검증 top60/leaf309(보조 no-op1 별도)·원래 upstream race top6/leaf14·
daemon/shim amd64/arm64 static ELF·amd64 version only·vet/mod verify/gofmt를 확인했다.
Ruff/format5·mypy4·fresh offline wheel7/dependency31/console27·wheel-only28module/563payload다.
이번 fixture pytest/새 /tmp PG 잔여0·무관한 pytest 관측0·무관한 프로세스 변경0이다.
보호63/원본11/동결45/historical raw/Go manifests와 pristine upstream1,409파일을 대조했다.

actual local kernel/Go↔Python seqpacket·원래 upstream TaskManager 메서드·새 /tmp PG·offline wheel 검증과
synthetic 중앙/Pod/HTTPS/OS/BPF/GPU/current·TEST tree rename을 구분한다. mount syscall/daemon serve/node 설치/
GPU 반환/사용자 LWS 비영 정산은 이번 수용이 아니다. 초기 pytest fixture signature setup 오류26건은 product test
body가 실행되지 않은 결과이며 수정 후 focused26통과/positive1 및 최종 고정 회귀와 합산하지 않는다.
상대 Go 경로로 overlay 생성이 거절된 setup도 실제 빌드 성공으로 세지 않는다. 절대 경로의 새 overlay/최종 artifact만
증거에 넣는다. 과거 RC 병렬 지연의 전체 원인 해결을 주장하지 않는다.

다음 P1-O3는 독립 중앙 준비 → 원래 Pod UID plan → sandbox/pause와 GPU engine의 **별도 grouping/권한** →
원래 native provider/current/allocation effect/result/Open → original manager의 listener/held handles/custody lifetime과
기존 signed bootstrap/journal 복구를 실제 installer에 조립하는 것이다. 순환 CID 등록/receipt/helper를 다시 구현하지 않는다.
손실/경쟁/재시작/Unknown·RC 부하/지연을 시험하고 checksummed offline scoped 설치 후 실제 GPU 전체 반환/
같은 LWS 비영 정산·다중 노드/진척/ETA/중지/drain을 수용한다. 이어 같은 offline P2 공식 API/CLI/worker 여정과
P3 장애/upgrade/backup/restore/RPO/RTO·고정 전체 실행 RC다. 선택 기능으로 첫 배포판 종료를 미루지 않는다.

actual pilot 접촉/변경·node exec/host 권한/runtime restart·Secret/자격 목적지/GPU/managed DB 변경0,
보존35DB 기동/migrate0다. SQL001..062/uv.lock/원본11/동결45/raw/원래 Go manifests를 보존한다.
향후 실제 설치의 정확한 target/socket/dirs/서비스/권한/rollback 영향을 기존 승인과 대조하고 동일 범위는 다시 묻지 않는다.
첫 팀 배포판은 미완료다.
