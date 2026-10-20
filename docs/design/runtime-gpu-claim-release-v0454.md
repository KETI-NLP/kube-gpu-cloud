# v0.820 — 반환 시각 선행 증거 결속과 claim 회수

[현재 physical v2 계약](runtime-gpu-physical-fact-v0450.md)이 v819에서 남긴 LOCAL 소급 패턴을 보정한다. fresh physical 검사와 아직 완료되지 않은 claim CAS에는 Close 안의 원래 선행 driver witness가 필요하다. 기존 중앙 receipt·현재 권한·독립 source·원래 guard·intent/CAS/result는 유지하며 과거 Close/서명 fact를 고치지 않는다. 완료 이력 재조회는 새 CAS가 아니고, legacy raw replay는 새 반환 권위가 아니다. 실제 qualified backend/사용자 LWS 정산 수용은 여전히 별도다. 아래 v819의 미해결/다음 작업은 당시 이력이며 최신 status/04를 우선한다.

# v0.819 이력 — claim 회수의 원래 native guard 연결 보정

현재 구현은 실제 bootstrap과 같은 **CentralRuntimePermissions → 원래 등록된 OriginalNativeCurrentReader → 같은 InstalledGPUCurrent**를 요구한다. v454의 직접 reader 가정이 정상 연결을 거절하던 결함을 보정했다. guard를 제거하거나 임의 wrapper를 풀지 않는다. 같은 authority/native/등록 slot/inner reader/원래 pin을 중앙 I/O 전후의 기존 `bound` 검사에서 다시 확인한다. bare reader·닫힌 guard·같은 타입의 복제 객체도 회수 권한이 아니다.

기존 중앙 Approved receipt·독립 deadline/fence/physical producer·원래 custody/claim·현재 권한·metadata→S1 잠금·불변 intent→CAS→result를 그대로 사용한다. 완료 history 재조회는 새 fact/CAS를 만들지 않고 새 foreign claim을 보존한다. 새 계정·회계기·API·SQL·host 변경은 없다. TEST fixture의 직접 연결도 실제 concrete guard 구성으로 바꾸었으며 GPU/OS/중앙 양성 포트는 여전히 합성이다. [최신 검증 기록](../evidence/claim-release-native-guard-2026-10-21.json)을 따른다.

## 다음 P1-O3/R2-A — 반환 시각의 선행 증거 공백

별도 LOCAL 재현에서 논리 Close 뒤에 처음 만들어진 driver reader의 늦은 양성 inventory만으로, 과거 Close의 `ended_at`를 `released_at`로 쓰는 fact를 발행할 수 있었다. 이것은 **현재 계약이 해당 패턴을 허용한다는 재현**이지 실제 GPU가 늦게 반환됐거나 pilot에서 잘못 정산됐다는 증거는 아니다. 이번 guard 보정으로 해결됐다고 표시하지 않는다.

다음 증분은 같은 원래 실행의 종료 시각 이전 적격 관측을 내구 S1에 결속하고, 늦은 관측·원래 witness 누락·재시작·응답 유실·경쟁을 검사해야 한다. 과거 서명 Close/fact/Gap은 고치지 않으며 새로운 관측으로 과거를 소급하지 않는다. 논리 종료와 물리 반환을 계속 구분하고, 원래 R580 backend의 적격성 및 독립 end/fence/FD-VMA를 대체하지 않는다. 이 공백과 실제 적격 backend가 닫히기 전 실제 반환·LWS 정산 수용을 선언하지 않는다. 선택 GSP/공용 queue 관측을 모든 실행의 새 필수로 바꾸지 않는다.

아래 v454의 시험 수와 다음 작업은 당시 이력이다. 현재 순서는 최신 status/04를 우선한다.

# v0.454 이력 — 정상 original claim lifecycle·기존 S1 intent/result·CAS

기준 `32a3f2ccf7a4a32f7f24f52727f74990c624d017`/schema062.
[검증](../evidence/runtime-gpu-claim-release-v0454-2026-10-08.json)을 따른다.
v453의 중앙 읽기를 실제 기존 creator claim index의 정상 해제 경로에 연결했다.
새 회계기·DB·source/key·kernel mutation·Unknown 해제·새 상태 권위는 없다.

## 정상 처리와 현재 권한

기존 authenticated mTLS `claim-release`는 원래 target/custody SHA와 settlement UUID만 받는다.
다른 작업의 기존 3필드 계약은 유지한다. 경로/원문/시간/성공 bit/provider callback은 입력받지 않는다.
controller peer의 현재 Owned/state 권한을 재검사하고 concrete original GPU issuer를 호출한다.
consumer는 exact `CentralRuntimePermissions`·원래 InstalledGPUCurrent·pinned GPU binding/ref/program을 요구한다.
현재 중앙 Approved/원래 closed allocation/독립 candidate/provenance/head·reviewer·원장/Credit 검증은 v453의 동일 API다.

같은 creator metadata→S1 journal 잠금을 사용한다. Closed와 원래 deadline/fence/physical signed 원문 및 세 concrete
original producer가 필요하다. source/key/policy/node/issuer를 재검사하고 physical producer의 원래 root/end/ALL-driver
readback을 중앙 I/O 전후에 수행한다. 로컬 signed fixture·Closed·ACK·Pod 종료만으로 해제하지 않는다.
원래 Closed allocation과 중앙 receipt allocation을 정확히 대조한다. native 여섯 CEILING bit는 모두 false다.
`claim_release_recorded=True`는 기존 S1 완료 기록의 projection이지 새 physical-return/정산 권위가 아니다.

