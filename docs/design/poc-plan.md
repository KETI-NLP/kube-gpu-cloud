# 실제 멀티노드 학습·추론 PoC 계획

2026-09-16 / **미실행**. 이번 문서 작업에는 설치·CPU/GPU 작업 실행이 포함되지 않는다. T-10 및 M0-V/M2/M4가 아래 검증을 수행한다.

## 필요한 환경과 실행 전 gate

운영 담당이 제품 실행 cluster/context·격리 시험 namespace·허용 API/CRD 설치 변경·cleanup 담당을 지정한다. 사용자가 첨부한 test_cluster.yaml의 local context를 테스트 대상으로 지정했다. 처음 조회한 다른 KUBECONFIG의 Services/Jobs quota·RBAC 제한은 이 대상에 적용하지 않는다. 첨부의 default namespace를 시험 namespace로 자동 사용하지 않으며 별도 시험 scope가 필요하다. 지정 서버 1.35와 local kubectl 1.35는 같은 minor다.

최신 조회(2026-09-16T13:10:52Z) 기준 테스트 대상은 Ready GPU 노드 2대(arm64 GB10, amd64 TITAN RTX), cordoned/GPU 미광고 노드 1대다. 두 GPU 노드 확보는 API상 확인됐으며 현재 점유/예약 여유와 arm64/amd64·GPU별 이미지/CUDA/NCCL 호환이 POC-02/12의 선행이다. Kueue/Trainer/JobSet CRD 미등록이므로 후속 설치 변경 목록을 별도로 작성해야 한다. 기존 GPU Operator/Canal/Longhorn은 자동 교체하지 않는다.

최소 학습 하드웨어 제안은 **물리적으로 다른 GPU 노드 2대 × 각 1 GPU**(합계 2 GPU), 각 노드 CPU/RAM은 선택 모델·runtime requirements에 맞춘 값이다. 모델/GPU/VRAM 수치가 미확인이라 CPU/RAM/시간을 임의 확정하지 않는다. 총 GPU-hour 상한, wall-clock 상한, checkpoint 유예/cleanup 허용 지연, storage 용량·IOPS, concurrent test 수, 실패 중단 기준을 실행 전에 문서에 채운다. 모델은 작은 합성 데이터 기반 PyTorch DDP를 우선하고 외부 개인정보 데이터는 필요 없다.

버전·이미지 digest: Kubernetes/kubelet/CRI, GPU model/driver/CUDA/NCCL/device plugin, Kueue/Trainer/JobSet, PyTorch/SDK, CNI/CSI, registry/storage를 기록한다. Ethernet도 검증 대상이며 IB/RoCE 필요를 추정하지 않는다. 허용 통신·DNS/rendezvous·node topology·shared/객체 저장소의 완료 semantics를 확인한다. node UID로 서로 다른 노드임을 증명한다.

성능 기준은 실행 전 `target_profile`에 API p95/state lag·prepare timeout·collective timeout·cleanup overrun·loss/parameter tolerance·serving SLO·RPO/RTO를 채운다. 빈 값이 있으면 관련 성능/출시 합격을 선언하지 않는다. 회계 기대치는 자원×관측 interval로 독립 계산한다.

## 실행 순서와 합격 증거

