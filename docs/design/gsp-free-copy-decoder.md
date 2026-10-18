# GSP Free copy decoder — 로컬 진단 계약과 실제 수용 경계

**v0.736 정정:** [native capture·공개 signed ELF 의미 대조](gsp-free-native-capture.md)에서 실제 TX page copy는 CALL+292/LR+296이고 +500은 CC AAD4byte임을 확인했다. 아래 표/설명을 보정했다. v735 모델 통과·당시 봉인 원문은 보존하지만 실제 callsite 적격성 증거는 아니며 실제 hook 영향은 없었다. 현재 구현/수치/다음 작업은 v736을 우선한다.

2026-10-19 KST·v0.735·schema062. [관측 후보/공개 ELF 근거](gsp-queue-copy-boundary.md) 이후의 독립 로컬 구현이다. [검증 기록](../evidence/gsp-free-copy-decoder-2026-10-19.json)은 실제 실행 수와 전체 수집 수를 구분한다. **새 physical profile/실제 collector/사용자 GPU·LWS/중앙 정산 수용은 아니다.**

## 구현

[decoder](../../packages/agent/src/gpu_platform_agent/gsp_free_diagnostic.py)는 외부 I/O·hook·CLI·DB·새 journal 없이 bytes를 검사하는 모듈이다. [시험](../../tests/test_gsp_free_diagnostic.py)과 [재현 가능한 공개 ABI 대조기](../../scripts/verify_gsp_free_decoder_abi.py)를 함께 추가했다. 기존 중앙 usage/release/원장/Credit, source 등록, archive/head/ACK, schema와 worker는 변경하지 않는다. 실제 원문 수집을 연결할 때도 기존 내구 관측/archive 경로를 사용하며 이 RAM 상태를 내구 ACK로 대체하지 않는다.

다음은 archive SHA `f30d4c20feda9f570a69084573a72423067e1e2d46c50ca58c391664872a9e01`의 공개580.178.04 generated SDK/RPC 헤더·`rpc_headers.h`·`rpc_global_enums.h`·`rpc_common.c`·queue private header에서 대조한 **닫힌 부분집합**이다. VGX 협상 버전과 RPC header 버전을 혼동하지 않는다.

| 항목 | 이번 decoder 계약 |
| --- | --- |
| queue prefix / RPC header / Free payload | 48 / 32 / 16 bytes, 전체 envelope 96 bytes |
| version / signature / function | `0x03000000` / `0x43505256` / Free `10` |
| RPC length / element count / 실제 copy 길이 label | 48 / 1 / 4096 bytes |
| checksum | 원문 `_checkSum32`의 u64 XOR 후 high/low u32 fold, CRC·암호 인증 아님 |
| request result/private/status | `0xffffffff` / `0xffffffff` / 0 |
| response | pending 거절; result/private/parameter status 원래 숫자 보존, 성공 boolean으로 축약하지 않음 |
| exact CALL instruction label | TX `GspMsgQueueSendCommand+292`, RX `GspMsgQueueReceiveStatus+116` |

CALL label은 고정 공개 signed ARM64 ELF의 함수 상대 instruction offset이며 live 주소/return LR 값이 아니다. TX+500은 CC AAD4byte copy라서 제외하고 TX+296 LR은 +292 CALL로 정규화한다. 실제 collector는 이 정규화와 tail-call 경로·현재 모듈·caller 귀속을 별도로 증명해야 한다.

non-CC Free의 checksum 대상 96 bytes만 입력받는다. 나머지 queue page 4000 bytes를 읽거나 출력하지 않으며 길이가 더 큰 입력을 잘라 수용하지 않는다. auth/AAD와 정렬 padding은 0인 canonical 부분집합만 지원한다. 모든 non-CC 버퍼가 반드시 0이라는 주장은 아니다. CC, vGPU GFID, 다른 RPC, multi-element, 임의 ABI·sequence wrap은 명시 거절이며 실제 지원 판정을 대신하지 않는다.

## 신원·현재성·경쟁·재시작

cluster/node/boot/source/execution UID, capture/queue epoch, source revision·process birth·client/object generation과 정확 client/parent/object를 기대값에 대조한다. 두 queue sequence와 RPC sequence는 별도 anchor다. 다른 traffic을 건너뛰거나 첫 packet 번호를 보고 완전 이력 anchor를 추정하지 않는다.

**이 필드들은 호출자가 제공하는 미인증 label이다.** wire에 없는 execution/generation을 equality 검사로 인증할 수 없다. bytes/checksum/서명 상수 일치도 신원 인증이 아니며, 실제 collector/원래 source가 없는 합성 입력은 계속 합성이다. 현재 callback은 처리 전후 및 같은 packet 재전송 때마다 다시 읽고 label 변경/reader 오류를 GAP으로 남긴다. callback의 임의 오류 문자열·raw·객체 handle은 오류/repr로 출력하지 않는다.

상태는 `await-tx → await-rx → matched-copies`의 한 쌍만 지원한다. mutex 안의 revision CAS와 마지막 동일 event의 정확 재전송만 멱등 수용한다. 경쟁하는 동일8요청도 한 번만 상태를 바꾸고 stale CAS는 기존 진단을 지우지 않는다. 동일 event의 다른 payload, 순서/부분/오염/유실/현재성 실패는 되돌릴 수 없는 GAP이며 자동 재시도·resync가 없다. 새 instance에는 이전 TX가 없으므로 재시작 뒤 RX만 들어오면 GAP이다. 보존 TX/RX 양쪽을 재생할 수 있어도 과거 진단 재현일 뿐 현재 권한이 되지 않는다. 응답 없이 stream을 닫아도 예약·Credit·slot은 해제하지 않는다.

