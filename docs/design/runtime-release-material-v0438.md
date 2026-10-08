# v0.438 독립 release source의 내구 자격 공급

기준 `f567f7ba9a241251649aa5cf210f2b255d9e3d3e`/schema062.
[검증](../evidence/runtime-release-material-v0438-2026-10-08.json)을 따른다.
개발438과 actual 제품435·AMD node capsule436를 구분한다. 첫 배포판은 미완료다.

## 다음 실제 실행의 선행 조건

현재 같은 pilot 두 node UID/boot/Ready·제품 API UID/image를 다시 확인했다.
gp_api native TLS/password 읽기 전용 거래에서 같은 tenant의 Credit 집행1·Unknown 노출1,
실행 시간/상태 적격 그룹0·allocation source1/session0·release source/session0·usage/ledger0을 확인했다.
두 과거 그룹은 기한 경과/desired Cancel이다. `CreditExecution.prepare`는 같은 tenant의 미확정 노출에서
`CreditExposureUncertain`을 거절한다. 실제 새 admission 요청이나 wire 실패 주입은 하지 않았다.
원래 group/native binding 없이 signed custody를 만들거나 source 등록 ACK/빈 outbox를 native 권위로 채택하지 않는다.
Unknown/Credit/slot을 SQL/timeout으로 해제하거나 새 tenant/project로 우회하지 않는다.

따라서 실제 사용자 연결에 앞서 **원래 독립 fence/반환 출처와 증거의 공급·중앙 심사**가 필요하다.
이번 독립 로컬 구현은 그 출처의 키/token/등록 원문 공급이다. 등록 metadata를 실제 fence/반환으로 승격하지 않는다.
새 source로 과거 allocation/Gap을 소급 증명하지 않는다. 과거 Unknown의 원래 이력은 독립 조사/집행 대상이다.

## 계약과 구현

설치된 Python prefix에서 다음 세 동작을 명시적으로 사용한다.

```sh
python -I -B -m gpu_platform_agent.runtime_release_material --prepare PREPARE_CONFIG
python -I -B -m gpu_platform_agent.runtime_release_material --show PINNED_CONFIG
python -I -B -m gpu_platform_agent.runtime_release_material --register REGISTER_CONFIG
```

prepare는 등록 template/parent pin, show는 반환된 pinned material, register는 material과 별도 운영자 transport를 받는다.
별도 release-only profile `gpu-platform-runtime-release-material/v1`을 요구한다.
기존 release 등록 계약의 launch-fence-v1/independent-deadline-v1/physical-release-v1 중 정확히 하나를 받는다.
allocation profile·capability 혼합·공개키 주입·revision 변경은 파일 생성 전에 거절한다.

`runtime_allocation_material`의 동일 밀봉 저장·검증·현재 등록/빈 catalog·관리 전송 엔진을 재사용했다.
allocation 공개 함수/CLI는 기존 allocation profile만 수용하며 기존 디렉터리 이름·canonical bytes·응답/false flag가 그대로다.
release wrapper만 내부의 닫힌 release 분기를 호출한다. 동적 provider·새 API/schema·의존성·회계기·로컬 ACK journal은 없다.

새 `release-material-<source hex>-<epoch hex>` leaf를 atomic mkdir0700 한다.
각 출처에 별도 Ed25519 key/random source token·canonical 등록과 CAS0/고정 멱등 요청을 O_EXCL0600/fsync로 보존한다.
기존/부분 leaf의 재생성·수리·삭제·채택은 거절한다. parent/leaf pin·nofollow·nlink/owner/mode·파일 hash·키 관계를 전후 검사한다.
allocation source의 키/원문을 release root에 복사하지 않는다. 실제 독립성은 원래 issuer/custody/집행 증거에서 별도로 검증해야 한다.

