# v0.420 — 실제 설치 조건 대조와 원래 입력 신원 고정

기준 `95e1cccc34d30258d9596df11c935f06c64f8252`/DB schema062.
[현재 상태](status.md)/[필수 티켓](../handoff/sol-development/04-remaining-work.md)/
[검증](../evidence/runtime-gpu-host-input-identity-v0420-2026-10-08.json).

## 실제 환경과 승인

같은 격리 pilot의 subject `user-25cp2`, cluster/system/product namespace, 두 node UID·boot·Ready,
원래 toolkit helper/RO host mount와 API Deployment/Pod/image350 신원을 현재 재검사했다.
hostPID·AppArmor Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root·RW 정확한
platform-parent의 기존 승인을 재요청하지 않았다. 이번 실제 영향은 Kubernetes metadata GET과
원래 helper를 통한 두 host의 read-only metadata exec다. 자격/키 원문은 출력·보관 자료에 넣지 않았다.
실제 host/cluster 객체 mutation·GPU 효과·managed DB/제품 API 접촉은 모두0이다.

두 실제 NRI socket이 존재한다. workstation boundary-observer parent에는 기존 source directory9개가
있고 Spark에는 해당 parent가 없다. 두 host의 runtime-custody/daemon-supply 경로는 부재다.
이름/존재/inode/owner/mode만 읽었고 key/registration/outbox 원문이나 foreign GPU FD는 읽거나 변경하지 않았다.
socket/디렉터리 존재·부재는 allocation/fence·물리 반환·정산 증거가 아니다.

기존 사용자 project namespace UID와 현재 LWS0를 확인했다. 격리 system namespace의 구형 S1
SA/ConfigMap/DaemonSet 및 cluster-scoped Role/Binding의 정확한 이름은 없다.
처음 Role/RoleBinding/Job 조회는 사용자 project namespace 표본이다. 이를 원래 trial로 바꾸어 설명하지 않는다.
원래 target의 `gpu-platform-pilot-trial-v0201`/UID486d981e-c04b-4fc2-b7f7-6dfc127aa2c0를
별도로 대조했고 그곳의 구형 Role/RoleBinding/Job3개도 없다. 이 metadata 조회는
complete manifest/원래 CREATE response/journal proof가 아니다. live7 이력을 legacy8 Known으로 보충하지 않았다.

## 등록과 실행의 조건을 분리

실제 구현을 대조하면 관측 source 등록 API 자체는 현재 admin·project·revision CAS·멱등성·원자 감사/
불변 등록 이력을 요구한다. Credit 예약이나 현재 LWS를 등록 API의 추가 조건으로 검사하지 않는다.
반면 사용자 LWS용 `nri_live_registration`은 현재 같은2 Pod/LWS graph를 묶으며,
GPU member의 기존 중앙 준비도 같은 적격 실행과 현재 ownership/permission을 요구한다.
이는 코드 분석이며 이번에 실제 제품 API에 새 source를 등록한 수용 증거가 아니다.

legacy8 초기 node metadata 설치는 CID/LWS 이전 조건과 구분한다. 하지만 node 관측 credential이나
300초 canary/metadata CREATE만으로 사용자 LWS용 source·signed first/restore custody를 대신할 수 없다.
현재 실행 없이 gate만 채우는 무관한8 객체나 새 key/journal을 만들지 않았다.
기존 tenant의 CreditExposureUncertain/Unknown은 v418의 마지막 실제 제품 API 증거이며 이번 fresh 조회가 아니다.
이를 추가 host capability로 해결하거나 hold amount0/404로 적격 반환을 추정하지 않는다.

## 재현한 결함과 구현

v419 설치 조립의 `_snapshot`/policy 비교는 일반 Python equality를 사용했다.
수정 전 새9 시험은1통과/8실패다. True→1 변경, equal-but-distinct pin/clock/opener가
current 검사에서 거절되지 않았고 외부 `__eq__`도 실행됐다. 이것은 local TEST 재현이며
실제 GPU 실행/권한 상승을 수행하거나 증명한 것이 아니다.

모든 policy 항목을 하나의 재귀 snapshot에 묶는다. dict/list/tuple과 scalar의 정확한 타입을
보존하고 dict key는 exact str만 받는다. opaque port/pin은 원래 object identity를 먼저 비교한다.
동시에 원래 reference를 보존해 object ID 재사용을 막으며 external equality를 권위로 호출하지 않는다.
기존 객체의 current·original lease loss/COMPLETE host·pin/inode·중앙 I/O 전후 검사는 그대로 유지한다.
새 snapshot은 설치 입력 변경을 거절할 뿐 host/native current provider나 allocation/fence 권위가 아니다.
source/key/journal/회계기·DB schema·기존 사용량/release/원장/Credit 경로 변경은 없다.

신규14건은 사전4 치환 거절, nested exact type4, 외부 equality 미호출, reference lifetime,
잘못된 key2, 중앙 I/O 중 bool/equal pin 변경2다. 기존 부분 보존/경쟁/metadata owner 재시작도 함께 시험한다.

## 검증 수준과 남은 조건

고정 source1,289·관련10파일 source346 수집/실행/통과·192.759초와 같은 소스의 새
offline7제품31의존성 prefix346 수집/실행/통과·191.348초가 통과했다.
신규14 양쪽 통과·사례 동일·원래4 Popen씩 terminal/JUnit·실패/오류/skip0이다.
제품 module379는 새 prefix에서 import했다. TEST dependency site/peer repository import는 남으며
all-child wheel-only나 공식 offline API/CLI/worker 사용자 여정 재실행을 주장하지 않는다.
전체439파일11,125는 수집만이고 전체 회귀 실행/통과0이다.
Ruff/format/비증분 mypy550·source1,289/626payload·lock export/hash를 대조했다.
SQL/lock63·원본11·동결45·native62·원래 live7 signed history 및 직전 private157 reference를 보존 검증했다.
보존35DB 접촉0이며 중앙 API 시험의 PostgreSQL은 새 `/tmp` fixture다.
이번 private reference86개를 검증 자료에 고정한다. 문서 검증/감사 script의 별도 reference는
이 집합과 겹칠 수 있으므로 단순 합산하지 않는다.

첫 새 TEST 삽입 위치 오류는 수집 오류1/실행0이며 XML을 보존했다. 수정 전9건과 예비35 통과를
최종 수에 합산하지 않는다. 기존 v419 pre-builder 거절도 별도 원래 fixture12회 조사에서는
재현하지 못했다. 이번 equality 결함이나 후속 green을 그 최초 거절의 독립 원인 증명으로 바꾸지 않는다.
제품 gate 완화·기존 원문/Gap 삭제·Unknown 재효과는 없다.

다음 P1-O3는 공식 실제 installation 입력/원래 source·admission/S1와 signed first/restore custody를
현재 builder/service·canonical CNI/native OS에 공급하는 연결이다. node 초기 설치와 current user
LWS 조건은 분리하되 live7/legacy8 의미를 합성으로 교체하지 않는다.
이후 실제 daemon/whole-owner 소실·GPU 집행·전체 반환·적격 기존 중앙 비영 정산·지원 멀티노드,
같은 actual P2→P3/RC·최종 전체 회귀가 남는다. 현재 API image350을 확인했으며 node capsule416은
직전 수용값이고 이번 manifest 재검사는 아니다. 새 wheel rollout도 아니다.
첫 팀 배포판은 미완료이며 같은 host 승인은 재질문하지 않는다.
