# v0.111 pilot host unit·credential materialization 계약

2026-09-21. v0.102/schema057 process별 bundle을 host target에 연결하는 P2-D1 로컬 묶음이다.
[검증 기록](../evidence/pilot-host-materialization-2026-09-21.json)과 [현재 상태](status.md)를 함께 본다.
개발 호스트의 실제 `/etc`, systemd daemon, account, service를 변경하거나 수용한 기록은 아니다.

## 대상과 승인 경계

`host-install-plan`은 검증된 bundle v2와 target의 `etc/passwd`, `etc/group`, `etc/systemd/system`,
`etc/credstore`, `var/lib/gpu-platform`을 읽어 적용 가능성만 계산한다. 네 runtime account는 서로 다른 양의
UID/GID, nologin/false shell, `/nonexistent` 또는 `/var/empty/*` home, supplementary group 없음이어야 한다.
plan은 파일을 쓰거나 service manager에 접촉하지 않는다.

mutation 명령은 `--execute`가 없으면 거부한다. target `/`에는 EUID 0도 필요하다. 이번 검증은 현재 사용자 소유
mode0700 격리 root만 사용했다. 실제 `/` 실행은 account 생성 절차, root 권한, 대상 host 승인, 현재 bundle/config,
영향과 rollback 검토를 별도로 만족해야 한다. 이 계약은 account를 생성·수정하거나 daemon-reload/enable/start/stop을
수행하지 않는다.

## 내구 상태와 파일 적용

`init-host-install-root`는 target의 `var/lib/gpu-platform/host-install`에 deployment/schema marker,
append-only hash-chain event, transaction 디렉터리를 만든다. `apply-host-release`는 다음을 하나의 operation UUID와
request SHA에 묶는다.

- source bundle, 외부 credential source SHA, deployment/schema를 기존 v2 verifier로 다시 검사한다.
- 현재 passwd/group 원문 SHA와 해석된 네 account의 이름·UID/GID·home·shell을 intent/receipt에 고정한다.
- unit 네 개는 `0644`, source별 credential copy는 `0600`으로 원자 replace하고 각 bytes SHA를 기록한다.
- 이전에 이 installer가 관리한 credential만 새 exact set에서 빠질 때 제거한다. 신규 경로의 기존 파일은 unmanaged
  collision으로 거부한다.
- receipt는 `accounts_resolved`, `credentials_materialized`, `units_materialized`만 true로 한다.
  `service_manager_contacted`, `services_started`, `health_validated`는 항상 false다.

state/event/intent/receipt와 private credential은 owner/root 소유, symlink 없는 bounded regular file 및 exact
필드·layout이어야 한다. event sequence/file SHA/previous SHA/deployment/operation/request를 재검사한다. 실제 target
파일은 receipt SHA와 mode, 현재 passwd/group 및 account 해석과 다시 일치해야 한다. CLI 결과에는 target/source
path나 secret bytes가 없다.

## 재시작·CAS·rollback

intent 전 준비, copy 전 intent, 일부 copy, 전체 file 적용, receipt 기록 뒤 중단을 `recover-host-install`이 처리한다.
target을 바꾸기 전의 불완전 준비는 exact private layout만 안전하게 폐기해 같은 operation 재시도를 허용하고, 내구
intent 이후는 forward-complete한다. intent의 요청 binding, account, staged exact set, 제거 목록, transaction 이름이나
bytes가 바뀌면 fail closed한다. 적용 뒤 event 기록 전에 중단해도 receipt를 다시 확인하고 event를 한 번만 추가한다.

한 target에는 directory lock을 사용한다. `expected-current` CAS가 맞는 writer 하나만 다음 bundle을 적용한다.
같은 operation/request의 ACK 유실 재전송은 그 operation이 여전히 current일 때 같은 receipt를 반환하며, 다른 request나
이미 후속 release가 current인 stale replay는 거부한다. rollback은 보존된 이전 reviewed bundle을 새 operation과 현재
SHA CAS로 다시 적용하는 것이며 account database나 credential source가 바뀌었으면 진행하지 않는다.

## 검증 수준과 남은 D1

신규 17개와 확대 관련 91개를 새 `/tmp` PostgreSQL 또는 격리 filesystem fixture에서 통과했다. account 오류와
unmanaged collision, intent/partial-copy/files/receipt 중단, durable 원문 변조, 8동시 writer 성공1회, replay/rollback,
CLI execute gate와 비밀 비노출을 포함한다. 전체 3,975개는 수집만 했고 실행 성공으로 세지 않는다.

실제 host account/UID/GID, `/etc/credstore` owner/access, systemd daemon-reload/enable/start, process별 다른 credential
접근 거부, readiness/health/log, restart와 실제 rollback은 미실행이다. 공유 observation archive ownership/backup,
managed DB/archive backup·restore, gateway/access와 live cluster 대조도 남는다. unit/credential bytes가 target에 있다는
사실은 service 실행, DB 준비, GPU 반환/fence, 원장/Credit 정산 권한이 아니다. Unknown reservation·Credit·slot을
변경하는 경로와 새 회계기는 추가하지 않았다.
