# 중앙 LWS 전용 reader·세션·native gateway

2026-10-22, v0.829 후속. 기준 commit `d3f2fe4`, 개발 schema064.
[검증](../evidence/serving-access-reader-2026-10-22.json) · [현재 상태](status.md) · [필수 잔여](../handoff/sol-development/04-remaining-work.md).

## 구현 범위

직전 중앙 LWS target에 남아 있던 native reader 공백을 구현했다. 기존 provider 검증/활성화/epoch/철회, 접근 승인, 세션, 분리된 단기 자격과 API TLS gateway를 재사용한다. 새 상태 권위·회계기·agent/source·GPU 판정은 만들지 않는다. 기존 agent Job/Pod 계약은 유지하며 중앙 대상에 그 reader를 잘못 적용하면 여전히 거절한다.

한 provider는 명시된 project/group/LWS/namespace UID에 고정된다. 다른 실행으로 자동 대체하거나 모든 project의 실제 접근 수용을 주장하지 않는다. Pending도 진단할 수 있지만 admission/scope·실행/모델 Ready·할당/물리 반환 권위는 아니다. 이번은 합성 upstream·새 /tmp DB·실제 loopback TLS/API/CLI/kubectl process의 로컬 수용이며 **실제 pilot LWS reader 수용은 아직 아니다.**

## 고정 전송·현재 권한·배타적 대상

reader_provider의 새 계약은 `restricted-serving-reader-v1`이다. 정확한 입력은 contract/id/epoch/project_id/serving_group_id/serving_lws_uid/cluster_uid/namespace/namespace_uid/server/ca_sha256/service_account_uid/ca_file/token_file이다. agent/source 혼합은 거절한다. 고정 literal-IP HTTPS origin·pinned CA·owner-private token·기존 bounded 전송을 사용하고 ambient DNS/proxy·redirect·사용자 URL/헤더/credential을 받지 않는다.

전용 계정은 대상 namespace의 `access-serving-reader`다. SelfSubjectReview의 username·SA UID·그룹과 두 namespace UID를 대조한다. SelfSubjectAccessReview34개(허용5/거절29)는 named LWS GET·같은 namespace StatefulSet/Pod list·정확한 namespace GET과 다른 LWS/namespace·Secret·log/exec·쓰기·watch·노드/전역 list 거절을 심사한다. 이는 선택한 자기 권한 심사표이며 모든 RBAC 조합의 배제나 실제 금지 요청 실행 증거가 아니다. `actual_negative_requests=false`를 유지한다.

`rbac(provider.config.binding)`은 SA/Role/RoleBinding/ClusterRole/ClusterRoleBinding5개의 **미설치 제안**을 반환한다. 쓰기 route 신원·host/node 권한은 재사용하지 않는다. 실제 적용 전 현재 주체/대상·기존 추가 grant와 승인을 대조해야 하며 제안 생성은 권한 설치가 아니다.

SQL064는 기존 reader_providers의 agent를 nullable로 확장하고 중앙 serving_group FK·배타적 CHECK만 추가한다. 기존 상태·epoch·CAS·불변 event 이력을 재사용한다. 중앙 target은 원래 user-lws-v1 graph와 UID를 현재 DB에서 대조한다. 관리자·주체·회원·승인자·만료·issuer/provider/session/lease revision을 기존 경로로 재검사한다. 네트워크 검증은 기존 두 transaction 사이에서 수행해 authority lock을 잡고 기다리지 않는다. provider 검증300초·단기 credential60초의 기존 상한은 유지한다.

중앙 조회 전후에는 전용 신원·권한을 다시 심사하고 모든 upstream GET 전후에 DB 권한/세대·private 파일 현재성을 검사한다. 응답 중 철회·회원/권한/identity/token 변경은 결과를 거절한다. 새 epoch/revision은 stale process와 persisted session을 무효화한다. 재시작/재생이 과거 grant를 되살리지 않는다.

## UID graph·공개 응답

기존 ServingGraphReader의 bounded typed list·metadata 검증을 재사용한다. 원래 receipt가 있는 승인 attempt의 정확한 LWS name/UID·cluster/namespace UID만 조회하고 StatefulSetList/PodList를 각128개 이내의 완전한 목록으로 읽는다. pagination·중복 UID·기형 type/ownerReference·관련 owner cycle/충돌은 거절한다. label은 허가 근거가 아니며 controller owner의 UID/type/name·같은 namespace를 따라 root에 연결된 객체만 선택한다. 관련 label이 있어도 원래 연결이 없으면 충돌로 거절한다.

두 번의 조회에서 선택된 graph가 같아야 하고 마지막에 승인/기록도 재검사한다. Kubernetes 여러 resource의 원자 스냅샷이나 모든 실제 할당의 완전성은 아니다. 다른 사용자 객체·spec/env/annotation/ownerReferences·원문 status message는 공개하지 않는다. 공개 항목은 apiVersion/kind, name/namespace/UID/resourceVersion, 제한된 phase/replica 수다. Job UID·rank·물리 반환을 추정하지 않는다.

기존 cluster-reader endpoint/SDK/CLI read와 Kubernetes discovery에 leaderworkersets/statefulsets를 연결했다. 중앙 native gateway는 get/list만 광고하고 watch/selector/log/exec/쓰기를 받지 않는다. 기존 agent watch는 별도 계약 그대로다. 고정 server/CA와 owner 발급을 유지하며 upstream bearer를 사용자나 kubeconfig에 내장하지 않는다.

## 설치·역사 복원·실제 경계

