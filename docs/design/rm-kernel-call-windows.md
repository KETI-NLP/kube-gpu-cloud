# v0.761 — 같은 커널 호출의 입력·출력 구간과 실제 경쟁 검증

P1-O3/R2의 [native 이력](rm-native-dispatch-history.md)과 [원래 actor/S1 연결](original-rm-history-actor.md)의 다음 필수 기반이다. 완료 순번·숫자 handle·같은 TID·시간 근접만으로 GSP 인과관계를 만들지 않는다. [봉인 증거](../evidence/rm-kernel-call-windows-2026-10-19.json)는 실제 커널 호출 구간, CPU fixture, 원래 source/S1·전체 GPU·정산의 미수용을 구분한다. 첫 배포판은 아직 미완료다.

## 고정 원문과 같은 호출

새 내부 `rm_dispatch_windows`/`rm_dispatch_window_decode`는 [고정 공개 OS wrapper](rm-kernel-dispatch-witness.md)의 `nvidia_unlocked_ioctl+1488`(rm_ioctl CALL 직전)과 `+1492`(반환 직후, user-copy/free 이전)를 사용한다. 같은 module SHA·2080byte 함수·CALL/RELA·공개 ABI를 재사용하며 notrace RM 내부를 우회하거나 다른 build에 일반화하지 않는다. 직전 x4/x20·w3/w21·w5/w23의 일치도 검사한다.

입력은 kernel `arg_copy`의 기존9개 공개 ABI scalar 범위만 읽는다. 사용자 메모리, embedded pointer 대상, params 배열, 권한 구조·private RM 객체는 읽지 않는다. 미지원 command/size도 opaque 순번으로 남기며 유리한 항목만 골라 버리지 않는다. post scalar와 NV_STATUS는 같은 worker의 같은 원래 kernel argument-copy에서만 받는다.

새 private HASH의 key는 **full pid_tgid**, value는 원래 slot+1·kernel argument-copy 주소·command/size다. 주소는 이 임시 map에만 있고 원문/공개 출력으로 내보내지 않는다. NOEXIST 삽입으로 재진입·교체를 거절하고 exit에서 같은 key/주소/command/size를 대조한 후에만 단회 삭제/발행한다. 다른 worker의 반환, entry 누락, alias 변경, 재진입, 실패·포화·미완성은 Gap이다. 같은 숫자 PID/주소/handle이 재사용돼도 capture epoch+원래 call slot을 재사용하지 않는다.

native record는128byte다.

| offset | bytes | 내용 |
| --- | --- | --- |
| 0 | 8 | capture-local call ID |
| 8 | 8 | 관측한 full pid_tgid |
| 16 / 24 | 각8 | 호출 전 / 후 관측 clock |
| 32 | 16 | command·size·ABI kind·zero padding |
| 48 / 80 | 각32 | canonical public 입력 / 출력 scalar |
| 112 | 16 | 단회 phase0→1→2·zero tail |

다른 worker의 구간은 겹칠 수 있다. 같은 worker의 중첩/재진입을 성공으로 재배열하지 않는다. 이 clock은 kernel hook의 관측 순서이며 **RM linearization·GSP 처리 순서·queue 수명·물리 완료가 아니다.** GSP 요청을 연결하려면 후속 joint collector가 같은 활성 호출 slot을 실제 GSP copy 시점에 기록해야 한다. 사후 handle/TID/time-only join은 허용하지 않는다.

## 제한과 정리

기존328byte state·256×128byte ARRAY32768byte·256×32byte private HASH value8192byte, 관측 FD 최대11개·고정 global hook2개다. 앞선 completion-only의1hook/7FD/65864byte와 비교해 hook1/FD4를 더하고 map value 총량은41288byte로 줄인다. state는 pointer 없이 armed/reserved/completed/callbacks/clock/errors/open_calls와 scope digest만 가진다. bytes/key·map allocator overhead를 포함한 전체 kernel 메모리 사용량으로 오인하지 않는다.

모든 hook은 비활성 map으로 설치하고 원래 scope·map ID를 검증한 뒤 기존 one-way arm/seal을 사용한다. seal은 새 admission을 막는 관측 절차이지 GPU fence가 아니다. active callback·open call·미발행 slot·순서 hole·snapshot drift는 닫힌 구간으로 인정하지 않는다. 다른 CPU의 예약/발행 경쟁과 마지막 slot 경쟁도 덮어쓰거나 초기화하지 않는다.

