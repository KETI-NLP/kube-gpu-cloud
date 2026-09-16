# 공용 GPU 플랫폼 아키텍처와 개발 계획

작성일: 2026-09-16  
버전: 설계 초안 0.2 — 팀의 Python 선호 반영  
기준: [통합 요구사항](05-integrated-requirements.md), [전체 범위 검토](06-requirements-completeness-review.md)  
상태: 구현 방향과 계약의 제안. 실행 코드·Helm chart·Compose 파일을 생성하거나 클러스터에 설치한 결과가 아니다.

후속 실행 인계: [08 개발 작업 목록](08-development-work-packages.md), [09 대상 노드 절차·프롬프트](09-node-handoff-and-prompts.md), [10 전체 기능 대응표](10-requirements-implementation-map.md). 개발 노드에서 환경 조사·상세 설계 후 구현하는 데 사용한다.

## 1. 권장 방향과 확정 수준

**웹 UI 없이 API·CLI로 운영 가능한 백엔드를 먼저 만들고, 선택형 웹 UI를 같은 API 위에 구축한다. 개발은 Docker/OCI 이미지와 Compose, 실제 GPU 실행·운영은 Kubernetes와 Helm을 사용한다. 백엔드는 모듈을 나눈 하나의 제품 코드베이스로 시작하고 API·worker·클러스터 agent를 책임에 따라 별도 프로세스로 실행한다.**

| 항목 | 방향 | 근거·상태 |
|---|---|---|
| Headless 운영 | 웹 UI 없이 설치·초기 관리자 설정·프로젝트/권한·정책·작업·진단 가능 | 사용자 방향 반영 |
| 선택형 웹 UI | 설치 옵션으로 활성화. API·worker는 UI를 의존하지 않음 | 사용자 방향 반영 |
| API 계약 | HTTP/JSON REST API를 OpenAPI로 명세하고 CLI·웹이 공동 사용 | 사용자 방향 구체화 |
| 개발 순서 | 계약·상태 모델 → API/CLI → 실제 멀티노드·복구 → 기본 serving → 웹 UI | 권장안. UI 사용성 검토는 앞 단계부터 수행 |
| 코드 구조 | 모듈형 단일 백엔드 코드베이스·공유 DB, 별도 API/worker 프로세스 | 초기 유지관리 부담과 후속 분리 가능성의 균형 |
| 언어 | Python 백엔드/worker/agent/CLI/학습 SDK, TypeScript 웹 UI | 팀의 Python 선호 반영. 프레임워크·동시성·배포 기준은 4장 |
| 실행 기반 | Kubernetes, Kueue + Kubeflow Trainer를 첫 PoC 대상으로 설정 | 실제 버전·하드웨어 조합 검증 후 확정 |
| 저장 | PostgreSQL의 업무 상태·원장, 별도 artifact 저장소, 별도 관측 저장 | 각각의 수명·트래픽·정합성 요구 분리 |
| 초기 broker | PostgreSQL의 지속 작업 큐·outbox | 별도 Redis/Kafka 의존 없이 시작. 측정 후 분리 |
| 초기 환경 | 단일 Kubernetes 실행 클러스터, 표준 PyTorch 고정 worker 학습 | 멀티노드 학습은 최초 실제 GPU 검증에 포함 |

