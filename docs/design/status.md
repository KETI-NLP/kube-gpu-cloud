# 다음 세션 인계 상태 — v0.31 사용자 세션·전용 인증·제한 조회

2026-09-18. **R-07b2-N3의 별도 cluster audience·사용자 세션 Provisioning/Active·단기 발급 및 제한 Job/Pod snapshot API/client/CLI를 구현했다.** 기반 `deb7506`, repo `/home/san/backup/gpu_platform/platform`, main. 이번 commit은 `git log -1`로 확인한다. 사용자 승인 범위 안에서 구현→시험→수정→후속 작업을 연속 진행한다. Credit은 결제 없는 내부 예산이다.

## 재개 위치와 경계

[진척](development-progress.md) → [세션 계약](cluster-session-contract.md) → [provider 계약](reader-provider-contract.md) → [실행 객체 계약](execution-objects-contract.md) → [probe 발급자](access-issuer-contract.md) → [lease 계약](access-lease-contract.md) → [접근 설계](cluster-access.md) → [개발 증거](development-evidence.md)를 읽는다. 원본 handoff README→09→08→07→06→05→10·A 프롬프트·11hash·268요구를 보존한다.

- `cluster_issuer`는 별도32byte 소유자 전용 키·issuer ID/epoch다. audience는 gpu-platform:cluster-reader:v1, prefix는gpc1이다. probe의 domain/ID/키/epoch와 분리하고 DB 과거 이력의 교차 재사용도 거절한다. 키 파일 변경/삭제 시 기존 프로세스도 차단한다. worker/openapi는 키를 읽지 않는다.
- schema026의 cluster_sessions는 lease별 Provisioning/Active/Failed 및 독립 revision이다. 현재 승인 lease revision/generation, provider id/epoch/revision/hash와 issuer binding을 고정한다. 소유자가 CAS/key/lease_revision으로 요청하면 Provisioning을 먼저 commit하고 DB lock 밖에서 실제 upstream 신원·19개 권한을 확인한다. 완료 전 현재 권한/구성/기한을 다시 확인한다.
- crash/완료 감사 실패는 Provisioning으로 남아 접근 불가다. 동일 key는 현재 상태만 반환하며 I/O를 반복하지 않는다. 새 key/현재 session revision으로 재시도한다. provider 재검증·issuer 회전·lease 갱신/회수는 이전 세션/token을 무효화하고 자동 부활시키지 않는다. 사용자별 provision은60초에5회다.
- cluster token은 현재 Active 소유자만 발급하며 최대60초, 세션/lease/provider 기한 이하다. lease당60초에10회다. 원문을 DB·감사·재시도 cache에 저장하지 않으며 Idempotency-Key 발급을 거절한다. token_hash는 불변 session event revision에 FK로 연결해 과거 binding을 보존한다.
- 발급자 관리: /api/v1/cluster-issuer GET/:activate. 세션 관리: /api/v1/cluster-access-leases/{id}/session GET 및 /session:provision. 발급: 같은 lease의 :cluster-credential. 기존 lease approval state는 유지하며 provisioning_state/credentials_available를 현재 세션으로 투영한다. 관리자 metadata 열람은 사용자 대리 발급/조회 권한이 아니다.
- GET /api/v1/cluster-reader/{lease_id}/attempts/{attempt_id}/{jobs|pods}는 cluster token만 받는다. 현재 승인/세대·immutable execution UID/owner/project·scope/controller를 검사하고 민감 필드를 제거한다. 매 upstream I/O 전후와 최종 응답 전에 재인가하며 회수 중 buffer를 버린다. query/Impersonate/다른 resource는 거절한다.
- CLI: cluster access cluster-issuer-show/cluster-issuer-activate, session-show/session-provision, read. read는 내부에서 짧은 token을 발급해 조회하고 token은 출력/파일 저장하지 않는다. Python client도 같은 흐름이다.
- **현재는 개발용 loopback JSON snapshot API다. Kubernetes 호환 discovery/kubectl·kubeconfig/exec·watch/log는 없다.** cluster_reader는 experimental-session-snapshot-v1, 광의 cluster_access는false다. opaque token은 직접 kube-apiserver credential이 아니다.
- 전환은 API/worker 중지→026 migration→새 server 순서다. 과거25 migrations·SDK·고정 학습/Job 프로그램을 보존했고 보존11DB는 열지 않는다. 기존 API paths는 유지하며 AccessLeaseView의 두 상태 필드만 넓혔다. 구 client가 이 필드를 Literal[false]/Unavailable로 고정했다면 함께 갱신한다. v0.29 agent→구 server 제한도 유지한다.
- DB+외부 설정/키 동시 rollback 자동 감지·외부 monotonic anchor·HA는 미구현이다. restore 시 새 외부 epoch와 이전 process 중지가 필요하다. 현재 신원·서명/DB trust domain은 개발용이며 OIDC/운영 발급 수용으로 계산하지 않는다.

