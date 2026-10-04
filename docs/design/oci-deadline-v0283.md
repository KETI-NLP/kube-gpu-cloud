# OCI 실행의 기한 cgroup 연결과 실제 CPU 검증

2026-10-04 KST, 기준 `98ce950`, 개발 v0.283이다. [검증 기록](../evidence/oci-deadline-v0283-2026-10-04.json),
[최신 상태](status.md), [남은 티켓](../handoff/sol-development/04-remaining-work.md)을 우선한다.
실제 개발 호스트 runc1.3.5의 rootless CPU container를 원래 OS deadline과 연결하여 Create/Start·kernel process
identity·기한 종료·stopped/ Delete를 수용했다. 기존 native adapter에도 선택 OCI cgroup gate를 연결했다.
**개발 호스트 diagnostic이며 실제 pilot allocation/source/fence·GPU 반환·중앙 정산 수용이 아니다.**

## OCI spec과 resource 이름의 순환 제거

v0.282의 unit 이름이 full target SHA를 포함하면 OCI spec의 cgroupsPath에 그 이름을 넣고 다시 spec SHA를 계산해야
하므로 hash fixed point가 생긴다. 이름을 spec/anchor SHA와 분리한 원래 resource identity로 고정했다.
binding·group/allocation·generation/rank·boot/Pod/container·원래 start_before/기한은 이름에 계속 포함한다.
spec/anchor가 바뀌어도 이름은 같지만 full plan/target/custody SHA는 달라진다. 기존 unit을 replace하거나 그 invocation을
새 installation으로 재캡처하는 허용이 아니다. 충돌/다른 config는 거절하고 설치 custody와 current reader가 심사해야 한다.
generation/boot/원래 기한이 바뀌면 이름도 다르다. 기존 v0.282 임시 unit은 종료됐고 production 배포는 없었다.

OCIDeadline은 exact parent guardian cgroup 아래의 container-ID leaf와 원래 spec SHA를 함께 검증한다.
ScopedRunc의 선택 oci_deadline 설정은 target SHA를 대조하고 launch 전 원래 no-follow spec bytes에 이 gate를 적용한다.
설정한 plan/parent를 기존 custody SHA에 넣으며 미설정 legacy custody digest는 그대로다. 기존 signed journal/guard·
Known/Unresolved·recovery 분리·SQL/회계는 유지한다. 이 gate는 spec/image/명령/hooks/장치의 전체 정책 승인이나 OS
현재성을 대신하지 않는다. 실제 source/head·독립 OS currentness는 기존 lease의 trusted current reader가 공급해야 한다.

