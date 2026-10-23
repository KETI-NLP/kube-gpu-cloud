# 자기 RM sysmem의 CPU VMA 생성·소유 정리

2026-10-23 KST · 기준 `e5c5ff6` · v0.829 후속 · schema064.
[검증](../evidence/owned-rm-user-mapping-2026-10-23.json) · [현재 상태](status.md).

## 후속 현재: clone 수명 로컬 제공자와 원래 실행창 사전조건

[현재 계약·실제/로컬 경계·다음 개발/시험](owned-vma-clone-lifetime.md)과
[검증](../evidence/owned-vma-clone-lifetime-2026-10-23.json)을 함께 본다.
같은 자기 Mapping에 단회 clone 시도를 결속하고 probe의 명시 clone=True로 부모 정리 뒤
원래 자식 생존/exit86·소유 pidfd/IPC 정리를 검증할 수 있게 했다. 기본 단일 VMA는 유지한다.
최종 관련270통과는 TEST mapping/실제 로컬 fork·IPC이며 **새 코드 미설치·실제 GPU clone0**이다.
원래 binding의 API 부재/reader 만료를 native 종료나 source-S1 복구 권위로 바꾸지 않는다.
아래 실제71baa2e 단일 VMA 성공은 유지하되 이번 clone 코드/원래 사용자 수용으로 relabel하지 않는다.

## 후속 이력: 보정 설치본의 실제 VMA/소유 정리 성공

[실제 수용·증거 경계·다음 개발/시험](owned-rm-map-direct-actual.md)과
[검증](../evidence/owned-rm-map-direct-actual-2026-10-23.json)을 우선한다.
정확 응답03008000 보정71baa2e를 공식 ARM890 새 prefix514251c6에 설치해 단회 실제
EINVAL→READ-only mmap→VMA close/원래 token Unmap/root Free/FD 정리·원래 FD3복귀를 수용했다.
기존28설치/parent·제품5개와 현재성은 보존했다. 아래231시험의 제품/TEST SHA가 설치본과 같다.
단독 helper의 syscall 결과이며 원래 post-arm source/S1/Raw COMMIT/callback/clone·물리 반환/
정산 수용은 아니다. 다음은 같은 원래 사용자/source/epoch/holder의 관측/원문 연결이다.
아래 미설치 서술은 보정 직후 checkpoint의 이력이며 최신 실제 설치로 relabel하지 않는다.

## 후속 이력: sysmem DIRECT 응답의 정확값 보정

[보정 검증](../evidence/owned-rm-map-direct-response-2026-10-23.json).
실제 a6c32b5 진단1회의 status0/flags03008000·불일치 flags만을 확인했다.
[nvos.h](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/common/sdk/nvidia/inc/nvos.h)는
MAPPING16:15/DIRECT1을 정의하고, [mapping_cpu.c](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/src/kernel/rmapi/mapping_cpu.c)의
memMap_IMPL sysmem 성공 분기는 DIRECT를 설정한다. escape.c의 cache DEFAULT 초기화만 보고
최종 응답도 cache-only로 기대한 것이 결함이었다. 기존 실제 실패 값은 덮어쓰지 않는다.

입력 flags0은 유지하고 응답은 **CACHE_DEFAULT | (1<<15) = 03008000**과 정확히 같아야 한다.
임의 mask·reflected/cache-only/다른 caching·unknown bit 허용은 없다. 원래 반환 flags를 Unmap에
그대로 결속하며 address/handle을 출력하지 않는다. 최종 관련4전체파일231수집/231실행/231통과
(신규32/기존199)·693phase·JUnit1.085초·원래 exit0·정적검사 통과다.32개 각 bit 변경 모두 거절·
소유 정리·재시도/report 차단을 시험했다. 실제 진단 공급/정리는 완료했지만 **보정은 아직 미설치**다.
다음은 정확한 공급·실제 VMA/소유 정리→원래 post-arm/source/S1/Raw·별도 clone/open 연결이며
단독 helper가 물리 반환/정산 권위가 되는 것은 아니다. 아래 cache-only/미확정 서술은 이전 이력이다.

## 후속 이력: 실제 ARM 공급·Map 응답 거절·진단 보강

[후속 계약·실제 결과·다음 개발/시험](owned-rm-map-install-readback.md)과
[검증](../evidence/owned-rm-map-install-readback-2026-10-23.json)을 우선한다.
9fd8b72 ARM890은 실제 비활성 설치됐으며 단회 probe는 Map 응답 검증에서 거절했다.
FD3복귀·현재성/제품5개/기존26설치 보존을 확인했지만 positive mmap/원래 S1/정산은 미수용이다.
공개 status/flags·고정 불일치 필드명만 남기는 로컬 진단의 최종 관련199통과(신규8)이며
수용 조건·단회/정리 경계는 유지했다. 진단 변경은 미설치이고 실제 불일치 값/원인은 미확정이다.
아래734 및 미설치 서술은 직전 로컬 구현 시점의 이력이며 후속 실제 결과로 대체하지 않는다.

