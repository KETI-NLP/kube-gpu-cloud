# 사용자 CPU 멀티노드 학습 수용 — v0.81

2026-09-21 KST. [시험 범위와 변경 이력](user-training-live-review.md), [환경 관측](../evidence/storage-readiness-2026-09-21-v081.json)을 따른다. 개발 호스트의 새 PostgreSQL/API/CLI/worker/agent와 테스트 클러스터의 기존 Volcano를 연결했다. 실험용 Python 프로그램을 사용자 argv로 제출하며 제품에 모델을 고정하지 않는다.

## 최종 실제 결과

D scope에서 target2→weight1.75, target3→weight2.625를 **양 rank 모두** 확인했다. workstation1/amd64와 spark-6bd6/arm64에서 실제 torchrun 프로세스가 실행됐으며 각 실행은 Succeeded/ReleaseVerified다. 전체4Pod·4Job, rank당4개 SDK 보고의 중앙 confirmed_seq4·Retired를 확인했다. CPU 사용량 **26,000,000 millicore-ms**, GPU-ms0, Credit **26,000μC**이며 Charge 합계와 finalized hold가 일치한다. 두 hold의 unconsumed/provisional은0이고 reservation도 모두 Released다.

최종 scope는 제품 cleanup 후 Job/Pod 부재, namespace·새 cluster RBAC/Queue404, SA token401을 확인했다. A/B/C/D 전체 scope 잔여는0이며 누적 실제 rank Job6개(C 실패2+D 성공4), GPU/PVC0이다. 신규4개 DB는 종료하고 증거를 보존했다. 자세한 UID·계획 SHA·원본 로그 해시와 검증 한계는 [검증 JSON](../evidence/user-training-live-2026-09-21.json)을 따른다.

## 구현한 검증 도구

`examples/user-workloads/cpu_training_probe.py`는 실제 torchrun·DDP/Gloo·SGD로 rank별 서로 다른 입력을 학습한다. SDK 원본과 프로그램을 argv에 압축 전달하며 이미지 다운로드·pip 설치를 하지 않는다. `scripts/user_training_live_plan.py`는 부작용 없는 계획·수치 결과 검증을, `scripts/validate_user_training_live.py`는 명시 실행·실제 API/CLI·보고/회계·정리를 담당한다. 기본 동작은 plan-only다. 새 디렉터리, 명시 kubeconfig/stack record, 검토한 계획 SHA가 필요하다.

정확히2노드·각 CPU1/RAM2Gi/process1·최대60초·GPU0/PVC0이다. cached image를 아키텍처별 digest와 Never로 고정한다. Namespace/SA/RBAC/Quota/LimitRange/Queue는 새 UID로 생성한다. 빈 inventory가 확인된 뒤에만 제출하고, 제품이 attempt별 NetworkPolicy/Service/PodGroup/rank Job을 생성한다. 사용자 코드에 Kubernetes credential을 넣지 않는다.

DNS는 인증된 GET으로 Service 및 같은 Service UID의 EndpointSlice를 확인하고 Ready IP만 최대4개 허용한다. DNS 주소의 TCP/UDP53과 같은 attempt peer 통신을 허용한다. 이 구현은 수용 도구의 환경 바인딩이며 클러스터 전체 DNS/CNI 설정을 바꾸지 않는다. 실행 중 로그를 보존해 native deadline 종료 뒤 kubelet 로그 소실에 대비한다.

## 관측과 실패 경계

A: 테스트 fixture의 pool ID 불일치로 API policy422, Job0. 올바른 seeded pool과 새 DB 등록 시험으로 수정했다.

B: bootstrap default-deny NetworkPolicy가 journal 소유권 밖의 객체로 발견돼 UnjournaledObject 격리, Job0. 제품 inventory 검사를 유지하고 bootstrap 정책을 제거했다. attempt 전용 policy 생성 경로를 사용한다. 중앙 Failed/ReleaseVerified를 확인했다.

C: 양 worker에서 실제 rank2개가 시작했으나 Kubernetes DeadlineExceeded/exit137, 중앙 Failed/ReleaseVerified. 종료 후 kubelet 로그를 회수하지 못해 원인을 단정하지 않는다. DNS endpoint 허용과 실행 중 증거 보존을 보강한 뒤 D에서 다시 확인했다. DNS가 C 실패의 유일 원인이었다는 통제 실험은 아니다. `Failed`와 native `DeadlineExceeded` 분류 차이는 아래 별도 티켓에 남긴다.

A/B/C의 전용 자원은 UID 확인·제품 terminal cleanup·Job/Pod 부재·404·SA401을 통해 정리했다. DB/journal/진단은 `.local/workloads-v081/`에 보존하며 과거26개 DB는 시작하거나 migrate하지 않았다. 기존 controller·host·디스크·볼륨은 변경하지 않았다.

## 수용 범위와 다음 구현

CPU 정상 학습의 수치 일치·종료 후 SDK 보고 ACK/retirement·최종 progress·사용량/Credit 정산은 별도 검증한다. 짧은 프로그램의 종료 후 수집이므로 실행 중 ETA 정확도나 지속 수집 SLA 수용으로 확대하지 않는다. 종료 producer는 revoked이며 ETA는 null과 unavailable 사유를 반환할 수 있다.

workstation1과 spark-6bd6는 Ready·압력 없음으로 관측됐지만 Longhorn host prerequisite 경고는 남는다. workstation2는 control-plane/etcd이며 cordon을 유지한다. PVC/CSI 내구성·과거 디스크 I/O 오류 해소·실제 GPU·checkpoint 복원을 이번 CPU 결과로 인정하지 않는다.

| 다음 티켓 | 구현·검증 기준 |
|---|---|
| UW-TRAIN-DEADLINE | native DeadlineExceeded와 중앙 기한/사용자 취소/rank 실패의 우선순위를 계약으로 정하고 API outcome·Stop reason·양 rank 증거·정산 회귀 시험. Unknown 자동 반환 금지. |
| UW-TRAIN-LIVE-FAULT | 동일 CPU 경계에서 취소·기한·rank 손실·agent 재시작과 보고 연속 수집을 한 묶음으로 검증. source 로그·양 rank UID·회계/전체 회수 필수. |
| UW-TRAIN-STORAGE-PREP | 두 worker의 Longhorn package/kernel/NFS 전제 및 디스크 건강 증거 확인. 새 전용 PVC의 영향·회수 검토 후 CPU 파일 쓰기/read-back/remount부터 수용. |
| UW-TRAIN-LIVE-CP/GPU | storage·host gate 충족 후 사용자 모델의 baseline/save/restore, 양 rank digest·수치 결과·잔여시간·현재 quota/Credit·실제 GPU 사용 구간 확인. |
| UW-INFER/OPS | 사용자 LWS 추론, 독립 측정/fence, OIDC/HA·장기 실행·운영 수용은 전체 계획의 별도 남은 묶음. |

새 migration/공개 API 변경은 없다. 동결45자료·migration001..048·registry48개는 보존한다. 과거 고정 smoke/GPU 수용과 이번 일반 사용자 경로 수용은 구분한다.
