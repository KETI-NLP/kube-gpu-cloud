# 사용자 학습 SDK·checkpoint 후속 설계 — v0.78

v0.80 갱신: 사용자 CP-1/2의 로컬 구현과 정확한 제한은 [checkpoint 계약](user-checkpoints.md)을 따른다. 아래 checkpoint=none/후속 문구는 해당 버전 당시 상태다. 실제 CSI/GPU 수용은 남는다.

v0.79 갱신: REPORT-1/2의 로컬 구현은 [사용자 보고 계약](user-training-reporting.md)을 따른다. 아래 v0.78 문구는 계획 당시 상태이며 CHECKPOINT/LIVE는 여전히 후속이다.

2026-09-20 KST. **아래는 후속 구현 계약이며 아직 활성 capability가 아니다.** [현재 학습 참조 실행](user-training-references.md)은 reporting=none/checkpoint=none만 허용한다. 기존 [고정 v4 checkpoint 보고](checkpoint-reporting-contract.md)의 모델·step·mode 조건을 사용자 작업에 적용하지 않는다.

## 재사용과 분리

기존 stdlib SDK의 durable spool·seq/body hash·ACK gap·원자 저장, producer의 attempt/epoch/rank/Pod UID·boot ID·기한 결합, collector의 Pod UID/spec 전후 검증, progress 표본·stale/불충분 ETA 판정은 재사용 후보이다. 기존 동결 program·원장·v1~v4 profile와 migration은 변경하지 않는다.

현재 중앙 `Reports.register`는 legacy local-spool을 rank0의 열린 allocation에 결합할 수 있었다. 사용자 training은 별도 계약이 없으므로 새 runtime의 세 legacy source 등록을 모두422로 차단했다. 두 rank를 관측했다고 해서 checkpoint 실행이나 사용자 SDK 권한이 생기지 않는다. 향후 전용 capability 검증을 통과한 등록만 이 차단을 좁혀 연다.

## REPORT 묶음: 입력·저장·API

| 항목 | 구현할 계약 |
|---|---|
| capability | 별도 사용자 report version, optional 여부, 지원 단위·phase·frame/byte/seq 상한. spec·policy·route·grant·compiled binding 모두에 동일 값 고정 |
| producer | submission revision·policy hash·attempt/epoch·rank·관측된 Job/Pod UID·boot ID·유효기한·collector identity. agent가 검증해 등록하고 사용자가 임의 rank를 지정해 승격하지 않음 |
| 프로그램 전달 | 기존 방식처럼 workload에 중앙 API credential을 넣지 않고 공개 실행 identity와 전용 SDK frame 계약 전달. 인증된 collector가 읽어 자신의 durable spool로 전달 |
| 저장 | 새 사용자 progress contract와 producer/수집 상태. 기존 profile와 구별하는 신규 migration; 기존 행·token 수명·영수증 보존 |
| 보고 | phase revision·unit·completed·선택 total·observed_at. 임의 모델/argv 지원, 고정 total6/baseline2 같은 시험 규칙 없음. reset/phase 전환은 명시하며 동일 seq 변조 거절 |
| 조회 | 사용자 workload의 progress/수집 상태/ETA API·Python/CLI. 원문 argv/Secret와 분리하고 현재 owner/manager/project 권한 적용 |
| ETA | 실제 표본만 사용. rank 누락·stale·phase 변경·total 미확정·수집 이상이면 null과 이유. 전체 범위와 rank별 범위를 표시하고 deadline/Credit/종료 판정에 사용하지 않음 |

SDK를 선택하지 않은 프로그램은 현재 기본 실행이 가능해야 한다. 사용자 진척 보고는 성능 추정 입력이며 실제 GPU allocation·반환의 독립 증거가 아니다. 보고 수집 장애로 GPU 구간이나 Credit 원장을 수정하지 않는다. API가 잠시 끊겨도 정해진 실행 deadline을 늘리지 않는다.

