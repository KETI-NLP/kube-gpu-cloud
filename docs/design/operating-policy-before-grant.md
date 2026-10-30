# 운영 반환 기준의 기동 전 고정

2026-10-30 · 기준 `f5d56b78` · 개발 v0.829 후속 / schema065 유지.
[운영 계약](first-release-operating-contract.md) · [검증](../evidence/operating-policy-before-grant-2026-10-30.json).

후속으로 [운영 생산자·v4 host·키 없는 원문 복구](operating-return-producer.md)를 구현하고 관련836개를 검증했다.
아래는 사전 고정 증분의 범위/시험 이력이며, 최신 다음 작업은 중앙 운영 심사와 기존 원자 정산 연결이다.

## 완료한 구현

원래 `OriginalGPUAllocationIssuer.select_operational_release(source, session_id=...)`가
기존 creator metadata/runtime lease 아래 `GPUOperatingPolicy`를 원래 signed dispatch journal에 기록한다.
별도 allocator·회계기·journal·source key를 생성하지 않는다. 선택 API는 신뢰된 원래 발행자의 내부 Python API이며,
host 실행 설정/공식 CLI에서 운영 모드를 선택하고 끝까지 정산하는 연결은 아직 미완료다.

선택에는 basis, target/intent/creator/device, 원래 allocation source와 별도 운영 release source,
release session 및 source 설치 설정 hash를 고정한다. source ID·principal·key의 독립성과
동일 cluster/node/boot·authority binding·device 범위를 검사한다. 실제 source의 기존 디렉터리/키/transport custody와
인증된 현재 registration 조회를 재사용하며, 느린 source 조회 뒤 현재 권한도 다시 검사한다.
호출자가 종료 시각·양성 반환 영수증·provider callback을 주입하는 API는 없다.

새 선택은 `AllocationAttempt`, 장치 grant와 사용자 Create/Start보다 먼저여야 한다.
기존 deadline anchor/timer 설치는 사용자 실행이 아니며 이 선택의 대체 증거도 아니다.
Attempt·Open·이전 snapshot 또는 불확실 native 효과가 있는 옛 실행에 운영 기준을 소급 추가하지 못한다.
기존 물리 모드 실패 뒤 운영 모드로 자동 fallback하지 않는다.

기록 직후 응답 유실/metadata 재열기에서는 같은 원문·source 설정·session만 다시 결합한다.
새 장치 효과 앞과 Open 확정/새 실행의 현재성 읽기에서 원래 source와 현재 registration을 다시 확인한다.
source 교체·철회·소실 또는 원래 발행자 소실을 옛 장치 installer로 우회하지 못하도록 보정했다.
선택된 replay 역시 Attempt 없는 DeviceAllow, Open 없는 Create/Start 및 운영→물리 fact 혼합을 거절한다.
선택 없는 legacy journal의 replay shape와 물리 경로는 유지한다.

이 기록은 **선택과 순서의 증거**일 뿐, GPU 반환·fence·정산 권위가 아니다.
새 source 등록/ACK만으로 예약·Credit·호출 slot을 해제하지 않는다.

## 장치 권한 회수와 예약 해제의 구분

다음 운영 생산자가 증명할 `device_ownership_released`는 원래 native 장치 grant 세대의 권한 회수이다.
creator의 `gpu_claims` 예약 index 삭제나 중앙 Credit hold 해제와 같은 동작이 아니다.
원래 실행 종료·재실행 차단·장치 grant 회수 기록을 대조한 뒤 중앙 원자 정산을 하고,
정산 확인 뒤 원래 claim CAS 반환을 수행하는 순서를 유지한다.
먼저 정산해야만 영수증을 만들고, 다시 그 영수증이 있어야 정산하는 순환을 만들지 않는다.
이번에는 기존 claim/회계 경로를 변경하거나 새 회수 영수증을 생산하지 않았다.

## 실제 검증

동일4509파일 SHA의 관련13전체파일 **497수집 / 497실행 / 497통과**, 신규42 포함이다.
allocation 묶음244, release 묶음253 모두 pytest/runner exit0·실패/오류/skip0이며 경고는 각각2/3이다.
32경쟁의 단일 기록, 기록 전후 응답 유실, source 재열기·metadata 복구,
권한/source 철회·기동 이후 기준 변경·legacy 우회·서명 replay 혼합을 시험했다.
장치 효과 뒤 철회되면 Open/재grant 없이 기존 claim을 보존하는 경우도 포함한다.

GPU/root/BPF/관리 runtime/current remote의 양성은 명시적 TEST fixture다.
로컬 잠금·서명 이력·SQLite·자기 CPU process/pidfd 및 기존 API/새 `/tmp` PG는 실제 실행했다.
등록한 두 최종 PG fixture의 `postmaster.pid`는0이며 보존35DB 접근0·실제 cluster/GPU 작업0이다.
처음 sandbox의 기존 deadline fixture 준비 오류32, 새 TEST의 잘못된 재시도 기대1실패,
이전 소스38통과와 검토를 위해 중단한 관련66부분 통과는 모두 최종497에 합산하지 않았다.
기존 TEST 파일은 수정하지 않았다.

**전체32,350은 수집만**이며 최신 단일 소스 전수 회귀는 미완료다.
새919파일/`b50739e0`의7wheel·고정 의존성31 offline 설치에서 CLI27·runtime import51·recovery help3을 확인했다.
공식 fresh install은 개발 dependency bridge 없이 수행했고 wheel 전체919 bytes도 소스와 대조했다.
이번 새 DB TLS/역할 여정·ARM/V6/image 공급·실제 pilot 수용은 하지 않았다.
실제 ARM915/8863과 중앙317은 변경하지 않았다.

Ruff check/format7파일·mypy evidence1모듈·diff check, SQL001..065·lock·원본11/동결45를 검증했다.
비공개 감사74참조 SHA는 `c1c2633f4695576fe5277f1de115138b4f985b067debc8756838a924a29f0bc5`다.

## 다음 필수 P1-O3/R2

운영 모드를 원래 host 실행 설정에 연결하고, global NVML ALL/내부 backing 연구와 구분한
원래 runtime end·launch fence·장치 grant 세대 CAS 회수 영수증 생산자를 구현한다.
이번 선택의 선행 순서와 네 영수증 원문/source/current를 대조하는 명시적 중앙 운영 심사를
기존 usage/release·원장·Credit 원자 경로에 연결한다. 과거 Unknown은 소급 해제하지 않는다.
이어 같은 실제 GPU/LWS 비영 정산·지원 다중노드→동일P2/P3/RC·최종 고정 전수다.
기준 사전 고정은 완료했지만 운영 반환 생산자/중앙 정산·첫 배포판 전체는 아직 미완료다.
