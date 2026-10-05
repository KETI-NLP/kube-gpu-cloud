# v0.344 설치된 CPU current producer·same first/restore

2026-10-06 KST, 기준 `1bb21b8`, DB schema062.
[현재 상태](status.md), [남은 작업](../handoff/sol-development/04-remaining-work.md),
[검증](../evidence/runtime-sandbox-current-v0344-2026-10-06.json)을 함께 본다.

## 구현 계약

`runtime_sandbox_current.SandboxNativeInstallation`은 독립적으로 승인한 원래 controller/PID1의
incarnation·boot·host namespace, OS library, member/원래 receipt/CID/승인 OCI hash, native ELF와
원래 root/bundle pin을 요구한다. request의 첫 PID/target을 새로운 승인 신원으로 채택하지 않는다.
이 객체는 설치 입력이며 사용자 API에서 승인 객체를 만들거나 Root UID/인터프리터 hash만으로
설치 승인을 발견하는 기능이 아니다. 설치 코드/OS dependency provenance는 신뢰하는 설치자의 책임이다.

`InstalledSandboxCurrent`는 별도의 positive Current callback 없이 실제 invoking thread의 네 UID/GID와
effective/permitted/bounding capabilities, 원래 controller pidfd/namespace, 승인 native ELF와 Root-owned
directory/pin을 전후 확인한다. rootful CPU namespace/chroot/device 설정의 capability 집합과 기존 Owned
read/signal 집합을 분리한다. 이 집합은 기술적 접근의 필요조건이며 LSM 정책 통과나 실제 runc 성공을
보장하지 않는다. 중앙 현재 operator/tenant 심사는 기존 `CentralRuntimePermissions` AND가 담당한다.
CPU 접근은 GPU allocation·physical-release/fence 권한이 아니다.

source는 기존 typed `OriginalSandboxMemberPreparation`의 original creator lease, 현재 중앙 준비·원래
store/Pod/LWS graph와 accepted receipt에서 읽는다. 원래 lease/creator lifetime primitive는 여전히
설치자가 제공한다. 이것을 신규 manager의 전체 crash 복구나 concrete GPU authority로 표시하지 않는다.
이미 승인한 정확한 OCI/image 준비 pipeline과 authenticated caller는 그대로 재사용한다.

독립 CPU deadline current는 다음을 모두 만족해야 한다. 단순 fixture/metadata/서명 존재로 true를 만들지 않는다.

- 원래 승인 PID1의 동일 private stream/peer-pidfd·OS library와 exact reader/run/boot가 유지된다.
- 같은 signed journal의 성공 anchor/timer receipt·invocation과 원래 full kernel snapshot이 대조된다.
- 같은 held original anchor/cgroup2 custody·armed absolute timer·fixed helper·control-group SIGKILL 설정이
  현재 OS에서 대조되며 controller/PID1은 제한 대상 service cgroup 밖에 있다.
- 같은 creator/writer custody에서 source/clock/OS readback 뒤 native 접근·reader/gate 신원을 다시 검사한다.

