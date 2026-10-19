# v0.754 — 최신 ARM 설치물 수용·exact R580 ALL 입력 거절 원인

2026-10-19 KST. 제품 source `cd649fd521fd72af5aeb3abef96237e610e8040f`/1751파일/schema062 고정. [봉인 근거](../evidence/current-arm-r580-mode-diagnosis-2026-10-19.json). 이 증분은 **실제 설치 component·공개 정적 분석**이며 원래 source/S1·물리 반환·사용자 LWS·비영 정산·첫 배포판 수용이 아니다. 기존 승인 범위 안에서 실행했고 같은 범위의 재승인을 요청하지 않았다.

## 이번에 해결한 것

v749 설치물과 달라진 생산 파일은 원래 actor의 terminal 정리 인계와 root class0 요청 decoder다. 변경된 현재 source로 wheel7·의존31·ARM native ELF3·payload770의 새 offline capsule을 만들었다. 구형 파일 하나를 현장에서 덮어쓰거나 이전 capsule의 이름만 바꾸지 않았다. tools161/upstream1409·uv.lock/export·기존22prefix를 보존했다.

새 불변 prefix는 `/var/lib/gpu-platform/runtime-pilot-e93c629ff0f63a8eb922a918a988f84a`다. capsule138250240byte SHA `65845dde187e0e385992ccbdcda10d1e6b07efb1d7833a4e8d34b1e2cb2efca6`, manifest SHA `a95144f2cc53440c4b8df6e481e85bd8eab22e75f9180e958d22662cf95cb80b`다. 승인된 같은 installer Pod/deny-all 정책·hostPID/capability/RO host root·정확한 RW platform-parent 범위를 사용했다. payload770·regular45+manifest1을 설치 직후와 임시 객체 정리 뒤 원래 helper에서 다시 열어 전부 해시 검증했다. **API/worker image rollout·daemon 활성화는 아니다.**

실제 Spark/helper UID·boot·kernel7.0.0-1019-nvidia·loaded module580.178.04·module SHA는 이전 승인 대상과 같았다. 공식 새 code path에서 GSP readonly enter/return→V6 readonly enter/return→mandatory ALL status2 거절 순서를 확인했다. current36회·부모 FD집합·profiler 복원, actor 생성0·새 hook/관측 FD·source/S1·예약0이다. wrapper exit0은 거절 결과 수집 성공이지 실행 승인 성공이 아니다. ARM CPU smoke는 containerd/shim/uv version3호출 exit0·frontend의 보호FD 없음 거절2·config dump0·Python3.12.3이며 daemon을 시작하지 않았다.

임시 Pod `da3af0db-3bcd-4883-80e8-2c9e1ce473a0`와 정책 `366ed68e-cfe4-434b-b7bb-8fc7fd013a32`만 원래 UID 조건으로 삭제하고 부재를 독립 확인했다. 새 prefix/원문은 보존했다. staging directory는 root0755·빈 디렉터리·helper namespace의 mountpoint 아님을 확인하고 보존했다. 빈 underlay를 지우려고 새 cleanup Pod를 만들지 않는다. Kubernetes208명령 모두 exit0·기존22prefix/top-level metadata 불변이다.

## ALL status2: 권한 문제가 아니라 이 라이브러리의 mode 입력 한계

현재 실제 host NVML SHA와 **동일한** 공개 Ubuntu arm64 package를 서명 InRelease→Packages.xz→정확한 `libnvidia-compute-580 580.178.04-0ubuntu0.24.04.1`로 검증했다. package58,113,286byte/SHA `009267387ae7577dfac0027bd07cf5e793c86c1e07b1fd64c09a64029b5027d3`, NVML SHA `7370807084c21b4a71a8a3b8a4877547975800c1ef1a933b31b3e0ed9e01c53b`다. 공개 package는 DATA로만 추출·분석했다. 설치/postinst/target library 로드·실행·host ELF 반출·새 cluster 접근은 없다. 해시 고정된 개발 호스트 LLVM만 ARM64 해석기로 로드했다.

exported `nvmlDeviceGetRunningProcessDetailList`의 직접 호출을 따라 FDE-index로 한정한 내부 함수에서 다음 순서를 확인했다. 아래 숫자는 **공개 ELF offset**이며 runtime/kernel 주소가 아니다.

| 공개 ELF offset | 검증한 입력 처리 |
| --- | --- |
| 0x81c58 → 0x81a80 | exported wrapper가 내부 validator를 직접 호출 |
| 0x81ad0/0x81ad4 | request+4의 32-bit mode를 읽고 2와 비교 |
| 0x81ad8 → 0x81bc4 | unsigned HI, 즉 mode>2이면 오류 block으로 이동 |
| 0x81bc4 → 0x81ab4 → return | status2 설정·반환, GPU별 indirect dispatch 없음 |

disassembler 문구만 믿지 않고 ARM instruction word·signed branch target·unsigned 경계0/1/2/3/4/0x80000000/0xffffffff를 독립 대조했다. **0..2는 다음 ABI 검사로 진행할 뿐 성공으로 판정하지 않는다.** version mismatch·초기화 실패 경로도 그대로다. R580 공식 header를 포함한 작은 host ABI 프로그램으로 구조체24byte·mode offset4·version0x1000018·invalid argument2를 확인했다. 이 프로그램은 NVIDIA library를 링크·로드하지 않는다.