## 불변 intent → CAS → result

기존 signed S1에 `GPUClaimReleaseIntent`를 먼저 fsync한다. original target/custody/creator·Closed·세 독립 원문 digest·
새 nonce의 query/검증 receipt를 묶는다. replay는 원래 signed chain과 allocation을 검증하며 중복 intent/result나
intent 없는 result를 거절한다. journal replay 자체가 live/native 권위는 아니다.

intent 뒤에 중앙을 **다시** 읽고 원장/후보/출처/정산 chain이 같은지 대조한다. DB snapshot 시간과 nonce만 새로울 수 있다.
최종 원래 native/current 검사를 포함해 기존 10초 응답 시간 경계를 적용한다. 권한 철회/현재 source 소실이면 claim을 유지한다.
잠금 아래 전체 device index를 먼저 대조한 뒤 동일 original claim만 제거한다. foreign device 하나라도 있으면 아무것도 지우지 않는다.
그 뒤 `GPUClaimReleaseResult`를 같은 journal에 fsync한다. 다른 workload/tenant의 회계·hold/quota/Unknown을 쓰지 않는다.

## 응답 유실·중단·재열기

intent 전 실패: claim과 원래 chain 불변. intent 후 실패: 원래 intent를 보존하고 fresh 중앙/native를 재검사한다.
CAS 뒤 result IO가 유실될 수 있다. 같은 원래 owner/lease/handle을 유지하는 재진입에서 durable intent와 새 중앙/native 증거를
필수로 검사해 동일 claim 또는 중단된 batch의 missing entry만 복구한다. missing 자체는 반환 증거가 아니다.
repair thread의 `_claimed` 예외는 원래 intent가 있고 같은 issuer thread/잠금을 소유한 범위에서만 적용하고 finally로 제거한다.
foreign/new claim은 지우지 않는다. 아직 intent가 없는 missing claim은 거절한다.

완료 result 재조회는 현재 중앙 권한과 원래 binding을 다시 확인하되 새 CAS/native fact를 만들지 않는다.
이미 닫은 driver를 history 재조회에 다시 요구하지 않으며 이후 새 claim이 생겨도 그대로 보존한다.
다른 settlement UUID·새 owner/creator/boot·fork·빈 index로의 임의 adopt는 허용하지 않는다.
원래 allocation 재호출은 기존 Closed raw 재전송일 뿐 regrant/reopen이 아니다.

## 시험과 증거 수준

신규31: 정상/32 경쟁·intent/result 전후 유실·SQLite S1 close/reopen·현재 권한 철회·마지막 native/source/lease 소실·
post-transport slow-current 시간 만료·fork·mTLS closed shape·foreign/new claim·두 device batch 대조다.
SQLite 재열기는 **같은 살아있는 owner/원래 pidfd/kernel custody**다. whole-host 교체/재시작 수용이라고 표시하지 않는다.
두 device batch 단위 시험은 index 알고리즘이며 실제 두 GPU 반환의 증거가 아니다.
실제 로컬 pidfd/S1/잠금/mTLS와 GPU/root/driver/새 consumer 중앙 양성 TEST를 구분한다.
관련 실제 fresh `/tmp` PG/API·v453 중앙 검증 회귀도 함께 실행한다. consumer+actual GPU+제품 중앙 E2E 수용은 아직 없다.

최종 source1,369·신규31·관련27파일776 case·7제품31잠금 의존성 offline wheel이다.
최종 source/새 offline prefix 각각 **776 수집/실행/통과**·fail/error/skip0이다.
각 original6 Popen terminal/JUnit·동일776 case ID·제품 module 출처는 검증 JSON이다.
전체482파일12,886은 수집만·전체 회귀 실행0이다. Ruff/format1,205/mypy587 통과다.
예비20 및 추가10 통과는 이전 중간 소스이며 최종에 합산하지 않는다.
SQL/lock63·원본11·동결45/native62/history·453 private102·보존35DB 접촉0 유지다.
이번 actual cluster/node/Secret/DB/Unknown·host exec/재조회0이다. actual API/worker435·node452 제품451은 이전 v452 기록이다.

## 다음 필수 개발·시험

1. 같은 승인 target의 공식 최신 제품 설치/중앙 연결과 original CPU Unknown의 충분한 native/custody 증거·정상 복구/current 적격을 처리한다.
   v3 original pre-pin/root/member·독립 출처·NVML 철회/재시작/VMM/DMA/부분·전체 반환을 실제로 검증한다.
2. 같은 사용자 LWS 비영 중앙 정산→이 original claim lifecycle의 실제 수용·멀티노드 학습/추론·진척/ETA·중지/drain.
3. same P2 official offline TLS/분리 DB/migrate→owner bootstrap→check/API·CLI·worker 여정→P3 운영/장애/upgrade/
   backup-restore/RPO-RTO/RC·고정 RC 최종 전체 회귀.

완료한 local reader/observer/claim 구현을 반복하거나 선택 기능·새 tenant/project·임의 SQL/timeout으로 우회하지 않는다.
이미 승인한 동일 host 보안/namespace/목적지는 재질문하지 않는다. 실제 환경/권한/영향을 확인한다. 첫 팀 배포판 미완료다.