map object ID를 pin 없이 대조하고 다른 FD/숫자 worker를 채택하지 않는다. sample은 seal 뒤 단회이며 응답/부분 read가 불확실해도 재읽기·재arm·재seal하지 않는다. 이미 복사한 원문은 post-read current loss 때문에 버리지 않고 원래 소유자의 Raw→ScopeLost 처리를 위해 돌려준다. caller가 향후 기존 S1에 먼저 commit한 뒤 해석해야 하며 새 journal/회계기를 만들지 않는다. 자체 observing FD는 권한/관측 실패와 구분해 단회 정리한다. 실패한 cleanup을 true로 고쳐 쓰지 않는다.

이번 모듈은 내부 diagnostic이다. 기존 공식 `rm_history_observation/v1`·기존 S1 mode/frame·wire·ALL gate를 바꾸거나 이 새112byte header/128byte record를 옛 mode로 위장하지 않는다. 기본 실행의 새 hook은0이다. 원래 actor/source/S1 및 기존 chunk/outbox/API/archive/headACK에 연결할 **명시적 versioned mode**는 다음 필수 구현이다. native key·source·generation/physical/fence/정산 권위는 모두 false다.

## 실제 수용과 로컬 시험

동일 승인 Spark(GB10, kernel7.0.0-1019-nvidia/driver580.178.04)·helper·boot/UID/권한을 새로 대조했다. 읽기 전용 preflight18명령exit0 후, 두 actual 사례 각각22명령exit0·총62명령exit0다. host 파일·기존22prefix·권한/RBAC/OS/driver·제품/DB35/Unknown·Credit·호출 slot·API/worker rollout 변경0이다. current source6개 component를 기존 prefix의 Python에서 독립 memory namespace로 실행했으며 whole 최신 설치가 아니다.

- 단일 worker: 자기 native 메타데이터 **15개 입력/출력 쌍·30관측 경계**, Root 입력0→반환 handle의3개 쌍·별도 call token, Device/Subdevice6회 생성 명령·자기 subtree 재사용을 관측했다. parameter/native status 모두0, 자체 Root3단회 Free·nativeFD3/observingFD11·arm1/seal1/sample1/current48·link/miss0·FD집합 복원·actual exit0다. 메타데이터 Free0를 전체 GPU 반환으로 표시하지 않는다.
- 실제 경쟁: 두 worker가 각자의 original context/새 FD에서 자기 Root2개를 생성하고 자기 thread에서 단회 정리했다. **4개 입력/출력 쌍·8경계·실제 cross-worker overlapping interval2쌍**이며 worker/call이 섞이지 않았다. observingFD11/nativeFD2·arm1/seal1/sample1/current31·link/miss0·FD집합 복원·actual exit0다. 같은 worker에서 Root를 반복한 시험으로 대체하지 않았다.

각 actual 원문은112+32768byte canonical frame으로 private 보존했다. embedded pointer/사용자 메모리/parameter array 읽기는0이다. native metadata 시험이며 원래 플랫폼 source/S1, 실제 사용자 LWS, 다중노드, 전체 allocation/end/fence/FD-VMA·비영 중앙 정산을 수용한 것이 아니다. local wheel source299개 byte/import 검증2명령exit0도 whole 설치나 GPU 수용이 아니다.

최종 **관련9파일589수집/실행/통과·신규63·실패/오류/skip0·warning2**,4.43초 실제 terminal·수집/JUnit/source1771/raw139를 대조했다. 정적7+관련2명령exit0·audit955ead/결과b12d7f다. CPU map/emitter·fake syscall fixture는 실제 ARM/BPF 권한 증거가 아니며 actual 두 사례와 별개다. 초기 style/type annotation 진단은 보정했고, 중간44/13/63은 최종589에 더하지 않는다. 기존1767·SQL001..062/uv.lock·동결45/원본11/역사적 서명은 그대로다. 최신 전체715파일22864건은 **수집만·최신 전수 실행0**이다.

다음 P1-O3/R2는 같은 활성 kernel invocation에 실제 GSP copy를 stamp하고, client/object와 queue 수명·비동기/unmatched 응답·유실/위임/지연을 구분하는 것이다. 이어 새 explicit mode를 원래 actor/source/S1의 Raw-before-decode 및 기존 전달/복구에 결속하고, exact580 명시적 완전 지원 범위·독립 allocation/end/fence/FD-VMA를 수용한다. 같은 사용자GPU/LWS·기존 중앙 비영 정산/지원 다중노드→동일 설치P2→고정P3/RC·최종 안정 소스 전수로 닫는다. 같은 승인·완료 OS·ALL3 반복, partial fallback/ALL 삭제, oldGap/Unknown 소급·새source 우회, 선택 기능 추가로 종료 조건을 바꾸지 않는다.
