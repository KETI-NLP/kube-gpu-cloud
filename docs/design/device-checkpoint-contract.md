# v0.45 — UID 기반 장치 checkpoint 교차 검증

2026-09-18, 기반 `496345b`. R-04c2b2b2의 **UID-bearing 현재 매핑·checksum 검증**을 구현했다. [v0.44 장치 관측](device-observer-contract.md)에 checkpoint를 추가 대조한다. 실제 할당/반환 이벤트 journal은 아직 없으며 [후속 경계 이벤트 설계](allocation-boundary-contract.md)와 분리한다. 최종 수치는 [검증 JSON](../evidence/device-checkpoint-2026-09-18.json)을 따른다.

## 형식·체크섬과 지원 범위

[upstream Kubernetes v1.35.5 checkpoint](https://github.com/kubernetes/kubernetes/blob/v1.35.5/pkg/kubelet/cm/devicemanager/checkpoint/checkpoint.go)의 Data/Checksum 구조를 고정했다. 데이터는 PodDeviceEntries·RegisteredDevices이고, entry에는 PodUID·ContainerName·ResourceName·NUMA별 DeviceIDs·AllocResp가 있다. 명시적 형식 version, container ID, 할당 시작/반환 timestamp는 없다. `checkpoint_format=kubelet-device-manager-v2-k8s-v1.35.5`는 플랫폼이 지정한 파서 프로필이며 원본에 존재하는 필드가 아니다.

체크섬은 [Go FNV32a](https://github.com/kubernetes/kubernetes/blob/v1.35.5/pkg/kubelet/checkpointmanager/checksum/checksum.go)에 [dump.ForHash](https://github.com/kubernetes/apimachinery/blob/v0.35.5/pkg/util/dump/dump.go) 문자열을 입력한다. Python은 해당 struct에 한정하여 nil/empty, 필드 타입/순서, byte 배열, 정수 NUMA 정렬, 문자열 resource 정렬을 재현한다. 단순 JSON SHA로 대체하지 않는다. checksum은 손상 검사이며 인증·freshness·물리 소유권 증명이 아니다.

[개발용 Go 비교기](../../scripts/checkpoint_oracle/README.md)는 원본 타입·MarshalCheckpoint·VerifyChecksum·dump.ForHash를 수정 없이 호출한다. 32개 합성 벡터는 null/empty, NUMA 2/10 정렬, 다중 NUMA 같은 장치, 모든 byte 값, 다중 entry/resource를 포함한다. Python 단위 시험과 CI의 Go 재생성 비교를 모두 사용한다. Go1.25.0과 의존성은 비교용이며 제품/실행 노드에는 설치하지 않는다. Python runtime 의존성과 uv.lock은 변경하지 않았다.

이번 프로필의 kubelet 허용값은 실제 조회한 `v1.35.5+rke2r2`다. 노드 UID를 대조한 전후 kubeletVersion 읽기를 추가했다. 관측한 실제 파일의 checksum도 upstream Go/Python과 일치한다. 이는 해당 파일 형식의 호환 확인이며 RKE2 실행 바이너리 전체의 소스 동일성·서명/attestation 검증은 아니다. 다른 버전은 프로필 검토와 교차 시험 없이 활성화하지 않는다.

## 모듈과 파일 읽기 경계

- evidence `device_checkpoint.py`: 크기 제한·중복 JSON key·정확한 필드·UUID/형식·base64·NUMA 정수·중복 entry/장치·checksum을 검증하고 UID 매핑만 투영한다. 최대1MiB raw, 2,048entry, resource64, device256/list, AllocResp64KiB/entry다. 허용하지 않는 식별자/미래 필드는 Unknown 경로로 거절한다.
- agent `checkpoint_reader.py`: 명시 절대 경로의 일반 파일만 읽는다. final symlink/FIFO/경로 traversal·읽는 동안 inode/size/mtime/ctime 변경·원자 교체를 거절한다. metadata는 일관성 검사에만 쓰며 과금 timestamp로 사용하지 않는다. 상위 경로와 host mount는 신뢰된 운영 구성이어야 한다.
- agent `device_checkpoint_collector.py`: kubelet version/checkpoint → 기존 device/CRI/GPU 관측 → checkpoint/version 순서로 수집한다. 수용 구간은30초다. 전체 명령 hard deadline은 아니며 I/O별 제한과 기존 Unknown 규칙을 유지한다.
- evidence `checkpoint_observation.py`: checkpoint PodUID/container/device와 v0.44 현재 관측을 대조한다. 기존 runtime/device와 다른 서명 domain이다.
- evidence `sampled_observation.py`: device/checkpoint의 서명 envelope·raw hash·sequence/head·epoch·시각·관측 이력 검증을 공통화했다. 물리 할당/반환 판단은 포함하지 않는다. 기존 runtime과 device wire/signature 계약을 유지한다.

기존 **학습** checkpoint 수집기 `checkpoint_collector.py`는 원본 그대로 유지한다. 구현 중 파일 이름 충돌을 발견하여 새 코드를 `device_checkpoint_collector.py`로 분리했으며 학습 수집기와 이를 재사용하는 복원·보고55개를 별도 프로세스로 재시험했다.

## 데이터·상태·API·CLI

binding은 `{device: v0.44 binding, checkpoint_format, kubelet_version}`다. raw는 `error`, `device`, `checkpoint_before/after`, `kubelet_before/after`다. checkpoint raw JSON bytes를 base64로 보존하며 내부 AllocResp는 opaque로만 취급한다. 전체 record는10MiB, journal은 기존64MiB/10,000record 한도를 따른다.

| 조건 | 상태·이유 |
|---|---|
| 현재 runtime/device 관측과 전후 checksum-valid checkpoint의 UID/container/full GPU UUID가 모두 일치 | UIDAssociationObserved / CheckpointUIDCorrelated |
| 대상 UID/container/device 없음·다른 UID/다른 resource가 같은 GPU를 참조 | Unknown / CheckpointTargetMappingMissingOrChanged·CheckpointDeviceOwnerConflict |
| 장치 미등록·원본 bytes 변경·kubelet version 변경 | Unknown / CheckpointDeviceNotRegistered·CheckpointChangedDuringRead·KubeletVersionChangedOrUnsupported |
| 기존 Pod/runtime/boot 변경·재시작·device 연관 실패 | Unknown, 기존 이유와 DeviceAssociationUnconfirmed |
| 파일 부재/권한/조회 장애·checksum/형식 오류·시간 초과 | SourceUnavailable·SourceInvalid·ObservationTooSlow, 전체 부분 raw 폐기 |
| 잘못된 프로필·시계 역행·서명/원본/head/epoch/순서 변조 | init/append/verify 거절, 기존 기록 보존 |

UIDAssociationObserved는 UID가 포함된 **현재 자료들의 일치**다. 체크포인트가 실제 할당 이벤트인지, 이전 관측 사이에 해제/재할당이 있었는지는 알 수 없다. 같은 UID/container 이름으로 남은 이전 기록도 이벤트 출처를 대체하지 못한다. `accounting_eligible=false`, `release_verified=false`를 고정하며 `DevicesSeen/DevicesSeenAgain/ObservationGap`만 만든다.

서명 kind는 `node-checkpoint-observation`, domain은 `gpu-platform:node-checkpoint-observation:v1\0`다. 외부 trusted key/binding/head를 고정하고 기존 device/runtime·serving usage/release domain으로의 재사용을 거절한다. 서버 schema031/OpenAPI·정산·quota/Credit·공개 serving gate는 변경하지 않는다.

`gpu-platform-node-observer init/collect/export/verify --profile checkpoint`를 추가했다. collect에는 기존 device 옵션 외 `--device-checkpoint`가 필요하다. 기본 runtime 및 device profile은 유지한다.

```bash
.venv/bin/gpu-platform-node-observer collect --profile checkpoint \
  --directory .local/checkpoint-observer --binding .local/checkpoint-binding.json \
  --key-file .local/observer.key --config .local/node-config.json \
  --crictl /absolute/path/to/crictl --endpoint unix:///absolute/path/to/containerd.sock \
  --podresources-socket /var/lib/kubelet/pod-resources/kubelet.sock \
  --nvidia-smi /usr/bin/nvidia-smi \
  --device-checkpoint /var/lib/kubelet/device-plugins/kubelet_internal_checkpoint
```

먼저 실제 실행 노드의 경로/권한·신원을 확인하고 해당 binding으로 init한다. 개발 호스트를 GPU 노드로 간주하지 않는다. 노드 배포는 이번 범위에 포함하지 않았다.

## 권한·민감 정보·회복·실측

AllocResp에는 workload 설정이 들어갈 수 있다. journal/export는 owner-only로 보존하며 사용자 API/CLI 결과에는 원본을 출력하지 않는다. CLI 결과는 상태/원인/device ID이고 full export는 제한된 독립 검토자용이다. 모니터링 경로의 권한은 장치 할당/반환 authority를 부여하지 않는다. 외부 신뢰 key·head 배포, 키 철회/회전, 중앙 ACK/freshness, 운영 SA/RBAC/host socket 격리는 여전히 후속이다.

손상/교체/단절은 Unknown으로 보존하며 재등장을 새 allocation으로 해석하지 않는다. fsync/원자 journal·단일 writer·재시작/head 검증은 기존 구현을 재사용한다. restart/이전 boot/raw 누락을 추측으로 이어 붙이지 않는다. 다세대 runtime 지원은 추가 검토가 필요하다.

두 노드의 기존 device-plugin helper와 operator 연결로 각각 두 관측을 수집·서명 검증했다. checkpoint 각각 entry 하나의 checksum은 유효했고, 기록된 Pod UID는 현재 해당 노드의 API 목록에 없었다. 대상 helper의 재시작 이력/장치 할당 부재도 있어 **모두 Unknown**이다. 실제 GPU 할당 수용 성공으로 계산하지 않는다. 원격 진단은 bounded cat과 전후 raw 일치·FNV checksum 비교를 사용하며, 제품의 local fd/stat 교체 방어는 별도 filesystem fault 시험에서 검증했다. 운영 배포·물리 fence·모델 실행/정산은 없었다.

## 요구사항 추적과 다음 티켓

| 요구 | 이번 부분 구현/검증 | 남은 조건 |
|---|---|---|
| FR-02/03/05/26, NFR-01/03 | 노드 UID/version·별도 domain·파일 교체/변조 방어·민감 raw 격리 | 운영 identity/RBAC·binary attestation·key/head 철회 |
| FR-07/14/15/16, UR-02 | UID-bearing 매핑·checksum·stale/conflict Unknown·회계 변환 금지 | 권위 있는 경계 이벤트·독립 fence·중앙 정산 실측 |
| FR-49/50/87 | Python CLI·Go는 개발 검증만·두 노드 실제 조회·공통 envelope 모듈 | 실제 serving ranks/모델·node 배포·provider 수용 |
| 장애/복구 | 파일 손상/원자 교체·journal 재개방·시계/순서·원본/hash 대조 | 관측 공백·다세대·독립 중앙 ACK·물리 반환 |

다음은 [경계 이벤트 계약](allocation-boundary-contract.md)의 event journal 검증/복구를 구현하고 실제 이벤트 source/authority를 검토한다. snapshot parser를 반복 확장해도 없는 경계 시각이 생기지 않는다. 사용 증거 발행은 source capability와 독립 fencing 수용 전까지 비활성으로 둔다.