## 이번 검증과 환경

전체762개가1304.76초에 통과했다(기존 Starlette/httpx/AnyIO 경고2개). 새 세션 검사45개와 schema025→026 조합1개를 추가했다. 관련 묶음은 중복 합산하지 않는다. ruff216파일/mypy156source/OpenAPI,6wheel/182source·SQL 일치,39고정파일/원본11hash/268요구 보존을 확인했다. 상세는 [개발 증거](development-evidence.md)와 [검증 JSON](../evidence/cluster-sessions-2026-09-18.json)을 따른다. 원시 로그는 `.local/cluster-access-v031`, wheel은 `.local/wheels-v031`다. 관련 회귀 중 worker 시험 설정의 cursor key가32자 미만인 사례를 수정했다. 제품 신원 설정 규칙을 완화하지 않았다.

실제 cluster의 독립 namespace 두 곳에서 전용 읽기 SA와 **임시 플랫폼 DB**를 결합했다. 실제 provider 검증/활성화→사용자 세션 활성화→token 발급→DB 재연결→lease 회수를 통과했다. 타 사용자 발급404, 미등록 attempt404, 회수된 cluster token403, 계정 삭제 후 SA token401을 확인했다. 각6개 자원을 UID 조건으로 삭제했으며 임시 DB·SA token 파일·잔여 객체는 없다. CPU/GPU Job·image 설치·새 영속 DB는0이다. 실제 실행 객체 snapshot·사용자 kubeconfig·Kubernetes 호환 gateway 시험은 아니며 로컬 HTTP/TLS/CLI 시험과 구분한다.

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

1. **R-07b3**: 검증된 cluster audience/세션 gate 뒤 Kubernetes 호환 제한 discovery·Job/Pod 조회 경로, 고정 gateway endpoint/TLS CA, credential 없는 kubeconfig와 CLI exec를 구현한다. 현재 JSON snapshot API를 kubectl 호환이라고 광고하지 않는다. long-lived token/관리자 credential을 파일에 넣지 않는다.
2. **R-07b4**: 실제 두 사용자/서로 다른 workload·명시 project 위임의 객체 격리, UID 교체·회수·만료·DB 단절·재시작·회수 SLO를 검증한다. watch/log는 별도 stream 인가/timeout/해제 규칙을 추가한다. 각 선행 gate를 만족한 묶음을 이어서 구현한다.
3. test cluster는 사용자가 지정했으므로 다시 묻지 않는다. 실제 작업 직전 UID/CA·필요 자원 상태를 확인한다. 이번 SA/namespace/임시 DB는 모두 철거했으므로 재실행은 새 scope·단기 token으로 한다. gateway endpoint/TLS CA·OIDC·운영 키/외부 restore anchor는 미확인이다. 첨부 관리자 credential을 runtime이나 사용자에게 복제하지 않는다.
4. 일반 학습/멀티노드 추론·선점·mandatory 보고·collector 보관/전용 신원·실제 partition/물리 fencing/독립 deadline·HA/부하는 별도 gate다. execution/session/credential history retention과 일반 rank 확장도 후속이다.

전체 완료율을 테스트 수로 환산하지 않는다. 이번 실제 upstream/중앙 세션 발급·회수와 로컬 객체 snapshot API 검증을 실제 kubectl/다중 사용자 객체 수용과 구분한다.
