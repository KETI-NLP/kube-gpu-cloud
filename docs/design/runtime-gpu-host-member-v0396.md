# v0.396 원래 host 운영 enrollment/member 공급

## 계약과 구현

공급은 trusted 설치 API다. RPC가 builder/runtime/policy/lease를 선택하지 않는다.
이미 승인된 WorkloadBinding·allocation PLAN·start-before·원래 lease와 root 정책을 사용한다.
runtime.member_plan은 새 lease를 발급하지 않고 같은 원래 creator/daemon의 기존 enrollment plan을 조립한다.
설치 builder는 `(target, intent, *, creation_lease, gpu_host_runtime, gpu_kernel_policy)`를 받는다.
원래 설치 listener/native/launch/source/current/archive 자원으로 OriginalDaemonMember/Owner를 만들며
factory에 이 세 참조, handoff에 같은 lease와 gpu_managed=True를 생성 **전에** 넣는다.
생성 뒤 identity-pinned map 변경이나 기존 daemon/task 이동·root 장치 정책 자동 생성은 하지 않는다.

완전한 typed pair·같은 원래 creator/lease·managed=True·scope·정책 level2와 original parent inode를 검사한다.
이 검사는 allocation/fence/current provider가 아니라 deny-only 조립 검사다. 모든 중앙/native 정책은 남는다.
parent를 CID로 발견하거나 한 GPU mapping에서 보호 major 전체를 추정하지 않는다.
runtime/member의 기존 중앙 usage/release·원장·Credit·signed journal/outbox/claims를 그대로 사용한다.

## 실패·경쟁·재시작

원래 owner metadata와 기존 lease의 단일 builder 참조를 사용한다. 다른 계획/builder 재조립·참조 clear/교체를 거절한다.
같은 typed host gate는 원래 lease current에서 한 번 검사하며 양성 cache/fallback은 없다.
builder I/O 전에 attempted를 소비하고 반환된 member/source를
후검사 전에 보존한다. 실패 뒤 다른 builder/owner/lease로 재생성·자동 cleanup·adopt하지 않는다.
원래 입력 참조는 lock 전·후/host·lease·parent I/O 뒤 재검사한다. equal-policy 복제도 원래 참조가 아니다.
같은 member publication 뒤 policy 교체·source/current 소실·반환 뒤 host 소실은 거절한다.
metadata owner 재시작은 원래 plan/builder/member/source/lease/listener를 재사용한다.
이것은 전체 creator/parent/root/app/GPU 복구가 아니며 Unknown·예약/Credit/slot 해제 근거도 아니다.

## 승인과 실제 영향 범위

현재 사용자는 격리 pilot의 hostPID·AppArmor Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·read-only host root·RW platform-parent mount 조합을 승인했다.
같은 대상·영향 범위에 대한 승인을 반복 요청하지 않는다. 이 권한을 사용자 실행에 상속하거나 GPU allocation/fence/반환 권위로 해석하지 않는다.
이번 증분의 actual 작업은 기존 privileged RO helper를 이용한 FD census 두 번과 GET 확인뿐이다.
새 host Pod·mount·권한·node·BPF/GPU 효과·원장/Unknown 변경은 실행하지 않았다.
이후 실제 설치/효과 직전에는 원래 UID/boot/held resources와 영향 범위를 다시 확인한다.

## 실제 검증과 한계

[검증 JSON](../evidence/runtime-gpu-host-member-v0396-2026-10-07.json) SHA256
`bcfdec70d7835389f4167552e278e86d09fe1bc35ddba6ccff04dd6d2f673667`.

