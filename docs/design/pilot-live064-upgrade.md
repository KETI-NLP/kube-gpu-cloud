# 같은 pilot의 실제 schema062→064 전환·원래 제품 CAS 수용

2026-10-22 / v0.829 후속 / 작업 기준 `fde31bc` / 제품 build source `f1f40f3`.
[현재 상태](status.md) · [검증](../evidence/pilot-live064-upgrade-2026-10-22.json) · [직전 image 공급](pilot-schema064-image.md) · [다음 API-only 공급](pilot-access-supply.md).

후속 [실제 API-only 공급/중앙 연결/제한 사용자 여정](pilot-access-actual.md)·[검증](../evidence/pilot-access-actual-2026-10-22.json)에서 초기 공급을 완료했다. 아래는 DB/제품 전환 당시 기록이다. 현재는 native 요약503/원래 LWS 부재·제품 재시작·bounded 자격 재공급이 남으며 완료064/초기 공급을 반복하지 않는다.

## 이번에 완료한 범위

기존 `gpu-platform-pilot-release-v0580`의 **실제 DB062→064·설치 이미지의 공식 migrate→원래 bootstrap 멱등 재생→check·Secret/제품4 CAS rollout**을 수용했다. 새 설치·tenant·agent/source·권위/회계 경로를 만들지 않았다. 제품 Deployment4개의 UID와 DB/TLS/OIDC/bootstrap 등 비release 입력은 유지했다. 새 Pod/ReplicaSet에서 image config ID 일치·현재 컨테이너7개 restart0·Ready4를 확인했고 별도 읽기 검사도 통과했다.

제품은 이제 실제 **schema064 / `gpu-platform-pilot-runtime:local-v0829-schema064-f1f40f3` / 검증된875 payload image**다. config ID는 `sha256:85c340494f6cab11123afa68af543319efe2c20515469c89e83a777bec19fa43`, 직전 실제 반입 OCI index manifest는 `sha256:da0c7231c0802a9d295a372d52fde183faa4f2057c393ac8c2132428ead7b56f`다. 이번 새 build/import·wheel 재빌드·전체 payload 재실행은 없으며 직전 검증/원문을 보존했다. 문서 commit 때문에 완료 image 공급을 반복하지 않는다.

이것은 **API-only 접근 공급·중앙 reader 활성화·실제 사용자 API/CLI·GPU/S1/비영 정산·다중노드·첫 배포판/RC 완료가 아니다.** Ready나 Pod API 부재는 물리 종료/반환 증거가 아니다.

## 전환 전 보호·현재 환경·영향

기존 승인된 개발 클러스터/주체 `user-25cp2`·cluster/product namespace·workstation1 UID/boot를 현재 대조했다. 원래 Secret·제품4 UID/spec/Ready와 postgres-0의 UID/container/restart·원래 PVC UID/volume/Bound를 확인했다. 기존 DB `gpu_platform_pilot`의 `gp_migration`이 **current_user=session_user=DB-owner**였고 분리 LOGIN 역할5개의 비특권 flags·정확한 migration prefix가 맞았다.

기존 SSH의 unprivileged loopback 전달과 원래 DB DNS/CA의 verify-full TLS로 READ ONLY snapshot을 읽었다. 현재149지문(sequence6 포함)이 앞서 실제 복원·계획 재시작 일치를 수용한062 백업과 같았다. **새 dump/기존 백업 덮어쓰기0**다. 승인된 기존 민감 목적지 내부의 새 private child에만 snapshot/읽기 전용 자격을 보관했다. 자격 원문은 출력·커밋하지 않았다.

활동 조회에서 다른 세션의 state는 보이지 않았다. 이를 writer 없음/배제라고 주장하지 않는다. 기존063/064는 접근 대상의 nullable 필드·제약/불변 trigger를 연결하며 core accounting을 새로 만들지 않는다. DDL 잠금·검증 영향은 남는다. Job에 lock timeout5초·statement timeout60초·deadline300초·backoff0을 적용했다. **전체 upgrade 단일 transaction·worker quiescence·실제 동시 장애 주입·운영 rollback 수용이 아니다.**

