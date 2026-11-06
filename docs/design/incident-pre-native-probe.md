# 기동 전 중단의 source 검증과 내구 probe

2026-11-06 · 기반 `3860b504` / v0.829 후속 / DB schema068.
[현재 상태](status.md) · [검증](../evidence/incident-pre-native-probe-2026-11-06.json) ·
[원래 S1 실제 파일 차단](incident-original-S1-installed-fence.md).

현재 사고의 원래 S1 차단 상태와 새 장치 검증 결과를 같은 source가 서명하도록 구현했다.
기존 유지보수 경로의 kernel-transition 영수증을 다른 사고에 대입하지 않고,
별도 `incident-pre-native-probe/v1` 계약으로 현재 요청·계획·custody·retirement·quarantine과 결속한다.
이번 수용은 로컬 구현과 시험이다. 노드 공급·실제 CUDA 검증·적격 최종 소비자는 남아 있으며,
중앙 보류를 해제하거나 GPU 반환·종료 권위를 부여하지 않는다.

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

child는 고정 모듈이며 key/token을 받지 않는다. 열린 libcuda FD만 전달하고 환경·추가 FD를 제한한다.
부모 사망 신호와 실행 기한을 적용한다. 호출 전후 원래 파일·host·ELF·source 현재성을 다시 검사하며,
호출 뒤 권한 철회·timeout·결과/cleanup 오류는 Completed로 승격하지 않는다.
새 자기 context 계산의 성공도 과거 context의 종료나 장치 독점 소유를 증명하지 않는다.

## 중앙 보존과 심사

기존 불변 `serving_group_events`에 위임·보존·심사 3종을 저장한다. SQL migration과 새 회계기는 없다.
노드별 원래 입력과 등록 key·서명 chain·단계 순서·파일 영수증·CUDA 결과를 대조하고,
CAS·멱등성·기존 감사와 한 transaction으로 보존한다. contributor는 독립 심사자가 될 수 없다.
조회의 `probe_current`는 현재 source/계획 입력과의 일치만 뜻하며 live kernel 검증을 뜻하지 않는다.
`status`와 멱등 재생 역시 과거 기록 조회다.

보존·심사 후에도 `termination_verified`와 반환/fence/재수용/정산 관련 권위는 모두 false다.
기존 최종 소비자 `ServingIncidentResolutionService`와 중앙 원자 회계는 변경하지 않았다.
그 소비자의 과거 kernel-transition 요건을 이번 영수증으로 우회할 수 없다.

## 공식 인터페이스와 재현

- API: `/api/v1/user-serving-deployments/{id}/incident/pre-native-probe`의 GET/POST와
  `:delegate-source-read`, `:review`; source GET은 `/internal/v1/incident-pre-native-inputs/{id}`다.
- CLI: `serving incident-pre-native-probe`, `incident-pre-native-delegate-source`,
  `incident-pre-native-retain`, `incident-pre-native-review`. 변경 명령은 revision과 idempotency key를 요구한다.
- agent: `python -I -B -m gpu_platform_agent.incident_pre_native plan|run|status`.
  `--help`의 고정 입력을 사용한다. `run`은 원래 startup/ready·내구 key/journal과 source 전용 자격을 요구한다.

[시험 실행 안내](../handoff/sol-development/05-test-runbook.md)의 관련 12전체파일을 사용한다.
로컬 lease/SQLite/fsync/서명 journal과 새 `/tmp` PostgreSQL/HTTP/CAS는 실제 실행하며,
immutable·host/CUDA·Kubernetes 현재성은 TEST model이다. 실제 클러스터 수용으로 계산하지 않는다.

## 다음 필수 작업

현재 기동 전 중단의 실행 종료·재실행 차단·자원/장치 재수용을 판정할 적격 최종 소비자에 연결한다.
원래 positive 기동 전 종료 근거와 현재 실행/자원 소유 경계를 함께 검증해야 하며,
빈 S1·Pod 부재·파일 차단·새 context 성공·서명만으로 이를 대신하지 않는다.
같은 후보를 공급해 실제 source 전용 검증·권한 철회·boot/장치 불일치·응답 유실/재시작을 수용하고,
기존 독립 중앙 결정·원자 회계/감사로 해당 보류만 처리한다. driver/reset/reboot를 반복하지 않는다.
그 뒤 같은 실행의 정상 비영 GPU·다중노드 P1 → 같은 설치 P2 → P3 복원·운영·고정 RC/전체 회귀를 마친다.
