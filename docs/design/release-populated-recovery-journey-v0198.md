# v0.198 installed populated-accounting recovery journey

2026-09-27 KST. [현재 상태](status.md),
[검증 기록](../evidence/release-populated-recovery-journey-v0198-2026-09-27.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 목적과 경계

v0.197은 동일 offline 설치에서 bootstrap DB를 실제 dump/restore했지만, 실행·회계 이력이 없는 DB를 populated
reconciliation으로 오인하지 않고 거절했다. 이번 변경은 상호 배타적인
`--run-populated-recovery-journey`를 추가한다. 설치된 API·CLI·worker가 기존 central admission,
`DurableFakeRuntime`, usage/release, ledger, Credit settlement를 통해 만든 **같은** 신규 `/tmp` DB를 그대로
read-only snapshot→custom `pg_dump`→custody→quarantine→별도 신규 `/tmp` DB `pg_restore`→handoff→
reconciliation에 전달한다. 별도 회계기나 임의 SQL seed를 추가하지 않는다.

populated 판정은 모든 위험 종류가 하나 이상이어야 한다는 뜻이 아니다. 정상 종료된 배포는 Unknown hold, open
interval, pending command, access lease, invocation, checkpoint가 모두 0일 수 있다. 따라서 실제 user spec,
closed usage interval과 ledger segment, published rate, priced usage, hold, balance period가 각각 존재하는지를
운영 graph 최소 조건으로 고정했다. 위험 종류는 존재할 때만 기존 immutable risk register에 남으며 0행을 만들기
위해 위험을 조작하지 않는다.

## 복원과 비활성 reconciliation

동일 설치 여정은 rate/binding/grant/4-scope budget/enforcement, read-only quote, 중앙 admission, Running,
API 재시작, cancel idempotency, `ReleaseVerified`, hold Released, Charge와 resource ledger를 먼저 확인한다. 그 DB의
snapshot과 dump를 후보 DB에 복원하고 source와 전체 table/sequence, ledger, Credit, balance가 같은지 확인한다.
candidate PostgreSQL을 중단·재시작한 뒤 handoff와 reconciliation bundle을 다시 검증한다.

현재 fixture의 restored risk item은 0개였다. 그래도 artifact6/anchor8은 합성이며 off-host custody, backup 의미,
current authority가 검증되지 않았으므로 reconciliation process gate는 `restore reconciliation remains pending`으로
닫혀 있어야 한다. `normal_process_start_allowed`, credential issuance, execution dispatch, Unknown release, GPU
physical return은 모두 false다. source fixture 회계 변경과 복구 verifier의 회계 변경0을 별도 필드로 기록한다.

## 검증 결과

새 여정 집중 16개와 복구·회계 관련 12파일 **150/150**을 통과했다(기존 deprecation warning2). 최신 수집은
246개 Python 시험 파일·4,835건이며 전체 suite를 이번 단계에서 실행한 것은 아니다. Ruff 전체와 format759파일,
mypy431 제품 소스, compileall, OpenAPI, requirement268/원본11 hash 설계 검사를 통과했다.

현재 소스에서 제품 wheel7개를 새로 빌드하고 기존 lock-bound dependency wheel31과 함께 source bridge 없이 새
venv에 완전 offline 설치했다. module7과 console entry point23을 확인한 뒤 위 여정을 완료했다. receipt는
`.local/release-populated-recovery-journey-v0198/receipt-final.json`, mode0600, SHA-256
`b67e9b4a664cdc8a6ded561a1e4c722668ded5182d40d0bd981cc9d040047614`다. 첫 offline 실행은 sandbox의 Unix
socket 차단으로 PostgreSQL 시작 전에 실패했고, 새 `/tmp` fixture만 허용한 로컬 실행에서 다시 통과했다.

이는 실제 user program, Kubernetes/LWS/Volcano/GPU, pilot host/systemd/journal, managed DB/WAL/RPO/RTO,
off-host backup, current authority, production accounting 또는 release candidate 수용이 아니다. 다음 로컬 티켓은
이 reconciliation을 기존 disposition/current-authority의 비활성 gate에 연결하는 것이다. 이어 전체 회귀를
실행하되, 실제 P1 source/fence·GPU와 P2 동일 배포 사용자 여정·P3 운영 복원 수용은 승인된 실제 대상에서 별도로
완료해야 한다.
