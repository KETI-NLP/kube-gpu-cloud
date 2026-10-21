# P1-O3/R2-A — CPU gate 없는 제출 작업과 원래 프로세스 종료 검증

2026-10-22 / 기준 `7038474` / 개발 v0.829 후속 / schema062.
[검증](../evidence/queued-kernel-exit-qualification-2026-10-22.json) · [현재 상태](status.md).

## 확인한 공백과 최소 구현

직전 kernel은 실제 계산 결과를 검증했지만 `pending` 단계에서는 CPU host callback이 stream을 막았다.
그 상태의 exit86을 GPU에 제출된 계산의 미완료 관측 뒤 종료와 동일하게 취급하지 않는다.
기존 도구의 명시 `kernel=True, queued=True`만 추가했다. 제품 admission/driver backend·새 회계기·wire를 추가한 것이 아니다.

고정 PTX8.0/sm_80·기존 grid16×block256·16KiB에서 각4096개 원소가 seed `i+7`에
`x = 1664525*x + 1013904223 (mod 2^32)`를4194304회 적용한다. 외부 shader·작업량·grid·경로·시간 입력은 없다.
CPU 예상값은 affine transform의 거듭제곱이며 TEST는 별도의 정수 geometric-series 방식으로 대조한다.
기존 기본19 ABI/memset·기존 kernel23 ABI/4096값·기본 결과 형식은 유지한다. 새 경로만 attribute 조회를 포함한24 ABI다.

queued 경로는 `cuLaunchHostFunc`를 호출하지 않는다. kernel 제출→기록 event2의 NOT_READY600·첫 event destroy0를
관측한다. 부모 ACK 동안 유한 계산이 끝나는 것은 정상 경쟁이므로, ACK 뒤 계속600이어야 한다고 요구하지 않는다.
명시 synchronize/query0 뒤4096값 전체를 검사하고 원래 PID/thread의 자원만 단회 정리한다.
관측 권한 철회가 자기 cleanup을 막지 않으며, 불확실한 효과를 재시도하지 않는다.

## 실제 실패에서 제거한 시험의 불필요한 조건

초기 후보는 반복67108864회와 “kernel 실행 제한 attribute17이0이어야 한다”는 시험 조건이었다.
첫 private harness는 자식의 상세 실패 결과를 기록하지 못해 원인을 소급 확정하지 않는다. 원래 실패 자료를 보존했다.
그 기록을 보정한 별도 시도에서는 메타데이터 CUDA5호출이 모두0인 뒤 비영 attribute 조건으로 거절됐고,
context/stream/메모리/kernel 생성은 없었다. 두 시도의 자식 exit1·Raw 없음·자기 cgroup/FD·host/제품 보존을 기록했다.

