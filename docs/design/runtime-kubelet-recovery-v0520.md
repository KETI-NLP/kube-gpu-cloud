# v0.520 — 원래 signed Owned의 whole unary endpoint 복구

기준 `d7bd6f1` / v0.519 / schema062. [검증](../evidence/runtime-kubelet-recovery-v0520-2026-10-11.json).
P1-O3의 필수 복구 구현이다. **로컬 메타데이터 재시작과 signed/native broker 구성요소 결합을 검증한다.
실제 클러스터 전체 endpoint·GPU·독립 물리 반환·비영 정산 수용이나 첫 배포판 완료는 아니다.**

## 기존 구현을 연결하는 범위

v518의 원래 signed CPU/GPU 공동 Owned broker와 v519의 요청 단위 native worker를 재사용한다.
`OriginalOwnedCRIPort`는 같은 readonly S1 최초 원문·execution SHA·현재 권한 reference에서
원래 query/domain을 읽는다. 새 admission·native creator·journal·source·회계기는 만들지 않는다.
원래 `OriginalKubeletFrontend`의 sealed ELF/gated bootstrap·상속 FD·pidfd·capability 검사를 재사용하고,
`OriginalKubeletIngress`의 whole frame·nonce/chunk·primary/domain 조회·합성 응답 검증을 공유한다.
기존 first-start frontend와 native worker/8-method scoped CLI 계약은 그대로다.

새 `OriginalOwnedKubeletFrontend`/`OriginalOwnedKubeletIngress`는 원래 manager가 독립 보존한
listening FD와 kubelet pidfd를 요구한다. recovery Python actor는 현재 승인 SELF이고,
원래 S1/native creator를 새 actor로 덮어쓰지 않는다. 원래 node boot와 같아야 한다.
새 Go child는 이 actor의 실제 자식·동일 boot/namespace/cgroup/UID/GID·고정 ELF다.
E/P/I/A capability0·NNP1·원래 bounding set 유지다. 자체 metadata child만 pidfd로 stop/wait한다.
node kubelet/containerd/GPU에는 signal을 보내지 않는다.

## 소비된 HTTP/2 wire는 복구 자원이 아니다

초기 실제 로컬 시험에서 Python owner와 Go child가 종료된 뒤 **이미 사용한 같은 connected FD**를
successor에 넘기면 Version이 UNAVAILABLE로 실패했다. HTTP/2 세션 상태가 이전 Go에 있었기 때문이다.
timeout 증가·요청 replay·실패를 성공으로 기대하는 fixture 보정으로 해결하지 않았다.

공식 복구 설정은 원래 **primary 서버 pidfd + Unix parent/socket pin**을 따로 보존한다.
각 successor는 같은 원래 서버/소켓으로 새 STREAM 메타데이터 wire를 만든다.
connect 앞뒤 원래 parent/socket inode·mode·owner와 held kernel peer를 대조하고,
실제 connected wire의 SO_PEERPIDFD를 통해 반환된 kernel PID 객체가 그 원래 peer인지 확인한다.
numeric PID에서 새 handle을 발견하지 않는다. native SEQPACKET caller helper 계약도 넓히지 않는다.
새 wire만 비차단으로 변경·close하고 원래 listener/kubelet/primary server FD는 복제본만 사용한다.
원래 listener는 이미 O_NONBLOCK이어야 하며 공유 OFD flags를 조용히 고치지 않는다.

원래 server/listener/held FD가 사라지거나 교체·PID incarnation/boot가 달라지면 거절한다.
primary wire 재연결은 같은 principal의 metadata transport일 뿐 native admission·fence 권위가 아니다.
이전 처리 요청을 재발행하지 않는다. 원래 manager까지 모든 FD를 잃은 복구는 지원한다고 주장하지 않는다.

## 원래 domain·현재 권한·native 효과

CPU/GPU bootstrap의 signed `ImageRootfs` metadata에서 원래 image reference/config SHA alias를 읽는다.
실제 최초 Create image와 original CPU sandbox image가 각각 일치해야 하고 architecture도 같아야 한다.
사라진 rootfs 파일을 다시 NewAdmission 조건으로 요구하지 않는다. 이미 signed Owned의 metadata이지
새 image 검증·rootfs 생성·Pull 권한이 아니다. readonly S1 최초 bytes는 수정하지 않는다.

현재 port는 입력·remote 객체·원래 S1/domain·execution SHA를 고정한다. caller의 dict와 분리한다.
각 scoped 조회/정리와 common merged 응답은 fresh joint Owned/중앙 권한을 재검사한다.
긍정 권한 bit·이전 응답을 보관하지 않고 idle에 native journal flock을 유지하지 않는다.
broker는 외부 RPC 전에 모든 원래 native flock을 해제하고 요청 앞뒤 새 공동 복원으로 검사한다.
native worker는 각 실제 효과를 원래 lease 안에서 검사·원래 dispatch receipt에 기록하고,
flock 해제 뒤 metadata ACK만 발행한다. 다음 효과나 물리 반환 권위로 ACK를 사용하지 않는다.

허용은 기존 closed unary query 계약과 원래 Stop/Remove 네 개 cleanup이다.
Version/Status·Pod/Container 상태·목록·image 조회·stats/metrics는 기존 protobuf 검증을 사용한다.
ListPodSandboxMetrics는 같은 기존 metric descriptors 계약을 함께 검사한다.
Run/Create/Start·protected Exec/resource update·image Pull/Remove 등 새 효과는 거절한다.
원래 보호 domain의 실패를 primary-only 성공으로 바꾸지 않는다.
원래 Start ACK Unknown은 signed CID의 조회/정리만 가능하고 Unknown/result/history는 그대로다.
새 journal이나 timeout/SQL/새 프로젝트로 이를 해제하지 않는다.

