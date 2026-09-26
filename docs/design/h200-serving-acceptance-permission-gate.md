# v0.188 H200 LWS·Volcano 수용 권한 gate

2026-09-27 KST. [현재 상태](status.md),
[검증 기록](../evidence/h200-serving-acceptance-permission-gate-2026-09-27.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 목적과 결과

v0.187에서 host authority 설치 권한이 없음을 확인한 뒤, 현재 namespace 권한만으로 P1-V1/V2의
사용자 LWS 실행 부분이라도 제품 경로로 진행할 수 있는지 SelfSubjectAccessReview와 CRD discovery로
추가 대조했다. LWS와 Volcano CRD는 각각 `leaderworkerset.x-k8s.io/v1`,
`scheduling.volcano.sh/v1beta1`으로 설치되어 있다. 그러나 현재 주체는 LeaderWorkerSet을 GET할 수만 있고
CREATE와 DELETE는 할 수 없다. PodGroup CREATE/GET/DELETE는 가능하지만 이것만으로 LWS 그룹 수명 계약을
대체하지 않는다.

Service·ConfigMap·Secret·PVC·PodDisruptionBudget CREATE는 허용되고 NetworkPolicy·ResourceQuota·
LimitRange CREATE는 거절된다. 현재 namespace에는 LeaderWorkerSet과 PodGroup이 없었다. 조회와
SelfSubjectAccessReview만 수행했으며 dry-run이나 Kubernetes write는 없었다.

## 안전 판정

직접 Pod나 Job을 생성해 계산만 성공시키는 것은 다음 이유로 수용 시험이 아니다.

- 사용자 추론의 그룹 수명은 LWS가 관리해야 하며 수동 Pod 묶음은 같은 제품 경로가 아니다.
- NetworkPolicy와 ResourceQuota를 만들 수 없어 새 실행의 격리·상한을 고정할 수 없다.
- Node GET과 host observer/source 설치 권한도 여전히 없어 allocation/fence/deadline/physical-release
  authority를 만들 수 없다.
- Pod 종료·API404를 물리 GPU 반환이나 settlement 승인으로 바꿀 수 없다.

따라서 현재 namespace에는 workload를 생성하지 않았고 P1-O3/P1-V1/V2를 미수용으로 유지한다. serving
scope provisioning, inference trial, composition plan 3파일은 새 `/tmp` PostgreSQL fixture에서
102/102 통과해 제품 계약이 LWS와 격리 객체를 요구하고 Unknown/소유 UID 경계를 유지함을 확인했다.
전체 suite는 수집하거나 실행하지 않았다.

## 다음 실행 조건

다음 단계는 현재 default ServiceAccount에 임의로 광범위 권한을 더하는 것이 아니다. 전용 system/trial
namespace와 별도 최소 주체를 만들고, exact object/name 범위의 LWS·NetworkPolicy·ResourceQuota와
S1 observer/source 설치·rollback 권한을 함께 검토해야 한다. 두 node UID/boot 조회, immutable observer
image, schema061 managed DB/private API/CA, 서로 다른 8 source custody가 같은 target에 고정된 뒤
`gpu-platform-authority-acceptance`→동일 run user LWS→기존 settlement bridge의 정상·rank 장애·worker
재시작·응답 유실 matrix를 실행한다.
