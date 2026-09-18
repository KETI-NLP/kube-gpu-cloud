# 다음 세션 인계 상태 — v0.32 제한 Kubernetes gateway·kubeconfig·exec

2026-09-18. **R-07b3-a/b의 개발용 loopback TLS·Kubernetes 제한 조회·token 없는 kubeconfig·CLI exec를 구현했다.** 기반 `3e65b88`, repo `/home/san/backup/gpu_platform/platform`, main. 이번 commit은 `git log -1`로 확인한다. 사용자 지침에 따라 구현→시험→수정→후속 의존 작업을 묶어 진행한다. Credit은 결제 없는 내부 예산이다.

## 재개 위치와 현재 경계

[진척](development-progress.md) → [gateway 계약](kubernetes-gateway-contract.md) → [세션 계약](cluster-session-contract.md) → [provider 계약](reader-provider-contract.md) → [실행 객체 계약](execution-objects-contract.md) → [개발 증거](development-evidence.md)를 읽는다. 원본 handoff README→09→08→07→06→05→10·A 프롬프트·11hash·268요구를 보존한다.

- schema026 유지. 기존 cluster 세션/credential의 현재 승인·owner/project·provider/issuer·세대·기한·불변 UID 검사를 재사용한다. 승인과 Provisioning/Active는 독립이다. 최대60초 token·발급10회/lease/60초·provider 증거300초와 명시 재provision 규칙을 유지한다.
- `gateway_tls`는 canonical https://127.0.0.1:PORT origin·명시 ca_file/cert_file/key_file만 받는다. TLS 파일 hash/권한·symlink/크기·현재 구성을 검사한다. API listener port와 origin을 일치시키며 worker/openapi는 읽지 않는다. proxy headers/access log는 끄고 graceful shutdown 상한5초를 둔다. 운영 공개 주소/CA는 미확인이다.
- GET /api/v1/cluster-access-leases/{lease}/attempts/{attempt}/gateway는 현재 Active 소유자만 server/CA/namespace descriptor를 받는다. POST 같은 경로의 :credential은 고정 server/CA·attempt 권한을 재검사하며 발급 결과를 멱등 cache에 넣지 않는다.
- `/kubernetes/{lease}/attempts/{attempt}` 아래 /api,/apis,/apis/batch,/api/v1,/apis/batch/v1과 승인 namespace Job/Pod list/get만 제공한다. 모든 discovery도 인증/현재 attempt 권한이 필요하다. 이름 조회는 허용 UID 투영 뒤 수행한다. 타 namespace/Secret/write/watch/log/exec/selector 등은 거절한다. 사용자 token/query/URL을 upstream에 전달하지 않는다.
- Kubernetes JSON/Status를 제공한다. Table·aggregated discovery 요청의 plain JSON fallback은 지원하고 protobuf/Table 단독은406이다. no-store·중간 회수 buffer 폐기·DB 장애 차단을 유지한다. fake resourceVersion/continue는 만들지 않는다.
- `gpuctl --url HTTPS --ca-file CA --token-file PRIVATE_FILE cluster access kubeconfig LEASE ATTEMPT --file PATH [--overwrite]`로 JSON 형식 YAML kubeconfig를 원자0600 게시한다. 기존 전역 KUBECONFIG/current-context를 변경하지 않는다. token/SA/private key는 포함하지 않으며 절대 interpreter/module·제품 token 파일 경로를 참조한다.
- 숨김 CLI exec-credential은 KUBERNETES_EXEC_INFO v1/비대화형/server/CA·proxy/SNI/TLS 우회를 검사하고 서버에서 binding을 재검사한다. stdout ExecCredential만 token을 허용하며 파일/cache에는 저장하지 않는다. 현재 제품 로그인 파일은0600 일반 파일·소유자·no-follow 읽기다. 서버·CA가 바뀌면 kubeconfig를 재생성한다.
- token의 권한 단위는 lease다. kubeconfig URL은 attempt를 선택하지만 같은 lease가 허용하는 다른 attempt를 암호학적으로 막는 새 audience는 아니다. 변경된 attempt도 매번 owner/project/agent 권한을 확인한다.
- broad cluster_access=false, opt-in kubernetes_reader=experimental-loopback-tls-exec-v1. 일반 Kubernetes proxy·OIDC/운영 발급·HA·외부 restore anchor 수용이 아니다.

