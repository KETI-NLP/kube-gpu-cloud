# Volcano 학습 장애 시험 결과 — v0.54

2026-09-19 KST, 기반 `8d01927`. [실행 범위·재시도 검토](volcano-fault-live-review.md), [증거 JSON](../evidence/volcano-fault-live-2026-09-19.json), [다음 인계](status.md).

## 판정

T-VOL-03d의 실제 시험 도구와 **4개 시나리오**를 수용했다. **rank1 손실은 2회 모두 정상 완료와 경합하여 미수용**이다. 원래 5개 시나리오 전체를 통과한 것으로 표시하지 않는다. 다음 구현은 이 실패 주입을 재현 가능하게 만드는 별도 진단 profile이다.

| 실제 실행 | 판정 | 최종 상태 | GPU-ms / 내부 μC |
|---|---|---|---:|
| rank0 Pod 손실 | 통과 | Failed / ReleaseVerified | 24,000 |
| rank1 Pod 손실 — 첫 시도 | InconclusiveCompletionRace | 양 rank exit0, Succeeded / ReleaseVerified | 10,000 |
| rank1 Pod 손실 — 독립 감시 재시도 | InconclusiveCompletionRace | 양 rank exit0, Succeeded / ReleaseVerified | 12,000 |
| PodGroup POST 응답 유실 | 통과 | 같은 root UID 복구, Job0 / Cancelled / ReleaseVerified | 0 |
| rank0 Job POST 응답 유실 | 통과 | 같은 Job UID 복구, rank1 미생성 / Failed / ReleaseVerified | 0 |
| agent 종료 + worker 강제 재시작 | 통과 | 같은 attempt/UID·원래 deadline, Succeeded / ReleaseVerified | 30,000 |

총6attempt/9rank Job, 총76,000μC 청구, available924,000μC·held0이다. 모든 실행의 GPU/CPU/RAM 예약0·reconciliation consistent를 확인했다. 정상 완료한 경합2건도 실제 관측 사용량을 차감했고 실패 시험이라는 이유로 환급하지 않았다. 네 통과 시나리오는 terminal 관측을 다시 emit/전달한 후 원장 ID/금액 불변을 확인했다. 기존 Python 제품 코드와 공개 schema/API는 변경하지 않았다.

개발 호스트는 `san-Precision-5820-Tower`, 실행 클러스터는 test_cluster/local, Kubernetes v1.35.5+rke2r2다. 기존 고정 UID의 workstation1/amd64·spark-6bd6/arm64만 사용했고 각 실행 전 controller4개·노드·cache 이미지·가용 request를 점검했다. workstation2·새 모델 다운로드·host/NRI 설치는 이번 범위에 없다. 독립 GPU 물리 반환·node 전원 장애·network partition의 수용은 아니다.

## 구현과 관측 근거

[주입기](../../scripts/volcano_faults.py)는 create dispatch/서버 응답을 fsync하고, 서버가 반환한 UID를 확인한 뒤 adapter 응답을 버리거나 agent process를 exit73으로 종료한다. PodGroup/Job의 중복 POST0과 반환된 UID가 최종 journal graph에 그대로 연결됨을 대조한다. 생성 응답 유실은 실제 Kubernetes create 이후의 adapter 경계 주입이며 전체 네트워크 단절 시험으로 해석하지 않는다.

[실행기](../../scripts/validate_volcano_fault_live.py)는 새 시험 DB의 실제 API·CLI·worker와 별도 agent 프로세스를 사용한다. 동일 key 재제출, 원래 시작창/deadline 유지, 전체 rank 반환, PodScheduled→container terminal 시간의 원장·Credit 대조, 관측 재전송과 정리까지 실행한다. agent-worker 시험에서는 rank1 UID를 journal에 쓰기 직전에 process가 종료됐고, worker PID3054213을 SIGKILL한 뒤 PID3054614로 재시작했다. 양 rank world_size2·weights1.75를 로그로 확인했다. 이미 승인된 시간·quota·hold를 새로 배정하지 않았다.

rank0 손실에서는 자기 namespace/attempt/rank·Job owner·UID/resourceVersion이 맞는 Running Pod만 grace1 DELETE했다. 대상과 peer 모두 terminal 증거가 확보된 뒤 group 예약과 Credit을 반환했다. native controller가 남긴 finalizer나 Pod 증거를 강제로 제거하지 않았다.

