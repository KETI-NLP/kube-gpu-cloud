# v0.679 — 페이지·DMA·import의 세대 보존과 전향적 연결

기준 `9e5fd7b` / schema062. 제품 배포 기준은 source `8d66ad3` / image675이며, 이번 변경은 개발 코드와 LOCAL 시험이다. [검증 기록](../evidence/typed-resource-generation-graph-v0679-2026-10-16.json)에 최종 수집·실행·통과와 원문 SHA를 기록한다. 첫 배포판은 미완료다.

## 해결한 구현 공백

기존 `linked_sample`은 page 객체 주소와 DMA의 backing 주소를 나중에 대조한다. 기존 component는 주소 재사용을 오류로 거절하지만, DMA map 진입 전에 생성된 다른 수명이나 map 도중 교체를 세대 신원으로 묶지 못한다. 이를 전체 target 원래 관측에 그대로 합치면 안 된다. 이전 API·진단 결과는 그대로 보존하고, 새 내부 composite에 생성 세대와 map 진입 시점의 dependency를 구현했다. 과거 주소 연결 결과를 세대 증거로 소급 해석하지 않는다.

## 구현 계약

- 기존 generator·현재 권한/원래 PID·TID·CPU/FD 소유·닫힌 public hook와 정리 경로를 재사용한다. resource generation은 명시적인 새 옵션이며 기본 RM/UVM/OS/RW·이전 모든 모드의 bytecode를 보존한다.
- system page, contiguous page, DMA map, DMA-BUF import 네 종류를 고정한다. 각 종류는 고유 counter·master·history를 가진다. 종류별 보존 가능한 생성 세대는1024개이며 초과는 오류로 거절한다. 완료 세대도 삭제하지 않고, 새로운 관측으로 옛 세대를 채택하지 않는다.
- master는 `generation + phase` 한 word다. 성공 public 생성의 원문 신원은 history에 write-once로 남고, flags는 예약→성공 publication→free 진입→양성 free 복귀로 단조 증가한다. 재사용은 이전의 양성 복귀와 동일 stamp에 대한 CAS가 모두 맞아야 한다. 실패 행/오류를 지우거나 CAS loser를 재시도하지 않는다.
- DMA의 public input backing은 map **진입 당시** live page의 종류·세대를 고정하고 map 복귀 때 같은 live stamp를 재검사한다. 진입 당시 없던 페이지가 나중에 같은 주소로 나타나도 연결하지 않는다. 양 종류의 live 주소가 모호하면 거절한다. 처음부터 미관측/retired/preexisting인 backing은 unresolved로 남긴다.
- DMA public device/count와 unmap 성공, import의 원래 FD/creator를 보존한다. 공개 인자와 output slot만 읽으며 private NVIDIA 구조체를 역참조하지 않는다. 커널 주소·generation token·원문 FD는 보고서/로그로 내보내지 않고 내부 map 대조에만 사용한다.
- page 두 관측을 먼저 준비한 뒤 DMA와 import를 준비한다. 부분 setup은 원래 FD를 역순으로 정리하고 composite는 다시 시작하지 않는다. 현재 권한/CPU·원래 map·scope·16 hook의 zero-miss/원래 descriptor와 같은 안정된 모든 history를 전후 대조한다. 관측 실패는 sticky이며 다음 조회가 성공했다고 이전 실패를 지우지 않는다. 관측 실패 자체가 FD를 정리하거나 planned end를 만들지는 않는다. 원래 owner의 명시적 close(또는 context 종료)까지 FD를 보존한다.

코드: [고정 bytecode](../../packages/agent/src/gpu_platform_agent/runtime_rm_resource_program.py), [원래 FD composite·이력 대조](../../packages/agent/src/gpu_platform_agent/runtime_rm_resource_graph.py), [기존 generator의 opt-in 연결](../../packages/agent/src/gpu_platform_agent/runtime_target_driver_trace.py). [시험](../../tests/test_runtime_rm_resource_graph.py)은 CPU/TEST map·public ABI 포트이며 실제 kernel verifier/관측이나 GPU 수용이 아니다.

## 영향 범위와 유지한 경계

