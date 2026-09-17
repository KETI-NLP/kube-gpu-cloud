# 권한·정책·시간·회계

2026-09-16 / 자체 제품 규칙의 상세 설계. 정책 수치·기간·운영 SLO는 미확정이다.

## 권한과 실행 경계

OIDC issuer+subject를 principal로 사용하고 team/project membership은 서버에서 평가한다. token의 임의 역할 문자열이나 사용자가 보낸 project_id만 신뢰하지 않는다. 자산·로그·usage·operation·event·checkpoint·endpoint에도 동일 객체 권한을 적용한다.

| 동작 | 연구자 | 팀 관리자 | 운영 담당 | 플랫폼 관리자 | 자동화 계정 |
|---|---|---|---|---|---|
| 조회/제출/자기 작업 취소 | 허용 프로젝트/자기 소유 | 위임 팀 범위 | 별도 제출 권한 필요 | 명시 위임 범위 | scope+project 제한 |
| 타 작업 취소/담당자 변경 | 별도 권한 | 팀 위임 범위 | 맡은 cluster/service + 사유 | 감사되는 운영 권한 | 기본 불가 |
| secret 사용 | use 권한 별도 | 자동 부여 안 됨 | 자동 부여 안 됨 | 읽기 원문 자동 부여 안 됨 | 명시 reference만 |
| quota/시간 변경 | 불가 | 상위 위임 상한 이내 | 기본 불가 | 조직 상한·revision·감사 | 기본 불가 |
| 설치/노드 drain/복구 | 불가 | 불가 | 별도 인프라 권한 | 제품 admin만으로 K8s admin 아님 | 불가 |
| 원장 정정 | 불가 | 요청 가능 | 증거 제출 | 별도 accounting.adjust 권한 | 불가 |

운영 bootstrap은 사전 지정 issuer/subject에 만료·1회용 nonce를 결합하고 DB CAS로 단 한 번 admin binding을 만든다. CLI는 API만 호출한다. 개발 신원은 격리 local profile에서만 가능하고 운영 profile+dev-auth 조합은 시작 실패로 처리한다. CLI OIDC device flow 또는 PKCE loopback은 IdP 능력 확인 후 선택한다. UI는 보안 cookie/session+CSRF, 자동화는 project 범위 단기 credential을 사용한다.

실행 namespace에 일반 사용자의 Pod/TrainJob/Execution 생성·patch·exec 권한을 부여하지 않는다. controller가 만든 자식 Pod도 admission에서 owner UID chain, template hash, service account, pool, 자원 상한, grant/epoch를 검사한다. raw nodeName/hostPath/privileged/hostNetwork/임의 toleration·queue·SA override를 허용하지 않는다. 승인된 관리자 template만 예외를 명시한다. RBAC·Pod 보안·NetworkPolicy·스토리지 ACL·admission을 함께 검증한다. 노드 SSH/root/컨테이너 socket을 사용자가 보유하면 이 정책의 우회 방지는 보장할 수 없으며 운영 전 이관/격리가 필요하다.

계정 비활성화는 신규 API 접근·grant/credential 갱신 즉시 거절을 원칙으로 한다. 이미 실행 중인 학습은 snapshot된 revoke 정책으로 checkpoint 후 중단한다. serving은 요청자 권한을 철회하고 운영 소유자 이관/별도 종료 절차로 최소 용량을 관리한다. 오프라인 token 검증의 철회 지연은 token TTL+허용 시각 오차로 상한을 명시한다; 무기한 캐시 갱신 금지.

## 계층 quota와 admission transaction

동시에 개인(tenant 전역)·과금 팀·프로젝트·pool/resource-type 한도를 검사한다. 다중 팀 사용자는 제출 프로젝트의 billing_team에 귀속되며 사용자 총량은 프로젝트/queue를 바꿔도 합산한다. 팀 이동이 과거 원장을 바꾸지 않는다. 예약과 실제 할당을 이중 합산하지 않도록 하나의 reservation이 Pending→Bound→Releasing→Released로 이동한다.

1. validate는 설명만 반환한다. 실제 quota를 예약하지 않는다.
2. Kueue가 선택한 workload의 admission 요청이 오면 [transaction-contract](transaction-contract.md)의 공통 순서(policy/authorization guards→workload/attempt→physical/quota/budget buckets→reservation)로 lock한다. 같은 종류의 bucket은 `(scope_type,id,resource)` 순으로 정렬한다. 후보 workload의 generation/desired를 이 transaction에서 확인한다.
3. `active_reserved + requested <= effective_cap`을 모든 자원에 검사한다. GPU·CPU·RAM와 sidecar/init/launcher의 실제 요청을 포함한다. 메모리에 읽은 잔액으로 승인하지 않는다. resource sum은 승인 spec_hash와 결합한다.
4. Reservation/Grant/Operation outbox/Audit를 같은 transaction에 생성한다. unique(attempt,admission_epoch)로 중복 요청을 합친다. budget을 쓰면 같은 transaction에서 reserve한다.
5. 로컬 실행 직전에 agent가 신선한 generation·policy·grant 유효성을 확인하고 child admission에 결합한다. 중앙 단절 중 아직 시작하지 않은 작업의 새 실행은 보류한다.
6. 승인 미소비 timeout은 로컬 실행의 미생성/실행 금지 fence를 확인한 뒤 반환한다. 단지 TTL 만료만으로 실행 가능 reservation을 반환하지 않는다. 실행이 있었거나 알 수 없으면 ReleaseUnknown으로 유지한다.