2026-10-07 KST, 기준 `2684cd9`/개발 v0.396/DB schema062.
trusted `runtime.member_plan`에서 원래 pre-CID lease/runtime/policy를 설치 builder에 전달하고
identity-pinned member 생성 전에 managed factory 쌍을 검사한다. 같은 creator/daemon/listener/source를
재사용한다. builder I/O는 한 번 소비하고 반환된 원래 자원은 후검사 전 보존한다. 재생성/채택/fallback 없음이다.
원래 parent inode·입력 참조·host/lease 현재성을 검사하고 검사 도중 변경 및 publication 뒤 equal-policy
교체도 거절한다. 중앙 usage/release·원장·Credit·원래 root/member claim/outbox/Unknown 보존이다.
원래 lease에 단일 builder 참조를 보존해 계획 재조립/교체/clear를 거절한다. 같은 host gate는 lease에서 한 번 검사한다.
새 lease/DB/table/키/회계기/positive current/driver provider/console 없음이다.
고정 source1,248·관련60파일 **2,308 수집/실행, 2,307 통과, 1 실패, 0 오류, 0 skip**다.
비중복 통과394/599/546/768·원래 네 Popen 모두 terminal·소스 전후 동일·934.399초다.
관련 회귀는 전체 통과하지 않았다. 실패 함수는 `test_actual_local_source_publishes_same_owner_and_post_mount_first_factory`이며 원래 실패를 보존했다.
부하 분리/Go 의존성 TEST 컴파일 cache만으로 관련 metadata 수명 실패가 해결되지는 않았다.
최신 실패는 prepared를 통과하고 finished-denied 관측에서 error가 나온 metadata 종료 단계다. 실제 GPU 효과의 증거는 아니다.
기존 control diagnostic과 단계별 원문 시험 결과를 대조하며 원래 실패를 보존한다.
최초 accept 검증 전 running lock이 잡히는 코드 경계는 확인했지만 이 실패의 원인이라는 증거는 아직 없다.
설치/단일 사례 통과로 이 source 실패를 덮거나 실제 클러스터 수용으로 올리지 않는다.
전체417파일 **10,442은 수집만**이며 전체 회귀 실행/통과0다. 예비/설치 수는 합산하지 않는다.
새 wheel-only721/721·unique721·제품 module366 새 prefix·개발 제품 bridge 없음이다.
fresh offline7제품/31의존성/27entrypoint/609payload·새 /tmp PG 공식 API/CLI/worker 재시작6/dump restore,
Ruff·format1,079·비증분 mypy533·보호63/11/45/native62/history 통과다.
실제 로컬 Go/store/pidfd/thread가 같은 managed 첫 factory/runtime/policy에 도달한다.
host/PID1/S1/배치 양성은 명시적 TEST이며 prepare_native는 GPU 효과 전 TEST 거절한다.
metadata owner 재시작은 같은 plan/member/source/lease를 보존한다. 전체 creator/parent/root/app 복구는 아니다.
actual GET 2026-10-07T00:39:07.441929+00:00·FD census 2026-10-06T22:38:14.201405+00:00·읽기 전용 exec2다.
원래 UID/boot/Ready2/privileged RO helper·pods/exec 권한·전후 metadata를 재확인했고 보존35DB/host/NET/RBAC/DB/Unknown 변경0다.
GPU FD owner는 workstation1 3/spark6·미독0·device major195/235/238 및195/500/503이다.
해당 표본에서 관리 parent 밖 기존 FD를 확인했다. 종료/이동/whitelist 없이 보존하며 이 표본을 현재 GPU allocation/fence/전체 반환의 증거로 해석하지 않는다.
새 공급 경로의 actual image/payload/native pair 배포·GPU 집행/철회/물리 반환/정산 수용은 아직 없다.
다음 **P1-O3 원래 source/launch metadata 수명 실패의 단계별 진단·보정·재검증**을 먼저 수행한다.
이후 운영 native-current/driver-FD provider와 전체 original owner/Owned parent/root/app 복구를 이어간다.
이어 actual GPU 집행/철회/race/restart/전체 반환→same 적격 중앙 비영 정산/지원 멀티노드→동일 actual P2 여정→P3 복구/RPO/RTO/고정 RC·최종 전체 회귀다.
첫 배포판 미완료·기존 승인 조합 반복 요청/Unknown timeout 해제/새 tenant/중복 회계기 없음이다.



