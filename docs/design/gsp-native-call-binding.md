# v0.762 — 실제 GSP 복사를 원래 활성 커널 호출에 결속

P1-O3/R2의 [커널 호출 구간](rm-kernel-call-windows.md) 다음 필수 구현이다. [검증 증거](../evidence/gsp-native-call-binding-2026-10-19.json)는 로컬 모형과 같은 승인 Spark의 실제 관측을 구분한다. 첫 배포판 전체는 아직 미완료다.

## 계약과 구현

`rm_gsp_call_copies`는 기존 native entry/exit와 **같은 active HASH**를 사용한다. GSP copy entry 시점에 원래 full pid_tgid의 활성 slot을 읽고 해당 native record의 worker·phase를 대조한다. 반환에서도 같은 활성 slot을 대조하며, seal 뒤 decoder가 native begin < copy begin < copy end < native end와 전체 clock을 검증한다. 같은 TID·handle·시간·완료 순번만으로 사후 연결하지 않는다. 비동기 응답에 활성 호출이 없으면 call ID 0/unmatched로 원문을 남긴다.

기존 exact580 공개 wrapper +1488/+1492에, 이미 승인된 `os_mem_copy` entry/return을 더한다. private resolver는 같은 공개 module SHA와 NVIDIA의 Send/Receive/portMemCopy/os_mem_copy 심볼 4개의 유일성·주소 형식을 effects 전에 대조한다. 반환 LR은 Send+296 또는 Receive+120으로 고정한다. 주소는 내부 프로그램/HASH에만 있고 원문·공개 결과로 내보내지 않는다.

읽기는 첫 queue page의 공개 prefix만 허용한다. 평문 header 80byte, Free 함수10은 96byte, Allocation 함수103은 112byte이며 allocation params 배열·embedded pointer·사용자 메모리는 읽지 않는다. CC/낯선 header·ABI/함수는 opaque 80byte, continuation/page 크기/정렬 미지원은 payload 읽기 0과 명시적 unsupported 기록이다. syntax가 알려진 prefix라는 뜻이지 checksum 전체·GSP 완료·queue 신원·전체 응답 coverage가 검증됐다는 뜻이 아니다. entry/copy 양쪽 prefix를 그대로 보존하고 불일치는 Gap이다.

private pending HASH는 같은 worker의 원래 destination·slot·native call ID·depth·prefix 길이/flags를 보존한다. NOEXIST·최대 depth 8·유실/재진입/overflow/잘못된 반환/변경된 결속은 실패로 닫는다. slot 예약 번호는 prefix scratch와 겹치지 않는 별도 stack 위치에 둔다. 처음 경쟁/상한 시험에서 이 겹침을 재현해 실제 시험 전에 보정했다. 예약 실패·부분 발행은 reset/overwrite하지 않는다.

기존 `rm_dispatch_window_decode`의 공개 mode/clock/ABI 검사와 결과는 유지한다. 내부 scalar/interval 검사만 추출해 새 joint decoder가 공유하며, 각 decoder가 자기 **전체** clock을 따로 증명한다. native clock을 다시 매기거나 옛 header를 만들어 GSP를 숨기지 않는다.

## 제한·원문·소유권

| 구성 | 고정 값 |
| --- | --- |
| state / native ARRAY / active HASH value | 328 / 32768 / 8192byte |
| copy ARRAY / pending HASH value | 128×288 / 128×64byte |
| map value 합계 / 관측 FD / global hook | 86344byte / 최대19 / 4 |
| export frame | header208 + native32768 + copy36864 = 69840byte |

map 합계는 key/allocator overhead를 포함한 전체 kernel 메모리 사용량이 아니다. native ARRAY는 기존256×128byte 그대로다. copy record는 ID/call ID/worker/begin/end/길이/flags, entry112/copy112, phase/원래 page index를 보존한다. header는 seal 전후 각각13개 counter의 두 snapshot이다. seal 뒤 callbacks/native open/copy active/error가 0이고 예약=발행·모든 clock이 유일/연속이어야 decode된다. seal은 관측 admission 종료이지 GPU fence가 아니다.