[exact R580 공식 header](https://github.com/NVIDIA/nvidia-settings/blob/580.178.04/src/nvml.h)에는 기존 세 mode만 설명돼 있고, 별도 [go-nvml main header snapshot](https://github.com/NVIDIA/go-nvml/blob/main/pkg/nvml/nvml.h)에는 ALL=3이 명시돼 있다. main은 가변 URL이므로 다운로드 bytes/SHA snapshot으로만 보존했고 R580 version pin으로 취급하지 않는다. header 차이만으로 판단하지 않고 **동일한 실제 library SHA의 입력 분기**를 근거로 삼았다.

따라서 이 정확한 library의 정상 초기화 경로에서 ALL3는 GPU별 처리 전에 거절된다. 이번 분석은 실제 실행의 branch trace가 아니므로 과거 status2의 유일한 동적 분기를 측정했다고 주장하지 않는다. 그러나 같은580 library에 권한 추가/구조체 교체/동일 ALL 재시험을 반복해 mode3를 지원시킬 수 있다는 가설은 배제한다. AMD 여부나 Kubernetes 권한을 원인으로 단정하지 않는다. 새 driver/OS 교체도 이번 범위에서 실행하지 않았다.

v730의610 공개 ELF 분석과 구분한다. 610의 ALL mapper가 CLASS/Subdevice를 선택한 정적 사실은 참고할 수 있지만, 현재580에서 ALL 지원·runtime table 선택·전체 물리 반환을 입증한 것은 아니다. 부분 compute/graphics/MPS 합집합이나 기존 RM diagnostic을 이름만 바꿔 release authority로 승격하지 않는다.

## 실제 시험 수와 진행 중인 전수

- Go list/build/vet/test/race5명령 exit0. 일반·race 각각 **동일한 고유664 test/subtest 통과·실패/skip0**다. 130 top-level/시험 있는8package·전체10package이며 no-test-files2package는 skipped test case가 아니다. 1328개의 서로 다른 시험이라고 합산하지 않는다.
- 공개 정적 assertion **28개 실행/통과·실패0**. 새 pytest/새 실제 GPU case0이며 일반 제품 회귀와 가산하지 않는다.
- 현재 source의 OpenAPI·CRI proto·design·diff check4명령 exit0. build10명령 exit0·candidate audit의 불변 raw321참조와 공개 audit raw34참조를 별도로 대조했다.
- 전체 Python은 **704파일22448수집 후 같은 8partition에서 실제 실행 중**이다. `2026-10-19 02:41:33.800459 UTC`의 닫힌 setup/call/teardown snapshot은 **1587통과·관측 실패/skip0·8live/0terminal**이다. **최종 전수 통과가 아니며** 이전21492/21544/관련565를 가산하지 않았다. 원래681파일 순서와 새23파일·nodeid/JUnit 대조를 유지한다.

전수는 main의 exact HEAD/clean/source1751/frozen45를 종료까지 검사한다. 따라서 이 문서는 별도 문서 작업트리에서 검증·검토·커밋하고 원래 reader가 실제 종료하기 전에는 main에 통합하지 않는다. 관측 timeout이나 오래 걸린다는 이유로 job을 중단·재시작하지 않는다. terminal 뒤 phase/report/JUnit/전체 nodeid·실패/오류/skip·source 전후를 감사한 뒤에만 최종 숫자를 기록한다.

초기 실패도 보존했다. 첫 공개 header download는 sandbox DNS 실패이며 escalation 뒤 별도 output directory에서 성공했다. candidate 감사의 package-level no-test 이벤트를 test skip으로 센 초기 오류는 test-case 집계로 보정했다. pre-effect harness 오류와 이전 preflight 실패도 raw에 남기고 성공 수에 가산하지 않았다. 원격 실제208명령에는 실패가 없다.

## 다음 개발·검증

1. **P1-O3/R2:** 같은580/같은library의 ALL3 재시험은 종료한다. 기존 CLASS/Subdevice 후보의 **새 명시적 지원 범위 계약**을 원래 module·사용자 client·context-less/공유/위임·지연/GSP·포화/MIG/개별 오류/PID 경쟁에 대조한다. 원래 source/S1/current custody·독립 allocation/end/fence/전체 FD-VMA 조건을 함께 만족하기 전에는 physical profile을 활성화하지 않는다. 기존 diagnostic 자동 승격·ALL 삭제/부분 fallback은 없다.
2. 고정 새 payload의 원래 source/S1/module 제한 실제 수집을 기존 raw/outbox/head/ACK/archive로 전달하고 철회·응답 유실·같은 원래 파일의 재시작 복구를 검증한다. 임의 새 source/key/epoch나 허위 S1로 과거 누락을 보충하지 않는다.
3. 동일 사용자 GPU/LWS→기존 중앙 **비영** usage/release·원장·Credit 및 지원 다중노드→같은 설치P2의 공식 offline/TLS/분리 DB/API·CLI·worker 여정→고정P3 운영·장애/복구/RC를 수용한다. 현재 진행 중인22448 전수의 실제 종료/감사를 잇는다.

SQL001..062/uv.lock·원본11·동결45·역사적 서명·DB35·제품 Unknown/oldGap·Credit/slot은 변경0이다. OS/driver/노드 권한 추가·선택 기능·중복 회계기0이다. API404/종료/missing·SDK Free0·통계0·이번 정적 proof를 GPU 반환/fence·중앙 해제 근거로 쓰지 않는다. 첫 팀 배포판은 미완료다.
