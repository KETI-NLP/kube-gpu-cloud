# 다음 세션 인계 상태 — v0.27 AccessLease 관리 기반

2026-09-18. **R-07a AccessLease metadata lifecycle·현재 권한·만료·API/client/CLI를 구현했다.** 기반 `4a34fa3`, repo `/home/san/backup/gpu_platform/platform`, main. 이번 commit은 `git log -1`로 확인한다. 사용자는 승인 범위 안에서 구현→시험→수정을 연속 진행하기를 원하며 작은 단계마다 진행 여부를 묻지 않는다. Credit은 결제 없는 내부 사용 예산이다.

## 재개 위치와 구현 경계

[진척](development-progress.md) → [AccessLease 계약](access-lease-contract.md) → [광의 접근 설계](cluster-access.md) → [개발 증거](development-evidence.md)를 읽는다. 원본 README→09→08→07→06→05→10과 A 프롬프트/11hash/268요구를 보존한다. 이전 문서의 미착수 표현은 당시 이력이다.

- schema022는 access_leases와 append-only events다. 요청자는 현재 project member인 본인이다. 중앙 agent/inventory에 등록된 project/source/cluster/namespace UID를 대조하며 실제 cluster 탐지 완료를 주장하지 않는다.
- local policy_admin 승인/거절, owner 갱신, owner/admin 회수를 지원한다. 저장 상태 Requested/Approved/Denied/Revoked와 매 요청의 effective_state(추가 Expired/Invalidated)를 구분한다. credential/provisioning은 항상 false/Unavailable, cluster_access=false다. Active/credential/kubeconfig API는 없다.
- TTL60..3600초·최초 생성+24시간 갱신 상한은 local policy v1 개발 결정이다. 승인 대기에도 시간이 흐른다. 갱신은 승인을 지우고 generation을 증가시킨다. 만료/권한 변경 후에는 새 요청이 필요하다. DB clock을 사용하며 처리 도중 만료도 UPDATE 조건에서 차단한다.
- principal/membership/agent/approver revision 변화는 보수적으로 무효화한다. disable→restore 후 재활성화되지 않는다. membership을 잃은 소유자도 자기 metadata/이력 확인과 회수는 할 수 있다. 다른 project member/manager는 타인 lease를 조회하지 못한다. 운영 OIDC·역할 위임/직무 분리는 미구현이다.
- lease/event/audit/멱등 ID는 원자 commit이다. 현재 인증·권한 후 재시도하고 저장된 ID로 현재 상태를 읽으므로 과거 Approved를 재생하지 않는다. tenant guard+If-Match로 동시성을 제어한다. ETag는 metadata CAS용이며 권한 cache 키가 아니다.
- API는 /api/v1/cluster-access-leases의 POST/GET·상세·events·:approve/:deny/:renew/:revoke다. CLI는 cluster access request/show/list/events/approve/deny/renew/revoke다. 목록 limit≤200이고 독립 모듈/port로 구현했다.
- lease 관리는 workload/agent command·inventory clear·quota·Credit에 영향을 주지 않는다. 접근 회수와 GPU 중지는 별개다. schema001~021·SDK/고정 프로그램은 보존한다. API/worker 정지→022 migrate→새 프로세스 순서이며 과거11DB를 열지 않는다.

## 이번 검증과 환경

관련97개가191.73초, 최종 소스 전체581개가915.13초에 통과했다(기존 Starlette/httpx/AnyIO 경고2개). 새 lease 검사33개와 schema021→022 업그레이드 조합1개가 추가됐으며 겹치는 검사는 합산하지 않는다. 실제 HTTP/CLI 서버 재시작·재전송과 DDP fixture GPU2/180,000μC hold·잔액/원장/구간·scope 불변을 확인했다. ruff187파일/mypy134source/OpenAPI,6wheel/156source·SQL 일치,35고정파일/원본11hash/268요구 보존을 확인했다. 보존11DB는 pg_ctl status exit3이며 열거나 migrate하지 않았다.

원격 cluster 호출/실제 CPU·GPU Job/설치/새 영속 DB는0이다. 개발 호스트 san-Precision-5820-Tower/Python3.12.10을 확인했다. 실제 클러스터의 마지막 여정은 v0.25이며 이번 metadata 시험과 구분한다. 원시 로그·초기 실패·패키지/보존 검증은 `.local/access-leases-v027`, 공유 요약은 [검증 JSON](../evidence/access-leases-2026-09-18.json)이다.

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

1. **R-07b 제한 issuer/gateway 기반**: 현재 lease GET projection을 인가 결정으로 재사용하지 않고 별도 현재 권한 gate·resource/verb/object allowlist·짧은 credential·audience/서명 키·restore epoch를 계약으로 확정한다. 개발 전용 issuer와 gateway adapter를 임시 환경에서 구현/검증하고 local-development임을 명시한다. OIDC/provider/audience·실제 gateway endpoint/TLS/운영 key 관리값은 미확인으로 남긴다.
2. 제한 kubeconfig는 gateway URL/CA와 CLI exec 방법만 담고 공유 admin token을 복사하지 않는다. 실제 발급자·gate가 동작하기 전 capabilities는 false다. 프로젝트 간 객체 필터·Secret/exec/raw proxy/Pod write 우회·만료/권한 철회·stream 재인증/버퍼·서버 재시작/키 회전·감사·Credit 불변을 함께 시험한다. test cluster 실제 연동 전에 알려진 UID/CA와 현재 자원 상태를 재확인한다.
3. 일반 학습/멀티노드 추론·선점·mandatory 보고·collector 장기 보관/전용 신원·agent UID 기반 자동 객체 연결/정정·실제 partition/물리 fencing/독립 deadline·운영 HA/restore/부하는 별도 gate다.

전체 개발 완료율을 테스트 수로 환산하지 않는다. 사용자 kubeconfig 발급과 실제 권한 통제는 아직 완료되지 않았다.
