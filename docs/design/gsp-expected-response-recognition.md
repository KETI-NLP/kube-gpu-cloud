# v0.765 — 드라이버의 현재 기대 GSP 응답 인식 지점

P1-O3/R2의 [native/remote 수명](gsp-native-remote-lifetimes.md) 후속이다. [봉인 증거](../evidence/gsp-expected-response-recognition-2026-10-19.json)는 공개 코드·ELF 정적 검증, TEST kernel 입력의 로컬 시험, 실제 Spark 두 시나리오, 원래 source/S1 및 물리 권위를 구분한다. 첫 배포판은 아직 미완료다.

## 왜 별도 인식 witness가 필요한가

공개580.178.04에서 RX copy는 checksum·sequence 검사와 queue mark-consumed 성공보다 앞선다. 복사된 TX/RX·checksum 일치만으로 드라이버가 기대한 응답을 받았다고 해석하지 않는다. `_kgspRpcDrainOneEvent`의 기대 function/sequence와 성공 수신, 상위 health 검사 뒤 `_kgspRpcRecvPoll`이 status0x10005 분기에서 호출하는 helper만 현재 응답 인식의 제한된 witness로 선택했다.

`_kgspCompleteRpcHistoryEntry`는 앞선 history도 완료 표시하므로, history timestamp나 catch-up은 앞선 개별 RPC/비동기 완료 증거가 아니다. 이번 수집은 직접 poll caller의 **현재 expected function/sequence 하나**에 한정한다. 응답 인식은 RPC의 semantic success와도 다르다. 기존 pair가 보존한 실제 reply status를 성공으로 덮어쓰지 않는다.

## 공개 ABI와 고정 수집 계약

로컬에 보존한 공개 archive SHA `f30d4c20feda9f570a69084573a72423067e1e2d46c50ca58c391664872a9e01`의 C 파일5개가 원래 archive byte와 같음을 확인했다. `verify_gsp_reply_recognition_abi.py`는 명시적으로 받은 공개 ET_REL ARM module을 데이터로만 읽고 전체 module SHA `b6ec4003f5cebfde5d45c21d94c0929a98bca89a28dd4ca326de32447da47719`, 세 함수 전체 byte hash/크기·ARM instruction·relocation3개·분기 목적지를 검사한다. 공개 ARM ELF 실행·로드나 임의 compiler 실행은 없다.

내부 poll/helper/osGetTimestamp는 현재 trace 목록에서 적격하지 않아 attach하지 않는다. 실제 적격인 `os_get_system_time` entry 하나를 사용한다. helper→timestamp→OS wrapper의 고정 return offset44/24, helper의 poll return280을 사적으로 비교한다. timestamp/helper frame32/48byte와 saved LR+8/helper saved x20+24를 공개 ELF로 대조했다. expected function은 helper가 보존한 poll x20, expected sequence는 유지된 x24다.

선택된 receipt당 고정8byte 최대4회(32byte)만 읽으며 임의 stack walk, private history/queue struct, embedded pointer, 가변 params/user memory는 읽지 않는다. 다른 osGetTimestamp 호출을 걸러낼 때 선택용8byte 읽기가 발생할 수 있으므로 전체 live 읽기를 단순히32×receipt로 주장하지 않는다. 주소는 비교 후 버리고 원문에 내보내지 않는다. caller가 다르면 함수/sequence로 포인터를 잘라 저장하지 않고0과 unclassified를 보존한다.

`gsp_reply_recognition`은 기존 native active HASH의 원래 invocation·worker·phase를 읽기 전후 대조한다. 같은 기존 clock은 **읽기만** 하며 기존 경계/순번을 재작성하지 않는다. own ARRAY2개는 state32byte+receipt128×64byte, 슬롯은 단회 reserve/publish다. current loss·read 실패·상한·wrap·native binding 변경·부분 발행은 sticky Gap/영구 hole이며 재arm·overwrite·eviction·retry로 감추지 않는다.

새 원문은 기존3frame을 그대로 보존하고 own state before/after+records frame8256byte만 더한다. frame 크기는208/32768/36864/8256, 총78096byte다. decoder는 같은 current를 앞뒤 재검사하고 strict joint decoder와 기존 lifetime pair를 재사용한다. 같은 원래 invocation/function/sequence/worker·RX 이후 clock·native call 내부 경계를 대조하며 숫자 handle/TID/time-only join은 없다. 중복·없는 인식·unclassified는 명시 미해결이다. token 도메인도 `recognition`으로 별도다.

## 기존 소유권과 승인 영향 범위

`_RecognitionTrace`는 기존 owned joint loader의 current/FD identity·link/miss 검증·atomic arm/seal·단회 sample·역순 정리를 재사용한다. 차이는 기존4hook→5hook, fresh map5→7, 관측FD19→24, map value86344→94568byte다. allocator 실제 메모리 크기로 혼동하지 않는다. 같은 승인 Spark/helper/namespace/module/privilege에 한정하며 새 host 권한·RBAC·OS/driver·persistent 파일·daemon·새 whole 설치·제품 DB/worker 변경은0이다. 기존22prefix는 보존한다.

