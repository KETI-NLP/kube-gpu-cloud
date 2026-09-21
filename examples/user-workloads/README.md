# 사용자 작업 검증 예제

v0.85: [serving-draft.json](serving-draft.json)은 사용자 image/leader·worker argv를 기존 추론 배포에 연결하는 API 예제다. UUID/digest는 fixture이며 공개 실행은 아직 차단한다. [계약·사용법](../../docs/design/user-serving-contract.md)을 따른다.

v0.78: [training-references.json](training-references.json)은 운영자 config의 `references` 예제이며 **이름·UID·resource_version은 가상 값**이다. 인증된 실제 관측으로 교체하고 [실행 계약](../../docs/design/user-training-references.md)을 따른다. 사용자 training.json의600초/sdk-v1은 일반 설계 예제이고 현재 실행 capability는60초 이하·reporting=none/checkpoint=none이다.

[cpu-references.json](cpu-references.json)은 v0.74 전용 CPU agent의 운영자 `references` 설정 예제다. 실제 클러스터 UID/버전으로 검증·승인해 구성해야 하며 사용자 WorkloadSpec에 넣는 값이 아니다. [바인딩·권한·수용 한계](../../docs/design/user-cpu-references.md)를 따른다.

제품 코드 수정 없이 사용자가 코드·모델·명령을 바꾸는 오프라인 예제다. image digest, 프로젝트/pool/storage/Secret UUID와 policy는 **실제 클러스터 자원이 아닌 fixture**다. policy의 2030년 만료는 재현용이며 운영 승인이 아니다. 이미지 다운로드나 작업 실행은 하지 않는다.

저장소 루트에서:

```bash
gpuctl workload validate examples/user-workloads/batch.json
gpuctl workload validate examples/user-workloads/training.json --policy examples/user-workloads/policy.json
gpuctl workload schema
gpuctl workload schema --policy
gpuctl workload adapters
```

- batch.json: 사용자의 전처리 프로그램, GPU0, CPU2코어, RAM2GiB, 최대600초.
- training.json: 사용자의 모델/학습 script, 2nodes×2GPU, node당CPU8코어/RAM16GiB, 최대600초. 총4GPU·16코어·32GiB·2400GPU-seconds이며 실제 사용/청구가 아니다.
- policy.json: 예제 프로젝트/pool의 오프라인 자원 상한과 참조별 읽기/쓰기/key 허용 자료.

출력은 `DraftValidatedNotAdmitted`이며 예약/실행되지 않는다. `workload submit`의 일반 사용자 작업 연결은 후속이다. token/CA 파일과 서버가 없어도 위 검증은 가능하다. SDK를 선언해도 실제 보고 전 ETA는 unknown이다. 새 작업 명세의 `argv`, image, model/data/output 참조를 바꾸고 검증할 수 있다.

checkpoint를 선언하려면 `reporting.mode=sdk-v1`, `checkpoint.mode=sdk-v1`, 쓰기 가능한 checkpoint storage와 해당 `checkpoint.storage_id`를 함께 제공한다. 이는 프로그램의 기능 선언이며 자동 복원 수용이 아니다. 상세 필드와 제한은 [계약](../../docs/design/user-workload-contract.md)을 따른다.

v0.70에서는 agent 패키지의 별도 오프라인 컴파일러도 제공한다:

```bash
python examples/user-workloads/compile_batch.py --output /tmp/my-offline-compiled.json
gpu-platform-workload-compile binding-schema
```

가상 UID·DNS로 suspended Job/NetworkPolicy를 **파일로만** 생성한다. 같은 출력 파일은 덮어쓰지 않는다. 결과는 `CompiledSuspendedNotAdmitted`이며 클러스터 apply/실행은 하지 않는다. Secret/PVC/node의 UID 바인딩·선택 snapshot 대조와 운영자 CLI는 [UW-02a 계약](../../docs/design/user-workload-compiler.md)을 따른다. training.json의 SDK reporting은 아직 일반 compiler에서 거절하므로 시험용 사본과 새 revision/binding으로 reporting=none을 명시해야 한다.

v0.71 서버 경로는 `gpuctl user-workload submit workload.json --key KEY`다. 운영자가 프로젝트/pool의 정책을 먼저 게시해야 하며 이 예제 UUID/이미지는 여전히 fixture다. 저장 성공은 AwaitingAdmission이며 예약/실행하지 않는다. 정책 게시, 조회/원문, 현재 예산 사전 점검과 취소는 [UW-03a 계약](../../docs/design/user-workload-submissions.md)을 따른다. 기존 `gpuctl workload submit`은 trial 계약을 유지한다.
