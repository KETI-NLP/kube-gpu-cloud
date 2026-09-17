# 전체 개발·테스트 진행 현황 — v0.15

2026-09-17. 사용자 질문에 대한 코드/실행 증거 기준의 평가다. **현재는 로컬 개발용 제어 계층과 제한된 실제 CPU/GPU·Credit·독립 복구 검증을 갖춘 단계이며, 멀티노드 학습·추론과 운영 수용은 남아 있다.** 상세 설계는 개발을 이어갈 수준으로 작성했지만 문서 완료를 제품 구현 완료로 계산하지 않는다.

전체268행 요구사항은 기능·비기능·수용 시험·설계 검토를 함께 포함하고 가중치도 없다. 같은 기능을 여러 행에서 다루므로 테스트 수나 문서 행 수로 전체 완료율을 계산하면 중복된다. 확정한 전체 퍼센트 대신 아래 실제 기능/증거와 남은 gate를 사용한다. 모의 runtime 통과를 실제 GPU 통과로 계산하지 않는다.

| 영역 | 현재 구현·검증 | 남은 주요 작업 | 판정 |
|---|---|---|---|
| Python API/CLI·패키지 | server/agent/client/cli/sdk/evidence 분리, 독립 설치, import 경계, schema snapshot, 실제 HTTP/CLI 여정 | 전체 사용자 기능, 운영 설치/배포·remote CI | 핵심 개발 기반 동작 |
| 신원·권한 | 개발 신원, object ACL, 계정/membership 철회, 현재 권한 재검사, 감사·cursor 격리 | OIDC·신원 발급/회전·조직/역할/위임 운영 | 부분 구현 |
| 제출·취소·worker | 내구 outbox·멱등성·lease·늦은 ACK·실패 복구·독립 agent journal | 실제 runtime 전체 장애·다중 agent/fairness/처리량 | 로컬 경로 동작 |
| 자원 quota·시간·회계 | 계층 GPU/CPU/RAM quota,50동시승인, allocation 원장·월 경계, Unknown 보존, 조사 API, 독립 서명 증거·별도 승인 복구, 읽기 전용 회계 대조 | 독립 deadline·강제 반환·운영 정정·실제 GPU 물리 증거 | 부분 구현 |
| 실제 CPU 실행 | 지정 cluster에서5 Job 시험; 정상 완료·취소·create 응답 유실 회복; 시험 자원 정리 | node/API 단절·격리망 강제·image 실패·전체 장애 gate | 제한된 실제 검증 |
| 내부 Credit | CR-01 가격/원장, CR-02 관리 API/CLI, CR-03 tenant opt-in·원자 예약/정산, CR-04a 기간/만료·금액 정정, CR-04b 서명 기반 열린/누락 구간 복구 | CR-04b 일반 구간 정정, CR-05 물리 소비/운영 gate | 5티켓 중3개 완료·CR-04 일부 구현 |
| 실제 GPU·멀티노드 학습 | 지정 TITAN RTX에서8 GPU Job, CUDA·취소·Pod 실패·agent 프로세스 crash·Credit·독립 복구, 자원 정리 | 실제2노드 학습·부분 실패/재개·heterogeneous image/collective 검증 | 단일 GPU 제한 검증 통과 |
| report·ETA·checkpoint | SDK 진행 값 타입, 진단에서 ETA unknown 명시 | 보고 전송/순서·ETA 검증·완전 checkpoint/restore | 타입 기반만 구현 |
| 추론 | 기본/분산 serving 설계 | endpoint/auth/readiness·GPU/멀티노드 추론·scale/rollout | 미구현 |
| 사용자 kubeconfig | AccessLease/gateway·권한·만료/회수 설계 | 제한 credential 발급·API/CLI·우회 방지/실제 권한 검증 | 미구현 |
| 배포·복구·운영 | 로컬 DB migration·재실행/보존 검증, 제한 CPU bootstrap 예제 | 운영 Helm/doctor·OIDC/TLS·CSI/HA·restore·upgrade 공존·부하 | 부분 구현 |
| 선택 웹 UI | API를 원본으로 유지하는 설계 | 핵심 API 안정 후 구현, UI 제거 상태의 기능 동등 시험 | 미구현·핵심 실행의 선행 아님 |

Credit의3/5는 **티켓 수 기준**이며 개발량60%나 전체 제품60%라는 뜻이 아니다. CR-04b의 보존된 종료 증거 기반 복구를 추가했지만 실제 보존 증거 기반 독립 복구를 검증했지만 일반 원시 구간 정정·물리 소비/운영 검증은 남아 있다. test suite도 각종 매개변수 조합을 포함하므로 테스트 수가 기능 수와 같지 않다.

## 검증 수준

v0.15 전체 **239개 통과**(287.49초, 기존 의존성 경고2개). 기존216개에 실제 Kubernetes Quantity 표기와 고정20초 대기 옵션의 회귀23개를 추가했다. ruff116파일/mypy87 source·OpenAPI·원본11 checksum·요구268행과6개 wheel 빌드도 통과했다. [개발 검증 기록](development-evidence.md)에 자세히 기록한다.

[실제 GPU 보고서](gpu-cluster-validation.md)의8개 GPU Job에는 최초 결함/주입 전제 오류의 재개2건도 포함한다. 이를 별도의 성공적인 정상/실패 시험으로 부풀리지 않았다. 확인한 실제 할당은53초이며 내부 시험 가격53,000μC와 원시 ledger/hold가 일치한다. 실행 중 취소는exit137, 실제 Pod 실패는플랫폼Failed, agent POST 직후 프로세스 crash는동일Job UID 복구, 독립 SA 증거·다른 관리자 승인은Unknown→반환을 검증했다. 두 namespace/26개 bootstrap 자원·Job/Pod를 정리하고4개 SA token200→401을 확인했다.

새 두 로컬 DB와 journal/evidence만 보존하며 모든 프로세스는 중지했다. 기존 두 DB와 과거 CPU Unknown250m·256Mi는 변경하지 않았다. 실제 학습 데이터/모델이나 외부 결제는 사용하지 않았다. 이미지 layer는 workstation1 cache에 남는다.

## 다음 우선순위

다음은 G-02 실제2노드 학습이다. workstation1 AMD64/Turing과 spark-6bd6 ARM64의 현재 GPU·framework/image·collective/network·저장소 호환성을 확인한 뒤 adapter/API/Credit을 묶어 구현한다. rank/world-size와 gradient 동기화, 부분 실패의 양쪽 자원 정리·GPU-time 합계 정산을 수용 기준으로 삼는다. 동작을 추측하거나 CPU simulator를 GPU 학습 성공으로 표시하지 않는다.

이후 report/ETA/checkpoint, 추론과 제한 kubeconfig를 이어간다. CR-04b 일반 원시 구간 정정·CR-05 node partition/독립 deadline/restore·운영 역할·부하는 별도로 남는다. 전체 요구는 [추적표](traceability.md)268행이며 테스트 수로 전체 완료율을 환산하지 않는다.
