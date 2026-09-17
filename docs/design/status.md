# 다음 세션 인계 상태 — v0.18 실제 Pod SDK 보고·수집기 장애 복구

2026-09-17. 사용자는 지정 테스트 클러스터에서 개발하고, 작은 기능마다 멈추지 않고 **연결된 구현·시험·문서를 크게 묶어 진행**하도록 요청했다. Credit은 내부 사용 예산이다. 이번 묶음은 G-03b 실제 Pod hook·별도 수집기·credential·단절/강제 종료 복구·API/CLI·회계 대조까지 완료했다. 범용 학습·mandatory 보고·checkpoint·추론·운영 수용은 남아 있다.

## 재개 위치

제품 repo `/home/san/backup/gpu_platform/platform`, main. 기반9711d00(v0.17), 이번 commit은 `git log -1`. 상위 문서 대신 **이 repo**의 현재 설계를 따른다. 원본 handoff11 checksum·요구268행을 보존한다.

[README](../../README.md) → [전체 진척](development-progress.md) → [v0.18 계약](pod-reporting-contract.md) → [v0.17 복구·보고](group-recovery-reporting-contract.md) → [기존 DDP](multinode-training-contract.md) → [Credit 집행](credit-execution-contract.md) → [개발 증거](development-evidence.md).

## 이번 구현과 불변 조건

- `ddp-smoke` template **version2**, 기존 UUID/pool, 두 node 각각GPU1/CPU2000m/RAM4Gi/최대60초. version1의 command/manifest/hash는 변경하지 않았다. templatev2는 SDK wire source를 고정 프로그램에 포함한다. 이 source/프로그램을 바꾸려면 새 version으로 분리해야 한다.
- `WireReporter`는 실제 초기0 및 optimizer step1/2/3을 stdout frame으로 보낸다. Downward API의 Pod UID만 주입하며 Pod에 credential은 없다. 중앙 API는 여전히 개발 호스트 loopback 전용이다.
- `gpu-platform-pod-reports`: 별도 프로세스/SQLite/단일 writer, 실행 journal 읽기 전용. TLS·고정 scope·Pod UID·Job owner·manifest를 로그 GET 전후 검사한다. 제한 실행 SA를 사용하되 수집 경로는 GET/log와 신원 확인만 한다.
- 외부 frame의 seq/body/hash 내구 저장·ACK 전 보존, ACK 뒤 hash 유지. API 단절/수집기 crash 재전송·내용 충돌 거절. 로그256KiB, spool8MiB/collector32MiB/producer100개/최근50 execution 상한. 자동 GC/로그 회전의 무손실 보장은 없다.
- 새 agent `report_profile=pod-log-v1` 광고/중앙 admission·Authorize·group pin. 구 agent identity는 자동 수정하지 않는다. 독립 group observer의 v1/v2 명세 재구성·교체 거절 테스트를 유지한다.
- source별 등록: 원래 grant+remaining+30초 이내, Pod pin이 있으면 terminal backlog도 등록 가능. observed_at 하한은 grant 생성. credential 연장 없음. source의 seq1..4/step0..3 계약을 중앙에서도 검사한다.
- collection API Healthy/LogsUnavailable/InvalidEvidence/CapacityExceeded/Complete, 단조 seq/같은seq다른내용409. Complete는 중앙4건 ACK 후에만 가능. 별도 revoke API·append-only 철회, 이후 report401. 완료 철회 ACK 후 local token NULL.
- 수집 실패/상태30초 정체는 ETA null. 정상 완료한 peer의 token 철회는 rank0 ETA를 막지 않는다. rank0 global 집계와 phase ETA는 자원·Credit·deadline·반환 판정을 바꾸지 않는다.
- 새 migration015. **001~015 이후 수정 금지, 다음은016**. 외부 dependency/uv.lock 변경 없음. 6개 Python 패키지 경계 유지.

`pod_report_delivery=experimental-ddp-template-v2-pod-log-tested`를 추가했다. 범용 `report_delivery/multi_node_training/gpu_execution/kubernetes/serving/cluster_access/offline_deadline/physical_spending_ceiling=false` 및 `reporting.required=true` 거절은 유지한다.

## 실제 검증·정리

[증거 JSON](../evidence/pod-reports-cluster-2026-09-17.json), 새 namespace `gpu-platform-dev-p-ddp-v018`/DB015. 실제 두-node DDP **2 group/4 GPU Job**. 양쪽 CUDA3step/weights[1.75,1.75]/NCCL Socket, 각 실행8건·총16건 Pod SDK 보고를 저장했다.

1. 정상: Preparing→Running→Finished/Succeeded, 보고8건·producer2 철회·CLI latest/history·local token 제거.
2. 단절: API/worker 종료 중 collector가 backlog3건을 보관했다. 재시작 후 첫 중앙 보고 commit 직후 collector `os._exit(73)`. 새 collector 프로세스로 재전송해 중앙8건을 유지했고 정상 정산했다.
3. 각 실행 raw GPU62,000ms / elapsed합집합32,000ms. 총124,000GPU-ms=124,000μC, raw ledger4행, 초기hold180,000/group→최종Released, 새 지급1,000,000 중잔여876,000μC, 대조consistent.
4. 실제 ETA 조회는 초기 불충분/null·phase 완료0·종료 후 inactive/null을 확인했다. 초기 정상 시험에서 완료한 peer의 철회가 null 사유를 가리는 현상을 발견해 수정·회귀했다. 양수 ETA 정확도는 실측 수용하지 않았으며 원시 결과는 수정하지 않았다.
5. RBAC16검사, Job4/Pod4/Service2 및 bootstrap14개 정리. 실행/observer SA200→401, local cluster token 제거. report token은 registry에서NULL, 양 GPU computeprocess0. API/worker/agent/collector/새 DB 종료.

