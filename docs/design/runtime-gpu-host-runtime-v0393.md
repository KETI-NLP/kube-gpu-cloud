# v0.393 원래 host·creator·daemon의 공식 조립과 내구 수명

2026-10-07 KST, 기준 `e0b65b0`/DB schema062.
[이전 설치 계약](runtime-gpu-host-install-v0392.md),
[기존 root 설치](runtime-gpu-kernel-install-v0390.md),
[현재 상태](status.md), [필수 티켓](../handoff/sol-development/04-remaining-work.md).

## 이번 제품 구현

`OriginalGPUHostRuntime`은 기존 S1 host installer의 parent→SELF creator 배치가
Known/current일 때만 원래 creator pidfd를 잡고 기존 `OriginalDaemonProcess`를 한 번 시작한다.
동일 child ELF/parent/boot/UID/GID/cgroup/namespace 응답을 내구화한 뒤 같은
`OriginalDaemonCreator`를 반환한다. metadata worker는 이 동일 session/creator를 유지한다.
설치기의 최초 single-threaded/childless 조건은 source/RPC thread와 daemon 시작보다 앞선다.
host를 먼저 생성했으나 이후 입력/시작이 실패한 경우에도 host 수명 기록은 보존한다.
기존 S1 SQLite 연결의 thread-affinity를 바꾸지 않았다. host/runtime 호출은 원래 설치 문맥에서
실행하고 worker에는 동일 creator owner를 공급한다. runtime lock을 추가했다고 S1 연결 자체가
임의 worker thread에서 안전하다고 주장하지 않는다. 운영 공급의 설치 문맥/worker 간 호출 조합은
다음 계약·통합 시험에 포함한다. 경쟁 journal writer 시험은 각 writer의 독립 연결을 사용한다.

기존 `s1-install.sqlite` events/hash chain/CAS에 `HostDaemonIntent`→`HostDaemonKnown`과
명시적 `HostDaemonStopIntent`→`HostDaemonExited`를 추가했다. 별도 DB/table/키/소유 store/
회계기는 없다. 완전한 Kube 응답과 parent/creator Known이 먼저 필요하며 기존 host-free wire는 유지한다.
내구 intent 뒤 spawn/응답 유실은 Unknown이다. 현재 matching child를 발견해 채택하거나
새 owner/session/daemon으로 재생성하지 않는다. 요청 pin은 canonical bytes로 고정한다.

`configure_gpu`는 동일 owner의 lease, host init/root/parent를 기존
`OriginalGPUKernelInstaller`와 `OriginalGPUAllocationIssuer`에 공급한다. 기존 deny-only root
설치기 slot은 실패에도 남고 같은 설치기의 metadata rebind를 사용한다. 이 함수 자체는
member를 생성하거나 GPU grant/open/start/정산하지 않는다. 실제 운영 member/CRI 공급은 아직 미완료다.
새 제품 함수의 조립 양성은 **TEST 연결 포트** 시험이다. 실제 root/BPF/issuer 수용으로 올리지 않는다.
기존 kernel/issuer의 별도 계약 시험도 이번 관련 회귀에 포함한다.

## 시작과 종료의 조건 분리

새 admission/current는 원래 PID1 peer/view 및 unit inode/invocation, 원래 creator/daemon과
기존 process capability envelope를 반복 검사한다. 종료는 새 admission이 아니다. 기존 입력이나
PID1 current가 철회되어도 같은 held original child/pidfd만 명시적으로 SIGTERM할 수 있다.
GPU claim이 하나라도 있거나 root installer slot이 생긴 session은 metadata-only stop을 거절한다.
claim/Unknown/Credit/호출 slot을 지우는 API는 추가하지 않았다.

startup 응답이 없는 경우의 명시적 abort는 그 살아 있는 원래 session의 Popen/pidfd inode를
StopIntent에 남긴다. terminal child를 관찰해 Exited를 기록해도 원래 startup Unknown은 남는다.
StopIntent 이후 유실/timeout은 재신호하지 않는다. 동일 Popen의 terminal exit와 held pidfd readiness를
읽어 Exited 기록을 보완할 수 있을 뿐이다. 자동 SIGKILL/재시작/PID lookup/adoption은 없다.
close는 terminal/no-child인 자신 소유 참조만 닫으며 borrowed host/journal/manager와 unit은 보존한다.

daemon exit, host unit 존재, root Ready, source 서명/ACK는 allocation/fence/물리 반환/정산 증거가 아니다.
모든 해당 상태 flag는 false다. 기존 중앙 usage/release·원장·Credit/source/outbox/head/ACK를 대체하지 않는다.

## 운영자 진입점과 승인 영향

새 console entrypoint/의존성/uv.lock 변경 없이 다음 module CLI를 제공한다.

```text
python -m gpu_platform_agent.runtime_gpu_host_runtime --inspect PRIVATE_FILE
python -m gpu_platform_agent.runtime_gpu_host_runtime --serve PRIVATE_FILE
```

파일은 owner-only regular JSON이고 journal/manager/daemon의 닫힌 schema만 받는다.
공식 S1 등록/candidate/attempt와 original manager·ELF/config digest·prefix inode pin을 독립 설치자가
공급한다. 임의 import/shell/프로그램/tenant 요청으로 호스트를 선택하지 않는다. `--inspect`는 기존
S1를 read-only로 열며 PID1/host/process 발견이나 unit 효과 없이 상태를 반환한다.
`--serve`는 **원래 daemon metadata supervisor**다. kubelet admission/provider나 실제 GPU 수용이 아니다.
SIGTERM/SIGINT는 명시적 original stop만 요청하며 불확실 결과를 숨겨 성공으로 만들지 않는다.

실제 적용 영향은 이전 승인과 같은 새 SELF scope/parent 및 original daemon child의 생성·명시적
종료다. 기존 프로세스/사용자 GPU FD를 이동·종료하지 않고 승인한 host 권한을 반복 요청하지 않는다.
host scope가 Pod 바깥에서 살아남을 수 있으므로 Pod 종료를 host 수명 정리로 간주하지 않는다.
보존35DB 접촉·host/BPF/GPU 실제 설치는 이번 로컬 검증에서 없다.

## 남은 필수 조건

P1-O3 전체 owner/held FD 소실 뒤 기존 Owned 경로와 원래 host unit 수명·정리 복구,
운영 CRI/native/OS-current·완전 driver/FD-export/member 공급을 연결하고 실패/경쟁/재시작을 시험한다.
승인된 실제 노드에서 현재 기존 GPU 이용자 영향을 다시 대조한 뒤 집행·철회·전체 반환과 같은 적격
실행의 기존 중앙 비영 정산/지원 멀티노드를 수용한다. 이어 동일 실제 설치의 P2 공식 사용자 여정,
P3 장애/복구/RPO/RTO/고정 RC와 전체 회귀다. 첫 배포판은 아직 미완료다.

## 최종 고정 검증 기록

관련46파일1,877/1,877·원래 네 Popen exit0·source1,239 전후 동일·628.877초다.
전체412파일10,328은 수집만/전체 회귀 실행·통과0이며 예비·설치 수는 합산하지 않는다.
새 wheel-only409/409·unique409·제품 module358 새 prefix와 공식 로컬 offline 여정/복구·정적/보호 검사를 통과했다.
[검증](../evidence/runtime-gpu-host-runtime-v0393-2026-10-07.json)에 최초 실패/진단/원래 terminal/log/XML/SHA와 미완료 조건을 기록했다.
