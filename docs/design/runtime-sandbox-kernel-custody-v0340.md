# v0.340 — 원래 CPU deadline kernel 신원의 내구 연결

2026-10-06 KST, 기준 `666b683` / DB schema062.
[검증](../evidence/runtime-sandbox-kernel-custody-v0340-2026-10-06.json)을 함께 확인한다.

## 이번 구현 범위

P1-O3 concrete native reader의 필수 의존인 **원래 CPU OS anchor의 kernel custody**를 구현했다.
이미 완료한 CPU plan/OS installer나 중앙 권한 조립을 반복하지 않는다. native permission/ownership 전체
provider와 독립 집행의 실제 수용을 완료한 것으로 표시하지 않는다.

`SystemdDeadlineReader.anchor_process()`는 CPU production plan의 원래 service invocation/boot와
MainPID/정확한 cgroup을 앞뒤로 읽는다. 이 조회는 신원을 찾아 새 소유권을 만드는 절차가 아니다.
trusted installer가 공급한 **원래** `SandboxKernelSnapshot`과 맞는지 대조하는 입력일 뿐이다.
snapshot은 plan/target hash, 원래 service/timer invocation, anchor PID/start ticks/boot/executable hash/
UID/GID/parent/cgroup/namespace, root-owned cgroup inode/device/mode를 닫힌 frozen 값으로 묶는다.
`from_record()`는 파싱만 하며 서명 검증이나 현재 권한을 대신하지 않는다. 제품 복구는 기존 signed journal의
검증된 replay에서만 읽는다. 원문에는 자격·예외 메시지를 담지 않는다. PID 등 신원은 민감한 기존 로컬
원장에만 남기며 kernel 검사 결과에는 snapshot/target hash와 닫힌 false ceiling만 반환한다.

`SandboxDeadlineKernelCustody`는 기존 `KernelProcessHandle`로 원래 pidfd를 보유한다. 숫자 PID를 열 때도
기존 원래 snapshot의 boot/start ticks/전체 incarnation과 커널 fdinfo를 다시 확인하므로 교체된 PID를
받아들이지 않는다. 원래 anchor는 root UID/GID, PID1의 자식, 승인 anchor ELF hash, 원래 service의 정확한
cgroup이어야 한다. 실제 kernel PID1의 boot/namespace도 대조한다. cgroup은 Linux `fstatfs` cgroup2 magic,
원래 inode/device/소유자/mode와 보유 FD를 확인하고, no-symlink walk로 현재 경로를 다시 열어 대조한다.
같은 문자열 경로·MainPID·unit 이름만으로 교체된 객체를 채택하지 않는다. kernel IO 뒤에도 unit mapping을
다시 읽으며 성공/실패 때 acquired FD를 정리한다. 이 reader는 native State를 호출하지 않아 실행 guard
재귀가 없다. 단, 이것이 native State/permission reader의 구현을 대신하지는 않는다.

## 기존 원장·복구·현재성 경로

`SystemdDeadlineInstaller.retain_kernel_custody(original)`는 같은 authority/creator lease/current auth/
원래 preparation/입장 시각을 재검사한다. 성공한 원래 anchor와 timer receipt가 있고 아직 native Dispatch나
unit stop이 없을 때만 `SandboxDeadlineKernel` observation을 **기존** signed dispatch journal에 한 번 기록한다.
기존 immutable sequence/hash/signature/SQLite 원자 append를 그대로 사용하며 key/원장 엔진/회계기를 추가하지 않는다.
closed contract는 scope/boot/plan/원래 invocation과 단일 기록·순서·정확한 record ID를 검증한다.
동일 retry는 같은 record를 대조하고 새 기록은 만들지 않는다. publication 전후 응답 유실에도 기존 raw/
성공 unit 이력을 보존한다. native 효과 뒤에 새 kernel 신원을 소급 붙이는 것은 거절한다.

기록이 있으면 같은 installer의 `launch_gate()`는 반드시 그 signed snapshot으로 kernel custody를 복구한다.
authority가 held handle을 소유하고 종료 때 닫는다. 같은 기록의 caller가 다른 snapshot을 공급하거나
원래 프로세스/경로/boot/invocation이 없어지거나 교체되면 fail closed이며 새 genesis/신원을 만들지 않는다.
legacy journal의 replay shape/hash는 새 record가 없을 때 그대로다. 원래 기록이 있는 CPU launch에는 그
authority의 **같은** kernel custody가 붙은 gate만 허용한다. 기록 전의 metadata-only gate로 되돌릴 수 없다.
gate는 kernel IO 앞뒤의 원래 OS metadata와 최종 clock을 검사한다. 권한 검사를 캐시하지 않는다.

