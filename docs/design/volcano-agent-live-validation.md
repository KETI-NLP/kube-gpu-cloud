# Volcano 학습 agent·GPU 수용 결과 — v0.52

2026-09-19 KST, 기반 d6b20b5. [설치·실행 검토](volcano-agent-live-review.md), [실측 JSON](../evidence/volcano-agent-live-2026-09-19.json), [다음 인계](status.md)를 함께 읽는다.

## 구현과 실제 수용

T-VOL-03b의 재현 가능한 bootstrap15개·실제 SA 권한·UID 설정과 T-VOL-03c의 정상/실행 중 취소를 연결했다. [scope 준비기](../../scripts/training_volcano_scope.py)는 plan 검토 후 이름 충돌 거절·서버 dry-run·생성 UID 기록·15분 SA token·quota/network 경계를 구성한다. [수용 도구](../../scripts/validate_volcano_agent_live.py)는 별도 프로세스의 API·CLI·worker·agent와 새 PostgreSQL을 사용한다. render_scope는 namespace/Queue UID가 생기기 전에 RBAC를 생성하되 가짜 UID를 만들지 않는다.

개발 호스트 `san-Precision-5820-Tower`와 실행 test_cluster/local을 구분한다. cluster UID `6ed4093c-ef08-4bab-947c-d60283ac91d1`, workstation1/amd64·spark-6bd6/arm64의 기존 UID·Ready/압력·캐시 이미지·가용 resource request와 기존 controller4개를 재확인했다. workstation2는 시험에서 제외했다. 새 CRD/controller/webhook/host 설치와 모델 다운로드는 없다.

agent-execution 실제 token으로27개 SSAR과4개 실제 HTTP 요청을 검사했다. 자기 namespace의 Job/PodGroup 제어·Service list·자기 Queue get은 허용, 다른 namespace/Queue·Queue 변경·Secret·token 발급·Pod exec·RBAC 쓰기·workstation2 get은 거절됐다. workload SA에는 위 권한을 바인딩하지 않았다.

| 실행 | 실제 결과 | GPU-ms / μC | 정리·예약 |
|---|---|---:|---|
| 정상 학습 | 양 rank world_size2, weights[1.75,1.75], 동일 torch 버전 | 11,000 / 11,000 | Finished/Succeeded·ReleaseVerified, Job/Pod/Service/PodGroup0 |
| 실행 전 만료 | inventory 오류로 시작창 만료, Job0/Pod0, 취소 주입 없음 | 0 / 0 | Finished/Cancelled·ReleaseVerified. 실행 중 취소 수용으로 세지 않음 |
| 수정 후 실행 중 취소 | 양 Pod Running 뒤 API cancel, Stopping→Finished/Cancelled | 10,000 / 10,000 | ReleaseVerified, Job/Pod/Service/PodGroup0 |

성공 시험 DB의 총 청구21,000μC, 잔여979,000μC, hold0, reserved GPU/CPU/RAM0이며 reconciliation consistent다. 계상은 기존 실험용 Kubernetes API의 PodScheduled→terminal 관측 기준이다. 독립 node GPU 반환·운영 deadline 보장을 수용한 것이 아니다. 각각 원래60초 승인 한도를 유지했으며 시작창이나 deadline을 연장하지 않았다.

## 실제로 발견하고 수정한 두 호환성 문제

1. Volcano rank의 Pod finalizer 배열 완전 일치 검사가 native Job tracking finalizer를 거절했다. `batch.kubernetes.io/job-tracking`의 추가/제거와 finalizer 순서만 허용하며 플랫폼 evidence finalizer 누락·중복·외부 항목은 여전히 거절한다. 같은 rank1 생성 차단을 수정 전 시험으로 재현했다. 첫 실패 당시 원본 Pod 응답은 없어 해당 시점 원인의 직접 증명과 이 재현을 구분한다. 수정 후 정상 두 rank 실행을 실제 확인했다.
2. core ServiceList 항목은 실제 응답에서 apiVersion/kind가 생략됐고 inventory가 이를 SpecConflict로 판단했다. 해당 Service endpoint에서 누락된 필드만 보충한다. 명시된 잘못된 kind/version·UID/owner/spec 충돌은 거절한다. 원래 격리 상태를 자동으로 무시하지 않았으며, issues0 재검사와 공개 local quarantine 검토 기록을 남긴 뒤 해제했다.

