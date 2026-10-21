# P1-O3/R2-A — host 커널 thread tick0 보정과 실제 FD/VMA 수용 범위

2026-10-22 / 기준 `f356699` / 개발 v0.829 후속 / schema062.
[검증](../evidence/host-census-kernel-birth-2026-10-22.json) · [현재 상태](status.md).

## 실제 거절 원인과 최소 제품 변경

직전의 [membership 보정](host-census-membership.md)을 같은 승인 Spark에 읽기 전용으로 대조했다.
첫 결과는 `first-task-cut`에서 거절됐고 FD/VMA 읽기 완료 수는0이다. remote/controller exit0는
그 거절 결과를 정상 전달했다는 뜻이지 census 성공이 아니다. 진단에서도 원래 거절을 유지했다.
유효한 원래 PID prefix·50개 필드·시작 tick0·flags2129984의 비-PID1 task가 확인됐다.
이 flags에는 `PF_KTHREAD=0x00200000`이 있다. 권한 부족이나 driver 교체 필요로 분류하지 않는다.

Linux7.0의 [공개 stat 구현](https://github.com/torvalds/linux/blob/v7.0/fs/proc/array.c)은
start_boottime의 tick 변환값과 task flags를 노출하며, [공개 flag 정의](https://github.com/torvalds/linux/blob/v7.0/include/linux/sched.h)는
PF_KTHREAD를 커널 thread 표시로 정의한다. 이 참조는 ABI 해석 근거이며 현재 배포 커널 전체
구현/물리 반환을 증명하는 자료가 아니다. 실제 읽기 값은 별도의 현재 host 증거다.

일반 `start_ticks`의 PID1 외 tick0 거절은 유지했다. 공통 bytes/PID prefix/필드/정수 상한
검증만 분리하고 **host census 전용 `host_start_ticks`**를 추가했다. 같은 원래 stat에 유효한
32-bit PF_KTHREAD flags가 있을 때만 비-PID1의 정확한0을 보존한다. 이름·parent PID·역할
whitelist·없는 값 대체·raw 수정·새 시각 생성은 없다. flags가 없거나 잘못됐거나 커널 bit가
없으면 거절한다. 일반 creator/runtime process custody를 이 parser로 바꾸지 않는다.

원래 host membership cut·허용 전 `_foreign_fds`·종료 `census`의 읽기 전후에만 연결했다.
기존 FD/VMA 반복 읽기·kernel/current·anchor/deny/인프라·중앙 심사·journal/결과 형식은 유지한다.
기존 초단명 fork/ABA/queued 참조 한계와 소멸/불완전 census 거절도 유지한다.

## 실제 읽기 전용 수용

같은 Spark GB10/580.178.04·kernel7.0.0-1019·기존 helper UID/boot/subject/권한을 새로 대조했다.
장치 open/ioctl·CUDA/NVML·hook/BPF·host 파일·서비스·RBAC/namespace 변경 없이,
현재 OCI/mappings **2개 모듈을 메모리에서만** 사용했다. 설치 product image829 전체를 교체한 것이 아니다.

단회 관측은1.121140초에 전체 host task2132·FD 항목51230·VMA 항목113338을 검사하고 전후
membership/birth/cgroup cut이 동일했다. 대상은 metadata로 확인한 nvidiactl/nvidia0/uvm/uvm-tools의
**major195/499**다. 모든 GPU 종류/추가 major의 일반적 완전성을 주장하지 않는다.

보호 char-device FD 링크601·VMA 링크399를 관측했다. major195는513/399,499는88/0이다.
공유 FD table·VMA가 thread마다 다시 세어질 수 있으므로 고유 자원 수·GPU context 수·idle·
물리 반환으로 바꾸지 않는다. 프로세스를 찾아 신뢰하거나 infrastructure 허용 목록을 넓히지 않는다.
보호 링크가 남은 것은 관측 결과이며, 자동 정리나 새 admission/정산 허가는 없다.

helper의 hostPID 선언 및 host PID1 대비 PID/cgroup namespace 일치를 별도로 확인했다.
**mount namespace는 기존 helper의 것으로 host init과 다르다.** host root chroot/host proc 읽기를
새 host mount namespace 진입이나 namespace 변경으로 표시하지 않는다.
기존 host 설치23·제품 Deployment4/Secret의 UID·전체/비-release 해시는 전후 동일했다.

## 최종 로컬 회귀와 보존

수정 전 두 제품 경로의 kernel tick0 재현은2실패다. 고정 source2100의 최종 **관련8파일429 수집·
실행·통과(신규42/기존387)·1287 phase·실패/오류/skip0·경고2·원래 pytest/driver exit0·정적4/exit0**다.
tick0/커널 bit·일반 runtime 거절·양수/기존 PID1·형식/상한·birth/flags drift와 직전 membership/
FD/VMA·권한 상실/복구를 검사했다. 이전341이나 수정 전2실패를 합산하지 않는다. 전체 수집/실행0이다.

생산4/신규TEST1 외 기존2095 source·SQL001..062/uv.lock/원본11/동결45·이전57자료 봉인을 보존했다.
최종 감사는 로컬/첫 거절106자료와 보정 실제91자료이며 SHA는
`b22de81249693f0bbb2d62cca67a8f0b7eca5d01c8d9aeeb7b066a4b28048942`다.
최종 소스 manifest SHA는 `b8700895fc613fb214883c9d1a29630b9ba0ce2803f5f78c4094be975623f7a1`이다.
DB35·Unknown/Credit/slot/임의 SQL·새 GPU 작업·권한/host/제품 rollout 변경0이다.

## 남은 필수 구현·시험

이번 major195/499 host 메타데이터 검사는 실제 완료 항목이다. 같은 검사나 완료 kernel/capture·
ALL 거절·OS/DB 공급을 목적 없이 다시 반복하지 않는다. 보호 링크를0으로 만들거나 역할을
자동 채택하는 대신, 원래 Root/descriptor·위임/지연 수명을 독립 end/fence와 연결한 적격
driver/backend를 결속한다. 실제 링크 관측만으로 original claim/S1/물리 반환을 발행하지 않는다.

이어서 적격 원래 실행의 공식 Begin/Ready/Create cut/Start current/retain/relay→제품 source-S1/
내구 Raw/archive/headACK·유실/재전송/재시작→같은 사용자 GPU/LWS 비영 중앙 정산·지원 실제
다중노드/진척·ETA/중지/drain→동일P2 공식 사용자/복구→고정P3/RC·RPO/RTO·최종 안정 source 전수다.
새 source/project/tenant/timeout/SQL로 옛 Unknown을 우회하지 않는다. **첫 배포판 미완료**다.
