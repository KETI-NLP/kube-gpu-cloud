# 최신 계보 중앙 이미지의 실제 CAS 전환과 데이터 보존

2026-10-24 · 개발 v0.829 / schema064 · 검증 기준 `d49f2aad421601354559647503ffdb9dd0346cca`.
[검증](../evidence/mapping-ancestry-central-runtime-rollout-2026-10-24.json) · [현재 상태](status.md).

후속 [CFG 보정 이미지의 실제 전환](context-cfg-central-runtime-rollout.md)이 완료됐다.
아래3912a4e0/eb9bc8be는 당시 수용 이력이며 다음current는 후속완료parent/head다.

## 실제 변경

[직전 반입](mapping-ancestry-central-node-import.md)한 정확 이미지를 기존 pilot
`gpu-platform-pilot-release-v0580`에 공식 `pilot_access_runtime_transition`의
prepare-live→dry-run→apply→verify로 전환했다. 새 전이 엔진·설치·source·회계기는 없다.
기존 현재 권한·UID/RV CAS·내구 intent/Installer 잠금·불변 완료 parent를 그대로 사용했다.

server dry-run5건 뒤 **공용 Secret1+Deployment4 CAS5건**을 적용했다.
Secret은 config.release/release.json만 바꾸고 DB/TLS/OIDC/catalog/scope 등 비release 값을
보존했다. 각 Deployment는 이미지와 release marker만 전환하며 자기 DB 역할 materializer·
API 접근 projection·worker 격리를 유지했다. DB는 이미064이므로 migrate/bootstrap/Job 생성0이다.

| 항목 | 실제 확인 값 |
| --- | --- |
| 새 image ref | `gpu-platform-pilot-runtime:local-v0829-ancestry-0fabe6c62c71` |
| config / 실행 image ID | `sha256:3912a4e088763fe3515b360f3df760c506c61dc0cf8868f1ea760643eddffa4f` |
| 봉인 plan SHA | `df24731f0ed685a24a80205e09e78431a9d33b9a58c10f9223be78f879c93eda` |
| 새 완료 head | `eb9bc8bea3432b49df527aa58b94b00c4cc0496a99cec00d4c2e84b16deafb0f` |
| 새 Pod / 실행·init 컨테이너 | 4 / 7·7, 정확 image·restart0 |

config ID는 registry digest가 아니다. 빌드 입력의897 payload와 이번4198파일 중 제품 코드가
동일함을 대조했다. 새 빌드/재반입/CPU smoke/Spark 설치는 반복하지 않았다.

원래 apply session84507/PID4862는 CAS5 후 exit0이었지만 최초 Ready 관찰은 false였다.
추가 verify도 잠시 Ready 대기였고 CAS0이었다. 같은 원래 UID들을 읽어 새 Pod4개가
Running/Ready인 것을 확인한 뒤 verify-ready가 완료 영수증을 기록했다.
다음 verify-replay는 같은 head/Ready와 CAS0을 확인했다. 재적용/수동 Pod 삭제0이다.
공식 단계 기록 명령은 prepare52/dry-run131/apply397/초기verify37/verify-ready66/
verify-replay66이며 모두 exit0이다. 초기 대기를 실패·롤백·완료로 바꿔 표현하지 않는다.

## 실제 DB와 새 API·worker 검증

기존 migration 자격과 자기 SSH 터널·verify-full을 사용해 전후 같은 DB를 읽기 감사했다.
현재 DB Pod UID/spec/컨테이너/restart·CA·정확 목적지를 대조하고 REPEATABLE READ READ ONLY,
UTC·lock timeout2초/statement timeout20초로 기존 `_read/_validate_snapshot`을 재사용했다.
업무 행·DSN·dump는 저장/출력하지 않고 fingerprint만 보관했다. 각24개 클러스터 명령과
원래 driver exit0·자기 터널 종료를 확인했다. API에 추가 SELECT/GRANT를 주지 않았다.

**실제149객체**의 전체 snapshot·테이블/sequence·원장·Credit·graph·risk/Unknown·역할·
명령 fingerprint가 전환 전후 동일하다. Ready/Claimed/Issued 실행 대기 명령0도 확인했다.
DDL/DML/GRANT·Unknown/Credit/slot 해제0이다. 실제 복원/격리·RPO/RTO나 GPU 정산 수용이 아니다.

새 영수증의 Deployment→ReplicaSet→Pod UID·이미지·Ready를 다시 확인했다.
역할4개 각각 자기 DSN만 사용해 schema64·owner/기대5역할 flags/ACL과 PID1 역할을 검증했다.
principal 이름만 stdin으로 전달했으며 다른 DSN/비밀번호를 전달하거나 출력하지 않았다.
API는 정확 leaf pin을 먼저 검증하는 기존 probe로 `/health/live`와 `/health/ready`의
HTTP200·정확 본문·TLS1.3을 확인했다. 실제 API 컨테이너의 설치15모듈 경로/SHA,
새 MappingAncestry/사용자 필드·authority false·기존35/37·39frame/358992byte/선언62link·
FD 집합 복귀도 확인했다. **실제62link 장착·BPF/source/S1/GPU 실행은0**이다.