## 이번 검증

gateway 첫28개 검사를 통과했다. 실제 kubectl 여정의 첫 실행은 Pod/Job 조회까지 성공했지만 열린 TLS 연결의 서버 종료가10초를 넘어 실패했다. graceful shutdown 상한5초 보완 후29개(실제 kubectl 포함)가88.10초에 통과했다. 전체797개 회귀는1418.68초에796통과/기존 만료 fixture1실패였다(기존 경고2개). 두 시각 호출 차이를 없앤 fixture 수정 뒤 관련45개가126.08초에 통과했다. 제품 인증·DB 제약 변경 없이797개 고유 항목을 검증했고 미해결 실패는0이다. 새 gateway35개에는 DB 장애/주소 검사가 포함된다. ruff220파일/mypy159source/OpenAPI·6wheel/185source·SQL 일치, 변경된 fixture 외246파일 hash/과거40파일 보존을 확인했다. 상세는 [개발 증거](development-evidence.md)와 [검증 JSON](../evidence/kubernetes-gateway-2026-09-18.json)을 따른다. 원시 로그/패키지는 `.local/cluster-gateway-v032`와 `.local/wheels-v032`다.

이번 검증은 임시 PostgreSQL+실제 loopback TLS upstream/API/client/CLI와 설치된 kubectl v1.35.3이다. 새 실행 cluster 조회/변경·CPU/GPU Job·설치·영속 DB 생성은0이다. 아래 cluster 상태는 v0.31 관측을 보존한 기록이며 이번에 재조사한 값이 아니다. 기존 API paths/schemas와26 migrations·고정40파일을 보존한다. 과거11DB를 열거나 migrate하지 않는다.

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

1. **R-07b4-a 실제 접근 수용**: 새 전용 시험 namespace와 임시 DB/전용 SA에서 두 사용자·각 CPU workload의 UID 증거를 정상 agent 명령/관측으로 생성한다. 이번 TLS/kubeconfig 경로로 본인 객체/타인 거절·명시 project-observer·이름 재사용 UID 교체·회수/만료를 검증한다. API/DB 단절·재시작, 발급 rate limit·회수 시간도 기록한다. synthetic UID를 실제 실행 증거로 계산하지 않는다. 생성 객체는 UID 조건으로 정리하며 첨부 관리자 credential은 bootstrap 메모리에서만 쓴다.
2. 실행 전 지정 test cluster UID/CA·node Ready·CPU 자원·기존 image cache를 재확인한다. 사용자가 cluster 사용을 승인했으므로 대상을 다시 묻지 않는다. v0.31 scope/SA는 모두 철거된 상태다. 이번 v0.32는 새로운 cluster scope를 만들지 않았다. 운영 endpoint/TLS CA/OIDC/운영 키·restore anchor는 미확인이다.
3. **R-07b4-b stream**: 실제 회수 반영 SLO를 수치로 정하고 watch/log의 재인가·timeout·backpressure·연결 종료 규칙을 먼저 설계한다. 현재 snapshot을 stream 호환이라고 광고하지 않는다.
4. 일반 학습/멀티노드 추론·선점·mandatory 보고·collector 보관/전용 신원·실제 partition/fencing/독립 deadline·HA/부하는 별도 gate다. session/credential/execution history retention·일반 rank 확장도 후속이다.

전체 완료율을 테스트 수로 환산하지 않는다. 로컬 실제 kubectl 수용과 실제 다중 사용자 workload 격리·운영 공개 gateway를 구분한다.
