# 다음 세션 인계 상태 — v0.21 연결 지연 수정·실제 통합 수용

2026-09-17. **G-03d의 고정 template v5 실제 통합 수용을 완료했다.** GPU0 DNS 재현→대조→새profile/버전 구현→회귀→두 GPU 기준/저장/복원→API 단절/수집기 crash·보고 복구→원장/자원 정리를 연속 진행했다. v4의 실패 기록/비용/코드를 바꾸지 않았다. 범용 학습·node partition·독립deadline·선점·추론·OIDC/사용자 kubeconfig·운영 수용은 별도 gate다.

사용자는 작은 단계마다 진행 여부를 묻지 말고 **구현→테스트→실패 수정→다음 의존 작업**을 이어가도록 명시했다. 지정 test cluster의 이미 승인된 개발/검증/정리에 재승인을 요청하지 않는다. 실제 실패는 조사·정산하고 독립적으로 가능한 작업을 계속하며, 무제한 GPU retry나 gate 생략은 하지 않는다. Credit은 실제 결제 없는 내부 사용 예산이다.

## 재개 위치와 불변 조건

repo `/home/san/backup/gpu_platform/platform`, main. 기반a3470c9(v0.20), 이번 commit은 `git log -1`. [전체 진척](development-progress.md) → [v0.21 계약](rendezvous-contract.md) → [v0.20 보고/계보](checkpoint-reporting-contract.md) → [개발 증거](development-evidence.md) → [DNS 증거](../evidence/rendezvous-dns-2026-09-17.json)/[GPU 통합 증거](../evidence/checkpoint-clusterip-2026-09-17.json)를 읽는다.

- headless Service는 endpoint가 게시된14:06:24.797Z 뒤에도14:06:50.508Z까지 NXDOMAIN을 반환했다. 첫 실패부터약30초, endpoint 관측부터약26초다. CoreDNS ttl/cache30과 SOA TTL 감소를 실제 양DNS Pod에서 관측했다. 과거 모든timeout의 단일 원인으로 소급 단정하지 않는다.
- 일반 ClusterIP 대조에서는 양node 시스템resolver100/100 성공·Pod준비 뒤TCP95/100성공(준비전5건실패), 직접DNS300건 중299성공/UDPtimeout1이다. 클러스터 DNS/TTL/노드 설정을 바꾸지 않았다.
- template **v5**, `rendezvous_profile=cluster-ip-v1`을 추가했다. 새identity만 광고하고 old agent는 자동승격하지 않는다. 등록/Authorize/agent grant/manifest/중앙group pin/독립observer에서 profile을 고정·검사한다. Service UID/spec·실제IP를 검증하고 oldagent admission/범위 위조를 거절한다.
- v1~v4의 manifest 분기와 embedded program, SDK wire/checkpoint/report 계약·migration001~017은 보존했다. v5는 **같은v4 training/report bytes**와 `pod-log-v2`·`rank-pvc-v1`을 재사용하고 Service/profile만 바꾼다. v5 rank Job hash도 같은입력 v4와 같다.
- 새 migration018도 실제 DB에 적용됐으므로 이제 불변이다. 다음은019. v5 실행 프로그램/명세를 바꾸면 새version을 만든다. 원본handoff11hash·요구268행을 유지한다.
- `checkpoint_reporting=experimental-ddp-template-v5-clusterip-tested`, `lineage_query=true`. templatev3 tested capability도 유지한다. `reporting.required=true`와 선점용checkpoint·범용학습/추론/독립deadline은 여전히 미지원이다.

## 실제 통합 결과

새 namespace `gpu-platform-dev-p-ddp-v021`, 새DB018에서 **3group/6GPU Job, 자동retry0**. 별도DNS GPU0 Job6개, 저장소/아티팩트GPU0 Job8개를 실행했다.

| stage | 결과 | GPU-ms/μC | elapsed ms | 초기hold μC |
|---|---|---:|---:|---:|
| baseline6step | Succeeded | 58000 | 30000 | 180000 |
| save2step | Succeeded·Complete | 41000 | 21000 | 180000 |
| restore2→6step | Succeeded | 49000 | 26000 | 138000 |

