# v0.63 — backend 등록·회수·전용 호출 credential

후속 v0.64: [서명된 수용 자료 검증·파일 catalog](serving-catalog-contract.md)를 추가했다. 현재 승인·검토자 서명·설정/원본/credential 결합과 offline 검토를 구현했으며, 실제 GPU 자료와 운영 live witness 없이 기본 활성화하지 않는다. 아래는 v0.63 구현 당시의 이력이다.

2026-09-19, 기반 `ec8089d`, R-04c3b2의 local 계약. [호출](serving-invocations-contract.md)과 [철회/삭제](serving-invocation-disposition-contract.md)에 등록된 backend 선택·회수, 배포별 호출 권한을 연결했다. 실제 GPU 엔진 수용·운영 catalog 구현·OIDC·물리 생성 취소는 여전히 후속이다. 기본 catalog는 없고 `serving=false`·공개 launch gate를 유지한다. 클러스터·GPU·노드 디스크를 변경하지 않았다.

## 신뢰 경계와 모듈

`BackendCatalog.resolve(profile_id, group)`는 서버에 구성된 신뢰 port다. 이미 독립적으로 수용된 profile의 `BackendDescriptor`와 고정 `CompletionBackend`를 반환한다. 사용자 요청은 profile UUID만 선택하며 endpoint URL·CA·token·수용 hash·witness를 등록 body로 제출할 수 없다. catalog가 없거나 profile이 없으면503이며 등록/호출 의도가 만들어지지 않는다.

descriptor는 profile/group/LWS/cluster/namespace UID, 서로 다른 node UID2개, 모델 alias `trial-model`, 수용 자료 SHA256, 설정 SHA256, engine credential epoch, 고정 invocation audience다. group의 고정 binding과 일치해야 한다. 설정 hash는 실제 endpoint/CA/model/전용 engine credential 세대를 포괄해야 한다. hash 형식만 맞는 JSON은 수용 증거가 아니다.

**운영용 수용 자료 검증·catalog 구현은 아직 없다.** 이번 테스트의 `SyntheticCatalog`는 명시적인 fixture다. 기본 생성자는 운영 활성화 설정을 제공하지 않으며 테스트/신뢰 composition에서만 `create_app(..., completion_catalog=...)`로 연결한다. 기존 `completion_backend` 직접 주입과 catalog를 동시에 설정하면 거절한다. DB에 등록 이력이 있는 그룹은 직접 backend 주입으로도 등록 검사를 우회할 수 없다.

resolve는 로컬의 부작용 없는 조회여야 하며 DB transaction 안에서 네트워크 검증을 해서는 안 된다. 원격 두 rank 검증은 `engine.witness()`에서 transaction 밖에 수행한다. 실제 provider는 모델 파일·rank·전체 owner UID graph·현재 노드 신원을 확인해야 한다. Pod Ready나 이 문서의 모의 결과를 실제 acceptance로 승격하지 않는다.

## 관리 API·상태·멱등성

기준 경로 `/api/v1/serving-deployments/{deployment_id}`. 현재 tenant의 `policy_admin`만 등록/회수한다. 일반 사용자의 backend 조회는 현재 project membership을 요구하며, 관리자는 tenant 경계 안에서 조회한다. 등록 검증 시 원래 deployment owner의 현재 권한과 workload Run/철회·group Submitted·원래 기한을 다시 검사한다.

| API | 입력·동작 |
|---|---|
| GET `/backend` | 최신 등록의 공개 descriptor·상태·revision 조회; 없으면404 |
| POST `/backend` | `{profile_id, revision, reason}` + `Idempotency-Key`; 검증 후 원자 등록/교체 |
| POST `/backend/revoke` | `{revision, reason}` + `Idempotency-Key`; 현재 등록 및 그 등록의 전용 credential 회수 |
| POST `/invocation-credentials` | 현재 caller의 배포별 전용 credential 신규 발급/회전; token 원문은 응답에 한 번 제공 |
| DELETE `/invocation-credentials/{credential_id}` | 현재 원래 caller가 자신의 credential 회수; 반복해도 동일 기록 |

처음 expected revision은0이다. generation1의 Active revision1 → 회수하면2 → generation2 등록은3 → 회수4다. 활성 등록을 바로 교체하면 기존 등록은Revoked가 되고 새 등록revision3이 생긴다. generation별 등록 ID와 descriptor/witness는 불변이며 재활성화는 없다. 오래된 revision은412다. 등록/회수의 같은 key·같은 입력은 원래 등록 ID의 **현재 상태**를 반환하므로 회수 후 등록 요청 재전송이 Active를 복원하지 않는다. 같은 key·다른 입력은409다.

검증 전 transaction은 현재 권한·revision·descriptor를 읽고 종료한다. witness를 확보한 후 두 번째 transaction에서 권한·revision·group·descriptor·5초 witness freshness를 다시 확인한다. 검증 도중 회수/교체·owner 철회·중지·설정 변경이 있으면 등록하지 않는다. witness는 읽기 검증이므로 같은 등록 key의 동시 요청에서 여러 번 읽힐 수 있지만, DB 등록은 한 번이다.

