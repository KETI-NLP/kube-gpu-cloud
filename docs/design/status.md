# 다음 세션 인계 상태 — v0.17 전체 rank 복구·SDK 보고·ETA

2026-09-17. 사용자는 지정 테스트 클러스터에서 개발하고, 작은 기능마다 멈추지 않고 **연결된 구현·시험·문서를 크게 묶어 진행**하도록 요청했다. Credit은 내부 사용 예산이다. v0.17에서 전체 rank 독립 서명 복구를 실제 검증하고, 로컬 SDK spool·보고 credential·API/CLI 조회·phase ETA를 구현했다. 학습 Pod의 자동 보고와 범용 학습·추론·운영 수용은 미완료다.

## 재개 위치

제품 repo `/home/san/backup/gpu_platform/platform`, main. 기반 ccae170(v0.16), 이번 commit은 `git log -1`. 상위 디렉토리 문서가 아닌 **이 repo**의 현재 설계를 따른다. 원본 handoff11 checksum·요구268행을 보존한다.

[README](../../README.md) → [전체 진척](development-progress.md) → [v0.17 계약](group-recovery-reporting-contract.md) → [기존 DDP 계약](multinode-training-contract.md) → [Credit 집행](credit-execution-contract.md) → [개발 증거](development-evidence.md).

## 이번 구현과 불변 조건

- `group` 관측과 중앙 attempt_group_pins: namespace/node/image scope, Service·rank별 Job/Pod UID 고정. 미확정 필드 채우기만 허용하고 교체 거절. 기존 DDP/CPU/GPU manifest/hash는 변경하지 않았다.
- `kubernetes-ddp-v1` issuer와 schema_version2 challenge/evidence. 별도 읽기 전용 recovery-observer가 두 rank의 보존 terminal 증거를 모두 확인한다. 단일 노드 issuer/version1·누락/교체/NotReady·다른 scope는 거절한다. 전체 refs가 이전 관측에 없는 legacy/부분 생성 실행도 fail closed다.
- 기존 별도 요청자/승인자·issuer 신원/철회·source hash·10분 만료를 유지한다. 승인 시 usage/ledger/Credit/quota/hold/조사/operation fencing/audit를 원자 확정한다.
- 보고 등록은 실행 agent만 자기 attempt/epoch/rank/관측된 Pod UID에 가능하다. 별도 token digest, grant 생성+remaining+30초 만료, agent 비활성화/epoch 재검사. rank당 한 producer, 최대10,000건. 새 boot 재등록은 미지원이다.
- 표준 라이브러리 `ReportSpool`: 0600 SQLite, identity·seq 고정, 8MiB 상한, ACK 전 보존, 동일 seq 재전송/내용 충돌·역행·phase 변경 규칙. 실행 journal과 별도 relay 프로세스다.
- API/CLI latest/history·rank 0 global progress·phase ETA. 미등록 rank missing, credential expired, stale와 disabled 구분. ETA는 최근30초/최대20개/최소3개 표본이며 total 미상·부족/0속도·비활성은 null+reason. 보고와 ETA는 회계·deadline을 변경하지 않는다.
- 새 migration013/014. **001~012 수정 금지, 다음은015**. agent가 workspace SDK에 의존하도록 uv.lock을 갱신했으며 외부 라이브러리 버전 변경은 없다.

`ddp_release_recovery=experimental-retained-two-rank-evidence`, `report_relay=experimental-local-spool`, `progress_query/phase_eta=true`. `report_delivery/multi_node_training/gpu_execution/kubernetes/serving/cluster_access/offline_deadline/physical_spending_ceiling=false` 유지한다. `reporting.required=true`는 계속 거절한다. Pod 자동 전송·미보고 정책·readiness가 구현됐다고 표시하지 않는다.

## 실제 검증 결과와 정리

[증거 JSON](../evidence/ddp-recovery-report-2026-09-17.json): 새 namespace `gpu-platform-dev-p-ddp-v017`, 두 GPU Job 1회. 실제 DDP CUDA weights[1.75,1.75], 양 rank NCCL Socket 확인. 실행 agent를 비활성화하고 terminal ACK를 유실시킨 뒤 독립 observer+별도 승인으로 복구했다. 사용자 취소 의도에 따라 최종 Cancelled다.

- 원시 ledger2행, GPU-ms합50,000 / elapsed합집합26,000. 초기hold180,000μC → 확정50,000μC / 지급1,000,000 중 잔여950,000μC. hold/예약 Released·대조consistent, 반복 승인 효과1회.
- 같은 실제 rank0 Pod UID에 묶은 **로컬 합성** SDK 보고4건. 첫 ACK 유실 후3건 재전송, CLI 페이지, ETA13초, phase 변경 후 total 미상/null. 학습 Pod가 실제 step을 보낸 시험이 아니다.
- RBAC16검사. Job2/Pod2/Service1와 bootstrap14개 모두 정리. 실행·observer SA token200→401, 해당 로컬 cluster/report token·서명 개인키 제거. 양 GPU compute process0. API/worker/agent/새 DB 종료.
- `.local/ddp-v017`에 DB014·실행/보고 journal·원시 증거를 보존한다. 완료된 helper를 같은 namespace/token으로 재실행하지 않는다. 다음 실제 실행에는 새 scope/UID·단기 SA가 필요하다.

