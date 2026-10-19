# v0.763 — 원래 actor/S1에 GSP 호출 결속 원문·전달·복구 연결

P1-O3/R2의 [실제 GSP/native 호출 결속](gsp-native-call-binding.md)을 기존 [원래 actor](original-rm-history-actor.md)와 [S1 분할 전달](rm-history-s1-chunks.md)에 연결한다. [봉인 증거](../evidence/original-gsp-joint-s1-2026-10-19.json). 새 source·thread·key·table·journal·회계기를 만들지 않는다. 이 증분은 실제 로컬 S1/API/DB/복구와 TEST kernel·권한 입력을 구분하며, 새 실제 pilot source/GPU 수용이나 첫 배포판 완료를 뜻하지 않는다.

## 명시적 새 mode와 같은 원래 실행

공식 실행 선언의 `rm_history_observation`에 새 값 `runtime-original-rm-gsp-call-copies/v1`을 명시했을 때만 mode `rm-gsp-call-copies`를 선택한다. 기존 target-driver/GSP-origin 선언과 전체 preflight·ALL·현재 source/권한 검사는 그대로 필요하다. 기본 실행은 새 관측 효과 0이며 기존 history profile/80+65536byte 형식을 바꾸거나 새 batch를 옛 mode로 위장하지 않는다. pending/independent/member-bound 선언도 같은 옵션을 보존한다.

기존 `OriginalRMHistoryCapture`가 선택 profile/mode를 보유하고 현재 선언과 같은지 재검사한다. 동일 `capture.rm_history` slot·원래 `_HistoryPort`와 원래 actor mailbox/rendezvous를 사용한다. old install payload는 그대로 Scope이며 새 payload만 고정 mode+Scope다. 임의 source/주소/offset/bytecode/외부 FD나 replacement actor를 받지 않는다. actor가 boot/group/level·typed Scope를 확인한 뒤 고정 `_JointTrace`만 생성한다. 모든 journal/lease/current callback은 잠금을 보유한 원래 호출자에서, native FD 작업은 원래 actor thread에서 수행한다.

`dispatch_scope(mode=...)`는 해당 mode의 원래 signed Begin과 같은 Open/Ready의 source/revision/attempt/boot/cgroup에서 labels를 유도한다. 다른 mode·없는 Begin·owner loss·새 source로 이력을 소급 결속하지 않는다. profile/mode 변경과 오래된 CAS는 live Read/arm/정리를 소비하지 못한다.

순서는 기존대로 **Begin commit → disarmed 설치 → Ready commit → 단회 arm → 원래 실행 → Read intent commit → 단회 seal/sample → Raw commit → 현재성/같은 scope 재검사 → joint decode**다. kernel 호출·copy의 의미가 잘못돼도 먼저 원문을 저장하고 이후 Gap으로 닫는다. Raw commit 응답 유실은 같은 원문의 재반환만 허용하며 재seal/재sample하지 않는다. Read intent의 불확실성도 재관측 권한이 아니다. scope 상실 뒤 복사한 Raw는 보존하고 ScopeLost와 원래 FD 정리를 기록한다. 권한 없는 receipt 쓰기와 로컬 자체 정리는 구분한다.

## 원래 서명과 기존 내구 전달

새 mode의 Raw는 header208+native32768+copy36864 = 69840byte, link는 copy-return/copy-entry/call-exit/call-entry의 정확히4개다. source·generation·전체GPU·physical·release·execution·accounting flag는 계속 false다. Raw 계약은 원문 형식/크기/hash와 copy metadata만 검증하며 의미 해석을 내구 저장 앞으로 옮기지 않는다. joint decoder의 결과는 메모리 진단일 뿐 새 원장/상태 권위가 아니다.

기존 `gsp-diagnostic-chunks-v1`을 그대로 사용한다. 새 mode를 원래 Begin에서 고정하고 같은 scope/pod/journal key/capture session의 fragment만 조립한다. mode를 조각마다 재선택하거나 legacy Raw와 섞지 않는다. 전체 원래 native signature 검증 전에는 Raw/End를 인정하지 않는다. observer 서명·부분 head/ACK는 transport만 뜻한다.

기존 envelope32768byte·조각8KiB·원래 signed record196608byte/최대24조각·S1 한도는 유지한다. 이 고정 Raw는 TEST signed record141471byte·18조각/총23batch·최대 signed envelope17956byte다. 기존 outbox/API·현재 source 권한·archive/headACK·immutable receipt/순서 역전/중복·lookup-before-retry를 재사용한다. old allocation/free/history 3mode의 같은 입력에 대해 이전 커밋의 실제 projector/pieces와 canonical 및 서명 envelope byte 일치를 대조했다(각6/6/22batch).

