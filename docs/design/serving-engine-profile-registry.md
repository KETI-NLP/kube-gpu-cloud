# 사용자 추론 engine profile 내구 registry — v0.95

2026-09-21, 기반 `9a35a01`, schema055. P1의 실제 allocation authority/fence 설치가 막힌 동안
독립적으로 진행 가능한 P2-R1을 로컬 구현한 계약이다. 기존
[placement registry](serving-placement-registry.md), [사용자 gateway](user-serving-dispatch-gateway.md),
[호출·현재성](user-serving-drain-recovery.md)을 재사용한다. 실제 클러스터 engine이나 GPU 모델을 새로
수용한 변경은 아니다.

## 저장 계약과 API

schema055 `user_serving_engine_profiles`는 profile UUID별 append-only generation을 저장한다. 각 세대는
tenant/project, `user-serving-json-v1`, 고정 literal HTTPS IP/명시 port/path, CA SHA-256, 선택 TLS DNS 이름,
UTC 발급/만료, profile/catalog hash, 현재 policy admin과 revision, 사유를 고정한다. 첫 행과 교체는
`Approved`, 철회는 직전 bytes/hash를 복제한 `Revoked` tombstone이다. UPDATE/DELETE는 금지한다.

운영자 전용 표면은 다음과 같다.

- `GET/PUT /api/v1/projects/{project_id}/serving-engine-profiles[/{profile_id}]`
- `GET .../{profile_id}/history`, `POST .../{profile_id}:revoke`
- Python client의 list/get/history/publish/revoke
- `gpuctl serving engine-profiles|engine-profile|engine-profile-history|engine-profile-publish|engine-profile-revoke`

게시/철회는 generation `If-Match`, idempotency key, 현재 관리자/프로젝트, 감사와 같은 transaction을
사용한다. 같은 세대 경쟁은 advisory lock과 DB trigger로 직렬화한다. 과거 key replay는 기록된 과거 row를
반환하되 `active=false`이며 현재 세대로 보이거나 재게시하지 않는다. 같은 key의 다른 bytes는 거절한다.

## 공개 profile과 private transport 분리

API/DB에는 private key, token, CA 파일 경로를 저장하지 않는다. 서버의 private
`user-serving-transports-v1` 파일은 선택 `engine_trust` 배열에서 CA SHA-256을 로컬 CA 파일로 매핑한다.
게시 시 파일 bytes의 hash를 확인하고 매핑 descriptor hash를 generation에 고정한다. profile의 endpoint는
관리자만 게시하는 literal IP와 제한된 path이며 사용자 invocation body가 URL/header/credential을 선택할 수
없다. 새로운 CA 신뢰 앵커 설치는 여전히 private 배포 변경이고, 이미 설치된 앵커의 profile은 API 서버
재시작 없이 게시할 수 있다.

## backend 승인과 현재성

profile 게시만으로 group을 만들거나 backend를 호출하지 않는다. 기존 route/start 뒤
`UserBackendService.register`가 현재 group의 양 rank witness를 별도로 확인하고 기존
`serving_backends`에 승인한다. descriptor는 profile generation/profile hash와 실제 group/LWS/cluster/
namespace/configuration hash를 고정한다. 같은 profile은 여러 group에서 사용할 수 있지만 cache key는
profile row + group + LWS 세대이므로 다른 group의 client를 공유하지 않는다.

`UserServingCatalog.engine`은 호출할 때마다 DB의 최신 generation·state·기한·승인자 revision과 로컬 CA
stamp를 다시 확인한다. 한 UUID가 registry에 존재하면 철회·만료·scope 불일치·신뢰 앵커 변경 시 기존
private `engines` 항목으로 fallback하지 않는다. 새 generation은 기존 backend를 자동 교체하지 않으며
별도 backend 승인이 필요하다. 게시/갱신/철회는 group deadline, reservation, quota, Credit hold를 연장하거나
해제하지 않는다.

호출 전, issue transaction, 결과 transaction의 기존 exact descriptor 비교를 그대로 사용한다. profile이
갱신·철회·만료되거나 승인자/CA가 바뀌면 stale cache가 새 호출을 허용하지 않는다. 이미 한 번 전송된 동안
generation이 바뀌면 결과는 `Withheld`이고 재전송하지 않는다. 이전 engine client는 진행 중 호출을 강제로
닫지 않도록 process 종료 때까지 보존한다.

## 회계·검증 경계

registry는 새 회계기나 release 경로를 만들지 않는다. `serving_backends`, invocation journal/slot,
기존 usage/release·원장·Credit 경로만 사용한다. profile 철회/만료는 GPU 물리 반환이나 group 종료를
뜻하지 않으며 Unknown hold를 반환하지 않는다.

[통합 시험](../../tests/test_serving_engine_profile_registry.py)은 새 `/tmp` PostgreSQL과 합성 Kubernetes
graph/HTTPS engine으로 무재시작 publish→backend 승인→invoke, generation CAS, strict API/실제 Python
client/CLI, 승인자·scope·만료·CA drift·private fallback, 호출 중 교체/Withheld/1회 전송, backend pin,
과거 key, audit rollback, 불변 SQL, 실행 deadline/Credit hold 불변을 검증한다. schema049..054의 seeded
draft/OIDC/billing 보존과 반복 migration도 검증한다.

이는 로컬 registry 수용이다. 실제 cluster/GPU/host 변경은 없으며 P1-O3/V1/V2는 계속 열려 있다. 다음
독립 티켓은 P2-R2 scope provisioning이다. 실제 Kubernetes 변경 권한과 cleanup 영향을 먼저 고정하고
plan/apply/reconcile/delete를 분리해야 하며, 현재 시험 harness의 bootstrap을 운영 API로 복사하지 않는다.
