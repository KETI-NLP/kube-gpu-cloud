# v0.103 첫 팀 지원 범위·수용 시험 계획 계약

2026-09-21. [첫 팀 사용판 종료 기준](pilot-release-plan.md)의 P3-D0를 로컬에서 준비하는 계약이다.
[검증 기록](../evidence/pilot-release-acceptance-plan-2026-09-21.json)과 [현재 상태](status.md)를 함께 본다.
이 도구는 지원 수치나 선행 gate의 의미를 승인하지 않는다. 선언을 정규화·고정하고 수용 실행 전에 빠진 항목과
최소 시험 예산을 계산한다.

## 입력 계약

`gpu-platform-pilot-support-spec/v1`은 canonical envelope UUID와 revision, 다음 exact section을 가진다.

- `target`: tenant/team/project/user, worker/GPU node와 GPU/node, 대기 workload, 동시 training/serving group,
  training/serving node·rank GPU·최대시간, group당 invocation slot.
- `objectives`: API/invocation p95, state lag, ETA freshness, 권한 회수 시간.
- `retention`: source당/전체 raw bytes, raw와 audit 보존 시간.
- `recovery`: 목표 RPO/RTO.
- `test_budget`: 반복 수, training/serving group 실행 수, 장애 주입·upgrade·backup/restore 횟수,
  upgrade별 시간, 각 실행의 준비/정리 시간, GPU-second·wall-second·namespace 상한.
- `environment`: `ENV-01`부터 `ENV-11`까지 exact 집합. `resolved`는 실제 파일 경로와 SHA-256을 요구하고
  `unresolved`는 경로·해시를 금지한다.

수치는 양의 정수 또는 `null`이다. `null`은 미정 사실을 보존하며 자동 기본값으로 대체하지 않는다. 예상 밖 필드,
bool을 정수로 사용, 중복 JSON key, world/group writable·symlink·hardlink·비정규 파일과 잘못된 hash는 거부한다.

별도 `gpu-platform-pilot-gates/v1`은 `P1-O3`, `P1-V1`, `P1-V2`, `P2-D1`의 exact 상태를 받는다.
`accepted`는 evidence 파일과 hash를 요구하고 `blocked`는 증거를 주장할 수 없다. 이는 운영자가 제출한 gate assertion의
byte 무결성만 고정한다. 도구가 evidence의 GPU 의미·authority·실제 적용을 독립 검증하거나 서명 승인하지 않는다.

## plan과 최소 예산

plan은 모든 수치와 ENV가 정해지고 네 선행 gate가 accepted이며 현재 계약/용량/예산 제약을 만족할 때에만
`declared_ready_for_acceptance_run=true`를 낸다. 이름 그대로 선언상 시험 준비이며 제품 지원 수용이 아니다.
항상 `support_accepted=false`, `evidence_semantics_validated=false`다.

첫 release 후보 범위를 무제한으로 넓히지 않도록 training/serving은 정확히 두 node, rank당 GPU 최대1, training 최대60초,
serving 최대870초를 검사한다. project와 user는 전체 여정을 위해 각각 최소2이며, 선언한 동시 training+serving의
exclusive GPU 합이 node 용량을 넘거나 queue가 동시 group 합보다 작으면 blocker다. 이 수치는 확대 가능한 제품
요구의 상한이나 실제 GPU 추론 증거가 아니라 첫 배포 수용 시험을 유한하게 만드는 compiler 경계다. P1-V2가
accepted evidence로 별도 입력되지 않으면 준비 상태가 될 수 없다.

최소 정상/동시 실행 수는 workload 종류별 `(project 수 + 동시 group 수) × repetitions`이다. 고정 장애 종류는
권한 회수, deadline/drain, source Gap, DB 단절, worker 재시작, node 장애, engine 장애의 일곱 가지다.
각 반복에 upgrade와 backup/restore 한 번을 요구한다. GPU-second는 정상/동시 group의 node×rank GPU×최대시간에
더해 각 장애 실행을 training/serving 중 더 큰 group 상한으로 계산하고, 모든 workload/장애 실행의 선언된 준비·정리
시간에도 같은 GPU 수를 적용한다. wall-second는 이 실행들, upgrade별 선언 시간, restore별 RTO와 모든 실행의
준비·정리를 합친 최악의 순차 실행 값이다. 제공 예산이 하나라도 작으면 조용히 실행 수를 줄이지 않고 정확한 최소값
blocker를 반환한다.

## bundle·검증·경계

`acceptance-bundle`은 owner-private 새 directory에 정규화된 support spec, gate register, plan과 manifest를
O_EXCL·fsync로 만든다. manifest는 세 파일과 원본 spec/gate, resolved ENV와 accepted gate evidence의 path/hash를
고정한다. verifier는 exact 파일 집합, 모든 hash, 원본 재파싱 결과, ENV/gate pin 집합과 plan 재계산을 확인한다.
동시 생성은 한 writer만 성공한다. CLI 결과에는 입력 경로나 evidence 내용을 내보내지 않는다.

현재 저장소에는 운영자의 실제 support spec이나 gate register를 만들지 않았다. fixture의 완전한 선언과 synthetic
evidence는 계산/무결성 시험일 뿐이다. 실제 P1 allocation/fence/release, GPU 추론, P2 host account/systemd/backup,
ENV-01..11 결정이 없으므로 P3-D0은 부분 구현 상태다. bundle 생성은 DB·cluster·host·Credit·quota·호출 slot을
변경하지 않으며 P3-V1/V2나 RC를 완료로 올리지 않는다.
