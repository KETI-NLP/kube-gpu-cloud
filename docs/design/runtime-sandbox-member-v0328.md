# v0.328 — allocation/CID 없는 pause 준비와 원래 sandbox 신원

2026-10-05 KST, 기준 `278db48`, DB schema062. P1-O3/R2/R5 필수 로컬 증분이다.
최종 결과는 [검증](../evidence/runtime-sandbox-member-v0328-2026-10-05.json)을 우선한다.
pause의 bounded CPU/OCI/image·native 실행·실제 installer 연결은 다음 필수 구현이다.

## 계약과 중앙 경로

pause는 GPU 앱이 아니므로 GPU allocation ID/hash·fake CID·GPU0·engine 이름을 준비의 선행 조건으로 요구하지
않는다. `SandboxMemberTarget`은 원래 WorkloadBinding/group/generation/rank/boot/Pod UID/start-before를 가진
allocation/CID-free immutable typed target이다. 별도 target profile을 hash에 포함하며 기존 GPU `RuntimeTarget`을
재해석하지 않는다. Pod UID는 독립 installer 입력이며 중앙 응답만으로 실제 Pod 인증을 주장하지 않는다.

기존 `POST /internal/v1/runtime-member:read`의 닫힌 `gpu-platform-runtime-sandbox-preparation/v1` profile은 같은
operator 인증/현재 tenant·project 권한/사용자 재인가·원래 group/세대/정책/manifest/rank template·시간 제한을 검사한다.
기존 Credit tenant→deployment/group/workload 잠금·현재 예약/Credit 검사를 그대로 재사용한다. Ready/CID 관측은
준비 read의 선행 조건이 아니다. 별도 endpoint/SQL/회계기/allocator/fence/key/journal을 만들지 않는다.
응답은 원래 LWS UID/namespace/node/RuntimeClass/compiled template과 그 hash인 **준비 자료**다. 기존 permission
ceiling 여섯 항목은 모두 false이며 execution/물리 반환/정산 권한이 아니다. private template은 operator-only이고
no-store다. GPU app profile의 기존 응답 bytes·현재 권한·Owned 정책은 바꾸지 않는다.

agent의 기존 `RuntimePermissionRemote.prepare_member`가 target type에 따라 닫힌 profile을 선택한다. fresh nonce/
응답 hash·시간 범위·현재 origin/custody를 I/O 전후 확인한다. 응답 template을 detached immutable 값으로 보존하고
새 CPU 권한이나 양성 native default를 만들지 않는다. GPU program/dispatch/factory는 여전히 GPU typed target을
요구하므로 pause 준비를 GPU 실행 입력으로 사용할 수 없다.

## 원래 저장소·현재 Pod graph

고정 containerd v2.2.3 원문의 CRI podsandbox controller는 pause container를 `kind=sandbox`, parent SandboxID 없이
자기 CID로 생성하고 container extension에 sandbox metadata를 둔다. 원래 sandbox store도 그 CID를 가진다.
새 `daemonport.WithOriginalSandbox`/`ReadOriginalSandbox`는 installation-owned 두 store를 그대로 읽으며 runtime/
role/자기 CID/원래 Pod Config 일치와 두 original record hash를 고정한다. int64 resource는 float64로 반올림하지
않는다. container/controller 단계의 ProcessLabel/NetNSPath 차이를 fake engine/parent 신원으로 메우지 않는다.
record/image/options/spec/snapshot/role/config/존재가 변하면 이전 receipt를 재채택하지 않는다.

외부 receipt는 정확한 9필드: namespace/container_id/kind/runtime/pod_namespace/pod_name/pod_uid/
container_record_sha256/sandbox_record_sha256다. parent SandboxID/container_name/allocation 필드를 넣지 않는다.
기존 GPU `WithOriginalContainer`/LocalSource/compiler와 별개이며 **새 reader를 원래 daemon pause hook/transport에
설치한 것은 아니다**. JSON/라벨/receipt 관측만으로 source 권한을 주장하지 않는다.

기존 `OriginalMemberGraph`가 typed pause에도 같은 TLS cluster/namespace/node/RuntimeClass/원래 LWS UID/rank/
compiled template/Pod owner chain을 검사한다. 첫 receipt는 한 번만 수용하며 현재 owner/spec를 I/O 뒤 다시 읽는다.
Ready/status/heartbeat/resourceVersion 변화 자체를 fence로 쓰지 않는다. 원래 GPU receipt는 11필드와 실제 engine
CID/parent를 계속 요구한다. pause와 GPU receipt/profile은 상호 대체할 수 없다.

