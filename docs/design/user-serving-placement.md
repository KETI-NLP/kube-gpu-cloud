# 사용자 추론 운영 placement와 prepare — v0.89

2026-09-21. UW-LWS-2c-prepare를 구현한다. API/CLI에서 승인된 실행 위치를 선택하고 기존 미전송 예약을 실행 그룹으로 전환한다. `prepare`는 Kubernetes 객체를 생성하거나 사용자 명령을 실행하지 않는다. 전체 클러스터 제품 배포 수용은 후속 UW-LWS-3c-composition이다.

## 계약과 책임

| 계층 | 구현과 책임 |
|---|---|
| 공개 계약 | `ServingPrepareInput`: `profile_id` UUID 하나. URL·token·runtime·추가 필드는 422 |
| 운영 승인 | `ServingPlacementProfile`: `user-serving-placement-v1`, profile UUID, tenant/project/pool/deployment UUID, 대상 deployment revision, `WorkloadBinding`, 선택 `ServingGatewayBinding` |
| private catalog | 기존 `user-serving-transports-v1` 파일에 선택 `placements` 배열. private 파일 권한 검사, 중복 profile 거절, 시작 시 검증·복사. API origin/CA/credential은 기존 고정 transport만 사용 |
| resolver | 현재 Namespace/SA/두 Node/Volcano Queue/PVC/PV/Secret을 GET으로 읽어 승인된 UID와 대조. 논리 저장소·Secret ID와 rank/key의 완전한 대응 검사. gateway 선택 시 Pod spec/UID·Secret 버전/CA까지 재검사 |
| application | 현재 운영자와 사용자 권한, 명세/정책, CAS, idempotency, quota/Credit 예약 교체. 외부 조회 동안 DB 트랜잭션을 유지하지 않음 |
| 실행 | 기존 등록 route·명시 start·worker가 이후 controller/webhook/DNS/NetworkPolicy와 현재 참조를 다시 검사하고 외부 Create를 journal에 기록 |

이는 **승인된 이름/UID 매핑을 현재 객체와 대조하는 resolver**다. 노드 자동 탐색·최적 배치·자동 Secret/PVC 생성 기능은 아니다. 두 rank와 Volcano Queue를 요구한다. Kubernetes namespace/Queue·네트워크 준비는 운영 작업으로 남는다. 일반 사용자 argv/이미지/요청 payload를 제품이 특정 모델로 바꾸지 않는다.

프로필은 불변 private catalog의 시작 시 snapshot이다. 공개 등록/수정 API나 hot reload는 없다. 프로필의 원래 `issued_at`/`expires_at`을 연장하지 않는다. 대상 deployment와 revision에 묶이며 다른 배포에 재사용할 수 없다. 새 execution attempt ID와 실제 quota 예약에 따른 deadline은 기존 원자 admission이 최종 부여한다. 이 때문에 저장된 실행 runtime hash는 입력 프로필 전체 hash와 다를 수 있다.

## API와 CLI 순서

```text
POST /api/v1/user-serving-deployments/{deployment_id}:prepare
Authorization: Bearer <operator credential>
If-Match: "2"
Idempotency-Key: <stable key>
{"profile_id": "<approved UUID>"}
```

응답은 `group_id`와 현재 `deployment` 공개 view다. runtime 참조·Secret 값·운영 credential을 반환하지 않는다. 감사에는 profile ID, 승인 binding/runtime/gateway의 SHA256, group ID와 `dispatch_enabled=false`만 추가한다.

```text
gpuctl --url <API> --token-file <private operator token> serving prepare-user <deployment> <profile> --revision 2 --key <key>
```

Python은 `Client.prepare_user_serving(deployment_id, profile_id, revision, key)`다. 기존 사용자의 draft → reserve, 운영 prepare → route-register, 사용자의 start → invoke → stop 순서와 연결된다. backend 등록은 현재 실행 UID 확인 이후다. `prepare` 이후에도 사용자 start 전에는 worker Create가 없다.

현재 reserve의 시작 창은 30초다. 운영자는 draft ID가 정해진 뒤 **예상 reserve revision 2**에 대한 프로필과 scope를 미리 준비하고 서버 catalog에 반영한다. 이후 사용자가 reserve하고 운영자가 즉시 prepare한다. 프로필 만료나 예약 만료는 실패하며 재시도만으로 창을 연장하지 않는다. 짧은 예약 창에 수동 파일 편집/서버 재시작을 넣는 방식은 운영 수용 대상이 아니다. 후속 운영 profile 등록/폐기·자동 준비 조율이 필요하다.

## 트랜잭션·실패·회계