첫 사전 확인 어댑터는 Pod 조회의 도구 지원 목록과 raw config/로드된 config 형태를 혼동해3회 중단됐다. 모두 첫 DDL 전 읽기 경로의 KeyError/TypeError였으며 원래 기록을 보존했다. 조회/DSN 신원 파싱만 보정했다. 제품 owner gate나 시험 조건을 낮추지 않았고 운영 migrate 실패로 합산하지 않는다.

## 기존 공식 경로의 실제 실행 순서

private 실행 자료는 `/tmp/gp-live064.9OU4lG8k`에 보존한다. 종료된 adapter는 당시 HEAD/입력을 고정하므로 새 HEAD에서 무작정 재실행하지 않는다. 새 시도는 현재성·미결 이력부터 읽고 원래 결과를 채택할 수 있는지 판단한다.

1. 기존 `_product_pod_spec`·`_job`·`Installer.create/job_terminal`을 재사용했다. 공개 release.json만 담은 immutable ConfigMap1개와 관리자 Job3개를 새 이름에 create-only 생성했다. 원래 공유 Secret은 읽기 전용으로 계속 사용했다. memory runtime의 별도 init에서 원본 전체 입력 hash와 새 release hash를 확인하고 **schema/release 두 항목만** 갱신했다. 새 DB 자격·Secret 사본·RBAC·host mount/권한은 만들지 않았다.
2. 새 이미지의 실제 `gpu-platform-server migrate --config /runtime/config.json`은 기존 owner 선검사·같은 migration 잠금/SQL063·064/역할 설정으로 성공했다. 공식 결과는 schema64/runtime roles4였다. SQL 파일별 transaction과 정상 prefix의 명시 재개 계약을 유지했다.
3. 같은 이미지의 `gpu-platform-bootstrap apply --config /runtime/config.json --spec /runtime/bootstrap.json`을 **원래 spec/ID/tenant**로 재생했다. `created=false`였다. 새 tenant/사용자/Credit grant0이며 기존 Unknown을 우회하지 않았다.
4. 같은 이미지의 `gpu-platform-server check --config /runtime/config.json`은 schema64/분리 DB 역할5/정확한 release hash로 성공했다. 세 Job 모두 원래 Job→Pod UID chain·같은 image ID·exit0를 확인했다. 실제 실패/경쟁/재시작 주입은 하지 않았으며 관련 실패 시험은 아래 로컬 회귀다.
5. 기존 read-only `verify_upgraded_database`와 `verify_pilot_role`을 재사용했다. **migration journal 외148객체·원장/Credit/잔액/graph/risk·Unknown과 역할 flags가 그대로**였고 기존 risk blocker3도 남았다. 비교기의 `restore_quarantined`/`cluster_contacted=false` 등은 원래 복구 비교 계약의 보수적 결과 필드일 뿐, 이 운영 DB를 실제 격리/복원했다거나 클러스터 미접촉이라는 주장이 아니다. 이번 actual 연결·전환은 별도 증거에 명시했다. 이 비교는 제품 rollout **전** 시점이다.
6. 성공 Job3개/그 Pod와 공개 ConfigMap1개는 원래 UID/resourceVersion 조건부 DELETE 후 관찰로 정리했다. 미결 DELETE를 다시 보내거나 이름이 같은 다른 UID를 채택하지 않았다. 계획·원문·이력·이미지는 보존했다. API 부재를 물리/회계 권위로 쓰지 않았다.
7. 기존 `update_release_pilot_runtime.run`의 **server dry-run5건/지속 변경0** 뒤 실제 Secret1+Deployment4의 UID/resourceVersion CAS5건을 수행했다. Secret은 config.schema/release와 release.json만 변경하고 나머지 원문을 보존했다. 기존 runtime 역할 materializer를 유지했다. 원래 worker full Secret mount의 과거 노출까지 해결했다고 주장하지 않는다. 새 접근 키를 이 공유 Secret에 넣지 않았다.
8. 공식 native Ready 심사에서 원래4 Deployment UID→새 ReplicaSet/Pod UID·동일 image ID·현재 컨테이너7개 restart0를 확인했다. 별도 RO 검사로 현재 schema064/release·제품4 UID/spec/Ready·같은 Secret 비release bytes·원래 DB Pod/container/restart/PVC·임시4개/Job Pod 부재를 다시 확인했다. 실제 DB 재시작·GPU/workload·접근 Secret 공급은 없었다.

