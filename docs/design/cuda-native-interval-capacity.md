# v0.797 — 실제 CUDA에서 확인한 native 용량과 명시적1024 interval lane

기준 `4785107`/v0.796/schema062. [봉인 검증](../evidence/cuda-native-interval-capacity-2026-10-20.json). P1-O3/R2-A에서 CUDA와 원래 prospective native 수집을 처음 결합했다. 기존256개 typed lane의 실제 한계를 확인하고 **기존 wire/원문과 별개인 native-only1024 lane**을 구현했다. 첫 배포판·전체 allocation/end/fence·live 제품 source/S1·사용자 LWS/비영 중앙 정산 수용은 아니다.

## 실제 원인과 세 실행의 구분

기존 승인 Spark/helper·cluster/node/namespace UID·boot/restart2·권한·driver580.178.04/compiled module `b6ec4003`·기존 설치 prefix를 먼저 확인했다. 이번 CUDA fixture는 [v796](cuda-stream-completion-qualification.md)의 같은 source다. 목적은 그 CUDA 동작을 반복 수용하는 것이 아니라 **해당 실행을 처음부터 native hook으로 관측**하는 것이다.

기존 helper/Pod controller는 변경하지 않았다. 매 실행의 자기 도구와 새 자식만 자기 임시 cgroup에 두고 `memory.max=2147483648`, `pids.max=64`를 확인했다. 이는 시험 상한이며 새 제품 최소 사양이 아니다. 자식은 GPU 작업 전 원래 pidfd/같은 birth를 보유한 UID/GID65532·capability5종0·NoNewPrivs1이다. CUDA context1·명시적16KiB·stream1/event2의 내부 효과가 있으며 총 GPU 영향이16KiB라는 뜻은 아니다. kernel launch/IPC export·새 host hook/capability/RBAC/Secret/설치/서비스/OS/driver 변경0이다.

| 독립 실행 | 관측과 실제 결과 | 원문/해석 |
| --- | --- | --- |
| 기존 typed/task/file31hook | 첫 할당 checkpoint 이전 native256/completed256/clock512/error1; CUDA는 정상 완료 | 20frame/92624byte 보존·`rm-windows-gap` 거절 |
| 기존 단일 completion hook | 할당 시283, 정리 후404개의 scoped native dispatch | 2frame/65616byte·404개 해석/63개 opaque |
| 신규 명시적1024 interval lane, 기존 두 지점 | 할당 시283, 정리 후404·clock808·error/open/callback0 | 2frame/131184byte·404개 해석/63개 opaque |

**서로 다른 pidfd/capture epoch의 실행**이다. completion과 interval 이력을 하나의 원래 실행으로 합치지 않고, 첫 Gap을 큰 lane의 결과로 고쳐 쓰지 않았다. 첫 실패는 드라이버 고장/권한 부족/노드 꺼짐이 아니라 이 native lane의 용량 초과를 포함한다. 전체 실패 원인이 오직 용량뿐이라고 확대하지는 않는다. 첫 error의 원문 bit를 지우거나 한도를 늘린 해석기로 통과시키지 않았다.

두 성공 이력의 범주는 NVOS02 allocation18·Free92·Control147(인식된 status 성공146/비영1)·NVOS64 allocation84·opaque63이다. opaque는 `(command,size)=(0x4e,56):22`, `(0x4f,32):19`, `(201,4):9`, `(206,16):7`, `(207,16):6`이다. **opaque의 `successful=false`는 의미를 아직 해석하지 않는다는 뜻이며, 실제 native/API 실패63건이 아니다.** 커널 dispatch 반환과 자원 연산의 의미를 구분한다. 공개 ABI 분류/FD·VMA 및 deferred/GSP 연결이 여전히 필요하다. 이 hook은 지정 RM wrapper 범위이며 UVM 등 모든 GPU driver 호출을 수집했다고 주장하지 않는다.

세 CUDA 실행은 각각 API25회(0:22/예상600:3)·pending event destroy0 이후 다음 event600·명시 진행 뒤 event0/데이터 SHA 일치·cleanup 오류0·자식 exit0/부모 FD복원이다. 모든 관측은 arm 뒤 자기 실행에 한정되며 실제 probe miss0이다. 부모 위치 복원·양성 empty의 자기 cgroup만 제거·기존 helper/Pod controller와 sibling 보존을 확인했다. timeout kill/원래 도구 재시작은 없다.

세 원문은 모두 **자식 생존 중 seal/read→관측 close→자식 명시 종료** 순서다. 이후 exit 때의 driver FD/callback 정리까지 관측했다는 뜻은 아니다. 원래 pidfd의 양성 종료와 원문 보존 순서를 결합하는 작업도 전체 end 수용에 남는다.

## 구현 경계와 기존 자료 호환

`rm_dispatch_windows`에 고정1024개인 `_LargeWindowTrace`와 별도 `rm-dispatch-windows-1024` mode를 추가했다. 기존 `_WindowTrace`/typed/GSP/task의256개 기본 선택은 유지했다. 명시 lane은 기존 두 qualified 지점(1488/1492), 동일 scalar whitelist·원래 worker/argument-copy 짝·append-only interval/clock·현재성·원래 map identity·단회 arm/seal/sample·역순 cleanup을 재사용한다. 상태 권위/회계기·자동 fallback·resize/rearm/overwrite는 없다.

