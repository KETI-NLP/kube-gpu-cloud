# 다음 세션 인계 상태 — v0.23 수집기 retirement

2026-09-18. **G-03e: 만료·격리·중앙 credential 회수·미확인 backlog 보존·GC를 API/CLI와 장애 복구까지 구현했다.** 현재 기반은 `a92273e`, repo `/home/san/backup/gpu_platform/platform`, main이다. 이번 commit은 `git log -1`로 확인한다.

사용자는 작은 단계마다 진행 여부를 묻지 말고 구현→시험→수정→후속 의존 작업을 연결하도록 요청했다. 승인된 test cluster 개발 범위는 지속한다. Credit은 결제 없는 내부 사용 예산이며 실제 결제 연동은 범위 밖이다.

## 재개 위치와 불변 조건

[진척](development-progress.md) → [현재 계약](collector-retirement-contract.md) → [개발 증거](development-evidence.md)를 읽는다. 원본 handoff README→09→08→07→06→05→10과 A 프롬프트는 보존한다. 원본의 미착수 상태를 현재 상태로 오인하지 않는다.

- 중앙 schema019는 불변 report_retirements만 추가한다. 원래 credential 만료·agent/Pod/epoch pin을 보존하며 revocation과 receipt를 원자 commit한다. migration001~018, SDK와 고정 학습 프로그램은 변경하지 않았다.
- 로컬 Active→Retiring→Retired→Purging→Purged는 실행 상태와 독립이다. Complete와 Expired/Quarantined를 구분한다. 중앙 확인 없는 pending은 보존하고 token은 중앙 receipt 검증 뒤 제거한다.
- 등록 ACK 유실/등록 전 만료도 처리한다. 만료 producer는 expired 전용 transaction으로 이미 철회된 역사만 기록한다. grant/credential 연장·실행 종료·quota/Credit 반환은 하지 않는다.
- GC는 수동이며 local retirement 후24시간·receipt·token NULL·pending0·watermark/hash가 필요하다. clock은 개발 호스트 wall clock이다. registry tombstone과 중앙 보고는 삭제하지 않는다. 운영 retention/대량 pagination/전용 collector SA는 남아 있다.
- 새 API/collector는 schema019를 요구한다. API/worker 중지 후 migration→새 collector 순서이며 mixed-version 운영/다운그레이드는 미지원이다. 과거10DB와 v0.20 실패producer5개를 열거나 전환하지 않았다.
- v0.22 inventory는 여전히 local quarantine이며 중앙 investigation 연동은 다음 묶음이다. 새 create만 막으며 알려진 Stop/관측은 계속한다. 물리 fencing이나 독립 deadline으로 표현하지 않는다.

## 이번 검증과 보존

임시 PostgreSQL, fixture Pod 로그, 실제 loopback HTTP 및 별도 CLI 프로세스로 검증했다. 만료/24시간 경과는 테스트 시각 주입이며 실제 장시간 클러스터 관측이 아니다. 실행 중 GPU2 예약과180,000μC hold 보존을 임시 DB에서 확인했다. 실제 cluster 호출/자원 생성/CPU·GPU Job/패키지 설치는0이다. 신규 영속 DB도 만들지 않았다.

전체476개 회귀가645.26초에 통과했다. 정적 검사·6wheel 대조·원본11hash/요구268행 검사는 [개발 증거](development-evidence.md)에 기록한다. 원시 검사 로그와 checksum은 `.local/collector-v023`에 보존한다. 다음 GPU 시험 전 원격 상태·점유를 다시 확인해야 한다.

## 개발 호스트와 실행 클러스터 — GPU 상세는 v0.21 이력

개발 호스트 `san-Precision-5820-Tower`, Python3.12.10. 실행 cluster는 첨부 `/home/san/.codex/attachments/2f28e0cb-c19f-4be8-a57b-7e2cf3aeeb32/test_cluster.yaml`의 **local** context다. 사용자가 이 cluster를 지정했으므로 대상을 다시 묻지 않는다. 관리자 kubeconfig/token은 출력/Git저장/agent전달하지 않는다.

