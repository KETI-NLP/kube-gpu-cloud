# 사용자 native 호출의 내구 dispatch 이력

2026-10-04 KST, 기준 `7620760`, 증분 v0.281이다.
[검증 기록](../evidence/runtime-dispatch-journal-v0281-2026-10-04.json), [최신 상태](status.md),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.
[고정 native transport](scoped-native-runc-v0280.md)의 intent/result를 기존 signed append-only journal에 연결했다.
SQLite schema·불변 trigger·fsync/EXTRA·writer lock과 중앙 회계 경로를 재사용한다.
**native process와 내구 저장의 로컬 수용이며 실제 source/head·OS deadline·노드 handler·GPU 반환 수용은 아니다.**

## 기존 저장 기구와 합성 계약 보존

기존 BoundaryJournal의 저장 부분만 SignedDispatchJournal로 분리했다. 기본 BoundaryJournal은 여전히
synthetic-boundary-v1이며 request/accept/drive/reject의 AST와 SQLite 생성 schema 문자열을 기준 commit과 대조해
동일함을 확인했다. 기존 identity/records 테이블·불변 trigger·writer.lock·boundary.sqlite3를 그대로 쓴다.
새 SQL/migration·중앙 상태 권위·usage/release/원장/Credit 회계기는 없다.

native 호출에는 runtime_dispatch의 scoped-native-dispatch-v1을 사용한다. 이는 intent/result의 별도 서명 domain과
검증 profile이지 실제 allocation 또는 fence 권한 profile이 아니다. exact RuntimeTarget SHA·node/boot와 설치 custody
SHA를 identity에 고정한다. transport custody SHA에는 고정 binary SHA/path·private root/bundle의 device/inode/owner/mode가
포함된다. 다른 root/이름만 같은 target/재캡처한 directory pin으로 Known 결과를 재기준화할 수 없다.

모든 record와 replay의 accounting_eligible/release_verified/execution_enabled는 false다.
합성 profile은 native store를 열 수 없고 NRI 서명/ACK·기존 관측 원문에서 native 결과를 생성하지 않는다.
서명은 동일 UID/root custodian의 악의적 rollback을 막는 독립 권위가 아니다. 오래된 유효 prefix로 backup/restore했다는
사실만으로 최신성이나 미실행을 증명할 수 없다. 실제 연결에는 기존 외부 head/witness와 현재 allocation/source
재검사 및 복구 fence가 필요하며, 이번 current_reader는 실제 공급자가 아니다.

## 호출과 journal custody

RuntimeDispatchAuthority는 기존 guard의 provider lease port를 구현한다. 하나의 owner process가 기존 flock을 유지하고,
같은 RLock 아래에서 signed SQLite 조회·현재성 읽기·Dispatch commit·native effect·Receipt commit을 직렬화한다.
스레드 공유 SQLite는 이 custody 아래에서만 접근한다. 경쟁 process의 새 owner는 lock 획득에 실패하고,
fork로 상속한 provider와 lease 밖/다른 thread로 탈출한 lease는 사용하지 못한다.

Dispatch를 durable commit한 뒤에만 native I/O를 수행한다. 기록이 없으면 아직 dispatch하지 않은 상태이고,
Dispatch만 있으면 Unresolved, strict exit code Receipt까지 있으면 Known이다.
commit 뒤 응답이 유실돼도 기존 이력을 조회한다. Unknown/Unresolved는 부재·timeout·State exit로 성공 합성하거나
같은 native operation을 재실행하지 않는다. Known도 현재 권한/소유를 확인한 뒤 실행 없이 결과만 돌려준다.

Start는 같은 이력의 성공한 Create를 요구한다. 미기록/Unresolved/nonzero Create 후에는 Start를 기록·실행하지 않는다.
Kill/Delete intent가 있으면 이 target에 새 Create/Start를 허용하지 않는다. 이는 이 adapter의 순서 제약이며
전용 root 바깥의 direct runtime 호출을 막는 실제 fence 증명은 아니다.
복구 Kill/Delete는 Create 이력이나 현재 launch source/deadline·원래 spec 파일 부재만으로 막지 않지만,
현재 exact ownership/permission·root pin·동일 내구 이력 조건은 유지한다.