승인자의 현재 policy_admin/disabled/revision도 사용 시 검사한다. 승인 권한이 바뀌면 기존 등록의 실행 사용이 차단된다. 상태 조회의 `Active`는 DB에 명시적 회수 시각이 없다는 뜻이며 현재 엔진 건강/권한의 보장이 아니다. `launch_authority=false`도 반환한다. group 상태·현재 catalog·권한·기한 검사는 매 호출에 별도로 적용된다.

## 전용 호출 토큰과 audience

고정 audience는 `gpu-platform:serving-invocation:v1`이다. 새 credential은 `gpi_` prefix와 암호학적 난수32bytes로 구성한 opaque bearer다. DB에는 SHA256과 ID·backend/caller·신원/소속 revision·발급/만료/회수 시각만 보존한다. 토큰 원문은 audit·idempotency·invocation·backend descriptor에 저장하지 않는다.

발급에는 기존 관리용 사용자 credential, 현재 submit 권한, 사용 가능한 등록과 실행 그룹이 필요하다. 만료는 `min(DB현재시각+60초, 원래 group deadline)`이다. backend/caller별60초에10회로 발급을 제한한다. 새 발급은 같은 caller/backend의 이전 credential을 원자 회수한다. 응답 유실 시 원문을 재조회하지 않고 새 발급으로 이전 것을 회수한다. rate limit 실패 시 기존 credential 회수도 rollback한다.

전용 credential은 해당 deployment의 completion·자신의 invocation 조회·철회/결과 삭제/disposition 경로에만 사용한다. 다른 deployment, 사용자 정보·quota·kubeconfig 등 일반 관리 API, backend 등록/회수·credential 추가 발급에서는 인증되지 않는다. 다른 caller의 결과 접근도 계속404다. 기존 관리 credential의 invocation 접근은 호환성을 위해 유지하며, 이 변경이 OIDC나 관리 인증 교체를 뜻하지는 않는다.

사용자 disabled, principal/membership revision 변경, membership 제거 후 재추가, 명시 회수, backend 교체/회수, 승인자 변경, 시간 만료를 매번 검사한다. **토큰이 DB 잠금을 기다리는 동안 회전될 수 있으므로**, intent 저장·결과 확정·disposition 변경은 공통 Credit guard/deployment 잠금을 얻은 뒤 scoped credential을 다시 인증한다. 그 뒤 회전은 같은 잠금이 풀릴 때까지 대기한다. 이미 읽기/전송 중인 네트워크 응답을 되돌리는 보장은 아니다.

이 토큰은 플랫폼 API의 제한된 호출 권한이다. 엔진으로 전달하는 bearer는 기존 `PinnedCompletionBackend`의 별도 private credential 파일이다. 사용자 관리 token이나 `gpi_` token을 upstream으로 전달하지 않는다. 실제 loopback TLS에서 outgoing Authorization이 별도 engine credential임을 검증한다. catalog descriptor의 `credential_epoch`는 이 엔진 credential 세대를 나타내며 caller token 회전과 별개다.

## 호출 중 회수·교체와 미확정 결과

새 요청은 현재 등록 descriptor와 catalog의 동일성을 확인하고 backend를 선택한다. witness 후, intent commit 전, 결과 commit 전에 같은 등록 ID가 현재 활성 상태인지 다시 확인한다. descriptor/engine credential epoch가 달라져도 차단한다. intent와 backend ID 결합은 전송 전에 같은 transaction으로 저장한다.

호출 중 등록·caller token·권한이 바뀌면 성공 결과를 저장/전달하지 않고 Withheld를 보존한다. upstream 통신·응답이 불명확하면 기존 Unknown 규칙을 유지한다. 엔진 I/O 중 DB 잠금을 잡지 않고 자동 재전송하지 않는다. 등록 교체·credential 회전은 Unknown/Withheld slot을 해제하지 않으며, 새로운 backend에서도 그 그룹의 새 호출은 계속 차단된다. 원래 caller가 유효한 관리 credential 또는 새 전용 credential로 같은 key를 조회하면 기존 기록을 받는다.

이미 commit한 성공 결과는 backend 회수만으로 삭제하지 않는다. 원래 caller의 현재 관리 권한 또는 유효한 새 호출 권한으로 조회할 수 있다. 출력 철회/삭제는 별도 계약을 따른다. 만료/회수된 token 자체로는 결과 조회도 거절된다. quota/Credit·group·원장·할당 반환은 변경하지 않는다.

## 데이터·업그레이드·복구

migration040은 `serving_backends`, `serving_invocation_credentials`, `serving_invocation_backend_bindings` 세 테이블과 guard를 추가한다. 기존001~039와 호출/철회/삭제 테이블의 데이터·제약은 변경하지 않는다. 이전 invocation은 backend binding이 없는 기존 기록이며 과거 호출을 새 등록에 소급 귀속시키지 않는다.

