# 다음 세션 인계 상태 — v0.19 전체 rank checkpoint·새 실행 복원

2026-09-17. 사용자는 지정 테스트 클러스터에서 개발하고, 작은 기능마다 멈추지 않고 **연결된 구현·시험·문서를 크게 묶어 진행**하도록 요청했다. Credit은 내부 사용 예산이다. 이번 묶음 G-03c는 저장소 실측·완전 checkpoint·API/CLI·derived restore·잔여 시간·Credit·실제 장애 시험까지 완료했다. 범용 학습·자동 선점·추론·운영 수용은 남아 있다.

## 재개 위치

제품 repo `/home/san/backup/gpu_platform/platform`, main. 기반4bcd68f(v0.18), 이번 commit은 `git log -1`. 상위 문서 대신 **이 repo**의 현재 설계를 따른다. 원본 handoff11 checksum·요구268행을 보존한다.

[README](../../README.md) → [전체 진척](development-progress.md) → [v0.19 계약](checkpoint-restore-contract.md) → [v0.18 보고](pod-reporting-contract.md) → [v0.17 복구](group-recovery-reporting-contract.md) → [Credit 집행](credit-execution-contract.md) → [개발 증거](development-evidence.md).

## 이번 구현과 불변 조건

- `ddp-smoke` template **version3**, 기존 UUID/pool, 두 node 각각GPU1/CPU2000m/RAM4Gi/최대60초. version1/2 command/manifest/hash를 유지했다. v3의 embedded `checkpoint_training.py`+SDK `checkpoint_v1.py`도 실측 후 고정한다. 프로그램 수정은 새template version으로 분리한다.
- baseline6step, save2step, restore2→6step. model·optimizer(momentum)·scheduler·CPU/CUDA/Python RNG·step/rank/format을 저장한다. 일반 dataset/sampler/사용자 모델은 아직 없다. save Succeeded는 checkpoint stage 성공이며 전체 학습완료가 아니다.
- rank별1Gi Longhorn RWO PVC, 이름/UID/PV UID·namespace/node/image pin. 공유 RWX 가정을 하지 않았다. manifest/shard는 크기제한·SHA256·배타적 공개·fsync, 모든 rank receipt/barrier가 필요하다. restore mount는 readOnly. 재개 시 source manifest와 pin/hash를 다시 확인한다.
- 표준 라이브러리 SDK, 별도 `gpu-platform-checkpoints` collector, checkpoints module/port/PostgreSQL/UoW, typed API·client/CLI를 추가했다. collector는 실행 journal 읽기 전용, terminal Pod UID/spec을 log GET 전후검사한다. 중앙 credential은 Pod에 전달하지 않는다.
- `checkpoint_profile=rank-pvc-v1` agent만 v3 admission, 중앙 Complete는 source agent·scope·두rank Pod pin·Succeeded/ReleaseVerified를 검사한다. 전체 body 같은 재시도만 허용한다. Complete는 역사적 검증이며 현재 PVC 존재/가용성을 보장하지 않는다.
- GET workload checkpoints·POST agent checkpoint commit·POST workload resume. 원본 제출자의 현재 submit 권한·If-Match·멱등성·잔여 시간·현재 정책을 검사한다. **새 workload와 새 attempt**로 한 번만 재개한다. 같은workload ordinal 증가는 아직 없다.
- 부모 elapsed 확정 사용량을 뺀 시간만 넘기고 새 admission에서 quota/Credit hold를 적용한다. 원본 원장/hold 불변, 복원 준비 비용도 포함한다. Unknown/provisional·잔여0·미완료 checkpoint는 재개불가다. 감사실패는 전체 rollback한다.
- 새 migration016. **001~016 이후 수정 금지, 다음은017**. server→workspace SDK만 의존성 추가, 외부 dependency 버전 변경 없음. 6개 Python 패키지 경계를 유지한다.

`checkpoint_restore=experimental-ddp-template-v3-rank-pvc-tested`. v2의 실제 Pod 보고/재전송/ETA 지원은 보존한다. **v3는 v2의4frame 보고 protocol/collector를 사용하지 않는다**. v3 보고·mandatory 정책·ETA 통합은 후속이다. 범용 `multi_node_training/gpu_execution/kubernetes/serving/cluster_access/offline_deadline/physical_spending_ceiling=false`, `reporting.required=true`와 `preemption.checkpoint_required=true` 거절을 유지한다.

