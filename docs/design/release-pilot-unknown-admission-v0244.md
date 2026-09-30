# v0.244 — 승인된 route 수명과 actual Unknown admission 경계

2026-09-30 KST. 기준 commit `677db94`, source/actual pilot v0.244/schema062는 변경하지 않았다.
[현재 상태](status.md) · [증거](../evidence/release-pilot-unknown-admission-v0244-2026-09-30.json).

## 실제 완료와 미완료

사용자의 이번 승인을 대기 중이던 정확한 route RBAC10개 생성·검증·known-UID 정리에 적용했다. Role4/RoleBinding4/
ClusterRole1/ClusterRoleBinding1이며 새 namespace named quota/LimitRange GET과 지정 namespace/node/Queue/webhook GET만
추가한다. 기존 Unknown scope의 권한은 덮어쓰거나 회수하지 않았다. server dry-run10/10→불변 create intent→actual create10/
current UID/spec 확인→bindings-first UID/RV cleanup10→exact GET404와 멱등 재실행 추가 DELETE0을 완료했다.
이 결과는 RBAC 수명 증거이지 양 rank Ready·allocation/fence·정산 수용이 아니다.

실제 사용자 draft `fb7dddee-b34e-484c-83ab-097c84f6b9fd`와 immutable placement를 게시했지만 reserve는409
`CreditExposureUncertain`으로 거절됐다. 기존 같은 프로젝트의 Unknown hold가 추가 admission을 막는 정상 경계다.
공개 preflight도 credit fits=false/같은 reason이다. 새 reservation/group/LWS/network route/start는0이다. 별도 프로젝트·
Credit 강제 변경·다른 계정으로 우회하지 않았다. 공개 CAS/멱등 stop으로 미발행 draft를 `Stopped`/revision2로 종결했다.

이번 scope11객체의 정리는 **미완료**다. 공개 Delete 요청 뒤 owner prepare가 실패했고 기존 scope worker의
Delete/Reconcile이 상한에 도달했다. 11:51:12 UTC 중앙 READ ONLY 감사에서 command2개 Failed/각 uncertain_attempts9,
scope Unknown/revision23, known11UID/not-deleting을 확인했다. 처음 pause 직후 Pod 종료 barrier 없이 prepare했던 private
harness의 worker 선점 가능성을 확인했으며, `replicas=0` 응답만으로 quiescence를 단정하지 않는다.
뒤의 읽기 전용 prepare 진단은 `ServingScopeCommandAmbiguous`였고 worker는 finally 복귀했다.

새 빈 scope `7d0cf8c4-e32b-4472-b027-4be4867be7d2`는 중앙 group0·serving reservation0이고 새 draft의 reservation_created=false다.
그러나 Unknown 상태 scope의 삭제까지 기존 정리 승인에 포함되는지 안전 검토에서 두 번 거절됐다. 두 번째는 이 READ ONLY
근거를 제시해 동일 대상을 재검토 요청한 것이며 다른 도구·신원·경로로 우회하지 않았다. 두 요청 모두 실행 전 거절로
owner execute/그에 따른 actual DELETE0이다. 11객체를 보존하고 이 scope만의 명시 승인을 요청했다.
이를 실행반환 Unknown이 있는 기존 scope와 혼동하지 않으며 Pod 부재/TTL만으로 GPU 반환 또는 Credit 해제를 주장하지 않는다.

## 현재성·이력·중앙 회계 보존

기존 private harness를 import할 때 PYTHONPATH가 이전 v0.243 동명 module을 먼저 선택해 stale token401과 private path 오류가
발생했다. cluster RBAC 쓰기 전에 중단됐고 v0.244 exact `__file__` 검증과 fresh token root로 보정했다. 기존 public-only OIDC
도구로 새 key/token을 로컬 private custody에 준비하고 server dry-run→Secret UID/RV CAS public JWKS 교체→issuer Pod 한 UID
재생성/Ready를 수용했다. TLS bytes는 보존했고 signing private key는 cluster에 저장하지 않았다. 실제 GET으로 scope Ready/
revision3/TTL와 11UID를 확인한 뒤 RBAC과 draft를 수행했다. 만료된 scope plan은 새 실행에 재사용하지 않는다.

