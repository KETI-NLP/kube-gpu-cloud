# 다음 세션 인계 상태 — v0.29 실행 객체 신원·제한 조회 구성요소

2026-09-18. **R-07b2의 불변 UID 증거·owner/project 인가·API/client/CLI와 내부 제한 조회 구성요소를 구현했다.** 기반 `658cbd3`, repo `/home/san/backup/gpu_platform/platform`, main. 이번 commit은 `git log -1`로 확인한다. 사용자 승인 범위 안에서 구현→시험→수정→후속 작업을 연속 진행한다. Credit은 결제 없는 내부 예산이다.

## 재개 위치와 경계

[진척](development-progress.md) → [실행 객체 계약](execution-objects-contract.md) → [발급자 계약](access-issuer-contract.md) → [lease 계약](access-lease-contract.md) → [광의 접근 설계](cluster-access.md) → [개발 증거](development-evidence.md)를 읽는다. 원본 handoff README→09→08→07→06→05→10·A 프롬프트·11hash·268요구를 보존한다.

- schema024 execution_objects는 attempt/agent/source/cluster/namespace UID/rank/Job·Pod UID/최초 observation seq의 append-only 기록이다. 중앙 불변 명령에서 attempt/workload를 얻으며 owner는 workload.submitter_id다. 동일 rank Job 교체·UID/rank/attempt 충돌·namespace 불일치·Job 없는 Pod는 관측/ACK와 함께 rollback한다.
- CPU/GPU journal은 optional result.execution을 추가했고 DDP는 기존 group/ranks를 재사용한다. 과거 label/이름/operator context link로 backfill하지 않는다. 새로 받은/재전송된 UID 증거부터 저장하며 연속 ACK 이하만 노출한다. 증거는 신뢰된 agent의 기록이고 현재 살아 있는 객체 또는 독립 물리 attestation을 의미하지 않는다.
- GET /api/v1/cluster-access-leases/{lease_id}/attempts/{attempt_id}/objects, client.access_objects, gpuctl cluster access objects를 추가했다. 제품 로그인·현재 Approved lease owner만 호출하며 관리자 대리 사용은 거절한다. workload-observer는 본인 작업, 명시 승인된 project-observer는 project 범위다. DB 현재 권한 gate와 조회 직전/직후 기한을 검사한다. query/Impersonate는 금지하며 처리된 오류 포함 no-store다.
- 응답은 UID·rank·명령 hash/seq 등 증거 metadata이며 live_observation=false다. Unavailable/빈 목록은 미확인이지 자원 반환 증거가 아니다. 전체 snapshot이258개를 넘으면 오류로 거절한다. quota/Credit/Unknown/회계/inventory를 수정하지 않는다.
- RestrictedObjectReader는 **내부 미공개 구성요소**다. 고정 scope+get(path) upstream port로 Job/Pod만 읽고 UID/controller·scope를 검사하여 상태/최소 metadata만 반환한다. namespace UID 재검사와 I/O 후 현재 권한 재검사로 회수 중 buffer를 폐기한다. 임의 URL/selector/headers/cursor·raw fallback이 없다. 1000객체/continue 초과는 오류다. 실제 network transport·전용 SA/TLS/RBAC·provider 활성화·stream은 아직 없다.
- v0.28 issuer/probe audience는 그대로 전용 probe다. 새 객체 API는 probe token을 사용하는 cluster API가 아니다. cluster_access=false, provisioning_state=Unavailable를 유지한다. 실제 kubeconfig/ExecCredential·cluster audience·Provisioning/Active gate는 후속이다.
- 전환은 API/worker 중지→024 migration→새 server→새 agent 순서다. 구 CPU agent는 새 server에서 실행 가능하나 UID evidence가 없을 수 있다. 새 agent→구 server는 extra field 거절 때문에 지원하지 않는다. 과거23 migrations·SDK·고정 학습/Job 프로그램을 보존하며11개 과거 DB는 열지 않는다.
- 이전 issuer restore 제약도 유지한다. 새 외부 epoch·구 process 중지가 필요하고 DB+설정/키 동시 rollback 자동 감지와 외부 monotonic anchor/HA는 미구현이다.