## 실제 검증·정리

[증거 JSON](../evidence/checkpoints-cluster-2026-09-17.json), namespace `gpu-platform-dev-p-ddp-v019`/새DB016. 실제 **4 group/8 GPU Job**, 별도 **8 GPU0 저장소/아티팩트 Job**을 실행했다.

1. 최초 baseline은 TimedOut이었다. 양 Pod exit0, elapsed62초/122,000GPU-ms를 기록했지만 지연 원인은 미확정이다. 실패를 보존·정산하고 timing/live 로그를 추가한 뒤 새 baseline을 실행했다. 60초 상한은 늘리지 않았다.
2. 성공 baseline6step→save2step→restore4step에서 양 rank의 Python/CPU/CUDA RNG draw가 정확히 같고 model/momentum/lr는 오차1e-6 이내였다. scheduler step6·최종 weight 일치, source18초 사용→restore42초 한도, 새 ID와 멱등성을 확인했다.
3. 실패122,000 + baseline31,000 + save34,000 + restore30,000 = **217,000GPU-ms/μC**, 원장8행, 지급1,000,000 중 잔여783,000μC다. 새 restore hold144,000→최종30,000 Released, 모든 hold Released·예약0·대조 consistent다.
4. 실제 PVC에서 shard 각11,805bytes를 검증·추출했다. 별도 경로에 shard 공개 뒤 os._exit(73), 새 Pod에서 manifest 누락을 거절했다. 전원 손실·Longhorn DR·임의 모델 복원의 수용 시험은 아니다.
5. RBAC16검사, Job16/Pod16/Service4와 bootstrap17개를 정리했다. PVC2/PV2/Longhorn volume2/StorageClass1 없음, 양 SA200→401·local cluster token 삭제·양 GPU compute process0을 확인했다. API/worker/agent/collector/새 DB를 종료했다.

`.local/checkpoint-v019`에 DB016·journal·원시 결과·실제 artifacts와 SHA256을 보존한다. token/namespace는 재사용하지 않는다. 다음 실측은 새 scope/UID·단기 SA·새 PVC가 필요하다. 과거7 DB는 열거나 seed/upgrade하지 않았다. 이번에 export한 checkpoint는 시험 PVC 삭제 뒤 제품에서 바로 재개할 수 없다.

전체 회귀 **370 passed /경고2 /481.81초**, 이후 추가한 독립 observer1개 통과(현재 전체371개 수집). 최종 checkpoint·경계 대상31개도40.30초에 통과했다. ruff152파일·mypy113 source·OpenAPI·6 wheel·원본11 checksum·요구268행·문서 링크를 확인했다. 겹치는 대상 시험을 전체 수에 더하지 않는다. 세부 시험과 실패 수정은 [개발 증거](development-evidence.md)를 따른다.

## 개발 호스트와 실행 클러스터

개발 호스트 `san-Precision-5820-Tower`, Python3.12.10. 실행 cluster는 첨부 `/home/san/.codex/attachments/2f28e0cb-c19f-4be8-a57b-7e2cf3aeeb32/test_cluster.yaml`의 **local** context다. 사용자가 이 cluster를 지정했으므로 대상을 다시 묻지 않는다. 관리자 kubeconfig/token은 출력/Git저장/agent전달하지 않는다.

- kube-system UID `6ed4093c-ef08-4bab-947c-d60283ac91d1`, 직접 API `https://10.1.92.12:6443`, CA hash `9ec55674a2fd95cd13d891b6d19679e6f9dcc80c136076fbc8ab192297b44a86`.
- workstation1 UID `cc37d04e-4cc6-4613-b278-7b1f5ee6bea2`: AMD64/TITAN RTX24GiB/compute7.5/driver610.43.02.
- spark-6bd6 UID `3b7cf6ae-2634-45f6-9296-55f72f24035e`: ARM64/GB10/compute12.1/driver580.95.05. GB10 GPU 메모리 용량은 nvidia-smi N/A였으며 추정하지 않는다.
- 이번 실행 전 두 node UID·Ready/schedulable/GPU1·점유 없음·CA를 재확인했다. 다음에도 점유/상태 확인 후 실행한다.
- 고정 NGC25.09 rank별 digest는 증거/계약에 있다. 기존 image cache로 실행했으며 새 GPU0 warmup이나 이미지 설치는 없었다. PyTorch2.9.0a0+50eac811a6.nv25.09/CUDA13.0/NCCL2.27.7.
- Trainer/Kueue/JobSet 없음 및 Longhorn 존재는 이전 조사 결과다. 이번에는 Longhorn CSI·rank별 RWO 저장소를 재조사하고 실제 mount/복원/프로세스 crash를 검증했다. RWX·RDMA·NetworkPolicy 부정 data-plane·node/API partition·독립 deadline은 미검증이다.

