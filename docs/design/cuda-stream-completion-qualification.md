# v0.823 — 대기 중 자기 실행의 비정상 종료 검증

후속 [실제 명시 CUDA kernel 실행 구성요소](cuda-kernel-qualification.md)는 기존 memset 경로를 유지한 별도 opt-in 검증이다. 아래 실제 abrupt/memset 이력을 kernel 실행이나 physical/fence·정산 수용으로 소급하지 않는다.

[현재 상태](status.md) · [증거](../evidence/pending-stream-abrupt-exit-2026-10-21.json).

기준 main `28865bc`/schema062. 생산 소스 `9e6d4f9`와 CUDA fixture를 바꾸지 않고, P1-O3/R2-A의 미검증 실패 경계인 **pending 상태에서 Python/CUDA 정리 없이 자기 프로세스가 종료되는 경우**를 실제 Spark에서 검사했다. 새 관측 모드·hook·physical profile·source·회계기는 없다. 아래 v796 정상 정리 시험을 다시 수용한 것으로 세지 않는다.

## 실제 실행과 해석

같은 승인 cluster/namespace·subject·Spark node UID/boot·helper UID/restart2/Ready·driver580.178.04·kernel7.0.0-1019-nvidia·compiled module SHA `b6ec4003`·CUDA library SHA `b11359b0`·기존22prefix를 직전/직후 대조했다. 기존 helper/root가 부모 metadata를 읽고, 자기 자식만 UID/GID65532·capability5종0·NoNewPrivs1로 실행했다. GPU 전에 원래 pidfd/birth를 보유했다. 새 권한/host 설정/설치·외부 PID 신호·제품 rollout·업무 source/DB/Unknown/Credit/slot 변경은0이다. DB35 시작/접속/migrate/신호0이다.

기존 fixture의 context1/stream1/event2·명시적16KiB memset을 사용했다. 이는 driver 내부 VA/channel 등을 포함한 총 GPU 영향이16KiB라는 뜻이 아니다. 첫 pending event destroy0 뒤 다음 기록 event의 NOT_READY600을 확인했다. 부모가 같은 살아 있는 pidfd/birth로 pending과 RM memory6의 비영 상태를 검사한 뒤, 자식이 명시적으로 **`os._exit(86)`** 했다. timeout kill·다른 PID signal·재시도·정상 CUDA cleanup 성공을 만들지 않았다.

원래 pidfd의 양성 종료를 확인한 뒤 자식을 **reap하지 않은 상태로** 세 단계×두 번 RM 조회했다. 이 동안 PID는 재사용될 수 없고 birth도 같았다. 여섯 번 모두 원래 자식 PID는 없었다. 그 뒤 원래 waitpid가86을 반환했고 부모의 자기 RM Root 단회 정리·FD집합 복원이 성공했다. cleanup 오류0이다. 자식의 memory free/context destroy/stream sync 반환은 관측하지 않았다.

**이 결과는 비정상 종료 뒤 RM USER PID가 사라질 수 있음을 보인 구성요소 시험이다.** 지연 worker의 전체 완료·firmware 성공·전체 FD/VMA/위임 부재·독립 physical/end/fence·제품 source/S1·중앙 ACK·LWS 정산을 증명하지 않는다. 통계/PID 부재를 반환 권위로 승격하거나 이전 Unknown/Gap을 소급 해제하지 않는다. 공개 소스의 deferred cleanup 가능성도 이 시험으로 반증되지 않는다.

## 로컬 구현·실패 경계와 결과

[기존 TEST 파일](../../tests/test_cuda_stream_completion_fixture.py)에 두 회귀를 추가했다. 실제 fork/원래 pidfd·pipe handshake를 사용하지만 CUDA port는 **synthetic**이다. GPU 시작 전 부모 승인, pending에서 exit86으로 모든 Python 정리 우회, 부모 EOF 때 원래 fixture의 gate/자원 정리와 실패 결과 유지를 검사한다. 명시한 exit86을 성공한 CUDA cleanup으로 바꾸지 않고 complete/closed 단계를 만들지 않는다. 새 child/PID로 옛 실행을 복구하거나 숫자 PID로 신호를 보내지 않는다.

최종 안정 TEST 소스에서 **1파일51건 수집·실행·통과(신규2), 실패/오류/skip0·기존 경고2**, lint/format/설계/diff4검사 통과다. 생산 변경0·다른2064 source 불변이다. **이번 전체 수집/실행0**이며 이전 전체26879 수집만 결과나 원래26876통과/2실패를 새 녹색 전수로 표시하지 않는다. 반복51은 합산하지 않는다.

첫 로컬 실행은 os.pidfd_open 미제공으로49통과/신규2실패였다. 기존 제품과 같은 libc 인터페이스로 TEST만 보정했다. 첫 실제 준비는 GID NUL 처리 오류로 GPU 시작 전에 실패했고 부모 metadata/자식/FD 정리를 확인했다. 다음 runner의 배타적 기록 이름 충돌도 host/GPU 실행 전에 멈췄다. 이 원문과 보정 전후 script를 보존하고 최종 성공에 가산하지 않는다. 첫 metadata session 자체를 무효과라고 표시하지 않는다.

private `/tmp/gp823-abrupt.yOhLbWAd`의 종료 자료106개를 `audit.py` SHA `963fbcf4`/`audit-result.json` SHA `149935f7`로 대조했다. SQL62·uv.lock·원본11·동결45·옛 봉인179/통합20/후보211을 보존했다. 새 DB fixture·build·image/capsule 공급은0이다.

## 다음 필수 구현·시험

P1-O3/R2-A에서 **같은 abrupt 실행을 기존 원래 native/GSP capture와 대상별 deferred cleanup/firmware 완료에 결속**해 남은 증거 공백을 닫는다. 이번 bare exit/census를 반복하거나 RM 진단을 이름만 바꿔 physical로 쓰지 않는다. 전역 queue birth/heap0·관련 없는 kernel client 부재를 새 필수 조건으로 추가하지 않는다.

이어 exact580 적격 backend·원래 실제 source/S1/current/내구 Raw/archive/headACK·선행 witness·독립 allocation/end/fence/전체 FD-VMA → 같은 사용자 GPU/LWS 비영 중앙 정산/지원 실제 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전수를 수용한다. **첫 배포판 미완료**다.

---

# v0.796 이력 — CUDA stream 대기·event destroy·실제 완료의 분리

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
