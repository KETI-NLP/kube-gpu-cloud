# 중앙 사용자 LWS 접근 대상 연결

2026-10-22, v0.829 후속. 기준 commit `5985167`, 개발 schema063.
[검증](../evidence/serving-access-targets-2026-10-22.json) · [현재 상태](status.md) · [필수 잔여](../handoff/sol-development/04-remaining-work.md).

## 완료 범위와 원인

기존 제한 접근은 agent/source/inventory namespace를 대상으로 한다. 반면 `user-lws-v1`은 중앙 serving group/workload/attempt를 사용하고 attempt.agent_id가 NULL이다. 이 실행에 가짜 agent/source를 만들거나 쓰기 route 계정을 reader로 재사용하지 않고, **기존 접근 승인·단기 자격·감사 수명에 중앙 대상 분기를 추가**했다. 관측 source/NRI 수집을 대체하는 기능은 아니다.

로컬 완료는 요청/승인/갱신/철회·현재 권한·단기 local probe·기록된 UID 진단 조회·경쟁/재구성 검증이다. **실제 Kubernetes LWS/StatefulSet/Pod 조회와 native gateway 자격 발급은 미완료**다. 중앙 대상에 기존 agent Job/Pod session을 요청하면 `ServingClusterReaderUnavailable` 503이며 자격 사용 가능 상태를 만들지 않는다. 임시 합성 reader로 이를 우회하지 않는다.

## 계약과 구현

기존 `POST /api/v1/cluster-access-leases`에 엄격한 두 번째 입력 형식을 추가했다. 필드는 `project_id`, `serving_group_id`, `lws_uid`, `cluster_uid`, `namespace_uid`, `ttl_seconds`(60..3600), `reason`, `profile`이다. 중앙 profile은 `workload-observer` 또는 `project-observer`만 허용한다. agent/source 혼합 입력·로그/내용 profile·추가 필드는 거절한다. 기존 agent 입력/endpoint·CAS/멱등 키·24시간 최대 수명 계약은 유지한다. 기존 `gpuctl cluster access request FILE --key KEY`는 JSON 입력을 전달하므로 새 CLI를 중복 구현하지 않았다. 중앙 대상의 실제 CLI 사용자 여정 수용은 아직 아니다.

대상 조회는 현재 tenant/project 안의 원래 group→deployment/workload/attempt와 user-lws-v1/serving-lws/agent NULL/소유자 일치를 결속한다. group에 기록된 LWS UID·cluster/namespace/namespace UID를 고정한다. workload-observer는 실행 소유자만, project-observer는 같은 project의 현재 회원이 별도 관리자 승인을 받아 사용한다. 승인자·주체·회원 revision/disabled·DB 시각 만료·자격 철회를 기존 경로로 재검사한다. 대상별 새 회계기·할당 권위·API 호출 우회는 없다.

SQL063은 기존 `access_leases`에 group/LWS UID FK·pin을 추가하고 agent/source/revision을 대상별로 배타적으로 허용한다. 중앙 대상의 허용 profile/원래 graph를 INSERT 시 검사하고 대상·권한 snapshot을 UPDATE 시 불변으로 보호한다. 기존 lifecycle mutable 필드와 최대 수명 clamp 의미는 유지한다. 현재 실행 자격 변경 후에도 철회/정리를 막는 INSERT 조건 재요구는 하지 않는다. SQL001..062 원문·기존 이력은 변경하지 않는다.

`serving_access_targets.py`는 원래 중앙 대상만 읽고 `serving_access_objects.py`는 같은 승인 attempt의 원래 `CommandReceipt`/`ObjectUidRecovered`와 최신 `UidGraphObserved`를 투영한다. 최신 관측의 Pod 목록이 비어 있으면 과거 목록으로 되돌아가지 않는다. LWS UID 불일치·중복/비정규 UUID·16개 초과 목록은409다. LWS 항목은 최초 일치 receipt, Pod 항목은 최신 관측의 위치/종류/수신 시각을 표시한다. Job UID·rank·현재 실제 존재를 추정하지 않는다.

응답은 `target_kind=serving-group`, `source_id=null`, `live_observation=false`, `accounting_authority=false`다. NULL source는 이 접근 대상이 agent inventory 신원이 아니라는 뜻이며 NRI/source 원문이 없다는 증명이 아니다. 이력 진단은 admission/scope TTL·실행 종료/API 부재 뒤에도 현재 접근 승인이 있으면 가능하다. 그것을 신규 실행·현재 GPU 할당·물리 반환·fence 권한으로 승격하지 않는다. event command의 전체 native provenance 검증이나 실시간 ownerReference graph 조회가 완료됐다는 주장도 없다.

## schema와 설치·복구

개발 설정/새 bundle/자격·archive 준비/DB journey는063에 맞췄다. 기존 runtime CAS updater는061/062/063 입력→063을 표현하고 `schema_upgrade_required` 및 `database_migration_performed=false`를 보고한다. **updater는 DB를 migrate하지 않는다.** 실제 전환 전 승인 대상/권한/영향·백업과 DB-owner migrate→check를 확인해야 한다. schema062 bundle/image를 최신063 수용 증거로 사용할 수 없다. 기존 역할 분리와 API-only 비밀 projection은 유지한다.

