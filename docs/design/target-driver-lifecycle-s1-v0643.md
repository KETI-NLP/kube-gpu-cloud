# v0.643 — 원래 member subtree의 다중 RM/UVM 수명과 기존 S1 연결

기준 `d159886` / DB schema062. [검증 증거](../evidence/target-driver-lifecycle-s1-v0643-2026-10-16.json).
P1-O3/R2 진척이다. actual helper cgroup의 구성요소 검증과 LOCAL original/S1 검증을 구분한다.
**실제 사용자 GPU allocation·전체 shared/export/DMA 자원 반환·kernel deferred 분기·중앙 정산 수용은 아직 아니다.**

## 단일 객체에서 target subtree로

새 `runtime_target_driver_trace.py`는 원래 열린 cgroup2 inode와 계층 level을 고정하고
공개 `get_current_ancestor_cgroup_id`로 해당 subtree의 생성만 선택한다. PID/name 재발견·임의 목록 채택은 없다.
해제는 cgroup/thread 밖에서도 정확한 captured pointer로 연결한다. pointer는 private BPF map 밖으로 내보내지 않는다.
RM은 exact580.178.04 build의 필수624-byte class allocation을 포함하는 **후보 전체**를 추적한다.
다른624-byte 객체도 포함될 수 있으므로 candidate count를 성공한 RM root 수로 단정하지 않는다.
UVM은 성공한 create output parameter8 bytes로 선택한다. private 객체·stack·보호된 core/offset은 읽지 않는다.

기존 UVM backend의 고정16-byte thread-frame/extra map 확장 지점만 재사용한다. 기존 단일 진단의 default8-byte frame은 유지한다.
각 trace는 state/thread/object maps3·program/event/link 각4,15 FD다. RM/UVM을 함께 관측할 때30 FD/8 hooks다.
thread frame64·object map1024·depth8·capture당 성공 생성1024 상한을 둔다.
중첩된 다른 호출의 return은 바깥 완료를 소비하지 않는다. 중첩된 선택 객체·중복/진행 중 ABA·용량/read/map 오류는 latch한다.
범위·함수·CPU·link id/program id/tag/type/cookie·kernel/BPF 누락 변화도 거절한다. map 부재나 timeout은 빈 GPU가 아니다.

## Original provider와 불변 S1

`OriginalTargetDriverLifecycle`는 원래 `GPUNode`/allocation issuer/creator/GPUMap과
원래 GPU anchor/kernel custody의 동일 cgroup handle을 사용한다. 첫 device allow/native 효과 **이전**에만 시작한다.
현재 권한·boot/namespace/module/build·UVM version·원래 group/target·journal을 전후 재검사한다.
같은 creator metadata lock과 기존 authority lease를 사용하며 추가 source/key/원장/DB는 만들지 않는다.
creator의 deny-only index는 부분 setup/metadata issuer 교체/close 뒤에도 남고 capture를 재생성하지 않는다.
관측과 trace 정리는 원래 main thread에만 허용한다. 다른 worker thread의 요청을 새 owner로 채택하지 않는다.

새 closed evidence profile은 기존 `GPUDriverObservation` kind·content ID·signed append·replay를 그대로 쓴다.
capture의 원래 S1 head/sequence는 GPU anchor 이후·첫 device/native Dispatch 이전의 실제 prefix여야 한다.
현재 Open의 creator/GPU UUID/cgroup, 원래 deadline/kernel cgroup·level과 일치해야 한다.
한 target의 capture identity는 고정이고 counter는 감소할 수 없다. 동일 내용은 한 번만 append한다.
논리 종료 뒤 새 관측/다른 capture/authority true 필드를 거절한다. 기존 RM/legacy replay shape는 보존한다.

`capture_closed=true`는 **계획된 관측의 논리 종료**를 내구화한 것이지 FD cleanup·물리 반환 성공 필드가 아니다.
그 뒤 원래 자기 FD 정리를 모두 시도한다. close 불확실성/기록 응답 유실/현재성 상실은 capture를 다시 시작하지 않는다.
`retained()`는 현재 권한/원래 claim 아래 커밋된 원문만 읽고 kernel을 재조회하지 않는다.
실패로 terminal 원문이 남지 못했다면 관측 연속성/정상 종료를 추정하지 않는다. 원래 claim/Unknown을 보존한다.
모든 기록의 회계/실행/물리/전체 GPU 자원 증명 필드는 false이며 기존 physical fact·settlement 경로는 바꾸지 않는다.

