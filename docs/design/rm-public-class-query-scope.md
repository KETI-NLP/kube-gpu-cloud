# v0.795 — 공개 RM 클래스 조회 범위와 같은 메모리의 실제 대조

기준 `949364e`/v0.794/schema062. [봉인 검증](../evidence/rm-public-class-query-scope-2026-10-20.json). P1-O3/R2-A의 exact580 inventory 적격화에서 범용 내부 함수와 공개 ioctl을 구분했다. 진단을 physical로 올리거나 기존 ALL gate를 제거하지 않았다.

## 공개 ABI와 구현

NVIDIA580의 [범용 구현](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/src/kernel/gpu/gpu_rmapi.c)에는 Device/Subdevice 내부 클래스 분기가 있지만, 공개 [GET_PIDS handler](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/src/kernel/gpu/subdevice/subdevice_ctrl_gpu_kernel.c)는 CLASS/Subdevice와 MPS 외의 ID를 ChannelDescendant로 해석한다. 따라서 Device0x80을 넣는 것만으로 범용 Device 목록을 얻는다는 가설은 성립하지 않는다. [ABI header](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/common/sdk/nvidia/inc/ctrl/ctrl2080/ctrl2080gpu.h)의 context/partition 범위도 유지한다. 내부/kernel client 제외만으로 NVML ALL보다 열등하다고 단정하지 않는다.

실험용 Device 선택지는 출하 코드에서 제거했다. 기존 `pids()`/v1 profile/query_class2080·응답 모양·고정 whitelist는 그대로이며 새 profile/API/자동 fallback은 없다. `_Session.get`의 GET_PIDS 입력이 **CLASS0/Subdevice2080/count950/초기 PID 배열0**인지 current/원래 ioctl 전에 확인하도록 보완했다. 잘못된 클래스·부분 capacity·잔존 row를 드라이버에 보내지 않는다. 원래 current 전후·echo/포화/중복/자기 PID·birth 경쟁·명시 Root cleanup·원래 source/S1·중앙 usage/release/원장/Credit은 유지한다.

공개 vendor archive `f30d4c20`/23,326,723byte와 세 파일을 기존 사본·tar member bytes로 대조했다. 다운로드/드라이버 교체·새 host hook은 없으며 원본 공개 자료는 보존했다.

## 동일 Spark·단일 실제 실행의 범위

현재 cluster/subject·Spark/helper UID/boot/restart·허용 exec·580.178.04의 compiled module SHA/build-id/srcversion·현재 단일 GPU UUID/minor를 먼저 확인했다. `/proc`의 Model은 `Unknown`이며 마케팅 이름 GB10과 다르다. 이것을 driver 고장/다른 GPU 권위나 제품 지원 범위 확대 근거로 쓰지 않았다. 읽은 같은 UUID/minor/Model을 실행 전후 고정했다.

기존 승인 helper에서 자기 parent query session과 **UID/GID65532·capability5종0·NoNewPrivs1**인 자기 자식만 사용했다. 부모는 자식의 GPU 작업 전부터 원래 pidfd와 같은 birth를 보유한다. 자식은 자기 Root/Device와 한 번의 **16KiB noncontiguous cached NO_MAP sysmem**을 생성하고, 같은 Root/메모리를 유지한 상태에서 Subdevice를 추가한다. CUDA kernel/VA/channel/mmap·export/SCM·새 cgroup/mount/hook·서비스/설치 변경은 없다. 임시 metadata 생성과 메모리 할당의 내부 효과까지 없다고 주장하지 않는다.

| 같은 자식의 단계 | 원래 Subdevice2080 조회에 자기 PID가 있음(각2회) |
| --- | --- |
| GPU metadata 생성 전 | false, false |
| Device와 자기16KiB 존재, Subdevice 없음 | false, false |
| 같은 메모리 유지·Subdevice 추가 | true, true |
| 자기 Root/FD 정리 후, 자식은 같은 PID/birth로 생존 | false, false |

