# v0.68 — 사용자 모델과 rank별 로드 텐서 측정

2026-09-19, R-04c3b4b-measurement-core. [사용자 정의 작업](user-workloads.md)의 모델 자유도와 [v0.67 provider](serving-provider-contract.md)의 측정 port를 구분한다. 모델 이름·고정 Qwen profile·2개 rank에 의존하지 않는 로컬 바이트 측정, 변경 barrier, 별도 v2 관측 계약·서명 검증과 offline 검토 CLI를 추가했다.

**이번 수용은 실제 CPU 메모리 바이트와 합성 rank 신원/관측 authority다.** PyTorch/vLLM·GPU·원격 observer는 설치하거나 실행하지 않았다. 기존 v1 witness/provider와 공개 serving 기본값은 변경하지 않는다. 이 v2를 v1 model_sha256로 변환하여 활성화하는 경로도 없다.

## 서로 다른 네 종류의 식별자

| 식별자 | 의미 |
|---|---|
| `model_bundle_sha256` | 사용자의 논리 모델 bundle/revision. 모델명과 독립적 |
| `file_lock_sha256` | 저장소에서 받은 파일들의 확정 목록·내용 참조. 로드 결과 자체의 증명은 아님 |
| `runtime_adapter_sha256`, `execution_layout_sha256` | 로드 hook 버전과 architecture/dtype/병렬 분할/양자화/변환 설정의 확정 참조 |
| rank별 `inventory_sha256` | 실제 해당 rank의 이름·종류·dtype·shape·바이트 내용을 읽어 계산한 로드 tensor inventory |

layout의 rank는 순서가 있는 1~1024개다. rank마다 hash가 달라도 정상이며 같은 노드나 컨테이너 안의 서로 다른 worker process도 표현한다. worker epoch는 process 재시작마다 새 UUID다. `model_generation`은 같은 process의 load/reload/weight-update마다 증가한다. quantization·장치/엔진 버전에 따른 값 차이는 실행 layout을 분리해 처리하며 부동소수점 근사 동등성을 이 hash로 판단하지 않는다.

`file_lock`과 adapter hash는 현재 불변 참조일 뿐 이 구현이 실제 다운로드 파일이나 adapter binary를 검사했다는 뜻은 아니다. 운영 기대값은 독립적으로 검증한 bundle→실행 layout 경로가 제공해야 한다. 측정 응답을 그대로 기대값으로 등록하는 API는 없다.

## 바이트 측정과 변경 경계

evidence 패키지의 `TensorBytes`는 프레임워크 독립 입력이다. 모든 named parameter와 persistent buffer, tied alias를 포함한 dense C-order/little-endian stream을 공급한다. 이름·dtype·shape·parameter/buffer 구분과 실제 content SHA256을 길이 구분한 canonical record로 묶는다. 이름 순서·chunk 분할이 달라도 같은 hash이며 중복 이름·일부 stream·초과 바이트는 거절한다. scalar와 0차원 크기 tensor를 처리한다.

최대 chunk 1MiB, 이름 1024 UTF-8 bytes, shape 32축, inventory 100,000개, 호출별 byte budget을 적용한다. 정수/float/bfloat/complex 등의 지원 dtype은 소스의 명시 목록만 허용한다. sparse/quantized/custom dtype은 별도 versioned adapter가 필요하며 추측해 serialize하지 않는다. metadata 목록은 bounded memory, content는 streaming이며 tensor 원문은 관측 응답·서명에 넣지 않는다.

agent의 `LoadedTensorHook`는 key/network가 없는 process 내부 hook이다. load/update를 `changing()`으로 감싸고 해당 엔진의 모든 관련 비동기 작업을 완료하는 `synchronize()`를 제공해야 한다. 성공한 load에서만 ready가 되고 측정 전후에도 synchronize한다. 측정 중 update는 lock 뒤에서 기다린다. 같은 thread의 재진입 변경/측정은 거절한다. load·stream·device fence 실패는 unloaded로 남아 새 load 전까지 측정할 수 없다.

이 lock은 arbitrary user Python/CUDA 쓰기를 막는 보안 경계가 아니다. 모든 loader·LoRA/adapter 교체·weight update와 관련 stream이 hook에 통합되어야 한다. CPU 시험은 실제 메모리 변경/동시성 경계를 확인하며 GPU 완료 fence를 검증하지 않는다. deadline은 lock 대기와 chunk/후속 검사에 적용한다. blocking engine callback을 강제 중단하지 못하므로 실제 worker는 별도 supervisor/process timeout이 필요하다. 전체 모델을 매 요청마다 읽는 처리량/지연 수용도 아직 없다.

