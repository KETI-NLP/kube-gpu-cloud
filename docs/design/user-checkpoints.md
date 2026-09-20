# 사용자 checkpoint·명시 복원 계약 — v0.80

2026-09-21 KST. UW-TRAIN-CP-1/2의 로컬 구현이다. [현재 상태](status.md), [검증 결과](../evidence/user-checkpoints-2026-09-21.json), [보고 계약](user-training-reporting.md), [저장소 계약](user-training-references.md)을 함께 읽는다. 실제 CSI 내구성과 사용자 GPU 학습 수용은 별도 남는다.

## 지원 범위와 신뢰 경계

기존 사용자 torchrun/Volcano 실행의 정확히2노드·최대60초 범위에서 `checkpoint.mode=sdk-v1`을 선택할 수 있다. `reporting.mode=sdk-v1`, 쓰기 가능한 purpose=checkpoint storage_ref와 checkpoint.storage_id, 운영자의 `report_profile=user-training-report-v1` 및 `checkpoint_profile=user-checkpoint-v1` 설정/route가 모두 필요하다. 기존 none과 고정 시험 profile은 유지한다. 등록된 agent 설정을 덮어쓰지 않고 새 scope로 등록한다.

각 node의 LOCAL_RANK=0만 한 번의 논리 checkpoint를 저장한다. local process 상태를 집계하고 직렬화/역직렬화하는 책임은 사용자 프로그램에 있다. 플랫폼은 임의 bytes 하나(1..64MiB/rank)를 저장하며 pickle·모델 객체를 해석하지 않는다. 모델/optimizer/RNG를 빠짐없이 넣었는지, 수치적으로 동일한 결과가 나오는지는 보장하지 않는다.

중앙의 Restorable은 **인증된 agent가 검증한 원본 Pod에서 수집한 SDK manifest, 이미 저장된 진척 보고, 양 rank 성공·반환 증거가 일치한다**는 뜻이다. 중앙은 PVC 파일을 직접 읽지 않는다. API에 `verification=authenticated-sdk-receipts`, `artifact_bytes_read_by_server=false`를 표시한다. 사용자 프로그램은 자신이 통제하는 로그를 만들 수 있으므로 SDK 주장을 독립 저장소 측정으로 간주하지 않는다. 복원 SDK가 실제 bytes를 다시 읽고 검사해야 사용할 수 있다.

## 데이터·상태 모델

| 자료 | 필드와 불변 조건 |
|---|---|
| rank manifest | contract, attempt_id, rank0/1, pod_uid, storage_id, producer_id, compatibility, report_seq, progress, artifact |
| progress | phase_revision, phase, unit, completed, total; 저장된 동일 producer/seq의 값과 일치 |
| artifact | 고정 `state.bin`, 실제 size, SHA-256; compatibility는 ASCII 1..64자 사용자 버전 |
| rank 저장 | migration048 `user_checkpoint_ranks`, PK(attempt_id,rank), body/hash append-only |
| 전체 checkpoint | `user_checkpoint_groups`, attempt별 하나. 두 manifest, rank별 PVC/PV UID/access mode, configuration SHA, 원본 revision SHA |
| 복원 계보 | `user_checkpoint_restores`, child submission PK, source attempt UNIQUE, parent submission, original agent, immutable context, remaining_ms |
| 저장소 pin | 관측 시 고정한 checkpoint_storage. 이후 삭제/변경 거절. 기존 실행/참조 UID 검사를 함께 적용 |

상태는 NotEnabled(미선택), Requested(실행 전/수집 전), Preparing(한 rank 중앙 commit), Unverified(종료했지만 전체 증거 미확인), Restorable(양 rank commit)이다. 미완료·손실은 성공으로 합성하지 않는다. v0.78 계획의 AllRanksCommitted/Verified 중간 단계는 하나의 DB transaction으로 합쳤다. 전체 그룹이 Restorable이어도 현재 정책·남은 시간·이미 생성된 자식·파일 소실 때문에 복원이 거절될 수 있다.

DB trigger가 rank/group/lineage의 UPDATE·DELETE를 막는다. 복원 link는 같은 tenant/project/owner, 원본 execution/agent, 동일 spec(시간 제한만 감소), 원본 group context를 강제한다. 양 rank commit은 attempt row lock으로 직렬화한다. 다른 body의 중복 commit은409, 같은 body는 현재 상태와 동일 hash로 ACK한다.

## SDK 저장·복원

승인 mount 아래 `<attempt UUID>/rank-0|rank-1/state.bin`과 `manifest.json`만 사용한다. 디렉터리를 fd로 고정해 ancestor 교체를 검사하고, O_NOFOLLOW·정규 파일·단일 hard link·유한 크기를 확인한다. private staging 파일을 fsync한 뒤 hard link로 최종 이름을 덮어쓰기 없이 게시하고 directory fsync한다. artifact 다음 manifest를 게시하며 둘을 다시 검사한 뒤에만 stdout receipt를 출력한다. mount가 같은 파일시스템에서 hard link/fsync를 지원해야 한다. 원격 CSI의 장애 후 내구성은 로컬 filesystem 시험으로 확정하지 않는다.

