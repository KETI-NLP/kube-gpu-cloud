# 전용 중앙 LWS reader의 create-only 공급과 실제 최소 권한 수용

2026-10-22, v0.829 후속·기준 commit `9b95bf2`. [검증](../evidence/serving-reader-supply-2026-10-22.json) · [현재 상태](status.md) · [필수 잔여](../handoff/sol-development/04-remaining-work.md).

## 구현과 재사용 경계

`scripts/supply_release_pilot_serving_reader.py`의 render/plan/apply는 기존 serving reader의 binding·RBAC factory와 설치기의 현재 권한/대상 검사·CREATE intent/불변 이력·파일 잠금을 재사용한다. 별도 회계/상태 권위/SQL은 만들지 않는다. canonical UUID 5개와 명시 namespace만 허용하며 reserved namespace·추가 필드·변조된 receipt/manifest를 거절한다. 토큰/SA UID를 먼저 요구하지 않으므로 최초 전용 SA 생성의 순환 의존을 제거했다. 실제 provider의 UID·현재성 검사는 생략하지 않는다.

공급물은 ServiceAccount/Role/RoleBinding/ClusterRole/ClusterRoleBinding 각1개다. SA는 automount=false·Secret/imagePullSecret 참조 없음이다. 단일 명시 LWS 이름 GET, 해당 namespace의 StatefulSet/Pod LIST, kube-system과 대상 namespace 이름 GET만 부여한다. node/Secret/watch/log/exec/쓰기 권한은 없다. 단일 group 준비이며 여러 group/프로젝트 전체 접근 허가가 아니다. 이름 GET 자체는 LWS UID를 고정하지 못하므로 runtime reader의 현재 UID chain 검사가 여전히 필수다.

권한은 부분집합이 아니라 rules/roleRef/subjects/aggregationRule의 정확한 일치로 검사한다. admission dry-run/실제 응답/독립 GET에 모두 적용하며 SA subject의 기본 apiGroup 빈 값만 정규화한다. 현재 operator 신원·endpoint/CA/context·cluster/namespace UID와 원래 kubeconfig 경로 및 열린 FD의 inode/owner/mode/내용 변경 지표를 요청 전후 확인한다. 공급 경로는 기존 target descriptor 전체 hash를 이력에 고정한다. node/boot 필드가 포함되지만 reader guard가 새 host/GPU 권위를 검증한다는 뜻은 아니다.

기존 Installer의 Session/CreateIntent/Created 이력을 사용한다. 같은 session/body의 응답 유실은 원래 UID readback으로만 수용하고, CREATE 결과가 불명확한 뒤 부재만 관측하면 재POST하지 않는다. 외래 객체·UID/권한/namespace/자격 drift는 채택/수리하지 않는다. patch/delete/자동 정리·토큰 발급 기능은 없다. 활성 이력은 향후 정당한 재실행을 위해 보존하고 감사에는 별도 read-only snapshot을 봉인한다.

## 실제 개발 클러스터 결과

기존 개발 클러스터 승인 범위와 현재 operator/대상을 대조했다. 읽기 전용 preflight11명령, 공식 server dry-run5개와 생성 전후 부재 확인 후 공식 apply로 **5개 실제 생성**·독립 정확 권한 readback·같은 공식 apply 재실행을 완료했다. 두 실행 exit0, 재실행의 새 CREATE intent0, 원래 UID/head 유지다. 삭제하지 않고 보존한다.

대상 namespace는 `gpu-platform-p-9a97c3d7-4a1527767237`, UID `f14d968d-5b20-43d1-993f-8c9bdcf92ad9`다. Role/Binding 및 cluster Role/Binding 이름은 `gp-access-reader-ccb707067b364c0ea22f82bac690c263`다.

| 리소스 | 보존 UID |
| --- | --- |
| ServiceAccount access-serving-reader | 0ada8b79-d16f-419f-8ae9-685fb5c682b3 |
| Role | 509a8df6-cc2c-40a2-85bb-5a8aaa30071b |
| RoleBinding | 9d960372-95fb-4983-b56e-1ac0513804b5 |
| ClusterRole | f0cca25a-2c39-4392-9440-4e1cd1f0c03f |
| ClusterRoleBinding | f88849ef-0336-4cc5-ae69-ec57d2c3c80f |

이력은 Session1/CreateIntent5/Created5=11개, head `0ef132fb0f3aa1e70b6f0da1caa7708626d89c5e9caff5f89799188aa3339eb8`다. operator가 새 SA UID/username/표준 groups로 수행한 **SubjectAccessReview34(허용5·거절29)**는 모두 예상과 일치했다. 이는 선택한 권한의 서버 판정이며 **SA 토큰 인증·SSR/SSAR·모든 가능한 유효 권한·실제 금지 리소스 요청의 증거가 아니다.**

