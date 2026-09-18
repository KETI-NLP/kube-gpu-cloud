# 범위와 설계 기준

2026-09-16 / 상세 설계 v0.2. 이 문서군은 구현 계약의 제안이며 설치·동작·성능 인증이 아니다.

사용자 확정 방향: Python 선호, 모든 핵심 운영은 API/CLI로 가능, 선택 웹 UI, 개인/팀/프로젝트 권한·quota·시간·ETA, 실제 멀티노드 학습과 추론. 사용자가 test_cluster.yaml/local을 향후 개발 대상으로 확정했다. 이번 범위는 실제 대상에 맞춘 상세 설계 보완과 검토다. 사용자 문서 검토 후 구현하며 운영 변경은 해당 단계의 구체 변경안으로 관리한다.

## 권장 구조와 책임

```mermaid
flowchart LR
  C[Python CLI / client] --> A[FastAPI]
  U[선택 React UI] --> A
  A --> D[(PostgreSQL)]
  W[지속 Python worker] --> D
  G[Python cluster agent] -->|pull / report| A
  G --> E[로컬 Execution / admission 검사]
  E --> K[Kueue + Trainer 후보]
  E --> S[Serving adapter]
  K --> P[실제 학습 worker들]
  S --> R[Replica group / gateway]
  P --> O[(checkpoint / artifact)]
```

API는 인증·의도 접수, worker는 지속 orchestration·정합화·원장, agent는 로컬 실행·관측·제한을 맡는다. 중앙에 원격 kubeconfig를 모으지 않는다. PostgreSQL이 정책·의도·회계를 소유하고 Kubernetes는 실제 실행 객체, 저장소는 결과 bytes, 관측 backend는 로그/고빈도 metrics를 소유한다. 모듈형 monorepo에서 시작하되 API/worker/agent/CLI/SDK 의존성과 프로세스는 분리한다.

## 단계와 완료 경계

| 단계 | 범위 | 통과 조건 |
|---|---|---|
| M0-D (현재 v0.2 검토) | 환경·배치·ADR·API/데이터/정책/transaction·추적·티켓·PoC | 자체 검토·문서 검사 완료, 사용자 검토 후 구현. 실제 PoC 미수행 |
| M0-V (후속) | 엔진 호환과 최소 실제 2노드 PoC | 고정 버전·collective·학습·취소/반환 증거. M0-D로 대체 불가 |
| M1 | headless 첫 수직 기능 | 신원/프로젝트→제출→조회→취소→반환→기본 usage. fake/CPU/GPU 증거 구분 |
| M2 | 실제 멀티노드·ETA·checkpoint·시간·부분 장애 | 전체 rank와 누적시간·소유권·정산 보존 |
| M3 | 운영 기본선 | OIDC·우회 방지·정책·관측·알림·자산·복제·캐시·backup/restore·upgrade |
| M4 | 실제 기본 serving | 인증 endpoint·불변 모델·readiness·최소 용량·학습 경쟁 SLO |
| M5 | 선택형 기본 웹 UI | FR-34/55 등 P0 UI, API/CLI 결과 동일; web off 운영 시험 |
| M6 | P1/P2 확장 | 각 채택 기능의 요구·AT·EX/RV 완료. 필수 수요이면 앞당김 |

M1 fake 성공은 GPU 지원도 P0 제품 출시도 아니다. 초기 운영 출시는 **P0 전체와 혼합 우선순위의 P0 부분**, 관련 NFR/AT가 모두 통과해야 한다. 기본 추론, UI, 보안, 복구를 삭제하지 않는다. 특정 headless 설치에서 UI를 끌 수 있어도 제품 UI 요구는 M5까지 남는다.

