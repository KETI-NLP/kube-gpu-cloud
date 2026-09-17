# 다음 세션 인계 상태 — v0.22 agent 장애 경계

2026-09-17. **연결 장애·늦은 create·취소/중복 batch·orphan inventory·생성 격리·local 검토 CLI를 한 묶음으로 구현했다.** v0.21 고정 DDP checkpoint/보고 수용은 유지한다. 구현→회귀→GPU0 실제 시험→정리→문서화를 이어갔으며 node partition·독립 물리 deadline·운영 fencing은 통과 처리하지 않았다.

사용자는 작은 단계마다 진행 여부를 묻지 말고 구현·시험·수정과 다음 의존 작업을 연속 진행하도록 명시했다. 승인된 test cluster의 개발/검증/정리 범위는 지속한다. Credit은 결제 없는 내부 사용 예산이다. repo `/home/san/backup/gpu_platform/platform`, main, 기반 `1f94d8a`; 이번 commit은 `git log -1`로 확인한다.

## 재개 위치와 불변 조건

[진척](development-progress.md) → [현재 계약](failure-boundaries-contract.md) → [구현·시험 증거](development-evidence.md) → [실제 증거](../evidence/failure-boundaries-2026-09-17.json)를 읽는다. 원본 handoff README→09→08→07→06→05→10과 A 프롬프트는 보존돼 있으며 현행 구현은 이 인계가 최신이다.

- 실제 daemon의 inventory는 매 poll에 실행한다. scan_complete=false를 먼저 내구 저장한 뒤 전용 namespace의 Job/Pod(DDP Service 포함)를 bounded relist한다. 미등록 객체·UID/spec 충돌·알려진 Job/Pod/Service 누락·반환 뒤 새 Pod는 local namespace quarantine을 유지한다.
- quarantine은 **이 agent의 새 create**만 막는다. 다른 actor의 생성/물리 node 재사용을 막는 admission/taint 기능이 아니다. 알려진 실행의 Stop/관측/반환을 계속한다. 현재 중앙 investigation API에 inventory를 전송하지 않는다.
- direct library CpuJournal의 기본 inventory=false는 기존 fixture/adapter 호환이며 실제 daemon은 true다. 새 실제 도구에도 명시적으로 true를 사용한다. startup/reconnect 전체 owner graph를 제공하는 일반 runtime은 아니다.
- batch는 외부 변경 전에 모든 명령 intent를 기록한다. 동일 batch의 높은 generation Stop은 Authorize의 생성을 막는다. Job GET/POST/relist 뒤 시각을 다시 읽고, 늦게 확보한 UID에 stop을 요청한다. deadline/grant를 늘리지 않고 POST 재시도를 하지 않는다.
- DDP Service POST 유실 뒤 UID가 없더라도 취소만으로 조기 반환하지 않는다. 같은 Service GET/UID 회수·모든 rank 종료 후 정리한다.
- local status/inventory/clear-quarantine CLI를 추가했다. local snapshot digest+새 문제0 scan+이유가 해제 조건이다. 원격 객체 자동 삭제/채택, 원장 수동 종료, 중앙 권한 승격은 없다. CLI는 같은 journal의 daemon을 정지한 뒤 single-writer lock으로 실행한다.
- migration001~018/embedded workload/SDK/template v1~v5 명세는 불변이다. 새 migration/API/의존성은 없다. 다음 중앙 schema 변경은019부터. 원본11hash·요구268행 유지.

## 이번 실제 검증과 종료 상태

새 scope `gpu-platform-dev-p-fault-v022`, namespace UID `29c2e1d7-129a-4fb9-ba81-ae3330f2708a`. 실행CPU Job2개+suspended orphan1개, GPU0, 자동retry0. 기존 Python CPU image는 node 캐시 목록에 없어서 bootstrap 전 중단했고, 확인한 기존 NGC25.09 AMD64 digest의 Python sleep 프로그램만 사용했다. image 설치/새 GPU 실행은 없었다.

- orphan scan→신규 create0→운영 시험 도구의 UID 삭제→자동해제 안 됨→검토해제.
- POST 실제 성공 뒤 agent 응답 유실→API 요청 차단 상태 Stop tombstone→journal 재시작→같은 Job UID 회수/POST 총1회→종료 증거/정리.
- 중앙 요청 장애 주입 중 로컬 deadline/증거 spool 유지→TimedOut/반환. GPU0 실제 할당8초+10초, 합계4,500,000 CPU millicore-ms. **5초 grant가 종료 정리까지10초 할당**됐으므로 물리 hard deadline/소비 상한으로 주장하지 않는다.
- 이는 agent 요청 wrapper의 장애 주입이며 클러스터 network/node partition이 아니다. 실제 여정은 중앙 API/DB/Credit을 사용하지 않았다. 원장 posting0이며 Credit·quota 불변은 별도 임시 DB 통합 검증에서 확인했다.
- 두 실행Job/Pod와 orphan 및 bootstrap10개를 정리했다. namespace/cluster RBAC 부재, 실행SA200→401·local execution.token 제거 확인. `.local/fault-v022`의 journal·원시 증거는 보존한다. 새 영속DB는 없고 과거10DB는 모두 중지/미개방이다.
- 전체433개 회귀580.17초 통과 후 최종 보강을 관련89개72.10초로 재검증했다. 새7개를 포함한 현재 수집은440개다. ruff164·mypy117·OpenAPI·6wheel/135항목·문서/불변파일 검사를 통과했다. [개발 증거](development-evidence.md)의 중복/버전 구분을 따른다.

