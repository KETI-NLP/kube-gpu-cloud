# v0.87 — 사용자 실행 경로 등록·시작·JSON 추론 gateway

v0.88: **[사용자 gateway NetworkPolicy·TLS 바인딩](user-serving-gateway-network.md)을 구현하고 실제 두 노드 CPU HTTPS 결과20/60과 잘못된 label/namespace 차단을 확인했다.** 전체69bootstrap 객체·executor를 정리하고 기존 controller/webhook·35DB를 보존했다. 제품 API 전체 클러스터 여정·운영 resolver·GPU/Credit은 남으며 [현재 상태](status.md)를 따른다.

아래는 이전 단계 기록이다.

2026-09-21 KST, 기반 `fbd9258`. [현재 상태](status.md), [실행 커널 계약](user-serving-runtime.md), [검증 기록](../evidence/user-serving-dispatch-gateway-2026-09-21.json)을 함께 읽는다.

운영자가 준비한 사용자 GroupAttempt에 경로를 등록하고, 사용자가 명시적으로 시작하며, 고정된 leader HTTPS로 사용자 JSON을 전달하는 API/Python/CLI와 전용 worker를 구현했다. 운영자 등록만으로 실행하지 않는다. 모델 이름·프로그램·JSON 필드는 사용자가 정한다. 기존 고정 모델 시험의 CompletionOutput/witness를 임의 프로그램에 적용하지 않는다.

이번 수용은 **새 임시 PostgreSQL + 합성 Kubernetes graph + 실제 loopback TLS**다. 실제 클러스터의 사용자 HTTPS 수용이나 운영 배포 완료가 아니다. v0.86의 두 노드 CPU 커널 수용은 별도 이력이다. 이번에는 클러스터에 접속하거나 변경하지 않았다.

## 1. 실행 경계와 구성

`UserServingDraft → reserve → 내부 prepare → 운영 route 등록 → 사용자 start → user-serving-worker → backend 등록 → invoke` 순서다. prepare는 현재 운영자가 명시적인 binding으로 호출하는 내부 작업이다. 자동 placement/참조 resolver와 일반 사용자용 prepare API는 아직 없다. 예약·시작 창은 기존 30초이며 관리 작업 중 만료되면 새 예약/그룹이 필요하다.

서버 local 개발 설정의 `user_serving_catalog`에 소유자 전용 0600 JSON 파일 경로를 넣는다. 이 파일을 읽지 못하거나 해당 cluster/profile이 없으면 차단한다. 사용자 API는 API 서버 URL·CA·토큰 경로를 받지 않는다.

```json
{
  "contract": "user-serving-transports-v1",
  "clusters": [
    {
      "cluster_uid": "00000000-0000-4000-8000-000000000001",
      "server": "https://127.0.0.1:6443",
      "ca_file": "/private/cluster-ca.pem",
      "ca_sha256": "<검증한 CA SHA256>",
      "token_file": "/private/executor.token"
    }
  ],
  "engines": [
    {
      "profile_id": "00000000-0000-4000-8000-000000000002",
      "group_id": "<현재 group UUID>",
      "lws_uid": "<Create receipt의 LWS UUID>",
      "server": "https://<현재 leader Pod IP>:8080",
      "path": "/custom/infer",
      "ca_file": "/private/engine-ca.pem",
      "ca_sha256": "<검증한 엔진 CA SHA256>"
    }
  ]
}
```

위 값은 형식 예시이며 실행 가능한 클러스터 설정이 아니다. 엔진 항목은 생략할 수 있다. 실행 후 LWS/Pod 신원과 인증서를 확인해 설정을 추가하고 API를 재시작한 뒤 backend를 등록한다. hot reload는 구현하지 않았다. 캐시된 엔진과 설정이 달라지면 재시작을 요구하며 조용히 새 대상으로 전달하지 않는다. 재시작이 이미 Issued인 Create/추론 요청을 재전송하지 않는다.

```bash
python -m gpu_platform.entrypoints.main user-serving-worker --config /private/config.json
```

