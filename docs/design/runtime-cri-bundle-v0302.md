# 기존 CRI bundle을 원래 GPU 실행 이력에 연결

2026-10-05 KST, 개발 v0.302, 기준 `3d1debb`, DB schema062. shim이 이미 준비한 bundle을 최초 실행 전에
원래 custody로 넘기는 로컬 연결을 구현했다. 기존 최초 factory가 요구하던 새 디렉터리 생성과 shim의 기존 bundle
사이의 차이를 해소한다. OCI 원문·rootfs·CNI를 다시 만들거나 두 번째 컨테이너를 실행하지 않는다. 실제 sole creator/
provider·BinaryName 배포와 GPU 반환·같은 사용자 LWS의 중앙 비영 정산 수용은 아직 남아 있다.
[검증 기록](../evidence/runtime-cri-bundle-v0302-2026-10-05.json)은 로컬 실행과 fixture 및 실제 미수용 범위를 구분한다.

## 최초 공급의 신원과 원문 보존

[runtime_cri_bundle](../../packages/agent/src/gpu_platform_agent/runtime_cri_bundle.py)의 `handoff_bundle`은 설치된
sole creator가 공급하는 입력 전용 함수다. shim argv로 provider나 권위를 선택하지 않는다. 기존 allocation/container의
creation lease, zero-spec 최초 target, 승인된 class·고정 watchdog program·검증된 image, 원래 DirectoryPin과 승인된 OCI
원문 hash를 필수로 받는다. callable lease나 hash만으로 실제 독점 권위가 생기지 않으며 설치된 공급자가 ordinary CRI의
중복 실행과 다른 writer·철회를 같은 원래 lease에 묶어야 한다.

원래 비공개 bundle을 symlink 없이 열고 `init.pid` 또는 `initial-custody.json`이 하나라도 있으면 최초 handoff를 거절한다.
없는 경우도 실행 부재나 fence의 증거는 아니다. 단일 link·현재 UID의 제한된 일반 config 파일만 읽으며 크기·원문 hash·
열린 inode와 이름의 identity를 대조한다. 기존 GPUSpec/ServingProgram/OCIDeadline·Secret resolver·PVC/PV·mount/netns
검사를 그대로 적용한다. API I/O 뒤 config 교체나 같은 inode의 내용 변경을 다시 검사한다.

승인된 원문은 재직렬화하지 않는다. 유효한 비정규 JSON의 공백·UTF-8·환경 변수 순서도 그대로 보존하고 원문 hash를
target에 연결한다. 환경 순서만 의미상 비교하며 중복 이름·값/Secret 교체·명령/기한/자원·privilege·hook 변경은 거절한다.
Secret 값은 기존 config에만 남고 program/GPU record와 오류에는 넣지 않는다.

