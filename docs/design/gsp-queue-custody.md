# v0.767 — 복사 슬롯의 실제 MQI 큐 인자 결속과 큐별 RPC 해석

P1-O3/R2의 [응답 인식 S1](original-recognition-s1.md) 후속이다. 같은 native invocation/function/sequence라도 서로 다른 큐의 요청/응답을 합치면 안 된다. 실제 커널의 고정 MQI 인자에서 캡처 내부 ordinal을 얻고 기존 순수 수명 해석과 원래 S1·전달 경로에 연결했다. **큐 전체 수명·주소 재사용 배제·전체GPU·physical·정산 권위는 아직 아니다.** 첫 배포판은 미완료다.

## 고정 공개 ABI·사적인 식별자·단회 발행

`verify_gsp_queue_abi.py`는 명시적으로 제공한 공개 ET_REL ARM module을 데이터로만 읽는다. 기존 공개 ABI oracle을 재사용해 전체 module SHA `b6ec4003f5cebfde5d45c21d94c0929a98bca89a28dd4ca326de32447da47719`, Send/Receive 함수 전체904/1000byte hash, 원래 MQI 인자를 보존하는 x20/x21, copy return296/120을 대조한다. 기존 oracle의 port wrapper 전체44byte와 named relocation4개도 재검증한다. 이 wrapper는 x20/x21을 건드리지 않고 `os_mem_copy`로 tail-branch한다. 실제 host ELF를 반출하거나 ARM ELF를 실행하지 않는다.

기존 `rm_gsp_call_copies.instructions`의 closed `queue_maps` 옵션만 새 명시 mode에서 사용한다. 기본 `None`은 이전 bytecode 그대로이며 기준005e8dc의6개 고정 program hash를 시험한다. 현재 checkout이나 개발 호스트 경로를 oracle로 읽지 않는다. 원래 copy LR·scope·active invocation/worker·immutable slot을 선택한 뒤 **그 슬롯에서** MQI 레지스터를 읽는다. 포인터를 역참조하거나 구조체/사용자 메모리를 읽지 않으며 주소·주소 hash를 원문에 내보내지 않는다.

fresh private counter ARRAY·MQI→ordinal HASH·원래 copy slot→ordinal ARRAY만 추가한다. private HASH는8byte key/value, 최대128개·NOEXIST·삭제/eviction/덮어쓰기0이다. 동일 key 삽입 경쟁은 EEXIST의 승자만 재조회한다. 미사용 counter 번호가 생길 수 있으므로 최대 ordinal을 실제 큐 개수로 표시하지 않는다. 실패·상한/wrap·잘못된 레지스터·변경된 map identity·중복 슬롯은 기존 sticky error/영구 hole·Gap으로 닫는다. ordinal ARRAY는 CAS로0에서 한 번만 발행한다. 기존 native/copy clock은 재번호화하지 않는다.

번호는 **이 캡처에서 본 MQI 포인터 그룹**이지 queue 생성 세대가 아니다. 같은 주소의 재사용/queue 재초기화·reset·오래된 packet을 독립적으로 배제한 것이 아니다. `queue_lifetime_proven`과 `queue_pointer_reuse_excluded`는 constructor로도 올릴 수 없는 false다. 원래 source/physical/accounting도 false이며 기존 recognition/lifetime의9개 권위 flag를 유지한다.

## 여러 큐·같은 번호의 해석

새 strict decoder는 기존4frame을 그대로 보존하고5번째1040byte(최대 ordinal before/after16byte+copy ordinal128×8)를 검사한다. 예약된 모든 copy slot에 유효한 ordinal이 있어야 하고 나머지 tail은0이어야 한다. 정확한 원래 copy token→관측 MQI token을 내부에서 유도해 기존 `rm_gsp_rpc_lifetimes.replay`에 전달한다. 외부 선언이나 caller의 handle/TID/time-only join으로 큐를 가정하지 않는다.

RPC pending·RPC/queue sequence 단조성·중복과 remote client 활성 상태/이전 응답을 **큐 domain별**로 관리한다. 같은 native client라도 서로 다른 큐의 lazy remote client는 합치지 않는다. remote generation은 여전히 원래 allocation TX token이며, Free0로 다른 큐나 알려진 자식의 수명을 지우지 않는다. 같은 큐 안의 wrap/reuse·응답 누락·교차 큐 TX/RX는 미해결이다. `queue_bindings=None`인 이전 경로는 과거의 보수적 단일 미분류 domain과 동일하다.

인식 receipt의 후보는 여전히 같은 원래 invocation/function/sequence/worker·복사 이후 경계로 한정한다. 같은 호출의 다중 MQI 동번호 fan-out에서 후보가 유일하지 않으면 미해결이지 순서/시간만으로 직렬화한 성공이 아니다. **인식 receipt 자체의 직접 queue 귀속·실제 queue 생성/파괴/reset·비동기/공유/위임/지연의 완전 coverage**는 남은 필수 검증이다. 이번 MQI grouping만으로 이를 수용했다고 표시하지 않는다.

## 동일 소유권·원래 S1·기존 내구 전달

`_QueueTrace`는 기존 `_RecognitionTrace`의5hook·module/current·FD/link identity/miss·atomic arm/seal·단회 sample·원래 소유자의 역순 정리를 재사용한다. 새 hook은0, map7→10·관측FD24→27, map value94568→96624byte다. key/allocator overhead를 포함한 전체 kernel 메모리 사용량으로 혼동하지 않는다. 새 payload 읽기0·notrace 우회0·새 host 권한/RBAC/OS/driver·persistent 설치·제품 변경0이다.

