# v0.432 정식 host cgroup/TLS 환경과 실제 metadata 수용

기준 `bf7356e25a086421b0d4924ad3a5fcde79bf289a`/schema062.
[검증](../evidence/runtime-host-environment-v0432-2026-10-08.json)을 따른다.

## 계약과 기존 경로

새 `gpu-platform-original-gpu-host-environment/v1`은 닫힌 trusted 설치 envelope다.
키는 `profile`, 기존 v4 `startup`, `cgroup_view`뿐이다. incoming Pod/HTTP/provider 입력이 아니다.
`cgroup_view`는 독립 설치자의 원래 PID1 namespace `[device, inode]`, boot UUID, manager ELF SHA256이다.
boot와 manager는 같은 startup 선언과 일치해야 한다. metadata를 현재 owner/custody로 채택하지 않는다.
기존 startup v1/v2/v3/v4 wire·S1/CAS/hash chain·중앙 usage/release/원장/Credit 경계는 유지한다.
새 journal/source/key/회계기나 migration은 없다. 기존 `OriginalCgroupView`를 그대로 재사용한다.

명시 `--serve-bootstrap-host PRIVATE_ENVELOPE`만 이 환경을 적용한다.
owner-only bounded JSON을 detach/검증하고 현재 HTTPS subject/access·cluster/node/ns UID·boot/Ready를 먼저 검사한다.
그 뒤 원래 invoking thread의 cgroup namespace FD와 독립 PID1 namespace FD를 잡아 진입한다.
같은 boot/manager/hash·namespace type·다른 mnt/pid/user/net view·root·필요 시 SYS_ADMIN을 검사한다.
진입 후 기존 `_configured`가 자신의 concrete bootstrap port로 다시 검사하고 writable S1/manager/runtime을 만든다.
전후 두 read-only bootstrap 검사에 callback/provider나 새로운 권위가 들어오지 않는다.
기존 poll 중 view도 재검사한다. 원래 runtime/worker·host/manager/journal 정리 이후 같은 held FD로 복원한다.
정리 예외도 view 복원을 건너뛰지 않는다. 복원 실패는 거절이지 owner 재채택/반환 권위가 아니다.

`--inspect-bootstrap-host`는 namespace 진입/자격 파일/네트워크 없이 원래 S1을 읽는다.
`--stop-node-parent-host`는 v4/execution null과 원래 Known/Exited0/exact empty parent 전제를 유지한다.
원래 readonly S1 custody → writable CAS → 같은 original recovery/job engine을 사용하고 view를 복원한다.
Owned 정리는 새 Kubernetes admission/token을 요구하지 않는다. Unknown·pending job을 재시도하지 않는다.
legacy 명령과 GPU parent의 전체 graph/member/head·중앙 Owned·creator job 전제를 완화하지 않는다.

## 고정 TLS 목적지

기존 bootstrap credentials에 선택적인 canonical literal `connect_address`만 추가했다.
DNS 이름/공백/비정규 IP/scoped IPv6/unspecified/multicast는 I/O 전에 거절한다.
일반 호출자가 아니라 trusted 설치자가 승인된 목적지를 공급한다. 기존 bootstrap config hash가 이를 pin한다.
공통 `PinnedHTTPSConnection/Handler`는 socket 목적지만 바꾸고 원래 URL·HTTP Host·SNI·hostname/CA 검증을 유지한다.
proxy tunnel·ambient proxy·redirect를 허용하지 않으며 DNS/hosts/host 설정을 수정하지 않는다.
기존 observation relay는 계속 loopback-only다. credential-check의 기존 내부 import alias도 보존했다.
TLS/scope/view 준비 성공은 allocation/fence/physical release/settlement 승인이 아니다.

## 최종 로컬 시험