시험 재현은 검증 JSON의 고정 source manifest·원래 네 Popen/JUnit·새 wheel-only prefix·private log SHA를 따른다.
관련/설치/전체 수집/예비 수는 서로 합산하지 않는다.
최신 source 실패는 prepared 이후 finished-denied 관측에서 error가 반환된 종료 단계다.
동일 source 단일 단계 진단은1통과이며 원래 fixture drain 뒤 기존 ControlFailure=null이었다.
이는 실패 재현/원인 확정이나 전체 관련 회귀 통과를 대신하지 않는다. 새 member 계약27통과는 관련 수의 부분집합이다. 최초 TEST RPC 누락 5실패/6통과와
두 번째 first=None assertion 1실패/12통과, managed 첫 factory 예비 1실패/16통과와 단독 probe1실패도 별도 보존했다.
기존 compiler의 managed OCI/FD-export 정책으로 바로잡은 단독 probe1통과는 최종 관련 수에 합산하지 않는다.
최초 고정 source 관련2302 중2301통과/1실패와 설치715 중710통과/5실패도 별도 보존했다.
관련 실패는 공유 TEST libsystemd getter restype 변경 뒤 path가 bytes 대신 pointer로 기록된 순서 의존성이었다.
같은 설치물 진단에서 정상 원문 응답을10.058/11.358/16.941초에 관측했고 세 사례 모두 통과했다.
여러 metadata 왕복을 포함하는 TEST 관측 cap10→60초와 full-factory TEST client30→기존 허용60초를 구분해 조정했다.
제품 native metadata5초·RPC 허용범위·권한/deadline/CAS/Unknown은 그대로이고 짧은 .1/.25초 실패 시험은 보존했다.
이후 동일 source 관련2304는2303통과/1실패, 설치717은717통과이며 합산하지 않았다.
실패 위치는 GPU 효과 전 TEST prepared 관측 assertion이며 원래 상태 값이 남지 않아 error/10초 초과를 단정하지 않는다.
같은 source 단일 진단1통과와 Go cache 환경변수 누락 setup1오류도 따로 보존했다.
TEST prepared 관측도10→60초로 맞추고 지연/유한 대기/즉시 오류/예상 오류 네 읽기 전용 회귀를 추가했다.
모듈 연속 실행과 짧은 private basetemp를 사용하며 제품 Unix socket/custody/native/RPC/deadline 조건은 바꾸지 않았다.
긴 TEST 경로의 별도 대규모 setup 오류 실행도 원래 네 Popen terminal/JUnit로 보존하고 최종 수에 합산하지 않는다.
이전 /tmp/gp396release.G18hBtru source2308 중2307통과/1실패와 설치721/721, 같은 실패 사례 단일1통과도 별도 보존했다.
이 이전 실행의 실패는 GPU 효과 전 TEST prepared 관측 위치이며 원래 상태 값/정확한 원인은 미확정이다. 최신 실행의 metadata 종료 실패와 구분한다.
긴 TEST 경로 실행은2308 case 보고 중2104통과/204setup오류이며204건 모두 AF_UNIX 주소 길이 오류다.
최종 실행은 모듈 연속/짧은0700 tmp와 TEST Go locked-dependency build cache로 반복 컴파일만 줄이고 cohort 부하를 분리했다.
각 ELF/프로세스/소켓/lease/원문은 새로 만든다. current/host/driver/권한은 캐시하지 않으며 metadata5초/native/RPC/Unknown은 유지한다.
허용된 TEST 상태 이름만 기록하는 진단은 원래 검사/실패 결과를 바꾸지 않는다.
getter는 message 생존 중 c.string_at으로 원래 path bytes를 기록하며 prior-watch 두 순서 회귀를 추가했다.
설치 case 교차 실행이 모듈 fixture를 반복 컴파일해 검증 실행기를 모듈 연속 순서로 바로잡았다.
그 원래 네 pytest는 새 효과 전 실제 Go 컴파일 준비 경계만 확인해 SIGINT로 최종화했고 original Popen exit2를 모두 관찰했다.
715 수집 중269 case 보고/264통과/5실패인 그 중단 실행은 완료·통과로 승격하지 않으며 GPU/host/Unknown을 정리하지 않았다.
예비 응답 관측·수집·중단 수를 최종 수에 합산하지 않는다. 제품 권한 완화/type-ignore 없음이다.
보존35DB는 시작/migrate하지 않았다. offline journey는 새 /tmp PG이지 실제 managed DB/GPU 수용이 아니다.


## 다음 필수 작업

현재 관련 회귀의 원래 source/launch metadata 수명 실패를 단계별로 진단·보정·재검증한다.
그 뒤 운영 native-current/driver-FD provider와 전체 original owner/Owned parent/root/app 복구를 연결하고,
이미 승인된 격리 pilot의 현재 대상/권한/영향을 확인한 뒤 실제 GPU 집행/철회/race/restart/전체 반환을 검증한다.
같은 적격 중앙 비영 정산·지원 멀티노드→same official offline actual P2 여정→P3 복구/RPO/RTO/고정 RC와 전체 회귀를 따른다.
