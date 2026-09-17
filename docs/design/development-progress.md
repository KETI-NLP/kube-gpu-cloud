# 전체 개발·테스트 진행 현황 — v0.16

2026-09-17. 사용자 질문에 대한 코드/실행 증거 기준의 평가다. **현재는 로컬 제어 계층과 실제 CPU/단일 GPU·고정2-node CUDA DDP·Credit·단일 노드 독립 복구 검증을 갖춘 단계다. 범용 학습·checkpoint·추론과 운영 수용은 남아 있다.** 상세 설계는 개발을 이어갈 수준으로 작성했지만 문서 완료를 제품 구현 완료로 계산하지 않는다.

전체268행 요구사항은 기능·비기능·수용 시험·설계 검토를 함께 포함하고 가중치도 없다. 같은 기능을 여러 행에서 다루므로 테스트 수나 문서 행 수로 전체 완료율을 계산하면 중복된다. 확정한 전체 퍼센트 대신 아래 실제 기능/증거와 남은 gate를 사용한다. 모의 runtime 통과를 실제 GPU 통과로 계산하지 않는다.

| 영역 | 현재 구현·검증 | 남은 주요 작업 | 판정 |
|---|---|---|---|
| Python API/CLI·패키지 | server/agent/client/cli/sdk/evidence 분리, 독립 설치, import 경계, schema snapshot, 실제 HTTP/CLI 여정 | 전체 사용자 기능, 운영 설치/배포·remote CI | 핵심 개발 기반 동작 |
| 신원·권한 | 개발 신원, object ACL, 계정/membership 철회, 현재 권한 재검사, 감사·cursor 격리 | OIDC·신원 발급/회전·조직/역할/위임 운영 | 부분 구현 |
| 제출·취소·worker | 내구 outbox·멱등성·lease·늦은 ACK·실패 복구·독립 agent journal | 실제 runtime 전체 장애·다중 agent/fairness/처리량 | 로컬 경로 동작 |
| 자원 quota·시간·회계 | 계층 GPU/CPU/RAM quota,50동시승인, allocation 원장·월 경계, Unknown 보존, 조사 API, 독립 서명 증거·별도 승인 복구, 읽기 전용 회계 대조 | 독립 deadline·강제 반환·운영 정정·실제 GPU 물리 증거 | 부분 구현 |
| 실제 CPU 실행 | 지정 cluster에서5 Job 시험; 정상 완료·취소·create 응답 유실 회복; 시험 자원 정리 | node/API 단절·격리망 강제·image 실패·전체 장애 gate | 제한된 실제 검증 |
| 내부 Credit | CR-01 가격/원장, CR-02 관리 API/CLI, CR-03 tenant opt-in·원자 예약/정산, CR-04a 기간/만료·금액 정정, CR-04b 서명 기반 열린/누락 구간 복구 | CR-04b 일반 구간 정정, CR-05 물리 소비/운영 gate | 5티켓 중3개 완료·CR-04 일부 구현 |
| 실제 GPU·멀티노드 학습 | 기존8 GPU Job에 더해 TITAN RTX+GB10의5 DDP group/10 GPU Job,3-step gradient/weight 동기화, 취소·rank 실패·agent crash·Credit 대조·정리 | 범용 template/데이터·checkpoint·전체 rank 독립 복구·gang/partition | 고정2-node DDP 실제 검증 통과 |
| report·ETA·checkpoint | SDK 진행 값 타입, 진단에서 ETA unknown 명시 | 보고 전송/순서·ETA 검증·완전 checkpoint/restore | 타입 기반만 구현 |
| 추론 | 기본/분산 serving 설계 | endpoint/auth/readiness·GPU/멀티노드 추론·scale/rollout | 미구현 |
| 사용자 kubeconfig | AccessLease/gateway·권한·만료/회수 설계 | 제한 credential 발급·API/CLI·우회 방지/실제 권한 검증 | 미구현 |
| 배포·복구·운영 | 로컬 DB migration·재실행/보존 검증, 제한 CPU bootstrap 예제 | 운영 Helm/doctor·OIDC/TLS·CSI/HA·restore·upgrade 공존·부하 | 부분 구현 |
| 선택 웹 UI | API를 원본으로 유지하는 설계 | 핵심 API 안정 후 구현, UI 제거 상태의 기능 동등 시험 | 미구현·핵심 실행의 선행 아님 |

Credit의3/5는 **티켓 수 기준**이며 개발량60%나 전체 제품60%라는 뜻이 아니다. CR-04b의 보존된 종료 증거 기반 복구를 추가했지만 실제 보존 증거 기반 독립 복구를 검증했지만 일반 원시 구간 정정·물리 소비/운영 검증은 남아 있다. test suite도 각종 매개변수 조합을 포함하므로 테스트 수가 기능 수와 같지 않다.

## 검증 수준

v0.16 신규 DDP/로그 회귀24개를 추가했다. 전체 실행과 최종 변경 재검증의 정확한 수·시간은 [개발 검증 기록](development-evidence.md)을 따른다. ruff/mypy·OpenAPI·6 wheel·원본11 checksum·요구268행 검사를 유지한다. 시험 수는 기능 완료율이 아니다.

[실제2노드 보고서](multinode-cluster-validation.md)의5 group/10 GPU Job이 모두 정산·정리됐다. GPU-time203,000ms와 내부 Credit203,000μC가 일치하고, 각 작업의 elapsed는 rank 구간 합집합으로 대조했다. 독립 namespace/RBAC10개·단기 SA를 제거하고 token200→401, 두 GPU compute process0을 확인했다. 새 DB는012/중지 상태이며 과거4개 DB는011 상태를 보존했다. [v0.15 단일 GPU8 Job 이력](gpu-cluster-validation.md)은 별도로 남긴다.

## 다음 우선순위

G-02b의 전체 rank 독립 복구/단절 증거와 G-03 SDK 보고·ETA·checkpoint를 다음 묶음으로 진행한다. 특히 기존 single-node 서명 복구로2GPU 예약을 해제하지 못하게 막아 두었다. 일반 학습 template/데이터와 Trainer/Kueue 통합은 그 다음 gate다.

추론·제한 kubeconfig·OIDC/배포도 남아 있다. CR-04b 일반 원시 구간 정정·CR-05 node partition/독립 deadline/restore·운영 부하는 별도다. 전체 요구는 [추적표](traceability.md)268행이며 확정한 전체 퍼센트는 없다.
