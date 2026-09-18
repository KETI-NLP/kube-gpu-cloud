# 다음 세션 인계 상태 — v0.34 연속 상태 조회

2026-09-18. **R-07b4-b1 설계와 b2-a sampled snapshot follow를 API/client/CLI·실제 CPU UID로 구현/검증했다.** 기반 `640d27f`, repo `/home/san/backup/gpu_platform/platform`, main. 이번 commit은 `git log -1`로 확인한다. 사용자 지침대로 구현→검증→수정→후속 의존 작업을 묶어 진행한다. Credit은 결제 없는 내부 사용 예산이다.

## 재개 위치와 현재 경계

[진척](development-progress.md) → [stream 계약](stream-follow-contract.md) → [v0.33 실제 접근 수용](gateway-live-contract.md) → [gateway](kubernetes-gateway-contract.md) → [세션](cluster-session-contract.md) → [검증 기록](development-evidence.md)을 읽는다. 원본 handoff README→09→08→07→06→05→10·A 프롬프트·11hash·268요구를 보존한다.

- 새 GET `/api/v1/cluster-reader/{lease}/attempts/{attempt}/{jobs|pods}/follow?seconds=1..30`은 cluster credential·현재 observer 요약 권한과 TLS gateway를 요구한다. NDJSON snapshot/end, 연결내 sequence만 제공한다. 기존 schema026·승인·UID/controller·현재 세대/기한 규칙을 유지한다.
- `gpuctl ... cluster access follow LEASE ATTEMPT pods --seconds 30`은0600 로그인 파일로 단기 cluster credential을 한 번 발급하고 NDJSON만 출력한다. 자동 재연결/갱신이 없고 end 없는 EOF는 StreamInterrupted다.
- poll1초·독립 재인가0.5초/검사0.75초·snapshot2.5초·send0.25초·프레임64KiB/연결512KiB·lease2/process8·동기4/queue0. timeout 뒤 실제 동기 호출이 끝날 때까지 실행 슬롯을 유지하며 늦은 결과는 폐기한다. process-local 제한이며 운영 HA 전역 제한이 아니다.
- 헤더 전용4개 미들웨어를 body buffering 없는 pure ASGI로 합쳤다. 별도 producer queue 없이 한 프레임씩 검사하고 보낸다. 이미 client/kernel로 전달된 bytes를 되돌린다고 보장하지 않는다.
- capability `cluster_snapshot_follow=experimental-sampled-ndjson-v1`; `kubernetes_watch=false`, `pod_logs=false`, broad cluster_access=false. 기존 observer 승인은 로그를 암묵적으로 포함하지 않는다. native watch/resourceVersion 재생·로그 profile/신원은 설계만 했고 별도 다음 티켓이다.

## 이번 검증

실제 두 CPU 작업이 Finished/Succeeded/ReleaseVerified/Final로 정산됐고 차감43,000μC·잔액357,000μC·hold/열린 interval0이다. client/CLI 본인 연속 조회·타인404·연결 중 회수0.373초(개발 수용2초 이내)·같은 이름의 새 suspended Job UID 제외·접근 전후 회계 불변을 통과했다. 새 CPU2개/suspended Job1개/GPU0·설치0이며 전용 namespace/RBAC/Job/Pod 잔여0, 전용 SA token401과 새 DB/토큰/개인 키 삭제를 확인했다.

관련211개 회귀는492.02초에209통과/fixture2실패였다. 불변 credential 원장을 바꾸려던 시험을 현재 세션 만료 주입으로 수정했고, 추가 엄격 decoder 검사까지 포함한 연속 조회36개가65.29초에 통과했다(기존 경고2개). 기존 Job snapshot fixture의 누락된 JobList 타입도 수정하고 해당1개를 재검증했다. 수정 재검을 포함해212개 고유 검사를 검증했으며 미해결 실패는0이다. 전체861개는 수집만 확인했다. ruff234파일·mypy164source·6wheel/190 Python·SQL 일치·기존 API paths/schemas 불변·follow 경로1개 추가·schema026·고정40파일/원본11hash/268요구를 확인했다. 보존 DB14개는 시작/migrate하지 않고 중지 상태만 확인했다.

[검증 JSON](../evidence/stream-follow-2026-09-18.json)을 따른다. 로그 `.local/stream-v034`, 실제 결과 `.local/follow34`, 배포물 `.local/wheels-v034`. 최종 source/test/API261개 hash를 대조했다. 새 `.local/follow34/postgres`는 삭제했다. 과거11개 역사 DB와 v0.33 실패 증거 DB3개(`.local/cluster-acceptance-v033/live/postgres`, `.local/cluster-acceptance-v033/live-final/postgres`, `.local/access33b/postgres`)는 중지/보존하며 자동 재시작/합산/마이그레이션하지 않는다. 권한 회수0.373초는 이번 개발 환경의 연결 종료 관측이며 운영 stream p99 또는 최종 byte 차단 보장이 아니다.

v0.34 실행 전 지정 cluster UID/직접 CA와 workstation1 UID/Ready/schedulable·CPU/RAM/Pod 여유·고정 cache를 다시 확인했다. 아래 GPU 상세와 다른 node 상태는 과거 이력이다.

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

1. **R-07b4-b2-w native watch**: 별도 provider의 watch 최소권한·초기 list/RV 연결·scope-bound cursor·410/재list/BOOKMARK를 구현하고 실제 kubectl·연결 중 회수/UID 교체/재시작 검증을 묶는다. 현재 sampled follow를 Kubernetes watch로 광고하지 않는다.
2. **R-07b4-b2-l Pod log**: 기존 observer 권한을 확대하지 않고 신규 명시 log profile/version·새 migration/API/감사·전용 provider 계약부터 구현한다. Pod UID/attempt/container 선택과 읽기 전후 UID 확인, chunk quarantine·JSON 문자열·재인가/회수/byte 상한 검증을 연결한다. 구체 계약은 stream 문서를 따른다.
3. test cluster는 계속 사용하되 새 전용 namespace/SA·짧은 임시 DB 경로를 만들고 실행 직전 대상/자원을 확인한다. 관리자 credential은 bootstrap 메모리에서만 사용한다. 과거 scope/실패 DB는 재사용하지 않는다.
4. 운영 endpoint/CA·OIDC·전역 연결 제한·외부 restore anchor·HA/부하와 범용 학습·멀티노드 추론·자동 선점·mandatory 보고/ETA·partition/독립 deadline은 별도 gate다.

전체 완료율을 시험 수로 환산하지 않는다. stream 기반 구현과 native watch/log 및 운영 수용을 구분한다.
