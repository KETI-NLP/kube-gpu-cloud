# v0.180 P1-O3 exact usage candidate validator

2026-09-23 KST, 기반 `52a6ef8`, schema057.
[v0.179 lifecycle receipt](nri-s1-pilot-lifecycle-receipt.md) 다음의 독립적인 로컬
구현으로, user LWS observation 원문과 allocation authority 자료를 기존
`ServingMeteringService`에 넘길 수 있는 exact usage 후보인지 순수 검증한다.
새 endpoint·DB·원장·Credit 계산기는 추가하지 않았다.

## 입력과 적격 조건

`usage_candidate_assessment`는 DB나 외부 시스템에 접근하지 않는다. adapter가 현재
권한 아래 읽어 제공해야 할 다음 snapshot만 받는다.

- 현재 group context, admitted rank별 node와 현재 2-Pod graph
- 두 rank의 `RecentReceipt` runtime link 및 batch/envelope/registration/head hash
- 각 link source의 current epoch/revision/profile/scope/boot
- rank별 allocation ID/generation, exact Pod/container, 전체 GPU UUID, 자원량,
  `started_at`과 명시적인 nullable `ended_at`, 서명 검증된 current raw/head/Accepted receipt hash
- 별도 accounting publisher와 기존 `serving-usage` body
- adapter가 고정한 capability별 accepted live profile policy

두 runtime source, 두 allocation authority, 한 publisher의 source ID, principal,
public key는 각각 달라야 한다. 모든 source는 같은 authority binding에 속하고 현재이며
철회되지 않아야 한다. runtime과 allocation source는 exact cluster/node/boot에,
publisher는 exact cluster에 묶인다. profile policy는 비어 있거나 mutable이면 거절한다.
따라서 client가 profile 문자열이나 capability를 넣어 live 권한을 만들 수 없다.

validator는 allocation과 report의 group/attempt/rank/node/Pod/container/device 수,
GPU·CPU·memory, 시작·종료 문자열을 exact 비교한다. 종료 증거가 null이면 그대로
null이며 `now`로 채우지 않는다. 그 뒤 기존 `gpu_platform.domain.serving_metering.usage`
함수를 호출해 context, publisher revision, sequence/previous hash, UTC 시간, graph,
admitted resources와 이전 report 불변 조건을 다시 적용한다.

## 출력과 권한 경계

불충분하면 `Ineligible`과 reason code/provenance만 반환하며 `usage_projection`,
`release_projection`, `metering_handoff`는 모두 null이다. 전부 일치하면
`EligibleForMeteringValidation`과 원래 body/hash·provenance digest, 그리고 기존
`ServingMeteringService.report`로만 전달하라는 handoff metadata를 반환한다.

후보는 서명을 만들거나 DB에 쓰지 않는다. `accounting_eligible=false`와
`release_verified=false`를 유지한다. 실제 report 수용 시 기존 service가 current
publisher, 서명, sequence, reservation을 다시 잠그고 공통 accounting·Credit Unknown
동기화·감사와 함께 한 UoW에서 처리한다. 합성 accepted profile을 넣은 단위 시험의
적격 결과는 live profile 승인이나 allocation/fence 권한이 아니다.

순수 validator **31/31**, observation/metering/allocation 관련 5파일 **166/166 통과**
(경고2)했다. 첫 sandbox DB 확장 실행은 새 `/tmp` PostgreSQL socket 시작 차단으로
순수 18통과·DB 44 setup error였고, 허용 환경의 새 임시 DB에서 기존 포함 62/62,
최종 관련 묶음 166/166을 확인했다. 전체 **4,656건은 수집만** 했다. 보존35DB와
실제 cluster/host/managed DB/GPU/회계 접촉·변경은 0이다.

다음은 current source snapshot/accepted profile을 공급하는 실제 adapter와 불변
provenance 저장/CAS를 설계하고, launch fence·independent deadline·physical release를
기존 challenge/attest/decide 경로에만 넘기는 release candidate validator를 구현하는
것이다. 그 뒤 격리 live source로 검증해야 한다. P1-O3 usage projector의 로컬 일부만
완료됐으며 release·live authority·P1-V1/V2·P2·P3는 미수용이다.
