# v0.336 — CPU 실행의 최종 중앙 권한·기존 custody 연결

2026-10-06 KST, 기준 `67f2776` / DB schema062.
[검증](../evidence/runtime-sandbox-permissions-v0336-2026-10-06.json)을 함께 확인한다.

## 범위와 계약

v0.335의 원래 CPU source→first factory/claim/bootstrap/journal 연결은 재구현하지 않는다.
이번에는 기존 `/internal/v1/runtime-permissions:check`와 `RuntimePermissionService`,
`RuntimePermissionRemote`, `CentralRuntimePermissions`에 CPU execution target를 연결한다.
별도 권한 서비스·회계·journal·SQL·key·allocation provider를 만들지 않는다.

CPU query profile은 `gpu-platform-runtime-sandbox-permission-check/v1`이다. 기존 GPU v1은 유지한다.
원래 binding/group/attempt/generation/rank/cluster/node/boot/Pod UID/start-before/deadline,
member hash와 receipt/CID/OCI/policy/최종 target/custody hash를 닫힌 reference로 묶는다.
pre-CID preparation이나 source routing target를 실행 target로 대신하지 않는다. GPU allocation,
program options, device/unit operation과 양성 권위 필드는 CPU 계약에서 거절한다.
CPU는 create/start/terminate/kill/delete/state만 조회한다. NewAdmission은 create/start만 허용한다.

중앙은 같은 현재 operator·tenant/project 권한과 group/deployment/workload/Credit 잠금 순서를 사용한다.
원래 CPU member body와 execution body를 따로 재구성해 두 hash를 검증한다. NewAdmission은 같은
현재 사용자 권한·불변 intent·정책·Run/generation·Submitted/LWS UID·시간·예약·Credit 조건을 재검사한다.
Owned는 사용자 철회·입장 자료 소실로 Known/cleanup을 재입장시키지 않지만 현재 operator 권한,
원래 group/binding/실행 신원은 계속 검사한다. 조회가 회계·감사·이력 쓰기를 만들지는 않는다.

중앙은 receipt/OCI/policy hash를 **바인딩**할 뿐 원래 store·실제 Pod 소유권·mounted image·kernel
caller·독립 deadline을 입증하지 않는다. 응답의 allocation/deadline/release/settlement/accounting/
execution 권위 ceiling은 모두 false다. Fresh nonce/request hash와 기존 시간 경계는 그대로다.

## 기존 native 경로와 실패 의미

같은 `CentralRuntimePermissions`를 CPU authority에 붙이면 같은 lease/journal에서 phase를 선택한다.
pending Dispatch는 NewAdmission을 Owned로 낮추지 않는다. 중앙 I/O **이후** 원래 native reader를 읽고,
정확한 `CurrentSandboxRuntime` 및 target hash를 검사한다. 중앙 응답은 permission/ownership을 AND로
제한할 뿐 source·독립 deadline·fence를 생성하거나 GPU current state를 CPU로 변환하지 않는다.
CPU wrapper는 원래 target binding을 detach한다. guard의 기존 before/after-effect·CAS·Known·Unresolved
규칙과 original preparation/creator lease는 유지한다. Known은 새 native effect 없이 같은 결과를 반환하고,
중앙 철회나 응답 유실 뒤 Unresolved는 재실행·물리 반환·Unknown 해제로 처리하지 않는다.

시험에서 기존 최종 권한 endpoint가 `PrivateHeaders`의 캐시 방지 목록에서 빠진 것을 발견했다.
동일 middleware에 경로를 추가해 CPU/GPU 성공 및 401/403/422 응답 모두 no-store/no-cache로 제한한다.
Fresh nonce/현재성 검사나 제품 timeout을 완화하지 않는다.

## 검증 수준

최종 고정 source7·관련17파일/6개 비중복 shard와 전체363파일8,877 **수집만**을 분리한다.
실제 실행·통과·실패 수, raw JUnit/log hash, static/offline/protected/종료 결과는 연결된 검증 자료를 따른다.
초기 focused45는 실행45/통과38/실패7이었다. 둘은 제품 no-store 누락이고 다섯은 TEST 오류 주입을
사용하지 않는 `opener` 속성에 넣은 잘못이다. 실제 `AuthorityRemote.http`에 주입하도록 보완했다.
별도 no-store 진단1 실패도 보존하며 최종 합계에 더하지 않는다.
최종 수집/실행/통과는 **726/726/726**이고 실패/오류/건너뜀0이다. 95/142/227/178/27/57 모두 terminal exit0다.
Ruff/format7/mypy5·fresh offline wheel7/dependency31/console27·wheel-only10module/570payload 및 CPU 권한5module의
격리 import/닫힌 계약을 확인했다. 이번 pytest/새 /tmp PG/native fixture 잔여0·무관한 pytest 관측0/변경0이다.

새 시험은 실제 로컬 API/auth/UoW·새 `/tmp` PostgreSQL·signed dispatch journal을 사용한다.
native/Pod/TLS/creator/OS deadline는 명시 fixture이고 CPU 실행 효과는 Python TEST adapter다.
기존 관련 시험의 local C ELF/Go/kernel/image는 actual pause/runc/GPU 수용이 아니다.
32경쟁, pending intent/효과 후 철회, Known/Owned/Unresolved 재시작, native bit/GPU 혼합,
nonce/ceiling/시간/통신 유실, operator·사용자·프로젝트 철회와 복구, 헤더 부정 시험을 포함한다.
실제 pilot/host runtime/node/GPU/Secret/managed DB를 변경하지 않으며 보존35DB를 시작/migrate하지 않는다.
SQL001..062·uv.lock·원본11·동결45·역사 원문·native Go/manifests를 보존한다.

## 다음 개발·시험과 종료 조건

다음 P1-O3는 이번 중앙 CPU 최종 조회와 **concrete native permission/ownership/source reader**를
원래 최초 installer/restore 경로에 공급하고, CPU OCI의 실제 cgroup과 독립 OS deadline/kernel custody를
같은 기존 경로에 연결하는 것이다. 현재 GPU `DeadlinePlan`/systemd service를 CPU에 형식만 바꿔 적용하지
않는다. CPU의 고정 cgroupsPath와 실제 보호 대상의 일치·boot·invocation·재시작·철회·응답 유실을 검증한다.
이번 bound authority adapter만으로 최초 installer의 실제 OS/native current 조립을 완료 처리하지 않는다.

이어 실제 native client reply/caller 수명·원래 manager 전체 복구·역사 Finish/enrollment 실패/RC 부하·지연,
actual GPU allocation/effect/result/Open·사용자 LWS 비영 정산·다중 노드/진척·ETA/중지/drain,
같은 offline P2 공식 API/CLI/worker 여정, P3 실제 장애/upgrade/backup/restore/RPO/RTO와
고정 전체 RC 회귀가 남는다. 첫 팀 배포판은 미완료이며 같은 승인·완료한 조립을 반복하지 않는다.