| ID | 시험 | 기대 결과·증거 | 연결 |
|---|---|---|---|
| POC-01 | 버전/권한/데이터/격리 preflight | 지원 조합과 허용량 기록, 잘못된 pool/secret/queue 직접 경로 거절 | AT-01·21 |
| POC-02 | 1 GPU 기준 + 실제 2노드 DDP | distinct node UID, world_size=2, rank 0/1 GPU 사용, collective 예상 값 일치, 고정 step 학습 완료, finite loss/파라미터 및 rank별 로그 | AT-03 |
| POC-03 | 한 rank 준비 지연/이미지 실패 | 학습 barrier 미통과, bounded timeout, 전체 정리 후 재대기/실패; 부분 사용량 기록 | AT-04 |
| POC-04 | 실행 중 한 rank 종료 | 실패 분류, 정상 peer 방치 없음, old attempt 반환 후 새 attempt만 허용 | AT-04·12 |
| POC-05 | checkpoint/협조 회수/재개 | 모든 shard/optimizer/RNG/step manifest, 부분 저장본 거절, 정상본 다음 step 재개, workload 누적시간 유지 | AT-05·06 |
| POC-06 | 최대시간·취소·start 역순 | deadline 내 stop 시도, 유한 cleanup, latest Cancel 보존, 자동 부활 없음, 실제 반환 증거 | AT-08·17 |
| POC-07 | 두 팀 concurrent quota 경쟁 | 모든 계층 cap 초과 0, 대여/보호/반환 사유 일치, 잘게 나눈 작업도 동일 상위 한도 | AT-02·RV-11 |
| POC-08 | API/worker/agent 재시작·중앙 단절 | 중복 실행/원장 차감 0, 로컬 제한 유지, Unknown 동안 quota 반환 없음, 재연결 reconcile | AT-16·17 |
| POC-09 | 보고 누락/역순·collector 전체 장애 | 다른 attempt 거절, heartbeat/progress 분리, ETA unknown 사유, 전체 오종료 없음 | AT-07·51 기본 |
| POC-10 | 노드 불통·강제 Pod 삭제 | API 삭제를 실제 반환으로 오판하지 않음, quarantine 및 새 attempt 차단, fencing 증거 후 해제 | AT-12·54 기본 |
| POC-11 | 기본 추론 + 경쟁 학습 | 인증 endpoint, 모델 digest/readiness, 보호 최소 용량, 사전 합의 p95/p99/오류율 목표, drain 후 반환 | AT-10 |
| POC-12 | 분산 추론 replica group | 실제 2+ 노드에 한 모델 분산, 모든 worker 전 준비 미등록, partial failure/streaming 실패/전체 정리, 재준비 증거 | AT-45, 초기 필수 여부 미정 |

같은 노드의 Pod 2개, CPU collective, 모의 backend로 POC-02/12를 통과 처리하지 않는다. NCCL 성공만으로 checkpoint·정책·추론 지원을 완료 처리하지 않는다. DDP의 결과 수치 비교 허용 오차/seed/global batch를 명시하며 bitwise 재현을 자동 약속하지 않는다.

## 중단·정리

허용 GPU-hour/wall-clock 초과 예상, 승인 밖 node/데이터 접근, 타 팀 영향, 반복 오류 또는 통신/저장소 임계값 위반 시 신규 케이스 중단→시험 group stop→실제 반환 확인→운영자 통지 순이다. 이 통지/장애 주입은 후속 시험 범위로 사전에 지정하며 이번 세션에서 발송하지 않았다.

시험별 namespace/UID 목록·artifacts·allocation interval을 보존하고 소유한 시험 자원만 정리한다. 기존 Service/Job/driver/network 설정을 임의 변경하지 않는다. quota·device claim·프로세스 종료 확인 실패는 미완료/quarantine으로 남긴다. 증거 양식은 [compatibility](compatibility.md), 결과 저장 예정 경로는 `docs/evidence/<run-id>/`(현재 미생성)다.

## workstation1 전원 복구 후 재확인 — 2026-09-16T13:10:52.513855+00:00

workstation1이 Ready=True/GPU allocatable=1로 복구되어 spark-6bd6과 함께 두 Ready GPU 노드가 확인됐다. 위 선행 조건 중 두 번째 Ready GPU 노드 확보는 API 관측상 충족했다. allocatable은 미사용 GPU 수를 뜻하지 않으므로 시험 직전 점유·예약을 확인해야 한다. 혼합 아키텍처·GPU/runtime 호환, namespace·사용 예산·설치 범위와 실제 PoC는 아직 미완료다.

## v0.2 시험 순서/용량 보완

[지정 cluster 상세](test-cluster-development.md)의 단일 model pool과 mixed view는 같은 물리 GPU를 공유한다. 별도 합산 quota를 부여하지 않는다. CPU→각 단일 GPU→혼합 2노드 순으로 실제 이미지/통신을 검증한다. 학습 2GPU gang와 GPU serving 최소 용량은 현재 2GPU에서 동시에 검증할 수 없으므로 POC-11은 1GPU serving+1GPU 학습 경쟁으로 구분한다. 2노드 학습과 POC-12 분산 serving은 별도 실행 창이다. 실행시간/총 GPU-hour 후보는 [검토서](design-review.md)에 있으며 아직 적용·실행 범위 확정값이 아니다.
