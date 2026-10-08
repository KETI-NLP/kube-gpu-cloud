# v0.439 독립 release 원문의 FIRST와 기존 이력 재개

기준 `34f906673bff676736e2d1d3eabc43dfd4774f3c`/schema062.
[검증](../evidence/runtime-release-source-v0439-2026-10-08.json)을 따른다.
개발439·actual 제품435·AMD node capsule436의 검증 수준을 구분한다. 첫 배포판은 미완료다.

## 계약과 책임

독립 release 자격 공급438 다음에 필요한 원문/ACK 보존과 운영 재시작 경로다.
새 회계기·schema·상태 권위·fence/반환 관측기는 만들지 않는다.
기존 ReleaseOutbox의 canonical 등록·서명 fact·순서/hash chain·불변 raw/ACK·quarantine·중앙 relay를 재사용한다.
독립 issuer의 실제 신원/키/집행과 해당 allocation의 원래 증거는 별도 필수 입력이다.
등록 metadata·로컬 current·빈 outbox·ACK·Pod 종료/404/관측 누락은 물리 반환/재실행 차단/정산 권한이 아니다.
합성 시험의 source/fact는 TEST뿐이며 실제 issuer로 등록하거나 과거 Unknown/Gap을 소급 증명하지 않는다.

`ReleaseOutbox(..., create=False)`는 원래 디렉터리와 release.sqlite만 재연다.
SQLite URI mode=rw·owner/private mode·nlink·원래 directory/file dev/inode/uid/mode와 nofollow ancestor를 검사한다.
기존 schema/scope·DELETE journal·capacity16384·서명 원문·ACK를 검증하며 누락/부분/schema/등록 변경은 수리하지 않는다.
경로는 열기 직후, fact append/transaction commit 및 remote I/O/ACK commit 전후에 다시 대조한다.
이미 가진 descriptor도 교체된 경로를 승인하지 않는다. 이는 원래 협력 issuer/relay의 직렬 접근 계약이며 hostile root를 막는 OS lock은 아니다.
기존 default create=True와 SQLite SCHEMA/원문 형식은 유지한다. 명시 FIRST 외 운영 재개는 existing-only를 사용한다.

`RuntimeReleaseSource`의 닫힌 정책은 다음 필드만 받는다.

```text
profile = gpu-platform-runtime-release-source/v1
directory, directory_pin = 원래 private source 디렉터리와 device/inode/owner/mode
registration_file, registration_sha256 = 원래 canonical release 등록과 digest
key_file = 원래 private Ed25519 key
transport = server/token_file/ca_file/ca_sha256 [+ connect_address]
```

release capability는 기존 launch_fence/independent_deadline/physical_release 중 해당 등록의 하나다.
allocation 정책/profile·새 provider/callback·입력 확장은 거절한다. 열기 자체는 HTTP나 fact 생성 없이 로컬 검증만 한다.
정책·domain/고정 목적지·키/자격·등록 digest·원래 box/remote reference·PID/close와 quarantine을 대조한다.
특정 실행 session이나 임의 freshness 시간을 FIRST에 강제하지 않는다. 실제 fact의 session/head/시간과 적격성은 기존 중앙 계약/심사가 담당한다.
`flush()`는 source 자격의 현재 등록을 전후 검증하고 기존 lookup-before-retry를 호출한다.
서버의 매 요청 현재 token/revoke 검사와 중앙 CAS/멱등·감사·usage/release/원장/Credit은 그대로다.
응답 유실은 원래 retained envelope/receipt 조회로 재개한다. ACK는 반환/회계/정산/실행 flag를 올리지 않는다.

## 공식 명령과 FIRST/복구 분리

설치된 Python prefix에서 사용한다. 운영자 개인 driver나 SQL 편집은 필요하지 않다.

```sh
python -I -B -m gpu_platform_agent.runtime_release_source_install --initialize FIRST_CONFIG
python -I -B -m gpu_platform_agent.runtime_release_source --source PINNED_PRIVATE_CONFIG
python -I -B -m gpu_platform_agent.runtime_release_source --source PINNED_PRIVATE_CONFIG --flush
```

