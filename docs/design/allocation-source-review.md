# v0.47 — 실제 할당 source·런타임 관측·독립 반환 설계 검토

2026-09-18 / R-04c2b2b3-source-review. 기반 `bd288dc`. [v0.46 합성 journal](boundary-journal-contract.md), [상위 계약](allocation-boundary-contract.md), [실측·원본 hash](../evidence/allocation-source-review-2026-09-18.json), [설치 영향 검토](allocation-source-install-review.md), [다음 구현 계약](allocation-lifecycle-v2-design.md)을 연결한다.

## 결정

현재 클러스터에 바로 연결하여 allocation/반환/정산을 모두 보장할 source는 확인되지 않았다. **NRI는 다음 런타임 관측 후보로 채택하되 allocation authority나 독립 fence로 승격하지 않는다.** 기존 nvidia.com/gpu·Volcano/LWS 경로는 유지한다. DRA는 별도 backend 후보이며 이번에 GPU Operator/기존 device-plugin을 교체하지 않는다. kubelet fork와 CRI proxy는 현재 기본 경로로 채택하지 않는다.

다음 구현은 설치보다 먼저 Python에서 allocation과 container generation을 분리한 모델 및 콜백 재전송/권한 행렬을 구현하는 것이다. v0.46 wire·v0.42 정산을 소급 변경하지 않는다. 실제 source가 없는 과거 Unknown의 시작/종료 시간을 만들어내지 않는다. 이 결정은 실제 GPU 모델 수용 완료나 기존 청구 기준 변경이 아니다.

## 현재 환경 — 개발 호스트와 실행 노드 분리

개발 호스트는 `san-Precision-5820-Tower`, x86_64/Python3.12.10이다. 조사 스크립트·원본 다운로드·문서 검증은 이 호스트에서 실행했다. kubeconfig 내용은 저장소에 넣지 않았고 연결은 지정 `local` context 및 kube-system UID `6ed4093c-ef08-4bab-947c-d60283ac91d1`로 대조했다.

| 항목 | workstation1 | spark-6bd6 |
|---|---|---|
| API 조회 시각 | 2026-09-18 13:22:45 UTC | 같은 조회 묶음 |
| UID | cc37d04e-4cc6-4613-b278-7b1f5ee6bea2 | 3b7cf6ae-2634-45f6-9296-55f72f24035e |
| Ready / CPU arch | True / amd64 | True / arm64 |
| kubelet / containerd | v1.35.5+rke2r2 / 2.2.3-k3s1 | 동일 |
| GPU / driver 실조회 | TITAN RTX / 610.43.02 | NVIDIA GB10 / 580.95.05 |
| nvidia.com/gpu capacity/allocatable | 1 / 1 | 1 / 1 |
| NRI runtime plugin 조회(13:26:20 UTC) | io.containerd.nri.v1/nri: ok | 동일 |
| NRI socket 실제 위치 | /run/nri/nri.sock | 동일 |
| config-v3.toml.tmpl / config.toml.tmpl | 두 경로 모두 없음 | 동일 |

기존 device-plugin helper에서 host mount의 socket/config 일부·nvidia-smi·containerd plugin 목록만 읽었다. 전후 Pod UID/node UID/boot를 검사했다. `/host/var/run/nri/nri.sock`은 없고 `/host/run/nri/nri.sock`은 있었다. 관습적 `/var/run` 경로를 그대로 가정하지 않는다. NRI socket에 접속하거나 plugin을 등록하지 않았다. runtime plugin의 `ok`는 외부 plugin 목록이나 callback 정상 작동을 증명하지 않는다.

GPU Operator 관련 이미지 v26.3.2, device-plugin v0.19.2, toolkit v1.19.1을 확인했다. ClusterPolicy는 devicePlugin.enabled=true, cdi.enabled=true, cdi.default=false, cdi.nriPluginEnabled=false다. **NVIDIA의 NRI plugin 비활성과 containerd NRI subsystem 활성은 다른 설정이다.** 노드 라벨은 sharing=none/MIG-capable=false를 표시한다. display_active 조회는 Disabled였으나 모든 graphics/host process 부재를 검증한 것은 아니다. ClusterPolicy의 driver 기본값과 실제 설치 driver를 혼동하지 않는다.

