# v0.316 — 원래 생성자 launch 서비스와 설치 record 발행

2026-10-05 KST, 기준 `ca49e8e`, DB schema062.
[검증](../evidence/runtime-original-launch-owner-v0316-2026-10-05.json).
native installed client → 원래 Python launch/control/first factory의 로컬 공급 경로다.
actual sole creator/positive allocation·일반 sandbox/app·GPU/첫 배포판 수용은 아니다.

## 같은 원래 owner 수명과 닫힌 공급

`OriginalLaunchOwner`는 이미 독립 승인 protobuf·active group origin을 가진 typed `OriginalLaunch`, installation-held
SEQPACKET listener/path/pins와 원래 creator의 `KernelProcessHandle`을 필수로 받는다. 첫 요청이나 worker의 새 PID로
enroll하지 않는다. socket bind/discovery·provider/key/journal·새 권위/회계·console을 만들지 않는다.
incoming 요청을 승인으로 채택하지 않으며 원래 전체 protobuf equality는 기존 native NewNative가 계속 검사한다.

기존 CRIOwner의 private `_ListenerOwner` scheduler를 재사용한다. CRIOwner의 외부 constructor/client_record 계약은
그대로 유지하고 새 launch 서비스에도 동일 exclusive listener ownership·duplicate FD·bounded accept/worker·stop/drain을 적용한다.
stop은 새 accept를 막고 이미 받은 launch/control/native 결과를 기다린다. 원래 listener와 kernel creator handle은 manager 소유라
서비스 close가 닫거나 unlink하지 않는다. 별도 BinaryName owner와 원래 node/journal의 정리·복원도 원래 manager 책임이다.
사용 완료된 launch를 재발행하거나 새로운 unused launch로 재실행하는 것이 복구는 아니다.

## 기존 설치 입력에 대한 원자 발행

`client_record(namespace)`는 [v0315 계약](runtime-installed-shim-v0315.md)의 정확한12개 field를 생성한다.
원래 listener 생성자의 **실제 kernel** boot/start/ELF/namespace/pidfd를 사용하며 source fixture boot나 worker PID로 바꾸지 않는다.
`ShimIdentity.inspect_kernel`/`KernelProcessHandle`은 기존 incarnation 검사 코드를 재사용하는 고정 kernel transport 검사다.
기존 shim inspector/caller·중앙 권한 경로는 기존 계약을 유지하며 새로운 current callback/default-positive provider를 받지 않는다.
interpreter ELF/argv/metadata는 Python 코드 provenance·allocation/fence 권위가 아니다.
독립 native SO_PEERCRED/SO_PEERPIDFD 검사는 기록의 peer가 실제 listener creator인지 다시 확인한다.

`publish`는 원래 creation lease 안에서 고정 private root/사전 설치 namespace directory의 complete temp bytes를 fsync하고,
exclusive link CAS로 CID record를 발행한다. 이미 있는 file은 exact canonical bytes일 때만 재사용한다.
file/원문·root/namespace pins를 고정하고 이후 current에 검사한다. replacement/different bytes/공유 mode/creator 상실은 거절한다.
temp만 정리하며 원래 record는 덮어쓰거나 삭제하지 않는다. fsync 응답 유실 뒤 exact metadata 재사용은 새로운 실행/native retry나
Unknown/예약/Credit/call slot 해제가 아니다. Go Marshal string escaping과 uint64 integer를 보존하며 기존 source 서명 bytes는 바꾸지 않는다.
새 record가 기존 signed bootstrap·native journal·head/ACK·중앙 usage/release/원장/Credit을 대신하지 않는다.

## 검증 경계

신규13개는 원래32경쟁/exact bytes/inode·부분 fsync 유실·교체/권한/creator/launch/목적지 변경 거절, Go string escaping/큰 integer와
실제 production `installed.Client.Resolve` → published Python owner → 기존 first factory → GPU 권위 없는 거절을 검사한다.
dev Go oracle은 CID-only routing과 interceptor를 사용하고 native callback은 명시적인 fixture denial을 반환한다.
stop 시 pending native/control을 취소하지 않고 원래 결과/finish를 기다리는 것도 검사한다.

