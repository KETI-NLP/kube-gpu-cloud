# 상세 설계 v0.2 검토서

2026-09-16 / 1차 자체 문서 검토 기록, **v0.2 당시 설계 검토 기록**. 사용자 요청 순서: 지정 테스트 클러스터 기준 상세 설계 → 문서 검토 → 구현. 문서가 존재하거나 자체 검사를 통과했다는 이유로 구현 승인을 대신하지 않는다.

후속 [프로그래밍·확장성 검토](software-architecture-review.md)에서 SA-01~09를 기록했다. 특히 command 멱등 키 충돌, guard lock mode, 모듈 의존성 경계는 코드 구조/schema 고정 전에 보완해야 한다. 아래 DR 항목의 문서 조치만으로 이 후속 발견 사항이 해결되지는 않는다.

v0.3에서 사용자가 보완 후 개발을 승인했고 [구현 계약](implementation-contract.md)을 반영했다. 아래 DR 기록은 이전 검토 이력이며 현재 범위·증거는 [개발 검증 기록](development-evidence.md)을 따른다.

## 1. 이번 검토 결론

Python/headless API·지속 worker·cluster agent·PostgreSQL·선택 UI 방향을 유지한다. 실제 통합 대상은 사용자가 제공한 test_cluster.yaml/local의 RKE2 1.35 클러스터로 확정됐다. GPU 노드 두 대가 Ready로 복구된 최신 관측을 기준으로 문서를 정리했다. 기존 1.33 context는 대상에서 제외한다.

v0.1은 API·도메인·정책의 큰 경계가 있지만 배치·혼합 GPU·동시 transaction의 세부와 티켓 순서에 빈틈이 있었다. 아래 수정은 **문서 수준 해결**이다. 실제 safety/호환/성능 시험은 미실행이며 해당 조건은 후속 단계 gate로 유지한다. 이 검토는 외부 리뷰어나 별도 에이전트의 독립 검증이 아니다.

## 2. 발견 사항과 처리

| 검토 ID | 발견 사항·영향 | 이번 수정 | 남은 확인 / 상태 |
|---|---|---|---|
| DR-01 | status/compatibility 본문에 workstation1 Unknown과 다른 1.33 cluster가 최신처럼 남음 | 최신 snapshot을 본문 기준으로 정리, 과거 관측은 environment 이력 | 문서 해결; 상태는 변하므로 실행 전 재조회 |
| DR-02 | T-12가 M3 보강을 요구하고 R-03이 T-12를 요구해 순환 의존 | T-12a(패키징/headless)와 T-12b(복구/증거)를 구분, R-03은 a만 의존 | 문서 해결; 명시 DAG 검사 |
| DR-03 | control 서비스·DB·gateway·namespace·네트워크 배치가 추상적 | [테스트 클러스터 설계](test-cluster-development.md)의 D0~D3/SA/통신/저장/설치 묶음 | DNS/TLS·namespace·자원·registry 결정은 D1 전 |
| DR-04 | GB10/arm64와 TITAN/amd64를 같은 PodSet/flavor로 쓸 수 있다고 오해 가능 | model pool 분리, mixed profile·multiarch·distinct host·불가 시 대안 정의 | runtime/collective 실측 전 mixed capability=false |
| DR-05 | model pool+mixed pool의 물리 GPU 중복, 학습2GPU+추론 용량 경쟁 | 공통 physical capacity cap, 시험 창 분리, 1+1 경쟁과 2노드 시험 구분 | 실측·추가 용량 없이 동시 무중단 보장 불가 |
| DR-06 | 정책/권한 철회와 admission의 guard/lock 순서 불명확 | [transaction 계약](transaction-contract.md) 공통 잠금 순서·원자 쓰기·12개 사례 | T-02/09 PostgreSQL race 시험 필요 |
| DR-07 | submit 성공/ACK/실제 실행 및 미할당 취소의 완료 조건 혼동 | Received/Applied/observation 분리, Superseded·미생성 fencing 증거 정의 | T-05/07/08 장애 시험 필요 |
| DR-08 | node 단절·agent 전체 장애에서 deadline/반환 증거 공급자가 미정 | [실행 계약](execution-contract.md) safety capability gate와 ownership 명시 | **실제 GPU 통합/운영 전 차단 항목**; 런타임·노드 관측 연동 확정 필요 |
| DR-09 | Longhorn 존재를 multi-node storage 준비로 오해 가능 | RWX/NFS·object store 대안·완료 manifest·arch별 mount 시험 명시 | storage 방식 선택/실제 mount·복원 전 차단 |
| DR-10 | kubeconfig gateway가 전체 K8s proxy처럼 해석될 수 있음 | 허용 route·DTO·watch·credential 예외·upstream 권한 경계 명시 | R-07 protocol/격리/회수 시험 필요 |
| DR-11 | 설계 상태 문서가 즉시 구현 프롬프트를 우선 제시 | status를 검토 우선으로 재작성, 구현 프롬프트는 검토 후 사용 명시 | 사용자 설계 검토 대기 |

## 3. 검토할 제안과 선택 영향

아래 값은 사용자가 이미 확정한 사실과 구분한다. 답이 없는 과거 질문을 같은 질문으로 반복하지 않고 설계 선택지로 모았다.

