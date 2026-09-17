# v0.19 — 두 rank checkpoint·새 실행 복원 계약

2026-09-17. G-03c의 고정 DDP 수용 범위다. [v0.18](pod-reporting-contract.md)의 templatev1/v2 명세를 유지하고 version3를 추가한다. 저장소 조사·두 노드 mount·불변 shard/manifest·권한 있는 등록/조회·새 실행·잔여시간·Credit 정산을 연결한다. 범용 학습·임의 checkpoint 업로드·on-demand preemption/elastic/FSDP 지원으로 해석하지 않는다.

## 저장소 조사와 범위

지정 cluster `local`에서 Longhorn CSI가 존재하고 기존 PV/PVC는0개였다. Longhorn 상태에는 일부 NFS 관련 경고가 있으므로 RWX 작동을 가정하지 않았다. 전역 StorageClass/노드 패키지를 변경하지 않고, 시험 전용 StorageClass(replica2)와 rank별1Gi RWO PVC를 생성했다. 서로 다른 node UID에서 GPU0 요청의 쓰기/재마운트 읽기 Job4개로 fsync·원자 공개·새 Pod UID에서 바이트 보존을 확인했다.

각 rank는 자기 PVC만 mount한다. 두 rank의 checkpoint manifest는 NCCL collective로 교환한 shard metadata에서 생성하고 각 PVC에 동일 내용으로 마지막에 공개한다. 같은 PVC를 두 노드에 동시에 mount하는 설계가 아니다. rank PVC/PV UID·namespace/node/image UID/digest를 pin한다. claim Bound/claimRef UID/driver/접근 모드가 바뀌면 실행과 복원을 거절한다.

agent config의 `checkpoint_storage={profile:rank-pvc-v1,ranks:[claim_name,claim_uid,volume_name,volume_uid]}`는 실행 journal의 config hash에 들어간다. 실행/독립 observer SA에는 해당 두 PVC/PV의 이름 지정 get만 추가한다. PVC 생성/삭제와 PV list 권한을 주지 않는다. 저장소 관리 수명주기는 시험 관리자의 별도 작업이며 제품의 자동 provision/GC는 다음 운영 gate다.

## 고정 프로그램과 완전성

`ddp-smoke` 기존 template UUID의 **version3**, GPU2/CPU4000m/RAM8Gi/최대60초를 사용한다. `checkpoint.mode=baseline`은6step 기준 실행, `save`는2step 후 cooperative checkpoint-stage 종료다. 원본 stage의 Succeeded는 checkpoint 저장 프로그램의 성공이며 전체6step 학습 완료가 아니다. `artifact_state=Unverified`는 파일 확인/등록 전, Complete는 전체 rank 수용 뒤다.

별도 `checkpoint_training.py`/표준 라이브러리 `checkpoint_v1.py`를 고정 명령으로 포함한다. 기존 v2 wire source는 바꾸지 않는다. 저장 내용은 model state_dict, momentum을 포함한 optimizer state_dict, scheduler, CPU/CUDA/Python RNG, step/rank/format이다. 데이터는 고정 rank-local 생성식이며 step과 세 RNG가 다음 입력을 결정한다. 임의 dataset/sampler 복원은 아직 지원하지 않는다.

