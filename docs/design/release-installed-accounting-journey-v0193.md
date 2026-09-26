# v0.193 installed-release Credit and settlement journey

2026-09-27 KST. [현재 상태](status.md),
[검증 기록](../evidence/release-installed-accounting-journey-v0193-2026-09-27.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 범위

v0.192는 완전 offline 설치물의 DB/API/CLI/worker가 정책→사용자 draft→취소·재시작을 수행했지만 Credit hold와
원장은 의도적으로 만들지 않았다. 이번 변경은 같은 verifier에 별도 `--run-execution-journey` 깊이를 추가한다.
기본 install smoke와 v0.192 user journey 계약은 유지하고, execution depth는 complete dependency wheelhouse에서만
명시적으로 선택할 수 있다. 두 journey flag를 동시에 주면 실행 전에 실패한다.

새 depth는 동일한 새 `/tmp` PostgreSQL과 설치된 console entry point만 사용해 다음을 수행한다.

1. 운영자가 rate version과 project binding, 내부 Credit grant, tenant/principal/team/project budget을 게시하고
   enforcement를 켠다. 사용자는 read-only quote를 확인한다.
2. 등록 agent가 없는 실제 `user-workload:start`는 실패해야 하며 draft는 `AwaitingAdmission`, reservation과
   execution은 false로 남아야 한다. local fake runtime으로 사용자 실행을 우회하지 않는다.
3. 별도의 기존 trial workload를 제출하고 설치된 worker `--once`를 서로 다른 process로 실행한다. local profile의
   `DurableFakeRuntime`이 **명시적인 모의 allocation**을 만들며 실제 argv/image/user program은 실행하지 않는다.
4. Running 상태에서 progress/ETA의 `missing-report`와 `affects_accounting=false`, `affects_deadline=false`, Bound
   reservation과 Consuming hold를 확인한다. API를 재시작한 뒤 같은 Running 상태가 DB에서 복구돼야 한다.
5. CLI 취소와 같은 idempotency key replay 뒤 별도 worker가 기존 중앙 release/settlement UoW를 수행한다.
   최종 상태는 Finished/Cancelled/ReleaseVerified이고 hold Released, 활성 reservation 0, Charge 1개와 기존
   resource ledger가 있어야 한다.
6. 정산 뒤 worker를 다시 실행하고 usage, Credit entries, hold/ledger snapshot이 변하지 않는지 확인한다.

새 회계 service나 SQL write 경로는 없다. 검증기의 SQL은 설치된 psycopg로 count/sum/state만 읽으며 모든 mutation은
공개 API와 기존 worker/UoW가 수행한다. receipt에는 DSN, token, workload ID, 금액 원문이나 private argv를 넣지 않는다.

## 경계

이 결과는 P2 동일 설치에서 기존 중앙 Credit/원장 연결을 확인한 **로컬 fixture 수용**이다. fixture Credit과 원장은
실제로 변경되므로 `fixture_accounting_mutated=true`이고 production accounting은 false다. 모의 runtime 이름과
`live_user_program_executed=false`, `gpu_execution_attempted=false`를 receipt에 고정한다.

API 404·취소·fake allocation을 물리 GPU 반환, user agent, Kubernetes, NRI, LWS/Volcano, fence 또는 P1 source로
해석하지 않는다. progress/ETA도 회계나 deadline 권한이 아니다. 실제 사용자 프로그램, registered agent, 제한
kubeconfig, OIDC, pilot TLS host/managed DB, backup/restore와 P3 RC는 미수용이다. 보존35DB와 live cluster/host는
접촉하지 않았다.

## 시험과 다음 단계

신규/확장 시험은 **39/39**, release/install·Credit·CPU agent 경계·progress/ETA·사용자 submission·실제 HTTP
process 관련 묶음은 새 `/tmp` PostgreSQL에서 **155/155 통과**했다. 최신 전체 수집은 239파일·4,745건이며 전체
4,745건을 이번 단계에서 실행한 것은 아니다. 최근 전체 실행 기준은 v0.189의 4,706/4,706이다.

완전 offline 실제 실행은 dependency31+제품7 설치, dependency check, module7, CLI23 뒤 API restart 2회와 worker process
6회를 포함한 위 여정을 통과했다. 초안 receipt가 fixture accounting mutation을 false로 상속한 모순을 검토에서
찾아 fixture/production 필드를 분리하고 최종 artifact와 시험을 다시 실행했다.

다음 독립 로컬 티켓은 같은 offline 설치물로 pilot TLS와 process별 DB role을 사용한
`migrate→database-owner bootstrap→check`를 수행해 P2-D1 package→pilot 구성 경계를 닫는 것이다. 실제 전용
agent/cluster/managed DB 입력이 제공되면 P1-O3/P1-V1 authority→동일 user LWS 정산과 P1-V2 GPU를 우선한다.