이번 증분에서 실행 cluster/원격host/GPU/운영 DB 변경·접속, 추가 observer 설치, source/key/epoch 회전·등록, 실제 GPU 실행, 보존35DB 시작/migrate는 **0**이다. 다음 실제 적용 전 대상·boot·driver build·original cgroup·현재 권한·기존 승인과 영향을 새로 대조해야 한다. 이 composite의 예정 자원은 public hook16개·원래 map20개·소유 FD68개(각17개)이며, 원래 actor/pin/S1에 아직 설치하지 않았다. 권한 추가·persistent hook·driver/firmware 교체·전역 attach 범위 확대를 이번 코드로 실행하지 않는다.

`OriginalGPUReleaseSources`와 `OriginalGPUDriverInventory.quiescent`의 RM USER-only 거절은 그대로다. 중앙 usage/release·원장·Credit/tenant 보호·CAS·불변 감사·SQL001..062와 uv.lock, 원본11/동결 자료를 수정하지 않았다. 기존 Gap·Unknown180·예약·hold·호출 slot은 건드리지 않았다. 제품675는 재배포하지 않았으며 마지막 실제 수용은 v678 증거를 참조한다.

이 구현은 정확한 관측 dependency이지 적격 전체 반환 producer가 아니다. import release는 exporter/peer의 반환이 아니며, 생성 관측 밖의 preexisting/pool/firmware와 shared/export/deferred 완전성이 여전히 필요하다. 원래 end/fence/전체 host FD-VMA·S1 current/내구 원문·headACK·중앙 심사를 대체하지 않는다. 모든 whole-return/authority 표시는 false다.

## 실제 실행한 검증과 보존

최종 관련27파일 **1623 수집/1623 실행/1623 통과·신규265**이며 실패/오류/skip0·경고2, JUnit 3182.222초다. 수집 node ID와 JUnit testcase가 정확히 일치하고, 고정 source1679개의 전후 SHA가 일치한다. 기존1676 중 generator1개만 변경·새 production2개/TEST1개 추가이며 기존1675개는 SHA 그대로다. 별도로 기준 generator의56 bytecode 전체를 byte-for-byte 대조했다. 원래 v678 private 증거203개 SHA를 재검증했다. 전체 프로젝트 수집/실행은0이며 이 관련 회귀를 전체 통과라 쓰지 않는다.

예비 신규83통과 후 CFG 시험의 잘못된 TEST map FD 지정12실패를 보정했다. 다음254/265통과도 최종과 합산하지 않는다. 최초 관련 sandbox 실행은1353통과·270 setup error·실패0이다. 원래 deadline fixture 준비와 새 /tmp PG 기동 실패를 보존하고, 원래 실행의 terminal을 확인한 뒤 동일 소스·동일27파일을 허용된 로컬 socket 환경에서 재검증했다. 최종 통과에 예비 결과를 합산하거나 TEST의 양성을 실제 kernel/GPU 증거로 표시하지 않는다.

검사 항목은 네 자원의 public ABI·같은 주소의 새 세대/이전 이력 보존·live/free-inflight 재사용 거절·늦은 free 복귀·CAS loser·미관측/다른 세대/모호한 backing·map 중 교체·원래 DMA device/count/status·각 단계의 native map/program/link/enable 부분 실패 정리·unsupported/missed hook·scope/FD 교체·관측자 상실·sticky 복구 거절·stable history·원래 S1/actor/physical/ALL 경계다. native syscall은 TEST 포트이며 실제 BPF verifier/host 설치는0이다. 로컬 DB 시험은 새 /tmp PG만 사용했다.

## 다음 개발·시험 — P1-O3/R2

이 세대 보존 graph를 원래 grant 전 capture·전용 actor·signed S1·pin/owner 상실 복구에 새로운 명시적 profile로 연결한다. V1/V2/V3 wire와 과거 원문은 유지한다. 지원 build의 shared/exporter-peer/preexisting/pool/deferred 경계를 실제 근거로 닫고, 현재 end/fence·완전 host FD-VMA와 같은 실행의 반환 출처를 검증한다. 이 단계가 적격화되기 전에는 실제 사용자 GPU를 실행해 새 Unknown을 만들지 않는다.

그 후 같은 사용자 GPU/S1/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드 학습/추론·진척/ETA/중지/drain→동일 설치의 P2 공식 여정/복구→P3 장애·복구/runbook/RC·고정 source 전체 회귀를 수용한다. 완료한 OS/firmware 업데이트·capsule 공급·source 등록·단순 자기 component 실험을 반복하는 것을 다음 목표로 삼지 않는다.