## 직전9fd8b72 로컬 구현의 완료 범위와 경계

기존 `_Session`·고정16KiB NO_MAP sysmem 할당·FD 등록·공개 GET·정확한 ARM driver profile을
재사용하는 `runtime_rm_user_mapping.OwnRMUserMapping`과
`runtime_rm_vma_probe.probe`를 구현했다. 기본 NO_MAP 시험과 기존 source/capture/S1·wire·
API·중앙 usage/release·원장·Credit·SQL은 변경하지 않았다. 새 회계기나 실행/반환 권위가 아니다.

이번 결과는 **로컬 코드/합성 ioctl·VMA 포트 시험**이다. 새 두 모듈의 wheel/capsule 설치·
실제 cluster/driver/BPF/perf/hook·mmap·GPU 호출0, 실제 새 source/S1/Raw COMMIT·TLS/mTLS·
정산 수용0이다. 같은 회귀의 원래 로컬 S1/서명·API TestClient/archive/ACK는 실제 GPU/클러스터
수용으로 세지 않는다. 기존 실제 배포는 [직전 공급 기록](vma-central-runtime-rollout.md)의
CPU888 image9443c83b이며, 이 새 코드는 아직 그 image나 ARM888 설치에 없다.

## 공개 ABI와 고정 동작

NVIDIA580.178.04의 [nvos.h](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/common/sdk/nvidia/inc/nvos.h),
[Unix wrapper](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/arch/nvalloc/unix/include/nv-unix-nvos-params-wrappers.h),
[escape 번호](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/arch/nvalloc/unix/include/nv_escape.h)와
[실제 dispatch](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/arch/nvalloc/unix/src/escape.c)를 대조했다.
NVOS33은48byte, Unix FD wrapper는56byte이며 Linux ioctl은 **0x4E**다.
NVOS34는32byte/ioctl **0x4F**다. RM 함수 코드0x21/0x22를 Linux ioctl로 보내지 않는다.
64bit pointer/int32·필드 offset을 확인하며 다른 ABI/driver에 fallback하지 않는다.

운영자 전용 probe는 기존 host PID namespace/root·boot·정확한 kernel/module SHA/build/loaded
profile과 현재 권한 callback을 재사용한다. 객체는 같은 PID/native TID에 결속한다.
입력은 GPU UUID와 현재성 callback뿐이다. caller FD·주소·handle·길이·flags·bytecode를 받지 않는다.
새 control/GPU FD만 열고 원래 등록 관계를 설정한 뒤 자기 root/device/subdevice를 만든다.
단일 GPU0·같은 UUID·지원 mode를 GET으로 확인하고 원래 helper로 자기 sysmem16KiB를 할당한다.
GPU VA/channel/engine·CUDA 연산·reset/설정 setter는 없다.

1. sysmem 매핑용 **새 `/dev/nvidiactl` FD**를 별도로 열어 metadata/CLOEXEC를 결속한다.
2. 문맥 없는 그 FD에 고정 READ-only/SHARED/offset0 mmap을 한 번 시도한다.
   [vendor helper](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/kernel-open/nvidia/nv-mmap.c)의
   알려진 `EINVAL` 거절만 다음 단계로 진행한다. 예상 밖 성공은 반환된 자기 mapping을 보유해
   정리하고 중단한다. 다른 오류/응답 유실은 재시도하지 않는다.
3. 같은 새 FD에 NVOS33 wrapper로 자기 root/device/memory0x1003·offset0/16KiB의
   정식 RM 문맥을 한 번 설정한다. 커널의 DEFAULT caching bit 변경만 허용하고
   나머지 readback·status·FD가 달라지면 중단한다.
4. 검증된 문맥에 READ-only/SHARED/offset0 mmap을 한 번 수행한다.
   데이터 접근·read/write/flush·고정 주소·arbitrary offset·BAR mapping은 없다.

2와4는 사전조건이 다른 고정 negative/positive 동작이지, 불명확한 실패를 반복하는 루프가 아니다.
RM이 돌려준 opaque 주소 token은 private 메모리에만 남기고 userspace mmap 주소로 취급하거나
역참조하지 않는다. report/repr에는 주소·FD/Root handle·메모리 원문을 내보내지 않는다.

## 소유 정리와 실패/경쟁

원래 open과 검증된 root/문맥·mmap 반환 객체를 다음 현재성 검사보다 먼저 보유한다.
정상 순서는 **자기 mmap close → 원래 RM token의 Unmap → 문맥 FD close → 원래 root Free →
자기 GPU/control FD close**다. 현재 권한 상실도 이미 소유한 자원의 정리를 막지 않는다.
다른 PID/TID는 그 객체로 생성/정리/보고하지 못한다.

