# v0.197 installed-release package-to-recovery journey

2026-09-27 KST. [현재 상태](status.md),
[검증 기록](../evidence/release-installed-pilot-recovery-journey-v0197-2026-09-27.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 범위

v0.196의 동일 offline 설치는 격리 host root의 current host/service/health receipt에서 끝났다. 이번 변경은 상호
배타적인 `--run-pilot-recovery-journey`를 추가하고 기존 DB→process→host 여정을 선행한 뒤 기존 제품 계약만으로
journal acceptance→backup custody→restore quarantine→restore-drill handoff를 한 번에 실행한다. 새 회계기나
Unknown 해제 경로를 추가하지 않는다.

host의 current service와 API health SHA에 unit4의 bounded JSONL과 synthetic ENOSPC를 결합한다. export는 unit,
identifier, 단일 boot, 고유 cursor를 모두 포함하지만 실제 journald 원문이 아니므로
`real_host_journal_validated=false`다. custody에는 schema061 read-only DB snapshot, actual custom-format dump,
artifact6과 anchor8의 owner-private bytes를 넣는다. artifact와 anchor evidence는 합성이며 off-host 보관·의미를
주장하지 않는다.

완전 offline 설치 환경에는 개발용 `pgserver` Python package를 설치하지 않는다. 외부 verifier가 검토한 PostgreSQL
binary와 source fixture socket path만 helper에 전달한다. DB TLS/role 여정은 이미 verify-full로 별도 검증하고,
bundled `pg_dump`는 같은 신규 local fixture의 private Unix socket에서 실행한다. receipt의
`database_dump_transport=local-fixture-unix-socket`은 이를 managed DB backup과 구분한다.

## 실제 복원·재시작·실패

custom dump는 서로 다른 새 `/tmp` Unix-socket PostgreSQL의 `drill` DB에 `--no-owner --no-privileges`로 실제
복원한다. 기존 read-only verifier가 source snapshot과 candidate 전체 상태, ledger, Credit, balance를 대조한다.
handoff bundle을 만든 뒤 candidate server를 중단·재시작하고 bundle의 pinned credential와 DB 상태를 다시 검증한다.
마지막에는 candidate server를 정지하며 보존 DB는 열지 않는다.

의도적으로 불완전한 custody directory를 만들고 verifier 거절과 create의 `FileExistsError`를 확인한다. 기존 파일은
그대로 보존하고 새 destination에서 정상 bundle을 만든다. 이는 실패 directory를 자동 삭제하거나 덮어쓰지 않는
복구 경계다. 기존 계약의 tamper·8 writer 경쟁 시험도 관련 회귀에 포함했다.

bootstrap DB에는 tenant/bootstrap/Credit 최소 행만 있고 restore reconciliation이 요구하는 실행 graph 전체는 없다.
따라서 `require_populated_graph=true` snapshot은 `restore drill graph is incomplete`로, 기본 snapshot을 전달한
reconciliation bundle은 `populated restore database snapshot required`로 거절돼야 한다. 이 거절을 우회하기 위해
임의 SQL 행을 만들지 않는다. `reconciliation_bundle_created=false`와 모든 activation/Unknown/GPU 권한 false가
이번 성공 조건이다.

## 검증과 경계

완전 offline receipt는 dependency wheel31+제품 wheel7, module7, CLI23, schema061/role5, host process
preflight/start14, health acceptance3/TLS probe6을 선행했다. journal/custody/quarantine/handoff bundle을 각각 하나
만들었고 실제 dump/restore와 candidate restart 검증을 완료했다. 최종 receipt는 mode0600이며 SHA-256은
`4d03fb61d19e9df66ff423c6bc1ac5b53836f5a8722e29c2ffde437a17f349ff`다.

집중 시험은 **56/56**, 관련 11파일은 **161/161 통과**했고 기존 deprecation warning2건이 있다. 최신 전체 수집은
245파일·4,811건이며 이번 단계에서는 전체를 실행하지 않았다. ruff/format762, mypy431, compileall,
OpenAPI, design check를 통과했다.

첫 통합 실행은 sandbox가 `/tmp` PostgreSQL socket을 막아 환경 실패로 분리했다. 다음 실행은 fixture TLS proxy와
bundled 구형 `pg_dump`의 TLS 호환 실패를 탐지했다. DB TLS 수용을 낮추지 않고 dump만 같은 fixture의 private Unix
socket으로 분리하고 transport를 영수증에 명시했다. 첫 offline 성공 실행은 상대 output을 안전 규칙이 거부해
절대 owner-private output으로 전체 여정을 다시 실행했다.

실제 host systemd/journald, UID credential isolation, managed DB/provider backup, WAL/operational RPO/RTO, off-host
custody, 외부 artifact 의미, current authority/two-stage activation, 실제 cluster/GPU와 production accounting은
검증하지 않았다. 다음 로컬 작업은 실제 사용자/회계 graph를 같은 설치에서 만든 뒤 populated reconciliation과
disposition/current-authority gate를 연결하는 것이다. 실제 승인 입력이 오면 합성 evidence를 실제로 승격하지 않고
그 대상에서 동일 chain을 별도 수용한다.
