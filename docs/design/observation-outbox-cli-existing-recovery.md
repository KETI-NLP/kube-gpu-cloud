# 복구 CLI는 원래 outbox만 재개한다

2026-10-24 · v0.829/schema064 · 기준 `6c9444cff41f8da2d4315448d0d02aac06fe955b`.
[검증](../evidence/observation-outbox-cli-existing-recovery-2026-10-24.json) · [현재 상태](status.md).

## 공식 공급 후속 수용 — 2026-10-24

[offline·Spark 비활성 설치](outbox-cli-offline-inactive-acceptance.md)에서 새3d7913d9/897을 새prefix에 공급하고 설치된 CLI16과 관련511통과를 수용했다. 아래 미공급 문장은 당시 이력이다. 중앙9b591ea4/CAS·62는 그대로이며 운영relay 전환·실제 원래 source/S1·독립 backing/end/fence·GPU 비영 정산은 계속 미완료다.

## 확인한 결함과 최소 보정

공식 outbox CLI의 status/flush가 원래 저장소를 생성 가능한 mode로 열어 누락·빈 DB·scope/선택 archive schema 유실을 빈 정상 상태로 보정하는 결함을 실제 CLI red10으로 재현했다. 기존 existing_only 경로를 사용해 저장소/원문/등록/schema를 생성·수리하지 않고 로컬 실패를 중앙 통신 전에 거절하도록 제품1모듈만 보정했다. 상대 CLI 경로와 명시적 writer bootstrap·정상 빈 outbox는 유지했다. 새 권위·wire·schema·회계기·physical gate는 없다.

`observation_outbox.main()`은 status와 flush 두 작업만 제공하고 signing key를 받지 않지만 `ObservationOutbox(directory, registration)`의 writer/bootstrap 기본 mode를 사용했다. 원래 directory/SQLite가 없어도 mkdir/create/schema/scope를 만들고, 비어 있는 schema/scope 또는 선택 archive 표가 빠지면 이를 추가했다. 중앙 catalog가 빈 TEST source일 때 flush도 retained0/acknowledged0의 정상 응답으로 끝났다. 물리 반환 권위가 발행된 것은 아니지만, 복구 경로가 원래 내구 자료 유실을 정상 빈 tail로 숨길 수 있었다.

[기존 제품 모듈](../../packages/agent/src/gpu_platform_agent/observation_outbox.py)의 CLI 호출만 `existing_only=True`로 바꿨다. 기존 owner-private·단일 regular file·정확 schema/registration·journal mode·retained raw/envelope 검증을 재사용한다. 상대 CLI 경로는 `.absolute()`로 유지하며 `.resolve()`로 다른 canonical 대상을 채택하지 않는다. 새로운 경로 race 방어를 구현했다고 주장하지 않는다. 누락/불완전 로컬 자료는 GET/POST/ACK/quarantine 전에 거절하고 그대로 보존한다. private token/CA의 기존 사전 검사는 유지한다.

명시적 writer/bootstrap constructor와 original signer의 existing_writer 계약은 그대로다. 실제 생성이나 승인된 schema upgrade가 필요한 writer가 담당할 일을 status/복구가 대신하지 않는다. 정상 empty outbox도 이미 writer가 원래 scope/schema를 만들었다면 status/flush할 수 있다. 새 batch/ACK를 성공의 필수 조건으로 추가하지 않았다. 기존 SQLite의 원자 crash recovery나 ACK 검증을 막는 변경도 아니다. 여기서 차단하는 보정은 애플리케이션의 암묵적인 schema/scope 생성이다. 직접 SQL 수리 CLI·새 key/source·re-sign·자원 재생성·임의 fallback을 추가하지 않았다.

## 실패 재현·정상 호환성과 최종 회귀

새 [시험](../../tests/test_observation_outbox_cli_existing.py)은 실제 별도 CLI exec와 자기 새 /tmp SQLite/loopback HTTP만 사용한다. absent directory, absent database, empty database, missing scope, missing archive 표 각각 status/flush의10경계를 검사한다. 실패 때 inode/mode/전체 bytes와 파일 집합 불변·stdout 성공 없음·central I/O0을 요구한다. snapshot은 시험의 현재 원래 파일 범위만 비교하며 외부 자료를 탐색하지 않는다.

정상6은 absolute/relative 경로의 status(empty/retained2)·flush(empty)를 검증한다. writer 생성은 그대로 가능하고 재개한 reader의 private_key는 None이다. 정상 status/빈 flush도 파일 bytes를 바꾸지 않는다. 실제 TLS와 nonempty 재전송·중앙 receipt/archive·철회·경쟁은 기존 회귀 파일에서 검증한다.

red는16수집/16실행 중 **10실패/6통과**, pytest/driver exit1이었다. 제품 보정 전 실패 원문을 보존했다. 보정 후 예비16통과를 확인하고 같은 안정 소스에서 아래 전체 관련 회귀를 새로 실행했다. 예비16이나 과거71/495를 더하지 않는다.