## 실제 구성요소 결과와 보정

동일 Spark boot/kernel7.0-1019/driver580.178의 기존 승인 root/hostPID·RO helper 자신의 cgroup만 선택했다.
최종 동일 payload에서 자기 RM root3개·빈 UVM FD2개를 만들고 다른 thread/CPU19에서 추가 생성·종료했다.
RM candidate **create3/return3/free3/return3**, UVM **2/2/2/2**, 오류0·여덟 hook의 kernel/BPF missed0·자기30FD 정리 성공이다.
GPU 등록/mmap/채널/메모리/계산/reset, 다른 client 종료·host/cgroup/RBAC/Pod/제품·DB 변경은 없다.
새 helper/PID/namespace·CAP·mount가 아니라 기존 승인 범위의 임시 관측 확장이다.
기존 wrapper에서 상속된 root-only/VA 무효과 intent label은 이 mixed 실험의 영향 증거로 사용하지 않는다.
원래 intent는 보존하고 실행 코드 SHA·명시된 RM3/UVM2와 실제 counter를 기준으로 기록한다.
빈 UVM VA metadata와 RM root 생성·종료 효과는 있었으며 driver 무효과라고 표현하지 않는다.

초기 UVM create-entry의 unconditional error 뒤 dead instruction은 kernel EINVAL/unreachable insn26으로 거절됐다.
로컬 emulator만으로 발견하지 못한 반례를 보존하고 네 함수×두 profile의 CFG reachability/LDIMM-tail 시험을 추가했다.
보호 우회/새 권한이 아니라 생성 코드의 도달 불가능 명령을 제거해 보정했다.
별도 verifier 원문 파일은 만들지 않고 주소 제거·길이 제한 진단 말미만 남겼다. 실패 실험은 GPU FD 생성 전 종료였다.
첫 보정 성공은 scope-pin 강화 전 소스이므로 별도 보존했고 최종 동일 소스를 다시 실제 수용했다.
후속 GET은 Rancher Ready4·원래 DB UID/Ready/WS1·volume6 모두 WS1/Spark RW각1 유지다. desired3의 degraded는 남는다.

## 시험과 잔여

최종 안정화 source1608에서 관련17파일 **1,014 수집·1,014 실행·1,014 통과·신규142**다.
collection/JUnit exact·JUnit820.161초·경고2·실패/오류/skip0이며 전체 회귀 수집/실행은0이다.
기존4파일 보정·새5파일·이전1599 source SHA 불변과 실행 전후 전체 source SHA 일치를 확인했다.
첫 실행995pass/19setup error는 문서화된 offline Go module cache 환경변수 누락이었다.
`GPU_PLATFORM_NATIVE_GO_MODCACHE=/tmp/gp313.SOURCE/go-mod`와 새 private build cache를 지정해
같은 source/같은1,014개를 재실행했다. GOPROXY/GOSUMDB off·의존 다운로드/검사 완화/시험 제외0이다.
예비/진단 실행은 최종 통과 수에 더하지 않는다.
문서 링크/설계·OpenAPI·CRI proto·Ruff check/format·diff whitespace·보호 경로 불변의7개 검증도 exit0이다.
bytecode/부분 hook 정리·원래 signed S1·중복/유실 응답·권한/범위 변화·다른 thread·논리 종료·metadata 재기동 거절은 LOCAL이다.
새 fixture는 최초 Dispatch부터 typed GPU kernel identity를 가진 별도 /tmp S1을 만들며 기존 legacy/pilot 서명 이력을 덮어쓰지 않는다.
로컬 DB는 새 /tmp PG만 사용하고35DB·SQL001..062·uv.lock·원본11·동결/native/서명 원문·민감 dump를 보존한다.

다음 P1-O3/R2는 이 provider를 공식 offline/원래 startup에 명시적으로 공급하고
실제 user group의 grant 이전 capture→GPU 실행→기존 S1/raw/archive/headACK/current를 한 원래 수명에서 검증하는 것이다.
target RM/UVM 외 shared/export·kernel deferred/DMA 정리·독립 end/fence와 완전 host FD/VMA를 결합해 적격 반환을 입증한다.
그 뒤 기존 중앙 비영 정산/다중 노드 학습·추론·진척/ETA·중지/drain,
동일 설치 P2 사용자 여정/복구, P3 runbook/RC·고정 source 전수를 수행한다. oldGap/Unknown180의 소급 해제는 없다.
