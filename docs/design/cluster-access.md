# 사용자별 클러스터 접근과 kubeconfig 발급·회수

현재 구현은 [v0.32 제한 gateway 계약](kubernetes-gateway-contract.md)을 따른다. 아래 API/CLI는 전체 목표 설계이며 실제 제공되는 개발용 loopback TLS·한 attempt 선택·Job/Pod read 범위와 구분한다. 운영 endpoint/CA·OIDC·watch/log는 후속이다.


현재 구현 상태(2026-09-18): [v0.31 세션](cluster-session-contract.md)을 바탕으로 개발용 kubeconfig/CLI exec와 제한 Kubernetes 조회를 연결했다. 최신 재개 지점은 [status](status.md)를 따른다.

2026-09-16 / 추가 사용자 요구 **UR-01**. 사용자가 테스트 kubeconfig를 제공하면서 접근 권한을 제한한 kube_config.yaml 발급 기능을 제안했다. 이번에는 계약만 추가하며 실제 계정·RoleBinding·token·kubeconfig를 발급하지 않는다. 원본 FR-01~03·70, NFR-03·13·14, AR-01·10·15와 연결한다.

## 보장과 기본 경로

kubeconfig는 접속 endpoint·CA·인증 방법을 전달하는 설정이다. namespace/context를 적는 것만으로 서버 권한이 제한되지 않는다. 서버의 인증·인가, 네트워크 접근, 만료/회수 정책으로 강제해야 한다. Kubernetes RBAC에는 사용자별 GPU-hour·최대시간 또는 RoleBinding의 자동 TTL 기능이 없으므로 플랫폼 정책·실행 admission·회수 제어가 별도로 필요하다. [Kubernetes 인증](https://kubernetes.io/docs/reference/access-authn-authz/authentication/), [RBAC](https://kubernetes.io/docs/reference/access-authn-authz/rbac/)

기본 제품 경로는 `gpu-platform cluster access request`로 기간/프로젝트/cluster/권한을 요청하고, `cluster kubeconfig`로 **플랫폼 접근 gateway 주소+CA+CLI exec 인증 설정**을 내려받는다. 파일에는 장기 bearer token·공유 관리자 자격증명을 넣지 않는다. CLI exec는 로그인된 사용자에 대해 현재 AccessLease를 확인한 뒤 짧은 token을 받아 kubectl에 ExecCredential로 반환한다. 토큰은 stdout의 exec 프로토콜 응답에만 전달하고 애플리케이션 로그에는 기록하지 않는다. local 저장 시 mode 0600, 기존 파일 덮어쓰기는 별도 명시 옵션을 요구한다. KUBECONFIG merge는 사용자 선택이며 자동 current-context 변경은 하지 않는다.

gateway는 kubeconfig 사용자에게 제한된 Kubernetes 호환 조회 API를 제공하고 매 요청마다 lease/membership/policy를 검사한다. 초기 지원 discovery/get/list/watch의 resource·verb·namespace·object 집합은 allowlist로 제한한다. 임의 URL proxy나 전체 Kubernetes API 호환을 약속하지 않는다. exec/attach/port-forward/proxy/ephemeralcontainers, Secret/ConfigMap 원문, RBAC/CSR/tokenrequest, admission·node 변경, Pod/Job/TrainJob/Execution create/patch/delete는 기본 거절한다. 작업 제출·취소는 제품 API/CLI로 수행해 quota·시간·회계를 거친다.

플랫폼 API/CLI만 사용하는 일반 사용자에게 kubeconfig 발급은 필수가 아니다. 관리 편의나 kubectl 진단이 필요한 사용자에게 선택 제공한다. 학습 SDK credential, agent credential, 사람의 cluster access credential은 각각 다른 audience·scope다.

## 권한 프로파일과 RBAC의 한계

| 프로파일 | 허용 | 제외/주의 |
|---|---|---|
| workload-observer (기본 gateway) | 자신의 허용 workload에 연결된 Pod/Job 요약·event, 명시 권한의 로그 | 객체별 권한 평가/필터; 타 사용자 Pod spec·로그·민감 필드 비노출 |
| project-observer (명시 위임) | 프로젝트 전체 승인된 자원 조회 | 같은 namespace 안의 모든 멤버 자원이 보일 수 있음을 명시 |
| project-operator | 별도 승인한 진단/운영 API | raw Pod 작성 권한 없이 제품 operation으로 취소/drain |
| infra-admin | 조직의 별도 운영 신원/절차 | 일반 발급 API에서 cluster-admin 생성 불가; 긴급 접근 별도 감사 |

네이티브 Kubernetes RBAC는 label로 ‘내 작업만 list’를 일반적으로 강제하지 못한다. namespace를 여러 사용자와 공유하면서 직접 kube-apiserver에 광범위 list 권한을 주고 UI에서만 필터하는 설계는 금지한다. gateway는 field/label selector를 신뢰하지 않고 반환 객체와 이벤트를 다시 권한 검사한다. list continue/watch bookmark·resourceVersion은 권한 범위와 결합한다. 재연결 때 새 권한으로 snapshot부터 재동기화하며 권한 변경 중 전달 대기 buffer의 객체도 제거한다. logs에도 동일 검사를 적용한다.

네이티브 직접 접속은 후속 명시 옵션이다: 기존 API server의 OIDC/Rancher 연동이 사용자 신원과 실제 권한을 검증할 수 있고, project namespace 전체 읽기 또는 사용자별 namespace처럼 서버 RBAC로 표현 가능한 scope인 경우만 허용한다. native 모드에서는 플랫폼 gateway를 거치지 않은 권한 회수 지연/진행 watch 한계를 별도로 고지한다. 원본 첨부 token을 복사해서 일반 사용자에게 나눠주는 방식은 사용하지 않는다. TokenRequest 기반 단기 ServiceAccount credential은 자동화 용도 후보이며 사람의 공유 정적 token 기본안으로 삼지 않는다. [Service Accounts](https://kubernetes.io/docs/concepts/security/service-accounts/)

## 데이터와 상태·트랜잭션

AccessLease: id, tenant/project/principal, cluster_id, namespace_refs, profile_version, allowed_actions, object_scope, requested_ttl_ms, not_before/expires_at, policy_revision, revision, requested_by, approved_by(nullable), reason, state, provision_operation_id, revocation_generation, observed_revoke_at. 상태는 Requested→Approved→Provisioning→Active→Revoking→Revoked 또는 Expired/Denied/Failed. 승인 정책이 허용하는 기본 조회는 자동 승인 가능하되 권한 상향은 위임 상한을 검사한다.

발급 transaction은 현재 membership·policy·요청 TTL 상한·기존 lease의 중복 key를 검사하고 lease+operation+audit/outbox를 commit한다. runtime upstream RBAC가 필요하면 제한된 provisioning controller가 템플릿에 맞는 RoleBinding만 만든다. controller에 일반 cluster-admin/bind/escalate 권한을 무제한 주지 않고 허용 role names·namespace 범위를 제한한다. 새 권한 활성화 확인 전 Active로 표시하지 않는다. 외부 provisioning 부분 실패는 Failed/Retry로 표시하고 관리자가 만든 다른 binding을 삭제하지 않는다.

TokenIssuance metadata: lease_id, jti_hash, audience, issued_at, expires_at, signing_key_id, revocation_generation. raw token은 DB·감사·idempotency 응답 cache에 저장하지 않는다. kubeconfig는 인증 방법만 포함하므로 동일 key 재다운로드가 토큰 복제를 의미하지 않는다. exec token 교환은 매번 유효성 검사와 명시된 TTL 내 새 token 발급, rate limit·감사를 적용한다.

회수 API는 DB lease를 Revoking으로 바꾸고 revocation_generation 증가+event/outbox를 원자 기록한다. gateway는 현재 DB 유효 lease가 없으면 신규 요청을 거절한다. 기존 watch/log stream은 revocation 이벤트 또는 짧은 재인가 간격 중 먼저 도달한 시점에 종료하며 stream 최대수명을 둔다. DB/인가 의존성 단절 시 새 요청/연장은 거절하고 기존 stream도 설정된 재인가 실패 정책에 따라 닫는다. token TTL·cache TTL·stream 재인가 주기·회수 SLO는 ENV-05/07로 고정하고 AC-04에서 최악 지연을 실측한다. 수치 미정인 현재 ‘즉시 회수’를 보장하지 않는다.

만료는 gateway가 각 요청에 직접 검사하므로 sweeper 지연과 무관하게 새 요청을 막는다. sweeper는 RBAC/credential 정리와 감사 후 상태를 Expired/Revoked로 정합화한다. direct native 모드는 RoleBinding 정리 완료와 token 자체 만료를 구분하며 마지막 관측을 표시한다. 권한 회수와 GPU 작업 종료는 다른 operation이다. 계정 철회 시 진행 작업 처리 정책은 [정책 문서](policy-and-accounting.md)에 따른다.

## API·CLI

| API | 입력·출력 | 권한·오류 |
|---|---|---|
| POST /api/v1/cluster-access-leases | cluster/project/profile/scope/ttl/reason → 202 operation/lease | cluster.access.request; 상위 권한 초과 403, 미지원 direct scope 422 |
| GET /api/v1/cluster-access-leases/{id} | state/expiry/effective scope/revoke lag | 본인 또는 access.manage |
| POST /api/v1/cluster-access-leases/{id}:approve | scope/ttl 상한 내 승인 → operation | access.approve, If-Match/idempotency |
| POST /api/v1/cluster-access-leases/{id}:kubeconfig | gateway/native mode → credential-free kubeconfig download | 본인·Active·현재 권한 재검사, Cache-Control:no-store |
| POST /api/v1/cluster-access-leases/{id}:revoke | reason → 202 operation | 본인 회수 또는 access.manage |
| POST /api/v1/cluster-access-leases/{id}:renew | requested ttl → 새 revision/expiry | 현재 권한·정책 재검사, 기존 lease 몰래 자동 연장 안 함 |
| POST /api/v1/cluster-access-leases/{id}:credential | CLI의 user login + audience → ExecCredential token/expirationTimestamp | 인증 재확인, no-store, body/token 로그 금지 |

CLI: `cluster access request/list/show/renew/revoke`, `cluster kubeconfig --lease ID --output PATH`, 내부 exec `auth kube-exec --lease ID`. UI 없이 발급·조회·만료·회수·감사를 완수한다. API 공통 idempotency/ETag/error 규칙을 적용하되 credential endpoint의 token response는 재사용 cache에 넣지 않는다.

## 수용 기준과 티켓

UR-01은 R-07(WP-03·04·07·15·18)에 연결한다. 기본 gateway 발급/회수는 M3 설계 범위로 추가하며 direct native 접속/exec는 별도 capability 후속이다. 아래는 실행하지 않은 예정 시험이다.

| ID | 검증 기준 |
|---|---|
| AC-01 | 두 사용자/프로젝트가 kubeconfig를 받아 허용 자원만 조회, 타 namespace/객체·logs·Secret 거절 |
| AC-02 | kubeconfig namespace/server/user/selector를 바꿔도 권한 확대 불가; 직접 Pod/TrainJob/Execution create와 RBAC/CSR/tokenrequest 거절 |
| AC-03 | 발급 중 DB/worker/gateway 장애·동일 key 재전송에서 lease/RBAC 중복·권한 상향 없음 |
| AC-04 | lease 만료·계정 비활성·권한 회수 후 신규 요청과 기존 stream을 합의된 지연 내 차단; 중앙 단절 시 무기한 연장 없음 |
| AC-05 | 파일/로그/감사/idempotency cache에 장기 token·첨부 관리자 credential 없음; exec token audience/expiry/lease 검증 |
| AC-06 | gateway/key rotation/backup restore 중 철회된 lease 부활 없음; revocation journal 대조 후 새 발급 |
| AC-07 | UI 없이 request→download→kubectl 제한 조회→revoke, GPU 사용량/작업 상태에 부수 효과 없음 |
| AC-08 | direct native를 채택하면 동일 권한·RBAC cleanup·token expiry·watch 회수 한계를 실제 클러스터에서 별도 검증 |

## v0.2 gateway 구현 범위와 비밀 경계

초기 gateway는 지원하는 경로만 라우팅한다: API discovery, 승인 namespace의 Pod/Job 목록·단건·watch, 승인 event, 별도 logs 권한의 Pod 로그. namespace/node/Secret/ConfigMap/RBAC 원문에 대한 cluster-wide list를 그대로 프록시하지 않는다. URL을 정규화한 뒤 resource/verb/namespace를 파싱하고 path traversal·임의 upstream URL·사용자 Authorization/Impersonate 헤더 전달을 금지한다. upstream은 등록 cluster의 고정 endpoint와 gateway 전용 최소권한 신원으로 연결한다. 첨부 token을 서비스 runtime에 mount하거나 end-user에 전달하지 않는다.

조회 결과는 검증된 Kubernetes JSON subset으로 투영한다. 승인된 metadata(name/namespace/UID/resourceVersion/필터된 label)와 상태 요약만 포함하고 env·credential reference·host IP·내부 경로·managedFields 등은 기본 제외한다. discovery도 실제 지원 resource/verb만 광고한다. 모든 kubectl 플러그인/describe/Table/protobuf 응답을 지원한다고 약속하지 않고, 우선 `kubectl get ... -o json`, 기본 get, 지원 watch/log 동작을 고정 client로 계약 시험한다. 지원하지 않는 응답 형식은 명시적으로 406/지원 오류로 응답하고 raw upstream body로 fallback하지 않는다.

같은 이름이 재사용되면 UID로 접근 권한을 다시 판단한다. event는 involvedObject UID, 로그는 pod UID/attempt/rank와 현재 logs 권한을 검사한다. upstream list continue/resourceVersion을 그대로 다른 사용자 scope에 전달하지 않는다. gateway pagination/watch cursor를 principal·lease revision·filter에 결합하고 만료/회수 후 재사용을 거절한다. 매 요청 및 stream 재인가에서 DB authority를 확인하며 role 축소 시 pending buffer도 폐기한다. 이 변환 비용/호환 범위는 R-07 수용 시험에 포함한다.

발급 API의 token 응답은 공통 업무 idempotency cache의 예외이며 재호출 시 현재 권한을 다시 검사해 새 단기 token을 발급한다. TLS CA/issuer/signing key는 비밀 저장소 참조로만 구성한다. 유출된 파일의 context/namespace를 바꿔도 gateway의 scope가 바뀌지 않는 것을 AC-02에서 시험한다.
