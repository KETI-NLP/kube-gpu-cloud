# v0.335 — 원래 CPU source에서 최초 실행까지 기존 경로 연결

2026-10-06 KST, 기준 `621f8fa` / v0.334 / DB schema062.
[검증](../evidence/runtime-sandbox-launch-v0335-2026-10-06.json)의 고정 소스·terminal/JUnit·실제 실행 수를 우선한다.
독립 로컬 구현이며 실제 pause/runc/GPU 수용이나 첫 팀 배포판 완료가 아니다.

## 계약·구현

`DeferredSandboxInputs`는 accepted original CPU member/receipt/CID, 원래 archive/reference/config와
승인된 OCI digest·자원·network namespace를 같은 creator lease에 고정한다. capture는 아직 mount되지 않은
rootfs/config를 읽거나 실행 target을 만들지 않는다. 최초 kernel caller의 held pidfd/parent/ELF/argv/CID를
기존 `CRIFirstCreateAuthorizer`가 인증한 뒤, 같은 original thread mount namespace에서 materialize한다.
원래 image/OCI와 중앙 NewAdmission·명시적인 CPU permission/ownership/source/독립 deadline·boot/time을
I/O 전후 재검사한다. 승인된 config bytes를 다시 쓰지 않고 원래 inode의 mode만0600으로 강화하고 fsync한다.
GPU allocation/GPU0/zero spec·양성 기본 reader·새 key/journal/provider·중복 회계는 만들지 않는다.

`ManagedShimEndpoint`의 원래 held handle만 복제한다. CPU 첫 요청의 parent PID로 pidfd_open하거나 사라진
handle을 재발견하지 않는다. 같은 first/precreate/control/transport와 기존 CPU factory의 claim/bootstrap/
signed dispatch journal을 쓴다. 첫 시도는 불확실하면 소모된 채 남고 부분 원문을 지우거나 rebase하지 않는다.
후속 Known/Owned는 bound authorizer의 own duplicate를 사용하며 닫힌 입장 origin이나 vanished image/graph를
새 입장 조건으로 재요구하지 않는다. 현재 native 권한 검사는 계속 유지한다.

`OriginalSandboxLaunchInputs`는 installer 소유 listener/pin·archive·factory·complete approved protobuf를
기존 `OriginalLaunch`/`OriginalLaunchOwner`/scheduler에 조립한다. 원래 Connect는 Task.Create map mutex 전에
한 번 수행하며 native/first worker를 기다릴 때 creator lease를 붙잡지 않는다. 구성된 CPU source만 Publish
metadata를 ACK하고, 기존 미구성 CPU source는 계속 거절한다. ACK/record는 실행 권한·deadline·fence가 아니다.
CPU preparation은 original lease→metadata mutex 순서로 통일해 first worker와 metadata 경쟁의 잠금 역전을
방지한다. 오류는 불확실 상태를 latch하며 원래 graph/receipt를 보존한다.

## 검증 수준·미완료

새 시험은 실제 로컬 Go store/Connect/source/installed-control·kernel parent/child/pidfd·C ELF·원문 image/
OCI·claim/bootstrap/journal·32경쟁을 연결한다. tree rename은 TEST mount 모사이며 실제 mount가 아니다.
중앙/Pod/TLS/CPU native 권한·독립 deadline/network 정책은 fixture다. 원래 Go fixture의 Task RPC는 의도적으로
`finished-denied`이며 C ELF 성공을 실제 pause/GPU 권위로 바꾸지 않는다.

Publish ACK·immutable record·bootstrap 응답 유실, 입력 변조/권한 상실, same-listener worker 재시작, Known
무재실행, 원래 lease/metadata 경쟁을 검사한다. 응답 직후 실제 caller 종료도 별도 시험으로 검사한다.
이 경우 후속 kernel 검사가 거절돼도 이미 기록된 Known 결과를 보존한다. caller exit/404/ACK를 물리 반환/
fence/Unknown 해제로 해석하지 않는다. 실제 installed native client의 응답·caller 수명 수용은 다음 gate다.

초기 focused/진단 overlay 결과는 최종 합계에 더하지 않고 실패 원문을 보존한다. 제품 권한/current/timeout은
완화하지 않았다. 시험용 상태 조회 명령·store receipt·호출자 lifetime·실패 시 정상 Finish를 보완했다.
보존35DB/SQL001..062/uv.lock·원본11/동결45/역사 원문·모든 native Go/manifests는 보존한다.
최초 고정 source8·관련41파일1,636실행/1,635통과/실패1의 enrollment 완료 관측10초 초과를 보존한다.
TEST client 수신과 완료 관측 cap만60초로 보정하고 실패에도 원래 TEST Task RPC에 정상 Finish를 보내 drain한다.
보완 focused2통과는 최종 합계에 더하지 않는다. 최종 source10 재검증과 실제 지연/RC 부하 수용을 구분한다.
최종 고정 source10 관련41파일 수집/실행/통과는 **1,636/1,636/1,636**, 실패/오류/건너뜀0이다.
277/170/232/142/445/165/178/27 모두 terminal exit0며 전체362파일8,820은 수집만이다.
Ruff/format10/mypy7·fresh offline wheel7/dependency31/console27·wheel-only10module/570payload를 확인했다.
종료 후 이번 pytest/새 /tmp PG/native fixture 잔여0·무관한 pytest 관측1/변경0이다. 실패 원문·역사 gate는 유지한다.

다음 P1-O3는 concrete CPU permission/독립 OS deadline/kernel custody의 installer 연결과 실제 caller/원래
manager 전체 복구·역사 Finish 실패/RC 부하·지연 수용이다. 이어 actual GPU allocation/effect/result/Open·
사용자 LWS 비영 정산·다중 노드/진척·ETA/중지·drain → 같은 offline P2 공식 API/CLI/worker 여정 → P3 실제
장애/upgrade/backup/restore/RPO/RTO와 고정 전체 RC다. 같은 승인/완료한 조립을 반복하지 않는다.
