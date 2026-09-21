# 사용자 정의 작업과 실행 어댑터

v0.85: **[사용자 LWS 추론 명세·API/CLI·원자 quota/Credit 예약·compiler·내부 그룹 준비](user-serving-contract.md)를 연결했다.** 현재 정책/권한 재검사, 미전송 중지/반환과 전송 불확실성의 Unknown 보존을 검증한다. 공개 start·사용자 gateway·실제 LWS/GPU 수용은 남으며 [현재 상태](status.md)를 따른다.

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

v0.72 / 2026-09-20: **UW-03b1 일반 원자 quota/Credit 예약·취소·만료/철회 회수 구현.** [계약](user-workload-reservations.md)의 Reserved는 실행 전 예산 보류이며 GPU 점유가 아니다. UW-02b/03b2 live 바인딩·실행 journal/수명/정산과 UW-04 실제 수용은 후속이다.

v0.71 / 2026-09-20: **UW-03a 서버 제출·운영자 정책·조회/취소·quota/Credit 사전 점검 완료**. [구현 계약](user-workload-submissions.md)의 AwaitingAdmission은 저장된 의도이며 아직 예약/실행하지 않는다. UW-02b/03b live UID/권한·원자 admission·dispatch/정산과 UW-04 실제 수용은 후속이다.

v0.70 / 2026-09-20: **UW-02a 오프라인 compiler·바인딩·snapshot 대조/운영자 CLI 완료**. [구현 계약](user-workload-compiler.md)은 단일 컨테이너와 Volcano 학습의 suspended 객체를 생성한다. UW-02b/03 live 참조·일반 제출/admission·재조정/취소/회계 및 UW-04 실제 수용은 후속이며 UW-02 전체 완료는 아니다.

v0.69 / 2026-09-20: **UW-01 명세·오프라인 검증·계획·Python/CLI 완료**. 실제 필드는 [구현 계약](user-workload-contract.md), [예제](../../examples/user-workloads/README.md)를 따른다. UW-02~04 일반 제출/실행 연결과 실제 수용은 후속이다. 아래는 제품 책임과 후속 설계다.

2026-09-19, 사용자 확인: **작업의 코드·모델·데이터·학습/추론 방식은 사용자가 정한다.** 플랫폼은 공용 자원의 접근, 배치, 사용 한도, 수명과 관측을 관리한다. Python API/CLI만으로 제출·조회·취소·로그·정산이 가능해야 하며 UI는 선택 사항이다.

## 현재 구현과 제품 목표의 차이

현재 CPU/GPU/DDP/checkpoint 작업과 serving v1은 시험용 실행 구성을 사용한다. `EngineConfiguration.model`의 `trial-model`, 고정 Qwen 추론 계획, 고정 GPU 학습 코드는 실제 구현 제한이다. 일반 사용자 모델 제출을 이미 지원한다고 표현하지 않는다. 시험 구성은 scheduler·권한·회계·장애 경계의 검증 자료이며 제품의 모델 허용 목록이 아니다. 이를 단순 문자열 확장으로 공개하면 이미지/명령/볼륨/수명 검증이 빠지므로 새 사용자 작업 계약을 연결한다.

## 책임과 확장 경계

| 주체 | 결정하는 내용 |
|---|---|
| 사용자 | 이미지/코드 버전, argv, 공개 환경 변수, 데이터·모델·결과 위치, 프레임워크, 요청 자원/노드 수, 실행시간, 보고·복원 지원 여부 |
| 플랫폼 정책 | 사용자·팀·프로젝트 권한, quota/Credit/시간, 허용 이미지 출처·네트워크·저장소 참조, node pool과 우선순위 |
| 실행 어댑터 | 단일 컨테이너, torchrun/DDP, Volcano gang, LWS serving 그룹 등 실행·취소·정리 방법과 명시 capability |
| 사용자 프로그램 | 실제 학습/추론 계산, 분산 통신 참여, 선택한 SDK의 진행 보고·체크포인트 처리 |

작업마다 새 플랫폼 코드나 운영자 모델 등록을 요구하지 않는다. 사용자는 검증된 실행 어댑터와 호환되는 임의의 코드를 선택한다. 새 분산 프로토콜·엔진 동작은 어댑터 capability 확장이 필요할 수 있다. Volcano는 학습/추론 공통 배치 계층이며 사용자 코드의 분산 통신을 자동 구현하지 않는다.

## 제출 명세 — 오프라인 계약 구현, 서버 제출 API는 후속

공용 `WorkloadSpec`과 canonical revision digest를 구현했다. 불변 `WorkloadRevision` DB 저장은 UW-03에서 연결한다. 기존 시험 API 필드를 변경하지 않고 별도 schema/version으로 추가한다. 새 사용자의 일반 작업은 UW-01~04를 통과한 뒤 활성화한다.

