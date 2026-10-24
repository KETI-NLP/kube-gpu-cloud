# 41-frame 저장소 진단의 기존 S1·Raw·중앙 전달 연결 — 로컬 수용

2026-10-24 · v0.829 후속 / schema064 · 기준 `cc817561`.
[검증](../evidence/client-storage-s1-delivery-2026-10-24.json) · [앞 collector](rm-client-storage-collector.md) · [별도 실제 검증 승인 경계](client-storage-inactive-qualification.md).

## 계약과 구현

기존 [GSP 진단 계약](../../packages/evidence/src/gpu_platform_evidence/runtime_gsp_diagnostic.py)에 명시 `CLIENT_STORAGE_MODE = rm-native-client-storage-context-candidate-1024`를 추가했다. 기존39 frame/358992byte + public counter64byte/public row2048byte의 **41 frame/361104byte**를 같은 base64·고정 크기·기존 서명/fragment 상한으로 전달한다. 전역 크기 제한을 늘리거나 기존35/37/39 또는 미등록42를 호환/정규화하지 않는다.

metadata는 기존 단일 getter4 뒤 **index41·42의 free-return/free-entry**와 원래 Root/VMA suffix를 합한64link만 받는다. 기존62 부분은 기존 validator를 재사용하고 추가2도 기존 단일 link validator로 검사한다. 정확한 kind/순서·전체 program/link ID 유일성·같은 prior ID/tag·miss 비감소를 유지한다. 비영 miss는 Raw에서 지우지 않는다. 추가 public 행에는 pointer가 없고 원래 private history를 새 Raw로 내보내지 않는다.

제품 수정은 이 공용 계약 **1모듈**이다. 기존 source 신원/CAS·`OriginalGSPRawJournal`·signed S1·publisher·ObservationOutbox·API·archive·head/ACK·중앙 회계 경로를 그대로 사용한다. 새 source/key/journal/table/회계기나 SQL·기존 Raw 이력 변경은 없다. **전달 계약 수용과 live sensor 활성화는 다르다.** 새 mode는 `OriginalRMHistoryCapture.PROFILES`/CLI·사용자 process-window 목록에 등록하지 않았으며 실제 collector를 arm하거나 새 source를 발급하지 않았다.

## 같은 원문을 따라 실행한 로컬 시험

[공용 합성 fixture](../../tests/client_storage_fixtures.py)는 새 원래39와 CPU producer의 새 public2를 한 번에 구성한다. 과거 Raw에 덧붙이거나 실제 서명 원문을 다시 쓰지 않는다. native/cgroup/원래 사용자·actor 및 GPU 입력은 명시 TEST이며 물리 수용으로 쓰지 않는다.

- [wire16](../../tests/test_client_storage_wire.py): 실제 서명·단편 상한/완료 전 Raw 비공급·mode/64link 순서/identity/miss 실패·기존 모드의 새 frame 거절을 검증했다.
- [S1 14](../../tests/test_client_storage_s1.py): 기존 direct/V2 fixture의 같은 signed S1에서 source/실행/epoch/cgroup scope를 유도하고 Read intent→원래 Raw COMMIT→같은 Root 객체 해석 순서를 확인했다. COMMIT 응답 유실은 원래 Raw/서명을 재사용하고 센서를 두 번 읽지 않는다. 의미 오류·비영 miss·불안정·current 상실은 원래 Raw와 Gap/ScopeLost를 보존하며 재해석으로 회복하지 않는다.
- 같은 S1의 두 연속 사례는 **그 원래 bundle**을 기존 publisher→outbox→실제 로컬 API/새 PostgreSQL→archive/head/ACK로 보냈다. Raw hash로 고른 중간 fragment COMMIT 응답을 잃은 뒤 signing key 없는 기존 outbox 재개·receipt lookup·archive export가 정확한 원문/서명을 복원했다. 해석 후 Raw·원래 S1 bundle은 변하지 않았고 비영 Credit hold/예약/quota/원장은 동일했다.
- [API 전달6](../../tests/test_client_storage_delivery.py): 동시 중복·순서 뒤바뀜/CAS·불변 receipt·부분 ACK·현재 source 철회·잘못된 prefix의 원래 ACK 보존을 기존 시험으로 수용했다.
- [cold CLI5](../../tests/test_client_storage_cli_recovery.py): 기존 실제 로컬 HTTP fixture와 공식 CLI를 재사용했다. 중간 Raw 응답 유실 뒤 새 keyless CLI2개가 receipt 조회에서 겹쳐 재전송했다. 첫/끝 fragment의 철회401·archive 유실503은 ACK/Raw/비영 hold를 보존했고 archive 복구 뒤 재개했다. 실제 새 relay 프로세스 시험이지 원래 센서·커널/클러스터 재시작 수용은 아니다.