최종 전체 **310 passed /경고2 /363.13초**, ruff135파일·mypy100 source·OpenAPI·6 wheel 검증을 통과했다. 자세한 검사와 최초 회귀의 일시 실패 이력은 [개발 증거](development-evidence.md)에 기록한다. 성공 횟수를 중복 합산하지 않는다.

## 개발 호스트와 실행 클러스터

개발 호스트 `san-Precision-5820-Tower`, Python3.12.10. 실행 cluster는 첨부 `/home/san/.codex/attachments/2f28e0cb-c19f-4be8-a57b-7e2cf3aeeb32/test_cluster.yaml`의 **local** context다. 사용자가 이 cluster를 지정했으므로 대상을 다시 묻지 않는다. 관리자 kubeconfig/token은 출력/Git저장/agent전달하지 않는다.

- kube-system UID `6ed4093c-ef08-4bab-947c-d60283ac91d1`, 직접 API `https://10.1.92.12:6443`, CA hash `9ec55674a2fd95cd13d891b6d19679e6f9dcc80c136076fbc8ab192297b44a86`.
- workstation1 UID `cc37d04e-4cc6-4613-b278-7b1f5ee6bea2`: AMD64/TITAN RTX24GiB/compute7.5/driver610.43.02.
- spark-6bd6 UID `3b7cf6ae-2634-45f6-9296-55f72f24035e`: ARM64/GB10/compute12.1/driver580.95.05. GB10 GPU 메모리 용량은 nvidia-smi N/A였으며 추정하지 않는다.
- 이번 실행 전 두 node UID·Ready/schedulable/GPU1·점유 없음·CA를 재확인했다. 다음에도 점유/상태 확인 후 실행한다.
- 고정 NGC25.09 rank별 digest는 증거/계약에 있다. 기존 image cache로 실행했으며 새 GPU0 warmup이나 이미지 설치는 없었다. PyTorch2.9.0a0+50eac811a6.nv25.09/CUDA13.0/NCCL2.27.7.
- Trainer/Kueue/JobSet 없음 및 Longhorn 존재는 이전 조사 결과다. 이번에는 재설치/재조사하지 않았다. checkpoint 저장소, RDMA, NetworkPolicy 부정 data-plane, node/API partition, 독립 deadline은 미검증이다.

## 반드시 보존할 과거 상태

기존4 DB `.local/postgres`, `.local/cpu-live/postgres`, `.local/gpu-live-v015/postgres`, `.local/gpu-hold-v015/postgres`는 **011/중지**다. `.local/ddp-v016/postgres`는 **012/중지**다. 이번에 열거나 seed/upgrade하지 않았다. 이5개와 새014 DB 모두 `pg_ctl -D …/data status`의 exit3으로 중지를 확인했다.

과거 workload `be7a9e87-a61e-49ae-a622-d96917cd53a2`, attempt `4148fac1-7f80-4ace-90aa-ef34338e09a3`의 **Unknown250m/256Mi/open interval**, 조사 `8fe0e082-b569-405f-ab75-210c03e258e9`의 **Open/revision2**를 보존한다. 과거 확정 원장4행(alice CPU12,250,000 / bob7,750,000 millicore-ms / GPU0)도 그대로다. 새 DDP 증거로 과거 CPU 실행의 종료 시각을 만들지 않는다.

v0.15 두 DB의8 GPU Job/53,000GPU-ms·μC, v0.16의5 DDP group/10 Job/203,000GPU-ms·μC는 별도 역사다. v0.17 새 DB의50,000μC와 잔액을 과거 잔액에 합치지 않는다. 모두 정리된 namespace/SA를 재사용하지 않는다.

## 다음 개발 묶음

1. **G-03b 실제 Pod 보고 연결**: 버전 있는 고정 학습 template에 표준 SDK hook, Pod-bound credential/relay 전달을 연결한다. 실제 rank0 step만 대표 집계, rank별 누락·오래된/위조 credential 거절, 중복·중앙 단절·agent 재시작 복구, 기존 manifest/hash 보존까지 한 묶음으로 검증한다. 미보고 정책 활성화는 수집기 장애를 구분한 후에 한다.
2. **G-03c checkpoint/restore**: 모든 shard·manifest commit·model/optimizer/step 검증, 새 attempt의 baseline·Credit 귀속. 저장소는 아직 실측이 필요하다.
3. G-02c node/API partition·late create·orphan fencing·독립 deadline, 일반 template/runtime catalog·Trainer/Kueue·데이터 gate. 추론·제한 kubeconfig·OIDC/배포, CR-04b 일반 원시 구간 정정·CR-05 운영 복원/부하도 남는다.

작은 변경마다 확인받지 말고 연결된 구현·시험·문서를 묶어 진행한다. 미확인 사실은 추측하지 않으며 완료된 증거/과거 DB를 초기화하지 않는다.