| 필드 | 계약 |
|---|---|
| `project_id`, `kind` | 현재 프로젝트 권한과 `batch`/`training`/`serving` 선택 |
| `images` | 사용자가 선택한 OCI 이미지의 확정 digest. 혼합 아키텍처이면 OCI index와 해석한 각 image digest를 기록 |
| `argv`, `working_directory` | shell 재해석 없이 argv 배열로 전달. 실행 파일/모델 이름 allowlist는 두지 않음 |
| `environment`, `secret_refs` | 공개 값과 프로젝트 범위 Secret 참조 분리. secret 원문은 제출 기록·로그·감사 응답에서 제외 |
| `storage_refs` | 사용자 권한이 있는 데이터/model/output 참조와 mount/read-only 설정. hostPath·임의 PV 선택은 노출하지 않음 |
| `resources` | 노드/worker 수, worker당 CPU/RAM/GPU, GPU 유형·topology 필요/선호, 최대 실행시간 |
| `adapter` | 버전 고정된 실행 방식과 최소 구조화 옵션. raw PodSpec·RBAC·scheduler 플러그인 설정은 사용자 payload로 받지 않음 |
| `reporting`, `checkpoint` | 프로그램의 보고 방식과 복원 capability. SDK 미사용은 ETA=`unknown`, 자동 checkpoint 복원 불가를 명시 |
| `network_profile` | 프로젝트 정책이 허용한 프로필을 참조. 분산 worker 통신 및 필요 저장소 접근은 실행 어댑터가 구성 |

모델·데이터 참조는 임의 URL을 중앙 서버가 바로 다운로드하거나 코드를 실행하게 만들지 않는다. 이미지/프로젝트 저장소/작업 컨테이너의 허용 egress를 이용한다. 사용자 명령 실행은 작업 컨테이너에서 이루어지고 API·scheduler·관측기는 사용자 모듈을 import하지 않는다.

`validate → policy/quote → atomic admit → compile → reconcile`을 분리한다. 먼저 어댑터 지원/입력/권한을 확인하고 실제 admission에서 현재 quota·Credit·시간을 재검사한다. 재시도는 같은 불변 revision을 참조한다. 취소·만료·노드 단절은 현재의 전체 rank 반환/Unknown 규칙을 따르며 사용자 종료 보고만으로 자원을 반환 처리하지 않는다.

## 관측 기능을 일반 작업 실행의 필수 조건으로 만들지 않는다

일반 작업의 정산은 GPU 자원시간에 기반하며 모델 이름이나 텐서 hash가 필요하지 않다. 텐서 측정은 **관리형 추론 endpoint가 지정한 모델 세대를 제공하는지 확인하는 선택된 엔진 capability**다. 사용자 Python 프로그램 전체의 정직함이나 계산 의미를 증명하는 기능이 아니다.

관리형 추론에서는 제출된 모델 bundle, 로드 방식, 실행 이미지, 병렬/양자화 설정을 묶은 layout을 만든다. rank마다 다른 shard를 가질 수 있다. 새 모델 또는 LoRA/가중치 변경은 새 revision/generation이지만 반드시 수동 운영자 승인이라는 뜻은 아니다. 검증된 adapter의 자동 검증 경로를 사용할 수 있다. 독립 기대값 생성·신뢰 등록은 아직 미구현이며, 현재 측정값을 읽어 즉시 기대값으로 신뢰하는 자동 학습은 허용하지 않는다.

PyTorch/vLLM의 특정 tensor hook을 지원하지 않는 작업은 일반 batch 실행의 후보로 남는다. 해당 hook을 요구하는 관리형 endpoint 기능만 `UnsupportedCapability`로 구분한다. 실행 가능성과 ETA·체크포인트·모델 증명 지원 여부는 API/CLI에서 각각 보고한다.

## 다음 구현 티켓과 검증 기준

| 티켓 | 산출물 | 완료 기준 |
|---|---|---|
| UW-01 | 사용자 WorkloadRevision schema·오프라인 validation·CLI 예제 | 서로 다른 두 사용자 코드/모델을 제품 코드 수정 없이 표현; argv 원형 보존; quota/time 상한·권한 없는 참조·privileged 옵션 거절; 지원하지 않는 capability의 명확한 진단 |
| UW-02 | 컨테이너/Volcano compiler와 adapter registry | 단일 노드/멀티노드 공통 revision; rank·rendezvous·볼륨·신원·기한 결합; raw spec 우회 차단; 재조정 후 중복 생성 방지 |
| UW-03 | 기존 API/client/CLI·admission·Credit·취소 연결 | 동시 제출/멱등성·현재 권한·예약/차감·SDK 없는 ETA unknown·실패/취소/전체 rank 반환 검증 |
| UW-04 | 일반 작업 실제 수용 | 서로 다른 사용자 프로그램 2개, 실제 2노드 사용자 학습, 관리형 추론은 별도 모델 2개; CPU/local 계약 검증 후 건강한 클러스터에서 GPU 시험 |

UW-01의 로컬 계약/검증을 완료했다. 다음 큰 묶음은 UW-02 compiler와 UW-03 제출/admission 연결이다. 텐서 측정의 원격 신뢰/엔진 연결을 기다리느라 일반 작업 제출 개발 전체를 멈추지 않는다. R-04c3b4b의 [측정 모듈](tensor-measurement-contract.md)과 R-04c3b4c 요청 차단은 관리형 추론 경로로 별도 진행한다.

FR-02/03/07/14/15/16/20/21/24/29/49/50/87·UR-02의 제품 범위를 명확히 한다. 기존 [요구사항 추적표](traceability.md) 원본과 수용 상태는 유지한다. UW-01의 제한 완료 증거는 구현 계약과 검증 JSON에 연결하며 UW-02~04의 실행 완료로 확대하지 않는다.
