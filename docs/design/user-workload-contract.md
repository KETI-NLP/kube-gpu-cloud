# v0.69 — 사용자 작업 명세·오프라인 검증·자원 계획

v0.71 후속: [서버 제출 계약](user-workload-submissions.md)이 WorkloadSpec을 불변 저장하고 현재 서버 정책으로 검증한다. `/api/v1/user-workloads`·`gpuctl user-workload`는 기존 trial submit과 별개이며 일반 예약/실행은 후속이다. 아래 UW-01 시점의 미구현 설명은 당시 이력이다.

v0.70 후속: [UW-02a compiler 계약](user-workload-compiler.md)에서 공용 WorkloadSpec을 suspended Job/Volcano 계획과 이름·UID 바인딩으로 확장했다. 이 문서 아래의 UW-01 시점 설명과 구분한다. 일반 제출/admission/실제 실행, SDK/checkpoint/LWS compiler는 후속이다.

2026-09-20, UW-01. [사용자 정의 작업 설계](user-workloads.md)를 공용 Python 계약 패키지와 client/CLI로 구현했다. 임의 사용자 코드·모델·명령을 표현하고 오프라인 정책 snapshot과 비교한다. **일반 작업의 서버 제출·예약·컨테이너 생성은 아직 연결하지 않았다.** 기존 시험용 HTTP API/OpenAPI와 실행 gate는 유지한다.

## 패키지와 책임

새 `gpu-platform-contracts`는 Pydantic과 표준 라이브러리만 사용한다. server/client/agent를 import하지 않으며 DB·Kubernetes·네트워크·사용자 코드 실행 기능이 없다. client와 CLI가 이를 의존하고 CI mypy 대상에 추가했다. 기존 registry dependency 버전은 유지하고 workspace 패키지만 추가하여 전체7패키지가 되었다. 이후 server/compiler가 같은 계약을 사용할 수 있다.

`WorkloadSpec`은 strict 숫자·명시 필드·불변 nested tuple/model로 사용자 의도를 표현한다. `revision_document()`는 기본값을 채우고 순서에 의미가 없는 image/env/secret/storage 바인딩만 정렬한다. argv와 문자열은 그대로 보존한다. domain-separated SHA256은 revision 내용의 식별자이며 서명·승인·실행 증명이 아니다. 불변 revision의 DB 저장은 UW-03에서 연결한다.

## 입력 계약

| 필드 | 실제 v1 계약 |
|---|---|
| `contract/project_id/kind/adapter` | `user-workload-v1`, 프로젝트 UUID, batch/training/serving, versioned adapter ID |
| `images` | amd64/arm64별 명시 registry/repository와 SHA256 digest. 이미지 pull·존재/서명·architecture 검사 없음. OCI index 해석/child 검증은 UW-02 이후 |
| `argv` | 1~256개 문자열, 전체 UTF-8 64KiB 이하. 첫 executable은 비어 있지 않아야 함. 나머지 빈 인자·공백·유니코드·shell 문자는 원문 유지. 중앙에서 shell 확장/import/실행하지 않음 |
| `environment/secret_refs` | 공개 name/value와 프로젝트 Secret UUID/key→환경 변수 참조 분리. 중복 이름과 rank/rendezvous·GPU 장치·플랫폼/LWS/torchrun 소유 환경 변수 덮어쓰기 거절 |
| `storage_refs` | UUID, data/model/output/checkpoint 용도, canonical 절대 mount path, strict read_only. 중첩/중복 mount, 런타임 소유 경로·조상 경로를 거절. output/checkpoint는 쓰기 요구 |
| `resources` | pool UUID, 1~1024 nodes, node당 GPU/CPU millicores/RAM bytes, processes_per_node, exclusive sharing, GPU 요청 시 명시 gpu_class |
| `max_allocated_seconds/network_profile` | 1~604800초의 protocol 범위와 프로젝트 network profile 참조. 정책 snapshot이 더 작은 상한을 적용 |
| `reporting/checkpoint` | none 또는 sdk-v1. checkpoint에는 sdk 보고와 쓰기 가능한 checkpoint storage 참조 필요. 기능 선언이며 자동 복원 구현 완료가 아님 |

`working_directory`는 canonical absolute container path다. host 파일 경로로 읽지 않는다. raw PodSpec, hostPath, serviceAccount, privileged, nodeName 등의 extra 필드는 거절한다. Kubernetes mount/symlink 실행 보장·NetworkPolicy 적용·Secret 값/volume 해석은 compiler/admission/agent의 후속 책임이다. 이 parser만으로 컨테이너 격리가 완료된 것은 아니다.

자원은 **node 컨테이너당 요청**이다. torchrun의 여러 process가 그 자원을 공유하며 CPU/RAM/GPU를 process 수로 다시 곱하지 않는다. GPU torchrun은 이 계약에서 process당1 GPU를 선언하도록 GPU/process 수를 일치시킨다. GPU0인 CPU 분산 학습도 표현한다. CPU/RAM/GPU 합계 및 최대 GPU-seconds·CPU-millicore-seconds를 정수로 계산하며 Credit 금액을 임의로 산정하지 않는다.

## 어댑터 계약 registry

