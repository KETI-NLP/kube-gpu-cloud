# systemd 기한 설치와 재시작 복구

2026-10-04 KST, 개발 이력 v0.288, 기준 `d5ab72e`. 기존 runtime custody와 signed dispatch journal에
OS 기한 unit의 설치와 정리를 연결했다. 설치 응답을 잃어도 원래 InvocationID 관측을 보존하며, 성공 여부가
불명확한 설치를 다시 실행하지 않는다. 구현과 개발 호스트 CPU 진단은 아래 범위에서 수용하며 실제 pilot의
독립 allocation/fence/GPU 반환과 사용자 LWS 비영 정산은 아직 수용하지 않았다.

[최신 상태](status.md)와 [검증 기록](../evidence/systemd-deadline-install-v0288-2026-10-04.json)을 함께 읽는다.
package v0.263, 실제 제품 image v0.259, DB schema062는 유지한다. 이번 모듈은 그 image에 배포되지 않았다.

## 기존 저장과 권한 경계

[SystemdDeadlineInstaller](../../packages/agent/src/gpu_platform_agent/systemd_deadline_install.py)는 기존
[RuntimeDispatchAuthority](../../packages/agent/src/gpu_platform_agent/runtime_dispatch_journal.py)의 동일
owner process/RLock/flock lease와 [SignedDispatchJournal](../../packages/agent/src/gpu_platform_agent/boundary_journal.py)을
사용한다. SQLite schema/불변 trigger/EXTRA/fsync와 서명 domain/profile은 바꾸지 않는다. 기존 중앙 usage/release,
원장과 Credit에는 쓰지 않으며 별도 회계기·source 등록·ACK·새 저장 엔진을 만들지 않는다.

현재 permission/ownership과 원래 target/scope/boot를 검사한다. 신규 설치에는 원래 issued/start-before/expiry/deadline과
조회 이후의 clock 역행 검사를 적용한다. OS 신원 조회 뒤 provider 권한을 다시 읽어 철회가 성공 Receipt 또는 다음
native 효과로 넘어가지 않게 한다. 복구에 launch용 source/allocation/deadline의 긍정 값을 요구하지 않는 대신
그 값을 새로 부여하지도 않는다. 실제 production current provider와 writer가 동일 custody를 지키는 배포 연결은 남아 있다.

## 설치와 불명확한 결과

원래 DeadlinePlan의 고정 argv를 hash로 묶고 Dispatch를 먼저 내구 저장한다. `anchor` 설치의 원래 InvocationID를
Observation으로 저장한 뒤 현재성/기한/신원을 재검사하여 Receipt0을 남긴다. `timer`는 성공한 원래 anchor pin을
요구하며 typed OS readback까지 통과해야 성공한다. unit 생성에 임의 이름·argv·재기준화·교체 옵션은 제공하지 않는다.

| 보존된 이력 | 재시작 시 동작 | 원래 unit 정리 |
| --- | --- | --- |
| Dispatch 없음 | 현재 권한과 원래 시작 구간 안에서 신규 설치 가능 | 이름만으로 소유를 추정하지 않음 |
| Dispatch만 존재 | Unresolved로 거절하며 자동 재실행하지 않음 | 원래 pin이 없으므로 거절 |
| Dispatch와 Observation | 계속 Unresolved이며 재실행하지 않음 | 보존된 원래 pin과 현재 OS pin이 같을 때만 가능 |
| 성공 Receipt | Known 이력을 반환하며 native 효과 없음 | 원래 pin으로만 정리 가능 |

효과 뒤 권한 철회나 Receipt 저장/응답 유실이 있어도 Observation은 삭제하지 않는다. Observation 자체가 성공 결과,
물리 반환 또는 fence 권한은 아니다. timer를 정리해도 원래 Unresolved 설치 이력은 그대로 남는다.
Known 조회는 현재 permission/ownership/boot를 요구하지만 지났던 시작 구간을 새로 열거나 unit을 재생성하지 않는다.

기존 runtime create/start는 unit 이력이 있는 custody에서 두 성공 Receipt가 있어야 진행하며 정리 의도가 있으면
새 launch를 거절한다. 기존 unit 이력 없는 native journal의 replay는 유지한다. 기존 native lease intent/finish는
native operation에만 허용한다. 새로운 operation/Observation/DeadlineHelper를 모르는 **구형 reader는 이를 거절한다**.
저장 schema1 보존을 구형 image의 전방 호환성이나 rollback 허가로 해석하지 않는다.

## Helper 관측과 원래 신원 정리

helper는 새 실행 권한을 받는 것이 아니라 원래 관측된 timer pin과 연결한 fresh OS 읽기다. 정확한 helper InvocationID,
고정 ExecStart, active/success/exit0, 원래 절대 기한 이후의 종료 시각과 현재 timer/helper 신원을 대조하고
DeadlineHelper를 한 번만 보존한다. 재조회도 OS와 현재 권한을 읽으며 캐시를 반환하지 않는다.

