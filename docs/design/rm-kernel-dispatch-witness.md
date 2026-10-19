# v0.757 — 사용자 버퍼가 아닌 실제 커널 RM 완료 헤더

2026-10-19 KST·schema062·기준 `b14a231`·source1755. [봉인 검증](../evidence/rm-kernel-dispatch-witness-2026-10-19.json). **P1-O3/R2의 독립 성공 allocation 출처를 위한 구현과 실제 제한 수용**이다. 원래 사용자 source/S1·client 세대·연속 inventory·전체 end/fence·LWS/중앙 정산 수용은 아니다.

## 제외된 과거 경로를 재사용하지 않는 새 지점

[v737](gsp-allocation-origin.md)의 제외 판단은 유지한다. `nvidia_unlocked_ioctl`의 반환 뒤 mutable 사용자 버퍼를 다시 읽어도 독립 커널 결과가 되지 않는다. core `rm_ioctl`/`nvidia_ioctl`와 user-copy helper의 notrace 조건을 우회하거나 추가 권한/OS를 요청하지 않는다. v756의 공개 wrapper eligibility는 이 제외를 취소한 것이 아니다.

동일 서명 공개 ARM64 module SHA `b6ec4003f5cebfde5d45c21d94c0929a98bca89a28dd4ca326de32447da47719`의 trace 가능한 **OS wrapper 본문**에서 `+1488`의 `rm_ioctl` 직접 CALL/RELA와 바로 다음 `+1492`를 확인했다. 함수2080byte/SHA `477c9c6441a7cf9136fc9934d695a7b6c9bbcdd8fd92a606ec87d6f5648ec2a5`·명령8개를 고정한다. `+1492`에서는 kernel `arg_copy=x20`, unwrapped command=w21, kernel arg_size=w23, dispatch NV_STATUS=w0이다. 아직 user-copy/free가 실행되기 전이므로 사용자 메모리의 사후 변조와 분리된다. 공개 `nv.c`/`escape.c`/NVOS 선언과 exact compiler 인수 배치를 함께 사용하며 다른 build에 일반화하지 않는다.