고정1,316·관련13파일 source/새 offline7제품31의존성 prefix 각각 **363 수집/실행/통과**·신규42 양쪽 통과다.
원래4 Popen씩 모두 terminal·raw ID 동일·48.814/48.822초·실패/오류/skip0이다.
635payload/module380·별도 -I import·Ruff/format1,152/mypy559·보호63/11/45/native62/history·v431 private321 통과다.
TEST dependency/peer bridge는 남으며 all-child wheel-only 공식 여정 수용은 아니다.
전체457파일 **11,607은 수집만**·전체 실행/통과0·공식 P2 사용자 여정 재실행0이다.
신규 시험은 닫힌 입력·사전 admission 거절 무효과·readonly Unknown 보존·Owned abort/정리 예외/복원 순서를 검증했다.
실제 loopback TLS에서 SNI/Host·잘못된 hostname/CA·redirect/proxy·relay loopback 경계를 확인했다.
기존 view FD/fork/thread/interrupt와 S1 경쟁·재시작·Unknown/Owned 회귀도 포함한다.
예비154/158·TEST 잘못된 API 경로4 실패, 전체 수집 import 실패, stdlib 타입 주석/driver import 경로 교정을 따로 기록했다.
42 예비 통과와 교정 전 capsule은 최종 수에 합산하지 않으며 교정 전 capsule은 실제 설치하지 않았다.

## 실제 pilot 결과와 영향

효과 전후 같은 cluster/두 node UID·boot/Ready/helper·namespace/주체·API350를 대조했다.
workstation1 원래 PID1 cgroup namespace `(4,4026531835)`를 독립 기존 RO helper에서 먼저 읽고 고정했다.
같은 승인 hostPID/Unconfined/SYS_CHROOT·SYS_PTRACE·SYS_ADMIN/RO host/exact parent RW 조합의 임시 Pod 하나다.
privileged/hostNetwork/SA token/GPU resource는 사용하지 않았다. 해당 Pod UID만 Rancher `10.1.92.12/32:443`에 연결했다.
자격은 같은 격리 system namespace의 임시 private emptyDir만 사용했다. host token 파일은 만들지 않았다.
고정 최신635 payload/27 entrypoint/image를 새 hash leaf에 한 번 설치했다. 기존/부분 leaf는 보존했다.
임시 driver setns·DNS/hosts mount·host 파일/namespace 설정 변경은 **0**이다.

정식 host CLI는 실제 metadata 준비 응답1·exit0이다. invoking view `(4,4026534123)`로 복원하고 다른 namespace도 유지했다.
같은 원래 supervisor held pidfd TERM1 → 제품 원래 Owned daemon Exited0·새 S1 Unknown false다.
token 경로를 제거한 상태에서 정식 host parent cleanup exit0·원래 StopUnit1/JobRemoved done·view 복원을 확인했다.
원래 parent/creator/daemon 이력은 불변이며 node-parent stop 이력만 같은 S1에 추가됐다.
Pod create1/label CAS1/policy create1/known UID delete2·별도 server dryrun2다. host exec/self-review 전체 수는 추정하지 않는다.
임시 Pod/정책/private 자격은 정리했다. 독립 RO helper가 새 이력과 기존 세 이력의 S1/log/prefix·원래 mount/pin을 대조했다.
API/worker/DB/RBAC/source/key rollout0·보존35/managed PostgreSQL 접촉0·기존 Unknown/Credit/slot/source 변경0이다.
실제 GPU/NRI/BPF/CNI/user LWS·독립 fence/전체 반환·적격 비영 중앙 정산 수용은 아직 아니다.

## 다음 필수 개발·시험

P1-O3: 같은 정식 host entry에 적격 original source/session·signed first/restore custody·user LWS 실행을 연결한다.
현재 권한과 원래 native/central 경로로 최초 기동/응답 유실/worker 재시작/drain을 검증한다.
이어 actual GPU/whole-owner 소실·독립 fence·전체 반환·기존 중앙 적격 비영 정산·지원 멀티노드/진척·ETA를 수용한다.
same P2 offline 분리 DB/API/CLI/worker 여정 → P3 배포·장애·복구/RC·최종 전체 회귀로 종료한다.
첫 배포판 미완료·동일 host 승인은 재질문하지 않는다. 세 capability를 CNI NET_ADMIN/NET_RAW로 확대 해석하지 않는다.
