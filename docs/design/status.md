# 다음 세션 인계 상태 — v0.30 TLS provider·검증·활성화

2026-09-18. **R-07b2-N1/N2의 고정 upstream TLS·전용 신원 검증·provider 활성화/회수·API/client/CLI·내부 제한 reader 결합을 구현했다.** 기반 `498db7c`, repo `/home/san/backup/gpu_platform/platform`, main. 이번 commit은 `git log -1`로 확인한다. 사용자 승인 범위 안에서 구현→시험→수정→후속 작업을 연속 진행한다. Credit은 결제 없는 내부 예산이다.

## 재개 위치와 경계

[진척](development-progress.md) → [provider 계약](reader-provider-contract.md) → [실행 객체 계약](execution-objects-contract.md) → [발급자 계약](access-issuer-contract.md) → [lease 계약](access-lease-contract.md) → [접근 설계](cluster-access.md) → [개발 증거](development-evidence.md)를 읽는다. 원본 handoff README→09→08→07→06→05→10·A 프롬프트·11hash·268요구를 보존한다.

- `KubernetesObjectProvider`는 고정 숫자 IP HTTPS origin·명시 CA·SA UID·cluster/namespace/source/agent pin으로만 연결한다. token은 소유자 전용 일반 파일에 두며 환경 proxy/CA/kubeconfig를 사용하지 않는다. GET 네 경로와 정해진 신원/권한 review POST만 허용하고 redirect·압축·비JSON·2MiB 초과·요청5초/검증30초 초과를 거절한다.
- 신원/namespace UID와19개 대표 권한 조합을 확인한다. 이는 모든 RBAC 조합의 완전 증명은 아니다. schema025는 현재 provider 상태, append-only epoch/event다. 검증 시작의 Checking을 먼저 commit해 이전 Active를 닫고 I/O 후 현재 권한·구성·revision을 다시 확인한다. Verified 뒤 별도 관리자 명령으로 Active가 된다. 증거는 Checking 시작 DB 시각부터300초다.
- crash/감사 실패는 Checking으로 남아 차단한다. 동일 key 재전송은 현재 상태만 반환하며 검증을 반복하지 않는다. 새 key/현재 revision으로 다시 검증한다. epoch는 같은 id 아래에서 회전하며 과거/Revoked epoch 재사용과 같은 epoch의 token/config 변경을 거절한다. token 파일이 없어도 revoke 가능하다.
- `gpuctl cluster access provider-show|provider-verify|provider-activate|provider-revoke`와 관리 API/client를 지원한다. verify의 Failed도 저장된 결과200이므로 state/active를 확인한다. 비밀 경로·원문 token은 API/DB에 포함하지 않는다. API만 provider 파일을 읽고 worker/openapi는 읽지 않는다.
- 내부 `read_with_provider`는 기존 Approved lease owner/project 인가와 provider Active/current pin/revision을 매 I/O 전후 확인한다. UID/controller·민감 필드 투영은 기존 RestrictedObjectReader를 사용한다. 조회 중 회수·재검증 시 응답을 폐기하며 quota/Credit/inventory를 수정하지 않는다.
- **공개 gateway·cluster audience·lease Provisioning/Active·kubeconfig/exec는 아직 없다.** provider Active와 사용자 lease Active는 다른 상태다. 기존 probe audience·cluster_access=false·lease provisioning Unavailable를 유지한다. 제품 로그인으로 내부 helper를 호출하는 시험을 실제 Kubernetes 사용자 발급 완료로 계산하지 않는다.
- 전환은 API/worker 중지→025 migration→새 server 순서다. 과거24 migrations·SDK·고정 학습/Job 프로그램과 기존 API/schema를 보존했다. v0.29의 새 agent→구 server 호환 제한도 유지한다. 보존11DB는 열거나 migrate하지 않는다.
- DB+외부 설정/키 동시 rollback 자동 감지·외부 monotonic anchor·HA는 미구현이다. restore 시 새 외부 epoch와 이전 process 중지가 필요하다.

## 이번 검증과 환경

