# 다음 세션 인계 상태 — v0.20 보고·복원 진행률·계보

2026-09-17. **G-03d 구현과 자동 회귀는 통과했으나 실제 클러스터 통합 수용은 미완료다.** v4 baseline/save는 성공했고 초기 restore의 CUDA 수치는 일치했지만 플랫폼 TimedOut이었다. 이후 연결 주소의 DNS 오류/지연이 반복됐다. 성공으로 재분류하거나 시간/Credit 한도를 늘리지 않았다.

사용자는 기능마다 다음 진행을 묻지 말고 **구현→테스트→수정→다음 의존 작업**을 연속 진행하도록 명시했다. 이미 승인된 개발·지정 cluster 검증·정리는 재승인을 요청하지 않는다. 실패하면 원인을 조사하고 독립적으로 가능한 작업을 계속한다. 무제한 GPU 재시도나 실패 gate를 통과했다고 가정하는 진행은 하지 않는다. Credit은 실제 결제 없는 내부 예산이다.

## 재개 위치와 불변 조건

제품 repo `/home/san/backup/gpu_platform/platform`, main. 기반211f6bd(v0.19), 이번 commit은 `git log -1`. [전체 진척](development-progress.md) → [v0.20 계약](checkpoint-reporting-contract.md) → [개발 증거](development-evidence.md) → [실제 결과](../evidence/checkpoint-reports-cluster-2026-09-17.json)를 읽는다. 원본 handoff11 checksum·요구268행을 보존했다.

- 고정 templatev4가 v3 checkpoint에 실제 stdlib SDK 보고를 결합한다. rank별 baseline7/save3/restore5 frame, restore 시작step2를 이번 실행의 수행량에 더하지 않는다. Pod에는 token이 없다.
- agent `pod-log-v2` + `rank-pvc-v1`, 중앙 `kubernetes-checkpoint-log-v1` producer/progress_contract, 별도 collector spool·ACK·철회, typed progress/ETA, API/client/CLI lineage를 구현했다.
- 부모/단일자식 최대2개, 현재project ACL·단일 statement snapshot·최대64 allocation 구간, 원래 시간 예산·원시 Charge/hold·Unknown/provisional을 유지한다. 조회로 원장을 바꾸지 않는다.
- SQLite 전환 중 일부 column만 남은 경우에도 다음 시작에서 나머지를 추가한다. 기존 backlog/identity를 초기화하지 않는다. 미완료 producer의 자동 GC/retirement는 아직 없다.
- 기존 templatev1~v3 source와 SDK wire/checkpoint_v1, migration001~016을 보존했다. **v4 embedded program 및 migration017도 이제 실측 이력이 있으므로 고정한다. 다음 migration018; 실행 프로그램/명세를 바꾸면 새 template version을 사용한다.**
- `checkpoint_reporting=experimental-ddp-template-v4-live-acceptance-pending`, `lineage_query=true`. 기존 v3 tested capability는 유지한다. mandatory 보고·자동 선점·범용학습·추론·OIDC/사용자 kubeconfig·독립deadline은 지원 완료로 광고하지 않는다.

## 검증과 실패 보존

전체 회귀388개(500.77초), 이후 SQLite 중단 전환 및 실측 도구 이력 격리를 추가한 최종 대상25개(42.87초)가 통과했다. 현재390개 수집이며390개를 한 번에 통과했다고 표현하지 않는다. 경고2개는 기존 Starlette httpx/AnyIO다. ruff158파일·mypy116source·OpenAPI·6wheel·원본checksum/추적표도 검증했다.

새 namespace `gpu-platform-dev-p-ddp-v020`, 새DB017에서 **8group/16GPU Job**을 실행했다. baseline/save 성공4, restore/save TimedOut3, harness 중단 뒤 StartWindowExpired/Cancelled1이다. 원장16행·591,000GPU-ms=591,000μC, 지급1,000,000 중잔여409,000μC. 모든 hold/예약 Released·대조consistent다. 이전 잔액을 합산하지 않는다.

