# 사고 유지보수의 사전 고정·커널 전환 원문·독립 검토

2026-11-04 · 기반 `5f1b13ff` · v0.829 후속 / schema067 유지.
[이전 장치 기준](incident-device-scope.md) · [사고 정책](lost-evidence-incident-intake.md).
[최종 검증](../evidence/incident-maintenance-history-2026-11-04.json).

후속 [단회 정상 재부팅 제어](incident-reboot-control.md)에서 실제 실행기의 로컬 구현과
실패/경쟁/재시작 시험을 추가했다. 아래 실행기 미구현 표기는 이 증분 당시의 이력이다.
후속 구현도 실제 공급·reboot·driver 재수용·중앙 사고 회계를 수용한 것은 아니다.

## 이번 구현과 주장 범위

원래 제어 graph가 없는 과거 실행을 새 Owned 객체에 채택하지 않는다. 별도 사고 유지보수의
사전 신원과 journal prefix를 고정하고, 같은 호스트·장치에서 다른 실제 kernel boot를 관측한
원문을 연결하는 경로를 구현했다. 이 커널 수명 경계는 뒤이은 사고 심사의 입력이지, 현재
GPU 소유권 회수·모든 재실행 경로 차단·물리 반환·정상 사용량 정산의 대체 증거가 아니다.

`Prepared → KernelTransitionsRetained → KernelTransitionsReviewed`는 기존 불변
`serving_group_events`/operations/감사를 사용한다. 새 DB/table/회계기나 정상 정산 우회는 없다.
모든 단계에서 기존 execution/fencing/device-reaccepted/historical-usage/physical-return/
reservation/credit/settlement 권한은 false다. 기존 Unknown·예약·보류·원장도 바꾸지 않는다.

노드 코드가 실제 reboot/service stop/GPU reset을 자동 실행하지 않는 것은 의도적인 경계다.
`MaintenanceDispatch`는 중앙 영수증에 결속된 **내구 실행 의도**이지 하드웨어 실행 성공이 아니다.
실제 유지보수 실행기·현재 quarantine/driver 재수용·중앙 사고 결정/원자 회계는 아직 남아 있다.

## 사전 고정과 현재성

관리자는 원래 사고 UUID·전체 요청 SHA·현재 plan/CAS·영향 계획 SHA와 rank순 checkpoint를 제출한다.
각 checkpoint는 같은 incident/request/cluster/node/before-boot/device 집합을 scope로 하는
`incident-kernel-epoch-maintenance/v1` signed journal의 정확한 첫 원문이다.
기존 현재 operational-release source의 공개 키를 잠금 아래 읽어 서명을 대조한다.
source 등록만으로 커널 사실을 인증하지 않는다. 실제 운영 적용은 해당 source 키와 검증된
노드 설치/생산자의 결속을 확인해야 하며, 테스트 key나 caller flag는 그 신뢰를 대신하지 않는다.

등록된 모든 rank를 정확히 포함하고 장치 UUID가 rank 간 중복되지 않아야 한다. 중앙은 원래
before 원문·head·signer·source 세대와 유지보수 ID를 부작용 전에 불변 보존한다.
이후 외부 유지보수 전 노드 `arm`은 현재 관리자 조회를 두 번 수행하고 같은 before snapshot,
중앙 영수증 전체 SHA·원래 head에 결속된 두 번째 journal 기록을 먼저 commit한다.
이 기록이 있으면 응답 유실/재시작 뒤 자동으로 arm을 반복하지 않는다.

현재성 조회의 `maintenance_current`는 해당 보존 자료와 현재 중앙 대상의 일치 여부일 뿐
하드웨어 권한이 아니다. 멱등 replay는 현재 관리자 인증 뒤 역사 영수증만 반환한다.
유지보수 pin 이후 사고 재계획으로 대상이나 의도를 옮길 수 없다. 일부 실행 여부가 불명인
사전 pin을 삭제/재발급해 복구하는 기능도 제공하지 않는다.

## 실제 호스트 생산자와 내구성

`gpu_platform_agent.incident_maintenance`는 기존 `SignedDispatchJournal`의 단일 writer,
private scope/key 결속, SQLite EXTRA 동기화, 불변 원문, 전체 서명 replay와 재개를 재사용한다.
키는 노드의 private 파일에서 읽고 stdout/내보낸 journal에 포함하지 않는다. JSON export는
기존 `write_new`의 파일·디렉터리 fsync/원자 publish·덮어쓰기 거절을 사용한다.