- kube-system UID `6ed4093c-ef08-4bab-947c-d60283ac91d1`, 직접 API `https://10.1.92.12:6443`, CA hash `9ec55674a2fd95cd13d891b6d19679e6f9dcc80c136076fbc8ab192297b44a86`.
- workstation1 UID `cc37d04e-4cc6-4613-b278-7b1f5ee6bea2`: AMD64/TITAN RTX24GiB/compute7.5/driver610.43.02.
- spark-6bd6 UID `3b7cf6ae-2634-45f6-9296-55f72f24035e`: ARM64/GB10/compute12.1/driver580.95.05. GB10 GPU 메모리 용량은 nvidia-smi N/A였으며 추정하지 않는다.
- 드라이버/기능 상세와 GPU 점유 없음은 v0.21 실측 기록이다. v0.22는 두 node UID/Ready 목록과 CPU 대상 workstation1의 UID/Ready/schedulable·image cache·CA를 확인했으며 GPU 점유를 다시 측정하지 않았다. 다음 GPU 시험 전에 점유/상태를 확인한다.
- 고정 NGC25.09 rank별 digest는 증거/계약에 있다. 기존 image cache로 실행했으며 새 GPU0 warmup이나 이미지 설치는 없었다. PyTorch2.9.0a0+50eac811a6.nv25.09/CUDA13.0/NCCL2.27.7.
- Trainer/Kueue/JobSet 없음 및 Longhorn 존재는 이전 조사 결과다. v0.21에서 Longhorn CSI·rank별 RWO 저장소를 재조사하고 실제 mount/복원/프로세스 crash를 검증했다. RWX·RDMA·NetworkPolicy 부정 data-plane·node/API partition·독립 deadline은 미검증이다.

## 반드시 보존할 과거 상태

기존4 DB `.local/postgres`, `.local/cpu-live/postgres`, `.local/gpu-live-v015/postgres`, `.local/gpu-hold-v015/postgres`는011/중지다. `.local/ddp-v016/postgres`는012/중지, `.local/ddp-v017/postgres`는014/중지다. `.local/ddp-v018/postgres`는015/중지다. `.local/checkpoint-v019/postgres`는016/중지다. `.local/checkpoint-v020/postgres`는017/중지다. 새 `.local/checkpoint-v021/postgres`는018/중지다. v0.22에서 열 DB의 `pg_ctl status` exit3을 확인했다. v0.23에서도 상태 조회로 모두 exit3을 재확인했으며 schema/내용을 읽기 위해 열지 않았다. schema 번호는 과거 기록이며 기존 DB를 다시 열어 확인한 값이 아니다.

과거 workload `be7a9e87-a61e-49ae-a622-d96917cd53a2`, attempt `4148fac1-7f80-4ace-90aa-ef34338e09a3`의 **Unknown250m/256Mi/open interval**, 조사 `8fe0e082-b569-405f-ab75-210c03e258e9`의 **Open/revision2**를 보존한다. 과거 확정 원장4행(alice CPU12,250,000 / bob7,750,000 millicore-ms /GPU0)도 그대로다. 새 checkpoint/복원 증거로 과거 CPU 종료 시각을 만들지 않는다.

v0.15의8 GPU Job/53,000GPU-ms·μC, v0.16의5 DDP group/10 Job/203,000GPU-ms·μC, v0.17의1 DDP group/2 Job/50,000GPU-ms·μC와 합성 SDK4건은 별도 역사다. v0.18의124,000GPU-ms/μC도 별도 이력이며 v0.21 잔액에 과거 잔액을 합치지 않는다.

## 다음 연속 구현 묶음

1. **G-02c inventory 중앙 조사 연동**: local namespace scope·scan digest·문제 목록을 중앙 investigation과 연결한다. 현재 권한·감사·검토 revision CAS·scope 해제 명령/ACK를 설계→구현→시험한다. 바뀐 scan/철회된 권한/중복·역순·응답 유실에서 오해제가 없어야 한다. 중앙 승인만으로 과거 Unknown/예약/hold를 해제하지 않는다.
2. **후속 실제 수용**: 새 scope·새 DB(중앙 여정일 때)·고정 UID·단기 SA·명시적 자원/시간/Credit 예산으로 시험한다. 실제 partition·admission/writer fencing·독립 deadline 공급자는 별도 gate다. 종료 증명 불가 시 Unknown/예약/hold를 보존한다. 공용 DNS/타 작업/과거10DB는 변경하지 않는다.
3. 이후 협조적 checkpoint/선점·mandatory 보고·일반 Trainer/Kueue·실제 멀티노드 추론·제한 kubeconfig/OIDC·운영 복원/부하를 이어간다. G-03e 운영 확장은 전용 collector 신원·장기 retention·bounded tombstone 조회다.

전체 제품 완료율은 테스트 수로 환산하지 않는다. 기능마다 진행 여부를 재확인하지 않는다.
