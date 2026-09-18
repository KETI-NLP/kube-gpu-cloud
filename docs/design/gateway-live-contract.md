# v0.33 실제 두 사용자 접근 수용 — R-07b4-a

2026-09-18. [v0.32 gateway](kubernetes-gateway-contract.md)의 제한 kubeconfig 경로를 지정 테스트 클러스터의 실제 CPU Job/Pod와 연결한다. 운영 공개 gateway나 일반 Kubernetes 접근 수용은 별도다. 개발 호스트의 API/worker/agent/PostgreSQL과 실행 클러스터 workstation1을 구분한다. Python API/CLI만 사용하며 웹 UI를 요구하지 않는다.

## 구성과 변경

실행 계정과 읽기 계정은 별개다. 첨부 관리자 kubeconfig는 bootstrap에서 메모리로만 읽으며 agent/API에 전달하지 않는다. 새 namespace에 restricted PSA, CPU500m·RAM512Mi·Pod2·Job2·GPU0 quota, 기본 거절 NetworkPolicy를 둔다. 실행 SA는 고정 namespace의 CPU Job/Pod와 지정 namespace/node 신원 조회만, 읽기 SA는 고정 Job/Pod get/list와 namespace 신원 조회만 허용한다. NetworkPolicy의 실제 패킷 차단 수용은 이번 범위가 아니다.

두 사용자 alice/bob을 같은 프로젝트의 researcher로 설정하고 각각 고정 CPU250m/RAM256Mi·20초 작업을 제출한다. 최대 할당 시간은60초, node는 workstation1, 이미 캐시된 고정 digest 이미지다. 정상 agent 명령/관측/연속 ACK가 중앙 실행 객체의 실제 Job·Pod UID를 만든다. SQL로 가짜 실행 UID나 완료 시각을 주입하지 않는다. 목록 신원 확인에는 현재 owner/project, cluster/namespace UID, 기록된 객체 UID와 Pod controller Job UID가 모두 필요하다.

agent Transport에 `--ca-file`을 추가했다. HTTP loopback은 기존 개발 경로로 유지하고 HTTPS loopback은 명시 CA가 필수다. HTTPS+CA 누락과 HTTP+CA는 설정 오류다. 환경 proxy와 redirect는 사용하지 않는다. TLS 검증을 우회하지 않으며 잘못된 CA로는 인증 HTTP 요청이 전달되지 않는다. 원격 agent 주소·인증서 회전·mTLS·운영 OIDC는 미구현이다.

실제 apiserver의 typed list는 개별 항목의 kind/apiVersion을 생략한다. reader는 먼저 상위 PodList/v1 또는 JobList/batch/v1을 검증하고, **없는 항목 타입만** 상위 타입에서 보완한다. 명시적인 다른 타입/null, malformed 상태, 다른 UID/controller, 부분 목록은 계속 거절한다. metadata/status allowlist만 노출하며 spec/env/annotation/credential은 반환하지 않는다. API·DB schema026 및 기존 상태/승인/회계 모델은 바꾸지 않는다.

## 시험과 회계 규칙

| 단계 | 검증 기준 |
|---|---|
| 준비 | cluster UID/직접 CA/node UID·Ready·schedulable·이미지 cache·보수적 CPU/RAM 요청과 Pod 여유 확인; 새 inventory scan→관리자 검토→agent ACK→Clear |
| 실제 실행 | 두 작업 모두 Finished/Succeeded/ReleaseVerified, 중앙 실제 UID 증거4행; GPU0 |
| 소유권 | 두 사용자의 실제 kubectl 목록에 본인 Pod/Job UID만; 타인 Job 이름/attempt 거절 |
| 위임 | 관리자가 명시 승인한 project-observer lease로만 같은 프로젝트 타인의 작업 조회 |
| 장애 | 새 시험 DB 정지 중 기존 token 요청503, 정상 API 재시작 후 같은 유효 token200; node/network partition으로 계산하지 않음 |
| 회수·만료 | revoke ACK 이후 첫 새 kubectl 요청 거절을2초 이내에 관측; 단기 token 자연 만료401 및 만료 lease의 exec 재발급 거절 |
| UID 재사용 | 완료 증거 보존 후 journal 정리, 같은 Job 이름·다른 실제 UID의 suspended 교체 객체 생성; 새 Pod 실행 없이 목록 제외/이름 거절 |
| 발급 제한 | lease당60초 내10회 한도를 넘으면429 |
| 회계 불변 | 접근 시험 전후 reservation·allocation 원장·usage interval·Credit hold·조사 snapshot 동일 |
| 정리 | 관측 UID DeleteOptions, 자체 terminal-evidence finalizer만 UID/resourceVersion CAS로 해제; 충돌 제한 재시도; 생성 자원404 및 전용 SA token401 |

