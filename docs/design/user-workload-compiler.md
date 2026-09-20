# UW-02a — 사용자 작업 컴파일러·실행 바인딩

v0.71 후속: [서버 정책·불변 제출·예산 사전 점검](user-workload-submissions.md)을 연결했다. 이 문서의 compiler는 여전히 오프라인이고 일반 Job dispatch/원자 예약/UID journal·정산은 UW-02b/03b에 남는다.

2026-09-20 / v0.70. [UW-01 명세](user-workload-contract.md)를 실제 Kubernetes 객체 형태로 변환하는 **오프라인 구현**이다. 코드: [바인딩 계약](../../packages/contracts/src/gpu_platform_contracts/workload_bindings.py), [컴파일러](../../packages/agent/src/gpu_platform_agent/user_workloads.py), [참조 대조](../../packages/agent/src/gpu_platform_agent/workload_dependencies.py), [운영자 CLI](../../packages/agent/src/gpu_platform_agent/workload_compile.py). [시험](../../tests/test_workload_compiler.py)과 [검증 기록](../evidence/workload-compiler-2026-09-20.json)을 함께 읽는다.

## 완료 범위와 상태

`DraftValidatedNotAdmitted → CompiledSuspendedNotAdmitted`까지 구현했다. 성공하더라도 `execution_enabled=false`, `reservation_created=false`, `dependencies_verified=false`다. 선택한 참조 자료의 대조 성공은 별도 `DependencySnapshotMatched/live_verified=false/admitted=false`로 표시한다. SHA256은 내용 식별자이며 서명·인가가 아니다. API 호출, 이미지 다운로드, GPU 실행, 원장 변경은 없다.

| 계층 | 이번 책임 | 이후 책임 |
|---|---|---|
| contracts | strict/frozen WorkloadBinding, 이름/UID·rank·기한·참조 계약 | 인증된 서버가 현재 프로젝트·정책·참조를 해석하여 발급 |
| agent compiler | WorkloadSpec/정책/바인딩 대조, 결정적 중지 Job·PodGroup·Service·NetworkPolicy | 현재 revision/정책에 대한 원자 admission 및 활성화 |
| dependency checker | 제공된 Kubernetes 객체 목록의 UID/상태/참조 대조 | 인증된 live reader, 최신성·권한·변경 감시·dispatch 전후 검사 |
| operator CLI | 로컬 JSON 입력, 안전한 오류 코드, 원문 포함 결과를 새 0600 파일로 저장 | 일반 사용자 API 제출/client/CLI·취소/회계 연결 |

client/일반 gpuctl은 agent를 의존하지 않는다. agent가 공용 contracts에 의존하도록 workspace lock만 추가했다. 기존 server API·DB migration·시험용 실행 adapter는 변경하지 않았다. UW-02 전체의 재조정/중복 생성 방지까지 완료한 것은 아니다.

## 입력 및 참조 규칙

WorkloadBinding은 revision/policy SHA256, attempt UUID, cluster UID, 전용 namespace(name/UID)·scope UUID, ServiceAccount(name/UID), 정렬된 연속 node ranks(name/UID/architecture), 선택 Queue, node별 storage UUID→PVC/PV 이름·UID·access mode, Secret UUID→name/UID/resourceVersion을 담는다. namespace·SA·Secret·PVC의 namespace는 바인딩의 전용 namespace다. node 이름/UID 중복과 참조 중복을 거절한다.

이 버전의 Kubernetes 이름은 DNS label 63자 부분집합이다. dotted node/PV 이름 등은 아직 거절한다. default/kube-* namespace도 받지 않는다. cluster UID는 kube-system namespace UID를 대조하는 관례이며 endpoint/CA/인증된 클러스터 신원을 증명하지 않는다.

