# v0.43 — 노드 런타임 관측·원본 보존·오프라인 검증

후속 v0.44: [장치 관측 계약](device-observer-contract.md)에서 실제 PodResources RPC·NVIDIA 교차 대조를 추가했다. 아래 v0.43의 RPC 미실행 기록은 당시 이력이다. 실제 allocation 경계·fencing은 계속 미완료다.

2026-09-18 / R-04c2b2b1. [v0.42 중앙 사용 보고·정산](serving-metering-contract.md)에 연결할 실제 관측 경로의 첫 구현이다. **이번 관측은 컨테이너 런타임 증거이며 GPU 할당·반환 증거가 아니다.** 실제 두 노드의 기존 컨테이너를 조회했고, 재시작과 여러 컨테이너가 있는 경우 `Unknown`으로 보존했다. node allocation journal, 독립 fencing, 생산용 관측자 배포·권한 수용, 공개 serving 활성화는 아직 완료하지 않았다.

## 구현과 모듈 경계

| 모듈 | 책임 | 외부 효과 |
|---|---|---|
| evidence/node_observation | 엄격한 scope·원본 투영·시각·결론 재계산·서명·hash chain 검증 | 없음; server/DB/Kubernetes 의존 없음 |
| agent/node_runtime | 고정 CRI 읽기 명령, Kubernetes 신원, 로컬 boot ID, 조회 전후 대조 | GET·SelfSubjectReview와 로컬 `crictl version/ps/inspect`만 사용 |
| agent/node_journal | 단일 writer, 원본과 서명 기록의 원자 저장, 재시작 검증, 내보내기 | 별도 owner-only SQLite·export 파일 |
| agent/node_observer | Python CLI의 keygen/init/collect/export/verify | 명시한 파일·설정만 사용, 중앙 API 업로드 없음 |
| validate_node_observer_live | 기존 device-plugin의 읽기 전용 `/host`를 이용한 진단 | 기존 Pod에서 읽기 명령 실행; 새 Pod/권한/설치/GPU 작업 없음 |

서버 API·OpenAPI·schema031·가격·Credit·quota·기존 worker를 변경하지 않았다. Kubernetes HTTPS transport의 설정 타입만 공통 protocol로 표현했다. 새 `gpu-platform-node-observer` entry point는 agent wheel에 포함된다. 별도 RPC나 웹 UI는 필요 없다.

## 관측 계약과 신뢰 경계

binding은 source/group/context hash, cluster/namespace/node UID와 이름, boot ID, Pod UID/이름, container 이름/전체 containerd ID를 고정한다. group/context는 운영 제어기가 검증해 전달해야 하며 이 CLI가 실행 권한을 발급하지 않는다. 실제 진단의 group/context는 **기존 device-plugin 관측을 위한 합성 scope**다. 실제 serving GroupAttempt로 등록하거나 회계에 반영하지 않았다.

Kubernetes의 현재 SelfSubjectReview 사용자 이름을 명시한 관측자와 대조한다. cluster·namespace·node가 삭제 중이면 거절하고, node Ready·boot ID·runtime 및 대상 Pod UID/node/container/restart count를 조회 전후 확인한다. Pod404는 `PodAbsent/Unknown`이다. 관측자 이름 확인은 최소 권한 검증의 대체가 아니다. 전용 SA의 실제 RBAC 수용·node socket 접근 격리·키 배포는 후속 작업이다. 진단 실행기는 운영자 연결로 조회했으며 전용 production 관측자 검증으로 계산하지 않는다.

로컬 runtime endpoint는 명시한 절대 Unix socket만 허용한다. shell 없이 `crictl`의 Version, Pod UID로 필터한 전체 상태 ListContainers, 각 전체 container ID의 ContainerStatus를 읽는다. 최대 16개를 검사하고 inspect는 `--quiet`로 상세 runtime info 요청을 끈다. adapter가 보존하는 필드는 ID/sandbox ID, container 이름/attempt, 네 개의 신원 label, 상태와 CRI 시각뿐이다. command/env/message/annotation/token/private key는 journal에 넣지 않는다. 이는 **수집에 사용한 필드의 원본 투영**이지 CRI 응답 전체를 보관한 것이라는 주장이 아니다.

CRI 소켓 자체가 읽기 전용 권한을 제공하는 것은 아니다. 이번 클라이언트는 읽기 명령만 사용하며, 운영 배포에서는 신뢰한 host observer와 별도 권한 경계를 검토해야 한다. 기존 device-plugin을 통한 진단 경로를 상시 운영 경로로 재사용하지 않는다.

