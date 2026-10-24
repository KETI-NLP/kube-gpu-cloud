# 같은 S1 중간 조각의 relay 프로세스 강제종료·CLI/TLS 복구 — 로컬

2026-10-24 · v0.829/schema064 · 기준 `9967f2bf10af90b9d3191bae54375a24eb802ba7`.
[검증](../evidence/mapping-context-relay-process-restart-2026-10-24.json) · [현재 상태](status.md).

## 복구 CLI 후속 보정 — 2026-10-24

[원래 outbox만 재개하는 CLI](observation-outbox-cli-existing-recovery.md)에서 누락/불완전 저장소의 암묵적 생성·보정 결함을 수정했다. 아래71은 당시 소스의 이력이고, 같은6전체파일71개도 새 소스의 관련9전체파일168개 안에서 다시 실행했다. 새 실제 source/GPU 권위나 보유 관측자 복구를 뜻하지 않으며, 새3d7913d9 공급은 아직 남는다.

## 남아 있던 검증 공백과 변경

[기존 자식 S1 전달](mapping-context-child-s1-delivery.md)은 중간 Raw 조각의 중앙 COMMIT/응답 유실 뒤 같은 OS process에서 `ObservationOutbox`를 닫았다가 열었다. 이는 실제 relay process 소멸 뒤의 CLI 초기화·파일 재개·TLS/현재 자격 검사를 증명하지 않았다. 새 [시험](../../tests/test_mapping_context_process_restart.py)은 기존 child fixture/공식 publisher·outbox/CLI·TLS/중앙 API·archive를 재사용하며 별도 recovery worker/source/journal/회계기를 추가하지 않는다. 제품과 기존 TEST는 바꾸지 않았다.

새 TEST1파일/6사례로 중앙의 중간 Raw 조각 COMMIT 직후 자기 relay 자식만 SIGKILL하고, signing key/관측 FD 없는 새 공식 CLI 두 개의 경쟁 재전송·lookup-before-retry·archive byte 복원·비영 Credit/원장 불변을 검증했다. source 철회 뒤 새 CLI는401, 잘못된 CA pin은 네트워크 전 거절되며 local ACK/원문과 중앙 prefix가 보존된다. 직접/설치 actor의 kernel/OCI/current/사용자 S1 양성은 TEST이고, TLS bridge는 실제 local socket→TEST proxy→실제 API TestClient/새/tmpPG다. 실제 pilot/source/GPU·물리/정산 수용은 아니다.

## 실제 수행한 로컬 연속 경계

1. TEST kernel/OCI/current/holder port의 원래 Create/Start·자식 계보→같은 실제 로컬 signed S1 Raw COMMIT→Planned Close→기존 publisher copy를 수행한다. native/hash/서명 원문은 수정하지 않는다.
2. 부모의 writer SQLite 연결을 닫고 `close_fds=True`의 새 exec로 공식 `gpu_platform_agent.observation_outbox flush`를 실행한다. CLI에는 public registration·source transport token·TEST 공개 CA만 전달한다. source/native signing key·capture 객체·관측 FD·보유 사용자 신원은 전달하지 않는다. `installed=True`는 원래 actor 설치 TEST fixture이며 새 offline wheel/pilot 설치라는 의미가 아니다.
3. 중간 Raw 조각의 실제 API transaction이200을 반환한 뒤 TEST TLS bridge가 HTTP 응답을 보류한다. 중앙 커밋 완료와 자식 생존을 확인한 다음 **정확 Popen 자식만 SIGKILL**하고 원래 handle에서 `-SIGKILL` 종료를 확인한다. 시간 초과를 사망이나 성공으로 해석하지 않는다. OS/서비스/관측자/DB/다른 프로세스는 중지하지 않는다.
4. 새 keyless reader로 local 원문/envelope 불변과 해당 조각 ACK 부재를 확인한다. 중앙에는 같은 조각까지 원래 receipt가 있지만 Raw는 아직 불완전하다. 새 CLI 두 개를 동시에 실행해 기존 receipt를 먼저 조회하고 그 조각을 다시 POST하지 않는지, ACK가 원자적으로 한 번만 늘어나는지 검증한다. 나머지 미수신분의 동시 동일 POST는 기존 중앙 멱등성으로 처리한다.
5. 기존 archive intent/verify/export로 모든 S1 조각을 복원한다. 같은 Raw bytes·Planned End·원래 S1 bundle 불변을 확인하고 또 다른 새 CLI의 `--verify-archives`가 업로드/추가 ACK 없이 완료되는지 검사한다.
6. 별도 두 failure 분기는 같은 강제종료 뒤 source를 공식 API로 철회하거나 CLI의 CA pin만 틀리게 한다. 철회는401/현재 decision RevokedOrSuperseded·새 ACK/중앙 prefix 변경 없음, CA 거절은 TLS 네트워크 전 실패·소스/ACK 불변이다. 불확실성 자체를 quarantine/Unknown 해제·자동 재서명/새 source로 바꾸지 않는다.