- 최초 restore: 실제 두 CUDA 결과와 RNG/model/momentum/lr는 기준과 일치하고 실제보고10건/producer2철회가 남았다. 그러나 동기 시험 도구가 collector outage 동안 실행 관측을 멈춰 중앙 timeout이 terminal observation보다 먼저 처리됐다. **수치 일치는 통합 성공이 아니다.**
- 시험 도구를 독립 실행 agent daemon으로 바꿨다. collector가 Pod 중앙 등록보다 먼저 접근하는 경합을 실패로 단정하던 부분을 CLI2 재시도로 수정했다. 이전 실패의 backlog가 새 stage outage를 유발하지 않도록 stage 시작 때 기존 attempt를 제외한다. 이 마지막 격리 수정은 자동 회귀로 검증했고 이후 live 성공은 아직 없다.
- retry2 restore 양rank는 rendezvous DNS 이름 해석 오류 후 timeout이었다. retry3 save는 같은 오류/지연 뒤 collective가 약39초, state-ready가 약50초에 이르렀고 checkpoint commit 전 할당deadline에 종료됐다. 정확한 DNS publication/cache/네트워크 원인은 미확정이다. 추가 GPU 재시도는 중단했다.
- 중앙 실제보고55건/producer14개, Complete·철회11개다. local producer16개 중5개 미완료를 유지했다. 중앙 credential은 모두 만료/철회 확인 후 teardown에서 local token5개만 제거했고 Complete로 바꾸지 않았다.
- GPU0 저장소/아티팩트Job10개로 두 Complete source의 양rank shard각11,805bytes를 검증·보관했고 별도경로 shard 공개 후exit73→새Pod manifest누락거절을 확인했다. 이는 저장소 프로세스 crash 검사이며 v4 collector+restore 통합 outage 성공이 아니다.
- 모든26 Job/Pod·8 Service와 bootstrap17개를 UID검사 후 정리했다. namespace/PVC2/PV2/Longhornvolume2/StorageClass·전용RBAC 없음, 양SA200→401·localcluster token제거, 양GPUcomputeprocess0, 모든9DB중지를 확인했다. 과거8DB는 열거나 seed/upgrade하지 않았다.

`.local/checkpoint-v020`에 새DB017·journal·실패 포함 원시 결과·artifacts를 보존한다. namespace/token/PVC는 재사용하지 않는다. Complete는 역사적 검증이며 삭제한 시험PVC에서 즉시 복원할 수 있다는 뜻이 아니다.

## 개발 호스트와 실행 클러스터

개발 호스트 `san-Precision-5820-Tower`, Python3.12.10. 실행 cluster는 첨부 `/home/san/.codex/attachments/2f28e0cb-c19f-4be8-a57b-7e2cf3aeeb32/test_cluster.yaml`의 **local** context다. 사용자가 이 cluster를 지정했으므로 대상을 다시 묻지 않는다. 관리자 kubeconfig/token은 출력/Git저장/agent전달하지 않는다.

- kube-system UID `6ed4093c-ef08-4bab-947c-d60283ac91d1`, 직접 API `https://10.1.92.12:6443`, CA hash `9ec55674a2fd95cd13d891b6d19679e6f9dcc80c136076fbc8ab192297b44a86`.
- workstation1 UID `cc37d04e-4cc6-4613-b278-7b1f5ee6bea2`: AMD64/TITAN RTX24GiB/compute7.5/driver610.43.02.
- spark-6bd6 UID `3b7cf6ae-2634-45f6-9296-55f72f24035e`: ARM64/GB10/compute12.1/driver580.95.05. GB10 GPU 메모리 용량은 nvidia-smi N/A였으며 추정하지 않는다.
- 이번 실행 전 두 node UID·Ready/schedulable/GPU1·점유 없음·CA를 재확인했다. 다음에도 점유/상태 확인 후 실행한다.
- 고정 NGC25.09 rank별 digest는 증거/계약에 있다. 기존 image cache로 실행했으며 새 GPU0 warmup이나 이미지 설치는 없었다. PyTorch2.9.0a0+50eac811a6.nv25.09/CUDA13.0/NCCL2.27.7.
- Trainer/Kueue/JobSet 없음 및 Longhorn 존재는 이전 조사 결과다. 이번에는 Longhorn CSI·rank별 RWO 저장소를 재조사하고 실제 mount/복원/프로세스 crash를 검증했다. RWX·RDMA·NetworkPolicy 부정 data-plane·node/API partition·독립 deadline은 미검증이다.