이 worker는 등록된 사용자 그룹만 처리한다. 기본 worker/기존 trial 실행 gate는 유지한다. `user-serving-worker --once`는 현재 권한·기한을 reconcile한 뒤 한 명령을 처리한다. 자격/route 철회는 새 생성과 호출을 차단하고 기존 UID를 대상으로 중지를 요청한다. 삭제 완료가 물리 자원 반환을 의미하지 않는다.

`/capabilities`에는 `user_serving_dispatch=experimental-registered-group-start-v1`, `user_serving_invocations=experimental-registered-json-https-v1`을 추가했다. 기존 `serving=false`, draft `execution_enabled=false`, `endpoint=null`은 일반 운영 수용을 뜻하는 기존 계약으로 유지한다. 명시적인 실험 API 존재와 일반 서비스 출시 상태를 구별해야 한다.

## 2. API·CLI 계약

아래 suffix는 `/api/v1/user-serving-deployments/{deployment_id}` 뒤에 붙인다. 쓰기에는 Idempotency-Key를 요구한다. route의 If-Match는 등록 generation이며 최초0, start의 If-Match는 deployment revision이다. backend revision은 최초0/활성1/철회2/재등록3으로 기존 CAS 규칙을 따른다. 응답에 generation과 revision을 모두 제공한다.

| 메서드·suffix | 접근/입력 | CLI |
| --- | --- | --- |
| GET `/route` | 현재 owner/manager, 경로 digest/세대/시작 여부; credential/raw route 제외 | `serving user-route` |
| POST `/route` | policy admin, UserServingRoute + If-Match; 현재 의존 객체 GET 검증 | `serving user-route-register` |
| POST `/route:revoke` | policy admin + If-Match; 일방향 철회·중지 | `serving user-route-revoke` |
| POST `:start` | owner/manager + If-Match; 원래 소유자의 현재 submit 권한/정책도 확인 | `serving start-user` |
| POST `/backend` | policy admin; profile_id/revision/reason; 현재 양 rank witness 검사 | `serving user-backend-register` |
| GET `/backend` | 현재 호출 권한; group/LWS/config digest/세대; 주소·파일 경로 제외 | `serving user-backend` |
| POST `/backend:revoke` | policy admin + If-Match; 호출 승인 철회, 물리 종료 아님 | `serving user-backend-revoke` |
| POST `/invoke` | 현재 호출 권한; `{"payload": {"사용자 정의": "JSON"}}` | `serving invoke-user ID payload.json --key KEY` |
| GET `/invocations/{id}` | 현재 권한 + 원래 호출자 전용 결과 조회 | `serving user-invocation` |

Python Client는 동일 API를 호출한다. [OpenAPI](../../api/openapi.json)를 함께 갱신했다. `start_requested=true`는 DB 의향 기록이며 `dispatch_confirmed=false`다. 실제 그룹 상태는 기존 group 조회로 확인한다. legacy CompletionOutput/backend 조회 경로에서 새 계약을 요청하면404로 거절한다. 관리·OIDC 자격을 사용하며 새 사용자 gateway 전용 위임 토큰 발급은 아직 제공하지 않는다.

## 3. 데이터·상태·트랜잭션

migration051은 `user_serving_routes`와 `user_serving_starts`를 추가한다. 기존001..050은 수정하지 않는다. route는 tenant/project/deployment/group/attempt와 runtime/manifest digest, 승인자 revision·유효시간을 고정한다. 그룹당 활성 route는 하나다. 생성 후 내용 수정·삭제를 금지하고 revoked_at만 일방향 갱신한다. start는 group당 하나이며 같은 route의 외래키로 묶고 수정/삭제를 금지한다.

등록은 DB 잠금 아래 권한·CAS·미시작 상태를 확인하고, 잠금을 놓은 동안 실제 참조 GET 검증을 수행한 뒤 다시 잠금/권한/정책/CAS/시작 창을 확인해 감사 기록과 함께 commit한다. 시작 후 route 변경은 거절한다. 원래 요청을 재전송하면 그 등록 ID의 현재 상태를 반환하며 이후 세대를 과거 요청 결과로 바꾸지 않는다.

