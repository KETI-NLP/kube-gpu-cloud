# 41-frame 진단의 원래 actor·사용자 실행 구간 연결

2026-10-24 · v0.829 후속 / schema064 · 기준 `f918f697`.
[앞 전달 계약](client-storage-s1-delivery.md) · [실제 검증 승인 경계](client-storage-inactive-qualification.md) · [검증](../evidence/client-storage-user-window-2026-10-24.json).

## 계약과 구현

명시 `runtime-original-rm-client-storage-context-candidate-1024/v1`만 기존 `OriginalRMHistoryCapture.PROFILES`에 추가했다. 기본 프로파일·기존32개 선택·기존19개 사용자 구간 매핑은 바꾸지 않는다. mode는 앞 증분의 명시41 frame/361104byte·64link 그대로이며 wire bytes와 전역 상한은 변경하지 않았다. 원래 mode 문자열 자체는 profile 선택자로 받지 않는다.

기존 같은 actor의 고정 factory/boundary 분기에 `_ClientStorageCapture`를 연결했다. 별도 worker/source·getter·journal·권위는 만들지 않는다. 직접 소유 경로와 기존 FD actor 경로 모두 같은 원래39/단일 getter·저장소6map/free2 collector를 사용한다. 기존 actor rendezvous·현재 권한·owner/TID·map ID·Read/seal/read-once·불확실 종료/소유 정리를 그대로 따른다. 새 프로파일은 명시 opt-in이며 배포된 설치물이나 실행 중 source를 자동 변경하지 않는다.

기존 Raw COMMIT 뒤 정확한 원문에서 한 번만 저장소→mapping/VMA→Root→사용자 lineage를 해석하고 `last_client_storage`를 기존 동일-owner decode pin에 포함한다. 재호출은 원래 graph를 그대로 반환하고, 동등한 두 번째 decode나 교체 객체는 원래 graph로 채택하지 않는다. Raw COMMIT 응답 유실은 센서를 다시 읽지 않는다. 의미 오류·관측 miss/불안정·current 상실은 원래 Raw·Gap/ScopeLost와 소유 정리를 유지하며 새 instance/fork가 이력을 세탁하지 못한다.

기존 v4 held-user 구간 목록에 명시 mode를 추가하고, 원래 Create 완료 callback에서 확보한 같은 process/holder/cut를 재검사한다. `ClientStorageUserView`는 기존 mapping ancestry와 원래 Root 객체를 유지하며, 그 Root가 원래 사용자 구간에 선택된 저장소 행·관측 누락 Root만 전달한다. 같은 ordinal/PID/주소/복제 graph로 join하지 않는다. pre-cut/빈 구간·외부의 동등 Root·옛39에 새 저장소를 덧붙이는 해석은 거절하거나 빈 선택으로 남긴다.

공식 `runtime_first_driver_probe`도 같은 프로파일의 기존 VMA joint layout과 mapping ABI 사전 검사를 거친다. 전체 template/현재 권한과 v2/v3 경계 및 v3의 독립 ALL 필수 조건을 낮추지 않는다. 이 읽기 보고서는 source·Ready·실행/물리/정산 허가가 아니며 실제 collector는 자기 사전 검사를 반복한다.

## 수용 수준과 실패 이력

신규 두 전체 시험 파일은 순수 사용자 선택13개와 원래 S1·직접/actor 사용자 경로40개다. 기존 사전 검사에 새 프로파일20개, derived 계약에 새 mode3개도 포함했다. 기존 derived 시험의 과거13개 고정 기대와 이미 구현된 VMA3개 decoder 매핑 누락은 최신 명시17개 목록으로 보정했다. 이는 제품의 기존 수용 범위를 확대하거나 실패 조건을 완화한 것이 아니다.

시험은 원래 Raw COMMIT→같은 typed graph/held-user cut, current 상실 뒤 ScopeLost·정리, 모호한 Create/Raw 응답·stale CAS, 비영 miss/불안정/의미 tail, 동일 actor 경쟁, 실제 로컬 fork의 부모 graph 미채택과 새 instance의 미복구를 다룬다. fork는 센서 cold restart 수용이 아니며 새 instance는 원래 observer를 복원하지 않는다.

같은 사용자 실행 S1의 두 사례는 그 원문/서명을 기존 publisher/outbox→실제 로컬 API/새 PostgreSQL→archive/headACK로 전달했다. 중간 Raw fragment의 중앙 COMMIT 응답 유실 뒤 keyless outbox가 정확한 원문을 복구했고 비영 Credit hold/예약/quota/원장은 불변이었다. 관련 회귀의 기존 cold CLI5는 실제 새 relay 프로세스·복구/경쟁 시험이지만, 새 사용자 actor나 커널/GPU source의 재시작 검증으로 재라벨하지 않는다.

