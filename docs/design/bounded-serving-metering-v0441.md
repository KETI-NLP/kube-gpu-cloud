# v0.441 — bounded LWS 컴파일·중앙 정산의 동일 자원 계약

기준 `c44967c6ca4abd053d29321e621960b2f13e9c80`/개발441/schema062.
actual 제품435·AMD capsule436와 구분한다. [status](status.md)/[검증](../evidence/bounded-serving-metering-v0441-2026-10-08.json).

## 필수 정산을 막던 현재 구현 결함

v243의 namespace 자원 계약 제안은 이미 구현됐다. 그 제안을 다시 수행한 것이 아니다.
현재 bounded compiler는 두 rank의 requests/limits에 pinned ephemeral-storage와 명시 nvidia.com/gpu(CPU면0)를 넣는다.
그러나 기존 중앙 serving_metering.resources는 CPU·memory·양수 GPU만 재구성해 정확 비교했다.
따라서 현재 컴파일러의 정상 bounded CPU/GPU 출력도 ServingResourcePlanMismatch409가 됐다.
원래 코드에서 CPU/GPU 두 재현 시험 모두 실패한 원문을 보존했다. 새 계정/시간 연장/비교 완화로 우회하지 않는다.

## 하나의 순수 자원 계약

contracts.serving_resources.pod_quantities를 compiler의 기존 pod_resources와 중앙 metering이 공유한다.
입력은 기존 immutable admitted plan의 GPU/CPU/memory 수량과 검증된 WorkloadBinding이다.
현재 사용자 입력·observer report의 주장·live Pod의 defaulting 값에서 회계 수량을 추정하지 않는다.
strict integer·기존 Resources 상한·GPU resource 유무·기존 두-rank aggregate CPU/RAM/GPU budget을 확인한다.
bounded이면 기존 pinned 임시 저장소 default와 명시 NVIDIA 수량을 그대로 계산한다.
legacy unbounded의 정상 출력은 유지하며, malformed/partial binding은 기존 409로 닫는다.

두 rank 각각 single container/no init·requests와 limits의 **전체 정확 비교**를 유지한다.
ephemeral/GPU0 누락·변경·추가 extended resource·sidecar/init를 묵인하지 않는다.
바인딩의 현재성·권한/CAS/멱등·head/ACK·usage/release source와 모든 allocation을 심사하는 기존 경로는 변경하지 않는다.
임시 저장소는 admission/실행 자원이며 **새 meter가 아니다**. 기존 GPU·CPU·memory 사용량, ledger/priced_usage/Credit만 사용한다.
별도 회계기/API/SQL/migration/권한/source/키를 만들지 않는다. 오래된 binding의 만료를 이유로 과거 정산을 자동 취소하지 않는다.

## 실패·경쟁·재시작 시험

신규71: 정상 bounded CPU/GPU2, 두 rank/requests/limits 수량 불일치40, malformed binding/plan/sidecar/init13,
fresh /tmp PostgreSQL 중앙 정산16이다. TEST Kubernetes 및 서명된 독립 release fixture를 실제 GPU 권위로 표시하지 않는다.
bounded namespace/baseline/quota/limits를 prepare **이전**에 공급하고 immutable group/history를 SQL로 다시 쓰지 않는다.
기존 실제 로컬 API/worker→signed usage Open/Close→independent challenge/attest/approve를 사용한다.
GPU·CPU·memory 비영 수량/원장·정확 Credit 비용·priced_usage/ledger 1:1을 대조한다.
서비스 재구성과8 competing approvals는 결정1/중복 청구0, closed replay와 worker 재시작도 기존 이력 그대로다.
usage/최종 승인 audit failure는 원자 rollback, rank/process/fence/source/new-report/expiry 부족은 Unknown을 유지한다.

고정1,330·관련13파일 source/새 offline prefix 각각 **427 수집/실행/통과**·raw ID427 동일다.
원래4 Popen씩 terminal·446.186/448.320초·fail/error/skip0·Ruff/format1,166/mypy565다.
최종 결과는 검증 자료의 원래 Popen/JUnit terminal로 대조하며 신규71은427에 포함한다.
전체465파일 **12,207은 수집만**이며 최종 전체 회귀는 아직 실행하지 않았다.
예비 fixture import 누락16 및 nonexistent resource_class 시험 assertion2는 제품 guard 변경 없이 시험을 교정했다.
예비·재현 수는 최종 통과 수에 합산하지 않는다. SQL/lock63·원본11·동결45/native62/history·v440 private86은 보존했다.

## 실제 CPU Unknown 이력과 승인 범위

같은 pilot의 현재 cluster/두 node UID·boot·Ready·helper/권한을 확인하고 Kubernetes GET/LIST만 수행했다.
v243 원래6 private 자료의 UID/hash와 positions3..36/34 events, graph13/health13을 대조했다.
동일 Pod Pending·was_ready false·pinned UID 없음·node/container binding 없음이다. 초기 dispatch_confirmed false도 이후 CreateDone을 부정하지 않는다.
unissued 취소는 Pending/no LWS UID/Preparing/Healthy/Held·모든 command Ready 등 기존 SQL 조건만 허용한다.
원래 Create/Delete Done/Unknown group에는 적용할 수 없다. 일반 recovery의 batch-only 경로도 LWS 우회로 쓰지 않는다.

현재 kube-apiserver는 workstation2다. 권한이 확인된 Pod metadata 읽기만 수행했고 이 노드에 host exec/config 접근을 하지 않았다.
읽은 command/args에 명시 audit flag가 없다는 것은 과거 audit/config/외부 로그가 없다는 증명이 아니다.
실제 historical audit 읽기·node/container native 사실 복구·과거 CPU 반환/정산 수용은 수행하지 않았다.
초기 scope/node 가정으로 거절한 진단은 성공 수에 넣지 않으며 metadata-only 분류 보정은 host 권한 확대가 아니다.
actual host/resource/source/credential/rollout·DB 접속/write/migrate·Unknown/Credit/quota/slot 변경·보존35DB 접촉0이다.

승인한 hostPID/Unconfined/SYS_CHROOT·SYS_PTRACE·SYS_ADMIN/RO root/RW exact platform parent는 같은 격리 pilot에서 재질문하지 않는다.
이번 검증에 그 host 변경을 새로 실행하지 않았다. NET_ADMIN/NET_RAW 확대나 privileged helper 우회는 없다.

## 다음 필수 개발·시험

P1-O3의 원래 live GPU custody/allocation **Close와 독립 release fact producer**를 연결한다.
device deny/Pod 종료/404/metadata/ACK를 Close·physical-return으로 바꾸지 않는다.
현재 중앙 적격·같은 사용자 LWS·모든 allocation 반환·기존 비영 정산·멀티노드를 실제 증거로 수용한다.
실제 시험에 필요한 최신 제품/node 묶음은 기존 공유 release/CAS/공식 설치 경로로 배포하고 현재 UID/권한/영향을 재확인한다.
과거 CPU Unknown 원래 증거 조사는 별도이며 새 GPU source로 소급 수리하거나 모든 과거 Unknown 강제 해제를 종료 조건으로 삼지 않는다.
이어 같은 P2 offline split DB/API/CLI/worker 여정→P3 배포·복구/RPO/RTO·RC·최종 전체 회귀다. 첫 배포판은 미완료다.