worker 검증은 정상 rollout의 새 프로세스/자기 역할 검사다. 실제 작업 처리·장애 주입·
in-flight 복구로 주장하지 않는다. 원래 Deployment UID4개·새 Pod UID4개·OIDC·DB Pod·
공용 Secret 비release·immutable reader Secret·옛 완료 parent를 보존했다.
다음 현재성 guard는 새 완료 plan/head를 사용하며 옛 plan을 고쳐 재생하지 않는다.

## 관련 회귀·실패 이력·감사

같은4198 SHA의 **5전체파일324수집/324실행/324통과**·972phase·원래 session11588/
PID514/birth922248408·pytest/driver exit0·JUnit83.822초/경고2다.
공식 전이/공급/CAS 실패·권한/변조·같은 parent 경쟁·효과 전후 응답 유실·원래 intent 복구와
실제 로컬 worker child exit73/lease 재전달·중복 효과 방지를 포함한다. 후자는 새 /tmp PostgreSQL의
fake runtime 시험이지 실제 pilot worker 장애/물리 정산 수용이 아니다.
session fixture PostgreSQL1개는 새 `/tmp/gpar.xuw9a9rg` 아래 gputest 디렉터리에서 기동하고
정상 teardown됐다. 임시 DB 디렉터리와 pidfile 잔여0·보존35DB 접근0이다.
전체 프로젝트 수집/실행·새 Ruff/mypy·제품/TEST/SQL/lock 수정0·이전351/과거324 합산0이다.

사후 보존 보조 검사의 두 실패는 보존했다. 첫 병렬 실행은 읽기 조회4건 후 다른 읽기 감사와
Installer 잠금이 충돌해 exit1이었다. 두 프로세스 종료 후 직렬 실행은 기존 로그명 충돌로
`PilotSubjectUnavailable`을 반환했다. 로그 prefix만 분리한 최종 직렬 검사는 통과했다.
두 번째 조회 일부는 로그 저장 전에 중단돼 전체 외부 명령이 모두 기록됐다고 주장하지 않는다.
처음의 “원격 명령 전 거절” 설명은 실제4조회 후 거절로 정정한다. 잠금/Guard/권한을 완화하거나
추가 CAS·데이터 쓰기로 해결하지 않았다. 감사도 최종 보존 결과가 없던 최초 시도를 통과로
처리하지 않고, 최종 결과와 원래 실패 driver들을 함께 결속했다.

문서 전 `/tmp/gp-ancestry-rollout.QnhikXi4/audit-result.json` SHA
`f1b28e593176cf561ed6bf7205f8a58d52d30c87edde2a2479704abb9aa36210`/1059참조가 원래
시험·phase/JUnit/terminal·공식 전이·Ready·실패/대기·역할/TLS·DB 전후·보존을 결속한다.
시험 전후와 실제 검사 완료 후4198 SHA가 동일하며 문서 수정 후 전체 SHA 동일을 주장하지 않는다.
SQL001..064/uv.lock·원본11/동결45·역사 Raw/Gap·source365 키/원문·Unknown/Credit/slot을
보존한다. source365 읽기/반출·추가 reset/reboot/driver/RBAC/host 변경0이다.

문서 후 검토는 변경11파일·감사1059참조·원래4198 비문서 SHA·SQL64/lock·빌드도구161/
upstream1409 보존, 요구사항268/원본hash11·상대링크9617개·fence 균형을 통과했다.

## 다음 필수 개발·시험

완료한 최신 중앙 반입/CAS·Spark 비활성 설치·064 migrate/bootstrap·uncordon/RW3를
반복하지 않는다. 다음 **P1-O3/R2**는 현재 GPU/driver에 적격인 독립 allocation/backing/
공유·위임/deferred/GSP/end/fence와 같은 실제 사용자/source/epoch/holder의 실행창을 잇는 것이다.
동일 S1/Raw COMMIT/archive/headACK·유실/재전송/재시작/current와 기존 중앙 usage/release·
원장·Credit의 비영GPU 정산·다중노드 수용은 계속 필수다.
별도27map/14program 비장착 BPF scope 승인은 미수신·우회0이며 이 rollout이 그 승인을
대신하지 않는다. loader/계보/default false 검사를 물리 권위나 사용자 수용으로 올리지 않는다.

이후 동일P2 공식 API/CLI/worker·제한 자격·사용자 여정·복구와 P3 무결성/공동복구/
RPO-RTO/동시·in-flight/최종 전체 회귀/RC가 남는다. 새 source/tenant·SQL/timeout 해제로
Unknown을 우회하지 않으며 선택 기능으로 종료 기준을 늘리지 않는다. **첫 배포판 미완료**다.