main API loader와 API-only private adapter 공급은 새 reader를 읽고 worker 비밀 분리는 유지한다. 개발 설정/새 bundle/credential·archive 준비/DB journey/rollout 목표는064다. updater는061/062/063/064→064 설정을 표현하지만 **DB migration을 수행하지 않는다**. 실제 전환은 현재 대상/영향·기존 승인·backup/복구 상태와 대조하고 DB-owner migrate→check 및 공식 공급/CAS로 검증해야 한다.

053→064 역사 복원은11개 append를 검증한다. 일반 감사는 새 열까지 hash한다. 역사 비교만 reader_providers의 새 group 열이 모든 행에서 NULL임을 확인한 뒤 제외한다. 중앙 reader가 있으면 거절하며 역사 행을 마스킹하지 않는다. TEST는 당시 reader 열만 binary COPY하고 기존 lease 열·identity sequence 보존도 유지한다. **현재 실제062 DB/backup의064 전환·복구 수용이나 실제 과거 archive 재검증은 아니다.**

이번 실제 클러스터/API/live DB 재조회·DDL·반입·rollout·키/RBAC/host/GPU/Unknown 변경은0이다. 마지막 수용 schema062/image `local-v0829-authority-5947e17`/payload867을 보존했고 개발064/874와 구별한다. 보존DB35에 접속하거나 시작/migrate하지 않았다. 새 민감 dump 목적지의 기존 보안 거절은 우회/재시도하지 않았다.

## 실제 실행한 검증

최종 관련31파일 **1038수집/1038 call/1038통과**(신규35·기존1003), setup/call/teardown3114개·1738.444초·실패/오류/skip0·경고2·원래 pytest/driver exit0다. 전체 프로젝트 수집/실행은0이다. 새 `/tmp/g90t.0gwlYZWv` PostgreSQL만 사용했고 종료 postmaster.pid0·source3941파일 전후 동일을 대조했다. 전체 개발 완료율로 환산하지 않는다.

신규35는 실제 loopback TLS의 전용 identity/권한·현재 UID graph, 기존 provider/session/승인과 소유자/attempt/namespace/CA 거절, 응답 중 철회·회원/권한/identity/token 변경, 중복/모순/페이지·graph drift, epoch/CAS/replay/재구성을 검증한다. 별도 TLS API process·Python client·CLI·kubectl 조회, API process 종료/재시작 후 재조회·철회도 포함한다. 실제 Kubernetes 컨트롤러/GPU 대신 합성 upstream을 사용했다. 기존1003개에는 승인/자격/이력·사용자 LWS/복구·설치/DB 역할·TLS·gateway/watch/연속 조회·CLI 회귀가 포함된다.

중간 결과는 합산하지 않는다. 첫 candidate는 불필요한 namespace 접두사 가정으로23setup오류였다. 접두사 대신 등록된 중앙 target·정확한 namespace UID와 reserved namespace 거절로 보정한 candidate2는25통과다. 첫 smoke는 요청한 SIGTERM의 종료를0으로만 예상해3수집/1call/1실패였다.0/-15를 구별한 smoke2는5통과/원래 pytest0이나 OpenAPI 생성이 겹쳐 source pin driver1이었다(api/openapi.json만 변경). 최종은 그 뒤 코드를 고정해 별도 실행했다. private build helper의 최초 문법 실패는 빌드 시작 전 오류로 별도 보존했다. 관측 timeout만으로 process를 중단/재시작하지 않았다.

ruff/format·서버15/클라이언트1파일 mypy·스크립트7파일 module/standalone scoped mypy·design/OpenAPI/diff9검사가0이다. 스크립트 imported body는 silent이며 저장소 전체 typecheck 주장은 없다. client/server wheel2만 offline 재빌드하고 기존5개를 SHA 그대로 재사용했다. 전체874 payload/RECORD/metadata/dependency/entrypoint와 새 offline 제품7/의존31/CLI27/런타임 모듈39를 검증했다. native/image 빌드·실제 설치 수용은0이다.

SQL001..063/uv.lock/원본11/동결45/직전140봉인 자료를 보존했다. private 감사는 `/tmp/gp-serving-reader.aDMG2qDn/audit-result.json`, SHA256 `13548794232f7cef8a84b60e05de2c69814a4273abb124aad412d112e8eab2a3`,116참조다. 비밀 원문/자격을 저장소에 넣지 않는다.

## 다음 필수 개발·시험

같은 pilot의 현재 주체/UID·환경·기존 승인과 민감 backup 목적지 상태를 대조한다. 새 source064/874 설치물·실제062→064 전환/복구·DB-owner migrate→check·API-only 공급/공식 CAS를 검증하고, 전용 reader 신원/권한·실제 LWS/StatefulSet/Pod UID chain과 같은 설치 공식 API/CLI 요청→승인→발급/실조회→비소유자·주소/CA·교체 거절→철회·재시작을 실제 증거로 수용해야 한다. 같은 승인이나 완료한 공급/OS/ALL·journal 탐색을 반복하지 않는다.

P1의 적격 원래 source-S1/내구 Raw/archive/headACK·실제 GPU/LWS 비영 중앙 정산/지원 다중노드와 P3의 고정 지원 규모·동시/in-flight 장애·최신 backup/custody/복구·RPO-RTO·최종 안정 source 전체 회귀는 남는다. 새 source/project/tenant/SQL/timeout으로 기존 Unknown/Gap을 우회하지 않는다. **첫 배포판/RC 미완료**다.
