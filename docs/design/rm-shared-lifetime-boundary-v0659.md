# v0.659 — RM 공유 메모리 수명·root 종료 뒤 잔여 관측

기준 `35b7a4a` / schema062. 제품 source7b63306/image657은 변경하지 않았다.
새 구현은 LOCAL과 기존 승인 Spark helper의 명시적 자기 구성요소 시험이며,
실제 사용자 LWS/GPU 계산·물리 반환·중앙 비영 정산/P2 전체/RC 수용이 아니다.
[최종 검증 증거](../evidence/rm-shared-lifetime-boundary-v0659-2026-10-16.json).

## 필요한 구분과 구현

기존 root624 후보 해제는 다른 공유 자원의 마지막 참조 해제와 같지 않다.
[NVIDIA580 Memory 복제 구현](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/src/kernel/mem_mgr/mem.c)은
복제 시 메모리 descriptor/공유 구조의 참조를 늘린다. 이 사실만으로 해당 실행의 전체 GPU
반환이 입증되지는 않는다. 또한 [공식 NVML 문서](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlDeviceQueries.html#nvmlDeviceGetRunningProcessDetailList)의
ALL 조회는 지원 장치의 실행 중 context 정보이지 지연된 모든 kernel 자원 반환의 인증이 아니다.
이번 변경은 기존 ALL 조건을 부분 compute/graphics/MPS 목록으로 대체하지 않는다.

기존 `runtime_target_driver_trace.instructions`에 명시적 `all_rm_blocks=True` 모드만 추가했다.
기본 RM624/UVM의 여덟 bytecode SHA는 이전과 정확히 같다. 새 `RMOSBlockTrace`는 같은
정상 os_alloc_mem/os_free_mem·원래 cgroup ancestor/inode·owned FD/perf-link backend를 재사용한다.
크기와 관계없이 선택한 성공 output block을 private map에 보존하고 다른 thread/cgroup에서의
정확한 free 진입·복귀까지 추적한다. 용량1024·중첩/중복/ABA·누락/읽기 실패·부분 setup·
현재성/CPU 변화·재시작 재채택 거절은 유지한다. 주소는 map 밖으로 출력하지 않는다.
순수 sample은 bounded count와 비권위 false만 반환하며 root가 없어져도 남은 block을 지우지 않는다.

이는 OS 할당의 **과포함 관측**이다. 다른 allocator/기존 pool·preexisting shared object·
firmware/DMA까지 포괄한다고 주장하지 않는다. balanced0도 전체 GPU 반환이 아니고,
pending1도 GPU가 계속 할당됐다는 증거는 아니다. 일반 host heap이 모두 zero여야 한다는
새 제품 gate를 추가하지 않았다. 공식 actor/S1·source/key·physical issuer·ALL·회계 경로는 미변경이다.

## 고정된 자기 실험과 실제 결과

새 `runtime_rm_shared_probe`는 exact580/kernel/module/boot/current/cgroup을 재검사한다.
자기 root2·정상 GPU/control FD·16KiB NO_MAP 시스템 메모리 요청1·자기 root 간 duplicate1·
일시 owned trace FD30으로 한정한다. GPU VA/channel/mmap/연산/reset·외부 FD export는 없다.
새 Pod/권한/RBAC/host 파일/mount/상주 observer/제품 배포·DB SQL도 없다.
메모리와 driver metadata 효과는 있으므로 무효과 시험이라 부르지 않는다.

초기 실제 응답의 `NV_ERR_INVALID_CLIENT(0x23)`는
[정상 FD 등록 구현](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/arch/nvalloc/unix/src/escape.c)의
자기 GPU FD→control FD 등록 누락으로 좁혔다. exact REGISTER_FD4 bytes/정상 ioctl만 추가했고,
기존 metadata probe whitelist나 권한을 넓히지 않았다. 상태/응답/현재성 실패는 거절하며
응답 유실 시 등록을 재시도하지 않는다. root와 각 FD는 I/O 전에 단회 소비한다.
오류·늦은 finally가 같은 숫자의 FD를 다시 닫거나 root를 다시 free하지 않는다.

최종 같은 소스 actual은 할당·복제 후 원래 source root 종료, 마지막 root 종료, 마지막 자기
GPU/control FD close를 분리했다. hook8개의 kernel/BPF missed0·관측 오류0이며:

| 시점 | OS block 생성 | free 복귀 | pending |
| --- | ---: | ---: | ---: |
| 할당·복제 뒤 | 52 | 25 | 27 |
| source root 종료 뒤 | 59 | 49 | 10 |
| 마지막 root 종료 뒤 | 67 | 66 | 1 |
| 마지막 자기 FD close 뒤 | 69 | 68 | 1 |

root 후보는 생성1/해제1로 맞았어도 OS block은 남았다. `RMSharedProbeIncomplete`로
**명시 거절/terminal1**했고 bounded 원문을 보존했다. root·FD·trace cleanup은 완료했다.
잔여1이 GPU 자원인지 보조 metadata/cache인지 아직 판별하지 못했다. 임의 제외·free·
timeout/관측 종료/새 capture로 성공 처리하지 않았다. 실제 공유 수명을 관측했지만
전체 target/last-reference 완결이나 물리 authority를 수용한 것은 아니다.

초기 두 시도의 INVALID_CLIENT·등록 보정 뒤 root-only 완료 거절과 각 원문도 별도로 보존했다.
동일 실패 allocation/observer를 재채택하지 않고, 이전 자기 frame terminal/cleanup 뒤 새
일회용 구성요소 시험으로 구분했다. 역사적 사용자 source/Gap을 소급 증명하지 않는다.

## 최종 로컬 시험과 상태 보존

안정화 뒤 관련10파일 **686 수집/686 실행/686 통과·신규125**, 경고2·실패/오류/skip0,
collection/JUnit exact·JUnit205.135초다. source1636 전후SHA 일치·기존1630 SHA 불변이다.
최초 CFG unreachable1은 수정했고 기본 bytecode는 보존했다. 예비242/239/237/226/181과
이전 소스681 통과를 최신 소스 통과로 합산하지 않는다. 681 뒤 private 요약기의 신규 수
기대123/실제120 오기는 시험/JUnit terminal0과 구분한다.
이전18파일/935 수집 회귀는 실제 FD 등록 보정을 위해 원래 pytest를 의도적으로 중단했다.
첫 SIGINT가 시험 중 실패 경로에 소비된 뒤 같은 PID를 SIGTERM/terminal-15로 끝냈고,
부분 통과/실패를 최종 결과로 주장하지 않는다. 전체 프로젝트 수집/실행0이다.

후속 같은 설치 공식 사용자 TLS GET에서 제품4 Ready/restart0·설치 runtime15 SHA와
원래 DB/PVC/Secret non-release·node/boot/helper를 확인했다. ExecutionUnknown6·reservation
active·group ApiAbsent·Unknown180µC/Credit exposure blocked·source0/report 없음/release false를
유지했다. 보존35DB/SQL001..062/uv.lock/원본11/동결/native/서명/민감 dump·oldGap을 보존했다.

## 다음 필수 개발·시험

P1-O3/R2: 잔여 block의 정체와 target resource·shared/export/deferred/DMA 범위의 완전성을
검증해 적격 반환 출처를 정한다. 보조 cache로 추정해 제외하거나 all-host-heap-zero를
자동 release 조건으로 삼지 않는다. 같은 원래 user grant 전 capture/GPU/S1/raw/archive/
headACK/current·독립 end/fence/완전 host FD-VMA→기존 중앙 비영 usage/release·원장/Credit은 남는다.
이어 실제 다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 여정/복구→P3
장애·복구/runbook/RC·고정 source 전수다. 첫 팀 사용 배포판은 아직 미완료다.
