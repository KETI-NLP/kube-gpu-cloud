# v0.448 — 명시 원래 GPU 인프라 참여·root/FD 계약 연결

기준 `75e242ef5c9d8df7033934f7dd366e0a2e7f00f7`/schema062.
[직전 실제 출처](runtime-gpu-system-holder-provenance-v0447.md),
[검증 원문](../evidence/runtime-gpu-infrastructure-v0448-2026-10-08.json).
정상 인프라를 전역 protected FD=0 조건 때문에 계속 거절하던 필수 호환성 보정이다.
새 allocator·회계기·권위 source·DB schema·선택 기능을 추가하지 않는다.

## 계약·구현

허용 역할은 기존 device plugin, DCGM exporter, `nvidia-persistenced`의 명시 선언뿐이다.
역할 문자열·PID·root UID·관측된 이름만으로 신뢰를 발견하지 않는다.
선언은 original cluster/node/boot, PID/start ticks/parent/UID/GID/ELF SHA/namespace,
cgroup2 원래 device/inode/owner/group/mode, 정렬된 explicit major/minor를 담는다.
앞 두 역할은 current namespace/Pod/DaemonSet UID, node 배치, container ID/image digest,
running/ready와 연결한다. persistence는 원래 PID1 private stream의 고정 읽기 전용
unit/MainPID/InvocationID/cgroup/active/running을 대조한다. UID110 자체는 거절 이유가 아니다.

`OriginalGPUInfrastructure`는 기존 creator의 deny-only metadata slot에 한 번 결합한다.
같은 original pidfd/cgroup FD/ELF FD만 보유하며, 요청이나 재시작에서 신원을 다시 찾거나
handle을 교체하지 않는다. native/remote I/O 앞뒤 original identity/current 권한을 재검사한다.
Kubernetes transport/config/method 및 고정 PID1 읽기 method도 결합한다.
constructor 경쟁은 기존 metadata lock/CAS로 처리하고 root installer가 생긴 뒤 뒤늦게
infrastructure를 붙이거나 legacy policy로 downgrade하지 않는다.
실패/close는 읽기 전용 handle만 닫고 owner slot을 비우거나 서비스를 정지하지 않는다.

새 infrastructure process handle만 bounded128MiB ELF를 지원한다. DCGM 원래 binary는
76,755,936bytes라 기존 일반 shim64MiB 상한에 맞지 않았다. 최초 full ELF SHA를 확인하고
같은 root-owned non-writable FD를 보유한다. 이후 full file identity(dev/inode/owner/mode/
nlink/size/mtime/ctime)를 재검사한다. 임의 caller cache/hash·mutable binary·다른 inode·
exec/PID 재사용은 거절하고 일반 shim의64MiB 기본값은 바꾸지 않는다.

## 커널과 census

legacy bytecode/hash는 그대로다. 새 immutable policy는 기존 original managed parent
ancestry branch에 다음 별도 branch를 더한다:

`current 64-bit cgroup ID == original inode` AND `current TGID == original PID`
AND `explicit major/minor` AND `read/write only`.

infrastructure mknod, 자식 프로세스/TGID, cgroup descendant, 다른 minor,
low32-bit inode alias를 허용하지 않는다. map·mutable whitelist·detach/retry는 없다.
kernel instruction은 PID/start/ELF/Pod의 전체 신원을 읽는 것이 아니다. 그 추가 current
incarnation/transport/permission 검사는 원래 held handles와 위 metadata gates가 담당한다.
서비스/Pod가 바뀌면 fresh admission/fact를 거절한다. 커널 hook만으로 PID 재사용/exec의
완전한 수명 보장이나 기존 FD/context/DMA 회수까지 수용했다고 주장하지 않는다.

기존 FD admission 검사도 이제 task/thread-private FD tables와 cgroup을 읽는다.
Close/retired-end census는 동일 typed infrastructure/current 정책에서 원래 exact
TGID/cgroup/rdev에 해당하는 인프라 FD만 분류한다. member/anchor GPU FD는 계속 거절한다.
unknown PID·unreadable proc·이동/재사용·추가 장치·일반 사용자 FD에는 기존 거절 경계를 유지한다.
전후 같은 original custody를 확인하며 census 결과의 기존 세 필드와 boundary SHA를 유지한다.
안전한 전체 census의 hash를 불필요하게 동결하거나 VMA/driver 반환 사실로 만들지 않는다.