동일 파일/manifest 재저장은 멱등이다. 바뀐 내용은 거절한다. stdout receipt는 `GPU_PLATFORM_USER_CHECKPOINT_V1 ` prefix와 canonical JSON이며 같은 receipt의 반복은64개까지 허용하고 서로 다른 내용은 거절한다. 전체 source log<256KiB·각 frame≤8192자 제한이다. 부분 staging은 성공 marker가 아니며 자동 삭제/재활용하지 않는다.

```python
import os
from gpu_platform_sdk.user_reporting import Reporter
from gpu_platform_sdk.user_checkpoint import save, restore

# 사용자 코드는 모든 local process 상태를 직접 집계/배포한다.
if os.environ.get("LOCAL_RANK", "0") == "0":
    if "GPU_PLATFORM_RESTORE_MANIFEST" in os.environ:
        state_bytes = restore("my-model-format-v1")
        # 사용자 코드가 자기 형식의 state_bytes를 로드한다.
    reporter = Reporter()
    progress = reporter.report(10, 100, phase="train", unit="step")
    state_bytes = b"example: replace with actual serialized user state"
    save(state_bytes, "my-model-format-v1", progress)
    reporter.close()
```

양 node가 같은 논리 진행 지점·호환 버전을 선택해야 한다. 저장 시점의 collective barrier와 학습 중단은 사용자 코드가 담당한다. 플랫폼은 두 rank의 서로 다른 progress를 결합하지 않는다. 첫 버전은 attempt당 하나이며 주기 checkpoint 교체·자동 선점은 지원하지 않는다.

복원 시 compiler는 원본 rank별 저장소 binding이 현재 해석한 binding과 완전히 같은지 확인한다. Pod에는 자기 rank manifest와 hash만 전달한다. SDK는 compatibility, rank, logical storage, manifest hash를 확인하고 원본 manifest 파일·bytes·size·SHA를 다시 확인한 뒤 bytes를 반환한다. 파일이 사라지거나 변경되면 예외를 내며 빈 상태로 자동 시작하지 않는다. 사용자 코드가 이 예외를 무시하지 않도록 해야 한다.

## 수집·API·CLI

1. 보고 collector로 참조 seq를 중앙에 ACK까지 전달한다. 원본 양 Pod가 성공 종료하고 실행의 ReleaseVerified가 확인되어야 한다.
2. 운영자는 원본 Job/Pod/shared controls·PVC/PV·필요한 Secret를 유지한 채 checkpoint collector를 실행한다.
3. collector는 journal configuration과 rank 신원, source Pod GET/log/GET, 참조 UID를 검증하고 전체 pair를 agent private 디렉터리에 먼저 내구 저장한다. API credential은 Pod에 전달하지 않는다.
4. rank별 중앙 commit을 보낸다. ACK 유실 시 같은 intent를 재전송한다. 내구 intent가 생긴 뒤 재전송에는 원본 Pod 조회가 필요하지 않다. 그 전에 로그가 손실되면 복구를 보장하지 않는다.

```bash
python -m gpu_platform_agent.user_checkpoint_collector \
  --directory /approved/agent --kubernetes-config /approved/config.json \
  --attempt ATTEMPT_UUID --url https://platform.example
python -m gpu_platform_cli.main --url https://platform.example --token-file /private/token \
  user-workload checkpoints SUBMISSION_UUID
python -m gpu_platform_cli.main --url https://platform.example --token-file /private/token \
  user-workload restore SUBMISSION_UUID --revision 2 --reason continue --key RESTORE_KEY
# 반환된 child의 id/revision을 사용해 기존 user-workload start를 호출한다.
```

| API | 인증·입출력 |
|---|---|
| GET `/api/v1/user-workloads/{id}/checkpoints` | 현재 project view 권한; state/manifest/group hash/restored_from 및 검증 범위 |
| POST `/api/v1/agents/{agent}/user-checkpoints/{attempt}:commit` | 활성 agent credential; `{manifest: ...}` → attempt/rank/manifest hash/Preparing 또는 Restorable |
| POST `/api/v1/user-workloads/{id}:restore` | 원래 owner의 현재 submit 권한; If-Match와 Idempotency-Key, `{reason: ...}` → child submission, parent/source, remaining_ms, execution_started=false |

Python client는 `user_checkpoints(id)`, `restore_user_workload(id, revision, reason, key)`를 제공한다. 잘못된 body422, 권한403/조회 범위404, revision412, 충돌·증거/시간 부족409, 헤더 누락428 등 기존 API 오류 계약을 따른다. 조회에는 원문 argv·Secret·artifact bytes를 포함하지 않는다. reason은 기존 감사 저장소에 기록한다.

