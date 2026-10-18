# GSP 큐 복사 경계 — 관측 가능한 후보와 완료 판정의 구분

2026-10-19 KST·v734 추가·schema062. [봉인 원문·실제 exit](../evidence/gsp-queue-copy-boundary-2026-10-19.json). main3e2c555/source c74f51a·1714는 불변이다. **새 physical profile·실제 GPU 반환·사용자 LWS·정산 수용은 아니다.** 완료한 전수/V6 전달/4hook/owner-loss/OS 작업을 반복하지 않았다.

## 다음 구현을 바꾸는 새 근거

기존 core 후보7개는 [현재 notrace 조건](gsp-completion-source-cases.md) 때문에 부착 대상이 아니다. 이번에는 공개580.178.04 소스의 큐 송신·수신 복사가 `portMemCopy`를 거쳐 OS 경계 `os_mem_copy`로 이어짐을 확인했다. 동일 공개 signed ARM64 ELF의 정확 함수5개와 직접 호출 경계6개를 대조했고 필요한 송신→port·수신→port·port→OS 경로가 있었다. ELF의 공개 상대 branch decoder 제어5개도 통과했다. host ELF 반출·runtime kernel 주소 출력0이며, 정적 호출 경로를 실제 RPC 관측으로 표시하지 않는다.

[송신·수신 원문](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/src/kernel/gpu/gsp/message_queue_cpu.c), [port wrapper](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/src/libraries/nvport/memory/memory_unix_kernel_os.c), [OS wrapper](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/kernel-open/nvidia/os-interface.c)를 고정 archive bytes와 함께 대조했다. 현재 Spark의 동일 cluster/node/boot·helper UID/image/restart·loaded module build ID/srcversion을 전후 확인했다. GET6회와 기존 설치 Python의 **읽기 전용 exec1회**에서 `os_mem_copy`는 trace 목록에 있었고 양성14개도 유지됐다. port/queue core 함수들은 목록에 없었다. **현재 관측 가능한 OS 후보를 찾은 것이며 실제 hook 부착 성공이나 완료 출처 적격화는 아니다.** WS1/610·다른 아키텍처로 이 결과를 일반화하지 않는다.

## 수정 없는 helper4개·명시적 CPU MODEL20

정확 source의 `_checkSum32`(원문 XOR-fold checksum), `portMemCopy`, `GspMsgQueueSendCommand`, `GspMsgQueueReceiveStatus`를 수정 없이 추출하고 MIT 고지·명시적 CPU adapter와 연결했다. queue/GPU/시간·CC 오류/메모리는 adapter가 제공하며 MODEL status 상수와 복제 구조체는 실제 RPC ABI 검증이 아니다. CC crypto 성공·firmware·실제 kernel 동시성·소유권을 실험한 것도 아니다.

최초 compile exit1은 adapter의 NvUPtr 선언 누락과 잘못 보일 수 있는 if/return 들여쓰기였다. 최초 C/오류를 보존하고 adapter에 타입과 중괄호만 보정했다. vendor helper4개·사례·Wall/Wextra/Werror/assert/ASan/UBSan/LSan은 유지했다. 최종 compile actual exit0·같은 binary의 **20선택/20실행/20통과·각 exit0/stderr0**다. 공개 ELF 제어5와 이20을 pytest/전수/실제 GPU 통과에 합산하지 않는다.

| 경계 | MODEL이 구별한 결과 | 관측만으로 판정할 수 없는 것 |
| --- | --- | --- |
| 송신 복사 | 정상/짧거나 큰 길이/첫 queue-full/다중 element 중단/submit 실패/CC encrypt 실패 | 복사가 있었다는 이유만으로 전송·RPC 성공 |
| 수신 복사 | 정상/무자료/부분/잘못된 checksum·미래 sequence/오래된 packet 후 재시도/consume 실패/CC decrypt 실패 | 첫 복사나 마지막 복사 수만으로 유효 응답·완료 |
| 하위 큐 처리 | 오류 뒤에도 consume·rx sequence 갱신 가능; zero-count를 받아주는 adapter에서는 helper NV_OK 가능 | consume0/상위0만으로 모든 protocol·실행 귀속 검증 |

zero-count 모델은 **하위 adapter가 consume0을 허용한다는 명시적 조건**의 결과이지 실제 하위 큐나 firmware가 잘못된 frame을 수용한다는 증명이 아니다. 독립 decoder는 자체 길이·개수·완전성 검사를 갖춰야 한다. 복사 시점은 checksum/sequence/CC/최종 consume 검사 전이고, queue helper 성공도 별도 RPC firmware 결과·원래 실행 자원 수명을 대신하지 않는다.

## 남은 최소 계약·영향 범위

다음 로컬 구현은 실제 고정 RPC ABI에서 허용 Free envelope와 최대 읽기량을 확정하고, queue/callsite/boot·원래 실행 client/object generation 귀속, 완전 frame·checksum·queue/RPC sequence·function/결과를 함께 심사하는 제한 decoder다. 부분·오염·stale/중복·응답 유실/재시작·source/owner 교체·CC/알 수 없는 ABI는 명시 거절/GAP로 유지해야 한다. generic copy를 무제한 수집하거나 합성 packet을 allocation/fence/physical 선언으로 승격하지 않는다.

실제 collector는 전역 고빈도 OS 함수의 새 entry/return hook과 kernel RPC 데이터 접근이라는 **기존 V64hook과 다른 영향**을 가진다. 정확 callsite/자기 실행 필터·상한·실패/GAP·비소유 데이터 비출력 조건을 먼저 고정하고 기존 승인 범위와 대조해야 한다. 이번 읽기 전용 단계는 그 collector의 포괄 승인이나 부착이 아니며, 주소/객체 walker·host ELF 반출·notrace 우회는 하지 않는다.

독립 audit41888 actual exit0으로 source/archive/helper4·공개 ELF·실제 읽기/양성14·20 raw 결과/동일 binary·초기 실패·source1714/동결45·75입력을 대조했다. 생산/TEST/새 pytest·새 회계기·hook·kernel memory capture·GPU ioctl/할당·DB/Unknown/source/정산 변경0이다. 최신 고정 전수21544통과는 그대로이며 문서 때문에 재실행·재빌드하지 않는다. 기존 제품718/Unknown180/source196/oldGap은 변경하지 않았고 이번에 제품 Ready/잔액을 새로 조회한 것도 아니다.

이 후보의 로컬 계약/실패·경쟁·재시작 검증 뒤에도 **P1-O3/R2** 실제 동일 실행 귀속·독립 전체 allocation/end/fence/FD-VMA·사용자GPU/LWS/원래 source/S1/raw/archive/headACK/current·기존 중앙 비영 usage/release/원장/Credit·지원 다중노드가 필요하다. 이어 동일 설치P2 사용자 여정/복구→고정P3/RC다. 첫 팀 배포판 미완료·Unknown/source/새 프로젝트 우회0·중앙 회계 경로 재사용을 유지한다.
