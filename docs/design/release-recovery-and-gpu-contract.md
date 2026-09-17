# v0.14 — 독립 종료 증거 복구·회계 대조·GPU 실행 기반

후속 실제 검증과 Quantity 비교/고정 대기 옵션 변경은 [v0.15 검증 보고서](gpu-cluster-validation.md)를 따른다. 아래의 미검증 표기는 v0.14 시점의 경계다.

2026-09-17. 기반174e7be(v0.13). 작은 티켓별 중단 대신 복구·대조·GPU 실행의 연결 경로를 함께 구현한다. Credit은 실제 결제가 없는 내부 예산이다. 이 문서와 [현황](development-progress.md)이 구현 범위를 정하고 [원래 요구사항](traceability.md)을 대체하지 않는다.

## 구성과 신뢰 경계

server의 `modules/recovery` 포트, `application/recovery` 유스케이스, PostgreSQL adapter, transport DTO를 분리했다. CLI→client→HTTP 경계는 유지한다. 독립 `evidence` 패키지는 canonical JSON/SHA-256/Ed25519만 담당한다. agent와 server가 이를 사용하고 agent가 server/DB 코드를 import하지 않는다. agent는 이제 cryptography 의존성이 있으며 stdlib-only 배포라는 이전 설명은 이 버전에 적용되지 않는다. 키 생성/서명/검증은 [cryptography Ed25519 API](https://cryptography.io/en/latest/hazmat/primitives/asymmetric/ed25519/)를 사용한다. uv.lock의 cryptography50.0.1을 고정했다.

서명은 등록된 관측자 키가 특정 증거를 확인했다는 뜻이다. 악의적 cluster 관리자·탈취된 관측자 키·위조 kubelet 상태까지 물리 진실을 보장하지 않는다. 관리자는 공개키의 소유자/실행 범위를 별도로 검증한 뒤 등록한다. 실행 agent와 관측자는 별도 SA와 자격 증명을 사용한다. 실행 agent 비활성화는 플랫폼 명령 수신 차단이며 기존 Kubernetes token을 회수하는 기능이 아니다. 실제 복구 절차에서 execution 프로세스를 격리하고 권한/미처리 요청도 확인해야 한다. `physical_spending_ceiling=false`, `offline_deadline=false`를 유지한다.

## 데이터·상태·API

011은 `recovery_issuers`, `recovery_challenges`, `recovery_evidence`, `recovery_decisions`를 추가한다. 키 신원/범위는 불변이고 비활성화만 가능하다. 나머지 세 테이블은 append-only다. 같은 attempt에 실패/만료된 challenge를 남기고 새 challenge를 만들 수 있다. 동일 복구의 두 번 적용은 원본 snapshot·Unknown 예약 조건과 원자 트랜잭션으로 차단한다.

| 경로(`/api/v1` 기준) | 기능/조건 |
|---|---|
| POST `/recovery/issuers` | 공개키·별도 활성 owner·project/cluster/namespace UID/node UID/backend 등록. If-Match0 |
| GET `/recovery/issuers?project_id=…` | limit1~200, after_id UUID keyset 목록 |
| POST `/recovery/issuers/{id}:revoke` | 현재 revision 검사, 영구 비활성화 |
| POST `/workloads/{id}/recovery` | workload revision 검사, Cancel/ReleaseUnknown/Open case/미반환 예약·grant 필요 |
| GET `/workloads/{id}/recovery` | workload별 요청 이력, bounded keyset |
| GET `/recovery/{id}` | canonical challenge 원문·hash·state/revision·결정 주체 |
| POST `/recovery/{id}/evidence` | Pending/revision1에 서명 증거 추가, 회계 변경 없음 |
| POST `/recovery/{id}:decide` | 별도 관리자의 Approved/Rejected. EvidenceReady/revision2 승인 |
| GET `/accounting/reconciliation?project_id=…` | 읽기 전용 quota/가격화/hold 대조 |

모든 경로는 현재 tenant의 활성 policy_admin 전용이며 매 요청 project 범위를 검사한다. 다른 tenant는 접근할 수 없다. mutation은 사유·If-Match·Idempotency-Key·감사 필수다. 권한 검사는 멱등 응답 재전송보다 먼저 수행한다. 동일 key/입력은 동일 응답, 다른 입력은 충돌이다. 읽기는 REPEATABLE READ, 쓰기는 기존 tenant exclusive guard 아래 worker·Credit 집행과 직렬화한다. 높은 tenant별 병렬 처리량은 아직 실측하지 않았다.

상태는 Pending/revision1 → EvidenceReady/revision2 → Approved 또는 Rejected/revision3이다. Pending도 별도 관리자가 거절할 수 있다. 만료는 별도 상태 mutation 없이 expires_at으로 판정한다. EvidenceReady는 서명/범위/시각/원본 일치 확인 상태이며 최종 회계 적용 가능성을 보장하지 않는다. 승인 시 원시 회계의 envelope·기존 구간 충돌까지 재검사한다.

요청자·관측자 owner·결정자는 서로 달라야 한다. 등록 관리자도 키 owner와 달라야 한다. 승인 시 현재 requester 관리자 권한, issuer/owner 활성 상태를 다시 검사한다. DB trigger도 동일 tenant와 결정자 분리·Approved 증거 존재를 검사한다. fixture-v1 키는 fake workload에만 사용한다. Kubernetes 키는 연결된 agent의 cluster/namespace와 일치해야 한다.

## 증거와 원자 복구

challenge는 schema1, tenant/project/workload/attempt, generation/epoch, issuer revision, cluster/namespace/node UID, grant 자원·잔여 시간·승인 시각, 서버가 아는 모든 구간과10분 만료를 고정한다. source hash는 reservation/grant/interval/case/agent 상태를 포함한다. 이후 관측·조사 검토·agent 변경이 발생하면 새 challenge가 필요하다.

증거는 challenge hash, cluster/namespace/node/job UID, 관측 시각, terminal Job 플래그, 원시 GET snapshot SHA-256, 모든 closed allocation을 포함한다. Ed25519는 `gpu-platform:release-evidence:v1`와 NUL로 domain separation한다. JSON은 키 정렬·compact·ASCII escape·NaN 금지다. 서명 body를 전송할 때 timestamp 문자열을 바꾸지 않는다. 서버가 아는 모든 allocation ID가 있어야 하며 중복 ID·미래 종료·grant 이전 구간·다른 범위·철회 키·만료를 거절한다. 등록된 관측자 클럭과 서버 시각은 동기화되어야 한다(미래 허용1초).

독립 `gpu-platform-observer`는 실행 agent와 다른 `recovery-observer` SA를 확인한다. pinned cluster/namespace/node UID와 Ready 상태, 원래 고정 manifest hash/자원/security 설정, retained terminal Job, 모든 알려진 Pod/할당과 종료 시각을 읽는다. GET과 자기 신원 조회 POST만 허용하며 Job/POD를 변경하거나 삭제하지 않는다. 부모 Job이 없어졌거나 Pod가 누락됐으면 단순404로 반환을 인정하지 않는다. raw snapshots를0600 파일로 먼저 저장하고 서명 결과를 저장한다. 개인키도0600/exclusive create이며 출력하지 않는다. Evidence 조회 API는 개인키나 실행 token을 반환하지 않는다.

Approved 한 트랜잭션에서 다음을 처리한다.

1. 현재 권한·서명·원본 snapshot 재검증 및 reservation lock.
2. 기존 accounting 경로로 열린 구간을 종료하고 누락된 구간을 추가한다. 알려진 시작/자원·닫힌 종료 시각과 모순이면 거절한다. 원본 관측·기존 ledger/Charge를 수정하지 않는다.
3. 사용량 가격화, Credit hold 정산, 물리 quota 반환, 미사용 hold 해제.
4. workload Finished/ReleaseVerified, 조사 Recovered, 현재 Stop operation 성공/다른 미완료 operation Superseded. outbox lease epoch를 올려 늦은 worker ACK를 무효화한다.
5. 결정·감사·멱등 응답을 함께 commit. 어느 단계든 실패하면 전부 rollback.

일반적인 과거 구간 재작성·이미 정산된 사용량 수정·증거 없는 수동 반환은 없다. CR-04a 금액 정정과 이 경로를 분리한다. `signed_release_recovery=true`는 위 제한된 복구 경로이고 `manual_accounting_adjustments=false`는 유지한다. 원본 증거를 잃은 과거 CPU 실패는 이 구현만으로 복구되지 않는다.

## 회계 대조

`gpuctl recovery reconcile PROJECT`는 저장된 bucket 예약치와 전체 미반환 reservation 합계, rounding group 원시 유리수의 올림값과 원래 Charge posting 합계, hold/physical reservation의 Released 일치 및 열린 구간을 검사한다. 올림은 PostgreSQL 정수 div/mod로 처리해 큰 수의 소수 반올림 오류를 피한다. correction posting은 원래 Charge를 덮어쓰지 않으므로 원시 Charge 대조에서 제외한다.

범주별 최대200행과 truncated, Unknown 개수, as_of, consistent, repair_performed=false를 반환한다. consistent는 검사한 산술 불변식에 한정한다. Unknown이 남아도 산술은 일치할 수 있다. 자동 반환/자동 수정은 없다. 가격 미설정·모든 원장 위변조·물리 자원 전체를 검사하는 감사 도구는 아니다.

## 단일 GPU smoke

`GpuJobs`는 기존 CPU Job reconcile·SQLite journal·UID fence·증거 보존/cleanup을 공유한다. server agent runtime과 workload execution_mode에 `kubernetes-gpu-experimental`을 추가했다. 고정 `gpu-smoke` template은 pool…338, template…225, 1node/1GPU/1000m CPU/2Gi, 최대60초다. 임의 이미지/command를 workload에서 받지 않고 digest 고정 agent config를 사용한다. CUDA1device 확인→32×32 행렬 연산→동기화→유한 결과 확인/로그를 수행한다. 학습/멀티노드/추론은 아니다.

Authorize 전에 선택 노드의 NVIDIA allocatable≥1을 확인한다. 이 값은 free GPU 수가 아니다. Kubernetes scheduler와 namespace quota가 실제 배치를 결정한다. GPU/CPU/memory 원시 회계와 gpu-smoke 가격 binding을 기존 Credit hold/정산에 연결했다. 자연 성공/실패·취소는 terminal evidence 후 반환하고 불확실하면 계속 예약한다. CPU profile의 기존 manifest는 보존했다.

[GPU workload 예제](../../examples/gpu-workload.json), [agent config 예제](../../examples/gpu-agent-config.example.json), [제한 bootstrap 초안](../../deploy/gpu-smoke-bootstrap.json)을 제공한다. bootstrap은 새 전용 namespace, GPU1/CPU1/2Gi quota, 실행/workload/observer SA, 제한 역할, default-deny NetworkPolicy를 포함한다. **이번에 적용하지 않았다.** node 이름은 workstation1 예시이며 UID·인증서·image digest를 현재 값으로 검증해야 한다. `init`은 새GPU pool을 seed하지만 기존 두 개발 DB에는 migration만 적용해 데이터/정책은 그대로 보존한다.

실제 cluster 읽기 검증: [2026-09-17 readiness](../evidence/gpu-readiness-2026-09-17.json). workstation1=AMD64/GPU1, spark-6bd6=ARM64/GPU1, 둘 모두 Ready. workstation2는 Ready이나 unschedulable/GPU0이다. GPU 여유량·driver/CUDA/image 호환성·실제 연산은 이 조회로 확인하지 않았다.

## 운영 순서와 다음 수용 기준

복구 CLI는 `issuer-register/issuers/issuer-revoke`, `challenge/show/list`, `evidence/decide/reconcile`을 제공한다. `gpuctl --token-file … recovery --help`와 고정 [OpenAPI](../../api/openapi.json)가 구체적 입력 계약이다.

```bash
.venv/bin/gpu-platform-observer keygen --key-file .local/observer-private.key
# 공개키/범위/소유자를 관리자에게 등록한 후 challenge JSON을 별도 관측자에게 전달한다.
.venv/bin/gpu-platform-observer collect --key-file .local/observer-private.key \
  --config .local/observer-config.json --challenge .local/challenge.json \
  --output .local/recovery-evidence.json
```

collector config의 token_file은 관측자 SA token이다. 실행 agent config의 token을 복사해서 쓰지 않는다. requester가 evidence를 API에 제출하고 별도 관리자가 현재 revision으로 결정한다. 잘못된 증거/만료는 새 요청과 새 관측으로 재시도한다. 승인 자체는 Kubernetes 객체를 cleanup하지 않는다. 별도 운영자가 보존 정책에 따라 조사 원본을 저장한 후 제한 권한으로 cleanup한다.

| 다음 묶음 | 수용 기준 |
|---|---|
| G-01 실제 단일 GPU | workstation1의 현재 GPU 점유·driver·AMD64 digest 확인, 새 namespace/최소 SA, 정상 CUDA/실패/취소·Credit 계측, 모든 시험 자원 정리, Unknown 보존 |
| R-14 실제 독립 복구 | terminal Job/Pod를 보존한 새 실패에 관측자 별도 SA/키로 수집, 별도 관리자 승인, stale/누락 거절·실제 원장/hold/quota 대조 |
| G-02 실제 멀티노드 학습 | ARM64/AMD64 각각 호환 이미지·네트워크/collective·공유 데이터 조사, 2노드 rank/world-size와 gradient 동기화 증거, 부분 실패 정리 |
| CR-05 운영 gate | node/API 단절의 독립 deadline, 격리·restore·DB 역할·부하·물리 예산 초과 경계 실측 |

원래 traceability268행을 유지한다. 이번 계약의 복구/회계 경로는 Credit CR-04b의 제한된 완료 구간이며 일반적인 원시 구간 정정과 운영 gate는 남는다. 실제 GPU 실행 gate가 통과하기 전에는 지원 완료로 표기하지 않는다.