정책 선언/hash는 기존 `GPUKernelAttempt`→Program/Link/Ready signed journal에 들어간다.
existing installer/current/restore 및 Owned kernel readback이 같은 policy codec을 재사용한다.
Saved policy reconstruction은 read-only kernel/owned 이력 검사용이지 새로운 live infrastructure
custody나 allocation 권위 채택이 아니다. committed raw 재전송 경로와 중앙 outbox/head/ACK,
usage/release/원장/Credit·CAS/멱등/불변 이력·원자 감사는 변경하지 않는다.
trusted host execution은 closed v2 입력에 명시 선언을 받는다. user CRI callback/Provider가
고르는 옵션이나 자동 monitor whitelist가 아니다. 기존 v1 입력은 그대로 엄격하다.

커널 helper 번호14/80/123과 helper-clobbered registers를 local UAPI/compiler 시험으로 확인했다.
Linux device hook은 현재 task cgroup에서 major/minor/access를 검사한다.
[Linux6.8 원문](https://raw.githubusercontent.com/torvalds/linux/v6.8/kernel/bpf/cgroup.c).
TGID/cgroup helper 의미는 [Linux 원문](https://raw.githubusercontent.com/torvalds/linux/master/kernel/bpf/helpers.c)을 참조한다.
이 자료는 설치된 Ubuntu 커널의 실제 수용 증거를 대신하지 않는다.

## 실제 pilot 수준과 한계

동일 승인 workstation1/helper/boot와 pods/exec 권한을 전후 확인했다.
세 원래 process의 full SHA/start/cgroup/namespace/rdev를 다시 읽고 기존 Pod/container/
image/DaemonSet UID 및 PID1 persistence invocation과 연결했다. Secret/FD contents/args/
environ/DB는 읽지 않았다. 새 declaration은 trust 설치가 아니라 current metadata다.

현재 Linux `6.8.0-134-generic`/x86_64에서66 instructions를 미부착 BPF_PROG_LOAD로
검증했다. 성공 FD는 즉시 닫았으며 root/member attach0·서비스/노드/자격/DB 변경0이다.
원래 managed parent는 아직 존재하지 않아 verifier 전용 TEST ancestor constant를 썼다.
이것은 actual ABI/verifier 호환성 증거일 뿐 실제 parent 설치·program 부착/enforcement·
source authority·GPU/물리 반환·사용자 LWS 정산 수용은 아니다.
기존 host44/mount/partial와 actual 제품435/node436은 보존 이력이며 최신 배포를 의미하지 않는다.

## 검증과 다음 필수 작업

최종 고정 source/new offline prefix 관련 회귀와 전체 수집 수는 검증 JSON에 별도 기록한다.
TEST privileged root/PID1/CG/BPF/Kubernetes positives와 실제 local pidfd/ELF/SQLite/mTLS/
새 /tmp PG API는 구분한다. 예비 fixture 필드/같은 합성 proc 주입/format 실패를 최종 수에
합산하지 않는다. 최종 전체 회귀 실행 및 공식 P2/P3/RC는 아직 수용하지 않는다.

다음 P1-O3: 공식 trusted installation에 명시 원래 infrastructure 입력 연결·실제 root/member
enforcement/현재 중앙 적격 검증, 독립 driver 모든 context/VMA·부분 반환/종료 후 사실 생산자.
이어 같은 actual LWS/GPU 전체 반환·비영 중앙 정산·멀티노드 → 같은 P2 offline TLS/split DB
roles/migrate-ownerbootstrap-check/API·CLI·worker → P3 운영/복구/RC·최종 전체 회귀다.
동일 승인 범위는 다시 묻지 않는다. NET 권한 확대·foreign kill·임의 SQL/timeout Unknown
해제·새 tenant/project 우회·합성 물리 반환 수용은 하지 않는다. 첫 배포판은 아직 미완료다.