`--register`는 별도 운영자 token과 원래 고정 origin/CA/Host/SNI를 사용한다.
기존 `/api/v1/release-authority-sources`의 현재 admin/project 재검사·CAS·멱등·원자 감사/불변 등록을 재사용한다.
응답 유실은 같은 저장 요청/key로만 재전송한다. capability/등록 digest/revision/false flag를 정확히 검사하고
source 전용 현재 등록/빈 catalog와 같은 material을 재검증한다. revoke·기존 이력·양성 정산 flag는 성공으로 수용하지 않는다.

결과의 `pending_first_fact`는 준비 metadata다. accounting/release/execution/settlement flag는 모두 false다.
source/session/outbox·release fact·signed runtime custody·native fence/deadline/물리 반환을 생성하지 않는다.
기존 `ReleaseOutbox`/중앙 usage/release·원장·Credit이 후속 원문·ACK/심사를 담당한다. 자동 fact 생성/별도 회계 경로는 없다.

## 검증과 actual 보존

고정1,323파일·관련12파일·원래4 Popen씩 terminal/JUnit에서 source/새 offline prefix 각각 **369 수집/실행/통과**다.
raw ID369 동일·정규화/실패/오류/skip0·134.680/136.504초다. Ruff/format1,159/mypy562·OpenAPI/문서 링크·보호/history를 대조했다.
신규135개는 세 release capability의 실제 local 파일·16 creator 경쟁·fsync/응답 유실·process exit91·재시작,
domain/키 분리·파일 교체·기존 /tmp API/PG 중앙 CAS/현재 권한/revoke·실제 loopback TLS/redirect 거절이다.
native issuer 신원/권위는 TEST metadata이며 실제 GPU/fence/반환/비영 정산 수용이 아니다.
새 /tmp PostgreSQL만 사용한다. 예비183 통과·source/installed 각각347 중344 통과/TEST TLS3 실패·교정TLS3 통과와
사설 계획의 존재하지 않는 파일명 실패는 별도 보존·최종 수에 합산하지 않는다. TEST 서버의 경로별 exact credential만 보정했다.
새 제품7/locked 의존성31 prefix에 TEST dependency/peer bridge를 명시한다. 공식 all-child offline 여정은 미수용이다.
전체461파일 **11,919는 수집만**이며 전체 회귀 실행/통과0이다.

actual은 same gp_api TLS RO와 기존 RO helper의 파일/pin 대조만 수행했다.
v437 key/token/고정 요청/source.json/SQLite/CA·원래 네 S1/log/prefix·capsule433/436·mount4635/pin/부분 root를 보존했다.
임시437 Pod/정책은 여전히 부재·operator stage 복사본 부재·runtime-custody 부재다.
이번 새 source/key/outbox/Pod/정책/daemon/unit/GPU·OIDC/API/worker/DB/RBAC rollout·수작업 SQL writes/migrate0다.
actual 등록 전/후 시험은 아니다. RO 전후 공통 집계 동일·Unknown 예약/hold1씩·usage/ledger0·보존35DB 접촉0이다.
자동 권한 검토의 시간 초과는 프로세스 생성 전 실패였고 같은 RO 확인을 한 번 재시도해 수용했다. 권한 확대/우회는 없었다.

## 다음 필수 구현·시험

**P1-O3 독립 release 원문 경로의 existing-only loader/FIRST 공급과 원래 issuer/custody 연결**이다.
등록 metadata·현재 프로세스 부재·API404만으로 과거 물리 반환/fence를 만들지 않는다.
원래 독립 집행/반환과 기존 중앙 심사를 통해 같은 tenant의 실행 적격 조건을 확인한다.
이미 공급한 allocation source/key/FIRST를 그대로 보존하고, 실제 signed first/restore custody·사용자 LWS의
최초 실행/응답 유실/worker 재시작/drain → actual GPU/whole-owner/fence/전체 반환/기존 중앙 적격 비영 정산·지원 멀티노드
→ same P2 분리 DB/offline API·CLI·worker → P3 복구·운영·RC/최종 전체 회귀를 수용한다.
동일 승인 재질문·NET_ADMIN/NET_RAW 확대·새 tenant 우회·선택 기능 추가는 없다.