복원 upgrade의 기준053→063은10개 appended migration이다. 일반 감사는 새 열을 포함한 모든 값을 hash한다. 역사 upgrade 비교에 한해서만 새 중앙 대상 열 두 개가 **모든 행에서 NULL임을 확인한 뒤** 그 NULL 열을 제외한다. 중앙 대상이 들어 있으면 즉시 거절하며 새 행/이력을 마스킹하지 않는다. 합성 역사 TEST는 당시 access_leases 열만 COPY하고 원래 identity sequence의 last_value/is_called까지 보존·비교한다. 현재 schema의 data-only dump를 역사053 dump로 오인하지 않는다. 이 TEST는 실제 과거 archive 재검증이 아니다.

마지막 실제 수용은 schema062 / `local-v0829-authority-5947e17` / payload867이다. **이번 실제 재조회·DB DDL·반입·rollout은0**이며 이전 UID/Unknown/보존DB35/원문·키를 건드리지 않았다. 새 민감 dump 목적지에 대한 별도 보안 거절은 남아 있고 우회/재시도하지 않았다. 독립 로컬 구현은 그 외부 단계와 분리해 끝냈다.

## 실제 실행한 검증

최종 관련21파일 **790수집/790 call/790통과**(신규31·기존759), setup/call/teardown2370개·1057.118초·실패/오류/skip0·경고2·원래 pytest/driver exit0다. 전체 프로젝트 수집/실행은0이다. 새 `/tmp/g89t.IeYmzq4e` PostgreSQL fixture만 사용했고 종료 뒤 postmaster.pid0, source3935파일 전후 동일을 대조했다. 전체 회귀 완료율로 환산하지 않는다.

신규 TEST는 원래 lifecycle·로컬 probe/철회/재구성, 주체/회원/승인자/기한 drift, 잘못된 group/project/UID/namespace·혼합 입력 거절, 동시8개 요청의 단일 이력·서로 다른 승인 CAS 단일 승자, DB target 불변, 최신/빈 Pod 목록·기형 이력 거절, 다른 attempt·읽기 중 만료, project-observer의 별도 승인, legacy session 거절·역사 감사 mask 금지를 검증한다. 기존 access/credential/object/session/user-LWS/restore/설치·공급/role/TLS 회귀759개를 함께 실행했다. 대상 파일 목록과 수집/phase/JUnit/원래 종료 기록은 private 감사에 있다.

초기 결과는 최종에 합산하지 않는다.

- candidate25수집/21통과/4실패: TEST UPDATE 도우미의 무조건 fetchall을 보정했다.
- candidate2 790수집/93call/91통과/2실패: 같은 project 회원 TEST 준비와 기존 최대 수명 clamp를 보정했다. 확인된 실패 뒤 SIGINT/원래 exit2다.
- smoke는3수집/2통과/1setup오류: 현재 열을 가진 dump를 역사 fixture에 넣던 문제다. smoke2의3통과 뒤 TOC에서 identity sequence 누락을 확인했다.
- 첫 final790수집/13call/13통과는 그 TOC 결함 확인 후 SIGINT/exit2다. 관측 timeout으로 중단하지 않았다. 역사 열/sequence 보정 후 smoke3은3통과, 최종 final2는790통과다.

ruff/format·서버15파일 mypy·스크립트7파일 module/standalone 두 진입 모드 scoped mypy·설계/OpenAPI/diff가 각각0이다. 스크립트 검사에서만 imported body를 silent로 두고 두 모드 모두 변경 파일을 검사했다. 초기 양쪽 import 동시 해석의 no-redef4개와 탐색 검사 기록은 별도 보존한다. **저장소 전체 typecheck 수용은 아니다.**

서버 wheel1만 offline 재빌드하고 기존6개를 SHA 그대로 재사용했다. 전체871 payload/RECORD/metadata/dependency/entrypoint 선언, 새 격리 offline 환경의 제품7/의존31/CLI27/런타임 모듈39를 확인했다. 최종 TEST fixture 수정 뒤에도 최신 source와 wheel payload를 재대조했다. native/image 빌드·실제 설치/반입0이다. 기존SQL62·uv.lock·원본11/동결45·직전 감사56개 보존을 검증했다.

private 원문은 `/tmp/gp-serving-access.EE0rX8bG/audit-result.json`, SHA256 `5801ec84f42b775614bc536b5db8cbb670a149dae691bd82b9d9adafd608fe43`,140참조로 봉인했다. 비밀 원문/자격을 저장소에 넣지 않는다.

## 다음 필수 개발·시험

**P2 다음 증분:** 전용 GET-only 신원·namespace/scope reader/provider에 중앙 LWS/StatefulSet/Pod UID chain과 현재 권한·DB session/native gateway를 연결한다. 쓰기 route 신원을 reader로 재사용하지 않는다. 같은 설치의 공식 API/CLI 요청→승인→소유자 발급/실제 조회→비소유자·주소/CA·UID 교체 거절→철회/재시작을 검증한다. 실제 변경 전 기존 승인과 대상·UID·영향을 대조하며 같은 범위 재승인 요청을 반복하지 않는다.

P1의 실제 원래 source-S1/GPU/LWS 비영 중앙 정산·지원 다중노드와 P3의 최신 백업/외부 custody·고정 동시/in-flight 장애·RPO-RTO·최종 안정 source 전체 회귀는 별도 필수다. 기존 Unknown은 적격 원래 증거 또는 구체 공유 물리 위험 분리 경계를 유지하고 source/project/tenant/SQL/timeout으로 우회하지 않는다. 완료 OS/ALL/키·journal 탐색/공급을 반복하지 않는다. **첫 배포판/RC 미완료**다.
