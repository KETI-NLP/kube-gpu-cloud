# 기동 전 중단의 source 검증과 내구 probe

2026-11-06 · 기반 `0ad26105` / v0.829 후속 / DB schema068.
[현재 상태](status.md) · [현재 검증](../evidence/incident-pre-native-resolution-2026-11-06.json) ·
[원래 S1 실제 파일 차단](incident-original-S1-installed-fence.md).

후속 [같은 후보 실제 공급과 source 검증](incident-pre-native-installed-probe.md)에서 두 노드의 각4기록과
자기 context 검증·metadata 재생을 완료했다. 중앙 보존의 실제153,608바이트 요청은 공통64KiB로413이었고,
정확한 보존 POST의 bounded HTTP 수정94개 시험을 통과했다. 아래 로컬 완료/다음은 그 전 구현 이력이다.
현재 다음은 수정 중앙 공급·동일 journal/body/key 재전송·기존 독립 원자 사고 결정이며 GPU를 다시 호출하지 않는다.

현재 사고의 원래 S1 차단 상태와 새 장치 검증 결과를 같은 source가 서명하도록 구현했다.
기존 유지보수 경로의 kernel-transition 영수증을 다른 사고에 대입하지 않고,
별도 `incident-pre-native-probe/v1` 계약으로 현재 요청·계획·custody·retirement·quarantine과 결속한다.
원래 실행이 자원을 취득하기 전에 중단됐음을 검증하는 제한 분기를 기존 최종 소비자에 연결했다.
이번은 로컬 구현과 시험이며 실제 공급·source 판정·중앙 사고 결정은 남아 있다.
일반 실행의 종료·GPU 물리 반환을 증명하는 경로가 아니며 현재 보류는 유지한다.

## source 전용 현재 입력

운영자는 공식 API/CLI로 해당 노드의 현재 release source에 5분 읽기를 위임한다.
각 GET은 발급자의 현재 역할·revision과 위임의 최신성·만료, source의 token·epoch·revision·철회,
원래 incident/custody와 현재 계획을 기존 잠금 순서에서 다시 검사한다. 한 source에는 자기 노드 입력만 반환한다.
운영자 자격 fallback·다른 노드 조회·기존 driver profile 교차 사용은 거절한다.
응답과 오류에는 no-store를 적용한다. node에 운영자 자격을 전달할 필요가 없다.

## 원래 파일 확인과 실행 전 기록

생산자는 원래 startup/ready와 read-only S1을 사용한다. 원래 raw/header/head/연산 이력·디렉터리/inode pin,
내구 intent/result·retirement 표식·현재 immutable flag·정확한 EPERM을 대조한다.
실제 read lease로 기존 writer를 배제하며 immutable을 설정하거나 해제하는 명령은 제공하지 않는다.
root/PID1·node/boot·장치 UUID/PCI/minor·아키텍처별 숫자 버전 libcuda 경로와 열린 ELF의 SHA를 고정한다.

기존 `SignedDispatchJournal`과 persistent store를 재사용한다. 서명 domain은 기존 driver journal과 분리한다.

| 내구 단계 | 의미와 재시작 동작 |
| --- | --- |
| PreNativeFenceObserved | 원래 파일 차단 관측이다. 현재 권한과 원본을 다시 확인한 뒤에만 다음 단계로 진행한다. |
| PreNativeProbeDispatch | child 실행 전에 commit한다. 이 단계만 남으면 OutcomeUnknown이며 GPU 호출을 자동 재시도하지 않는다. |
| PreNativeProbeCompleted | 자기 context 4KiB A5 패턴 검증과 free/destroy 결과를 보존한다. 현재 조건을 재검사한 재생은 원래 영수증을 반환하며 새 호출을 하지 않는다. |
| PreNativeNonAcquisitionQualified | 원래 S1·bootstrap·종료 bytes와 현재 원래 루트를 검증한다. 3단계 뒤 중단돼도 현재 조건을 재검사해 metadata만 추가하며 GPU 호출을 반복하지 않는다. |

child는 고정 모듈이며 key/token을 받지 않는다. 열린 libcuda FD만 전달하고 환경·추가 FD를 제한한다.
부모 사망 신호와 실행 기한을 적용한다. 호출 전후 원래 파일·host·ELF·source 현재성을 다시 검사하며,
호출 뒤 권한 철회·timeout·결과/cleanup 오류는 Completed로 승격하지 않는다.
새 자기 context 계산의 성공도 과거 context의 종료나 장치 독점 소유를 증명하지 않는다.

## 완전한 원래 자료와 제한된 판정

네 번째 기록은 현재 원래 inode에서 읽은 S1 bytes와 원래 ready·종료 artifact 전체를 담는다.
모든 hash는 불변 custody와 일치해야 한다. S1은 제한된 in-memory SQLite에서 일반 scope/events 테이블만
읽으며 view·추가 테이블·잘못된 header·어떤 실행 intent라도 거절한다. caller SQL·attach·파일 DB 쓰기는 없다.
JSON 중복 key·비정상 상수와 크기/VM 작업 상한도 검사한다.

