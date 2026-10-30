# 실제 GPU 수용의 현재 선행 조건: 지원되는 반환 backend

2026-10-30 / 기준 `b76c2134` / v0.829 후속 / schema064. [기계 대조](../evidence/first-release-backend-applicability-915-2026-10-30.json) · [직전 실제 ARM915 설치/Root CPU](settled-recovery-arm-root-cpu.md) · [기존 필수 경로](first-release-critical-path.md).

직전 증분의 실제 설치·Root CPU4통과는 유효하다. 그러나 다음 작업을 단순히 “같은915 실제 Root/native 실행”으로 적은 것은 **현재 반환 backend의 선행 조건을 생략한 불완전한 순서**였다. 새 GPU 발행을 시작하기 전에 아래 공백을 해결해야 한다. 이는 새 승인·장비·전역 queue/heap gate를 추가하거나 첫 배포판 목표를 축소하는 변경이 아니다.

## 현재 코드의 직접 의존성

1. `runtime_gpu_driver.physical_declaration`은 기존 `gpu-platform-original-nvml-all-processes/v1`만 허용한다. RM USER 선언의 문법 수용은 가능하지만 physical 선언은 거절한다.
2. 같은 모듈의 `physical_architecture`는 정확한9/10만 적격 후보로 받으며 inventory의 mode는3이다. TITAN/Turing6의 과거 API 성공을 완전성으로 채택하지 않는다.
3. `runtime_gpu_host_execution.inputs`의 release 실행은 위 physical 선언을 요구한다. `OriginalGPUPhysicalReleaseFactIssuer._native`도 같은 원래 driver의 quiescent와 Close 이전 witness 결속을 요구한다. Root/FD 보관 성공으로 이 경로를 건너뛸 수 없다.
4. 원래 공식 frame은 `probe_template`을 bootstrap journal 생성 이전에 호출한다. release template은 기존 `probe_execution`으로 들어간다. 반면 v2는 driver 질의 없는 **관측 전용**이며 실제 GPU 반환·중앙 정산의 대체 backend가 아니다.

현재 source5파일의 AST/계약 대조10개를 수행했다. 이 수는 pytest10건이나 실제 GPU10시험이 아니다. 새 물리 backend/회계기·우회 callback을 작성하지 않았고 제품/script/TEST 변경0이다.

## 현재 환경과 새 읽기 증거

현재 node UID/boot·Ready·원래 toolkit helper UID/container/image/restart·hostPID/privileged·RO host root를 읽고 고정했다. 같은 두 helper의 기존 승인된 chroot에서 지정 공개 NVML 파일을 NOFOLLOW·root 소유·단일 link·읽기 전용·상한128MiB·전후 inode/내용 metadata로 확인했다. `/sys/module/nvidia/version`만 함께 읽었다. NVML 로드·ALL 재호출·GPU ioctl·원문/키/Secret/DB 읽기·지속 변경0이다. 전후 metadata가 같다.

| 노드 | 현재 공개 module/library 확인 | 기존 backend에 대한 판단 |
| --- | --- | --- |
| Spark/GB10 | module580.178.04 / library2205200byte / SHA `7370807084c21b4a71a8a3b8a4877547975800c1ef1a933b31b3e0ed9e01c53b` | 기존 exact-library ALL3 거절 이력과 같은 bytes. 새 Root CPU 성공은 이 입력 한계를 바꾸지 않는다. |
| workstation1/TITAN RTX | module610.43.02 / library2654168byte / SHA `2dc828b3f5027f98e05c7607c1d8129d11bd28de4c2091c5cd7e32dbc21ec172` | 기존 Turing6 적용 범위 밖 판정 유지. 이번 GPU architecture API 재호출/적격성 재수용은 아니다. |

두 boot는 각각 `1c87abbf-9d3a-4f78-b1d1-1a8e79b0b525`와 `b75565e4-29cf-4559-a17b-90371d0f177d`다. Spark helper UID는 `5a209c69-1b17-49fe-bf2c-6e3d564e8750`, workstation helper UID는 `96d9acc1-4813-4108-8875-46c7c01d40a1`이며 restart는3/1이다. 공개 node product label도 GB10/TITAN RTX다. label 자체를 현재 하드웨어·물리 반환 권위로 사용하지 않는다.

