# 실제 2노드 DDP·Credit 검증 — v0.16

2026-09-17. [설계/구현 계약](multinode-training-contract.md)과 [증거 JSON](../evidence/ddp-cluster-2026-09-17.json)을 함께 읽는다. **서로 다른 CPU/GPU 아키텍처의 실제 CUDA DDP 학습·취소·부분 실패·agent process crash·정산을 검증했다.** 고정 synthetic3-step profile이며 범용 학습/분산 추론·운영 수용 완료를 뜻하지 않는다.

## 실행 결과

개발 호스트의 별도 `.local/ddp-v016` DB/API/worker/CLI/agent와 지정 test cluster의 `gpu-platform-dev-p-ddp-v016`를 사용했다. agent는 관리 kubeconfig 대신 전용 제한 SA를 사용했다. rank0=workstation1/TITAN RTX/AMD64, rank1=spark-6bd6/GB10/ARM64, 각 GPU1/CPU2000m/RAM4Gi/최대60초다. 준비 시간 후 증거 관측을 위해 고정20초 hold를 사용했다.

| 시나리오 | 최종 상태 | rank 합 GPU-ms | elapsed 합집합 ms | 내부 차감 μC |
|---|---|---:|---:|---:|
| 정상 학습 | Succeeded | 57,000 | 29,000 | 57,000 |
| 두 Pod Running 후 API 취소 | Cancelled | 24,000 | 13,000 | 24,000 |
| rank1 Pod UID 조건 삭제 | Failed | 23,000 | 16,000 | 23,000 |
| rank1 Job POST 직후 agent exit73·worker 재시작 | Succeeded | 49,000 | 25,000 | 49,000 |
| 최종 NCCL Socket 명시·로그 확인 | Succeeded | 50,000 | 26,000 | 50,000 |
| 합계 | 5 group / 10 GPU Job | **203,000** | 작업별 합집합 | **203,000** |

각 정상/재시작 시험에서 두 rank가 실제 CUDA forward/backward·SGD3 step을 실행했다. 서로 다른 입력에서 평균 gradient `-10/-5/-2.5`, weight `1/1.5/1.75`, all_gather 결과 `[1.75,1.75]`를 확인했다. 양쪽 PyTorch는 `2.9.0a0+50eac811a6.nv25.09`, CUDA13.0, NCCL2.27.7이다. image digest·실제 imageID·node·rank·Pod UID·종료시각은 증거 JSON에 있다.

agent crash는 두 번째 실제 POST 성공 직후 별도 OS process를 종료했고, worker와 agent를 다시 시작해 **같은 Job UID**를 관측했다. 재생성/재학습으로 바꾸지 않았다. 부분 실패 주입은 Running인 rank1 Pod만 UID/resourceVersion precondition·grace1초로 삭제했으며 rank0도 전체 그룹 정지 경로로 종료됐다. node를 끄거나 다른 작업을 삭제하지 않았다.

시험 가격은 GPU1μC/ms, CPU/RAM0이며 운영자가 내부 예산1,000,000μC를 새 DB에 배정했다. group당 초기 hold180,000μC, 최종 잔여797,000μC다. 다섯 작업 모두 원시 allocation/ledger 합과 Charge가 일치하고 hold·물리 예약은Released, 회계 대조consistent였다. CPU/RAM의 원시 사용량도 기록했으며 가격0과 사용량0을 혼동하지 않는다. elapsed와 GPU-time을 같게 처리하지 않는다.

## 실제로 발견하고 수정한 사항

- NGC image의 PyTorch import가 read-only root의 tempfile 때문에 실패했다. 두 GPU0 준비 Job의 실패 로그를 남겼고, 제한128Mi memory emptyDir를 `/tmp`에 추가한 두 준비 Job은 성공했다. CUDA device를 준비 Job에 할당하지 않았다.
- 정상 학습의 정리 자체는 성공했으나 시험 도구의 Service list 확인은 최소 권한 SA에403이었다. 권한을 늘리지 않고 결정적 Service 이름의 GET으로 수정했다. 원래 정상 작업의 증거/정산을 유지하며 cleanup 단계만 재개했다. Service 삭제 후 응답 유실도 멱등하게 처리한다.
- 최종 NCCL INFO 출력의 부분 줄 뒤에 Python JSON이 이어져 로그가 줄 시작부터 JSON이라는 가정이 깨졌다. 고정 profile marker에서 JSON decoder로 읽도록 수정하고, 실제 형태를 재현한 회귀를 추가했다. 같은 완료 Job의 로그를 다시 검증했으며 새로운 학습을 제출하지 않았다.
- 코드 검토에서 rank별 중간 저장이 전체 반환을 조기 기록할 가능성을 차단했다. 모든 rank 재검사를 끝내기 전에는 group release=false를 유지한다. 중간 process death 후 다른 rank가 replacement된 상황을 회귀로 확인했다.

첫4개 group은 `NCCL_IB_DISABLE=1` 설정이었다. 최종 profile은 `NCCL_NET=Socket`을 명시해 RDMA plugin의 자동 선택 가능성을 제거했고 양쪽 로그의 `Using network Socket`과 실제 NET/Socket send/receive를 확인했다. 최종 profile의 positive 통신 경로를 확인한 것이며 RDMA 성능 시험은 아니다.

이미지는 pynvml deprecation, TITAN CUDA 호환성 안내, 초기 DNS/IPv6 조회 경고를 출력했다. 실제 assertion/collective/종료는 성공했지만 이 조합을 모든 PyTorch 기능의 공식 운영 지원으로 일반화하지 않는다. 원시 로그는 로컬 증거에 그대로 보존했다.

## 정리·보존

10개 GPU Job/Pod와5개 rendezvous Service는 전체 종료·정산 뒤 agent가 정리했다.4개 GPU0 준비 Job도 별도 UID 조건으로 정리했다. namespace가 비어 있는 것을 확인한 후 bootstrap10개 자원을 생성 기록의 UID/run annotation/resourceVersion에 맞춰 삭제했다. namespace/ClusterRole/ClusterRoleBinding 부재, 실행 SA token의200→401, 로컬 cluster token 삭제를 확인했다. 두 GPU의 compute process는0이었다.

새 DB/API/worker/agent 프로세스는 중지했고 `.local/ddp-v016/postgres`의012 schema·journal·원시 증거는 보존했다. 이전4개 DB도 pg_ctl status로 중지 상태를 확인했으며 이번에 접속/업그레이드하지 않았다. 과거 CPU Unknown250m/256Mi와 원장 상태를 새 DDP 성공으로 덮어쓰지 않았다. 이미지 cache는 남겨 두었다.

## 남은 검증 경계

- 두 rank의 실제 동기화와 전체 반환은 이번 고정 profile에서 검증했다. 사용자 template·일반 dataset/model·elastic/FSDP·checkpoint/restore는 미구현이다.
- Pod 간 허용 통신은 실제 확인했지만 NetworkPolicy의 부정 data-plane 시험, node/API partition, 독립 deadline·물리 hard ceiling은 남아 있다.
- DDP용 독립 signed-group 복구는 미구현이다. 기존 single-node observer로 DDP 반환을 승인하는 API는 명시적으로 거부한다.
- Running은 할당 관측 상태다. SDK progress/report/ETA·준비 상태 API는 다음 기능이다.
- capability는 `ddp_job_adapter=experimental-two-node-ddp-tested`로 한정한다. 범용 multi_node_training·gpu_execution·serving·cluster_access·offline_deadline은false다.
