# v0.422 — 원래 GPU enrollment의 현재 중앙·Pod metadata 연결

기준 `fc0bd76ceccc2d48aaa2e4e2231578a59e003c28`/schema062.
[현재 상태](status.md)/[남은 필수 티켓](../handoff/sol-development/04-remaining-work.md).
[검증 증거](../evidence/runtime-gpu-host-metadata-v0422-2026-10-08.json).

## 실제 운영 입력에서 확인한 누락

기존 GPU assembly/service의 `factory.current_reader`는 설치자 callback에 의존했다.
로컬 fixture는 양성 callable을 제공하지만 그것을 실제 host/Pod/current 권위로 채택할 수 없다.
`OriginalGPUHostMetadataCurrent`는 같은 service/assembly/lease와 원래 authenticated enrollment plan의
target/receipt에서 metadata 현재성을 파생한다. 원래 service의 factory에서 current_reader를
생략/None으로 선언하면 assembly가 이 concrete reader를 한 번 구성하고 member에 공급한다.
기존 explicit typed callback API는 보존하지만 실제 수용 증거로 자동 승격하지 않는다.

이는 기존 중앙 권한과 실제 graph를 연결하는 pre-native read 경로다. 새 allocator/fence/source grant·
key/journal/회계기·상태 권위를 만들지 않는다. startup CLI의 완전한 GPU 설정 공급까지 구현한 것은 아니다.
공식 source/admission/S1·signed first/restore custody 및 final-target allocation head·canonical CNI/native OS를
닫힌 운영 시작 입력에 공급하는 작업은 여전히 남는다.

## 원래 신원과 현재성 검증

reader는 source request나 JSON의 UID/PID로 plan/target을 새로 선택하지 않는다.
동일 service의 원래 plan·같은 lease가 이미 bind한 exact target·보존된 원래 store receipt,
중앙 preparation·graph/client를 고정한다. mutable target/binding·receipt·prepared data와 plan policy도 검사한다.
다른 service/plan/graph/reader, 같은 값의 다른 target, 최종 spec target 또는 create 이외 작업을
I/O 전에 거절한다. repr에는 private template·경로·비밀을 담지 않는다.

각 metadata 현재성 검사에서 기존 `RuntimePermissionRemote.prepare_member()`를 재호출한다.
원래 nonce·target/binding·시각·권한·ownership·false authority ceiling을 검증하며,
fresh member 내용이 처음 고정한 preparation과 정확히 같아야 한다.
응답 유실/거절/시각·정책·LWS/template 변경 시 이전 positive를 cache/fallback/retry하지 않는다.

member constructor 이전에는 original receipt의 Pod 이름으로 기존 actual graph를 조회한다.
`OriginalMemberGraph.before_enrollment()`는 receipt를 검증하고 namespace/node/runtime class/LWS/Pod의
현재 원래 UID/ownership/role/template를 확인한다. graph receipt/attempted를 변경하지 않으며,
Pod Ready/CID 발견이나 synthetic receipt를 만들지 않는다. 원래 이후 enroll이 그대로 한 번 소비한다.
enroll 뒤에는 동일 graph에 동일 receipt가 유지되는지와 현재 graph를 다시 확인한다.
검사 전후 같은 original lease loss/COMPLETE host와 local identity/policy를 재검사한다.
같은 검사의 중복 plan/target host poll을 줄이되 중앙·Kubernetes I/O 양쪽 original admission은 유지한다.

## metadata와 native 권위 분리

metadata `CurrentRuntime`의 permission/ownership은 위 현재 중앙 응답과 original Pod graph 검증에서만 나온다.
allocation_current/source_current/independent_deadline_current는 항상 false이고 launch_fenced는 true다.
여기서 fenced는 launch를 허용하지 않는 gate 값이지 GPU 집행/독립 fence/물리 반환 증거가 아니다.
metadata 결과로 Create/Start를 실행하거나 Credit/Unknown을 해제하지 않는다.
최종 bundle의 기존 handoff는 같은 native inputs로 `InstalledGPUCurrent`를 materialize하고
native factory의 reader를 대체한다. metadata reader는 final target/native operation을 받을 수 없다.
owned 네이티브 복구·usage/release/원장/Credit·기존 signed custody의 권한 검사는 변경하지 않는다.

