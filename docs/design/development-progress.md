# 전체 개발·테스트 진행 현황 — v0.13

2026-09-17. 사용자 질문에 대한 코드/실행 증거 기준의 평가다. **현재는 로컬 개발용 제어 계층과 제한된 실제 CPU 검증을 갖춘 단계이며, 실제 GPU 제품 통합과 운영 수용은 남아 있다.** 상세 설계는 개발을 이어갈 수준으로 작성했지만 문서 완료를 제품 구현 완료로 계산하지 않는다.

전체268행 요구사항은 기능·비기능·수용 시험·설계 검토를 함께 포함하고 가중치도 없다. 같은 기능을 여러 행에서 다루므로 테스트 수나 문서 행 수로 전체 완료율을 계산하면 중복된다. 확정한 전체 퍼센트 대신 아래 실제 기능/증거와 남은 gate를 사용한다. 모의 runtime 통과를 실제 GPU 통과로 계산하지 않는다.

| 영역 | 현재 구현·검증 | 남은 주요 작업 | 판정 |
|---|---|---|---|
| Python API/CLI·패키지 | server/agent/client/cli/sdk 분리, 독립 설치, import 경계, schema snapshot, 실제 HTTP/CLI 여정 | 전체 사용자 기능, 운영 설치/배포·remote CI | 핵심 개발 기반 동작 |
| 신원·권한 | 개발 신원, object ACL, 계정/membership 철회, 현재 권한 재검사, 감사·cursor 격리 | OIDC·신원 발급/회전·조직/역할/위임 운영 | 부분 구현 |
| 제출·취소·worker | 내구 outbox·멱등성·lease·늦은 ACK·실패 복구·독립 agent journal | 실제 runtime 전체 장애·다중 agent/fairness/처리량 | 로컬 경로 동작 |
| 자원 quota·시간·회계 | 계층 GPU/CPU/RAM quota,50동시승인, allocation 원장·월 경계, Unknown 보존, 조사 API | 독립 deadline·강제 반환·운영 정정·실제 GPU 물리 증거 | 부분 구현 |
| 실제 CPU 실행 | 지정 cluster에서5 Job 시험; 정상 완료·취소·create 응답 유실 회복; 시험 자원 정리 | node/API 단절·격리망 강제·image 실패·전체 장애 gate | 제한된 실제 검증 |
| 내부 Credit | CR-01 가격/원장, CR-02 관리 API/CLI, CR-03 tenant opt-in·원자 예약/정산, CR-04a 기간/만료·승인 기반 금액 정정 | CR-04b 미확정 원시 사용량/독립 반환 증거, CR-05 물리 소비/운영 gate | 5티켓 중3개 완료·CR-04 일부 구현 |
| 실제 GPU·멀티노드 학습 | 설계·테스트 클러스터 조사·실행 계약 | 단일 GPU adapter→실제2노드 통신/학습→실패/재개 실측 | 제품 실행 미구현 |
| report·ETA·checkpoint | SDK 진행 값 타입, 진단에서 ETA unknown 명시 | 보고 전송/순서·ETA 검증·완전 checkpoint/restore | 타입 기반만 구현 |
| 추론 | 기본/분산 serving 설계 | endpoint/auth/readiness·GPU/멀티노드 추론·scale/rollout | 미구현 |
| 사용자 kubeconfig | AccessLease/gateway·권한·만료/회수 설계 | 제한 credential 발급·API/CLI·우회 방지/실제 권한 검증 | 미구현 |
| 배포·복구·운영 | 로컬 DB migration·재실행/보존 검증, 제한 CPU bootstrap 예제 | 운영 Helm/doctor·OIDC/TLS·CSI/HA·restore·upgrade 공존·부하 | 부분 구현 |
| 선택 웹 UI | API를 원본으로 유지하는 설계 | 핵심 API 안정 후 구현, UI 제거 상태의 기능 동등 시험 | 미구현·핵심 실행의 선행 아님 |

Credit의3/5는 **티켓 수 기준**이며 개발량60%나 전체 제품60%라는 뜻이 아니다. CR-04a 금액 정정을 추가했지만 미확정 원시 사용량/반환 증거와 물리 소비·운영 검증은 남아 있다. test suite도 각종 매개변수 조합을 포함하므로 테스트 수가 기능 수와 같지 않다.

## 검증 수준

- 자동 시험: 기존156개에 CR-04a 정정/기간 시험13개를 추가하고 독립 API/CLI 여정에 API 재시작·별도 관리자 승인/재전송을 연결했다. 전체 **169개가 한 번의 회귀 실행에서 통과**했다(220.55초, 기존 의존성 경고2개). 실행 결과는 [개발 검증 기록](development-evidence.md)에 명령·개수·시간·경고와 함께 기록한다. 실제 PostgreSQL·프로세스/HTTP·fault injection을 사용하지만 GPU 계산을 수행하는 시험은 없다.
- 실제 cluster: [v0.8 보고서](cpu-cluster-validation.md)에 CPU5 Job의 식별값/성공·실패·정리 증거가 있다. 최초 취소의 종료 증거 유실1건은 Unknown 예약250m/256Mi로 남겨두었다. 이를 성공 정산으로 처리하지 않았다.
- 코드 품질: ruff·mypy(check_untyped_defs), import 경계, 고정 OpenAPI·원본11 checksum·요구268행/문서 링크 검사를 수행한다. 전체 strict typing, remote CI, 운영 보안/성능 시험 완료는 아니다.
- 이번 단계는 로컬 개발/DB 시험이다. 새 cluster/GPU 실행이나 운영 단가·예산 배정은 하지 않았다.

## 다음 우선순위

다음 CR-04b는 증거 기반 미확정 원시 사용량 대조/복원과 반환 attestation 경계를 구현·검증한다. CR-04a는 확정 비용의 금액 정정만 지원한다. CR-03은 활성 tenant의 신규 승인 예산을 집행하지만 물리 지출 hard ceiling은 아직 보장하지 않는다. 이어 단일 GPU 실행과 실제 멀티노드 학습 gate로 진행한다. report/ETA/checkpoint, 추론과 제한 kubeconfig는 여전히 원래 핵심 목표이며 Credit 확장으로 대체하지 않는다. 운영 출시 판정은 [구현 계획](implementation-plan.md)의 T/R/X 티켓과 [추적표](traceability.md)의 수용 기준을 통과한 증거로만 갱신한다.