새 전달 시험의 초기2실패는 목적지 binding을 Create 뒤에 시도한 TEST 준비 오류다. 기존 계약이 올바르게 거절했다. 제품 검사를 풀지 않고 binding을 Create 앞에 옮겼으며 수정된 두 사례를 다시 수용했다. 최초 제한 환경의 setup 오류, 중간 source 변경/예비 실행·초기 mypy의 닫힌 union 타입 진단도 숨기거나 최종 통과 수에 더하지 않는다. 최종 관련 시험은 수정 뒤 소스를 고정해 다시 실행한다.

저장소 free-return·계보·서명·S1·ACK는 전체 RM ref/GSP 완료·독립 backing/end/fence 또는 GPU 물리 반환/정산 권위가 아니다. 순수 decoder의 unqualified/source/authority flag는 변경하지 않았다. 적격 중앙 정산 없이 hold/quota를0으로 만들지 않았다.

## 최종 관련 결과·보존

제품/TEST를 고정한 같은 **4282파일 SHA**의 두 독립 실행(core-fixed53·regress-fixed444)을 결속했다. **19전체파일497수집/497실행/497통과(신규76)**·1491개 setup/call/teardown 통과·JUnit 합계3058.083초·두 원래 pytest/driver exit0·실패/오류/skip0이다. 병렬 실행의 pytest wall은 각각1533.73/1530.71초이며 JUnit 합계를 전체 경과 시간으로 표시하지 않는다. 경고는 core3/regress4이고 기존 FastAPI/Starlette 각2회와 실제 fork의 다중 thread deprecation3회다. 전체 프로젝트 수집/전수 또는 최종 RC는 아니다.

최초 제한 환경31은13실행/13통과·18setup오류·exit1이었다. 예비31/80/61, 새 경로18의16통과/2실패, 수정 중53의51통과/2실패와444통과, 수정 확인2는 모두 보존·최종에 가산0이다. source 전후가 달랐던 예비 결과를 최신 전체 소스의 결과로 올리지 않았다. 수정 뒤 새 두 최종 실행은 같은 source 전후 동일·정상 teardown·새/tmp PostgreSQL 잔여 pidfile0이다.

Ruff check/format16파일·mypy7제품모듈·diff의4검사가 통과했다. 감사 원본은 `/tmp/gp-storage-user.kNLuFgkA/audit-result.json`, SHA `a2c9b6eebd96f1d1546ac0451f6c2cb797caa99caa1ff8f24e9abfb80174a80b`/97참조다. collection·1491 report·JUnit·원래 PID/exit·소스 전후 SHA·예비 실패·보존 대조를 결속한다. 시험 이후에는 문서9개만 갱신·검증하며 제품/TEST bytes는 유지한다. /tmp 증거 보존은 영구 backup/RPO 수용이 아니다.

별도 대조는 기존 wire 전체 bytes·32개 capture profile·19개 held-window 매핑을 보존했음을 확인했다. 기존 미결속41/v1 process payload도 기존 validator와 현재 validator에서 같은 v1/all-false로 수용하며 새 v4 구간/권위로 승격하지 않는다. 앞 동결 감사63참조와 전달 감사51참조도 재검증했다. 원격 동결 packet 자체와 qualifier bytes는 보존·승인 미수신/재전달0이다. overlay15 중 현재 capture 모듈의 설명 주석은 달라졌고, 최신 wire/profile/actor/사용자/사전 검사 변경도 그 동결 packet의 전체 수용 범위가 아니다. 최신 release로 재라벨하거나 packet을 자동 교체하지 않는다.

이번 실제 cluster/helper·BPF/perf/arm·GPU/source·설치/서비스/노드·원래 DB 작업0이다. 기존35DB는 접근/시작/migrate/신호하지 않았고 SQL001..064·uv.lock·원본11·동결45·역사 Raw/Gap·Unknown/Credit/slot은 보존했다. 새 권위/회계기/SQL·과거 누락의 소급 증명0이며 첫 배포판은 미완료다.

## 미완료 조건과 다음 개발·시험

이번은 개발 소스의 명시 진단 프로파일/기존 공식 경로 연결이며 실제 설치·실제 source/GPU 수용이 아니다. 다음 P1-O3/R2는 같은 held-user41 S1의 TLS 중간 Raw COMMIT 뒤 실제 relay 종료·새 keyless CLI 경쟁/철회·archive 복구를 연속 검증하고, 별도 정확한 승인 범위의 새64 단회 비활성 장착/miss/map-ID/자기 FD 복귀를 수행하는 것이다. 기존62·보호 notrace4·GPU reset을 반복하지 않는다.

이후 최신 wire/profile 포함 공식 offline 공급·설치와 같은 실제 user/source/epoch/holder의 S1/Raw/archive/headACK/재전송/재시작/current를 수용해야 한다. 적격 deferred GSP·독립 allocation/backing/공유·위임/FD-VMA/end/fence와 같은 실행의 기존 중앙 비영 usage/release·원장·Credit·지원 다중노드 학습/추론·진척/ETA/stop/drain은 여전히 필수다. 같은 P2 설치/공식 사용자여정/제한 자격/복구→P3 지원 범위·동시/in-flight·민감 공동복구/RPO-RTO·고정 RC 최종전수까지 첫 배포판 목표를 유지한다.