[기존 동일 R580 bytes의 분석](current-arm-r580-mode-diagnosis.md)은 mode>2 입력 거절을 기록한다. 이번에는 그 **committed 이력과 현재 동일 SHA를 결속**했으며, 삭제된 옛 `/tmp` disassembly/Raw를 다시 감사·복구하거나 동적 ALL 거절을 새로 측정했다고 주장하지 않는다. 권한·AMD·노드 전원 문제로 원인을 바꿔 설명하지 않는다.

2026-10-30에 다시 확인한 [NVIDIA Spark 공식 버전 표](https://docs.nvidia.com/dgx/dgx-spark/release-notes.html)는 OS7.6.0·driver580.178.04다. [공식 process-detail API 설명](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlDeviceQueries.html#nvmlDeviceGetRunningProcessDetailList)의 Hopper 이후 적용 조건도 유지된다. 이 문서 검토는 다른 driver의 runtime 호환성·완전성 확인이나 “모든 대안 불가능”의 증명이 아니다. OS/driver 재교체·reset을 실행하지 않았다.

## 바뀐 다음 작업과 유지할 경계

**먼저 P1-O3/R2의 현재 driver/device용 적격 반환 backend를 확정·구현·검증한다.** 기존 필수 경로의 범위대로 해당 실행의 allocation/end/fence·context-less/공유·복제·import/위임·preexisting/pool·FD/VMA·지연/GSP 완료와 오류/포화/PID 재사용을 닫아야 한다. 공급자 보장 경로나 동등한 독립 생산자가 필요하다. 모든580 대안이 불가능하다고 결론 내리거나 다른 GPU/H200을 새 필수 장비로 지정하지 않는다.

구체적인 완전성·성공/실패 계약을 입증하지 못한 상태에서 RM USER/counter/Root Free0·close/ACK·Pod 종료·부분 목록 합집합을 이름만 바꿔 physical로 승격하지 않는다. 새로운 서명자·상태 권위·회계기·과거 source/Gap 재작성·Unknown/Credit/slot 해제도 없다. root 권한이나 테스트 bool을 그 계약의 대체로 쓰지 않는다.

이 선행 조건 뒤에 **같은915의 원래 Root/native 진행 중 IO·컨테이너/host 복구 및 같은 실제 실행의 P1-O2 source/S1/Raw/archive/headACK/current·비영 GPU/LWS/지원 다중노드 중앙 정산**을 수용한다. 독립적으로 가능한 실제 source/복구 구현은 계속할 수 있지만 완료한 설치/CPU 보관을 반복해 GPU 수용의 진행으로 대신하지 않는다. 이어 동일 설치 P2 공식 offline/TLS/분리 DB/API·CLI·worker 여정, P3 장애·복구/RPO·RTO/runbook/RC·최종 고정 전수다.

## 검증·보존·미완료

이번은 의존성 진단·실제 공개 읽기·문서 정정 증분이다. 새 pytest/전체 수집·실행·통과0, 새 GPU API0·DB/35DB/PG 접근0·설치/서비스/노드/승인 변경0이다. 직전 CPU4나 이전32,240 개발 탐색을 이번 통과에 가산하지 않는다. 입력4493 SHA·SQL001..064/uv.lock·원본11/동결45·역사 원문·중앙 usage/release/원장/Credit을 유지했다.

[비공개 감사](../../.local/regression-evidence/physical-backend-boundary.eqRM3LZD/audit-result.json) SHA `bedbffa38642bcb465c16ddd6a9041f99a7355217d5664c15b0508c18632c374`에 현재 공개 읽기·source5파일과10대조·기존 이력/새 증거 구분을 결속했다. 기존 대안을 새 backend로 구현·수용한 결과는0이며 **첫 배포판은 미완료**다. 미확정 연구·실제 GPU/정산 수용이 남아 있으므로 승인 횟수나 로컬 통과 수로 완성 날짜를 추정하지 않는다.
