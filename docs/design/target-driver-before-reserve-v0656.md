# v0.656 — 공식 예약 전 target 관측 호환성 검사

기준 `b783ee3` / schema062. [검증 증거](../evidence/target-driver-before-reserve-v0656-2026-10-16.json).
P1-O3/R2 공식 사용자 경로의 실패 순서 보정이다. **사용자 GPU 실행·전체 반환·중앙 정산이나 첫 배포판 완료는 아니다.**

## 발견한 경계와 변경

v655의 실제 pin 수명 검증은 공식 사용자 실행을 대신하지 않는다. 공식 native frame은 여전히
예약 전 NVML ALL 검사를 요구하며, 실제 capture의 exact kernel/module 검사는 예약 후
`GPUDriverCaptureStart` 다음에 수행됐다. 호환 불일치를 그때 처음 발견하면 원래 실패/Unknown을
보존해야 한다. 가능한 읽기 전용 불일치는 첫 예약 전에 발견하되 뒤의 검사를 없애지 않는다.

`runtime_target_driver_preflight.preflight`는 기존 `_context`·`_compiled_profile`·`_loaded_profile`을
재사용한다. 명시적 v1/v2 profile·원래 PID/TID/root·host PID namespace·boot·driver580.178.04,
kernel7.0-1019·원래 root-owned module 전체 SHA/loaded build-id/srcversion과 UVM 버전을 읽고
전후 현재성을 확인한다. 새 trace thread·GPU FD·BPF map/program/link·pin·S1·claim·grant는 만들지 않는다.
정적 metadata 호환성일 뿐 hook 부착 성공, 누락 없는 capture, ALL 조회 지원을 검증하지 않는다.

공식 embedded `runtime_first_driver_probe.probe_execution`은 검증된 설치의 선택 필드
`target_driver_observation`이 있는 경우에만 이를 수행한다. 명시적 null/미지원 profile은 생략하지 않는다.
입력은 canonical copy로 분리한다. 그 다음 **기존 `probe`의 NVML ALL 검사를 반드시 그대로 수행**한다.
profile이 없으면 이전 ALL 결과 shape를 유지한다. 성공한 경우만 기존 preflight 결과 아래
`target_driver_preflight`를 보존하며 모든 capture/실행/반환/정산 권위는 false다.

공식 native frame의 순서는 compatibility → 기존 ALL → FirstBootstrapJournal → bootstrap ready →
기존 중앙 예약/실행이다. bootstrap packet은 기존 source/SHA sealing을 재사용하며 별도 wire/provider/
키/source/상태 권위/회계기는 없다. 예약 뒤 원래 capture의 compile/loaded/current·pin·Ready/grant
검사는 변경하지 않았다. 오래된 성공 preflight를 cache하거나 새 owner·actor로 재채택하지 않는다.
first startup의 다른 선행 credential/native 준비가 전혀 없다는 의미는 아니며, 이 보정은 기존
bootstrap ready/중앙 예약 이전 경계에 한정한다. 실패 시 기존 finally/own cleanup을 유지한다.

## 실제와 LOCAL 증거

같은 승인 Spark node/boot·cluster/product/system namespace UID·subject·기존 helper UID/owner/image·
Ready/hostPID/RO host root/exec 권한을 전후 확인했다. 기존 helper 안에서 현재15개 module을
고정 SHA/순서로 메모리에 공급했고 개발 파일을 host/설치물에 덮어쓰지 않았다.
v1/v2 각각 exact module SHA/build-id/srcversion·UVM 버전 일치를 실제 읽기 전용으로 확인했다.
GPU FD/BPF/새 thread·Pod/ConfigMap/mount/RBAC/OS·제품 rollout·DB 접속/35DB 접촉0이다.
실제 NVML ALL 재시험·사용자 reserve/grant/GPU 계산/S1/archive/headACK/정산은 수행하지 않았다.

첫 로컬 launcher의 `scripts` import 경로 누락은 원격 접근 전 종료였다. 첫 원격 payload는 구 제품
image616에 없는 순수 evidence module import에서 종료했다. BPF/GPU/native 실행 효과 전이며
실패 원문을 보존했다. 누락된 현재 contract module을 같은 source manifest로 메모리 공급한 별도
원문 출력에서 최종 읽기 전용 검사를 수용했다. 제품·kernel 검사 완화/드라이버 재업그레이드는 없다.

LOCAL은 실제 ctypes TEST ELF·CPU Popen/pipe·원본 packet SHA와 순서·원래 권한 상실/호환 실패·
명시 profile·legacy shape·NVML 실패와 같은 세션 cleanup·재시작 시 재검사를 검증한다. 긍정
kernel/driver/central 포트는 TEST이며 실제 host metadata 검사와 합산하지 않는다.
최종 관련9파일 **277 수집/277 실행/277 통과·신규22**·경고2·실패/오류/skip0·collection/JUnit exact,
JUnit114.324초·프로세스 exit0이다. source1631 전후SHA 일치·기존1625 SHA 불변이다.
예비94pass·최종 관련277pass와 전체 프로젝트 회귀(수집/실행0)는 구분한다.
설계 링크/원본11 hash·OpenAPI·CRI proto·Ruff/check-format·diff·보호 경로 불변의 정적 검사7개도 통과했다.
기존 SQL001..062/uv.lock/원본11/동결·서명 원문·민감 dump·oldGap/Unknown180을 보존한다.

## 남은 필수 개발·시험

이 결과로 기존 ALL/first-driver gate를 통과했다고 표시하지 않는다. P1-O3/R2는 지원580에서
대상 allocation의 shared/export/deferred/DMA·독립 end/fence/완전 host FD-VMA를 닫는 적격 출처와
현재 ALL 호환 경계를 해결하고, 공식 같은 user grant 전 capture/S1·GPU 실행·raw/archive/headACK/
current를 기존 중앙 비영 usage/release·원장·Credit 정산까지 수용해야 한다. 원래 Gap을 보존하며
부분 목록·pin/계획 정리·빈 FD·timeout을 전체 반환으로 승격하지 않는다.
이어 다중노드 학습/추론·진척/ETA·중지/drain → 같은 설치 P2 offline/TLS/분리 역할/API·CLI·worker/
복구 → P3 지원 범위/장애·복구/runbook/RC·고정 소스 전체 회귀다. 제품 b401f05/image616과 구분한다.
