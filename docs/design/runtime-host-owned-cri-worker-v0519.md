# v0.519 — 원래 native worker의 요청 단위 Owned 복원

기준 `849851a` / v0.518 / schema062. [검증](../evidence/runtime-host-owned-cri-worker-v0519-2026-10-11.json).
P1-O3의 필수 복구 구현이다. **전체 frontend 복구·실제 GPU·물리 반환·정산 수용이나 첫 배포판 완료는 아니다.**

## 해결한 충돌과 원래 권위

v518 scoped endpoint broker는 원래 signed CPU/GPU 공동 Owned를 RPC 앞뒤에 복원한다.
기존 lifetime `RecoveredCRIOwner`는 모든 native journal flock을 계속 보유하므로 broker의 검증과 충돌한다.
새 `JointOwnedCRIOwner`는 원래 manager가 보존한 listening FD를 빌리고,
`JointOwnedCRIShimAuthorizer`가 **각 요청 안에서만** 같은 원래 공동 Owned를 복원한다.
idle accept loop는 S1·private custody·원래 held shim과 socket metadata만 검사하며 native flock을 잡지 않는다.
새 journal·admission·source·PID 검색·listener bind·신규 target 등록·회계기는 없다.
기존 lifetime/first-create/callback CRI 경로는 기존 계약과 응답 잠금 순서를 유지한다.

operator가 지정한 full exact CID는 기존 signed CPU 또는 GPU handler 중 하나와 일치해야 한다.
constructor의 최초 짧은 복원은 operator 입력 검증이며 peer 입력을 읽기 전이다.
원래 target/custody/snapshot SHA와 원래 shim PID 객체, caller executable/prefix를 고정한다.
원래 manager가 따로 보존한 concrete `ProcessHandle`을 요구하고 그 pidfd만 복제한다.
원래 shim이 죽었거나 모든 원래 FD가 유실됐다면 거절한다. 새 PID/parent/shim/listener를 채택하지 않는다.

## 요청·효과·응답 경계

허용 native operation은 `state`, `terminate`, `kill`, `delete`의 네 개뿐이다.
`create`/`start`는 Known 재실행 요청이라도 거절하며 기존 Run/Create/Start 원문과 Unknown은 그대로다.
CID/operation/원래 shim을 먼저 검사하고, 실제 socket peer의 kernel PID 객체·원래 parent·exe/prefix를 인증한 뒤
처음으로 native journal을 복원한다. 외부 resolver/callback fallback을 허용하지 않는다.

같은 joint Owned 복원 → 기존 CPU/GPU authorizer → 같은 원래 lease/handler/native effect →
효과 뒤 원래 native/current/모든 member 검사 → 복원 context와 **모든 native flock 해제** → 응답 발행 순서다.
effect lease는 실제 실행과 마지막 current 검사까지 유지한다. 이를 metadata 응답용 새 grant로 바꾸지 않는다.
원래 signed 결과와 멱등성을 사용하고 native 결과는 원래 journal에만 남긴다.
native Unknown은 기존 reconciliation guard가 거절한다. timeout/임의 SQL/새 프로젝트로 우회하지 않는다.

응답을 lease 안에서 먼저 보내면 broker가 ACK 직후 같은 flock을 재개방할 때 충돌한다.
새 exact authorizer만 응답을 native scope 밖에서 보낸다. 응답 직전 실제 kernel caller를 다시 잡고,
불변 **원래 permission reference**마다 기존 remote의 fresh nonce/current Owned 검사를 수행한다.
긍정 permission bit를 저장하지 않으며 private 입력/token/CA·actor·같은 S1 원문·원래 shim도 반복 검사한다.
발행용 검사에서 전체 native 복원을 또 열지 않는다. 효과의 native 검증은 이미 원래 lease 안에서 끝났고,
ACK는 metadata일 뿐 다음 효과·물리 반환·회계 권위가 아니다. 기존 10초 IPC 제한은 늘리지 않았다.
응답 유실 또는 발행 전 철회는 ACK를 거절하지만 이미 내구 기록된 효과를 취소/재전송하지 않는다.
다음 명시적 요청은 새 현재성 검사 뒤 기존 Known 결과를 읽으며 실행을 반복하지 않는다.

## 공식 private CLI와 상속 FD

기존 `gpu-platform-original-host-owned-command/v1` 설정의 선택 `native_cri`는 다음 closed 필드다.

```text
container_id original_shim original_shim_fd caller_executable_sha256
argv_prefix listener_fd path parent_pin socket_pin workers
```

기존 startup/승인 actor/expected_snapshot_sha256/permissions와 private 파일/token/CA custody를 재사용한다.
원래 listening FD와 shim pidfd는 별개이며 0/1/2를 쓰지 않는다. worker 수는 1..32다.

```sh
python -m gpu_platform_agent.runtime_gpu_host_runtime \
  --serve-owned-native-cri PRIVATE_RECOVERY
```

다른 Owned mode와 `native_cri`, 또는 이 mode와 `cri_rpc`의 혼합은 거절한다.
이 명령은 원래 manager가 실제 FD를 상속시키는 절차가 있어야 사용할 수 있다.
설정에 FD 숫자를 쓰는 것만으로 원래 PID 객체나 listener를 만들지 않는다.