## 이번 검증과 환경

최종 관련120개가238.79초, 전체651개가1076.07초에 통과했다(기존 Starlette/httpx/AnyIO 경고2개). 새 객체 검사35개와 schema023→024 조합1개를 추가했다. 겹치는 시험을 합산하지 않는다. ruff199파일/mypy144source/OpenAPI,6wheel/168source·SQL 일치,37고정파일/원본11hash/268요구 보존을 확인했다. loopback API/CLI 재시작·회수와 GPU/DDP 예약·Credit 불변을 확인했다. 상세는 [개발 증거](development-evidence.md)와 [검증 JSON](../evidence/execution-objects-2026-09-18.json)을 따른다. 원시 로그는 `.local/execution-objects-v029`, wheel은 `.local/wheels-v029`다.

개발 호스트 san-Precision-5820-Tower/Python3.12.10을 확인했다. 이번 원격 cluster 호출·실제 CPU/GPU Job·설치·새 영속 DB는0이다. 최신 실제 cluster 여정은 v0.25다. 보존11DB는 pg_ctl status exit3으로 확인했으며 열거나 migrate하지 않았다.

## 개발 호스트와 실행 클러스터 — GPU 상세는 v0.21 이력

개발 호스트 `san-Precision-5820-Tower`, Python3.12.10. 실행 cluster는 첨부 `/home/san/.codex/attachments/2f28e0cb-c19f-4be8-a57b-7e2cf3aeeb32/test_cluster.yaml`의 **local** context다. 사용자가 이 cluster를 지정했으므로 대상을 다시 묻지 않는다. 관리자 kubeconfig/token은 출력/Git저장/agent전달하지 않는다.

- kube-system UID `6ed4093c-ef08-4bab-947c-d60283ac91d1`, 직접 API `https://10.1.92.12:6443`, CA hash `9ec55674a2fd95cd13d891b6d19679e6f9dcc80c136076fbc8ab192297b44a86`.
- workstation1 UID `cc37d04e-4cc6-4613-b278-7b1f5ee6bea2`: AMD64/TITAN RTX24GiB/compute7.5/driver610.43.02.
- spark-6bd6 UID `3b7cf6ae-2634-45f6-9296-55f72f24035e`: ARM64/GB10/compute12.1/driver580.95.05. GB10 GPU 메모리 용량은 nvidia-smi N/A였으며 추정하지 않는다.
- 드라이버/기능 상세와 GPU 점유 없음은 v0.21 실측 기록이다. v0.22는 두 node UID/Ready 목록과 CPU 대상 workstation1의 UID/Ready/schedulable·image cache·CA를 확인했으며 GPU 점유를 다시 측정하지 않았다. 다음 GPU 시험 전에 점유/상태를 확인한다.
- v0.25 현재 세 노드 모두 Ready다. 새 workstation2 UID `ac30ad63-82a6-4248-b35c-9f9a96446ba6`/AMD64는 목록만 확인했으며 GPU/저장소/네트워크 상세는 미확인이다. 실제 CPU 대상 workstation1의 UID/Ready/schedulable/image cache·CA는 다시 확인했다.
- 고정 NGC25.09 rank별 digest는 증거/계약에 있다. 기존 image cache로 실행했으며 새 GPU0 warmup이나 이미지 설치는 없었다. PyTorch2.9.0a0+50eac811a6.nv25.09/CUDA13.0/NCCL2.27.7.
- Trainer/Kueue/JobSet 없음 및 Longhorn 존재는 이전 조사 결과다. v0.21에서 Longhorn CSI·rank별 RWO 저장소를 재조사하고 실제 mount/복원/프로세스 crash를 검증했다. RWX·RDMA·NetworkPolicy 부정 data-plane·node/API partition·독립 deadline은 미검증이다.

## 반드시 보존할 과거 상태

