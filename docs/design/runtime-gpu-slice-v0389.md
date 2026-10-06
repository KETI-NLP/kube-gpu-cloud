# v0.389 전용 GPU anchor routing과 기존 controller 계약

2026-10-07 KST, 기준 `33dc943`/개발 v0.389/DB schema062.
[검증](../evidence/runtime-gpu-slice-v0389-2026-10-07.json), [상태](status.md),
[필수 티켓](../handoff/sol-development/04-remaining-work.md),
[기존 allocator](runtime-gpu-allocation-v0388.md)를 함께 확인한다.

## 연결한 제품 경로

`DeadlinePlan(gpu_managed=True)`는 원래 INTENT GPU target의 명시적 설치 선택이다.
CPU/snapshot/diagnostic에는 적용하지 않으며 bool 이외의 값도 거절한다. 새 이름과 plan hash에
선택을 포함하므로 과거 service/receipt를 새 경로로 승격하지 않는다. 기본 false에서는 기존
plan hash·service 이름·OCI 경로·bootstrap의 필드 집합이 그대로다.

관리 parent는 cluster/node/boot digest에 묶인
`/system.slice/system-gpugpu<scope digest>.slice`/절대 level2다.
v388의 `gpu-platform-gpu-...slice`는 하이픈이 여러 계층을 뜻하는 systemd 규칙과 맞지 않았다.
[systemd v255 slice 원문](https://github.com/systemd/systemd/blob/v255/man/systemd.slice.xml)의
이름/계층 규칙에 맞춰 `system-` 접두사 하나만 사용한다. 이는 이름 계산이지 설치/소유 권위가 아니다.
과거 문서/서명 원문은 바꾸지 않는다. 당시 실제 slice/root 부착은 없었다.

새 plan의 `anchor_group` 하나를 compiler→OCI cgroupsPath→native→handler→device installer→
bootstrap retain/load/restore가 공유한다. systemd anchor 명령에는 정확한 `Slice=` 하나만 추가하고,
독립 stop-helper/timer 명령은 기존 경로를 유지한다. readback은 원래 invocation·ControlGroup 및
Service.Slice를 검사한다. broad system.slice/다른 slice/기존 경로로 돌아가면 현재성을 거절한다.
[Service D-Bus 원문](https://github.com/systemd/systemd/blob/v255/src/core/dbus-service.c)과 개발 호스트의
읽기 전용 journald Service.Slice 조회도 확인했다. 이 조회는 pilot 설치/부착 검증이 아니다.

원래 첫 compiler가 관리 경로를 명시적으로 선택할 때만 v388의 native-ABI FD-export seccomp를
새 원문에 포함한다. handoff는 들어온 승인 원문을 **다시 쓰지 않고** 정책·경로를 검사한다.
bundle.current도 원래 파일 hash·기기·환경/저장소와 정책을 함께 검사한다. 기존 OCI를 소급 수정하거나
무조건 compatible로 처리하지 않는다. 실제 CUDA/NCCL/Ray·FD-sharing/멀티노드 호환성은 미수용이다.

bootstrap에는 true일 때만 닫힌 `gpu_managed: true`가 들어간다. 원래 journal/key/target/custody/plan
해시에 묶이며 누락·false·1·문자열·CPU/sandbox 혼입은 원래 plan/native와 맞지 않아 거절한다.
복구는 원래 경로를 복원하지 현재 unit/새 matching creator에서 권위를 발견하지 않는다.

## controller 생성과 정리

관리 경로의 plain device-allow는 원래 issuer가 없으면 효과 전 거절한다.
이미 bound된 issuer의 trusted controller device-allow는 같은 authority lease/creator metadata 아래
`OriginalGPUAllocationIssuer.allocate()`로 연결한다. 원래 Attempt→grant→Open→source raw를 재사용하고
새 source/소유 DB/키/operation/회계기를 만들지 않는다. 요청 JSON에 issuer/parent/route를 넣을 수 없다.

loopback mTLS 회귀에서 원문 publication 결과만 반환하면 기존 control wire의 operation/native_invoked
필드가 없어 **효과 후 응답 실패**가 된다는 결함을 재현했다. device의 원래 결과 계약과 publication
상태를 합쳐 보정했다. 첫 grant만 native_invoked=true, 원래 Open 재조회는 false이며 모든 public
allocation/fence/실행/정산/반환 권위 flag는 false다. 응답이 권위를 공급하지 않는다.

device-deny/Owned 정리는 새 grant나 살아 있는 creation lease를 요구하지 않는다. Open/claim/Unknown을
보존하며 deny/FD 부재를 전체 context/DMA 반환으로 해석하지 않는다. Open 유실은 재grant하지 않고
원래 불확실 효과를 유지한다. 원래 metadata 복구와 전체 creator/root 설치 복구는 다른 조건이다.

## 검증 기록과 실제 경계

관련 final cohort는 고정 source1,229·33파일1,503 수집/실행/통과·실패/오류/skip0이다.
원래 session40353/Popen2169700..2169703의 비중복488/482/223/310·모두 exit0·소스 전후 동일·546.786초다.
전체408파일10,193은 수집만/실행·통과0이다. TEST import 정렬 전 같은 제품의 별도1,503/1,503·
802.624초와 예비 실패·보정 기록은 최종 수에 합산하지 않는다.
새 wheel-only 설치 시험은124 수집/실행/통과·실패/오류/skip0이며 제품 module325 모두 새 prefix다.
최초 설치 수집은 TEST `scripts` namespace 누락으로 exit2/제품 시험 실행0이었다. TEST 인증서 helper
namespace만 명시적으로 노출해 보정했으며 개발 제품 경로를 넣지 않았다. 최초 실패 원문도 보존한다.
fresh offline7제품/31의존성/27entrypoint/599payload·공식 로컬 API/CLI/worker 재시작6/dump restore와
Ruff/format1,060·clean mypy523/보호63·원본11·동결45·native62·역사 원문 검사를 통과했다.
전체 수집/실행/통과 및 예비 실패·보정·설치 수를 서로 합산하지 않는다. positive root/GPU/BPF/
OS metadata는 명시적 TEST double이며 loopback TLS와 원래 local pidfd·ELF·journal/outbox는 로컬 증거다.
SQL/lock63·원본11·동결45·native62·역사적 서명 자료는 보존한다. 로컬 PG는 새 /tmp만 사용한다.

18:47:08 UTC의 새 pilot preflight는 원래 subject/cluster/namespace/node UID·boot/helper/RO mount/Ready를
GET으로 재확인했다. actual exec/설치/host·NET·RBAC·DB·Unknown 변경0·보존35DB 접촉0이다.
v388 FD census는 이전 sample이며 이번에 재실행/현재 사실로 갱신하지 않았다. actual image350/
payload9b8e9c8/native pair365는 유지한다. 실제 slice 생성·root/member 부착·사용자 GPU 실행·반환·
중앙 비영 정산·멀티노드/P2/P3/RC 수용은 수행하지 않았다.

## 다음 필수 구현·시험

다음 P1-O3는 **원래 node parent/creator/root boundary installer**를 완성해 original intent/result,
원래 inode/program/host namespace/lease와 실패 보존·원래 설치 복구를 제공하는 것이다.
단순 systemd-run의 slice 생성·현재 inode 재발견·프로그램 tag/ACK로 설치 권위를 대신하지 않는다.
그 설치가 원래 creator의 실제 placement와 이 관리 경로/issuer를 공급해야 하며 현재 기본 CLI/provider에
자동 wiring은 없다. 운영 kubelet ingress·독립 native/OS deadline-current도 아직 필수다.

원래 UID/boot·외부 GPU FD/context·Operator/plugin/exporter/persistence 및 사용자 세션의 신규 open 영향,
실패 보존/복구를 이미 승인한 host 조합과 대조한다. 기존 사용자를 무조건 종료·monitor whitelist하거나
일반 slice로 fallback하지 않는다. 승인 조합을 같은 질문으로 반복하지 않는다.
actual attach/access·FD 우회·기한/철회·race/restart·전체 generation/context 물리 반환을 검증한 뒤
동일 적격 실행의 기존 중앙 usage/release·원장·Credit 비영 정산/지원 GPU 멀티노드를 수용한다.
이어 동일 actual P2 공식 offline 여정→P3 장애/복구/RPO/RTO/고정 RC다. v386 source 반복 시작 조건도
유지한다. 선택 기능/새 tenant·DB/Unknown 우회 없이 첫 팀 배포판은 미완료다.
