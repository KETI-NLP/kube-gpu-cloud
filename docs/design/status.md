# 다음 세션 인계 상태 — v0.36 명시 Pod 로그

2026-09-18. **R-07b4-b2-l 구현과 실제 CPU 로그 수용을 완료했다.** 기반 `19ac76b`, repo `/home/san/backup/gpu_platform/platform`, main. 이번 commit은 `git log -1`로 확인한다. 사용자의 연속 구현/검증 지시와 결제 없는 내부 Credit 설계를 유지한다.

## 재개 위치와 현재 경계

[진척](development-progress.md) → [Pod 로그 계약](pod-log-contract.md) → [native watch](native-watch-contract.md) → [gateway](kubernetes-gateway-contract.md) → [검증 기록](development-evidence.md)을 읽는다. 원본 README→09→08→07→06→05→10/A 프롬프트·11hash·268요구는 보존한다.

- 새 로그 접근은 신규 lease의 명시 profile·운영자 승인과 별도 log_provider의 검증/활성화를 요구한다. 기존 observer의 로그 권한은403이다. schema027은 기존 profile/version 변경을 금지한다.
- 전용 access-logger/restricted-log-v1은 reader/watcher와 ID·SA UID·token hash를 분리한다. pods get/list/log와 고정 namespace get만 허용하는23 SSAR/SSR 계약이다. 현재 reader 세션도 필요하다.
- 고정 CPU→cpu, GPU/DDP→gpu container; Pod UID/Job controller/containerID·restartCount0·Never를 읽기 전후/각 공개 직전 확인한다. 이름 기반 upstream 호출의 bytes는 확인 전 공개하지 않는다. 이름 재사용에 대한 Kubernetes 원자 UID precondition을 주장하지 않는다.
- 최대30초·tail100(최대1000)·64KiB frame/256KiB raw 및 wire·준비2.5초·검사0.75초·idle0.5초·send0.25초. follow/watch와 lease2/process8·sync4/queue0을 공유한다. API/CLI는 ASCII NDJSON이며 자동 재연결/보관을 하지 않는다.
- capability pod_logs는 구성 시 experimental-explicit-uid-json-v1, 미구성은false. broad cluster_access는false이며 운영 OIDC/HA·범용 학습/추론은 아직 미완료다.

## 이번 검증과 보존

명시 신규 workload/project-log-reader@1·불변 profile·schema027, 별도 access-logger/23권한 검증·활성화/회수, Pod UID/controller/containerID 재검사, bounded NDJSON API/Python client/CLI·감사 기록을 구현했다. observer403·타인404·명시 project 위임·같은 이름 새 UID404를 실제 클러스터에서 확인했다. 실행 중 로그를 받은 후 접근 회수로 연결이 0.086초에 종료됐다(개발 gate2초, 운영 SLO 아님).

최종 새 CPU 작업2개가 Finished/Succeeded/ReleaseVerified/Final로 정산됐고43,000μC 차감·357,000μC 잔액·hold/열린 interval0이다. 로그 열람 전후 회계가 같고 승인된 로그 요청 감사4건을 확인했다. 전용20자원·Job/Pod·scheduling-gated 교체 Pod 잔여0, 세 SA token401·토큰/키/성공 DB 삭제를 확인했다. 이번 전체4회 실제 시험은 CPU8개·교체 Pod1개/GPU0·클러스터 설치0이다. 각 시험의 Credit 잔액은 합산하지 않는다.

관련 회귀174개(345.79초), 기존 reader/watch/follow/gateway 호환174개(315.74초), 수정 후 로그47개(93.74초), 최종 TLS/형식19개(2.81초)를 통과했다. 실행 간 중복이 있으며 전체948개는 수집만 확인했다. ruff248파일·mypy171소스(CI 범위)·OpenAPI snapshot·6wheel/198 Python·SQL 소스 일치·기존40고정 파일을 검증했다. 기존 API 경로는 그대로이며 새5경로와 두 profile enum만 확장됐다. 원본11hash/268요구는 유지한다.