호스트 snapshot은 고정 proc 경로에서 실제 kernel boot, machine-id의 SHA, PID1 executable
SHA·start tick, 자기 thread와 PID1의 mount/PID/user namespace·root 일치, NVIDIA proc UUID/PCI와
실제 char device major/minor를 읽는다. PID1 및 boot를 전후 재검사한다. GPU API·compute·reset,
커널 program/hook, source 키 export나 임의 프로세스 제어를 수행하지 않는다.
Spark의 실제 PID1 시작 tick 0은 유효하며 음수/누락은 거절한다. 이를 부재나 종료로 해석하지 않는다.

재시작 후 `after`는 원래 journal을 연장한다. 같은 boot, 다른 machine/device/PCI/major/minor,
없는 Dispatch, 다른 중앙 영수증, 재서명으로 바뀐 before prefix는 거절한다.
서명 순서는 wall-clock이 아니라 원래 sequence/head로 검증한다. 늦은 timestamp나 새 source만으로
커널 전환을 만들지 않으며 원래 사용량·시작/종료 시각을 복원하지 않는다.

## 공식 도구

| 작업 | API suffix | `gpuctl serving` 명령 |
| --- | --- | --- |
| 현재 자료 조회 | `/incident/maintenance` GET | `incident-maintenance ID` |
| 사전 pin | 같은 경로 POST | `incident-maintenance-prepare ID INPUT --revision N --key KEY` |
| 전환 원문 보존 | 같은 경로 `:observe` POST | `incident-maintenance-observe ID INPUT --revision N --key KEY` |
| 독립 검토 | 같은 경로 `:review` POST | `incident-maintenance-review ID INPUT --revision N --key KEY` |

API prefix는 `/api/v1/user-serving-deployments/{id}`다. 입력은 공용 typed 계약을 사용하고
If-Match·Idempotency-Key 및 현재 관리자 권한을 요구한다. observe는 source/boot 변화만 허용하고
예약/hold·명령·다른 실행 사건 변경은 거절한다. 현재 source 쌍의 장치와 post-boot도 대조한다.
review는 원래 요청자·모든 재계획자·유지보수 접수/관측 기여자와 다른 현재 관리자를 요구한다.
원래 기여자의 권한 철회가 심사 분리를 우회하게 만들지 않는다. 사건·감사·멱등 기록은 한 transaction이다.

노드는 설치된 Python에서 `python -m gpu_platform_agent.incident_maintenance`로 실행한다.
stage는 `before`, `arm`, `after`, `status`이며 `--directory`, `--binding`, `--key-file`,
`--output`은 절대 경로다. 최초 before만 `--create`를 사용한다.
arm은 `--deployment-id`, `--server`, `--token-file`과 HTTPS의 `--ca-file`/`--ca-sha256`,
필요하면 `--connect-address`를 사용한다. 기존 fixed-origin/pinned-CA/no-redirect transport를
재사용하며 ingest bearer가 아닌 현재 operator 자격이 필요하다. status는 역사 조회다.
새 모듈의 실제 pilot 설치나 이 명령에 의한 실제 journal 생성은 이번에 수행하지 않았다.

## 실제 읽기 검사와 유지보수 영향

기존 helper 두 개의 UID/node/boot/현재 자격을 대조한 뒤 공개 코드만 자기 Python 메모리에서
읽기 검사했다. 같은 user namespace는 확인만 하고 자기 프로세스만 PID1 mount/PID namespace로
진입했다. 양 노드에서 최종 같은 source의 native snapshot을 수용했다. 키/journal 접근이나
source/DB 쓰기, GPU 호출, 서비스 중지, reboot는 없다. 실제 kernel 전환을 수행한 증거도 아니다.
첫 same-user namespace 재진입 EINVAL과 Spark tick 0 거절은 별도 실패 자료로 보존했다.