DB는 tenant/project/group·caller/revision·기한 결합, deployment당 활성 등록1개, backend/caller당 활성 credential1개, request당 backend binding1개를 강제한다. 등록/credential의 회수 외 변경·이력 삭제와 invocation binding 변경을 금지한다. 등록/회수·토큰 발급/회수·감사 기록은 원자적이며 audit 실패 시 모두 rollback한다.

등록 변경은 tenant exclusive lock→Credit guard→deployment를 사용한다. 일반 호출/credential 변경은 현재 신원의 tenant share lock과 같은 Credit guard/deployment를 사용한다. 외부 witness·추론 I/O는 이 잠금 밖이다. 프로세스 재시작과 현재 등록/회수 기록을 포함한 pg_dump/pg_restore에서 단일 intent·binding·credential 무효화가 유지된다.

**오래된 backup으로 rollback하면 회수 상태도 되돌아갈 수 있다.** 독립 epoch/회수 이력 대조와 credential 전체 회전 전에 운영 호출을 재개하지 않는다. 외부 key epoch/rollback authority를 구현한 것으로 표시하지 않는다. 모든 API reader/writer를 지원 binary로 함께 올려야 하며 v0.62 이하 binary와 혼합 운영하지 않는다. 이번에는 과거 보존 DB23개를 시작/migrate하지 않았고 실제 운영 migration도 수행하지 않았다.

## Python·CLI 사용

```python
backend = operator.register_serving_backend(deployment_id, profile_id, 0, "accepted profile", "register-001")
credential = user.issue_invocation_credential(deployment_id)
# credential["token"]은 private 파일/secret 저장소로 전달하고 로그에 출력하지 않는다.
operator.revoke_serving_backend(deployment_id, backend["revision"], "maintenance", "revoke-001")
user.revoke_invocation_credential(deployment_id, credential["id"])
```

```bash
gpuctl serving backend-register DEP PROFILE --revision 0 --reason accepted --key register-001
gpuctl serving backend DEP
gpuctl serving invocation-token DEP --output ./invoke.token
gpuctl --token-file ./invoke.token serving complete DEP completion.json --key request-001
gpuctl serving invocation-token-revoke DEP CREDENTIAL_ID
gpuctl serving backend-revoke DEP --revision 1 --reason maintenance --key revoke-001
```

등록 예시는 신뢰 catalog가 구성된 환경의 계약이며 현재 기본 설정에서는503이다. token CLI는 새 파일만 mode0600/O_EXCL로 만들고 기존 파일/심볼릭 링크를 덮어쓰지 않는다. 목적지를 확보한 뒤 발급하므로 기존 파일 충돌 시 기존 token을 회전시키지 않는다. stdout에는 credential metadata와 파일 경로만 출력한다. 저장/fsync 실패는 파일을 정리하고 비밀을 traceback에 출력하지 않는다. 이때 서버에서 이미 발급됐을 수 있으므로 새 발급으로 회전한다. token파일 자체의 OS backup/삭제는 별도 관리한다.

## 검증·요구 추적·다음 구현

최종 집계는 [검증 JSON](../evidence/serving-backends-2026-09-19.json)이다. [등록/토큰 통합 시험](../../tests/test_serving_backends.py), [잠금 경합·복원·TLS](../../tests/test_serving_backend_boundaries.py), [실제 HTTP/CLI 파일 저장](../../tests/test_serving_backend_cli.py), [populated037/038/039 업그레이드](../../tests/test_serving_invocations_upgrade.py)를 검증한다. 실제 GPU 엔진 수용으로 계산하지 않는다.

| 요구/티켓 | 구현·검증 기준 | 남은 수용 |
|---|---|---|
| FR-02/03/05/26·UR-02 / R-04c3b2 | tenant admin 등록/회수, 현재 caller 권한·60초 audience·회전, 다른 API/배포/caller 거절 | 운영 OIDC·외부 회수 epoch |
| FR-49/50/87 | cluster/node/group/LWS/accepted profile 결합, 검증 중/호출 중 교체 차단, 별도 TLS engine credential | 실제 GPU 수용·운영 catalog의 독립 자료 검증 |
| FR-07/14/15/16 | 원래 기한·Unknown slot 유지, quota/Credit/원장 불변 | 독립 생성 취소·물리 반환·회계 연결 |
| NFR-01/03 | DB 잠금 대기 후 재인증, 동시 중복/CAS, audit rollback, restart/upgrade/restore, 비밀 파일 실패 | HA/부하·독립 rollback 대응 |

다음 R-04c3b3은 실제 수용 증거와 서버 설정을 검증하는 catalog adapter 및 운영 배포 검토다. profile 파일 존재나 hash만으로 활성화하지 않으며 아직 없는 실제 GPU 수용 자료는 미확인으로 둔다. 함께 Unknown/Withheld의 독립 종료 증거·회수 완료를 잇는 복구 프로토콜을 설계/구현한다. 새 registry/토큰을 임의 reset·과금 종료 증거로 사용하지 않는다. 실제 클러스터 시험은 [workstation1 건강/재등록 gate](workstation1-rebuild-handoff.md) 후 재개한다.
