# 다음 세션 인계 상태 — v0.33 실제 두 사용자 접근 수용

2026-09-18. **R-07b4-a를 지정 테스트 클러스터의 실제 CPU 작업·TLS agent/API·kubeconfig·kubectl로 검증했다.** 기반 `9066d2a`, repo `/home/san/backup/gpu_platform/platform`, main. 이번 commit은 `git log -1`로 확인한다. 사용자 지침대로 구현→검증→수정→후속 의존 작업을 묶어 진행한다. Credit은 결제 없는 내부 사용 예산이다.

## 재개 위치와 현재 경계

[진척](development-progress.md) → [실제 접근 수용](gateway-live-contract.md) → [gateway 계약](kubernetes-gateway-contract.md) → [세션 계약](cluster-session-contract.md) → [provider 계약](reader-provider-contract.md) → [개발 증거](development-evidence.md)를 읽는다. 원본 handoff 순서 README→09→08→07→06→05→10·A 프롬프트·11hash·268요구를 보존한다.

- schema026 및 API 계약 유지. 실제 CPU Job/Pod UID는 정상 agent 명령/관측/ACK로 생성했다. 현재 lease owner/project·cluster/namespace UID·Pod controller 검사와 조회 전후 재인가를 유지한다.
- agent HTTPS loopback은 명시 `--ca-file`이 필요하다. 환경 proxy/redirect/TLS 우회가 없으며 upstream 전용 SA/CA와 gateway TLS CA는 별개다. 원격 agent/mTLS/운영 OIDC는 미구현이다.
- typed list의 상위 PodList/v1 또는 JobList/batch/v1을 검증한 후 개별 항목의 없는 kind/apiVersion만 채운다. 명시 충돌/null·다른 UID/controller·부분 목록은 거절한다.
- token 없는 원자0600 kubeconfig·CLI exec·최대60초 credential·발급10회/lease/60초·provider 증거300초를 유지한다. 별도 cluster audience/issuer·현재 승인·세대·기한을 요청마다 검사한다.
- broad cluster_access=false, opt-in kubernetes_reader=experimental-loopback-tls-exec-v1. Job/Pod 제한 discovery/list/get만 제공하며 watch/log/exec/write·공개 운영 gateway는 별도 gate다.

## 이번 검증

최종 두 CPU 작업 모두 Finished/Succeeded/ReleaseVerified/Final이며 차감44,000μC·잔액356,000μC, hold/열린 interval/부채0이다. 본인 Job/Pod·타인 거절·명시 project-observer·DB중단503/API재시작200·회수 후 새 kubectl 거절0.286초(상한2초)·자연만료401·같은 이름 새 UID 거절·발급429·회계 불변을 통과했다.

최종 관련200개 회귀가285.79초에 통과했다(기존 경고2개). 전체825개는 수집만 확인했고 이번에 전체 회귀를 재실행하지 않았다. ruff225파일·mypy159source·OpenAPI 불변·6wheel/185 Python·SQL 일치·고정40파일·역사11DB 중지·최종252파일 hash 보존을 확인했다.

네 시험 scope를 만들었고 합계 실제 CPU6개와 suspended 교체 Job1개를 생성했다. GPU 작업/설치는0이다. 처음3회 실패 원인(typed list, socket 경로, 교체 도구)을 보존한 뒤 최종 한 여정을 통과했다. 모든 시험 namespace·RBAC·Job/Pod가 정리됐고 각 전용 SA token401을 확인했다. 성공 `.local/access33c/postgres`는 삭제했다. 실패 DB `.local/cluster-acceptance-v033/live/postgres`, `.local/cluster-acceptance-v033/live-final/postgres`, `.local/access33b/postgres`는 **중지/증거 보존**이며 자동 재시작/정산/마이그레이션하지 않는다. 마지막 두 실제 실패 여정의 작업은 이미 Final 정산됐으며 새로 합산하지 않는다. 로그/검사 `.local/cluster-acceptance-v033`, 최종 원시 결과 `.local/access33c`, 배포물 `.local/wheels-v033`. [sanitized 증거](../evidence/gateway-live-2026-09-18.json)를 따른다.

v0.33에서는 지정 cluster UID/직접 CA와 workstation1 UID·Ready·schedulable·CPU/RAM 요청 여유·고정 image cache를 재확인했다. 아래 GPU 상세/다른 node 상태는 이전 관측이며 이번에 재측정하지 않았다.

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

1. **R-07b4-b1 stream 계약**: watch/log의 허용 대상·현재 UID/owner·재인가 간격·연결 수명·읽기 timeout·buffer byte 상한·느린 소비자 종료·회수/DB단절 시 buffer 폐기를 수치로 설계한다. 기존 로컬2초 새 요청 수용과 운영 stream 회수 SLO를 구분한다.
2. **R-07b4-b2 구현/검증**: 계약 뒤 별도 transport/API·CLI·capability 연결, 중간 회수·만료·UID 교체·slow consumer·backpressure·DB 장애/재시작 검증을 한 묶음으로 진행한다. 현재 snapshot을 stream 지원이라고 표시하지 않는다.
3. 실행 cluster는 사용자가 지정한 test cluster를 계속 사용한다. 새 scope/전용 SA/짧은 임시 DB 경로를 사용하고 실행 직전 대상/자원/cache를 확인한다. 관리자 credential은 bootstrap 메모리에서만 쓴다. 운영 공개 endpoint/TLS CA/OIDC/키/restore anchor는 미확인이다.
4. 범용 학습·실제 멀티노드 추론·자동 선점·mandatory 보고/ETA·partition/fencing/독립 deadline·HA/부하·history retention은 별도 gate다.

전체 완료율을 시험 수로 환산하지 않는다. 실제 CPU 두 사용자 제한 조회 수용과 운영용 전체 GPU 플랫폼 완료를 구분한다.