close는 먼저 소비 상태를 게시하고 각 effect 전에 해당 소유 항목을 소비한다.
응답 유실·중간 정리 실패에도 나머지 소유 정리를 수행하지만 같은 effect를 다시 실행하지 않는다.
FD identity 변경은 그 FD를 닫거나 그 FD로 RM 명령을 보내지 않는다.
검증된 원래 Unmap intent와 다른 cleanup body는 사용하지 않고 원래 root만 정리한다.
재진입 close 뒤 fresh 검사에서 새 FD 생성이 진행되지 않도록 보강했다.
닫힌/부분 객체나 report로 새 시도를 재구성하지 않는다. 프로세스 재시작 시 원래 자원을
탐색/채택하는 API도 없다. 외부 원래 journal/Raw/Gap의 재시작 계약은 그대로 유지한다.

성공 report는 자기 시스템 호출/정리 결과일 뿐이다. Linux close/프로세스 exit·Root Free·
컴포넌트 balance를 물리 반환/전체 alias 종료/fence/정산으로 올리지 않는다.
정리 실패·부분 생성/응답 유실은 성공 report가 될 수 없다. 단일 자기 VMA에 대한 syscall 결과는
커널 callback의 실제 관측이나 모든 외부 clone/위임 수명의 증명도 아니다.

공개 [mmap/VM ops 구현](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/kernel-open/nvidia/nv-mmap.c)은
초기 sysmem mmap에서 usage count를 올리며, `nvidia_vma_open`은 복제 등 별도 수명 callback이다.
이 probe에 fork/clone 동작은 넣지 않았다. 초기 성공 mmap만으로 open callback까지 수용했다고
표시하지 않으며 실제 원래 open/clone/외부 alias 검증은 별도로 남아 있다.

## 실제 실행한 로컬 시험

고정 source4095의 **18개 전체 TEST 파일 734수집/734실행/734통과**다.
신규70/기존664·2202phase·JUnit856.233초·실패/오류/skip0·경고2·원래 pytest/driver exit0다.
두 신규 파일의 합성 syscall 포트는 ABI/정확한 wrapper/flags·단회 known-negative→positive,
unknown copyout·변경 응답·mmap/Unmap/Free/FD-close 실패·권한 상실·재진입·foreign PID/TID·
FD/cleanup intent 교체·재시도/닫힌 시도 채택 거절을 검사한다.

나머지16파일은 기존 client/NO_MAP·DMA-BUF 기본 경계, VMA ABI/프로그램/decoder/capture·
로컬 S1 COMMIT/Gap·keyless ACK 재전송·원래 사용자 뷰·API/archive/비영 hold 보존을 회귀했다.
이것이 새 probe와 실제 source 전체를 end-to-end로 연결한 증거는 아니다.
새 `/tmp` PostgreSQL fixture만 사용했고 fixture 디렉터리 정리를 확인했다.
보존35DB/실제 DB/Unknown/Credit/slot·RBAC/host/driver 쓰기0이다.
전체 프로젝트 수집/실행0·후보54/66/70·직전537 합산0이다.

Ruff4파일·format4파일·mypy2모듈·diff 검증이 통과했다. 초기 fileno 타입 진단1개는
cast/검사 완화 대신 원래 FD identity를 재확인하는 accessor로 보정한 뒤 최종 시험했다.
소스4095·도구161·기존 SQL001..064/uv.lock·원본11/동결45·옛 signed Raw/Gap을 보존했다.
감사 `/tmp/gp-rm-map.26tZYMda/audit-result.json` SHA
`8114c36d11da1273f23de2bc7f0403ade1b1ff6f173a284eb11d70b2f0441de9`가59참조를 결속한다.

## 다음 필수 구현·실제 시험

P1-O3/R2의 다음은 **이 새 두 모듈을 포함한 고정 ARM 산출물의 공식 offline 설치**와
원래 observer가 arm된 뒤 원래 알려진 작업자의 새 file birth·이 고정 negative/positive mmap·
release callback을 실제 검증하는 것이다. 전체 frontend 입력 manifest가 바뀌므로 옛 native/payload를
새 산출물로 relabel하지 않는다. 현재 환경·helper/UID/boot·권한과 자기16KiB CPU 매핑/정리 영향을
기존 승인에 대조한다. 새 권한/노드 설정/서비스/driver·GPU compute는 필요하지 않다.
중앙35frame/mode는 이미 수용됐으므로 CPU image 재공급을 자동으로 반복하지 않는다.

이어 **원래 사용자/holder·source/epoch·같은 native seal/Raw COMMIT·archive/head/ACK·
응답 유실/재전송/current**, 실제 own clone/open/외부 alias 수명을 결속한다.
helper component를 실제 사용자 LWS나 source 권위로 대체하지 않는다.
만료 reader token은 현재 정식 generation 절차로만 처리하며 source365 자격/원문 반출·
새 source에 의한 과거 Gap 소급 증명·기존 열린 FD 채택·Unknown 우회를 하지 않는다.

이후 독립 allocation/backing·GSP completion/end/fence·승인된 위험 분리 → 같은 실제 LWS/GPU
비영 중앙 정산/지원 다중노드 → P2 동일 설치 사용자 여정 → P3 공동 복구/동시·in-flight·
최종 전수/runbook/RC다. **첫 배포판은 미완료**다.
