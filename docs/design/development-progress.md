# 전체 개발·테스트 진행 현황 — v0.239

v0.239: **[owner-mediated exact scope operator](release-pilot-scope-owner-operator-v0239.md)를 구현했다.** 제품 SA 권한을
확대하지 않고 DB의 단일 승인 command, 재렌더된 manifest/path/hash, current subject/cluster와 UID를 고정해 기존 scope
worker만 구동한다. kubeconfig는 private FD/Unix socket 밖으로 복사하지 않고 exact path·GET/POST/DELETE만 허용한다.
로컬 기존+신규29/29과 actual pilot subject/cluster GET1회가 통과했으며 actual mutation은0이다. 전체267파일
**5,184/5,184**도 통과했다. 다음은 제품 API가 만든 CPU scope의 실제 11객체→route→사용자 LWS와 기존 중앙 정산 여정이다.

아래는 이전 단계 기록이다.

# 전체 개발·테스트 진행 현황 — v0.238

v0.238: **[scope provisioner 신원 격리](release-pilot-scope-identity-v0238.md)를 구현·실측했다.** automount-off 전용 SA를
bundle/updater에 넣고 scope worker를 API/user-serving route 신원과 분리했다. 실제 제품 Deployment4개는 Available/
restart0이고 새 token의 namespace·Queue·RBAC와 위험 경계 SSAR는34/34 거부다. 자동 만료 없는 cluster-wide create
ClusterRole은 정책 검토에서 거절돼 dry-run/create0이며 scope/LWS/DB/회계 write도0이다. 집중9/9와 전체265파일
**5,175/5,175**가 통과했다. 다음은 owner credential을 제품 Pod에 위임하지 않는 중앙 DB exact-plan one-shot operator와
실제 CPU 사용자 여정이다.

아래는 이전 단계 기록이다.

# 전체 개발·테스트 진행 현황 — v0.237

v0.237: **[route API 전송과 최소권한 수명주기](release-pilot-route-authority-v0237.md)를 구현·실측했다.** current
Kubernetes Service/EndpointSlice egress와 namespace CA projection·CAS updater를 추가하고, 실제 projected SA token으로
29개 SSAR를 부여16/거부13→회수29거부→복원16/13→최종 정리29거부까지 검증했다. 임시 LWS/Pod/StatefulSet과
DB/회계 write는0이며 API/serving worker3개는 Ready/restart0이다. 집중12/12, 전체 **5,175/5,175** 통과이며 결과는
[현재 상태](status.md)와 [증거](../evidence/release-pilot-route-authority-v0237-2026-09-28.json)를 따른다. 실제 제품 scope의
route 권한·CPU user LWS·진행/ETA·중지/정산, GPU와 P3는 다음 필수 범위다.

v0.236: **[pinned OIDC와 실제 API/CLI 사용자 여정](release-pilot-oidc-cli-v0236.md)을 구현·실측했다.** 시험 issuer의
public-only JWKS, pinned CA verifier, signing key/token cluster 미반입, static route token 제거와 projected token rotation,
기존 Secret CAS 갱신을 구현했다. offline image actual import/CPU smoke 뒤 operator·user OIDC, project/Credit 조회,
invalid-token 거절을 실제 통과했다. DB NetworkPolicy selector 회귀도 실제 발견·보정해 최종 runtime/issuer restart0이다.
현재 전체 로컬 회귀는 263파일·5,169/5,169 통과했다. route RBAC과 user LWS/진행·ETA/중지·정산/제한 kubeconfig,
지원 GPU, managed DB/P3는 남는다.

아래는 이전 단계 기록이다.

# 전체 개발·테스트 진행 현황 — v0.235

v0.235: **[전용 Kubernetes pilot DB와 runtime](release-pilot-kubernetes-database-v0235.md)을 구현·실측했다.**
current controller pin과 offline image를 사용해 새 namespace의 TLS/SCRAM PostgreSQL+Longhorn PVC, schema061,
기존 Credit/원장 bootstrap/replay, API와 worker3개, rollout restart, DB outage live200/ready503/복구를 검증했다.
managed DB/P3와 시험 issuer·최소권한 route token을 사용하는 실제 API/CLI 사용자 여정은 남는다.

아래는 이전 단계 기록이다.

# 전체 개발·테스트 진행 현황 — v0.96

v0.96: **[사용자 추론 실행 범위 내구 provisioning](serving-scope-provisioning.md)을 로컬 구현했다.** schema056과 운영자 API/Python/CLI·분리 worker가 결정적 dry plan, exact path/spec hash/owner UID, apply/reconcile/delete, 단계별 실패·응답 유실·worker lease 복구, TTL cleanup을 보존한다. API 실행 SA와 무권한 workload SA, restricted namespace를 분리한다. 사용자 PVC/PV/Secret과 controller/webhook은 소유/삭제하지 않고, 실행/반환 미확정 group은 회수를 차단하며 회계/Credit을 쓰지 않는다. 합성 Kubernetes와 새 임시 DB 검증이며 cluster-scoped RBAC를 실제 적용하지 않았다. 다음 독립 티켓은 P2-A1/A2다. [현재 상태](status.md)를 따른다.

아래는 이전 단계 기록이다.

# 전체 개발·테스트 진행 현황 — v0.95

v0.95: **[사용자 추론 engine profile 내구 registry](serving-engine-profile-registry.md)를 구현했다.** schema055와 운영자 API/Python/CLI가 불변 generation·현재 승인/lease·로컬 CA catalog hash를 보존한다. 기존 backend 승인에 profile generation/hash와 양 rank witness를 pin하고 issue/result에서 재검사한다. 무재시작 게시, CAS·철회/만료·CA drift·private fallback 차단, 호출 중 교체 Withheld를 새 임시 DB에서 검증했다. 실제 cluster/GPU 수용은 아니며 P1은 열려 있고 다음 독립 티켓은 P2-R2다. [현재 상태](status.md)를 따른다.

아래는 이전 단계 기록이다.

# 전체 개발·테스트 진행 현황 — v0.94

v0.94: **[사용자 LWS 관측 source·내구 원문·head/ACK 연결](user-serving-observation-links.md)을 구현했다.** schema054와 API/Python/CLI가 현재 user-lws group/rank를 기존 NRI observation source/session/receipt/head/archive에 불변 연결한다. O3 사전 assessment는 runtime-only 링크의 누락 capability를 표시하고 usage/release projection을 만들지 않는다. 관련 고유572시험 통과(신규20), 전체3,790개는 수집만 했다. Ruff/format588파일·mypy362소스·OpenAPI/268요구/원본11hash·7wheel/427source/data를 확인했다. 합성 로컬 검증이며 실제 callback·allocation/fence/release/GPU 수용은 아니다. 다음 티켓은 P1-O3 적격 source validator/기존 정산 연결이다. [현재 상태](status.md)를 따른다.

아래는 이전 단계 기록이다.

# 전체 개발·테스트 진행 현황 — v0.93

v0.93: **[사용자 LWS 자원량·UID 이력과 중앙 Credit 정산](user-serving-metering.md)을 연결했다.** CPU-only/GPU 승인 자원에 맞춘 사용량, 누락·지연·중복 보고와 독립 승인/원자 반환을 검증한다. 합성 증거 시험이며 실제 독립 관측/fence·GPU 정산 수용은 남는다. **[첫 팀 사용판의 완료 기준](pilot-release-plan.md)을 P1 추론 완결 → P2 설치/사용자 여정 → P3 배포 수용으로 고정했다.** [현재 상태](status.md)의 증거와 미완료 경계를 따른다.

아래는 이전 단계 기록이다.

v0.92: **[진행 중 요청 drain·현재 의존 객체/양 rank 관측·재시작 복구](user-serving-drain-recovery.md)를 구현했다.** API/Python/CLI의 불변 drain 기한, 새 호출 차단·기존 호출의 조건부 완료와 worker 중지를 연결한다. 권한 철회·기한·graph 이상은 즉시 중지가 우선하며 전송된 Credit은 독립 반환 증거 전까지 Unknown이다. [현재 상태](status.md)에서 실제 검증과 남은 범위를 확인한다.

아래는 이전 단계 기록이다.

