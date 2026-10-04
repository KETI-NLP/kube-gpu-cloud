# 노드 실행 경로의 설치 source OCI 조립

2026-10-04 착수, 2026-10-05 KST 검증 종료, 개발 v0.289, 기준 `971a6fe`다.
기존 모듈의 따로 준비된 입력을 하나의 노드 실행 진입점에 연결했다.
원래 journal custody·production OS 설치 Receipt·현재 allocation source head·정확한 OCI cgroup·sealed native transport가
같은 target을 가리키게 한다. 로컬 조립은 구현했고 실제 workstation1의 배포 후보 경로를 읽었지만,
실제 handler/권한 있는 allocation producer 설치와 사용자 GPU·LWS 비영 정산은 아직 수용하지 않았다.

[최신 상태](status.md)와 [검증 기록](../evidence/runtime-handler-v0289-2026-10-04.json)을 함께 본다.
package v0.263·실제 제품 image v0.259·DB schema062는 유지하며 이번 모듈은 실제 image에 배포되지 않았다.

## 동일 target과 custody

[RuntimeHandler](../../packages/agent/src/gpu_platform_agent/runtime_handler.py)는 기존 RuntimeDispatchAuthority,
ScopedRunc, SystemdDeadlineInstaller를 조합한다. 별도 journal/store·원장·회계기·source 등록·source key를 만들지 않는다.
현재 provider는 trusted provisioning에서 주입하며 request boolean이나 ACK로 실제 allocation/fence/deadline를 켜지 않는다.

생성 및 매 진입에서 동일 authority object·native custody SHA·target SHA·production plan SHA·OCI plan과
`/system.slice/원래-service` 부모를 대조한다. source reader object와 원래 registration/session/max_age 정책도 유지한다.
기존 native FD/root/bundle/spec 검사·intent-before-effect·현재 권한/CAS/불변 이력과 중앙 current head 검증을 재사용한다.
host root/target를 다시 캡처하여 옛 이력을 새 generation에 재기준화하지 않는다.

## 설치 신규 실행과 복구

설치는 anchor 또는 timer 중 하나를 명시적으로 호출한다. 사용자 Create/Start가 unit을 자동 설치하거나 실패한 설치를
재시도하지 않는다. 원래 InvocationID 관측과 Known/Unresolved 처리는 기존 installer/journal의 계약을 그대로 따른다.

새 Create/Start에는 source reader와 원래 성공한 두 production unit Receipt가 필요하다. 기존 factory가 보존된 pin으로
RuntimeDeadlineGate를 만들며, guard는 OS→source/head→현재 provider→clock을 네 신규 launch 단계에서 검사한다.
OS/ACK의 일치는 source currentness이지 actual allocation 또는 독립 deadline/fence 권한이 아니다. provider의 해당 값이
false이거나 fence가 닫히면 실제 native effect/새 Create 의도 전에 거절한다. 정리 이력도 새 launch를 차단한다.

Known과 Unresolved는 원래 결과를 처리하므로 source/OS 조회나 자동 설치를 요구하지 않는다. Kill/Delete와 fresh State도
현재 permission/ownership·기존 native root/identity 조건을 유지하면서 launch source/OS 손실 때문에 막히지 않는다.
source 없는 recovery-only 조립은 가능하지만 새 launch는 거절한다. State의 trusted PID consumer 이후 권한 철회도
기존 guard가 결과를 무효화한다. helper와 unit stop은 기존 원래 pin 계약에만 위임한다.

Run/Exec/Restore/임의 argv·unit 이름·기본 live provider·자동 enrollment·GPU 반환 또는 정산 승격 경로는 없다.
이 Python 진입점은 아직 CRI/OCI handler executable 또는 배포 manifest가 아니며 기존 API/worker도 이를 호출하지 않는다.
따라서 node fence 설치나 실제 사용자 LWS 수용으로 표시하지 않는다.

## 로컬 구현 시험

[신규 시험](../../tests/test_runtime_handler.py)은 실제 sealed ELF process/FD transport와 기존 signed journal/source outbox,
typed OS fixture를 조립했다. Native fixture는 container가 아니며 OS 설치와 긍정 permission/ownership/allocation/deadline는
시험용이다. source/head/ACK를 production authority로 해석하지 않는다.

