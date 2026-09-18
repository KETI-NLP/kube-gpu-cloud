# v0.44 — GPU 장치 관측과 원본 검증 계약

후속 v0.45: [UID-bearing checkpoint 계약](device-checkpoint-contract.md)에서 Python/upstream Go checksum 비교와 실제 UID 대조를 구현했다. 아래 v0.44의 checksum 미검증 기록은 당시 이력이며, 실제 할당 경계·독립 fence는 계속 미완료다.

2026-09-18, 기반 `6ffe9b6`. R-04c2b2b2 중 **현재 장치 관측·교차 대조**를 구현했다. 실제 할당 시작/반환 이벤트 journal은 아직 구현하지 않았다. [v0.43 런타임 계약](node-observer-contract.md)을 재사용하고 [검증 기록](../evidence/device-observer-2026-09-18.json)에 실제 조회와 시험 결과를 구분한다.

## 데이터 출처와 보장

kubelet의 [PodResources v1 원본](https://github.com/kubernetes/kubelet/blob/v0.35.0/pkg/apis/podresources/v1/api.proto)은 Pod/namespace/container **이름**과 device ID를 제공한다. Pod UID·container ID·할당 시작/반환 시각은 제공하지 않는다. [Kubernetes의 관측 API 설명](https://kubernetes.io/docs/concepts/extend-kubernetes/compute-storage-net/device-plugins/#monitoring-device-plugin-resources)에 따라 List와 GetAllocatableResources만 읽는다. allocatable은 가용 목록이며 현재 비어 있는 장치 수가 아니다.

같은 제한된 조회 구간에 Kubernetes UID/node/boot, CRI container ID, PodResources 이름/device, NVIDIA UUID/compute PID를 대조한다. 전후 값이 같더라도 stale PodResources에 남은 이전 Pod의 이름 재사용을 배제하지 못한다. 따라서 성공도 `AssociationObserved`/`TemporalCorrelationOnly`이며 UID 기반 소유권 증명이 아니다. 관측 시각으로 할당 시작·끝, 구간 길이, 과금액을 만들지 않는다.

NVIDIA `--query-compute-apps=gpu_uuid,pid`는 compute 프로세스 목록이다. graphics 및 모든 장치 사용자 부재를 증명하지 않는다. 빈 compute 목록·빈 List·device 소실·CRI 종료·Pod404는 반환 증거가 아니다. `accounting_eligible=false`, `release_verified=false`를 서명/검증 양쪽에서 강제한다. 공개 serving gate, quota, Credit, 기존 Unknown을 변경하지 않는다.

## 모듈·의존성

- evidence `podresources.py`: gRPC 없이 protobuf 원본을 해석한다. 1MiB 응답 제한·정규 base64·unknown field(중첩 포함)·중복 이름/ID를 검사한다. CPU/memory/topology도 원본 wire에 보존하지만 GPU 소유권으로 해석하지 않는다.
- agent `podresources.py`: 명시적 Unix socket, List/GetAllocatableResources만 호출, RPC별 최대5초, 자동 retry/proxy 비활성. TCP 대상은 거절한다. 권한은 Unix 파일·실행 계정 경계를 따르며 이 버전은 운영 배포/RBAC를 만들지 않는다.
- agent `gpu_inventory.py`: 명시 NVIDIA 실행 파일과 제한된 subprocess로 UUID/compute PID만 읽는다. `/proc/PID/stat` 전후 start ticks와 cgroup을 비교해 PID 재사용·조회 중 소실을 거절한다. process comm/인수는 저장하지 않는다.
- agent `device_collector.py`: 신원/boot → 장치/GPU → CRI → 장치/GPU → 신원/boot 순서로 읽고 wall/monotonic 30초를 검사한다. 이는 수용 가능한 관측 구간 제한이며 전체 명령의 30초 hard timeout은 아니다. 각 RPC/subprocess는 별도 제한을 적용한다. 조회 실패는 Unknown 원본 오류로 기록한다.
- evidence `device_observation.py`: 순수 대조·서명 검증·관측 이력 생성. 기존 원자 SQLite `NodeJournal`이 계약 모듈을 주입받으며 기본값은 기존 runtime이다. 서버나 원장에 의존하지 않는다.

`grpcio==1.84.0`은 agent, `protobuf==7.35.1`은 evidence, `grpcio-tools==1.84.0`은 개발용이다. 기존 lock 패키지 버전은 보존한다. upstream v0.35.0 proto/Apache-2.0 LICENSE와 descriptor를 evidence wheel에 포함한다. 원본 SHA256은 `f65bc77eb41334effc87fdd8c234bdcdbf01a64122010dca50a6fecfaed9390c`다. [생성기](../../scripts/podresources_proto.py)의 `--check`를 CI에서 실행하여 descriptor 재현성을 검사한다. `.proto`를 임의 축소하지 않는다.

## 범위·상태·서명

binding은 정확히 `{runtime: v0.43 scope, resource_name: "nvidia.com/gpu", device_ids: [한 개의 full GPU UUID]}`다. GPU index·MIG·replica/time-sharing·DRA는 이 계약의 검증 대상이 아니다. 조회 전체에서 DRA가 발견되면 물리 장치 충돌을 배제할 수 없어 Unknown으로 남긴다. 다른 장치 개수로 일반화하려면 별도 계약과 실제 검증이 필요하다.

raw는 `error`, `runtime`, `podresources_before/after`, `gpu_before/after`다. PodResources는 두 RPC의 응답 bytes를 base64로 보존한다. GPU 원본 투영은 UUID, PID/start_ticks/cgroup만 보존한다. 다른 사용자의 Pod/container 이름·cgroup도 포함될 수 있어 owner-only journal/export로 취급하며 사용자 조회 API에 노출하지 않는다.

| 입력/사건 | 결과·조치 |
|---|---|
| 단일 runtime 세대·일치하는 이름/device·full UUID·동일 전후 목록 | AssociationObserved; TemporalCorrelationOnly |
| UID/boot/container 변경·재시작·여러 container 세대 | Unknown, v0.43 원인 유지 |
| 장치 소유자 중복·타 Pod 소유·목록 불일치/소실·capacity 미등록 | Unknown, 할당/반환 추정 없음 |
| DRA·지원하지 않는 device 표현 | Unknown 또는 명시 binding 거절 |
| GPU 프로세스 변화·타 cgroup·start ticks 변경/소실 | Unknown, 실패한 부분 관측으로 과금하지 않음 |
| RPC 중단·권한 오류·유효하지 않은 wire·30초 초과 | SourceUnavailable/SourceInvalid/ObservationTooSlow, Unknown |
| 서명/원본/head/순서/epoch 불일치·시계 역행 | 검증/append 거절, 기존 journal 보존 |

wire envelope는 schema1, kind `node-device-observation`, v0.43과 같은 scope/epoch/sequence/previous_hash/observed_start_ns/observed_end_ns/raw_sha256/result 필드다. 서명 domain은 `gpu-platform:node-device-observation:v1\0`로 runtime 및 serving-usage/release와 분리한다. 6MiB/record, journal의 기존64MiB·10,000record 상한을 유지한다. 외부 trusted key·binding·head로 검증하며 동일 키만으로 trust domain을 넘어갈 수 없다.

이력은 `DevicesSeen`, `DevicesSeenAgain`, `ObservationGap`만 생성한다. 재등장도 새 할당으로 해석하지 않는다. 장치가 사라졌다고 allocation 종료 이벤트를 생성하는 경로는 없다. 주기 실행·중앙 freshness/ACK·키 회전·다세대 복구는 이번 로컬 one-shot CLI 범위 밖이다.

## CLI와 API 호환성

기존 `gpu-platform-node-observer`에 `init/collect/export/verify --profile device`를 추가했다. 기본 runtime 명령·journal 형식·서명은 유지한다. device collect는 기존 `--config --crictl --endpoint` 외에 `--podresources-socket --nvidia-smi`의 절대 경로를 요구한다. keygen은 공통이다. binding/config/private key는 기존 owner-only 읽기 규칙을 따른다.

```bash
.venv/bin/gpu-platform-node-observer init --profile device \
  --directory .local/device-journal --binding .local/device-binding.json \
  --key-file .local/device.key
.venv/bin/gpu-platform-node-observer collect --profile device \
  --directory .local/device-journal --binding .local/device-binding.json \
  --key-file .local/device.key --config .local/node-config.json \
  --crictl /absolute/path/to/crictl --endpoint unix:///absolute/path/to/containerd.sock \
  --podresources-socket /var/lib/kubelet/pod-resources/kubelet.sock \
  --nvidia-smi /usr/bin/nvidia-smi
```

예시 경로는 실행 노드에서 확인·권한 제한한 값으로 대체한다. 개발 호스트를 실행 노드로 가정하지 않는다. 실제 시험의 원격 bridge는 진단 전용이며 제품의 원격 credential 배포 경로가 아니다. DB schema031과 OpenAPI는 변경하지 않는다. v0.42 중앙 usage/release endpoint에 이 bundle을 제출할 수 없다.

## 실제 조회와 장애 검증

두 노드의 기존 device-plugin helper, 운영자 연결, 합성 diagnostic group을 이용했다. 개발 호스트 Python gRPC가 owner-only 임시 Unix socket을 통해 기존 `nc.openbsd`의 stdio에 연결하여 kubelet socket을 읽었다. 노드에 listener·프로그램·파일을 설치하지 않았다. remote child는20초 제한이며 bridge는 각 방향8MiB 제한과 종료 시 process group 회수·UID 재검사를 적용한다.

workstation1와 spark-6bd6에서 각각 두 번 CRI/PodResources/NVIDIA 원본을 수집하고 서명/head를 검증했다. List에는 각각 여러 container가 있었고 각 노드는 full GPU UUID 하나를 광고했다. 대상 helper 자체는 GPU 할당이 없으며 restart count1·과거 container 세대가 있어 **4개 관측 모두 Unknown**이다. 이 진단의 exit0은 원본 조회 성공이며 실제 workload 할당·serving 수용 성공이 아니다. 실제 allocation 성공/실패 사례는 후속 고정 workload 시험으로 확인해야 한다.

[시험](../../tests/test_device_observer.py)은 실제 로컬 Unix gRPC server, RPC 오류/기한/응답 크기, malformed/unknown protobuf, 이름 충돌/DRA/PID 재사용/boot 변경, 서명·head 변조, domain 격리, 별도 Python 프로세스 journal 재개방, CLI 전체 여정, bridge 종료 중 신원 조회/child 정리를 다룬다. 결과와 실제 조회 원본 hash는 검증 JSON에 기록한다.

## 후속 allocation 자료의 실제 읽기 조사

두 노드의 `/var/lib/kubelet/device-plugins/kubelet_internal_checkpoint`를 기존 helper의 read-only host mount에서 읽었다. 원본은 owner-only `.local/serving-v044/checkpoint-research`에 보존하고 Git에는 필드/개수/hash만 남긴다. workstation1은719bytes, spark-6bd6은827bytes였다. 양쪽 모두 `Data`/`Checksum`, `PodDeviceEntries`/`RegisteredDevices`와 GPU entry 하나가 있었다. entry에는 `PodUID`, `ContainerName`, `ResourceName`, NUMA별 `DeviceIDs`, `AllocResp`가 있었다. `AllocResp` 내용은 공개하지 않는다.

이 구조는 [upstream v1.35.0 checkpoint 소스](https://github.com/kubernetes/kubernetes/blob/v1.35.0/pkg/kubelet/cm/devicemanager/checkpoint/checkpoint.go)와 필드 수준에서 대응한다. 해당 소스는 allocation/release timestamp와 명시 version 필드를 제공하지 않는다. [checksum 소스](https://github.com/kubernetes/kubernetes/blob/v1.35.0/pkg/kubelet/checkpointmanager/checksum/checksum.go)는 JSON bytes SHA가 아닌 Go DeepHashObject와 FNV32a를 사용한다. 이번 SHA256은 보존 원본의 식별자이며 kubelet checksum 검증이 아니다. 실제 RKE2 build의 동일성·checksum 해석·production parser는 아직 검증/구현하지 않았다.

각 entry의 Pod UID는 후속 API 조회에서 해당 노드의 현재 Pod 목록에 없었다. 이 결과는 현재 checkpoint를 그대로 live allocation으로 수용하면 안 된다는 조사 근거다. API 부재도 물리 반환을 증명하지 않으므로 allocation/release 판정은 모두 null로 남겼다. 다음 구현은 UID 매핑만 붙이는 것으로 끝내지 않고 stale 상태·관측 단절·경계 이벤트 출처를 함께 다뤄야 한다.

## 요구사항 추적과 다음 티켓

| 요구 | 이번 부분 구현·검증 | 남은 수용 기준 |
|---|---|---|
| FR-02/03/05/26, NFR-01/03 | 명시 endpoint·UID 전후 검사·별도 domain·변조/교체 거절 | production 신원/RBAC·키 철회·host socket 격리 |
| FR-07/14/15/16, UR-02 | 실제 장치 raw 보존·불확실성 표시·과금/반환 오용 차단 | UID-bearing allocation 경계·독립 fence·중앙 raw 검증/회계 |
| FR-49/50/87 | Python CLI·전송/순수 해석/저장 분리·두 아키텍처 실제 읽기 | node 배포·실제 serving ranks·모델/gateway 수용 |
| 장애·회복 | journal 재개방·head·프로세스 교체·RPC 단절·진단 연결 회수 | 중앙 ACK/freshness·관측 공백 정책·다세대/키 회전 |

1. **R-04c2b2b2 계속 — UID-bearing allocation 근거**: 실제 kubelet/device-manager 자료에 Pod UID·device 매핑과 할당/해제 경계가 존재하는지 먼저 읽기 조사한다. checkpoint는 현재 상태일 수 있으며 파일 mtime/관측 시각을 이벤트 시각으로 사용하지 않는다. format/version/checksum·stale 세대·원본 범위를 검증하고 경계 시각이 없다면 source instrumentation 계약을 설계한다. 관측되지 않은 과거를 복원하지 않는 시험이 필수다.
2. **R-04c2b2b3 — 독립 fencing·중앙 수신**: 재실행 억제·물리 반환 witness·현재 provider 권한과 raw/head/epoch/철회/freshness/ACK를 연결한다. 독립 검증을 통과한 실제 source만 usage/release를 발행할 수 있어야 한다. snapshot·서명만으로 launch/환급하는 시험은 거절한다.
3. **R-04b-GPU / R-04c3**: 공간 준비 뒤 fresh preflight와 실제2노드 모델 요청·worker 손실·전체 복구·장치 반환을 확인한다. invocation audience/gateway·withdrawal/drain·독립 deadline·운영 OIDC/HA는 별도 미완료다. 기존 CPU 설치 승인은 유지하고 임의 cache 삭제는 하지 않는다.