## 개발 호스트와 실행 클러스터 — GPU 상세는 v0.21 이력

개발 호스트 `san-Precision-5820-Tower`, Python3.12.10. 실행 cluster는 첨부 `/home/san/.codex/attachments/2f28e0cb-c19f-4be8-a57b-7e2cf3aeeb32/test_cluster.yaml`의 **local** context다. 사용자가 이 cluster를 지정했으므로 대상을 다시 묻지 않는다. 관리자 kubeconfig/token은 출력/Git저장/agent전달하지 않는다.

- kube-system UID `6ed4093c-ef08-4bab-947c-d60283ac91d1`, 직접 API `https://10.1.92.12:6443`, CA hash `9ec55674a2fd95cd13d891b6d19679e6f9dcc80c136076fbc8ab192297b44a86`.
- workstation1 UID `cc37d04e-4cc6-4613-b278-7b1f5ee6bea2`: AMD64/TITAN RTX24GiB/compute7.5/driver610.43.02.
- spark-6bd6 UID `3b7cf6ae-2634-45f6-9296-55f72f24035e`: ARM64/GB10/compute12.1/driver580.95.05. GB10 GPU 메모리 용량은 nvidia-smi N/A였으며 추정하지 않는다.
- 드라이버/기능 상세와 GPU 점유 없음은 v0.21 실측 기록이다. v0.22는 두 node UID/Ready 목록과 CPU 대상 workstation1의 UID/Ready/schedulable·image cache·CA를 확인했으며 GPU 점유를 다시 측정하지 않았다. 다음 GPU 시험 전에 점유/상태를 확인한다.
- 고정 NGC25.09 rank별 digest는 증거/계약에 있다. 기존 image cache로 실행했으며 새 GPU0 warmup이나 이미지 설치는 없었다. PyTorch2.9.0a0+50eac811a6.nv25.09/CUDA13.0/NCCL2.27.7.
- Trainer/Kueue/JobSet 없음 및 Longhorn 존재는 이전 조사 결과다. v0.21에서 Longhorn CSI·rank별 RWO 저장소를 재조사하고 실제 mount/복원/프로세스 crash를 검증했다. RWX·RDMA·NetworkPolicy 부정 data-plane·node/API partition·독립 deadline은 미검증이다.

## 반드시 보존할 과거 상태

기존4 DB `.local/postgres`, `.local/cpu-live/postgres`, `.local/gpu-live-v015/postgres`, `.local/gpu-hold-v015/postgres`는011/중지다. `.local/ddp-v016/postgres`는012/중지, `.local/ddp-v017/postgres`는014/중지다. `.local/ddp-v018/postgres`는015/중지다. `.local/checkpoint-v019/postgres`는016/중지다. `.local/checkpoint-v020/postgres`는017/중지다. 새 `.local/checkpoint-v021/postgres`는018/중지다. 열 DB의 `pg_ctl status` exit3을 확인했다. schema 번호는 과거 기록이며 기존 DB를 다시 열어 확인한 값이 아니다.

과거 workload `be7a9e87-a61e-49ae-a622-d96917cd53a2`, attempt `4148fac1-7f80-4ace-90aa-ef34338e09a3`의 **Unknown250m/256Mi/open interval**, 조사 `8fe0e082-b569-405f-ab75-210c03e258e9`의 **Open/revision2**를 보존한다. 과거 확정 원장4행(alice CPU12,250,000 / bob7,750,000 millicore-ms /GPU0)도 그대로다. 새 checkpoint/복원 증거로 과거 CPU 종료 시각을 만들지 않는다.

v0.15의8 GPU Job/53,000GPU-ms·μC, v0.16의5 DDP group/10 Job/203,000GPU-ms·μC, v0.17의1 DDP group/2 Job/50,000GPU-ms·μC와 합성 SDK4건은 별도 역사다. v0.18의124,000GPU-ms/μC도 별도 이력이며 v0.21 잔액에 과거 잔액을 합치지 않는다.

## 다음 연속 구현 묶음

1. **G-03e collector 만료/격리/GC**: 기존 `checkpoint_collector.py`·`report_relay.py`·producer DB/API를 대조해 Complete와 Expired/Quarantined를 분리한다. 미완료 backlog·seq/ACK 보존, credential retirement, bounded replay·GC 정책, 권한·CLI·migration019 upgrade·늦은 ACK 시험을 연결한다. v0.20 실패producer5개를 성공/Complete로 바꾸거나 과거DB를 자동 열지 않는다.
2. **G-02c inventory 운영화**: local fault/격리 상태를 중앙 investigation과 연결하고 권한·감사·검토 CAS·scope 해제 API를 설계/구현한다. 이번 local CLI가 중앙 OIDC/RBAC를 대신한다고 표현하지 않는다. 실제 gate는 node/API network partition·늦은 commit을 막는 admission/writer fencing·독립 deadline 공급자가 필요하다.
3. 실제 후속 검증은 새scope·새DB(중앙 API 여정일 때)·고정UID·단기SA·명시적작업/시간/Credit 예산으로 진행한다. 범위 내 구현→시험→실측→정산/정리→인계를 이어간다. 종료 증명 불가 시 Unknown/예약/hold를 보존한다. 공용DNS/타 작업/과거10DB를 변경하지 않는다.

이후 협조적checkpoint/선점·mandatory 보고·일반runtime/Trainer/Kueue·실제 멀티노드 추론·제한 kubeconfig/OIDC·운영 복원/부하가 남는다. 기능마다 진행 여부를 재확인하지 않는다.
