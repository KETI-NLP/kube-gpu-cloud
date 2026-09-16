# 개발해야 할 항목과 단계별 완료 기준

작성일: 2026-09-16  
버전: 개발 인계 초안 1.0  
상태: 작업 분해 제안. 코드·테스트·클러스터 설치는 미구현·미검증. 일정과 담당자는 아직 배정하지 않았다.

## 1. 목적과 문서 우선순위

다른 개발 노드에서 상세 설계와 구현을 이어가기 위한 작업 목록이다. [05 통합 요구사항](05-integrated-requirements.md)이 제품 요구와 수용 조건, [06 범위 검토](06-requirements-completeness-review.md)가 미확인 경계, [07 설계 초안 0.2](07-architecture-and-development-plan.md)가 Python 중심 구조를 정의한다. 이 문서는 이를 구현 단위로 나눈다. [09 인계 절차](09-node-handoff-and-prompts.md)에 시작 프롬프트, [10 기능 대응표](10-requirements-implementation-map.md)에 FR 92개 전체의 주관 작업이 있다.

충돌 시 사용자 최신 지시를 먼저 반영하고, 요구 변경인지 구현 방식 변경인지 기록한다. WP는 새 기능 요구 ID가 아니다. 기존 FR/NFR/AT/EX/AR/RV를 삭제하거나 P0를 자동 하향하지 않는다. 모든 WP의 현재 상태는 **미착수**다.

## 2. 유지할 제품 방향

- 보유 서버의 사용자·팀·프로젝트별 권한, 노드 접근, quota, 사용시간, 진행·ETA 보고를 관리한다.
- 실제 2노드 이상 학습은 필수다. 멀티클러스터 지원과 구분한다.
- API·CLI만으로 설치·초기화·권한·정책·작업·진단을 운영한다. 웹 UI는 선택형이며 같은 API를 사용한다.
- 팀은 Python을 선호한다. Python API·worker·agent·CLI·SDK, 선택형 TypeScript 웹을 기본안으로 한다.
- FastAPI·PostgreSQL·SQLAlchemy·Alembic·Typer는 제안 스택이다. 버전과 세부 실행 방식은 대상 환경에서 검증한다.
- API와 지속 worker를 별도 프로세스로 실행하고 클러스터마다 agent를 둔다. 학습은 별도 Kubernetes workload에서 실행한다.
- Docker/OCI·Compose는 개발과 패키징, Kubernetes·Helm은 실제 실행과 운영에 사용한다.
- Kueue+Kubeflow Trainer를 첫 PoC 대상으로 삼되 호환성 확인 전 확정하지 않는다.
- ETA는 잠정적으로 학습 진행·예상 잔여시간 callback을 뜻한다. 보고 강제 정책과 실제 실행시간 상한을 분리한다.

## 3. 자체 개발과 기존 시스템 연동의 경계

| 구분 | 대상 | 필요한 작업 |
|---|---|---|
| 자체 개발 | 사용자 제품 API·정책·작업 상태·사용량 원장·사유 설명 | 일관된 업무 규칙과 권한·상태 모델 구현 |
| 자체 개발 | CLI·SDK·선택 UI·agent·doctor | 기존 실행 엔진을 사용자가 일관되게 이용하도록 연결 |
| 연동·구성 | Kubernetes·Kueue·Trainer·선택 serving runtime | 지원 버전 고정, adapter, admission/RBAC, 실제 장애 시험 |
| 재사용 우선 | OIDC·DB·registry·공유/객체 저장소·관측 도구 | 기존 설치 확인, 연동·권한·백업·수명 관리 |
| 인프라 작업 | GPU driver/device plugin·CNI·CSI·RDMA·DNS/TLS | 설치 소유자와 변경 범위 결정. 제품 chart에 무조건 포함하지 않음 |
| 후속 필요 시 | 전용 scheduler·새 controller framework·다른 언어 agent | 요구와 측정된 한계를 근거로 별도 결정 |

기존 도구 설치만으로 제품 요구가 충족됐다고 판정하지 않는다. 예를 들어 Kueue quota와 플랫폼 개인·프로젝트 누적 예산은 서로 다른 책임이다.

## 4. M0에서 먼저 만들 설계 산출물

대상 저장소에 다음 파일을 생성하거나 기존 동등 문서를 갱신한다. 경로는 제안이며 해당 저장소 규칙을 따른다.

