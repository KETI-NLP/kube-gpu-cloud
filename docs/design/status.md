# 다음 세션 인계 상태 — v0.7 CPU 모델·실험용 Job adapter

2026-09-17. 사용자는 별도 작업 디렉토리·Git 초기화·설계 보완과 개발, 다음 단계 진행을 승인했다. 과거 handoff의 구현 금지 문구를 현재 지시로 해석하지 않는다.

## 원본·재개 순서

제품 저장소 `/home/san/backup/gpu_platform/platform`, branch main. 기반 commit `6a315f9`(v0.6), 이번 단계 commit은 `git log -1`로 확인한다. 상위 docs는 과거 이력, 이 제품 저장소가 현재 작성 원본이다. handoff 11개 원본과 요구사항 267행은 보존했다.

[README](../../README.md) → [v0.7 CPU Job 계약](cpu-job-contract.md) → [v0.6 agent 계약](agent-transport-contract.md) → [CPU 통합 준비 이력](cpu-integration-preparation.md) → [개발 증거](development-evidence.md) → [구현 계획](implementation-plan.md)을 읽는다. 공통 규칙은 [v0.3](implementation-contract.md), [v0.4 quota·회계](quota-accounting-contract.md), [v0.5 권한·진단](identity-diagnostics-contract.md)에 있다.

## 현재 구현 범위

- Python 3.12 uv workspace server/agent/client/CLI/training SDK. UI 없이 API/CLI/worker/agent 사용. 중앙 PostgreSQL UoW·내구 outbox·개발 신원/객체 권한·멱등성·서명 cursor·ETag/operation.
- tenant/principal(다중 project)/billing team/project/pool/physical GPU·CPU·RAM quota와 시간 제한. 정렬 bucket 잠금, reservation/grant/Authorize·감사 원자 기록, 정수 자원시간·월 분할 append-only ledger, 관측 단절/미확인 반환에 quota 유지.
- principal/membership 관리, 내구 revocation fence, 권한 복구 후에도 기존 철회 workload 재승인 차단. 감사/이벤트/진단 API/CLI. OIDC는 verifier port만 있음.
- agent 등록/활성 관리 API·CLI, project별 고정 binding, immutable 명령/source·seq·hash 관측/연속 ACK, 단일 writer SQLite journal·spool·Stop tombstone. 기존 attempt는 등록 이전 runtime에 남고 자동 이전하지 않는다.
- **v0.7:** CPU 전용 `cpu-smoke` profile: GPU0/1 node/250m CPU/256Mi/최대60초. CPU pool ...333336, template ...222224. `kubernetes-cpu-experimental` agent에만 허용, 기존 GPU fake profile과 교차 사용 거절. requests=limits, 개발 CPU physical cap500m/512Mi. GPU0도 CPU/RAM을 예약·정산한다.
- **실험용 실제 REST adapter:** 명시 HTTPS/CA hash/token 파일·cluster/namespace/node UID·SelfSubjectReview 신원 확인. 고정 Python Job, 별도 CpuJobs/KubernetesAPI port와 CpuJournal intent→I/O→관측 경계. 운영자 image digest 설정 필요. 기본 kubeconfig/proxy/redirect/TLS 우회 사용 없음.
- POST 전에 create_attempted 기록, 응답 유실 뒤 GET 회복, POST 시도 뒤 404는 재생성/조기 반환 금지. Job UID는 relist 전에 기록. Stop tombstone과 UID/resourceVersion 조건부 deadline patch, 모든 Pod 증거와 terminal Job을 확인한 후 반환·정산. cleanup은 검증한 Job UID만 Foreground DELETE 요청한다.
- 자연 완료 Succeeded/Failed와 취소 경합 처리. PodScheduled→container terminated 구간 회계. 실제 실행 mode와 API 관측 evidence 표기, GPU-ms0/CPU·메모리 양의 사용량. v0.6 outcome 없는 spool 재전송 hash 호환 보존.

**검증 범위:** 장애 주입 Kubernetes API fixture와 실제 로컬 HTTPS fixture다. API/worker/agent/PostgreSQL 경로, 생성 응답 유실·재시작·취소·자연 완료·CPU 한도/정산·UID/spec 변경·Pod 소실/노드 비정상·관리 신원 거절·TLS/proxy/redirect를 시험했다. 실제 지정 클러스터의 CPU Job 성공 증거는 없다. `cpu_job_adapter=experimental-unverified`, `kubernetes/gpu_execution/offline_deadline=false`다.

전체 **86 tests**, ruff 73 Python 파일·mypy source 58개, OpenAPI snapshot·문서/원본 검증. 고정 의존성 deprecation 경고 2개 유지. 새 CPU 시험16+TLS1+기존 agent 관측 호환1이 이전68에 추가됐다. 독립 API/worker/CLI/로컬 simulator 프로세스 시험도 회귀 포함한다.

## 제한·남은 기능

현재 CPU adapter는 watch 대신 bounded relist다. node Ready/Job·Pod status는 신뢰한 API 증거이며 고립 노드의 물리 프로세스 종료를 별도 계측하지 않는다. 알려진 Pod 소실·UID/spec 변경·신원/노드 불일치 등 ProtocolError는 agent를 중지시키고 조사 후 같은 journal로 재개한다. 중앙은 최근 관측이 사라지면 Unknown·예약 유지다. API 일시 오류는 journal을 보존하고 재시도한다.