[containerd v2.2.3 NewBundle](https://raw.githubusercontent.com/containerd/containerd/v2.2.3/core/runtime/v2/bundle.go)은
native 호출 전에 bundle과 config를 준비한다. 수신자는 원래 private bundle 안에서 현재 UID의 검증된 config에 group/other
쓰기와 setuid/setgid가 없음을 검사하고, 같은 inode를 0600으로 제한해 file/parent fsync한다. 원문·PID·rootfs·mount/CNI는
쓰지 않는다. 기존 native
reader의 owner-private 조건은 완화하지 않는다. fsync 실패 때 원문을 지우거나 새 claim/실행으로 우회하지 않는다.

## 상대 rootfs와 원래 실행 복구

[GPUSpec](../../packages/agent/src/gpu_platform_agent/gpu_device_spec.py)은 검증된 image가 있는 경우 고정 상대경로
`rootfs`만 추가로 허용한다. 실행의 명시적 원래 bundle과 `ImageRootfs.root == bundle + '/rootfs'`가 일치해야 하며 현재
image inode/tree/content 검사를 유지한다. process cwd·다른 bundle·다른 검증 image에 상대경로를 재해석하지 않는다.
[InitialBundle](../../packages/agent/src/gpu_platform_agent/runtime_provision.py)과
[native 실행 전후 검사](../../packages/agent/src/gpu_platform_agent/scoped_runc.py)가 같은 bundle을 전달한다.

handoff와 `create_node`는 원래 allocation/container 단위 creation lease로 직렬화한다. handoff는 새 spec digest로 lease
신원을 바꾸지 않는다. `create_node`의 기존 exclusive claim·최초 signed journal/bootstrap과 현재 provider/head/clock 검사는
그대로 필수다. handoff 자체는 native를 실행하지 않는다. 경쟁자는 같은 원래 claim에 한 명만 성공하며 기존 claim 뒤
재공급을 거절한다. 재시작은 원래 bootstrap의 Known/Unresolved와 owned TERM/KILL/Delete 경로로 복원하고, bundle이
사라졌다고 재구성·Create 재실행·Unknown 해제를 하지 않는다.

구형 absolute-root record/custody와 다른 baseline package bytes는 보존한다. 새 relative-root v3 record는 bundle 인수를
검사하는 업그레이드된 reader가 필요하며 구형 reader로 downgrade 가능하다고 주장하지 않는다. reader와 원래 artifact/
pin을 함께 고정하고 기존 실행 이력은 소급 업그레이드하지 않는다. 중앙 usage/release·원장·Credit·현재 권한·CAS·멱등성·
불변 이력·원자 감사와 원래 Gap/Unknown은 변경하지 않았다.

## 최종 로컬 시험과 설치 검증

최종 고정 소스 관련29파일 수집/실행/통과1,194/1,194/1,194·실패/오류/건너뜀0이다. 비중복9/10/10파일의 세
process에서225/513/456개가 통과했고 모두 terminal exit0·경고각2다. JUnit360.110/336.149/332.524초 합계1,028.783초는
wall time이 아니다. 전체330파일7,791개는 수집만 했다. 신규38개는 absolute/relative root와 환경 순서의 네 원래 실행/
재시작 복구, 비정규 JSON 원문 보존, 잘못된 최초 입력15·재hash 의미 변경12·fsync 실패2·API I/O config 교체2,
상대 rootfs 원래 bundle 검사와32경쟁자의 단일 claim을 포함한다.

중간100통과/5실패·33통과/4실패와 진단각1실패2회 및 최종 추가 시험 전 focused37통과/47.05초는 최종에 합산하지
않는다. 최초 relative root의 prepare 검사 누락은 수정했고 class가 달라진 OS/BPF fixture의 원래 경로 기대도 새 class에
맞게 수정했다. 제품 검사나 실제 cgroup/BPF 권위를 fixture에 부여하지 않았다. 시험의 cgroup 경로는 일반 임시 디렉터리를
이용한 OS/BPF fixture다. 로컬 config/raw/rootfs/inode/fsync·sealed ELF/PID·signed journal과 새 /tmp PG/API/auth/UoW·
loopback TLS를 실제 실행했지만 actual runc/containerd/CRI/GPU 실행은 아니다.

fresh 완전 offline 제품 wheel7/의존성31/module7/console26과 별도 fresh wheel-only module4·고정 watchdog 원문을 확인했다.
source/wheel payload542·Ruff/format5·mypy4·기존 전체 LWS manifest 네 입력의 byte 일치도 확인했다. SQL/lock63·원본11·
동결45·capture/raw·다른 baseline package를 보존했다. 최종 시험/새 /tmp PostgreSQL 잔여 process0·보존35DB 기동/migrate0이다.
실제 pilot 접촉/배포·host/runtime/helper 권한·Secret/GPU/managed DB/중앙 회계·원래 source/key/outbox/Gap/Unknown 변경은0이다.
v0.299의 readiness/config 읽기는 과거 기록이며 이번 current API/schema/head 재검증은 아니다.

## 실제 수용과 다음 구현

[containerd task service](https://raw.githubusercontent.com/containerd/containerd/v2.2.3/cmd/containerd-shim-runc-v2/task/service.go)의
전체 lifecycle 호환성을 이 입력 함수만으로 수용했다고 보지 않는다. 일반 shim의 spec이 임의 hook/capability·다른 cgroup
모드·미승인 명령을 포함하면 거절한다. systemd-cgroup/TTY/exec/extra FD 등 기존 미지원 요청도 유지한다. 실제 provider는
지원하는 승인 spec을 준비하고 원래 rootfs/mount/netns를 공급하며 default native의 중복 실행을 막아야 한다.

다음 P1-O3는 실제 sole CRI creator/provider·설치 소유 BinaryName·listener/stdio/lifecycle과 원래 current/exclusive
generation custody를 연결하는 scoped 배포다. exact 대상/권한/host 영향/자격 목적지·선택 cgroup 모드·재시작·타 workload
영향과 원래 artifact/pin rollback을 기존 격리 pilot 승인에 직접 대조한다. 같은 범위의 승인은 반복 요청하지 않고 완료한
bundle 수신·명령/TERM/KILL·동일 metadata/CPU diagnostic도 반복하지 않는다. 기존 helper RO mount를 몰래 RW로 바꾸거나
global runtime을 변경하지 않는다.

이어 actual GPU 허용/우회/기한/manager·handler 재시작/단절/clock 장애·모든 generation/thread/FD/context/DMA 반환,
같은 LWS의 기존 중앙 비영 정산과 지원 다중 노드 학습·추론/진척/ETA/중지/drain을 수용한다. 동일 offline 설치의 공식
API/CLI/worker 사용자 여정 P2, 배포·복구·운영 runbook P3와 고정 소스 전체 RC는 남아 있다. API404·Pod 종료·관측 누락·
fixture·PID/hash/ACK/signal 성공을 실제 allocation/fence/물리 반환으로 승격하지 않는다. 첫 팀 배포판은 미완료다.