이 mode `rm-gsp-recognized-copies`는 **아직 원래 actor/S1 profile에 연결하지 않았다.** 기존 profile/wire/서명/크기/ALL gate는 변경하지 않았고 기존 S1은 새 unknown mode를 거절한다. 실제 실행은 독립 메모리 diagnostic이며 원래 source196·Unknown180/oldGap의 과거 이력 인증이나 새 source 우회가 아니다. 기존 중앙 usage/release·원장·Credit·감사·journal은 그대로며 새 source/key/table/회계기는 없다.

original source·queue lifetime·firmware 소비·전체 params·RM linearization·generation·전체GPU·physical·accounting의9개 권위 flag는 constructor로 주입할 수도 없는 false다. expected-response witness가 일부 queue 검사 뒤라는 정적 사실은 전체 queue 수명/coverage·firmware 소비·독립 종료/fence의 수용이 아니다. native Root-Free0·닫힌 metadata graph·seal·ACK 역시 물리 반환/재실행 차단 권위가 아니다.

## 실제 검증과 로컬 시험

현재 환경/권한/대상 재검사와 적격 목록 확인66명령이 exit0이다. 최초 notrace 내부 후보를 보호 우회 없이 적격 OS wrapper로 좁혔다. 같은 최종 source1790의13component를 메모리로 전달해 새 설치 없이 실행한 각22명령도 모두 exit0이다.

- 실제 단일 실행: native15, TX18/RX18, 원래 호출에 결속된 **응답 인식18/18·미해결0**, native client3/remote client3/object6의 제한 metadata graph다. current64·관측FD24/native3·arm/seal/sample 각1·자기 Root3단회 Free·FD set 복원·link/miss0·정리 오류0이다.
- 실제 두 작업자: native8, copy24, **응답 인식12/12·미해결0**, 서로 다른 작업자의 실제 native 구간 overlap5쌍이다. current55·관측FD24/native peak4·arm/seal/sample 각1·자기 Root2단회 Free·FD 복원·miss/정리 오류0이다. **한 Spark의 두 thread이지 다중노드 시험이 아니다.**

최종 관련 **10파일335수집/실행/통과·새사례50 포함·실패/오류/skip0·warning2**다. 고정 source1790 전후SHA·실제 terminal/JUnit335·수집 nodeid를 대조했다. 정적8·관련2명령exit0, auditf27deb/result eae065/raw192다. **전체727파일23159수집만·최신 전수 실행0**이다. CPU emitted instructions와 TEST syscall의 caller 거절/current·partial read·binding 변화·상한/wrap·immutable hole·map identity·foreign thread/cleanup·단회 seal/sample·miss/protection·순수 재해석을 검증했다.

실제 단일 raw의 fresh interpreter2회 로컬 재해석은 byte 동일이며 원래 source/current/observer를 부활시키지 않는다. offline agent wheel305source byte 일치/import2명령exit0도 확인했으며 설치/rollout 증거가 아니다. 초기 style 진단과31사례 중1건의 TEST byte-substring 우연 충돌 실패를 보존했다. 서로 다른 typed field 경계의 byte 조합을 포인터 노출로 오판한 TEST를 실제 schema slot 검사로 보정했고 생산 보호 조건은 완화하지 않았다. 중간50통과는 최종335에 가산하지 않는다.

기존1783source/SQL001..062/uv.lock·원본11·동결45·역사적 서명 원문을 보존한다. DB35는 시작/migrate하지 않았고 새 DB 시험도 필요하지 않았다. 최종 커밋은 봉인 raw/hash·staged12파일·문서/diff 검토2명령과 guarded fast-forward·양쪽 clean을 조건으로 한다. 검토/통합 결과는 같은 증거 root의 `review-result.json`/`postcommit.json`에 기록한다.

## 다음 필수 구현·시험

다음 **P1-O3/R2**는 이 fixed recognition mode를 같은 prospective 원래 actor/source/S1/current에 연결해 **Read intent→seal/sample→Raw COMMIT→현재 권한 재검사→decode**, 기존 chunk/outbox/API/archive/headACK·유실/철회/owner loss·서명자 없는 재시작을 수용하는 것이다. 같은580의 명시적 완전 지원, queue 수명·비동기/공유/위임/지연 및 독립 allocation/end/fence/FD-VMA를 별도로 닫아야 한다. 이번18/12를 전체 coverage나 원래 LWS 수용으로 대체하지 않는다.

이어서 같은 사용자GPU/LWS와 기존 중앙 **비영** 정산·지원 다중노드 → 동일 설치 P2 공식 offline/TLS·분리 DB 역할·API/CLI/worker 여정 → 고정 P3/RC·최종 안정 소스 전수로 종료한다. 완료 OS/같은 ALL3·동일 승인·같은 fixture 반복으로 필수 수용을 대신하거나 partial 합집합/진단 권위 승격·Unknown 강제 해제·새source 우회·선택 기능 추가는 하지 않는다.
