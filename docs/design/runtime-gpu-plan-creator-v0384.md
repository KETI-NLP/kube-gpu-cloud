# v0.384 — 원래 GPU pre-CID 계획과 최초 OCI bundle 연결

기준 `485aa78`, 개발 제품 v0.384·DB schema062.
[검증](../evidence/runtime-gpu-plan-creator-v0384-2026-10-07.json).
actual image350/node payload9b8e9c8/native pair365는 변경하지 않았다. 첫 팀 배포판은 미완료다.

## 계약과 구현

`OriginalDaemonCreator.application_plan()`이 원래 WorkloadBinding·CID 없는 allocation intent
plan·start-before·node/boot scope를 canonical metadata로 보존한다. CPU와 같은 creator/daemon의
held handle·metadata/RPC lock을 쓴다. 새 daemon·GPU 경쟁 lock·allocator·journal·회계기는 없다.
plan digest는 최초 RPC부터 유지한다. 계획은 실제 allocation/current/fence 권위가 아니다.

`OriginalDaemonMemberPlan`은 이 typed lease의 원래 계획·시간·같은 held handle을 생성 시 확인한다.
첫 install은 원래 authenticated store receipt를 저장하고 attempted를 먼저 고정한 다음,
같은 원래 RPC 중에만 lease를 target에 연결한다. 원문 CID로 intent와 spec0 RuntimeTarget을
다시 유도해 전체 신원을 비교한다. builder/원문/target 불확실성은 준비를 소모하며 새 builder나
다른 CID로 재시도하지 않는다. metadata worker 재시작은 같은 plan·lease·원문·listener를 쓴다.

기존 `handoff_bundle()`이 실제 입력 OCI raw/hash·directory/file pin·GPU spec·deadline·program/
image·env·storage/network/mount current를 검증하고 원래 config를 harden한 뒤, typed InitialBundle의
current를 재검사해 최종 spec target을 같은 lease에 고정한다. 최종 target은 원래 target에서
spec SHA만 바뀔 수 있으며 한 번 고정한 후 다른 spec로 바꿀 수 없다. 원래 spec0 target도 source/
input current 재검사용으로 유지한다. 임의 RuntimeTarget/hash만으로 최종 bundle을 등록하지 않는다.
source owner는 listener 소유 전 같은 held creator/daemon을 검사한다. idle accept에 lock을 추가하지 않는다.

full factory/native·Owned·중앙 현재 권한·head·CAS·불변 journal·usage/release/원장/Credit은 기존
경로다. bundle 검증과 lease는 실제 GPU context 회수/physical return/독립 fence 증거가 아니다.
Unknown을 timeout/API404/Pod 종료/누락으로 해제하지 않는다. 새 source로 과거를 소급 증명하지 않는다.

## 시험의 의미와 실패 이력

새 시험은 실제 로컬 kernel/pidfd·Go original store/enrollment·source·full factory를 사용한다.
중앙/current/native 권한·GPU·mount는 명시적인 TEST fixture이며 실제 positive GPU 수용이 아니다.
TEST native 거절은 준비 lease를 소모한다. 최초 node/원래 journal sequence0/거절1을 확인한 뒤
후속 admission 재검사도 실패해야 한다. TEST daemon의 error는 이 거절 경로이고 실제 성공이 아니다.
RPC의 private 예외 변환이 assertion을 가리지 않도록 body-completed assertion을 RPC 밖에 둔다.

초기12건 중2건 실패는 OCI 최종 spec 전환 누락과 재시작 TEST의 새 원문 대체였다. 실제 원문을
재사용하고 검증된 bundle 전환을 연결했다. 보정12건 중1건 실패는 TEST의 finished-denied 기대가
소모된 lease의 후속 거절과 맞지 않았기 때문이다. 초기 nullable mypy1건·TEST import 순서도
보정했다. 초기16건 통과는 RPC assertion masking 보정 전 결과이므로 최종 수에 합산하지 않는다.
body-completed guard가 초기5건의 가려진 실패를 드러냈다. 정확한 `rejected` 카운터와 원래
launch publication을 확인하고, 예외 원문/locals 없이 최초 실패 파일명·행만 보존했다.
초기 incremental 전체 mypy의 import8 오류는 clean `--no-incremental`515 통과와 구분한다.
최종 관련·설치·정적/보존 결과는 검증 자료와 최신 status에 별도로 기록한다. 이전 v383의 전수/
관련 결과를 새 소스 통과로 올리지 않는다.

최종 source1,215에서 관련10파일295는 비중복151/144 원래 두 Popen 모두 exit0·수집/실행/통과·
실패/오류/skip0·source 전후 동일·558.220초다. 전체402파일9,902는 수집만이며 새 소스 전수 통과가 아니다.
fresh offline7/31/entrypoint27/payload591·공식 로컬 API/CLI/worker 재시작6/dump restore·새 wheel-only
16/16과 제품 module307의 새 설치 prefix를 확인했다. 개발 pytest/TEST만 append하고 editable .pth나
개발 제품 bridge를 쓰지 않았다. 초기·이전·설치 수는 최종295에 합산하지 않는다.
Ruff/format1,046·clean mypy515·보호63/11/45/native62/history·64닫힌 참조 SHA가 통과했다.

## 다음 필수 구현·검증

P1-O3의 실제 cooperating allocation issuer/current provider와 운영 kubelet-facing CRI 진입점은
여전히 미완료다. 이 조립은 설치가 공급하는 원래 builder/factory 자원에 의존하며 default-positive
provider나 기존 RKE2 containerd를 새 Python creator의 자식으로 채택하는 운영 설치물이 아니다.
실제 GPU allocation·독립 deadline/launch fence/physical release와 동일 실행의 비영 중앙 정산·
멀티노드를 수용해야 한다. 이어 동일 offline P2 공식 API/CLI/worker 여정, actual P3 복구/RPO/RTO와
고정 RC다. 선택 기능·새 DB/tenant 우회로 첫 배포판 종료 조건을 바꾸지 않는다.

이번 actual cluster/host/NET/GPU/RBAC/자격/DB/Unknown 변경 및 보존35DB 접촉은 0이다.
승인된 동일 host 조합은 반복 질문하지 않는다. 별도 global RKE2/kubelet/CRI endpoint·CNI 변경을
구현 없이 적용하지 않으며 denied 변경을 기존 privileged helper로 우회하지 않는다.
SQL001..062/uv.lock63·원본11·동결45·native62·역사 원문을 보존한다.
