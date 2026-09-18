# 다음 세션 인계 상태 — v0.28 개발용 단기 발급자·권한 gate

2026-09-18. **R-07b1의 local issuer·현재 권한 gate·키/epoch 회전·API/client/CLI probe를 구현했다.** 기반 `7f234d9`, repo `/home/san/backup/gpu_platform/platform`, main. 이번 commit은 `git log -1`로 확인한다. 승인 범위 안에서 구현→시험→수정→의존 후속 작업을 연속 진행한다. Credit은 결제 없는 내부 예산이다.

## 재개 위치와 경계

[진척](development-progress.md) → [발급자 계약](access-issuer-contract.md) → [lease 계약](access-lease-contract.md) → [광의 접근 설계](cluster-access.md) → [개발 증거](development-evidence.md)를 읽는다. 원본 handoff README→09→08→07→06→05→10·A 프롬프트·11hash·268요구를 보존한다.

- schema023은 tenant/issuer의 현재 binding, append-only epoch 사용 이력, token_hash만 담은 append-only 발급 기록이다. 기존 schema001~022·SDK·고정 학습 프로그램은 바꾸지 않았다.
- opt-in config access_issuer={issuer_id,epoch,key_file}를 API만 읽는다. worker/openapi 명령은 키를 읽지 않는다. 소유자 전용 일반 파일의32bytes·symlink 금지를 검사한다. 키는 DB/설정 JSON/Git에 넣지 않는다. HMAC-SHA256/domain·issuer/epoch/audience/key_id/nonce를 고정한 local opaque token이며 JWT/Kubernetes credential이 아니다.
- 현재 local admin이 issuer-show/issuer-activate로 If-Match/Idempotency-Key·reason을 적용해야 발급이 열린다. 새 key/epoch 설정과 DB가 다르면503이다. 키 회전은 같은 issuer_id와 새 epoch를 사용하고 과거 epoch 재활성화는409다. 다른 issuer_id 등록은 기존 발급자 폐기가 아니다. 이전 프로세스는 DB의 새 binding과 불일치하므로 차단된다.
- credential은 현재 Approved lease owner만 발급하며 admin 대리 발급은 금지한다. DB 시간 최대60초·lease 잔여 시간 중 이른 기한, lease별60초/10건 상한이다. 발급 endpoint는 Idempotency-Key를 거절하고 새 token을 만든다. 원문 token은 응답 외 DB/감사/cache에 저장하지 않는다.
- authorize port는 public lease GET과 독립적인 SQL gate다. MAC+등록 hash·시간·발급 세대·lease revision/generation·현재 principal/membership/agent/승인자 revision·namespace/source pin을 확인한다. tenant 공유 guard 아래 내부 consumer를 실행하며 회수/발급/관리 변경은 배타 guard다. DB/권한 실패는 거절한다.
- 유일한 소비 경로 /api/v1/access-probe는 검증된 grant만 반환한다. query/Impersonate 헤더를 거절하고 upstream 호출을 하지 않는다. CLI cluster access probe는 token을 메모리에서 소비하고 grant만 출력한다. cluster_access=false와 lease의 cluster credentials_available=false를 유지한다. 실제 Active/Provisioning·kubeconfig/exec 인증·Kubernetes 조회·watch/log는 미구현이다.
- **restore 경계**: 모든 이전 API/gate 중지→DB backup 외부의 새 epoch 준비→복원/새 프로세스 시작→현재 binding 검토/활성화 순서가 필요하다. 외부 epoch를 현재 값으로 유지한 DB rollback은503으로 막지만 DB와 설정/키를 함께 rollback하거나 구 프로세스를 살리는 상황을 자동 탐지하는 외부 anchor/운영 restore 자동화는 없다.
- 발급/검증/회수는 inventory 해제·workload/agent command·quota/Credit에 영향을 주지 않는다. API/worker 정지→023 migration→새 프로세스 순으로 전환한다. 보존11DB는 열지 않는다.

## 이번 검증과 환경

관련86개가174.29초, 추가 인가/회수 동시성1개가3.77초, 최종 전체615개가991.44초에 통과했다(기존 Starlette/httpx/AnyIO 경고2개). 새 credential 검사33개와 schema022→023 조합1개를 추가했다. 겹치는 검사는 합산하지 않는다. 실제 HTTP/CLI 재시작·epoch 교체·재활성화·회수, 실행 중 DDP fixture GPU2/180,000μC hold·잔액/원장/구간·scope 불변을 확인했다. ruff193파일/mypy139source/OpenAPI,6wheel/162source·SQL 일치,36고정파일/원본11hash/268요구 보존을 확인했다. 보존11DB는 pg_ctl status exit3이며 열거나 migrate하지 않았다.

원격 cluster 호출/실제 CPU·GPU Job/설치/새 영속 DB는0이다. 개발 호스트 san-Precision-5820-Tower/Python3.12.10을 확인했다. 최신 실제 cluster 여정은 v0.25다. 원시 로그·패키지/보존 기록은 `.local/access-issuer-v028`, 공유 요약은 [검증 JSON](../evidence/access-issuer-2026-09-18.json)이다.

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

1. **R-07b2 Kubernetes 객체 신원·제한 조회 adapter**: 중앙 명령과 agent journal의 Job/Pod UID를 owner/project/attempt에 결합하는 증거 경로부터 만든다. label/이름만으로 객체 소유권을 추정하지 않는다. 고정 upstream·전용 최소권한 신원·resource/verb/object allowlist·sanitize·현재 권한 재검사를 별도 gateway adapter에 구현한다.
2. 개발 probe audience를 실제 cluster 접근에 재사용하지 않는다. cluster 전용 audience·provider 활성화 증거·Provisioning/Active·실제 권한 회수 조건을 추가한 뒤 R-07b3 제한 kubeconfig/CLI exec와 b4 watch/log·실제 cluster 수용을 연결한다. 기본 자원 제출/취소는 제품 API의 quota/Credit/시간 검사를 거친다. Secret/exec/raw proxy/Pod write/임의 upstream URL은 금지한다.
3. 실제 gateway endpoint/TLS CA·OIDC/provider/audience·운영 key/외부 restore anchor·전용 upstream 신원은 미확인이다. test cluster는 사용자가 지정했으므로 다시 선정하지 말고 실제 작업 직전에 UID/CA·현재 자원 상태를 재확인한다. 관리자 kubeconfig를 사용자/서비스에 복사하지 않는다.
4. 일반 학습/멀티노드 추론·선점·mandatory 보고·collector 보관/전용 신원·자동 객체 연결/정정·실제 partition/물리 fencing/독립 deadline·HA/부하는 별도 gate다.

전체 완료율을 테스트 수로 환산하지 않는다. 이번 credential은 개발 probe용이며 사용자 kubeconfig 발급과 실제 cluster 권한 통제 완료가 아니다.
