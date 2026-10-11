# v0.555 — 원래 GPU OCI 생성기를 기존 발행 경로와 공통화

기준 `1cdd819fe83e08d551d06101bcc69ed46c337d83` / DB schema062. [검증 원문](../evidence/runtime-original-gpu-oci-renderer-v0555-2026-10-11.json). P1-O3의 최초 GPU spec 생성 연결을 위한 로컬 구현 증분이다. **GPU pre-store source/creator 연결이나 실제 CUDA 실행 수용을 완료한 것은 아니다.**

## 구현 계약

`runtime_provision.render_original_gpu_oci(target, approval, plan, environment)`는 기존 `prepare_bundle` 안의 최초 OCI 생성 코드를 공통화한다. 받은 OCI/CRI/CDI template을 수정·정규화하지 않는다. 원래 zero-spec `RuntimeTarget`, 독립 `GPUSpec`, 동일 target의 비진단 `DeadlinePlan`, 원래 `ServingProgram`과 이미 해석된 환경 목록만 받는다.

입력 target/policy/scope/UID/GID/plan 연결을 검사하고, caller-owned mount/environment 컨테이너를 복사한다. 프로그램·환경 이름/리터럴·CPU/메모리 계약을 검사한다. 원래 readonly root, 빈 capabilities, NNP/nonroot, private namespace와 원래 network 경로, 선택된 GPU + ctl/uvm 장치 및 기존 device rule만 작성한다. managed 분기는 기존 AMD64/ARM64 FD-export seccomp와 deadline 경로를 재사용한다. hook, graphics 추가 장치, 추가 GID, 임의 NVIDIA 환경변수를 채택하지 않는다.

이 함수는 pure bytes producer다. 이미지 unpack, host/native/current 조회, 파일 생성, allocation/fence 권한 발급을 수행하지 않는다. 환경의 secret **값** 인증은 이 함수의 권한이 아니며, 기존 API UID/resourceVersion/current environment 경로에 남아 있다. 입력 policy/target/plan의 전후 메타데이터 대조는 live current 또는 동시 변경 권한 검사의 대체물이 아니다.

기존 `prepare_bundle`은 독립 `GPUSpec.prepare`/이미지, mount source와 network pin, `storage_current`, `resolved_environment`를 그대로 수행한 뒤 공통 함수를 호출한다. 반환 bytes로 final spec SHA/target/plan/policy를 연결하고, 기존 **전체 `GPUSpec.spec` 검사 후에만** leaf 디렉터리 생성·exclusive write/fsync를 한다. 그 뒤 기존 `InitialBundle.current`와 원래 cleanup 조건을 유지한다. 중앙 usage/release·원장·Credit, CAS/멱등성/불변 이력, old bound/readonly/Owned gate 및 동결 native70에는 변경이 없다.

## 로컬 시험과 증거 수준

신규 27 case는 pure no-I/O·입력 보존, target/plan/policy/env 불일치 12종, 이전 commit의 실제 `prepare_bundle` 함수와 발행 bytes/정책의 정확한 동일성, 손상 반환 bytes 9종의 파일 생성 전 거절, 32 동시 호출의 동일 bytes, 새 프로세스 2개의 명시적 TEST policy 재생성, 두 아키텍처의 기존 managed FD/seccomp 분기를 다룬다. 새 프로세스 시험은 TEST 입력을 명시적으로 읽는 pure renderer 시험이지 원래 native owner/creator를 재시작 후 채택하는 시험이 아니다.

최종 관련 회귀와 전체 수집 수는 연결된 검증 JSON의 `tests`에 기록한다. 중간 집중 시험과 source가 변경된 회귀는 최종 통과 수에 합산하지 않는다. PostgreSQL은 각 새 `/tmp/gp555.X27FhK7P` fixture만 사용한다. 보존35DB 시작/migrate·수동 SQL·Unknown/Credit/slot 강제 해제는 없다.

이번 증분의 실제 cluster/API TLS/host 읽기·source CAS·설치·새 group/예약·native daemon/CNI/BPF/GPU 효과는 모두 0이다. image523/host550/payload703·AMD source10/ARM source1은 이전 증거에서 이어온 상태이지 이번 fresh actual current 수용이 아니다. 개발 payload704와 이번 함수는 아직 host에 설치하지 않았다. 이전 v554의 offline ELF6 빌드도 이번 변경을 포함한 빌드로 재표시하지 않는다.

## 남은 필수 작업과 다음 개발·시험

다음 P1-O3는 **원래 GPU pre-store source/creator transport 연결**이다. actual CID, 원래 accepted Create 요청/프로그램/이미지, original sandbox CNI, retained creation lease/current를 동일 생성 시도에 연결한 뒤 이 공통 함수로 원문을 생성해야 한다. CPU producer bytes를 GPU에 채택하거나 store 이후 받은 CDI OCI를 고쳐 쓰지 않는다. 같은 member를 pre-store와 accepted receipt 후에 재사용할 때 sole-first/원자 claim, CID/policy/image/CNI 불일치, 응답 유실·재전송·경쟁·새 프로세스 재시작 거절/복구 경계를 시험해야 한다. 이번 pure renderer 시험은 그 연결 시험의 대체물이 아니다.

호환성을 갖춘 한 묶음만 coherent offline 공급/source current에 연결한다. 이미 공급한 archive/CNI/키/source FIRST를 반복하지 않는다. 효과 직전 현재 권한/UID/boot/source/영향을 승인과 대조한 뒤 실제 retained first whole/Owned·조건부 원복→GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 비영 중앙 정산/다중 노드를 검증한다. 이어 동일 설치 P2 공식 사용자/복구, P3 운영/runbook·RC/최종 전수 실행이다. 기존 승인 범위의 반복 승인 요청은 하지 않되 scope 만료 연장이나 다른 대상을 같은 승인으로 간주하지 않는다. **첫 팀 사용 배포판은 미완료다.**
