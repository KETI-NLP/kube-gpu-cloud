# 같은 사용자41 S1의 TLS relay 종료·keyless 복구 — 로컬 수용

2026-10-24 · v0.829 후속 / schema064 · 기준 `3a46f800`.
[앞 프로파일·사용자 구간 연결](client-storage-user-window.md) · [실제 검증 승인 경계](client-storage-inactive-qualification.md) · [검증](../evidence/client-storage-tls-recovery-2026-10-24.json).

## 변경과 계약

이번은 **TEST3파일만 변경**하며 제품/packages·scripts·SQL·lock은 바꾸지 않는다. 새 source/key/worker/journal/권위/회계기를 만들지 않고 기존 S1·publisher/outbox·API·archive/headACK·중앙 Credit 경로를 재사용한다. 앞497개 결과를 최신 시험 수로 재라벨하지 않는다.

[새41 실행 시험](../../tests/test_client_storage_process_restart.py)은 원래 Create/Start의 같은 held-user 구간과 Root/storage graph를 사용한다. 기존 합성 child joint lane은 원래 Read callback에서 Raw COMMIT 전에 새로 구성하며 mapping-context/storage suffix와64link는 같은 표본에 남긴다. 저장된 Raw를 확장하거나 다른 capture의 decode graph를 이식하지 않는다. 원래 Root·mapping ancestry·자식 계보·storage 행의 객체 신원을 해석 후 확인한다. native/OCI/GPU·source 입력은 TEST이며 실제 커널/장치의 수용 증거가 아니다.

[기존 TLS 강제 종료 시험](../../tests/test_mapping_context_process_restart.py)을 그대로 호출하고, [기존 ancestry 검사](../../tests/test_mapping_context_child_s1_delivery.py)의 기본39 타입 검사는 유지한 채 명시41 타입도 검사한다. 같은 S1에서 파생한 중간 Raw fragment의 실제 중앙 COMMIT 뒤 HTTP 응답을 보류하고 그 시험의 정확한 relay Popen 자식만 SIGKILL한다. 사용자/GPU/observer·DB/host 서비스는 종료하지 않는다. 부모 outbox 연결은 exec 전에 닫고, 새 relay에는 원래 public registration·시험용 transport token·TLS CA만 주며 source/observer signing key·capture/holder·FD는 주지 않는다.

## 신규8사례와 실제 로컬 동작

직접 소유/기존 actor 두 경로 각각 네 복구 조건을 검증한다.

- 정상: 종료된 relay를 재사용하지 않고 새 공식 CLI2개가 같은 SQLite/outbox에서 경쟁한다. 중간 중앙 receipt를 먼저 찾고, 원래 서명/Raw를 재표본·재서명·중복 중앙 쓰기 없이 끝까지 복구한다.
- 현재 권한 철회: 실제 중앙 source 철회 뒤 새 CLI는401로 거절되고 기존 ACK/Raw/receipt·비영 Credit은 유지된다. 철회됐다고 자원을 반환한 것으로 올리지 않는다.
- 잘못된 CA pin: 새 CLI는 TLS 요청 전 거절되며 로컬 Raw/ACK를 변경하지 않는다. 같은 원래 CA로 실행한 새 CLI2개는 복구한다.
- archive 원문 유실: 중앙 COMMIT된 바로 그 Raw fragment의 확인된 archive object만 새/tmp 시험 디렉터리로 일시 이동한다. 새 CLI가503으로 거절되고 추가 POST·ACK/receipt·비영 hold/원장 변경이 없는지 확인한다. finally에서 같은 원문을 원래 위치에 돌려놓은 뒤 새 CLI2개가 복구하며 전체 archive를 다시 export/검증한다.

서명 Raw/배치 envelope·원래 S1 bundle·이미 커밋된 중앙 prefix/receipt는 종료·복구 전후 동일하다. 최종 반복 CLI는 delivered0이며 pinned TLS host/SNI도 같다. 기존 중앙 ledger/credit_holds/reservations/quota_buckets와 비영 hold는 모든 경로에서 불변이다. ACK·archive·관측 Planned 종료는 물리 반환·전체 RM ref/GSP·독립 backing/end/fence 또는 정산 권위가 아니다.

## 명시 archive 재검증과 초기 실패

초기 예비2에서 정상 relay 복구1은 통과했고 archive 유실1은 실패했다. 재사용한 시험의 기본 CLI 호출에는 `--verify-archives`가 없어 ACK 메타데이터 전달만 성공했기 때문이다. 이 성공을 현재 archive 원문 수용으로 해석하지 않는다. 기존 제품은 선택적 archive read-back/witness 계약이며, 이미 witness가 있는 outbox는 재검증을 계속한다.

