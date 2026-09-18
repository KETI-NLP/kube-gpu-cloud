# Volcano GPU 준비 후 장애 진단 — v0.55

기반 commit `99e9af7`. [이전 경합 결과](volcano-fault-live-validation.md)의 T-VOL-03d2를 구현한다. 개발 호스트와 test_cluster 실행 노드를 구분한다.

## 계약

기존 `ddp-volcano-smoke` template ID `22222222-2222-4222-8222-222222222227`의 v1 출력은 유지한다. 명시적 **template v2**는 `ddp-volcano-fault-probe-v1` 진단 실행이다. 같은 pool/physical quota와 Credit 요율을 사용한다. 학습 성능이나 실제 장애 내구성의 일반적 보장을 뜻하지 않는다.

새 agent 초기화 시 `--fault-probe-profile gpu-ready-delay-v1`로 선택한다. 등록 API/CLI에 같은 capability를 전달하고 migration033은 기존 agent에 NULL을 유지한다. 기능 미등록 agent에는 제출 단계에서422, 전달 단계에서409로 거절한다. 중앙 Authorize에 명시된 capability와 로컬 identity가 맞아야 compiler가 v2를 생성한다. 중앙 관측은 요청 template과 실행 group profile을 대조해409로 불일치를 거절한다. legacy DDP 보고/checkpoint와 혼합하지 않는다.

각 rank는 CUDA tensor 할당 및 synchronize 후 `GPUReady` JSON에 attempt/rank/Pod UID, 노드 UTC·monotonic 시각을 출력한다. **collective 초기화 전에 고정20초만 대기**한 뒤 `CollectiveStarting`을 출력하고 기존 검증 학습을 진행한다. 중앙 시작창·원래 최대60초/deadline은 연장하지 않는다. 취소/peer failure/시간 만료는 기존 전체 rank Stop·terminal evidence 경로를 사용한다. timer가 만료되면 자동 해제되며 원격 gate API나 Pod exec가 없다. 노드별 monotonic 시각을 서로 비교하지 않는다.

준비 보고는 진단 근거이며 자원 반환·정산 증거가 아니다. 사용량은 기존 PodScheduled→container terminal 관측, 전체 rank ReleaseVerified, 예약/Credit 원자 정산으로 계산한다. 20초 대기도 사용량에 포함된다. 준비 로그가 없거나 collective 시작이 관측됐으면 장애를 주입하지 않는다.

## 실제 시험 범위

[실행기](../../scripts/validate_volcano_probe_live.py), [예제](../../examples/ddp-volcano-fault-probe.json).

- 새 tag `5519a012ab`, namespace `gpu-platform-dev-p-voltrain-5519a012ab`, Queue `gp-voltrain-5519a012ab`.
- 기존 bootstrap15개와 최대 PodGroup1/Service1/Job2/Pod2, 합계21객체. 기존 SA 권한을 확대하지 않는다. 준비 로그는 해당 시험 Pod에 대한 operator 읽기로 확인한다.
- workstation1/amd64·spark-6bd6/arm64 고정 UID와 기존 cache digest만 사용한다. 실행 직전 노드·controller·가용 request를 재확인한다.
- **최대1attempt/2rank Job, 동시GPU2, 원래60초, 내부 예산1,000,000μC**, initial hold180,000μC. 기존21개 보존 DB를 열거나 migrate하지 않는다. 새 DB만 schema033으로 만든다.
- 정확한15개 manifest/hash와 상한은 `.local/serving-v055/probe/plan.json`에 고정한다. 완료된 v0.54 scope를 재사용하지 않는다.
- 양 rank의 소유 Job/Pod UID와 GPUReady를 확인한 뒤 자기 rank1에만 UID/RV precondition·grace1 DELETE. intent를 fsync한 뒤 요청하고 개발 호스트 monotonic 요청/응답, 응답 UID/RV/deletionTimestamp를 기록한다. 수락 응답과 실제 container 종료를 구분한다.
- rank1 비정상 종료, 삭제 직전 읽은 로그의 collective 미시작, peer 종료, group Failed/전체 ReleaseVerified, 예약·hold0, 원장 재전달 불변, 중복 생성0, 모든 객체404와 SA401/단기 token 삭제를 모두 확인해야 통과한다. 모호한 사건은 증거를 보존하며 자동 재제출·강제 환급하지 않는다.

## 검증·인계

실제 결과와 검증 집계는 아래 및 [증거 JSON](../evidence/volcano-fault-probe-2026-09-19.json)에 기록한다. 이후 T-VOL-02 checkpoint/report/restore·독립 group recovery를 진행한다. 진단 profile은 node 전원 장애·network partition·독립 GPU 물리 반환을 검증하지 않는다.