첫3회 실제 시험은 Kubernetes API의 Accept:text/plain serializer 협상406 때문에 로그를 읽지 못했다. 세 번째 진단으로406과 신원5회 조회0.103초를 분리 측정하고, 요청 Accept를 wildcard로 바꾸되 응답은 text/plain·identity encoding으로 엄격히 검사하도록 수정했다. 로컬 TLS fixture도 이406을 재현한다. 실패 시험들의 CPU2개씩은 각각43,000/44,000/43,000μC Final 정산됐고 자원/세 SA를 정리했다. `.local/logs36/postgres`, `.local/logs36b/postgres`, `.local/logs36c/postgres`는 중지·보존하며 기존15개와 합쳐18개 DB의 pg_ctl exit3을 확인했다. 이전 DB를 열거나 migrate하지 않았다.

[검증 JSON](../evidence/pod-logs-2026-09-18.json), `.local/logs-v036`, `.local/logs36d`, `.local/wheels-v036`를 따른다. 성공 DB는 삭제했다. 새 개발 변경을 검증하려고 기존18개 DB를 재사용하지 않는다. 최종 source/test/API276개 hash를 대조했다. 실행 직전 cluster UID/직접CA·workstation1 UID/Ready/schedulable·여유 자원·고정 image cache를 다시 확인했다. 아래 GPU/다른 node 상세는 과거 이력이며 이번에는 GPU 시험을 하지 않았다.

## 개발 호스트와 실행 클러스터 — GPU 상세는 v0.21 이력

개발 호스트 `san-Precision-5820-Tower`, Python3.12.10. 실행 cluster는 첨부 `/home/san/.codex/attachments/2f28e0cb-c19f-4be8-a57b-7e2cf3aeeb32/test_cluster.yaml`의 **local** context다. 사용자가 이 cluster를 지정했으므로 대상을 다시 묻지 않는다. 관리자 kubeconfig/token은 출력/Git저장/agent전달하지 않는다.

- kube-system UID `6ed4093c-ef08-4bab-947c-d60283ac91d1`, 직접 API `https://10.1.92.12:6443`, CA hash `9ec55674a2fd95cd13d891b6d19679e6f9dcc80c136076fbc8ab192297b44a86`.
- workstation1 UID `cc37d04e-4cc6-4613-b278-7b1f5ee6bea2`: AMD64/TITAN RTX24GiB/compute7.5/driver610.43.02.
- spark-6bd6 UID `3b7cf6ae-2634-45f6-9296-55f72f24035e`: ARM64/GB10/compute12.1/driver580.95.05. GB10 GPU 메모리 용량은 nvidia-smi N/A였으며 추정하지 않는다.
- 드라이버/기능 상세와 GPU 점유 없음은 v0.21 실측 기록이다. v0.22는 두 node UID/Ready 목록과 CPU 대상 workstation1의 UID/Ready/schedulable·image cache·CA를 확인했으며 GPU 점유를 다시 측정하지 않았다. 다음 GPU 시험 전에 점유/상태를 확인한다.
- v0.25 당시 세 노드 모두 Ready였다. 새 workstation2 UID `ac30ad63-82a6-4248-b35c-9f9a96446ba6`/AMD64는 목록만 확인했으며 GPU/저장소/네트워크 상세는 미확인이다. 실제 CPU 대상 workstation1의 UID/Ready/schedulable/image cache·CA는 다시 확인했다.
- v0.30 및 v0.31에서 세 node의 위 UID와 Ready=true를 다시 확인했다. 이번에는 GPU 점유·드라이버·이미지·스토리지 상태를 재측정하지 않았다. Rancher bootstrap CA와 직접 API CA를 구분해 확인했고 전용 SA로만 직접 읽었다.
- 고정 NGC25.09 rank별 digest는 증거/계약에 있다. 기존 image cache로 실행했으며 새 GPU0 warmup이나 이미지 설치는 없었다. PyTorch2.9.0a0+50eac811a6.nv25.09/CUDA13.0/NCCL2.27.7.
- Trainer/Kueue/JobSet 없음 및 Longhorn 존재는 이전 조사 결과다. v0.21에서 Longhorn CSI·rank별 RWO 저장소를 재조사하고 실제 mount/복원/프로세스 crash를 검증했다. RWX·RDMA·NetworkPolicy 부정 data-plane·node/API partition·독립 deadline은 미검증이다.

## 반드시 보존할 과거 상태

