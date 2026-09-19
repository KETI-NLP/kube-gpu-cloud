# v0.67 — 전용 reader·observer HTTPS provider와 권한 검토

2026-09-19, R-04c3b4b-transport. [v0.66 독립 witness](serving-witness-contract.md)에 실제 고정 TLS 통신과 전용 reader 권한 검사를 연결했다. 검토용 RBAC compiler·offline CLI·명시적 probe를 추가했다. **실제 GPU 모델을 측정/서명하는 원격 observer와 내구 request fence는 아직 구현·수용되지 않았다.** 이번 localhost TLS 서버는 합성 측정 자료를 반환하며 실제 클러스터에는 접속/설치하지 않았다.

## 구성과 책임

`ServingWitnessProvider(config_file)`를 `FileBackendCatalog(config_file, witness)`의 witness로 제공한다. 기본 서버는 자동 구성하지 않는다. provider는 reader의 신원/권한을 확인하고, 기존 graph+독립 서명 검증기를 실행한 뒤 reader 권한을 다시 확인한다. 모든 원격 통신은 기존 등록·호출의 DB transaction 밖에서 이루어진다.

| 구성 | 고정 범위/검증 |
|---|---|
| `serving-witness-provider-v1` | profile/config digest, group/LWS/cluster/namespace/scope UID, namespace 이름, 순서가 있는 node 이름/UID2개, 전용 SA UID, authority 파일 |
| reader endpoint | 명시 port의 고정 IP HTTPS origin, CA 원문 SHA256, credential 원문 SHA256, 절대경로 CA/token 파일 |
| observer endpoint | reader와 별도 origin·별도 credential. POST `/v1/serving-witness`의 고정 challenge만 허용 |
| engine | 현재 EngineConfiguration과 provider의 profile/config/전체 범위를 대조. reader/observer와 origin·credential digest가 같으면 통신 전 거절 |
| authority | v0.66 FileWitnessAuthority의 현재 source/key/epoch·profile/config·만료와 회수 latch 유지 |

주소 분리·다른 token은 운영 주체의 물리적 독립성을 자동 증명하지 않는다. 권한·key 소유자·서명기의 실제 측정 방식은 별도 검토해야 한다. 동일 CA 사용은 가능하지만 각 연결은 자신의 CA pin과 hostname/IP TLS 검증을 통과해야 한다. 사용자 URL·kubeconfig·관리자 cluster token·ambient proxy/CA·DNS discovery는 받지 않는다.

provider root는 private regular file·O_NOFOLLOW·32KiB, token16KiB·CA64KiB 제한으로 읽는다. root는 동일 바이트를 계속 확인하고, 전송할 token·SSL context의 CA도 검증한 동일 바이트를 사용한다. 변경/삭제/권한 오류가 관측되면 provider 또는 transport가 무효 상태를 유지한다. 파일 원복만으로 해당 인스턴스가 재활성화되지 않는다. `close()` 이후 재사용도 거절한다. 재시작의 과거 root rollback은 외부 최신 epoch 대조가 필요한 기존 미완료 항목이다.

## 읽기 경로·권한

reader GET은 고정된7경로뿐이다: kube-system/전용 namespace, 고정 node2개, 단일 LWS, 해당 namespace의 StatefulSetList·PodList(limit128). 다른 query/watch·전체 cluster list·사용자 경로·DELETE/exec/logs는 transport에서 전송 전에 거절한다. POST는 정해진 SelfSubjectReview와 검토 행렬에 있는 SelfSubjectAccessReview body만 허용한다.

SA 이름은 `serving-witness-reader`로 고정한다. SelfSubjectReview의 username·UID와 정확한 기본 SA 그룹3개를 확인하며 system:masters·다른 SA·동명이인 새 UID는 거절한다. resource permission 검사에서는 `allowed`가 정확한 boolean이어야 하며 evaluationError·허용과 denied 충돌을 거절한다. scope/node GET에서 이름·UID·삭제 상태와 namespace scope annotation을 확인한다.

