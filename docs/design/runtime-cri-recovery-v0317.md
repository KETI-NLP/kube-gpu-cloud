# v0.317 — 원래 signed bootstrap의 late CRI owner 복원

2026-10-05 KST, 기준 `fdc71db`, DB schema062.
[검증](../evidence/runtime-cri-recovery-v0317-2026-10-05.json).
P1-O3의 원래 custody에서 BinaryName 서비스를 복원하는 **로컬 구현**이다.
actual sole creator·sandbox/app·독립 allocation/fence·GPU/첫 배포판 수용은 아니다.

## 원래 복원 경로의 조립

`runtime_cri_recovery.restore`는 existing `runtime_gpu_node.restore`와 signed bootstrap/journal/key를 그대로 사용한다.
원래 receipt SHA·signed directory/root/bundle pins·target·program/image/GPU policy·source 정책·original_shim을 검증한다.
directory를 새 pin으로 재기준화하지 않는다. `GPUNode`의 기존 device gate도 같은 handler에 조립하지만 OS/BPF를
load/attach/install하지 않는다. provider/current/head/OS reader는 설치자가 공급하며 양성 기본값은 없다.

입력은 installation-held SEQPACKET listener/path/pins, 원래 shim의 보유 `ProcessHandle`, typed product-operator
`RuntimePermissionRemote`, 승인 BinaryName ELF SHA/argv prefix와 원래 current reader다. peer 요청/환경 변수/첫 PID에서
provider나 target을 발견하지 않는다. listener bind/unlink·최초 OCI hardening/claim·first factory·Connect·새 launch
record 발행을 하지 않는다. 사용 완료된 native hook/OriginalLaunch를 reset하지 않는다.

signed bootstrap의 original_shim과 held handle이 같아야 한다. `CRIShimAuthorizer`의 보유 handle 입력은 그 FD만 복제하고,
원래 incarnation을 전후에 검사한다. inspect와 dup 사이 close가 `None`을 기존 pidfd_open 분기로 바꾸지 못하도록
concrete FD를 확인한다. 복제본은 서비스 소유이며 manager의 원래 handle은 닫지 않는다. 구형 constructor의 명시적
original identity 입력은 호환을 유지하지만 이 복원 API에서는 held handle이 필수다.

같은 `CentralRuntimePermissions`를 다시 연결한다. 서비스 활성화 전 중앙 Owned/state 권한을 확인하고 실제 요청에서는
accepted socket의 SO_PEERPIDFD·원래 부모/자식/ELF/argv·CID/bundle/root·같은 journal lease·현재 중앙 권한을 재검사한다.
permissions의 remote/original reader/program/reference/peer 정책 교체도 중앙 I/O 전후에 거절한다. endpoint/peer/kernel
metadata나 중앙 policy 응답은 allocation/fence/물리 반환/정산 권위가 아니다.

## 현재성, Unknown과 종료 순서

`RecoveredCRIOwner`는 existing `CRIOwner`의 bounded scheduler와 exclusive listener registry를 재사용한다.
current는 원래 held handle·signed receipt 원문 SHA와 signed directory pin/원래 writer lock·같은 node/handler/reader와
transport 정책을 확인한다. 요청을 다른 CID의 최초 생성으로 바꾸거나 이미 받은 bootstrap를 덮어쓰지 않는다.

`recovery_only=True`일 때 head reader를 생략할 수 있지만 새 Create/Start를 허용하는 뜻이 아니다.
원래 Known은 같은 결과만 반환하고 Unresolved는 재실행하지 않는다. 현재 permission/ownership와 원래 native custody가
유효하면 existing owned recovery 경로를 호출할 수 있다. native Kill/Delete 성공도 GPU context/DMA 반환이나 Credit/
예약/call slot 해제의 증거가 아니다. source/head 단절·shim 종료·API404·timeout으로 Unknown을 풀지 않는다.