listener의 기존 `F_GETFL`/`O_NONBLOCK`을 확인하고 Python wrapper의 timeout metadata를 복원한다.
`socket.dup()`이 timeout=None을 따라 **공유 open-file-description**을 blocking으로 바꾸지 않도록 한다.
원래 blocking FD는 변경해 고치지 않고 거절한다. 전후 flags·socket pin을 확인하며 자신의 복제 FD만 닫는다.
SIGTERM/SIGINT는 새 accept를 멈추고 기존 owner가 이미 받은 요청을 drain한다.
signal/close 자체는 native 취소·GPU stop·반환·Unknown 해제를 하지 않는다.
drain 뒤 마지막 fresh 공동 Owned/중앙 권한 검사 없이 `current_owned_verified`를 발행하지 않는다.
서비스 → authorizer → listener/shim 복제본 순서로 닫으며 manager 원래 FD와 signed/S1 원문은 보존한다.
공개 출력은 완료/거절 수와 false physical/settlement bit뿐이고 wire/private credential을 출력하지 않는다.

## 검증 수준과 재현

새 시험의 signed 공동 SQLite·원래 dispatch journal·별도 프로세스 flock·실제 Unix SEQPACKET와
상속 FD flags·32 경쟁·새 reader/worker 재개방·drain은 실제 로컬 검증이다.
joint fixture의 원래 shim은 이미 종료됐으므로 긍정 held/caller/native/current는 **TEST** port다.
이 fixture를 실제 kernel/native/GPU 권위로 해석하지 않는다.
추가 real kernel 음성 시험은 실제 process/pidfd/원래 caller guard로 prefix/다른 parent를 복원 전에 거절한다.
기존 real peer/transport/owner/recovery 회귀는 별도로 포함한다. 음성 검증도 실제 GPU 긍정 수용은 아니다.

CPU/GPU kill/delete·Known 멱등 재개방, 현재 CPU/GPU 철회, 효과 뒤 ACK 유실/철회,
인증 전 CID/create/start/죽은 shim/외부 resolver 거절, native Unknown 무재실행,
private token 교체·blocking FD·종료 직전 중앙 철회, 원래 FD 보존과 실제 ACK 시 flock 해제를 시험한다.
32개 제안 요청을 모두 완료했다고 주장하지 않는다. 실제 accepted/completed와 제안 수를 구분하며
기존 단일 dispatch와 drain을 검증한다. 경쟁 중 exclusivity 거절을 내부 자동 retry로 숨기지 않는다.

최종 18파일 관련 실행 목록과 고유 수, 전체 수집만의 수, 초기 실패와 source 변경 실행은 연결 evidence에 기록한다.
최초 세 batch는 동일 source SHA로 실행하고 고유 case ID를 대조한다.
579 중577 통과/CPU·GPU CLI TEST 철회 연결 실패2였다. CLI가 아닌 별도 joint remote를 바꾼 TEST를 보정했다.
원래 시험 bytes를 재구성해 기록 SHA와 대조하고 제품·다른 시험·공유 fixture/다른 AST 불변을 확인했다.
보정된 파일 전체27 사례를 같은 최종 source의 세 영향 batch로 다시 실행해 모두 통과했다.
552 불변 사례와 보정 파일27의 고유 검증을 구분하며 최초 통과25를 중복 합산하지 않는다.
보정 뒤18파일 전수 재실행은 하지 않았다. 수용 회귀 실제606 실행/604 통과·초기 실패2 보존이다.
전체543파일14,917 수집만이며 전수 실행0이다. 실제 시간/요약과 별도 예비 실행은 evidence에 기록한다.
전수 수집은 전수 통과가 아니다.
로컬 DB는 새 `/tmp` PostgreSQL만 사용하며 자동 종료·제거를 확인한다. 보존35DB/기존 pilot DB는 접촉하지 않는다.

관련 회귀의 재현 대상은 아래 18파일이다. 새 임시 fixture root/TMPDIR와 기존 offline 개발 Python 환경을 사용한다.
실제 최종 실행은 고유 case ID를 세 batch로 나눴으며 이 전체 목록의 중복 실행을 통과 수에 더하지 않는다.

```sh
python -B -m pytest -q \
  tests/test_runtime_host_owned_cri_worker.py tests/test_runtime_host_owned_cri.py \
  tests/test_runtime_host_owned.py tests/test_runtime_host_owned_command.py \
  tests/test_runtime_gpu_owned_graph.py tests/test_runtime_host_cri_owned.py \
  tests/test_runtime_host_cri_custody.py tests/test_runtime_kubelet_owned.py \
  tests/test_runtime_kubelet_outcome.py tests/test_runtime_gpu_host_runtime.py \
  tests/test_runtime_permission_api.py tests/test_runtime_cri_transport.py \
  tests/test_runtime_cri_peer.py tests/test_runtime_cri_owner.py \
  tests/test_runtime_cri_recovery.py tests/test_runtime_gpu_cri_recovery.py \
  tests/test_runtime_sandbox_cri.py tests/test_runtime_sandbox_cri_overlay.py
```

## 남은 필수 단계

원래 manager의 frontend listening FD/kubelet pidfd publication·Go ingress와 이 native worker를
v518 broker에 연결한 **전체 endpoint 프로세스 장애/재시작** 검증은 아직 남는다.
이번 component worker 구현만으로 전체 복구, 실제 cluster 설치 또는 GPU 수용을 주장하지 않는다.
다음은 같은 actual group/Pod UID selector·독립 opaque/coherent offline 공급과 checked first whole/조건부 원복이다.
승인 workstation1 범위는 실제 실행 직전 현재 환경/권한/만료/영향을 확인하며 동일 범위 승인을 반복 요청하지 않는다.
실제 CNI/NP·GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 비영 중앙 정산·멀티노드,
같은 P2 offline/API·CLI·worker 사용자/장애·복구 → P3 운영/배포/runbook/RC/최종 전수 회귀가 남는다.
선택 기능 추가나 종료 조건 축소 없이 진행한다. 개발 v519는 미설치이며 마지막 실제 image512와 구분한다.