Root/free 관측·signed S1·archive 또는 ACK가 성공해도 source attestation·전체 native ref/GSP·독립 backing/end/fence·물리 반환/정산 권위는 생기지 않는다. 모든 관련 authority/accounting flag는 false다. 해당 실행의 적격 중앙 정산 없이 hold/quota를0으로 만들지 않았다.

## 최종 결과·실패 이력·보존

동일 **4278파일 SHA·14전체파일265수집/265실행/265통과(신규41)**·795phase·JUnit534.703초·pytest wall538.31초·원래 pytest/driver exit0·실패/오류/skip0이다. 경고3은 기존 FastAPI/Starlette2와 기존 fork 시험의 다중 thread deprecation1이다. 전체 프로젝트 수집/전수 시험이나 최종 RC가 아니다.

최초 제한 환경34는16통과/18setup오류·exit1이었다. 같은 소스의 로컬 socket 허용 실행35는 통과했다. 추가 연속2는 실행 중 새 TEST 파일 추가 때문에 전체 source snapshot이 달랐으므로 최종으로 쓰지 않았고, cold CLI5도 예비다. 이35/2/5·초기16·이전375/868을 최종265에 가산하지 않았다. 코드 고정 후 전체 관련14파일을 다시 실행해 source 전후 동일·전체 setup/call/teardown 통과·새 `/tmp` PostgreSQL 정상 teardown/잔여 pidfile0을 확인했다. 기존35DB는 시작/migrate/신호하거나 접근하지 않았다.

Ruff check/format8파일·mypy1모듈·diff의4검사도 통과했다. 별도 대조에서 기존 **34 mode**의 frame 크기·encoded bytes·decoded bytes와 각 기존 fixture metadata의 수용/거절 결과가 `cc817561`와 같았다. [감사](../evidence/client-storage-s1-delivery-2026-10-24.json)의 원본은 `/tmp/gp-storage-wire.KLotRHmj/audit-result.json`, SHA `a440df5012b7c8328cbb9ac729f942483476139c9afa051a7b8f70a15419a5c6`/51참조다. 원래 collection/phase/JUnit/exit·소스 SHA·초기 setup 실패·compatibility/pending 대조를 결속한다. `/tmp`는 영구 backup/RPO 수용이 아니다.

이번 원격 cluster/helper·BPF/perf/arm·GPU/source·DB·설치/서비스/노드 작업0이다. SQL001..064·uv.lock·원본11·동결45·역사 signed Raw/Gap·Unknown/Credit/slot은 보존했다. 완료62/실패notrace4/reset 반복·새 회계기/권위·과거 누락의 소급 증명0이며 첫 배포판은 미완료다.

## 승인 대기 전달물과 다음 필수 작업

앞 증분의 **15-module/906 payload 비활성 검증 packet과 qualification 코드 bytes는 그대로**이며 이전 감사63참조도 재대조했다. 아직 명시 승인을 받지 않았고 실제 전달/장착0회다. 우회·재시도·새 packet 자동 교체를 하지 않았다. 그 동결 packet에는 **이번 새 evidence wire 변경이 없다**. 향후 허용된 해당 component 검증을 최신 전체 source·41 전송·release 검증으로 재라벨하지 않는다. 실행 전 새 HEAD/current/정확한 packet과 component/dependency 차이를 대조해야 한다.

다음 **P1-O3/R2**는 closed41 capture profile/actor/typed-retain·같은 held-user cut·현재 권한/CAS·동일 Root parse와 실패/재시작을 기존 경로에 결속하는 로컬 구현이다. 별도로 명시 승인된 고정 범위의 단회 새64 비활성 장착·miss/map-ID/FD 복귀가 남는다. 이후 최신 wire 포함 공식 공급/설치·실제 같은 user/source/epoch/holder의41 S1/Raw/archive/headACK/재전송/복구/current를 수용한다. 합성 fixture로 실제 arm·source·물리 권위를 획득하지 않는다.

같은 실제 실행의 qualified deferred GSP·독립 allocation/backing/공유·위임/FD-VMA/end/fence·기존 중앙 비영 usage/release·원장·Credit·지원 다중노드 학습/추론·진척/ETA/stop/drain도 필수다. 동일P2 offline/TLS/분리 DB 역할/migrate→owner bootstrap→check/공식 API·CLI·worker 사용자여정/제한 자격/복구→P3 지원 범위·동시/in-flight·민감 공동복구/RPO-RTO·안정 RC 최종전수까지 전체 목표를 유지한다.