stop은 보존된 각 role의 원래 InvocationID가 현재 OS와 같을 때만 Dispatch 뒤 정확한 unit 하나를 중지한다.
실패한 unit의 `reset-failed`도 같은 원래 InvocationID와 failed 상태를 확인한 경우에만 실행하며 그 조건과 argv를
Dispatch hash에 포함한다. global reset이나 이름만으로 정리하는 경로는 없다. 중지 응답 유실은 다시 Unresolved이고
반복하지 않는다. 중지 이후 OS 조회 불가는 선택 reset을 금지할 뿐 물리 반환을 증명하지 않는다.

`launch_gate()`는 두 성공한 **production** Receipt의 원래 pin으로 기존 RuntimeDeadlineGate를 만든다.
diagnostic·불명확한 설치·정리 이력은 거절하며 independent_deadline/provider 권한을 올리지 않는다.
실제 권한 있는 target 생성과 handler 연결 없이 이 factory를 사용자 GPU 실행에 사용할 수 없다.

## 검증 범위

[신규 시험](../../tests/test_systemd_deadline_install.py)은 설치 commit/응답 유실·32경쟁·재시작·원래 pin 손실/교체·
현재 권한 철회·마지막 OS I/O 중 철회·기한/clock 역행·helper fresh 읽기·정확한 실패 unit reset·production gate
factory·서명 replay 변조와 private 진단 key 재개를 검증한다. native OS 응답과 권한 provider는 로컬 시험용이다.

[기존 CPU probe](../../tests/systemd_deadline_cpu_probe.py)에 명시적인 `--install-journal-directory`와
`--lose-timer-receipt`를 추가했다. 최종 정상/유실 두 시험은 각각 개발 호스트 user-manager의 고유 unit3개와
서로 다른 process group의 CPU2개를 원래25초 기한으로 실행했다. controller 선종료 뒤 원래 key/target/plan/custody로
journal을 재개하고 pidfd2개 종료·helper 성공·Known 무재실행 또는 Unresolved 거절·원래 pin 정리를 확인했다.
설치 journal은 정상6/유실5건이며 helper/owned stop 이후11/10건이다. timer 유실 이력의 exit_code는 계속 null이다.
최종 정확한 unit6개는 not-found지만 이것을 GPU 반환이나 재실행 차단 권한으로 쓰지 않는다.

개발 호스트 CPU 진단은 synthetic binding/시험용 permission·ownership, diagnostic/WakeSystem=no이고 allocation/source/
independent-deadline flag는 false다. 실제 OCI Create/Start·node system-manager 설치·GPU·물리 반환·정산은 시험하지 않았다.
전체 회귀 실행과 최종 관련 수집/실행/통과 수는 검증 JSON을 기준으로 구분한다. 중간 시험 결과를 합산하지 않는다.

초기 실제 시도는 빌드 ELF의 group-write 모드 때문에 native 전 검증에서 거절됐고 unit/key/journal을 만들지 않았다.
새 private 빌드에0700을 적용했으며 키의 hex/raw 변환과 datetime/helper 관측 변수도 검토 중 보정했다.
sandbox에서 `/usr/bin/sleep` owner가 nobody로 보인 중간 factory fixture 실패는 실제 owner가 보이는 환경에서
재검증했다. 제품 owner 검사를 완화하지 않았다. 초기 실패와 중간 통과는 최종 수용 시험에 합산하지 않는다.

## 실제 pilot에 이어 적용할 작업

다음 P1-O3는 실제 allocation custody producer와 node handler를 이번 installer/current-head/native transport에
조립하고 전용 target에 배포하는 것이다. workstation1부터 현재 node/helper UID·boot·권한을 다시 대조한다.
기존 readOnly helper를 몰래 writable로 바꾸거나 전역 RKE2/containerd/advertiser 정책을 변경하지 않는다.
원래 승인 범위의 정확한 host child path/owner/mode·runtime root/bundle·비밀 전달·journal 지속성·system DBus mount/
호출 권한·config/reload 필요 여부·타 workload 영향·원래 pin rollback을 구현 산출물과 함께 비교한다.
구체 경로와 소유권은 아직 확정되지 않은 배포 입력이며 이 문서를 실행 허가나 새 host 권위로 사용하지 않는다.

실제 scoped system-manager 설치와 manager/handler 재시작·단절·기한/clock·원래 unit 복구를 먼저 수용한 뒤
GPU 직접 우회·모든 generation/thread의 물리 반환·같은 LWS의 기존 중앙 비영 정산·지원 GPU 다중 노드 학습/추론을
검증한다. 이어 동일 offline 설치물의 API/CLI/worker 사용자 여정과 P2 설치·복구, P3 배포/운영과 source 고정 전체 RC를
완결한다. 완료한 dev unit 설치나 같은 읽기/ACK/승인 질문을 다음 티켓으로 되풀이하지 않으며 첫 배포판은 미완료다.
