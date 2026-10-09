# v0.489 — 동일 source의 명시적 epoch 교체 material

기준 `de57331fbe6f3e670648dc7eadce478d90768ccc`/schema062.
[상태](status.md)/[남은 티켓](../handoff/sol-development/04-remaining-work.md)/
[검증](../evidence/runtime-material-rotation-v0489-2026-10-09.json).
기존 pilot/독립 설치457·v487 node 설치·v488 정상 scope 회수 기준을 유지한다.
이번은 필요한 로컬 제품 구현·회귀이며 실제 source 등록/epoch/key/host/GPU 변경은 아니다.

## 필요한 공백과 기존 경로 재사용

현재 v487 설치 manifest에 source458의 old455 build/binding을 자동 인수할 수 없다.
중앙 allocation/release register API는 같은 source ID의 현재 CAS revision과 새 epoch/key/token을 이미 지원한다.
하지만 공식 material 준비/재개/등록기는 v1 FIRST(revision1/expected0)만 허용했다.
수동 JSON/key 편집·새 source/project 우회·새 회계기 대신 기존 sealed engine에 **명시 v2**만 추가했다.

| material 계약 | 등록 revision | 중앙 expected revision | 이전 public 선언 |
| --- | --- | --- | --- |
| allocation/release material v1 | 정확히1 | 정확히0 | 허용하지 않음 |
| allocation/release material v2 | 정수2 이상 | 등록 revision−1 | 필수·manifest에 고정 |

allocation v2는 `gpu-platform-runtime-allocation-material/v2`, release v2는 `gpu-platform-runtime-release-material/v2`다.
기존 두 CLI의 `--prepare/--show/--register`를 그대로 사용한다. profile을 revision으로 추측하거나 v1을 소급 확장하지 않는다.
v1 입력/manifest/request/path/key/false flag와 FIRST 거절은 유지한다. native/SQL/lock/API/중앙 repository 변경0이다.

## 교체 선언·내구 보존·현재성

v2 준비는 기존 closed shape에 public `previous_registration`만 추가한다.
양 public registration은 기존 도메인 validator로 검증한다.
같은 source ID/profile/capability, 이전 public revision보다 높은 새 revision, 다른 epoch/public key를 요구한다.
build/binding/node boot/device 등의 새 선언은 기존 registration 계약으로 검증한다. 이전 metadata를 물리 증거로 쓰지 않는다.
철회는 current revision을 증가시키지만 public body가 그대로일 수 있으므로 이전 public revision+1만 강제하지 않는다.
실제 current CAS는 기존 중앙 API가 expected=새 등록 revision−1로 결정한다. 이 분리는 정상 철회 후 재등록을 막지 않는다.

이전 public 선언은 **메타데이터**다. authenticated central current snapshot/launch lease/fence/physical return이 아니다.
prepare/show는 current_registration_verified=false, accounting_eligible/release_verified/execution_enabled=false다.
등록 후에도 실제 실행·회계·정산 권위를 얻었다는 flag는 반환하지 않는다.
release의 settlement_authorized=false와 새 epoch의 pending-first-fact/allocation marker를 유지한다.

새 source/epoch leaf 이름·parent/directory pin/current 검사는 기존 코드를 재사용한다.
predictable shape/domain/revision 실패는 mkdir/key 생성 전에 거절한다.
key/token은 새로 생성하고 기존4파일+material.json의 O_EXCL/fsync/owner-only custody에 보존한다.
v2 manifest/pinned descriptor에 이전 **public** 선언을 함께 고정하며 key/token은 내보내지 않는다.
partial root·기존 leaf·원래 key/token/registration/request/outbox/session/journal을 삭제·인수·재생성하지 않는다.
기존 파일 재사용 없이 새 epoch/key/token의 동일 불변 request를 재전송한다.

register는 관리자 credential을 durable source directory에 복사하지 않는다.
동일 immutable values/expected/key로 기존 AuthorityRemote→현재 관리자/tenant/project→CAS→불변 등록/원자 감사·멱등을 사용한다.
회신이 유실돼도 같은 request를 보내며 중앙 replay 후 **새 source token의 current public registration**이 동일해야 수용한다.
과거 성공 응답만으로 revoked/superseded source를 current로 표시하지 않는다. operator 자격도 매 replay에서 다시 검사한다.
이전 token의 인증 실패·새 token의 현재성은 source rotation 의미이지 GPU 반환이나 Unknown 해제가 아니다.
현재성 실패 시 생성한 material/원문은 보존한다. 별도 ACK/journal/provider/allocator/accountant는 만들지 않았다.