기존4 DB `.local/postgres`, `.local/cpu-live/postgres`, `.local/gpu-live-v015/postgres`, `.local/gpu-hold-v015/postgres`는011/중지다. `.local/ddp-v016/postgres`는012/중지, `.local/ddp-v017/postgres`는014/중지다. `.local/ddp-v018/postgres`는015/중지다. `.local/checkpoint-v019/postgres`는016/중지다. `.local/checkpoint-v020/postgres`는017/중지다. 새 `.local/checkpoint-v021/postgres`는018/중지다. v0.22에서 열 DB의 `pg_ctl status` exit3을 확인했다. v0.23/v0.24/v0.25/v0.26에서도 상태 조회로 모두 exit3을 재확인했으며 schema/내용을 읽기 위해 열지 않았다. schema 번호는 과거 기록이며 기존 DB를 다시 열어 확인한 값이 아니다.

과거 workload `be7a9e87-a61e-49ae-a622-d96917cd53a2`, attempt `4148fac1-7f80-4ace-90aa-ef34338e09a3`의 **Unknown250m/256Mi/open interval**, 조사 `8fe0e082-b569-405f-ab75-210c03e258e9`의 **Open/revision2**를 보존한다. 과거 확정 원장4행(alice CPU12,250,000 / bob7,750,000 millicore-ms /GPU0)도 그대로다. 새 checkpoint/복원 증거로 과거 CPU 종료 시각을 만들지 않는다.

v0.15의8 GPU Job/53,000GPU-ms·μC, v0.16의5 DDP group/10 Job/203,000GPU-ms·μC, v0.17의1 DDP group/2 Job/50,000GPU-ms·μC와 합성 SDK4건은 별도 역사다. v0.18의124,000GPU-ms/μC도 별도 이력이며 v0.21 잔액에 과거 잔액을 합치지 않는다.

v0.25의 `.local/inventory-v025/postgres`는schema020/중지 상태다. CPU workload `c65e523b-2a7e-45a2-a85f-ee7616166ae6`/attempt `f1748249-ee1c-4c4b-9857-fe574327b562`는 Finished/Cancelled/ReleaseVerified,12,000μC 정산/잔액188,000μC였다. 전용 namespace/SA는 철거했다. 이 DB까지 포함한11개 보존 DB를 v0.26에서도 열지 않고 pg_ctl exit3으로 확인했다. 이후 새 DB/schema021과 합산하거나 자동 업그레이드하지 않는다.

## 다음 연속 구현 묶음

1. **R-07b2 network/provider 잔여 부분**: 고정 endpoint/CA·전용 최소권한 신원으로 ObjectUpstream port를 구현한다. timeout/response byte/content-type/redirect 제한, 실제 cluster·namespace·신원·RBAC 검증 증거와 provider 활성 상태가 필요하다. 현재 internal reader를 검증 없이 public gateway로 등록하지 않는다.
2. 별도 cluster audience와 Provisioning/Active gate를 추가한다. probe audience를 실제 cluster 접근에 재사용하지 않는다. 신원·대상·권한 변경/회수 시 폐기와 재시작/epoch/DB 장애 검증을 완료하고 R-07b3 제한 kubeconfig/CLI exec, b4 실제 두 사용자 격리·회수 수용 및 watch/log를 연결한다.
3. test cluster는 사용자가 지정했으므로 다시 묻지 않는다. 실제 작업 직전 UID/CA·현재 자원 상태를 재확인한다. gateway endpoint/TLS CA·OIDC/provider·운영 키/외부 restore anchor·전용 upstream 신원은 미확인이다. 첨부 관리자 kubeconfig를 사용자/서비스에 복제하지 않는다.
4. 일반 학습/멀티노드 추론·선점·mandatory 보고·collector 보관/전용 신원·실제 partition/물리 fencing/독립 deadline·HA/부하는 별도 gate다. 실행 객체 history retention과 일반 rank 확장도 후속이다.

전체 완료율을 테스트 수로 환산하지 않는다. 중앙 UID 증거 조회와 내부 모의 adapter 검증은 실제 Kubernetes 사용자 접근/발급 수용 완료가 아니다.