`rm_gsp_call_trace._JointTrace`는 기존 loader의 현재 권한·원래 thread/PID·map ID·link/miss·단회 arm/seal/sample·역순 FD 정리를 재사용한다. 다른 FD나 worker를 채택하지 않는다. 일부 원문 read 실패도 같은 sample을 재시도하지 않는다. 복사 뒤 current loss는 원문을 버릴 이유가 아니며, 향후 원래 S1 owner가 Raw commit 후 ScopeLost를 남겨야 한다. 비밀이나 포인터는 export하지 않는다.

이는 내부 diagnostic mode `rm-gsp-call-copies`이며 **아직 기존 durable mode의 수용 대상이 아니다.** 공식 opt-in/원래 actor/S1에는 새 versioned mode의 명시적 연결이 다음 작업으로 남는다. 기본 실행 hook 0·기존 32768byte envelope/24조각 한도·기존 outbox/API/archive/headACK·ALL gate는 그대로다. source/key/table/journal/회계기나 Unknown 해제를 추가하지 않는다. 69840byte를 기존 작은 envelope에 그대로 넣지 않는다.

## 실제 검증과 결과

동일 승인 Spark GB10, kernel7.0.0-1019-nvidia/driver580.178.04, 기존 helper·boot/UID/권한·module SHA를 재대조했다. preflight 18명령과 actual 22명령 모두 exit0이다. 첫 sandbox 접근은 권한 신원 조회 전에 실패해 hook/원격 실행 0이었으며, 허용된 네트워크 실행으로 같은 현재 권한 검사를 통과한 뒤 실제 시험을 진행했다. 새 admin config/노드/OS/권한 승인은 묻거나 추가하지 않았다.

자기 native Root3·Device/Subdevice6회 생성/숫자 재사용을 포함한 **커널 호출15개와 GSP copy36개(TX18/RX18)**를 같은 활성 invocation에 결속했다. Free prefix18/Allocation prefix18, 총 clock102, opaque/unsupported/unmatched0, parameter/native status0, link/miss0이다. 관측FD19/nativeFD3·arm1/seal1/sample1/current56·자기 Root3 단회 Free·FD집합 복원·actual exit0이다. 이 실제 사례는 단일 worker다. 두 worker 경쟁·비동기 unmatched·부분 실패는 이번 CPU fixture이며, 앞선 실제 두 worker native 시험을 이번 GSP 경쟁 수용으로 재명명하지 않는다.

현재 source9개 component를 기존 prefix Python의 독립 memory namespace에서 실행했다. **whole 새 설치·원래 source/S1·사용자GPU/LWS·queue 수명·전체 inventory·독립 end/fence·물리 반환·비영 정산의 수용은 아니다.** 8개 authority flag는 constructor로도 올릴 수 없는 false다. host 파일·기존22prefix·권한/RBAC/OS/driver·API/worker rollout·제품/DB35·Unknown/Credit/slot 변경0이다.

최종 관련 **11파일700수집/실행/통과, 신규111, 실패/오류/skip0, warning2**, 6.97초다. source1776/JUnit/nodeid/terminal·정적7+관련2명령exit0·raw135를 감사했다. audit fd23ff/결과 a93e5a다. 기존1770개 source·SQL001..062/uv.lock·동결45/원본11·옛 서명을 보존했다. 최신 전체 **717파일22975건은 수집만, 최신 전체 실행0**이다. offline wheel은 agent302source byte 일치와 wheel-only import 2명령exit0이며 실제 배포가 아니다. 초기 CPU/TEST/style·sandbox/cache·wheel 검증기의 옛 mode 기대값 진단과 중간63/65/73/95는 보존하고 최종700에 가산하지 않는다.

## 다음 필수 티켓

P1-O3/R2: 이 새 mode를 **원래 actor/source/S1**의 prospective 수명·단회 arm/seal·Raw-before-decode·기존 chunk/outbox/API/archive/headACK·응답 유실/철회/재시작에 연결한다. 원래 client/object·queue 수명, 비동기/unmatched·공유/위임/지연, exact580 명시적 완전 지원 범위와 독립 allocation/end/fence/FD-VMA도 남는다. 이어 같은 사용자GPU/LWS·기존 중앙 **비영** 정산/지원 다중노드 → 동일 설치 P2 → 고정 P3/RC·최종 고정 소스 전수로 닫는다. 같은 승인/완료 OS/ALL3 반복·부분 fallback·Unknown/oldGap 소급·새 source 우회·선택 기능 추가는 하지 않는다.
