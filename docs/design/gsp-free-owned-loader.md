# v0.755 — 소유 Free-copy loader·외부 close 결과 오염 차단

2026-10-19 KST·schema062. source 기준 `cd649fd`/문서 기준 `07fd2ce`. [봉인 증거](../evidence/gsp-free-owned-loader-2026-10-19.json). **P1-O3/R2의 실제 GSP 완료 출처를 연결하기 위한 내부 component**이며 원래 source/S1·적격 allocation/end/fence·사용자 LWS·비영 정산 수용이 아니다. R580 ALL3의 입력 거절은 [v754](current-arm-r580-mode-diagnosis.md)에서 확인했으므로 같은 권한/OS/ALL 재시험으로 되돌아가지 않는다.

## 기존 프로그램에서 빠져 있던 소유 FD 연결

기존 Free parser·요청/응답 checksum/sequence 심사·BPF emitter·400byte state ABI·원문 projection은 있었지만, Free 전용의 owned-FD 생성/단회 arm/읽기/정리 port는 없었다. [새 내부 loader](../../packages/agent/src/gpu_platform_agent/gsp_free_trace.py)는 기존 `_OriginTrace`의 map/perf/link·current/CPU·atomic arm·coverage·원문 projection·reverse cleanup을 재사용한다. 새 범용 BPF executor·회계기·journal/table/source를 만들지 않는다.

Free의 기존 `Seed`만 명시적으로 받으며 caller bytecode·임의 kernel read/reset/pin/replace/재arm 입력은 없다. loader를 실제 부착할 때의 구성은 global `os_mem_copy` return/entry2개·private map400byte·관측FD8개·단회 arm RUN1이다. TX/RX 원문96byte씩만 projection하고 포인터/private stamp/map image는 공개하지 않는다. 이 부착/응답 쌍 수집은 **이번 실제 실행 범위가 아니다.** 기존 Free bytecode는 고정 source 그대로이며, 수동 세대·소유권 label을 인증된 신원으로 바꾸지 않는다.

공통 arm compiler를 기존 파일 내부 helper로 분리하되 기존 Origin의328byte wrapper는 유지했다. 32개 입력의 기존/현재 emitted bytes가 모두 같다. 새400byte 초기 상태도 모든50개 word를 검사한 뒤 armed0→1의 CAS 한 번만 수행한다. 실패하면 map을 재설정하거나 error/phase를 지우지 않는다. 기존 raw projection은 해석 전 원문과 pending/GAP·miss를 그대로 반환하며 parser 성공/모든 status0을 대신하지 않는다.

## 실제 재현된 close 결과 오염 보정

거절된 타 thread의 `close()`가 `_OriginTrace.close`의 예외 처리에 들어가 원래 소유자의 `close_result`를 false로 바꿨다. 이 결과는 FD close가 일어났다는 뜻은 아니지만, 성공/실패 receipt의 원래 소유권을 훼손하고 정리와 경쟁할 수 있다. 새 시험에서 `False is None` 실패로 재현했다.

같은 메서드의 try/receipt 변경 **앞에 원래 PID/TID `_owned()` 검사 한 줄**을 둔다. 그 줄을 제거한 나머지 close AST는 이전과 같고, 실제 자기 disable/close 실패는 여전히 sticky false다. 타 thread/fork의 arm/read/close는 원래 syscall이나 receipt를 건드리지 않는다. 자기 current 권한/CPU 변화가 관측을 거절해도 자기 FD 정리는 권한 재발급에 의존하지 않는다. 이미 closed인 정상 receipt는 재close하지 않으며 다른 숫자 FD 채택/재시도는 없다.

[새 회귀](../../tests/test_gsp_free_trace.py)는50word 변조·단회 CAS 경쟁·16부분 설치 실패·miss/recursion/cookie/foreign program·pending/raw-before-decode·정리 실패·thread/fork·권한/CPU 소실·같은 label의 새 instance가 이전 frame을 복구하지 못함을 다룬다. 기존 Origin과 Free 양쪽의 외부 close 거절을 검증한다. 실제 로컬 thread/fork와 합성 GPU/BPF syscall을 구분한다.

## 이번 실제 Spark 검증과 영향 경계

같은 승인 helper의 현재 namespace/node/helper UID·boot·kernel7.0.0-1019-nvidia·loaded module580.178.04와 현재 권한을 검사했다. 새 arm helper의 정확 source SHA를 설치 module과 분리된 메모리 namespace에서 실행해, **새400byte map1개와 SOCKET_FILTER 프로그램1개를 load만** 했다. 216명령이 실제 ARM verifier를 통과했고 최대 자기FD2개·current8회·전후 FD집합 복원 및 host metadata 불변을 확인했다. Kubernetes22명령 모두 exit0이다.