| 파일 | 필수 내용 | 완료 기준 |
|---|---|---|
| `docs/design/environment.md` | 개발 호스트·실행 클러스터·GPU·통신·스토리지·권한·기존 자산 | 관측값/사용자 제공/가정/미확인, 확인 시각·방법 구분 |
| `docs/design/scope.md` | 첫 수직 기능·운영 출시·후속 기능의 경계 | 초기 작업 유형, 지원 조합, 명시적 제외, P0 처리 계획 |
| `docs/adr/` | 기술 선택·대안·이유·되돌릴 조건 | 큐, DB, 실행 adapter, 인증, Python 동시성, 설치 소유권 결정 |
| `docs/design/domain-and-state.md` | 엔터티·상태 전이·소유권·명령·사건 | 취소/부분 실패/중복/역순/단절/재시도/정산 규칙 |
| `docs/design/api-contract.md` | 사용자·agent·학습 보고 API | 입력·출력·권한·오류·멱등성·version·pagination·stream 재연결 |
| `docs/design/policy-and-accounting.md` | quota·시간·예산·회수·사용량 결정표 | 승인 예약, 실제 할당/해제, 불확실 상태, 동시 승인 규칙 |
| `docs/design/execution-contract.md` | agent command·grant·Execution·runtime 객체 | attempt/generation/fencing·UID·로컬 제한·지원 capability 정의 |
| `docs/design/compatibility.md` | Python·Kubernetes·GPU·Kueue·Trainer·SDK 조합 | 제안/확인/실제 검증 구분, 검증할 최소 조합 |
| `docs/design/traceability.md` | FR/NFR/AT와 EX/AR/RV의 구현·시험 연결 | 전체 ID 검토, 미채택·후속·미확인에 이유와 담당 단계 |
| `docs/design/implementation-plan.md` | 작은 구현 티켓·의존성·완료 기준 | 다음 티켓을 바로 수행할 수 있을 정도로 구체화 |
| `docs/design/status.md` | 진행·증거·미결정·다음 작업 | 다음 세션에서 중복 탐색 없이 재개 가능 |

초기 주요 엔터티 후보는 User/Team/Project/RoleBinding, Cluster/NodePool/ResourceFlavor, PolicyRevision/Quota, Workload/Attempt/Operation/ExecutionGrant, ProgressReport/Checkpoint/Artifact, UsageInterval/LedgerEntry, ServingDeployment/Endpoint, AuditEvent다. 최종 schema는 수명·소유권·유일성·삭제 정책을 검토한 뒤 작성한다.

## 5. 개발 작업 묶음

단계는 최초 착수부터 완성까지 걸칠 수 있다. 아래 완료 기준은 대표 기준이며 05의 세부 수용 조건 전체를 대체하지 않는다. 의존성은 공통 기반 외 주된 선행 항목을 표시한다.

