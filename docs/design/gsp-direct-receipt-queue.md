# v0.768 — 기대 응답 인식의 직접 MQI 결속

P1-O3/R2의 [복사 슬롯 MQI 결속](gsp-queue-custody.md) 후속이다. 같은 native invocation/function/sequence라도 여러 MQI의 응답이 후보가 되면 순서·마지막 RX·시간만으로 성공을 추정하지 않는다. 새 명시 mode는 **인식 receipt 자체**를 원래 큐에 결속한다. 첫 배포판은 미완료이며 큐 생성 세대·주소 재사용 배제·물리 반환·fence·정산 권위는 여전히 false다.

## 공개 구조와 고정 compiler ABI

고정 공개 580.178.04 소스의 `src/nvidia/inc/kernel/gpu/rpc/objrpc.h`는 `OBJRPC.pMessageQueueInfo`를 선언한다. 같은 공개 ARM ELF 전체 SHA `b6ec4003f5cebfde5d45c21d94c0929a98bca89a28dd4ca326de32447da47719`에서 `_kgspRpcSendMessage` 전체384byte/hash `56790abf28e490eb901c4a67bce7e80d42c0b1850e87e6a720127343520a3503`와 x1→x19·필드 +1296 load·Send 호출의 named relocation을 대조했다. 기존 poll/helper/timestamp 전체 함수·호출 분기 oracle도 재사용한다. ELF는 데이터로만 읽으며 ARM 모듈을 실행하지 않는다.

인식 시점의 **live x22는 40**으로 덮여 있다. poll이 원래 pRpc를 x22에 보존하고 helper가 이를 FP+40에 저장한 고정 ABI를 검사한다. 적격 parent를 확인한 경우에만 저장된 pRpc8byte와 그 공개 MQI 포인터 필드8byte를 읽는다. 기존32byte에 더해 **고정 frame40+공개 field8=48byte**다. MQI 자체는 역참조하지 않으며 주소·주소 hash·private history·가변 params·사용자 메모리·임의 stack walk는 내보내거나 추가하지 않는다.

같은 copy producer의 private MQI→ordinal HASH에 **조회만** 한다. 인식 시점에 ID를 생성하거나 last-RX에 기대지 않는다. 자기 receipt slot 번호로 fresh ARRAY에 CAS0→qid를 한 번만 발행한다. 잘못된 포인터·읽기 실패·HASH 부재/잘못된 값·기존 slot·binding 상실은 sticky error 또는 영구 unpublished hole로 Gap이다. 현재 scope 상실은 기존 exit/current 검사로 닫으며, Raw는 먼저 보존한다. unclassified parent에는 추가 읽기·가짜 큐 ID가 없다.

## 기존 mode 보존·원래 S1와 전달

`gsp_reply_recognition.instructions(queue_maps=None)`은 기준273bc90의 고정 program hash와 같다. 기존 다섯 frame·mode·서명·한도는 보존한다. 새 closed profile `runtime-original-rm-gsp-receipt-queue/v1`/mode `rm-gsp-receipt-queue`만 여섯 번째1024byte ARRAY frame을 추가한다. 원래 reserved/published receipt 개수·큐 범위·분류 여부·빈 tail을 검사하고, 원래 receipt token→MQI token을 유도해 같은 큐의 원래 TX/RX pair만 후보로 삼는다. 동일 응답 중복 소비·다른 큐·누락은 미해결이다.

hook은 기존5개 그대로다. 임시 map10→11·관측FD27→28·map value96624→97648byte로 증가한다. allocator/key overhead까지 포함한 전체 kernel 메모리 수치가 아니다. 기존 module/current·map/link identity/miss·단회 arm/seal/sample·소유자 역순 정리를 재사용한다. 새 host 권한/RBAC/OS/driver·persistent 설치·제품 DB 변경은 없다.

같은 원래 actor/S1의 **Begin → Ready/arm → Read intent → seal/sample → Raw COMMIT → 현재 lease/scope → decode**에 연결했다. Raw80160byte는 기존8KiB20fragment/총25batch·outbox/API/archive/headACK로 보낸다. envelope32768byte·record196608byte·최대24fragment를 늘리지 않는다. CAS·철회·중복·ACK 유실·keyless 복구는 기존 경로이며 새 source/key/table/journal/회계기를 만들지 않는다.

## 실제 검증과 한계