최종 관련68개가58.58초, 전체716개가1164.19초에 통과했다(기존 Starlette/httpx/AnyIO 경고2개). 새 provider 검사64개와 schema024→025 조합1개를 추가했다. 겹치는 시험은 합산하지 않는다. ruff208파일/mypy150source/OpenAPI,6wheel/175source·SQL 일치,38고정파일/원본11hash/268요구 보존을 확인했다. 실제 loopback TLS/API/client/CLI 재시작/회수와 schema024 실행 UID/command/observation·회계 보존을 확인했다. 상세는 [개발 증거](development-evidence.md)와 [검증 JSON](../evidence/reader-provider-2026-09-18.json)을 따른다. 원시 로그는 `.local/reader-provider-v030`, wheel은 `.local/wheels-v030`다.

실제 cluster 여정은 독립 namespace 두 곳의 전용 읽기 SA 검증이다. 각6개 자원 생성/UID 삭제, 신원·19개 권한 검사·빈 Pod/Job 목록·실제 Secret/ConfigMap403·삭제 후 token401·잔여 객체0을 확인했다. 최종 소스로 두 번째 여정을 다시 통과했다. 실제 CPU/GPU Job·이미지 설치·새 플랫폼 영속 DB는0이다. 실제 cluster와 중앙 DB의 provider 활성화 결합은 후속이다. 로컬 검증은 임시 PostgreSQL·TLS fixture를 사용한다.

## 개발 호스트와 실행 클러스터 — GPU 상세는 v0.21 이력

개발 호스트 `san-Precision-5820-Tower`, Python3.12.10. 실행 cluster는 첨부 `/home/san/.codex/attachments/2f28e0cb-c19f-4be8-a57b-7e2cf3aeeb32/test_cluster.yaml`의 **local** context다. 사용자가 이 cluster를 지정했으므로 대상을 다시 묻지 않는다. 관리자 kubeconfig/token은 출력/Git저장/agent전달하지 않는다.

- kube-system UID `6ed4093c-ef08-4bab-947c-d60283ac91d1`, 직접 API `https://10.1.92.12:6443`, CA hash `9ec55674a2fd95cd13d891b6d19679e6f9dcc80c136076fbc8ab192297b44a86`.
- workstation1 UID `cc37d04e-4cc6-4613-b278-7b1f5ee6bea2`: AMD64/TITAN RTX24GiB/compute7.5/driver610.43.02.
- spark-6bd6 UID `3b7cf6ae-2634-45f6-9296-55f72f24035e`: ARM64/GB10/compute12.1/driver580.95.05. GB10 GPU 메모리 용량은 nvidia-smi N/A였으며 추정하지 않는다.
- 드라이버/기능 상세와 GPU 점유 없음은 v0.21 실측 기록이다. v0.22는 두 node UID/Ready 목록과 CPU 대상 workstation1의 UID/Ready/schedulable·image cache·CA를 확인했으며 GPU 점유를 다시 측정하지 않았다. 다음 GPU 시험 전에 점유/상태를 확인한다.
- v0.25 당시 세 노드 모두 Ready였다. 새 workstation2 UID `ac30ad63-82a6-4248-b35c-9f9a96446ba6`/AMD64는 목록만 확인했으며 GPU/저장소/네트워크 상세는 미확인이다. 실제 CPU 대상 workstation1의 UID/Ready/schedulable/image cache·CA는 다시 확인했다.
- v0.30에서 세 node의 위 UID와 Ready=true를 다시 확인했다. 이번에는 GPU 점유·드라이버·이미지·스토리지 상태를 재측정하지 않았다. Rancher bootstrap CA와 직접 API CA를 구분해 확인했고 전용 SA로만 직접 읽었다.
- 고정 NGC25.09 rank별 digest는 증거/계약에 있다. 기존 image cache로 실행했으며 새 GPU0 warmup이나 이미지 설치는 없었다. PyTorch2.9.0a0+50eac811a6.nv25.09/CUDA13.0/NCCL2.27.7.
- Trainer/Kueue/JobSet 없음 및 Longhorn 존재는 이전 조사 결과다. v0.21에서 Longhorn CSI·rank별 RWO 저장소를 재조사하고 실제 mount/복원/프로세스 crash를 검증했다. RWX·RDMA·NetworkPolicy 부정 data-plane·node/API partition·독립 deadline은 미검증이다.