| 항목 | 현재 제안 | 바뀔 때 영향 | 결정 시점 |
|---|---|---|---|
| 개발 대상 | **확정:** 첨부 테스트 cluster/local. local source+DB/fake 개발도 함께 유지 | 다른 cluster는 별도 등록/지원행렬 | 재질문 불필요 |
| 첫 구현 | T-01~06+T-09 DB/fake 기본, 다음 실제 agent/CPU/GPU | 전체 P0를 한 번에 구현하면 검증 지연 | 설계 검토 후 구현 착수 |
| 사용자 kubeconfig | 기본 gateway 조회+단기 exec 인증, 제출/취소는 제품 API | raw kubectl submit을 요구하면 별도 admission/회계·API 설계 필요 | R-07 상세 구현 전 |
| 기간 예산 | 동시 quota·누적시간·원장은 초기, 월 GPU-hour hard limit은 원래 P1 | 초기 필수면 X-02를 M2~3로 이동 | 정책 구현 확정 전 |
| 추론 범위 | 기본 serving P0, 분산 replica는 계약/PoC 계획을 유지 | 초기 필수면 FR-87/AT-45를 M4 출시 gate로 승격 | M4 전 |
| 제어 서비스 위치 | D0 host 개발 → D1 동일 cluster 전용 namespace, 시험 단일 replica | 전용 CPU node/외부 DB면 장애 영역·비용·연결 변경 | 원격 설치 전 |
| storage | Longhorn 검증 RWX 또는 승인 object store 1종 | mount/credential/checkpoint adapter와 장애 시험 변경 | T-07/11 전 |

검토는 ‘모든 값이 채워질 때까지 아무 코드도 못 쓴다’는 뜻이 아니다. 알고리즘/계약·로컬 구현과 실제 cluster 변경의 선행 조건을 아래처럼 분리한다.

## 4. 단계별 착수·완료 조건

| gate | 필요한 것 | 현재 상태 |
|---|---|---|
| G-DESIGN | v0.3 구현 계약 반영·개발 진행 승인 | 로컬 슬라이스 착수; 실제 통합 gate와 후속 검증은 유지 |
| G-LOCAL | 격리 Python/실제 PostgreSQL 로컬 구현 | 첫 슬라이스 구현·시험; development-evidence 참조 |
| G-K8S | 고유 cluster ID/namespace, exact engine/client versions, RBAC/admission diff, TLS·이미지·CPU/RAM/PVC 계획 | cluster 선택/상태 확인, 나머지 검토·검증 전 |
| G-GPU1 | 단일 노드 image/GPU/runtime/데이터 접근·정리·사용 시간 범위 | 노드 API 관측만 있음, 실행 시험 전 |
| G-GPU2 | 두 Ready 노드와 예약 여유, multiarch/DDP/collective, gang 준비, 누적시간·반환 증거 | 두 노드 확보 관측. 실제 호환·실행·복구는 미검증 |
| G-SERVE | 모델/engine/min capacity/SLO, readiness/auth/drain·학습 경쟁 계획 | 문서 있음, 모델/수치·실행 전 |
| G-P0 | 기존 P0·혼합 P0·NFR 기본·관련 AT·UR-01 및 backup/restore/UI 증거 | 미착수. M1 성공으로 대체 불가 |

G-K8S 이후에는 실제 생성될 manifest/권한/리소스·변경 목록을 검토 대상으로 제시한다. 테스트 대상 지정만으로 현재 실행 중인 다른 workload·RKE2/driver/CNI/CSI를 변경하지 않는다. 이 규칙은 현재 사용자의 ‘설계→검토→개발’ 순서와 기존 인프라 보존 범위를 구체화한 것이다.

## 5. 시험 구성의 수치 제안 — 미적용

| 항목 | 검토 후보 | 의미/제약 |
|---|---|---|
| 시험 namespace | gpu-platform-dev-system, gpu-platform-dev-p-<id> | name collision/조직 정책 확인 전; 아직 생성 안 함 |
| 단일 GPU smoke | 1 GPU, 합성 데이터, 최대 wall 10분 | runtime/통신 전 기본 초기화·종료 확인. 실제 자원 사용 승인값 아님 |
| 혼합 2노드 1회 | 각 1 GPU, 최대 wall 15분(작업 목표 13분+정리 예산 2분) | nominal 최대 0.5 GPU-hour. 실제 반환 초과는 별도 기록하고 다음 시험 중단 |
| 세션 GPU 사용량 | 전체 케이스 합산 1 GPU-hour 상한 후보 | 미검증 종료 지연을 무오차 차단이라고 보장하지 않음 |
| 동시 실행 | 초기 GPU PoC는 한 케이스씩 | 혼합 gang/serving 최소 용량 이중 예약 방지 |
| CPU/RAM·PVC | 선택 이미지/모델 baseline 후 수치 확정 | 현재 allocatable 전체를 테스트 예산으로 사용하지 않음 |

이 수치는 측정 계획의 검토안이다. 승인된 실행 범위로 기록되지 않았으며 이번에는 실행하지 않는다. 과거 인계의 report/보호시간 예시도 별도 시험 입력으로만 유지한다.

## 6. 검토 읽기 순서와 결과 기록

먼저 본 문서 → [배치](test-cluster-development.md) → [API](api-contract.md)/[데이터](domain-and-state.md)/[transaction](transaction-contract.md) → [정책](policy-and-accounting.md)/[실행](execution-contract.md)/[접근](cluster-access.md) → [추론](serving.md)/[복구](recovery.md)/[PoC](poc-plan.md) → [추적표](traceability.md)/[구현 계획](implementation-plan.md) 순서로 검토한다.

검토 의견은 `{문서·절, 문제/질문, 선택/수정 내용, 영향 티켓, 미확인 증거, 결론}`으로 기록한다. 확정된 사용자 방향을 미확인으로 되돌리지 않는다. 승인되지 않은 선택을 무응답으로 확정하지 않는다. 다음 상태는 [status](status.md)에서 관리한다.