각각 직접/설치 actor 두 양상에서 실행했다. CPU TEST decoder/생성 Raw 양성과 실제 local exec/SIGKILL/SQLite/loopback pinned TLS/API TestClient/새 PostgreSQL/archive를 구분한다. live API deployment·실제 native source 재시작·holder 복구·GPU 사용·독립 물리 권위·P2 공식 사용자 여정 수용은0이다. TLS bridge는 시험 fault injection이며 새 제품 proxy나 배포 경로가 아니다.

## 최종 시험과 보존

동일4224파일 SHA의 중복 없는1+18+18+17+17 분할로 **6전체파일71수집/71실행/71통과(신규6)**·213phase·원래pytest5/driver5 exit0을 확인했다. 앞서 시작한 단일1은 같은 소스로 나머지70과 중복 없이 포함했고 예비/과거85·495를 더하지 않았다. 전체 프로젝트 수집/전수 실행0·정적4 통과·새/tmpPG 정상 teardown/잔여0이다. 제품897/b310209f·기존TEST·wire·SQL64/lock 변경0이므로 공급/설치/중앙CAS/62를 반복하지 않았다.

| 원래 실행 | 수집/실행/통과 | phase | JUnit초 | warning |
| --- | ---: | ---: | ---: | ---: |
| candidate | 1/1/1 | 3 | 127.080 | 2 |
| related-1 | 18/18/18 | 54 | 561.254 | 2 |
| related-2 | 18/18/18 | 54 | 403.742 | 2 |
| related-3 | 17/17/17 | 51 | 423.017 | 2 |
| related-4 | 17/17/17 | 51 | 448.754 | 2 |

분할 시간의 합을 실제 경과 시간으로 표시하지 않는다. 최초 단일1과 뒤70은 같은 소스이며 모두 실제 실행했고 nodeid 집합이 원래 전체71 수집과 같다. 새 시험의 실패를 숨기거나 기존 guard를 바꾸지 않았다. 이전 통과 수를 가산하지 않는다. `source-before/after`는 각 실행의 동일4224파일을 결속한다. 새/tmpPG session fixture는 정상 정리했으며 보존35DB를 시작/조회/migrate/중지하지 않았다.

실제 GPU 사용료 시험이 아닌 **별도 합성 실행의 비영 Credit hold**를 보호 회귀로 사용했다. 네 표 ledger/credit_holds/reservations/quota_buckets 전후 동일을 실제 새 DB에서 확인했다. 중앙 usage/release·원장·Credit와 현재 권한·CAS·멱등성·불변 이력/원자 회계·감사를 변경하지 않았다. source 철회는 자기 TEST source에만 적용하고 운영 source365/키·역사 Raw/Gap·Unknown·Credit·호출slot에는 접근하지 않았다.

감사 `/tmp/gp-s1-process.lahuHGyO/audit-result.json` SHA256 `52046db1cec296849889dceaf8a1c9c29b459ce62f2e1a141ad0bfc95d26835c` / 115참조가 collection/phase/JUnit/원래PID·birth/terminal·전후SHA/정적 결과를 결속한다. 직전 공급 감사685참조도 byte/SHA 일치를 재확인했다. 새로운 실제 클러스터/current/DB149 조회는 하지 않았으며 이전 actual 측정을 이번 검증으로 표시하지 않는다. SQL001..064/uv.lock/원본11/동결45와 전체 기존 tracked 파일을 보존했다.

## 다음 개발·시험

**다음 필수 P1-O3/R2:** 같은 실제 사용자/source/epoch/holder 실행창의 원래 S1/Raw/archive/headACK/유실·재전송·재시작/current와 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence를 연결·검증한다. relay exec 복구를 원래 센서/holder 복구로 확대하지 않는다. 독립 backend 적격성 없이 새 LWS/Unknown을 만들거나 옛 Gap을 소급 증명하지 않는다. 기존 중앙 비영GPU 정산/다중노드→동일P2 공식 API/CLI/worker 여정→P3 무결성/공동복구/RPO-RTO/동시·in-flight/최종전수/RC가 필수 잔여이며 **첫 배포판 미완료**다.

계획된 관측 종료와 연속 관측을 구분하고 API404·Pod 종료·누락·ACK·새 프로세스의 성공만으로 물리 반환/fence를 추정하지 않는다. 적격 증거로 정산한 해당 실행 외 과거 Unknown을 SQL/timeout/새 프로젝트로 해제하지 않는다. 제품897이 그대로이므로 완료한 offline 공급·비활성 설치·62link·중앙 CAS를 다시 진행 실적으로 반복하지 않는다.
