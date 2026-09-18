# 다음 세션 인계 상태 — v0.24 중앙 inventory

2026-09-18. **G-02c 중앙 scope 조사·권한 검토·agent ACK 기반 격리 해제를 구현했다.** 기반 `fe3d7c8`, repo `/home/san/backup/gpu_platform/platform`, main. 이번 commit은 `git log -1`로 확인한다. 작은 기능마다 진행 승인을 묻지 말고 구현→시험→수정→후속 의존 작업을 연결한다. Credit은 결제 없는 내부 사용 예산이다.

## 재개 위치와 불변 조건

[진척](development-progress.md) → [현재 계약](inventory-control-contract.md) → [개발 증거](development-evidence.md)를 읽는다. 원본 handoff README→09→08→07→06→05→10과 A 프롬프트를 보존한다. 원본의 미착수 표현을 현행 상태로 오인하지 않는다.

- schema020에 scope/request/decision/event를 추가했다. 중앙 scope는 Quarantined→ClearRequested→Clear이며 기존 attempt 조사/Recovered·회계 반환과 독립이다. orphan에 가짜 attempt를 만들지 않는다.
- local `manage-inventory`를 먼저 내구 적용하고 admin `agent inventory-bind`로 namespace UID를 고정한다. 기존 scope를 자동 전환하지 않는다. 중앙 관리에서는 local clear-quarantine이 거절된다. 새 scope는 최초 깨끗한 scan도 검토해야 한다.
- 연속 scan seq·동일 body ACK·semantic digest·revision CAS를 적용한다. scan freshness와 대기 검토는 각각 중앙 기준60초다. 현재 관리자 활성/role/revision을 poll·ACK·신규 Authorize에서 확인한다. ACK 유실 후 과거 Accepted를 받아도 현재 permit이 없으면 열지 않는다.
- 중앙 Clear는 권한 확정이고 물리 적용 완료 증거가 아니다. local gate는 내구 receipt와 현재 poll permit이 함께 필요하다. 다른 actor를 막는 admission/writer fencing·독립 deadline은 미구현이다.
- scope 제어 장애 중 신규 create를 막되 수신한 Stop·refresh·관측 전송을 계속한다. 관리 오류는 local status의 inventory_control.last_error에 남고 run --once는2로 끝난다. quota/usage/Credit에 손대지 않는다.
- local status/관리 CLI는 daemon을 정지한 뒤 같은 directory/config의 single writer lock으로 실행한다. 모드 해제/namespace rebind/identity 재발급은 미지원이다. OS 소유자가 journal을 편집하는 것까지 차단하는 보안 경계는 아니다.
- migration001~019·고정 SDK/학습 프로그램은 보존했다. 새 서버는020을 요구한다. API/worker 중지→migration→새 agent 순서이며 mixed-version/downgrade는 미지원이다. 과거10DB/v0.20 실패producer는 자동 개방/전환/정리하지 않는다.

## 이번 검증과 보존

임시 PostgreSQL과 Kubernetes fixture로 구현했다. 실제 loopback HTTP 서버·별도 CLI 프로세스 여정과 local 관리 CLI를 검증했다. 관련106개 검사가104.58초에 통과했다. GPU2 예약·180,000μC hold·잔액/원장/구간이 scope 격리/해제 전후 불변이다. 실제 cluster 호출/CPU·GPU Job/클러스터 설치/새 영속 DB는0이다. 전체509개가733.71초에 통과했다. 그 실행 시작 뒤 추가한 scope 응답 pin 보강은 최종 관련78개(106.03초)로 재검증했다. 패키징·보존 결과는 [개발 증거](development-evidence.md)를 따른다. 원시 검사 로그는 `.local/inventory-v024`에 남긴다.

## 개발 호스트와 실행 클러스터 — GPU 상세는 v0.21 이력

개발 호스트 `san-Precision-5820-Tower`, Python3.12.10. 실행 cluster는 첨부 `/home/san/.codex/attachments/2f28e0cb-c19f-4be8-a57b-7e2cf3aeeb32/test_cluster.yaml`의 **local** context다. 사용자가 이 cluster를 지정했으므로 대상을 다시 묻지 않는다. 관리자 kubeconfig/token은 출력/Git저장/agent전달하지 않는다.