metadata worker 재시작은 같은 reader/plan/receipt/member/source를 재사용하며 중앙 권한은 다시 조회한다.
whole owner 소실을 새 metadata reader/키/journal로 채택하지 않는다. 기존 source의 Finish/drain은
원래 held daemon 인증으로 분리되어 있으므로 새 admission 거절을 물리 반환이나 강제 cleanup으로 해석하지 않는다.

## 검증 수준과 남은 수용

새 시험은 실제 로컬 Go/store·Unix socket·pidfd·불변 enrollment를 사용한다.
host/S1/PID1·중앙/Pod/GPU 양성은 명시적 TEST이며 실제 pilot authority 증거가 아니다.
nonce/ceiling/permission/template·유실·foreign target/operation/plan/receipt/graph·Pod404/UID/LWS/host 소실,
원래 worker 재시작·before-enrollment의 비변경/foreign receipt를 시험한다.
source/새 offline 설치본의 최종 결과와 whole collection-only 수는 연결된 검증 자료에 기록한다.
TEST dependency-site/peer repo import, 정식 offline API/CLI/worker 여정, actual pilot rollout을 별도로 구분한다.

고정 source1,293·관련15파일 source504/504·636.911초와 새7제품31의존성 offline prefix504/504·630.691초가 통과했다.
신규27 양쪽 통과·사례 동일·각 원래4 Popen terminal/JUnit·실패/오류/skip0이며 제품 module381는 새 prefix다.
628payload/current7wheel·Ruff/format1,129/mypy552·보호63/11/45/native62/history·직전 private75항목 대조가 통과했다.
전체441파일11,171는 수집만·전체 회귀 실행/통과0이다. 이 수는 관련504 실제 실행과 별개다.

최초 예비26 사례는 마지막 수정 전 소스다. ceiling 음성 시험의 잘못된 extra field를 실제
`execution_enabled=True`로 수정했고 원래 plan policy 음성 사례를 한 개 추가했다.
중복 host 재검사도 정리했다. 최초 artifact를 최종27 통과로 올리거나 최종 수에 합산하지 않는다.

예비26은21통과/5실패였으며 순수 graph 사례가 runtime class 없는 기본 TEST target을 사용했다.
기존 `class_target()` fixture만 적용했고 권한/graph gate를 낮추지 않았다. 별도 첫 순수 재시험의
offline Go build setup 오류5도 보존한다. 기존 캐시를 명시한 재시험은5통과/22선택 제외였다.
첫 고정 회귀가 진행 중일 때 이 TEST 한 파일을 수정했으므로 그 manifest와 최종 manifest를 구분한다.
원래 진행 중인 process는 중단하지 않고 종료/JUnit/manifest 불일치를 보존하며 최종 fixed-source green으로 올리지 않는다.

이번 실제 cluster/host/GPU·pilot 제품 API/managed DB 접촉·mutation/rollout은 0이다.
마지막 scope/image350는 v420 actual 기록, node capsule416은 직전 설치 수용, Unknown/Credit은 v418 API 기록이다.
이번 현재성 재검사/해제로 표시하지 않는다. 보존35DB에 접촉하지 않고 SQL001..062/uv.lock·원본11·동결45·
native62·역사 원문/실패/Gap을 보존한다. 같은 승인 host 조합은 재질문하지 않는다.

다음 P1-O3는 **동일 original source/session의 final-target allocation head와 signed first/restore custody를
운영 설정에 연결**하는 것이다. 이어 canonical CNI/native OS·actual startup/GPU/whole-owner 소실/전체 반환,
기존 중앙 적격 비영 정산·지원 멀티노드 → same actual P2→P3/RC·최종 전체 회귀가 남는다.
live7→legacy8 Known 복제·새 key/journal·tenant/project/SQL 우회를 하지 않는다. 첫 배포판은 미완료다.