## 반드시 보존할 과거 상태

기존4 DB `.local/postgres`, `.local/cpu-live/postgres`, `.local/gpu-live-v015/postgres`, `.local/gpu-hold-v015/postgres`는011/중지다. `.local/ddp-v016/postgres`는012/중지, `.local/ddp-v017/postgres`는014/중지다. `.local/ddp-v018/postgres`는015/중지다. 이번 새 `.local/checkpoint-v019/postgres`는016/중지다. 여덟 DB의 `pg_ctl status` exit3을 확인했다. schema 번호는 과거 기록이며 기존 DB를 다시 열어 확인한 값이 아니다.

과거 workload `be7a9e87-a61e-49ae-a622-d96917cd53a2`, attempt `4148fac1-7f80-4ace-90aa-ef34338e09a3`의 **Unknown250m/256Mi/open interval**, 조사 `8fe0e082-b569-405f-ab75-210c03e258e9`의 **Open/revision2**를 보존한다. 과거 확정 원장4행(alice CPU12,250,000 / bob7,750,000 millicore-ms /GPU0)도 그대로다. 새 checkpoint/복원 증거로 과거 CPU 종료 시각을 만들지 않는다.

v0.15의8 GPU Job/53,000GPU-ms·μC, v0.16의5 DDP group/10 Job/203,000GPU-ms·μC, v0.17의1 DDP group/2 Job/50,000GPU-ms·μC와 합성 SDK4건은 별도 역사다. v0.18의124,000GPU-ms/μC도 별도 이력이며 v0.19 잔액에 과거 잔액을 합치지 않는다.

## 다음 개발 묶음 — G-03d 보고·복원 baseline·lineage 통합

작은 변경마다 확인받지 말고 아래를 하나의 구현·검증 묶음으로 진행한다.

1. **새 template version4**로 checkpoint 프로그램과 실제 SDK 보고를 통합한다. v1~v3 source/hash는 보존한다. source save와 resumed attempt의 step baseline/최종 total을 명시하며 rank별 seq·Pod UID·scoped credential·내구 spool·철회를 연결한다. 복원 step을 새 실행의 중복 step으로 계산하지 않는다.
2. API/CLI에서 parent/child·checkpoint·attempt별 원시 사용량/시간/hold/정산·현재 진척을 연결해 조회한다. 집계는 읽기 전용이며 기존 ledger/Credit/시간 한도를 수정하지 않는다. 현재 ACL·scope·pagination을 지킨다.
3. ETA는 복원 baseline/phase/실제 표본을 사용하고 부족·stale·수집 장애이면 null과 이유를 반환한다. mandatory 보고/자동 선점을 지원하는 것처럼 광고하지 않는다. 협조적 checkpoint 요청·일반 resume는 별도 설계를 거쳐 구현한다.
4. 종료 기준: 실제 두 node의 baseline/save/restore 결과 일치와 실제 SDK 보고를 함께 검증한다. API 단절/collector crash 뒤 seq 중복 없이 복구·철회, cross-owner 거절·부족 표본/null·baseline/남은 시간/Credit 불변 회귀를 확인한다. 전용 자원/토큰 정리·모든 DB 중지·증거/진척 문서 갱신까지 완료한다. 과거7 DB와 이번016 DB는 초기화하지 않는다.

그다음 G-02c node/API partition·late create·orphan fencing·독립 deadline과 on-demand checkpoint/선점·mandatory 보고·collector 전용 RBAC·로그 보존/GC·remote ingest·ETA 오차 평가를 확장한다. 일반 template/runtime catalog·Trainer/Kueue·데이터 gate, 실제 멀티노드 추론·제한 kubeconfig·OIDC/배포, CR-04b 일반 원시 구간 정정·CR-05 운영 복원/부하도 남아 있다.

미확인 사실은 추측하지 않으며 과거 DB/원시 증거를 초기화하지 않는다. 현재 개발 호스트와 실행 클러스터의 역할을 구분한다.