이는 **이 자기 NO_MAP sysmem/클래스 조합**에 대한 실제 양성/음성이다. 전체 CUDA device memory·GPU mapping·작업 완료/지연/위임의 포괄성이나 physical 반환/fence·회계 권위는 아니다. 목록 부재를 전체 RM client 부재로 재명명하지 않는다. 반대로 이 결과를 unrelated global heap0이나 모든 OS 메모리 해제를 요구하는 새 조건으로 추가하지도 않는다. 기존 전체 FD/VMA·독립 allocation/end/fence·현재 권한과 결합한 지원 범위의 적격화가 여전히 필요하다.

자기 자식 Root Free 단회/FD집합 복원·명시 종료·원래 pidfd exit0 및 부모 Root/FD집합 복원을 확인했다. 다른 PID/birth/memory 목록·kernel pointer를 출력/저장하지 않았다. 원래 도구/프로세스 timeout kill/재시작은 없으며 제품 source/S1·관측 Raw/ACK/fact·예약/Unknown/Credit/slot/정산은 변경하지 않았다.

## 실패와 최종 검증

첫 실제 시도는 `/proc Model`을 마케팅 이름으로 추정한 비교에서 GPU Root/자식 생성 전에 exit1이었다. 두 번째 실험용 class 선택 시도도 exit1/ValueError·부모 FD 복원·자기 자식 exit1을 보존했다. **두 번째의 정확한 실패 단계/자식 terminal 본문은 수집하지 못했으므로 성공/자원0/물리 반환으로 해석하지 않는다.** 공개 dispatch를 확인한 뒤 별도 명시 실험으로 수행한 `class-scope` exit0만 위 단일 실행의 증거다. 서로 다른 실행을 한 원래 이력으로 합치거나 불확실 요청을 재전송하지 않았다.

실험용 source의 초기 **321통과는 최종에 가산0**이다. 해당 reader/실제 도구가 종료한 뒤 Device 선택지를 제거하고 최종 source1917에서 **관련7파일309수집/실행/통과·신규23·경고2·실패/오류/skip0**, 정적5exit0을 확인했다. 실제 literal collection/JUnit을 대조했다. 신규 시험은 고정 요청, 지원하지 않는 클래스/종류·부분/포화 capacity·더러운 배열의 IO 전 거절, 원래 current bracket, 잘못된 응답/유실 비재시도와 Device 옵션 부재를 검사한다. **이번 전체 수집/실행0**이다.

offline agent wheel340 source bytes·build1/import1 exit0이며 host에 설치하지 않았다. 첫 build는 sandbox의 기존 uv cache lock 생성 거절(exit2)로 build 전 종료했다. 같은 기존 offline cache 접근으로 검증했고 lock/의존성을 바꾸지 않았다. 사적 wheel 생성기의 문자열 선택 SyntaxError와 patch 형식 거절도 제품/시험 소스·최종 reader 변경 없이 보정했다.

Spark 기존 payload770/regular46 전체 SHA·22prefix/parent sibling pin과 제품6 Pod UID/image/Ready/restart는 이전 기준과 같다. 제품 image718/rollout0·최신 전체 설치 수용이 아니다. 사적 root `/tmp/gp795-device.a5D58dnH` 원문239·audit `09e7fb93`/result `c873497c`·이전103/218·SQL001..062/uv.lock/원본11/동결45 보존·자기 시험/PG/전송 live0·DB35 I/O0이다. 검토/커밋/main clean은 같은 root의 후속 review/postcommit을 따른다.

## 다음 필수 개발·시험

**P1-O3/R2-A:** Device0x80/같은 ALL·OS·준비 검사를 반복하지 않는다. 확인한 클래스 한계를 포함한 exact580 지원 범위의 composite inventory·전체 FD/VMA/위임·실제 CUDA 메모리/지연 완료와 독립 allocation/end/fence·원래 source/S1를 적격화한다. 원래 whole factory Create·anchor·Start/exit·재시작/live 제품 관측 source/S1 → 같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전체 회귀가 남는다. 기존 Unknown을 새 source/project나 timeout으로 해제/우회하지 않는다. **첫 배포판 미완료**다.
