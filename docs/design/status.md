# 다음 세션 인계 상태 — v0.16 실제 2노드 DDP·Credit

2026-09-17. 사용자는 지정 test cluster 개발 및 **연결 기능을 크게 묶는 구현/시험**을 승인했다. Credit은 내부 사용 예산이다. 이번에는 혼합 아키텍처 두 GPU의 실제 DDP 학습·취소·부분 실패·agent process crash·정산·정리를 구현/검증했다. 범용 학습·추론·운영 수용 완료는 아니다.

## 재개 위치

제품 Git repo `/home/san/backup/gpu_platform/platform`, main. 기반c424325(v0.15), 이번 commit은 `git log -1`. 상위 디렉토리 docs 대신 **이 repo 문서**를 따른다. 원본 handoff11 checksum·요구268행은 보존한다.

[README](../../README.md) → [전체 진척](development-progress.md) → [2노드 실제 검증](multinode-cluster-validation.md) → [DDP 계약](multinode-training-contract.md) → [단일 노드 독립 복구 계약](release-recovery-and-gpu-contract.md) → [Credit 집행](credit-execution-contract.md) → [개발 증거](development-evidence.md).

## 이번 구현

- `ddp-smoke` / `kubernetes-ddp-experimental`, template `22222222-2222-4222-8222-222222222226`, pool `33333333-3333-4333-8333-333333333340`. 고정2node·각GPU1/2000m/4Gi·최대60초, epochs 기본1만 허용한다. 중앙 profile catalog에서 runtime/template/pool/envelope를 함께 검사한다.
- DdpConfig는 cluster/namespace/각node UID·아키텍처·개별 image digest와 config hash를 고정한다. DdpJobs는 결정적 headless Service+rank0/1 Job을 만들며 기존 CpuJournal과 rank별 CpuJobs/GpuJobs 종료 증거 규칙을 합성한다. single GPU manifest/hash는 유지했다.
- 각 POST 전 intent 저장, 응답 유실 시 GET 복구, 한 rank 실패/관측 오류 시 peer Stop, **모든 rank 검증 전 group release=false**, 전체 terminal 이후 cleanup을 적용했다. Missing/replaced Job/Pod·node down은 Unknown 유지. Service cleanup 재시도도 멱등하다.
- 제한128Mi `/tmp` 메모리 볼륨만 허용한다. 실제 Pod의 추가 mount/env/device는 거부한다. NCCL_NET=Socket·eth0·고정3-step CUDA DDP/gradient/weight/all_gather를 검증한다. Running은 자원 할당 관측이며 별도 readiness/report API는 아직 없다.
- DDP와 기존 single-GPU pool은 같은 physical bucket `…339`를 공유한다. 새 DB seed의 physical cap2GPU/4000m/8Gi, 기존 singleGPU pool cap1은 유지한다. 기존 DB seed는 ON CONFLICT로 quota를 보존한다. 기존 physical cap1 DB는 자동 확장하지 않으며 현재 physical 관리 API도 없다.
- [migration012](../../packages/server/src/gpu_platform/adapters/postgres/migrations/012_ddp_profile.sql)는 runtime/kind CHECK 확장만 한다. **001~011을 수정하지 않았고 다음 migration은013부터**다.
- 단일 노드 독립 서명 observer로 DDP 예약을 해제할 수 없게 `UnsupportedRecoveryProfile`로 challenge를 거부한다. 전체 rank signed-group 복구는 다음 단계다.
- [실제 실행 도구](../../scripts/validate_ddp_live.py)는 별도 API/worker/CLI/agent 프로세스, fault injection·멱등 제출·Credit/원장/elapsed 대조·cleanup을 기록한다. normal cleanup의 forbidden Service list와 NCCL/Python stdout 혼합을 실제로 발견해 권한 확대/재학습 없이 고쳤다.

capability `ddp_job_adapter=experimental-two-node-ddp-tested`. 범용 `multi_node_training/gpu_execution/kubernetes/serving/cluster_access/offline_deadline/physical_spending_ceiling=false` 유지. 기존 GPU adapter·signed recovery·accounting reconciliation capability는 보존한다.

## 실제 결과

[증거 JSON](../evidence/ddp-cluster-2026-09-17.json):5 group/10 GPU Job. 정상57,000, 취소24,000, rank1 실패23,000, agent exit73 후 동일Job 복구49,000, 최종 Socket 확인50,000 GPU-ms. 합계**203,000 GPU-ms=203,000μC**, 지급1,000,000 중 잔여797,000μC. group당 초기 hold180,000μC, 최종 전부Released·회계 대조consistent. 작업별 elapsed는 rank 합계 대신합집합으로 대조했다.

정상/재시작/최종Socket의 양 rank 모두 실제 CUDA forward/backward, 평균 gradient[-10,-5,-2.5], weight[1,1.5,1.75], all_gather[1.75,1.75]를 출력했다. PyTorch2.9.0a0+50eac811a6.nv25.09/CUDA13.0/NCCL2.27.7. 최종profile은 양쪽 `Using network Socket`/NET/Socket 로그를 확인했다. 실제 model/data는 고정 합성 입력이다.

검증은 현재 총263개 수집 가능한 시험이다. 전체회귀 및 최종 변경 대상 시험의 정확한 실행 수·시간은 [개발 증거](development-evidence.md)에 기록한다. ruff122파일/mypy90 source, OpenAPI, 문서/checksum,6 wheel 통과. 의존성/uv.lock 변경 없음.

## 실행 환경과 정리

