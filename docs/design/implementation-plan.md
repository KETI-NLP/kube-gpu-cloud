# 첫 구현 티켓·후속 단계·완료 기준

v0.93: **[사용자 LWS 자원량·UID 이력과 중앙 Credit 정산](user-serving-metering.md)을 연결했다.** CPU-only/GPU 승인 자원에 맞춘 사용량, 누락·지연·중복 보고와 독립 승인/원자 반환을 검증한다. 합성 증거 시험이며 실제 독립 관측/fence·GPU 정산 수용은 남는다. **[첫 팀 사용판의 완료 기준](pilot-release-plan.md)을 P1 추론 완결 → P2 설치/사용자 여정 → P3 배포 수용으로 고정했다.** [현재 상태](status.md)의 증거와 미완료 경계를 따른다.

아래는 이전 단계 기록이다.

v0.92: **[진행 중 요청 drain·현재 의존 객체/양 rank 관측·재시작 복구](user-serving-drain-recovery.md)를 구현했다.** API/Python/CLI의 불변 drain 기한, 새 호출 차단·기존 호출의 조건부 완료와 worker 중지를 연결한다. 권한 철회·기한·graph 이상은 즉시 중지가 우선하며 전송된 Credit은 독립 반환 증거 전까지 Unknown이다. [현재 상태](status.md)에서 실제 검증과 남은 범위를 확인한다.

아래는 이전 단계 기록이다.

