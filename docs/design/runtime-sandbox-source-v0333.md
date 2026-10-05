# v0.333 — 원래 CPU store/CID·Pod UID source 등록

2026-10-05 KST, 기준 `8500403` / v0.332 / DB schema062.
[검증](../evidence/runtime-sandbox-source-v0333-2026-10-05.json)을 우선한다.
CPU source 등록과 metadata lifetime을 연결한다. **CPU first factory/launch owner는 아직 미완료**다.
등록 ACK나 이전 bound handler 인증기를 최초 provisioning/native 권한으로 올리지 않는다.

## 계약과 구현

`SandboxSourceTarget`은 independent `SandboxMemberTarget`·실제 CID·원래 nine-field store receipt hash다.
allocation/GPU0/가짜 CID/zero spec·policy digest가 없으며 실행 target이 아니다.
`OriginalSandboxSourcePlan`은 원래 preparation/creator lease·creator/daemon held kernel handle과 installer builder를
고정한다. CID 없는 Pod UID listener에서 namespace/Pod UID/role/runtime/기록 hash와 같은 중앙/TLS Pod-LWS graph를
재검사하고 한 consumed attempt의 실제 CID·같은 typed preparation만 builder에 전달한다. 기본 builder/grant는 없다.

기존 `OriginalDaemonMemberPlan.install`의 publication/record CAS·bounded worker/drain을 공유한다. GPU intent/target
계약은 기존 분기로 유지한다. CPU 결과는 정확한 `OriginalDaemonSandboxMember`와 기존 `OriginalDaemonOwner`,
같은 preparation/creator/daemon/lease여야 한다. 실패·다른 CID·graph 변경·철회·installer 변경은 새 member로 우회하지 않는다.
CPU Begin은 기존 source v3의 `cpu-sandbox` role과 독립 installer Options만 돌려주며 ACK 전에 소모된다.
Current는 원래 preparation/graph를 검사하고 철회 후 failed Finish는 이미 시작한 metadata만 drain한다.
같은 listener/creator/daemon/member의 worker 재시작은 원문/inode/consumed Begin을 유지한다. 전체 manager 복구는 아니다.

원래 endpoint receipt port는 CPU routing target도 받되 독립 boot/ELF/namespaces/CID/bundle/bootstrap/socket 검사를
유지한다. CPU Publish는 원래 post-Start endpoint와 approved bytes를 보존한 뒤 **거절**한다. 아직 post-mount first
factory/launch owner가 없으므로 launch-ready ACK/record·Connect/native effect/claim/journal을 만들지 않는다.
attempted는 유지하며 재publication/default runc/provider/callback/fake GPU provisioning으로 우회하지 않는다.
source routing 완료와 CPU 실행 수용을 구분한다. 현재 이 거절을 지우는 것이 다음 구현의 완료 조건은 아니다.

## 시험과 증거 수준

새 25건은 원래 Go LocalSource/pause store reader→실제 로컬 kernel-pinned enrollment/source를 연결한다.
development controlfixture만 pause command를 추가했고 production Go/manifests/paired build는 변경하지 않았다.
원래 stores/중앙/TLS/Pod/current는 fixture이며 실제 containerd daemon/runc/pause/GPU가 아니다.
32경쟁 builder1회·immutable record/inode·다른 CID·builder/graph/current/publication 실패·enrollment/Begin ACK 유실·
같은 listener worker 재시작·GPU field/role 혼합·철회 후 failed Finish·CPU Publish 거절을 검사한다.
초기 Go oracle 누락 parent 인자의 setup22 오류는 보완했고 focused22/25 통과를 최종 합계에 더하지 않는다.
최종 source7·관련36파일/6개 비중복 shard·terminal/JUnit/hash는 위 증거를 따른다. 전체360파일8,744는 **수집만**이다.
동일 source 재검증 후 최종 수집/실행/통과는 **1,431/1,431/1,431**, 실패/오류/건너뜀0이다.
277/170/232/142/445/165 모두 exit0이며 이번 pytest/새 /tmp PG/native controlfixture 잔여0·무관한 pytest0/변경0이다.
최초 고정 core는277실행/276통과/실패1(CPU worker 재시작 전 Finish ACK 거절)이다. 원문/JUnit을 보존하며
분리 계측1통과를 최종 합계에 더하지 않는다. 같은 source의 원래 core 순서 재검증도 원인 해결 증거는 아니다.
이번 CPU Finish 실패와 역사 간헐 실패의 근본 원인은 미확정이며 실제 설치/RC의 부하·지연/manager 복구 gate로 남는다.
개발 kernel/DB 시험은 private Python3.12.3 `.pth` bridge, collection/static/fresh offline은 Python3.12.10이다.
Ruff/format6/mypy5·fresh wheel7/dependency31/console27·wheel-only8module/567payload를 별도로 확인한다.
SQL/lock63·원본11·동결45·역사 원문을 보존하며 보존35DB 기동/migrate와 actual pilot/host/GPU/managed DB 변경은 없다.
역사 간헐 실패 근본 원인은 미확정이며 이전 race/paired build는 이번 재실행이 아니다.

## 다음 필수 구현·검증

원래 CPU image/config/exact OCI·post-Start endpoint에서 post-mount 최초 kernel caller의 CPU first factory/launch
owner를 조립한다. 기존 creator lease·original key/claim/bootstrap/dispatch/journal·기존 복구를 재사용하고 concrete
CPU permission/current·독립 OS deadline/kernel custody를 공급한다. 지원 OCI 차이를 자동 승인/rewrite하지 않는다.
typed assembly의 실패/철회/경쟁/partial genesis·기존 복구를 수용한 뒤 실제 CPU/GPU allocation effect/result/Open·
전체 manager/RC 부하/지연 → 실제 GPU/LWS 비영 정산/다중 노드 → 같은 offline P2 공식 여정 → P3 실제 장애/
upgrade/backup/restore/RPO/RTO·고정 전체 RC다. 첫 배포판은 미완료이며 동일 승인은 반복하지 않는다.