rank0 POST 응답 유실 후 controller가 남긴 미배치 삭제 Pod는 v0.53의 DeletingUnboundPod/v1 판정을 거쳐 0사용량 반환됐다. 해당 rank의 Job Failed/count와 전체 rank 미실행을 확인했고 새 rank1을 생성하지 않았다. v0.53 복구 경로를 실제 다른 사건에서도 검증한 결과다.

## rank1 경합 — 미확인 원인과 다음 구현

첫 시도와 재시도 모두 삭제 전 Running·UID/RV를 읽고 DELETE 응답을 받았으나 최종 양 container는 exit0이었다. 재시도는 제어 주기와 독립된 100ms Pod 감시로 주입했다. 예를 들어 재시도 개발 호스트 기록은16:34:39.743144Z, 노드 container finishedAt은16:34:43Z, 최종 Pod deletionTimestamp는16:34:44Z였다. 서로 다른 시계·삭제 유예·전달/처리 지연이 있으므로 이 값만으로 특정 proxy/runtime 원인이나 정확한 지연을 단정하지 않는다. 운영 데이터의 성공을 시험 기대값에 맞춰 실패로 바꾸지 않았다.

두 원본은 `.local/serving-v054/faults/rank1-completion-race`와 `rank1-completion-race-fast`에 보존했다. 명시한 추가1회 상한 이후에는 rank1을 더 제출하지 않았다. 기존 동일 scope/예산으로 나머지 독립 시나리오를 마쳤다.

**T-VOL-03d2 — bounded fault probe**의 첫 구현 기준:

1. 기존 immutable smoke profile을 유지하면서 명시적인 새 진단 profile/version을 설계한다. 두 rank의 GPU 초기화·준비 보고와 collective 직전의 유한 대기 지점을 구분한다. 대기는 원래60초 안에 포함하고 실패 주입/해제/timeout 후 전체 rank 종료를 정의한다. 임의 사용자 코드 변경이나 Pod exec 권한 추가로 우회하지 않는다.
2. DELETE 요청 전후 monotonic 시각·응답 metadata·관측 source별 시각을 보존한다. API 요청 수락과 실제 container 종료를 다른 사건으로 기록한다.
3. 양 rank GPU 준비를 확인한 뒤 rank1 손실을 주입하고 대상의 비정상 종료와 peer 종료, group Failed, 전체 ReleaseVerified, 예약/hold0, 중복 생성/정산0을 확인해야 수용한다. 실제 종료 증거가 없거나 정상 완료 경합이면 다시 미수용으로 남긴다.
4. 단기 token·GPU2·원래 시간·내부 예산·시도 상한과 정리 범위를 먼저 고정한다. 이번 정리된 namespace/Queue/DB를 새 실행 scope로 재사용하지 않는다.

T-VOL-02 checkpoint/report/restore·독립 group recovery, C-OBS source/ACK, 실제 GPU 추론·독립 deadline/반환·OIDC/HA·보고/ETA는 후속으로 유지한다.

## 정리와 검증

실제 만든 bootstrap15개+PodGroup6+Service5+Job9+Pod9, **총44개 UID 객체**를 독립 GET으로 모두404 확인했다. SA token401·파일삭제, 기존 controller4개 UID/Available1 유지, 기존20개+이번1개 보존 DB21개 정지를 확인했다. 첫 두 중단의 로그·결과와 정리 전 scope 사본을 보존했으며, 최종 scope는 historical_errors에 과거 오류를 남기고 retained_for_review=false/cleanup_complete=true로 정리 완료를 기록한다. 과거 별도 Unknown workload `be7a9e87-a61e-49ae-a622-d96917cd53a2`는 변경하지 않았다.

관련 고유192시험(확대183개 중 초기 harness16개를 최신25개로 대체), 신규25개가 통과했다. 전체1,882개는 수집 수이며 전체 재실행은 아니다. ruff/format337파일·제품 mypy218소스/새 script2개와 고정45파일을 검사했다. 제품 package·OpenAPI·SQL·lock 변경0이라 wheel 재빌드는 하지 않았다. 이전 v0.53 wheel을 이번 신규 빌드로 세지 않는다. 원격 CI 결과는 아니다. 상세 파일·집계는 증거 JSON을 따른다.
