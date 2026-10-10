# v0.518 — 원래 signed Owned의 scoped CRI 조회·중지

기준 `2ade95e` / v0.517 / schema062. [검증](../evidence/runtime-host-owned-cri-v0518-2026-10-11.json).
P1-O3의 로컬 복구 증분이다. **전체 kubelet frontend/native worker 프로세스 재시작이나 실제 GPU·반환·정산 수용은 아니다.**

## 기존 권위와 잠금

`runtime_host_owned_cri.invoke`는 원래 readonly S1 snapshot SHA와 execution SHA를 요구한다.
기존 `restore_owned_host`로 signed GPU inventory와 CPU reference, 실제 원래 member/CID,
native journal·원래 installation·현재 승인 recovery actor·기존 중앙 Owned 권한을 검증한다.
새 admission/source, 재작성한 binding, 새 creator/daemon, 추가 journal/회계기를 만들지 않는다.

복구 context는 GPU borrower→root→CPU의 원래 dispatch flock을 수명 동안 보유한다.
containerd RPC가 BinaryName worker를 호출하면 같은 flock이 필요하므로 **외부 RPC 전에 context를 완전히 닫는다.**
조회 scope 구성→요청 operation의 fresh Owned review→모든 flock 해제→RPC→fresh restore/review 순서다.
호출 전후 원래 S1 snapshot과 최초 원문은 같아야 한다. native 결과는 원래 native journal에만 기록된다.
새 reader가 원래 서명을 다시 검증한다. 중앙 권한 또는 native ownership을 캐시하거나 RPC용 새 grant로 바꾸지 않는다.

## 내구 원문과 Unknown

기존 `OriginalCRIView`에서 최초 Run/Create/Start bytes를 읽고 signed CPU/GPU CID를 대조한다.
새 복구 호출만 `allow_unconfirmed_start=True`를 명시할 수 있다.
Run/Create 응답·실제 원래 CID 결속과 세 요청 원문은 여전히 필수다.
Start ACK 유실은 독립적으로 signed 된 CID의 조회·중지를 금지하지 않는다.
**Start result를 추가하거나 Unknown을 완료로 변경하지 않으며 Start/Run/Create를 재전송하지 않는다.**
기존 `--check-owned`의 일반 원문 검사는 여전히 세 ACK를 요구한다.

실제 Create의 `pod_sandbox_id`는 기존 QueryScope가 요구하는 detached 조회용 projection에서만 지운다.
원래 field-order bytes·요청 SHA·S1 이력은 변경하지 않는다. projection은 생성 템플릿이나 재전송 요청이 아니다.

## 제한된 전송·응답

허용 method는 PodSandboxStatus/ListPodSandbox/ContainerStatus/ListContainers와
StopContainer/RemoveContainer/StopPodSandbox/RemovePodSandbox의 **8개뿐**이다.
기존 closed protobuf/request/result 검사를 재사용한다. full exact CID만 허용·unknown field/외부 ID/verbose private info 거절이다.
Start/Run/Create, 이미지 작업, exec/attach, 임의 method, 임의 endpoint, 전체 domain/global merge는 없다.
기존 CPU state와 모든 GPU member 권한을 반복 검사하고, pod 중지는 CPU의 해당 operation 권한도 검사한다.
timeout·terminate/kill/delete 범위는 기존 cleanup_request 계약을 따른다. 직접 joint 전체 cleanup으로 치환하지 않는다.

endpoint는 원래 S1 daemon request의 `prefix/state/containerd.sock`에서만 유도한다.
독립 승인 private 입력의 parent/socket pin과 현재 inode·mode를 호출 앞뒤 대조한다.
이는 caller가 독립 승인한 현재 전송 metadata다. S1에 과거 socket inode가 보존됐다고 주장하지 않으며,
pin만으로 설치 당시 socket/같은 wire/native 권위를 인증하지 않는다.
원래 signed daemon의 PID/start-ticks/boot/executable/UID/GID/cgroup/namespace를 실제 kernel pidfd와 대조한다.
parent PID만 원래 parent 또는 원래 plan PID1의 정상 reparent를 허용한다. signed 원본을 재작성하지 않는다.
별도 Unix listener peer probe도 held daemon PID/UID/GID와 대조한다.
이는 deny-only listener metadata 확인이지 **후속 gRPC wire/native 실행 attestation이 아니다.**
기존 실제 native worker의 원래 caller/현재 권한/서명 경계 검사는 별도로 필수다.
죽은/재사용/다른 daemon, 외부 parent, 교체 socket은 복구하거나 채택하지 않는다.