v0.91: **[내구 placement 승인 registry·API/Python/CLI](serving-placement-registry.md)를 연결했다.** 승인 세대 CAS·불변 이력·철회·기한/승인자 재검사와 원자 quota/Credit 준비를 지원한다. 프로필 등록 뒤 API 재시작 없이 실행 준비하며 철회는 기존 중지 경로로 이어진다. graceful drain·독립 사용량/전체 반환/GPU 정산과 운영 배포는 남으며 [현재 상태](status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.90: **[control-plane TLS와 실제 제품 API·worker·멀티노드 CPU 흐름](serving-control-plane.md)을 연결했다.** 별도 두 scope에서 사용자 프로그램 결과20/60, 단일 invocation/replay·frontend 차단·중단 후 Unknown Credit 보류를 확인했다. 운영 OIDC/DB·registry/drain·독립 반환/GPU 정산은 남으며 [현재 상태](status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.89: **[운영 placement resolver·prepare API/Python/CLI](user-serving-placement.md)를 연결했다.** 현재 참조·권한/정책·CAS와 원자 quota/Credit 교체, 중복 요청·조회 중 철회 및 합성 cluster/engine을 사용한 제품 API 전체 흐름을 검증한다. 실제 클러스터 control/data-plane 배포·GPU/독립 반환 정산은 남으며 [현재 상태](status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.88: **[사용자 gateway NetworkPolicy·TLS 바인딩](user-serving-gateway-network.md)을 구현하고 실제 두 노드 CPU HTTPS 결과20/60과 잘못된 label/namespace 차단을 확인했다.** 전체69bootstrap 객체·executor를 정리하고 기존 controller/webhook·35DB를 보존했다. 제품 API 전체 클러스터 여정·운영 resolver·GPU/Credit은 남으며 [현재 상태](status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.87: **[사용자 실행 경로 등록·공개 실험 start·인증된 JSON gateway](user-serving-dispatch-gateway.md)를 API/Python/CLI와 전용 worker에 연결했다.** 현재 권한·승인 세대·양 Pod UID, 응답 유실/중지 뒤 재전송·결과 차단을 새 DB와 loopback TLS에서 검증했다. 실제 클러스터 gateway ingress/TLS·자동 참조 resolver·사용자 GPU/Credit 수용은 남으며 [현재 상태](status.md)를 따른다.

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

v0.72: **UW-03b1 [일반 원자 quota/Credit 예약·취소·만료/철회 회수](user-workload-reservations.md) 구현.** 다음 UW-02b/03b2는 인증된 live 참조·실행 coordinator·intent/UID journal·중복 생성 방지·활성화 기한·전체 rank 종료/반환/정산이다. 예약 전용 subject의 실행 전환은 금지하며 일반 실행 admission과 중복 hold가 생기지 않는 계약을 먼저 연결한다. migration043은 새 임시 시험 DB에만 적용한다.

v0.71: **UW-03a [서버 정책·불변 제출/API/client/CLI·취소·현재 예산 점검](user-workload-submissions.md) 완료.** 원자 quota/Credit 예약과 일반 실행은 미연결이다. 다음 UW-02b/03b는 인증된 live 참조 해석·일반 coordinator·예약·생성 intent/UID journal·활성화 직전 기한·전체 rank 취소/정산을 함께 연결한다. migration042는 임시 시험 DB에만 적용한다.

v0.70: **UW-02a [오프라인 compiler·바인딩·snapshot/CLI](user-workload-compiler.md) 완료.** UW-02 전체의 재조정/중복 실행 방지는 미완료다. 다음 큰 묶음 UW-02b/03은 immutable revision/API/client/CLI·인증된 현재 참조 해석·계층 quota/내부 Credit admission·생성 intent/UID journal·활성화 기한 재계산·전체 rank 취소/반환이다. SDK/checkpoint/LWS compiler·이미지/CNI/storage 및 actual GPU 수용은 별도 남는다.

v0.69: **UW-01 [명세·오프라인 정책/자원 계획·Python/CLI](user-workload-contract.md) 완료.** 다음 큰 묶음은 UW-02 single-container/Volcano compiler·image/storage/secret runtime binding → UW-03 immutable revision/API/client/CLI·현재 권한/계층 quota/Credit·취소/반환이다. offline snapshot의 성공을 admission으로 해석하지 않는다. UW-04 actual user-program GPU 수용은 건강/UID preflight 후이며 관리형 추론 engine hook/내구 fence는 별도 유지한다.

v0.68: R-04c3b4b-measurement-core [모델명 독립 tensor 측정/세대/서명 계약](tensor-measurement-contract.md)을 로컬 CPU 범위에서 구현했다. **다음 큰 묶음에 UW-01 사용자 이미지·argv·저장소·자원 계약/validation/CLI를 포함**한다. [UW-01~04](user-workloads.md)는 현재 시험 profile을 일반 사용자 작업으로 확장하는 명시 티켓이며 아직 구현 전이다. 관리형 추론의 실제 PyTorch/vLLM hook·독립 layout 생성/원격 signer·v2 provider 연결, 내구 ingress fence·외부 epoch·실제 GPU 수용은 별도 남는다. 일반 batch 실행에 tensor hash나 모델별 수동 등록을 필수화하지 않는다.

v0.67: R-04c3b4b-transport [전용 provider·권한·RBAC 검토](serving-provider-contract.md)를 구현했다. 다음은 **R-04c3b4b-measurement rank별 실제 모델 측정·reload generation·독립 signer 계약/hook → R-04c3b4c ingress 내구 tombstone/지연 요청 차단 → 외부 권한 epoch와 부하 수용 → 건강/새 UID 후 실제 GPU 수용**이다. 파일 lock·논리 모델 ID·rank tensor hash를 분리하며 일반 abort 성공을 durable fence로 취급하지 않는다. reader/RBAC는 아직 설치하지 않았다.

v0.66: R-04c3b4a [독립 witness·전체 UID graph 검증](serving-witness-contract.md)을 구현했다. 다음은 **R-04c3b4b 실제 모델/rank 측정 observer·전용 reader 권한·외부 key/epoch 수용 → R-04c3b4c 엔진 내구 request fence capability 수용 → 노드 건강/새 UID 후 R-04b-GPU → allocation/운영 gate**다. 이번 root loader는 runtime 측정 source용이며 termination authority 등록 기능을 대신하지 않는다. 기존 v0.65 복구는 기본 비활성을 유지한다. 아래는 버전별 이력이다.

v0.65: R-04c3c의 [독립 요청 종료 서명·복구 경로](invocation-recovery-contract.md)를 구현했다. 다음은 **R-04c3b4 독립 live witness·durable request fence capability의 운영 수용 경로 → 노드 건강/새 UID gate 후 R-04b-GPU → allocation 반환·운영 gate**다. 임의 HTTP cancel/Pod404를 증거로 받지 않으며 실제 provider는 미확인·기본 비활성이다. 아래는 버전별 이력이다.

v0.64: R-04c3b3의 [서명 검증·파일 catalog·offline 검토](serving-catalog-contract.md)를 구현했다. 실제 GPU 자료/운영 live witness 수용은 남는다. 다음 큰 묶음은 **R-04c3c 독립 호출 종료·회수 증거 계약/adapter → 노드 건강·새 UID·독립 live witness 및 실제 GPU 수용 → 운영 gate**다. 임의 slot 해제·과거 DB migration·클러스터 변경은 하지 않는다. 아래 버전은 이력이다.

v0.63: R-04c3b2 [backend 등록/회수·전용 호출 인증](serving-backends-contract.md)의 local 계약을 구현했다. 다음은 **R-04c3b3 독립 수용 증거 검증/catalog adapter → 노드 건강·UID 재검증 후 R-04b-GPU 실측 → 독립 호출 종료/반환·운영 gate**다. 운영 catalog/OIDC/외부 회수 epoch가 없다는 제한을 유지한다. 아래 버전은 이력이다.

v0.62 우선순위: **R-04c3b2 backend 등록/회수·전용 audience의 local 계약 → 노드 건강/재등록 후 R-04b-GPU 실제 2노드 수용 → 독립 호출 복구/할당 종료·운영 gate**. R-04c3b1의 [호출 철회·결과 삭제·복원](serving-invocation-disposition-contract.md)을 구현했다. workstation1은 워커이고 control-plane·etcd는 workstation2다. [재등록 인계](workstation1-rebuild-handoff.md)의 디스크 I/O 건강 gate를 공간 확보만으로 해제하지 않는다. C-OBS-03c·보존 TTL/독립 삭제 이력은 후속이다. 아래 버전별 설명은 이력이다.

v0.61 우선순위: **R-04b-GPU 실제 2노드 추론 → R-04c3b 수용된 backend 등록·호출 철회/복구 → 실제 할당/독립 종료·운영 gate**. R-04c3a의 [호출 API·내구 요청·Python/CLI](serving-invocations-contract.md)를 구현했다. workstation1 이미지 저장 공간은 최신 점검에서도 기준 미달이다. C-OBS-03c는 보존된 후속 운영 티켓이며 실제 GPU 추론의 수용을 대신하지 않는다. 최종 검증 집계는 [현재 상태](status.md)를 따른다. 아래 단계 설명은 버전별 이력이다.

v0.50: [Volcano 학습 제어](volcano-training-control-contract.md)와 [추가 RBAC 검토](volcano-training-rbac-review.md)를 작성하고 API/CLI·worker·quota/Credit·내구 생성/중지/정리를 연결했다. smoke profile의 로컬 검증이며 실제 gang 학습·checkpoint/report 확장은 후속이다. [검증 JSON](../evidence/volcano-training-control-2026-09-18.json).

최신 v0.49: [v0.49 NRI 관측 wire](nri-observer-protocol-contract.md) · [학습 Volcano compiler](training-volcano-compiler-contract.md) · [중앙 ACK 설계](observation-ingest-contract.md). P-01 로컬 wire·T-VOL-01 offline compiler를 구현했고 M-04는 계약을 고정했다. 실제 배포/학습 gang·중앙 ACK/정산은 미완료다. 검증은 [실행 기록](../evidence/nri-training-integration-2026-09-18.json)을 따른다.


최신 구현(v0.48): [v0.48 할당 v2·callback 구현](allocation-lifecycle-v2-contract.md) · [Volcano 학습·추론 역할/학습 후속](volcano-training-integration.md).M-01~03의 로컬 모델·callback inbox·capability 조합을 구현했다. 신규80시험과 기존 회귀 결과는 [검증 JSON](../evidence/allocation-lifecycle-v2-2026-09-18.json)을 따른다. FR-02/03/05/07/14/15/16/26/49/50/87·NFR-01/03·UR-02의 제한 구현 증거이며 운영 완료 상태를 올리지 않는다. 다음은 P-01/M-04와 독립 학습 T-VOL-01이다.


최신 검토(2026-09-18/v0.47): R-04c2b2b3-source-review의 [실제 환경·고정 원본 비교](allocation-source-review.md)를 완료했다. 다음 묶음은 [M-01~03](allocation-lifecycle-v2-design.md)의 Python allocation/runtime generation 분리·callback inbox·capability 검증이다. NRI wire 적합성·배포 bundle을 그 뒤 준비하며, 중앙 사용량 발행은 실제 authority/fence 수용에 종속된다.

최신 구현(2026-09-18/v0.46): R-04c2b2b2-event의 [Python 경계 이벤트/내구 journal·CLI](boundary-journal-contract.md)를 구현했다. 다음 묶음은 R-04c2b2b3-source-review의 실제 authority/fence 조사·설치 검토이며, 이후 중앙 등록/ACK를 연결한다. 합성 Closed는 중앙 quota/Credit 반환이 아니다.

최신 구현(2026-09-18/v0.45): [장치 checkpoint](device-checkpoint-contract.md)의 checksum·UID 매핑/현재 runtime 대조·CLI를 구현했다. 다음 묶음은 [경계 이벤트 계약](allocation-boundary-contract.md)의 Python event/authority port·내구 의도/응답·원본/chain 복구와 실제 source 설치 검토다. 원본 이벤트 없는 과거 Unknown을 소급 정산하지 않는다.

최신 구현(2026-09-18/v0.44): [GPU 장치 관측](device-observer-contract.md)의 Unix gRPC·원본 보존·CRI/GPU 교차 대조·별도 서명/CLI와 두 노드 실측을 추가했다. R-04c2b2b2의 현재 snapshot 부분만 완료했다. 다음 UID-bearing allocation 자료/경계 시각 조사·독립 fence/중앙 수신·실제 GPU 모델 수용은 [인계](status.md)를 따른다.

최신 구현(2026-09-18/v0.43): [노드 런타임 관측기](node-observer-contract.md)의 CRI 읽기·원본 보존·서명 journal/CLI와 두 노드 실제 진단을 추가했다. R-04c2b2b 전체 중 첫 수집 기반만 완료했다. 다음 device allocation journal·독립 fence/중앙 수신과 공간 준비 후 실제 GPU 모델 수용은 [현재 인계](status.md)를 따른다.


2026-09-17. v0.13: 사용자 승인에 따라 별도 Git 저장소에서 개발을 시작했다. T-01의 개발 기반과 T-02~06 일부, T-09의 PostgreSQL/fake quota·시간·회계, T-03/04/06의 기존 신원·membership 관리와 내구 철회/감사/진단을 구현했다. T-07의 로컬 agent 등록·내구 명령/관측·journal도 구현했다. T-07 전체와 T-09의 실제 deadline·기간 정정/운영 gate 및 전체 클러스터 통합은 남아 있다. T-08a와 T-07b/T-08b의 첫 CPU Job adapter·자연 완료를 구현했고 API/TLS fixture로 검증했다. [실제 CPU 검증](cpu-cluster-validation.md)에서 제한 SA·image pull·정상 완료·취소·create 응답 유실 복구·GC를 확인했고 관측 시각과 Pod 증거 보존을 수정했다. v0.9에서 T-08d-1의 중앙 worker 격리와 T-08d-2의 조사 이력/API를 구현했다. v0.10에서 CR-01 불변 가격·계정/UTC 기간·소속 snapshot·정수 계산/원장 기반을 구현했다. v0.11에서 CR-02 지급·budget·가격/quote·조회 API/CLI를 구현했다. v0.12에서 CR-03 tenant opt-in·quota/Credit 원자 승인/hold·실행 정산을 구현했다. v0.13에서 CR-04a 기간/만료·승인 기반 금액 정정을 구현했다. CR-04b 미확정 원시 사용량/독립 반환 증거와 잔여 장애/운영 gate가 남았다. 실제 원격 신원·반환 검증 gate를 유지하며 T-07/08 전체 완료로 표시하지 않는다. 현재 증거/미완료 기준은 [개발 검증 기록](development-evidence.md)을 따른다. 아래 표는 전체 목표이며 첫 슬라이스 완료와 구분한다. 실제 담당자는 미배정이며 역할만 제안한다. 문서 완료를 코드 완료로 계산하지 않는다. [전체 추적표](traceability.md)의 시험 경로는 앞으로 만들 경로다.

## M1 시작 티켓

| 티켓 / WP / 담당 역할 | 선행 | 구현 산출물 | 검증·완료 기준 |
|---|---|---|---|
| T-01 / WP-01 / 백엔드 | G-DESIGN 검토 후, M0-D | Python workspace(server/agent/client/cli/sdk 분리), exact lock, lint/type/test CI, 격리 PostgreSQL 개발 profile; 후속 agent image의 arm64/amd64 검증 계획 | 깨끗한 별도 환경에서 install/import; CLI/SDK가 server/K8s 의존 없이 설치. 기존 Conda 변경 안 함. Docker daemon 접근 또는 대체 개발 runner 확보. GPU 불필요 |
| T-02 / WP-02 / 백엔드 | T-01 | domain DTO와 Project/Principal/Role/Workload/Attempt/Operation/Idempotency/Outbox/Grant/Reservation/Usage migration | 실제 PostgreSQL upgrade·rollback/forward 전략, 복합 FK·partial unique, transaction rollback 후 의도/outbox 불일치 0. SQLite 대체 금지 |
| T-03 / WP-03 / 보안·백엔드 | T-02 | local dev identity + object authorization, 운영 OIDC port, 1회 bootstrap 설계 구현 | 타 프로젝트 ID·logs/operation/usage 거절, 만료·비활성 계정 거절; prod+dev-auth 시작 실패. 실제 공유 자원 전 OIDC/RBAC 강화 필수 |
| T-04 / WP-02·15 / API | T-02·03 | validate/submit/get/list/cancel/operation API, Pydantic→OpenAPI snapshot, Python client | 같은 key 20회 병렬 제출도 같은 workload/op, 다른 payload 409, 권한 철회 후 cached 응답 비노출, If-Match 412/428, cursor ACL |
| T-05 / WP-06 / 백엔드 | T-02·04 | claim/lease epoch/retry/outbox/reconcile worker | commit 직후·claim 직후·외부 효과 직후 crash 주입, lease 만료·late ACK·역순 Start/Stop에도 의도/원장 보존 |
| T-06 / WP-07·15 / agent·CLI | T-03~05 | fake runtime와 headless submit/status/cancel/usage 경로 | execution_mode=fake 명시, UI 프로세스 없이 전체 경로, 반환 확인 전 cancel operation 미완료, Unknown→새 attempt 거절 |
| T-07 / WP-05·07·08 / agent·인프라 | T-05·06, ENV-01~05 | 실제 등록/신원, Execution schema, owner UID/epoch fencing, admission bridge, watch/relist, capability | test K8s RBAC/child 경로 우회 거절, create timeout/중복 충돌, watch 만료 relist. 설치 권한·버전 결정은 별도 선행; 모의로 완료 처리 불가 |
| T-08 / WP-07·08 / agent·QA | T-07, 지정 CPU 시험 환경 | 실제 Job adapter submit/complete/cancel | API/worker/agent restart, delayed create vs cancel, parent 재생성 차단, UID·실제 반환 확인. GPU 지원 증거 아님 |
| T-09 / WP-04·11 / 정책·회계 | T-02·03·05·06, 실제 시험은 T-07·08 | 계층 quota·grant·시간·allocation/ledger 최소 경로 | 마지막 1 GPU quota에 50 concurrent 승인 시 1개만 승인, scope 합계 상한 유지, attempt union 시간, 늦은 release·월 경계·시계 역행·중복 정산 검증 |
| T-10 / WP-08·18 / 연구·인프라·QA | T-07~09, ENV-01~10, M0-V | C-GPU2 실제 2노드 학습·준비/통신·실패/취소 | [PoC](poc-plan.md) POC-01~04·06~08·10 증거와 지원 조합. 승인된 GPU 수/시간/namespace 없으면 미실행 명시 |
| T-11 / WP-09·10 / SDK·연구 | T-09·10 + 최소 artifact store | report SDK·ETA·complete checkpoint·resume | POC-05·09, 타 attempt/순서/단위/정상 rollback 구분, 저장 중 crash·누락 shard 거절, optimizer/RNG/step 복원 실측 |
| T-12a / WP-15·16 / 운영 | T-06·07·08 | 최소 Compose/Helm/doctor·headless 설치/관리 예제 | 렌더링/설정·UI off·CPU 경로·삭제 시 데이터 보존. 복구/HA 전체 완료와 구분 |
| T-12b / WP-16·18 / 운영·QA | T-10·11, R-03·07 | 복구/upgrade·GPU/접근권한 검증 증거와 최종 설치 안내 | reinstall/restore·혼재 버전·원장·철회 보존, fake/CPU/GPU 결과 분리 |

T-09의 DB/fake 부분은 T-06과 병행 가능하며 T-10 전에 반드시 통과한다. T-07용 최소 inventory/identity는 전체 WP-05 완료를 기다리지 않고 도입한다. T-11의 최소 artifact 완료 저장은 WP-12 전체 registry/Pipeline을 기다리지 않는다. T-10 전에 엔진만 검증하는 M0-V PoC는 제품 구현과 독립 실행할 수 있지만 이번에는 계획만 작성했다.

사용자 설계 검토 뒤 진행할 구현 세션의 첫 목표는 T-01→T-02→T-03, 이어 T-04~06으로 작동하는 fake 수직 기능이다. 격리 환경 접근이 막히면 가능한 코드/정적 검사를 진행하고 실제 DB 시험을 미완료로 남긴다. 뼈대 생성만으로 T-06 완료를 선언하지 않는다.

## M2~M5 운영 출시 보강 티켓

| 티켓 | 선행 / 주관 | 결과·검증 gate |
|---|---|---|
| R-01 정책·신원 운영 강화 | T-03·07·09 / WP-03·04·05 | OIDC/bootstrap/회수·모든 자식 admission·노드풀·대여·공정 대기·긴급 조치. AT-01·02·06·12 |
| R-02 자산·관측·알림 | T-04·07·11 / WP-12·13 | 불변 template/digest·기본 clone/cache·rank logs/artifact·timeline·구독. AT-07·09·13·18 |
| R-03 배포·복구·업그레이드 | R-01·02·T-12a / WP-16·18 | 격리 restore·철회/epoch 대조·원장·node quarantine·버전 혼재. AT-12·16~20, RV-10 |
| R-04 기본 serving | R-01~03 / WP-14 | API/CLI endpoint/auth/readiness/model/min capacity/owner; POC-11, AT-10. FR-87 초기 필수면 POC-12/AT-45 포함 |
| R-05 선택 웹 | 안정 핵심 API·R-04 / WP-17·15 | P0 화면·UI/CLI 정책 동등·web 제거 중 backend 유지, AT-01·13의 UI 부분 |
| R-07 클러스터 접근·kubeconfig | T-03·07, R-01·03 / WP-03·04·07·15·18 | UR-01 AccessLease/gateway/exec credential·만료/회수·CLI; AC-01~07, 직접 native 채택 시 AC-08. 관리자 token 복사 금지 |
| R-06 출시 수용 | R-01~05·07·T-12b / WP-18 | traceability의 모든 P0/혼합 P0·NFR 기본·AT P0 subset, 성능 목표·증거·운영 책임/복구 목표 확정 |

## M6 확장 묶음

모든 P1/P2를 한 거대한 미정 티켓으로 숨기지 않고 아래 주관 묶음으로 추적한다. 각 FR 수용 기준은 원문 전체가 적용된다. 구현 착수 전에 workload/환경 입력을 확보하고 작은 PR로 재분해한다.

| 티켓 | 범위·주관 | 선행·채택/검증 기준 |
|---|---|---|
| X-01 | 예외·이력 공정성·GPU 대체·최적 배치·예약/backfill·보류·정책 평가 / WP-04 | T-09·R-01; 정책 수요/시간 예약 입력. AT-15·24·25·30·35·48 |
| X-02 | 기간 예산·비용/정정·용량 전망 / WP-11 | T-09 원장 + 실제 비용/기간. AT-11·25·27·50; hard limit 초기 필수면 M2~3 |
| X-03 | Pipeline·HPO·개발 세션·정기실행 / WP-19 | R-01·02; 부모/자식 quota·신원·진행 정의. AT-14·22~24·31·43 |
| X-04 | 데이터 조건/registry/보존/사전 준비/credential/저장 quota/검사/재현 패키지 / WP-12·10 | R-02·T-11; 불변 자산·접근/보존 입력. AT-26·29·33·42~44 |
| X-05 | 검색·협업·초안·일괄·간편/고급·중복 경고 / WP-17·15 | R-05 + API; AT-22~24·30·31·34의 현재 권한 재검사 |
| X-06 | 분산 추론·scale/rollout·요청 정책·LoRA/cache/상주·대체/품질 / WP-14 | R-04 + 모델/엔진/SLO. AT-14·28·40·41·45·46·53; 기능별 PoC |
| X-07 | elastic·이동·복합 역할·GPU 공유·멀티클러스터 / WP-08·19 | T-10·11·R-03; 실제 조합별 의미/fencing. AT-15·21·52 |
| X-08 | 진단·webhook·프로파일링·관측 확장·ETA 평가 / WP-09·13 | R-02; 권한/한도/이력. AT-27·29·32·37·49~51·55 |
| X-09 | 노드 성능/전력·폐쇄망·정기점검·비상/정합성·복구 보강 / WP-05·16·18 | R-03; 인프라 능력/운영 책임. AT-35~38·46~49·54·56 |
| X-10 | 담당자/임시 신원·프로젝트 자동화·보안 등급 / WP-03·04 | R-01; 조직 입력. AT-27·38·39·54 |

## 완료의 증거

각 티켓은 requirement→ticket→실제 code→test→run evidence를 연결한다. code/test가 아직 없으면 예정 경로로만 기록한다. 실제 시험 환경·commit·버전/digest·실행 명령·결과·정리·제약이 없으면 검증 완료가 아니다. P0 제외/하향이나 runtime 의미 변경은 scope+ADR+추적표를 함께 검토한다. 다음 세션 재개 정보는 [status](status.md)에 있다.

## v0.2 의존성 정정과 설계 gate

T-12는 인계 원본의 집합 티켓 이름으로 유지하고 실제 실행은 T-12a/T-12b로 나눈다. 기존 traceability의 T-12 참조는 두 하위 티켓을 뜻한다. `T-12a → R-03 → R-07 → T-12b → R-06` 순서이며 R-03은 T-12b를 기다리지 않는다. T-12가 M3를 선행으로 요구하던 순환을 제거했다. 아래 [검토서](design-review.md)의 G-DESIGN/G-LOCAL/G-K8S/G-GPU 조건을 함께 적용한다.

T-02/04/05/09의 추가 완료 기준은 [트랜잭션 사례 C-01~12](transaction-contract.md), T-07/10의 pool/image/topology/storage 기준은 [지정 테스트 클러스터 설계](test-cluster-development.md)에 있다. raw Kubernetes 우회 방지/독립 deadline 집행/실제 반환 증거가 미검증이면 해당 실제 실행 티켓을 완료로 처리하지 않는다.

## 프로그래밍 설계 검토 후 보완할 수용 기준

[SA-01~09 검토서](software-architecture-review.md)의 개발 전 선택은 [v0.3 구현 계약](implementation-contract.md)에 반영했다. 실제 통합·성능 시험이 필요한 항목은 여전히 열린 상태다. 기존 티켓의 번호·선행 관계·요구사항 우선순위는 유지하고 아래 항목을 해당 구현 전 구체화한다.

| 기존 티켓 묶음 | 추가 보완·검증 |
|---|---|
| T-01·02 | SA-03 허용 import·module port·UoW 단일 commit·패키지 독립성; SA-06 schema/버전 fixture |
| T-02·03·09 | SA-02 guard lock mode/isolation·권한 철회 경합·독립 bucket 병행·공통 cap 정확성 |
| T-02·05·07·11 | SA-01 전송 ID와 action별 효과 키 구분; 반복 checkpoint/grant revision·늦은 명령 시험 |
| T-05·07, R-03 | SA-04 spool 저장·승계·연속 ACK·부분 실패·재스케줄/손상 복구 |
| T-05·09, R-02·06 | SA-05 queue/DB connection 예산·공정성·보존; SA-08 부하 profile·실측 |
| T-04·07·12b, R-03 | SA-06 old/new binary·command/event replay·migration 공존 검증 |
| R-07 | SA-07 gateway 프로토콜/자원 격리, 페이지·watch 만료·회수·느린 client 시험 |
| T-07·10 | SA-09=DR-08의 실제 deadline/반환 공급자·장애 경계 검증 유지 |

## v0.9 관측 격리와 Credit 후속

[조사 계약](observation-investigation.md)에 T-08d-1의 worker 격리와 T-08d-2의 사건/검토 API·CLI·006 migration을 구현했다. 원장/Credit 금액 정정·운영자 강제 반환은 미구현이다. 사용자는 UR-02 내부 Credit 예산을 확정했다. [ADR-008](../adr/008-internal-credit-and-investigations.md)·[상세 설계](credit-budget.md)의 CR-01 가격 정수계산/데이터 → CR-02 지급·예산 API → CR-03 원자 hold/정산 → CR-04 Unknown/정정 → CR-05 운영 gate 순서로 이어간다. FR-16/X-02는 이 요청에 따라 후속 핵심 경로로 앞당기며 GPU·멀티노드·ETA·추론·AccessLease의 원래 목표를 유지한다.

## v0.10 Credit 기반 완료

[CR-01 계약](credit-foundation-contract.md)의007 migration·순수 정수/Fraction 계산·내부 Credit repository와 DB 회귀를 추가했다. 기존 자원 원장과 실행 경로에 가격을 자동 적용하지 않는다. 다음 CR-02 가격 게시/선택·grant/budget·quote/조회 API/CLI 이후 CR-03 원자 hold/admission을 연결한다.

## v0.11 Credit 관리 완료와 전체 진척

[CR-02](credit-management-contract.md)의008 migration·가격 게시/bind·내부 지급·네 scope 월 예산·견적/조회·Python client/CLI를 구현했다. 다음은 CR-03 원자 hold/admission이다. [전체 기능별 진행 현황](development-progress.md)은 코드/자동 시험/실제 CPU 증거와 GPU·멀티노드·ETA·추론·kubeconfig·운영 gate를 구분한다. 테스트 개수를 전체 제품 완료율로 계산하지 않는다.

## v0.12 Credit 원자 집행 완료와 CR-04

[CR-03](credit-execution-contract.md)의009 migration·명시 tenant 활성화·quota+Credit 원자 hold/Authorize·정산/반환을 구현했다. 50동시 승인·다중 project 개인 예산·alias·cap/team 변경·정산 실패 rollback·Unknown/기한 경과·과거 월 채무와 독립 API/CLI/worker를 포함해 전체156개 시험이 통과했다. 두 기존 DB의008→009 보존/재실행도 확인했다.

다음 CR-04는 grant별 사용 배분/만료·기간 초과 채무의 승인된 해결·누락 사용량 및 상쇄 정정과 requester/approver 분리다. 수용 기준은 중복 환급 방지, 만료/재시작/월 경계에서도 hold 보존, 현재 권한/멱등성/감사 원자성, 승인된 정정 전 과거 채무 gate 유지다. 부족 budget scope/needed/available 대기 DTO도 보강한다. 물리 반환 없는 금액 정정이 quota 해제를 허용하지 않도록 분리한다. 실제 Unknown250m/256Mi는 증거 없이 해제하지 않는다.

## v0.13 CR-04a 완료와 CR-04b 검증 기준

[기간/금액 정정 계약](credit-corrections-contract.md)의010 migration·요청/결정 append-only·서로 다른 관리자 승인·원래 기간/소속 예산의 순금액 반영·FIFO/만료 projection·admin 전용 예산 부족 상세를 구현했다. CR-04 전체 완료는 아니다. 다음 CR-04b는 독립 반환 증거의 출처/서명/UID·epoch 검증과 미확정 원시 사용량 복원을 설계·구현한다. 증거 없는 사건은 그대로 Open/Unknown이며 승인 메모·금액 정정·namespace 삭제로 physical quota를 반환하지 않는다.

수용 기준: 불완전/모순/재전송/다른 attempt 증거는 거절, 모든 할당의 종료 증거 전에는 hold/quota 유지, 실제 사용량→가격화→원장/해제의 원자성 및 재시작, 원본 증거와 정정 이력 불변, 별도 요청/검증·승인 주체의 현재 권한 확인. 기존 CPU 실패의 종료 시각을 복구할 자료가 없으면 그 사건의 최종 정산은 진행하지 않는다. CR-05 운영 gate와 단일 GPU/멀티노드 목표를 유지한다.

## v0.18 구현 연결

[실제 Pod 보고 계약](pod-reporting-contract.md)에 G-03b template v2·별도 수집기·원래 만료 내 backlog·수집 상태/credential 철회·API/CLI를 구현했다. version1 manifest와001~014 migration을 보존하며 기존 agent는 report_profile 미광고 시 v2 admission을 거절한다. 다음 migration은016이다. mandatory 보고·checkpoint·운영 log 보존/GC는 별도 gate다.


## v0.30 R-07 접근 구현 연결

R-07a lease 관리(v0.27), b1 개발용 probe 발급(v0.28), b2 실행 UID 증거/제한 투영(v0.29)에 이어 [b2-N1/N2](reader-provider-contract.md)의 고정 TLS upstream·전용 SA 검증·provider 활성화/회수를 구현했다. 실제 클러스터의 읽기 계정 권한/철회와 로컬 DB·API/CLI 활성화 검증을 구분한다. R-07 전체나 AC-01~07 전체를 완료 처리하지 않는다.

다음 N3의 별도 cluster audience·lease Provisioning/Active → b3 제한 gateway·kubeconfig/exec → b4 실제 두 사용자/회수·watch/log를 연속 구현한다. 각 단계의 구체적 통과 기준은 [provider 후속 티켓](reader-provider-contract.md)에 있다. 원본 요구268행과 기존 출시 gate를 유지하며 상태/증거는 [현재 인계](status.md)에서 이어간다.


## v0.31 R-07b2-N3와 제한 조회 연결

[사용자 세션 계약](cluster-session-contract.md)의 별도 cluster audience·Provisioning/Active·현재 권한/세대 gate, Job/Pod 요약 API/client/CLI를 구현했다. 실제 전용 SA/중앙 임시 DB의 세션 발급·회수와 로컬 HTTP/TLS 객체 투영을 구분해 검증했다. 기존 approval state는 유지하고 독립 provisioning_state로 현재 활성 여부를 제공한다.

다음 R-07b3은 고정 gateway endpoint/TLS CA·Kubernetes 호환 discovery/조회·credential 없는 kubeconfig/CLI exec다. b4는 실제 두 사용자 객체 격리·회수/기한 SLO·watch/log이며 운영 OIDC/restore anchor·HA는 별도다. 현재 prototype snapshot API 통과를 AC-01~07 전체 완료로 계산하지 않는다.


## v0.33 — R-07b4-a 실제 접근 수용

[R-07b4-a 계약](gateway-live-contract.md)과 [현재 인계](status.md)에서 지정 테스트 클러스터의 실제 두 사용자 CPU UID 격리, project 위임, DB/API 장애, 회수/만료, 동일 이름 UID 교체, Credit 불변과 정리를 추적한다. agent의 명시 CA 기반 HTTPS loopback 연결과 실제 typed-list 응답 호환을 포함한다. 다음 연속 구현은 R-07b4-b1 stream 재인가/timeout/buffer/회수 수치 계약 → b2 watch/log 구현과 부정·장애 검증이다. 운영 endpoint/CA·OIDC/restore anchor·HA와 일반 학습/멀티노드 추론은 별도 gate다.


## v0.34 — 연속 조회 구현 순서

| 요구/티켓 | 구현·검증 | 남은 범위 |
|---|---|---|
| UR-01, AC-03/04, R-07b4-b1/b2-a | [stream 계약](stream-follow-contract.md), [실측 증거](../evidence/stream-follow-2026-09-18.json): sampled NDJSON API/CLI·권한/기한/UID 재검사·연결 중 회수·slow consumer/byte/실행 슬롯 제한 | native watch의 RV/cursor/재연결, 신규 명시 log profile·전용 provider·UID별 로그 |
| FR-07/14/15/46, UR-02 | 실제 CPU2개 Final Credit·stream 전후 원장/예약/조사 불변·SA 정리 | 물리 지출 상한·독립 deadline·운영 복구 |

원본268행·11hash를 보존한다. b2-w native watch → b2-l 신규 로그 권한/전송을 계약/구현/부정·장애 시험 단위로 이어간다. 운영 공개 endpoint/CA·OIDC·HA/전역 quota·부하는 미완료다.


## v0.35 — native watch 구현·검증

| 요구/티켓 | 구현·검증 | 남은 범위 |
|---|---|---|
| UR-01, AC-03/04, R-07b4-b2-w | [native watch 계약](native-watch-contract.md), [실측 증거](../evidence/native-watch-2026-09-18.json): 별도 watcher23권한·list/RV/event·scope cursor·410/relist·BOOKMARK·실제 kubectl·회수·재시작·UID 교체 | log profile/전용 provider·Pod UID/container별 로그, 운영 HA/전역 제한 |
| FR-07/14/15/46, UR-02 | 새 두 CPU 작업 Final 정산·접근 전후 원장 불변·전용 자원/SA 정리; 실패 시험은 별도 보존 | GPU 물리 소비 상한·독립 deadline·일반 실행/추론 |

다음 구현은 R-07b4-b2-l 명시 로그 권한/전송/부정·장애 검증 묶음이다. 원본268행·11hash와 과거 미확정 회계를 보존한다.


## v0.36 — 명시 로그 권한·API/CLI·실제 CPU 수용

| 요구/티켓 | 구현·검증 | 남은 범위 |
|---|---|---|
| UR-01, AC-03/04, R-07b4-b2-l | [로그 계약](pod-log-contract.md), [실측 증거](../evidence/pod-logs-2026-09-18.json): 신규 불변 profile·전용 logger23권한·UID/controller/containerID·ASCII NDJSON·회수/장애·실제 CPU API/CLI/위임/새 UID 차단 | GPU/DDP 로그 실제 수용, 운영 OIDC/HA/전역 제한 |
| FR-07/14/15/46, UR-02 | CPU2개 Final 정산·열람 전후 회계 불변·전용20자원/세 SA 정리; 실패3회 별도 중지 보존 | 물리 소비 상한·독립 deadline·범용 실행/추론 |

다음 R-07b4-c는 고정 GPU/DDP rank별 로그/권한/회수/회계 실제 수용이다. 구체적인 검증 기준과 후속 mandatory report/ETA는 [현재 인계](status.md)를 따른다. 원본268행·11hash와 과거 미확정 회계를 보존한다.


## v0.37 — Volcano/LWS 기반 추론 우선 통합

| 요구/티켓 | 구현·실측 | 남은 범위 |
|---|---|---|
| FR-49/50/87, UR-01, R-04a | [통합 계약](volcano-lws-integration.md): 현재 권한 계획 API/CLI, 고정 profile compiler·UID owner graph; 계획은 실행/예약 아님 | 지속 서비스 API·호출 권한/gateway |
| AT-45 준비, R-04b-CPU | [실측 증거](../evidence/volcano-lws-2026-09-18.json): 승인된63자원 설치,4 controller, 실제2노드 gang 용량 대기·해제·그룹 복구·시험 자원 정리 | R-04b-GPU 실제 모델 분할 추론. CPU 시험을 AT-45 전체 완료로 계산하지 않음 |
| FR-07/14/15/46, UR-02, R-04c | 기존 원장·quota/Credit·미확정 데이터 보존, 계획 API DB 무변경 회귀 | serving 원자 admission·시간·drain·전체 반환/정산 |

사용자 선택으로 R-04b-GPU→R-04c를 다음 우선 작업으로 삼고 기존 로그/ETA 후속도 보존한다. 저장소 준비 상태·설치 UID·다음 검증 기준은 [현재 인계](status.md)를 따른다.


## v0.38 후속 — 실행 전 제어 계층

[추론 초안 계약](serving-drafts-contract.md): R-04c1 지속 의도·create/list/get/stop·현재 권한·멱등·6quota/4Credit 사전 점검을 구현했다. R-04b-GPU 실제 모델 검증, R-04c2 원자 실행/정산, R-04c3 gateway/독립 deadline은 미완료다. schema028은 새 임시 DB만 대상으로 하며 기존18DB와 원본268요구·11hash는 유지한다.


## v0.39 R-04b-GPU 실행 준비

[수용 실행기 계약](inference-trial-contract.md): 환경/공간 gate·고정 모델 파일 hash·두 세대 rank/인증/요청·UID 정리/반환 관측을 구현하고 실제 서버 dry-run을 검증했다. 실제 GPU 모델 실행은 디스크 준비 대기이며 R-04b-GPU 수용 완료로 계산하지 않는다. R-04c2 원자 실행/회계·R-04c3 gateway는 계속 미완료다.

## v0.41 후속 범위 구체화

[GroupAttempt 계약](serving-groups-contract.md)의 R-04c2b1 내부 원자 전환·별도 명령·UID 관측/정리·조회까지 구현했다. 다음 R-04c2b2는 검증된 runtime/provider binding·실제 rank 할당/종료 증거·독립 fencing·공통 Credit 정산 연결이다. R-04b-GPU의 공간 준비와 실제 모델 수용 및 R-04c3 invocation gateway/withdrawal/drain은 유지한다. 공개 실행 gate를 합성 authority로 대신 열지 않는다. 수용 기준·요구 추적은 위 계약의 마지막 표와 다음 티켓을 따른다.

## v0.42 증거/정산 중앙 경로와 후속 티켓

[정산 계약](serving-metering-contract.md)의 R-04c2b2a를 구현했다. 다음 R-04c2b2b는 실제 node allocation journal·독립 fence witness 수집/서명·원본 보존, 전용 provider 신원/권한·namespace 정책·accepted runtime/profile binding이다. 실측 없이는 등록/서명을 물리 증명으로 간주하지 않고 launch gate를 유지한다. R-04b-GPU의 공간 준비와 실제 모델 수용, R-04c3 invocation gateway/withdrawal/drain은 별도 미완료다. 계약 마지막 표의 요구별 수용 기준을 따른다.

## v0.43 후속 할당·fencing 수용

R-04c2b2b1의 CRI 관측 기반을 구현했다. 다음 R-04c2b2b2의 실제 device 할당 journal과 R-04c2b2b3의 독립 fence·중앙 raw/head/신원/freshness 대조를 [계약의 다음 티켓](node-observer-contract.md)에 구체화했다. CRI Exit·Pod404·빈 목록으로 사용 구간을 닫거나 Credit hold를 반환하지 않는다. R-04b-GPU 모델 실측과 R-04c3 공개 gateway/deadline 수용은 별도다.
