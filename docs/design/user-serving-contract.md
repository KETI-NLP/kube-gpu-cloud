# v0.85 — 사용자 LWS 추론 명세·예약·실행 그룹 준비

v0.88: **[사용자 gateway NetworkPolicy·TLS 바인딩](user-serving-gateway-network.md)을 구현하고 실제 두 노드 CPU HTTPS 결과20/60과 잘못된 label/namespace 차단을 확인했다.** 전체69bootstrap 객체·executor를 정리하고 기존 controller/webhook·35DB를 보존했다. 제품 API 전체 클러스터 여정·운영 resolver·GPU/Credit은 남으며 [현재 상태](status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.87: **[사용자 실행 경로 등록·공개 실험 start·인증된 JSON gateway](user-serving-dispatch-gateway.md)를 API/Python/CLI와 전용 worker에 연결했다.** 현재 권한·승인 세대·양 Pod UID, 응답 유실/중지 뒤 재전송·결과 차단을 새 DB와 loopback TLS에서 검증했다. 실제 클러스터 gateway ingress/TLS·자동 참조 resolver·사용자 GPU/Credit 수용은 남으며 [현재 상태](status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.86: **[사용자 LWS 실행 어댑터·현재 의존 객체/webhook 검사](user-serving-runtime.md)를 구현하고 실제 두 노드 CPU 통신을 확인했다.** 양 rank 계산20/60, 응답 유실·중복 생성/타 UID 삭제 방지와 전용 scope 회수를 검증했다. 공개 start·인증된 HTTP gateway·사용자 GPU/Credit 실측은 남으며 [현재 상태](status.md)를 따른다.

아래는 이전 단계 기록이다.

2026-09-21, 기반 `a620ac7`. 이번 구현은 고정 Qwen 시험 profile을 수정하지 않고 사용자 image/argv를 기존 ServingDeployment·quota/Credit·GroupAttempt·중지에 연결한다. **공개 start, 실제 사용자 LWS 엔진, gateway 호출, GPU 정산 수용은 아직 완료되지 않았다.** `execution_enabled=false`, `endpoint=null`, `serving=false`를 유지한다. [현재 상태](status.md)와 [검증 JSON](../evidence/user-serving-2026-09-21.json)을 함께 읽는다.

## 명세와 책임

공용 `UserServingDraft`는 `name`, 기존 `WorkloadSpec`인 `spec`, `ServingOptions`인 `options`를 받는다. 기존 WorkloadSpec의 canonical revision과 학습 API를 변경하지 않는다. 같은 spec의 worker 명령만 바뀌어도 별도 options SHA256이 달라진다. 모델 이름, 실행 파일, 프레임워크의 제품 allowlist는 없다. 사용자가 이미지 digest·코드·모델을 선택하고 운영자가 이미지 출처·참조·자원 정책을 제한한다.

| 항목 | 이번 지원 범위 |
|---|---|
| adapter/kind | `lws-v1` / `serving`, 정확히2노드·1replica group |
| 자원 | 기존 CPU/RAM/GPU 요청; engine이 각 node 안의 프로세스를 관리; 선언 processes_per_node=1 |
| 기한 | 명세60~870초. 이는 계약 상한이며 이 시간의 실제 GPU 실행을 새로 수용한 것이 아님 |
| 명령 | leader는 `spec.argv`; worker는 선택 `options.worker_argv`, 없으면 같은 argv |
| 포트 | 명시 정수1024~65535, 기본8080. leader TCP readiness만 구성; 추론 응답 성공과 구분 |
| guard | 명시 `python3-v1`: 이미지에 Python3 필요. absolute deadline/process group 종료 감시. 독립 fence 아님 |
| 참조 | 운영자가 별도로 해석한 PVC/PV UID·Secret UID/resourceVersion과 선언을 대조하는 compiler |
| 보고/복원 | 이번 LWS profile은 reporting/checkpoint=none; 기존 학습 SDK 기능을 추론에 자동 적용하지 않음 |

사용자 argv/environment의 `$`를 Kubelet literal로 escape한다. shell 확장이나 사용자 import를 중앙에서 실행하지 않는다. 분산 주소와 rank는 LWS의 환경 변수로 프로그램이 읽는다. 문자열 `$(LWS_LEADER_ADDRESS)`를 argv에 쓰면 문자 그대로 전달된다. 선택 worker_argv도 길이/UTF-8/빈 executable 검사를 받는다. raw PodSpec·임의 SA·privileged·runtime 소유 환경 이름은 받지 않는다. 전체 HTTP body는 기존64KiB 제한이며 중복 JSON key·NaN/Infinity/overflow 숫자를 미리 거절한다.

## API·Python·CLI

| 경로 | 동작 |
|---|---|
| POST `/api/v1/user-serving-deployments` | 현재 프로젝트 submit 권한·정책 검사, 새 불변 사용자 추론 초안. `Idempotency-Key` 필요 |
| GET `/api/v1/serving-deployments/{id}` / 목록 | 기존 상태 조회. 명령·환경·Secret 참조 원문은 plan에 포함하지 않음 |
| GET `/api/v1/serving-deployments/{id}/user-spec` | owner/manager가 명시적으로 private 명세 조회 |
| POST `/api/v1/serving-deployments/{id}:preflight` | 현재 원 소유자 권한·정책 및 quota/Credit 점검. 예약/실행 아님 |
| POST `/api/v1/user-serving-deployments/{id}:reserve` | `If-Match`와 key로30초 미전송 예산 예약. 실행 명령 없음 |
| POST `/api/v1/serving-deployments/{id}:stop` | 기존 Draft/Reserved/Group 중지 규칙. Group/event 조회도 기존 경로 사용 |

Python Client에 `create_user_serving_draft`, `user_serving_spec`, `reserve_user_serving`을 추가했다. 나머지는 기존 serving 메서드를 사용한다. [예제](../../examples/user-workloads/serving-draft.json)의 UUID/digest는 fixture이고 실행 이미지가 아니다.

```bash
gpuctl serving create-user-draft examples/user-workloads/serving-draft.json --key my-serving-draft
gpuctl serving user-spec DEPLOYMENT_ID
gpuctl serving preflight DEPLOYMENT_ID
gpuctl serving reserve-user DEPLOYMENT_ID --revision 1 --key my-serving-hold
gpuctl serving stop DEPLOYMENT_ID --revision 2 --reason "release unused hold" --key my-serving-stop
```

현재 등록된 정책과 `user-lws` 가격/예산이 필요하다. 이 예시는 사용자 API 흐름 설명이며 클러스터 작업을 시작하지 않는다. create/reserve 재전송은 새 자원을 만들지 않으며 사용자 profile에서는 중지 이후의 현재 상태를 반환한다. 같은 key의 다른 명세는409, 오래된 revision은412다. 예약이 실제 실행 권한인 것처럼 표시하지 않는다.

## 데이터와 트랜잭션

migration050은 ServingDeployment에 `user-lws-v1` profile을 추가하고 `user_serving_intents`를 추가한다. intent는 deployment당 하나이며 tenant/project/pool·제출 시 policy revision·principal/membership revision·private draft를 저장한다. 복합 FK·삽입 신원 검사·추가 전용 trigger를 사용한다. 새 migration을 임시 검증 DB에만 적용하고 기존001..049는 수정하지 않는다.

사용자 draft와 기존 일반 user-workload submission은 같은 공용 명세를 쓰는 별도 수명 주체다. 같은 프로그램을 두 API로 제출하면 두 개의 독립 의도다. user-workload 예약을 serving 예약으로 자동 이전하지 않는다. ServingDeployment 내부의 reservation→group 원자 이전만 지원한다.

인증/현재 owner 권한 → tenant Credit guard → deployment → workload/attempt → quota/hold의 기존 잠금 순서를 유지한다. 내부 prepare는 이전 미전송 reservation 반환과 새로운 serving-lws coordinator의 admission을 같은 트랜잭션에 묶는다. compiler/바인딩/가격/예산 검사 실패 시 전체 rollback으로 기존 hold를 유지한다. batch outbox/agent 명령은 만들지 않는다.

`Workload.spec.kind=user-lws`로 사용자 가격 binding을 선택한다. 시험 `serving-lws` 가격으로 fallback하지 않는다. CPU/GPU 총량은 사용자 명세에서 계산하며 고정 Qwen의2GPU·8GiB를 복사하지 않는다. 실행 전 중지·만료·철회에는 사용 원장을 만들지 않고 미사용 hold를 반환한다. 전송 이후 기존 Unknown·독립 meter 수용 규칙을 따른다. 이번 검증은 새 GPU 사용 차감 실측이 아니다.

새 admission과 prepare에서 현재 정책을 다시 검사한다. 제출 당시 principal/membership revision이 바뀐 경우 예전 intent를 되살리지 않는다. 예약 중 정책 거절은 reconcile로 반환하며, 준비된 group의 정책 hash가 달라지면 원래 명세로 계속 실행하지 않고 중지한다. 권한이 철회돼도 관리자가 정리할 수 있는 기존 중지 경로는 유지한다.

## Compiler와 실행 경계

서버의 `adapters/user_lws.py`는 순수 compiler다. DB repository가 새 GroupAttempt ID/attempt·grant의 절대 deadline을 정한 뒤 컴파일 결과를 영구 저장한다. 입력은 사용자 draft, 현재 정책, 기존 cluster/namespace/Queue/node binding, 운영자의 WorkloadBinding이다. 사용자가 API body에 raw binding이나 임의 cluster endpoint를 넣을 수 없다. 내부 prepare의 `user_runtime`은 운영자 결합 경계이며 공개 API가 아니다.

compiler는 ordered2rank·architecture/image·namespace/Queue/node UID·policy/spec hash·시간·GPU class·참조의 완전성을 대조한다. CPU/GPU requests=limits, runAsNonRoot, readOnlyRootFilesystem, ALL capability drop, token automount/hostNetwork/hostPID/hostIPC 금지, node 이름 affinity를 만든다. scratch는 메모리 한도 내 `/tmp`이고 저장소와 겹치지 않는다. 공유 writable PVC는 RWX가 필요하며 두 node가 같은 RWO를 공유할 수 없다. 같은 claim/Secret 이름에 다른 UID나 버전이 결합되면 거절한다.

LWS는 `LeaderCreated`, `RecreateGroupOnPodRestart`, Volcano scheduler/Queue를 사용한다. PodGroup의 작성은 기존 LWS/Volcano 통합의 책임이며 compiler가 별도 경쟁 PodGroup을 만들지 않는다. **StatefulSet에는 activeDeadlineSeconds를 넣지 않는다.** 기한은 공통 process guard의 고정 absolute deadline과 중앙 중지로 다룬다. 사용자 이미지/프로그램이 guard를 우회할 수 있으므로 독립적인 강제 종료/반환 보장은 별도 과제다.

기존 `LwsRuntime`은 고정 시험 scope만 검증한다. 사용자 PVC/Secret/NetworkPolicy·gateway 범위까지 검증한 runtime으로 확장하기 전에는 `UserServingRuntimeNotAccepted`로 I/O 전에 거절한다. 기본 launch authority도 차단한다. 기존 trial-model의 catalog/witness가 임의 사용자 프로그램의 모델 신뢰로 승격되지 않도록 invocation/backend 공통 live 검사에 `UserServingGatewayNotAccepted`를 추가했다. 컴파일/예약 완료를 가용 endpoint로 표시하지 않는다.

## 상태와 장애 검증

| 상황 | 상태·보류 처리 |
|---|---|
| create | Draft; 예약/실행0 |
| reserve | Reserved;30초 시작 창, quota/Credit Held |
| 내부 prepare | ExecutionPending/Pending; 이전 hold Released·새 hold Held, 불변 manifest 저장 |
| prepare 중 compiler 실패 | 기존 Reserved·hold 유지; 새 subject/group/hold rollback |
| 미전송 중지·정책 철회 | Stopped·ReleaseVerified, 원장0 |
| 합성 전송 응답 유실 | ExecutionUnknown/Unknown; Create 재발급0, 환급0 |
| 합성 UID 응답 후 중지·API404 | ApiAbsent·Unknown 보류; 물리 반환으로 승격하지 않음 |
| LWS Pod 교체 | 기존 UID graph 검사로 중지/Unknown; 자동 admission/환급하지 않음 |

응답 유실/API 부재 시험은 합성 runtime을 사용했다. 실제 GPU·LWS·CSI·gateway 수용으로 해석하지 않는다. 새 임시 PostgreSQL과 실제 loopback HTTP/CLI로 원자 예약, 현재 권한/정책, 동시 멱등성, 중지·재전송, 원문 노출 방지, schema049→050 데이터 보존을 검증한다. 자세한 최종 시험 수와 실패 수정은 증거 JSON에 기록한다.

## 후속 티켓과 검증 기준

| 티켓 | 남은 구현 | 완료 기준 |
|---|---|---|
| UW-LWS-1 | 이번 명세/API/CLI·원자 예약·compiler·내부 그룹 준비 | 계약/신원·quota/Credit·rollback·중지·회귀 시험 통과; 실제 실행과 상태 구분 |
| UW-LWS-2 | 운영자 route/현재 SA·PVC/PV·Secret·NetworkPolicy·controller 설정 확인, 사용자 LWS runtime | 생성 전/활성화 전 신원 재검사; 재시작/응답 유실/UID 교체에서 중복 생성·타 객체 삭제0 |
| UW-LWS-3 | 사용자 HTTP protocol·인증 ingress·현재 호출 권한/세대·중지/drain·runtime composition 및 공개 start | 사용자가 고른 서로 다른2프로그램을 제품 코드 수정 없이 호출; 타 사용자/폐기 세대/권한 회수 차단 |
| UW-LWS-4 | 전체rank 할당·종료 관측/미확정 처리·실제 Credit, CPU→GPU 모델 수용 | API 삭제와 물리 반환 구분; 가격 snapshot/구간별 사용량·hold 정산 대조; 실패 후 잔여 자원0 |

운영 OIDC provider·tenant bootstrap/CLI login·배포/복구/HA·장기 작업·ETA 수용은 전체 계획의 별도 남은 범위다. 이번에는 cluster/host/GPU/기존 DB를 변경하지 않았다. 다음 실측은 기존35DB를 재개하지 않고 새 scope/DB를 만든다.

## 확인한 1차 자료

- [LWS 실패·재시작 정책](https://lws.sigs.k8s.io/docs/concepts/leaderworkerset/failure-handling/): 그룹/Pod 재생성 의미 확인.
- [LWS 시작 정책](https://lws.sigs.k8s.io/docs/concepts/leaderworkerset/startup-policy/): LeaderCreated는 leader Ready를 기다리지 않음.
- [LWS Volcano gang 통합](https://github.com/kubernetes-sigs/lws/blob/v0.10.0/docs/examples/sample/gang-scheduling/README.md): controller schedulerProvider와 Queue annotation.
- [Kubernetes StatefulSet 검증](https://github.com/kubernetes/kubernetes/blob/v1.34.0/pkg/apis/apps/validation/validation.go): Always restartPolicy 요구, activeDeadlineSeconds 금지.
