# v0.449 — 원래 GPU FD가 닫힌 뒤 남는 VMA 검사

기준 `0f069271695daf0d15c0e7120488f7ab0b2226fb`/개발449/schema062.
[검증 원문 인덱스](../evidence/runtime-gpu-mappings-v0449-2026-10-08.json).
이는 P1-O3의 필수 검사 보완과 실제 드라이버 capability 확인이다. 첫 배포판·물리 반환·중앙 정산 완료가 아니다.

## 계약과 기존 경로 연결

GPU device FD를 닫아도 file-backed memory mapping은 남을 수 있다.
기존 admission과 Close/retired end의 전역 FD 검사에 같은 bounded VMA 검사를 추가했다.
새 원장·회계기·source key·DB 상태·회수 timeout·호스트 변경 provider는 만들지 않았다.
현재 owner/source 권한·같은 root/member kernel/claim·원래 pidfd/cgroup·중앙 CAS/멱등/불변 이력 경로는 유지한다.

`runtime_gpu_mappings.device_mappings`는 caller가 원래 PID1 namespace에서 열거한 각 TGID/TID만 받는다.
Linux의 `/proc/TID/map_files`를 검사한다. `task/TID/map_files`는 지원 경로가 아니다.
caller는 `/proc/TGID/task/TID/stat`의 birth와 cgroup을 I/O 전후 대조하여 같은 TGID의 task와 연결한다.
process leader만 검사하지 않는다. Linux는 nonleader TID를 `/proc` readdir에 표시하지 않아도 직접 lookup을 지원한다.
이 구분은 실제 Linux 코드의 [TGID lookup/table](https://raw.githubusercontent.com/torvalds/linux/v6.8/fs/proc/base.c)과 로컬 nonleader 시험으로 확인했다.

각 map_files 주소 쌍의 실제 kernel-held mapped file을 `stat`하여 character device `st_rdev`를 검사한다.
표시 파일 이름, `/dev/nvidia` 문자열 또는 `maps`의 filesystem device 숫자로 GPU 장치를 판정하지 않는다.
별칭·unlink된 device inode도 같은 판정이다. 메모리 내용·args·environ·FD 내용은 읽지 않는다.
주소 쌍/정수/범위는 닫힌 입력이며 한 전체 sweep에 최대1,048,576개다. 중복·잘못된 entry·변경된 목록은 실패한다.
PermissionError/ENOENT/경쟁/초과는 고정 오류이며 기존 task-exit branch로 흘려보내 빈 결과로 바꾸지 않는다.
정상 재시도는 새로운 현재 관측일 뿐, timeout 해제·원래 claim 교체·재시작 adoption이 아니다.
필요 권한은 ptrace 접근 및 초기 user namespace의 SYS_ADMIN 등이다. [Linux map_files 규칙](https://man7.org/linux/man-pages/man5/proc_pid_map_files.5.html).
사용자가 승인한 기존 SYS_PTRACE/SYS_ADMIN·hostPID·RO root 범위이며 NET_ADMIN/NET_RAW나 privileged 확대는 없다.

admission은 원래 creator/daemon·같은 live member·원래 held infrastructure의 기존 정확한 장치 분류를 재사용한다.
end는 member/anchor의 protected VMA를 허용하지 않는다. 외부 명시 인프라도 같은 live typed custody/rdev만 허용한다.
end digest에 분류한 protected VMA metadata를 포함하되 기존 census 결과의 세 필드와 signed journal/outbox/head/ACK 형식은 바꾸지 않는다.
unknown process·같은 이름/root UID·추가 minor·자식 프로세스 wildcard는 만들지 않는다.

## 물리 반환과의 구분

file-backed VMA 부재는 anonymous allocation·DMA·driver 미회수·context-less VMM 자원 부재가 아니다.
기존 kernel fence/Close와 이 census만으로 `physical_release` 원문을 발행하지 않는다.
NVML Compute/Graphics/MPS 목록만 합쳐서 모든 할당을 열거했다고 표시하지 않는다.
NVIDIA의 현재 [nvidia-smi 설명](https://docs.nvidia.com/deploy/nvidia-smi/index.html)은 context-less 사용을 포함하는 Other도 구분한다.
현재 [공식 NVML 헤더](https://raw.githubusercontent.com/NVIDIA/go-nvml/main/pkg/nvml/nvml.h)의 ALL mode(3)는 compute/graphics/MPS/other를 포함한다.
이는 인터페이스 의미와 선택 근거이며, 헤더의 존재만으로 현재 GPU 지원이나 allocation 반환을 증명하지 않는다.

## 실제 같은 pilot에서 확인한 것

현재 cluster/system namespace/node/helper UID·boot와 pods/exec 권한을 전후 확인했다.
workstation1/TITAN RTX/Linux6.8·driver610.43.02에서 final source mapping reader를 실행했다.
최종2,308 tasks·82,844 file-backed mapping entry를 검사했고 incomplete/열거 exit race0·protected mapping metadata0이다.
thread의 공유 mapping 중복을 포함한 검사 수이며 GPU 할당82,844개 또는 전체 driver allocation 부재가 아니다.
처음 잘못된 task path의2,306 incomplete와 교정 후82,816 검사는 각각 보존하고 최종 수와 합산하지 않는다.

같은 원래 host의 root-owned nonwritable NVML ELF를 held FD/full SHA/size/inode 전후 대조하여 읽기 API만 호출했다.
최종 ALL 조회는4 process를 반환했다. 기존 DCGM/plugin/persist3과 조회자 자신의 원래 PID다.
조회자는 현재 실행의 PID/birth/cgroup으로 명시했고 shutdown 뒤 보호 FD0을 확인했다. 발견한 네 번째 PID를 임의 whitelist하지 않는다.
process별 보고 memory0은 전체 GPU 메모리/driver 자원0 또는 반환 권위가 아니다.
현재 이 TITAN 드라이버에서 ALL 조회가 동작한다는 실제 근거이며 H200을 요구하지 않는다.
다른 모델/driver/노드까지 수용한 결과는 아니다. 중앙 source 등록/원래 allocation authority는 이번 probe에서 검증하지 않았다.

Rancher exec URI 길이414가 발생한 한 시도는 remote code가 실행되지 않았다.
최종 probe는 짧은 고정 launcher와 stdin payload로 같은 코드/대상/권한을 전달하여 성공했다. proxy 설정을 바꾸지 않았다.
총 exec 요청8·성공한 원래 host 명령7·NVML read session init/shutdown3이다.
read query의 device open/init/driver I/O가 있으므로 엄밀히 kernel 동작0인 검사는 아니다.
root/member attach·서비스/driver 설정·host 파일/자격·DB·Unknown/Credit/quota/slot 변경0이다.
원래44/mount4635/partial·source 원문/PVC·제품435/node436은 보존했으며449 공식 배포가 아니다.

## 검증과 다음 필수 구현

62 신규 case는 닫힌 입력/전체 budget·thread private/닫힌 FD/VMA·권한/경쟁/ENOENT·current 철회·원래 infrastructure 분류를 시험한다.
실제 로컬에서는 파일 FD close/unlink 뒤 mmap 수명과 nonleader `/proc/TID`를 확인한다. GPU 양성/privileged custody는 TEST다.
고정1,352파일의 관련17파일 source와 새7제품/31의존성 offline prefix 각각667 수집/실행/통과·fail/error/skip0이다.
원래4 Popen씩 terminal/JUnit과 비중복 case ID를 대조했다. 의존성/scripts TEST bridge이며 공식 P2 여정은 아니다.
전체474파일12,650은 수집만이며 최신 전체 회귀 실행0이다. 공식 P2 설치/사용자 여정·P3/RC 수용과 구분한다.

다음 P1-O3는 이번 실제 지원 결과를 사용하는 concrete original driver ALL inventory와 독립 physical-release issuer다.
원래 library/boot/GPU UUID·모든 process 종류·부분/실패/재시작·끝난 member/root custody·현재 독립 source 권한을 함께 검증한다.
기존 signed journal→release outbox/head/ACK→중앙 usage/release·원장·Credit에 연결하며 empty/unsupported/관측자 종료만으로 positive를 만들지 않는다.
이후 공식 trusted 설치/current 중앙 적격·실제 root/member enforcement→같은 LWS/GPU 전체 반환/비영 정산·멀티노드다.
같은 P2 offline TLS/split DB/migrate-owner-bootstrap-check/API·CLI·worker→P3 운영/복구/RC·최종 전체 회귀 순서를 유지한다.
완료한 FD 출처/인프라 호환성/VMA 경로/probe를 반복 티켓으로 만들지 않는다.