- 양rank의 model/momentum/lr 오차1e-6이내, Python/CPU/CUDA RNG draw정확일치·scheduler6. source21초 사용→새restore39초 한도, source+child47초/잔여13초, lineage원장90,000μC다. baseline은 별도작업이다.
- restore중 API/worker단절·offline4건·중앙commit직후collector exit73→재전송. baseline14/save6/restore10=**실제보고30건**, producer6철회·localtoken0. 중복seq없음·parent/child CLI lineage/progress/history·회계불변을 함께 확인했다.
- 이번 실제 ETA 관측은 부족표본/수집중/비활성 등 사유의null이었다. v4/v5 ETA 계산의 자동검사는 통과했으나 v5 양수ETA 정확도 실측으로 주장하지 않는다.
- 실제원장6행·148,000GPU-ms=148,000μC, 지급1,000,000 중잔여852,000μC. 모든hold/예약Released·provisional0·대조consistent. 준비/복원 비용을 빼거나 원래60초 상한을 늘리지 않았다.
- 실제PVC에서 양rank shard각11,805bytes를 SHA256검증·private artifact보관했다. 별도path에 shard공개 후exit73→새Pod manifest누락거절도 재검증했다. checkpoint Complete는 역사적 검증이며 삭제한시험PVC에서 즉시재개할 수 있다는 의미가 아니다.
- 전용14Job/Pod·3Service·bootstrap17개(PVC/StorageClass 포함)를 정리했고 PV2/Longhornvolume2도없다. DNS전용2namespace/6Job도삭제됐다. 양SA200→401·localcluster token제거·양GPUcomputeprocess0·전체10DB중지를 확인했다. 과거9DB는 열지 않았다.

원시기록은 `.local/dns-v021`, `.local/dns-clusterip-v021`, `.local/checkpoint-v021`에 보존한다. 실제artifact·새DB018·journal도 유지한다. 시험namespace/SA/PVC는 재사용하지 않는다. 과거v0.20의8group/591,000μC·실패5미완료producer는 별도역사다. 새성공으로 덮거나 잔액을 합치지 않는다.

## 자동 검증

관련118개가149.28초에 통과했다. 전체 **405개 회귀가542.63초에 통과**했다. 대상118개는 이 전체에 포함되므로 합산하지 않는다. ruff161파일·mypy116source·OpenAPI·6wheel·원본checksum/요구추적표를 확인했다. 경고2개는 기존 Starlette httpx/AnyIO다.

## 개발 호스트와 실행 클러스터

개발 호스트 `san-Precision-5820-Tower`, Python3.12.10. 실행 cluster는 첨부 `/home/san/.codex/attachments/2f28e0cb-c19f-4be8-a57b-7e2cf3aeeb32/test_cluster.yaml`의 **local** context다. 사용자가 이 cluster를 지정했으므로 대상을 다시 묻지 않는다. 관리자 kubeconfig/token은 출력/Git저장/agent전달하지 않는다.

- kube-system UID `6ed4093c-ef08-4bab-947c-d60283ac91d1`, 직접 API `https://10.1.92.12:6443`, CA hash `9ec55674a2fd95cd13d891b6d19679e6f9dcc80c136076fbc8ab192297b44a86`.
- workstation1 UID `cc37d04e-4cc6-4613-b278-7b1f5ee6bea2`: AMD64/TITAN RTX24GiB/compute7.5/driver610.43.02.
- spark-6bd6 UID `3b7cf6ae-2634-45f6-9296-55f72f24035e`: ARM64/GB10/compute12.1/driver580.95.05. GB10 GPU 메모리 용량은 nvidia-smi N/A였으며 추정하지 않는다.
- 드라이버/기능 상세는 이전 실측 기록이다. 이번 실행 전 두 node UID·Ready/schedulable/GPU1·점유 없음·CA를 재확인했다. 다음에도 점유/상태 확인 후 실행한다.
- 고정 NGC25.09 rank별 digest는 증거/계약에 있다. 기존 image cache로 실행했으며 새 GPU0 warmup이나 이미지 설치는 없었다. PyTorch2.9.0a0+50eac811a6.nv25.09/CUDA13.0/NCCL2.27.7.
- Trainer/Kueue/JobSet 없음 및 Longhorn 존재는 이전 조사 결과다. 이번에는 Longhorn CSI·rank별 RWO 저장소를 재조사하고 실제 mount/복원/프로세스 crash를 검증했다. RWX·RDMA·NetworkPolicy 부정 data-plane·node/API partition·독립 deadline은 미검증이다.