기존 recovery는 이미 commit된 원래 서명과 조각만 복사한다. 원래 native key가 없어도 같은 retained bytes/기존 outbox를 복구할 수 있으며, runtime/actor/sensor·native key·source를 재구성하지 않는다. HTTP ACK 유실 뒤 서명자 없는 outbox 재시작·동일 archive의 검증을 유지한다. source 철회 뒤 우회 등록·목적지 변경·Unknown/Credit/slot 해제를 하지 않는다.

## 시험과 증거 수준

최종 관련 **26파일802수집/실행/통과·신규85 포함·실패/오류/skip0·warning8(두 구간3+5)**이다. 신규85건(317.88초)과 기존 관련717건(1173.17초)을 같은 고정 source1781의 겹치지 않는 두 구간으로 실행했고, 실제 terminal·수집/JUnit/nodeid·전후 source를 대조했다. direct/threaded 원래 actor의 Begin/Ready/Read/Raw commit 전후 응답 유실·단회 관측/정리·CAS·fork·권한 상실·잘못된 의미의 Raw 보존·공식 Create 이전 초기화·같은 S1→API/archive/headACK·owner/native key 없는 재시작 복구를 검증했다. 비영 Credit hold를 가진 중앙 시험에서도 원장/hold/reservation/quota 불변을 확인했다. kernel/native GPU·source 권한 입력은 명시적 TEST다. PostgreSQL은 새 `/tmp` fixture만 사용했으며 보존35DB는 시작하거나 migrate하지 않았다.

정적7+관련 두 구간4명령exit0·audit3f611e/결과a0b076·private raw81을 봉인했다. 전체 회귀는 현재 **722파일23060건 수집만·최신 전체 실행0**이며, 최신 전수 통과를 주장하지 않는다. 초기 sandbox의 PostgreSQL Unix socket 제한으로 발생한 fixture54오류와 초기 type annotation 진단은 보존하고 최종 통과와 구분한다. 최초 sandbox31통과/중간20통과·이전 소스 결과를 최종802에 가산하지 않는다. 긴 기존 실행은 같은 원래 핸들에서 실제 terminal까지 유지했고 timeout 재시작은0이다.

agent302/evidence75source를 같은 고정 소스로 offline wheel 빌드·byte 대조·wheel-only import했다(3명령 exit0). whole 설치나 다른 전체 의존성 설치·GPU 수용은 아니다. 직전 Spark의 실제 frame69840byte를 hash 대조한 뒤 **LOCAL TEST wire로만** 재생해 모든 원문 byte·원래 transport 한도 보존을 검증했다. 실제 기존 커널 collector source는 바뀌지 않았지만 이 재생을 새로운 original S1/source/queue/GPU 수용으로 재명명하지 않는다.

보존한 실제 원문의 추가 검토에서 다음 세대 계약을 바꾸는 근거도 확인했다. 36prefix 모두 선언된 RPC 전체와 checksum이 일치한다(Free TX/RX 각9·RPC48byte, Allocation TX/RX 각9·RPC64byte). 그러나 native Root 생성 call1/2/14에서 GSP copy가 관측된 것은 아니다. remote zero-object/class0 생성 RPC는 Device call5/7/10 안에서 관측됐고, remote client Free RPC는 call9/12/13에 있었다. call9의 subtree Free 뒤 같은 **아직 살아 있는 native client**의 call10에서 remote client 생성 RPC가 다시 관측됐다. 따라서 native client generation과 remote GSP client generation을 동일시하거나 native Root 생성/Free 하나로 firmware 수명을 닫으면 안 된다. 관측된 생성/Free RPC의 독립 세대와 lazy materialization을 다음 구현에서 구분해야 한다. 이 원문 검토는 새 capture·queue 수명·firmware 소비/물리 완료 증거가 아니다.

이 증분의 새 cluster/host/RBAC/OS/driver/pilot-prefix/DB35/Unknown/Credit/slot 변경은0이다. 기존1768source·SQL001..062/uv.lock·동결45/원본11·역사적 서명 원문을 보존한다.

## 다음 필수 개발·검증

P1-O3/R2의 실제 원래 source/S1와 이 새 mode의 수용, 서로 다른 native/remote client 세대·lazy 재생성·object/queue 수명·비동기/unmatched·공유/위임/지연, exact580의 명시적 완전 지원 범위 및 독립 allocation/end/fence/FD-VMA가 남는다. 기존 ALL 부적격 검사를 지우거나 partial mode 합집합/진단 승격·같은 ALL3/완료 OS 재시험으로 대체하지 않는다. 이어 같은 사용자GPU/LWS·기존 중앙 **비영** usage/release·원장·Credit 정산과 지원 다중노드 → 동일 설치 P2 공식 사용자 여정 → 고정 P3/RC·최종 안정 소스 전수를 완료한다. 같은 승인 재질문·과거 Gap/Unknown 소급·새 source 우회·선택 기능 확장은 하지 않는다.