v0.91: **[내구 placement 승인 registry·API/Python/CLI](serving-placement-registry.md)를 연결했다.** 승인 세대 CAS·불변 이력·철회·기한/승인자 재검사와 원자 quota/Credit 준비를 지원한다. 프로필 등록 뒤 API 재시작 없이 실행 준비하며 철회는 기존 중지 경로로 이어진다. graceful drain·독립 사용량/전체 반환/GPU 정산과 운영 배포는 남으며 [현재 상태](status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.86: **[사용자 LWS 실행 어댑터·현재 의존 객체/webhook 검사](user-serving-runtime.md)를 구현하고 실제 두 노드 CPU 통신을 확인했다.** 양 rank 계산20/60, 응답 유실·중복 생성/타 UID 삭제 방지와 전용 scope 회수를 검증했다. 공개 start·인증된 HTTP gateway·사용자 GPU/Credit 실측은 남으며 [현재 상태](status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.85: **[사용자 LWS 추론 명세·API/CLI·원자 quota/Credit 예약·compiler·내부 그룹 준비](user-serving-contract.md)를 연결했다.** 현재 정책/권한 재검사, 미전송 중지/반환과 전송 불확실성의 Unknown 보존을 검증한다. 공개 start·사용자 gateway·실제 LWS/GPU 수용은 남으며 [현재 상태](status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.84: **[일반 사용자 두 GPU 학습·checkpoint 저장·복원](user-gpu-checkpoint-live-validation.md)을 실제 CUDA/NCCL로 수용했다.** 양 rank baseline/복원1.875, 잔여41초, SDK 보고/Restorable·전체 반환과 GPU/CPU Credit267,000μC를 대조했다. 사용자 LWS 추론·운영 OIDC/배포/HA·장기 실행은 남으며 [현재 상태](status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.83: **[OIDC 제공자 독립 인증](oidc-access-token-contract.md)과 [사용자 CPU checkpoint 실제 저장·복원](user-checkpoint-live-validation.md)을 연결했다.** 서명·명시 신원 매핑·현재 권한 검사와 CLI 인증을 검증했고, 두 노드의 baseline/save/restore·SDK 보고·잔여41초·Credit을 수용했다. 첫 DNS 지연 동반 timeout은 보존하고 ClusterIP rendezvous로 보완했다. 실제 SSO·사용자 GPU 학습/추론·운영 배포/HA는 남으며 [현재 상태](status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.82: **[사용자 학습의 종료 판정·실제 CPU 장애/재시작](user-training-fault-validation.md)을 보완했다.** 취소·기한 초과·rank1 예외·시작 확인 후 agent 재시작을 전체 반환/보고/Credit까지 검증했다. 조기 재시작의 StartWindowExpired는 별도 실패 경계로 보존했다. GPU·CSI checkpoint·운영 장애/HA 수용은 남으며 [현재 상태](status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.81: **[일반 사용자 CPU 멀티노드 학습 수용](user-training-live-validation.md)을 완료했다.** 실제 Volcano·torchrun/DDP/Gloo로 두 사용자 입력의 수치 결과, SDK 보고 ACK·retirement, 전체 반환과 CPU Credit 정산을 검증했다. 초기 실패를 포함한 전용 scope4개를 정리했다. 실제 GPU·CSI checkpoint·장애 조합·실행 중 ETA 수용은 남으며 [현재 상태](status.md)를 따른다.

아래는 이전 단계의 기록이다.

v0.80: **[사용자 checkpoint·명시 복원](user-checkpoints.md)을 SDK/agent/API/Python/CLI에 연결했다.** 양 rank manifest·진척·종료 증거를 결합하고, 새 자식 작업에 남은 시간·현재 정책·quota/Credit을 다시 적용한다. 중앙은 artifact bytes를 직접 읽지 않으며 복원 SDK가 재검증한다. 실제 CSI·torchrun/GPU 수용은 남는다. [검증 JSON](../evidence/user-checkpoints-2026-09-21.json)과 [현재 상태](status.md)를 따른다.

아래 버전 설명은 당시 이력이다.

v0.79: **[사용자 학습 SDK·collector·ETA](user-training-reporting.md)를 API/Python/CLI에 연결했다.** 명시적 reporting route, rank 신원 고정, 내구 ACK·종료 watermark·만료/보존을 지원하며 보고는 quota/Credit/실행 기한을 바꾸지 않는다. 실제 torchrun/CSI/GPU와 checkpoint/restore는 후속이다. [검증 JSON](../evidence/user-training-reporting-2026-09-21.json)과 [현재 상태](status.md)를 따른다.

v0.78: **[사용자 학습의 rank별 저장소·Secret](user-training-references.md)을 API/CLI·route 선택·실행·취소·회계에 연결했다.** 공유 mode와 양 rank 권한·UID를 검증하고 참조/출력은 삭제하지 않는다. 초기 실패의 양 rank 미실행 반환도 보완했다. SDK/checkpoint는 [후속 계약](user-training-reporting-plan.md)이며 legacy 보고 우회 등록을 차단한다. 실제 CSI/GPU 수용은 남는다. [검증 JSON](../evidence/user-training-references-2026-09-20.json)을 따른다.

v0.77: **[사용자 멀티노드 학습 API·quota/Credit 연결](user-training-execution.md)을 구현했다.** 전용 training route·공개 API/Python/CLI·불변 attempt/rank 신원·양 rank 사용 구간/전체 반환·내부 Credit 정산과 migration046을 연결했다. 제한된2노드·60초·참조/report/checkpoint 없는 범위이며 실제 torchrun/GPU 수용은 남는다. [검증 JSON](../evidence/user-training-execution-2026-09-20.json)과 [현재 상태](status.md)를 따른다.

v0.76: **[사용자 torchrun 학습 실행 커널](user-training-kernel.md)을 구현했다.** Volcano Queue/PodGroup·두 rank의 suspended 생성 barrier·조건부 활성화·전체 중지·자원 구간 집계·재시작/UID 정리를 연결했다. 공개 runtime 등록/start 및 중앙 quota/Credit 정산은 아직 연결하지 않았고422 차단을 검증한다. 다음은 UW-TRAIN-API/ACCOUNT를 함께 연결하는 작업이다. 실제 클러스터/GPU 실행0이며 [검증 JSON](../evidence/user-training-kernel-2026-09-20.json)을 따른다.

v0.75: **[명시적 CPU agent route와 기존 Volcano agent 공존](agent-routing.md)을 구현했다.** pool·아키텍처·참조 권한·기한으로 유일 후보를 선택하고 agent/config 신원을 attempt·grant에 고정한다. 중복 후보/비활성·만료·설정 불일치를 거절하고 임의 재전송을 막는다. 운영자 route 초안/등록 CLI와 migration045를 추가했다. 실제 storage 수용은 Longhorn 전제 확인 후 진행하며 일반 torchrun 연결은 다음 단계다. [검증 JSON](../evidence/agent-routing-2026-09-20.json)을 따른다.

v0.74: **[공용 계약 분리·사용자 CPU 저장소/Secret 실행](user-cpu-references.md)을 구현했다.** 기존 domain Pydantic 의존7개를 제거하고 모델31개의 호환 경로/Schema를 보존했다. 운영자 PVC/PV UID·Secret UID/버전/key 매핑, 생성·활성화 전 검사와 비파괴 정리를 연결했다. 실제 mount/Secret 수용과 일반 Volcano 학습·다중 agent 선택은 후속이다. [검증 JSON](../evidence/user-cpu-references-2026-09-20.json)을 따른다.

v0.73: **[일반 사용자 CPU 실행](user-cpu-execution.md)을 실제 테스트 클러스터까지 연결했다.** API/CLI 시작·현재 권한/정책·quota/Credit·suspended Job 활성화/복구·취소/기한/정산을 구현했다. 실제 사용자 프로그램2개와 취소/시간 초과를 수용했고 최종4건의 보류0·Credit6,250μC·GPU0·자원 정리를 확인했다. 범위는 single-node CPU≤60초·참조 없는 container-v1이며 일반 Volcano/스토리지/추론 연결은 후속이다. 기존 도메인 Pydantic 의존성 경계 실패1건(변경 전과 동일)은 ARCH-01로 별도 보완한다. [검증 JSON](../evidence/user-cpu-execution-2026-09-20.json)을 따른다.

관련 고유184시험의 최종 결과 통과(신규39개·기존145개), 전체2,851개 수집. ruff/format458파일·clean mypy295소스·7wheel349자료·기존42migration/45고정자료/registry48개 보존을 확인했다. 전체 suite/원격 CI는 아니다.

**사용자 명세→오프라인 compiler→서버 제출/정책/사전 점검→원자 quota·내부 Credit 예약/취소/만료 회수까지 구현됐다.** [UW-03b1 계약](user-workload-reservations.md)은 실행 전 회계 준비이며 `execution_enabled=false`다. API/Python/CLI와 worker를 연결했고 기존 학습·추론과 같은 용량·예산을 경쟁한다. Unknown은 보류하며 GPU 사용량을 만들어 청구하지 않는다.

검증 결과는 [증거 JSON](../evidence/user-reservations-2026-09-20.json)과 [현재 상태](status.md)에 기록한다. migration043·7wheel을 준비했다. 클러스터/GPU0, 과거DB23개 시작/migrate0이다. 전체 suite/원격 CI 또는 운영 설치 수용은 아니다.

다음은 UW-02b/03b2 인증된 live UID/권한 resolver·실행 coordinator·생성 intent/UID journal·활성화 기한·전체 rank 수명/물리 반환/정산이다. 관리형 추론과 OIDC/HA는 별도 남는다. 제품 전체 완료율로 환산하지 않는다.

---

# 전체 개발·테스트 진행 현황 — v0.71

관련 고유268시험 최종 통과(기존231+신규37), 전체2,812개 수집. ruff/format455파일·clean mypy293소스·7wheel346자료를 확인했다. migration042와 API8개 추가, 기존41migration·45고정자료·API 기존 component 보존. 전체 suite/원격 CI는 아니다.

[UW-03a 서버 정책·불변 제출](user-workload-submissions.md)을 구현했다. 사용자 명세를 운영자 정책과 비교해 저장하고 API/Python/CLI로 목록·요약·원문·현재 quota/내부 Credit 사전 점검·취소를 제공한다. 소유자/manager 접근 제한과 멱등·동시성·철회·불변 이력·감사 rollback을 실제 임시 DB/HTTP/CLI로 검증했다. [검증 기록](../evidence/user-submissions-2026-09-20.json)에 초기 fixture/기대값 수정과 최종 결과를 남겼다.

**사용자 명세→오프라인 compiler→서버 제출/정책/사전 점검까지 구현됐다. 일반 원자 예약·실행·정산은 미연결**이다. AwaitingAdmission은 저장된 의도이고 기존 fake/trial worker가 실행하지 않는다. 사전 점검 통과도 admission_ready=false이며 예약/청구하지 않는다. cluster/GPU0, 과거DB23개 시작/migrate0이다.

다음 UW-02b/03b는 live UID/권한 resolver, 일반 coordinator·quota/Credit 원자 예약, 생성 intent/UID journal·실행 직전 기한·전체 rank 수명/반환을 묶어서 진행한다. SDK/checkpoint/LWS 일반 실행·실제 GPU·관리형 추론/운영 gate는 [현재 상태](status.md)를 따른다. 제품 전체 완료율로 환산하지 않는다.

---

# 전체 개발·테스트 진행 현황 — v0.70

검증: 관련 고유226시험 통과(신규75개), 전체2,775개 수집. ruff/format448파일·clean mypy287소스·7wheel339자료·기존41migration/45고정자료·OpenAPI 보존을 확인했다. 전체 suite/원격 CI는 아니다.

[UW-02a 일반 작업 compiler](user-workload-compiler.md)를 구현했다. 사용자 WorkloadSpec을 단일 컨테이너 또는 Volcano 멀티노드 학습 Job/PodGroup·rendezvous·NetworkPolicy로 변환하며 이름/UID·rank·자원·기한·볼륨/Secret을 결합한다. 선택 snapshot 대조와 별도 운영자 CLI/0600 출력 파일을 제공한다. 모든 Job은 suspended, 상태는 CompiledSuspendedNotAdmitted다.

신규75시험과 기존 CPU/Volcano/checkpoint 회귀를 통과했다. snapshot은 live 권한이나 원자 참조 pinning이 아니며 실제 torchrun/Kubernetes/GPU 시험은 하지 않았다. [검증 기록](../evidence/workload-compiler-2026-09-20.json)에 초기 fixture·타입 오류 수정 및 sandbox DB socket 재검증을 남겼다. cluster/GPU0, 과거DB23개 시작/migrate0이다.

**사용자 명세 → 오프라인 실행 계획까지 구현됐고 일반 제출/실행·정산은 미연결**이다. 다음은 UW-02b/03 불변 revision/API·현재 권한/quota/Credit admission·생성 intent/UID journal·실행 직전 기한 재계산·전체 rank 취소/반환이다. SDK/checkpoint/LWS 일반 compiler와 실제 GPU/운영 gate는 [현재 상태](status.md)를 따른다. UW-02 전체 또는 제품 완료율로 환산하지 않는다.

---

# 전체 개발·테스트 진행 현황 — v0.69

검증: 관련 고유148시험 통과(신규92개), 전체2,700개 수집. ruff/format442파일·mypy283소스·7wheel335자료·기존41migration/45고정자료·OpenAPI 보존을 확인했다. 전체 suite 재실행·원격 CI는 아니다.

[UW-01 사용자 작업 계약](user-workload-contract.md)을 새 공용 contracts 패키지·Python client·오프라인 CLI로 구현했다. 사용자가 image/코드/model/argv/data/자원을 선택하며 로컬 policy scope/grant/상한·adapter capability와 정수 자원시간을 비교한다. [예제](../../examples/user-workloads/README.md)2개를 제품 코드 수정 없이 처리했다. [검증 기록](../evidence/user-workloads-2026-09-20.json)을 따른다.

실제 localhost 기존 CLI/worker·quota/Credit 회귀와 서버 없는 wheel CLI를 확인했다. standalone 의존성의 최초 cache 부족은 기존 lock/RECORD 검증 dependency 재사용으로 검증했으며 신규 온라인 설치 시험은 아니다. 새 workspace package 외 registry48개 lock·기존41migration·45고정자료·OpenAPI 불변이다. cluster/GPU0, 과거DB23개 시작/migrate0이다.

**일반 작업 제출/실행은 아직 미연결**이다. policy snapshot은 live authorization이나 quota 가용량이 아니며 결과는 DraftValidatedNotAdmitted다. 다음 큰 묶음은 UW-02 compiler/runtime binding → UW-03 API/client/CLI·현재 권한/quota/Credit·취소/반환 연결이다. UW-04 actual GPU 및 관리형 추론 측정/내구 fence·운영 gate는 [현재 상태](status.md)를 따른다.

---

# v0.68 이력

검증: 관련 고유252시험 최종 통과(신규81개), 전체2,608개 수집. ruff/format436파일·mypy278소스·6wheel330자료·기존41migration/고정45파일·OpenAPI 보존을 확인했다. 전체 suite 재실행·원격 CI는 아니다.

[사용자 정의 작업](user-workloads.md)에서 사용자 코드·모델·데이터 선택과 플랫폼 정책/실행 adapter를 분리했다. 고정 trial profile은 현재 구현 제한이며 UW-01~04 일반 제출·컴파일·admission/API·실제 수용은 후속이다. 일반 batch에 tensor 관측을 필수화하지 않는다.

[rank별 tensor 측정 core](tensor-measurement-contract.md)는 실제 CPU byte stream·load/update barrier·실패/unloaded·worker epoch/generation, 모델 파일/논리 bundle/각 rank hash 분리, v2 서명 관측·재관측/현재 정책 대조와 offline CLI를 구현했다. 1/2/4 rank CPU bytearray/struct와 합성 identity/signer 검증이다. [최종 증거](../evidence/tensor-measurement-2026-09-19.json)를 따른다.

sandbox socket 차단의 초기 fixture error96은 허용된 임시 DB/localhost에서 동일252시험 재실행으로 해소했다. 실제 cluster/GPU0, 과거DB23개 정지·기존41migration/고정45자료·OpenAPI 불변이다. 실제 PyTorch/vLLM adapter·원격 signer·독립 layout·v2 provider·generation lease/내구 fence·GPU 추론·운영 gate는 미완료다.

다음 큰 묶음에 UW-01 사용자 작업 schema/validation/CLI를 포함하고 measurement-engine 및 R-04c3b4c를 별도 이어간다. [현재 상태](status.md)와 [workstation1 건강/새 UID](workstation1-rebuild-handoff.md)를 확인한다. v0.57 실제 Volcano 학습/checkpoint 이력과 이번 로컬 수용을 구분하며 제품 완료율로 환산하지 않는다.

---

# v0.67 이력

검증: 관련 고유171시험 최종 통과(신규72개), 전체2,527개 수집. ruff/format429파일·mypy272소스·6wheel324자료·기존41migration/고정45파일·OpenAPI 보존을 확인했다. 전체 suite 재실행·원격 CI는 아니다.

R-04c3b4b-transport [전용 reader·observer provider](serving-provider-contract.md)를 구현했다. 고정 TLS/pin·분리 credential·전용 SA/37권한 전후 검사·미설치 RBAC·offline CLI/probe를 기존 witness/catalog/등록/호출에 연결했다. [최종 증거](../evidence/serving-provider-2026-09-19.json)는 실제 localhost TLS·임시 DB와 합성 runtime 측정의 제한 수용이다.

전송 전 회수 차단·전송 후 Unknown/결과 보류·중복 전송 금지·회계 불변·DB 잠금 경계를 검증했다. 초기 시험 서버 종료 대기와 실행 중 policy/CLI 버전 불일치는 수정/재실행 후 미해결 실패0이다. 실제 cluster/GPU0, 과거DB23개 정지 유지, API/migration 추가0이다.

실제 모델 측정 observer·내구 request fence·외부 epoch/철회 대조·처리량·실제 GPU 추론은 남는다. 다음은 논리 모델/파일 lock/rank tensor shard를 구분한 측정 계약/hook과 ingress tombstone이다. 실제 GPU는 [workstation1 건강/새 UID](workstation1-rebuild-handoff.md) 이후이며 Volcano 학습/checkpoint v0.57의 실측 수용과 구분한다. 기본 실행/복구 gate는 비활성이며 전체 제품 완료율로 환산하지 않는다.

---

# v0.66 이력

검증: 관련 고유371시험 최종 통과(신규82개), 전체2,455개 수집. ruff/format422파일·mypy267소스·6wheel319자료·기존41migration/고정45파일·OpenAPI 보존을 확인했다. 전체 suite 재실행·원격 CI는 아니다.

R-04c3b4a [독립 live witness·전체 UID graph](serving-witness-contract.md)의 로컬 검증기·회수 latch·offline CLI를 기존 catalog/등록/호출에 연결했다. 실제 임시 DB·loopback TLS에서 신규82시험을 통과했고 기존 권한/Unknown/복구/Credit 경계를 회귀 검증했다. [최종 증거](../evidence/serving-witness-2026-09-19.json)는 합성 runtime 측정/서명의 제한 수용이다.

실제 GPU observer·전용 reader 권한·외부 key/epoch 대조·내구 request fence의 운영 수용은 남는다. 기본 serving/launch/recovery gate는 닫혀 있다. 실제 cluster/GPU0, 과거DB23개 정지 유지, 새 API/migration0이다. 초기 TLS namespace fixture 오류6건은 수정 후 관련 통합을 재검증했고 미해결 시험 실패는 없다.

다음은 R-04c3b4b 실제 측정 observer/reader·외부 epoch와 R-04c3b4c 엔진 내구 fence capability다. 실제2노드 GPU 추론은 [workstation1 건강/새 UID gate](workstation1-rebuild-handoff.md) 후 수용한다. Volcano 학습/checkpoint v0.57 실제 수용과 구분하며 allocation 반환·OIDC/HA/ETA·외부 rollback/retention은 미완료다. 전체 제품 완료율로 환산하지 않는다.

---

# v0.65 이력

검증: 관련 고유259시험의 최종 결과 통과(신규45개), 전체2,373개 수집. ruff/format415파일·mypy262소스·6wheel314자료·기존40migration/고정45파일·기존 OpenAPI 보존을 확인했다. 전체 suite 재실행·원격 CI는 아니다.

R-04c3c [독립 요청 종료·복구](invocation-recovery-contract.md)를 구현했다. 별도 서명 domain·불변 원래 요청/등록/Pod/epoch 결합, 최근성·sequence chain·commit 전 권한 대조, 원자 receipt/slot 해제를 API/Python/CLI에 연결했다. Unknown/Withheld·동일 key 재전송 금지와 Credit/원장은 보존한다. [최종 증거](../evidence/invocation-recovery-2026-09-19.json)는 임시 DB/실제 HTTP·합성 외부 fence의 제한 수용이다.

schema037~040 upgrade,040의 미확정 상태 backfill, restore·late sender/response·동시 수용·audit rollback을 검증했다. 초기 scoped-admin 시험 준비 데이터의 membership revision 오류를 수정하고 경계8시험을 재검증했다. 실제 클러스터/GPU0, 과거 DB23개 정지 유지다.

실제 lookup/cancel/fence provider와 독립 live witness가 없어 기본 복구/실행 gate는 닫혀 있다. 다음은 이 provider들의 운영 수용/철회·외부 key/epoch 경로다. 실제 GPU 추론은 [노드 건강/새 UID gate](workstation1-rebuild-handoff.md) 이후다. Volcano 학습/checkpoint v0.57 수용과 구분하며 GPU allocation 반환·OIDC/HA/ETA·외부 rollback/retention 수용은 남아 있다.

---

# v0.64 이력

검증: 관련 고유264시험 통과(신규91개), 전체2,328개 수집. ruff/format407파일·mypy256소스·6wheel307자료·기존40migration/고정45파일·OpenAPI 보존을 확인했다. 전체 suite 재실행·원격 CI는 아니다.

R-04c3b3 [수용 자료 검증·파일 catalog·offline 검토](serving-catalog-contract.md)를 구현했다. 신뢰 검토자 서명/epoch·현재 승인 bundle·원본·config/UID/CA/credential 결합, 호출 전후 재검증과 새 검토 후 재등록을 기존 API/권한 흐름에 연결했다. [최종 증거](../evidence/serving-catalog-2026-09-19.json)는 임시 DB와 실제 loopback TLS의 합성 서명 fixture 검증이다.

실제 GPU acceptance·운영 live witness provider가 없어 기본 활성화는 차단한다. 서명은 신뢰한 검토자의 증언이며 실제 GPU 연산/물리 취소·반환의 자동 검증이 아니다. Unknown·Credit/원장·기존 migration을 보존했다. 클러스터 접속/변경/GPU0, 과거 DB23개 정지 유지다.

다음은 독립 호출 종료/회수 증거 capability와 replay/복원 계약, 독립 live witness 및 외부 key/epoch 운영이다. 실제 두 노드 GPU 추론은 [노드 건강/재등록 gate](workstation1-rebuild-handoff.md) 이후 수용한다. Volcano 학습/checkpoint v0.57 수용과 구분한다. OIDC/HA/ETA·독립 할당/fencing·retention 운영은 미완료이며 전체 제품 완료율로 환산하지 않는다.

---

# v0.63 이력

검증: 관련 고유306시험 통과(신규49개), 전체2,237개 수집. ruff/format401파일·mypy252소스·6wheel303자료·기존39migration/고정45파일·기존 OpenAPI path/schema 보존을 확인했다. 전체 suite 재실행·원격 CI는 아니다.

R-04c3b2 [backend 등록/회수·전용 호출 인증](serving-backends-contract.md)의 local 계약을 구현했다. 신뢰 profile/실행 신원 결합, CAS/불변 backend binding, caller별60초 token 회전과 잠금 후 재인증을 API/Python/CLI에 연결했다. 실제 DB·HTTP/TLS·CLI·업그레이드/복원 검증이며 [최종 증거](../evidence/serving-backends-2026-09-19.json)를 따른다.

실제 수용 자료 검증 catalog adapter는 아직 없고 기본 등록/실행 활성화는 차단한다. 등록 회수는 생성 취소·미확정 해소·GPU 반환을 보장하지 않는다. quota/Credit/원장을 유지한다. 이번 클러스터 접속/변경/GPU0, 과거DB23개 정지 유지다. 기존 실제 Volcano 학습/checkpoint는 v0.57 수용 이력이며 두 노드 GPU 추론은 별도로 남아 있다.

다음은 R-04c3b3 독립 수용 bundle/catalog adapter와 Unknown/Withheld의 독립 종료/반환 연계다. 실제 GPU 추론은 [노드 건강/재등록 gate](workstation1-rebuild-handoff.md) 후 진행한다. 운영 OIDC/HA/ETA·외부 epoch/rollback·보존 정책이 미완료이며 전체 제품 완료율로 환산하지 않는다.

---

# v0.62 이력

검증: 관련 고유257시험 통과, 전체2,188개 수집(신규30개). ruff/format393파일·mypy247소스·6wheel297자료·기존38migration/고정45파일·기존 OpenAPI path/schema 보존을 확인했다. 전체 suite 재실행·원격 CI는 아니다.

R-04c3b1 [호출 철회·결과 삭제](serving-invocation-disposition-contract.md)를 API/Python/CLI와 내구 DB에 연결했다. 실제 임시 DB/모의 엔진·HTTP/TLS·CLI·업그레이드·dump/restore에서 검증했다. 기본 backend 비활성이며 실제 생성 취소·Unknown 복구·GPU 반환 완료를 의미하지 않는다. [최종 증거](../evidence/serving-invocation-disposition-2026-09-19.json).

[노드 실측 인계](workstation1-rebuild-handoff.md): workstation1 워커, workstation2 control-plane·etcd, Volcano/LWS4개 workstation1 고정, PV/Longhorn volume/replica0이다. 디스크 매체 I/O 오류 때문에 실제 GPU 추론을 보류한다. cluster mutation/GPU0, 과거DB23개 정지 유지다. 기존 실제 Volcano 학습/checkpoint 수용은 v0.57 이력이다.

다음은 노드 복구와 독립적으로 R-04c3b2 backend 등록/회수·전용 audience의 local 계약을 구현하고, 실측 profile 수용 후 활성화를 검토한다. 실제 두 노드 GPU 추론·독립 할당/반환·OIDC/HA/ETA·보존 운영 정책은 남는다. 전체 제품 완료율로 환산하지 않는다.

---

# v0.61 이력

검증: 관련 고유397시험 통과(신규58), 전체2,158개 수집. ruff/format390파일·mypy246소스·6wheel295자료·기존37migration/고정45파일·기존 OpenAPI path/schema 보존을 확인했다. 초기 업그레이드17실패는 오래된 migration 개수 단언을 전체 이름·checksum 검사로 바꾸고 관련4모듈 재시험으로 대체했다. 전체 suite 재실행은 아니다.

## v0.61 현재 판정

[R-04c3a 추론 호출](serving-invocations-contract.md)의 API·Python/CLI·고정 TLS·내구 요청 기록을 구현했다. 현재 caller/owner 권한·그룹 기한·전후 두 Pod 신원, 동시 중복·응답 유실·API 중단·결과 저장 실패를 검증했다. 신규58시험을 포함한 [최종 증거](../evidence/serving-invocations-2026-09-19.json)는 실제 임시 DB/loopback HTTP/TLS와 모의 엔진에 한정된다. 기본 backend와 공개 serving 실행은 비활성이다.

실제 클러스터는 읽기 재조사했다. workstation1의 이미지 filesystem 여유는 기존 고정 시험 기준보다약3.69GiB 부족하므로 실제 GPU 추론은 아직 실행하지 않았다. GPU/설치/클러스터 변경0, 과거 DB23개 정지·불변이다. 기존 실제 Volcano 학습/checkpoint 수용은 v0.57 이력을 유지한다.

다음 핵심 이정표는 **공간 확보 후 R-04b-GPU 실제 두 노드 모델·복구 수용**, 이어서 수용된 backend 등록/호출 복구다. 실제 allocation authority·독립 반환·OIDC/HA·운영 ETA와 C-OBS-03c 운영 보완은 남는다. 전체 제품 완료율로 환산하지 않는다.

---

# v0.60 이력

검증: 관련 고유335시험의 최종 결과 통과(신규48), 전체2,100개 수집. 초기 migration 개수 검사2실패는 수정 후 두 경로 재검증으로 대체했다. ruff/format381파일·mypy241소스·6wheel289자료·기존36migration/고정45파일·기존 OpenAPI 계약 보존을 확인했다. 전체 suite 재실행은 아니다.

## v0.60 현재 판정

[C-OBS-03b local archive](observation-archive-contract.md)를 구현했다. private content-addressed 저장·독립 read-back·불변 intent/검증/삭제 기록, 현재 보존/hold 재검사와 좁은 DB hot bytes 제거, 기존 원문/receipt 조회 및 수집기 archive witness를 연결했다. 실제 pg_dump/pg_restore에서 원문 복구 또는 상태 역행 감지를 확인한다.

신규48개(archive47 + schema036 upgrade 추가1)를 포함한 최종 집계는 [검증 JSON](../evidence/observation-archive-2026-09-19.json)을 따른다. 전체2,100개는 수집 수이며 전체 suite 재실행은 아니다. 임시 DB·전용 local 파일·실제 HTTP/CLI에서 검증했고 클러스터/GPU 작업0·기존DB23개 정지다. 기존 실제 Volcano 학습/checkpoint 수용은 v0.57 이력을 유지한다.

다음은 C-OBS-03c 보관 kind 확장·독립 backup/다중 API 운영 계약이다. archive object/local outbox 자체 삭제·원격 storage HA·구형 서버 binary 혼합 배포는 미수용이다. 실제 authority/v2 할당 identity·물리 반환·GPU 추론·OIDC/HA·운영 ETA는 계속 남는다. 전체 제품 완료율로 환산하지 않는다.

---

# v0.59 이력

검증: 관련 고유323시험 통과(신규41), 전체2,052개 수집. ruff/format373파일·mypy236소스·6wheel283자료·기존35migration/고정45파일·기존 OpenAPI path/schema 보존을 확인했다. 전체 suite 재실행은 아니다.

## v0.59 당시 판정

[C-OBS-03a 관측 현재 판정·실행 문맥·조사 보존](observation-review-contract.md)을 구현했다. 중앙 수신 최근성/Gap·현재 등록/권한과 불변 receipt를 구분하고 중앙 Pod UID/rank에 서명 runtime 문맥을 연결한다. 관리자 원문 export·철회 후 독립 자료 보존·기간/hold 정책·삭제 가능성 조회와 API/client/CLI를 제공한다.

신규41시험을 포함한 최종 결과는 [검증 JSON](../evidence/observation-review-2026-09-19.json)에 기록한다. 전체2,052개는 수집 수이며 전체 suite 재실행은 아니다. 이번에는 임시 DB·모의 런타임·실제 loopback HTTP에서 검증했고 클러스터/GPU 작업0·보존DB23개 정지를 확인했다. 기존 Volcano 실제 학습/checkpoint 수용은 v0.57 이력을 유지한다.

다음 C-OBS-03b는 archive/tombstone·수집기 호환성 후 실제 GC다. 원문 삭제는 현재 비활성화이며 hold가 우선한다. 관측 문맥은 allocation/재시작 세대나 물리 반환 증거가 아니다. 실제 authority 연결·독립 fence·terminal 로그·GPU 추론·OIDC/HA·운영 ETA는 미완료다. 전체 제품 완료율로 환산하지 않는다.

---

# v0.58 이력

## v0.58 당시 판정

[C-OBS-01/02 관측 보존·중앙 ACK](observation-retention-contract.md)의 제한 profile을 구현했다. 서명 source 등록/회전/철회, immutable projection/receipt와 원자 session head, API·Python client·CLI·SQLite outbox를 연결했다. NRI 로컬 ACK 이전 내구 commit, 중앙 응답 유실 재조회, 로컬 전체/부분 rollback·중앙 receipt 소실 격리, 현재 project ACL과 Credit 불변을 검증한다.

고유299시험 통과(신규44 포함), 전체2,011개 수집이며 전체 재실행은 아니다. [검증 JSON](../evidence/observation-retention-2026-09-19.json)에 최종 재검증·정적 검사·패키징 결과와 초기 시험 오류를 기록한다. 이번에는 개발 호스트에서만 시험했으며 클러스터/GPU 작업0, 보존DB23개 정지다. 실제 Volcano 고정 학습/checkpoint 수용은 v0.57 이력을 유지한다.

다음은 C-OBS-03의 현재 유효성/freshness·v2 binding·조사 보존 정책이다. 독립 fence/물리 반환·terminal 로그 내구 보존·실제 GPU 추론·OIDC/HA·운영 ETA는 여전히 미완료다. 관측 ACK는 원장/실행 권한을 변경하지 않으며 전체 제품 완료율로 환산하지 않는다.

---

# v0.57 이력

## v0.57 당시 판정

[T-VOL-02c 실제 checkpoint·보고·복원](volcano-checkpoint-live-validation.md)을 수용했다. 새 RWO PVC2개·CPU 쓰기/새 Pod 재마운트4Job → 실제 두 GPU baseline/save/restore3attempt를 수행했다. 양 rank model/optimizer/scheduler·RNG 결과, 저장Complete·보고ACK·새 실행계보·잔여38초와Credit을 대조했다. 이는 Volcano 고정 학습 profile의 실제 수용이며 범용 학습·저장소HA/독립물리반환 완료는 아니다.

153,000GPU-ms/μC 청구·847,000μC 잔여·보류/예약0, 기록52객체404·Longhorn하위객체0·SA철회·controller4개 보존·DB23개 정지다. 관련139시험(신규18)·전체1,967개 수집, 6wheel266자료와고정45파일을 확인했다. [증거JSON](../evidence/volcano-checkpoint-live-2026-09-19.json).

다음은 [C-OBS-01/02](observation-ingest-contract.md) 원본/session/서명·중앙receipt/ACK·outbox API/CLI 구현이다. journal소실·독립fence/반환·terminal로그내구보존·실제GPU추론·OIDC/HA·운영ETA는 계속 미완료다. 전체제품 완료율로 환산하지 않는다.

---

# v0.56 이력

## v0.56 당시 판정

[T-VOL-02b checkpoint·보고·복원](volcano-checkpoint-contract.md)을 API/CLI·명시 Volcano v3 capability·compiler·수집기·현재 ACL·잔여시간·내부 Credit에 연결했다. 양 rank source/receipt·전체 UID graph·재시작/ACK·완료 checkpoint 불변·복원 계보를 검증한다. populated033→034 업그레이드와 기존45파일/v1·v2 byte 호환성을 유지한다.

이번은 격리 통합 검증이며 **Volcano 실제 GPU checkpoint 수용은 미완료**다. 저장소를 읽기 전용으로 조사하고 [전용 RWO·CPU·GPU 수용 범위](volcano-checkpoint-live-review.md)를 구체화했다. 다음 T-VOL-02c에서 실행기·CPU probe와 실제 저장/복원/정리를 구현·검증한다. 독립 물리 반환·journal 소실·C-OBS·실제 GPU 추론·OIDC/HA는 남아 있다. 전체 제품 완료율로 환산하지 않는다. 최종 시험 수와 초기 실패/수정은 [증거 JSON](../evidence/volcano-checkpoint-2026-09-19.json)을 따른다.

관련 고유333시험의 최종 결과가 통과했으며 신규39개를 포함한다. 전체1,949개는 수집 수다. 확대 시험의 기존 수집기1실패를 수정하고35개 전체 재시험으로 대체했다. 제품 타입221소스·6wheel266자료·고정45파일·이전compiler6byte 비교를 검증했다. 보존DB22개 정지, 이번 클러스터 변경/GPU 실행0이다.

---

# v0.55 이력

## v0.55 당시 판정

[T-VOL-03d2 진단 profile](volcano-fault-probe.md)을 API/CLI·agent capability·compiler·Credit/시간 경계와 연결하고 실제 rank1 손실1회를 수용했다. 양 GPUReady 후 장애 주입, 양 exit137/Failed/ReleaseVerified, 청구23,000μC·available977,000μC·hold/예약0, 중복 생성·정산0이다. v0.54의 rank1 정상 완료 경합과 별도 사건이며 기존 결과를 고쳐 쓰지 않는다.

종료 후 로그를 재조회하지 못해 terminal collective 시작 여부는 미확인으로 남긴다. 실제21객체·token 정리, controller4개 보존·DB22개 정지를 확인했다. 관련321시험 최종 통과/전체1,910수집, 신규28개다. [검증 JSON](../evidence/volcano-fault-probe-2026-09-19.json)에 초기 실패·최종 검증을 구분했다. 다음은 T-VOL-02b checkpoint/report/restore 및 독립 복구·C-OBS이며 실제 GPU 추론/OIDC/HA/ETA는 계속 미완료다. 제품 전체 완료율로 환산하지 않는다.

---

# v0.54 이력

## v0.54 당시 판정

[실제 장애 시험](volcano-fault-live-validation.md)의 4개 시나리오를 수용했다: rank0 손실, PodGroup/Job POST 응답 유실, agent 종료+worker 강제 재시작. 같은 UID·원래 deadline·중복 생성/정산0, 복구 후 weights1.75를 확인했다. **rank1 손실은2회 완료 경합으로 미수용**이며 별도 bounded fault probe가 다음 구현이다. 총6attempt/9Job·76,000μC, 잔여924,000μC/hold·예약0·44객체404·21DB 정지다. 신규25/관련192시험 통과, 제품 package/API/schema 변경0. [증거 JSON](../evidence/volcano-fault-live-2026-09-19.json).

## v0.53 당시 판정

T-VOL-04의 [보존 journal 미배치 취소 복구](volcano-nonexecution-recovery.md)를 구현하고 v0.52 실제 잔여 사건을 해결했다. 같은 UID의 삭제 중 unbound Pod·Job Failed/count·전체 rank 증거로 정상 agent/worker 정산을 수행했다. Finished/Cancelled/ReleaseVerified, GPU/CPU/RAM 예약0, Credit hold180,000μC 해제·청구0·잔여1,000,000μC다. 잔여19자원404·token401/삭제·기존4controller 보존·20DB 정지를 확인했다. 독립 물리 반환·journal 소실 복구는 후속이다. 다음 큰 묶음은 T-VOL-03d 실제 rank/agent/worker/POST 장애 수용이며 [검증 JSON](../evidence/volcano-nonexecution-recovery-2026-09-19.json)에 최종 시험 집계를 기록한다.

## v0.52 당시 판정

T-VOL-03b의 bootstrap15개·실제 SA27개 권한 검사/4HTTP 및 T-VOL-03c 정상/실행 중 취소를 [실제2GPU 경로](volcano-agent-live-validation.md)에서 통과했다. 양 rank 수치1.75, 정상11,000+취소10,000GPU-ms/μC, 성공DB 잔여979,000μC·예약0이다. native Job finalizer·core ServiceList TypeMeta 호환성을 수정했다. 첫 미배치 실패의 Held/GPU2·Unknown hold180,000μC와 자원을 보존하므로 미배치 취소 복구와 장애/restore까지 완료된 것으로 표시하지 않는다. 기존18+신규2 DB는 정지다. [증거 JSON](../evidence/volcano-agent-live-2026-09-19.json).

## v0.51 현재 판정

T-VOL-03의 [CPU scheduler 수용](volcano-training-cpu-validation.md)을 완료했다. 실제 rank Job2개+PodGroup의 대기/해제·완료·취소·rank1 손실과 정리를 확인했으며, rank 손실 시 peer가 남는 것을 관측했다. 전체 그룹 복구는 플랫폼 책임이다. 운영용 agent SA/RBAC 적용과 API/worker→실제2GPU 경로는 아직 미수용이다. 관련103시험 통과, 전체수집1,769개. GPU0·추가 RBAC 설치0·임시 namespace/Queue404를 확인했다. [실측 증거](../evidence/volcano-training-cpu-2026-09-19.json).

## v0.50 현재 판정

T-VOL-02의 [Volcano 학습 제어](volcano-training-control-contract.md)를 기존 API/CLI·worker·현재 권한·공유 quota/Credit와 연결했다. durable PodGroup/Service/Job intent·UID 복구·취소·terminal 전체 rank·중앙 pin·namespace inventory 및 [RBAC 생성](volcano-training-rbac-review.md)을 구현했다. migration032는 테스트 전용 DB에서 검증하며 실제 보존 DB/클러스터에는 적용하지 않았다. 검증 수치는 [JSON](../evidence/volcano-training-control-2026-09-18.json)을 따른다.

학습의 Volcano 역할은 이제 설계/compiler를 넘어 실험용 smoke 제어 경로까지 구현되어 있다. 실제 Volcano gang 학습 실행(T-VOL-03), 새 backend의 checkpoint/report·독립 recovery, 물리 계측/강제 deadline은 미완료다. 기존 실제 DDP 증거를 새 backend의 실측으로 계산하지 않는다.

## v0.49 당시 판정

P-01 [NRI mux/ttrpc 관측 transport](nri-observer-protocol-contract.md)를 구현하고 공식 Go 모의 runtime와 wire 교환을 검증했다. T-VOL-01 [학습 rank Job+PodGroup compiler/UID graph](training-volcano-compiler-contract.md)를 구현했다. [M-04 중앙 raw/ACK](observation-ingest-contract.md)는 설계다. 신규89개와 관련 기존 회귀·전체 수집을 [검증 JSON](../evidence/nri-training-integration-2026-09-18.json)에서 구분한다.

실제 NRI 등록·학습 adapter 전환·Volcano gang 학습 실행은 아직 하지 않았다. 현재 Python API/CLI와 기존 DDP·Credit 경로는 유지했다. 다음은 T-VOL-02 제어·권한 연결과 C-OBS-01/02 중앙 내구 수신이다.


## v0.48 당시 판정

M-01~03의 [Python 할당 v2·callback 내구 복구·capability 조합](allocation-lifecycle-v2-contract.md)을 구현했다. container 이전 할당과 여러 runtime generation, source별 권한 상한과 독립 반환 검토를 분리했다. 신규80개 로컬 시험과 전체 회귀 결과는 [검증 JSON](../evidence/allocation-lifecycle-v2-2026-09-18.json)을 따른다. 실제 authority/ACK·물리 반환/사용량 발행은 아직 연결하지 않았으므로 전체 추론 기능 완료로 계산하지 않는다.

[Volcano 역할 정정](volcano-training-integration.md): 학습·추론 공통 scheduler이며 현재 학습 DDP는 rank별 Job 경로다. 추론 Volcano/LWS CPU 수용과 학습 Volcano 수용을 구분한다. T-VOL-01~03을 명시 후속으로 등록했다. 이번 cluster 재조회·변경·GPU 시험은0이며 공간 부족은 v0.47 마지막 관측이다.


## v0.47 당시 판정

R-04c2b2b3-source-review의 [조사·설계](allocation-source-review.md)를 완료했다. 두 노드의 NRI runtime plugin은 ok이고 /run/nri/nri.sock이 있지만 DRA 할당 객체는 없다. 고정 원본을 대조해 NRI callback·DRA unprepare만으로 GPU 할당/독립 반환을 보장할 수 없음을 확인했다. 실제 노드 신규 배포·GPU 작업·정산은0이다.

[설치 검토](allocation-source-install-review.md)는 authority NoGo, 관측 canary NotReadyForApproval이다. [v2 모델](allocation-lifecycle-v2-design.md)의 M-01~03을 다음 Python 구현 묶음으로 정했다. 이번은 제품 코드 변경이 없는 연구/설계 단계이며 기존1,533시험 baseline을 유지한다. 검증은 원본 hash/제품 소스 불변·문서 추적/링크와 실제 읽기 진단으로 구분한다. 최신13:26:50 UTC preflight도 workstation1 공간 기준 미달이다. 상세 증거는 [JSON](../evidence/allocation-source-review-2026-09-18.json), 다음 순서는 [인계](status.md)를 따른다.

## v0.46 당시 판정

R-04c2b2b2-event의 [Python 경계 이벤트·내구 journal·fixture CLI](boundary-journal-contract.md)를 구현했다. source/epoch/boot·독립 witness·서명 원본과 순서를 검증하며, 응답 유실 뒤 재발행하지 않고 lookup으로 복구한다. 두 할당의 응답 순서24가지·프로세스 종료·저장 실패·장치 경쟁을 포함한 신규99개 시험을 추가했다.

이 단계는 합성 authority 계약의 기반이다. 실제 장치 접근권·중앙 ACK·물리 반환·사용량 발행은 후속이며 전체 분산 추론 완성으로 계산하지 않는다. 실행 클러스터는 이번에 재조회/변경하지 않았다. 마지막 v0.45 preflight의 디스크 미달 판정을 현재 실측값으로 표현하지 않는다.

최종 고유 시험1,533개(기존1,434+신규99)가 모두 통과했다. 기존 회귀는359/359/358/358개로 나누어 실행했고 신규99개는 별도 최종 XML/log로 검증했다. ruff/format309파일·mypy210소스·OpenAPI 불변·PodResources descriptor/Go checkpoint32벡터·268요구/원본11hash/1,008문서 링크를 통과했다. 6wheel의245소스/proto 자료와 새 CLI entrypoint·wheel import를 확인했고, 기존45고정 파일·Python lock·학습 수집기·18보존 DB 정지를 유지했다. 세부 집계는 [검증 JSON](../evidence/boundary-events-2026-09-18.json), 다음 실제 authority/fence 조사·설치 검토와 중앙 연결은 [인계](status.md)를 따른다.

## v0.45 당시 판정

R-04c2b2b2의 [UID-bearing checkpoint](device-checkpoint-contract.md) 부분을 구현했다. Python checksum은 수정 없는 upstream Go 구현의32개 합성 벡터와 실제 두 노드8개 파일 읽기에서 일치했다. 파일 손상/교체·UID/conflict·버전·서명·CLI 재개방을 추가했다. 장치/런타임 서명 envelope를 공통화하고 기존 학습 checkpoint 수집기는 원본대로 유지했다.

두 노드 checkpoint에는 현재 Pod 목록에 없는 UID가 하나씩 남아 있어 모두 Unknown이다. 이 결과를 GPU 반환으로 해석하지 않았다. 모델 시험은 11:47 UTC preflight의 workstation1 공간 기준 미달로 보류했다. 실제 경계 source·fence·중앙 ACK·모델/invocation·독립 deadline·운영 gate는 미완료다. [경계 이벤트 계약](allocation-boundary-contract.md)에 다음 구현 데이터와 회복/검증 기준을 적었다.

최종 고유 시험1,434개(기존1,340+신규94)가 모두 통과했다. 최초 회귀 중 학습 수집기의 수정 전 모듈을 이미 import한 프로세스에서 발생한 실패는 학습 checkpoint와 이를 재사용하는 보고 시험에 한정됐고, 원본 복원 후 두 모듈55개(29+26)를 fresh process로 전부 통과했다. 원래 실패 목록·재시험 중복을 구분해 집계했다. ruff/format305파일·mypy207소스·OpenAPI 불변·268요구/원본11hash/984링크·6wheel/242소스·proto 자료 일치, 45고정 파일·Python lock·18보존 DB 정지를 확인했다. 최종 전체 시험/패키지/보존 수치는 [검증 JSON](../evidence/device-checkpoint-2026-09-18.json), 다음 연속 작업은 [인계](status.md)를 따른다.

## v0.44 당시 판정

R-04c2b2b2의 현재 device snapshot 부분을 구현했다. [장치 관측 계약](device-observer-contract.md)의 PodResources Unix gRPC·원본 protobuf·GPU UUID/compute PID·CRI 교차 대조·별도 서명·CLI profile을 추가했다. 두 노드의 실제 source 읽기와 네 관측의 서명/head 검증을 통과했다. 기존 helper는 재시작/할당 부재로 Unknown이며 실제 workload allocation 성공을 주장하지 않는다.

PodResources에 UID·할당 경계 시각이 없으므로 성공 상태도 TemporalCorrelationOnly다. 물리 allocation journal·독립 fence·중앙 raw/ACK·운영 권한은 계속 미완료다. 실제 GPU 모델은 11:22 UTC preflight의 workstation1 공간 기준 미달로 보류했다. serving=false/execution_enabled=false·schema031·기존 Credit/Unknown을 유지한다.

전체 수집1,340개를 새 관측기66개와 기존 회귀1,274개(319/319/318/318)로 빠짐없이 통과했다. ruff/format298파일·mypy202소스·OpenAPI 불변·268요구/원본11hash·955문서 링크, 6wheel/237 Python·SQL·proto 자료 일치와 descriptor의 wheel import를 확인했다. 기존45고정 파일·51의존성 버전·18보존 DB 정지를 유지했다. 최종 테스트/패키지/고정 파일·보존 DB 수치는 [검증 JSON](../evidence/device-observer-2026-09-18.json)을 따른다. bridge 출력 제한 초과 종료 지연을 수정하고 재시험했다. 이번 구현을 전체 분산 추론 완성으로 계산하지 않는다. 다음 연속 구현과 환경 경계는 [인계](status.md)에 기록했다.

## v0.43 당시 판정

R-04c2b2b1: [노드 관측기](node-observer-contract.md)의 고정 CRI 읽기·Kubernetes/boot/UID 대조·나노초 원문 투영·독립 signature domain·원자 journal·재시작·오프라인 head 검증·CLI를 구현했다. 두 노드의 기존 device-plugin을 실제 관측했다. 각각 현재1/종료2 container와 restart count1을 확인하여 Unknown으로 보존했다. 이는 합성 group scope를 쓴 진단이며 실제 serving 할당·반환/회계 실측이 아니다.

전체 수집 1,274개를 새 관측기 64개와 기존 회귀 1,210개(303/303/302/302)로 빠짐없이 통과했다. 별도 Python 프로세스의 journal 재개방·동일 export도 검증했다. ruff/format 288파일·mypy 196소스·OpenAPI 불변·268요구/원본11hash, 6wheel/227 Python·SQL 소스 일치와 새 CLI entry point를 확인했다. 기존45고정 파일과18보존 DB의 pg_ctl status3을 유지했다. 실제 진단4관측의 서명·원본·head 검증은 통과했고, 재시작/다중 container는 의도대로 Unknown으로 남겼다. 물리 GPU 할당·반환/정산 수용은 아니다.

실제 GPU allocation journal·독립 fencing·production observer/provider authority·중앙 ACK/freshness·키 회전·다세대 복구가 남는다. 기존 serving=false와 execution_enabled=false를 유지한다. 10:55 UTC 읽기 preflight는 workstation1 공간 기준 미달로 차단됐다. 세부값과 후속 티켓은 [현재 인계](status.md)를 따른다.


## v0.42 현재 판정

[정산 계약](serving-metering-contract.md), [검증 JSON](../evidence/serving-metering-2026-09-18.json). R-04c2b2a 중앙 증거 수용·정산 검토를 구현했다. 신뢰하도록 등록한 usage/release 관측자의 서명·순서·불변 구간, 독립 승인과 current snapshot 대조를 공통 원장/Credit에 연결한다. 실제 node journal 수집기·물리 GPU 반환/독립 fencing·production launch authority는 미완료다. 전체 기능 완료율로 환산하지 않는다.

09:40:00 UTC 읽기 preflight는 workstation1 여유38,382,706,688bytes가 보수적 기준42,324,851,836bytes보다 작아 StoragePreparationRequired였다. 노드/기존 controller·GPU 유휴 조건은 통과했으며 클러스터 변경·GPU 실행·모델 요청·캐시 삭제는0이다.

전체 수집1210개를 기존 회귀4묶음1170개(293/293/292/292)와 새 정산40개로 빠짐없이 통과했다. 새39개와 추가 초과 시간1개가 모두 통과했으며 초기34개 실행도 통과했다. 새 증거는 합성 node journal이고 실제 GPU 반환 시험이 아니다. 새 CLI/client의 실제 API route 여정과 기존 실제 HTTP/CLI 회귀를 포함한다. ruff/format282파일·mypy192소스·OpenAPI·268요구/원본11hash,6wheel/223 Python·SQL 소스 일치, 기존44고정 파일·18보존 DB의 pg_ctl status3을 검증했다. schema030의 Submitted 그룹과 Unknown/Credit journal을031에서 보존하는 새 임시 DB 업그레이드도 통과했다.

## v0.41 현재 판정

[GroupAttempt 계약](serving-groups-contract.md), [검증 JSON](../evidence/serving-groups-2026-09-18.json). R-04c2b1의 내부 수용·전용 명령과 UID 관측/정리 경계를 구현했다. R-04c2 전체 완료가 아니다. 실제 엔진 수용·할당 관측/정산·독립 fencing·gateway는 남아 있다. 새 그룹을 만들기 전 기존 보류 반환과 신규 quota/Credit 예약을 같은 트랜잭션으로 처리한다. 일반 batch worker는 serving I/O를 하지 않는다. 조회 API와 CLI는 사용 가능하며 공개 activate는 없다.

전체 수집1169개를 기존 회귀4묶음1133개(284/283/283/283)와 새 그룹/TLS36개로 빠짐없이 통과했다. 새 묶음은35개 통과 뒤 업그레이드 fixture의 잘못된 테이블 이름1건을 수정해 재검증했고, 페이지 대조 fixture도 기존 Credit Unknown 정책에 맞춰 두 예약을 먼저 만들도록 보강해 통과했다. ruff/format275파일·mypy186소스·OpenAPI·268요구/원본11hash,6wheel/216 Python·SQL 소스 일치, 기존43고정 파일·18보존 DB의 pg_ctl status3을 검증했다. 새 CLI는 실제 API route를 통한 in-process 여정이며 기존 전체 회귀의 실제 HTTP/CLI 여정도 통과했다.

09:06:59 UTC 지정 클러스터를 읽기 조회했다. 노드/기존 controller 및 GPU 유휴 조건은 통과했고 workstation1 여유38,385,090,560bytes가 보수적 기준42,324,851,836bytes 미달이다. 실제 GPU 작업·image pull·모델 요청·클러스터 변경·캐시 삭제는0이다.

2026-09-18. 사용자 질문에 대한 코드/실행 증거 기준의 평가다. **현재는 로컬 제어 계층과 실제 CPU/단일 GPU·고정2-node CUDA DDP·Credit·전체 rank 독립 복구 및 실제 Pod SDK 보고·수집기 장애 복구·ETA 검증을 갖춘 단계다. 고정2-rank checkpoint·새 실행 복원과 실제 보고·수집기 장애 복구를 v5 한 여정으로 검증했다. 범용 학습·자동 선점·추론과 운영 수용은 남아 있다.** 상세 설계는 개발을 이어갈 수준으로 작성했지만 문서 완료를 제품 구현 완료로 계산하지 않는다.

전체268행 요구사항은 기능·비기능·수용 시험·설계 검토를 함께 포함하고 가중치도 없다. 같은 기능을 여러 행에서 다루므로 테스트 수나 문서 행 수로 전체 완료율을 계산하면 중복된다. 확정한 전체 퍼센트 대신 아래 실제 기능/증거와 남은 gate를 사용한다. 모의 runtime 통과를 실제 GPU 통과로 계산하지 않는다.

| 영역 | 현재 구현·검증 | 남은 주요 작업 | 판정 |
|---|---|---|---|
| Python API/CLI·패키지 | server/agent/client/cli/sdk/evidence 분리, 독립 설치, import 경계, schema snapshot, 실제 HTTP/CLI 여정 | 전체 사용자 기능, 운영 설치/배포·remote CI | 핵심 개발 기반 동작 |
| 신원·권한 | 개발 신원, object ACL, 계정/membership 철회, 현재 권한 재검사, 감사·cursor 격리 | OIDC·신원 발급/회전·조직/역할/위임 운영 | 부분 구현 |
| 제출·취소·worker | 내구 outbox·멱등성·lease·늦은 ACK·독립 journal; v0.22 오류 격리·Stop 우선 batch·namespace inventory; v0.24 중앙 scope 조사/권한 검토/ACK 해제, v0.25 실제 CPU scope 검증, v0.26 scope/attempt 조사 참고 연결·양방향 조회 | 실제 runtime 전체 장애·다중 agent/fairness/처리량 | 로컬 경로 동작 |
| 자원 quota·시간·회계 | 계층 GPU/CPU/RAM quota,50동시승인, allocation 원장·월 경계, Unknown 보존, 조사 API, 독립 서명 증거·별도 승인 복구, 읽기 전용 회계 대조 | 독립 deadline·강제 반환·운영 정정·실제 GPU 물리 증거 | 부분 구현 |
| 실제 CPU 실행 | 과거5 Job 검증; v0.22 새 CPU Job2개·suspended orphan1개로 격리/생성 응답 유실/재연결/시간 제한·정리; v0.25 중앙 검토 후 실제 CPU1개·12초/12,000μC 정산 | node/API 단절·격리망 강제·image 실패·전체 장애 gate | 제한된 실제 검증 |
| 내부 Credit | CR-01 가격/원장, CR-02 관리 API/CLI, CR-03 tenant opt-in·원자 예약/정산, CR-04a 기간/만료·금액 정정, CR-04b 서명 기반 열린/누락 구간 복구 | CR-04b 일반 구간 정정, CR-05 물리 소비/운영 gate | 5티켓 중3개 완료·CR-04 일부 구현 |
| 실제 GPU·멀티노드 학습 | 기존8 GPU Job, v0.16의5 DDP group/10 Job, v0.17의전체 rank 독립 복구1 group/2 Job, v0.18 실제 Pod 보고2 group/4 Job; v0.21 기준/저장/복원3 group/6 Job·보고/Credit 대조·정리 | Volcano 학습 smoke 제어 구현 후 gang 실측(T-VOL-03)·checkpoint/report/독립 복구 확장·범용 template/데이터·자동 선점·partition | 고정2-node Job 기반 DDP 실제 검증 통과 |
| report·ETA·checkpoint | v2 실제 Pod SDK·내구 수집/단절 복구·phase ETA/null; v5 두 rank model/optimizer/scheduler/RNG 복원·실제 보고·API단절/수집기crash·lineage 통합; v0.23 만료/격리·backlog 보존·수동 GC | mandatory 보고·누락 정책·양수 ETA 오차 검증·일반 모델 | v5 고정 checkpoint/보고/복원·장애 통합 실측 통과 |
| 추론 | v0.48 할당/런타임 세대 분리·내구 callback·권한 조합(로컬 fixture), v0.43 CRI 노드 관측·서명 journal/CLI·두 노드 진단(정산 불가), v0.42 서명된 rank 사용 증거·공통 Credit·독립 정산 승인 API/CLI(합성 검증), v0.41 GroupAttempt·원자 전환·전용 명령·UID 중지/조회(기본 실행 gate 닫힘), v0.40 내부 원자 예약·미전송 만료/중지·Unknown·batch 격리, v0.39 GPU 수용 실행기·실제 dry-run, v0.38 지속 초안·API/CLI·quota/Credit 점검, v0.37 Volcano/LWS·두 노드 CPU gang/복구 | 실제 GPU 모델·검증된 runtime admission·그룹/endpoint/auth·정산·scale/rollout | 제어 계층 일부·CPU 수용 완료, GPU 추론 미검증 |
| 사용자 kubeconfig | v0.27~31 lease·별도 cluster 세션·현재 권한·UID/전용 SA 기반 snapshot; v0.32 개발 TLS·kubeconfig·exec; v0.33 실제 CPU 격리·위임·장애·Credit 불변; v0.34 sampled follow; v0.35 native watch; v0.36 명시 로그 profile·전용 logger·UID별 API/CLI·연결 중 회수 | 운영 endpoint/CA·OIDC·GPU/DDP 로그 수용·stream 회수 SLO | 실제 CPU 격리·연속 상태 조회 수용·운영 미완료 |
| 배포·복구·운영 | 로컬 DB migration·재실행/보존 검증, 제한 CPU bootstrap 예제 | 운영 Helm/doctor·OIDC/TLS·CSI/HA·restore·upgrade 공존·부하 | 부분 구현 |
| 선택 웹 UI | API를 원본으로 유지하는 설계 | 핵심 API 안정 후 구현, UI 제거 상태의 기능 동등 시험 | 미구현·핵심 실행의 선행 아님 |

Credit의3/5는 **티켓 수 기준**이며 개발량60%나 전체 제품60%라는 뜻이 아니다. CR-04b의 보존된 종료 증거 기반 복구를 추가했지만 실제 보존 증거 기반 독립 복구를 검증했지만 일반 원시 구간 정정·물리 소비/운영 검증은 남아 있다. test suite도 각종 매개변수 조합을 포함하므로 테스트 수가 기능 수와 같지 않다.

## v0.40 이번 판정

[예약 계약](serving-reservations-contract.md), [검증 JSON](../evidence/serving-reservations-2026-09-18.json). R-04c2a 내부 회계 예약을 구현했다. 기존 workload/attempt와 공유6quota·4Credit 예산을 사용하며 coordinator·outbox DB 경계로 batch 실행을 차단한다. Reserved→Stopped는 미전송 증명에 한정하고, 만료/권한 철회·중지 경쟁·Unknown 보존을 검증한다. 전체1132개와 최종 예약31개 재검증·ruff268·mypy181·6wheel/210소스 일치를 통과했다. 공개 reserve/activate와 실제 추론 실행은 아직 없다. schema029를 새 임시 DB에서 검사하며 보존 DB를 업그레이드하지 않는다.

2026-09-18 08:43 UTC 읽기 조회에서 workstation1/spark 신원·Ready·GPU 유휴, 기존4controller 상태가 일치했다. workstation1 여유38,386,790,400bytes로 보수적 기준42,324,851,836bytes 미달이다. GPU 작업·모델 요청·image pull·cache 삭제는 하지 않았다. 전체 개발 완료율로 바꾸지 않고 R-04b-GPU/R-04c2b/3을 남긴다.

## v0.39 현재 판정 — 실제 추론 수용 실행기 준비

[계약](inference-trial-contract.md), [검증 JSON](../evidence/inference-trial-2026-09-18.json). 고정 모델 파일 hash·환경/공간 gate·두 rank의 UID/container/engine/model 증거·인증/생성 요청·worker 손실/전체 교체·UID 정리/후속 GPU 관측을 자동화했다. 기본은 읽기 전용이며 --execute도 준비 실패를 우회하지 못한다. 합성 실행·장애 경계/프로세스 종료75개와 기존 계획/경계38개로113개를 통과했다. 전체1100개는 수집만 했다. ruff265파일·mypy179소스·OpenAPI 검증을 통과했다.

실제 서버에서 LWS1개·StatefulSet template2개를 dryRun=All/Strict로 검증하고 후속GET404를 확인했다. node/controller UID·Ready/현재 generation과 GPU 요청/compute process 부재를 다시 관측했다. workstation1 여유35.75GiB가 보수적 준비 기준39.42GiB보다 작아 모델 실행은 보류했다. 실제 압축 해제 크기는 미측정이다. GPU 작업·모델 요청·image pull·weight 다운로드·cache 삭제·지속 cluster 생성은0이다. 진단용 namespace가 아닌 lws-system dry-run이므로 trial namespace webhook 전체 검증으로 계산하지 않는다.

제품 API·schema028은 유지했고 이전293개 source/artifact와 고정42파일(기존 migration001..028 포함)이 그대로다. 기존6wheel/207 Python·SQL 소스가 현재와 일치함을 대조했으며 새 package build는 필요하지 않았다.18개 보존 DB는 중지 상태 조회만 했다. 최종298개 source/artifact hash와 raw 자료는 `.local/serving-v039`에 있다. 원본11hash·268요구를 유지한다.

실제 GPU 엔진 수용·중앙 serving quota/Credit 예약·GroupAttempt/endpoint·독립 fencing/정산은 아직 미완료다. 다음은 workstation1 공간 확보 후 고정 검증기를 실제로 실행하고, 그 결과를 토대로 R-04c2/3을 연결하는 순서다.

## v0.38 과거 판정 — 추론 초안·정책 사전 점검

[계약](serving-drafts-contract.md), [검증 JSON](../evidence/serving-drafts-2026-09-18.json). R-04c1 배포 초안 create/list/get/preflight/stop과 Python client/CLI를 구현했다. 현재 권한·소유자/manager 제한·멱등·revision·감사 rollback,6quota·4Credit scope·프로젝트 계정·기존 학습 hold/Unknown·UTC 월 경계·세 meter 정밀 견적을 검증했다. serving-lws 가격 종류를 추가했으며 일반 실행은 계속 비활성이다.

최종 독립 묶음은 추론 초안41개, migration 업그레이드17개, 기존 학습/quota/Credit 회귀141개, 계획/API/실제 HTTP CLI·경계40개로 총239개 통과했다. 전체1025개는 수집만 했다. 초기 시험은 테스트 SQL helper/percent escaping10건, 다음 묶음은 schema 기대값11건이 실패했으며 fixture/기대값 수정 후 해당 최종 묶음이 통과했다. ruff261파일·mypy179소스·OpenAPI 검증,6wheel/207 Python·SQL 소스 일치, 고정41파일 유지,293개 source/artifact hash를 확인했다.

schema028은 새 임시 DB에서만 검증했다.001..027 migration을 변경하지 않았고 기존18DB는 pg_ctl exit3으로 중지 확인만 했다. 기존 API 변경은 가격 kind의 serving-lws 추가뿐이며 추론 API4경로(5동작)를 추가했다. 클러스터 변경·GPU 실행·모델 요청은 이번 묶음에서0이다. 초안/점검은 reservation/hold/operation/outbox/endpoint를 만들지 않는다. 실제 GPU 엔진·원자 admission·그룹/endpoint·독립 deadline/정산은 미완료이며 workstation1 공간 준비는 답변 대기다.

## v0.37 과거 판정

[통합 계약](volcano-lws-integration.md), [설치 검토서](volcano-lws-install-review.md), [검증 JSON](../evidence/volcano-lws-2026-09-18.json).

Volcano1.15.2/LWS0.10.0을 사용자 명시 승인 후 지정 테스트 클러스터에 설치했다. 새 manifest63개·Deployment4개를 유지한다. LWS 원본의 기본 replica2를 발견해 검토된 시험 자원 범위대로1로 낮추고 준비기에 명시했다. 최종4개 Deployment가 각각1 replica Available,9개 webhook의 namespace selector와 CA를 확인했다. default/root Queue와 인증서·controller Pod 같은 생성 자식은63개 외 별도다.

실제 서로 다른 workstation1/spark 노드에서 CPU probe를 검증했다. 그룹 요청500m에 Queue CPU250m인 동안10초간 부분 시작0, Queue1CPU 확장 후 두 Pod Ready, worker 삭제 후 leader/worker 모두 새 UID로 교체되어 다시 Ready가 됐다. 최종 시험의 이전2개/새2개 UID를 보존했다. 시험 namespace·Queue는 모두404로 정리됐다. 첫 시험은 typed-list 항목의 type metadata 생략을 처리하지 못해 중단됐으며 회귀 추가 후 수정했다. 첫 시험 자원도 정리됐다. 두 CPU 시험 모두 GPU 요청0이며 실제 모델 추론이나 중앙 Credit 수용 증거는 아니다.

API/client/실제 HTTP·CLI·manifest·권한/회계 불변 묶음39개(43.11초), 최종 관측/계획·경계38개(19.56초), 기존 API transaction/Credit/GPU/DDP/객체/복구 회귀117개(152.64초)를 통과했다. 실행 간 중복이 있으며 전체982개는 수집만 했다. ruff257파일·mypy176소스(CI 범위)·OpenAPI 기존 경로/schema 유지 및 계획 API1개 추가·6wheel/203 Python·SQL 소스 일치·schema027 유지·고정41파일을 검증했다.18개 보존 DB는 시작/migrate하지 않고 pg_ctl exit3만 확인했다. 원본11hash/268요구를 유지한다.

실제 vLLM 이미지 pull과 GPU 추론은 아직 하지 않았다. workstation1 여유 약36.19GiB가 보수적 준비 기준 약39.42GiB보다 작다. 압축 해제 실제 추가 크기는 미측정이며 기존 캐시를 지우지 않았다. 사용자에게 공간 확보 여부를 물었고 답변 대기 중이다. serving-plan은 PlannedNotAdmitted이며 quota/Credit/operation/endpoint를 만들지 않는다. serving=false, 독립 plan capability만 제공한다.

원시 기록 `.local/serving-v037`, 성공 CPU `.local/lws37b`, 첫 실패 `.local/lws37`, wheel `.local/wheels-v037`. 최종 source/test/API/lock/example287개 hash를 대조했다. 새 영구 DB나 migration은 만들지 않았다. 기존 로그/ETA 후속보다 사용자가 선택한 실제 멀티노드 추론 통합을 우선한다.

## v0.36 당시 판정

[로그 계약](pod-log-contract.md), [검증 JSON](../evidence/pod-logs-2026-09-18.json).

명시 신규 workload/project-log-reader@1·불변 profile·schema027, 별도 access-logger/23권한 검증·활성화/회수, Pod UID/controller/containerID 재검사, bounded NDJSON API/Python client/CLI·감사 기록을 구현했다. observer403·타인404·명시 project 위임·같은 이름 새 UID404를 실제 클러스터에서 확인했다. 실행 중 로그를 받은 후 접근 회수로 연결이 0.086초에 종료됐다(개발 gate2초, 운영 SLO 아님).

최종 새 CPU 작업2개가 Finished/Succeeded/ReleaseVerified/Final로 정산됐고43,000μC 차감·357,000μC 잔액·hold/열린 interval0이다. 로그 열람 전후 회계가 같고 승인된 로그 요청 감사4건을 확인했다. 전용20자원·Job/Pod·scheduling-gated 교체 Pod 잔여0, 세 SA token401·토큰/키/성공 DB 삭제를 확인했다. 이번 전체4회 실제 시험은 CPU8개·교체 Pod1개/GPU0·클러스터 설치0이다. 각 시험의 Credit 잔액은 합산하지 않는다.

관련 회귀174개(345.79초), 기존 reader/watch/follow/gateway 호환174개(315.74초), 수정 후 로그47개(93.74초), 최종 TLS/형식19개(2.81초)를 통과했다. 실행 간 중복이 있으며 전체948개는 수집만 확인했다. ruff248파일·mypy171소스(CI 범위)·OpenAPI snapshot·6wheel/198 Python·SQL 소스 일치·기존40고정 파일을 검증했다. 기존 API 경로는 그대로이며 새5경로와 두 profile enum만 확장됐다. 원본11hash/268요구는 유지한다.

첫3회 실제 시험은 Kubernetes API의 Accept:text/plain serializer 협상406 때문에 로그를 읽지 못했다. 세 번째 진단으로406과 신원5회 조회0.103초를 분리 측정하고, 요청 Accept를 wildcard로 바꾸되 응답은 text/plain·identity encoding으로 엄격히 검사하도록 수정했다. 로컬 TLS fixture도 이406을 재현한다. 실패 시험들의 CPU2개씩은 각각43,000/44,000/43,000μC Final 정산됐고 자원/세 SA를 정리했다. `.local/logs36/postgres`, `.local/logs36b/postgres`, `.local/logs36c/postgres`는 중지·보존하며 기존15개와 합쳐18개 DB의 pg_ctl exit3을 확인했다. 이전 DB를 열거나 migrate하지 않았다.

원시 기록 `.local/logs-v036`, 성공 실제 실행 `.local/logs36d`, wheel `.local/wheels-v036`; 최종 source/test/API276파일 hash를 대조했다. 최대30초/256KiB·ASCII JSON escaping·현재 승인 재검사·자동 재연결 없음. 일반 container/sidecar·로그 보관/검색·운영 OIDC/HA는 미완료다. GPU/DDP runtime container mapping은 코드에 있지만 이번 실제 로그 검증은 CPU뿐이다.

## v0.35 당시 판정

[watch 계약](native-watch-contract.md), [검증 JSON](../evidence/native-watch-2026-09-18.json). v1 reader는 get/list로 유지하고 opt-in v2 watcher를 별도 검증/활성화한다. 현재 observer의 Job/Pod 요약만 실제 이벤트로 전달한다. scope·승인 세대에 묶인 opaque cursor, list/event-RV, BOOKMARK,410/새 list, 재시작 경계를 구현했다. follow와 연결/동기 worker 한도를 공유하며 매 전송 전 및 idle 중 현재 권한·scope UID를 확인한다. 로그 권한과 schema는 늘리지 않았다.

실제 두 CPU 작업이 Finished/Succeeded/ReleaseVerified/Final로 정산됐다. 최종 실행 차감43,000μC·잔액357,000μC·hold/열린 interval0이다. 전용 access-watcher의23개 권한 검사, list→실제 변경 이벤트·cursor 재연결·타 lease cursor410·실제 kubectl·연결 중 회수0.373초(개발 수용2초 이내)·API 재시작 후410/새 list·기존 UID DELETED/같은 이름 새 UID 제외·접근 전후 회계 불변을 통과했다. 전용15자원 및 Job/Pod/교체 Job 잔여0, 두 SA token401·임시 DB/토큰/키 삭제를 확인했다. 최종 CPU2개/suspended Job1개/GPU0·클러스터 설치0이다.

관련 회귀207개가405.38초에 통과했고, 최종 native watch38개가88.25초에 통과했다. provider/import 경계26개도 통과했다. 이 실행들은 중복을 포함하며 전체899개는 수집만 확인했다(전체 suite 재실행 아님). ruff240파일·mypy167source(CI 범위)·OpenAPI 불변·6wheel/193 Python·SQL 소스 일치·schema026·고정40파일·원본11hash/268요구를 유지했다.15개 보존 DB는 시작/migrate하지 않고 중지 상태만 확인했다.

첫 실제 실행은 kubectl JSON의 공백을 가정한 검증 오류로 중단됐다. 로컬 TLS/실제 kubectl로 원인을 재현하고 JSON event parsing으로 수정했다. 이 실행의 CPU2개도 Final 정산43,000μC였으며 최종 실행 잔액과 합산하지 않는다. namespace/SA는 정리했고 `.local/watch35/postgres`는 실패 증거로 중지·보존한다. 초기 unit/integration fixture 오류와 build cache/의존성 복구 이력은 검증 JSON에 기록했다.

원시 기록 `.local/watch-v035`, 최종 실제 실행 `.local/watch35b`, wheel `.local/wheels-v035`. 최종 source/test/API267개 hash를 대조했다. 회수 시간은 개발 환경 연결 종료 관측이며 운영 p99 또는 최종 network byte 차단 보장이 아니다. 다음은 명시 log profile/전용 신원·Pod UID/container 고정·chunk 검증을 한 묶음으로 구현하는 R-07b4-b2-l이다.

## v0.34 당시 판정

[연속 상태 조회 계약](stream-follow-contract.md)의 sampled snapshot API/client/CLI를 구현하고 연결 중 회수·세션 만료·DB 장애·설정 변경·느린 소비자·실행 슬롯/byte 제한을 검증했다. 실제 두 CPU 작업이 Finished/Succeeded/ReleaseVerified/Final로 정산됐고 차감43,000μC·잔액357,000μC·hold/열린 interval0이다. client/CLI 본인 연속 조회·타인404·연결 중 회수0.373초(개발 수용2초 이내)·같은 이름의 새 suspended Job UID 제외·접근 전후 회계 불변을 통과했다. 새 CPU2개/suspended Job1개/GPU0·설치0이며 전용 namespace/RBAC/Job/Pod 잔여0, 전용 SA token401과 새 DB/토큰/개인 키 삭제를 확인했다.

관련211개 회귀는492.02초에209통과/fixture2실패였다. 불변 credential 원장을 바꾸려던 시험을 현재 세션 만료 주입으로 수정했고, 추가 엄격 decoder 검사까지 포함한 연속 조회36개가65.29초에 통과했다(기존 경고2개). 기존 Job snapshot fixture의 누락된 JobList 타입도 수정하고 해당1개를 재검증했다. 수정 재검을 포함해212개 고유 검사를 검증했으며 미해결 실패는0이다. 전체861개는 수집만 확인했다. 기존 observer 권한은 요약 전용이다. native watch의 resourceVersion/cursor·이벤트 재생과 신규 log profile/전용 provider는 설계했지만 구현은 다음 단계다. 일반 학습/멀티노드 추론·운영 gateway/OIDC/HA는 계속 남아 있다.

## v0.33 당시 판정

[실제 접근 수용 계약](gateway-live-contract.md)에 따라 지정 테스트 클러스터의 CPU 실행을 중앙 TLS agent/API와 kubeconfig로 연결했다. 최종 두 CPU 작업 모두 Finished/Succeeded/ReleaseVerified/Final이며 차감44,000μC·잔액356,000μC, hold/열린 interval/부채0이다. 본인 Job/Pod·타인 거절·명시 project-observer·DB중단503/API재시작200·회수 후 새 kubectl 거절0.286초(상한2초)·자연만료401·같은 이름 새 UID 거절·발급429·회계 불변을 통과했다.

최종 관련200개 회귀가285.79초에 통과했다(기존 경고2개). 전체825개는 수집만 확인했고 이번에 전체 회귀를 재실행하지 않았다. ruff225파일·mypy159source·OpenAPI 불변·6wheel/185 Python·SQL 일치·고정40파일·역사11DB 중지·최종252파일 hash 보존을 확인했다. 시험 도구/실제 형식 실패3회는 별도 기록으로 보존했다. 실제 완료 범위는 개발용 제한 Job/Pod 조회이며 운영 gateway·watch/log·일반 학습·멀티노드 추론은 남아 있다. 다음은 R-07b4-b1 stream 재인가·timeout·buffer/회수 계약이다.

## v0.32 당시 판정

[제한 Kubernetes gateway 계약](kubernetes-gateway-contract.md)에 따라 현재 lease/attempt 권한 뒤의 discovery·namespaced Job/Pod JSON 조회를 구현했다. 개발용 loopback HTTPS origin/CA와 credential 없는 kubeconfig를 연결했다. CLI exec는 수정된 주소/CA·TLS 우회·proxy/SNI 설정을 발급 전에 차단하고 서버에서도 binding·현재 소유권을 재검사한다. token은 최대60초이며 파일에 저장하지 않는다.

실제 설치된 kubectl v1.35.3으로 Pod/Job 목록·단일 Pod·기본 표 출력과 API 재시작·회수를 로컬 TLS upstream/임시 DB에서 검증했다. 새 실제 cluster workload/SA·GPU 실행은 없다. TLS keepalive 종료 지연을 발견해 graceful shutdown 상한5초를 적용했다. 최종 전체 회귀 결과는 [개발 증거](development-evidence.md)를 따른다.

R-07b3-a/b의 개발 범위가 연결됐다. 다음은 R-07b4-a 실제 두 사용자/서로 다른 CPU workload·project 위임·UID 교체·회수/만료·장애 수용이다. 운영 endpoint/CA·OIDC·watch/log·restore/HA·일반 학습/멀티노드 추론은 남아 있다. cluster_access=false, 선택형 kubernetes_reader=experimental-loopback-tls-exec-v1이며 전체 Kubernetes proxy를 뜻하지 않는다.

## v0.31 당시 판정

[사용자 세션 계약](cluster-session-contract.md)에 따라 승인과 독립된 Provisioning/Active, provider/issuer/lease 세대와 현재 권한에 결합한 전용 cluster token을 구현했다. 고정 Job/Pod snapshot API와 Python client·CLI를 연결하고 기존 lease의 provisioning_state/credentials_available를 실제 세션 상태로 투영한다. probe와 다른 MAC domain/issuer/키/epoch를 사용하며 임의 미등록 token·사용자 대리 발급을 거절한다. 조회 도중 회수/재검증된 buffer를 버린다.

로컬 실제 TLS/API/client/CLI 재시작·소유자/명시 project 위임, 발급 중 crash/감사 실패·회전/멱등성·현재 권한을 검사했다. 실제 지정 클러스터에서는 새 읽기 SA와 임시 중앙 DB를 결합해 provider 활성화→세션 활성화→발급→DB 재연결→회수를 통과했다. 미등록 attempt는404이며 실제 실행 객체의 snapshot을 읽었다고 계산하지 않는다. CPU/GPU Job은0, 두 scope 각6개 자원과 임시 DB를 정리했다.

다음은 R-07b3 Kubernetes 호환 제한 경로·gateway TLS/주소·credential 없는 kubeconfig/CLI exec다. 현재 개발용 loopback JSON snapshot API이며 kubectl 호환을 제공하지 않는다. cluster_reader는 experimental-session-snapshot-v1, 광의 cluster_access는false다. 전체 결과는 [개발 증거](development-evidence.md)를 따른다.

## v0.30 당시 판정

[provider 계약](reader-provider-contract.md)에 따라 숫자 IP의 고정 HTTPS origin·명시 CA·전용 SA만 사용하는 제한 transport와 Checking/Verified/Active/Failed/Revoked 상태를 구현했다. 검증을 시작하면 이전 Active를 닫고, 현재 구성/권한·300초 증거 기한·관리자 승인 후에만 활성화한다. schema025·API/client/CLI·내부 reader 결합과 API 재시작/회수 중 응답 폐기를 검증했다.

지정 테스트 클러스터의 독립 namespace 두 곳에서 실제 SA 신원·19개 권한 조합·빈 Job/Pod 목록·Secret/ConfigMap403·계정 삭제 후 token401을 확인했다. 각6개 생성 자원을 UID 조건으로 삭제했고 잔여 객체와 CPU/GPU Job은0이다. 이는 upstream 검증이며 실제 cluster와 중앙 provider 활성화 DB를 묶은 시험이나 사용자 kubeconfig 수용이 아니다. 전체 회귀·패키지·과거 이력 보존은 [개발 증거](development-evidence.md)를 따른다.

다음은 R-07b2-N3의 별도 cluster audience와 lease Provisioning/Active, 이어 제한 gateway 및 kubeconfig/CLI exec다. 현재 probe audience·cluster_access=false를 유지한다. 일반 학습/추론·OIDC·운영 endpoint/TLS·restore/HA 수용은 여전히 남아 있다.

## v0.29 당시 판정

[실행 객체 계약](execution-objects-contract.md)에 따라 CPU/단일 GPU의 journal 참조와 DDP group 참조를 중앙 명령·attempt·소유자에 연결한다. 불변 UID 증거를 연속 ACK 이후에만 허용하고 현재 lease owner/project 권한을 다시 검사하는 API/client/CLI를 추가했다. 내부 제한 reader는 Job/Pod allowlist·UID/controller 검증·민감 필드 제거·scope/권한 재검사로 조회 도중 회수된 응답을 폐기한다.

제한 reader의 network transport·전용 신원/RBAC와 활성화 증거는 미구현이며 실제 gateway로 공개하지 않았다. 제품 로그인으로 중앙 증거를 조회할 수 있지만 probe 토큰으로 Kubernetes를 조회하거나 kubeconfig를 발급할 수 있는 단계는 아니다. cluster_access=false를 유지한다. 전체 검증과 보존 기록은 [개발 증거](development-evidence.md)를 따른다.

## v0.28 당시 판정

[개발용 발급자 계약](access-issuer-contract.md)에 따라 별도32byte 키·외부 epoch와 DB 활성화를 묶어 최대60초 credential을 발급한다. 전용 probe는 현재 승인·membership/principal/agent/승인자 revision·발급 세대·대상 pin을 검사한다. 과거 GET projection이나 MAC만으로 접근을 허가하지 않는다. 회전 이전 프로세스·미등록/위조/만료 token·DB 장애를 거절하며 CLI는 token을 출력하지 않는다.

현재 audience는 개발용 probe 전용이고 cluster_access=false다. Kubernetes 객체 provider/권한 필터·Active provisioning·kubeconfig/ExecCredential·watch/log는 아직 없다. DB restore 시 새 외부 epoch와 이전 프로세스 중지가 필요하며 DB+설정 동시 rollback을 자동 탐지하는 외부 anchor는 미구현이다. 이번 실제 cluster/GPU 호출은0이며 최종 시험 수치는 [개발 증거](development-evidence.md)를 따른다.

## v0.27 당시 판정

[AccessLease 계약](access-lease-contract.md)의 관리 기능을 schema022와 별도 Identity application/port/adapter/API/CLI로 구현했다. 소유자의 membership·principal과 agent 대상 pin/revision, 승인자의 현재 관리 권한을 확인하며 disable→restore 후에도 이전 승인이 부활하지 않는다. DB 시각으로 즉시 만료를 표시하고 갱신은 승인을 제거한다. 승인된 metadata는 Active나 발급된 credential이 아니다.

실제 loopback HTTP/CLI 재시작·멱등 재전송, 동시 key/CAS·감사 rollback·타인/tenant 격리·TTL 경계를 검사했다. 기존 DDP fixture의 GPU2/180,000μC hold·잔액·회계/재고는 lease 승인·회수 전후 불변이다. 이번 원격 cluster 호출/CPU·GPU Job/설치/새 영속 DB는0이다. 최종 검증 수치는 [개발 증거](development-evidence.md)를 따른다.

다음은 R-07b 개발용 제한 issuer/gateway·현재 lease gate·object allowlist/credential 회수와 제한 kubeconfig/exec auth다. OIDC/provider/audience·gateway TLS/주소·운영 키 정책은 미확인이다. 운영 발급이나 실제 Kubernetes 사용자 접근을 완료했다고 표시하지 않는다.

## v0.26 당시 판정

[조사 연결 계약](inventory-links-contract.md)에 따라 scope/등록 attempt의 참고 관계를 불변 snapshot·timeline·감사와 함께 원자 저장하고 API/client/CLI·workload diagnostics에서 양방향으로 조회한다. 당시 사건과 나중에 생긴 사건을 구분하며 현재 ACL·source/namespace UID·scope CAS·멱등 재시도를 검사한다. 관리자가 연결해도 scope 해제/attempt Recovered/예약·Credit 반환은 자동 발생하지 않는다.

관련75개 검사를 통과했고 실제 HTTP/CLI 서버 재시작·멱등 재생과 schema020→021의 기존 이력 보존을 검증했다. DDP fixture의 GPU2/180,000μC hold·잔액·원장은 연결 전후 불변이다. 이번 원격 클러스터 호출/CPU·GPU Job/새 영속 DB는0이다. 최종 전체 회귀는 [개발 증거](development-evidence.md)를 따른다.

중앙 명령과 scope pin의 일치가 과거 물리 Job/Pod 소유권 증명은 아니다. 자동 소유권 연결은 agent UID 증명 공급자가 필요하다. 다음 구현은 기존 [접근 설계](cluster-access.md)의 운영 권한·AccessLease lifecycle 및 API/CLI를 시작하는 묶음이다. 실제 credential/gateway·OIDC·독립 deadline/물리 fencing과 일반 학습/추론은 남아 있다.

## v0.25 당시 판정

[실제 중앙 inventory 계약](inventory-live-contract.md)에 따라 새 schema020 DB와 GPU0 scope에서 bind→고아 Job 조사→Authorize 차단→UID 삭제→검토 CAS→중앙 ACK 응답 유실→동일 journal 재개→실제 CPU 실행/취소·회계/Credit→Job/Pod/SA 정리를 통과했다. CPU250m 할당12초,3,000,000millicore-ms와12,000μC가 일치하며 잔액188,000μC, hold/예약0이다. CPU Job1개와 suspended orphan1개이며 GPU 작업은0이다.

worker의 재시도 진단은 이제 일반 Problem 이름 대신 InventoryQuarantined 등 도메인 오류 코드를 보존한다. 실제 node/network partition, 운영 OIDC·전용 권한, scope/attempt 사건 연결과 물리 fencing/독립 deadline은 남아 있다. 다음 구현은 scope와 attempt 사건의 명시적 연결·조회다. 최종 전체 회귀 결과는 [개발 증거](development-evidence.md)를 따른다.

## v0.24 당시 판정

[중앙 inventory 계약](inventory-control-contract.md)에 따라 scope binding·scan 전송·revision/digest 검토·현재 권한 재검사·agent 적용을 API/CLI로 연결했다. 중앙 관리 모드의 local 해제 우회를 차단하고, scope 제어 장애 중 기존 Stop·관측·Credit 보존을 검증했다. 관련106개 회귀와 실제 로컬 HTTP/CLI 시험을 통과했다. 실제 원격 cluster의 중앙 검토 여정은 다음 단계이며, 이번 GPU 작업은0이다.

다음은 새 CPU 전용 scope의 실제 중앙 inventory 여정 검증이다. scope/attempt 사건 연결·운영 OIDC/전용 권한·물리 fencing/독립 deadline은 남아 있다. 전체 시험 결과는 [개발 증거](development-evidence.md)를 따른다.

## v0.23 당시 판정

[수집기 retirement 계약](collector-retirement-contract.md)에 따라 Complete/Expired/Quarantined를 구분하고 중앙 철회·미확인 backlog 보존·ACK 유실 복구·24시간 이후 수동 GC를 연결했다. schema019와 로컬 부분 업그레이드, agent 권한·API/CLI, quota/Credit 불변을 임시 DB/HTTP 시험으로 검증한다. 이번 실제 cluster/GPU 작업은0이며 장기 retention·운영 부하·전용 collector 신원은 남아 있다.

다음 구현은 G-02c inventory의 중앙 조사·검토 CAS·권한/감사 연동이다. 전체 결과는 [개발 증거](development-evidence.md)를 따른다. 아래 v0.22 이후의 표현은 해당 버전 당시 이력이다.

## v0.22 당시 판정

[장애 경계 계약](failure-boundaries-contract.md)에 따라 연결 오류·한 attempt의 관측 실패가 다른 실행의 정리를 막지 않도록 변경했다. 늦은 생성 응답에 원래 시간 경계를 재검사하고, 고아/UID/spec/누락 증거는 신규 생성 gate를 닫는다. 검토 digest와 새 목록에 근거한 local CLI 해제 경로를 제공한다. DDP의 Service UID 유실 후 잘못된 조기 반환도 수정했다.

[새 실제 증거](../evidence/failure-boundaries-2026-09-17.json)는 GPU0 CPU Job2개와 suspended orphan1개의 시험이다. 중앙 DB/Credit 계상·실제 network partition 시험은 아니며, 중앙 예약/hold 보존·정산은 임시 DB 자동 통합 시험으로 확인했다. 새 scope 10개 준비 자원과 Job/Pod 삭제·SA 철회·과거10DB 미개방/중지를 확인했다. 5초 grant의 실제 할당은 종료 정리까지10초였으므로 독립 물리 deadline을 통과 처리하지 않는다.

최종 검사 수와 실행 로그는 [개발 증거](development-evidence.md), 재개 순서는 [인계](status.md)를 따른다. 다음 연결 묶음은 collector 만료/격리/GC와 중앙 inventory 조사 연동이다. 운영 fencing·실제 partition gate는 미완료다.

## v0.21 당시 판정

[연결 계약](rendezvous-contract.md)의 GPU0 DNS 재현/대조를 거쳐 templatev5를 구현했고, [실제 통합](../evidence/checkpoint-clusterip-2026-09-17.json) 3group이 모두통과했다. 기준→저장→복원수치일치·보고30건·API단절/collector crash재전송·lineage/Credit을함께확인했다. source21초를뺀39초안에child26초사용, 총148,000μC/잔여852,000μC다. 전용자원정리·GPUprocess0·전체10DB중지다. 관련118개통과, 전체405개회귀도542.63초에통과했다. 겹치는검사수는합산하지않는다.

다음은 G-02c 실행장애경계와 미완료collector의만료/격리/GC다. 전체제품완료율로환산하지않는다.

## v0.20 당시 판정 — 실패 이력 보존

[v4 보고·복원 진행률·계보](checkpoint-reporting-contract.md)를 구현했다. 자동 회귀388개와 후속 대상25개 통과, 현재390개 수집이다. 실제 baseline/save와 Pod보고·수치 복원은 관측했지만 **v4 restore/장애 통합 수용은 미완료**다. 시간초과·시험도구의 직렬 실행/등록 경합·반복 DNS 지연을 [증거](../evidence/checkpoint-reports-cluster-2026-09-17.json)에 보존했다.

8group/16GPU Job과10GPU0 Job, 실패 포함591,000GPU-ms/μC, 잔여409,000μC. 모든hold/예약Released·전용자원/토큰정리·GPUprocess0·아홉DB중지다. 아래 과거 이력의 잔액/시험 수와 합산하지 않는다.

## 검증 수준 — 과거 이력

v0.19의 [checkpoint 계약](checkpoint-restore-contract.md)과 [실제 증거](../evidence/checkpoints-cluster-2026-09-17.json)를 추가했다. 전체370개 회귀와 이후 추가한 독립 관찰1개가 통과했다. 기존344개+checkpoint27개로 현재371개가 수집되며, 겹치는 재검사를 합산하지 않는다.

실제4 group/8 GPU Job 중 첫 baseline은 TimedOut으로 보존했다. 후속 baseline6step→save2step→restore4step의 양 rank RNG는 정확히 같고 model/momentum/lr는 오차1e-6 이내다. 원본18초 사용 뒤 재개42초 한도·새hold144,000μC를 확인했다. 실패 포함217,000GPU-ms=217,000μC, 잔여783,000μC다. 저장소/아티팩트 GPU0 Job8개도 실행했고, 저장 중exit73 뒤 manifest 없는 복원을 거절했다. PVC/PV/StorageClass 포함17개 준비 자원·모든 시험Job/Pod/Service를 정리했다. 양SA200→401·GPUprocess0·여덟DB중지를 확인했다. 과거7DB는 열지 않았다.

아래 v0.18과 이전 결과는 별도 이력이며 잔액을 합치지 않는다.

v0.18의 [실제 Pod 보고 계약](pod-reporting-contract.md)과 [개발 증거](development-evidence.md)에 최종 시험 수·정적 검사·패키징 결과를 기록한다. 원본11 checksum·요구268행을 보존하며 시험 수를 기능 완료율로 바꾸지 않는다.

[이번 실제 증거](../evidence/pod-reports-cluster-2026-09-17.json)는 정상/중앙 단절·수집기 crash의 두 DDP group에서 실제 Pod step 보고16건을 저장했다. producer4개 철회·local report token 제거,124,000GPU-ms=124,000μC·Credit 잔여876,000μC, GPU4 Job/Pod·Service2 및 준비14자원을 정리했다. 양 SA200→401·GPUprocess0·일곱 DB중지를 확인했다. 새015 DB만 열었으며 과거6 DB와 Unknown CPU 예약을 보존했다.

v0.17의 [이전 증거](../evidence/ddp-recovery-report-2026-09-17.json)는 전체 rank 독립 복구50,000GPU-ms·μC와 **합성 로컬** SDK4건이며 별도 이력으로 유지한다.

이전 [v0.16 DDP 검증](multinode-cluster-validation.md)과 [v0.15 단일 GPU 검증](gpu-cluster-validation.md)은 별도 이력이다. 보고/ETA는 Credit 금액이나 물리 할당을 바꾸지 않는다.

## 다음 우선순위

고정v5 G-03d와 v0.22의 제한된 G-02c agent 장애 경계를 검증했다. collector 만료/격리/GC·backlog 보존은 v0.23에서 연결했다. inventory 중앙 조사·검토·적용은 v0.24에서 연결했다. 다음은 새 CPU scope의 실제 중앙 검토 여정 검증이다. 독립 deadline·실제 node partition·운영 fencing은 별도 수용 gate다. [현재 인계](status.md)의 범위와 종료 조건에 따라 구현→시험→수정→후속 의존 작업을 이어간다.

추론·사용자 제한 kubeconfig·OIDC/배포·운영 부하는 미완료다. 전체 요구는 [추적표](traceability.md)268행이며 전체 개발 완료 퍼센트는 확정하지 않는다.