Create/삭제는 기존 `serving_commands`의 durable Issued→Done/Unknown 경로를 사용한다. route 등록과 start만으로 Credit을 새로 청구하거나 외부 POST를 보내지 않는다. 발송 전 실패는 미전송 취소 경로를 사용하고, Issued 뒤 응답 유실은 Unknown으로 보존한다. Create 재전송이나 타 UID 삭제를 하지 않는다.

추론은 기존 `serving_invocations`, backend binding과 group별 미확정 슬롯을 재사용한다. 새로운 witness는 `user-serving-json-witness-v1`, backend는 `user-serving-json-backend-v1`이다. input digest에 프로토콜 이름을 넣어 legacy 요청과 혼동하지 않는다. 입력 원문은 journal/감사에 저장하지 않는다. 성공 JSON 결과는 기존 결과 보존/삭제 규칙을 따른다.

1. 현재 호출 권한·원래 owner 정책·Run 상태·기한·활성 route/start/backend를 확인한다.
2. DB 잠금 밖에서 현재 양 rank를 조회한다. 잠금 후 현재 권한/세대를 재검사한다.
3. 등록 당시 group/LWS/양 Pod UID/leader UID/IP와 일치하는지 확인한다. Issued·미확정 슬롯·감사·backend binding을 같은 트랜잭션에 기록한다. 감사 실패는 전체 rollback하며 엔진 I/O가 없다.
4. 잠금을 놓은 뒤 고정 HTTPS로 한 번 호출한다. 같은 key가 동시에 도착하면 Issued 또는 기존 결과를 반환한다.
5. 완료 후 권한/route/backend/기한과 실행 신원을 다시 확인한다. 일치하면 Succeeded, 응답 유실/잘못된 응답은 Unknown, 권한 회수·중지·신원 변경은 Withheld로 처리하고 결과를 내보내지 않는다.

Unknown/Withheld는 새 key로 우회하지 못하게 슬롯을 유지한다. API 재시작·재전송·HTTP 응답 미수신을 실행 취소 증거로 삼지 않는다. 물리 종료/전체 반환의 사용자 runtime 수용 전에는 자동 reset/refund하지 않는다. 이 단계는 동기 JSON 단일 요청만 지원하고 streaming·batch·재개 가능한 HTTP 취소는 별도다.

## 4. 권한·네트워크·엔진 신원

등록은 현재 policy admin만 허용한다. 승인자 비활성/revision 변경, route 유효시간 만료, owner submit 권한·멤버십·정책 변경, 중지·deadline 초과는 새 실행/호출을 막는다. 읽기와 재전송에도 현재 호출자 권한을 확인한다. backend 철회는 실행 중인 프로그램을 강제로 취소했다는 뜻이 아니다.

UserLeaderWitness는 bounded typed StatefulSetList/PodList의 pagination·중복 UID를 거절하고 전체 소유 그래프와 LWS 명세를 검증한다. 정확히 두 rank, 현재 node UID/건강, 이미지/명령/자원/볼륨/SA/host 설정/보안 설정/사용자 환경을 확인한다. 허용한 LWS controller 환경 외 추가 env/envFrom, 부가 컨테이너, 재시작은 거절한다. 두 번의 완전 조회에서 양 Pod UID·leader IP가 같아야 한다. 이는 현재 실행 신원 증거이며 모델 적재·정확도나 실제 멀티노드 연산의 증거가 아니다.

운영 설정은 literal Pod IP의 HTTPS origin/명시 port/고정 path를 사용한다. 엔진 인증서 CA를 SHA256으로 고정하고 IP SAN/TLS 인증을 검증한다. 현재 leader IP와 명세의 readiness port가 일치해야 한다. 사용자 URL/header, redirect, ambient proxy, Cookie, 플랫폼/OIDC 토큰, Kubernetes executor 토큰은 엔진으로 전달하지 않는다. Kubernetes Pod proxy를 엔진 호출 통로로 사용하지 않는다.

