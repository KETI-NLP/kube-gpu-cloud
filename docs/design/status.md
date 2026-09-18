# 다음 세션 인계 상태 — v0.25 실제 중앙 inventory

2026-09-18. **G-02c 중앙 inventory의 실제 CPU scope 여정을 통과했다.** 기반 `0fc772c`, repo `/home/san/backup/gpu_platform/platform`, main. 이번 commit은 `git log -1`로 확인한다. 작은 기능마다 진행 승인을 묻지 말고 구현→시험→수정→후속 의존 작업을 연결한다. Credit은 결제 없는 내부 사용 예산이다.

## 재개 위치와 불변 조건

[진척](development-progress.md) → [현재 실제 검증 계약](inventory-live-contract.md) → [중앙 제어 계약](inventory-control-contract.md) → [개발 증거](development-evidence.md)를 읽는다. 원본 handoff README→09→08→07→06→05→10과 A 프롬프트를 보존한다. 원본의 미착수 표현을 현행 상태로 오인하지 않는다.

- schema020 scope와 attempt 조사/Recovered·회계 반환은 독립이다. orphan에 가짜 attempt를 만들지 않는다. scope/attempt의 명시적 연결은 다음 구현이다.
- local manage-inventory→admin bind 순서로 opt-in하고 namespace UID를 고정한다. 중앙 관리에서 local clear는 금지다. 해제는 최신 scan·관리자 revision/digest CAS·현재 권한·내구 agent receipt와 현재 permit이 모두 필요하다.
- 중앙 Clear는 권한 commit이며 물리 적용/자원 반환 증거가 아니다. Stop은 inventory 요청보다 먼저 처리한다. 격리 해제는 quota/usage/Credit을 바꾸지 않는다.
- worker는 typed Problem.code를 outbox에 남겨 InventoryQuarantined 등 차단 사유를 구별한다. raw exception text는 저장하지 않는다.
- SDK/고정 학습 프로그램·migration001~020은 보존했다. 이번 새 migration/API 모양 변경은 없다. mixed-version·downgrade·자동 rebind/mode-off는 지원하지 않는다.

## 완료한 실제 검증과 정리

새 `.local/inventory-v025` DB/schema020, namespace `gpu-platform-dev-p-inventory-v025`/UID `15abc804-925f-4633-9b1a-393bc8e2833a`에서 GPU0 CPU Job1개+suspended orphan1개를 검증했다. bind→scan→orphan→실제 Authorize 차단/검토409→UID 삭제→검토/중앙 ACK 응답 유실→같은 journal 재개→실제 실행/취소/정산→Job/Pod/SA 철회까지 통과했다. fault는 요청 응답 한 번의 유실이며 node/network partition이나 프로세스 kill이 아니다.

CPU250m/256Mi 실제 할당12초,3,000,000millicore-ms와12,000μC가 일치했다. 새 grant200,000μC 중 잔액188,000μC, hold/예약/열린 구간0, reconciliation consistent=true다. 검토/ACK 전후 회계 테이블은 불변이다. 기존 잔액/시험과 합치지 않는다.

이번10개 준비 자원·namespace·전용 RBAC/SA를 UID로 확인해 철거했고 SA200→401과 토큰 파일 제거를 검증했다. 새 DB/API/worker는 중지했고 원시 결과/journal은 보존했다. 과거10DB도 상태 조회만으로 모두exit3을 확인했으며 열지 않았다. `validate_inventory_live.py`는 기존 directory 재실행을 거절한다. 추가 실제 검증은 새 scope/새 directory가 필요하다.

대상13개 검사 통과(3.27초), static/OpenAPI·6wheel/146파일 일치·34고정파일/원본11hash/268요구 보존을 확인했다. 최종 소스의 전체521개가701.84초에 통과했다(기존 Starlette/httpx/AnyIO 경고2개). 겹치는 대상 검사는 합산하지 않는다.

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

기존4 DB `.local/postgres`, `.local/cpu-live/postgres`, `.local/gpu-live-v015/postgres`, `.local/gpu-hold-v015/postgres`는011/중지다. `.local/ddp-v016/postgres`는012/중지, `.local/ddp-v017/postgres`는014/중지다. `.local/ddp-v018/postgres`는015/중지다. `.local/checkpoint-v019/postgres`는016/중지다. `.local/checkpoint-v020/postgres`는017/중지다. 새 `.local/checkpoint-v021/postgres`는018/중지다. v0.22에서 열 DB의 `pg_ctl status` exit3을 확인했다. v0.23/v0.24/v0.25에서도 상태 조회로 모두 exit3을 재확인했으며 schema/내용을 읽기 위해 열지 않았다. schema 번호는 과거 기록이며 기존 DB를 다시 열어 확인한 값이 아니다.

과거 workload `be7a9e87-a61e-49ae-a622-d96917cd53a2`, attempt `4148fac1-7f80-4ace-90aa-ef34338e09a3`의 **Unknown250m/256Mi/open interval**, 조사 `8fe0e082-b569-405f-ab75-210c03e258e9`의 **Open/revision2**를 보존한다. 과거 확정 원장4행(alice CPU12,250,000 / bob7,750,000 millicore-ms /GPU0)도 그대로다. 새 checkpoint/복원 증거로 과거 CPU 종료 시각을 만들지 않는다.

v0.15의8 GPU Job/53,000GPU-ms·μC, v0.16의5 DDP group/10 Job/203,000GPU-ms·μC, v0.17의1 DDP group/2 Job/50,000GPU-ms·μC와 합성 SDK4건은 별도 역사다. v0.18의124,000GPU-ms/μC도 별도 이력이며 v0.21 잔액에 과거 잔액을 합치지 않는다.

## 다음 연속 구현 묶음

1. **G-02d scope/attempt 사건 연결과 통합 조사 조회**: scope에 포함된 known attempt와 기존 investigation을 tenant/project/source/namespace UID로 검증해 연결한다. orphan은 별도 scope 증거로 남긴다. scope timeline과 attempt diagnostics에서 서로 추적할 API/CLI·pagination을 설계/구현한다. immutable 증거/감사·권한·멱등성·경합 시험과 quota/Credit 불변을 검증한다. 연결 추가가 Recovered나 release를 자동 생성하면 안 된다.
2. 운영 inventory.review 권한·OIDC와 제한 kubeconfig/AccessLease를 연결한다. 현재 policy_admin은 개발 profile 권한이다. admission/writer fencing·독립 deadline/실제 partition은 별도 gate이며 반환 증거가 없으면 Unknown/예약/hold를 유지한다.
3. 이후 협조적 checkpoint/선점·mandatory 보고·일반 Trainer/Kueue·실제 멀티노드 추론·운영 복원/부하가 남는다. G-03e 전용 collector 신원·장기 retention·bounded tombstone 조회도 후속이다.

전체 개발 완료율을 테스트 수로 환산하지 않는다. 사용자는 승인 범위 안에서 연속 구현과 검증을 원한다.
