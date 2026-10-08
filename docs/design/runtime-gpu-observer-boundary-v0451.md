# v0.451 — original observer의 기존 pre-pin 배치·session 종료 경계

기준 `c43c93b4faa2d588f544a08e585e7796ed55a46a`/개발451/schema062.
[현재 상태](status.md)/[검증](../evidence/runtime-gpu-observer-boundary-v0451-2026-10-08.json). 실제 제품435/node436은 보존 이력이다.

## 새 root 예외 없이 기존 시작 경로 연결

기존 `OriginalGPUHostRuntime.start`는 `parent→creator→creator_handle→daemon→owner` 순서다.
`OriginalGPUHostInstaller`는 자식이 없는 새 single-thread installer SELF만 PID1의 새 scope에 배치한다.
그 **이후** 원래 creator pidfd/cgroup/namespace를 고정하고 같은 cgroup의 daemon 자식을 시작한다.
이미 pin한 creator/foreign task를 이동하거나 재시작·발견·adopt하는 경로가 아니다.

따라서 공식 v3의 original observer는 기존 managed parent 안에 있다. 앞450의 우려는 이 전제가
driver에 명시적으로 강제되지 않았던 조건부 위험이다. 별도 observer를 만들거나 root BPF 예외를
확대해야 한다는 결론이 아니다. 이번에는 기존 경로의 전제를 driver에 연결했다.

`OriginalGPUHostAdmission.observer_current`는 같은 original owner/admission/runtime/creator,
S1 host plan·정확한 creator group·동일 daemon group·원래 parent/creator cgroup handles를 검사한다.
기존 owner current/host admission/PID1·invocation readback을 검사 전후 재사용한다.
driver는 그 exact typed admission을 pin하고 native 함수 호출 전후 검사한다.
경계 밖 creator·다른 admission·닫힌 owner·교체된 birth/group은 관측자가 될 수 없다.

root 프로그램/컴파일러/native SQL/key는 변경하지 않았다. 기존 managed ancestor branch가 열기
경계이며, 이 readback 자체가 실제 root attach·할당·fence·반환 권위인 것은 아니다.
actual v3 설치에서 원래 parent inode와 root program custody를 함께 수용해야 한다.

## session 외부의 FD·VMA와 불확실 종료

`observer_idle`은 SAME SELF의 모든 task를 bounded sweep한다. leader birth와 각 task birth/cgroup,
전체 task 목록을 대조하고 모든 FD의 실제 rdev·기존 `device_mappings`의 실제 file-backed VMA를 검사한다.
thread-private table·닫힌 FD 뒤 mapping도 포함한다. 보호 device가 남거나 읽기 실패/초과/경쟁이면 deny다.
FD/args/environ/메모리 contents를 읽지 않는다. 결과는 없음-as-return 증거가 아니라 negative gate다.

SELF의 `listdir(fd-directory)`에는 자신의 열렸다가 닫힌 listing FD가 포함되는 것을 실제 로컬에서 확인했다.
FileNotFoundError를 무조건 skip하는 대신 `scandir` context에서 listing FD를 유지하며 entry를 검사한다.
실제 FD/task 소실이나 mapping 실패는 여전히 deny한다. 이 보정은 불필요한 자기 실패를 없애지만
의심스러운 소실을 정상 반환으로 바꾸지 않는다. 같은 task snapshot 중의 thread 변화는 실패다.

driver는 session 전과 종료 후 idle을 검사한다. active NVML 조회 중에는 자기 driver FD를 빈 것으로
요구하지 않으며 원래 신원/current gate는 계속 검사한다. 기존 full-host admission/end census는 유지한다.
원래 shutdown이 실패하거나 종료 뒤 idle을 확인할 수 없으면 `session_uncertain`을 latch한다.
같은 원래 driver의 다음 init/query는 deny한다. 원래 cleanup 함수만 한 차례 추가 호출할 수 있고
reconnect/reset/regrant·대체 library/session·claim 해제는 없다. 원래 slot을 보존한다.
init/query 중 current 상실에도 원래 shutdown을 사용한다. 이미 committed된 signed raw 복구는
기존 별도 경로로 가능하며 새로운 관측·시각·긍정 fact를 만들어내지 않는다.

## 증거 수준과 승인 영향

새 TEST는 기존 real local pidfd/child/S1와 TEST PID1/placement를 구분한다. 실제 SELF FD lifetime
검사는 로컬 proc를 사용하고 VMA positive는 명시 TEST다. driver ABI ELF도 명시 TEST다.
creator/daemon group 교체·birth/admission/closed·worker 재호출·protected FD/private FD/VMA,
읽기 실패/소실/경쟁·unknown shutdown latch·current 상실·32 serialized query를 관련 회귀로 검사한다.

같은 실제 cluster/system namespace/node/boot/helper/API와 exec 권한을 확인한 뒤 원래 helper에서
최신 SELF FD/VMA 함수가 성공했다. 기존 node436 의존성을 사용하는 standalone reader다.
node exec1·NVML/driver calls0·root/member attach0·host/service/resource/credential/DB/Unknown 변경0이다.
새 observer·daemon·capability·NET 권한·Secret 목적지를 만들지 않았다. 동일 승인 범위 재질문 없음이다.
이 actual 읽기는 공식 original placement/root device access·중앙 current authority·GPU 반환/정산의 수용이 아니다.

보존 SQL001..062/uv.lock·원본11/동결45/native62·역사 원문과450 private162를 검증한다.
보존35DB를 시작/migrate/접속하지 않고 related DB 시험은 새 /tmp PostgreSQL만 쓴다.
기존 중앙 usage/release·원장·Credit·현재 권한/CAS/멱등/불변 이력/원자 회계·감사는 바꾸지 않는다.

## 최종 시험과 다음 필수 구현·시험

고정1,361·신규29·관련28파일 source/새 offline prefix 각각1,064 수집/실행/통과·fail/error/skip0이다.
각 original6 Popen terminal/JUnit·case ID를 확인한다. Ruff/format1,197/mypy583·7제품31잠금 의존성 offline 설치를 검증했다.
전체478파일12,769은 수집만·최신 전체 회귀 실행0이다. TEST dependency/scripts bridge를 공식 P2 사용자 여정으로 표시하지 않는다.
SELF listing FD 결함을 발견한 예비 original6 process씩은 terminal이다. exact TEST10개만 SIGINT했고
source699/installed622 partial 실행을 최종 수에 합산하지 않는다. 실제 workload 신호0이다.

완료한 로컬 observer 경계나 ALL capability probe를 다시 티켓으로 만들지 않는다.
다음은 **공식 v3 original pre-pin 배치와 현재 중앙 적격/독립 source 출처·원래 root/member 집행의 actual 수용**이다.
지원 GPU에서 NVML init/query/shutdown·철회/재시작/부분/종료 후, contextless VMM/queued DMA와
full allocation 반환을 검증하고 same LWS 비영 중앙 정산·수용 receipt/CAS claim lifecycle·멀티노드까지 잇는다.
그다음 same P2 offline TLS/분리 DB/migrate-owner bootstrap-check/API·CLI·worker 여정,
P3 운영·장애·복구/RPO/RTO/RC·고정 RC 전체 회귀다. 첫 팀 배포판은 아직 미완료다.