resource.k8s.io/v1 API는 있지만 ResourceClaim0, DeviceClass0, ResourceSlice0이다. 따라서 DRA GPU 할당이 설치·수용됐다고 판단할 수 없다. DRAExtendedResource의 실제 feature gate·TITAN/GB10에서의 DRA 기능별 호환성·runtime default validator 설정·등록된 외부 NRI plugin 목록은 미확인이다. 전체 노드 Pod의 유지보수 영향/소유자 목록도 아직 확정하지 않았다.

13:26:50 UTC 재실행한 기존 preflight는 StoragePreparationRequired였다. workstation1 가용38,375,624,704bytes < 기준42,324,851,836bytes, spark 가용3,666,300,784,640bytes ≥ 기준42,694,130,584bytes다. image 실제 확장량은 미측정이다. GPU 모델 시험·image pull·노드 변경·Credit 정산은 수행하지 않았다.

## 출처별 판단

| 후보 | 확인 가능한 사실 | 부족한 조건 | 선택 |
|---|---|---|---|
| PodResources / kubelet checkpoint / CRI polling | 현재 장치·Pod·container 관련 상태 | 원본 allocation 시작/끝·단절 중 전이·재실행 차단 | 기존 진단 유지 |
| device-plugin Allocate proxy | device ID와 Allocate 요청/응답 | 요청에 Pod UID 없음, 대칭 release RPC 없음, container ID 미생성 구간 | 단독 authority 기각 |
| NRI0.11 / containerd2.2.3-k3s1 | Pod UID·container ID와 lifecycle callback, reconnect Synchronize | kubelet 장치 예약 시각 아님, 단절 중 event 재생/강제 deadline·physical release 보장 없음 | Python 관측 후보, 실행권한 false |
| NVIDIA DRA0.4.1 / K8s DRA v1 | Claim UID, prepare/unprepare 대칭, checkpoint·CDI 상태 | Claim↔Pod 복수 참조, full-GPU unprepare≠kill/fence, 추가 durable boundary 필요 | 장기 backend 후보, 현재 교체 안 함 |
| kubelet device manager instrumentation | UID/device 예약 코드에 가까운 기록 지점 | RKE2 custom build·fork 유지, crash 원자성, 별도 runtime fence | 현재 기본 경로 미채택 |
| CRI proxy / 별도 runtime handler | 컨테이너 생성/시작/정지 제어 가능성 | 이미 선행한 kubelet GPU 예약 통제 아님, 우회 방지·노드 전체 CRI 영향 | 초기 경로 미채택 |
| eBPF/audit/DCGM/GPU process census | 진단·사용률·프로세스 참고 | drop/기동 전 상태/이미 열린 FD·GPU 접근권 회수 입증 | 보조 진단만 |

### kubelet/device-plugin 경계

