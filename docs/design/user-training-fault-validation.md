# 사용자 학습 종료 사유·장애 복구 — v0.82

2026-09-21 KST. [실행 검토서](user-training-fault-live-review.md)의 CPU 전용 범위를 따른다. 공개 API·DB schema·SDK wire 계약을 바꾸지 않고 사용자 학습 agent의 집계 규칙과 수용 도구를 보완한다.

## 문제와 수정

v0.81 실제 실행에서 Kubernetes가 DeadlineExceeded를 보고했지만 중앙 outcome은 Failed였다. rank 관측은 TimedOut을 감지했으나 공통 DDP 합산의 group_failed가 자연 실패 outcome을 우선 내보냈고, 중앙은 Stop 발행 전에 자연 실패를 확정할 수 있었다.

`UserTrainingJobs`가 전용 합산을 제공한다. 최초로 관측한 rank 실패/시간 초과/시작 기한 초과 또는 reconcile 오류를 `training_stop_cause`에 기록하고 peer를 중지하기 전에 journal에 보존한다. 강제 peer 중지로 뒤늦게 발생한 DeadlineExceeded는 최초 사유를 덮어쓰지 않는다. 이 값은 관측 순서이며 실제 사건의 물리적 선후를 추측하지 않는다. 동결된 공통 DDP 구현은 그대로다.

| 상황 | agent 결과 | 중앙 처리 |
|---|---|---|
| 양 rank 성공·전체 반환 | outcome=Succeeded | 현재 Run 세대에서 완료/정산 |
| 최초 rank 실행 실패·peer 후속 timeout | outcome=Failed, stop_reason=null | 실제 실패를 유지하고 전체 반환 후 정산 |
| 최초 native/agent deadline | outcome=null, stop_reason=TimedOut | 중앙 Stop 세대·fence·전체 반환 후 TimedOut |
| StartWindowExpired | outcome=null, 같은 stop_reason | 기존 중앙 Stop 계약 유지 |
| 실행 중 중앙 사용자 취소 | desired=Cancel, 새 자연 outcome=null | 중앙에서 이미 확정한 취소 사유/세대를 유지 |
| 부분 terminal 또는 신원/통신 오류 | release_verified=false, 자연 outcome=null | Unknown/보류 유지, 자동 반환 금지 |

rank 상태 저장 중의 부분 집계에서는 이전 outcome을 재발행하지 않는다. 이미 전체 반환이 확정된 journal에 더 늦은 Stop이 도착한 경우 기존 terminal snapshot을 재계산하거나 소급 변경하지 않는다. 중앙은 자신의 취소 세대·사유를 우선 적용한다. 재시작은 같은 journal·attempt·Job/Pod UID·기한을 재사용하며 새 작업을 만들지 않는다. 서버의 현재 세대/권한 검사와 Credit 회계 규칙은 그대로다. 기존 보존 DB30개에 새 규칙을 소급 적용하지 않는다.

## 실제 수용 도구와 보고 보존

`cpu_training_fault_probe.py`는 실제2rank CPU/Gloo collective 결과3을 확인하고 제한된 SDK 보고를 생성한다. API 취소,60초 기한,rank1 사용자 예외,로컬 agent SIGKILL/재시작의 네 시나리오를 사용한다. node/controller/network 장애 주입은 없다.

`validate_user_training_fault_live.py`는 기본 plan-only다. 승인 계획의 SHA·fresh scope/DB·기존 stack record로만 실행하며 이전 v0.81의 빈 inventory·DNS UID 바인딩·자원/캐시/노드 검사를 재사용한다. 각 시나리오에서 실행 중 보고를 전달하고 실제 사용자 collective/exception/완료 로그, Job/Pod UID·terminal 조건, API 결과·전체 반환을 비교한다. 재시작은 Pod UID가 바뀌면 실패한다.

SDK seal이 없는 강제 종료를 완료 보고로 추정하지 않는다. 가능한 보고는 중앙 ACK까지 전달하고 raw log/local spool·terminal/journal 상태를 보존한 후 명시 Quarantined retirement로 자격을 회수한다. 정상 재시작 완료는 seal·Complete retirement를 요구한다. 원장이나 실행 outcome을 보고 retirement로 바꾸지 않는다. 이 경로는 해당 검증 도구의 명시적인 조사 절차이며 제품이 일반 작업의 불완전 보고를 자동 폐기/완료 처리하는 기능은 아니다.

## 후속 묶음

- **UW-TRAIN-STORAGE-PREP**: Longhorn package/kernel/NFS 전제·디스크 건강 증거를 다시 확인하고 전용 PVC의 영향/회수를 검토한다. CPU 파일 쓰기/read-back/remount를 통과한 뒤 사용자 checkpoint save/restore 수용으로 확장한다.
- **UW-TRAIN-LIVE-CP/GPU**: 승인된 건강한 환경에서 실제 사용자 모델 baseline/save/restore의 양 rank 수치·artifact digest·잔여시간·현재 정책/quota/Credit을 확인한다.
- **UW-TRAIN-OPS**: 실제 node loss·네트워크 분할·API outage, 장기 보고/ETA 품질과 다수 사용자 부하를 검증한다. 이번 rank1 예외와 agent 프로세스 재시작을 이러한 장애의 대체 수용으로 해석하지 않는다.
- 사용자 LWS 추론·독립 측정/fence·OIDC/HA는 전체 개발 계획에 계속 남는다.


## 실제 결과와 검증

취소 Cancelled, 기한 TimedOut, rank1 예외 Failed, 확정 Running 재시작 Succeeded를 각각 ReleaseVerified까지 수용했다. 첫 조기 재시작은 StartWindowExpired/Cancelled였으며 별도 미달 사례로 보존했다. Pod Running만으로 중앙 시작 확인을 대체하지 않도록 도구의 SIGKILL 조건을 보강했다. 제품의 시작 기한을 늘리거나 모호한 activation을 허용하지 않았다. 실제 deadline 사례에서는 중앙 Stop이 먼저 확정될 수 있으므로 native-first 사유 우선순위는 별도 deterministic API/DB 시험과 구분한다.

5attempt/10Job·2scope를 정리하고 총 CPU327,000,000 millicore-ms·Credit327,000μC·GPU-ms0·5hold Released를 확인했다. 원본·보고 격리/완료 receipt·양 scope UID·정산은 [검증 JSON](../evidence/user-training-faults-2026-09-21.json)과 `.local/workloads-v082/`에 남겼다. API/CLI·journal·회계167개, 공통 CPU/DDP/Volcano89개, 실행 계획/gating10개로 **고유266개** 최종 통과다. 3,366개 전체는 수집만 했고 원격 CI/전체 suite는 실행하지 않았다. 7wheel385자료, Ruff/format521파일, mypy326소스와 신규harness2소스를 검증했다. 기존 migration48·동결45·registry48을 보존했다.