개발 호스트는 `san-Precision-5820-Tower`/Python3.12.10. 실행 cluster는 첨부 `/home/san/.codex/attachments/2f28e0cb-c19f-4be8-a57b-7e2cf3aeeb32/test_cluster.yaml`의 **local** context. 다음에도 이 cluster를 사용하며 대상을 다시 묻지 않는다. 관리자 kubeconfig/token을 출력/Git 저장/agent 전달하지 않는다.

- kube-system UID `6ed4093c-ef08-4bab-947c-d60283ac91d1`, 직접 API `https://10.1.92.12:6443`, CA hash `9ec55674a2fd95cd13d891b6d19679e6f9dcc80c136076fbc8ab192297b44a86`.
- workstation1: UID`cc37d04e-4cc6-4613-b278-7b1f5ee6bea2`, AMD64/TITAN RTX24GiB/compute7.5/driver610.43.02.
- spark-6bd6: UID`3b7cf6ae-2634-45f6-9296-55f72f24035e`, ARM64/GB10/compute12.1/driver580.95.05. GB10 memory.used는 nvidia-smi N/A였고 임의 용량을 추정하지 않는다.
- 조회 당시 두 노드 Ready/schedulable/taint없음/GPU1. Trainer/Kueue/JobSet CRD없음. Longhorn StorageClass는 있으나 checkpoint 저장소 동작은 미검증이다. 다음 실제 실행에 상태/점유를 재확인한다.
- 고정 NGC25.09 index `sha256:f3b4a33fd60d5e0358287bb44d57e91eda45e8f1681fef1bfd6c969371417130`, rank별digest는 계약/증거 JSON에 있다. CPU0 준비는 최초tmp 실패2건+수정 성공2건. 이미지 cache는 각노드에 남겼다.

namespace `gpu-platform-dev-p-ddp-v016`, bootstrap10개, GPU Job/Pod10개, Service5개, 준비Job4개 모두 정리했다. 실행 SA token200→401 및 로컬token 삭제, 두 GPU compute process0을 확인했다. API/worker/agent/새DB는 모두 종료했다. `.local/ddp-v016`의 DB012·journal·원시 증거만 보존한다. 일회성 bootstrap/cleanup helper를 같은 namespace/token으로 재실행하지 않는다. 다음 실제 실행에는 새 scope/UID/단기 credential을 준비한다.

pynvml deprecation·TITAN CUDA 호환성 안내·초기 DNS 경고가 원시 로그에 있다. 실제 고정 CUDA 연산 성공과 모든 기능의 공식 운영 지원 인증을 구분한다. NetworkPolicy 부정 data-plane·node/API partition·독립 deadline은 미검증이다.

## 반드시 보존할 과거 상태

기존4개 DB `.local/postgres`, `.local/cpu-live/postgres`, `.local/gpu-live-v015/postgres`, `.local/gpu-hold-v015/postgres`는 **011/중지 상태**다. 이번에는 접속/seed/권한 변경/upgrade하지 않았다. pg_ctl status로 모두 중지 상태를 확인했다. 새로운 DDP DB만012다.

과거 workload`be7a9e87-a61e-49ae-a622-d96917cd53a2`, attempt`4148fac1-7f80-4ace-90aa-ef34338e09a3`의 **Unknown250m/256Mi/open interval**, 조사`8fe0e082-b569-405f-ab75-210c03e258e9`의 **Open/revision2**를 보존한다. 과거 확정 원장4행(alice CPU12,250,000/bob7,750,000 millicore-ms/GPU0)도 그대로다. GPU/DDP 성공 증거를 과거 CPU 실패의 종료시각으로 쓰지 않는다.

v0.15 두 DB의8 GPU Job/53,000GPU-ms·μC, 기존 namespace/SA 정리 기록은 [단일 GPU 보고서](gpu-cluster-validation.md)에 보존했다. 이전 migration probe/upgrade helper는 일회성이며 재실행하지 않는다.

## 다음 개발 묶음과 검증 기준

1. **G-02b 전체 rank 독립 복구**: issuer의 cluster/ns+필수 node UID 집합, rank/Job/Pod/Service·grant/source hash를 묶는 signed-group 계약을 추가한다. 단일 rank/누락·교체된 rank/활성agent/같은 요청자·승인자/만료 증거는 거부한다. 양쪽 실제 terminal 전 quota/hold 반환 금지, 원시 ledger 중복 없이 원자 정산, 재전송·동시 승인·rollback 시험. 기존 single-node 계약과 과거 DB를 보존한다.
2. **G-03a SDK progress 전송·관측**: attempt/rank/seq·step/total/heartbeat 계약과 scoped reporting credential, 중복/역순·크기 제한·재시작 전송을 구현한다. API/CLI에서 rank 준비/진행과 ETA unknown/근거를 구분한다. 보고가 물리 종료 증거를 대체하지 않게 한다. 같은2node 고정 profile에 실제 전송/누락 시험을 연결한다.
3. 그 다음 checkpoint의 모든 shard·manifest commit·restore와 사용자 template/runtime catalog/Trainer·Kueue·데이터/저장소 gate를 진행한다. 추론·제한 kubeconfig·OIDC도 남는다. CR-04b 일반 원시 구간 정정, CR-05 node partition/물리 hard ceiling·운영 복원/부하는 별도다.

작은 기능마다 확인받지 말고 연결된 구현·시험·문서를 묶어 진행한다. 미확인 환경 정보는 추측하지 말고 필요한 실측을 수행한다. 기존4 DB와 완료된 DDP 증거를 재사용/초기화하지 않는다.
