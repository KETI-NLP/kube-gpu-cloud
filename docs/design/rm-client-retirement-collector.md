# 같은 native seal의 39+3 frame 진단 수집기

2026-10-24 · v0.829 후속 / schema064 · 기준 `6f40740dd1f88837fb285307fba4126f9bd0ded1`.
[검증](../evidence/rm-client-retirement-collector-2026-10-24.json) · [bytecode 계약](rm-client-retirement-bytecode.md) · [현재 상태](status.md).

## 구현과 수집 경계

[수집기](../../packages/agent/src/gpu_platform_agent/rm_client_retirement_capture.py)는 정확한 기존 `_VMACapture(joint=True, mapping_context=True)`를 합성한다. 기존39의 Root·task/resource/file·context/mmap·joint VMA를 버리지 않고 client birth/free의 새3frame을 같은 native admission/seal에 결속한다. local mode는 `rm-native-client-retirement-context-candidate-1024`, 42frame/366736byte다. **진단 collector 구현이며 실제 커널/사용자/source/S1 수용이나 독립 physical backend가 아니다.** 공식 history/S1 mode registry·CLI·wire·central/SQL에는 등록하지 않았다.

child trace는 기존 native의 세 map FD/ID와 Scope 객체·owner PID/TID·CPU·current callback을 고정한다. 새 six-map shape를 자기 FD 목록에만 만들고 각 map ID/shape를 재검사한다. 같은 숫자의 FD라도 ID가 달라지면 읽기 전에 거절한다. 기존 native FD를 재개·대체하거나 자기 소유 목록에 넣어 닫지 않는다. 합성 capture는 자신이 여기서 만든 기존39를 소유하며 전체 정리는 child→parent 순서다. 부분 생성/장착 실패에도 먼저 보유한 FD를 역순 정리하고 재진입하지 않는다. fork/다른 thread는 소유권을 채택하거나 원래 reader를 소비할 수 없다.

새 hook은 기존 두 public 함수의 entry/return4개다. 함수마다 CPU별 중복이 아닌 단일 node-global event를 사용하며, 앞 증분의 원래 client key와 foreign birth 충돌 관측 규칙을 그대로 사용한다. 선언된 효과는 새 map6·program4·link4/child 소유 FD18·전체62+4=66link이나, **이번 실제 생성/장착 결과가 아니라 모의 syscall 시험에서 확인한 구조**다. 새 두 함수의 효과를 기존 단회 unarmed62 승인과 같다고 보지 않았고 새 노드 작업/장착은 하지 않았다.

arm 전에 기존 compiled/loaded build pin과580.178.04·ARM64·정확한 두 symbol의 module/유일성을 검사하는 precondition을 추가했다. 이 검사는 **새 parameter C ABI의 ARM 적격성이나 실제 verifier 수용을 대체하지 않는다**. 실제 사용 전 별도 qualification이 필요하다. 이 후보를 공식 source/profile로 활성화하지 않았다.

읽기는 다음 고정 순서를 따른다. owner 검사 뒤 reader를 먼저 소비하고, 원래 native의 scope stamp/epoch·sealed2·admission0과 새 counter를 읽는다. 정확한 기존39를 한 번 읽은 다음 고정64 birth/128 attempt 행과 counter/native를 다시 읽고 전체 current/map 신원을 재확인한다. 조기/중간 실패도 같은 reader로 재시도하거나 arm하지 않는다. 고정 public ARRAY만 읽으며 private HASH를 순회하거나 pointer/handle을 내보내지 않는다. 원래 error·foreign in-flight·counter/native drift는0으로 고치지 않고 원문과 stable=false/후속 해석 거절에 남긴다. 이 collector 자체는 원문 COMMIT·source 등록·archive ACK 또는 회계 결정을 수행하지 않는다.

## 42-frame의 같은 원래 객체

[새 해석기](../../packages/agent/src/gpu_platform_agent/rm_client_retirement_context_decode.py)는 명시42만 받는다. 기존39 해석을 한 번 실행한 뒤 그 내부의 **동일 Root 객체**를 client 행 해석에 전달한다. 기존34 해석기의 순수 table 부분만 내부 helper로 추출했으며 그34 계약/모드와 시험은 유지했다. 별도31 재해석·캐시된 Root 대체·옛 Raw의 사후 붙이기·39/34 fallback은 없다. 실제 current 검사는 전체 순수 해석 전후에 두고 child에게 주는 namespace callback은 해당 frame/thread에서만 유효하며 종료/실패 후 사용할 수 없다.