버전 고정 [device-plugin API](https://github.com/kubernetes/kubernetes/blob/v1.35.5/staging/src/k8s.io/kubelet/pkg/apis/deviceplugin/v1beta1/api.proto)는 ContainerAllocateRequest의 장치 ID와 응답 artifact를 정의하지만 Pod UID/release RPC를 제공하지 않는다. NVIDIA [plugin v0.19.2](https://github.com/NVIDIA/k8s-device-plugin/blob/v0.19.2/internal/plugin/server.go)의 Allocate도 이 계약 위에 있다.

[device manager](https://github.com/kubernetes/kubernetes/blob/v1.35.5/pkg/kubelet/cm/devicemanager/manager.go)의 allocateContainerResources는 장치 선택→plugin RPC→podDevices.insert→checkpoint 순서이며 일부 실패 중 임시 할당 상태가 생길 수 있다. UpdateAllocatedDevices는 activePods/sourcesReady를 기준으로 UID 매핑을 지우고 allocatedDevices를 다시 계산한다. 이 함수 자체에는 종료 시각 journal/독립 runtime fence가 없다. 기존 checkpoint의 timestamp 없는 상태를 allocation event로 바꾸지 않는다.

[컨테이너 생성 코드](https://github.com/kubernetes/kubernetes/blob/v1.35.5/pkg/kubelet/kuberuntime/kuberuntime_container.go)는 config 생성·PreCreate 뒤 CreateContainer에서 ID를 받는다. 따라서 container ID를 모든 allocation intent의 선행 필수값으로 고정한 v0.46 합성 모델을 그대로 live adapter에 연결하면 실제 할당 순서를 표현하지 못한다. 구체 수정은 [v2 모델](allocation-lifecycle-v2-design.md)에 명시했다.

### NRI의 가능성과 한계

[K3s containerd go.mod](https://github.com/k3s-io/containerd/blob/v2.2.3-k3s1/go.mod)의 NRI 의존성은0.11.0이다. [고정 proto](https://github.com/containerd/nri/blob/v0.11.0/pkg/api/api.proto)는 PodSandbox.uid·Container.id·lifecycle timestamps·CDI 필드를 정의한다. 필드 정의만으로 현재 runtime이 모든 값을 채운다고 가정하지 않으며 실제 callback wire는 미수집이다. 생성/실행 시각이 채워져도 GPU 할당 시각과 같다고 해석하지 않는다. SDK의 양방향 연결은 [ttrpc/multiplex 처리](https://github.com/containerd/nri/blob/v0.11.0/pkg/stub/stub.go)를 사용하므로 기존 Python gRPC client를 단순 재사용할 수 없다.

[K3s start](https://github.com/k3s-io/containerd/blob/v2.2.3-k3s1/internal/cri/server/container_start.go)는 NRI StartContainer callback 뒤 task.Start를 수행한다. task가 시작된 뒤 PostStart 실패는 로그 처리다. 따라서 START callback은 시작 성공 증거가 아니며 POST_START 응답 유실도 “시작 안 됨”이 아니다. [stop](https://github.com/k3s-io/containerd/blob/v2.2.3-k3s1/internal/cri/server/container_stop.go)은 runtime stop 뒤 NRI Stop을 호출하지만 callback 오류를 기록하고 진행할 수 있다. 이것을 kubelet 장치 반환 시각으로 쓰지 않는다.

[adaptation](https://github.com/containerd/nri/blob/v0.11.0/pkg/adaptation/adaptation.go)은 닫힌 plugin을 목록에서 제거한다. 재등록 시 Synchronize는 현재 상태를 전달하며 누락된 allocation event의 durable replay가 아니다. [default-validator](https://github.com/containerd/nri/blob/v0.11.0/plugins/default-validator/default-validator.go)에는 requiredPlugins 검사가 있으므로 “NRI에는 필수 plugin 검사가 전혀 없다”는 주장도 틀리다. 다만 이는 ContainerAdjustment/Create 검증 경로이고 기존 container의 Start 재시도·이미 실행 중인 프로세스의 deadline·독립 반환을 모두 해결하지 않는다. 실제 enable/required 설정은 미확인이다. 전역 required_plugins를 켜면 비플랫폼/static Pod에도 영향을 줄 수 있다.

같은 K3s 태그와 upstream2.2.3의 start/stop/NRI adapter 세 파일은 SHA256이 같았다. 이것은 조사 파일의 일치이며 실행 중 바이너리 전체의 build attestation은 아니다. node socket 존재/`ctr plugins list` 결과만으로 custom plugin을 설치한 것으로 표시하지 않는다.

### DRA의 가능성과 한계

[K8s DRA v1 proto](https://github.com/kubernetes/kubernetes/blob/v1.35.5/staging/src/k8s.io/kubelet/pkg/apis/dra/v1/api.proto)는 Claim namespace/name/UID 기반 prepare/unprepare다. Pod UID/container ID·내구 operation ID·할당 시각은 요청에 없다. 누락 응답은 재호출될 수 있다. [kubelet DRA manager](https://github.com/kubernetes/kubernetes/blob/v1.35.5/pkg/kubelet/cm/dra/manager.go)는 여러 Pod가 참조하는 Claim을 관리하고 마지막 참조 전에는 unprepare를 미룬다. 초기 플랫폼 profile은 Claim 하나에 rank/Pod 하나·공유 없음으로 제한해야 한다.

[NVIDIA DeviceState0.4.1](https://github.com/kubernetes-sigs/dra-driver-nvidia-gpu/blob/v0.4.1/cmd/gpu-kubelet-plugin/device_state.go)의 일반 full GPU unprepare는 장치별 처리에서 no-op이며, 별도로 claim CDI 파일 삭제·checkpoint 제거를 수행한다. CDI 삭제 오류를 로그로 남기고 checkpoint 제거를 계속하는 경로도 있다. 그러므로 **unprepare 성공이나 Claim 삭제만으로 기존 FD/프로세스 종료·미래 재시작 금지를 주장할 수 없다.** [driver](https://github.com/kubernetes-sigs/dra-driver-nvidia-gpu/blob/v0.4.1/cmd/gpu-kubelet-plugin/driver.go)의 prepare/unprepare lock·멱등 복구는 활용할 후보지만 우리 계약의 원본 시각·독립 fence를 자동 제공하지 않는다.

현재 설치 계열과 가까운 [Operator26.3 안내](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/26.3/dra-intro-install.html)는0.4.1 경로에서 기존 device-plugin 비활성화와 별도 노드/driver-manager 설정을 요구한다. 이 안내의 Operator 예시는26.3.3이며 현재26.3.2와 완전히 일치하는 설치 수용 증거는 아니다. GB200/GB300 MNNVL ComputeDomain 요구를 GB10+TITAN의 일반 다노드 추론에 적용하지 않는다. DRA/ComputeDomain 도입이 Volcano/LWS·Ray/model runtime·TCP/NCCL의 역할을 대체하지 않는다.

## 모듈화·Python·회계 설계 보완

Python application 계층에 정책/권한/quota/Credit·allocation lifecycle·ACK·감사를 둔다. adapter가 이 로직을 복제하지 않도록 `AllocationAuthority`, `RuntimeLifecycleSource`, `LaunchFenceAuthority`, `ReleaseWitness`를 별도 capability로 등록한다. 구체 API/상태는 [다음 계약](allocation-lifecycle-v2-design.md)을 따른다. 세 signature key만 나눈 것을 세 독립적인 권한 주체가 검증한 것으로 취급하지 않는다.

초기 Python NRI 후보는 관측 전용이며 pinned NRI/ttrpc wire 적합성부터 개발 호스트에서 검증한다. SDK를 Python gRPC라고 가정하거나 이번에 Go 제품 코드를 추가하지 않는다. Python transport가 필요한 lifecycle/version/streaming 조건을 충족하지 못하면 관측 adapter 미지원으로 남기고, 별도 native bridge의 운영비/버전 고정/검증 비용을 비교한 뒤 결정한다. GPU Operator/DRA 같은 외부 구성요소가 Go로 작성된 사실과 우리 플랫폼의 Python 선호는 구분한다.

기존 청구는 allocation 시작부터이며 Held 대기는 제외한다. 이번 검토가 새로운 과금 시작점을 정하지 않는다. scheduler reservation, device assignment, CDI prepare, task start를 별도 사실로 기록한 후 선택한 authority의 정확한 `billable_allocation_open/close` 의미를 정책 계약으로 고정해야 한다. 물리 GPU busy 비율/첫 관측으로 시간 사용량을 대체하지 않는다. 실제 반환·독립 deadline·launch 차단이 없는 source는 회계/실행 capability=false다.

## 완료 범위와 다음 순서

실제 환경·고정 버전 원본·후보 비교·설치 영향·모델 불일치와 수용 기준을 작성하여 **source-review 연구 티켓은 완료**한다. 실제 authority 구현·설치 승인 준비·GPU 수용이 완료된 것은 아니다. 설치 이미지/manifest가 없는 단계에서 설치 승인을 요청하지 않는다.

다음 묶음은 R-04c2b2b3-model: Python allocation lifecycle v2·관측/권한 capability 분리·provider 콜백 멱등/세대 복구를 로컬에서 구현/검증한다. 이어 R-04c2b2b3-nri-protocol의 관측 wire 적합성·패키징을 끝내고 [설치 검토의 S1](allocation-source-install-review.md)을 실제 bundle로 만든다. 중앙 수신의 metadata/raw/head/ACK는 이 모델에 맞춰 구현할 수 있으나 실제 정산 발행은 source authority/fence 수용 전 열지 않는다.