FIRST_CONFIG의 필드는 `profile/parent/parent_pin/source`다.
profile은 `gpu-platform-runtime-release-source-initialize/v1`, parent pin은 device/inode/owner/mode다.
source는 위 정책에서 directory_pin만 제외한 값이다.
경로는 parent 아래 `release-source-<source UUID hex>-<epoch UUID hex>`로 고정한다.
이전438 material의 기존 registration.json/private.key/source.token을 사용하며 다시 키를 생성하지 않는다.
별도 운영자 자격을 source root에 복사하지 않는다.

동일 FIRST 엔진의 닫힌 release 분기를 공유한다. allocation 공개 entrypoint의 profile/응답/leaf는 유지한다.
현재 중앙 등록/digest/빈 catalog를 먼저 확인한 후 atomic mkdir0700으로 한 creator만 새 leaf를 얻는다.
기존 ReleaseOutbox의 빈 schema를 명시적으로 만들고 다시 existing-only로 검증한 뒤 source.json0600을 O_EXCL/fsync로 보존한다.
parent/leaf pin·현재 중앙/등록/key/token을 전후 확인한다. 성공 응답 유실 뒤에도 두 번째 FIRST는 거절한다.
부분 root와 원문은 실패·process death에도 보존하며 삭제/수리/재생성/중앙 metadata 채택은 하지 않는다.
빈 root의 pending_first_fact와 네 false flag는 준비 metadata뿐이다. 아직 session/독립 native fact/custody는 없다.

복구는 원래 source.json과 pin/키/등록/SQLite를 그대로 `--source`로 재연다. FIRST를 재실행하지 않는다.
원문 유실, 중앙 session이 로컬에 없음, receipt rollback/current head 충돌은 기존 quarantine/거절 경로다.
새 source/epoch로 과거 누락/Gap을 채우거나 Unknown 예약/Credit/slot을 timeout/SQL/새 tenant/project로 우회하지 않는다.

## 검증과 남은 실제 수용

고정1,327·관련14파일·원래4 Popen씩 terminal/JUnit에서 source/새 offline prefix 각각581 수집/실행/통과다.
raw ID581 동일·정규화/실패/오류/skip0·190.943/174.579초다. 신규87 outbox/99 source·FIRST 사례를 포함한다.
신규186은 세 capability의 no-create/손상/alias/교체·응답 유실과 ACK 재개·quarantine/history 보존·12 creator 경쟁,
process exit91/새 process CLI 재열기·원래 자격/정책/current와 실제 local TLS·새 /tmp PG/API revoke 시험이다.
초기165 중123통과/42실패와 진단·공개 NAME alias 교정90통과는 최종 수에 합산하지 않는다.
Ruff/format1,163/mypy564·SQL/lock63·원본11/동결45/native62/history·직전438 private167을 대조했다.
전체463파일12,105는 수집만이다. 전체 회귀 실행/통과0이며 제품 module367은 새7제품31의존성 prefix에서 로드했다.
actual RO에서 두 node Ready/같은 API435·TLS health200·같은 tenant Credit 집행1/Unknown 노출1·eligible group0을 확인했다.
allocation source1/session0·release source/session0·usage/ledger0·Unknown 예약/hold1씩이다.
원래 source/key/token/S1/capsule/pin은 보존했고 새 source/키/원문/host/resource/rollout·DB write/migrate0이다.

최종 관련 시험·offline 설치본·실제 읽기 전용 상태·보호 hash·중간 실패는 연결된 검증 자료와 최신 status에 기록한다.
로컬 DB 시험은 새 /tmp PostgreSQL만 사용하고 보존35DB는 접촉하지 않는다.
새 prefix의 TEST dependency/peer bridge와 공식 all-child 사용자 여정을 구분한다.
actual 제품435/AMD capsule436에 새439 모듈이나 release source를 배포/등록했다고 주장하지 않는다.

다음 P1-O3은 **원래 독립 issuer/custody/집행과 해당 실행 증거의 공식 연결·기존 중앙 적격 심사**다.
같은 tenant의 실행 적격을 확인한 뒤 보존된 allocation source/FIRST로 signed first/restore custody→사용자 LWS를 수용한다.
이어 실제 GPU/whole-owner 소실/독립 fence/전체 반환/기존 중앙 비영 정산·지원 다중 노드·진척/ETA/중지/drain
→ same P2 offline 분리 DB/API·CLI·worker 공식 여정→P3 복구·운영·RC/최종 전체 회귀다.
동일 승인 재질문·NET_ADMIN/NET_RAW 확대·선택 기능 추가는 없다.
