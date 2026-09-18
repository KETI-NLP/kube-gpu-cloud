# 다음 세션 인계 상태 — v0.35 native watch

2026-09-18. **R-07b4-b2-w native watch 구현과 실제 클러스터 수용을 완료했다.** 기반 `3505bf7`, repo `/home/san/backup/gpu_platform/platform`, main. 이번 commit은 `git log -1`로 확인한다. 사용자의 연속 구현/검증 지시와 결제 없는 내부 Credit 설계를 유지한다.

## 재개 위치와 현재 경계

[진척](development-progress.md) → [native watch 계약](native-watch-contract.md) → [stream/로그 후속 계약](stream-follow-contract.md) → [gateway](kubernetes-gateway-contract.md) → [검증 기록](development-evidence.md)을 읽는다. 원본 README→09→08→07→06→05→10/A 프롬프트·11hash·268요구는 보존한다.

- opt-in `reader_provider.contract=restricted-watch-v2`, 별도 access-watcher SA·23개 SSAR 검증. v1 구성은 get/list와 기존19개 검증을 유지한다. 설정 변경에는 provider verify/activate·세션 provision이 필요하다.
- 기존 Kubernetes collection GET에 실제 watch를 연결했다. 승인 lease/세대·attempt·scope UID/controller·resource에 묶인 opaque RV; cursor process4096/TTL60초, 소실/불일치/재시작410·새 list. ADDED/MODIFIED/DELETED/BOOKMARK와 제한 요약만 전달한다.
- 최대30초·0.5초 재인가/0.75초 검사·2.5초 준비/0.25초 send·64KiB 프레임/512KiB 연결. upstream2MiB line/8MiB·4096event. follow와 lease2/process8 연결 및 동기4/queue0을 공유한다.
- capability `kubernetes_watch=experimental-scoped-native-v2`는 구성 시에만 켜진다. sampled follow는 별도 API다. `pod_logs=false`, broad `cluster_access=false`; OIDC/운영 gateway/HA·일반 informer는 미완료다. 로그 권한 자동 확대 없음.

## 이번 검증과 보존

실제 두 CPU 작업이 Finished/Succeeded/ReleaseVerified/Final로 정산됐다. 최종 실행 차감43,000μC·잔액357,000μC·hold/열린 interval0이다. 전용 access-watcher의23개 권한 검사, list→실제 변경 이벤트·cursor 재연결·타 lease cursor410·실제 kubectl·연결 중 회수0.373초(개발 수용2초 이내)·API 재시작 후410/새 list·기존 UID DELETED/같은 이름 새 UID 제외·접근 전후 회계 불변을 통과했다. 전용15자원 및 Job/Pod/교체 Job 잔여0, 두 SA token401·임시 DB/토큰/키 삭제를 확인했다. 최종 CPU2개/suspended Job1개/GPU0·클러스터 설치0이다.

관련 회귀207개가405.38초에 통과했고, 최종 native watch38개가88.25초에 통과했다. provider/import 경계26개도 통과했다. 이 실행들은 중복을 포함하며 전체899개는 수집만 확인했다(전체 suite 재실행 아님). ruff240파일·mypy167source(CI 범위)·OpenAPI 불변·6wheel/193 Python·SQL 소스 일치·schema026·고정40파일·원본11hash/268요구를 유지했다.15개 보존 DB는 시작/migrate하지 않고 중지 상태만 확인했다.

첫 실제 실행은 kubectl JSON의 공백을 가정한 검증 오류로 중단됐다. 로컬 TLS/실제 kubectl로 원인을 재현하고 JSON event parsing으로 수정했다. 이 실행의 CPU2개도 Final 정산43,000μC였으며 최종 실행 잔액과 합산하지 않는다. namespace/SA는 정리했고 `.local/watch35/postgres`는 실패 증거로 중지·보존한다. 초기 unit/integration fixture 오류와 build cache/의존성 복구 이력은 검증 JSON에 기록했다.

[검증 JSON](../evidence/native-watch-2026-09-18.json), `.local/watch-v035`, `.local/watch35b`, `.local/wheels-v035`를 따른다. 기존14개 DB와 새 실패 증거 `.local/watch35/postgres`까지15개를 보존한다. 성공 실행 `.local/watch35b/postgres`는 삭제했다. source/test/API267파일 hash를 대조했다. 실행 직전 cluster UID/직접CA·workstation1 UID/Ready/schedulable·여유 자원·고정 image cache를 다시 확인했다. 아래 GPU/다른 node 상세는 과거 이력이며 이번에는 GPU 시험을 하지 않았다. 회수0.373초는 연결 종료 관측이고 운영 SLO가 아니다.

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

1. **R-07b4-b2-l Pod logs**: 명시 신규 workload/project-log-reader profile/version·새 migration/API/감사, 별도 최소 pods/log provider 신원부터 구현한다. 기존 observer는403을 유지한다. Pod UID/attempt/고정 container 선택·읽기 전후 UID 확인·chunk 공개 전 재검사·JSON 문자열·30초/64KiB chunk/256KiB total·tail100·회수/DB 장애/느린 소비자 검증을 묶는다.
2. 실제 시험은 지정 test cluster의 새 전용 namespace/SA·짧은 임시 DB 경로로 수행한다. 기존15개 DB는 재사용/자동 migration/잔액 합산하지 않는다. 관리자 kubeconfig는 bootstrap 메모리에서만 사용한다.
3. 운영 endpoint/CA·OIDC·HA/전역 연결/cursor 제한·외부 restore anchor·범용 학습/멀티노드 추론·자동 선점·mandatory 보고/ETA·partition/독립 deadline은 별도 gate다.

사용자는 구현→테스트→수정→후속 의존 작업을 묶어 진행하도록 요청했다. 불필요한 단계별 재확인을 반복하지 않는다. 전체 완료율을 시험 수로 환산하지 않는다.