OpenAPI는 HTTP API의 **명세**다. 실제 통신은 HTTPS를 사용하고, 실시간 이벤트·로그·터미널의 재연결/흐름 제어는 별도 계약을 둔다. [OpenAPI 공식 명세](https://spec.openapis.org/oas/v3.0.4.html)

웹 UI가 없어도 동작한다는 것은 DB·인증·Kubernetes·스토리지 같은 운영 의존성이 없다는 의미는 아니다. 하나의 API 컨테이너가 모든 GPU 작업을 직접 실행하는 구조도 아니다.

## 2. 전체 구성

```mermaid
flowchart TB
    CLI[CLI / Python SDK / 자동화] --> API[Backend API]
    WEB[선택형 Web UI] --> API
    IDP[OIDC 인증 제공자] --- API
    API --> DB[(PostgreSQL\n업무 상태 / 원장 / 작업 큐)]
    WORKER[Backend Worker] --> DB
    AGENT[Cluster Agent] -->|인증된 명령 pull / 상태 보고| API
    AGENT --> KAPI[Kubernetes API\n실행 의도와 관측 상태]
    KAPI --> QUEUE[Kueue\nquota admission / 대기열]
    KAPI --> TRAIN[Kubeflow Trainer\n분산 실행 수명]
    QUEUE --> PODS[학습 / 배치 / serving Pods]
    TRAIN --> PODS
    PODS -->|SDK 진행 보고| AGENT
    PODS --> STORE[(데이터 / checkpoint / artifact 저장소)]
    PODS --> METRICS[관측 수집 / 지표·로그 저장]
    API -->|권한 검사 후 참조·접근 발급| STORE
    API -->|권한 범위 조회| METRICS
```

그림은 책임 관계를 보여준다. 실제 Pod 노드 배치는 kube-scheduler가 담당하며, Kueue admission 자체가 학습 코드·통신·checkpoint를 완성하는 것은 아니다. 기본 serving은 학습용 Kueue admission에 무조건 포함하지 않고 별도 용량·보호 정책을 적용한다. [Kueue 역할 설명](https://kueue.sigs.k8s.io/docs/overview/)

### 배포 단위

| 구성요소 | 책임 | 실행 형태·필요 조건 |
|---|---|---|
| Backend API | 인증·권한·입력 검증·정책 설명·명령 접수·조회 | 필수. 수평 복제 가능한 stateless API |
| Backend Worker | 작업 orchestration·정책 반영·사용량 정합화·알림·외부 작업 | 필수. API와 같은 Python 코드/이미지의 별도 실행 모드 |
| Cluster Agent | 로컬 실행 reconcile·상태 관측·제한 집행·중단·보고 수집 | 실제 실행 클러스터마다 필수. 로컬 Kubernetes 권한 보유 |
| Web UI | 사용자·관리자 화면, 입력 편의와 시각화 | 선택. 정적 SPA 이미지, 백엔드 DB/Kubernetes 직접 접근 없음 |
| CLI | 설치 검사·로그인·사용자/프로젝트/정책·작업·결과·진단 | 로컬 실행 바이너리. 런타임 업무 명령은 API 사용 |
| Python SDK | 학습 callback·진행·checkpoint·중단 응답, 작업 제출 편의 | 학습 이미지에 설치. UI·서버 패키지 없이 사용 |
| PostgreSQL | 업무 상태·정책·원장·지속 큐·감사 메타데이터 | 필수. 개발용 단일 인스턴스, 운영용 백업/HA 별도 |
| 자산 저장소 | 데이터·checkpoint·모델·결과 | 실제 작업에 필요. 기존 공유 파일/오브젝트 저장소 연동 |
| 인증 제공자 | 계정 인증·SSO·토큰 발급 | 운영에서는 기존 OIDC 사용. 개발용 제공자는 Compose 옵션 |
| 관측 스택 | 장치/서비스 metrics·로그·trace | 실제 운영에 필요. 기존 스택 재사용 가능 |

초기 Agent는 DaemonSet으로 모든 노드에 자체 프로그램을 하나씩 설치하는 대신 클러스터 제어 Deployment로 시작한다. GPU 상태 수집·장치 할당은 기존 장치 플러그인/관측 도구를 활용한다. 노드 로컬 기능이 실제로 필요해질 때 별도 node agent를 추가한다.

## 3. 개발·시험·운영 환경을 구분한다

| 환경 | 목적 | 가능한 검증·한계 |
|---|---|---|
| 로컬 Compose + 모의 실행 backend | GPU 없이 API·권한·원장·CLI·UI 개발 | 실제 GPU 할당·NCCL·멀티노드 성능·회수 완료는 검증하지 못함 |
| 로컬/CI Kubernetes | 실제 CRD·RBAC·controller·Kueue 연동 검증 | CPU 작업으로 수명·실패 처리 확인. GPU/네트워크 지원 보장은 아님 |
| 실제 2노드 이상 GPU 시험 환경 | 학습·통신·checkpoint·취소·복구·경쟁 검증 | 출시할 driver/runtime/storage 조합을 실제로 고정해 시험 |
| 운영 Kubernetes | 여러 사용자와 상시 serving | 보안·백업·모니터링·변경 절차·운영 담당자 필요 |

Docker로 개발·빌드한 이미지는 OCI 이미지로 배포한다. 운영 노드에 Docker Engine 자체를 요구하지 않으며 CRI runtime을 사용한다. Compose가 여러 GPU 서버의 scheduling·격리를 대신하지 않는다. [Kubernetes 컨테이너 실행 환경](https://kubernetes.io/docs/concepts/containers/)

## 4. 언어와 프레임워크 선택

### 기본 추천: Python 중심으로 통일

팀이 Python을 선호한다는 사용자 입력을 반영해 API·worker·agent·CLI·학습 SDK의 기본 언어를 Python으로 변경한다. Kubernetes 관리라는 이유만으로 초기 제품에 두 서버 언어를 도입하지 않는다. 관리 계층의 주 업무는 정책 판단과 DB·Kubernetes·저장소 I/O이며, 실제 학습·추론 연산은 별도 workload에서 수행한다. 따라서 관리 백엔드 언어와 분산 학습 성능을 동일시하지 않는다. Python이 목표 규모를 만족하는지는 M0~M2에서 측정한다.

| 영역 | 제안 | 선택 이유·경계 |
|---|---|---|
| API | FastAPI + Pydantic v2 + Uvicorn | HTTP 입력·출력·인증 경계. 업무 규칙을 route 함수와 분리 |
| 지속 worker | 같은 업무 모듈을 쓰는 별도 Python 프로세스 | PostgreSQL operation/outbox·lease 기반. 학습 한 건에 worker 프로세스를 계속 점유시키지 않음 |
| Cluster Agent | Python + 공식 Kubernetes Python client | 독립 Deployment. list/watch·주기적 정합화·중복 방지·로컬 제한 담당 |
| 계약 | FastAPI/Pydantic에서 OpenAPI를 생성·검토·고정 | 구현 원본과 배포 계약의 역할을 구분. TypeScript/Python client 생성 호환성을 CI에서 검증 |
| DB 접근 | PostgreSQL + SQLAlchemy 2.x + Alembic | 트랜잭션·원장·migration. API async 경로에는 지원 async driver를 사용하고 버전 고정 |
| 웹 | React + TypeScript + Vite | 내부 관리 SPA에 필요한 정적 배포·형식 검사. SSR을 초기 필수로 두지 않음 |
| 학습 SDK | Python package, framework별 callback adapter | 연구 코드에서 자연스럽게 사용. API transport와 학습 의미를 분리 |
| CLI | Typer + Python API client | SDK transport 재사용. uv tool 또는 pipx 격리 설치와 컨테이너 실행 제공 |
| 개발 도구 | uv·Ruff·mypy 또는 Pyright 1종·pytest | 의존성 잠금·형식/정적 검사·실제 DB/Kubernetes 통합 시험 |

FastAPI는 OpenAPI 기반 명세·문서·클라이언트 생성 연동을 지원하며, Kubernetes는 공식 Python client를 제공한다. 이것만으로 제품의 인증·quota·복구가 완성되는 것은 아니다. [FastAPI 기능](https://fastapi.tiangolo.com/features/), [Kubernetes 공식 client 목록](https://kubernetes.io/docs/reference/using-api/client-libraries/)

### API 계약 관리: 코드와 YAML을 수동 이중 관리하지 않기

사용 사례와 요청·응답·오류 의미를 먼저 합의한다는 계약 우선 원칙은 유지한다. 직렬화 모델과 route metadata를 작성 원본으로 삼고, 생성된 OpenAPI snapshot을 PR에서 검토해 배포 계약으로 고정한다. 생성 파일을 직접 수정하지 않는다. CI는 미반영 diff·파괴적 변경·operation ID 변경·클라이언트 왕복 호환을 검사한다. OpenAPI 3.1 계열을 우선 검증하되 FastAPI와 선택 생성기의 실제 지원 조합으로 확정한다. 이전 0.1안의 3.0.x 고정을 그대로 적용하거나 버전 문자열만 바꾸어 변환하지 않는다. ORM 모델을 그대로 외부 API schema로 노출하지 않는다.

### Python 동시성과 장기 작업의 경계

- API는 짧은 검증·DB 기록·응답을 처리한다. 외부 네트워크 호출 동안 DB transaction/row lock을 잡고 있지 않는다.
- API를 async로 작성하면 DB·HTTP도 이에 맞는 client를 사용한다. 동기 SDK를 `async def`에서 직접 호출하지 않는다. 불가피한 호출은 동시성·timeout이 제한된 thread 경계로 격리한다. [FastAPI 동시성](https://fastapi.tiangolo.com/async/)
- SQLAlchemy session은 요청 또는 worker 작업 단위로 생성하고 병렬 coroutine 간 공유하지 않는다. [SQLAlchemy session 동시성](https://docs.sqlalchemy.org/en/20/orm/session_basics.html)
- 핵심 명령·시간 만료·회계 처리를 FastAPI `BackgroundTasks`나 프로세스 메모리의 `asyncio.create_task`만으로 보존하지 않는다. 지속 큐와 정합화로 재시작 후 복구한다. FastAPI도 별도 프로세스 작업 도구의 사용 경계를 안내한다. [BackgroundTasks 문서](https://fastapi.tiangolo.com/tutorial/background-tasks/)
- 공식 동기 Kubernetes client를 쓰는 agent는 처음부터 전체를 async로 만들지 않는다. 제한된 동기 실행자와 watch 경로를 분리하고, read timeout·backoff·resourceVersion 만료 후 relist·주기적 전체 확인을 구현한다. watch 장기 대기로 시간 제한 점검이 굶지 않게 한다. 여러 replica는 실행 소유권 lease와 fencing을 적용한다.
- GPU 연산, 대형 파일 처리, 대량 지표 수집을 API 프로세스에 넣지 않는다. 업무 요청과 관측 트래픽의 quota·저장 경로를 분리한다.

초기 PostgreSQL 큐는 operation/outbox·lease·재시도·중복 방지에 필요한 제한된 기능만 구현한다. Celery/Redis를 Python의 필수 구성으로 추가하지 않는다. M0에서 복구·처리량·구현 복잡도를 평가해 성숙한 큐가 더 적합하면 M1 전에 도입 여부를 결정한다. broker를 도입하더라도 DB와 발행 사이의 outbox 및 멱등성은 필요하며, Celery task를 GPU 학습 작업이나 Kubernetes scheduler의 대체물로 사용하지 않는다.

### 패키징·의존성과 확장 기준

- 서버 Python minor 버전과 의존성을 lock하고 OCI 이미지에 포함한다. CLI는 독립 환경으로 설치한다. [uv tool 설치](https://docs.astral.sh/uv/guides/tools/)
- agent 이미지에는 DB/웹 의존성을 넣지 않고, CLI/SDK에는 서버·Kubernetes 의존성을 강제하지 않는다. 학습 SDK는 training 이미지의 Python 지원 범위를 별도 정의하고 PyTorch 등 framework adapter를 선택 의존성으로 둔다.
- 서버의 내부 module을 SDK가 직접 import하지 않는다. 공개 API client와 명시적 보고 계약을 통해 연결한다. route·Pydantic·ORM·Kubernetes 객체가 업무 규칙 전체에 퍼지지 않도록 경계를 둔다.
- Go는 계획된 전체 재작성 대상이 아니다. 최적화 후에도 agent의 이벤트 지연·메모리·복구 시간이 합의한 목표를 못 맞추거나 전용 Kubernetes controller 구현 필요가 확인되면 해당 컴포넌트만 재평가한다. 이때도 기존 agent API·상태·fencing·회계 계약을 유지한다.
- M0~M2에서 목표 사용자/작업 수를 정한 뒤 API p95·큐 최대 대기·agent 관측 지연·복구 시간·메모리·DB pool 사용량을 부하/장애 시험으로 기록한다. 측정 전 언어만으로 확장 한계를 단정하지 않는다.

추천은 팀의 유지관리 역량과 구성 단순성에 대한 판단이다. 정확한 Python/FastAPI/DB/client/Kubernetes 버전은 초기 호환 PoC에서 고정한다. 기본 웹 UI는 React/TypeScript로 유지하며, Python 기반 화면 프레임워크는 별도 사용성·인증·실시간 로그 요구를 검증한 경우에만 대안으로 평가한다.

## 5. 모듈 경계와 유지관리 원칙

| 모듈 | 소유하는 책임 | 외부 경계 |
|---|---|---|
| Identity / Tenancy | principal·tenant·project·role·membership | OIDC, 실행 신원 |
| Policy / Admission | 허용 자원·한도·예외·정책 revision·판정 근거 | Kueue 연동·검증 callback |
| Workloads | 논리 작업·attempt·operation·원하는 상태 | 실행 runtime adapter |
| Resources / Accounting | allocation 구간·자원시간 원장·예산 예약/정산 | 실제 실행 관측·환산표 |
| Artifacts | 불변 자산 참조·완료 상태·권한·보존·계보 | 파일/오브젝트 저장 adapter |
| Serving | deployment·replica·endpoint·rollout·SLO | serving adapter·gateway |
| Reporting | heartbeat·진행·ETA·checkpoint 응답의 의미 | Python SDK·관측 저장 |
| Operations | cluster 등록·건강·변경·진단·감사·알림 | agent·관측·외부 webhook |

한 PostgreSQL을 사용하되 테이블의 쓰기 소유 모듈을 정한다. 다른 모듈의 테이블을 임의로 수정하지 않고 application service/port를 통해 호출한다. 권한·예산 등 필요한 원자적 변경은 공유 unit-of-work 안에서 처리할 수 있다. 처음부터 모든 내부 호출을 네트워크 RPC로 만들지 않는다.

handler는 인증 문맥·요청 변환·오류 매핑을 담당하고, 업무 로직은 application/domain 계층에 둔다. 도메인 타입에 Kubernetes CRD 타입을 퍼뜨리지 않는다. 생성 코드·DB 코드·도메인 코드를 분리하며 transport의 nullable·enum 표현이 업무 의미를 결정하지 않도록 한다.

## 6. 데이터의 사실 원천과 상태 모델

| 데이터 | 사실 원천 | 다른 계층의 사용 |
|---|---|---|
| 프로젝트·권한·정책·사용자 실행 의도 | PostgreSQL | agent에 버전 있는 승인 내용 전달 |
| 클러스터의 실제 객체·Pod 배치·생존·해제 | Kubernetes와 agent 관측 | API는 관측시각·불확실성을 포함한 읽기 모델 제공 |
| 사용량 원장·정정·예산 | PostgreSQL append 중심 ledger | UI·리포트는 집계. 모니터링 사용률로 원장 대체 금지 |
| 코드·모델·checkpoint bytes | 자산 저장소의 고정 버전/위치 | DB는 완료·검증·접근·계보 메타데이터 |
| 진행·ETA 입력 | 검증된 작업 신원의 SDK 보고 | 실제 진행 진실성을 완전히 보장한다고 가정하지 않음 |
| 고빈도 GPU 지표·로그 | 관측 저장소 | DB에 원본 전량 적재하지 않음 |

Kubernetes와 DB 사이의 분산 트랜잭션을 가정하지 않는다. PostgreSQL에 실행 의도·operation·outbox를 한 트랜잭션으로 기록한 뒤 worker가 처리한다. 외부 실행은 적어도 한 번 시도될 수 있으므로 workload/attempt/generation으로 멱등하게 처리한다.

주요 엔터티는 tenant/project/principal, cluster/node/device/allocation, workload/role/attempt/operation, policy_revision/budget_reservation/usage_entry, artifact/checkpoint, inference_deployment/replica다. 식별자를 처음부터 특정 노드명·namespace·scheduler 객체명과 같게 만들지 않는다.

상태는 한 필드에 모두 넣지 않는다. desired state, execution phase, health/conditions, result publication state, accounting settlement state를 구분한다. 계산 종료·필수 결과 공개·자원 해제·정산은 서로 다른 사실이며 사용자 요약 상태는 이들을 조합한다. 최종 성공의 기준을 runtime별로 명시한다.

## 7. 지속 작업·outbox·reconcile

1. API가 권한·입력을 검증하고 작업/operation/outbox를 함께 commit한다.
2. worker가 지속 큐 항목을 짧은 DB 트랜잭션으로 점유하고 lease·재시도 상태를 기록한다.
3. DB lock을 잡은 채 Kubernetes/HTTP 호출을 오래 기다리지 않는다.
4. 외부 호출의 timeout은 실행 실패 확정이 아니다. 이름·소유 UID·generation으로 기존 생성 여부를 조회한다.
5. agent는 desired state와 실제 객체를 반복 비교해 수렴시킨다. 이벤트 누락 시 주기적 조회로 보완한다.
6. worker/agent 재기동 후 미완료 작업을 다시 읽고, 중복 관측은 고유키로 제거한다.
7. 취소는 새 generation의 의도다. 늦게 도착한 이전 시작 명령이 취소를 덮지 못한다.

초기 큐는 PostgreSQL 테이블 + lease/retry/backoff + outbox로 구성한다. SKIP LOCKED는 큐 소비자의 경쟁 완화에 사용할 수 있지만 권한·예산 잔액의 일반 조회를 건너뛰는 데 사용하지 않는다. 정확한 예산 판정에는 적절한 잠금/격리와 충돌 재시도가 필요하다. [PostgreSQL SELECT와 잠금](https://www.postgresql.org/docs/current/sql-select.html)

고유 이름의 객체가 이미 있다고 무조건 채택하지 않는다. tenant·attempt·owner UID·generation이 맞지 않으면 충돌로 보류한다. 전체 시스템의 exactly-once 실행·메시지 전달은 약속하지 않는다.

## 8. 클러스터 agent와 로컬 제한

### 연결과 로컬 상태

agent는 등록된 cluster ID와 회전 가능한 실행 신원으로 중앙 API에서 명령을 pull하고 상태를 보고한다. 중앙 API에 광범위한 원격 kubeconfig를 모으는 경로는 초기 기본안에서 제외한다. 같은 클러스터 설치도 같은 계약을 사용한다. 배치·backoff·명령 cursor·상태 sequence·snapshot 재동기화를 제공한다.

로컬 실행 의도를 지속시키는 최소 CRD `Execution`을 초안으로 둔다. public REST 모델 전체를 복사하지 않고 workload/attempt ID, generation, 승인 policy hash, 실행 자원·허용 runtime, 시간 제한/예산 grant, backend 객체 UID, 관측 상태를 보관한다. 실제 학습 실행은 기존 TrainJob/Job 등으로 변환한다. CRD schema·버전·복구 규칙은 첫 PoC에서 검증하며 자체 학습 operator를 다시 구현하지 않는다.

### 권한 강제

- 사용자는 관리 namespace에 임의 TrainJob/Pod·Execution을 생성·변경하지 못한다. 공개 API가 사용자 제출 경로다.
- agent service account는 관리 대상 namespace·필요 리소스에 한정한다. cluster-wide 필요 권한은 설치 역할로 분리한다.
- admission 검사는 실행 신원·허용 자원·최신 generation·policy/grant를 검사한다. 중첩 controller가 만든 Pod까지 제약이 유지되는지 시험한다.
- 보안 판정 경로는 실패 시 신규 실행을 보류한다. 관측 서비스 장애 때문에 이미 승인된 전체 학습을 일괄 종료하지 않는다.
- 일반 사용자에게 cluster-admin·노드 root·Docker socket 권한을 주면 관리 정책을 우회할 수 있다. 관리자 긴급 접근은 감사 가능한 별도 경로로 둔다.

### 단절·시간 만료

중앙 단절 중 기존 실행은 미리 승인된 로컬 제한 안에서 유지하고 신규 증액·새 예산 승인은 보류한다. 시간 제한은 중앙 worker의 timer에만 맡기지 않는다. agent의 로컬 상태와 지원 runtime/Kubernetes의 deadline·전체 worker 종료 기능을 조합해 집행한다. agent 중단 시에도 허용된 초과 범위를 넘지 않는지 실제 시험해야 한다.

누적 최대시간은 이전 attempt 소비와 남은 허용량을 포함한다. 로컬 시계 변경·재기동·부분 준비·저장 유예의 의미를 고정한다. 어떤 deadline 필드 하나가 누적 할당시간 의미를 그대로 구현한다고 가정하지 않는다. Kubernetes/node까지 제어 불가인 경우 즉시 종료를 보장할 수 없으므로 확인 불가 상태와 자원 반환 보류를 유지한다.

## 9. quota·예산·스케줄러의 책임

| 계층 | 담당 |
|---|---|
| 플랫폼 정책 | 사용자·프로젝트 상한, 허용 pool/runtime, 누적시간·예산·예외·근거 |
| 플랫폼 admission bridge | 정책/예산 승인과 특정 attempt·자원 요청·유효기간의 결합, 실패 시 해제 |
| Kueue | 설정된 queue quota·공유·대여·실행 admission |
| kube-scheduler | 승인된 Pod의 실제 노드 배치 |
| Trainer/실행 controller | worker 생성·역할·분산 실행 수명 |
| agent | 로컬 제한·정책 반영·관측·취소·중복 방지 |

같은 기능을 두 스케줄러가 경쟁해 제어하지 않게 한다. 사용자·팀·프로젝트 계층 제한 전부가 Kueue 기본 객체에 1:1 대응한다고 가정하지 않는다. 초기 단일 클러스터의 제약은 Kueue queue 구성과 플랫폼의 트랜잭션 기반 승인 검사를 조합하며, 어느 계층이 어떤 한도를 최종 집행하는지 결정표로 관리한다.

상한 검사는 중앙에서 동시 요청을 직렬화할 수 있어야 하고 실제 실행 직전에도 유효성을 확인한다. API에서 한 번 확인한 잔액만으로 장시간 대기 후 실행하지 않는다. 월 예산 hard limit은 FR-16의 단계 결정에 따라 선택하지만 사용량 원장은 초기부터 구현한다. 활성화하면 보수적 자원시간 예약·로컬 실행 grant·정산의 경쟁과 단절 오차를 시험한다.

quota reservation, Pod 자원 할당, GPU 실제 연산률을 서로 다른 수치로 기록한다. 초기 할당 구간의 근거 이벤트·관측 오차·부분 준비 계측을 고정하고 자원 해제 확인까지 사용량을 기록한다. GPU 4개를 3시간 할당하면 12 GPU-hour지만 논리적 작업의 시간 제한은 병렬 worker 시간의 합이 아닌 할당 구간의 합집합을 따른다.

## 10. 첫 실제 실행 경로

1. CLI로 프로젝트·template·데이터·2노드 자원·최대시간을 지정한다.
2. API가 권한·명세·정책을 검사하고 workload와 operation을 생성한다.
3. worker가 명령을 만들고 agent가 승인 내용과 지원 runtime을 확인한다.
4. agent가 local Execution과 backend TrainJob을 멱등하게 생성한다.
5. Kueue admission·실행 전 검사·노드 배치·worker 준비가 각각 확인돼야 학습을 시작한다.
6. Python SDK가 단계·진행·checkpoint·중단 응답을 agent에 보고한다.
7. API/CLI가 대기 이유·관측시각·ETA·사용량을 보여준다.
8. 취소·시간 만료·회수 시 저장 요청→완료 확인 또는 유예 만료→전체 worker 정리를 수행한다.
9. 자원 해제와 결과 공개·정산을 각각 확인한다. 재개는 같은 workload의 새 attempt다.

Kueue와 Kubeflow Trainer v2의 TrainJob 연동은 공식 실행 가이드가 있다. 특정 버전의 gang 준비·topology·중단·재개 동작은 실제 조합에서 따로 시험한다. [Kueue TrainJob 가이드](https://kueue.sigs.k8s.io/docs/tasks/run/trainjobs/), [Kubeflow Trainer 개요](https://www.kubeflow.org/docs/components/trainer/overview/)

## 11. HTTP API와 OpenAPI 개발 방식

### 계약 우선

`api/openapi.yaml`을 검토 가능한 계약 원본으로 둔다. 공통 오류·권한 scope·operation·workload/attempt·pagination·policy revision부터 정의하고 server interface·client를 생성한다. 구현 변경과 명세 변경을 같은 PR에서 검증하고 생성 결과의 차이를 CI로 검사한다. 생성기가 업무 권한 검증까지 대신하지 않는다.

| 계약 | 제안 |
|---|---|
| public 버전 | `/api/v1`; additive 변경 원칙, 파괴적 변경은 새 계약·이관 기간 |
| 비동기 명령 | `202 Accepted`, operation ID·조회 URL. 접수와 완료를 구분 |
| 재전송 | `Idempotency-Key`를 principal/project/operation 범위와 request hash에 결합. 같은 key의 다른 입력은 충돌 |
| 동시 수정 | revision/ETag + `If-Match`; 충돌 시 최신 버전·변경 이유 제공 |
| 오류 | 안정된 reason code, message, field errors, correlation ID, retry 정보 |
| 목록 | cursor pagination·명시적 정렬·권한 범위 필터. 무제한 전체 조회 금지 |
| capability | 지원 workload/runtime/장치/기능·활성화 상태·제약 조회 |
| 권한 | 모든 API의 객체 단위 검사. UI 버튼 숨김으로 대체하지 않음 |
| schema 변경 | unknown enum 처리, nullable/시간/단위 규약, 지원 client 버전 시험 |

### 대표 API 범위 — 초안이며 실행 가능한 API가 아님

| 경로·동작 | 용도 |
|---|---|
| `GET /api/v1/me`, `/capabilities` | 신원·역할·지원 기능·현재 제한 확인 |
| `/api/v1/projects`, `/memberships`, `/roles` | 웹 없이 조직·권한 설정 |
| `/api/v1/resource-pools`, `/policies`, `/templates` | 허용 자원·정책·실행 환경 관리 |
| `POST /api/v1/workloads:validate` | 제출 사전 검사. 실행 자원 예약을 의미하지 않음 |
| `POST /api/v1/workloads` | 실행 의도 생성과 operation 반환 |
| `/api/v1/workloads/{id}`, `/attempts`, `/events` | 작업·시도·관측·사유 조회 |
| `POST /api/v1/workloads/{id}:cancel`, `:resume` | 취소·재개 명령. 정책·generation 재검사 |
| `/api/v1/operations/{id}` | 장기 동작의 접수·진행·완료·부분 실패 조회 |
| `/api/v1/usage`, `/budgets`, `/audit-events` | 사용량·예산·감사 조회/정책별 변경 |
| `/api/v1/deployments`, `/artifacts` | 기본 serving·결과 관리 |

agent의 명령/보고 API와 학습 보고 API는 public 사용자 API와 별도 schema·신원·rate limit을 둔다. 초기 같은 API 프로세스에서 제공해도 경계는 분리한다.

### 실시간 경로

- 이벤트·진행 화면은 초기 polling부터 동작하게 하고, 필요하면 SSE와 cursor 재접속을 제공한다. 지연/역순을 표시하고 최종 상태 조회로 정합화한다.
- 로그는 권한 검사 후 저장소/수집기로부터 제한된 범위로 읽는다. 대용량 파일은 권한 있는 단기 접근 또는 스트리밍 경로를 사용하고 API가 전부 메모리에 담지 않는다.
- 터미널은 후속 WebSocket/전용 세션 계약이다. scope·만료·재인증·전송 한도·감사 범위를 별도로 정의한다.
- OpenAPI에는 HTTP 진입점과 envelope를 기록하되 이벤트 순서·재전달·stream 종료·flow control은 `api/events.md` 같은 별도 프로토콜 문서와 시험으로 관리한다.

## 12. 웹 UI를 선택 기능으로 만드는 방법

React SPA를 별도 이미지로 빌드하고 운영 gateway에서 웹과 API를 같은 origin으로 제공하는 구성을 기본안으로 둔다. UI는 생성 TypeScript client를 사용하며 DB·Kubernetes에 직접 접근하지 않는다. API가 제공하는 capability·권한·reason code로 선택지와 다음 행동을 표시한다.

업무 정책은 전부 백엔드에 둔다. 사용자/역할/예산/정책 설정을 웹에서 바꿀 수 있어도 같은 API·CLI로 동일 작업이 가능해야 한다. UI 중단·업데이트·비활성화가 실행 작업이나 worker를 중지시키지 않아야 한다.

브라우저 인증은 백엔드의 OIDC 연동과 보안 cookie/session·CSRF 보호를 기본 후보로 둔다. UI 때문에 별도 Node BFF에 권한 정책을 복제하지 않는다. CLI는 제공자 지원에 따라 device flow 또는 PKCE loopback을 사용하고 자동화 계정은 범위 제한 credential을 쓴다. 브라우저·CLI 신원은 같은 authorization 계층을 통과한다.

최초 관리자 설정도 UI 없이 가능해야 한다. 운영 배포에서 만료·1회성 bootstrap 절차로 OIDC principal을 관리자에 연결하고 감사한다. 개발 인증 우회는 격리된 로컬 profile에서만 허용하고 운영 설정으로 켤 수 없게 검증한다. CLI가 DB를 직접 수정해 권한을 우회하지 않게 한다.

## 13. Docker·Helm 설치 경험

다음은 구현할 인터페이스 예시다. 현재 저장소에 해당 Compose·chart·CLI가 존재한다는 뜻이 아니다.

```sh
# 개발: API + worker + PostgreSQL + mock 실행
docker compose up -d

# 개발: 선택형 웹 UI 포함
docker compose --profile web up -d

# 개발: 로컬 인증·관측 의존성 추가
docker compose --profile web --profile auth --profile observability up -d
```

실제 Kubernetes agent는 별도 시험 클러스터에 설치한다. Compose mock 모드를 실제 GPU 지원 검증으로 표시하지 않는다. Compose profile은 선택 서비스 활성화에 사용할 수 있다. [Docker 공식 가이드](https://docs.docker.com/compose/how-tos/profiles/)

운영 chart의 값 예시는 다음과 같다.

```yaml
web:
  enabled: false
execution:
  backend: kubernetes
agent:
  enabled: true
training:
  enabled: true
serving:
  enabled: true
auth:
  mode: oidc
database:
  mode: external
```

이는 옵션 의미를 보여주는 예시이며 완전한 설치 설정은 아니다. OIDC issuer·DB/저장소 credential 참조·TLS·network/storage/runtime 검사가 추가로 필요하다. web 활성화만으로 serving 기능이나 권한이 바뀌지 않는다. 기능 비활성화 시 기존 작업·자산의 조회/종료·지원 중단 정책도 정의한다.

### 패키징 경계

- 플랫폼 chart: API·worker·agent·선택 UI·설정·RBAC·우리 CRD. UI 비활성화 시 웹 Deployment/Service/route가 생성되지 않게 한다.
- 인프라 선행 조건: Kubernetes·GPU driver/장치 플러그인·CNI·CSI·registry·OIDC·저장소. 플랫폼 설치가 기존 클러스터 기반을 임의 변경하지 않는다.
- 검증된 연동 묶음: Kueue·Trainer·관측 도구는 버전 조합을 고정한 별도 설치 안내/옵션으로 관리한다. 전체 Kubeflow 플랫폼을 초기 필수 설치로 묶지 않는다.
- 개발용 DB·IdP는 편의 옵션, 운영 DB·백업·TLS 설정은 명시적 선택이다. 운영 HA 여부를 replica 수 하나로 보장하지 않는다.

설치 흐름은 preflight → 의존성/버전 검사 → DB migration → controller/agent 준비 → 관리자 bootstrap → CPU 기준 작업 → 실제 GPU/멀티노드 smoke test 순서다. `doctor` 명령은 DNS·storage·GPU·RBAC·runtime·시간·연결 문제를 사유별로 설명한다.

## 14. 설정·업그레이드·운영

### 설정의 원천

설치 설정은 버전 있는 Helm values/파일, 비밀은 secret 참조, 런타임 조직 정책은 DB revision으로 관리한다. 같은 quota 값을 Helm과 UI가 동시에 쓰는 구조를 피한다. 설치 설정의 기본값→파일→환경 override 우선순위를 명시하고 유효 설정을 비밀 제거 후 조회한다. 운영 정책 변경은 API·감사·버전·영향 확인을 거친다.

### 업그레이드

지원 버전표는 API·CLI·SDK·agent·CRD·DB·Kubernetes·Kueue·Trainer·driver를 포함한다. DB는 확장→구/신 코드 공존→전환→축소 순서의 migration을 우선하며, 파괴적 정리는 별도 단계로 둔다. migration은 1회 실행과 동시성 잠금을 보장한다. Helm rollback이 DB/CRD 데이터까지 되돌린다고 가정하지 않는다.

PVC·자산·원장은 기본 uninstall에서 삭제하지 않는 절차로 설계한다. 완전 삭제는 대상·영향을 드러내는 별도 명령/운영 절차다. 폐쇄망 배포에는 이미지 digest·패키지 목록·chart·검증 자료와 버전 조합을 묶는다.

### 관측과 운영 품질

API 지연·오류, 큐 backlog·최장 대기, worker lease, agent last-seen, 상태 지연, 실행 손실, 실제 자원/원장 차이, GPU/통신/저장소 건강을 workload/attempt/operation ID로 연결한다. 사용자 지표 폭주가 제어·회계 기록을 잠식하지 않게 별도 한도를 둔다. 보존·백업·복원 시험을 설치 문서의 일부로 제공한다.

## 15. 확장 전략

| 변화 | 초기 확보할 경계 | 나중에 추가할 구현·분리 조건 |
|---|---|---|
| 학습 runtime 추가 | capability, validate/submit/observe/cancel/checkpoint/resume 의미 | runtime adapter·SDK callback·호환 시험 |
| scheduler 교체 | 정책 의도·사유·실행 계약과 backend 객체 변환 분리 | Volcano/KAI/상용 adapter. 한 작업에 경쟁 controller를 겹치지 않음 |
| 멀티클러스터 | cluster ID·전역 workload ID·agent 계약·실행 소유권 | 위치 선택·데이터 이동·단절 처리·전역 예산 시험 |
| serving 다양화 | deployment/replica/endpoint와 capability | KServe/vLLM 등 검증 adapter·Multi-LoRA·분산 serving |
| 관측 부하 증가 | Reporting 모듈·분리된 저장·수집 quota | collector 독립 배포, 지속 큐의 처리량/지연 한계가 확인되면 broker 도입 |
| 업무 복잡도 증가 | 모듈 소유권·API·outbox·멱등성 | 독립 배포·장애 격리가 필요해진 모듈만 서비스 분리 |
| 조직 정책 추가 | 버전 있는 입력·결과·근거·오류 정책 | 처음에는 검증된 내부 모듈/선언형 설정. 비신뢰 plugin sandbox는 실제 필요 때 |

확장 지점은 모든 동작을 `execute(any)` 하나로 추상화하지 않는다. 일반 Job·분산 학습·운영 서비스는 다른 수명과 제어 능력을 가진다. 각 adapter에 지원 능력과 불가 사유를 선언하고 기존 요구의 의미를 낮추지 않는다.

## 16. 저장소 구조 제안

```text
gpu-platform/
  pyproject.toml          # uv workspace·공통 도구 설정
  uv.lock
  api/                    # 생성·검토된 OpenAPI snapshot·event·agent 계약
  packages/server/
    pyproject.toml
    src/gpu_platform/
      entrypoints/        # api / worker / migrate 실행 모드
      domain/             # ID·상태·업무 규칙
      application/        # use case·트랜잭션 경계
      modules/            # identity/policy/workloads/accounting/...
      adapters/           # PostgreSQL·storage·OIDC
      transport/          # FastAPI routes·명시적 Pydantic schema
  packages/agent/          # 독립 Python package·Kubernetes adapter·reconcile
  packages/client/         # 공개 API transport, 서버 import 금지
  packages/cli/            # Typer, client package 사용
  packages/training-sdk/   # 학습 callback·선택형 framework 의존성
  web/                    # React SPA
  deploy/compose/
  deploy/helm/
  db/migrations/
  tests/contract/
  tests/integration/
  tests/e2e/
  docs/adr/               # 설계 결정·대안·변경 이유
```

초기는 monorepo로 API·CLI·SDK·웹·chart의 호환 변경을 한 PR에서 검증한다. 이는 하나의 거대한 배포물이나 모든 구성요소 동시 재시작을 의미하지 않는다. 이미지/패키지는 역할별로 빌드하고 릴리스에는 호환 조합을 기록한다.

## 17. 개발 단계와 통과 조건

백엔드를 먼저 개발하되 92개 전체 구현 후 웹을 시작하지 않는다. 첫 end-to-end 경로를 얇게 완성하고 실제 GPU에서 검증한 뒤 사용성·기능 폭을 늘린다. 단계는 일정 약속이 아니라 통과 조건이다.

| 단계 | 산출물 | 통과 조건 |
|---|---|---|
| M0 계약·환경·PoC | 대표 사용자 여정, 첫 OpenAPI, 상태/소유권/시간·회계 결정표, 검증 버전 조합 | Kueue+Trainer의 2노드 실제 작업·취소를 시험하고 checkpoint/runtime 지원을 확인. 모의 결과로 대체하지 않음 |
| M1 Headless 수직 기능 | API·CLI·DB·지속 worker·agent·SDK의 최소 경로 | UI 없이 관리자 bootstrap·프로젝트·권한·작업 제출·조회·취소·사용량 확인. 반복 요청·worker 재기동·권한 거절 통과 |
| M2 멀티노드·시간·복구 | worker 준비·ETA·checkpoint·누적시간·대기 이유·회계 | 2팀 경쟁·부분 준비 실패·rank 장애·보고 누락·시간 만료·회수/재개·중앙 단절을 실제 환경에서 검증 |
| M3 운영 기본선 | 설치/doctor·OIDC·RBAC·감사·secret·backup/restore·upgrade·기본 로그/자산 | Compose mock/실제 K8s 구분, headless 재설치/복원, API/agent 버전 혼재, 한도 우회 경로·정합성 확인 |
| M4 초기 기본 serving | endpoint·인증·readiness·모델 버전·최소 용량·지표·담당자 | 학습 경쟁과 유지보수 중 합의된 서비스 품질·요청 정리. 원래 P0 serving 요구를 출시 범위에서 누락하지 않음 |
| M5 선택형 웹 UI | 제출·내 작업·로그·자원/사용량·프로젝트/권한/정책 관리 | 같은 사용자·입력의 UI/CLI 결과 일치. UI 제거·재시작 중 기존 실행과 운영 API 유지 |
| M6 후속 기능 | 예산 hard limit·Pipeline·registry·HPO·고급 공유·분산 serving 등 | 선택한 P1/P2와 EX/AR 수용 기준·개선 지표·운영비를 검증 |

M0~M1은 전체 P0 출시 완료가 아니다. 최초 운영 공개에는 기존 P0 요구·AT의 추적표를 작성해 누락 없이 통과하고 미지원 범위를 명시해야 한다. 월 예산 hard limit이 초기 필수이면 해당 기능을 M2~M3에 포함한다. UI의 와이어프레임·용어·신규 사용자 여정 검토는 M0~M2에 병행할 수 있고, 본격 구현은 안정된 핵심 API 이후 시작한다.

## 18. CI와 검증 전략

- 계약: OpenAPI lint·생성 재현·파괴적 변경 검사·지원 client 왕복 시험.
- 단위: 시간 누적·예산 예약·회계 정정·상태 전이·권한 조합처럼 오류 비용이 큰 업무 규칙.
- DB 통합: 실제 PostgreSQL에서 동시 승인·중복 이벤트·트랜잭션 rollback·migration 검증. SQLite로 동시성 의미를 대체하지 않음.
- Kubernetes 통합: 실제 API/controller 환경에서 CRD·RBAC·admission·reconcile·generation·partial failure 시험. controller 테스트 도구만으로 scheduler/runtime까지 시험했다고 주장하지 않음.
- GPU E2E: 실제 2노드 이상의 통신·준비·저장·복구·시간 만료·전체 해제·serving 경쟁. driver/runtime/storage 조합 기록.
- 패키징: `web.enabled=false` headless 설치·bootstrap·사용자/권한 설정·작업 실행과 UI on/off, upgrade·uninstall 데이터 보존.
- 장애: API/DB/worker/agent/node 중단을 구분해 시험. 단절 중 즉시 취소·즉시 회수 불가를 상태와 계약에 반영.

대표 근거는 AT-01~21·51·54·56과 RV-01~16이며, 선택 기능에 따라 전체 요구 추적표를 확장한다. 실제 성능 목표는 서버·사용자·부하 입력을 받은 뒤 고정한다.

## 19. 지금 결정한 방향과 남은 결정

### 이번 설계에서 권장하는 기본선

Headless API/CLI, 선택형 SPA, API 의미·호환 계약 우선 설계와 OpenAPI snapshot 검증, Python/FastAPI 중심 모듈형 백엔드, 별도 Python 지속 worker·cluster agent, PostgreSQL 원장/outbox, OCI 이미지, Compose 개발, Helm 운영, Kueue+Trainer 첫 PoC, Python CLI·학습 SDK다. 팀의 Python 선호는 확인된 입력이며 정확한 라이브러리 조합은 PoC에서 확정한다.

### 실제 환경 확인 뒤 확정할 항목

| 미확인 | 영향을 받는 선택 |
|---|---|
| 팀의 async·DB 트랜잭션·Kubernetes·TypeScript 경험 | Python 내부 동시성 방식·교육/검토 범위·웹 개발 분담 |
| GPU·노드·통신·공유 저장소 | runtime·topology·checkpoint·배치 한계 |
| 사용자 신뢰 수준·기존 SSH/root 접근 | 격리·runtime·노드/클러스터 분리·이관 절차 |
| 기존 OIDC·registry·DB·관측·폐쇄망 | 설치 의존성과 재사용 범위 |
| 서비스 품질·복구 목표·운영 인력 | HA·백업·당직·제품/관리형 서비스 사용 |
| 초기 예산 hard limit·예약·serving 모델 크기 | MVP 단계·grant·원장·분산 serving 범위 |

이 문서는 기본 아키텍처 방향을 제시한다. 다음 설계 산출물은 OpenAPI 초기 계약, 데이터/상태 모델, 시간·예산·회수 결정표, 로컬 Execution/agent 계약, 검증 버전표와 M0 PoC 계획이다. 이후 M1 코드 골격과 첫 CLI end-to-end를 구현한다.

## 20. 참고와 주장 범위

2026-09-16 공식 자료를 확인했다. 라이브 문서는 변경될 수 있으며 실제 설치 버전의 기능·호환·성능 검증은 수행하지 않았다.

- [Docker Compose profiles](https://docs.docker.com/compose/how-tos/profiles/): 선택형 개발 서비스 활성화.
- [Helm chart dependencies](https://docs.helm.sh/docs/v3/chart_best_practices/dependencies/): chart 의존성 조건 개념. 플랫폼 자체의 UI 리소스도 동일한 활성화 조건으로 렌더링해야 함.
- [Kubernetes containers](https://kubernetes.io/docs/concepts/containers/): 컨테이너 이미지와 CRI runtime.
- [OpenAPI 명세](https://spec.openapis.org/oas/v3.1.0.html), [FastAPI 기능](https://fastapi.tiangolo.com/features/): HTTP 계약과 schema 생성. 실제 생성기 호환성은 PoC 대상.
- [Kubernetes client 목록](https://kubernetes.io/docs/reference/using-api/client-libraries/), [공식 Python client](https://github.com/kubernetes-client/python): Python 연동과 버전 호환표.
- [FastAPI async](https://fastapi.tiangolo.com/async/), [BackgroundTasks](https://fastapi.tiangolo.com/tutorial/background-tasks/), [SQLAlchemy session](https://docs.sqlalchemy.org/en/20/orm/session_basics.html): 비동기·백그라운드·transaction session의 실행 경계.
- [Alembic](https://alembic.sqlalchemy.org/en/latest/), [Typer](https://typer.tiangolo.com/), [uv tools](https://docs.astral.sh/uv/guides/tools/): migration·Python CLI·격리 설치 후보.
- [Kueue overview](https://kueue.sigs.k8s.io/docs/overview/), [TrainJob 연동](https://kueue.sigs.k8s.io/docs/tasks/run/trainjobs/), [Trainer overview](https://www.kubeflow.org/docs/components/trainer/overview/): 배치·학습 controller의 역할 구분.
- [Kubebuilder controller](https://book.kubebuilder.io/cronjob-tutorial/controller-implementation.html): 실제 상태와 원하는 상태를 반복 비교하는 controller 구현 개념.
- [PostgreSQL SELECT](https://www.postgresql.org/docs/current/sql-select.html): 큐 소비와 row locking의 한계.

모듈 구성·언어 추천·단계·로컬 grant·CRD·권한·회계 규칙은 우리 제품을 위한 설계 제안이며 위 도구의 기본 제공 기능 전체를 설명한 것이 아니다.