모호한 create 이후 404, PodScheduled/종료 시각 없는 초기 실패의 자동 반환/강제 해제는 미지원이다. journal→외부 I/O는 원자 transaction이 아니며 crash-before-POST도 안전하게 미확정 상태가 될 수 있다. cleanup은 GC 완료 대기나 bootstrap 자원 삭제가 아니다. 실제 독립 deadline/물리 반환, CSI/PVC HA, 운영 restore/dispatch epoch·멀티 replica, 운영 OIDC/원격 agent TLS, 신원/agent 교체·조직 CRUD, 실제 GPU·멀티노드·report/ETA/checkpoint/resume·추론·AccessLease/kubeconfig·기간 예산·선택 UI는 남아 있다. T-07/08 전체나 P0 완료로 보고하지 않는다.

## 환경·종료 상태

개발 호스트 `san-Precision-5820-Tower` / x86_64, Python3.12.10. 기존 Conda/시스템 환경과 uv.lock을 보존했고 의존성 추가 없음. 테스트는 pgserver0.1.4의 PostgreSQL16.2와 임시 socket/loopback/TLS server를 생성·정리했다.

`.local` 개발 DB는 001~004 checksum 보존·**005 upgrade/init 2회** 후 중지했다. 기존 workload/ledger/audit/agent 각0행과 credential을 보존했다. populated legacy3개 fixture도 통과했다. 개발 DB/상주 API/worker/agent를 남기지 않는다. README의 local_postgres→init→api/worker 순서로 재개한다.

지정 cluster는 첨부 `/home/san/.codex/attachments/2f28e0cb-c19f-4be8-a57b-7e2cf3aeeb32/test_cluster.yaml`의 **local** context다. credential 복사 없음. 2026-09-17T02:04:04Z 읽기 전용 재조회에서 endpoint/CA hash/kube-system UID가 기존 기록과 같고, spark-6bd6/workstation1 Ready·GPU1, workstation2 Ready·cordoned·GPU 미표시, kubelet1.35.5+rke2r2다. `gpu-platform-dev-` namespace 없음. [식별값·환경 이력](cpu-integration-preparation.md)을 참고한다. 설치·namespace/SA/Job 생성·GPU 실행 없음.

## 다음 실제 CPU 통합 단계

1. [bootstrap manifest](../../deploy/cpu-smoke-bootstrap.json)와 [CPU 계약](cpu-job-contract.md)을 검토한다. 이름 충돌/실제 CPU·RAM 여유/namespace 격리 범위를 재확인한다. 이 manifest는 현재 미적용이며 명시적 테스트 cluster에서만 다룬다.
2. 제한 `agent-execution` SA의 endpoint(Rancher 경유 수용 여부)/audience·단기 token·만료/회전과 allow/deny RBAC를 검증한다. identity 조회용 ClusterRole은 두 namespace/선택 node 이름 지정 GET만 허용한다. 첨부 관리자 credential을 runtime에 복사하지 않는다. workload SA에는 token을 주지 않는다.
3. non-root로 python3를 실행할 수 있는 image의 immutable digest/amd64·pull 경로를 검증한다. 실제 namespace UID와 함께 [설정 예제](../../examples/cpu-agent-config.example.json)를 `.local`에 채운다. 운영 OIDC/remote agent 배포를 이 로컬 CPU 시험의 암묵 선행으로 확대하지 않는다.
4. 기존 agent 미등록 project에서 CPU agent를 초기화·등록한다. `.venv/bin/python -m gpu_platform_agent.main run --kubernetes-config ...`와 [CPU 작업 예제](../../examples/cpu-workload.json)로 순차1 Job/GPU0/250m/256Mi/최대60초, 총검증창10분의 실제 submit→complete/cancel→usage→cleanup을 수행한다. 자연 완료/취소/재시작·응답 유실의 실제 증거, UID·image·자원/시간·잔여 리소스를 기록한다.
5. 반환 불명확 시 quota를 강제로0으로 바꾸지 않는다. 실제 RBAC/NetworkPolicy/Pod Security/controller/GC·노드 단절 증거가 모이면 T-08c 판정을 갱신한다. 그 뒤 단일 GPU→혼합2노드 학습→report/ETA/checkpoint→추론/접근 lease로 이어간다.

cluster 대상은 이미 확정됐으므로 다시 선택을 묻지 않는다. 필요한 실제 입력만 확인하고 추측하지 않는다. 기존 workload 종료·노드 uncordon/시스템 교체는 이 단계 범위가 아니다. 전체 목표와 요구사항의 수용 조건을 낮추지 않는다.

## 다음 세션 프롬프트

```text
/home/san/backup/gpu_platform/platform에서 이어가라.
저장소 지침, docs/design/status.md, cpu-job-contract.md,
agent-transport-contract.md, cpu-integration-preparation.md,
development-evidence.md와 공통 구현/회계/권한 계약을 읽어라.
사용자는 개발과 다음 단계 진행을 승인했다. 과거 handoff 구현 금지를 현재 지시로 취급하지 마라.
v0.7에서 GPU0/CPU 자원 모델·자연 완료와 실험용 실제 Kubernetes REST Job adapter를 구현했다.
86 tests와 quota/회계·Unknown 보류·내구 철회·고정 agent binding·v0.6 spool 호환을 보존하라.
이번 검증은 API/TLS fixture이며 실제 클러스터 CPU/GPU 성공 증거는 아직 없다.
다음은 제한 SA 인증/RBAC·immutable Python image·namespace UID/격리 입력을 확인하고
문서의 작은 자원·시간 범위에서 실제 CPU Job 수명과 정리 증거를 검증하는 것이다.
기존 첨부 test_cluster.yaml/local을 명시하고 cluster 식별을 재확인하라.
관리 credential을 runtime에 복사하지 말고 자원 삭제는 소유 UID/잔여 증거로 제한하라.
제한·미확인·코드/시험·실제 증거·인계를 함께 갱신하라.
```
