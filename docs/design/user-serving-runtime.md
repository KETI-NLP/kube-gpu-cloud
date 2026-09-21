# v0.86 — 사용자 LWS 실행 어댑터·현재 의존 객체 검사

v0.88: **[사용자 gateway NetworkPolicy·TLS 바인딩](user-serving-gateway-network.md)을 구현하고 실제 두 노드 CPU HTTPS 결과20/60과 잘못된 label/namespace 차단을 확인했다.** 전체69bootstrap 객체·executor를 정리하고 기존 controller/webhook·35DB를 보존했다. 제품 API 전체 클러스터 여정·운영 resolver·GPU/Credit은 남으며 [현재 상태](status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.87: **[사용자 실행 경로 등록·공개 실험 start·인증된 JSON gateway](user-serving-dispatch-gateway.md)를 API/Python/CLI와 전용 worker에 연결했다.** 현재 권한·승인 세대·양 Pod UID, 응답 유실/중지 뒤 재전송·결과 차단을 새 DB와 loopback TLS에서 검증했다. 실제 클러스터 gateway ingress/TLS·자동 참조 resolver·사용자 GPU/Credit 수용은 남으며 [현재 상태](status.md)를 따른다.

아래는 이전 단계 기록이다.

2026-09-21 KST, 기반 `c6f10fb`. [명세·예약 계약](user-serving-contract.md)에 운영자 전용 route와 격리된 사용자 실행 어댑터를 연결했다. [검증 JSON](../evidence/user-serving-runtime-2026-09-21.json)과 [현재 상태](status.md)를 함께 읽는다.

**실제 두 노드 CPU 실행·통신을 확인했다. 공개 start, 인증된 HTTP 추론 endpoint, 사용자 LWS의 실제 GPU·Credit 정산은 아직 열지 않았다.** 제품의 기본 `DisabledServingLaunch`, 기존 trial runtime의 사용자 profile 차단, `execution_enabled=false`·`endpoint=null`·`serving=false`는 유지한다. 이번 adapter는 새 전용 scope에서 명시적으로 구성하는 실행 커널이다.

## 운영자 route와 모듈 경계

`contracts/serving_routes.py`의 `UserServingRoute`는 한 GroupAttempt에만 유효하다. tenant/project/pool, group/attempt UUID, 정규화한 WorkloadBinding SHA256, 저장된 manifest SHA256, 발급·만료 시간을 고정한다. 수명은 최대900초이며 실제 group deadline·start window·binding 만료를 함께 검사한다. 외부 URL이나 사용자 제공 raw PodSpec은 받지 않는다. HTTP API의 사용자 입력 모델이 아니고 route 등록/선택 catalog도 아직 아니다. 운영자가 보호한 구성과 고정 HTTPS 실행 자격을 composition에서 전달해야 한다.

| 고정 대상 | 실행 전 현재 검사 |
|---|---|
| cluster/namespace | kube-system UID, 전용 namespace UID·Active·serving-scope annotation |
| SA·node·Queue | UID, token 자동 mount 금지·pull secret 없음, Linux/architecture·Ready·압력/cordon/taint, Queue Open |
| PVC/PV | UID·Bound·volumeName·Filesystem/access mode·PV claimRef namespace/name/UID |
| Secret | UID·불변 여부·resourceVersion·선언 key 존재; 증거에는 값 미포함 |
| controller4개 | 각 namespace/Deployment UID, spec SHA256, observedGeneration와 replicas/updated/ready/available 일치 |
| LWS webhook2개 | Mutating/Validating 구성 UID·webhooks SHA256, fail-closed, CREATE/LWS 및 양 역할 Pod 적용 여부 |
| DNS | kube-system Service UID·spec SHA256·ClusterIP 목록·TCP/UDP53·DNS Pod selector |
| NetworkPolicy | 전용 namespace의 완전한 목록이 승인 객체 하나뿐인지, UID·정확한 spec·미삭제 여부 |

기존 agent의 순수 dependency 검사를 공용 `contracts/dependencies.py`로 이동하고 호환 import를 유지했다. 서버가 agent 패키지를 import하지 않는다. 서버 `adapters/user_lws_runtime.py`가 TLS API 읽기/생성/정리를 수행하고 `serving_webhooks.py`가 selector/rule 적용 여부를 판정한다. Pydantic 계약과 I/O를 domain/application에 들여오지 않는다. DB schema050·기존 migration001..050·API snapshot·dependency lock은 변경하지 않았다.

`ServingGroupWorker(uow, runtime, authority=runtime)`로 내부 연결한다. worker가 현재 소유자 권한·정책·Credit/할당 상태를 검사하고 Create intent를 durable journal에 먼저 기록한다. adapter는 명령 발급 전 authority 검사와 실제 POST 직전의 의존 객체 검사를 각각 수행한다. 준비된 plan의 재컴파일·deadline 연장·POST 자동 재전송은 하지 않는다. route 만료나 controller/node 장애는 새 실행을 차단하지만, 원래 UID의 중지/삭제를 막는 조건으로 재사용하지 않는다.

## 네트워크와 webhook

namespace 전체 ingress/egress를 격리하고 같은 group label의 peer 통신 및 고정 DNS의 TCP/UDP53만 허용한다. DNS는 Service IP와 kube-system 안의 실제 Service selector에 일치하는 Pod를 모두 명시한다. 이는 DNAT 전후 주소 처리 차이를 고려한 제한이며, 다른 namespace의 임의 Pod나 일반 외부 egress 허용은 아니다. gateway ingress 규칙은 아직 없다.

NetworkPolicy는 규칙이 합쳐지므로 승인 정책 한 개의 존재만 검사하지 않는다. 전체 typed list에 추가 정책이나 pagination/remaining items가 있으면 거절한다. typed list 내부 객체의 생략된 apiVersion/kind는 목록 타입으로 해석하지만 명시적으로 다른 타입이면 거절한다. [Kubernetes NetworkPolicy의 결합·주소 변환 의미](https://kubernetes.io/docs/concepts/services-networking/network-policies/)를 따른다.

실제 테스트 클러스터의 LWS webhook은 `gpu-platform.dev/serving-test=true` namespace만 선택한다. 이 라벨 누락은 controller Ready 검사로 발견할 수 없었다. 새 검사는 namespaceSelector, objectSelector, CREATE rule, failurePolicy를 현재 namespace/LWS/leader/worker에 대조한다. 해석하지 않는 CEL matchConditions가 있으면 이번 계약은 거절한다. 시험 namespace에 라벨을 넣었으며 기존 webhook/controller 설정을 수정하지 않았다. [LWS controller 구현](https://github.com/kubernetes-sigs/lws/blob/v0.10.0/pkg/controllers/leaderworkerset_controller.go)의 rollout 기본값 사용도 확인했다.

이 검사는 여러 API 읽기를 하나의 원자 snapshot이나 admission policy로 만들지 않는다. 검사 이후 변경, 제3의 webhook, 외부 controller ConfigMap 내용, CNI의 모든 차단 방향, node/cluster 관리자 위협까지 수용한 것이 아니다. 운영 route 등록과 지속 감시·서버 측 admission·CNI 부정 시험은 후속이다. route는 권한/회계의 대체물이 아니며 독립 process fencing도 아니다.

## 실패·재시작·회계

| 상황 | 동작 |
|---|---|
| route/manifest/기한 불일치 | 네트워크 I/O 전에 거절 |
| SA/PVC/PV/Secret/DNS/controller/webhook/network 변경 | GET 검사 후 POST0 |
| authority 검사 후 변경 | create에서 다시 검사; POST0 |
| Create 응답 유실 | journal Unknown, 재생성0, quota/Credit 보류 |
| 같은 이름의 다른 LWS UID | 삭제0 |
| 시작 후 중지·LWS404 | ApiAbsent/Unknown 유지; 물리 사용·전체 반환 증거 없이 정산하지 않음 |
| route 만료·node 비정상 이후 정리 | scope/manifest/실행 UID가 일치하는 객체만 UID precondition으로 삭제 |

합성 Kubernetes와 새 임시 PostgreSQL로 위 경계를 검증했다. Secret 값과 사용자 명령을 오류/의존 객체 검사 결과에 싣지 않는다. 실제 cluster 시험은 실행 커널 수용이므로 Credit을 만들어 차감하지 않았고, 공개 API admission이나 GPU 자원 반환을 수용했다고 기록하지 않는다.

## 실제 CPU 시험과 실패 이력

`validate_user_lws_runtime_live.py`는 새 namespace·Queue·engine/executor SA·quota·NetworkPolicy·제한 RBAC를 생성한다. 운영자 자격은 bootstrap/진단/정리에만 쓰고 제품 adapter는 private0600 TokenRequest 자격과 고정 direct API TLS/CA를 사용한다. 두 worker에 각각 CPU250m·RAM256Mi, GPU0, guard 절대 기한150초, 읽기 전용 root·비root·restricted PSA로 실행했다. PVC/Secret/host 변경은 없다.

| 시도 | 결과와 후속 |
|---|---|
| live-sum | 가정한 kube-dns 서비스 이름404. 생성0. 실제 label 조회에서 유일한 DNS Service를 고정하도록 수정 |
| live-sum-2 | typed-list item의 생략 타입을 거절. LWS 생성0, bootstrap10개 회수. 명시 충돌은 계속 거절하도록 보완 |
| live-sum-3 | LWS 생성 후 webhook 대상 라벨 누락으로 controller rollout nil-pointer 로그·준비 timeout. 새 scope 전부 회수; webhook UID/selector 검사 추가 |
| live-sum-4 | 두 Pod Ready, 프로그램 결과 관측15초 내 미완료. scope 회수. 당시 Pod 로그가 없어 원인을 확정하지 않음 |
| live-sum-5 | DNS Pod selector 허용·진단 보완 후 양 rank 결과20, scope 회수 |
| live-squares | 두 Pod Ready지만 worker `gaierror` 재시도, 결과 관측15초 timeout. 원시 Pod/log 보존·scope 회수 |
| live-squares-2 | 관측 대기를 기존 프로그램 재시도70초와 맞춘75초로 수정. 제품 기한150초는 유지. 양 rank 결과60, scope 회수 |

성공2건은 같은 사용자 Python probe의 서로 다른 계산 인자다. 실제 모델의 품질이나 서로 다른 추론 엔진 호환성을 뜻하지 않는다. 결과는 peer TCP 응답과 양 Pod 로그로 확인했으며 인증된 외부 HTTP 호출이 아니다. DNS 지연/negative caching의 단일 원인은 확정하지 않았고 장기 SLA로 표현하지 않는다.

생성된6scope·bootstrap60객체를 UID 조건부 회수/404로 확인하고 각 executor 자격401을 확인했다. 원시 자료 `.local/workloads-v086/`에 실패·성공 모두 보존한다. 과거35DB는 정지 유지했고 새 persistent DB는 만들지 않았다. workstation1과 spark-6bd6 Ready·압력 없음, workstation2 control-plane/etcd·cordon을 다시 관측했다. 호스트 filesystem 수리 완료 여부나 CSI 건강 수용은 별도다.

## 검증과 다음 티켓

관련 고유220개 시험 통과(신규51개), DNS selector 최종 변경 뒤 해당51개를 재검증했다. Ruff/format543파일, mypy337제품 소스·새 harness1개, OpenAPI/요구사항268행/원본11hash, 기존 migration50·동결45자료·lock 보존을 확인한다. 전체3,545개는 수집만 했으며 전체 suite나 운영 수용이 아니다. 7wheel/398source·data 원문 일치를 확인했으며 상세는 증거 JSON을 따른다.

| 티켓 | 이번 상태 / 다음 완료 기준 |
|---|---|
| UW-LWS-2a | 완료: private group route·현재 의존 객체/LWS webhook 검사·실행 adapter·두 노드 CPU 커널 |
| UW-LWS-2b | 운영 route 등록/유일 선택/폐기·참조 resolver, 외부 controller 설정/지속 변경 감시·CNI 부정 시험. 사용자 binding 직접 제출 금지 유지 |
| UW-LWS-3 | 공개 start·인증된 사용자 HTTP gateway·고정 leader UID/세대·권한 회수·중지/drain. trial-model witness를 임의 프로그램에 재사용하지 않음 |
| UW-LWS-4 | 실제 모델/GPU·양 rank 장애/재시작·독립 사용/반환과 가격 snapshot·Credit 대조 |

다음 세션은 새 scope/DB로 2b/3을 진행한다. 이번 임시 route/token을 운영 설정으로 승격하거나 과거35DB를 재개하지 않는다. provider 독립 OIDC 이후 실제 SSO/tenant bootstrap·운영 배포/복구/HA·장기 실행/ETA도 전체 계획에 남는다.