두 수정 모두 기존 DDP runtime/profile·migration·회계 규칙을 변경하지 않는다. generic Service inventory 수정은 기존 DDP·inventory·장애 경계 회귀까지 검증한다. 정상/취소와 권한 검사 원본은 `.local/serving-v052`, wheel은 `.local/wheels-v052`다. 관련 고유276시험(확대275개와 최신 scope39개, 중복38개)·ruff/format331파일·제품 mypy218소스/새 script2개·6wheel/261자료·고정45파일을 통과했다. 상세 결과는 [증거](../evidence/volcano-agent-live-2026-09-19.json)를 따른다. 전체1,815개는 수집 수이며 전체 재실행 결과로 표시하지 않는다.

## 최초 실패 보존과 운영상 남은 문제

**후속 v0.53:** 아래 보존 사건은 [미배치 취소 복구](volcano-nonexecution-recovery.md)로 해결했다. 이 절의 Held/잔여 자원은 v0.52 당시 기록이다.

첫 GPU 시도는 normal 수용 timeout으로 실패했다. namespace `gpu-platform-dev-p-voltrain-5219b012ab`에 다음 자원을 **아직 보존**한다. 성공 scope의 정리와 혼동하지 않는다.

| 대상 | 관측·상태 |
|---|---|
| workload / attempt | 2beaf7a0-a7c5-43bc-a623-a95dbcd0bffa / 258b2fc4-d92e-4aae-ab17-64c3ccb6995a |
| 중앙 상태 | phase Stopping, release_state Held, reservation Held/GPU2, Credit hold Unknown/180,000μC, ledger0 |
| Kubernetes | rank0 Job1·노드 미배치 Pod1·Service1·PodGroup1, bootstrap15개 UID 보존 |
| agent/DB | `.local/serving-v052/gpu/agent` 및 `postgres`, 프로세스/DB 정지, deadline 경과 |
| 접근 | 기존 operator attachment로 조사 가능. 발급 SA token은15분 만료하며 필요 시 같은 SA UID 확인 후 새 단기 token 발급 절차 필요 |

이 Pod의 미배치·삭제 대기만으로 기존 runtime의 terminal/물리 반환 조건을 충족한다고 표시하지 않는다. finalizer 강제 제거·자원 삭제·예약/hold 강제 반환을 하지 않았다. 최초 실패 DB는 이번 턴 생성분이며 읽기 전용 조사 후 다시 정지했다. 기존18개 보존 DB는 열거나 migrate하지 않았다.

권한 전용 scope와 성공 GPU scope의 bootstrap30개는 최종 독립 GET에서404, 양 SA token401·파일 삭제를 확인했다. 기존 controller4개는 UID/Available1을 유지했다. 신규2개를 포함한 보존 DB20개가 모두 정지다. 과거 Unknown workload `be7a9e87-a61e-49ae-a622-d96917cd53a2`는 변경하지 않았다.

## 다음 구현 티켓과 수용 기준

- **T-VOL-04 미배치 취소 복구**: 위 실제 사건을 fixture로 고정한다. 생성 응답 유실·Pod UID 고정·scheduler binding 경합·삭제/finalizer 상태를 포함한 증거/권한 계약부터 정하고, 전체 rank의 미실행 또는 반환을 검증할 수 있을 때만 원래 hold/예약을1회 반환한다. 증거 부족·UID 교체 시 Unknown을 유지한다. 기존 단일 Job/DDP recovery proof를 Volcano에 재사용해 우회하지 않는다. 복구 완료 후 위15+4개 자원·token을 정리한다.
- **T-VOL-03d 장애 수용**: 실제 rank0/rank1 손실·agent/worker 재시작·PodGroup/Job POST 응답 유실을 API/원장까지 대조한다. 추가 실행 전에 원래 시간/내부 Credit 예산과 cleanup을 검토한다. 이번에는 정상/취소 gate만 수용했다.
- **T-VOL-02 확장**: Volcano checkpoint/report/restore와 독립 group 복구. 기존 DDP 버전들을 자동 전환하지 않는다.
- C-OBS 중앙 source/session/서명/receipt·durable ACK, 실제 GPU 추론과 allocation authority/fence/release, OIDC/HA/보고·ETA는 계속 남는다. 추론 디스크 부족은 재측정하지 않았고 최신 관측은 v0.47이다.
