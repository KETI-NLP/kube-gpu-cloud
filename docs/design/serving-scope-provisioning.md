# 사용자 추론 실행 범위 내구 provisioning — v0.96

2026-09-21, 기반 `599a62e`, schema056. P1의 실제 allocation authority/fence 설치와 독립적으로 가능한
P2-R2의 로컬 제품 경로다. 시험용 `gateway_live_scope.py`/`training_volcano_scope.py`의 관리자 권한과
로컬 JSON을 운영 API로 복사하지 않고, 계획·승인과 외부 변경 worker를 분리한다. 이번 검증은 합성
Kubernetes API와 새 `/tmp` PostgreSQL만 사용했으며 실제 cluster/host/GPU를 변경하지 않았다.

## 계획과 공개 표면

운영자 `scope-plan`은 scope UUID와 현재 project에서 namespace/Queue/RBAC 이름을 결정적으로 만든다.
입력은 cluster UUID, 두 node 이름, CPU/GPU/memory/ephemeral-storage/Pod/LWS 상한, gateway namespace와
engine port, 기존 Secret/PVC/PV의 **이름 참조**, 60초~24시간 TTL과 사유뿐이다. API path나 임의 manifest,
Secret data, token, CA/private key는 받지 않는다. 응답은 생성 객체, exact collection/object path, desired
digest, 자원·권한·network·TTL·cleanup 범위를 보여 주지만 내부 ownership token과 manifest body는 숨긴다.

- `GET /api/v1/projects/{project_id}/serving-scopes[/{scope_id}]`
- `PUT .../{scope_id}/plan`
- `POST .../{scope_id}:apply|:reconcile|:delete`
- `GET .../{scope_id}/events`
- Python client의 plan/list/get/events/action
- `gpuctl serving scope-plan|scopes|scope|scope-events|scope-apply|scope-reconcile|scope-delete`
- 분리 프로세스 `gpu-platform-server serving-scope-worker`

plan과 action은 현재 policy admin/project, idempotency key, apply/reconcile/delete의 `If-Match`, 감사와 같은
transaction을 사용한다. scope advisory lock, `(cluster_uid, namespace|queue)` unique, 단일 active command로
동시 생성·중복 적용을 막는다. 게시한 plan은 수정하지 않으며 새 scope ID가 필요하다.

## 생성 객체와 권한 영향

제품이 소유하는 11개 객체는 restricted:v1.35 Namespace, ResourceQuota, LimitRange, namespace default-deny
NetworkPolicy, `agent-execution`과 `workload` ServiceAccount, namespaced Role/RoleBinding, Volcano Queue,
ClusterRole/ClusterRoleBinding이다.
각 객체는 scope UUID, 예측 불가능한 durable owner UUID, desired hash를 annotation으로 가지고 DB에는 logical
key, 순서, exact path/hash, create attempt, observed UID, 현재 결과/미확정 사유를 저장한다.

두 ServiceAccount의 경계를 분리한다. LWS Pod가 사용하는 `workload`는 token automount=false이고 어떤 Role에도
binding하지 않는다. 고정 transport가 사용할 수 있는 `agent-execution`도 token automount=false이며 이 plan은
token을 발급·저장하지 않는다. 그 권한은 다음으로 제한한다.

- 해당 namespace의 LWS get/list/create/delete와 Pod/Service/Event read/watch, Volcano PodGroup read
- plan에 이름이 고정된 Secret/PVC get
- 고정 `kube-system`/scope Namespace, 두 node, 해당 Queue, 이름이 고정된 PV get
- token 발급, Secret list/write, Pod exec, 다른 namespace/Queue, controller/webhook 변경은 허용하지 않음

별도 provisioning worker 자격에는 위 10개 종류/11개 객체의 exact-name 사전 조회와
create/get/UID-precondition delete,
cluster UID 대조를 위한 `kube-system` Namespace get이 필요하다. 이는 기존 user execution SA보다 강하고
Namespace/Queue/ClusterRole/ClusterRoleBinding의 cluster-scoped 변경을 포함하므로 **현재 live 승인 범위로
간주하지 않는다.** 실제 적용 전 이 권한과 생성 이름·quota·CNI 동작·회수 영향을 현재 cluster 승인과 다시
대조해야 한다. 기존 LWS/Volcano controller와 webhook은 계획·수정·삭제 대상이 아니다.

