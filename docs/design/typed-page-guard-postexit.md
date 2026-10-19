# v0.799 — typed pages 진입 오류 분리와 원래 pidfd 종료 뒤 원문

기준 `43e1a8c`/v0.798/schema062. P1-O3/R2-A의 pages 오류10/13과 종료 이전 수집을 다룬 증분이다. [최종 검증 기록](../evidence/typed-page-guard-postexit-2026-10-20.json)을 함께 확인한다. 기존 중앙 usage/release·원장·Credit, source/S1·현재 권한·CAS·불변 이력은 바꾸지 않았다.

## 계약과 구현

기존 OS `_ErrorProgram`의 고정 guard 카운터·공개 NV_STATUS bitwise OR·원래 error 증가를 typed system/contiguous pages에 한정 재사용한다. 진단은 모든 실패를 원래 거절로 보내며, native admission 카운터도 성공/실패 양쪽에서 원래대로 차감한다. 기본210개 BPF vector와 이전 wire/reference는 byte 동일하다. 임의 용량, 구형/noncompact graph, 다른 자원 종류, map FD alias는 거절한다.

명시적인 사적 `_PageGuardLineageCapture`만 같은31 hook에 ARRAY map2(각64×24byte)·FD2를 추가한다. 총56 map/152 observer FD·value758656byte(커널 부가 메모리 제외), native1024/task256/resource1024 한도다. 원래 owner/thread·현재성·scope/실제 map identity·단회 arm/seal/sample·역순 정리를 유지한다. 두 진단 표는 원래 typed 헤더의 before/after 읽기 안에서 함께 수집하며 누락/부분 값도 해석 전에 보존한다.

**제품 profile/S1 wire에는 이 진단을 등록하지 않았다.** 기존20frame249296byte와 별도3072byte를 함께 내구 보존한 뒤 순수 `diagnose`를 호출한다. decoder는 형식/안정성·현재 callback·각 진단 합계와 원래 오류 수의 일치를 검사한다. 원래 scalar projection에는 scope stamp가 없으므로 이 순수 보고서 자체가 provenance를 인증하지 않는다는 한계도 명시한다. frame/table SHA를 함께 반환하고, 전체 typed decoder의 오류/Gap을 지우거나 파생 성공 원문을 만들지 않는다. private file/dir fsync ACK는 원래 제품 S1·중앙 archive/head/ACK가 아니다.

`_InitHandle.observe_state()`는 **GPU 이전부터 보유한 같은 pidfd**의 POLLIN 양성·FD identity·fdinfo PID·재확인으로만 Exited를 반환한다. close/fork/소유권·identity 변경, permission/404/inspect 실패, ERR/HUP-only/변한 poll은 종료로 바꾸지 않는다. 실행/Start와 기존 권위 소비자는 계속 엄격한 `inspect()`를 사용한다. Exited는 물리 반환·fence·native End·실행 허가가 아니다. 제품 user-window/S1의 종료 후 수용 연결도 별도 잔여다.

## 실제 Spark에서 확인한 내용

같은 승인 개발용 Spark/helper, 같은 권한·mount·기존31 hook만 사용했다. 자기 cgroup2GiB/64PID와 UID65532/cap5종0 자식의 단일 CUDA context/16KiB fixture다. 원래 pidfd를 GPU 이전부터 유지하고, CUDA 정리 완료 후 자식 finish→양성 pidfd 종료→자식 exit0 회수→관측 seal/sample→원문과 진단표 file/dir fsync→SHA ACK→해석→관측 정리 순서를 실제 수행했다. 권한·노드 설정·서비스·설치·DB·Unknown·source는 변경하지 않았다.

CUDA25 API(성공0 22회/예상 pending600 3회)·데이터 일치·원래 자식 exit0·부모 FD/cgroup/controller/sibling 복원·자기 빈 cgroup 제거·probe miss0다. native404/clock808/error0이며 task4/initiator `[0,1,1,1]`·원래 cut root에 연결된404개를 같은 원문에서 재생했다. opaque63과 인식된 native 비영 반환1은 CUDA 실패63건/1건이라는 뜻이 아니다.