| ID | 지원 명세 | 제한 |
|---|---|---|
| container-v1 | batch/training, 사용자가 고른 executable/argv | 단일 node, process 수는 사용자 프로그램이 관리하므로 선언값1 |
| torchrun-v1 | training, 사용자 학습 entrypoint 인자 | 복수 node, node/process 수 명시. 실제 launcher argv·rank/rendezvous 주입은 UW-02 |
| lws-v1 | serving, 사용자가 고른 engine/model/argv | 복수 node, engine이 process를 관리. v1 checkpoint 선언은 미지원 |

registry는 수정 불가능한 mapping/frozen descriptor이며 현재는 **계약 지원 목록**이다. 모두 `execution_enabled=false`다. 임의 adapter import 경로·RPC를 실행하지 않는다. 등록되지 않은 버전, kind 조합, 복수 node/보고/checkpoint capability 불일치를 `UnsupportedCapability` 등으로 반환한다. 모델명 allowlist나 tensor 측정 요구는 없다.

## 정책 snapshot과 반환 값

`user-workload-policy-v1`은 project/pool·revision·expires_at, 허용 adapter/registry/architecture/GPU class/network profile, storage 쓰기 및 Secret key grant, 총 자원/시간 상한을 포함한다. expires_at은 timezone이 있어야 하고 만료와 같은 시각부터 거절한다. image registry는 정확히 일치해야 하며 suffix/wildcard로 허용하지 않는다. 권한 없는 ID/key·쓰기 권한 승격·중복 grant를 거절한다.

이 snapshot은 **사용자가 수정 가능한 오프라인 비교 자료**이며 인증된 현재 권한이나 실제 남은 quota를 증명하지 않는다. policy 없이 구조/capability 검증도 가능하다. 서버는 UW-03에서 현재 actor·project·refs·policy와 동시 사용량을 다시 읽고 기존 quota/Credit의 원자 admission을 거쳐야 한다. snapshot의 상한은 개별 작업 상한이며 계층 quota의 현재 사용량을 차감한 값으로 가정하지 않는다.

성공은 `DraftValidatedNotAdmitted`, revision digest·자원 합계·자원시간 상한·보고/checkpoint 선언을 반환한다. policy를 제공하면 검토한 revision/기한을 함께 표시한다. `admission_required=true`, `reservation_created=false`, `execution_enabled=false`, `image_resolution_verified=false`, `credit_quote=null`을 유지한다. 실제 보고가 없으므로 SDK 선언 유무와 무관하게 ETA는 `unknown/NoRuntimeReports`다.

stdout에는 argv·환경 값·Secret UUID/key를 넣지 않는다. 정책 오류는 고정 code/field, schema 오류는 값·unknown field 이름을 제외한 최대16개 경로/type만 반환한다. Python에서는 `revision_document()`로 원문을 포함한 명세를 얻을 수 있으므로 사용자 파일 저장·전송 시 해당 호출자가 취급한다. JSON 파일은 regular file/256KiB 이하이고 duplicate key·NaN·비객체·FIFO를 거절한다. CLI는 오류에 exit2, 성공에 exit0을 사용한다.

## Python/CLI 사용

```bash
gpuctl workload schema
gpuctl workload schema --policy
gpuctl workload adapters
gpuctl workload validate examples/user-workloads/batch.json
gpuctl workload validate examples/user-workloads/training.json --policy examples/user-workloads/policy.json
```

```python
from gpu_platform_client.workload_plans import plan_workload, read_document

result = plan_workload(
    read_document("examples/user-workloads/training.json"),
    read_document("examples/user-workloads/policy.json"),
)
```

이 명령은 token/CA 파일을 읽거나 URL에 접속하지 않는다. [예제](../../examples/user-workloads/README.md)의 image/UUID/policy는 오프라인 fixture다. 일반 명세를 기존 `workload submit`에 전송하는 기능은 아직 지원하지 않으며 기존 HTTP API는 이를 거절한다. 기존 시험 submit/status/cancel 명령은 유지한다.

## 검증과 다음 구현

[신규 시험](../../tests/test_user_workloads.py)은 서로 다른 두 프로그램, 명령 원형·revision 안정성·정수 자원 합계, 상한/권한/기한, 지원 capability, 숨겨진 상위 mount 충돌, Secret/환경 이름 충돌, JSON 경계·출력 비노출, 서버 import 없는 실제 CLI를 검증한다. 기존 실제 localhost CLI/worker·quota·Credit·serving plan 시험도 회귀 대상으로 삼았다. [최종 증거](../evidence/user-workloads-2026-09-20.json)를 따른다.

새 별도 venv의 계약/client/CLI wheel 설치와 server 모듈 부재를 검증한다. 최초 완전 offline 의존성 해석은 pydantic-core wheel 캐시 부족으로 실패했다. 기존 개발 환경의 lock 일치 third-party18개를 RECORD hash 검증 후 복사하고 제품 wheel3개를 설치하여 dependency check와 CLI를 통과했다. 따라서 신규 온라인 설치 수용이라고 보고하지 않는다.

UW-01은 명세/로컬 정책 검증/계획/CLI 범위에서 완료다. 다음 큰 묶음은 **UW-02 공통 compiler·권한 있는 참조 해석·runtime binding → UW-03 revision 저장/API/client/CLI·현재 권한·quota/Credit·취소/반환 연결**이다. UW-04 실제 사용자 프로그램/GPU 수용은 노드 건강/새 UID preflight 이후다. 기존 원본 요구268행·41migration·45고정자료·과거DB·Unknown을 보존하고 전체 운영 완료로 올리지 않는다.