초기 학습 후보는 단일 실행 클러스터의 고정 worker PyTorch DDP, exclusive 정수 GPU, 2노드 이상이다. 일반 유한 배치 추론은 Job adapter를 공유하되 완료량은 item/sample로 보고한다. 초기 기본 serving은 별도 수명의 단일 노드 replica로 시작하는 제안이다. 사용자의 ‘멀티노드 학습과 추론’이 **한 모델 replica의 분산 추론**을 초기 필수로 뜻하는지 질문했으며 미확인이다. FR-87/EX-37은 삭제하지 않고 [serving](serving.md)에 2노드 그룹·PoC 계약을 작성했다. 답변 전 분산 추론을 지원 완료 또는 불필요로 판정하지 않는다. 필요하면 M4 필수와 AT-45로 승격한다.

기간 예산 FR-16은 원래 P1을 보존하고 hard limit 계약은 미리 설계한다. 초기 필수라는 답변이 오면 M2~3로 이동한다. 숫자 기본값은 실제 정책 입력 후 정하며 예시값을 운영에 적용하지 않는다.

## 범위 밖과 변경 규칙

이번에는 제품 Python 코드, Dockerfile/Compose/chart, DB migration, 설치, GPU/CPU 작업 실행을 만들거나 수행하지 않는다. 문서용 예시는 실행 artifact가 아니다. 코드 구현에 대한 다음 프롬프트도 현 단계 실행 지시로 읽지 않는다.

범용 plugin marketplace·GPU live migration·모든 framework 자동 복구·WAN 분산 학습은 초기 지원 대상이 아니다. P1/P2는 추적표에 남겨 후속 단계로 배정했다. 실제 환경이 기준과 다르면 ADR과 추적표를 함께 수정한다. 지원 범위를 줄여야 할 경우 원래 요구를 완료 처리하지 않고 변경 근거와 미지원 상태를 기록한다.

## UI/CLI 사용자 여정

첫 사용자는 CLI 로그인→허용 프로젝트/pool/template 조회→validate 정책/회수 조건 확인→submit→status/events/logs→cancel 또는 결과 조회를 수행한다. 관리자는 bootstrap→역할·quota·시간 설정→health/usage/audit→drain/복구를 같은 API로 수행한다. 웹은 내 작업, 제출, 상세(rank·ETA·checkpoint), 자원/사용량, 서비스, 관리자 화면을 이 계약 위에 둔다. 에러는 사유·현재 관측시각·다음 행동을 함께 표시한다. 로그 장애를 실행 실패로, ETA를 종료 제한으로 표시하지 않는다.

## 후속 사용자 입력 반영

테스트 대상은 첨부 test_cluster.yaml의 local context로 지정됐다. 실제 구성·미확인은 environment의 마지막 절을 따른다. 사용자별 접근 제한과 kubeconfig 발급·회수 기능 UR-01을 [클러스터 접근 계약](cluster-access.md)에 추가했다. 기본 gateway 조회·단기 신원·서버 측 권한 강제는 R-07/M3, 네이티브 직접 접속은 검증된 capability 후속이다. 제품 P0 출시 gate에 R-07을 추가하는 설계안이며 실제 발급은 이번에 하지 않는다. 원본 92개 FR은 변경하지 않았다.

## v0.2 상세와 검토 순서

[test-cluster-development](test-cluster-development.md)는 지정 cluster의 실제 제약에 맞춘 배치안, [transaction-contract](transaction-contract.md)는 동시 승인/ACK/반환/원장 세부, [design-review](design-review.md)는 자체 검토 결과와 사용자 검토 항목이다. 현재 gate는 G-DESIGN이며 곧바로 구현으로 전환하지 않는다. 기본 API/CLI·선택 UI·P0 추론/보안/복구 및 UR-01 범위는 유지한다.


## v0.37 사용자 우선순위 반영

2026-09-18 사용자는 Volcano 등 기존 프로젝트를 재사용한 실제 멀티노드 추론을 다음 구현 대상으로 선택했고, 구체63개 자원/4 controller 설치와 CPU 시험을 명시 승인했다. [통합 계약](volcano-lws-integration.md)의 설치·CPU gang/그룹 복구는 완료했다. GPU 추론·serving/Credit 수명은 후속이다. 위 v0.2 문서 전용 범위와 ENV-09 미확인 문구는 작성 당시의 이력이며 현재 구현 중단 지시가 아니다.
