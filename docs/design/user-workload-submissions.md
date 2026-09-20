# UW-03a — 일반 작업 제출·서버 정책·예산 사전 점검

v0.72 후속: [예약/회수 계약](user-workload-reservations.md)이 `:reserve`와 Reserved/ReservationUnknown, 예약 요약을 추가했다. 아래 v0.71의 submit 자체는 여전히 예약 없이 저장한다. 별도 reserve는 control.workloads/attempts 회계 subject를 만들지만 실행하지 않는다.

2026-09-20 / v0.71, 기반 `4e92698`. [UW-02a compiler](user-workload-compiler.md) 다음 단계다. [application](../../packages/server/src/gpu_platform/application/user_workloads.py), [repository](../../packages/server/src/gpu_platform/adapters/postgres/user_workloads.py), [transport](../../packages/server/src/gpu_platform/transport/user_workloads.py), [시험](../../tests/test_user_submissions.py), [증거](../evidence/user-submissions-2026-09-20.json)를 따른다.

## 제공 기능과 명확한 실행 경계

사용자 WorkloadSpec의 서버 제출·불변 저장·조회·페이지·취소와 운영자 정책 게시/조회, 현재 사용자 권한·정책·quota/Credit 사전 점검을 구현했다. Python client와 `gpuctl user-workload`가 같은 API를 사용한다. 웹 UI는 필요 없다.

성공 상태는 **AwaitingAdmission**이며 `execution_enabled=false`, `reservation_created=false`다. 기존 trial용 `/api/v1/workloads`나 fake runtime에 전달하지 않는다. 신규 일반 작업 API는 `control.workloads/attempts/outbox`를 만들지 않으므로 기존 worker가 이 명세를 실행할 수 없다. 다음 단계의 원자 예약/dispatch가 연결되기 전에는 자동 실행 대기열로 해석하지 않는다. 서버 재시작 후 내용과 취소 상태는 DB에서 복원한다.

| 데이터 | 저장/상태 규칙 |
|---|---|
| user_workload_policies | tenant/project/pool/revision별 운영자 정책·enabled·SHA256·작성자·시각. append-only 이력, 현재는 가장 큰 revision |
| user_workload_revisions | 제출 ID, owner/project/pool, 정규화된 WorkloadSpec, revision SHA256, 당시 정책 revision, 정수 자원 계획, principal/membership revision. DB trigger로 UPDATE/DELETE 거절 |
| user_workload_submissions | 불변 revision과 1:1 ID·tenant/project 결합, 페이지 position, state/revision/cancelled_at. AwaitingAdmission → Cancelled, revision1→2 |
| 기존 idempotency/audit | 같은 DB transaction으로 요청 receipt와 감사 이력을 저장. 원문 argv/환경/Secret 참조를 감사/receipt에 복제하지 않음 |

migration042만 추가했다. 기존001~041을 수정하지 않았고 기존 DB에 적용하지 않았다. 실제 runtime Unknown/할당/원장/반환 상태도 변경하지 않았다. 취소는 실행 전 의도의 취소이며 GPU 종료/반환 증거가 아니다.

## 현재 정책과 권한

공용 PolicySnapshot **형식**을 운영자 API에서도 재사용하지만 신뢰 경로는 구분한다. 사용자 제출에는 WorkloadSpec만 받으며 policy/binding/raw PodSpec extra 필드는 거절한다. 서버는 인증 후 DB의 최신 활성 정책을 읽어 project/pool, adapter/registry/architecture/GPU/network 허용 범위, storage 쓰기·Secret key 참조, 자원/시간 상한과 만료를 검증한다. 사용자 로컬 policy JSON의 검증 성공은 승인이 아니다.

정책 게시에는 policy_admin과 해당 tenant의 프로젝트 존재 확인이 필요하다. tenant 배타 잠금과 If-Match로 동시 변경을 직렬화한다. 최초 If-Match="0"/policy.revision=1, 이후에는 현재 revision과 다음 policy.revision을 명시한다. 비활성화도 enabled=false인 다음 이력으로 게시한다. 활성 정책의 만료는 미래여야 하며 만료 또는 비활성 정책으로 새 제출을 받지 않는다. 이미 저장된 명세는 보존하고, 사전 점검에서는 다시 최신 정책으로 검사한다.

정책의 storage/Secret grant는 **프로젝트 수준의 논리 참조 허용**이다. 실제 namespace/SA/node/PVC/PV/Secret UID·접근 권한·이미지·CNI 검증은 UW-02b/03b live resolver에 남는다. 정책을 게시해도 실제 클러스터 접근 권한이나 kubeconfig를 새로 발급하지 않는다. 현재 API 인증은 기존 local-development token 경로이며 운영 OIDC 수용은 별도다.