검토 행렬은 필요한7권한과 범위 밖 node/namespace/LWS 조회, cluster-wide 목록, secrets/configmaps, exec/log/ephemeralcontainers, token 발급, workload 변경 및 일부 RBAC 변경 금지를 확인한다. 이는 명시한 행렬의 검사이며 cluster의 모든 가능한 권한 부재를 증명하지 않는다. 실제 금지 작업을 실행하는 시험도 아니다. 기존 다른 RoleBinding/ClusterRoleBinding을 운영 검토에서 조사해야 한다.

검토용 RBAC 산출물5개는 SA, namespace Role/RoleBinding, ClusterRole/ClusterRoleBinding이다. namespace Role은 단일 LWS 이름 GET, Pod/StatefulSet LIST만 부여한다. ClusterRole은 namespace2개·node2개를 resourceNames로 한정한 GET만 부여한다. wildcard·Secret·exec·로그·생성/수정/삭제 권한은 없다. SelfSubjectReview/AccessReview 접근은 클러스터의 인증 사용자 기본 권한 구성이 제공해야 하며 probe 실패를 관리자 credential로 우회하지 않는다.

LIST 권한에는 namespace의 다른 Pod 명세도 포함될 수 있다. 따라서 전용 namespace 격리를 전제로 하며, 이는 사용자용 kubeconfig/gateway 권한과 별개다. RBAC compiler는 설치하지 않는다. 새 SA를 만든 후 실제 UID를 별도 확인하여 설정에 넣어야 하고, 파일을 만든 것만으로 권한 수용이 완료되지 않는다.

## observer 통신·기한·장애

observer는 `serving-live-challenge-v1`의 contract/nonce/config digest/graph digest만 받는다. 임의 함수명·코드·명령·prompt·사용자 credential은 보내지 않는다. observer 응답의 모델·두 rank·container generation·현재 key/epoch·nonce·graph 결합은 기존 IndependentServingWitness가 검증한다. TLS 성공만으로 서명을 신뢰하지 않는다.

각 HTTP exchange는 asyncio total timeout2초로 header 지연과 trickle 응답을 제한한다. JSON200/201·identity encoding·길이를 검사하고 중복 JSON key·redirect·HTML·압축·비객체 JSON을 거절한다. reader 응답1MiB, observer 응답16KiB이며 재전송하지 않는다. 원문/비밀을 외부 오류에 노출하지 않는다.

각 권한 probe는 동시4개 이하 SSAR와 전체10초 기한을 사용한다. witness 전후 각각 검사하므로 완전한 호출은 이 pre/post probe와 기존5초 graph/측정 기한을 합산한다. 후속 권한 검사 때문에 측정이5초보다 오래되거나 group deadline이 지나면 결과를 거절한다. 원격 RBAC 변경과 조회가 하나의 원자 transaction은 아니므로 영구 권한 보증은 아니다. 다음 요청에도 다시 검사한다.

현재 witness1회당37권한 검사2회와 신원/UID/graph 조회를 포함해 정상 경로99 HTTP 요청이 필요하다. 이는 권한 회수 경계를 검증하기 위한 초기 운영 경로이며 대규모 serving의 처리량 수용을 의미하지 않는다. 외부 현재 권한 epoch/lease가 없는 상태에서 무조건 캐시하지 않는다. 운영 배포 전에 API 부하·동시성·tail latency와 현재 권한 lease 설계를 검증해야 한다.

등록/전송 전 실패는503과 무기록이다. 전송 후 authority/RBAC/측정 실패는 기존 Unknown·결과 보류·같은 key 재전송 금지와 unresolved slot 보존으로 이어진다. 새 provider·권한 원복은 이 slot을 해제하지 않는다. quota/Credit/원장/예약/할당 반환에 새 효과는 없다. 새 HTTP API/DB migration도 없다.

## CLI와 검토 절차

```bash
python -m gpu_platform.entrypoints.serving_provider schema
python -m gpu_platform.entrypoints.serving_provider rbac --config /operator/provider.json
python -m gpu_platform.entrypoints.serving_provider inspect --config /operator/provider.json
python -m gpu_platform.entrypoints.serving_provider probe --config /operator/provider.json
```

schema/rbac는 설정 스키마·미설치 manifest를 출력한다. inspect는 로컬 pin/파일/authority만 확인하고 네트워크를 사용하지 않는다. **probe만 명시적으로 reader에 접속하여 자기 신원/권한과 UID를 확인한다.** observer/engine에는 접속하지 않고 GPU를 실행하지 않는다. 결과는 항상 `runtime_measurement_verified=false`, `launch_authority=false`다. probe 성공을 실제 serving 수용 자료로 사용하지 않는다.

