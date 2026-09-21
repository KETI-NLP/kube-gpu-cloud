# v0.97 운영 초기 구성 계약

2026-09-21. P2-A1의 로컬 구현 계약이다. 기준은 v0.96/schema056이며 결과는
[검증 기록](../evidence/operating-bootstrap-2026-09-21.json)과 [현재 상태](status.md)를 따른다.

## 결정

최초 tenant와 관리자는 임의 HTTP 요청이 아니라 **DB owner가 API/worker를 정지한 상태에서 실행하는 offline
명령**으로만 만든다. `gpu-platform-bootstrap plan|apply`는 로컬 개발 fixture인
`gpu_platform.adapters.postgres.bootstrap.seed`와 별개다. `apply`는 schema migration을 자동 실행하지 않고
schema057이 이미 적용된 명시적 DB만 받는다. 운영 migration 주체·TLS·프로세스 순서는 P2-D1에서 확정한다.

입력 `operating-bootstrap-v1`은 배포마다 새로 생성한 UUID로 다음 graph 전체를 명시한다.

- tenant, 지정 policy administrator, 일반 principal과 provider-independent OIDC issuer/subject mapping
- team, project, manager/researcher membership
- pool/physical identity와 tenant/principal/team/project/pool/physical의 정확한 quota bucket
- 게시 가격 version, project별 workload kind binding, project wallet/current UTC period/초기 grant
- tenant/principal/team/project의 정확한 Credit budget와 영구 Credit enforcement 활성화
- revision 1의 user-workload policy와 명시 runtime agent/route 등록

가격·계정·기간·grant/posting·budget·enforcement는 새 회계기를 만들지 않고 기존 `Credits`,
`CreditManagement`, `CreditExecution` 경로를 같은 트랜잭션에서 호출한다. user-workload policy도 기존
`UserWorkloads.publish`를 사용한다. 초기 principal에는 로컬 token을 발급하지 않는다. `principals.token_hash`의
legacy NOT NULL 제약에는 무작위 256-bit 도달 불가능 verifier만 기록하며 원문·hash 모두 반환/로그하지 않는다.
agent는 운영자가 별도로 만든 credential의 SHA-256만 입력한다. P2-A2의 access/refresh credential 수명은 이
명령의 범위가 아니다.

## 원자성·반복·경합

canonical 입력의 SHA-256이 plan identity다. 적용은 bootstrap UUID와 tenant UUID advisory transaction lock을
정해진 순서로 잡고 한 PostgreSQL 트랜잭션에서 수행한다.

1. 같은 `bootstrap_id`, tenant, hash의 완료 receipt가 있으면 아무 row도 추가하지 않고 기존 완료 시각을
   반환한다.
2. tenant가 이미 있으나 정확한 receipt가 없으면 overwrite/adopt하지 않고 실패한다.
3. 같은 bootstrap/tenant의 다른 입력은 충돌한다. 다른 tenant도 principal/pool/agent/physical UUID나
   issuer+subject, namespace, credential hash의 전역 충돌을 공유할 수 없다.
4. 모든 row와 단일 `platform.bootstrap.offline` audit가 성공한 뒤 같은 트랜잭션에서
   `control.operating_bootstraps` receipt가 보인다. receipt/audit는 append-only다.
5. 중간 예외, 연결 종료 또는 audit/receipt 실패는 tenant부터 Credit posting까지 전부 rollback한다. 재시도는
   같은 입력 전체를 다시 적용한다. 부분 row를 SQL로 이어 붙이는 절차는 없다.

`plan`은 DB를 읽거나 쓰지 않고 hash와 entity count만 출력한다. DB URL, OIDC subject, agent token hash,
임의 검증 입력은 stdout/stderr에 출력하지 않는다. config/spec은 symlink가 아닌 owner-private regular file이고
4 MiB 이하이어야 한다. CLI 오류는 입력이나 DSN을 포함하지 않는 오류 종류만 낸다.

## 입력 불변 조건

- issuer는 HTTPS이며 OIDC claim은 principal mapping일 뿐 admin 권한을 만들지 않는다. 지정 administrator는
  입력에서 `policy_admin=true`이고 모든 초기 project의 manager여야 한다.
- 모든 principal은 최소 한 project membership을 갖는다. quota와 budget scope는 빠짐/중복 없이 정확히
  구성한다. 각 project에는 grant 하나가 있어야 한다.
- policy의 `container-v1`, `torchrun-v1`, `lws-v1` adapter마다 각각 `user-container`, `user-torchrun`,
  `user-lws` Credit binding이 있어야 하고 binding의 세 meter가 게시 rate에 존재해야 한다.
- user CPU/training agent는 route를 생략할 수 없다. route는 기존 portable contract로 검증하고 등록 pool을
  참조해야 한다. 등록은 실제 cluster readiness나 allocation/fence 권한 증거가 아니다.
- 정책 만료와 가격 적용 시각은 DB transaction time으로 다시 검사한다. UUID 상수/fixture token을 tenant 사이에
  복사하지 않는다.

## 운영 순서

API/worker를 중지하고 P2-D1에서 정한 migration 주체가 새 DB에 schema057을 적용한 뒤 owner-private 파일을
준비한다. config에는 `auth_mode=oidc-access-token`,
`bootstrap_authority=database-owner-offline-v1`, `database_url`, 실제 API 설정과 같은 `oidc.issuer`가 필요하다.
명세 issuer와 설정 issuer가 다르면 DB에 쓰기 전에 거부한다.

```bash
chmod 600 bootstrap-config.json operating-bootstrap.json
.venv/bin/gpu-platform-bootstrap plan --config bootstrap-config.json --spec operating-bootstrap.json
.venv/bin/gpu-platform-bootstrap apply --config bootstrap-config.json --spec operating-bootstrap.json
```

plan hash를 변경 승인 자료와 대조한 뒤 apply한다. 성공 응답의 `created=true`와 DB receipt/audit를 확인한다.
응답 유실은 같은 두 파일로 apply를 반복한다. 다른 파일을 만들어 맞추거나 기존 tenant row를 수정하지 않는다.

## 검증 범위와 미완료

새 `/tmp` PostgreSQL에서 빈 DB, 동시 apply, 정확한 replay, 변경 입력/기존 tenant 거부, 두 tenant 격리,
다섯 중간 지점 rollback 후 재시작, receipt 불변, CLI private file/비밀 비출력을 시험한다. 이는 로컬 DB
수용이며 실제 IdP, 실제 cluster/runtime readiness, DB TLS/backup, 운영 migration/process 배치는 검증하지 않았다.
등록 agent route나 합성 policy는 allocation/fence/release 권한이 아니며 Unknown quota/Credit/slot을 해제하지
않는다. 다음 티켓은 P2-A2 provider-independent CLI credential 획득·갱신·logout이고, 그 뒤 P2-D1 설치
프로세스다.