## 검증 수준

신규56개: allocation/launch-fence/independent-deadline/physical-release 네 도메인 각14개다.
각 명시 v2 prepare/reopen/old bytes 보존1, bad shape/domain/revision9, concurrent creator/pinned public tamper1,
실제 local process exit/private-key 또는 complete manifest 보존2, fresh PG 중앙 유실/동일 replay/stale CAS/철회/revision-gap 복구1이다.
old token401·현재 source 조회·과거 등록1/2/4 유지·usage/ledger/reservation/session0·일반 사용자 replay 거절을 검증한다.
실제 private `/tmp` 파일·Unix subprocess 종료·fresh PostgreSQL/UoW/API를 사용한다.
node/device/native 신원과 HTTP opener/외부 권위는 명시 TEST이며 실제 cluster allocation/fence/GPU·정산 수용이 아니다.
기존 v1 allocation/release material·authority transport·allocation FIRST install·release source 회귀를 함께 실행한다.
관련6파일 **404 수집/실행/통과**·신규56·302.44초·fail/error/skip0·기존 경고2다.
전체520파일 **14,177 수집만/전수 실행0**·이번 Go race/실제 installed v2/실제 GPU0이다.

초기 시험 명령에 존재하지 않는 release test filename이 있어 pytest CLI exit4/실행0이었다.
그 원문/terminal/source pin을 보존하고 실제 기존 release source test로 명령만 고쳐 새 output에 최종 회귀를 기록한다.
이 초기 결과를 통과에 합산하지 않는다. 최초 Ruff unused test import는 제거했다.
제품 source 안정화 후 최종 시험을 실행하며 실제로 통과하지 않은 결과를 성공으로 기록하지 않는다.

실제 cluster는 GET-only 현재 metadata를 확인했다. 원래 node UID/boot/helper/primary config·제품4 UID/spec/Ready1은 유지됐다.
source epoch/credentials/DB/host/GPU 변화0이다. closed metadata/과거 FD를 다음 actual 실행 권위로 쓰지 않는다.
제품2파일/신규 시험1파일·기존 다른 source/scripts/tests·native70/SQL001..062/lock63/원본11/frozen45/history/직전 private91 SHA 보존이다.
보존35DB0·로컬 DB는 새 `/tmp` fixture만 사용한다. 종료 후 fixture parent empty를 확인한다.

## 다음 필수 작업

v1 최초 등록과 v488 scope 회수를 반복하지 않는다.
이번 **제품 source가 달라졌으므로** 현재 전체 package/native pair/wheel/capsule/manifest를 공식 offline 공급 경로로 다시 묶어야 한다.
옛 v487 supply를 새 source라고 표시하거나 installed v1 material loader에 v2를 수동 주입하지 않는다.
그 다음 same-source v2 fresh epoch/material을 현재 manifest에 실제 CAS 등록하고, 원래 key/token/registration/Gap/outbox를 보존한다.
같은 project의 현재 지원 scope는 공식 API/owner 경로로 준비한다. 만료 Unknown 우회나 오래된 불변 scope ID/TTL 수정은 하지 않는다.
추가 SETPCAP/NET_ADMIN/NET_RAW는 미답변/적용0·기존 SYS/mount 재질문0·node-global 변경으로 확대0이다.
fresh held original FD/공식 actual startup/full packet·whole route/RuntimeClass handler·두 arch CNI/NP·현재 영향/backup/rollback/authority 대조가 남았다.
same-install 실제 GPU/독립 source raw/archive/head-ACK/재전송/current/철회·물리 반환→같은 사용자 LWS 비영 기존 중앙 정산/Credit/claim·지원 멀티노드→P2/P3/RC·최종 전체 회귀다.
선택 기능/목표 축소/근거 없는 날짜·완료율 없음·첫 배포판 미완료다.