**GetContainerEvents/Evented PLEG stream은 이 복구 mode에서 FAILED_PRECONDITION이다.**
원래 scoped event producer 복구 없이 primary-only stream을 채택하지 않는다.
실제 kubelet이 이 feature를 요구하는지 pilot 적용 전 확인한다. 이를 전체 CRI/GPU 수용으로 표시하지 않는다.
실제로 필수라면 동일 원래 scoped event 계약으로 연결해야 하며, 일반 조회 성공으로 대체하지 않는다.

## 공식 private CLI와 운영 순서

기존 `gpu-platform-original-host-owned-command/v1`의 startup/actor/permissions/private token/CA
custody를 재사용하고 `cri_execution_sha256` 및 선택 `owned_frontend`를 추가한다.
`owned_frontend`의 closed 형태는 다음과 같다. FD 숫자는 실제 상속된 객체가 있어야만 의미가 있다.

```text
rpc: parent_pin socket_pin sandbox_image timeout
kubelet: fd identity
listener: fd descriptor_pin path parent_pin socket_pin
primary_origin: peer_fd identity path parent_pin socket_pin
frontend: binary binary_sha256 timeout
```

```sh
python -m gpu_platform_agent.runtime_gpu_host_runtime \
  --serve-owned-kubelet PRIVATE_RECOVERY
```

`owned_frontend`/`native_cri`/`cri_rpc`와 다른 CLI mode의 혼합은 거절한다.
operator는 현재 승인 SELF·private 입력과 원래 S1 snapshot/native 원문을 확인하고,
원래 manager가 실제 listener/kubelet/primary server pidfd를 넘긴다는 사실을 확인해야 한다.
소켓 경로·숫자 PID만으로 원래 FD를 새로 만들거나 bind하지 않는다.
sealed helper의 startup 실패/권한 철회/원문 교체는 거절하며 자동 startup 재시도는 없다.

SIGTERM/SIGINT는 신규 처리를 멈추고 own metadata child만 stop한다.
이미 수락한 Python/native I/O는 끝날 때까지 drain한다. 30초 join은 관측 한도이지 native 취소가 아니다.
확정할 수 없으면 기존 `_uncertain_originals` deny-only custody에 모든 원래 자원을 보존한다.
재사용/adoption·native cleanup·회계·Unknown 해제에는 사용하지 않는다.
확정 drain 뒤 handler를 복원하고 fresh 공동 Owned/현재 중앙 권한을 확인한 경우만 완료 metadata를 출력한다.
spawn 전 실패에서도 own metadata channels는 닫는다. borrowed 원래 자원은 닫지 않는다.
출력은 false native-startup/create-replay/physical-release/settlement bit와 bounded summary뿐이다.

## 검증 수준과 남은 필수 수용

실제 로컬 kernel/pidfd·Unix·sealed Go child·원래 listener flags·Python owner 프로세스 종료와
successor 프로세스의 same-server 새 HTTP/2 wire를 검증한다. 이 메타데이터 fixture의
signed/native/current port는 명시적 TEST이며 실제 node kubelet 대신 disposable TEST client를 쓴다.
다른 fixture는 실제 signed CPU/GPU 공동 SQLite·S1 최초 원문·별도 프로세스 flock·Unix gRPC와
원래 native IPC/멱등 receipt 구성요소 결합을 검증한다. 이 긍정 native/OS/current/daemon mapping도 TEST다.
두 증거를 실제 GPU 권위나 완전한 production subprocess E2E로 합치지 않는다.
공식 CLI stop/drain/final revoke/uncertain custody 시험은 TEST child seam이며 kernel/process 시험과 구분한다.

다음 필수는 실제 manager FD publication/전달 및 같은 actual group/Pod selector·독립 opaque·
coherent offline 공급을 연결하고, 승인 scope/UID/boot/권한/영향을 다시 대조해 workstation1 checked
first whole 전환과 조건부 원복을 수행하는 것이다. 새 host 권한을 넓히지 않는다.
원래 scope와 native/raw/headACK/current·독립 allocation/fence/물리 반환 증거로 양 arch CNI-NP/GPU와
사용자 LWS의 기존 중앙 비영 usage/release·원장·Credit 정산 및 멀티노드를 수용해야 한다.
그 뒤 같은 P2 offline 설치/API·CLI·worker 사용자/장애·복구, P3 운영/runbook/RC/최종 전수 실행 회귀다.
기존 승인 재질문·보존35DB/기존 pilot DB 접촉·Unknown 강제 해제·새 회계기·선택 기능·종료 조건 축소0이다.

## 최종 관련 회귀와 보존

관련28파일 873 수집/실행/통과·신규58·실패/오류/skip0이다. 세 분할은 같은 최종 source SHA와
서로 다른 case ID를 사용했다. 초기 실패·검토 중 source 변경 실행을 최종 수에 합산하지 않는다.
전체545파일 14,975 수집만이며 전수 실행은 하지 않았다. fresh /tmp PostgreSQL은 종료/제거했다.
source1471/기존1463 unchanged·native70·SQL/lock63·원본11·frozen45·기존 signed history와
직전private125 해시를 보존했다. ruff/format8파일·mypy6파일·OpenAPI/CRI descriptor를 확인했다.
private 원문·source 전후 SHA·JUnit·초기 실패·검토 자료는 `/tmp/gp520.Nkk7oMJb`에 보존하며
공개 검증 자료에는 경로/bytes/SHA와 판정만 둔다. 개발 v520은 아직 actual pilot에 설치하지 않았다.