이것은 실제 verifier 수용이며, scope/handle/function label은 명시적인 TEST 값이다. 관측 hook/패킷/소켓 실행·BPF RUN·GPU 프로그램·source/S1·DB·host 파일·권한·OS/driver 변경0이다. Free entry/return 자체는 v744에서 이미 검증한 emitter를 반복 load하지 않았다. 설치 prefix는 v754 원래 bytes를 보존했고, 새 loader 전체 payload를 설치/활성화한 것으로 표시하지 않는다. 실제 verifier 수용을 실제 Free TX/RX·firmware 완료·physical release로 승격하지 않는다.

## 시험 결과와 보존

최종 **관련14파일692수집/실행/통과·신규89 포함·실패/오류/skip0·warning4**, 새 source1753의 **전체705파일22537수집만·새 전수 실행0**이다. 최종 선택2명령·정적/수집7명령 모두 exit0·JUnit/고유ID/수집 목록·소스 전후SHA를 대조했다. smoke162/중간156·이전 통과는 가산하지 않는다. warning4는 기존 testclient deprecation2와 기존 원래-owner fork 거절 사례의 Python deprecation2이며 unhandled-thread/unraisable 오류를 숨기지 않았다. audit SHA `1f136196e857358b5a1efbe0f2a1e539ab6be6602fcf6dd40b88168180989755`·결과 SHA `1a20d42bd083a7864987c7e7def9fc9b7b51a3e3041b038bdb0eda40a6742d43`·raw94참조다.

변경하지 않은 기준 `cd649fd`/1751의 별도22448 전수는 원래 session46489/8partition 그대로이며 **새1753 소스의 전수 통과가 아니다.** 03:05:11UTC snapshot은5141 닫힌통과/관측실패·skip0/8live·0terminal이다. 같은 reader가 종료하기 전에는 main HEAD/clean/source1751/frozen45를 바꾸지 않고 구현 branch에서 검증·검토·커밋한다. 관측 timeout을 이유로 원래 job을 재시작하지 않는다.

초기 TEST의 CPU 모의를 생성자 뒤에 적용한8실패·close 오염 red1실패·첫 넓은 회귀의 anchor fixture setup77오류는 보존하고 최종 통과에 가산하지 않는다. 짧은 새 `/tmp` fixture와 정상 로컬 실행 환경을 사용하며 제품 admission guard를 완화하지 않는다. AST 비교기의 생성자 필드 누락과 첫 도구 경로/인터프리터 오류도 실제 GPU 실패나 통과로 표시하지 않는다.

생산1보정/1신규·TEST1보정/1신규이며 기존 source1751 중 나머지1749·SQL001..062/uv.lock·원본11·동결45·역사적 서명은 유지한다. 로컬 DB는 새 `/tmp` fixture만 쓴다. 보존35DB·제품 source/Unknown/oldGap·예약/Credit/호출 slot·기존 중앙 usage/release·원장 변경0이다.

## 다음 개발·시험

1. **P1-O3/R2:** 원래 실행에서 관찰한 **성공한 allocation/client/object 세대·queue custody**로 기존 Free binding을 유도하고, 같은 module/현재 권한/owned link/miss 아래 실제 TX/RX를 연결한다. caller label/Root 요청0·checksum·SDK Free0·이 loader의 verifier 수용만으로 세대·완료·전체 반환을 만들지 않는다. 실제 수집 전에는400byte map/양방향96byte·worker 범위를 이전 요청 전용328byte 관측과 구분해 현재 승인·영향 범위에 대조한다.
2. 원래 source/S1/current→실제 내구 raw/outbox/head/ACK/archive·철회/응답 유실·재시작을 연결하고, R580의 명시적 완전 관측 범위와 독립 allocation/end/fence/전체 FD-VMA를 적격화한다. 기존 RM diagnostic/부분 NVML 합집합·새 source를 이용한 과거 Gap 우회는 없다.
3. 같은 사용자 실제 GPU/LWS→중앙 **비영** 정산/다중노드→동일 설치P2→고정P3/RC를 수용한다. 기준 전수의 실제 terminal/감사 뒤 문서/구현 branch를 통합하며, 새 변경의 최종 고정 소스 전체 회귀를 별도로 수용한다. 선택 기능0·첫 팀 배포판 미완료다.