gRPC retries/proxy는 끄고 bounded timeout/wire를 유지한다. 응답 유실은 자동 재시도하지 않는다.
명시적 다음 조회·중지는 새로운 Owned 검사를 수행할 뿐 이전 효과의 성공 증거가 아니다.
빈 목록·404·빈 cleanup ACK는 GPU 물리 반환/parent teardown/root detach/정산 권위가 아니다.

## 공식 CLI

기존 `gpu-platform-original-host-owned-command/v1` private 설정에
`cri_execution_sha256`와 `cri_rpc={method,request_base64,transport}`를 추가하고
`python -m gpu_platform_agent.runtime_gpu_host_runtime --invoke-owned-cri PRIVATE_RECOVERY`로 호출한다.
`transport`는 closed `{parent_pin,socket_pin,sandbox_image,timeout}`다.
이미지는 독립 operator의 metadata 입력이며 이 경로는 이미지 조회/생성 권한을 제공하지 않는다.
원래 startup/actor/snapshot/permissions·private input/token/CA custody는 그대로 필수다.
다른 Owned command와 cri_rpc 혼합은 거절한다. private credential/input 교체 시 결과를 발행하지 않는다.
출력은 bounded method·요청/응답 SHA·응답 byte 수·ACK-only와 false release/settlement bit뿐이다.
원문 protobuf/템플릿/env/token을 stdout이나 예외에 출력하지 않는다.

## 검증 수준과 남은 필수 작업

실제 로컬 S1 SQLite·signed dispatch journal·별도 프로세스 flock·Unix gRPC·pidfd·private 파일을 시험한다.
joint fixture의 host/native/current 긍정과 signed daemon mapping은 **TEST**다.
실제 kernel listener 시험의 snapshot도 TEST이며 native/현재 권한으로 사용하지 않는다.
실패·권한 철회·응답 유실·socket/private file 변조·32 경쟁·새 reader reopen과 회귀/보존 결과는 연결 검증 자료에 기록한다.

최종 관련 회귀의 재현 대상은 다음 10개 파일이다. 기존 offline 개발 Python 환경과
**새 `/tmp` fixture**에서 실행한다. PostgreSQL은 기존 conftest의 자동 종료/제거 경로를 쓴다.
예비/분할 실행의 중복 통과를 합산하지 않으며, 전체 `--collect-only`는 전수 통과가 아니다.

```sh
python -B -m pytest -q \
  tests/test_runtime_host_owned_cri.py tests/test_runtime_host_owned.py \
  tests/test_runtime_host_owned_command.py tests/test_runtime_gpu_owned_graph.py \
  tests/test_runtime_host_cri_owned.py tests/test_runtime_host_cri_custody.py \
  tests/test_runtime_kubelet_owned.py tests/test_runtime_kubelet_outcome.py \
  tests/test_runtime_gpu_host_runtime.py tests/test_runtime_permission_api.py
```

전체 frontend의 원래 listening FD/kubelet pidfd publication과 native worker의 Owned 복원을 이 broker에 연결해야 한다.
그 뒤 실제 group/Pod selector·독립 opaque/coherent offline 입력→승인 checked 전환/첫 whole/조건부 원복,
실제 CNI/NP·GPU/독립 allocation/fence/물리 반환·기존 비영 중앙 정산·멀티노드가 남는다.
같은 P2 offline/API·CLI·worker 장애·복구 여정→P3 runbook/RC/최종 전수 회귀 순서와 종료 조건은 축소하지 않는다.
