# 전체 개발·테스트 진행 현황 — v0.14

2026-09-17. 사용자 질문에 대한 코드/실행 증거 기준의 평가다. **현재는 로컬 개발용 제어 계층과 제한된 실제 CPU 검증을 갖춘 단계이며, 실제 GPU 제품 통합과 운영 수용은 남아 있다.** 상세 설계는 개발을 이어갈 수준으로 작성했지만 문서 완료를 제품 구현 완료로 계산하지 않는다.

전체268행 요구사항은 기능·비기능·수용 시험·설계 검토를 함께 포함하고 가중치도 없다. 같은 기능을 여러 행에서 다루므로 테스트 수나 문서 행 수로 전체 완료율을 계산하면 중복된다. 확정한 전체 퍼센트 대신 아래 실제 기능/증거와 남은 gate를 사용한다. 모의 runtime 통과를 실제 GPU 통과로 계산하지 않는다.

| 영역 | 현재 구현·검증 | 남은 주요 작업 | 판정 |
|---|---|---|---|
| Python API/CLI·패키지 | server/agent/client/cli/sdk/evidence 분리, 독립 설치, import 경계, schema snapshot, 실제 HTTP/CLI 여정 | 전체 사용자 기능, 운영 설치/배포·remote CI | 핵심 개발 기반 동작 |
| 신원·권한 | 개발 신원, object ACL, 계정/membership 철회, 현재 권한 재검사, 감사·cursor 격리 | OIDC·신원 발급/회전·조직/역할/위임 운영 | 부분 구현 |
| 제출·취소·worker | 내구 outbox·멱등성·lease·늦은 ACK·실패 복구·독립 agent journal | 실제 runtime 전체 장애·다중 agent/fairness/처리량 | 로컬 경로 동작 |
| 자원 quota·시간·회계 | 계층 GPU/CPU/RAM quota,50동시승인, allocation 원장·월 경계, Unknown 보존, 조사 API, 독립 서명 증거·별도 승인 복구, 읽기 전용 회계 대조 | 독립 deadline·강제 반환·운영 정정·실제 GPU 물리 증거 | 부분 구현 |
| 실제 CPU 실행 | 지정 cluster에서5 Job 시험; 정상 완료·취소·create 응답 유실 회복; 시험 자원 정리 | node/API 단절·격리망 강제·image 실패·전체 장애 gate | 제한된 실제 검증 |
| 내부 Credit | CR-01 가격/원장, CR-02 관리 API/CLI, CR-03 tenant opt-in·원자 예약/정산, CR-04a 기간/만료·금액 정정, CR-04b 서명 기반 열린/누락 구간 복구 | CR-04b 일반 구간 정정·실제 독립 복구, CR-05 물리 소비/운영 gate | 5티켓 중3개 완료·CR-04 일부 구현 |
| 실제 GPU·멀티노드 학습 | 고정1GPU CUDA smoke adapter, API/agent/Credit 통합 fixture, 실제 노드 읽기 재검증 | 실제 CUDA·driver/image 검증→2노드 학습→부분 실패/재개 | 단일 GPU 코드 구현·물리 검증 전 |
| report·ETA·checkpoint | SDK 진행 값 타입, 진단에서 ETA unknown 명시 | 보고 전송/순서·ETA 검증·완전 checkpoint/restore | 타입 기반만 구현 |
| 추론 | 기본/분산 serving 설계 | endpoint/auth/readiness·GPU/멀티노드 추론·scale/rollout | 미구현 |
| 사용자 kubeconfig | AccessLease/gateway·권한·만료/회수 설계 | 제한 credential 발급·API/CLI·우회 방지/실제 권한 검증 | 미구현 |
| 배포·복구·운영 | 로컬 DB migration·재실행/보존 검증, 제한 CPU bootstrap 예제 | 운영 Helm/doctor·OIDC/TLS·CSI/HA·restore·upgrade 공존·부하 | 부분 구현 |
| 선택 웹 UI | API를 원본으로 유지하는 설계 | 핵심 API 안정 후 구현, UI 제거 상태의 기능 동등 시험 | 미구현·핵심 실행의 선행 아님 |

Credit의3/5는 **티켓 수 기준**이며 개발량60%나 전체 제품60%라는 뜻이 아니다. CR-04b의 보존된 종료 증거 기반 복구를 추가했지만 일반 원시 구간 정정·실제 독립 복구·물리 소비/운영 검증은 남아 있다. test suite도 각종 매개변수 조합을 포함하므로 테스트 수가 기능 수와 같지 않다.

## 검증 수준

v0.14는 기존169개 회귀에 서명 복구19개, GPU6개, 독립 관측21개, 별도 API/CLI 재시작1개를 추가했다. 전체 **216개가 통과**했다(281.64초, 기존 의존성 경고2개). 상세 결과는 [검증 기록](development-evidence.md)과 [인계](status.md)에 기록했다. 임시 실제 PostgreSQL과 별도 HTTP 프로세스, Kubernetes API fixture를 사용한다. GPU fixture는 CUDA 연산을 수행하지 않는다.

실제 cluster는 2026-09-17 읽기 전용으로 재확인했다. workstation1(AMD64)과 spark-6bd6(ARM64)은 각각 GPU1/Ready다. 이 수치는 현재 미사용 GPU 수가 아니다. 새 Job·설치·RBAC 변경은 없었다. 과거 CPU5 Job 검증/Unknown250m·256Mi는 [이력](cpu-cluster-validation.md)에 보존한다. 현재 cluster 세부 값은 [readiness 증거](../evidence/gpu-readiness-2026-09-17.json)를 따른다.

새011 migration은 기존 두 개발 DB에서 재실행·전행 hash 보존을 확인하고 DB를 다시 중지한다. 가격/지급/집행·관리자·실제 recovery issuer/승인은 설정하지 않는다. ruff·mypy(check_untyped_defs)·OpenAPI·원본11 checksum·요구268행 링크 검사를 유지한다. strict typing/remote CI/운영 수용 완료는 아니다.

## 다음 우선순위

다음에도 연결되는 기능을 묶어 진행한다. G-01 실제 단일 GPU(CUDA·정상/취소/장애·Credit·정리)와 R-14 새 실패의 독립 복구 실측을 먼저 수행한다. 그 뒤 G-02 실제2노드 학습·부분 실패 수용 시험으로 진행한다. GPU 노드는 ARM64/AMD64 혼합이므로 image와 통신 호환성을 먼저 확인해야 한다.

report/ETA/checkpoint, 추론, 제한 kubeconfig는 여전히 원래 핵심 목표다. 상세 수용 기준은 [v0.14 계약](release-recovery-and-gpu-contract.md)의 다음 묶음을 따른다. 전체 요구사항은 [추적표](traceability.md)268행이며 이번 증거를 전체 제품 완료율로 환산하지 않는다.