상태는 producer Pending → Bound → Collecting → Complete/Expired/InvalidEvidence로 명시하고, 취소 후에도 이미 저장된 보고의 ACK·token 회수와 현재 조회 권한을 구분한다. rank 하나의 Complete를 전체 작업 또는 전체 학습 완료로 해석하지 않는다. 프로세스 재시작·Pod 교체는 이전 seq를 이어 쓰는 대신 별도 epoch/producer 조건을 검증한다.

## CHECKPOINT 묶음: 사용자 산출물과 복원 계보

1. 사용자가 구현한 저장/복원 코드를 호출할 명시 계약을 정한다. 플랫폼이 arbitrary Python 객체나 pickle을 중앙에서 로드하지 않는다. checkpoint 지원 없는 프로그램에 저장 성공을 합성하지 않는다.
2. 이번에 추가한 rank별 승인 storage_id·PVC/PV UID·쓰기 권한을 checkpoint capability와 결합한다. rank별 manifest에 attempt/epoch/producer·logical progress·파일 경로/size/digest·완료 marker를 기록하고, 경로 탈출/부분 파일/UID 교체를 거절한다.
3. Preparing → AllRanksCommitted → Verified → Restorable 상태와 Failed/Unknown을 분리한다. 한 rank의 파일만 있거나 종료 증거가 없으면 Restorable이 아니다. 디렉터리 rename/fsync·원격 저장소 내구성의 실제 보장은 해당 storage backend에서 시험한다.
4. 복원은 새 attempt와 명시 lineage다. 부모 checkpoint ID·양 rank digest·image/adapter·사용자가 선언한 호환 version·현재 저장소 접근 권한을 다시 검사한다. 사용자 모델의 수치적 동일성을 자동 보장하지 않는다.
5. 시간 예산은 부모의 남은 예산을 이월하고 새 quota/Credit admission을 원자 처리한다. 부모 사용량/원장/불명 구간을 지우거나 보고 baseline을 이번 실행 사용시간으로 합성하지 않는다. Unknown이면 복원/자원 재사용 gate를 유지한다.
6. 자동 선점·재시도·rank 수 변경은 첫 capability에서 열지 않는다. 우선 명시 save/restore와 취소/timeout·API/collector/worker 재시작을 검증한다.

## 첫 구현 티켓·검증 기준

| 순서 | 작업 | 완료 기준 |
|---|---|---|
| UW-TRAIN-REPORT-1 | 공용 사용자 report 계약·compiler 전달·중앙 producer pin·migration·전용 collector | 두 서로 다른 사용자 프로그램, rank0/1 및 source/attempt 혼용 거절, 기존 profile/DB 영수증 보존 |
| UW-TRAIN-REPORT-2 | API/client/CLI progress·durable ACK·수명 회수·ETA | commit 후 ACK 유실/collector 종료/중복/순서 역전/누락/만료/철회; 중복 저장0, Secret 비보존, quota/Credit 불변 |
| UW-TRAIN-CP-1 | 사용자 rank artifact manifest·완료 barrier·조회 | 부분 쓰기·다른 UID·checksum·경로 탈출·rank 누락 거절, 출력 데이터 비파괴 |
| UW-TRAIN-CP-2 | 명시 restore·새 attempt·시간/예산·lineage | 부모 예산 증가0·중복 과금0·권한 재검사·동시 복원 멱등; 검증된 checkpoint만 사용 |
| UW-TRAIN-LIVE | 환경→CPU torchrun/gloo→GPU all-reduce/보고/복원 | 실제 양 node·동일 사용자 프로그램·취소/timeout/rank 손실, 실제 파일/결과·회계·정리 증거 |

REPORT-1/2를 연속 구현·검증하는 것이 다음 큰 묶음이다. CHECKPOINT는 저장소의 실제 준비 상태 및 첫 사용자 report 계약을 확인한 뒤 이어간다. 클러스터/host 변경은 구체적 계획과 기존 승인 범위를 확인하고, workstation1 디스크나 기존 데이터를 임의로 수정해 환경을 우회하지 않는다.
