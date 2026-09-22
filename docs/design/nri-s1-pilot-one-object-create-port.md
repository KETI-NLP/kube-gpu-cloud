# v0.169 S1 pilot 한 객체 CREATE 로컬 실행 포트

2026-09-23 KST, 기반 `392f033`, schema057.
[8객체 UID 저널](nri-s1-pilot-eight-object-uid-journal.md)을 재사용하는
`create_next_pilot_object`를 추가했다. 직접 kubeconfig·자격을 탐색하거나
CLI를 제공하지 않는 주입 API port이며, 이번 시험은 합성 port만 썼다.

호출 전 pilot target/후보/저널 header의 고정 digest, 포트가 주장하는
context·endpoint·CA 범위, 저널의 응답 유실·순서를 검사한다. 기존 8객체의
정확한 이름 GET과 cluster/두 namespace/Node UID·boot/runtime·Ready를
재검사하고, 이전 CREATE 응답의 객체 UID·GVK·삭제 상태를 다시 GET한다.
그 뒤 [SelfSubjectReview](https://kubernetes.io/docs/reference/access-authn-authz/authentication/#api-access-to-authentication-information-for-a-client)의
현재 주체를 기대 주체와 대조하고,
[SelfSubjectAccessReview](https://kubernetes.io/docs/reference/kubernetes-api/definitions/self-subject-access-review-v1-authorization/)의
정확한 resource/group/namespace CREATE 허용을 확인한다. 불변 SQLite
intent가 먼저 내구화된 경우에만 다음 객체 컬렉션에 **dry-run이 아닌 단 한 번의
POST**를 보낸다. 응답의 UID/GVK·이름을 저널에 보존하고 같은 이름의 GET
UID까지 대조하고 cluster/두 namespace/Node 신원과 8객체 이름을 한 번 더
재조회한다. 409·응답 유실·불일치·GET 404·UID 교체·후속 신원 변경에서는 자동 재시도,
다음 객체 진행, DELETE·회계 전환을 하지 않는다. 재시작 시 미응답 intent는
`UnknownRequestOutcome`으로 남는다.

이 포트는 **실제 클러스터에 연결되지 않았다.** `api.scope_verified`와
`api.scope`는 호출자 포트의 선언일 뿐 외부 승인·TLS/CA 검증의 독립 증거가
아니다. 현재 `KubernetesHTTPS`는 이 pilot의 두 namespace 범위나 승인
정보를 제공하지 않으므로 직접 연결할 수 없다. 합성 SelfSubject 응답과
CREATE UID도 live 권한이나 실제 설치 증거가 아니다. 실환경에서는 정확한
전용 대상·주체·허용 동작/기간·host 영향·복구 범위를 먼저 확정하고 별도
검증된 transport/승인 gate가 필요하다. API의 개별 권한 확인과 CREATE 사이
변화를 원자적으로 막는다고 주장하지 않는다. 설치 완료·NRI host·물리 GPU
반환·allocation/fence·기존 중앙 usage/release·원장·Credit 수용은 하지 않았다.
특히 404/Pod 종료/관측 누락은 반환 또는 재실행 차단의 근거가 아니다.

다음은 UID 조건부 DELETE의 별도 내구 intent/응답·재시작 경계와,
실제 격리 pilot target/managed DB/registry/host 영향·rollback을 확정한 뒤
live source canary→독립 allocation/fence→기존 중앙 정산 수용이다.

[검증 JSON](../evidence/nri-s1-pilot-one-object-create-port-2026-09-23.json):
관련 7파일 **173/173 통과**(경고2), 전체 **4,502건 수집만** 했다.
실제 cluster/host/DB/GPU·회계 변경0. S1 `NotReadyForApproval`,
P1-O3/V1/V2·P2·P3 미수용이다.