default-deny는 baseline일 뿐이다. 실제 group별 same-group/DNS/gateway 정책은 기존
`UserLwsRuntime`의 현재 route/binding 검증 대상이며 plan 응답에 `required-before-launch`로 표시한다.
route에 고정된 controller/webhook/DNS와 gateway namespace NetworkPolicy를 읽는 권한은 이 scope가 다른
namespace나 기존 cluster 객체로 암묵 확대하지 않는다. P2-D1이 고정 transport 자격과 exact route-read binding을
별도로 설치해야 한다. scope plan만으로 사용자 workload를 실행하거나 placement/backend를 승인하지 않는다.

## 내구 상태와 응답 유실 복구

scope는 `Planned → Applying → Ready` 또는 `Failed/Unknown`, 회수 시 `Deleting → Absent`다. command는
Apply/Delete goal과 Apply/Reconcile/Delete 현재 action, cursor, lease epoch를 보존한다. worker는 한 turn에
외부 요청 하나만 수행하고 POST/DELETE **전에** 객체 상태·attempt·의도를 커밋한다.

worker lease가 외부 요청 사이에 만료되면 같은 쓰기를 재전송하지 않고 객체/scope를 Unknown으로 만든 뒤
exact object path를 GET한다. POST 응답 유실 객체는 UID, 전체 제출 필드, scope/owner/hash가 모두 맞을 때만
UID를 고정한다. 모든 객체/command 전이는 현재 lease epoch와 만료 전 시각을 행 잠금으로 다시 검사하므로,
회수된 이전 worker의 늦은 응답은 UID나 상태를 바꾸지 못한다. 404이고 아직 UID가 없을 때만 create intent로
돌아간다. 다른 UID, owner, spec/RoleBinding
graph는 Failed이며 adoption하지 않는다.

Delete는 DB에 고정한 observed UID를 Kubernetes DeleteOptions precondition으로 보낸다. 성공/404/응답 유실
모두 다음 GET으로 확인하고, 같은 UID가 남아 있으면 같은 precondition delete를 계속한다. 다른 UID나 owner는
삭제하지 않고 Failed로 남긴다. 일부 생성 실패도 UID가 확인된 제품 객체와 exact owner가 재확인된 응답 유실
객체만 회수한다. 사용자 PVC/PV/Secret은 참조일 뿐 생성/삭제 목록에 없고 Namespace에 실행/반환 미확정
serving group이 있으면 API와 worker 모두 delete를 차단한다.

cluster identity/transport가 계속 불명확하면 command는 같은 쓰기를 하지 않은 채 Reconcile을 연속 최대 9회
시도하고
`Failed` command + `Unknown` scope로 멈춘다. 운영자가 원인을 고친 뒤 새 CAS reconcile/delete를 요청해야 하며
정상 객체 진척/확인 때 이 연속 계수는 0으로 돌아간다. 따라서 객체 수나 정상 claim 횟수는 중단 조건이 아니다.
무한 재시도나 timeout 기반 adoption/회수는 하지 않는다.

TTL은 실행 deadline, quota, Credit hold를 연장하지 않는다. 만료된 미사용/유휴 plan은 active command와
실행 group이 없을 때 durable automatic Delete command를 만든다. Unknown GPU/호출 slot/Credit을 timeout으로
해제하지 않으며 scope provisioning은 ledger, usage, reservation, quota, Credit 테이블을 전혀 쓰지 않는다.

## 검증 범위와 남은 live gate

[로컬 시험](../../tests/test_serving_scope_provisioning.py)은 단계별 11개 create 실패, 두 SA 권한 분리,
restricted namespace, POST/DELETE 응답 유실,
API/worker 객체 재생성, lease 만료, 동시 plan, 다른 UID/owner 충돌, RoleBinding graph drift, 현재 승인자/TTL,
자동 만료 회수, audit/idempotency/CAS, 불변 event/spec, 실제 API/Python client/CLI, controller/webhook 불변과
회계 무변경을 검사한다. [upgrade 시험](../../tests/test_user_serving_upgrade.py)은 schema049..055의 seeded
draft/OIDC/billing을 보존하고 새 네 테이블이 비어 있음을 확인한다.

이는 로컬 제품 구현 수용이지 실제 RBAC/CNI/LWS/Volcano 수용이 아니다. provisioner credential 배치,
ServiceAccount의 운영 credential 수명, plan 결과를 실제 placement에 게시하는 설치 여정은 P2-D1/A1/A2와
실제 범위 검토에 남는다. P1-O3의 allocation/fence/release와 V1/V2 실제 CPU/GPU 시험도 계속 열려 있다.
