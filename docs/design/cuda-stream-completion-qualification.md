# v0.796 — CUDA stream 대기·event destroy·실제 완료의 분리

기준 `a5d670e`/v0.795/schema062. [봉인 검증](../evidence/cuda-stream-completion-qualification-2026-10-20.json). P1-O3/R2-A의 **실제 CUDA 지연/완료 구성요소 검증**이다. 첫 배포판·전체 inventory·원래 제품 source/S1·allocation/end/fence·사용자 LWS/비영 중앙 정산 수용은 아니다.

## 구현과 계약

`scripts/cuda_stream_completion_fixture.py`는 import만으로 CUDA를 로드하거나 실행하지 않는 명시적 시험 도구다. 실제 runner가 승인 host·compiled module·GPU·CUDA library를 먼저 고정하고, 자기 자식의 GPU 작업 **전부터 원래 pidfd/birth**를 보유해야 한다. 기본 CLI/자동 실행·제품 fallback·새 profile 권위·source·회계기는 없다. 기존 usage/release/원장/Credit·current/CAS/멱등·불변 이력은 변경하지 않았다.

자기 context1·stream1·event2·명시적16KiB만 사용한다. nonblocking stream의 host function은 CPU gate만 최대45초 기다리고 **CUDA API나 GPU 완료를 기다리지 않는다**. 이후 memset과 두 event를 같은 stream에 순서대로 넣는다. 기록한 첫 event가 NOT_READY인 동안 그 event를 단회 destroy하고, 여전히 보유한 두 번째 event가 NOT_READY인지 확인한다. 부모가 pending checkpoint를 확인한 뒤 gate를 열어 두 번째 event 동기화/조회와 실제 데이터 일치를 검사한다. unrecorded event의 기본 성공이나 파괴한 handle의 재조회·숫자 handle 재시도는 허용하지 않는다.

