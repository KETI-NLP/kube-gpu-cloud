# 문서 검증 기록

검증일: 2026-09-16. 이 문서는 정적 문서 검증 결과이며 제품/DB/Kubernetes/GPU 수용 시험 결과가 아니다.

## 실행한 검사

| 검사 | 결과 |
|---|---|
| ID_rows | {"FR": 92, "NFR": 18, "AT": 56, "EX": 60, "AR": 24, "RV": 16, "UR": 1} |
| FR_names_priorities_exact | 92 |
| AT_criteria_exact | 56 |
| EX_criteria_exact | 60 |
| local_links_exist | 183 |
| markdown_files_checked | 22 |
| original_manifest_passed | 11 |
| attachment_token_leaks | 0 |
| code_fences_balanced | true |

Python 표 파서로 원문·추적표의 행 ID, 이름/우선순위, AT/EX 수용 기준을 대조했다. 상대 링크 대상 존재, Markdown fence 짝, 첨부 내부 manifest도 검사했다. 첨부 kubeconfig의 실제 token 문자열이 문서에 포함되지 않았음을 값 출력 없이 비교했다. 문서 생성/검증용 임시 스크립트는 /tmp에만 두었고 제품 코드로 추가하지 않았다.

## 의미 검토

- 개발 호스트, 최초 기본 context, 사용자가 후속 지정한 테스트 cluster를 분리했다. 테스트 대상의 node 상태/arch·GPU label·구성 image와 실제 지원 검증을 구분했다.
- M0-D와 M0-V, fake/CPU/실제 GPU, 첫 수직 기능과 P0 전체 출시를 구분했다.
- 취소/계산 종료/결과 공개/실제 자원 반환/정산을 분리하고 단절·중복·역순·동시 quota·누적시간·checkpoint 완료·복원 철회 규칙을 검토했다.
- 기본 serving/선택 UI/보안·복구 P0를 유지했다. UR-01 추가 kubeconfig는 서버 권한/단기 인증/회수·우회 방지와 연결했다.
- 다음 세션 프롬프트는 독립 DB/fake 구현 범위를 지정하고 실제 설치/GPU 실행을 자동 허가하지 않는다.

## 실행하지 않은 검증

제품 코드/패키지/DB migration/Compose/Helm 설치, unit/integration/API 시험, GPU 실행, 2노드 collective/학습/추론, checkpoint 복원, 성능/SLO/RPO/RTO 시험, 계정/RoleBinding/token/kubeconfig 발급은 수행하지 않았다. 원격 읽기 관측은 환경 조사 증거이며 위 수용 시험 통과 증거가 아니다. 링크 검사는 로컬 대상 존재 검사이며 모든 원본 외부 링크의 현재 유효성을 검사한 것은 아니다.

## v0.2 재검증 — 2026-09-16T13:20:42.426081+00:00

실제 구현 계획 표에서 티켓 의존성을 추출해 누락 참조와 순환을 검사했다. 아래는 이 버전 문서에 대한 결과이며 위 v0.1 검사 수치와 구분한다.

| 검사 | 결과 |
|---|---|
| requirement_rows | {"FR": 92, "NFR": 18, "AT": 56, "EX": 60, "AR": 24, "RV": 16, "UR": 1} |
| FR_names_priorities_exact | 92 |
| AT_criteria_exact | 56 |
| EX_criteria_exact | 60 |
| local_links | 234 |
| markdown_files | 26 |
| handoff_hashes | 11 |
| ticket_nodes | 30 |
| ticket_DAG_acyclic | true |
| attachment_token_leaks | 0 |
| code_fences_balanced | true |

T-12는 집합 이름이며 T-12a/T-12b로 분리된 실제 의존성 30개 노드를 검사했다. 요구 이름·우선순위/AT·EX 원문 조건 보존, 상대 링크, fence, handoff hash, 첨부 token 비복사를 다시 확인했다. 자체 검토 발견 사항은 design-review.md의 DR-01~11이며 실행 성능·GPU 호환·장애 복구 수용 시험은 이번에도 수행하지 않았다. 사용자 검토는 미완료이며 구현/설치를 시작하지 않았다.
## 프로그래밍·확장성 추가 검토 검증 — 2026-09-16

software-architecture-review.md의 SA-01~09, README/status/design-review 및 구현 티켓의 추가 검증 기준을 기록한 뒤 정적 검사를 수행했다. 보완안의 본 계약 반영과 실제 시험은 미완료다.

| 검사 | 결과 |
|---|---|
| 요구 추적 ID | 267개 유지: FR 92, NFR 18, AT 56, EX 60, AR 24, RV 16, UR 1 |
| 원문 대조 | FR 이름·우선순위 92개, AT 기준 56개, EX 기준 60개 일치 |
| 문서 구조 | 설계/ADR 27개, 상대 링크 257개 존재, 코드 fence 균형 |
| 원본 보존 | handoff Markdown 11개 SHA-256 일치 |
| 구현 티켓 의존성 | 기존 30개 노드, 누락 참조·순환 없음 |
| 추가 검토 | SA-01~09 순서·중복 검사 통과, 9개 모두 열린 보완 사항 |
| 비밀 유출 검사 | 첨부 token과 일치하는 문서 내용 0건, private key marker 없음 |

검토 결과는 문서 수준이다. PostgreSQL race/성능·API·agent·실제 GPU·gateway 수용 시험을 실행하지 않았고 클러스터를 변경하지 않았다. 다음 작업은 SA-01~03부터 실제 설계 계약에 보완안을 반영하고 검토하는 것이다.

## v0.3 개발 저장소 정적 검증 — 2026-09-16

제품 저장소 platform 기준 설계/ADR 30개, 상대 링크 290개 존재, fence 균형을 확인했다. 제품 README까지 포함하는 scripts/check_design.py는 상대 링크 294개를 검사했다. 추적 ID 267개·FR 이름/우선순위 92개·AT 기준 56개·EX 기준 60개와 원본 handoff Markdown 11개 hash를 보존했고 기존 티켓 30개 의존성의 누락/순환은 없었다. 첨부 token과 동일한 문서 내용은 0건이었다.

이전 절의 ‘제품 시험 미수행’은 해당 v0.1/v0.2 시점 기록이다. 현재는 development-evidence.md에 기록한 19개 로컬 PostgreSQL/API/fake/CLI 시험을 통과했다. 실제 Kubernetes/GPU 시험은 여전히 수행하지 않았다.