## 반드시 보존할 과거 상태

기존4 DB `.local/postgres`, `.local/cpu-live/postgres`, `.local/gpu-live-v015/postgres`, `.local/gpu-hold-v015/postgres`는011/중지다. `.local/ddp-v016/postgres`는012/중지, `.local/ddp-v017/postgres`는014/중지다. `.local/ddp-v018/postgres`는015/중지다. `.local/checkpoint-v019/postgres`는016/중지다. `.local/checkpoint-v020/postgres`는017/중지다. 새 `.local/checkpoint-v021/postgres`는018/중지다. 열 DB의 `pg_ctl status` exit3을 확인했다. schema 번호는 과거 기록이며 기존 DB를 다시 열어 확인한 값이 아니다.

과거 workload `be7a9e87-a61e-49ae-a622-d96917cd53a2`, attempt `4148fac1-7f80-4ace-90aa-ef34338e09a3`의 **Unknown250m/256Mi/open interval**, 조사 `8fe0e082-b569-405f-ab75-210c03e258e9`의 **Open/revision2**를 보존한다. 과거 확정 원장4행(alice CPU12,250,000 / bob7,750,000 millicore-ms /GPU0)도 그대로다. 새 checkpoint/복원 증거로 과거 CPU 종료 시각을 만들지 않는다.

v0.15의8 GPU Job/53,000GPU-ms·μC, v0.16의5 DDP group/10 Job/203,000GPU-ms·μC, v0.17의1 DDP group/2 Job/50,000GPU-ms·μC와 합성 SDK4건은 별도 역사다. v0.18의124,000GPU-ms/μC도 별도 이력이며 v0.21 잔액에 과거 잔액을 합치지 않는다.

## 다음 연속 구현 묶음 — G-02c 장애 경계

1. [기존 복구 설계](recovery.md)와 [실행 계약](execution-contract.md)을 현재 구현과 대조한다. 우선 **API 단절/재연결·늦은 생성 응답·중복 명령·orphan 식별/격리**를 같은 묶음의 계약·코드·부정 시험으로 구현한다. fixed DDP를 범용gang/스케줄러로 표현하지 않는다.
2. 실제 node/API network partition·독립deadline은 이번 API process outage와 구분한다. 준비/실행/정지/반환 각단계의 실패를 모델링하고, 종료를 증명할 수 없으면 ReleaseUnknown·provisional Credit/예약을 보존한다. 종료시각을 추정해서 원장을 닫지 않는다.
3. 독립적일 때 collector의 만료된 미완료producer retirement/GC·backlog보존/재실행·전용RBAC를 이어서 구현한다. Complete와 만료/격리를 분리하고 기존v0.20 미완료행을 성공으로 바꾸지 않는다. 마이그레이션/CLI/업그레이드·지연ACK 시험을 같이 진행한다.
4. 실제 장애 검증은 새scope·새DB·고정UID·단기SA·명시적작업/재시도/시간/Credit 예산을 먼저 기록한다. cluster공용DNS·다른작업·과거10DB를 변경하지 않는다. 승인된개발범위 내 구현→회귀→실측→정산/정리→인계까지 이어간다.

그 뒤 협조적checkpoint/선점·mandatory 보고·일반runtime/template·Trainer/Kueue·실제 멀티노드추론·제한kubeconfig/OIDC·운영복원/부하가 남아 있다. 사용자에게 매 작은 기능마다 다음 진행을 재확인하지 않는다.
