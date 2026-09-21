# v0.88 — 사용자 gateway 네트워크·TLS 바인딩과 실제 CPU 검증

2026-09-21, 기반 `c38341c`. [시험 범위](user-serving-gateway-live-review.md), [검증 JSON](../evidence/user-serving-gateway-network-2026-09-21.json), [현재 상태](status.md)를 함께 읽는다.

운영자 승인 gateway Pod에서 사용자 LWS leader에 접근하는 NetworkPolicy와 TLS Secret 주입을 구현했다. 실제 workstation1·spark-6bd6에서 두 노드 CPU 계산20/60을 HTTPS로 받았고, 잘못된 label·namespace의 접속을 차단했다. **이번 수용은 네트워크/TLS 실행 경로다. 전체 플랫폼 API→등록→start→호출의 클러스터 배포, 실제 OIDC SSO, GPU 모델·Credit 정산 완료로 표현하지 않는다.**

## 계약·컴파일·저장

[ServingGatewayBinding](../../packages/contracts/src/gpu_platform_contracts/serving_gateway.py)은 운영자 전용 `user-serving-gateway-binding-v1`이다. 별도 namespace/ServiceAccount/Pod 이름과 UID, 승인된 Pod spec SHA256, 고유 gateway label, TLS Secret UID/resourceVersion, CA SHA256, TLS 서버 DNS 이름과 포트를 고정한다. 일반 사용자 workload 명세에 kubeconfig·서버 주소·Secret 값을 추가하지 않는다.

내부 `ServingGroupService.prepare(..., user_runtime=..., user_gateway=...)`가 기존 원자 예약/준비 트랜잭션에서 gateway binding을 정규화해 group의 불변 binding에 보존한다. [compiler](../../packages/server/src/gpu_platform/adapters/user_lws.py)는 다음을 생성한다.

- leader에만 `/run/gpu-platform/serving-tls` readonly Secret volume, `tls.crt`/`tls.key`/`ca.crt`, defaultMode0440을 mount한다. 기존 non-root/fsGroup 경계를 유지한다.
- `GPU_PLATFORM_TLS_CERT`, `GPU_PLATFORM_TLS_KEY`, `GPU_PLATFORM_TLS_CA`, `GPU_PLATFORM_TLS_SERVER_NAME`을 leader에 주입한다. 사용자는 기존 규칙상 `GPU_PLATFORM_` 환경을 선언할 수 없다.
- 사용자 mount가 TLS 경로의 부모/자식과 겹치거나 gateway port가 명세의 leader port와 다르면 거절한다. worker에는 key/Secret volume을 주지 않는다.
- gateway binding이 없으면 기존 compiler 결과와 isolated route를 유지한다. 기존 SQL001..051, schema051과 가격/Credit 규칙은 바뀌지 않는다.

새 `user-serving-gateway-route-v1`은 기존 route의 group/runtime/manifest/controller/webhook/DNS pins에 `gateway_policy`, `client_policy` 이름·UID를 추가한다. API의 route body는 contract로 구분하는 두 계약의 union이다. 기존 isolated route에 gateway 그룹을 끼워 넣거나 gateway route를 격리 그룹에 적용하면 실행 전 거절한다. 기존 UserServingRoute 모델을 별도 계약으로 보존한다.

## 네트워크 경계

engine namespace의 정책 집합은 정확히 두 개다. 기존 namespace 격리 정책은 같은 group peer 통신과 고정 DNS egress를 유지한다. 추가 정책은 leader label만 선택하고, 승인된 namespace selector **안의** gateway Pod label selector에서 온 TCP 한 포트만 허용한다. gateway namespace는 정확히 하나의 정책으로 Ingress를 격리하고 leader TCP 포트·고정 DNS로만 Egress를 허용한다.