`matched-copies`는 **서로 맞는 복사 두 개**라는 이름 그대로다. firmware 오류 응답도 원래 숫자로 남는다. submit/consume 성공·firmware 완료·전체 allocation·end/fence·FD/VMA가 아니다. 출력의 `physical_authority`와 `accounting_eligible`는 항상 false이며 CLI/worker/physical profile 등록과 연결하지 않았다. XOR checksum의 상쇄 변조 사례도 이 경계를 시험한다.

## 시험·공개 ABI 대조

대조기는 공개 입력9파일의 SHA를 고정하고 검증한 사본만 private 새 `/tmp`에서 사용한다. 원문 선언5개/원문 checksum helper, 실제 `nvtypes.h`·function enum을 컴파일한다. 사용하지 않는 flexible-array generic element만 명시한 alignment stub이며 전체 generated union 또는 loaded ARM64 ABI 적격화가 아니다. C layout/상수 static assertion11개, C가 만든 합성 TX/RX2개를 Python으로 대조한다. assert·Wall/Wextra/Werror·ASan/UBSan/LSan 유지다. 모든 C packet은 고정 합성 handle이며 host payload가 아니다.

최초 신규 시험의 방향 오류는 제품 parser 전에 시험 helper의 `KeyError`였고 보조 함수를 수정했다. 최초 C run은 sandbox ptrace에 대한 LSan 거절이었다. 보호 옵션을 끄지 않고 비추적 로컬 실행에서 compile/run exit0·stderr0·C/Python 일치를 확인했다. 최초 mypy의 위치 인수 tuple 추론 오류도 명시 keyword로 보정했다. 실패 기록을 통과 수에 합산하지 않는다. 관련 회귀와 전체 수집의 최종 수치는 연결된 검증 기록을 따른다. 이전 source의 전수21544통과를 새 source 전수 통과로 쓰지 않는다.

최초 관련 회귀는 508수집·504통과·기존 Go oracle setup 오류4·실패/skip0·exit1이었다. 별도 빌드 대조에서 기본 module cache에 고정 의존성이 없어 `GOPROXY=off`가 거절했음을 확인했다. 온라인 의존성 취득/제품 수정 없이 앞선 전수에서도 사용한 고정 `/tmp` module/build cache와 `-buildvcs=false`로 환경만 보정했다. 원래 오류/JUnit/환경 대조 stdout·stderr는 보존한다. 회귀 DB는 기존 fixture의 새 `/tmp/gputest-*` Unix socket만 사용한다.

검토 중 같은 event의 dataclass 동등성만 확인하면 `True == 1`, `bytearray == bytes`, 정수/실수 같은 값을 정확 재전송으로 오인하는 경계를 합성7사례로 재현했다. 이때도 물리 권한은 false였지만 strict 입력 계약 위반이므로 재전송도 `decode`를 먼저 통과하게 보정했다. 보정 전 중간14파일580통과/21670수집은 이 문제를 잡기 전 source의 이력이며 최종 source 통과로 옮기지 않는다. 신규7사례를 추가한 133개 시험은 모두 통과했다. 최종 관련 회귀/전체 수집·source SHA는 연결된 검증 기록으로 구분한다.

최종 고정 source는 **14파일587수집/실행/통과(신규133 포함)·실패/오류/skip0·actual exit0**다. 전체는 **683파일21677수집만/이번 source 전수 실행0**이다. raw/JUnit·C oracle·기존 source1714/동결45·새 source3개 SHA와 103개 참조를 감사3ddb06 exit0으로 대조했다. Ruff/format/mypy2 source/design·원본11/diff check도 exit0다. 관련587에 신규133/C2/과거 전수21544를 더하지 않는다.

기존 c74 설치물/캡슐/이미지는 보존하지만 새 decoder를 포함한 산출물로 재명명하지 않는다. 실제 collector·패키지 범위를 안정화한 뒤 새 source 고정 회귀와 offline payload/설치 수용이 필요하다. 현재 제품718 또는 과거 V6 설치물을 새 decoder 실행 증거로 삼지 않는다.

## 다음 개발·실제 시험

다음 **P1-O3/R2**는 native collector의 정확 CALL/LR 정규화·원래 실행/queue/client generation 필터·최대96byte·entry/return/유실 GAP·비소유 데이터 미출력의 로컬 bytecode/실패 시험이다. 현재 labels를 실제 authority로 승격하는 단축은 없다. 실제 부착 전 같은 cluster/node/boot/helper·module·사용 중 workload와 영향 범위를 다시 확인한다. 전역 고빈도 `os_mem_copy` entry/return 및 kernel RPC 접근은 이미 완료한 V6 추가4hook과 다른 영향이므로 그 구체적 차이를 기존 승인 범위와 대조한다. 이 로컬 decoder를 추가했다는 이유로 hook/RBAC/권한/host 설정을 변경하지 않는다.

collector 적격화 뒤에도 같은 사용자GPU/LWS·원래 source/S1/raw/archive/headACK/current·독립 전체 allocation/end/fence/FD-VMA·기존 중앙 **비영** usage/release/원장/Credit·지원 다중노드가 필요하다. 이어 동일 설치P2 사용자 여정/복구→고정P3/RC다. Unknown180/source196/oldGap·보존35DB·SQL001..062/uv.lock/원본11/동결45 유지, 선택 기능·새 회계기·완료된 V6/OS 반복 없이 첫 배포판 종료 조건을 따른다.