새 closed profile `runtime-original-rm-gsp-queue-custody/v1`/mode `rm-gsp-queue-custody`를 같은 원래 actor/S1에 opt-in으로 연결했다. 기존 **prospective Begin → Ready/arm → Read intent → seal/sample → Raw COMMIT → 현재 lease/scope 재검사 → decode**와 CAS/cleanup을 재사용한다. 재요청은 같은 원문만 읽고 install/arm/sample을 반복하지 않는다. 해석 실패나 권한 소실도 이미 커밋된 Raw를 지우지 않는다.

79136byte frame은 기존 signed native Raw에 먼저 보존하고 기존8KiB20fragment/총25batch·outbox/API/archive/headACK로 전달한다. envelope32768byte·record196608byte·최대24fragment·기존 mode/서명은 그대로다. 원래 key 없는 복구는 같은 committed 서명/envelope만 재전송하며 새 source/actor/queue epoch를 만들지 않는다. 부분 ACK·서명·metadata Free0·관측 종료로 source/물리 반환/fence·Credit/slot 해제를 추정하지 않는다.

## 검증 결과·원문 보존

[봉인 증거](../evidence/gsp-queue-custody-2026-10-19.json)는 고정 source1804의 **관련34파일752수집/실행/통과·신규72 포함·실패/오류/skip0·warning10(3+7)**를 담는다. 겹치지 않는376/376 실제 terminal/JUnit/nodeid·전후SHA를 대조했다. 정적8/관련4명령exit0·auditd01f32/result99049f/raw220이다. **전체738파일23310수집만·최신 전수 실행0**이며 중간202통과·명시 중단의 부분 통과를 최종752에 가산하지 않는다.

같은 승인 대상의 읽기 전용18명령·실제 각22명령 모두exit0이다. 실제 단일 worker는 **native15/copy36·MQI 결속36·인식18**, 두 worker는 **native8/copy24·MQI 결속24·인식12·native overlap5쌍**이다. 각 캡처에서 관측 MQI 그룹1개·미해결0·link/miss0·관측FD27/native3 또는4·arm/seal/sample 각1·자기Root3/2단회Free·FD집합 복원·정리 오류0을 확인했다. 서로 다른 실제 MQI 두 개나 실제 다중노드의 검증이 아니다. 여러 큐의 독립 번호 재사용/교차 큐 거절·EEXIST 경쟁/상한/wrap·immutable slot·identity/현재성/부분 read/foreign-thread·S1/유실/복구는 로컬 TEST 입력에서 검증했다.

현재 actual의15 production component는 최종 소스와 byte 동일하다. 실제 원문79136byte의 **로컬 TEST 라벨/서명** 재생은20조각/25batch 뒤 동일 frame byte/hash이며 fresh interpreter2회도 같다. 원래 source/S1·key·queue epoch를 복원/등록한 실제 수용이 아니다. offline agent307/evidence75source wheel byte/import3명령exit0도 수용했고, TEST-only 보정 뒤 최종 package bytes를 다시 대조했다. 새 whole 설치/rollout은0이다.

초기 dataclass annotation의 이름 충돌에 의한 collection error1·CPU TEST의 음수 EEXIST 비교 기대1실패를 보존/보정했다. 새 회귀 TEST가 개발 호스트의 절대 경로를 oracle로 사용함을 리뷰에서 발견해, 초기 두 관련 실행을 **명시 중단(exit130)**하고6개 고정 baseline hash로 바꾼 뒤 최종 소스를 재검증했다. 관측 timeout에 따른 재시작이 아니다. 정확한 task 환경/PID로 증명한 초기 `/tmp` PostgreSQL2개만 정상 종료했고 data/원문은 보존했다. DB35·최종 fixture·다른 DB 변경0·생산 보호 완화0이다.

기존1787source/SQL001..062/uv.lock/원본11/동결45·역사적 서명을 보존한다. 커밋 전 봉인 raw/hash·staged22파일·문서/diff 검토2명령을 대조하고 guarded fast-forward·main/구현 트리 clean을 확인한다. 결과는 같은 증거 root의 `review-result.json`/`postcommit.json`에 기록한다.

## 실제 범위와 남은 필수 종료 조건

동일 승인 Spark/helper·cluster/node/boot UID·driver580.178.04/module·기존22prefix·현재 권한을 대조한다. 실제 시험은 기존 자기 Root/Device/Subdevice metadata·explicit VA-only 범위이며 application GPU memory/channel·host 파일/RBAC/설치/DB/Unknown 변경은 없다. 두 worker는 **한 Spark의 두 thread이지 다중노드가 아니다.** 독립 메모리 component 관측은 새 whole 설치나 원래 제품 source/S1·사용자 LWS 수용과 구분한다.

다음 **P1-O3/R2**는 위 queue 생성/파괴/reset·주소 재사용·직접 인식 귀속과 비동기/공유/위임/지연을 실제 원래 source/S1/current에 결속하고, exact580 명시적 완전 지원·독립 allocation/end/fence/FD-VMA를 수용하는 것이다. 현재 mandatory ALL/pre-reserve·전체 적격성 조건은 삭제/우회하지 않는다. 같은580 ALL3 재시험·완료 OS/동일 승인 반복·진단 승격/partial 합집합·Unknown/oldGap 소급·새source/project 우회는 없다.

이어 같은 사용자GPU/LWS·기존 중앙 **비영** usage/release·원장·Credit 정산·지원 다중노드 → 동일 설치 P2 공식 offline/TLS·분리 DB 역할·API/CLI/worker/복구 여정 → 고정 P3/RC·최종 안정 소스 전체 회귀로 닫는다. 새 회계기·table/journal/source/key·선택 기능을 추가하지 않는다. SQL001..062/uv.lock·원본11·동결45·역사적 서명과 DB35는 보존한다.