PyTorch의 [checkpoint 저장·state_dict 복원 설명](https://docs.pytorch.org/tutorials/beginner/saving_loading_models)과 [torch.load](https://docs.pytorch.org/docs/stable/generated/torch.load)의 방식을 참고했다. 설치된 pinned image의 PyTorch 버전과 실제 수용 결과는 실측 증거를 따른다. 로더는 `weights_only=True`, `map_location='cpu'`를 명시하며 임의 객체의 unrestricted pickle 로드를 제공하지 않는다.

| 항목 | 불변 조건 |
|---|---|
| 저장 경로 | 고정 PVC root/source attempt UUID/rank-N.bin; 임의 경로·symlink·비정규 파일 거절 |
| shard | rank별 최대1MiB, 정확한 길이/SHA256, rank/Pod UID/file 고정 |
| 파일 공개 | 같은 디렉토리의 staging 파일 fsync→hard-link exclusive publish→directory fsync; 기존 파일은 같은 바이트만 재시도 가능 |
| manifest | format `ddp-linear-momentum-v1`, source attempt, binding digest, step2, world_size2, 순서 있는 shard2개 |
| commit | 자기 shard 재읽기/검증→manifest 공개→양 rank barrier→각 rank receipt 출력. 전체 receipt 없으면 Complete 불가 |
| restore | 원래 checkpoint manifest와 digest/파일/길이/hash·rank/format/step을 검증한 뒤 state를 로드; 손상 시 초기 학습으로 fallback하지 않음 |
| 쓰기 격리 | source attempt별 경로. restore mount는 readOnly이며 저장소에 새 manifest를 쓰지 않음 |

manifest 없는 staging/shard는 복원 대상이 아니다. 저장 중 프로세스 crash·누락·내용 교체·잘못된 world/rank/step은 실패다. fsync/재마운트 동작을 검증했지만 노드 전원 손실·복제 장치 동시 장애·Longhorn disaster recovery 수용은 별도다.

## 중앙 데이터와 API

migration016: agent checkpoint_profile, `checkpoints`, `checkpoint_resumes`. **001~015는 변경하지 않는다.** Complete checkpoint와 resume lineage는 DB trigger로 변경/삭제를 거절한다. version3 등록은 `checkpoint_profile=rank-pvc-v1` agent가 필요하다. 기존 identity 파일에 기능을 자동 추가하지 않는다.

고정 profile은 source attempt당 checkpoint1개다. API 상태는 Requested→Staging→Unverified→Complete 또는 source 실패의 Failed다. DB Requested는 아직 수용하지 않은 상태이며 phase에 따라 조회 상태를 도출한다. 임의 checkpoint 생성 요청/timeout 정책은 이 고정 프로그램에 포함하지 않는다.

- `GET /api/v1/workloads/{id}/checkpoints`: 현재 project ACL을 검사한 목록·manifest·등록 시각·재개한 workload ID.
- `POST /api/v1/agents/{agent}/checkpoints/{attempt}:commit`: 소유 agent만 호출. 중앙 group pin의 storage/실행/rank Pod UID, 두 성공 종료·ReleaseVerified, 일치하는 manifest/receipt를 모두 검사. 동일 body 재시도는 효과1회, 다른 body409.
- `POST /api/v1/workloads/{id}:resume`: If-Match·Idempotency-Key·checkpoint_id·reason. 현재 원본 제출자의 submit 권한, 원본 종료/반환, Complete·미사용 checkpoint, 확정 잔여시간과 현재 quota를 재검사.

`gpu-platform-checkpoints`는 실행 journal을 읽기 전용으로 참조하고 두 보존 Pod의 terminal 상태·소유 UID·고정 spec을 로그 조회 전후 검사한다. 전체 receipt를 읽어 중앙에 commit한다. 실행 stop queue나 실행 journal을 수정하지 않는다. 연결 실패 시 원본 로그/볼륨을 보존하고 같은 attempt로 재시도한다. Pod에 중앙/API credential을 전달하지 않는다.

## 재개·권한·회계

현재 제품은 원본 변경 없이 **계보가 연결된 새 workload ID와 새 attempt ID**를 만든다. 같은 workload ID 안에서 ordinal만 증가시키는 일반 resume는 후속 기능이다. `checkpoint_resumes`는 source checkpoint당 자식1개를 보장한다. 동시 요청 중1개만 성공하며 같은 key의 재시도는 같은 결과를 돌려준다. 새 key로 반복 재개해 시간 예산을 늘릴 수 없다.

새 spec은 원본 자원/template과 checkpoint baseline2를 고정한다. 시간 한도는 원본 `max_allocated_ms - 확정 elapsed합집합`만 넘긴다. Provisional/Unknown 또는 남은 시간0은 거절한다. 새 attempt는 새 quota 예약·현재 권한·현재 Credit 가격/hold/기간 예산을 적용받는다. 실제 복원 준비와 GPU 할당 시간도 과금한다. 원본 ledger/hold/원가 귀속을 수정하거나 이전 학습 step을 새 사용량으로 합성하지 않는다. 부모·자식 GPU 시간과 Credit은 각각 조회하며 project 합계로 대조한다.

API 수락은 실행 자원 확보를 뜻하지 않는다. 이후 Credit 부족이면 기존 worker admission 정책에 따라 대기한다. 전체 lineage의 시간/금액 통합 조회는 후속 UX이며 지금은 연결 ID와 각 실행·project 사용량을 제공한다. 감사 기록 실패는 자식 workload/operation/lineage를 함께 rollback한다.

## 호환성과 제한

- v1/v2 command·manifest·report collector와 원본 migration을 보존한다. v3 scope에는 checkpoint storage/execution pin을 추가하여 독립 observer가 원래 명령을 재구성한다.
- v3는 별도 고정 checkpoint 프로그램이다. v2의4frame 진행률 protocol/collector를 이6step 프로그램에 적용하지 않는다. v3 실시간 진행률·mandatory 보고·phase ETA 통합은 후속 버전이 필요하다. API에 checkpoint baseline과 실제 검증 step은 기록하지만 진척을 합성하지 않는다.
- `preemption.checkpoint_required=true`와 임의 checkpoint 업로드는 계속 거절한다. `checkpoint_restore=experimental-ddp-template-v3-rank-pvc-tested`로 제한된 실제 지원만 표시하며 범용 checkpoint/restart를 광고하지 않는다.
- 완료 등록은 특정 시점의 검증 증거다. 이후 PVC 제거·손상 가능성은 agent 실행 전 pin 및 실제 restore hash 검사에서 다시 확인한다. Complete만으로 현재 저장소의 가용성을 보장하지 않는다.

## 사용·검증·요구 추적

```bash
.venv/bin/gpuctl workload submit examples/ddp-checkpoint-workload.json --key checkpoint-001
.venv/bin/gpu-platform-checkpoints --directory /absolute/new-run/agent \
  --kubernetes-config /absolute/new-run/execution-config.json --attempt ATTEMPT_ID \
  --url http://127.0.0.1:8000
.venv/bin/gpuctl workload checkpoints SOURCE_WORKLOAD_ID
.venv/bin/gpuctl workload resume SOURCE_WORKLOAD_ID CHECKPOINT_ID --revision 1 --key restore-001
```

전용 저장소/SA를 준비한 개발 profile 전용이다. 완료된 실제 시험의 namespace/token은 재사용하지 않는다. `scripts/validate_checkpoints_live.py`는 기준6step→2step저장→새실행4step을 수행하고 rank별 model/momentum/lr·scheduler와 CPU/CUDA/Python RNG draw를 비교한다. 원시 checkpoint shard와 시험 증거는 별도로 보관한 뒤 소유 자원을 UID 조건으로 정리한다.

| 요구/티켓 | 이번 구현·검증 대상 | 남은 gate |
|---|---|---|
| FR-24/25/35, AT-33/44/52, G-03c | 모든 rank shard·manifest commit·restore·새 실행 baseline | 임의 모델/데이터·FSDP/elastic·on-demand cooperative preemption |
| FR-02/03/07/14/15, UR-02 | 현재 ACL/quota·남은 시간 이월·새 Credit hold/원장·중복/rollback | 일반 lineage 통합 조회·재개 정책·물리 지출 ceiling |
| FR-20/23/26, AT-03/04/08 | 두 아키텍처 CUDA DDP·실제 저장소·rank 교체/누락 fail closed | node/API partition·orphan/late-create·독립deadline |
| FR-29~32 | v2 지원을 보존, v3의 별도 범위를 명시 | v3 진행률·mandatory report·ETA 통합 |

전체 원본268행의 완료 판정은 바꾸지 않는다. 실제 결과·실패 수정·정리와 다음 묶음은 [개발 증거](development-evidence.md), [인계](status.md)에 기록한다.