[NVIDIA CUDA13 host function 계약](https://docs.nvidia.com/cuda/archive/13.0.0/cuda-driver-api/group__CUDA__EXEC.html)은 후속 작업의 순서를 정의하며 callback 안의 CUDA 호출을 금지한다. [event 계약](https://docs.nvidia.com/cuda/archive/13.0.0/cuda-driver-api/group__CUDA__EVENT.html)은 기록 전 event가 빈 작업을 뜻하고, pending event destroy가 완료를 기다리지 않을 수 있음을 명시한다. 문서/API 성공 자체를 플랫폼 반환 근거로 삼지 않고 아래 실제 결과와 구분한다.

성공한 생성은 다음 current 검사 전에 자기 소유 목록에 보관한다. cleanup은 원래 PID/thread만 실행하며 sampling 권한 철회와 독립적이다. 자기 CPU gate를 열고 stream 동기화→자기 memory/event/stream/context 정리를 수행한다. handle은 효과 전에 소비해 불확실한 cleanup을 재전송하지 않는다. 오류는 성공으로 바꾸지 않고, 불확실한 callback은 native가 호출할 가능성이 있는 동안 보존한다. gate 만료·callback 미기동·응답 유실·원래 소유자 상실은 실패다. 다른 프로세스/GPU/Unknown에 대한 kill·reset·정리는 없다.

## 실제 승인 대상과 영향

기존 승인 cluster `6ed4093c`·Spark `spark-6bd6`/node UID `3b7cf6ae`·boot `740756ad`·helper UID `5a209c69`/restart2·현재 subject/namespace UID·exec 권한과 기존 prefix를 직전/직후 확인했다. driver580.178.04·kernel7.0.0-1019-nvidia·compiled module SHA `b6ec4003`·CUDA library SHA `b11359b0`/ELF64LE AARCH64·공개 cuda.h SHA `64025f81`·symbol19개를 대조했다. 입력 검사는 CUDA API0이며 library load만 했다. 공개 header/library 원문·자격·다른 PID row·주소/handle은 커밋하지 않았다.

원래 자식은 UID/GID65532·capability5종0·NoNewPrivs1이다. context 내부 VA/channel/메모리 효과가 있으며 **총 GPU 영향이16KiB라는 뜻은 아니다**. 시험용 여유 메모리4GiB 확인은 제품의 새 최소 사양이 아니다. 새 hook·capability·RBAC·Secret·host 설치/서비스·cgroup/mount·OS/driver 변경0이다. GPU kernel launch/IPC export0이며 CUDA memset의 실제 데이터 결과를 검사했다.

| 같은 원래 자식의 단계 | 실제 CUDA 관측 | RM Subdevice 조회의 자기 memory6 비영 mask(각2회) |
| --- | --- | --- |
| CUDA 전 | 원래 pidfd/birth 보유 | 자기 PID 없음 |
| 할당 후 | 명시적16KiB 보유 | true,true,false,false,false,false |
| host gate 대기 | 첫 event query600→destroy0; 두 번째 query600,600 | true,true,false,false,false,false |
| gate 명시 진행 후 | event synchronize0/query0·16KiB `0xA5` 일치 | true,true,false,false,false,false |
| 자기 자원 정리 후·자식 생존 | memory/event/stream/context cleanup0 | 자기 PID 있음·모두false |

실제 CUDA API25회는 **status0 22회/예상 NOT_READY600 3회**이며 pytest25건이 아니다. 데이터 SHA `add4fa3e6dbfb8723b21cfe7debadbed5d5f2ca1ab88c666470daed16afbe21a`다. 같은 원래 pidfd/birth로 각 관측을 둘러쌌으며 자기 자식 정상 exit0·부모 RM Root 단회 cleanup/FD집합 복원·정리 오류0·gate 만료0을 확인했다. timeout kill/원래 도구 재시작은 없다.

이 결과는 **event destroy0≠stream 작업 완료**, **이 사례의 RM 비영 mask만으로 대기/완료를 구별할 수 없음**을 확인한다. 정확한 memory 수치가 같다고 주장하지 않는다. context 종료 후 통계0·PID 생존/이후 종료도 물리 반환/fence가 아니다. GPU kernel 실행·driver 내부 deferred destruction/GSP·전체 FD/VMA/위임의 포괄성은 아직 검증하지 않았다. 첫 event의 내부 물리 자원 해제 시점을 관측했다고 주장하지 않는다.

## 로컬 실패/경쟁/새 실행과 최종 검증

신규49개는 **명시적 synthetic CUDA port** 시험이다. pending/recorded 순서, 두 원래 event의 단회 소비, ABI19개, 모든 단계/주요 native 실패, cleanup 불확실 응답·재시도 금지, 생성 직후 권한 상실5경우, pending 권한 철회, PID/thread 상속 접근 거절, callback 만료/미기동·잘못된 UUID/count/data·조기 완료, 실패 뒤 새 실행이 기존 이력 복구가 아님을 검사한다. 테스트 양성을 실제 CUDA/source/S1·회계 권위로 쓰지 않는다.

고정 source1919(기존1917 전부 동일)의 **관련9파일386수집/실행/통과·신규49·경고2·실패/오류/skip0**, 정적5exit0이다. literal collection/JUnit 다중집합을 대조했다. **이번 전체 수집/실행0·build/rollout0**이다. package source/SQL/lock 변경이 없어 새 wheel/설치를 반복하지 않았다.

준비43통과는 가산0이다. 첫 관련 실행374통과/12 setup 오류와 독립 재현12 setup 오류를 보존했다. 오류의 숨겨진 chain은 `RuntimeHandlerError→DeadlineInstallError→NativeTransportError`, `/usr` ancestor owner 검사였다. sandbox에서는 root가 nobody로 보였고 원래 host에서는0이다. 제품 검사·기대값·source를 바꾸지 않고 **원래 소유권이 보이는 환경의 새 `/tmp` fixture**에서386건 전부를 실행했다. 초기 normal Python2회 import 준비 실패도 GPU 접근 전 종료했으며 성공에 가산하지 않는다.

`/tmp/gp796-stream.9QTccrkM`의 raw199·audit `87d0397b`/result `d1a0307b`를 봉인했다. 이전239/103/218·SQL001..062/uv.lock/원본11/동결45 보존·자기 시험/PG/전송 live0·DB35 I/O0이다. Spark payload770/regular46·기존22prefix/sibling과 제품6 Pod UID/image/Ready/restart는 이전 기준과 같다. 제품 image718/rollout0이며 최신 전체 설치가 아니다. 제품 DB/source/S1/관측 Raw/ACK/fact·Unknown/Credit/slot/정산 쓰기0·이번 기존 Unknown 업무 재조회0이다. 검토/커밋/main clean은 같은 root의 review/postcommit을 따른다.

## 다음 필수 개발·시험

**P1-O3/R2-A:** 완료된 OS/V6/ALL·동기 CUDA/IPC·이번 event 실험을 반복하지 않는다. 확인한 클래스·stream 범위를 exact580 composite inventory와 원래 bounded native capture에 연결해 GPU kernel/driver deferred/GSP·전체 FD/VMA/위임·독립 allocation/end/fence와 원래 source/S1의 적격 범위를 닫는다. 원래 whole factory Create·anchor·Start/exit·재시작/live 제품 source/S1 → 같은 사용자 GPU/LWS **비영 중앙 정산/지원 다중노드** → 동일 설치P2 offline/TLS/분리DB/API·CLI·worker/복구 → 고정P3/RC·안정 source 전체 회귀가 남는다. Unknown 새 source/project 우회·불필요한 global heap0/전체 PID 안정성 조건·선택 기능 확대0·**첫 배포판 미완료**다.
