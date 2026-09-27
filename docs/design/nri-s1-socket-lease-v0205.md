# v0.205 NRI 소켓 권한 lease의 내구 CAS와 원복 증명

2026-09-27 KST. [현재 상태](status.md),
[검증 기록](../evidence/nri-s1-socket-lease-v0205-2026-09-27.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 목적과 경계

v0.204의 실제 observer는 UID10001이 `root:root 0755`인 `/run/nri/nri.sock`에 연결하지 못했다. 이번 변경은
소켓을 장기간 열거나 상위 `/run/nri` 권한을 넓히지 않고, exact source/node/boot/registration과 한 소켓 객체에
묶인 짧은 권한 lease를 먼저 내구 기록하고 같은 객체의 원래 권한을 복원했음을 증명하는 로컬 계약이다.

이 계약은 host 권한 변경 도구이지 allocation/fence, GPU 물리 반환, 실행 승인 또는 회계기가 아니다. 모든 snapshot은
`runtime_authority`, `allocation_or_fence_authority`, `gpu_released`, `accounting_touched`를 false로 유지한다. 실제
pilot host의 소켓은 이번 단계에서 변경하지 않았고, 합성 Unix socket 시험을 실제 NRI batch나 정산 증거로 취급하지
않는다.

## 내구 상태 기계

`nri_s1_socket_lease.py`는 source의 owner-private directory 안에 mode0600 SQLite journal을 만들고 scope와 event를
hash-chain으로 보존한다. scope는 registration digest/source ID, node UID, boot ID, exact socket path, 최초
device/inode/uid/gid/mode/ctime과 정책을 고정한다. scope/event의 UPDATE·DELETE는 trigger로 금지한다.

정상 순서는 다음과 같다.

1. `ApplyIntent`를 commit하고 event-head CAS를 반환한다.
2. 같은 소켓 객체를 leased group/mode로 바꾸고 `Applied`를 기록한다.
3. `RestoreIntent`를 commit한다.
4. group write를 먼저 제거한 뒤 원래 owner/group을 복원하고 `Restored`를 기록한다.

apply intent 뒤에는 apply를 다시 시도하지 않는다. 어느 syscall에서 중단됐는지 불명확해도 exact Original, 허용된
partial, Leased 상태만 원복할 수 있고 그 외는 Unknown으로 멈춘다. 재시작 뒤 restore는 event-head CAS와 boot를
다시 검사한다. inode가 즉시 재사용될 수 있으므로 최초 ctime과 각 전이 ctime도 검사하며, ApplyIntent만 있는 상태에서
원래 권한처럼 보이지만 ctime이 달라진 객체는 `S1SocketLeaseTargetChanged`로 거절한다. 이미 Restored인 replay도
마지막 event의 exact socket metadata가 현재와 같을 때만 멱등 성공한다.

## cleanup 연결

`S1HostCleanupReader`는 source에 lease journal이 존재하면 read-only로 전체 hash-chain과 registration/node/boot를
검증한다. DaemonSet host cleanup 증거에는 socket group과 lease summary/event head가 포함된다. lease가
`Restored`, physical state가 `Original`, currentness가 true이고 현재 device/inode/uid/gid/mode가 최초 값과 같지
않으면 다음 rollback 단계를 열지 않는다. 과거 lease 미사용 source는 `NotPresent`로 구분해 기존 증거를 깨뜨리지
않지만, 다음 actual lease 실행은 Restored 증거가 필수다.

console entry point `gpu-platform-nri-s1-socket-lease`는 `prepare`, `apply`, `restore`, `status`를 제공한다.
production 정책은 exact `/run/nri/nri.sock`, 최초 `root:root 0755`, 임시 `root:10001 0770`으로 제한한다. 실제
helper는 이 CLI가 들어간 새 검토 image와 exact source mount를 사용해야 하며, 기존 v0.202 node-local image에는
이번 코드가 없으므로 그대로 재사용하지 않는다.

## 검증 결과와 남은 조건

apply/restart/restore/replay, apply·restore intent 직후 crash, chmod 실패, 두 writer 경쟁, journal 변조,
boot/head drift, 소켓 unlink/recreate와 복원 뒤 drift, CLI, cleanup 결합을 실제 로컬 Unix socket으로 검증했다.
집중 범위는 **22/22 통과**(경고2)했다. 첫 NRI 전체 실행은 소켓 교체 시험이 안전하게 거절되었지만 일반 CAS
오류를 반환해 524통과·1실패였고, ctime이 다른 원래 권한 객체를 명시 `TargetChanged`로 분류하도록 수정했다.
직접 `pytest` console script로 실행한 한 번의 collection 오류는 저장소 `scripts` 경로가 빠진 실행 방식 오류이며
통과 수에 포함하지 않았다. 수정 뒤 NRI **525/525**, NRI+user LWS compiler/runtime **609/609**가 통과했고
전체 suite는 **4,917건 수집**만 했다. 최신 전체 실행 통과는 v0.200의 4,867/4,867과 구분한다.

실제 pilot socket lease, 새 observer image build/import, NRI connection/raw batch/head/ACK/restart, current
allocation/fence, 기존 중앙 settlement와 GPU는 아직 미완료다. 다음 실제 실행은 새 LWS/source/attempt와 현재
node UID/boot/socket metadata를 다시 고정하고, 제한 helper로 lease를 적용해 observer connection 뒤 즉시 원복한다.
그 후 Restored event head를 cleanup 증거에 넣고 한 outbox만 기존 중앙 ingest·usage/release·원장·Credit 경로로
보낸다. H200은 이 source/CPU 기능 단계의 필수 조건이 아니며 H200 특화 CUDA/NCCL·메모리·성능은 별도 수용한다.