Kueue quota와 플랫폼 개인/프로젝트 한도는 다른 층이다. admission check는 Kueue quota 확보 뒤 실행되므로 장기 플랫폼 한도 대기로 queue 자원을 묶지 않도록 bounded timeout→Retry/재대기와 지연 사유를 연결한다. 플랫폼 transaction을 Kueue 변경과 원자 commit한다고 가정하지 않는다. [Kueue Admission Check](https://kueue.sigs.k8s.io/docs/concepts/admission_check/)

기본 몫·대여 가능분·최대 cap·전용 용량은 별도 필드다. 전용 serving/pool 용량은 학습 대여에서 제외한다. non-preemptible 작업을 회수 가능한 대여분에 묵시 배정하지 않는다. 같은 우선순위는 최초 대기시각을 유지하는 FIFO를 제안하고, 큰 gang의 장기 대기 경보·작은 작업 반복 우회 제한을 둔다. 실제 queue fairness·회수 순서는 Kueue 버전 PoC로 검증한다. 자동 선점이 checkpoint 보호를 우회하면 해당 자동 선점을 끄고 agent의 협조적 정리 완료 뒤 admission을 진행한다.

## 정책 충돌 결정표

| 조건 | 결정 | 보호/유예/실행 영향 |
|---|---|---|
| 보안 긴급 철회·하드웨어 위험 | 운영 중단 우선 | 최소 보호보다 우선, 저장 생략 가능·사유 감사 |
| 누적시간/활성 hard budget 만료 | 신규 grant 거절, bounded stop | 보호시간보다 우선, 유예 때문에 무제한 연장 불가 |
| 사용자 취소 | 최신 generation Cancel | 저장 정책 범위에서 유예; 자동 retry 금지 |
| 일반 quota 회수 | 최소 실행 보호/최근 재개 cooldown 검사 | checkpoint 완료 또는 유한 유예 후 전체 종료 |
| checkpoint 실패 | 마지막 정상본 보존 | 종료 요청이면 deadline 내 종료; 정상 실행 중이면 설정된 오류 정책 |
| collector 장애 | ETA Unknown·경보 | 이것만으로 전체 작업 중단 안 함; 최대시간은 계속 적용 |
| 개별 report 누락 | 초기 유예→경고→명시된 회수 정책 | heartbeat와 progress 분리, 전체 collector 건강 확인 |
| 정책 축소 | 신규 admission부터 새 revision | 기존 실행 즉시 강제 변경은 별도 영향 대상·사유·operation |
| 관측 불가 | 예약/소유권 유지 | 새 attempt·재배치·성급한 반환 금지 |
| serving 유휴 | 유지 | 학습 idle 회수 정책 적용 금지 |

## 시간 정의와 로컬 집행

`t_workload = measure(union(모든 attempt의 실제 자원 할당 구간))`. 병렬 rank를 합하지 않는다. 이미지 준비·통신·평가·checkpoint·반환 대기 중 자원이 점유되면 포함한다. queue quota 예약만 있고 Pod 자원 할당 전인 시간은 제외한다. 실패한 부분 준비도 실제 할당분은 포함한다. 순차 attempt의 소비가 누적되고 timeout/cancel로 최종 종료된 workload는 resume 불가; clone은 새 workload여도 사용자 기간 예산을 공유한다.

실제 할당의 초기 계측 기준은 healthy node에 바인딩된 Pod의 자원 request(장치 claim이 제공되면 그 증거 우선)다. 실제 연산률·CUDA 시작과 다르다. device UUID를 확보 못하면 pod resource claim으로 기록하고 정확도를 명시한다. interval start/end의 관측 오차를 보존한다. Pod API 삭제만으로 노드 프로세스 종료를 증명할 수 없으므로 [반환 계약](execution-contract.md)을 적용한다.

grant에는 prior_consumed_ms, remaining_ms, start_before, hard_stop_at, checkpoint_grace_ms, cleanup_grace_ms, policy_revision을 둔다. agent는 첫 할당 시 로컬 monotonic elapsed와 UTC anchor를 지속한다. 대기 중에는 사용시간을 소비하지 않지만 first-allocation 확인 전 start grant 만료 시 실행을 막는다. 재기동 때 기존 anchor/관측으로 소비의 보수적 상한을 복원하고 시계가 역행해도 남은 시간을 늘리지 않는다. clock 신뢰 불명확이면 신규 실행/연장 보류, 이미 실행은 저장된 보수적 deadline으로 중단 시도한다.

최대시간 도달 전에 checkpoint grace만큼 앞서 저장 요청을 시도한다. 강제 종료 시작은 hard deadline을 넘기지 않도록 하며 실제 device 반환 지연은 별도 `overrun_ms`로 기록·회계한다. cleanup 지연을 무료 또는 추가 허용 실행시간으로 처리하지 않는다. 전원/네트워크 단절에서 즉시 집행 보장은 없고 quarantine/Unknown을 유지한다. 시험 전 허용 overrun과 수집 오차를 ENV-07/10으로 고정해야 한다.

## 원장과 예산

자원시간은 `sum(quantity * allocated_duration)`; GPU-hour=GPU-ms/3,600,000. CPU/RAM은 별도 단위로 기록한다. 2개 GPU가 각각 60초 할당되면 workload 시간 60초, GPU 시간 120 GPU-second다. 첫 GPU 0~60초, 둘째 10~70초면 workload 70초/GPU 120초다. 실제 구간은 반개구간 [start,end)로 처리해 경계 중복을 막는다.

중복 allocation/release 이벤트는 unique key로 제거한다. 정산은 interval과 period 경계로 나눈 segment 단위에서 원장 append와 reservation 차감/해제를 한 transaction에 수행한다. 월 경계는 조직의 정산 timezone revision과 실제 UTC 경계를 함께 저장한다. GPU 환산표 revision은 실행 승인 때 고정한다. 원장 합계와 집계는 정기 대조하고 정정은 원본 entry를 참조하는 +/- 상쇄 entry로만 처리한다.

관측 불가 기간은 last_known_end 이후 상한 추정치를 Provisional로 표시하고 admission에는 보수적으로 반영한다. 사용자 확정 사용량과 추정량을 분리한다. 재연결 후 실제 증거가 오면 잠정 금액을 상쇄하고 확정 entry를 추가한다. 과거 invoice/월 마감 정정은 별도 권한·사유를 요구한다. 임의 실패 자동 환급은 없다.

FR-16 활성화 시 `available = limit - finalized - provisional - outstanding_reserved`에서 같은 소비를 두 칸에 중복 계상하지 않도록 reservation 소비 전환을 원자 처리한다. 첫 방식은 전체 잔여 최대시간×승인 자원 + bounded cleanup 예산을 보수 예약한다. 긴 작업의 과도한 묶음은 명시된 제약이며 후속 incremental grant는 짧은 유효기간·연장 transaction·단절 종료 시험 후 도입한다. 관측/종료 지연 때문에 무오차 금액 상한을 약속하지 않는다. 월을 넘는 grant는 다음 기간 한도도 확보하거나 경계 전 만료하도록 한다. grant 만료만으로 미반환 예산을 가용액으로 되돌리지 않는다.

## UR-01: kubeconfig 권한 발급 경계

사용자 후속 요청에 따라 [AccessLease](cluster-access.md)를 추가했다. kubeconfig namespace 설정은 권한 경계가 아니다. 기본은 object scope를 강제하는 gateway 조회용 접근이며 직접 Pod/TrainJob/Execution 작성 권한을 주지 않는다. 발급/갱신/회수에는 현재 membership·TTL·위임 상한·audience를 검사하고 UI 없이 CLI/API로 운영한다. lease 만료/권한 회수와 기존 GPU 작업 종료는 별도 정책·operation이다. namespace 단위 native RBAC만으로 개인별 작업 조회나 GPU-hour 제한을 구현했다고 판정하지 않는다.

## v0.2 혼합 pool·실행 창

GB10/TITAN pool과 mixed 시험 view가 동일 GPU를 중복 참조할 때 각각 별도 물리 quota를 부여하지 않는다. 공통 capacity domain 한도를 같은 admission transaction에서 검사한다. 초기 mixed gang 시험과 GPU serving 시험은 [테스트 배치](test-cluster-development.md)의 실행 창/최소 용량 규칙을 따른다. 정적 총량은 실제 free GPU나 시험 사용 허가가 아니다.

## UR-02: 내부 Credit 예산

사용자가 내부 사용 예산 방식의 Credit 차등 제한을 요청·확정했다. [상세 가격·예산 계약](credit-budget.md)에 자원별 rate version, 사용자/팀/project 기간 한도, 단일 payer wallet과 계층 roll-up, 원자 hold/정산·Unknown 보존·API/CLI·CR-01~05를 추가했다. 원시 사용량·동시 quota와 별개이며 현재 Credit 지급/차감은 구현되지 않았다. 원장 금액 정정은 [조사 계약](observation-investigation.md)의 자료 등록과 구분한다.
