# 원래 실행창 사전조건과 자기 VMA clone 수명 제공자

**후속:** [설치 제품의 실제 자기 CPU VMA clone 수명 검증](owned-vma-clone-actual.md)을 완료했다.
아래의 실제 미검증/미설치는 구현 시점 이력이며 원래 source/S1/callback·물리 권위는 여전히 미수용이다.

2026-10-23 KST · 기준 `0ae5067` · v0.829 후속 · schema064.
[검증](../evidence/owned-vma-clone-lifetime-2026-10-23.json) · [직전 실제 단일 VMA](owned-rm-map-direct-actual.md).

## 현재 원래 실행창의 읽기 전용 확인

완료 runtime parent의 현재 주체/cluster/namespace·Secret UID/body·core4 Deployment UID/spec/Ready,
같은 reader SA와 그 **원래 binding**의 LWS·StatefulSet·Pod를 확인했다.52명령 exit0이며
LWS API 부재·해당 namespace의 StatefulSet0/Pod0·reader 만료(`2026-10-22T14:14:59Z`)다.
이는 실제 native 프로세스/원래 kernel FD나 S1 owner의 부재·물리 반환/fence를 증명하지 않는다.
이번 조회에서 적격 원래 보유 객체/Close를 확보하지 않았으므로 숫자 UID·옛 journal만으로
관측기를 재구성하거나 arm하지 않았다. 원래 Unknown/Credit/slot은 그대로 두었다.

parent의 **논리 plan identity**는 `0a63e6d2d1ecc9b0736fc3c933c0321beeb663c83abd361c50b2e286b14b5d21`,
완료 head는 `026a3f427e946042f12e016d02d60eaf66abdcb9d8ff87f18cdba0c4bf079e41`다.
해당 file 전체 SHA는 `f69f6ecf1c958a0d3ce627e1833c5cd8a5a8eb7ac4bbccdc4b1725d2e452a799`이며
자기 `plan_sha256` 필드를 제외한 canonical digest와 혼동하지 않는다.
기존 reader ID/group/LWS/namespace/SA binding을 다른 실행으로 바꾸거나 같은 만료 토큰을 재사용하지 않았다.
TokenRequest·Secret/CAS·API rollout·DB/GPU·source365 자격/원문 반출0이다.
typed getter/worker 상태 필드의 두 private wrapper 오류와 최초 논리/file SHA 혼동은 보존했고,
공식 getter/원래 API desired·worker original 상태 및 semantic digest로 대조했다. 제품 gate 완화0이다.

## 독립적으로 구현한 필수 clone/open 수명 경로

직전 실제 성공은 **단일 자기 VMA**이며 clone/open·외부 별칭의 수명은 미확인이다.
[공개580.178.04 mmap 구현](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/kernel-open/nvidia/nv-mmap.c)은
VMA 복사/분할의 open과 close·지연된 backing 해제를 구분한다. 부모 VMA/Root 정리를
모든 별칭의 종료로 올리지 않기 위해 고정 단일 fork 실험을 준비했다.

`runtime_rm_vma_clone.OwnedVMAClone`은 정확한 기존 `OwnRMUserMapping` 객체만 받는다.
임의 PID/FD/주소/길이/명령·workload callback을 받지 않는다. 같은 부모 PID/native TID·현재성·
원래 mapping Python 객체를 고정한다. fork 전후 객체 재채택이나 원래 observer actor의 복구 API가 아니다.
두 번의 `/proc/self/task` 확인으로 다중 스레드 프로세스와 늦게 생긴 thread를 거절한다.
부모 mapping은 child Ready 전의 모든 current 검사 전후에 살아 있어야 하며 child도 상속 상태를
확인한 뒤에만 고정 `R`을 보낸다. 이 Ready는 kernel VMA/backing 신원 증명이 아니다.

부모 매핑 객체에 한 번의 clone 시도를 **pipe/fork 효과 전에** 소비한다. 새 wrapper도 그 시도를
재생성하지 못한다. 원래 fork 반환 PID만 보유하고 원래 pidfd·FD inode/shape/CLOEXEC를 확인한다.
음수/bool/잘못된 fork 결과는 보유 전에 거절하므로 `waitpid(-1)`로 다른 자식을 수거하지 않는다.
자식은 자기 protocol pipe만 다루고 고정 종료한다. 부모의 RM 객체 메서드·명시 GPU ioctl·
데이터 접근·사용자 코드 실행은 없다. 상속한 다른 FD/VMA의 kernel 종료 효과는 없다고 주장하지 않는다.

고정 순서는 **fork/Ready·자식 생존 → 부모 VMA/원래 token Unmap/root/FD 정리 → 자식 생존 확인 →
고정 release → 원래 자식 exit86·단회 wait → protocol FD 정리**다.
정상 종료와 소유 정리를 확인해도 callback·전체 alias/backing·GPU 완료·physical/accounting은 false다.
`runtime_rm_vma_probe.probe(..., clone=True)`로 명시 opt-in하며 기본 False와 기존 NO_MAP/단일 VMA 경로는 유지한다.
관측기의 다중 스레드 actor에서 fork하지 않고, 향후 자격/원문을 싣지 않은 전용 작업자에서만 실제 적격성을 확인한다.

## 실패·경쟁·재시작 경계