**pages10/13은 전부 create-entry의 unclassified guard**다. create-return의 공개 할당 실패 상태는 기록되지 않았다. 따라서 이 실행에서는 원래 할당 실패 반환과 구분됐지만, 정확히 어떤 native active/worker/세대/범위 guard인지는 아직 구분되지 않았다. 다음 세부 진단 없이 이를 정상 음성이나 무시 가능한 누락으로 판정하지 않는다.

종료 후 Raw에서 system34/34, contiguous32/32, DMA109/109의 생성/퇴역 수와 모든 관측된 세대의 종료를 확인했다. 이전 실행의 생존 중 수집에서 남았던 contiguous5/DMA29와 구분되지만 서로 다른 실행을 하나의 근거로 합치지 않는다. 이 종료 시점 차이는 전체 FD/VMA·위임·GPU deferred/GSP·독립 allocation/end/fence를 증명하지 않는다. 전체 typed chain은 여전히 `rm-native-resource-chain` 거절이며 UserView/실제 제품 source/S1·사용자 LWS 비영 정산은 미수용이다.

구형 설치에 없는 GPU-process 계약 모듈 때문에 첫 원격 시도는 import 단계에서 종료했다(hook/자식/GPU0). 다음 사적 준비는 로그 덮어쓰기 방지로 원격 실행 전에 거절됐다. 두 계약 모듈을 메모리에 함께 전달한 고유 로그의 단일 실제 실행만 위 결과로 수용한다. 이전 실패/원문·기존770 payload/46 regular/22prefix/제품6 Pod/image718을 보존했고 설치/rollout0이다.

## 고정 소스 검증과 보존

source1929에서 관련34파일1176건을 수집·실행·통과했다(신규43·실패/오류/skip0). 수집921 literal ID를 네 shard로 나눠 중복/누락 없이 실행했고 별도 공통 OS/generation/shared255건과의 중복 없음도 JUnit으로 대조했다. shard231/230/230/230건·497.96/540.51/509.25/442.79초·경고2/4/2/3회, addon255건·2.03초·경고2회다. 반복 Starlette import와 TEST fork 경고를 고유 장애 수로 해석하지 않는다. 준비40건·초기 lint5는 별도/가산0이며 고정 소스 실행 중 변경·중단/재시작0이다.

정적5exit0·11 source mypy·기본210 bytecode 동일·이전 wire/reference 동일, offline wheel build3/import1과 agent343/evidence80/server343 source byte 일치를 확인했다. 전체 회귀는 수집/실행0이며 LOCAL S1/DB/양성 kernel 시험과 실제 Spark component·제품 전체 수용을 구분한다. raw238/audit `3ce9eaf6`/result `1f15e568`·옛raw364/SQL62/uv.lock/원본11/동결45·기존 설치/제품6 보존·자기 live0이다. DB35 I/O·업무 source/Unknown/Credit/slot/정산 쓰기·Unknown 재조회·설치/rollout0이다. 검토·커밋·작업 트리는 같은 사적 root의 후속 기록을 따른다.

## 잔여와 다음 필수 티켓

같은 용량/음성 반환 실험 반복이나 드라이버 교체 대신, 진입 guard를 **원래 native active·scope·worker·ordinal/row·세대/CAS**로 더 세분화해 어떤 관측 계약이 실제 CUDA 경로와 불일치하는지 재현한다. 미결 오류는 계속 거절한다. 이어 진단/원래 양성 종료 증거를 같은 제품 source/S1에 원문으로 결속하고 실패·재전송·재시작·현재 철회·종료 경쟁을 검증한다.

그 다음 독립 allocation/end/fence·opaque ABI/전체 FD-VMA/위임·whole factory/live source/S1 → 같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 TLS/분리 DB/API/CLI/worker 여정 → 고정P3 배포/복구/운영/RC·안정 source 전체 회귀다. 전역 heap0/PID 안정성이나 새로운 선택 기능을 추가하지 않는다. 첫 팀 사용 배포판은 미완료다.