새 RBAC 설치는 이번 단계에 포함하지 않았다. 실제 source/reader 구성이 구체화되면 대상 UID·리소스 이름·권한·철회/복구를 포함한 설치 검토서를 작성한다. 현재 설정 예시에 실측 cluster token이나 미확인 SA UID를 채우지 않는다.

## vLLM0.29.0 소스 검토와 다음 구현

고정 버전 AsyncLLM의 abort는 output processor와 engine core에 요청 중단을 전달한다. Scheduler는 이미 없는 요청을 건너뛰고 종료 요청을 현재 요청 맵에서 제거한다. 이 확인 범위에서 재시작 후에도 지연 도착 요청을 거절하는 내구 tombstone 증거는 확보되지 않았다. 따라서 abort 성공을 v0.65의 durable-request-fence-v1 수용으로 해석할 수 없다는 판단이다. [AsyncLLM 원본](https://github.com/vllm-project/vllm/blob/v0.29.0/vllm/v1/engine/async_llm.py#L761), [Scheduler 원본](https://github.com/vllm-project/vllm/blob/v0.29.0/vllm/v1/core/sched/scheduler.py#L2198).

별도 runtime 측정 hook 후보로 collective RPC와 worker의 get_model 접근점이 보인다. 이것은 측정 프로토콜 또는 독립 신뢰를 제공한다는 뜻은 아니다. 임의 RPC/코드 실행을 공개하거나 config/model-name 응답을 그대로 서명하는 observer는 채택하지 않는다. [AsyncLLM collective RPC](https://github.com/vllm-project/vllm/blob/v0.29.0/vllm/v1/engine/async_llm.py#L1001), [GPU worker 모델 접근](https://github.com/vllm-project/vllm/blob/v0.29.0/vllm/v1/worker/gpu_worker.py#L854).

다음 설계/구현에서는 **논리 모델 bundle 식별자, 다운로드 파일 lock hash, 실제 rank별 tensor shard hash를 분리**한다. v1의 동일 model_sha256 필드를 각 rank의 전체 tensor 바이트 hash라고 가정하지 않는다. rank별 실제 측정→수용된 shard 기대값→논리 모델 결합, 모델 reload/weight-update generation, 측정 중 변경·GPU 비동기 완료·signer 분리를 정의해야 한다. 현재 provider는 기존 v1 증언을 전달/검증할 뿐 그 측정기를 구현하지 않는다.

요청 차단은 엔진 ingress에서 durable intent/tombstone과 전송 경합을 제어하고, rank별 실제 종료를 별도로 확인해야 한다. HTTP proxy의 목록만으로 이미 전달된 GPU 작업 종료를 선언하지 않는다. 재시작·중복/지연 요청·응답 유실·DB/root backup rollback·외부 epoch 대조를 통과하기 전에는 termination provider를 켜지 않는다.

## 추적·검증·인계

R-04c3b4b-transport는 [통신/권한/CLI 시험](../../tests/test_serving_provider.py)과 [DB/API 통합](../../tests/test_serving_provider_integration.py)으로 검증했다. 실제3개 loopback TLS origin·별도 credential·임시 PostgreSQL을 사용하며 측정 서명은 합성이다. 전체 결과와 초기 시험 fixture 수정 이력은 [검증 JSON](../evidence/serving-provider-2026-09-19.json), 다음 세션은 [현재 상태](status.md)를 따른다.

FR-02/03/05/07/14/15/16/26/49/50/87·NFR-01/03·UR-02의 제한 구현 증거이며 원본268행의 운영 완료 상태를 올리지 않는다. 다음은 R-04c3b4b-measurement(실제 rank 측정 계약/hook), R-04c3b4c(엔진 ingress 내구 fence), 외부 epoch/철회 대조다. 실제 GPU 추론은 [workstation1 건강/새 UID](workstation1-rebuild-handoff.md)와 controller/GPU/runtime preflight 이후 수용한다. 이번 원격 클러스터 접속/변경/GPU 실행0, 과거 DB 시작/migrate0이다.