[OCI cgroupsPath 계약](https://raw.githubusercontent.com/opencontainers/runtime-spec/v1.2.1/config-linux.md)에 따라
absolute path를 사용한다. hash만 일치하는 외부/relative/systemd 표현/다른 resource path는 거절한다.
empty/duplicate/nonfinite/과대 spec도 고정 OCIDeadlineRejected이며 report나 allocation 권한을 생성하지 않는다.

## 실제 kernel process와 threaded cgroup

ProcessPin은 원래 pidfd와 boot·/proc start ticks·exact cgroup·실제 실행 중인 executable SHA를 확인한다.
stat/cgroup/exe/boot를 전후 검사하고 PID 재사용·exec·이동·종료·읽기 실패에 숫자 PID fallback을 하지 않는다.
exited는 그 원래 process의 종료 사실이지 future launch fence/모든 generation/GPU 반환이 아니다.
probe의 executable SHA는 private static CPU fixture의 승인된 bytes이고 원래 signing key는 사용하지 않는다.

실제 runc가 leaf를 threaded로 만들었고 cgroup.procs 읽기는 EOPNOTSUPP(95)였다. 이는 kernel의 정상 의미다.
members는 domain threaded root의 bounded PID 목록을 읽고 exact /proc cgroup을 대조한다. domain leaf는 자체 목록을
읽는다. 잘못된 topology·누락·읽기 실패를 빈 목록으로 만들지 않는다. PID1024/bytes64KiB 제한과 type 재검사를 유지한다.
[Linux cgroup v2 계약](https://raw.githubusercontent.com/torvalds/linux/v6.8/Documentation/admin-guide/cgroup-v2.rst)을 따른다.
목록은 snapshot이지 atomic whole-generation 반환 증거가 아니다. split/moving thread·다른 generation·fork/이동 경쟁은
실제 provider의 별도 kernel 소유/집행 gate가 필요하다. 모든 allocation/deadline/release/settlement flag는 false다.

## 실제 시험과 영향 범위

실제 host uid/euid1000·systemd PID1·rootless user namespace true 실행 성공을 확인했다. sysctl 값은 읽기만 했다.
Codex 호출자의 cgroup 계층에서 직접 이동은 common ancestor 권한으로 거절됐다. 권한/정책을 변경하지 않고 user
manager가 고유 transient create/start CLI unit2개를 실행하게 했다. CLI 자신만 owned guardian에 들어가며 기존 PID는
이동시키지 않는다. 새 guardian/helper/timer3개와 합쳐 최종5개다. production root handler의 구현/권한 수용은 아니다.

최종 private root/bundle/rootfs의 CPU container1개를 실제 생성·시작했다. CLI/controller2개가 종료된 뒤에도 서로 다른
process group의 CPU2개가 살아 있었고 spec cgroup·boot/start ticks·실행 ELF SHA·원래 pidfd를 확인했다.
원래45초 calendar deadline 뒤 원래 pidfd2개가 종료됐다. helper는 실제 active/exited·success·exit0과 종료 timestamp를
확인했고 측정 지연38,065us였다. SLA/실시간 상한이 아니다. runc State=stopped·Delete·private runtime root entry0과
known invocation 정리 뒤 unit5개의 not-found를 확인했다. rootfs/CPU fixture·Persistent timer stamp는 보존한다.

guardian cgroup.events FD는 읽기 전에 제거되어 ENODEV(19)였다. populated_zero는 null이며 빈 cgroup 또는 GPU 반환으로
합성하지 않았다. 초기 이 관측 오류의 failed trial에서 남은 정확한 helper1개도 Id/InvocationID/ExecStart 대조 후
정리했다. 선행 prototype6회와 중간 actual/pytest 결과는 최종 수용 수에 합산하지 않는다.
이 actual trial은 고정 CLI의 로컬 진단이며 sealed adapter/journal/current provider를 갖춘 production 통합 시험은 아니다.

신규43·최종12파일 수집/실행/통과523/523/523·62.95초·exit0·실패/오류/건너뜀0·경고2다.
전체6,606은1.58초 수집만이며 전체 회귀/RC 수용이 아니다. focused182와 중간523/523 두 회는 합산하지 않는다.
Ruff/format5·mypy3과 spec 순환/변조·native gate·domain/threaded·boot/PID reuse/exec/이동/읽기 실패·FD 회수 및
기존 journal/32경쟁/Known/Unresolved·중앙 usage/release/outbox/relay/LWS를 회귀했다.
SQL/lock63·원본11·동결45·capture/raw/key/outbox/Gap/Unknown을 보존하고 보존35DB 기동/migrate0이다.
DB 시험은 새 /tmp PostgreSQL만 썼다. cluster/node/runtime socket·GPU·managed DB·원래 Secret/key·중앙 회계 변경0이다.
package v0.263·actual image v0.259/schema062를 유지하며 새 agent 모듈은 미배포다. private proof는 /tmp/gp283.Tyhrzh다.

## 다음 필수 구현과 실제 수용

다음 P1-O3는 실제 allocation/source head와 기존 내구 custody의 current reader·native State/PID 전달을 연결하고,
실제 node system-manager/handler의 설치·권한·지속성/config/reload/rollback 영향을 기존 pilot 승인과 대조하는 것이다.
생산용 GPU 장치 허용·직접 runtime 우회·단절/restart/manager/clock fault·모든 generation/thread 소유와 반환을 검증한다.
diagnostic을 authority로 승격하거나 같은 읽기/ACK/설치/승인 질문을 반복하지 않는다.
이어 LWS 전체 현재성·같은 실행의 기존 중앙 비영 정산·지원 GPU 다중 노드·동일 설치 P2/P3·고정 source 전체 RC를
수용한다. 새 회계기·권위·SQL·선택 UI를 만들지 않는다. 첫 배포판과 전체 목표는 미완료다.