## 시간·권한·quota·Credit

복원은 부모를 다시 실행하는 것이 아니라 동일 사용자 spec의 **새 submission 의향**을 만든다. 이후 기존 start API가 새 workload/attempt를 만들고 quota·내부 Credit을 원자 예약한다. 복원 의향 자체는 자원을 예약하거나 과금하지 않는다. 첫 구현은 원본 owner·agent·config·storage·image/argv를 고정하고 max_allocated_seconds만 부모 잔여 시간 이하로 줄인다.

부모는 Succeeded/Finished/ReleaseVerified이며 회계가 provisional이 아니어야 한다. 남은 시간은 기존 allocation union 회계로 계산하고 초 단위 내림한다. 1초 미만, 권한 철회 또는 불명 반환이면 복원을 거절한다. 복원 의향 생성 및 실제 start/dispatch에서 다시 검사한다. 부모 원장/hold/구간을 변경하지 않으며 자식은 별도 hold와 실제 사용량으로 정산한다. 새 deadline은 줄어든 한도 내다. 보고의 completed/ETA를 실행시간으로 사용하지 않는다.

source attempt당 자식 의향은 하나다. 같은 키는 같은 응답, 다른 키/동시 요청은409다. 자식을 취소해도 새 분기를 허용하지 않는다. 자식이 새 checkpoint를 남기면 다음 계보로 잔여 시간을 다시 감소시킬 수 있다. 이 보수적 제한을 풀려면 분기별 예산 소비/취소 후 재허가 정책이 필요하다.

## 장애·운영 경계

| 상황 | 처리 |
|---|---|
| artifact만 있음 / manifest 없음 | 복원 불가; 기존 파일을 덮어쓰거나 성공을 합성하지 않음 |
| rank 하나 / progress·compatibility 다름 | Preparing 유지 또는409; 전체 group 생성 없음 |
| 실패·취소·timeout·TerminalUnknown | 현재 capability에서는 복원 거절; 저장된 파일을 자동 삭제하지 않음 |
| 중앙 commit 후 ACK 유실 | agent intent로 동일 body 재전송, 중복 저장·중복 자식 없음 |
| storage/Pod UID·directory·file 교체 | source 수집 또는 compiler/SDK 검증 실패 |
| 정책·quota·Credit 변경 | start 거절 시 workload/outbox/hold 부분 생성 없음 |
| 복원 intent 이후 파일 소실 | 시작은 가능할 수 있으나 SDK restore가 실패; 실제 실행 자원 사용은 기존 규칙대로 과금 |

수집은 실행 cleanup의 자동 gate가 아니다. 운영자는 report/checkpoint 영수증을 확보할 때까지 원본 증거를 유지해야 한다. checkpoint bytes와 중앙 역사/로컬 intent에 자동 TTL·GC를 추가하지 않았다. 다른 사용자 산출물이나 PVC를 삭제하지 않는다. production에서는 보존 정책, 용량 상한, 독립 storage 검증, 모델 크기 및 장기 실행 계약을 먼저 확장해야 한다.

## 추적·다음 검증

| 티켓 | 로컬 완료 기준/근거 | 남은 수용 |
|---|---|---|
| UW-TRAIN-CP-1 / FR-24·35 | SDK opaque 저장, 파일 무결성·path·rank barrier, 현재 source/report 신원, immutable migration048 | 실제 CSI fsync/재시작·노드 장애 후 내구성 |
| UW-TRAIN-CP-2 / FR-14·15·24 | API/Python/CLI, 단일 lineage, 감소한 시간, 별도 quota/Credit, 동시성·ACK 복구 | 실제 사용자 모델의 동일 결과와 GPU 실행 정산 |
| FR-25 / AT-05·08 | 실패/불명 상태에서는 복원을 거절 | 협조적 선점 checkpoint·자동 재개는 미구현 |
| UW-TRAIN-LIVE-PREP | 다음 큰 묶음: 승인 범위·현재 node/storage를 확인하고 재현 가능한 시험 spec·관측/정리 절차 작성 | workstation1·Longhorn 건강은 현재 미확인 |
| UW-TRAIN-LIVE | 실제 CPU torchrun/gloo→GPU 학습/보고/저장/복원, 취소/timeout/rank 손실 | 양 node·파일 hash·원장·전체 반환 증거; localhost/fake로 대체 금지 |

검증은 [SDK 시험](../../tests/test_user_checkpoint_sdk.py), [API/agent/DB/CLI 통합 시험](../../tests/test_user_checkpoints.py), [이전 스키마 보존](../../tests/test_agent_routes_upgrade.py)과 관련 회귀 시험을 사용한다. 전체 제품 완료나 운영 배포 수용을 의미하지 않는다.
