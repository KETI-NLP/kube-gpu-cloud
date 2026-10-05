# v0.330 — 원래 pause store와 동일 daemon source 연결

2026-10-05 KST, 기준 `a479455` / v0.329 / DB schema062.
[검증](../evidence/runtime-pause-source-v0330-2026-10-05.json)의 최종 고정 소스 결과를 우선한다.
이번 P1-O3 증분은 원래 native producer/transport 연결이다. CPU Python owner/installer/provider의 설치나
실제 pause/GPU 수용까지 완료한 것은 아니며 첫 팀 배포판은 미완료다.

## 계약과 구현

`daemonport.WithOriginalMember`는 원래 container store의 runtime/kind/실제 CID와 원래 sandbox store를
대조하여 기존 두 typed reader 중 하나를 선택한다. GPU 앱은 원래 parent SandboxID를 요구하고 pause는
parent가 비어 있어야 한다. 빈 parent 자체나 incoming Create label/OCI가 pause 역할을 등록하지 않는다.
잘못된 kind/namespace/runtime/parent·두 context의 혼합·store 교체는 거절한다. 원래 image/Pod Config/
store hash snapshot을 유지하고 별도 신원·fake CID/GPU0/allocation을 만들지 않는다.

`LocalSource`는 동일 설치 record/SO_PEERPIDFD/incarnation/ELF/namespace/sequence/hash transport로
각 reader의 원래 receipt를 전달한다. GPU 앱은 기존 11필드, pause는 allocation/engine/parent 없는 9필드다.
Begin 응답의 role을 원래 store 역할과 대조하고 Current/Publish 전후 원래 신원을 반복 검증한다.
pause에 GPU owner의 응답을 쓰거나 반대로 바꿔 사용할 수 없다. 기존 CID record 부재 시에만 동일 Pod UID
enrollment 프로토콜을 사용하며 stale/corrupt record는 재등록 fallback으로 우회하지 않는다.

`crihook.OriginalCreatePolicy`는 정확히 `gpu-application` 또는 `cpu-sandbox`만 허용한다. 이는 직렬화
제약이며 allocation/fence/native current/deadline 권위가 아니다. Complete Create의 options/rootfs/stdio/
unknown fields와 원래 protobuf wire를 유지한다. role은 독립적으로 immutable compiler snapshot에 보존하며
native wire에 추가하지 않는다. Publish는 그 snapshot role도 비교한다. 동일 bytes를 다른 역할로 재사용할 수 없다.

원래 TaskManager bridge는 이 store selector를 NewBundle 전에 호출한다. 기존 System activation/shim
start/features 후 같은 Pending이 전체 요청을 원래 owner에 한 번만 공급한다. 손실/철회/경쟁/NotImplemented/
native 불확실성/Finish ACK 유실에는 원래 bundle/mount/shim 이력을 보존하며 version downgrade/default runc/
재전송으로 실행을 만들지 않는다. metadata Finish/ACK는 물리 반환이나 Credit/Unknown/slot 해제가 아니다.
일반 runtime은 기존 경로를 유지한다. 기존 중앙 usage/release·원장·Credit·signed journal은 변경하지 않는다.

공식 overlay profile을 v3으로 올리고 CPU source 연결·명시적 installer 역할 필요·CPU provider 미자동설치를
manifest에 기록한다. 원래 TaskManager/ShimManager/runc-manager 입력 hash와 같은 overlay의 daemon/shim 쌍을
보존한다. 기존/partial 출력·module cache·원래 Go manifests·운영 daemon은 덮어쓰지 않는다.

## 시험과 증거 수준

최종 immutable source12를 실행 전후 대조한다. native5package race는 검증 top68/leaf347이며
보조 no-op 진입1은 별도다. 원래 upstream 두 package race top11/leaf36, vet/원래 및 분리 mod verify/gofmt,
amd64/arm64 static daemon/shim·amd64 version-only를 검증했다. 원래 upstream copy 1,409파일도 원본과 같다.

새 시험은 original stores의 양쪽 역할·잘못된 parent/kind/runtime/CID/namespace·혼합 context·image 교체,
32동시 Prepare의 한 publication, 다른 role snapshot, current/store 손실과 응답 유실을 검증한다.
실제 로컬 kernel seqpacket/pinned record/pidfd/ELF 확인과 Begin→Current→whole wire Publish→Finish를 수행하지만
peer는 **metadata fixture**다. 원래 TaskManager/Create/NewBundle/ShimManager/Task v3 RPC를 실행한 시험도
store/source/mount/Taskservice가 fixture이며 실제 mount syscall/daemon serve/runc/pause/GPU 실행은 아니다.