PyTorch 문서상 CUDA synchronize는 지정 장치의 모든 stream 완료를 기다린다. 실제 adapter에는 장치별 fence와 dtype/layout 처리가 필요하다. `Tensor.view(dtype)` 제약과 `Module`의 parameter/buffer 열거·alias 처리를 검토했지만, 이번에 PyTorch adapter가 구현되었다고 계산하지 않는다. [CUDA synchronize](https://docs.pytorch.org/docs/2.14/generated/torch.cuda.synchronize.html), [Tensor view](https://docs.pytorch.org/docs/2.14/generated/torch.Tensor.view.html), [Module](https://docs.pytorch.org/docs/2.14/generated/torch.nn.Module.html). 이 문서는 로컬 런타임에 PyTorch2.14가 설치되었다는 증거가 아니다.

## 관측자·검증기와 독립 신뢰

`TensorMeasurementObserver(current, read_rank, signer)`는 운영 composition port다. challenge의 config/graph/layout digest를 현재 정책과 대조하고 전체 rank의 실제 측정을 읽어 기대 inventory 및 Pod/node/container/image/restart/worker-epoch/model-generation과 대조한다. rank hook에 기대 tensor hash를 전달하지 않는다. 전체 수집 뒤 각 rank를 다시 읽어 다른 rank 측정 중 변경을 거절한다. 두 관측이 일치한 뒤 별도 signer가 서명하며 서명의 public key와 현재 authority를 다시 확인한다.

`TensorMeasurementVerifier`가 매 요청 새로운 nonce를 만들고 서명·domain·source/epoch·전체 challenge·rank 목록·5초 최근성·관측 전후 현재 policy를 검사한다. 부분 응답, 중복/순서 뒤바뀐 rank, stale/future time, 재생된 응답, 모델 reload, process 재시작, 키/graph 변경을 거절한다. v2 서명은 v1 live witness나 종료/반환 증거로 사용할 수 없다.

현재 `read_rank`는 **미구현 원격 엔진 adapter의 port**다. 테스트는 그 port에 로컬 CPU hook과 합성 신원을 연결한다. 실제 remote에서 사용자 프로세스가 identity/config를 echo하는 것만으로 독립 증명을 만들 수 없다. key를 사용자 workload와 분리하고, 실제 process/container identity 및 허용 hook 경로를 독립 관측하는 설치/검증이 필요하다. 임의 RPC 함수명·코드·모델 URL을 받는 새 HTTP endpoint는 없다.

graph/policy의 `current`도 운영 측에서 최신 값을 공급해야 한다. 오래된 root/backup으로 돌아간 경우의 외부 epoch 대조, rank별 완료 시점 간 변경, 측정 후 실행까지 같은 모델 세대를 고정하는 lease/barrier는 아직 운영 수용되지 않았다. 현재 함수의 성공은 측정값 대조이며 실제 요청 실행 허가나 resource 반환이 아니다.

## API/CLI·상태·회계

새 HTTP API/DB migration/기존 OpenAPI 변경은 없다. 별도 operator CLI는 schema와 private local policy 구조·기한만 확인한다.

```bash
python -m gpu_platform.entrypoints.tensor_measurement schema
python -m gpu_platform.entrypoints.tensor_measurement review --policy /operator/tensor-policy.json
```

review 성공은 `LocalMeasurementPolicyValid`, `runtime_measurement_verified=false`, `launch_authority=false`다. 네트워크를 사용하지 않고 runtime 측정도 수행하지 않는다. 관측 실패·서명 회수·모델 reload는 이 모듈에서 기존 Unknown, invocation slot, quota/Credit, 예약/할당을 변경하지 않는다. 내구 request tombstone과 종료/반환 증거는 R-04c3b4c 및 allocation 후속의 책임이다.

## 수용 기준·다음 작업

| 범위 | 이번 검증 / 남은 작업 |
|---|---|
| 실제 바이트 | CPU struct/bytearray, 내용·이름·dtype·shape·endianness·alias·empty·chunk/순서·예산·불완전 stream |
| 세대/동시성 | reload·실패 load·fence 오류·동시 update·재진입·기한·새 process epoch |
| 전체 rank 관측 | 1/2/4 rank의 서로 다른 실제 CPU 내용; 별도 signer; 누락/중복/replay·현재 권한/신원 경합 |
| 호환성 | 기존 v1 witness/provider/catalog 시험, OpenAPI·migration 불변 |
| 미완료 | PyTorch/vLLM hook와 process 인증; 원격 signer; 독립 기대 layout 생성; v2 provider 통합; GPU 측정·성능·request 실행까지 세대 고정 |

R-04c3b4b-measurement-core만 제한 완료다. FR-20/29/49/50/87·NFR-01/03과 연결하며 전체 제품/GPU 수용 상태를 올리지 않는다. [시험](../../tests/test_tensor_measurement.py), [검증 기록](../evidence/tensor-measurement-2026-09-19.json), [현재 상태](status.md)를 따른다. 다음은 UW-01 사용자 작업 계약과 measurement-engine hook/독립 layout 생성 설계·구현이다. [workstation1](workstation1-rebuild-handoff.md)의 건강/새 UID·controller/GPU preflight 이전에는 실제 GPU 시험을 재개하지 않는다.