fork·release·close·wait는 효과 전에 소비하고 응답 유실을 반복하지 않는다. 같은 PID/TID만
원래 소유 IPC를 정리할 수 있다. IPC 정리는 mapping callback의 재승인/불변성과 분리해 원래 부모 PID/TID와
소유 FD를 검사한다. 변경 가능한 표시 PID가 아니라 별도로 보유한 원래 fork receipt로만 wait하므로 다른
자식을 수거하지 않는다. 현재 권한 상실 뒤에도 원래 소유 정리는 가능하지만 성공 probe는 반환하지 않는다.
FD 교체·unknown identity를 닫거나 PID census로 대체 자식을 채택하지 않는다. pidfd 생성/단회 wait가
실패하면 불확실/cleanup incomplete를 보존한다. Test 포트가 가진 원래 child receipt의 시험 정리를
제품의 발견/복구 기능으로 옮기지 않았다. whole process 재시작·상속 객체로 시도를 재개하지 않는다.

정리 대기는2초로 제한하고, 자기 원래 pidfd의 SIGKILL이 필요하면 **실패**로 보고한다.
이 timeout/exit는 Unknown·예약·Credit·slot 해제와 무관하다. 강제 종료나 partial 정리는 성공
보고를 만들지 못하며 닫힌 객체의 재호출도 효과를 반복하지 않는다. 부모 조기 close·mapping 교체·
foreign PID/TID·부분 pipe 생성·fork/wait/release 응답 유실·pidfd 실패·늦은 thread를 시험했다.

## 실행한 시험과 실제/로컬 구분

보정 후5개 전체 TEST 파일 **270수집/270실행/270통과**(신규39/기존231),810phase·JUnit1.726초,
원래 pytest/driver exit0·실패/오류/skip0·경고2다. 실제 로컬 OS pipes/fork/pidfd와 **TEST mapping**을
사용한다. 실제 GPU VMA clone·NVIDIA callback·새 source/S1/Raw COMMIT/archive/ACK 수용이 아니다.
Ruff/format5파일·mypy3모듈 통과·시험 전후source4106/도구161 동일·DB fixture/실제DB 호출0다.
전체 프로젝트 수집/실행0·새 모듈의 실제 설치/cluster GPU 작업0이다.

그 전에9개 전체 파일393수집/393실행/393통과(1179phase·JUnit626.956초·원래 exit0)로
기존 VMA callback·로컬 S1/응답 유실/holder 경계를 회귀했다. 검토에서 fork 직전 current callback의
부모 close 경계를 추가로 보강했으므로 이 **보정 전393을 최신 소스의 통과로 합산하지 않는다**.
중간268통과 뒤 IPC 정리의 mapping admission 의존과 표시 PID 변조도 보강했으며268을 합산하지 않는다.
후보124는123통과/1실패(다음 open이 특정 FD를 재사용한다는 TEST 가정)이며 dup2로 정확히 교체하도록
보정했다. 후보138/145도 보존/합산0이다. 최초 실패 시 자기 정리/child 종료를 소급 성공 처리하지 않는다.

읽기 감사 `/tmp/gp-vma-original-s1.n3rtkhSK/audit-result.json`
SHA `65f19fa38e23f6ec701571ca7c9afda63b1f0d69fb1269b55b63411144240e51`는59참조다.
최종 시험 감사 `/tmp/gp-vma-clone.AiSQjwGN/audit-owned-cleanup.json`
SHA `cc907ed60f54a8aa84fa13be673455d105ba8be0bd8f52a257ef6b6c11a24282`는94참조와 앞선 감사를 결속한다.
중간268 감사 `audit-result.json`/`f84016bcbc746a425961cedb92263dc6995fc0e614f49b3da882547666133983`·
71참조도 보존했다. 새 감사의 최초 출력명 충돌은 기존 파일을 덮어쓰지 않고 별도 출력명으로 검증했다.
SQL001..064·uv.lock·원본11·동결45·기존 source/서명 Raw/Gap·보존35DB를 보존했다.

## 다음 필수 개발·실제 시험

P1-O3/R2의 원래 source/S1/내구 Raw 연결은 **미완료**다. 만료 reader 갱신이나 standalone helper
통과로 이를 대체하지 않는다. 현재 권한·적격 원래 보유 객체/독립 allocation/fence 또는 구체 위험 분리와
정확한 새 산출물을 대조해 유효한 prospective 실행창을 확보한다. 새 source가 과거 Gap을 증명하지 않는다.
그 원래 window에서 arm 뒤 새 file birth·mmap/clone/open/close를 실제 수집하고 같은
사용자/source/epoch/holder·native seal/Raw COMMIT·archive/head/ACK/유실/재전송/current에 결속한다.
새 clone 제공자는 미설치이며 기존 ARM890을 새 코드로 relabel하거나 완료 중앙 mode/CPU CAS를 반복하지 않는다.

이어 적격 전체 backing·GSP end/fence→같은 실제 LWS/GPU 비영 중앙 정산·지원 다중노드→
P2 동일 설치 사용자 여정→P3 공동 복구/동시·in-flight·최종 전수/runbook/RC다.
별도 source·회계기·상태 권위·SQL/API는 추가하지 않았으며 **첫 배포판 미완료**다.
