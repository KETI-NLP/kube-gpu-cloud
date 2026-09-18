# Volcano 학습 장애 수용 검토 — v0.54

2026-09-19 KST, 기반 `8d01927`. T-VOL-03d이며 [v0.53 인계](volcano-nonexecution-recovery.md)의 다음 단계 요청에 따른다. [실행기](../../scripts/validate_volcano_fault_live.py), [주입기](../../scripts/volcano_faults.py), [경계 시험](../../tests/test_volcano_fault_live.py)을 사용한다.

## 대상과 구체 변경

개발 호스트 `san-Precision-5820-Tower`, 실행 test_cluster/local UID `6ed4093c-ef08-4bab-947c-d60283ac91d1`. 고정 UID의 workstation1/amd64·spark-6bd6/arm64, 기존 cached PyTorch digest와 Volcano/LWS controller4개를 읽기 전용으로 재확인했다. 새로운 host/controller/CRD 설치는 없다. workstation2는 제외한다.

plan은 `.local/serving-v054/faults/plan.json`, tag `5419a012ab`, manifest SHA-256 `649869aa5f53605bbbf0b40f6c2c22cb57c2b9a2cecbdf3804dfeee396745ce6`이다. [기존 scope 생성기](../../scripts/training_volcano_scope.py)로 새 namespace·Queue·SA2·Role/Binding 각각2·ClusterRole/Binding 각각2·quota/limit/network 각1, 총15개를 만든다. 기존 객체를 수정하거나 인수하지 않는다. 실제 SA27SSAR+4HTTP를 다시 검사한다. operator credential은 bootstrap 및 정확한 시험 Pod 삭제에만 메모리에서 사용한다.

GPU 최대 동시2개, 각 rank CPU2/RAM4Gi, 원래 attempt60초, 최대5attempt/7rank Job을 순차 실행한다. 각 제출은 같은 key로 재전송해 멱등성을 확인한다. 새 DB에 내부 Credit1,000,000μC/계층별 동일 예산·GPU-ms당1μC·초기 hold180,000μC를 둔다. 다음 작업은 이전 작업의 ReleaseVerified·원장 대조·Job/Pod/Service/PodGroup 정리 후에만 제출한다. 매 시나리오 직전 이미지·node/controller 신원·GPU/CPU/RAM 잔여 request를 재검사한다. deadline 연장·추가 모델 다운로드는 하지 않는다.

| 순서 | 주입 | 수용 조건 |
|---|---|---|
| 1 | 두 rank Running 뒤 rank0 Pod UID/resourceVersion DELETE, grace1 | 원래 group Failed, 전체 terminal·예약/hold 반환·사용량 일치 |
| 2 | 같은 조건의 rank1 Pod 손실 | 위와 동일, 정상 peer 잔존/종료까지 확인 |
| 3 | 실제 PodGroup POST 성공 UID 기록 후 adapter에서 OSError | GET으로 동일 UID 복구, 추가 Job0, 사용량0, 중복 root POST0 |
| 4 | 실제 rank0 Job POST 성공 UID 기록 후 adapter에서 OSError | rank1 미생성, 전체 미실행 증거 또는 보존, 미배치면 사용량0, 중복 Job POST0 |
| 5 | rank1 Job POST 성공 직후 agent os._exit(73), 이후 해당 local worker SIGKILL/새 PID 시작 | 같은 agent journal·attempt·원래 시작창/deadline, 같은 UID 복구, DDP weights1.75, 중복 실행/정산0 |

응답 유실은 실제 HTTP 서버 응답을 받은 뒤 플랫폼 adapter에 전달하지 않는 주입이다. 실제 네트워크 partition 또는 서버가 POST를 받았는지 알 수 없는 상태의 전체 수용으로 표시하지 않는다. 실행 rank 손실도 node 전원 장애·강제 물리 fencing과 다르다. 모든 결과는 기존 실험용 Kubernetes API 관측 회계다.

주입·create dispatch/response는 fsync된 기록으로 남기며 credential/body를 기록하지 않는다. Pod 삭제는 namespace·attempt label·rank·단일 Job owner·Running·nodeName·UID/resourceVersion을 확인하고 intent를 먼저 저장한다. 비정상 종료는 이번 harness가 만든 agent/worker 프로세스만 대상으로 한다. v0.53의 19개 삭제 완료 객체와 기존20DB·별도 과거 Unknown은 열거나 변경하지 않는다.

## 실패 보존과 정리

시험 시간이 지나거나 증거가 모자라면 다음 시나리오를 제출하지 않고 해당 새 API/worker/DB를 정지한다. Kubernetes Job은 원래 deadline을 유지하고 finalizer·hold·journal·scope UID를 보존한다. 실패했다고 예약을 강제 반환하거나 namespace를 지우지 않는다. terminal 증거가 있는 경우에만 UID/RV finalizer 정리와 Job→Service→PodGroup 삭제를 수행하며 Foreground 삭제는 유한 재시도한다.

성공 시 bootstrap15개도 UID로 삭제하고 모두404·SA token401/파일삭제를 확인한다. 별도 독립 조회에서 controller4개 UID/가용과 모든 보존 DB 정지를 재확인한다. 실제 결과와 미수용 조건은 완료 문서와 증거 JSON에 구분한다.

## 완료 경합으로 인한 단일 재시도 — 원래 결과 보존

첫 rank0 손실은 Failed·ReleaseVerified·24,000GPU-ms/μC로 통과했다. 첫 rank1 삭제는 요청이 확인됐으나 양 container가 exit0으로 정상 종료해 Succeeded/10,000GPU-ms였다. 이를 장애 성공으로 세지 않는다. 원래 result·injection·effect 기록은 `rank1-completion-race/`에 보존하고 기존 정상 정산과 UID 정리를 검증한 뒤 새 key `vol-fault-rank1-loss-fast`로 딱1attempt만 추가한다.

`.local/serving-v054/faults/race-retry-plan.json`은 원래 manifest hash와 같은 tag/예산을 고정하고 전체 상한을 **6attempt/9rank Job**으로 확장한다. 새 scope·quota·Credit grant는 없다. 같은 SA UID 확인 후 token만 갱신하고 해당 시험 DB만 재개한다. 다음 세 단계도 기존 미실행 시나리오만 수행한다. 두 Pod Running을 제어 주기와 독립적으로 감시해 UID/RV 삭제를 주입하며, 요청 전 intent·삭제 응답 유실 시 재주입 금지는 유지한다. 두 번째 경합이면 다시 추가 제출하지 않는다.

독립 감시 재시험도 삭제 요청 전 양 Pod Running을 관측하고 UID/RV 삭제 응답을 확인했으나 두 container는 exit0으로 완료했다. 이 원인의 지연 위치는 아직 확인하지 않았다. 원래 grace 요청값과 최종 삭제 시각만으로 특정 proxy/runtime 원인으로 단정하지 않는다. 두 번째 결과는 `rank1-completion-race-fast/`에 동일하게 보존·정산·정리하고 rank1은 **InconclusiveCompletionRace**로 남긴다. `resume-remaining`은 추가 rank1 제출 없이 미실행 세 시나리오만 수행한다. 전체6attempt/9Job·기존 예산 상한을 더 늘리지 않는다.