기존4 DB `.local/postgres`, `.local/cpu-live/postgres`, `.local/gpu-live-v015/postgres`, `.local/gpu-hold-v015/postgres`는011/중지다. `.local/ddp-v016/postgres`는012/중지, `.local/ddp-v017/postgres`는014/중지다. `.local/ddp-v018/postgres`는015/중지다. `.local/checkpoint-v019/postgres`는016/중지다. `.local/checkpoint-v020/postgres`는017/중지다. 새 `.local/checkpoint-v021/postgres`는018/중지다. v0.22에서 열 DB의 `pg_ctl status` exit3을 확인했다. v0.23/v0.24/v0.25/v0.26에서도 상태 조회로 모두 exit3을 재확인했으며 schema/내용을 읽기 위해 열지 않았다. schema 번호는 과거 기록이며 기존 DB를 다시 열어 확인한 값이 아니다.

과거 workload `be7a9e87-a61e-49ae-a622-d96917cd53a2`, attempt `4148fac1-7f80-4ace-90aa-ef34338e09a3`의 **Unknown250m/256Mi/open interval**, 조사 `8fe0e082-b569-405f-ab75-210c03e258e9`의 **Open/revision2**를 보존한다. 과거 확정 원장4행(alice CPU12,250,000 / bob7,750,000 millicore-ms /GPU0)도 그대로다. 새 checkpoint/복원 증거로 과거 CPU 종료 시각을 만들지 않는다.

v0.15의8 GPU Job/53,000GPU-ms·μC, v0.16의5 DDP group/10 Job/203,000GPU-ms·μC, v0.17의1 DDP group/2 Job/50,000GPU-ms·μC와 합성 SDK4건은 별도 역사다. v0.18의124,000GPU-ms/μC도 별도 이력이며 v0.21 잔액에 과거 잔액을 합치지 않는다.

v0.25의 `.local/inventory-v025/postgres`는schema020/중지 상태다. CPU workload `c65e523b-2a7e-45a2-a85f-ee7616166ae6`/attempt `f1748249-ee1c-4c4b-9857-fe574327b562`는 Finished/Cancelled/ReleaseVerified,12,000μC 정산/잔액188,000μC였다. 전용 namespace/SA는 철거했다. 이 DB까지 포함한11개 보존 DB를 v0.26에서도 열지 않고 pg_ctl exit3으로 확인했다. 이후 새 DB/schema021과 합산하거나 자동 업그레이드하지 않는다.

## 다음 연속 구현 묶음

1. **R-07b4-c GPU/DDP 로그 수용**: 기존 고정 GPU/DDP 실행 계약을 유지한 채 최신 두 노드/GPU/image 상태를 재확인한다. 새 전용 namespace/SA·임시 DB에서 단일 GPU 및2-rank DDP 로그의 runtime container mapping, rank별 기록 UID와 controller, 본인/타인/명시 project, 실행 중 회수, Credit/시간 불변을 한 여정으로 검증한다. 성공 기준: 허용된 각 rank에서 알려진 marker, 타인/옛 UID403/404, 회수2초 개발 gate, 최종 정산 또는 미확정 보존·전체 자원/SA 정리. 장애는 증거 없이 정상 종료/환급으로 바꾸지 않는다.
2. 이어서 **mandatory report/ETA 정책**을 설계와 현재 코드에 대조한다. 제출 시 보고 계약, 수신 지연/누락의 Healthy/Degraded 전이, ETA unknown과 stale 구분, 재시작·멱등성·권한/시간/Credit 불변의 검증 기준을 확정하고 구현한다. 정확도 미측정 ETA를 완료 예정 시각 보장으로 표시하지 않는다.
3. 운영 endpoint/CA·OIDC·HA/전역 연결 제한·외부 restore anchor·범용 학습/멀티노드 추론·자동 선점·partition/독립 deadline은 별도 gate다. 관리자 kubeconfig는 bootstrap 메모리에서만 사용하고 새 scope를 매번 만든다.

사용자는 구현→테스트→수정→후속 의존 작업을 묶어 진행하도록 요청했다. 불필요한 단계별 재확인을 반복하지 않는다. 전체 완료율을 시험 수로 환산하지 않는다.