프로젝트 구성원은 정책·제출의 요약과 목록을 볼 수 있다. 원문 `/spec`, 개인 예산 preflight, 취소는 제출자 또는 프로젝트 manager만 가능하다. policy_admin이라도 자동으로 다른 프로젝트 사용자의 원문을 읽을 수 없다. 원문 API는 argv/환경 값을 의도적으로 반환하므로 별도 명령이고, 신규 경로 전체에 Cache-Control:no-store/Pragma:no-cache를 적용한다. 상태/목록/멱등 receipt에는 원문을 넣지 않는다.

인증과 membership을 멱등 응답 반환 전에도 확인한다. 원래 제출에 기록한 principal/membership revision 이후 철회가 있으면 preflight가 거절한다. 권한 재부여로 옛 의도를 다시 실행 가능하게 만들지 않으며 새 제출이 필요하다. 해당 프로젝트의 manager는 소유자가 비활성화된 의도를 취소할 수 있다.

## API·CLI

| API | 용도 |
|---|---|
| PUT /api/v1/user-workload-policies | `{policy,enabled,reason}`, Idempotency-Key/If-Match 필수 |
| GET /api/v1/user-workload-policies?project_id=…&pool_id=… | 최신 이력 조회, 비활성 이력도 조회 가능 |
| POST /api/v1/user-workloads | WorkloadSpec·Idempotency-Key, 201 저장 receipt |
| GET /api/v1/user-workloads?project_id=… | limit1~200·after_position 페이지 |
| GET /api/v1/user-workloads/{id} | 요약·현재 취소 상태·ETag |
| GET /api/v1/user-workloads/{id}/spec | 소유자/manager의 불변 원문 조회 |
| POST /api/v1/user-workloads/{id}:preflight | 현재 정책·quota·Credit 비교, 예약하지 않음 |
| POST /api/v1/user-workloads/{id}:cancel | `{reason}`, Idempotency-Key/If-Match 필수 |

```bash
gpuctl user-workload publish-policy operator-policy.json --revision 0 --key policy-001
gpuctl user-workload policy PROJECT_UUID POOL_UUID
gpuctl user-workload submit workload.json --key submission-001
gpuctl user-workload status SUBMISSION_UUID
gpuctl user-workload list PROJECT_UUID
gpuctl user-workload preflight SUBMISSION_UUID
gpuctl user-workload spec SUBMISSION_UUID
gpuctl user-workload cancel SUBMISSION_UUID --revision 1 --reason done --key cancel-001
```

전역 `--url`/`--token-file`/CA 설정은 기존 gpuctl과 같다. publish-policy 파일은 `{"policy": <PolicySnapshot>, "enabled": true, "reason": "운영자 정책 설정"}` 형태다. [기존 예제](../../examples/user-workloads/README.md)의 UUID/이미지/DNS는 fixture이며 실환경 설정으로 간주하지 않는다. 서버에 실제 등록된 pool과 프로젝트, 그에 맞는 정책이 필요하다.

Python 메서드는 `Client.submit_user_workload`, `user_workload`, `user_workloads`, `user_workload_spec`, `preflight_user_workload`, `cancel_user_workload`, `user_workload_policy`, `publish_user_workload_policy`다. 기존 `Client.submit`/`gpuctl workload submit`은 trial 계약을 유지한다. 오프라인 `gpuctl workload validate`도 그대로 사용할 수 있다.

HTTP는 기존64KiB 요청 상한을 유지한다. 신규 경로의 duplicate JSON key·NaN/Infinity·지수 overflow·비객체·잘못된 계약을 거절하고 오류 응답에 사용자 필드명/값을 넣지 않는다. CLI 로컬 파일 검사256KiB보다 서버 상한이 작으므로 큰 문서는413이 가능하다. 공용 모델의 transport subclass 이름만 구분하여 기존 OpenAPI Reporting/Resources component를 보존했다. 기존 Credit의 kind enum에만 user-container/user-torchrun/user-lws를 추가하고 새 API8개를 문서화했다.

## 멱등성·동시성·장애 복구