모든 요청 node×storage 조합과 고유 Secret ID가 정확히 결합되어야 한다. 같은 PVC 이름에 다른 UID/PV/access mode, 같은 Secret 이름에 다른 UID/version을 붙일 수 없다. 여러 node가 같은 claim을 쓰면 쓰기에는 RWX, 읽기에는 ROM 또는 RWX를 요구한다. node별 별도 RWO claim도 가능하다. 같은 storage UUID라고 node별 데이터 내용이 같음을 보장하지 않으며 이미지/데이터 내용 검증과 CSI topology는 후속이다.

`issued_at <= compile_time < expires_at <= policy.expires_at` 및 `issued_at < expires_at <= deadline`을 검사한다. deadline-issued_at은 요청의 max_allocated_seconds 이하여야 한다. compile_time에서 deadline까지 남은 정수 초를 Job activeDeadlineSeconds로 넣는다. **이 값은 컴파일 시점의 제한 계획이며 절대 시각의 실행 차단 장치가 아니다.** suspended Job은 활성화 시점에 Job 타이머가 시작되므로 UW-03은 활성화 직전 남은 시간을 재계산하고 별도 deadline 감시를 연결해야 한다. 정지/재개로 시간이나 예약을 연장할 수 없도록 원래 admission deadline을 보존해야 한다. [Kubernetes Job 수명 규칙](https://kubernetes.io/docs/concepts/workloads/controllers/job/)에 따른다.

## 생성 객체와 어댑터

| 경로 | 생성 결과 | 지원 제한 |
|---|---|---|
| container-v1 | NetworkPolicy 1개, 단일 suspended Job | batch/training, 임의 executable·argv |
| torchrun-v1 | NetworkPolicy, Volcano PodGroup, rank0 headless Service, node당 suspended Job | CPU/GPU 학습, 고정 node/process 수, Python script argv |
| lws-v1 | 명확한 CompilerCapabilityUnavailable 오류 | 일반 사용자 serving compiler 후속; 기존 고정 시험 경로와 별개 |
| reporting/checkpoint sdk-v1 | ReportCheckpointBindingUnavailable 오류 | 일반 작업 SDK endpoint·신원·checkpoint collector 바인딩 후속 |

Job/Service 등의 이름은 attempt UUID와 rank로 결정한다. 같은 입력과 compile_time이면 같은 canonical bytes이며 `validate_compiled`는 현재 만료 여부와 전체 재컴파일 결과를 비교한다. body 속성은 매번 복사되어 호출자의 변경으로 원본 bytes가 바뀌지 않는다. 객체별 spec hash도 기록한다. **동일 이름은 중복 실행 방지의 충분조건이 아니다.** 생성 intent·실제 UID journal·GET 대조와 create 응답 불명 시 재전송 금지는 아직 일반 작업에 연결되지 않았다.

torchrun은 노드별 rank, nnodes, nproc-per-node, static rendezvous endpoint·attempt별 ID, max-restarts=0을 설정한다. 사용자 argv는 `--` 뒤의 Python script와 인자다. module/no-python/elastic membership 모드는 이번 계약에 없다. 선언한 환경/Secret 환경 이름 중 PET_*와 PYTHON_EXEC는 launcher 모드를 바꿀 수 있어 torchrun compiler에서 거절한다. container-v1의 사용자 executable에는 이 추가 제한을 적용하지 않는다. local/global rank 환경은 이미지의 torchrun이 생성한다. [PyTorch v2.10.0 launcher](https://raw.githubusercontent.com/pytorch/pytorch/v2.10.0/torch/distributed/run.py)를 기준으로 구성했으며 실제 torchrun 실행/이미지 호환성 수용은 별도다. 이미지 자체의 launcher와 환경 기본값은 아직 검사하지 않는다.

PodGroup minMember는 node 컨테이너 수, minResources는 node당 CPU/RAM/GPU의 전체 합이다. process 수로 다시 곱하지 않는다. queue와 group annotation을 각 Pod에 연결한다. `schedulerName=volcano`와 metadata.name 필드에 대한 nodeAffinity로 배치를 제한하고 nodeName 직접 지정은 하지 않는다. container 경로는 default-scheduler다. [Volcano PodGroup 계약](https://volcano.sh/docs/concepts/podgroup/)에 따른다. gang scheduling은 rank 실패 시 다른 rank의 자동 종료·회계 반환까지 제공하는 기능으로 취급하지 않는다.

모든 Job은 suspend=true, completions/parallelism=1, backoffLimit=0, podReplacementPolicy=Failed, restartPolicy=Never다. 자동 retry는 하지 않는다. Pod에는 terminal-evidence finalizer가 있으므로 후속 관리자가 증거를 수집하고 해제해야 한다. **일반 실행/정리 관리자가 미연결인 현재 파일을 직접 apply하는 운영 절차는 제공하지 않는다.**

## 명령·격리·네트워크

사용자 코드를 중앙에서 import/실행하거나 shell 문자열로 합치지 않는다. Kubernetes command/args 및 literal env가 `$()`를 확장하므로 `$`를 `$$`로 인코딩한다. SecretKeyRef 값에는 별도 문자열 확장을 적용하지 않는다. [Kubernetes v1.34 expansion 구현](https://raw.githubusercontent.com/kubernetes/kubernetes/v1.34.0/third_party/forked/golang/expansion/expand.go)을 근거로 하며 시험은 독립 expansion 모형과 실제 로컬 Python 프로세스로 원문 인자/환경이 유지되는지 검증한다. 실제 kubelet 실행 수용은 아니다.

컨테이너는 node당 request=limit, digest image/명시 architecture, non-root UID/GID, seccomp RuntimeDefault, capability ALL drop, read-only root filesystem, privileged/allowPrivilegeEscalation=false를 갖는다. host network/PID/IPC, service links, SA token mount를 비활성화한다. `/tmp`는 RAM의 1/8과 128MiB 중 작은 한도의 Memory emptyDir이며 사용자 mount로 겹칠 수 없다. 파일 쓰기는 선언한 writable PVC와 /tmp에서만 가능하다. user/group 기본값65532에 대한 볼륨 권한, 이미지 working directory 존재, rootfs 호환성은 실제 수용 대상이다.

네트워크 계약 `attempt-peers-dns-v1`은 같은 namespace의 같은 attempt label Pod 사이 통신과 지정 DNS IP의 TCP/UDP53만 허용하는 정책을 생성한다. 외부 모델 다운로드/외부 API는 이 계약에 포함하지 않는다. network_profile 이름 자체로 이 경계를 증명하지 않으며 live resolver가 실제 정책과 연결해야 한다. [NetworkPolicy는 합산 방식이고 CNI 구현이 필요](https://kubernetes.io/docs/concepts/services-networking/network-policies/)하므로 다른 allow 정책, label 변경 권한, NodeLocal DNS/NAT, host/node 경로까지 실제 격리 수용에서 확인해야 한다.

## 참조 자료 대조의 의미

checker는 Secret 값을 출력/저장하지 않는다. 자료 목록은 로컬 JSON 파일/메모리 입력이며 Kubernetes에 접속하지 않는다.

- namespace UID/Active/scope annotation, SA UID·token automount false·ambient imagePullSecrets 없음.
- node UID/OS/architecture, Ready=true, Disk/Memory/PIDPressure=false, unschedulable=false 및 taint 없음.
- Volcano Queue UID/Open.
- PVC/PV UID와 Bound 상태, volumeName·Filesystem mode/access mode, PV claimRef namespace/name/UID.
- immutable Secret UID/resourceVersion과 요청한 key 존재.

이 결과는 **현재 권한·최신성·잔여 자원·GPU 건강·스토리지 실제 접근 성공의 증명이 아니다.** Secret/PVC/SA/node는 Kubernetes PodSpec에서 UID로 원자 pin할 수 없는 참조가 있으므로 snapshot 후 교체 경합이 남는다. UW-02b/03은 인증된 read 전후 UID 검사·runtime 실제 binding 확인·권한 제한·회수 감시를 연결하고 불명확하면 실행을 막거나 Unknown을 유지해야 한다. Secret 교체/노드 재설치 때 같은 이름을 새 UID로 자동 승격하지 않는다. private-registry imagePullSecret, OCI index child/architecture·서명 검증, storage topology, live RBAC/CNI 검증은 남는다.

## CLI와 입력/출력

```bash
gpu-platform-workload-compile binding-schema
gpu-platform-workload-compile compile --spec spec.json --policy policy.json --binding binding.json --dependencies dependencies.json --output compiled.json
python examples/user-workloads/compile_batch.py --output /tmp/my-offline-compiled.json
```

`--dependencies`는 선택한 객체의 JSON 배열이며 생략 가능하다. spec/policy 각256KiB, binding16MiB, dependency32MiB, regular file만 받는다. duplicate JSON key, nonfinite 값, FIFO, schema/권한/기한 불일치를 거절한다. 컴파일 전 fanout byte budget과 결과16MiB 상한이 있다. 새 출력만 0600으로 생성하고 fsync한다. 기존 파일/symlink를 덮어쓰지 않는다. 파일 내용에는 사용자 argv/공개 환경 값과 참조 ID가 있으므로 비공개 자료로 취급한다. stdout은 상태/hash/객체 kind/name과 고정 오류 코드만 표시한다. 강제 종료로 남은 불완전 파일은 성공 결과가 아니며 전체 재검증해야 한다.

[예제 script](../../examples/user-workloads/compile_batch.py)는 가상 UID·DNS·이미지로 생성한다. 기존 training.json은 sdk-v1 보고를 선언하므로 현재 compiler가 거절한다. 보고 없이 컴파일을 검토하려면 사본에서 reporting=none으로 바꾸고 revision/binding을 다시 생성한다. 지원하지 않는 보고를 몰래 끄지 않는다.

## 장애·회계 및 다음 구현 수용 기준

이번 구현은 실패 시 Job 생성·Credit 예약·quota 사용량 변경이 없다. 기존 Unknown, 원장과 고정 시험 경로를 보존한다. local snapshot 성공이나 사용자 편집 policy로 admission을 허용하지 않는다.

| 다음 묶음 | 수용 기준 |
|---|---|
| UW-02b/03 참조·dispatch | 인증된 현재 revision/policy/ref 해석 → 계층 quota/Credit 원자 예약 → 동일 attempt intent 및 실제 UID journal → 중지 객체 대조 → 활성화 직전 기한 재계산. create/patch 응답 유실 시 GET/UID/hash로 확인하며 새 rank/예약 중복 생성 금지 |
| 일반 Job 수명/취소 | node 재설치/UID 변경, Queue/Secret/PVC 회수, rank 실패/취소/기한 초과 시 전체 rank 종료를 조정. terminal 증거 전에는 Unknown/예약 유지; UID 조건부 정리·finalizer 해제·정확히 한 번 반환/정산 |
| UW-03 API/client/CLI | immutable revision 저장, 현재 actor/project/참조 권한 검사, 멱등/동시 제출, Credit 내부 예산 및 상한. SDK 없는 ETA unknown, 보고/checkpoint 요청 미지원은 명확하게 거절 |
| UW-04 실제 수용 | 서로 다른 사용자 프로그램 CPU 실행 후 건강/새 UID·Volcano controller·GPU/runtime/CNI/storage 확인, 실제 2node 사용자 학습. LWS 일반 serving와 관리형 추론 검증은 별도 |

검증 원칙: 이번226개 로컬 회귀 통과와 향후 실제 Kubernetes/GPU 수용을 구분한다. workstation1의 마지막 원격 근거는 [v0.62 인계](workstation1-rebuild-handoff.md)이며 이 세션에서 재접속하지 않았다.
