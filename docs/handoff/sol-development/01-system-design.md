# 01 — 전체 시스템 설계와 실제 실행 흐름

[인계 시작점](README.md). 기준 `bae0e6a` / schema053. 이 문서의 “현재”는 코드와 증거에 근거한다.
앞으로 추가할 설계는 [04](04-remaining-work.md)에 분리했다.

## 1. 제품 경계

제품은 공용 GPU 자원을 사용자·팀·프로젝트별로 제한하고, 사용자 프로그램을 승인된 클러스터에서
실행하며, 실행·접근·사용량·진척·내부 예산을 API/CLI로 관리하는 제어 계층이다.
개발 호스트에서 사용자 학습을 실행하는 제품이 아니다. 클러스터 관리자 kubeconfig를 사용자에게
복사하는 제품도 아니다. 사용자는 제한된 플랫폼 API와 필요한 단기 gateway 자격을 받는다.

대규모 Kubernetes/Volcano/LWS·학습 엔진·추론 엔진을 Python으로 다시 구현하지 않는다.
Python은 정책, 수명 조정, 증거 수집/검증, 원장, API와 운영 자동화를 담당한다.
사용자의 PyTorch/torchrun 또는 추론 프로그램이 실제 모델 계산을 담당한다.

## 2. 배치 그림

```mermaid
flowchart LR
    U[사용자 또는 운영자] --> CLI[gpuctl / Python Client]
    CLI --> API[FastAPI API]
    API --> DB[(PostgreSQL control schema)]
    DB <--> W[중앙 Worker / user-serving-worker]
    W --> A[학습 및 CPU Agent]
    A --> K[Kubernetes API]
    W --> L[사용자 LWS Runtime]
    L --> K
    K --> V[Volcano Queue / PodGroup]
    K --> LS[LWS controller]
    V --> P[실행 노드의 사용자 Pod]
    LS --> P
    API --> GW[인증된 JSON 추론 gateway]
    GW --> P
    P --> SDK[선택적 학습 SDK / report collector]
    SDK --> API
    OBS[독립 node/device 관측 및 journal] --> EV[증거 검증 / 원장]
    EV --> DB
```

관측→원장 화살표는 자동으로 모든 source가 청구할 수 있다는 뜻이 아니다. 실제 권한·capability·
출처 신뢰와 해당 프로토콜 검증을 통과한 경로만 쓴다. 사용자 LWS의 독립 live source 연결은 미완료다.

## 3. 7개 Python 패키지

| 패키지 / import | 책임 | 경계 |
| --- | --- | --- |
| contracts / `gpu_platform_contracts` | 공용 입력·정책·binding·planning DTO와 순수 검증 | Pydantic/stdlib 중심, DB/Kubernetes I/O 없음 |
| evidence / `gpu_platform_evidence` | canonical JSON·hash·서명·allocation lifecycle·NRI/장치 wire 계약 | 검증 규칙과 증거 표현. 키가 맞는 것과 물리 사실이 참인 것은 다름 |
| server / `gpu_platform` | API·application·domain·PostgreSQL repository·worker·서버측 runtime/gateway | 공유 상태의 권위. GPU 계산은 실행하지 않음 |
| agent / `gpu_platform_agent` | 실제 workload compiler/runtime·노드 수집기·로컬 journal·report relay | 장기 I/O는 중앙 transaction 밖에서 수행, 권한 있는 scope만 처리 |
| client / `gpu_platform_client` | HTTP API 호출과 공용 계약 | server/agent/DB를 import하지 않는 독립 라이브러리 |
| cli / `gpu_platform_cli` | `gpuctl` 명령·파일 입력/출력·Client 조합 | 별도 숨은 정책/회계 계산을 만들지 않음 |
| training-sdk / `gpu_platform_sdk` | 사용자 학습 보고·checkpoint producer | 기본 runtime 의존성 없음, 사용자 프레임워크와 결합 최소화 |

Python 범위는 현재 `>=3.12,<3.13`, workspace는 uv, lock은 `uv.lock`이다.
서버는 FastAPI·psycopg pool/PostgreSQL을 사용한다. package version `0.1.0`과 개발 이력 v0.93은 다른 값이다.
Go 소스는 NRI/checkpoint의 독립 검증 oracle이며 제품 제어 계층을 Go로 이전한 것이 아니다.

## 4. 서버 내부 구조