관련 Python 최종 수집/실행/통과와 전체 **수집만**, fresh offline 설치/보호 hash/종료 점검은 연결된 JSON을 따른다.
최신 관련30파일은 **수집/실행/통과1,189/1,189/1,187**, 실패2·오류/건너뜀0이며 **회귀 미수용**이다.
core 재검증은248/250(exit1), 나머지170/232/142/395는 exit0다. enrollment의 fake native 종료 상태 error와
철회/stop 중 Finish 진입 실패를 확인했다. 초기 core249/250의 idle5.2초 후 Finish 거절1건은 별도 보존한다.
해당 idle 사례의 독립 재실행1통과로 최초 실패를 소급 성공 처리하지 않는다. 계측 diagnostic은 Finish 처리 뒤
fixture 정리가 멈춰 확인된 disposable peer2만 pidfd로 종료했다. 그 결과 실패1/teardown error1은 진단 종료
결과이며 회귀 합계에 더하지 않는다. GDB read-only attach는 거절됐고 host ptrace 정책은 변경하지 않았다.
**근본 원인은 아직 미확정이며 runtime 재실행/Unknown 해제/current 또는 timeout 완화로 우회하지 않는다.**
전체357파일8,667은 수집만이다. fresh offline wheel7/dependency31/console27·wheel-only5module/566payload,
Ruff/format2/mypy1·보호63/11/45/raw를 검증했다. 종료 후 이번 fixture pytest/새 /tmp PG 잔여0,
무관한 pytest1 관측·변경0이다. 이번 native producer 구현을 배포나 관련 회귀 수용 완료로 표시하지 않는다.
첫 kernel fixture 실패는 go-test ELF의 host umask에 따른 group-write mode 때문이었다. disposable test ELF만
0755로 고정하고 production executable policy는 완화하지 않았다. 초기 cache 경로 누락의 overlay 시험
실패26/통과4·수정 후 focused30 및 최종 고정 전 focused native는 최종 합계에 더하지 않는다.
SQL001..062/uv.lock/원본11/동결45/원래 Go manifests와 역사 원문은 보존한다. 보존35DB는 시작/migrate하지 않으며
API fixture는 새 /tmp PostgreSQL만 사용한다. actual pilot/host runtime/node/Secret/GPU/managed DB 변경은 없다.

## 다음 필수 개발·시험

먼저 이번 metadata Finish/Owned 종료/stop 경쟁을 원래 owner/current 경계에서 재현·수정한다.
초기 idle 거절 및 재검증의 두 실패를 모두 보존하고 근본 원인·실패/경쟁/재시작 시험과 같은 고정 회귀를 수용한
뒤 아래 CPU installer 연결을 이어간다. 이 단계의 실제 권한 확대나 반복 승인은 필요하지 않다.

1. Python `runtime_daemon_supply`의 독립 CPU owner와 Pod UID plan/installer를 같은 기존 등록 경로에 조립한다.
   현재 GPU-only recipient는 CPU receipt/role을 수용하지 않으므로 이번 native producer 성공이 운영 설치 성공은
   아니다. 원래 store image와 approved image/config/원래 OCI를 연결하고 v0.329 bounded CPU dispatch로 공급한다.
   기본 upstream OCI를 silently rewrite/자동 승인하지 않으며 concrete native permission/current·독립 deadline/
   kernel custody를 명시적으로 연결한다. actual scoped CPU Create/Start 및 손실/철회/경쟁/Owned 복구를 시험한다.
2. 전체 manager listener/held handles/custody 수명·기존 signed bootstrap/Known/Unresolved 복구, GPU native
   current/allocation effect/result/Open·RC 부하/지연을 완결한다. 완료한 native pause producer/store selector/
   paired build와 동일 승인을 반복하지 않는다. 이미 승인된 exact pilot 대상·영향/restart/rollback에 대조해 진행한다.
3. offline 실제 GPU 전체 반환/같은 LWS 비영 정산/다중 노드/진척·ETA/중지·drain → 같은 offline P2 공식
   API/CLI/worker 여정 → P3 장애/upgrade/backup/restore/RPO/RTO·최종 고정 전체 RC를 수행한다.
   404/exit/관측 누락/fixture/ACK/timeout이 allocation/fence/물리 반환·Unknown 해제 권위는 아니다.