실제 rollout receipt의 hash는 `ecc4af016243093fd79aa948ac9ecda15c2da3d7ab6b1875ad4cbf0287009dbe`다. 자동 down-migration/restore/이전062 image로의 무조건 복귀는 하지 않는다. schema064에서 이전 코드의 schema check가 거절할 수 있으므로 문제 시 현재 prefix·owner·자격·CAS 이력을 보존하고 명시 forward repair를 먼저 판단한다. 원래 SQL/Unknown/journal을 편집하지 않는다.

## 이번 관련 회귀와 보존

기존6파일 **348수집/348 call/348통과**·1044phase·JUnit219.805초·실패/오류/skip0·경고2·원래 pytest/driver exit0다. `test_pilot_migration_owner`, `test_operating_bootstrap`, `test_install_release_pilot_bundle`, `test_update_release_pilot_runtime`, `test_restore_database_upgrade_062`, `test_pilot_access_supply`를 실행했다. owner/journal 거절·실패/경쟁/실제 child 중단과 별도 재시작·bootstrap 중복 방지·CREATE 유실/현재성/CAS·접근 공급 회귀를 포함한다. 합성 Kubernetes 응답과 새 /tmp DB·LOCAL TLS 시험은 실제 클러스터 장애 주입이 아니다.

source3976 전후 동일·새 `/tmp/g106t.eNJGHiTG` fixture pidfile0을 확인했다. 전체 프로젝트 수집/실행0·신규 제품/TEST 코드0·이전 후보 합산0이다. SQL001..064·uv.lock·원본11/동결45·도구161·직전 image 감사133/백업 감사191을 보존했다. 보존35DB 시작/접속/migrate/신호·새 dump·RBAC/host 설정·GPU·Unknown/slot/Credit 강제 해제0이다. runtime image/DB의 공식 전환은 실제 변경으로 분리해 기록했다.

private 감사 `/tmp/gp-live064.9OU4lG8k/audit-result.json`, SHA256 `2b69f6ad3706c61c328fdbcf7b4784b1545841947cc8a6bbd8c319c06da03745`,840참조와 승인된 백업 private child 참조를 보존했다. 상세 command/collection/phase/JUnit/terminal·원래 불변 CREATE 이력·CAS intent/receipt가 있다. 문서/증거 검토와 커밋 후 clean 확인은 별도 후속 기록이다.

## 다음 개발·시험

완료 image 공급/실제064 전환/백업·OS·reader 인증을 반복하지 않는다. **이제 같은 pilot의 API-only 초기 공급을 실제 적용**한다. 원래 key/epoch/target·현재성·reader 신원을 대조하고 공식 prepare/inspect→전용 immutable 접근 Secret CREATE→원래 API CAS→native verify를 수행한다. 공유 Secret/worker3개에는 새 접근 키를 공급하지 않는다.

이어서 중앙 provider/epoch·원래 LWS/StatefulSet/Pod UID chain과 같은 설치의 공식 API/CLI 요청/승인/발급/조회·비소유자/주소/CA/UID 변경 거절·철회·제품 재시작을 수용한다. 실제 LWS 부재/Unknown이면 새 tenant/source/SQL/timeout으로 우회하지 않고 원래 복구·구체적인 물리 위험 분리 경계를 따진다.

P1 원래 source-S1/내구 원문/headACK/현재성·독립 물리 증거/GPU/LWS 비영 중앙 정산·지원 다중노드, P3 고정 규모/동시/in-flight 장애·key/epoch 회수·외부 custody/RPO-RTO·최종 안정 전체 회귀와 **첫 배포판/RC는 미완료**다.
