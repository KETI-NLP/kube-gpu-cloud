# v0.400 — 최초 설치의 원래 GPU current와 중앙 연결

기준 `d31eae54dff142a554241f1946e803638bd35736`/DB schema062.
[현재 상태](status.md)/[검증](../evidence/runtime-gpu-current-v0400-2026-10-07.json).

## 해결한 범위와 남은 범위

P1-O3의 concrete GPU current를 첫 node/bootstrap 전에 명시적으로 설치한다.
원래 runtime/creator lease/controller/shim과 승인된 private manager, final target,
binary/root/bundle inode를 pin한다. 요청에서 provider를 발견하거나 CPU 양성으로
GPU 권위를 대체하지 않는다. source의 최초 pre-spec0 metadata는 승인된 final target의
동일 spec0 투영만 허용한다. 다른 CID/target/새 owner를 채택하지 않는다.

기존 중앙 permission AND, signed journal/bootstrap/key, allocation issuer와 driver-FD
검사, head/ACK, GPU deadline kernel custody를 재사용한다. 새 observer/DB/키/회계기나
별도 allocation/fence 상태 store는 만들지 않는다. 전체 original owner 소실 뒤 복구,
trusted 운영 builder의 새 입력 적용과 actual GPU 집행/반환/정산·멀티노드 수용은 남아 있다.

## 첫 설치와 서명 계약

`GPUNativeInstallation`은 닫힌 `gpu-platform-gpu-native-installation/v1` record다.
양성 current/driver/fence/반환 bit를 저장하지 않는다. `InstalledGPUCurrent`는 원래
`OriginalGPUHostRuntime`, exact original creation lease, original shim을 필수 입력으로 받는다.
원래 controller kernel handle과 manager/reader만 자체 획득하며 host/runtime/source 자원을 빌린다.
원래 owner는 값 비교만이 아니라 객체 신원도 pin한다. PID 확인은 상속된 mutex 진입 전 수행한다.

`create_node`가 original lease·caller scope·CRI/watchdog·승인된 native 경로와 plan을 검사한다.
같은 manager의 read/write stream을 연결하고 기존 authority에 reader와 host admission을 bind한다.
host admission을 중앙 wrapper 전 bind하여 creator metadata → journal mutex 잠금 순서를 유지한다.
root/unit/grant 효과 전 기존 bootstrap에 installation descriptor와 `gpu_permissions` 쌍을 서명한다.
권한 record는 원래 target/custody/program intent/options·peer·credential-free origin·transport kind다.
bearer/CA contents/양성 권한을 보존하지 않는다. 같은 origin의 자격 회전은 가능하지만
origin/kind 교체·binding 삭제/변조는 중앙 및 native I/O 전후 거절한다.

닫힌 loader는 쌍 누락·CPU 혼용·native/plan/worker 불일치를 거절한다. legacy unmarked
GPU bootstrap을 승격하지 않는다. GPU 설치 descriptor가 있는 복원은 exact typed reader,
같은 원래 runtime/lease/shim·같은 head/source policy·중앙 binding을 요구한다.
기존 key/root/target/history만 재사용하며 새 owner 채택·kernel recapture·Unknown retry는 없다.

## 현재성·권한·head/ACK

NewAdmission은 실제 controller/shim/view·rootful capability·sealed binary·root/bundle pin과
원래 lease/runtime/host를 확인한다. 기존 driver-FD 검사에 필요한 SYS_PTRACE를 포함하며
이미 승인된 host 조합을 확대하지 않는다. 독립 deadline은 원래 signed GPU kernel snapshot,
원래 anchor/timer 성공 invocation, same reader/manager, armed gate와 원래 handles가 모두
현재인 경우만 true다. unit 이름/Pod 종료/CPU fixture로 대체하지 않는다.

source는 기존 signed AllocationSnapshot prefix가 있을 때 실제 기존 head/ACK reader로 검사한다.
registration/session/sequence/snapshot hash가 원래 journal의 마지막 signed row와 일치해야 한다.
느린 head I/O 뒤 signed prefix와 참조, host/shim/access, 중앙 origin을 다시 검사한다.
ACK를 생성·수선하거나 누락 raw를 새 source로 소급 증명하지 않는다.

concrete reader의 `allocation_current`는 항상 false다. **기존 issuer만** 실제 grant/Open과
driver-FD·custody·claim을 검증하여 기존 `_Lease.current`에서 allocation bit를 공급한다.
그 느린 검사 뒤에도 중앙 permission과 같은 original reader를 재검사한다.
local technical permission/ownership은 중앙 현재 판단과 AND될 뿐 새로운 권한 부여가 아니다.
signed device-deny intent는 재실행 차단용 기존 정보이지 성공한 fence/물리 반환 증거가 아니다.
중앙 usage/release·원장·Credit·CAS·멱등성·불변 이력·원자 회계·감사를 유지한다.

## Owned와 복구 경계