- kube-system UID `6ed4093c-ef08-4bab-947c-d60283ac91d1`, 직접 API `https://10.1.92.12:6443`, CA hash `9ec55674a2fd95cd13d891b6d19679e6f9dcc80c136076fbc8ab192297b44a86`.
- workstation1 UID `cc37d04e-4cc6-4613-b278-7b1f5ee6bea2`: AMD64/TITAN RTX24GiB/compute7.5/driver610.43.02.
- spark-6bd6 UID `3b7cf6ae-2634-45f6-9296-55f72f24035e`: ARM64/GB10/compute12.1/driver580.95.05. GB10 GPU 메모리 용량은 nvidia-smi N/A였으며 추정하지 않는다.
- 드라이버/기능 상세와 GPU 점유 없음은 v0.21 실측 기록이다. v0.22는 두 node UID/Ready 목록과 CPU 대상 workstation1의 UID/Ready/schedulable·image cache·CA를 확인했으며 GPU 점유를 다시 측정하지 않았다. 다음 GPU 시험 전에 점유/상태를 확인한다.
- 고정 NGC25.09 rank별 digest는 증거/계약에 있다. 기존 image cache로 실행했으며 새 GPU0 warmup이나 이미지 설치는 없었다. PyTorch2.9.0a0+50eac811a6.nv25.09/CUDA13.0/NCCL2.27.7.
- Trainer/Kueue/JobSet 없음 및 Longhorn 존재는 이전 조사 결과다. v0.21에서 Longhorn CSI·rank별 RWO 저장소를 재조사하고 실제 mount/복원/프로세스 crash를 검증했다. RWX·RDMA·NetworkPolicy 부정 data-plane·node/API partition·독립 deadline은 미검증이다.

## 반드시 보존할 과거 상태

기존4 DB `.local/postgres`, `.local/cpu-live/postgres`, `.local/gpu-live-v015/postgres`, `.local/gpu-hold-v015/postgres`는011/중지다. `.local/ddp-v016/postgres`는012/중지, `.local/ddp-v017/postgres`는014/중지다. `.local/ddp-v018/postgres`는015/중지다. `.local/checkpoint-v019/postgres`는016/중지다. `.local/checkpoint-v020/postgres`는017/중지다. 새 `.local/checkpoint-v021/postgres`는018/중지다. v0.22에서 열 DB의 `pg_ctl status` exit3을 확인했다. v0.23/v0.24에서도 상태 조회로 모두 exit3을 재확인했으며 schema/내용을 읽기 위해 열지 않았다. schema 번호는 과거 기록이며 기존 DB를 다시 열어 확인한 값이 아니다.

과거 workload `be7a9e87-a61e-49ae-a622-d96917cd53a2`, attempt `4148fac1-7f80-4ace-90aa-ef34338e09a3`의 **Unknown250m/256Mi/open interval**, 조사 `8fe0e082-b569-405f-ab75-210c03e258e9`의 **Open/revision2**를 보존한다. 과거 확정 원장4행(alice CPU12,250,000 / bob7,750,000 millicore-ms /GPU0)도 그대로다. 새 checkpoint/복원 증거로 과거 CPU 종료 시각을 만들지 않는다.

v0.15의8 GPU Job/53,000GPU-ms·μC, v0.16의5 DDP group/10 Job/203,000GPU-ms·μC, v0.17의1 DDP group/2 Job/50,000GPU-ms·μC와 합성 SDK4건은 별도 역사다. v0.18의124,000GPU-ms/μC도 별도 이력이며 v0.21 잔액에 과거 잔액을 합치지 않는다.

## 다음 연속 구현 묶음

1. **G-02c 새 CPU scope 실제 중앙 여정 검증**: 승인된 test cluster 상태를 읽기 전용 재확인한 뒤 새 GPU0 scope/새 중앙 DB·고정 UID·단기 SA·작업/시간/Credit 예산을 준비한다. bind→scan→자기 suspended orphan 발견→신규 create 차단→UID-safe 정리→관리자 검토/agent receipt→정상 실행/종료·정산/정리·SA 철회를 한 여정으로 검증한다. 과거10DB·공용 DNS·타 작업은 변경하지 않는다.
2. scope/attempt 조사 연결·중앙 관리의 운영 권한을 이어간다. 현재 policy_admin은 개발 profile 권한이며 OIDC/독립 inventory.review 권한을 대신하지 않는다. 실제 partition·물리 fencing·독립 deadline 공급자는 별도 gate다. 반환을 증명하지 못하면 Unknown/예약/hold를 유지한다.
3. 이후 협조적 checkpoint/선점·mandatory 보고·일반 Trainer/Kueue·실제 멀티노드 추론·제한 kubeconfig/OIDC·운영 복원/부하가 남는다. G-03e의 전용 collector 신원·장기 retention·bounded tombstone 조회도 후속이다.

전체 개발 완료율을 테스트 수로 환산하지 않는다. 사용자는 승인 범위 안에서 연속 구현과 검증을 원한다.