`OriginalSandboxMemberPreparation`은 동일 installation creator lease에서 중앙 준비→원래 graph 첫 수용→중앙/
graph 재검사를 묶는다. 이후 current도 중앙 현재 권한과 원래 graph를 다시 읽는다. 하나의 metadata mutex와 기존
creator lease 순서를 유지하며 실패/응답 유실의 lost flag는 **metadata lock을 놓기 전에** 고정한다. 경쟁 reader가
실패와 flag 사이로 새 준비를 할 수 없다. 원래 receipt를 지우거나 새 CID/plan을 채택하지 않는다.
같은 receipt 재전송은 원래 graph를 새로 accept하지 않고 정확한 원문 equality와 중앙/current를 다시 검사한다.
교체 CID/다른 원문·실패 뒤 재전송은 새 identity/builder로 우회할 수 없다. 경쟁 동일 재전송 역시 한 graph다.
이는 admission **준비만**이며 pause create/start/delete/physical release API가 없다. stop/철회 뒤 cleanup을 이
NewAdmission 조건으로 차단하지 말고 기존 journal의 Owned/Known/Unresolved 복구를 사용해야 한다.

## 로컬 검증 수준

최종 고정 source12·관련24파일 수집/실행/통과794/794/794·실패/오류/건너뜀0이다.
비중복250/142/170/232는 각각 terminal exit0·경고2/2/3/4이고 전체356파일8,629는 수집만이다.
새 pause 관련103(API/멱등성/경쟁/재시작51·graph/target52)과 기존 runtimeClass39는 최종142 안에 포함한다.
native5package race 검증 top63/leaf326(보조 no-op1 별도)·원래 upstream 두 package top10/leaf26,
공식 same-overlay daemon/shim amd64/arm64 static ELF·amd64 version only·vet/두 mod verify/gofmt,
fresh offline wheel7/dependency31/console27·wheel-only30module/565payload·Ruff/format10/mypy7을 검증했다.
pristine 원문1,409파일과 보호63/원본11/동결45/raw/Go manifests를 대조했다. 이번 fixture pytest/새 /tmp PG 잔여0,
무관한 pytest 관측0·무관한 프로세스 변경0이며 final source/JUnit/artifact hash는 연결된 증거를 따른다.
실제 API/auth/UoW/새 /tmp PostgreSQL과 local kernel/IPC/Go↔Python을 synthetic TLS/Pod/store/lease/current/OS/
BPF/GPU·TEST root rename과 구분한다. API 재시작은 같은 DB의 새 API 인스턴스이며 전체 manager crash 복구가 아니다.
초기 sandbox의 getsockopt/setsockopt EPERM·fixture setup 실패, focused와 멱등 재전송 보완 전 중간 source 결과는
최종 합계에 더하지 않는다. 검토 변경 뒤에는 fresh final source 고정·비중복 관련 파일 실행을 다시 수행한다.
실제 pause 실행/원래 runc manager Start/daemon serve/node 설치/GPU 반환·같은 LWS 비영 정산 수용은 이번 범위 밖이다.
전체 회귀는 RC 소스 고정 뒤 실행하며 이번 전체 수집을 전체 통과로 표시하지 않는다.

이번 actual pilot 접촉/변경·host/node/runtime restart·Secret/자격 목적지/GPU/managed DB 변경0,
보존35DB 기동/migrate0이다. SQL001..062/uv.lock/원본11/동결45/historical raw/Go manifests를 보존한다.
실제 설치의 paired daemon/shim 교체·pause/app process/socket/FD/memory·restart/rollback 영향은 기존 exact pilot
승인과 대조하고 RC 부하에서 검증한다. 준비 자료·ACK·pidfd·해시·404·종료·누락은 allocator/fence/반환 권위가 아니다.

## 다음 필수 구현·시험

**P1-O3 pause의 별도 bounded CPU/OCI/image·native 실행 권한을 이번 allocation-free 중앙 준비/원래 store graph와
같은 installer/source/원래 journal에 연결한다.** 자체 image·명령·cgroup/CNI·mount/stdio custody를 검증하고 GPU 앱의
allocation/fence 경로를 빌리지 않는다. default runc/양성 callback/fake GPU0·새 journal/회계기를 만들지 않는다.
원래 manager가 listeners/held handles/custody를 보유하도록 조립하고 기존 signed bootstrap/Known/Unresolved
복구·GPU native current/allocation effect/result/Open을 완결한다. 손실/철회/경쟁/재시작/Unknown·RC 부하/지연을 시험한다.
완료한 GPU CID rendezvous/grouping/build-pair·pause 중앙 준비/store reader를 반복하지 않는다. 이미 승인된 동일 범위는
다시 묻지 않는다. offline 실제 설치→실제 GPU 전체 반환/같은 LWS 비영 정산·다중 노드/진척/ETA/중지/drain→
같은 offline P2 공식 API/CLI/worker 여정→P3 장애/upgrade/backup/restore/RPO/RTO·고정 전체 RC 순서다.
첫 팀 배포판은 미완료다.