Linux의 [symbol+offset probe 계약](https://www.kernel.org/doc/html/latest/trace/kprobetrace.html)을 참고했지만 문서만으로 현재 kernel 수용을 추정하지 않았다. 같은 실제 Spark에서 두 offset의 **비활성 perf 등록만** 먼저 확인·자기FD2개 복원/current8·22명령exit0이다. 이때 BPF/실행/메모리 수집/GPU 호출0이다. 이후 아래 실제 한 지점만 활성화했다. 보호 설정·notrace·상주 observer·RBAC는 바꾸지 않았다.

## 구현·읽기 상한·원래 자원 정리

[새 내부 모듈](../../packages/agent/src/gpu_platform_agent/rm_dispatch_completion.py)은 기존 `_CopyProgram`, `_OriginTrace`의 owned FD/current/CPU/단회 arm/역순 정리와 고정328byte map을 재사용한다. 공통 `_UVMTrace`에는 내부 `probe_offset(kind)`의 기본0과 실제 perf/link offset 일치 검사만 추가했다. 기존 profile은 계속0이며 기본 bytecode/기존 source·권한·실행 gate·회계 경로는 바꾸지 않았다. 외부 JSON/CLI의 임의 offset·symbol·bytecode 입력은 없다.

새 collector는 `nvidia_unlocked_ioctl+1492`의 **entry hook1개**, 관측FD5개·native controlFD1개·단회 arm RUN이다. 원래 subtree의 helper123/epoch/hash/current를 전후 대조하고 같은 최초 witness의 CAS0→1→2만 허용한다. 다른 command는 read0, 선택 ALLOC/FREE의 알 수 없는 구조 크기는 sticky GAP다. 완성 witness는 동결·재arm/reset/이전 map 재사용0이다. 따라서 이 한 건은 연속 allocation 목록이나 재사용 generation 증거가 아니다.

커널 `NVOS21`32byte에서 first16 + size/status8(오프셋24), `NVOS64`48byte에서는 first16 + size/flags/status12(오프셋32), `NVOS00`16byte는16만 읽는다. embedded pointer16/24·rights·alignment padding·params 배열·사용자 메모리는 읽지 않는다. canonical scalar32byte와 실제 worker/command/크기·원래 status만 남긴다. native dispatch0과 parameter status0을 별개로 보존하고 둘 다0인 정규 root 생성 형태에서만 성공 root handle을 구별한다. **성공한 커널 호출 관측**과 source 인증/세대/전체 반환은 다르며 해당 권위 boolean은 불변 false다.

## 실제 Spark 결과

같은 승인 cluster/node/helper UID·boot·kernel7.0.0-1019-nvidia/loaded580.178.04·module SHA·현재 권한/cgroup·설치 manifest를 전후 확인했다. 바뀐 UVM/현재 Origin/새 collector3모듈을 분리된 메모리 namespace에서 실행하고 정확 부모 import만 재결속했다. 설치 dependencies는 원래 manifest SHA와 대조했다. 설치 whole payload/제품 API·worker·host 파일·권한·OS·driver·DB는 변경하지 않았다.

원래 own-session의 **자기 임시 root 하나만** 정상 native 생성했다. 실제 커널 헤더의 dispatch/parameter status가 모두0이고 반환 root/worker가 같은 자기 native 호출과 일치했다. 선택 kernel 읽기24byte·canonical 보존32byte·포인터/params/user-memory 읽기0·실제 map read1·current23·link ID/tag 불변/miss0·관측FD최대5/nativeFD1·profiler/FD집합 복원이다. collector 정리 뒤 자기 root를 한 번 Free0·controlFD close·actual exit0/stderr0/cleanup 오류0·Kubernetes22명령exit0이다. application GPU VA·메모리·channel·학습/추론 프로그램은 실행하지 않았으며 자기 metadata 내부 효과는 있었다. 수동 label/자기 helper cgroup을 원래 사용자 source/S1로 바꾸지 않는다.

## 시험·감사·보존

최종 **관련12파일845수집/실행/통과·신규101 포함·실패/오류/skip0·기존 warning2**, source1755의 **전체706파일22638수집만·새 전수 실행0**이다. 32/48/16 ABI·오류 status 분리·pointer/padding 미수집·경쟁/CAS·scope drift·미완성/동결/재시작·철회·word 변조/경계·부분 설치10·실제 thread/fork의 부모 FD 비채택과 같은 offset/link/current/정리를 시험했다. 신규101은 합성 kernel/CPU 모델과 실제 로컬 thread/fork이며 실제 kernel 시험과 구분한다. 초기81 단위 통과는845에 더하지 않는다.

NVIDIA 원문 NVOS 선언3개를 수정 없이 host C로 컴파일해 크기/offset **static assertion15**·합성 canonical3record와 Python을 대조했다. compile/run0·Wall/Wextra/Werror/assert/ASan/UBSan 유지다. 이는 host-layout oracle이며 ARM/GPU/pytest 통과에 합산하지 않는다. 최초 Python import의 main 경로1오류와 local runner의 문법 오류·GDB의 잘못된 아키텍처 해석은 보존·수용 근거에서 제외했다. LLVM/정확 instruction words·RELA와 실제 관찰을 사용했다. 정적/수집7명령+관련2명령 모두exit0이며 audit `2809f9f3e0d215e195f8bb3f79cea0d7b033dbf64fc2e7acf72d8b10182c8a8c`/결과 `110359d937e103d18dd560caa9e23e117ff4a51df66d59ae236b3582d07ed750`·raw96참조다.

기존 source1753 중3파일 보정·1750불변·생산/TEST 신규각1이며 SQL001..062/uv.lock/원본11/동결45·역사 서명을 보존했다. DB35·제품 source/Unknown/oldGap·예약/Credit/호출 slot·중앙 usage/release/원장 변경0이다. 기준cd649fd/1751의22448 전수는 같은 session46489/8partition이다. 03:41:16UTC19536 닫힌통과·관측실패/skip0·2live/6terminal로 확인했고 최종 통과/새1755 통과로 가산하지 않는다. 원래 reader 종료/감사 전 main 고정 경계를 지켜 별도 branch로 검토·커밋한다.

## 다음 개발·수용

다음 **P1-O3/R2**는 이 성공 출처를 **여러 root/client/object의 완전한 bounded native 이력과 재사용 세대**로 확장하고 원래 source/S1/current·GSP allocation/Free/queue custody·기존 내구 raw/headACK/archive에 결속하는 것이다. 다른 allocation 명령·XFER/legacy/root 정규화·실패/동시 호출·공유/위임·close/deferred·유실/상한/owner 상실/재시작을 누락한 상태로 완전 inventory/authority를 발행하지 않는다. 아직 원래 실행/ALL gate에 연결하지 않았고 새 회계기/journal/DB·부분fallback은 없다.

독립 전체 allocation/end/fence/FD-VMA·exact580 명시적 적격 범위→같은 사용자GPU/LWS·중앙 **비영** 정산/지원 다중노드→동일 설치P2→고정P3/RC·최종 고정소스 전체 회귀라는 종료 범위를 유지한다. 같은580 ALL3/완료 OS·설치/자기 단일 root 반복·새 admin config·Unknown/source/oldGap 우회·선택 기능0이며 첫 배포판은 미완료다.