kernel match, signed record, unit receipt, PID exit는 native 권한·독립 deadline·물리 GPU 반환·fence가 아니다.
`independent_deadline_verified`/allocation/release/settlement는 false로 유지한다. 기존 `CurrentSandboxRuntime`
독립 deadline bit와 중앙 AND mask/현재 auth/source/clock/fence는 그대로 필수다. 현재 capture 메서드는
명시적으로 원래 snapshot을 요구하며 first factory가 MainPID로 자동 생성하는 양성 provider는 없다.
따라서 이번 의존 연결만으로 CPU 실제 Create/Start 또는 P1-O3 전체 완료를 선언하지 않는다.

## 검증 수준과 실행 결과

고정 source9, 관련10파일/비중복3shard 및 전체368파일 **9,023 수집만**을 구분한다.
최종 결과·JUnit/log/source hash·static/offline/보호·같은 actual fixture host 종료 점검은 연결된 검증을 따른다.
초기 `/tmp/gp340.zqKWpl4i`의 focused44와 원장 연결 focused52는 통과했지만 이후 경합 보강 전 소스의
진단이므로 최종 합계에 더하지 않는다. 원문을 보존한다. 정식 세션은 고정 source/overlay 없음이다.

새 시험은 기존 cgroup2 root의 actual read-only inode/fstatfs/held+reopen 검사, 실제 시험용 sleep의
kernel pidfd/종료 검사, 일반 `/tmp` 디렉터리의 cgroup 대체 거절을 포함한다. 실제 unit/cgroup 생성·native
pause/runc/GPU/독립 집행은 수행하지 않았다. 원래 CPU 전체 unit/kernel snapshot의 양성 조립은 명시 fixture다.
기존 local API/현재 operator auth/새 `/tmp` PG/ELF/서명 원장과 fixture OS/native rights/Pod/TLS를 구분한다.
32경쟁/멱등 저장, journal append 전후 유실, 같은 원장 복구, 잃은 신원/바뀐 PID·inode·boot·namespace/
ELF·invocation, IO 중 unit mapping/metadata/clock 변화, 현재 권한 철회, native 효과 뒤 소급 기록,
legacy gate 우회·closed snapshot/서명 replay 위반을 검사한다.
최종 관련 수집/실행/통과는 **428/428/428**, 실패/오류/건너뜀0·332/50/46 모두 terminal exit0다.
새 kernel46/원장 연결8은 합계에 포함한다. Ruff/format9/mypy7·fresh offline wheel7/dependency31/console27·
wheel-only10module/572payload+kernel contract4module와 보호/문서를 확인했다. 같은 actual fixture host의
이번 pytest/새 /tmp PG/native 잔여0·무관한 pytest 관측1/변경0이다. 전체9,023건은 실행 성공이 아닌 수집만이다.

실제 host systemd unit/cgroup 변경, cluster/node/GPU/Secret/managed DB 변경 및 보존35DB 기동/migrate는 없다.
SQL001..062/uv.lock·원본11/동결45·역사 raw·native Go/manifests를 보존한다. 개발 host의 read-only kernel
시험을 실행 cluster 수용으로 올리지 않으며 자연 Begin/Finish 실패의 원인은 미완료로 유지한다.

## 다음 필수 개발·시험

다음 P1-O3는 최초 OS 효과에서 **원래** snapshot을 보유·기록하는 first installer wiring과 native State/
원래 caller/daemon receipt/CID·CPU permission/ownership/source reader의 concrete 조립이다. State 조회와
launch auth의 재귀를 피하고, 이번 kernel custody와 실제 독립 OS 집행을 함께 검증한다. 새 양성 기본값이나
fixture bit로 실제 native grant를 만들지 않는다. 실패/철회/경쟁/재시작·Owned 정리와 실제 client lifetime/
원래 manager 복구·역사 Begin/Finish 진단·반복 부하가 필수다.

actual GPU allocation/effect/result/Open·사용자 LWS 비영 정산·다중 노드/진척·ETA/중지/drain → 같은
offline P2 공식 API/CLI/worker 여정 → P3 실제 장애/upgrade/backup/restore/RPO/RTO·고정 전체 RC를 이어간다.
첫 팀 배포판은 미완료다. 이미 승인한 동일 대상·영향 범위는 반복 승인 없이 진행하고, 실제 OS 작업 전 현재
host/cluster·권한·unit/cgroup·민감 목적지 변경분만 기존 승인과 대조한다.