고정 capacity는 처음 소유한 type/capacity와 묶고 native map 접근 전에 재검사한다. 임의512/4096·bool/문자열 선택이나 기존 typed lane에1024를 암시적으로 적용하는 것은 거절한다.1024를 초과하면 여전히 Gap이며 누락을 성공으로 바꾸지 않는다. 새 mode/record 크기는 함께 확인하고 기존 `_decode_calls`의 GSP 호출부는 기본256을 유지한다.

기존 기본/descriptor/task/incarnation의24개 BPF 프로그램 조합과 scope별 initial state/Raw projection이 기준 commit과 **byte 동일**하다. 원래256개 프로그램/원문·S1 frame/chunk 계약은 바뀌지 않았다. 새 lane은 **typed backing/file/task/GSP 이식이나 인증 source/S1 profile이 아니다**. 기존 `OriginalRMHistoryCapture`의 factory 선택을 자동으로 바꾸지 않았고, 공개 S1 codec도 이 mode를 아직 받아들이지 않는다. physical/accounting/source-authenticated 등 모든 authority flag는 계속 false다.

실제 신규 lane은 map3·값164168byte(기존 값41288byte), 관측FD11·기존 hook2이며 커널 overhead는 별도다. 첫31hook 실행의 map54/value574336byte/FD150은 기존 구성 그대로다. 단일 completion 실행은 hook1/FD7이다. 기존 승인된 points의 부분집합을 사용했으며 영구 hook/pin/권한이나 새 node 설치는 없다.

## 원문 내구성과 현재 검증 범위

각 원격 원문은 개발 호스트의 새 사적 `/tmp` root0700/file0600에 단회 저장하고 파일·디렉터리 fsync를 마친 뒤 같은 stream에서 SHA ACK를 돌려주었다. 원래 child pidfd를 계속 보유한 원격 실행은 그 뒤에만 해석했다. 이것은 **사적 시험 파일의 내구 ACK**이며 제품의 등록 source/S1·archive/head/ACK·중앙 심사를 대체하지 않는다. 실제 Raw/주소/handle·자격은 커밋하지 않는다.

최종 관련 수집/실행/통과·실패 이력·감사 hash는 위 봉인 검증과 최신 status/runbook에 기록한다. 신규 시험은 404개 보존, opaque/중첩·clock·scope,1024 경계/초과·무덮어쓰기, 기존 Gap의 재명명 금지, mode/길이/임의 capacity/typed 혼용 거절, 원래 map/owner/current·부분 읽기 단회 소비/정리와 새 실행 독립을 검사한다. TEST BPF VM/loader와 실제 GPU 증거는 구분한다. 로컬 DB 시험은 새 `/tmp` PostgreSQL뿐이며 보존35DB는 열지 않는다.

최종 source1920의 **관련13파일374수집/실행/통과·신규37·경고4·실패/오류/skip0**를 literal collection/JUnit으로 대조했다. 실제732.11초 terminal exit0까지 원래 핸들을 유지했고 중단/재기동·실행 중 code/기대값 수정은 없었다. 정적5exit0·offline wheel340 source/build1/import1 exit0다. **이번 전체 수집/실행0**이다. 경고는 기존 Starlette2와 명시적 TEST multi-thread fork2이며 실제 관측자 재시작이나 시험 실패가 아니다.

준비37통과는 최종 수에 더하지 않는다. 초기 mypy3건은 상속된 FD/pin 타입을 명시해 보정했다. 사적 wheel 준비 스크립트의 문자열 위치 SyntaxError는 build 전에 종료했으며 실패 스크립트/출력도 보존하고 앵커 선택만 보정했다. 검사/상한/현재성이나 제품 source를 완화한 것이 아니다. 원문254·audit `9284e015`/result `092162b7`·이전199/239/218을 재대조했다. 자기 시험/PG/전송 live0이다. 검토/커밋/main clean은 같은 root의 review/postcommit 기록을 따른다.

offline agent wheel340 source bytes/build/import를 검증했지만 설치하지 않았다. Spark 기존 payload770/regular46·22prefix/sibling·제품6 Pod UID/image/Ready/restart는 이전 기준과 같다. 제품 image718/rollout0·제품 DB/source/S1/Raw/ACK/fact·Unknown/Credit/slot/정산 쓰기0·이번 Unknown 업무 재조회0이다. SQL001..062/uv.lock/원본11/동결45와 과거 원문은 보존한다.

## 다음 필수 개발·시험

**P1-O3/R2-A:** 같은 CUDA/256 실패·completion404·wide404를 반복하지 않는다. 명시1024 native 용량을 **typed descriptor/backing/file/task 이력 및 같은 원래 source/S1의 bounded frame/chunk 계약**으로 이식한다. 이번 opaque mapping/등록 범위를 공개 ABI로 분류하고 GPU kernel/driver deferred/GSP·전체 FD/VMA/위임·독립 allocation/end/fence와 연결한다. 이전 Gap을 지우거나 새 source로 소급 증명하지 않는다.

그 뒤 원래 whole factory Create·anchor·Start/exit·재시작/live 제품 source/S1 → 같은 사용자 GPU/LWS **비영 중앙 usage/release/원장/Credit 정산·지원 다중노드** → 동일 설치P2 offline/TLS/분리DB/API·CLI·worker/복구 → 고정P3/RC·안정 source 전체 회귀가 남는다. unrelated global heap0/전체 PID 안정성·새 project/source로 Unknown 우회·선택 기능 확대0·**첫 팀 사용 배포판 미완료**다.