attribute17은 kernel 실행에 런타임 제한이 있는지의 정보이지, 짧은 계산이 지원되지 않는다는 권한 판정이 아니다.
[NVIDIA의 attribute 정의](https://docs.nvidia.com/cuda/archive/12.4.1/cuda-driver-api/group__CUDA__TYPES.html)를 따른다.
노드 watchdog을 끄거나 driver/권한을 바꾸지 않고, 고정 작업량을4194304회로 정하고 알려진0/1만 정보로 보존한다.
unknown readback은 context 전에 거절한다. 장치에 따라 작업량을 줄이는 자동 fallback은 없다.
**유한 반복량은 workload 상한이며 보증된 실행시간/장치 시작 시각이나 물리 반환 증거가 아니다.**

## 최종 로컬 및 실제 증거

고정 source2098의 **3파일96 수집·실행·통과(신규24/기존72)**·실패/오류/skip0·288 phase·원래 pytest/driver exit0·
정적4/exit0다. 합성 CUDA 포트와 원래 OS 자식/pidfd 프로토콜이며 실제 GPU96회가 아니다. 작업 완료/데이터 대조,
기존 기본 경로·잘못된 선택/누락 symbol·unknown attribute·native 실패/단회 cleanup·현재 철회·ACK 중 완료 경쟁·
원래 pending 자식 exit86/부모 EOF를 시험했다. 수정 전94·이전127/전수를 합산하지 않는다. 전체 수집/실행0이다.

같은 승인 Spark GB10/580.178.04·kernel7.0.0-1019·원래 UID/boot/helper·권한을 새로 대조했다.
기존48hook/80map/227FD·자기2GiB/pids64·UID65532/cap5종0/NNP1·GPU 전 arm/원래 pidfd/user cut 범위다.
새 권한/hook 종류·host 설치/OS/서비스/제품 변경은 없다. 정상/실패는 서로 다른 원래 capture이며 원문을 합치지 않는다.

| 관측 | 정상 | pending 관측 뒤 종료 |
| --- | --- | --- |
| 원래 자식 exit | 0 | 86 |
| SDK 정상 cleanup/완료값 | 확인·4096값 전체 일치 | 실행/값 대조를 덧붙이지 않음 |
| native/task | 405/3 | 284/3 |
| Free copy/receipt | 12/6 | 94/47 |
| 유지한 unresolved | 94 | 299 |
| Raw | 각각31frame/347408bytes | 각각31frame/347408bytes |

정상 CUDA27호출은 status0 25회/예상600 2회다. attribute17은 실제1이며 설정을 변경하지 않았다.
출력 SHA는 `7bd060ae7942b95d774f510d9c13cdca121f3318b72e6f34dbe37e91cb64edb1`,
PTX SHA는 `10f86bd9bb4de5a66d600941e8190194e1db75aebcd90afae4566b0454b5e9d9`다.
각 Raw의 private 파일/디렉터리 fsync ACK 후 원래 pidfd를 보유한 live current28검사를 수행했다.
각각 Root4/private2의 고유 RX/기대 consumer/RPC·parameter status0·outer34/inner12·native ref4/retired0를 확인했다.
probe miss/decode/관측자 cleanup 오류0·부모 FD/기존 controls/siblings·자기 cgroup 원복, host23/제품4·Secret UID/전체/
비-release hash 전후 일치다. 실패 시험의 controller exit0는 **기대한 자식 exit86을 검증한 것**이지 사용자 작업 성공이 아니다.

이벤트600은 제출 작업의 미완료 관측이다. 그 시점의 SM 진입이나 exit 순간까지 계속 실행했음을 입증한 것은 아니다.
정상 출력은 kernel의 실행 결과를 검증하지만 시작/반환 시각을 소급 정하지 않는다. Source/firmware/physical/정산 권위는 false다.
raw scope는 여전히 unqualified label이며 private ACK는 제품 archive/headACK가 아니다. SDK cleanup·exit·Root Free 응답을
독립 end/fence/full FD-VMA·물리 반환으로 승격하지 않는다. DB35/Unknown/Credit/slot·임의 SQL 변경0이다.

공개580의 [clientFreeResource_IMPL](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/src/libraries/resserv/src/rs_client.c)은
mapping 정리→`serverFreeResourceRpcUnderLock`→`objDelete`→`clientDestructResourceRef` 순서다.
따라서 RX만으로 그 뒤의 모든 host 단계까지 관측했다고 채울 수 없다. 이번 retired0 역시 현재 decoder가 완전한 퇴역을
입증하지 못했다는 값이지, 실제 퇴역이 일어나지 않았다는 증거로 바꾸지 않는다.

감사211자료 SHA는 `a3358daa0c0a14f3aa163eb3f6ae0c30e50ade952672a19351ebe6b5319ec750`이며,
수정 전94/두 실패 시도의201자료를 별도 고정했다. 다른2096 source·제품867·SQL62/uv.lock/원본11/동결45·이전26 봉인을 보존했다.
개발 도구1/TEST1 변경이며 새 제품 image/capsule 설치는 없다.

## 다음 필수 개발·시험

현재 선택된 first 준비의 `probe_execution`은 기존 ALL 검사를 유지하고 `OriginalGSPRawJournal`은 원래 Open/capture에
의존한다. 새 private Raw에 서명만 붙여 이 경로를 대체할 수 없다. 이번에 실제 first/source-S1 기동을 수용한 것은 아니다.
같은 ALL 거절·OS·두 kernel/capture 사례를 반복하지 않고, **원래 Root/descriptor·위임/지연 수명과 독립 end/fence/전체
FD-VMA를 대조해 적격 driver backend를 연결**한다. Root Free나 USER 목록을 그대로 quiescent로 바꾸지 않는다.
적격해진 원래 실행의 공식 Begin/Ready/Create cut/Start current/retain/relay→실제 source-S1/current/Raw/archive/headACK·
유실/재전송/재시작→같은 사용자 GPU/LWS 비영 중앙 정산·지원 실제 다중노드/진척·ETA/중지·drain→동일P2→고정P3/RC·
RPO/RTO·최종 안정 source 전수 순서를 유지한다. 과거 Unknown을 새 source/project/tenant/SQL/timeout으로 우회하지 않는다.
**첫 배포판 미완료**다.