State는 fresh native read이며 새 intent/receipt나 writable journal capacity를 소비하지 않는다. 전체 이력의 integrity는
검사한다. 손상된 journal을 삭제하거나 유효 prefix로 덮어써 읽기를 복구하는 우회는 없다.
독립적인 live currentness는 privileged current_reader가 같은 custody에서 공급해야 한다.
기본 callback·request-supplied bool·새 source 자동 등록·host daemon·API/worker wiring·OS deadline 설치는 없다.

## 실제 시험 결과

최종10파일 수집/실행/통과410/410/410·67.48초·exit0·실패/오류/건너뜀0·경고2다. 신규55건이다.
전체6,493는1.50초 수집만이며 전체 회귀/고정 RC 통과가 아니다. 선행47통과를 합산하지 않는다.
초기167통과/FD assertion1실패, profile re-export 누락의47 fixture 오류와 중간250통과/47오류는 최종 수용에 더하지 않는다.
FD assertion은 native FD가 늘어난 것이 아니라 다른 SQLite 시험 fixture의 cyclic GC로 기준 수가 줄어든 경우였다.
기준 측정 전에 GC를 수행하도록 보정했고 최종의 exact FD equality를 유지했다.
Ruff/format6·mypy4와 diff check를 통과했다.

실제 C ELF process와 기존 signed SQLite/EXTRA/flock으로32 thread의 native1회·다른 process와 fork 거절·Known/Unresolved
재시작·Dispatch/Receipt commit 전후 응답 손실·current 권한/소유/source 거절·target/custody/key 변경·capacity에서 fresh
State·escaped lease·불변 trigger와 서명/domain/head/sequence/type/권한 flag 변조를 시험했다.
OS CLI timeout/signal 뒤 Dispatch를 보존하며 native process 종료를 GPU 반환으로 해석하지 않는다.
양성 currentness와 key는 시험 전용이다. 실제 runc/container/노드 권한을 이 시험으로 새롭게 수용하지 않았다.

actual cluster/node exec/config/socket·managed DB·GPU·source key/원래 Secret·회계/Unknown 변경0이다.
새 /tmp PostgreSQL fixture만 썼고 보존35DB는 기동/migrate하지 않았다. 원래 capture receipt/journal·raw/key/outbox/Gap,
SQL/lock63·원본11·동결45를 보존했다. package v0.263·actual image v0.259/schema062를 유지한다.
새 agent1/evidence1 모듈은 미배포다. private JUnit/수집 요약·보존 감사는 /tmp/gp281.zhDhz3에 보존한다.

## 다음 필수 개발과 실제 수용

다음 P1-O3는 현재 allocation/source head를 실제 producer로 읽어 이 custody와 연결하고, controller와 독립적인 OS
deadline 집행을 붙이는 것이다. CPU container Create/Start의 실제 경로·직접 호출 우회·단절/재시작·FD/cgroup/전체
generation을 검증한다. journal Receipt 또는 CLI timeout을 deadline/fence/physical release fact로 변환하지 않는다.

native binary/root/spec/key custody·영속 journal/head·handler 설치/config/reload/restart/rollback의 concrete 영향을
기존 격리 pilot 승인에 대조한다. system/static Pod와 기존 GPU advertiser를 건드리는 전역 변경을 자동 도입하지 않는다.
이미 완료한 읽기/relay/ACK/설치나 동일 승인 질문을 반복하지 않는다.
이어 실제 두 노드의 전체 GPU 반환·사용자 LWS 전체 현재성·같은 실행의 기존 중앙 비영 정산,
지원 GPU 다중 노드·동일 설치 P2/P3·source 고정 전체 RC를 수용한다. 첫 배포판과 목표는 아직 미완료다.