Owned state/kill/delete/device-deny/deadline stop은 fresh source/host admission/살아 있는 shim/
새 deadline/bundle 존재를 요구하지 않는다. 원래 controller·view·sealed binary·root pin과
중앙 현재 소유 권한은 계속 검사한다. 원래 root 이력이 사라지면 임의 root를 재생성하지 않는다.
원래 journal의 완료/미확정 operation으로 NewAdmission/Owned를 구분하며 외부 flag로 바꾸지 않는다.

현재 restore는 살아 있는 같은 original runtime/creator lease에서 metadata를 복원하는 경로다.
`recovery_only`로 whole-owner 복구를 가장하는 것은 거절한다. 같은 GPU snapshot만 reopen하고
새 capture/실행/정산을 만들지 않는다. close는 획득한 reader/manager/controller/deadline handles만 닫는다.
root/member claims·source raw·Unresolved·Unknown·예약/Credit/호출 slot은 그대로 보존한다.

## 시험과 다음 필수 작업

전용 시험은 real OCI/ELF·signed journal/bootstrap/outbox·head/ACK와 중앙 nonce wire를 사용한다.
host/root/PID1/private manager/kernel/driver의 양성은 명시적 TEST다. 실제 클러스터 수용이 아니다.
첫 설치, origin/kind/binding/worker/controller/owner/namespace/access/head 변동, slow OS/HTTP/source/
driver I/O 뒤 철회, 같은 metadata 복원, legacy/CPU fallback 거절, Owned bundle 유실,
동시 32 reader의 원래 이력·단일 capture 보존을 검증한다.
최종 수집/실행/통과 수와 새 설치본·offline·보호 검사 결과는 연결된 검증 JSON과 최신 status를 따른다.
고정 소스1,253·관련26파일 source942 수집/실행/통과·550.195초, 새 wheel-only942 수집/실행/통과·548.196초다.
추가35건 양쪽 통과·실패/오류/skip0·원래 네 Popen씩 모두 terminal·소스 전후 동일이다.
제품 module374는 새 설치 prefix이며 개발 제품 bridge가 없다. 기존 head 함수의 random UUID parameter
ID3개만 exact 함수/필드로 대조했고 원래 JUnit/fixture/제품 소스를 수정하지 않았다.
전체419파일10,548은 수집만·전체 회귀 묶음 실행/통과0이다. 단계별 수를 합산하지 않는다.
fresh offline7제품/31의존성/27entrypoint/612payload·새 /tmp PG API/CLI/worker 재시작6/dump restore,
Ruff/format1,084/비증분 mypy536·보호63/11/45/native62/history 통과다.
이번 actual/host/mount/RBAC/NET/BPF/GPU/managed DB/Unknown 변경0·보존35DB 접촉0이다.
과거 FD census/image350/payload9b8e9c8/nativepair365를 새 actual 검증/배포로 표시하지 않는다.
예비 fixture/API 오류와 값 동일 owner 교체 실패 원문은 보존하고 최종 통과 수에 합산하지 않는다.

첫 고정 소스 묶음은 관련 26파일942 수집/실행 중940통과/2실패·오류/skip0이었다.
네 원래 Popen이 모두 종료했고 manifest는 시험 전후 동일했다. prefix 불일치 거절의 공통화가
기존 RuntimeDispatchError를 AllocationHeadError로 바꾼 회귀는 traceback으로 확인했다.
순수 `retained_matches`만 공유하고 호출자가 기존 오류 타입을 유지하도록 보정했다.
head 원격 I/O의 기존 오류 타입과 불일치 거절 조건은 바꾸지 않았다.
다른 실패는 기존 creator lease의 metadata worker 재시작 뒤 supply-finish RPC이며 정확한 원인은
미확정이다. 새 fixture의 두 사례 단일 대조는 통과했지만 원래 묶음 실패 해결로 해석하지 않는다.
최초 단일 대조의 TEST Go 환경 누락/setup 오류도 별도 보존한다. 예비/실패/단일/최종 수를 합산하지 않는다.
첫 소스의 manifest·JUnit·원문·7개 wheel과 수정 전 두 파일의 hash 일치 snapshot을 보존한다.

다음은 **전체 original owner/Owned parent/root/app 복구**와 trusted 운영 builder의 concrete
GPU current 입력 적용이다. creator 소실·PID/inode 재사용·현재 권한 철회·다중 cleanup 경쟁·복구 중
재시작을 기존 signed graph로 검증하고 새 creator 채택/Unknown 재실행을 허용하지 않는다.
이어 actual GPU 집행/철회/race/restart/전체 반환·적격 중앙 비영 정산/지원 멀티노드 →
동일 actual P2 공식 offline API/CLI/worker 여정 → P3 복구/RPO/RTO/고정 RC·최종 전체 회귀다.
과거 v396 종료/v397 publication 실패는 원인 미확정으로 보존하며 새로운 부분 통과로 덮지 않는다.
같은 host 승인 범위는 재요청하지 않고 실제 효과 직전 최신 대상·권한·영향을 확인한다.
SQL001..062/uv.lock·원본11·동결45·native62·역사 원문을 보존하고 보존35DB는 사용하지 않는다.