같은 승인 개발 Spark/helper의 cluster/node/boot UID·driver/module·현재 권한·기존 설치 해시를 읽기 전용18명령으로 재검사했다. 기존22개 prefix와 source1751 기반 설치는 보존했다. 최신17개 production component의 **변경하지 않은 함수 본문**을 private memory에서 결속하고 설치된 의존성 hash를 대조한 독립 실행이다. 최신 whole 설치·원래 제품 source/S1 live 수용으로 표시하지 않는다.

실제 단일 실행은 native15/copy36·직접 인식 큐 결속18, 두 thread는 native8/copy24·직접 결속12·native interval overlap3쌍이었다. 두 경우 미해결0·5link/miss0·정리 오류0·관측FD28/native3 또는4·자기Root3 또는2단회Free·FD집합 복원·arm/seal/sample 각1·actual각22명령exit0이다. 캡처별 실제 MQI 그룹은1개다. **두 thread는 한 노드이며 실제 여러 큐나 다중노드 검증이 아니다.** 같은 호출 두 큐 동번호 fan-out의 역순 인식은 CPU TEST 모델에서만 시험했다.

actual80160byte의 로컬 TEST 라벨/새 TEST 서명 재생은20조각/25batch 뒤 원문 byte/hash와 같고 fresh interpreter2회도 같다. 원래 source/key·queue epoch를 복구/등록한 실제 수용이 아니다. agent309/evidence75source의 offline wheel 바이트·closed profile/actor import3명령exit0도 확인했다. SQL001..062·uv.lock·원본11·동결45·옛 서명과 DB35·Unknown/Credit/slot은 보존한다.

최종 source1813의 관련40파일823건 최초 실행은 **821통과·2TEST 실패**였다. 새 S1 시험이 기존 decoder를 감시 대상으로 지정해 재귀 호출한 오류이며, 해당 TEST 한 줄만 보정한 뒤 **같은2사례가 통과**했다. 그 밖의 모든 TEST·runtime production byte가 동일함을 대조했다. 고유823사례 충족·총 선택825실행·error/skip0이며 **최종 단일 스냅샷823 all-green 실행은 아니다.** 412/411 구간 최초411/410통과·각1실패·warning7/4와 보정2통과·warning2의 terminal/JUnit/nodeid·전후SHA를 보존했다.

초기 TEST VM의 payload 주소 영역이 고정8byte 읽기를 거절한13실패/10통과·scope 상실에 sticky read bit까지 기대한1실패/29통과·중간23/30통과·신규71 초기69통과/2실패도 보존하되 최종 고유 수에 가산하지 않는다. 생산 보호를 약화하지 않았다. 정적8명령exit0·audit `c9ebc98eddf5150c3183009070aa3be51b7668c2cc5c8ecb52c143f5764061d2`/result `9b5bb33808b495cbd4528447422f944b7275562f4b3c23037ee00f77d9ae3aa5`/raw221은 [봉인 증거](../evidence/gsp-direct-receipt-queue-2026-10-19.json)에 있다. 전체744파일23381건은 수집만 했으며 최신 전수 실행은0이다. actual 또는 합성 시험에서 source·queue lifetime·GPU 전체 적격성·물리·정산 flag를 승격하지 않는다.

실제 원문 report의 과거 `embedded_pointer...=0` 라벨은 가변 parameter/user payload 구조를 추가로 읽지 않았다는 뜻으로만 보존한다. 이번에 명시한 saved pRpc8·공개 pointer field8까지0이었다는 뜻이 아니다. scope의 정확한 읽기 범위는 **고정frame40+공개field8=48byte**다. 검토·커밋·main fast-forward/clean 기록은 같은 root의 `review-result.json`/`postcommit.json`에 보존한다.

## 다음 필수 티켓

P1-O3/R2의 **queue 생성/파괴/reset·주소 재사용·비동기/공유/위임/지연**을 실제 원래 source/S1/current와 기존 내구 전달에서 검증하고, exact580 명시적 완전 지원·독립 allocation/end/fence·FD/VMA 경계를 닫는다. 현재 mandatory ALL/pre-reserve·전체 적격성 조건은 삭제하지 않는다. 같은580 ALL3/완료 OS/같은 승인 반복·partial 합집합·진단 승격·Unknown/oldGap 소급·새 source/project 우회는 없다.

그 뒤 같은 사용자 GPU/LWS의 기존 중앙 **비영** usage/release·원장·Credit 정산과 지원 다중노드 → 같은 설치 P2 공식 offline/TLS·분리 DB 역할·API/CLI/worker/복구 → 고정 P3/RC·최종 안정 소스 전체 회귀로 종료한다. 선택 UI·부가 기능을 추가해 종료 조건을 늦추지 않는다.