## 반드시 보존할 과거 상태

기존4 DB `.local/postgres`, `.local/cpu-live/postgres`, `.local/gpu-live-v015/postgres`, `.local/gpu-hold-v015/postgres`는011/중지다. `.local/ddp-v016/postgres`는012/중지, `.local/ddp-v017/postgres`는014/중지다. `.local/ddp-v018/postgres`는015/중지다. `.local/checkpoint-v019/postgres`는016/중지다. 새 `.local/checkpoint-v020/postgres`는017/중지다. 아홉 DB의 `pg_ctl status` exit3을 확인했다. schema 번호는 과거 기록이며 기존 DB를 다시 열어 확인한 값이 아니다.

과거 workload `be7a9e87-a61e-49ae-a622-d96917cd53a2`, attempt `4148fac1-7f80-4ace-90aa-ef34338e09a3`의 **Unknown250m/256Mi/open interval**, 조사 `8fe0e082-b569-405f-ab75-210c03e258e9`의 **Open/revision2**를 보존한다. 과거 확정 원장4행(alice CPU12,250,000 / bob7,750,000 millicore-ms /GPU0)도 그대로다. 새 checkpoint/복원 증거로 과거 CPU 종료 시각을 만들지 않는다.

v0.15의8 GPU Job/53,000GPU-ms·μC, v0.16의5 DDP group/10 Job/203,000GPU-ms·μC, v0.17의1 DDP group/2 Job/50,000GPU-ms·μC와 합성 SDK4건은 별도 역사다. v0.18의124,000GPU-ms/μC도 별도 이력이며 v0.20 잔액에 과거 잔액을 합치지 않는다.

## 다음 연속 개발 묶음

1. **G-03d 통합 수용 보완**: GPU 작업을 반복하기 전에 새 전용 GPU0 진단 scope에서 두 node의 Service 생성→Pod IP→Endpoints/EndpointSlice→Pod 내부 DNS 응답을 시간과 UID로 함께 수집한다. 실패 당시 post-terminal empty endpoints만으로 원인을 단정하지 않는다. cluster 공용 DNS/네트워크 설정을 임의 변경하지 않는다.
2. 실제 Pod 등록·terminal observation 지연과 collector 작업의 영향을 계측한다. 현재 독립 실행 daemon·stage별 기존 backlog 격리·실패 증거 보존을 유지한다. 실행 명세 수정이 필요하면 v4를 덮지 말고 v5 계약/관찰자/호환 검사를 같이 추가한다.
3. 원인이 해소된 뒤 새scope·새DB·단기SA·PVC·같은GPU2/60초/내부예산 상한에서 baseline→save→restore와 실제보고/단절/exit73·재전송/철회/lineage/Credit을 한 번에 수용한다. 실패는 별도 기록·정산하고 재시도 예산과 종료 조건을 먼저 고정한다. 기존9DB는 열지 않는다.
4. 그 gate를 통과하면 G-02c node/API partition·late create·orphan fencing·독립 deadline, 다음으로 협조적checkpoint/선점·mandatory 보고·collector전용권한/보존/GC를 연속 구현·검증한다. 일반 template/Trainer/Kueue·실제 멀티노드추론·OIDC/제한kubeconfig·운영복원/부하는 남아 있다.

단계별 종료는 코드+적절한 회귀+실제 gate+정산/정리+진척 기록이다. 개발 host와 실행 cluster를 구분하고, 미확인 정보를 추측하지 않는다.