Credit은 실제 결제 없는 내부 예산이다. 새 시험 DB에400,000μC를 배정하고 tenant/project/team/두 principal 예산을 설정한다. CPU250m에1μC/ms 요율, GPU/메모리 가격0, cleanup 예약30초로 실행한다. 최종 확정 CPU 원장/250과 최종 hold 금액/프로젝트 차감을 대조하며 hold·열린 interval·부채가 없어야 한다. 과거 Credit 잔액·Unknown interval과 합산하지 않는다.

회수2초는 **이 개발 환경에서 revoke 응답 뒤 첫 새 kubectl 호출이 거절될 때까지의 수용 상한**이다. 분산 시스템의 보편적 보장, 열린 stream의 최종 byte 차단 시간, p99 운영 SLO로 해석하지 않는다. 현재 watch/log/exec/attach/write는 거절한다.

## 재현과 실패 보존

자동 일반 pytest는 클러스터를 변경하지 않는다. 실제 검증은 다음 도구를 명시 실행한다. 짧고 존재하지 않는 전용 디렉토리를 사용한다. 도구는 PostgreSQL Unix socket의107byte 상한을 원격 변경 전에 검사한다.

```bash
.venv/bin/python scripts/validate_gateway_live.py \
  --kubeconfig /absolute/path/to/authorized-test-kubeconfig.yaml \
  --directory .local/access-live-new
```

[여정](../../scripts/validate_gateway_live.py)과 [scope 관리](../../scripts/gateway_live_scope.py)는 임시 DB·전용 SA token·별도 gateway TLS 인증서를 만든다. 성공한 새 DB만 삭제한다. 실패하면 해당 새 DB/journal을 중지 상태로 보존하고 자원을 정리한다. API·worker·agent를 중지하고 제품/agent/SA token과 issuer/TLS private key를 지운다. credential 없는 kubeconfig와 공개 CA·sanitized 결과·정리 기록을 남긴다. 실패 중 정산이 미확인이라면 물리 정리만으로 DB 사용량을 확정하지 않는다. 기존11개 역사 DB는 시작하거나 migrate하지 않는다.

첫 실제 여정에서는 두 CPU 실행/정산 후 목록 타입 검증에서 실패했다. 객체 정리 중 resourceVersion 경쟁도 발생해 기록된 UID의 자체 finalizer 해제를 재시도했다. 두 번째 준비에서는 긴 Unix socket 경로로 DB 시작이 실패했으며 workload를 제출하지 않았다. 세 번째 여정은 소유권·위임·DB/API 복구·회수·만료까지 통과했으나 교체 시험 도구에도 목록 항목 타입 생략 가정이 남아 실패했다. Job 생성 타입을 고정하고 별도 회귀 검사를 추가했다. 이 기록을 성공으로 덮어쓰지 않는다. 수정 뒤 최종 여정과 전체 정리 결과는 [개발 증거](development-evidence.md)와 [검증 JSON](../evidence/gateway-live-2026-09-18.json)에 기록한다.

## 후속 구현 티켓

| 티켓 | 구현 전 결정/검증 기준 |
|---|---|
| R-07b4-b1 stream 계약 | snapshot 권한/UID gate 재사용; watch/log별 allowlist, 재인가 간격·절대 연결 수명·읽기 timeout·buffer byte 상한·느린 소비자 종료·회수시 buffer 폐기·DB 장애 차단을 수치로 확정. 제품 token/SA를 upstream query/header에 혼합하지 않음 |
| R-07b4-b2 stream 구현 | 별도 transport로 watch/log를 연결하고 API/CLI capability를 실제 지원 범위에 맞춤. 타인/UID 교체/중간 회수/토큰·provider 만료/DB 단절/느린 소비자 시험. 운영 SLO와 로컬2초 관측을 분리 |
| R-07b5 운영 접근 | 공개 endpoint/CA·OIDC·발급/회전·외부 restore anchor·HA/부하·history retention을 별도 수용. 미확인 운영 정보를 추정하지 않음 |

범용 학습·실제 멀티노드 추론·자동 선점·mandatory ETA 보고·partition/독립 deadline도 후속이며, 제한 조회 수용으로 완료 처리하지 않는다.