고정4227파일 SHA의 **9전체파일168수집/168실행/168통과(신규16)**·504phase·중복 없는42×4·원래pytest/driver4 exit0·정적5 통과다. 긴 ID의 OS argv 제한으로 미기동한 분할1/4만 같은 ID를 파일로 선택했고 이미 실행 중인2/3은 재시작하지 않았다. 원래 coordinator exit1/E2BIG·red16중10실패/6통과·예비16통과를 보존하고 최종 수에 가산하지 않았다. 전체전수0·새/tmpPG 정상 teardown/잔여0·실제 cluster/GPU/source/DB149 작업0이다.

| 실행 | 수집/실행/통과 | phase | JUnit초 | warning | 선택 |
| --- | ---: | ---: | ---: | ---: | --- |
| final-1 | 42/42/42 | 126 | 400.799 | 2 | file |
| final-2 | 42/42/42 | 126 | 566.626 | 2 | argv |
| final-3 | 42/42/42 | 126 | 531.897 | 2 | argv |
| final-4 | 42/42/42 | 126 | 394.288 | 2 | file |

원래9파일168 ID를 collection index mod4로42개씩 나눴다. 기존 두 parameter ID는131169/131174byte여서 OS 단일 인자 상한을 넘었다. 원래 coordinator의 E2BIG/exit1은 보존했다. 분할1/4는 pytest가 시작되지 않았으며 같은42 ID를 private JSON에서 선택하는 보조 plugin으로 실행했다. 계속 살아 있던2/3은 원래 handle/driver를 유지했다. 최종 네 nodeid 집합은 중복0·누락0이며 원래 full collection168과 같고 setup/call/teardown504 모두 passed다. ID를 줄이거나 해당 경계 입력을 생략하지 않았다. 분할 시간 합을 실제 경과 시간으로 쓰지 않는다.

기존 같은 S1 자식/손자·Raw COMMIT/응답 유실·relay SIGKILL→새 CLI·고정 CA/TLS·철회·archive 재조립·동시 ACK/복구·backup/restore/변조·중앙 head/receipt rollback·비영 Credit/원장 불변도 회귀했다. 원래 kernel/OCI/holder/source의 양성은 TEST port다. 실제 로컬 SQLite/exec/HTTP/TLS/API TestClient/새 PostgreSQL/archive와 실제 pilot 수용을 구분한다. 새로운 실제 cluster/BPF/GPU/source/DB149 조회·운영 Unknown/Credit/slot 변경·보존35DB 접근은0이다.

정적 Ruff/format2파일·mypy 제품1모듈·diff·bytecode 비쓰기 compile2파일의5단계가 통과했다. 새 /tmp PostgreSQL fixture들은 정상 teardown/잔여0이다. 감사 `/tmp/gp-outbox-cli.Jm5gUWD9/audit-result.json` SHA256 `8471e7b8afd1dd1e099ac7f5cf37e54e033021714da9617829f32a0365ceb6d1` / 118참조가 원래 collection/phase/JUnit/PID·birth/terminal·전후4227 SHA/초기 실패/실행기 오류·정적 결과를 결속한다. 직전 relay 감사115참조도 byte/SHA 일치를 확인했다. SQL001..064/uv.lock/원본11/동결45·역사 signed Raw/Gap을 보존했다.

## 공급 상태와 다음 개발·시험

현재897 중 `gpu_platform_agent/observation_outbox.py` 하나만 기존 b310209f 공급물과 다르며 새 payload SHA는 `3d7913d95a3d395b6b5c6e9b461614fc86f7aa4e6c3fbe0cc822810f56627f98`다. 기존 Spark b310209f prefix/중앙9b591ea4는 이 CLI 보정 전의 설치다. 이번 wheel/image/host 설치·중앙 CAS·장착/arm은0이며 개발 보정을 실제 설치된 것으로 표시하지 않는다. wire/parser·센서/native·중앙 usage/release/원장/Credit는 변하지 않았다.

**다음 개발·시험:** payload897 중 outbox CLI1모듈만 달라진 새3d7913d9의 공식 실행측/relay 공급·설치 호환성을 영향에 맞게 수용한다. 기존 Spark b310209f/중앙9b591ea4는 보정 전이며 중앙 parser/wire·회계/장착 코드는 같아 CAS/62를 자동 반복하지 않는다. 필수 P1-O3/R2의 같은 실제 사용자/source/epoch/holder S1/Raw/archive/headACK/복구·적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence·기존 중앙 비영GPU 정산/다중노드→동일P2 공식 사용자여정→P3 무결성/공동복구/RPO-RTO/동시·in-flight/최종전수/RC가 남는다. Unknown/옛 Gap 우회0·**첫 배포판 미완료**다.

API404/Pod 종료/누락/ACK/timeout·합성 fixture를 GPU 물리 반환/fence로 해석하지 않는다. 새 source로 옛 Gap을 보정하거나 Unknown 예약·Credit·호출slot을 SQL/timeout/새 프로젝트로 해제하지 않는다. 이 보정은 누락 자료를 더 엄격한 권위로 만드는 것이 아니라 원래 자료가 없다는 사실을 숨기지 않는 복구 경계다.