시간은 CRI 원문 RFC3339의 최대 9자리 소수부를 정수 nanosecond로 보존한다. float나 microsecond 절삭을 거치지 않는다. 생성/시작/종료 순서, 관측 이후의 미래 시각, 상태별 미설정 시각을 검사한다. CRI container start/finish는 GPU device allocation/reclamation 시각과 같다고 가정하지 않는다. PodResources API의 현재 device 목록도 할당 경계 시각이나 미래 재실행 금지를 자체적으로 제공하지 않는다. [CRI ContainerStatus 정의](https://raw.githubusercontent.com/kubernetes/cri-api/v0.34.1/pkg/apis/runtime/v1/api.proto), [crictl 1.35의 시각 출력 구현](https://raw.githubusercontent.com/kubernetes-sigs/cri-tools/v1.35.0/cmd/crictl/container.go), [PodResources API 정의](https://raw.githubusercontent.com/kubernetes/kubelet/v0.34.1/pkg/apis/podresources/v1/api.proto)를 근거로 관측과 회계를 분리한다.

## 상태·데이터·복구

각 record는 아래 body, 별도 Ed25519 signature, retained raw를 함께 저장한다. 서명 domain은 `gpu-platform:node-runtime-observation:v1` 뒤 NUL이다. v0.42의 usage/release 또는 batch recovery domain으로 재사용할 수 없다.

| body 필드 | 규칙 |
|---|---|
| schema_version/kind | 1 / node-runtime-observation |
| scope/epoch | 고정 binding과 journal마다 한 번 생성하는 UUID |
| sequence/previous_hash | 1부터 연속, 첫 hash는 64개의 0, 이후 직전 body+signature digest |
| observed_start_ns/end_ns | 양의 int64, UTC, 앞선 기록 이후; 실패 없는 조회는 최대 30초 |
| raw_sha256 | retained projection 전체의 canonical JSON hash |
| result | 원본으로 재계산 가능한 상태·사유·컨테이너별 CRI 시각 |
| accounting_eligible/release_verified | **항상 false** |

`Observed`는 현재 계약의 단일 container/attempt 0, 고정 UID/boot/runtime, 전후 신원이 맞았다는 뜻이다. 실행 준비·GPU 할당·서비스 readiness를 뜻하지 않는다. 재시작, 추가/init/과거 container, scope 변경, Pod 부재, container Unknown은 원본을 남기면서 `Unknown`으로 판정한다. 이번 버전은 다세대 자동 정산을 하지 않는다. 기존 container 종료 시각을 인접 세대로 이어 붙이지 않는다.

조회 실패·잘못된 응답·30초 초과는 `SourceUnavailable/SourceInvalid/ObservationTooSlow`와 비어 있는 원본의 실패 record로 남긴다. 예외 원문이나 비밀이 섞인 잘못된 payload는 보관하지 않는다. 벽시계 역행, journal 용량 초과, DB 쓰기 실패에서는 성공 record를 만들지 않는다. 조회 실패 기록 뒤 다음 정상 관측은 새 sequence로 복구할 수 있으나, 그 사이 구간을 확정하거나 청구하지 않는다.

저장소는 owner-only directory, flock 단일 writer, SQLite FULL sync와 트랜잭션으로 원본/서명을 함께 commit한다. UPDATE/DELETE trigger가 이력을 보호한다. 초기화는 새 디렉터리에서만 허용하고 기존/누락/손상 journal을 자동 재생성하지 않는다. 재시작 시 binding/key와 전체 기록의 순서·서명·원본·결론을 재검증한다. 최대 10,000 record / 64 MiB이고, 가득 차면 이력을 삭제하지 않고 수집 기록을 거절한다. 현재 전체 재검증 비용은 O(n)이며 장기 보존·회전·중앙 ACK 프로토콜은 후속이다.

내보내기는 fsync한 임시 파일을 새 이름에 원자적으로 게시한다. 기존 export나 symlink를 덮어쓰지 않는다. journal commit 뒤 export가 실패하면 원래 기록에서 export를 재시도한다. private key는 journal/export에 저장하지 않으며 CLI가 읽는 key/config/binding/bundle은 owner-only 일반 파일이어야 한다.

오프라인 검증에는 **외부에서 신뢰한 public key·binding·expected head**를 전달한다. bundle이 제시한 키를 자동 신뢰하지 않는다. 중간 누락·재정렬·중복·변조와 기대 head까지의 꼬리 누락을 거절한다. 공격자가 journal과 로컬 head를 함께 되돌리는 경우는 로컬 서명 체인만으로 탐지할 수 없다. 따라서 head를 독립 보관해야 하며, 중앙 수신 ACK/checkpoint·현재 freshness·source 철회 정책을 연결하기 전에는 이 파일을 운영 실행 권한으로 사용하지 않는다. 현재 검증은 파일의 출처·무결성이며 현재 시각의 물리 상태 보증이 아니다.

## CLI 운영 흐름

설치한 agent wheel의 `gpu-platform-node-observer` 또는 `python -m gpu_platform_agent.node_observer`를 사용한다.

```sh
gpu-platform-node-observer keygen --key-file observer.key
gpu-platform-node-observer init --directory node-journal --binding binding.json --key-file observer.key
gpu-platform-node-observer collect --directory node-journal --binding binding.json --key-file observer.key --config tls.json --crictl /absolute/path/crictl --endpoint unix:///absolute/runtime.sock
gpu-platform-node-observer export --directory node-journal --binding binding.json --key-file observer.key --output observation-bundle.json
gpu-platform-node-observer verify --bundle observation-bundle.json --binding binding.json --trusted-public-key PUBLIC_KEY --expected-head INDEPENDENTLY_RETAINED_HEAD
```

`tls.json`: server, ca_file, ca_sha256, token_file, observer_username. server는 HTTPS, username은 명시한 ServiceAccount다. ambient kubeconfig나 proxy/redirect를 사용하지 않는다. `binding.json`의 정확한 필드는 [순수 계약](../../packages/evidence/src/gpu_platform_evidence/node_observation.py)의 SCOPE에 정의한다. transport 설정/credential과 공개 binding을 분리한다. 서버에 제출할 usage/release artifact를 이 CLI에서 생성하지 않는다.

## 실제 확인과 요구 추적

2026-09-18 지정 두 노드는 Ready, kubelet `v1.35.5+rke2r2`, containerd `2.2.3-k3s1`이었다. 기존 host mount에서 boot ID와 RKE2 CRI socket, kubelet PodResources socket의 존재를 읽었다. PodResources RPC는 아직 호출하지 않았다. 기존 crictl로 양쪽 노드의 실제 Version/List/Status를 조회하고 각각 두 관측을 저장·export·재개방·독립 head 검증했다. 대상 device-plugin은 restart count 1, 현재 1개와 과거 종료 2개 container가 관측되어 양쪽 모두 `Unknown`이다. 관측 실패를 숨겨 `Observed`로 바꾸지 않았다. 진단 exit 2는 이 계약의 단일 세대 수용이 거절됐다는 뜻이다.

| 요구/검토 | 이번 구현·검증 | 미완료 |
|---|---|---|
| FR-02/03/05/26, NFR-01/03 | explicit TLS/신원·UID·key/binding, 별도 signature domain, 비밀 필드 비보존 | production SA/RBAC·host socket 경계·키 철회/회전 |
| FR-07/14/15/16, UR-02 | 실제 CRI 시각 보존, 재시작/누락 Unknown, 회계·반환 증거로 오용 차단 | 실제 GPU allocation journal·usage 서명 생성·Credit 중앙 실측 |
| FR-49/50/87 | 두 아키텍처 노드 읽기 검증, API 없는 Python CLI, 모듈/서명 계약 분리 | actual serving rank·provider/runtime authority·모델/endpoint |
| 장애·증거 보존 | 원자 journal·재시작·변조/누락/head 검증·조회 실패/용량/DB rollback | 독립 중앙 head/ACK·다세대/키 회전·실제 물리 fence |

테스트는 [노드 관측기 테스트](../../tests/test_node_observer.py), 실제 진단은 [실행기](../../scripts/validate_node_observer_live.py), 최종 수치는 [검증 기록](../evidence/node-observer-2026-09-18.json)을 따른다. 기존 schema001~031·보존 DB·과거 Unknown과 Credit 이력을 유지한다.

## 다음 구현 티켓과 수용 기준

1. **R-04c2b2b2 — device 할당 journal**: PodResources/device-plugin/runtime 관측의 교차 UID/device ID 매핑, 원본 보존, 할당 경계의 정의와 timestamp 출처를 정한다. snapshot만으로 과거 시작·종료를 추정하지 않는다. 노드 재부팅·Pod/container 교체·수집 단절·미지 GPU 프로세스에서 Unknown이 유지되어야 한다.
2. **R-04c2b2b3 — 독립 fencing과 중앙 수신**: 실제 재실행을 막는 provider/deadline 권한과 독립 witness를 구현한다. 원시 journal·독립 head·scope/epoch·철회/freshness를 서버가 대조한 뒤만 v0.42 usage/release 생성 경로를 허용한다. API404/CRI Exit/빈 목록만으로 hold를 반환하는 경로는 거절한다.
3. **R-04b-GPU / R-04c3**: 공간 준비 후 실제 2노드 고정 모델 요청·worker 손실·전체 복구·GPU 반환을 실측한다. runtime admission, invocation audience/gateway, withdrawal/drain, 독립 deadline 수용 뒤 공개 serving gate를 연다. 노드 관측기의 파일 검증 통과만으로 활성화하지 않는다.