원래 v4 bootstrap의 `execution=None`, 준비 시점·template·header·node/boot/architecture·원래 private 디렉터리,
양의 exit0/FD 종료 artifact와 현재 같은 inode의 비어 있는 native root를 함께 대조한다.
이 완전한 실행 전 기록과 현재 kernel writer 배제·immutable/EPERM, 자기 context 장치 결과를 모두 요구한다.
빈 이력·빈 디렉터리·파일 차단·새 계산 성공 중 어느 하나만으로 판정하지 않는다.
지원된 원래 pre-effect 실행 제어 경계만 다루며, 이미 실행한 runtime·유실한 원문·다른 engine의 종료를 추정하지 않는다.

## 중앙 보존과 독립 결정

기존 불변 `serving_group_events`에 위임·보존·심사 3종을 저장한다. SQL migration과 새 회계기는 없다.
노드별 원래 입력과 등록 key·서명 chain·단계 순서·파일 영수증·CUDA 결과를 대조하고,
CAS·멱등성·기존 감사와 한 transaction으로 보존한다. contributor는 독립 심사자가 될 수 없다.
조회의 `probe_current`는 현재 source/계획 입력과의 일치만 뜻하며 live kernel 검증을 뜻하지 않는다.
`status`와 멱등 재생 역시 과거 기록 조회다.

기존 3기록의 최초 보존/심사는 호환한다. 네 번째 기록의 추가 보존은 모든 원래 scope/key/기록 prefix가
정확히 같고 아직 미완료한 노드의 3→4 확장일 때만 허용한다. 원래 event를 고치지 않고 이전 영수증 SHA를 잇는다.
다른 nonce/head·새 probe·source 재결속·완료 뒤 재확장은 거절한다.

보존·심사 자체의 `termination_verified`와 반환/fence/재수용/정산 권위는 계속 false다.
기존 `ServingIncidentResolutionService`의 새 분기는 네 번째 기록을 검증하고 현재 원래 project namespace,
source·계획·재무 cut과 cluster/node/boot를 다시 대조한다. runtime pin/return·usage report·settlement,
사용량/원장/가격화/청구 행 또는 호출 slot이 있으면 이 기동 전 분기를 거절한다.
유지보수 분기가 이미 있으면 그 기존 경로를 사용하며 실패를 catch해 다른 근거로 fallback하지 않는다.

독립 관리자의 같은 공식 `incident-resolution`/`incident-resolve`가 기존 CAS·멱등성·Credit·quota·감사를
한 transaction으로 처리한다. 새 회계기나 migration은 없다. 기동 전 결정은
`pre_native_non_acquisition_verified=true`, `kernel_transition_verified=false`로 구분하며,
과거 사용량 Unknown·물리 반환/정상 정산 false·운영 부담/상한 NULL과 원래 attempt retirement를 보존한다.
이는 원래 해당 예약의 사고 처리이며 다른 Unknown·tenant 보호·외부 engine을 함께 해제하지 않는다.

## 공식 인터페이스와 재현

- API: `/api/v1/user-serving-deployments/{id}/incident/pre-native-probe`의 GET/POST와
  `:delegate-source-read`, `:review`; source GET은 `/internal/v1/incident-pre-native-inputs/{id}`다.
- CLI: `serving incident-pre-native-probe`, `incident-pre-native-delegate-source`,
  `incident-pre-native-retain`, `incident-pre-native-review`. 변경 명령은 revision과 idempotency key를 요구한다.
- agent: `python -I -B -m gpu_platform_agent.incident_pre_native plan|run|status`.
  `--help`의 고정 입력을 사용한다. 적격 원문 검증에는 원래 startup/ready에 `--original-terminal`을 추가한다.
  내구 key/journal과 source 전용 자격을 사용하며 운영자 자격을 node로 보내지 않는다.

[시험 실행 안내](../handoff/sol-development/05-test-runbook.md)의 관련 14전체파일을 사용한다.
로컬 lease/SQLite/fsync/서명 journal과 새 `/tmp` PostgreSQL/HTTP/CAS는 실제 실행하며,
immutable·host/CUDA·Kubernetes 현재성은 TEST model이다. 실제 클러스터 수용으로 계산하지 않는다.

## 다음 필수 작업

구현된 동일 후보를 중앙과 노드에 공급해 실제 source의 원문·현재 원래 루트/파일 차단·자기 context 검증을 수용한다.
실제 근거가 맞을 때만 기존 독립 중앙 결정·원자 회계/감사로 이 사고의 보류를 처리한다.
이미 완료한 파일 차단이나 driver/reset/reboot를 반복하지 않으며 CLI의 새 서명만으로 실제 검증을 대체하지 않는다.
그 뒤 같은 실행의 정상 비영 GPU·다중노드 P1 → 같은 설치 P2 → P3 복원·운영·고정 RC/전체 회귀를 마친다.