입력 UTF-8 JSON object32KiB/깊이16, 응답 JSON object64KiB, 최대30초 또는 그룹 잔여 기한 중 짧은 값으로 제한한다. NaN/Infinity/중복 응답 key/압축/redirect/잘못된 Content-Type/큰 응답은 거절하고 재전송하지 않는다. 인증된 호출 횟수는 GPU 사용량 측정값이 아니다. Credit은 기존 자원 할당/반환 증거와 가격 snapshot으로 정산하며, 호출 성공만으로 hold를 반환하지 않는다.

**현재 v0.86의 isolated NetworkPolicy에는 gateway ingress가 없다.** 이번 adapter를 실제 클러스터에서 사용하려면 별도 gateway workload 신원·NetworkPolicy와 엔진 TLS 인증서 주입을 설계/컴파일/검증해야 한다. 임의 egress 허용·NetworkPolicy 삭제·관리 kubeconfig 전달로 우회하지 않는다. 엔진 Pod 교체 시 고정 IP/UID가 바뀌면 새 운영 설정·backend 승인이 필요하다.

## 5. 추적·검증·다음 구현

| 요구·티켓 | 이번 구현/증거 | 남은 수용 |
| --- | --- | --- |
| FR-49/50/87, UR-01, UW-LWS-2b | DB route registry·유일 선택·철회·private catalog·전용 worker/API/CLI | 자동 placement/참조 resolver, 운영 배포 구성 |
| FR-02/03/14/15, UR-02 | 현재 권한·승인자/정책 revision·기한·미전송 반환·Unknown 보존 | 물리 사용/전체 반환·실제 사용자 Credit 정산 |
| UW-LWS-3a | 공개 실험 start·generic JSON journal·현재 caller·고정 leader/양 Pod 세대·TLS adapter | 실제 gateway ingress/TLS·CPU 두 프로그램 사용자 여정 |
| UW-LWS-3b | 중지/회수 시 결과 Withheld·미확정 슬롯 유지·재전송 차단 | 지속 graph 감시·drain/실제 termination proof·취소 SLO |
| UW-LWS-4 | 구현 경계·후속 티켓 명시 | 실제 GPU 모델 분할·양 rank 장애/재시작·회계 |

[route 시험](../../tests/test_user_serving_routes.py), [호출/권한/동시성/CLI 시험](../../tests/test_user_invocations.py), [실제 loopback TLS](../../tests/test_user_gateway_https.py), [객체 그래프 부정 시험](../../tests/test_user_gateway_graph.py), [새 임시 DB upgrade](../../tests/test_user_serving_upgrade.py)를 검증 JSON의 실행 결과와 대조한다. 합성 Kubernetes 결과를 실제 CNI/GPU 증거로 표현하지 않는다.

다음 세션은 다음 묶음을 순서대로 구현/검증한다.

1. **UW-LWS-2c/3c**: 운영자 resolver/prepare 경로와 gateway 네트워크·TLS 구성. 전용 gateway SA/namespace/Pod selector·engine ingress port·CA/Secret UID/version을 binding과 compiler에 고정한다. 실제 test 클러스터에서는 새 DB/scope로 CPU 두 사용자 프로그램의 API→start→양 rank→HTTPS→stop까지 수용하고 타 사용자/다른 namespace 직접 접근을 거절해야 한다.
2. **UW-LWS-3d/4**: 사용자 runtime의 양 rank 사용량·최종 종료 관측·UID 교체/응답 유실/중지 drain과 Credit. API404만으로 반환하지 않으며 실제 프로세스·자원 반환과 한 번의 원장 정산을 대조한다. CPU 수용 후 GPU 모델/장애 시험으로 확장한다.
3. 운영 OIDC 제공자·tenant bootstrap/CLI login, 배포/backup restore/HA·장기 실행/ETA·선택 UI는 전체 계획의 별도 후속 범위다. 과거35DB와 동결45자료를 계속 보존한다.