## 반드시 보존할 과거 상태

기존4 DB `.local/postgres`, `.local/cpu-live/postgres`, `.local/gpu-live-v015/postgres`, `.local/gpu-hold-v015/postgres`는011/중지다. `.local/ddp-v016/postgres`는012/중지, `.local/ddp-v017/postgres`는014/중지다. `.local/ddp-v018/postgres`는015/중지다. `.local/checkpoint-v019/postgres`는016/중지다. `.local/checkpoint-v020/postgres`는017/중지다. 새 `.local/checkpoint-v021/postgres`는018/중지다. v0.22에서 열 DB의 `pg_ctl status` exit3을 확인했다. v0.23/v0.24/v0.25/v0.26에서도 상태 조회로 모두 exit3을 재확인했으며 schema/내용을 읽기 위해 열지 않았다. schema 번호는 과거 기록이며 기존 DB를 다시 열어 확인한 값이 아니다.

과거 workload `be7a9e87-a61e-49ae-a622-d96917cd53a2`, attempt `4148fac1-7f80-4ace-90aa-ef34338e09a3`의 **Unknown250m/256Mi/open interval**, 조사 `8fe0e082-b569-405f-ab75-210c03e258e9`의 **Open/revision2**를 보존한다. 과거 확정 원장4행(alice CPU12,250,000 / bob7,750,000 millicore-ms /GPU0)도 그대로다. 새 checkpoint/복원 증거로 과거 CPU 종료 시각을 만들지 않는다.

v0.15의8 GPU Job/53,000GPU-ms·μC, v0.16의5 DDP group/10 Job/203,000GPU-ms·μC, v0.17의1 DDP group/2 Job/50,000GPU-ms·μC와 합성 SDK4건은 별도 역사다. v0.18의124,000GPU-ms/μC도 별도 이력이며 v0.21 잔액에 과거 잔액을 합치지 않는다.

v0.25의 `.local/inventory-v025/postgres`는schema020/중지 상태다. CPU workload `c65e523b-2a7e-45a2-a85f-ee7616166ae6`/attempt `f1748249-ee1c-4c4b-9857-fe574327b562`는 Finished/Cancelled/ReleaseVerified,12,000μC 정산/잔액188,000μC였다. 전용 namespace/SA는 철거했다. 이 DB까지 포함한11개 보존 DB를 v0.26에서도 열지 않고 pg_ctl exit3으로 확인했다. 이후 새 DB/schema021과 합산하거나 자동 업그레이드하지 않는다.

## 다음 연속 구현 묶음

1. **R-07b2-N3**: 별도 cluster audience/발급 세대와 lease Provisioning/Active를 provider proof/epoch·현재 권한에 결합한다. Approved만으로 발급하지 않으며 probe/agent/SDK token을 거절한다. 검증 갱신·회수·만료·DB 장애·재시작·키/epoch 회전의 부정 조합을 검사한다.
2. **R-07b3**: 위 gate 뒤 제한 gateway route와 credential 없는 kubeconfig/CLI exec를 연결한다. 현재 private helper를 제품 로그인만으로 공개하지 않는다. 이어 b4 실제 두 사용자 격리·회수 SLO와 watch/log를 구현·검증한다. 각 티켓 기준은 [provider 계약](reader-provider-contract.md)에 있다.
3. test cluster는 사용자가 지정했으므로 다시 묻지 않는다. 실제 작업 직전 UID/CA·필요 자원 상태를 재확인한다. 이번 전용 SA·namespace는 모두 철거했으므로 재실행은 새 scope·단기 token으로 한다. gateway endpoint/TLS CA·OIDC·운영 키/외부 restore anchor는 미확인이다. 첨부 관리자 credential을 사용자/서비스에 복제하지 않는다.
4. 일반 학습/멀티노드 추론·선점·mandatory 보고·collector 보관/전용 신원·실제 partition/물리 fencing/독립 deadline·HA/부하는 별도 gate다. 실행 객체 history retention과 일반 rank 확장도 후속이다.

전체 완료율을 테스트 수로 환산하지 않는다. 이번 실제 upstream 신원·권한 검증과 로컬 중앙 활성화 검증을 실제 다중 사용자 gateway/발급 수용과 구분한다.