11:51:12 UTC TLS verify-full READ ONLY DB의 예약/hold는 각각 Released4/Unknown1, usage_intervals0/ledger0/schema62로
직전 진척 읽기 증분과 동일하다. 실제 snapshot SHA는
`020b6e41a4bf69e6d38c066028b83d373cb3f7e0fbc1df7ad428acf5c4f45958`이다.
11:53:04 UTC 종료 전 독립 GET에서도 제품4개 Ready/restart0/현재 v0.244 image와 generation 관측 일치,
scope worker replicas1/Available1/generation25, 기존 배포 ExecutionUnknown/revision6·group ApiAbsent·예약 활성·namespace
UID 보존과 새 scope Unknown/revision23을 확인했다. health snapshot SHA는
`af54bccf6c56a309cebef48bb8910e4725932177243c8db214cb1b9c67805198`이다.

중앙 usage/release·원장·Credit, 현재 권한·CAS·멱등성·불변 이력은 그대로 사용했다. 제품 code/SQL001..062/uv.lock/API/
image를 변경하거나 보존35DB를 시작/migrate하지 않았다. key/token/DB URL/private journal은 커밋하지 않았다.

## 로컬 실패·경쟁·재시작 시험

신규 `test_user_serving_unknown_admission.py`4개는 fresh `/tmp` PostgreSQL와 synthetic LWS에만 적용한다.
기존 ApiAbsent/Unknown exposure가 새 CPU0/GPU1 사용자 draft의 preflight/reserve를 차단하고, 실패 UoW의 전체 table count와
예약·hold·usage·ledger·attempt row를 보존하는지 검사한다. 동일/다른 멱등 key 재요청, service/UoW 재생성, 같은/다른 draft의
동시 reserve와 미발행 stop도 검사한다. 합성 API 부재를 실제 반환 권한으로 승격하지 않는다. 신규4/4(17.22초), 최종 관련
49/49(173.06초), cleanup/OIDC19/19(2.88초)를 통과했다. 실패·오류·건너뜀0, 각 경고2이며 겹치는 신규4를 더하지 않는다.
현재 전체276파일5,318건은 수집이며 이번 전체 재실행은 아니다. 이전 unchanged5,306+직전 신규8+이번 신규4의 비중복
커버리지만 연결한다. Ruff/format826·제품 mypy438·compileall·OpenAPI·두 proto·design268요구/11hash/3,005링크·diff 검사가
통과했다. private evidence/receipt5개 SHA와 coverage 합계도 대조했다. 종료 뒤 이번 `/tmp` PostgreSQL process/directory,
owner proxy process/directory와 API/DB port-forward 잔존은0이다. 최초 process 감사는 자기 검사 명령의 문자열까지 세는
false positive였고 실제 comm=postgres/kubectl로 한정한 최종 읽기 전용 감사와 구분한다.

## 다음 필수 티켓

1. 새 빈 admin scope의 Unknown 상태에서도 exact11 UID cleanup을 허용하는 승인을 확인한다. worker Pod0은 owner command와의
   경쟁을 막는 quiescence barrier로만 쓰고, 공개 current CAS Delete→owner exact plan→독립 UID/Absent→worker Ready를 따른다.
2. 기존 실행 Unknown을 복구하는 P1 독립 source actual을 먼저 진행한다. source signing private key의 전용 system namespace
   Secret 전달과 reviewed7객체/기존 NRI socket lease·same-inode 원복 범위는 별도로 명시 승인 요청했다. import Secret 승인이나
   이번 route 승인을 source payload/host lease 승인으로 확대하지 않는다.
3. 실제 source raw/head/ACK·재전송/재시작/current authority 및 독립 allocation/fence 검증을 기존 usage/release candidate와
   현재 reviewer 결정에 연결한다. **source session 성공만으로 Unknown을 해제하지 않는다.** 중앙 정상 정산 뒤 fresh scope의
   actual2rank Ready/프로그램→진척/ETA→stop/drain→중앙 settlement, 지원 GPU와 P2 제한 kubeconfig를 수용한다.
4. P3 managed backup/restore·custody/RPO/RTO 및 같은 설치물 배포 수용을 마무리한다. H200·웹 UI·추가 선택 기능은 선행 조건이 아니다.
