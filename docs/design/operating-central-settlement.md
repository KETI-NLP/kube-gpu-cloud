# 운영 반환의 중앙 독립 심사·원자 정산·정산 후 claim CAS

2026-10-30 · 기준 `8ee4fa7d` · 개발 v0.829 후속 / schema066 유지.
[검증](../evidence/operating-central-settlement-2026-10-30.json) ·
[승인한 운영 계약](first-release-operating-contract.md) · [직전 원문 보관](operating-central-history.md).

## 완료 범위와 남은 수용

사전 pin과 원래 운영 종료 원문을 **기존 독립 attest/decide·중앙 회계·Credit 정산**에 연결하고,
정산 확인 뒤 **기존 원래 creator claim CAS**를 사용하는 명시적 운영 분기를 구현했다.
새 회계기·자동 승인·Unknown 일괄 해제는 없다. SQL001..066·lock·원본11·동결45는 그대로다.

로컬 계약·실패·경쟁·응답 유실 복구와 기존 물리 경로 회귀를 검증했다.
**실제 GPU/pilot·지원 다중노드·동일 설치 P2/P3·첫 배포판 수용은 미완료**다.
중앙 양성 시험의 원래 이력 projection은 TEST 포트이며, native claim 양성 시험의 중앙 영수증도 TEST 포트다.
원래 서명 S1/보관/current 검사는 별도 실제 로컬 서명·새PG 시험으로 검증했지만,
이를 두 rank 원래 S1→중앙→claim의 단일 실제 실행 수용으로 합산하지 않는다.

후속 [두 원래 S1 통합](operating-original-pair-integration.md)에서 이 로컬 TEST 대체 공백을 닫았다.
중앙 이력/receipt를 교체하지 않는 서로 다른 원래 owner·실제 로컬 HTTP/새PG·원자 정산·claim CAS의
정상/응답 유실·API 재시작/source 철회 3개와 관련52개를 통과했다. native GPU/root/NRI 양성은 여전히 TEST다.
실제 GPU/pilot·동일P2/P3/RC·최종 전수 수용은 별도로 남는다.

## 기존 경로를 잇는 순서

```text
GPU grant 전 원래 policy/source/signer prefix 중앙 pin
  → 원래 allocation·긍정적 member/anchor 종료·장치 grant 회수 영수증
  → 기존 raw 수집/ACK + 같은 prefix를 연장한 S1 불변 보관
  → 현재 NRI/source/head/raw 재검사 + 독립 attest/decide + 기존 원자 정산
  → 명시적 운영 정산 receipt 두 번 새 조회 + 원래 native/current 재검사
  → 기존 전체 장치 claim CAS + 같은 S1 intent/result
```

장치 grant 회수는 정산 **전** 종료 증거이며 creator 예약 index CAS는 정산 **후**다.
서로를 먼저 요구하는 순환을 만들지 않는다. 404/Pod 종료/원문 ACK·index 부재만으로 반환을 추정하지 않는다.

## 중앙 심사 계약

기존 release publisher의 `release` 서명 도메인과 API를 사용하되 body kind는
`serving-operating-release`, basis는 `exclusive-device-ownership/v1`로 구분한다.
`physical_backing_verified=False`가 필수다. 기존 물리 body의 전칭 부재 flag를 True로 꾸며 쓰지 않는다.
각 rank는 원래 target·policy·pin·운영 S1 SHA와 Close/runtime-end/fence/장치 ownership 영수증 SHA,
같은 allocation 종료 시각 및 Accepted current release session/head를 지칭한다.

운영 심사는 legacy의 candidate adapter가 없는 경로를 허용하지 않는다.
기존 group/workload/Credit 잠금 아래 최신 사용 후보와 원래 NRI link/source를 재검사하고,
중앙 pin·return 원문을 다시 canonical decode/서명 replay·literal prefix 대조한다.
pin은 원래 Open 시작 전이어야 하며 group/attempt/rank·전체 reference가 바뀌지 않아야 한다.
각 native source의 현재 등록/epoch/revision·동일 tenant/project·서명 raw/Accepted receipt/head를 대조한다.
두 rank·독립 identity/key·같은 node/boot/device/native binding이 모두 필요하다.
source 철회·gap/conflict·다른 head·영수증/원문 변경·coverage 누락은 부적격이며 hold를 유지한다.

기존 `serving_release_candidate_provenance`에 basis·원래 이력 식별을 불변 고정한다.
candidate의 accounting/release/settlement 권한 bit는 계속 False다.
실제 승인에는 기존 requester/reviewer 분리·현재 권한 재검사·동일 candidate CAS가 필요하다.
승인 직전 모든 증거를 다시 심사하고 기존 `settle()`의 usage/원장/Credit/예약·workload/event/audit를
한 UoW에서 처리한다. 감사 실패도 전체 rollback이다. 기존 물리 profile 3개는 확장하지 않았다.

## 운영 정산 영수증과 원래 claim 회수