종료 후 kubelet 로그 조회가 불가능하면 `UnknownLogsUnavailable`로 기록한다. 삭제 전 양 GPUReady/collective 미시작 관측과 실제 exit137은 별개로 판정한다. 종료 후 로그 부재를 collective 미실행의 증거로 바꾸지 않는다. 최초 실행기는 종료 후 로그까지 요구해 중단됐으며, 해당 원본과 읽기 실패를 보존한다. `resume-finalize`는 같은 Finished/Failed/ReleaseVerified 사건의 UID를 재확인하고 정상 정산 재전달·정리만 수행한다. 새 workload/attempt/Job 제출·schema migration은 하지 않는다.

## 실제 결과 — rank1 손실 수용

2026-09-19 KST, 단1attempt `13bc19f8-53f8-444e-a827-3240c5c5f6fc`, workload `fa5e881a-7a92-40ae-b4e2-ee0d8acbdbdb`. 두 rank GPUReady를 확보한 뒤 rank1 DELETE를 수락받았으며 개발 호스트 monotonic 요청/응답 구간은 약679.7ms였다. 이 값은 container 종료까지의 지연이 아니다. 양 rank exit137, group **Finished/Failed/ReleaseVerified**를 확인했다. PodGroup1/Service1/Job2만 생성했고 중복 POST0이다.

실제 청구23,000GPU-ms/μC, elapsed union17,000ms, available977,000μC·held0, GPU/CPU/RAM 예약0, reconciliation consistent다. 같은 terminal 관측을 재전달해 ledger ID/금액 불변을 확인했다. GPU 준비 로그만으로 정산하지 않았다. readiness 관측 당시에는 collective 시작 로그가 없었으며, 종료 후 양 노드에서 컨테이너 로그를 조회할 수 없어 **종료 시점의 collective 시작 여부는 UnknownLogsUnavailable**로 남긴다. 실제 학습 성공 증거는 이전 smoke 수용 결과를 따른다.

처음에는 읽기 전용 preflight가 남긴 빈 scope 기록으로 fresh guard가 중단됐다. 자원0개를 확인해 별도 보존한 뒤 최초 GPU 시도를 실행했다. 종료 로그 추가 검증에서 중단된 원본도 보존했고, 같은 검증 완료 사건만 재개해 정산과 정리를 완료했다. 추가 GPU 시도0이다.

독립 읽기에서 실제21객체 모두404·SA401/파일삭제, 기존4controller UID/Available1, 이전21개+이번1개 DB22개 정지를 확인했다. 이전 보존 DB를 시작/migrate하지 않았다. 별도 과거 Unknown workload `be7a9e87-a61e-49ae-a622-d96917cd53a2`는 변경하지 않았다. 최종 scope는 cleanup_complete=true/retained_for_review=false이며 과거 오류는 historical_errors에 보존한다.

검증은 관련 고유321시험(신규28개) 최종 통과, 전체1,910개 수집, ruff/format341파일·제품 mypy219소스·실행 도구3개·OpenAPI 재생성/일치·6wheel/263자료 대조다. 초기 확대 회귀142개 중 migration 개수 assertion1건을33으로 갱신한 뒤 checksum/rollback/tenant FK 시험을 재실행해 통과했다. 원본 실패 XML도 보존한다. 전체1,910개 재실행이나 원격 CI 결과는 아니다. 고정45파일은 불변이고 기존 commit99e9af7 compiler의 v1 출력과 deadline1/17/60초 각각 byte 일치를 확인했다. schema033은 새 시험 DB만 적용했다.

## 다음 구현 티켓

**T-VOL-02b — Volcano checkpoint/report 연결**: 기존 legacy DDP checkpoint v3/v4/v5와 report 계약을 먼저 대조하고, Volcano의 새 template/capability로 분리한다. 고정 rank PVC UID·읽기/쓰기 모드, attempt lineage, report source/sequence와 durable ACK를 포함한 상세 계약부터 확정한다. 작업물은 API/agent/compiler/CLI, 권한·시간·Credit·복구 추적표와 시험이다. 검증 기준은 권한 없는 PVC/외부 checkpoint 거절, 양 rank 완료 전 Complete 금지, 중복 보고/재시작 후 불변, 복원 attempt의 별도 grant/원래 시간 상한, 실패 시 보존과 전체 rank 반환이다. 실제 쓰기 시험은 새 전용 저장소 범위를 구체화하고 기존 PVC를 임의 사용하지 않는다.

종료 로그 소실은 C-OBS의 durable 수집 필요성으로 인계한다. 관측 자료가 없으면 미확인을 유지한다. 실제 GPU 추론 전 디스크·cache를 재측정해야 하며 v0.47의 공간 부족 관측을 이번 검증으로 해소한 것으로 표시하지 않는다.