| 경로 | 역할 | 변경 시 기준 |
| --- | --- | --- |
| `transport/` | HTTP 경로·Header/JSON validation·DTO·status/ETag | 업무 로직을 handler에 복제하지 않음 |
| `application/` | 인증/인가·명령 수명·transaction·repository와 외부 port 조합 | 여러 모듈의 원자 변경은 여기서 조정 |
| `domain/` | 정책/상태/시간/금액·서명 증거의 순수 규칙 | FastAPI·psycopg·runtime I/O 도입 금지 |
| `modules/*/ports.py` | 모듈별 저장·외부 접근 port | 새 기능에 기존 경계가 있으면 재사용 |
| `adapters/postgres/` | SQL·lock·불변 history·schema migration | 쓰기 소유권/순서·명시 commit 보존 |
| 기타 `adapters/` | Kubernetes, OIDC, TLS, engine, signer, 파일 catalog | 고정된 승인 대상, 제한된 I/O, 현재 신원 검증 |
| `entrypoints/` | 프로세스 설정·composition root·CLI main | 테스트 fixture와 운영 provisioning을 분리 |

현재 구현은 Python 모듈형 서버다. 구현량이 많다는 이유만으로 microservice·Redis·Kafka·새 task queue를
도입하지 않는다. 기존 DB outbox와 journal이 중복 제어·복구의 중심이다. 새로운 adapter는 가능한 한
공통 `reserve_resources`, `Accounting.record`, `CreditExecution.sync`를 재사용한다.

## 5. 사용자 CPU/학습 실행 흐름

1. 사용자가 `WorkloadSpec`을 제출한다. image digest·argv·environment·자원·시간·참조·network/report/checkpoint
   profile을 표현한다. 명세는 immutable revision/hash로 보존하고 비공개 argv/environment를 일반 조회/감사에 노출하지 않는다.
2. 정책 평가와 preflight는 현재 권한·정책·허용 이미지/참조·quota/Credit 견적을 보여 준다.
   preflight가 성공해도 예약이나 실행 권한이 생성되는 것은 아니다.
3. 사용자 start가 현재 owner 권한·정책·agent route·자원·시간·Credit을 다시 확인한다.
   명시적으로 승인된 적합 agent 후보가 하나여야 한다. 후보 없음/중복/만료·config drift는 거절한다.
4. 예약만 있던 경우 미전송임을 증명하고 해제한 뒤, 실행용 workload/attempt·quota/Credit hold·grant·명령을 원자 생성한다.
   일반 user submission과 회계용 workload는 같은 ID가 아니다.
5. 중앙 Worker는 `RoutedRuntime`을 통해 agent 명령을 내구 enqueue한다. agent의 command/observation sequence와
   로컬 journal이 응답 유실·재전송을 처리한다. 중앙 DB transaction을 열어 둔 채 노드 실행 완료를 기다리지 않는다.
6. 사용자 학습 adapter는 두 rank의 실행 객체·Volcano 배치·suspended 생성 barrier와 활성화·종료를 관리한다.
   양 rank가 준비되지 않은 상태에서 한쪽만 무제한 실행하지 않는다. 명령/UID/config/attempt 신원을 고정한다.
7. 학습 SDK 보고는 진척/ETA/checkpoint를 갱신한다. 보고는 allocation interval·Credit·실행 기한을 변경하지 않는다.
8. 승인된 전체 rank 반환 증거를 받아 원장·Credit·quota·attempt 결과를 갱신한다. 한 rank 결과만으로 전체 성공/반환을 만들지 않는다.
9. 명시적 checkpoint restore는 원본을 되살리는 대신 새 자식 submission/attempt를 만든다. 현재 권한·자원·Credit을 재검사하며
   원본에서 소비한 시간을 반영한 남은 예산을 사용한다.

현재 user training capability는 두 노드, 최대60초 등의 제한을 명시한다. 실제 GPU 수용은 이보다 넓은
운영 규모를 의미하지 않는다. 세부 상한은 `contracts/user_training.py`와 검증된 route를 함께 읽는다.

## 6. 사용자 LWS 추론 흐름

```mermaid
sequenceDiagram
    participant User as 사용자 CLI/API
    participant API as 플랫폼 API
    participant DB as PostgreSQL
    participant Op as 운영자/Catalog
    participant W as user-serving-worker
    participant K as Kubernetes/LWS
    User->>API: 사용자 draft 생성 / reserve
    API->>DB: 명세·계획·예약·Credit hold
    Op->>API: placement 등록 / prepare
    API->>Op: 현재 참조·transport·정책 대조
    API->>DB: 불변 binding·manifest·group·Create 의도
    Op->>API: route 승인
    User->>API: start
    API->>DB: 사용자 시작 의향
    W->>DB: Create를 Issued로 내구화
    W->>K: 승인된 LWS를 한 번 생성
    W->>DB: UID·결과·health graph
    Op->>API: 현재 양 rank witness 기반 backend 등록
    User->>API: 임의 JSON invoke
    API->>DB: Issued invocation + slot commit
    API->>K: 고정 HTTPS leader에 한 번 호출
    API->>DB: 현재 권한/신원 재확인 후 결과 보존 또는 Withheld
    User->>API: drain 또는 stop
    W->>K: 소유 UID 조건으로 삭제
    W->>DB: ApiAbsent / hold Unknown
    Note over API,DB: 별도 독립 사용량·반환 증거와 검토 후만 Settled
```