| ID | 개발 항목·산출물 | 주요 선행 | 단계 | 대표 완료 기준 |
|---|---|---|---|---|
| WP-00 | 환경 조사·범위·ADR·상태/API/정책 설계·실제 멀티노드 PoC 계획 | 없음 | M0 | 필수 결정과 미확인 구분. 허가된 환경에서 실제 PoC 증거 확보 또는 미검증 명시 |
| WP-01 | Python monorepo·독립 package·lock·lint/typecheck/test·개발 이미지 | WP-00 | M1 | 재현 설치, CLI/SDK 의존성 분리, secret 없는 설정 예제 |
| WP-02 | 도메인 모델·DB migration·FastAPI 계약·에러·operation·동시 수정 | WP-00,01 | M1 | OpenAPI snapshot·권한 schema·Idempotency-Key·충돌·migration 검증 |
| WP-03 | OIDC·사용자/팀/프로젝트·RBAC·초기 관리자·실행 신원 | WP-02 | M1~M3 | 타 팀 조회/변경 거절, 계정 비활성·만료·권한 회수·bootstrap 재사용 거절 |
| WP-04 | 정책 engine·계층 quota·node pool 권한·승인 검사·우회 방지 | WP-02,03,05 | M1~M3 | 동시 제출에도 상한 유지, 직접/자식 객체 경로 동일 통제, 명확한 거절 사유 |
| WP-05 | 클러스터·GPU·node pool 인벤토리·건강·유지보수 경로 | WP-02,07 | M1~M3 | 관측 시각·미확인 상태 표시, 비정상 노드 신규 배치 차단·검사 후 복귀 |
| WP-06 | DB operation/outbox·worker lease·retry·fencing·정합화 | WP-02 | M1~M2 | DB 기록 직후/외부 효과 직후 중단해도 중복 실행·명령 유실·이중 정산 방지 |
| WP-07 | Python agent·등록/신원·command pull·상태 보고·로컬 Execution | WP-02,06 | M1~M3 | 재시작·watch 누락·중복 명령 복구. 중앙 단절 시 기존 제한 유지 |
| WP-08 | 학습 adapter·Kueue/Trainer 연동·준비·topology·통신 진단 | WP-04,07 | M0 PoC, M1~M2 | 실제 2노드 학습, 일부 worker 준비 실패, 전체 취소·해제 시험 |
| WP-09 | 진행/ETA SDK·신원 검증·heartbeat·순서·유예·회수 정책 | WP-02,07,08 | M1~M2 | 무보고/타 attempt/중복/역순 처리, 예측 불가 표시, 진행과 생존 구분 |
| WP-10 | checkpoint·협조적 회수·전체 중단·재개·재시도 분류 | WP-08,09,12 | M2 | 완전 저장 지점만 복원, 부분 worker 장애 정리, 반복 회수 제한 |
| WP-11 | 최대시간·할당/해제 interval·사용량 원장·집계 | WP-04,06,07 | M1~M3 | 재시도 후 누적시간 유지, 실제 반환 확인, 중복 이벤트·단절 시 회계 정합성 |
| WP-12 | 환경/자원 template·데이터/secret 참조·artifact·재현 기록·기본 캐시 | WP-02,03 | M1~M3 | 권한 내 자산 사용, digest/버전 기록, 불완전 결과 비공개, 기본 복제 |
| WP-13 | 상태 timeline·사유 코드·로그/지표·감사·알림·구독 | WP-02,03,06,07 | M1~M3 | rank별 진단·접근 제어·알림 중복 억제, 지표 폭주 중 필수 기록 보존 |
| WP-14 | 기본 serving adapter·endpoint·모델 버전·인증·readiness·용량 보호 | WP-03,04,07,12,13 | M4 | 학습 경쟁 시 최소 용량·합의된 지연 목표 보호, 준비 전 트래픽 차단 |
| WP-15 | Python client·Typer CLI·doctor·사용 예제 | WP-02 및 해당 API | M1~M4 | UI 없이 bootstrap·권한·설정·제출·조회·로그·취소·usage·serving 관리 |
| WP-16 | Compose·Helm·설정/secret·preflight·backup/restore·upgrade | WP-01,02,07 | M1~M3 | headless 설치·복구, 지원 버전 혼재, UI off, uninstall 데이터 보존 |
| WP-17 | 선택형 웹 UI·사용자/관리자 화면·접근성·오류 안내 | WP-02,15 및 해당 API | M0 UX, M5 구현 | 동일 입력의 CLI/API/UI 결과 일치, UI 제거 중 backend·작업 유지 |
| WP-18 | 요구 추적·보안/장애/부하/실제 GPU E2E·출시 문서 | WP-00부터 전 항목 | M0~M5 | 채택 P0 전체 시험 증거, 지원/미지원 조합·복구 절차·미해결 위험 명시 |
| WP-19 | 후속 확장: 예산·예약·HPO·Pipeline·공유 GPU·멀티클러스터 등 | 핵심 계약 및 개별 기능 | M6 또는 필수 수요 시 앞당김 | 채택 근거·주관 module·기존 계약 영향·실제 수용 시험 연결 |

WP-05의 실제 관측은 WP-07을 사용하지만 WP-07 자체는 인벤토리·정책의 완성을 기다리지 않는다. WP-02의 최소 cluster identity/Execution 계약으로 시작한다. WP-08의 M0 PoC는 제품 구현 의존성이 아니라 선택 실행 엔진 검증이며, 정식 adapter의 완료와 구분한다.

## 6. 첫 구현 티켓 제안

각 티켓은 작은 PR 단위로 다시 나눌 수 있다. 다음 목록은 M1의 시작 경로이며 모든 요구 구현을 뜻하지 않는다.