신규43건은 설치 전/부분/Unresolved/정리 후 신규 실행 거절·32경쟁/native1회·원래 journal 재시작·Known/Unresolved
무재실행·원래 source 정책/target/custody/OCI 변경·I/O 중 권한 철회·State consumer 철회·fresh helper를 검증한다.
새 /tmp PostgreSQL의 실제 TestClient/API auth/UoW와 source 철회/회전을 조립했으며 Create 이후 Start를 막았다.
그 API 시험의 usage report0은 안전한 비정산 경계 확인이지 실제 LWS 비영 정산 수용이 아니다.
최종 관련27파일의 수집/실행/통과는1,118/1,118/1,118·333.92초·실패/오류/건너뜀0·경고2다.
전체6,898는1.60초 수집만이며 전체 실행/통과가 아니다. Ruff/format2·mypy1·보존 hash를 확인한다.
중간31통과/1실패는 State 결과의 필드 이름을
잘못 참조한 시험 오류이며 기존 `state` 계약에 맞췄다. 중간32/43·focused43 통과를 최종 관련 결과에 합산하지 않는다.

## 실제 배포 후보 경로 조회

workstation1의 원래 node/helper UID·boot·Ready·subject와 `pods/exec` 권한을 전후 재검사했다. 기존 helper의
`/host` readOnly mount와 GPU operator 설정은 변경하지 않고 정확한 host 경로의 stat metadata만 읽었다.

| 현재 경로 | 실제 읽기 결과 | 배포 판단 |
| --- | --- | --- |
| `/var/lib/gpu-platform` | root0:0, directory0755 | 기존 부모를 사용할 후보이며 아직 설치 승인/변경은 아님 |
| `/var/lib/gpu-platform/runtime-custody` | 조회 당시 없음 | 관측 원문과 분리할 새 child 후보이며 아직 생성하지 않음 |
| `/var/lib/gpu-platform/boundary-observer` | root0:0, directory0755 | 기존 관측 경로는 그대로 보존하고 runtime 저장소로 전용하지 않음 |
| `/run/dbus/system_bus_socket` | root0:0, socket0666 | 존재/모드가 handler 호출 권한을 새로 부여하지 않음 |
| `/run/systemd/private` | root0:0, socket0700 | system-manager 호출 주체와 mount를 구체 산출물에 고정해야 함 |
| `/sys/fs/cgroup` | root0:0, directory0555 | 지원 cgroup 부모/namespace를 실제 실행에서 재검증해야 함 |
| `/var/lib/rancher/rke2/agent/containerd` | root0:0, directory0700 | 기존 CRI root를 새 runtime root로 사용하거나 직접 변경하지 않음 |

host Python의 `-I -S` 경로에서 cryptography module 발견은 false였다. 이는 site package를 의도적으로 제외한 읽기이며
host 전체 의존성 부재를 증명하지 않는다. host pip/전역 Python을 수정하지 않고 기존 offline artifact의 고정 의존성으로
handler를 공급할 경로를 정해야 한다. 첫 조회는 별도의 후보 경로 metadata였고 최종 root/child 조회와 합산해 총2exec다.
원래 Secret/key 내용·DB·host config·GPU에는 접근하거나 쓰지 않았고 실제 unit/새 host child를 만들지 않았다.

## 다음 P1 구현과 실제 시험

완료한 로컬 조립이나 같은 metadata/승인 질문은 반복하지 않는다. 다음은 이 handler의 executable/bootstrap과 고정
offline artifact, target별 owner-private runtime child·원래 key/journal 지속성·system manager/native 실행 경계를 구현하는 것이다.
제안 root의 target child0700·파일0600·NOFOLLOW/원래 inode 복구와 정확한 mount/주체·payload/build SHA·rollback을
기존 격리 pilot 승인에 대조한다. 경로 제안 자체는 생성/권한 확장의 근거가 아니며 기존 helper를 몰래 writable로 바꾸지 않는다.

현재 trusted allocation custody producer·실제 device 정책/직접 우회 차단·API/worker/CRI 호출 경로는 남아 있다.
그 실제 producer를 current-head/native handler에 연결하고 scoped pilot system-manager 설치·manager/handler 재시작·단절/
clock·모든 generation/thread의 GPU 물리 반환·같은 LWS의 기존 중앙 비영 정산을 수용한다.
이후 지원 GPU 다중 노드 학습/추론·동일 offline 설치의 공식 사용자 여정 P2와 장애/복구/운영 P3·source 고정 전체 RC를
완결한다. Unknown·원래 Gap/누락 이력을 SQL/timeout/새 source로 해제하거나 소급 증명하지 않는다. 첫 배포판은 미완료다.