서비스 `serve()` 또는 `run()`은 instance의 보유 stop event를 사용한다. 다른 event를 몰래 쓰면 context 종료가 기다리는
수명과 분리되므로 거절한다. 종료는 stop → scheduler/executor의 accepted call 완료 대기 → 자체 listener duplicate →
자체 shim pidfd duplicate → 복원된 authority 순서다. native 호출을 취소하거나 timeout으로 결과를 추정하지 않는다.
기존 일반 CRIOwner의 nonblocking close 계약은 유지하고 private locked-FD close만 공유한다.

원래 manager/shim이 죽거나 보유 handle·정책이 상실되면 그 PID/새 generation을 자동 채택하지 않는다.
살아 있는 원래 listener/handle이 설치자에게 보존된 owner-service 재기동과 **전체 manager process crash 복구**는 다르다.
이 구현은 전체 manager 상실 뒤의 actual 재배포/독립 recovery 권위를 공급하지 않는다.

## 시험과 증거의 범위

신규20개는 실제 local kernel pidfd/parent-child/accepted SO_PEERPIDFD와 기존 native CRI ELF fixture를 사용한다.
Known Kill의 cached 결과와 Receipt 유실의 Unresolved를 원래 이력에서 복원하고 native 재호출이 없는지 검사한다.
source 없는 새/Unresolved Create 거절·owned recovery dispatch·잘못된 shim/닫힌 handle/remote/receipt/argv 거절,
중앙 I/O 중 handle/reader/remote/원문 변경·32경쟁·stop/drain 순서·동일 process 두 instance 복원·원래 shim 사망·
inspect→dup close의 PID-open fallback 차단을 검사한다. fixture의 정상 native exit0도 실제 runc/GPU 수용이 아니다.

creator/lease/current·양성 정책·OS/BPF/GPU는 명시적 fixture다. 실제 API/auth/PostgreSQL 관련 회귀는 새 `/tmp` DB만 쓰며
이들의 통과가 실제 pilot 사용자 GPU나 같은 LWS 비영 중앙 정산을 대신하지 않는다. 실제 수집/실행/통과와 source/JUnit,
초기 실패·중간 소스·offline native/wheel·보호 자료/잔여 process는 연결된 검증 JSON을 우선한다.
개발 host의 sandbox `/usr` UID 매핑 거절을 제품 검사 완화로 우회하지 않고 host에서 재검증한다. private system Python
3.12.3 개발 bridge와 bridge 없는 fresh Python3.12.10 wheel 환경을 구분한다.

이번 pilot 접촉/변경·node exec/host privilege/runtime restart/Secret/자격 목적지/GPU/managed DB 변경0이다.
SQL001..062·uv.lock·원본11·동결45·historical capture/raw·Go manifests를 보존하며 보존35DB를 시작/migrate하지 않는다.
새 key/journal/provider/권위/회계/SQL/의존성/console을 추가하지 않았다.

## 다음 필수 개발·시험

완료한 launch publisher/wire/late owner 조립이나 동일 metadata/승인을 반복하지 않는다.
다음 P1-O3는 **actual central-approved program/image와 원래 CRI rootfs/mount/stdio/options의 독립 승인 native request
공급·sole creator 조립 및 sandbox와 GPU app의 구분된 준비/권한**이다. 전체 manager 수명에서 원래 listener/handle/
bootstrap를 보존하는 실행 조립도 실제로 수용해야 한다. 독점 allocation effect/result/Open과 checksummed offline native
bundle/scoped 설치를 이어서 검증한다. exact host/권한/credential 목적지/restart·타 workload 영향/rollback을 기존 승인과
대조하고 동일 승인에는 다시 질문하지 않는다.

실제 GPU 전체 generation/thread/FD/context/DMA 반환·같은 사용자 LWS 비영 중앙 정산·다중 노드/진척/ETA/중지/drain
→ 동일 offline P2 공식 API/CLI/worker/operator 여정 → P3 장애/upgrade/배포/backup/restore/RPO/RTO·고정 전체 실행 RC가
남아 있다. 선택 기능·fixture 또는 library 수용으로 첫 팀 배포판 종료 기준을 낮추지 않는다.