| 티켓 | 내용 | 검증 |
|---|---|---|
| T-01 | package/entrypoint·lock·CI·PostgreSQL 개발 환경 | 깨끗한 환경 설치·import·형식·타입 검사 |
| T-02 | Project·Workload·Attempt·Operation·Outbox migration | 실제 DB migration·제약·transaction rollback |
| T-03 | 최소 개발 신원·프로젝트 역할·권한 검사 | 타 프로젝트 접근 거절. 개발 신원은 운영 설정에서 활성화 불가 |
| T-04 | 작업 생성·조회·취소 API와 OpenAPI·client | 같은 key/같은 요청 재호출 일치, 같은 key/다른 요청 충돌 |
| T-05 | worker claim/lease·재시도·원하는 상태 저장 | claim 후 crash·lease 만료·중복 전달 시험 |
| T-06 | fake runtime과 headless CLI 첫 경로 | 제출→상태→취소. 출력에 모의 실행임을 표시 |
| T-07 | 실제 agent 등록·Execution·기본 workload adapter | 객체 UID·소유권·generation·중복 생성·watch 재연결 |
| T-08 | 실제 CPU Kubernetes 경로 | 생성·완료·취소·API/worker 재시작 후 복구 |
| T-09 | quota·node pool·최대시간·사용량 최소 경로 | 동시 승인 경쟁·초과 거절·재시도 누적·반환 확인 |
| T-10 | 실제 GPU 2노드 학습 및 준비/통신 진단 | 실제 collective/학습·rank별 상태·한 rank 실패·전체 종료 |
| T-11 | SDK 보고·ETA·checkpoint·재개 | 유예/누락/역순·저장 중 실패·완전 checkpoint 재개 |
| T-12 | headless 설치·doctor·첫 사용자 예제·증거 정리 | 재현 명령과 결과, 미검증 목록, 다음 단계 결정 |

테스트 없이 SDK 함수를 호출했다는 이유만으로 checkpoint 복구를 보장하지 않는다. 실제 지원 framework/runtime에 대해 optimizer·진행 상태·rank 및 저장 형식을 검증한다. T-03은 T-09의 실제 공유 자원 시험 전에 적절한 신원/RBAC로 보강하고, 개발용 인증으로 운영 공개하지 않는다.

## 7. 완료 판정과 출시 경계

### 개별 티켓 완료

- 연결 요구, API·상태·DB 변경, 정상·권한 거절·실패/재시도 동작을 명시했다.
- 적절한 단위/통합/계약 시험을 통과하고 실행 명령·환경·결과를 남겼다.
- schema·설정·운영 방법·호환 영향과 문서를 함께 갱신했다.
- 모의 통과와 실제 CPU/GPU 검증을 구분했다. 실행하지 못한 시험을 통과로 기록하지 않는다.

### 운영 출시 완료

M1 데모 성공으로 전체 P0가 완료되지 않는다. 기본 serving(FR-49·50), 기본 UI(FR-34·55), 인증·권한·정책, 로그·알림, 기본 자산·복제·캐시, 유지보수·백업·복구 등 **기존 P0와 혼합 우선순위의 P0 부분**을 모두 추적한다. 웹 UI는 설치 시 선택 가능하되 요구된 기본 UI 기능의 개발 자체를 자동 삭제하지 않는다. 특정 설치의 headless 운영과 제품 전체 출시 범위를 구분한다.

NFR-01~18, AT-01~56은 각각 검토해야 한다. AT에는 P1/P2 검증도 포함되므로 초기 전체 실행을 무조건 요구하지 않고 관련 요구의 채택 단계와 연결한다. 선택된 초기 범위의 AT와 EX 보강 조건은 빠짐없이 검증한다. AR-01~24와 RV-01~16은 결정/시험 항목으로 연결하고 미확인 조건을 남긴다.

## 8. 첫 노드에서 바로 확정할 것

개발 노드가 실제 GPU 실행 노드일 필요는 없다. 개발 저장소·도구를 둘 호스트, Kubernetes 제어 대상, GPU 작업 노드, DB/스토리지 위치를 구분한다. GPU 실험은 승인된 시험 namespace·자원·시간 범위에서 수행한다. 기존 운영 클러스터 변경은 이 문서 전달만으로 허가된 것으로 해석하지 않는다.

첫 세션은 환경 조사와 상세 설계부터 진행한다. 실제 시험 환경이 없으면 코드·계약·모의/CPU 검증을 진행할 수 있지만 멀티노드 GPU 지원은 미검증으로 유지한다. 코드 작업 가능성과 운영 배포 가능성을 분리한다.

미정 항목은 서버 규모·네트워크·스토리지·사용자/동시 작업 수·ETA 의미·회수 정책·예산 hard limit·serving 모델·OIDC·외부망·운영 변경 범위다. 임의 수치나 호스트명을 문서에 확정하지 않는다.

## 9. 다음 세션으로 남길 기록

`docs/design/status.md`에 현재 commit/branch(존재 시), 환경 조사 결과, 결정과 가정, 완료 티켓, 시험 증거, 미검증/막힌 항목, 다음 3개 작업을 기록한다. 토큰·private key·kubeconfig 원문·사용자 데이터는 기록하지 않는다. 패키지/컨테이너/Helm artifact의 버전과 실행 모드는 명시한다.

이 인계에서 생성된 것은 문서이며 코드 저장소·실행 인프라가 아니다. 다음 환경에서 최신 공식 문서와 설치된 버전을 재확인하고 첫 구현 범위를 구체화한다.