이는 승인한 OS가 집행하는 CPU containment의 현재 설정 확인이다. 실제 producer 양성·agent 중단 뒤
deadline 집행·실제 child 제거·manager 복구/부하 수용은 별도 actual 시험이 필요하다. 기존 readback/gate의
allocation/independent/fence/return/settlement ceiling JSON을 수정하지 않고 실제 GPU 독립 출처로도 쓰지 않는다.
systemd의 service runtime 제한과 cgroup 종료 의미는
[공식 service 문서](https://raw.githubusercontent.com/systemd/systemd/main/man/systemd.service.xml),
[공식 kill 문서](https://raw.githubusercontent.com/systemd/systemd/main/man/systemd.kill.xml)를 따른다.
capability 번호는 [Linux UAPI](https://raw.githubusercontent.com/torvalds/linux/master/include/uapi/linux/capability.h)를 따른다.

## 최초 생성·서명 복구·정리

CPU first factory는 실제 caller를 인증한 뒤 원래 private manager reader를 연결한다. claim 전에 승인된
installation/native 입력을 대조하며 authority에 bind한 뒤 existing native State/process reader→중앙 AND→
handler를 조립한다. 효과 없는 준비에는 아직 armed deadline을 요구하지 않지만 새 Create/Start에는 필수다.
새 anchor/timer 설치는 NewAdmission source를 요구한다. 이 분류를 누락한 초기9실패는 보존하고 보정한다.

credential-free `sandbox_native_installation` descriptor는 동일 bootstrap/root/key에 서명한다. 새 key·journal·
receipt 권위·SQL·accountant를 만들지 않는다. loader는 closed shape·target/custody/plan/native binding을 검사하며
restore는 같은 typed producer/preparation/서명 descriptor를 authority 생성 전후 대조한다. 외부 os_reader/양성
callback·현재 controller/library/target 재채택으로 대체하지 않는다. 기존 legacy bootstrap bytes/hash는 보존한다.

Known Create/Start replay와 Owned State/kill/delete는 현재 설치 접근·원래 소유권·중앙 권한을 유지하되 fresh
source/user PID/timer를 요구하지 않는다. source·원래 user process·manager query 유실에도 CPU native 정리가 가능하다.
unit 정리는 기존 installer의 원래 invocation/manager 판독을 요구한다. 관측 유실을 원래 unit의 성공 정지로 바꾸지 않는다.
Unresolved는 같은 journal에 남고 재실행하지 않는다. 모든 generation의 GPU 반환/Unknown 예약·Credit·slot
해제는 이 경로에서 하지 않는다. writer→creator→reader lock 순서를 유지하고 inherited owner PID는 lock 전에 거절한다.

## 시험 수준·미완료

최종 관련 수집/실행/통과790/790/790·실패/오류/건너뜀0·19파일/7shard terminal exit0다. 새37은 포함한다.
전체372파일9,173은 collection-only다. Ruff/format6/mypy5·fresh offline7wheel/31dependency/27console·
wheel-only10module/576payload와 설치 계약4module·보호/문서 및 같은 actual fixture host의 이번 pytest/
새 /tmp PG/native 잔여0·무관한 pytest 관측1/변경0을 확인했다.

새 시험은 기존 local API/auth/새 `/tmp` PG·ELF·caller·signed journal에 first/restore·철회/실패/경쟁/응답 유실을
연결한다. UID0/capability·원래 PID1/OS/unit/cgroup2/native 실행의 양성은 명시적인 TEST projection이다.
actual unprivileged thread/status와 user-owned directory의 거절은 별도 실제 read-only 검사다. 이것을
actual rootful runc/pause·독립 OS 집행·GPU/pilot acceptance로 표시하지 않는다.

최종 source 고정·관련 회귀 실행/수집/통과, 전체 collection-only, static/offline/wheel-only/보호/종료 결과는
연결된 검증 JSON의 terminal/JUnit/hash를 따른다. 초기20실행/11통과/제품 분류 결함9실패 및 보정 후 단독
first1통과·35실행/34통과/TEST 철회 호출1실패·review7실행/5통과/TEST import2실패는 최종 관련 합계에서
제외하고 private 원문을 보존한다. 관련 시험 중 source를 편집하거나
관측 timeout으로 원래 세션을 재시작하지 않는다.

개발 fixture 호스트의 UID1000/private socket0700/sudo 제약은 클러스터 장애/권한 판정이 아니다.
actual host unit/cgroup/권한/node/GPU/Secret/managed DB·보존35DB 변경0다. SQL001..062/lock·원본11·동결45·
원래 native43·역사 raw를 보존한다. 첫 팀 배포판은 미완료다.

다음 P1-O3은 설치자의 concrete source/원래 control lifetime 조립과 실제 CPU OS 집행·agent 중단·원래 manager
복구·철회/경쟁/부하·자연 Begin/Finish 수용이다. 지원 GPU의 actual allocation/fence/Open·사용자 LWS 비영
중앙 정산·멀티노드 학습/추론/진척·ETA/중지/drain → 같은 offline P2 공식 API/CLI/worker 여정 →
P3 actual 장애/upgrade/backup/restore/RPO/RTO·고정 전체 RC도 필수다. 같은 승인/완료한 descriptor 조립은 반복하지 않는다.
