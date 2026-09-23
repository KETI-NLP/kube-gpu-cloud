# v0.175 S1 pilot 현재 권한 8객체 admission-only CLI

2026-09-23 KST, 기반 `cff5b73`, schema057.
[고정 HTTPS transport](nri-s1-pilot-pinned-https-transport.md) 다음 단계로 실제
CREATE 전에 현재 credential 주체와 객체별 CREATE 권한을 다시 확인하는 8객체
server-side dry-run 실행 경계를 추가했다. 이 경계에는 apply, non-dry-run
CREATE, UID 설치 저널 시작, rollback, host 접속 또는 중앙 회계 호출이 없다.

`verify_pilot_admission`은 유효한 registration·v2 target·8객체 candidate를
오프라인 검토한 뒤 transport의 `scope_verified=true`와 정확한
context/server/CA scope를 요구한다. 다음 고정 순서의 각 객체마다 바로 직전에
`SelfSubjectReview`와 해당 리소스 CREATE `SelfSubjectAccessReview`를 다시
수행한다.

1. ServiceAccount
2. ConfigMap
3. Role
4. ClusterRole
5. RoleBinding
6. ClusterRoleBinding
7. DaemonSet
8. Job

현재 주체 또는 권한이 한 단계라도 바뀌면 그 객체의 admission POST 전에
중단한다. 통과한 객체만 `?dryRun=All&fieldValidation=Strict`로 개별 POST하고,
응답의 apiVersion/kind/name/namespace를 대조한 직후 정확한 이름 GET이 404인지
확인한다. 404는 dry-run 객체가 남지 않았다는 그 시점의 증거일 뿐 실제 설치·
rollback·GPU 반환 권한이 아니다. 전체 전후에는 기존 exact cluster/두 namespace/
Node UID·boot·runtime과 8개 이름 snapshot을 다시 검사한다. generated UID는
보고서나 저널에 보존하지 않는다.

새 `gpu-platform-nri-s1-pilot-admission` CLI는 owner-private registration JSON과
v2 target JSON, 절대 CA/token 경로, immutable observer/CPU image digest,
expected subject만 받는다. JSON은 bounded single-descriptor read와 duplicate/
non-finite 거부를 거친다. 모든 입력·manifest 검토가 끝나기 전 transport를
만들지 않는다. 성공 출력에는 target/manifest digest와 제한된 transport/
admission report만 들어가며 token, generated UID, 실제 CREATE 권한 주장은
없다. `install_authorized=false`, `actual_create_issued=false`,
`central_accounting_touched=false`를 유지한다.

합성 API에서 1·5·8번째 subject/access drift, scope mismatch, 사설 파일 mode,
중복 JSON, mutable image, dry-run 응답 유실·persist 시도·신원 drift를 시험했다.
실제 pinned HTTPS transport에서 8회 현재 권한 검사와 admission-only POST까지
연결했다. 집중 3파일 **40/40**, 확장 관련 16파일 **393/393 통과**(경고2)했다.
전체 **4,574건은 수집만** 했고 전수 실행하지 않았다. 첫 offline `uv lock
--check`는 home cache read-only로 중단됐으며 `/tmp` 전용 cache 재실행은 57 package
해석과 함께 통과했다. lint/format/compile/design 검사는 검증 JSON을 따른다.
빈 `/tmp` build cache의 offline wheel build는 hatchling 부재로 중단됐고, runbook의
기존 workspace cache로 재실행해 7개 wheel을 모두 만들었다. agent wheel 안 새
module과 `gpu-platform-nri-s1-pilot-admission` entry point도 직접 확인했다.

현재 H200에는 v0.174에서 확인한 owner-private v2 target·전용 두 namespace·
비공유 Node·완전한 좁은 권한이 여전히 제공되지 않았으므로 새 CLI를 live로
실행하지 않았다. 실제 API/host/DB/GPU/회계 변경은 0이다. 합성 admission은
실제 PSA/webhook/registry pull/hostPath/NRI socket 수용 증거가 아니며 S1은
`NotReadyForApproval`, P1-O3/V1/V2·P2·P3는 미수용이다.

다음은 전용 target과 자격, pullable digest, host 영향/복구, managed DB 범위를
고정한 뒤 이 CLI를 admission-only로 실행하는 것이다. 그 결과와 host/registry
preflight가 모두 통과해야 기존 내구 CREATE/UID rollback port로 한 번의 실제
S1 canary 설치·원문 수집·정리를 수행하고, 이후 source head/ACK/replay를 기존
중앙 observation→usage/release·원장·Credit 경로에서 수용한다.