owner 재기동 증거는 **동일 process의 두 서비스 instance**가 같은 retained listener/creator/launch와 immutable file을 재사용한 것이다.
manager 전체 process crash, 새 PID 채택, actual cluster GPU, 새로운 allocation issuer 또는 sandbox/app 일반 수용으로 올리지 않는다.
기존 peer/owner/precreate/first-create/genesis/origin/control/launch 및 signed bootstrap 회귀를 고정 소스에서 다시 실행한다.
fresh wheel/console/import와 native build/version은 실제 P2 사용자 여정 또는 P3 RC 수용이 아니다.

개발 venv interpreter는0775라 kernel transport ELF 정책에 거절됐다. 원본 interpreter와 제품 검사를 변경하지 않고0755인
`/usr/bin/python3`(3.12.3)을 연결한 private 시험 venv로 관련 회귀를 실행했다. `.pth`가 기존 venv site-packages를
명시적 우선 경로로 읽어 자식 CLI에도 전달하는 **개발 bridge**이며 fresh wheel 검증은
별도의 Python3.12.10 venv다. 이 차이를 숨기거나 pilot 설치로 표시하지 않는다.
초기 Go TEST adapter callback type/receiver receipt override·10 setup error·unsafe ELF10실패·system dependency 경로 import 오류·
9통과1실패/값 없는 exception 위치 진단·중간269통과2실패(자식 CLI package 경로 누락)·private bridge startup 오류와
새 install 결과의 기존 출력 경로 거절도 최종과 분리한다. 비동기 TEST child 완료 전에 finish/결과를 검사하던 fixture 순서를
기존 owner.completed 계약에 맞췄다. 재발행 목적지 검사를 쓰기 전에 수행해 거절 때 두 번째 record를 남기지 않도록 보강했다.
실제 제품 current/native 완료·drain/Unknown 검사는 완화하지 않았다.

이번 pilot 접촉/변경·node exec/host privilege/runtime restart/Secret/credential 목적지/GPU/managed DB 변경0이다.
보존35DB를 시작/migrate하지 않으며 SQL001..062·uv.lock·원본11·동결45·capture/raw·원래 Go manifests를 보존한다.
최종 소스/수집·실행·통과/JUnit/native/wheel SHA와 process 잔여는 검증 JSON을 우선한다.

## 다음 필수 개발·시험

완료한 listener scheduler/record 발행/installed-client wire나 동일 승인·metadata 진단을 반복하지 않는다.
다음은 **실제 central-approved program/image·원래 CRI rootfs/mount/stdio/options에서 독립 승인 native request를 공급하는
actual sole creator 조립**, signed bootstrap로 late lifecycle를 복원하는 관리 process와 sandbox/GPU app의 구분된 준비/권한이다.
manager 상실 뒤 old record/Unknown을 새 creator로 덮어쓰거나 hook을 reset해서 Create를 재실행하지 않는다.
이어 독점 allocation effect/result·원래 Open·checksummed 완전 offline native bundle/scoped 설치를 수용한다.
exact host/권한/credential 목적지/restart/다른 workload 영향/rollback을 기존 승인과 대조하고 동일 승인에는 다시 질문하지 않는다.

실제 GPU 전체 generation/thread/FD/context/DMA 반환·같은 사용자 LWS 비영 중앙 정산·다중 노드/진척/ETA/중지/drain
→ 동일 offline P2 공식 API/CLI/worker 여정 → P3 장애/upgrade/배포/복구/RPO/RTO·고정 전체 실행 RC가 남아 있다.
fixture/metadata/API404/Pod 종료·timeout을 물리 반환이나 fence 권위로 해석하지 않으며 첫 팀 배포판 완료를 선언하지 않는다.