1. 현재 tenant 관리자 인증, 배포 확인, idempotency 조회, revision/Reserved 확인, 원래 owner의 submit 권한과 현재 policy 확인. 첫 트랜잭션을 rollback 종료한다.
2. 고정 cluster transport로 GET만 수행한다. 프로필의 배포 범위·명세/정책 hash·승인 기한을 검사하고 현재 객체를 확인한다. 네트워크/잘못된 참조 오류는 값을 노출하지 않는 409/503이다.
3. 새 트랜잭션에서 운영자·owner 재인증/권한 확인, 동일 key 재확인, CAS/현재 정책/예약 기한 검증, 기존 미전송 예약 해제와 새 quota/Credit 예약, 불변 group/manifest·Create intent·audit·응답 저장을 함께 commit한다. compiler 실패 시 기존 예약 해제까지 모두 rollback한다.

동시 동일 key는 하나의 group만 만든다. 서로 다른 profile/revision을 동일 key로 요청하면 409다. 이미 성공한 요청의 replay는 외부 GET이나 재예약을 하지 않고 **현재 배포 상태**를 반환한다. 중지 후 replay가 과거 ExecutionPending을 복원하지 않는다. 현재 관리자 인증은 replay에도 필요하다.

GET 결과는 클러스터 잠금이나 실행 권한이 아니다. 조회 직후 외부 객체가 바뀔 수 있으므로 route 등록/실제 dispatch의 재검사를 유지한다. 준비 전 실패는 기존 hold를 보존한다. 미전송 stop은 안전 반환, Create 이후 stop/API404는 Unknown hold를 유지한다. 이번 작업은 independent usage·fence·Credit 정산 증거를 새로 만들지 않는다.

SQL001..051·기존 배포 상태 모델은 변경하지 않았다. 기존 내부 prepare 호출은 호환된다. 일반 운영 `serving=false`, draft `execution_enabled=false`, `endpoint=null`은 유지하며 별도 capability `user_serving_prepare=experimental-operator-placement-v1`을 표시한다.

## 검증 범위와 남은 배포 구성

새 PostgreSQL에서 실제 제품 API draft/reserve/prepare/route/start/backend/invoke/stop과 worker를 연결한다. Kubernetes transport와 모델 engine은 합성 fixture다. 별도 loopback HTTP 서버에 실제 Python client와 CLI 프로세스를 접속해 prepare/replay를 검증한다. 기존 HTTPS adapter·네트워크/Pod graph 시험도 회귀 검증한다. 이번 결과를 실제 CNI 또는 GPU 모델 성공으로 해석하지 않는다. 구체적 수치는 [검증 기록](../evidence/user-serving-placement-2026-09-21.json)과 [상태](status.md)에 기록한다.

v0.88 gateway client 정책은 leader와 DNS egress만 허용하고 ingress가 없다. 이 정책으로 전체 API 서버를 배포하면 DB/Kubernetes API 조회와 사용자 ingress가 막힌다. 이번에 정책을 완화하지 않았다. 다음 구성은 다음 기준을 충족해야 한다.

| 후속 티켓 | 구현·수용 기준 |
|---|---|
| UW-LWS-3c-control-network | 별도 version의 운영 gateway 정책/계약으로 frontend ingress, 고정 DB TLS endpoint, 고정 Kubernetes API egress를 명시. namespace/SA/Pod·정확한 정책 집합·인증서·origin pin을 함께 검사. `0.0.0.0/0`, hostNetwork 또는 port-forward로 CNI 수용을 대체하지 않음 |
| UW-LWS-3c-composition | 새 test scope/DB에 실제 API·worker·제품 HTTPS adapter를 연결. 두 CPU 프로그램의 draft→reserve→prepare→route→start→invoke→stop을 journal·Pod UID·정책 차단 증거와 대조. 초기 실패도 보존하고 모든 새 UID/credential 정리 |
| UW-LWS-placement-registry | 운영자 profile 등록/폐기 CAS·내구 이력·현재 승인자 권한과 catalog 세대 검증. profile 갱신이 예약/기한을 자동 연장하지 않는 시험. namespace/네트워크 준비는 reserve 전에 완료 |
| UW-LWS-3d/4 | 요청 진행 중 drain·양 rank 장애/재시작, 독립 사용량·전체 반환·fence 관측, 실제 두 GPU 모델·내부 Credit 정산. Unknown을 API404로 반환 처리하지 않음 |

개발 호스트와 실행 클러스터를 구분한다. 이번은 개발 호스트 로컬 시험이며 클러스터 접속·변경·GPU 실행은 하지 않는다. workstation1 건강 상태는 이번 실행에서 새로 확인한 사실이 아니다. 실제 배포 주소·운영 DB/TLS topology·OIDC 제공자는 미확정으로 남긴다.