placement는 어디에/어떤 정책으로 준비할지, route는 이 그룹을 어떤 승인 transport로 실행할지,
backend는 현재 어떤 leader/rank 신원으로 호출할지를 표현한다. 하나가 존재한다고 나머지 권한이 생기지 않는다.
운영자 route 승인과 사용자 start는 분리되어 있다.

현재 사용자 LWS는 두 노드·노드당 한 프로세스·60~870초, 단일 replica group을 지원한다.
`UserServingDraft`와 `ServingOptions`를 통과한 임의 프로그램을 실행한다. 현재 gateway는 bounded JSON
요청/응답이며 무제한 streaming·임의 URL proxy·OpenAI API 완전 호환 endpoint를 보장하는 계약이 아니다.

## 7. 호출·정상 중지·장애

- 호출 key는 현재 사용자/범위와 묶인다. Issued와 slot을 먼저 commit하고 외부 호출을 한 번 한다.
- 응답 유실은 Unknown이다. 같은 key를 다시 보내도 외부 엔진을 다시 호출하지 않는다.
- 호출 중 권한 철회·stop·backend/Pod 신원 변경은 결과를 Withheld로 숨긴다.
- Unknown/Withheld slot을 timeout만으로 지우지 않는다. 독립 호출 종료 증거는 자원 전체 반환 증거와 별개다.
- drain은 0..30초, 기존 그룹 deadline 안에서만 허용하며 불변이다. 새 호출을 막고 기존 발행 호출만 조건부 완료시킨다.
- 권한 철회·기한·명시 stop은 drain보다 우선한다. slot이 unresolved면 drain deadline까지만 기다린다.
- health는 현재 의존 객체와 rank graph를 제한된 주기로 재검사한다. Ready 이후 소실/교체/회귀는 stop한다.
- v0.93은 health의 구조 검증된 UID graph도 정산 journal에 기록한다. 다른 Pod 세대가 관측되면 기존 2-Pod 정산은 차단된다.
- API404는 물리 반환이 아니다. 노드 단절이나 controller의 Pod 재생성을 중앙 Delete 성공만으로 부정할 수 없다.

## 8. 관측/증거 계층의 역할

세 층을 섞지 않는다.

| 층 | 자료 | 할 수 있는 주장 |
| --- | --- | --- |
| 실행 객체/health | Kubernetes UID·owner graph·Ready·현재 참조 | 현재 객체 신원/일부 구조적 상태 |
| 관측 원본 | CRI·PodResources·checkpoint·NRI callback·raw journal/서명·ACK | 해당 source가 특정 시점/순서에 관측한 사실 |
| 정산 authority | 검증된 allocation 경계·전체 반환·재실행 차단·독립 승인 | 해당 계약 범위의 사용 구간/예약 반환 |

CRI 종료 시각과 GPU 할당 종료 시각을 동일시하지 않는다. PodResources는 현재 snapshot이며 누락된
시작/종료 시각을 만들 수 없다. NRI Synchronize는 단절 중 모든 이벤트 재생이 아니다.
`allocation_lifecycle.py`의 live NRI profile은 runtime observation만 허용한다. authority/fence/witness는
fixture profile이 존재할 뿐 live 수용이 완료된 것이 아니다. 이것이 다음 P1의 가장 큰 설계 공백이다.

## 9. 확장 방향과 먼저 하지 않을 일

- 자원/엔진 확대: 검증된 capability와 adapter를 추가하고 공통 admission·원장은 재사용한다.
- controller/engine registry: 불변 승인 세대와 현재 신원/설정 digest를 저장한다. 사용자에게 transport URL/관리 자격을 맡기지 않는다.
- 성능: worker의 bounded keyset scan·짧은 DB transaction·한정된 외부 I/O·테이블 index/보존을 먼저 점검한다.
- 수평 확장: DB claim/CAS만 보고 HA 완료로 판단하지 않는다. 중복 worker·leader 교체·backup/restore·외부 epoch를 시험한다.
- 사용자 프로그램: 모델/argv를 고정 예제로 제한하지 않는다. 검증하지 않은 custom PodSpec/privileged patch는 허용하지 않는다.
- 새로운 queue/broker·DRA 전환·kubelet fork·전역 NRI required plugin은 이번 첫 배포판의 기본 해법으로 확정되지 않았다.

전체 목표는 [pilot release plan](../../design/pilot-release-plan.md), 실제 착수 단위는 [04](04-remaining-work.md)다.
