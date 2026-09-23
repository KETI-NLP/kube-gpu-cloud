# v0.174 S1 pilot 고정 HTTPS transport와 현재 H200 재확인

2026-09-23 KST, 기반 `d731cc3`, schema057.
v0.173에서 합성 API port로 완결한 8객체 CREATE/UID rollback chain과 실제
Kubernetes HTTPS 사이의 의도적인 공백을 메웠다. 이번 구현도 자동 설치기는
아니다. 명시 v2 target, CA 파일, token 파일만 받으며 ambient kubeconfig,
exec credential plugin, proxy, redirect 또는 credential discovery를 사용하지
않는다.

`PilotTLSConfig`는 v2 target 전체 필드와 HTTPS endpoint를 먼저 검증한다.
`PilotKubernetesHTTPS`는 `O_NOFOLLOW`로 연 CA가 단일 bounded regular file인지
확인하고 target의 SHA-256과 대조한 동일 byte로 TLS context를 만든다. token은
기존 `read_private_token` 경계를 재사용해 매 요청마다 현재 owner-only regular
file을 읽는다. 비밀 token이나 endpoint credential은 보고서에 넣지 않는다.

transport는 생성 직후 `scope_verified=false`다. source registration의
cluster/node/boot pin과 target을 대조하고 다음 정확한 GET 4개를 두 번 수행해
동일해야만 이를 true로 바꾼다.
검증 전에는 transport 자체도 GET 외 요청과 status-preserving DELETE를 거부한다.

1. `kube-system` Namespace
2. 사전 준비된 system Namespace
3. 사전 준비된 trial Namespace
4. 정확한 Node

각 round는 namespace/cluster/node UID, boot, Ready/cordon, runtime을 검사한다.
403, 404, 응답 변형, 두 round 사이 drift, registration 불일치는 transport를
검증하지 않는다. 이 공통 identity 함수는 기존 8객체 preflight도 재사용하며,
기존 runtime-drift 오류 계약은 유지한다.

기존 CREATE/DELETE port는 transport의 이 scope claim만 믿지 않는다. 매 mutation
직전 다시 exact identity/name/UID, `SelfSubjectReview`, 리소스별
`SelfSubjectAccessReview`를 검사하고 내구 intent 이후 한 번만 요청한다.
HTTPS transport는 DELETE의 실제 HTTP status와 bounded JSON `Status`를 함께
반환해 기존 delete journal이 추정값이 아닌 원 응답을 보존하게 한다. 204의
빈 body만 `None`으로 허용한다. 응답 유실·409·알 수 없는 결과를 재전송하거나
API 부재를 GPU 반환·fence·Unknown/Credit/slot 해제 근거로 바꾸지 않는다.

## 현재 H200 읽기 전용 재확인

발견된 유일한 kubeconfig는 이전과 같은 H200 자격이며 mode `0664`였다. 자동
chmod·복사하지 않았고 내용·server/token을 출력하거나 커밋하지 않았다. client
v1.35.3/server v1.33.4로 API 접속은 됐지만 version skew가 지원 범위 ±1을
넘는 경고가 있었다. 기본 namespace `p-keti-airc-h200-128`은 Active이며
Kubeflow profile/project/workspace와 Istio/Katib/Pipelines/Serving 기능 라벨을
가진 기존 공유 범위다. 별도 owner-private v2 target 파일은 없었다.

좁힌 `SelfSubjectAccessReview` 결과는 Namespace get/list만 yes, Node get/list와
Namespace create는 no였다. 기본 namespace에서 ConfigMap·Job create/delete는
yes였지만 DaemonSet, ServiceAccount, Role/RoleBinding, ClusterRole/
ClusterRoleBinding create/delete는 모두 no였다. 따라서 일부 namespaced write는
격리 pilot이나 host observer 설치 권한이 아니다. 실제 POST/DELETE, workload,
host, DB, GPU, 중앙 회계 변경은 0이다.

초기 관련 126건 실행은 동작 중단은 맞지만 refactor가 기존 runtime drift 오류
문자열을 일반 identity drift로 바꿔 **125통과·1실패**했다. 기존 오류 계약을
복원한 뒤 핵심 40/40, transport 집중·내구 CREATE 연결 6/6, 확장 관련 15파일
**379/379 통과**(경고2)했다. 전체 **4,560건은 수집만** 했고 전수 실행하지
않았다. 문서 반영 뒤 기본 sandbox 재실행은 socket 생성 차단으로 28통과·
12환경실패였으며 같은 40건의 승인된 로컬 socket 재실행은 40/40 통과했다.
lint·format·compileall도 통과했다. 상세 수치는
[검증 JSON](../evidence/nri-s1-pilot-pinned-https-transport-2026-09-23.json)에 있다.

S1은 계속 `NotReadyForApproval`이고 P1-O3/V1/V2·P2·P3는 미수용이다. 다음은
owner-private v2 target, 전용 system/trial namespace, 비공유 Node, 필요한 좁은
권한, pullable digest, host 영향/복구 및 managed DB 범위를 실제로 제공한 뒤
이 transport의 read-only scope verification과 8객체 server dry-run을 수행하는
것이다. 그 결과가 통과해야 실제 S1 canary와 source 원문·head/ACK/replay를
기존 중앙 observation→usage/release·원장·Credit 경로에서 수용한다.