실제 GET-only 배치 조사에서는 노드3 Ready, Pod122, PVC10·Longhorn10개를 확인했다.
control-plane/etcd는 workstation2이며 workstation1은 현재 worker다. 보존 pilot5개의
PostgreSQL·archive/API와 Longhorn attached volume10개는 모두 workstation1에 있다.
volume은 replicas3/healthy였으나 instance-manager PDB3개는 disruptionsAllowed0이다.
Rancher는 workstation2와 Spark에 각각2 Pod가 배치돼 있었다. 이 자료는 유지보수 영향이며
Rancher 이전·PDB 강제 우회·과거 pilot 중단/삭제의 근거가 아니다.

따라서 실제 reboot를 할 경우 두 GPU 노드를 동시에 중단하지 않고 workstation2를 보존하며,
workstation1의 보존 DB5/원문10volume 영향·백업/복구 가능성을 먼저 다뤄야 한다.
현재 관측만으로 backup 완료나 RPO/RTO를 주장하지 않는다. 영향 계획 SHA는 내용 고정용이며
그 SHA 하나가 기존 승인 밖의 서비스 중단을 허가하지 않는다.

## 최종 시험과 보존 감사

같은 최종 source의 관련6전체파일은 **170수집/170실행/170통과**, 신규 유지보수36개이며
실패/오류/skip/중복0이다. 별도 수집/JUnit의 정확 ID·전후 제품/TEST17 SHA·원래 runner/pytest
exit0을 확인했다. pytest433.79초/수집 포함 runner439.57036851200974초·기존 폐기 예정 경고2건이다.
준비/서명·scope/권한/CAS·동시 요청·재서명 prefix 변조·다른 장치/host/boot 거절·키 비노출·
단일 writer·Dispatch commit 응답 유실/재개·단계별 감사 실패 원복과 기존 운영 심사/journal을 검증했다.
양성 kernel 전환과 source 회전은 합성 TEST이며 실제 reboot/반환 수용이 아니다.

전체는 **35,129수집만/전수 실행·통과0**이다. 이전35,093 ID를 모두 보존하고 새36 ID를 대조했다.
최종 고정 전22통과, subset8/9통과, CLI fixture의 group-write 입력 거절1실패는 합산하지 않는다.
해당 fixture 입력만0644로 고쳤고 제품의 private/pinned 파일 보안 검사는 유지했다.
Ruff/format12파일·mypy11파일을 통과했다. 새 `/tmp` PG만 사용했고 fixture 종료·보존35DB
비기동, SQL001..067/uv.lock 미변경, baseline SQL53·동결45·원본11과 원래/내구 복사92 SHA쌍을 확인했다.

비공개 audit30참조/17source SHA는
`e2d9e7707a9e359637d459963010bd3098a41fe22f257c7665d6bc59b7592e89`다.
시험/실제 읽기 원문은 backup 볼륨의 private 경로에 보존하고 자격이나 source 키는 반출/커밋하지 않는다.

## 남은 필수 구현

이번에 추가한 커널 전환 원문/검토와 최종 자원 반환을 구분한다. 다음은 기존 quarantine과
구세대 재실행 거절, 명시적 유지보수 제어, 현재 driver/runtime 장치 소유권 재수용을 연결하고
독립 최종 심사·기존 중앙 운영 부담/hold·quota 원자 처리를 완성하는 것이다.

중앙 연결 시 기존 `ServingMeteringService.settle`에 가짜 rank report/구간을 넣지 않는다.
그 경로는 측정 원장 기록을 전제로 한다. 사고 종결에도 기존 `Policy.lock_reservation`/`release`의
정렬 bucket 잠금·단일 반환과 `CreditExecution.sync`의 미종료 interval 거절을 유지해야 한다.
`CreditExecution.uncertain`의 다른 Unknown hold·이전 기간 부채 검사는 전역 해제하지 않는다.
현재 attempt release-state 계약은 정상 `ReleaseVerified`와 `ReleaseUnknown` 등을 구분하므로
사고 전용 종결을 표현할 새 projection이 필요하면 SQL067 뒤의 append migration에서 명시한다.
이번 증분에서는 그 projection/회계나 migration을 추가하지 않았다.

이후 같은 장치의 새 실제 GPU·비영 정상 정산/다중노드 → 같은 설치 P2 → P3/RC로 진행한다.
이미 완료한 장치 조사·소스 회전·설치·전체 시험을 반복 gate로 삼지 않는다.