같은 tenant/actor/project/action/key와 같은 정규화 내용은 한 번 저장된다. 이미지/환경/저장소 참조의 의미 없는 순서는 정규화하지만 argv 순서는 보존한다. 같은 key에 다른 내용은409, 다른 key에 같은 내용은 별도 제출이다. 서버 저장이 끝난 뒤 응답이 유실되면 원래 key로 다시 호출한다. receipt는 그때의 저장 결과이며 정책 재승인이나 현재 취소 상태를 뜻하지 않는다. 현재 상태는 GET으로 확인한다.

취소는 row lock과 If-Match로 처리한다. 같은 key 재시도는 원래 receipt, 다른 key의 오래된 revision은412, 이미 취소된 최신 revision은409다. 명세·상태·감사·멱등 기록은 하나의 transaction이므로 감사 실패도 전부 rollback한다. 명세 내용 변경은 새 ID와 새 key로 제출하며 원문 수정 API는 없다.

policy 변경은 tenant 배타 잠금, 일반 제출은 현재 인증의 tenant 공유 잠금 아래 처리한다. 정책 변경과 새 제출이 섞여 부분만 적용되지 않도록 기존 UoW/재시도 규칙을 재사용한다. preflight는 repeatable-read의 시점별 비교다. 결과 이후 정책/사용량이 바뀔 수 있으며 실행할 때 다시 검사해야 한다.

## quota·내부 Credit·ETA

preflight는 **소유자 기준** tenant/principal/team/project/pool/physical quota를 기존 정수 resource_request/check_caps로 비교한다. node당 자원에 node 수만 곱한다. 다른 사용자 잔액이나 전체 공유 한도를 노출하지 않고 fits/reason을 반환한다.

Credit 사전 계산을 공통 [application](../../packages/server/src/gpu_platform/application/budget_preview.py)과 CreditManagement.capacity로 추출했다. 기존 serving 사전 점검도 같은 계산을 사용하며 serving repository의 호환 메서드는 유지한다. 어댑터별 user-container/user-torchrun/user-lws **별도 가격 binding**을 요구하여 기존 시험용 training 가격을 자동 상속하지 않는다. 운영자가 기존 Credit API로 요율·tier/classes·정리 여유시간과 내부 예산을 설정한다.

견적은 node별 GPU/CPU millicores/RAM bytes × node 수 × (요청 시간+정리 여유시간)이며 기존 유리수 가격과 정수 microcredit 올림 규칙을 따른다. 월 경계·집행 활성화·계정 잔액·네 scope 예산·미확정 노출을 검사한다. Unpriced/CreditInsufficient/BudgetExceeded/QuotaCapacityUnavailable 등을 명확하게 표시한다. 견적은 binding=false이며 hold/가격 snapshot/원장/할당을 생성하지 않는다. known_policy_checks_pass=true라도 admission_ready=false다. 실제 결제 기능은 추가하지 않았다.

preflight 만료는30초·정책 만료·Credit 기간 기한 중 가장 빠른 시각이다. 실행 보고 전 ETA는 SDK 선언과 무관하게 unknown/NoRuntimeReports다. 저장 당시 plan은 불변 이력이며 현재 자원 여유량은 preflight에서 확인한다.

## 다음 구현과 수용 기준

**UW-03a는 서버 제출/정책/사전 점검 범위의 완료**다. 전체 UW-03 또는 일반 실행 완료는 아니다. 다음 UW-02b/03b는 아래를 함께 연결한다.

1. 인증된 live reference resolver가 현재 프로젝트 참조 권한과 cluster/namespace/node/Queue/SA/PVC/PV/Secret UID, 이미지·runtime capability를 확정한다. 사용자 editable binding을 승인으로 쓰지 않는다.
2. 기존 quota/Credit 원자 예약과 일반 workload coordinator를 연결한다. active admission 상태/불변 revision 링크·가격 snapshot·정리 기한을 저장하며 중복 요청/권한 철회/예산 부족 때 완전 rollback한다.
3. 생성 intent·실제 객체 UID journal, suspended 객체 전체 대조, 활성화 직전 deadline 재계산을 구현한다. create/patch 응답 불명은 GET/UID로 확인하며 무조건 재전송하지 않는다.
4. 전체 rank 취소/기한/장애·회수, terminal 증거 전 Unknown/예약 유지, UID 조건부 정리/finalizer 해제와 정확히 한 번 반환/정산을 검증한다.

일반 SDK/checkpoint 및 LWS compiler·실제 멀티노드 사용자 프로그램 수용, 관리형 추론 engine hook/내구 fence, OIDC/HA는 별도 남는다. 이 세션은 개발 호스트의 임시 DB·로컬 HTTP만 사용하며 workstation1의 건강/재설치/새 UID는 재확인하지 않았다.