마지막 독립 GET은 새 리소스5개의 원래 UID/정확 권한과 기존 제품 Deployment4개의 UID/image ref/Ready1을 확인했다. 토큰 발급·Secret/DB/기존 workload/host/GPU/Unknown/회계 변경0, 반입/rollout0이다. 실제 image content/payload·live DB schema·중앙 binding/LWS root UID는 이번 재조회하지 않았다. binding 입력은 이전에 확인한 원래 식별자다. 마지막 실제 수용062/image5947e17/867과 개발064/874를 구분한다.

## 로컬 시험·설치물·실행 증거

최종 관련6파일 **179수집/179 call/179통과**(신규44·기존135)·537phase·JUnit252.118초·실패/오류/skip0·경고2·원래 pytest/driver exit0이다. 새 `/tmp/g93t.J5RlNMjS` fixture 종료 pidfile0, source3951 전후 동일을 확인했다. 전체 프로젝트 수집/실행0이다. 공급 계약/변조/현재 자격·UID/권한 변경/응답 유실/재생/경쟁·기존 reader/installer/API-only 입력/bundle 회귀를 포함한다.

새 process 시험3개는 실제 자식 process의 os._exit(73)·OS 잠금 해제를 사용하지만 원격 API는 내구 **합성 JSON store**다. mutation 전 중단은 불명 결과를 재전송하지 않고, 후 중단은 원래 UID readback으로 이어지며, 경쟁 process는 중복 POST하지 않는다. 실제 Kubernetes 응답 유실/강제 중단 수용으로 승격하지 않는다. 후보41/3/107통과는 최종179에 합산하지 않는다. 실제 첫 dry-run 후 신규 TEST 파일1개만 추가됐고 실제 apply와 최종 source는 일치했다. 초기 정적 unused import 오류는 최종 전에 보정했다.

정적8검사 exit0(ruff/format·서버1파일 mypy·스크립트1파일 module/standalone scoped mypy·design/OpenAPI/diff), 전체 저장소 typecheck 주장은 없다. 서버wheel1 재빌드·기존6 SHA 재사용·874payload/RECORD/metadata/deps/entrypoint 일치·build tool161 불변, 새 offline 제품7/의존31/CLI27/runtime import39다. 서버wheel SHA256 `6e9c53435186917ca7a1927176e7d4d34905e58bae3b38d7284b0496e50f79f4`,653106bytes다. SQL001..064/uv.lock/원본11/동결45/직전90봉인을 보존했다.

private 감사 `/tmp/gp-reader-supply.3R1wVpa9/audit-result.json`, SHA256 `9f2157c5166fb73cb365f409c74f5737842a73fbd7decd82e1f9cf3bd376c349`,117참조다. 활성 공급 이력은 같은 root의 `history/`, 봉인 사본은 `audit-install-history.sqlite`다. 민감 원문/자격은 공개 자료에 넣지 않는다.

## 재현·보존·다음 개발/시험

먼저 private0700 parent의0600 binding JSON에 정확한 project_id/serving_group_id/serving_lws_uid/cluster_uid/namespace/namespace_uid를 기록한다. render는 새 directory만 만들며 receipt SHA를 반환한다. plan/apply는 그 SHA와 기존 kubeconfig/target/현재 subject를 명시한다. apply에는 미리 만든 private0700 history directory를 준다. 이미 설치한 대상은 plan으로 신규 부재를 요구하거나 새 history로 채택하지 말고 **원래 directory/receipt/target/subject/history의 apply**로 검증한다. 이력 삭제·임의 SQL·권한 확대·자동 cleanup은 금지한다. 향후 철회도 현재 권한/원래 UID를 대조한 별도 제한 절차가 필요하며 이번에 철회 명령을 추가하지 않았다.

다음은 독립적인 **현재 native endpoint/CA와 실제 SA UID 결속→제한 토큰 공급·인증/SSR+SSAR 검증**이다. 기존 승인/자격 목적지 범위를 대조하고 비밀을 출력하지 않는다. 이미 수용한 RBAC5개/OS/과거 archive 복원을 반복하지 않는다. 이 준비를 최신 backup gate 뒤에 다시 묶지 않는다.

동시에 최신 민감 dump 목적지의 별도 권한·custody/동일 시점 복구 보호는 남는다. 기존 자동 보안 거절을 우회/재시도하지 않았다. 그 보호 후 같은 pilot 실제062→064 DB-owner migrate/check·API-only 공급/공식 CAS·중앙 provider/epoch 활성화와 같은 설치 공식 API/CLI 요청/승인/발급/실조회/비소유자·주소/CA·UID 교체 거절/철회·재시작을 수용한다. SAR만으로 사용자 여정을 완료 처리하지 않는다.

P1 원래 source-S1/Raw/archive/headACK·현재성/실제 물리 authority·GPU/LWS 비영 중앙 정산·지원 다중노드, P3 고정 규모/동시·in-flight 장애·외부 custody/RPO-RTO·최종 안정 전체 회귀는 남는다. DB35/Unknown/새 source-tenant/timeout 우회0·**첫 배포판/RC 미완료**다.