이는 NetworkPolicy의 namespaceSelector와 podSelector 교집합 및 additive 정책 동작을 고려한 것이다. 같은 namespace에 추가 허용 정책이 있으면 제한이 넓어질 수 있어 전체 목록/UID/spec를 비교한다. [Kubernetes 공식 NetworkPolicy 문서](https://kubernetes.io/docs/concepts/services-networking/network-policies/)를 기준으로 설계했다. NetworkPolicy가 ServiceAccount를 직접 인증하는 것은 아니다. SA/Pod UID/spec는 제품이 따로 확인하며, gateway namespace의 Pod/label/정책 작성 권한은 운영자에게만 있어야 한다.

live 검사에서는 다음을 거절한다.

- namespace·SA·Pod·Secret UID/Secret version 변경, immutable=false, 다른 CA.
- 같은 gateway label의 Pod가 둘 이상 있거나 pagination으로 목록이 불완전한 경우.
- 승인 Pod spec 변경, token automount, host namespace, 부가 컨테이너, 재시작/비실행 상태.
- engine/client 정책의 누락·추가·UID/spec 변경, selector/port 범위 확대.

`check_current()`는 시작 창이 지난 실행 그룹에도 현재 route/dependency 검사를 수행한다. 새 Create 권한이나 유효시간을 연장하지 않는다. 제품 catalog는 gateway가 있는 그룹의 witness 전에 현재 DB route/승인자 유효성을 읽고, DB 잠금을 놓은 뒤 이 검사를 수행한다. dependency 검사 실패 시 HTTPS POST가 없다. 기존 호출 후 권한/신원 재검사와 Unknown/Withheld 규칙도 유지한다. 실행되지 않는 동안의 지속 감시/독립 fence까지 구현한 것은 아니다.

## TLS와 호출 주소

기존 backend는 literal leader IP로 연결하면서 IP SAN을 검증했다. 새 gateway 경로는 Pod IP를 할당 전에 알 수 없는 문제를 해결하기 위해 **접속 IP와 TLS DNS 신원을 별도로 고정**한다. config의 선택 필드 `tls_server_name`은 승인 binding의 이름/CA hash와 같아야 한다. URL은 여전히 literal IP이며 현재 leader IP·포트를 witness로 확인한다. DNS로 임의 엔진 주소를 선택하거나 인증서 검증을 끄지 않는다.

httpx/httpcore의 `sni_hostname` extension으로 TLS 이름을 전달한다. 저장소에 설치된 코드에서 동작을 확인하고 실제 loopback TLS에서 올바른 DNS 이름의 성공·틀린 이름의 연결 실패/POST0을 검증했다. 플랫폼/OIDC/Kubernetes credential, Cookie, ambient proxy, redirect를 전달하지 않는 기존 제한을 유지한다. TLS 검증 성공은 모델 적재/정확도 증거가 아니다.

`UserServingCatalog(..., uow=...)` 또는 `load(..., uow=...)`로 현재 route reader를 연결한다. 제품 entrypoint가 이를 주입한다. gateway 그룹에 이 연결이 없으면 witness 단계에서 차단한다. operator engine config는 다음처럼 기존 항목에 DNS 이름만 추가한다.

```json
{
  "profile_id": "<고정 profile UUID>",
  "group_id": "<현재 group UUID>",
  "lws_uid": "<Create receipt UUID>",
  "server": "https://<현재 leader Pod IP>:8080",
  "path": "/custom/infer",
  "ca_file": "/private/engine-ca.pem",
  "ca_sha256": "<binding과 같은 SHA256>",
  "tls_server_name": "engine.<전용 namespace>.internal"
}
```

## 실제 시험과 실패 이력

[scripts/validate_user_lws_runtime_live.py](../../scripts/validate_user_lws_runtime_live.py)의 opt-in `--gateway`와 [별도 probe](../../scripts/user_gateway_live_probe.py)를 사용했다. 기존 CPU 커널 모드는 유지한다. 실제 클러스터 caller는 표준 라이브러리 probe이며 제품 UserHTTPSBackend는 별도의 loopback TLS 시험에서 검증했다. 두 프로그램 변형은 동일 probe의 sum/squares 인자이며, 일반 모델 두 개를 수용한 것은 아니다.

| 실행 | 결과 | 생성/정리 | 한계/비고 |
| --- | --- | --- | --- |
| live-sum | 생성 전 NetworkPolicy 검사 실패 | bootstrap23/23, executor401 | caller Pod는 생성됐으나 LWS는 발송하지 않음 |
| live-sum-2 | 양 rank 결과20, gateway HTTPS 성공; 틀린 label/namespace 실패 | 23/23, executor401 | 초기 부정 probe는 연결 실패 유형을 분리하지 않아 강한 CNI 판정은 아래 재시험을 기준으로 함 |
| live-squares | 양 rank 결과60, gateway HTTPS 성공; 각 부정 caller TCP connect timeout4회/연결0 | 23/23, executor401 | DNS 해석 성공을 별도로 확인; TLS 인증 실패/서버 준비 실패를 CNI 차단으로 계산하지 않음 |

첫 검사 실패 후 client 정책을 `policyTypes=[Ingress,Egress]`와 ingress 규칙 생략으로 표현했다. 빈 ingress 배열을 Kubernetes가 생략하는 표현 차이를 피하며 차단 의미를 유지한다. 이후 요청/실제 NetworkPolicy spec를 기록하고 정확한 비교로 통과했다. 첫 실패 기록은 지우지 않는다.

양 engine 각각250m/256Mi, caller3개 각각25m/96Mi, 합계575m/800Mi·GPU0이다. engine guard150초/caller native deadline220초이며 생성한 모든 자원을 UID 조건부로 회수했다. 세 scope의 bootstrap69객체404, executor3개401과 기존 controller4개/webhook2개 설정/UID 보존을 사후 읽기로 재확인한다. 개발 호스트와 실행 노드를 구별하고 보존35DB는 시작/migrate하지 않았다. 새 persistent DB0, GPU/PVC/host/기존 controller 변경0이다.

성공 caller에도 DNS 준비를 포함한 재시도가30/31회 있었다. 이 결과를 DNS 지연 SLA로 표현하지 않는다. API/namespace 삭제를 독립적인 프로세스 반환/정산 증거로 쓰지 않는다. 현재 CPU probe에는 사용자 Credit 정산이 없다.

## 추적·다음 세션

| 티켓/요구 | 이번 완료 범위 | 다음 수용 기준 |
| --- | --- | --- |
| UW-LWS-3c-network, FR-49/50/87 | gateway binding·leader TLS compiler·route v2·정확한 정책 검사, 실제 두 노드 HTTPS20/60 및 CNI 부정 시험 | 전체 제품 API 호출과 연결한 클러스터 여정 |
| UW-LWS-2c, FR-02/03, UR-01 | 운영자 내부 prepare에 불변 gateway binding 저장 | 운영 placement/참조 resolver와 API/CLI prepare, 일반 사용자가 자원 UID/credential을 주입하지 못함 |
| UW-LWS-3d/4, FR-14/15, UR-02 | 현재 권한/기한·Unknown/Withheld·hold 보존 회귀 | 양 rank 최종 종료/사용량·drain·실제 GPU 모델과 Credit 대조 |

**이 client NetworkPolicy는 전체 API 서버 배포 정책이 아니다.** 외부 API ingress·DB/Kubernetes API egress를 허용하지 않는다. 이번 실제 probe는 권한 없는 data-plane caller Pod에서 실행했으며, API/OIDC/journal은 로컬 시험으로 검증했다. 다음 묶음에서는 운영 resolver와 API/control 경로·data-plane caller의 배포 구성을 명시적으로 연결해야 한다. 허용 대상을 무조건 넓히거나 port-forward로 CNI 검증을 우회하지 않는다.

다음 세션은 새 DB/scope에서 제품 API→사용자 draft/reserve→운영 prepare/route→사용자 start→등록 backend invoke→stop까지 이어지는 구성을 구현한다. 그 뒤 실행 중 Pod 교체/권한 회수/정책 변경, drain·물리 반환·사용량/가격 snapshot을 실제 observer와 대조하고 GPU 모델로 확장한다. 운영 OIDC 제공자·tenant bootstrap/CLI login, 배포/backup restore/HA·장기 실행/ETA·선택 UI는 전체 계획의 별도 후속 범위다.