기존 `/internal/v1/runtime-settlement:read`에 별도 profile
`gpu-platform-runtime-settlement-receipt/operating-v1`을 추가했다.
기존 물리 profile은 운영 정산을 읽을 수 없고, 운영 profile도 물리 정산을 재표기하지 못한다.
snapshot에는 운영 basis·`physical_backing_verified=False`·원래 이력 digest가 필수다.
기존 동일 DB snapshot의 terminal execution·source/session·NRI·독립 심사 권한·감사·원장/Credit 재계산을
재사용하며 원래 reference·allocation·고정 candidate/history가 같아야 한다. 새 회계기는 없다.

`runtime-gpu-claim-release/operating-v1`은 원래 운영 policy가 있는 실행에만 선택된다.
원래 구체 native/current/설치/creator chain과 typed 운영 producer를 유지하고,
원래 member/anchor 긍정 종료·같은 grant 세대를 다시 검사한다. 물리 모드는 기존 ALL 검사를 유지한다.
새 nonce의 중앙 receipt를 두 번 조회하고, 원래 allocation과 정산 chain이 동일한지 대조한 뒤에만
기존 `_cas_remove()`를 호출한다. 모든 장치 index를 먼저 검사하고 원래 claim만 제거한다.
다른 세대/foreign claim·중앙 조회 실패·기준/chain 변경은 제거하지 않는다.

intent/result는 원래 S1에 불변 기록한다. 응답 유실 뒤 같은 원래 보관자/권한으로 재진입해 복구하며,
완료 이력 재조회는 새 CAS나 native 재실행이 아니다. 기존 제어 응답·완료 metadata reader도 명시적 profile을 구분한다.
빈 index·서명 replay·보관 성공만으로 새 native/물리/회계 권한을 주지 않는다.

## 실제 실행한 검증

같은 **4,529 source 파일 SHA 전후**의 고정 묶음이며, 예비/다른 소스의 부분 통과는 제외했다.

| 전체 파일 묶음 | 파일 | 수집 | 실행·통과 |
| --- | ---: | ---: | ---: |
| 새 운영 계약·정산·claim와 원래 원문/current | 4 | 60 | 60 |
| 기존 중앙 정산·receipt·사용 회계 | 10 | 236 | 236 |
| 기존 claim/metadata 복구·제어·원래 실행/운영 생산자 | 8 | 308 | 308 |
| 권한·독립 source·물리/운영 분리·설치 probe | 7 | 150 | 150 |
| 고유 합계 | 29 | 754 | 754 |

신규38·실패/오류/skip0·경고 합8이며 모든 pytest/runner exit0·새PG pidfile0이다.
전체 프로젝트 **32,450은 수집만 / 전수 실행 미완료**다.
기존 TEST 함수의 AST·단언을 그대로 두고 원래 current reader의 1rank 양성/2rank coverage 거절 시험을 추가했다.
초기 TEST의 source 생성 시각·컨테이너 ID projection·프로젝트 소유 source/actor 가정을 보정했다.
미완료 진단 4회와 소스 변경 중 예비13/24통과는 최종 집계에 넣지 않았다.

새 **927파일 `41b8353f`**의7wheel·고정31의존성을 offline 설치하고 전체 설치 bytes를 대조했다.
공식 별도 fresh 설치는 개발 의존성 bridge 없이 CLI27/import54/recovery help3,
실제 로컬 TLS34연결·분리5DB역할·schema066 migrate→owner bootstrap→check·멱등을 통과했다.
TLS terminator/PG는 시험 도구이며 managed DB/pilot 수용이 아니다.
Ruff check/format22파일·mypy17모듈·diff/보존 검사를 통과했다.

비공개 감사 `.local/regression-evidence/operating-settlement-20261030/audit.json`의87참조와
SHA `fb942b00d689d5285fd60a42fc21ae722ddb84591977621881249b68dbe948c0`를 대조한다.
실제 cluster/GPU·ARM/V6/image 공급0·보존35DB 미기동/미마이그레이션이다.
이전 실제 ARM915/8863·중앙317의 수용 기록을 새927의 실제 수용으로 바꾸지 않는다.

## 다음 필수 P1-O3/R2 → P2 → P3

두 rank의 **같은 원래 S1**을 중앙 심사·승인·claim까지 잇는 통합 검증을 완료하고,
현재 환경/권한/UID/boot와 기존 승인 영향 범위를 새로 확인해 같은 최신 설치물을 실제 pilot에 공급한다.
같은 실제 GPU/LWS의 비영 사용·종료/grant 회수·head/ACK/current·중앙 정산·원래 claim CAS와
지원 다중노드를 검증한다. 이후 동일 설치 P2 offline TLS/분리 역할/API·CLI·worker 사용자 여정,
P3 복구/운영/RC·최종 고정 전수를 완료한다.
완료한 중앙 연결·원문 보관을 다시 구현하거나 내부 backing 연구·선택 UI·반복 승인을 새 gate로 추가하지 않는다.
