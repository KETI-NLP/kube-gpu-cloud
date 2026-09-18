# 다음 세션 인계 상태 — v0.26 scope·attempt 조사 연결

2026-09-18. **G-02d 조사 참고 연결·불변 증거·양방향 API/CLI를 구현했다.** 기반 `3565974`, repo `/home/san/backup/gpu_platform/platform`, main. 이번 commit은 `git log -1`로 확인한다. 작은 기능마다 진행 승인을 묻지 말고 구현→시험→수정→후속 의존 작업을 연결한다. Credit은 결제 없는 내부 사용 예산이다.

## 재개 위치와 불변 조건

[진척](development-progress.md) → [이번 연결 계약](inventory-links-contract.md) → [중앙 제어 계약](inventory-control-contract.md) → [개발 증거](development-evidence.md)를 읽는다. 원본 handoff README→09→08→07→06→05→10과 A 프롬프트를 보존한다. 원본의 미착수 표현을 현재 상태로 오인하지 않는다.

- schema021에 inventory_attempt_links를 추가했다. 같은 tenant/project/agent의 현재 attempt와 일치하는 불변 중앙 명령을 확인하고 source/namespace UID·scope revision/digest를 검사한다. 관리자가 OperatorContextOnly 관계를 기록하며 물리 Job/Pod 소유권을 추정하지 않는다. orphan에 가짜 attempt를 만들지 않는다.
- context는 당시 scope/scan/실행/사건 snapshot이며 UPDATE/DELETE 금지다. 목록의 current_*는 조회 당시 상태다. 나중에 사건이 생겨도 과거 snapshot은 그대로다. 기존 기록의 정정/삭제·자동 소유권 연결은 미지원이다.
- 링크·AttemptLinked scope event·감사·멱등 결과는 원자 commit된다. 현재 권한은 재시도 전에 재검사한다. scope revision만 증가하고 상태/request ID·기한은 유지한다. scope Clear와 attempt Recovered/회계 반환은 계속 독립이다.
- API: scope /attempt-links POST/GET·상세GET, workload /inventory-links GET. CLI: agent inventory-link/inventory-links/inventory-link-show, workload inventory-links. diagnostics는 첫10개+next_after_position, 목록은limit≤200이다.
- local opt-in→중앙 bind→clean scan/현재 권한/검토 CAS→agent receipt/current permit 조건은 그대로다. Stop 우선·Unknown/예약/hold 보존을 유지한다.
- migration001~020·SDK/고정 프로그램은 불변이다. API/worker 중지→migration021→새 API/worker 순서다. agent wire 변경은 없으며 운영 mixed-version·downgrade는 수용하지 않았다. 과거11DB를 열거나 업그레이드하지 않는다.

## 이번 검증과 실제 환경 경계

관련75개가132.04초에 통과했다. 신규 연결25개+schema020→021 조합1개가 추가됐다. 실제 HTTP/CLI 서버 재시작·동일 요청 재생·양방향 조회·진단을 확인했다. DDP fixture의 GPU2 예약/180,000μC hold·잔액/원장/구간은 연결과 scope 해제 전후 불변이다. scope Clear와 attempt Open/ReleaseUnknown의 독립도 확인했다. 전체547개가763.17초에 통과했다(기존 Starlette/httpx/AnyIO 경고2개). 이후 명령 조회 인덱스를 보강한 최종 소스는 관련75개를144.63초에 다시 통과했다. 전체547개는 인덱스 보강 전이며 겹치는 대상 검사는 합산하지 않는다.

이번에는 임시 PostgreSQL/Kubernetes fixture를 사용했다. 원격 cluster 호출/실제 CPU·GPU Job/설치/새 영속 DB는0이다. 개발 호스트 san-Precision-5820-Tower/Python3.12.10을 확인했다. 실제 클러스터의 마지막 실측·정리는 v0.25이며 새 실측으로 오인하지 않는다.

ruff181/mypy129/OpenAPI,6wheel/150source·SQL 일치,34고정파일/원본11hash/268요구 보존을 확인했다. 최초 테스트 기대값 오류3건과 최종 검사 로그를 `.local/inventory-links-v026`에 보존한다. 공유 요약은 [검증 JSON](../evidence/inventory-links-2026-09-18.json)이다.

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

1. **R-07a 운영 권한·AccessLease 기반**: [접근 설계](cluster-access.md)와 [구현 계약](implementation-contract.md)을 읽고 lease lifecycle·project/principal/cluster/namespace pin·권한 profile·TTL/갱신/회수 generation·감사/멱등성/CAS를 구현 가능한 계약으로 확정한다. API/CLI와 현재 권한 재검사, 동시 요청·만료/재시작·회수 부정 시험, quota/Credit 불변을 한 묶음으로 구현한다. 현재 local policy_admin과 실제 운영 OIDC/독립 조사 권한을 구분한다.
2. 제한 kubeconfig는 gateway 주소+CA+CLI exec 인증 방법만 담고 공유 admin token을 복사하지 않는다. 실제 gateway/issuer가 준비되지 않았으면 capabilities를 false로 유지한다. raw Kubernetes create/RBAC/Secret/exec 우회 금지는 기존 계약을 따른다. OIDC/네트워크·인증서 등 미확인 환경은 추측하지 않는다.
3. G-02d 후속으로 agent journal·Job/Pod UID 증명에 근거한 자동 객체 연결과 link 정정/retention이 남아 있다. 물리 fencing/독립 deadline·실제 partition, 일반 학습/멀티노드 추론·선점·mandatory 보고·collector 장기 보관/전용 신원·운영 HA/복원/부하는 별도 gate다.

전체 개발 완료율을 테스트 수로 환산하지 않는다. 사용자는 승인 범위 안에서 연속 구현과 검증을 원한다.