fixture의 전체 트리 두 status0을 읽어도 source 인증·완전한 backing/FD-VMA 수명·native reference 퇴역·GSP 완료·physical/fence/accounting 권위는 false/미해결이다. 기존 original graph와 pending/Gap을 지우지 않으며 usage/release·원장·Credit을 수정하거나 중복 journal/회계기를 만들지 않았다.

## 실행한 시험·공개 C 확인

최종 동일4246파일 SHA의 **16전체파일500수집·500실행·500통과(신규86)**·1500 setup/call/teardown phase·JUnit 합133.883초·pytest/driver exit0·실패/오류/skip0·기존 경고2다. 신규2파일은 실제 collector/bytecode를 TEST syscall/parent port 위에서 실행해 six-map/four-global-link·소유 FD18 정리, 생성/프로그램/perf/link/enable/info 부분 실패27곳, 기존3+새6 map ID 변화, 권한·scope·epoch·seal·admission·owner 상실, read-once·opaque Gap·miss 보존, 정확한39→42 합성, 단일 Root parse·현재성 callback 수명·잘못된 mode/행·S1 미등록을 검증한다. 실제 fork/ThreadPoolExecutor 경계에서도 거절하지만 map/perf FD는 TEST 값이다. 실제 sensor/source 재시작·커널 병렬성·GPU 시험으로 확대하지 않는다.

최초 실행은 dataclass field와 module alias의 평가 순서 문제로 수집 오류2·실행0·exit2였다. deferred annotation으로 고친 뒤 예비82와 기존34를 포함한129가 통과했으며 최종500에 합산하지 않았다. 최종 전후 소스 SHA가 같고 Ruff/format5파일·mypy3모듈·diff의4검사가 통과했다. 기존34/bytecode/39/Root/VMA/context/close/common trace와 기존 S1 wire 거절 계약을 회귀했다. 전체 프로젝트 수집/전수는0이다.

공개580 archive SHA와 소스/header9개를 archive bytes와 대조하고, 원래 두 struct 전체·함수 선언·실제 public typedef alias로 **개발 호스트 native LP64 C의14 크기/offset assertion**을 컴파일했다. 초기 보조 C harness가 `RS_RES_FREE_PARAMS`의 public alias를 포함하지 않아 실패한 출력은 보존했고, 원래 alias를 추출해 최종 gcc exit0을 확인했다. struct나 제품 offset을 바꾼 것이 아니다. 이 결과는 **ARM cross-compile·실제 loaded ABI/probe 적격성 수용이 아니다**.

감사 `/tmp/gp-client-collector.Fc3ScF3Q/audit-result.json` SHA256 `c906ffb6046d6fe8cd618bcfb99cd02e7c2ddb23993ba6af3e8d5700356d3f51`/37참조가 collection/phase/JUnit/전후 SHA/원래 exit·초기 실패·공개 C 결과를 결속한다. `/tmp`는 영구 외부 backup/RPO 수용이 아니다. 이번 실제 cluster/BPF/perf/GPU/source/DB·새PG·공급/설치/중앙 image/CAS·완료62/reset 반복은0이다. SQL001..064·uv.lock·원본11·동결/역사 Raw/Gap·35DB와 원래 prefix3d7913d9/중앙9b591ea4는 보존했다. 최신 소스가 설치됐다고 표시하지 않는다.

## 다음 필수 개발·시험

**P1-O3/R2:** 새 parameter 선언의 ARM/compiled 적격성을 확인하고 정확한 현재 대상/권한·새4지점/foreign 추적 영향을 기존 승인과 대조한다. 준비된 고정 공급물로 BPF verifier·map ID·link/miss·부분 실패/자기 FD 정리의 실제 비활성 수용을 진행한다. 완료62의 반복을 새 진전으로 세지 않으며 이번 local500을 실제66link 수용으로 올리지 않는다.

이후 qualified collector42를 공식 S1/Raw COMMIT/archive/headACK/유실·재전송/재시작/current 경로에 전향적으로 통합하고 **같은 실제 사용자/source/epoch/holder**의 target별 deferred free/GSP 요청·응답·consumer와 독립 allocation/backing/공유·위임/FD-VMA/end/fence를 수용한다. 부적격 backend 상태에서 새 LWS/Unknown을 늘리거나 과거 Gap을 새 source·404·Pod 종료·timeout·fixture·서명·ACK·호출0으로 보정하지 않는다. 기존 중앙의 실제 비영GPU 정산/다중노드·진척/ETA/stop/drain→동일P2 공식 offline/TLS/분리 역할/API·CLI·worker 사용자여정/복구→P3 동시/in-flight·민감 공동 복구/RPO-RTO·최종 안정 source 전수/RC가 모두 필수다. **첫 배포판은 미완료**다.