`.local/ddp-v018`에 DB015·실행/수집 journal·원시결과와 SHA256을 보존한다. 완료 helper를 같은namespace/token으로 재실행하지 않는다. 다음 실측은 새scope/UID·단기SA가 필요하다. 과거6 DB는 이번에 열거나 seed/upgrade하지 않았다.

최종 전체 **344 passed /경고2 /412.09초**, ruff140파일·mypy103 source·OpenAPI·6 wheel·원본11 checksum·요구268행·문서 링크를 통과했다. 상세 결과와 중간 실패 수정은 [개발 증거](development-evidence.md)에 기록했다.

## 개발 호스트와 실행 클러스터

개발 호스트 `san-Precision-5820-Tower`, Python3.12.10. 실행 cluster는 첨부 `/home/san/.codex/attachments/2f28e0cb-c19f-4be8-a57b-7e2cf3aeeb32/test_cluster.yaml`의 **local** context다. 사용자가 이 cluster를 지정했으므로 대상을 다시 묻지 않는다. 관리자 kubeconfig/token은 출력/Git저장/agent전달하지 않는다.

- kube-system UID `6ed4093c-ef08-4bab-947c-d60283ac91d1`, 직접 API `https://10.1.92.12:6443`, CA hash `9ec55674a2fd95cd13d891b6d19679e6f9dcc80c136076fbc8ab192297b44a86`.
- workstation1 UID `cc37d04e-4cc6-4613-b278-7b1f5ee6bea2`: AMD64/TITAN RTX24GiB/compute7.5/driver610.43.02.
- spark-6bd6 UID `3b7cf6ae-2634-45f6-9296-55f72f24035e`: ARM64/GB10/compute12.1/driver580.95.05. GB10 GPU 메모리 용량은 nvidia-smi N/A였으며 추정하지 않는다.
- 이번 실행 전 두 node UID·Ready/schedulable/GPU1·점유 없음·CA를 재확인했다. 다음에도 점유/상태 확인 후 실행한다.
- 고정 NGC25.09 rank별 digest는 증거/계약에 있다. 기존 image cache로 실행했으며 새 GPU0 warmup이나 이미지 설치는 없었다. PyTorch2.9.0a0+50eac811a6.nv25.09/CUDA13.0/NCCL2.27.7.
- Trainer/Kueue/JobSet 없음 및 Longhorn 존재는 이전 조사 결과다. 이번에는 재설치/재조사하지 않았다. checkpoint 저장소, RDMA, NetworkPolicy 부정 data-plane, node/API partition, 독립 deadline은 미검증이다.

## 반드시 보존할 과거 상태

기존4 DB `.local/postgres`, `.local/cpu-live/postgres`, `.local/gpu-live-v015/postgres`, `.local/gpu-hold-v015/postgres`는011/중지다. `.local/ddp-v016/postgres`는012/중지, `.local/ddp-v017/postgres`는014/중지다. 새015 DB를 포함한 일곱 DB의 `pg_ctl status` exit3을 확인했다. schema 번호는 과거 기록이며 기존 DB를 다시 열어 확인한 값이 아니다.

과거 workload `be7a9e87-a61e-49ae-a622-d96917cd53a2`, attempt `4148fac1-7f80-4ace-90aa-ef34338e09a3`의 **Unknown250m/256Mi/open interval**, 조사 `8fe0e082-b569-405f-ab75-210c03e258e9`의 **Open/revision2**를 보존한다. 과거 확정 원장4행(alice CPU12,250,000 / bob7,750,000 millicore-ms /GPU0)도 그대로다. 새 DDP 보고/증거로 과거 CPU 종료 시각을 만들지 않는다.

v0.15의8 GPU Job/53,000GPU-ms·μC, v0.16의5 DDP group/10 Job/203,000GPU-ms·μC, v0.17의1 DDP group/2 Job/50,000GPU-ms·μC와 합성 SDK4건은 별도 역사다. v0.18 잔액에 과거 잔액을 합치지 않는다.

## 다음 개발 묶음

1. **G-03c checkpoint/restore**: 저장소 접근·용량·다중 node mount를 먼저 실측한다. 모든 shard/manifest atomic commit·hash·step 일치, model/optimizer/RNG 복구를 구현하고 실제 두 node의 interrupted/resumed 결과를 baseline과 비교한다. 새 attempt와 기존/재개 Credit 귀속, 저장 도중 crash·누락/교체 shard 거절까지 한 묶음으로 진행한다. 저장소 성능/권한을 추측하지 않는다.
2. G-02c node/API partition·late create·orphan fencing·독립 deadline. 이후 mandatory 보고 정책·collector 전용 RBAC·로그 보존/GC·remote ingest와 ETA 오차 평가를 확장한다.
3. 일반 template/runtime catalog·Trainer/Kueue·데이터 gate, 실제 멀티노드 추론·제한 kubeconfig·OIDC/배포, CR-04b 일반 원시 구간 정정·CR-05 운영 복원/부하도 남는다.

작은 변경마다 확인받지 말고 연결된 구현·시험·문서를 묶어 진행한다. 미확인 사실은 추측하지 않으며 과거 DB/원시 증거를 초기화하지 않는다.