제품 기본값을 바꾸거나 검사를 완화하지 않았다. 이번 **내구·현재성 수용 시험의 공식 CLI 호출은 첫 relay부터 `--verify-archives`를 명시**한다. 원래 archive 원문/서명·witness 검증을 한 뒤에만 ACK를 진행한다. 이 조건으로 archive 유실503·같은 원문 복원 후 재개 사례를 별도 확인하고, 소스 고정 뒤 신규8과 기존 관련14를 다시 실행한다. 예비 실패/통과는 숨기거나 최종 결과에 더하지 않는다.

## 최종 관련 결과·보존

수정 후 같은 **4285파일 SHA**의 new8·legacy14 두 독립 실행을 결속했다. **3전체파일22수집/22실행/22통과(신규8)**·66개 setup/call/teardown 통과·두 원래 pytest/driver exit0·실패/오류/skip0이다. JUnit 합계1729.480초는 병렬 실행 전체 경과 시간이 아니며 pytest wall은 각각700.82/1031.07초다. 경고는 두 실행 각각 기존 FastAPI/Starlette2개다. 전체 프로젝트 전수/최종 RC 또는 이전497개 재실행은 아니다.

초기2의1통과/1실패·exit1과 옵션 수정 확인1통과·exit0은 원본 그대로 보존·최종에 합산0이다. 초기 실행도 source 전후 동일했고, 실패 후 제품 기본값/계약을 바꾸지 않고 TEST 호출에 원래 archive 재검증 옵션만 명시했다. 최종 source 전후/두 cohort가 같고 새/tmp PostgreSQL 정상 teardown·잔여 pidfile0이다. Ruff check/format3파일·diff의 정적3검사도 통과했다. 제품 변경0이므로 새 mypy 실행으로 과거 결과를 표시하지 않는다. 이후 문서9개만 갱신·검증하며 최종 TEST bytes는 유지한다.

원본 감사는 `/tmp/gp-storage-tls.HxIOeaNJ/audit-result.json`, SHA `6dd430a9ef00c1b31220c0586e00d9fd814271a3db448b9cbb4e5cef219f9d98`/42참조다. collection·66 report·JUnit·원래 PID/birth/exit·source 전후 SHA·초기 반례/수정과 최종 실행을 결속한다. /tmp 보존은 영구 backup/RPO 수용이 아니다.

기존 동결/전달/사용자 구간 감사63/51/97참조를 각각 재검증했다. 제품·scripts·SQL001..064·uv.lock·원본11·동결45·역사 Raw/Gap·Unknown/Credit/slot과 기존 설치물은 보존했다. 이번 실제 cluster/helper·BPF/perf/arm·GPU/source·설치/서비스/노드·원래 DB 작업0이다. 기존35DB는 접근/시작/migrate/신호하지 않았다. 거절된 원격 전달의 재시도·완료62/notrace4/reset 반복0이며 동결 packet을 최신 전체 release로 재라벨하지 않는다. 첫 배포판은 미완료다.

## 미완료 조건과 다음 개발·시험

이 결과는 실제 로컬 TLS/CLI exec/SIGKILL/API/새 PostgreSQL·원문 복구 수용이며 실제 pilot·GPU/source attestation·센서 재시작·정산 수용은 아니다. same-user Root/child/storage 입력이 합성이라는 한계를 유지한다. 원래 Gap/Unknown을 새 source/SQL/timeout으로 해제하거나 과거 누락을 소급 증명하지 않는다.

다음은 최신41 wire/profile/사용자 경로를 공식 offline 공급물·격리 로컬 설치에서 수용하는 작업이다. 현재 공식 release import probe는 과거 driver 중심42개이며 새 storage/history/사용자 구간 모듈의 실제 설치 import·명시 profile/mode·frame/무권위 검사를 직접 다루지 않는다. 기존 schema062 import 계약은 보존하고 최신 경로만 보완해 wheel-only·정확 payload 검증과 결속한다. 별도 정확한 승인 범위의 실제64 단회 비활성 link/miss/map-ID/자기 FD 복귀와 같은 실제 user/source/epoch/holder의 S1/Raw/archive/headACK/재전송·재시작/current 수용은 여전히 필요하다. 완료62·보호 notrace4·GPU reset과 거절된 원격 전달을 반복하지 않는다.

동일 실행의 qualified deferred GSP·독립 allocation/backing/공유·위임/FD-VMA/end/fence·기존 중앙 비영 usage/release·원장·Credit·지원 다중노드 학습/추론·진척/ETA/stop/drain이 필수 잔여다. 같은 P2 offline/TLS/분리 역할/migrate→owner bootstrap→check/공식 API·CLI·worker 사용자여정/제한 자격/복구→P3 지원 범위·동시/in-flight·민감 공동복구/RPO-RTO·고정 RC 최종전수까지 첫 배포판 목표를 유지한다.
