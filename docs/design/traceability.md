# 요구사항 → 설계 → 구현 티켓 → 검증 추적표

v0.117 후속: **[SIGTERM 중단 보강](../evidence/pilot-local-restore-cancellation-2026-09-22.json)**은
임시 DB 기동 반환 직전·복원 중 중단의 server/자식 정리와 재시작을 확인한다. SIGKILL·운영 복원 수용은 아니다.

v0.117: **[disposable PostgreSQL 복원 실행](pilot-local-restore-execution.md)은 지정 dump를 새 `/tmp` DB에 실제
pg_restore하고 기존 custody/quarantine/read-only audit와 연결한다. 개발 fixture 실행이며 운영 출처/권한은 아니다.**

| v0.117 요구 | 구현 | 검증 기준 |
| --- | --- | --- |
| exact source·격리 | `isolated_restore_drill._sources`, `_local_fixture_dump` | custody/quarantine path/SHA·owner-private `/tmp` dump, wrong source/변조 거부 |
| 실제 local restore | `execute_local_restore` | fresh Unix socket cluster·drill DB, 동일 dump 전후 SHA, pg_restore0와 기존 v0.116 DB audit |
| 자원·실패 경계 | 명시 dump/temp/time 예산·새 출력 O_EXCL | 잘못된 dump·작은 예산·기존 출력 실패 시 성공 기록0, 임시 cluster 정리 |
| 권한 구분 | local-only receipt의 모든 운영 검증/활성화 flag false | 로컬 시간·합성 외부 자료를 운영 RTO, authority, release로 승격하지 않음 |

v0.116: **[pilot restore drill handoff](pilot-restore-drill-handoff.md)이 v0.115 custody를 기존 quarantine 및
read-only DB snapshot verifier에 결합한다. 실제 dump 복원 출처·운영 활성화 수용은 아니다.**

| v0.116 요구 | 구현 | 검증 기준 |
| --- | --- | --- |
| 정확한 custody→quarantine | `deployment_restore_drill._compile` | pinned backup path/SHA, backup/deployment 신원, 외부 원문 drift 재검증 |
| 후보 DB 상태·회계 | 기존 `verify_restored_database` 재사용 | repeatable-read/read-only schema057 table/sequence·ledger/Credit/balance 일치, 후보 drift 거부 |
| 내구 인계 | `restore_drill_handoff_bundle`, `verify_restore_drill_handoff_bundle` | private O_EXCL/fsync, source/credential/output 변조·중단·8동시 writer·CLI redaction |
| 의미 분리 | dump provenance/RPO/RTO/current authority/활성화 false | 동일 dump의 새 `/tmp` DB 실제 복원도 운영 권한으로 승격하지 않음 |

v0.115: **[pilot backup custody](pilot-backup-custody.md)이 명시 provider·operator 책임/RPO·RTO 정책과 기존
schema057 backup manifest·restore-quarantine/DB audit 경로를 연결한다. 운영 backup/복원 수용은 아니다.**

| v0.115 요구 | 구현 | 검증 기준 |
| --- | --- | --- |
| 책임·목표 | `deployment_backup._compile` | 다섯 책임, RPO/RTO/주기/보존 명시, 주기·declared lag 경계 거부 |
| 기존 복원 재사용 | `restore_database_audit._validate_snapshot`, `restore_quarantine._normalize_backup` | exact schema/ledger/Credit, dump·artifact6·anchor8 SHA, 기존 quarantine 직접 인계 |
| private 불변 인계 | `backup_custody_bundle`, `verify_backup_custody_bundle` | 0600 source·O_EXCL/fsync, source/bundle tamper·동시 writer·재검증 |
| 의미 제한 | 모든 실제 RPO/RTO/off-host/dump-match/활성화 flag false | 새 `/tmp` DB 동일 dump restore fixture와 합성 archive를 운영 권한으로 승격하지 않음 |

v0.114: **[pilot journal 운영 계약](pilot-journal-operations.md)이 current service/API health와 namespace 정책,
bounded redaction scan·합성 ENOSPC 무변경 증거를 불변 bundle로 결합한다. 실제 journald 수용은 아니다.**

| v0.114 요구 | 구현 | 검증 기준 |
| --- | --- | --- |
| process log 신원 | unit `LogNamespace`·고유 `SyslogIdentifier` | unit4 exact identity와 journal stdout/stderr, systemd 정적 검증 |
| 명시 보존 상한 | `deployment_journal._policy`, `_render_policy` | operator UUID/revision·persistent/size/retention/rate/record 값, 모순/미확정 거부 |
| bounded redaction | `_export`, current credential source 재검사 | unit4/single boot/unique cursor, credential 원문/path·고위험 syntax 누출 거부 |
| disk-full 경계 | `_fault`, immutable acceptance bundle | ENOSPC 전후 active 동일/restart0, 회계/Unknown/GPU side effect0, source/current drift 거부 |
| 실제 의미 제한 | synthetic-only evidence와 `real_host_journal_validated=false` | root 문서/real 표기 승격 거부, 실제 host/journald 변경0 |

v0.113: **[pilot API health acceptance](pilot-api-health-acceptance.md)이 current materialization/config/service receipt와
pinned HTTPS `/health/live`·`/health/ready`를 CAS·내구 receipt로 결합한다. localhost TLS 검증이며 실제 host 수용은 아니다.**

| v0.113 요구 | 구현 | 검증 기준 |
| --- | --- | --- |
| current binding | `deployment_health._bindings`, host receipt source config SHA | materialization/config/service receipt drift는 network 전 거부 |
| pinned transport | `PinnedTLSAPIHealthProbe` | TLS1.2+, request 전 leaf DER pin, bounded exact HTTP/JSON |
| crash/CAS | health intent/event/success/failure receipt | success/failure 중단 복구, 8 writer1회, replay/conflict |
| 의미 제한 | receipt의 API/cluster/GPU flag 분리 | API readiness만 true, cluster·physical return은 false |

v0.112: **[pilot service reconcile](pilot-service-reconcile.md)이 v0.111 current materialization을 내구 service
lifecycle에 연결한다.** fake manager의 상태 기계 검증이며 실제 systemd/health 운영 수용은 아니다.

| v0.112 요구 | 구현 | 검증 기준 |
| --- | --- | --- |
| current binding | host lock 아래 account/unit/credential·materialization SHA 재검사 | host/intent/unit drift와 stale expected-current 거부 |
| lifecycle | reverse stop→daemon-reload→ordered enable/start→unit state/fragment health | 정확한 순서, loaded/enabled/active/running/result/status/SHA 불일치 거부 |
| 중단 복구 | owner-private intent·success/failure receipt·append-only hash-chain event | intent/stop/reload/partial-start/양 receipt/event 중단 복구, manager 중복 호출 제한 |
| 실패·rollback | 전 unit safe-stop, first-install disable, current=null·previous healthy 보존 | failure/health 오류, reviewed 재-materialization 뒤 rollback, 반환/해제 추정0 |
| 운영 경계 | real adapter `/`·EUID0·trusted systemctl, API/cluster readiness false | 격리 CLI mutation 거부, 실제 systemd/host/cluster/회계 변경0 |

아래는 이전 단계 기록이다.

v0.111: **[pilot host materialization](pilot-host-materialization.md)이 process별 v2 bundle을 target의 local account와
unit/credential 파일에 연결한다.** 격리 root 검증이며 실제 systemd service 수용은 아니다.

| v0.111 요구 | 구현 | 검증 기준 |
| --- | --- | --- |
| account resolution | target passwd/group 원문 SHA와 runtime4 이름·UID/GID·home·shell pin | distinct positive UID/GID, locked shell/home, supplementary group·DB drift 거부 |
| credential 최소 적용 | 기존 v2 verifier의 exact source bytes를 ID별 `/etc/credstore`0600 copy | source/stage/target SHA·mode 변조와 unmanaged collision 거부, 비밀/path 출력0 |
| 내구 host apply | deployment marker, 준비 단계, request-bound intent, versioned hash-chain event/current receipt | pre-intent 안전 폐기·intent 이후 forward recovery, durable 원문/layout 변조 거부 |
| 멱등·rollback | explicit execute/real-root EUID, directory lock, expected-current CAS·operation replay | 8동시 writer1회, conflict/stale replay 거부, reviewed prior bundle 재적용 |
| 운영 경계 | account/systemd 생성·daemon contact/start/health·DB/cluster/accounting 없음 | 세 runtime flag false, 실제 `/`·host/service 변경0, Unknown/Credit/release 변경0 |

아래는 이전 단계 기록이다.

v0.107: **[복원 reconciliation receipt](restore-reconciliation.md)가 외부 anchor bundle과 populated DB 위험을
같은 비활성 receipt로 결합한다.** 파일/SHA 결합이며 실제 처리 의미나 process 활성화 수용은 아니다.

| v0.107 요구 | 구현 | 검증 기준 |
| --- | --- | --- |
| 원본 동시 재검증 | quarantine bundle + current/historical DB snapshot + live read-only DB | artifact/anchor/snapshot/DB drift와 빈 current snapshot 거부 |
| 위험 보존 | restored risk8종 count와 고정 required action의 Pending register | credential/lease/command/slot/Unknown 삭제·재전송·해제0 |
| 불변 receipt | owner-private exact file5+manifest, source 재계산 verifier | file/source tamper 실패, 8동시 writer1회, current·upgrade 양 분기 |
| 의미 경계 | external·DB restore binding·credential handling semantic validity 분리 | exact anchor/회계 일치에도 세 semantic flag false |
| process 경계 | 모든 입력 재검증 후 의도적으로 실패하는 gate | process/issuance/dispatch/Unknown release false, cluster/host/DB 변경0 |

아래는 이전 단계 기록이다.

v0.106: **[schema053→057 복원 upgrade drill](restore-database-upgrade.md)을 실제 임시 PostgreSQL
dump/restore와 기존 migrator로 검증했다.** 합성 historical DB이며 운영 backup이나 활성화 수용은 아니다.

| v0.106 요구 | 구현 | 검증 기준 |
| --- | --- | --- |
| exact historical source | SQL001..053 이름/checksum·populated graph read-only snapshot | current/빈 graph/checksum drift 거부, source table·sequence/state SHA pin |
| 중단·경합 재개 | 기존 transaction/advisory-lock migrator만 사용 | 054-only 불완전 거부, migrator2개 동시 055..057 완결 |
| 멱등·불변 보존 | 두 번째 migrate 무효과, historical object/회계/risk exact 비교 | existing table·sequence·ledger/Credit/balance/Unknown 동일, 이력 삭제 거부 |
| 권한 비생성 | 054..057 exact 새 object와 empty table8개 allowlist | 새 runtime/bootstrap 행·예상 밖 object·snapshot/DB drift fail closed |
| 운영 경계 | 검증 성공도 restore quarantine 유지 | process/issuance/dispatch/Unknown release false, cluster/host 변경0 |

아래는 이전 단계 기록이다.

v0.105: **[populated DB 복원·회계 재대조](restore-database-audit.md)를 실제 임시 PostgreSQL dump/restore로
검증했다.** current-schema local drill이며 운영 복구나 process 활성화 수용은 아니다.

| v0.105 요구 | 구현 | 검증 기준 |
| --- | --- | --- |
| 연결 graph 복원 | OIDC/spec/command/open·closed usage/Unknown hold/backend/slot/lease/raw/checkpoint exact 지문 | 모든 범주 populated, 실제 pg_dump/pg_restore 뒤 table·sequence state 동일 |
| 원장·Credit 재대조 | 기존 month segmentation·rate selection/pricing/rounding으로 read-only 재계산 | ledger/price/posting/hold/balance 일치, legacy ledger 오염 탐지 |
| 이력·Unknown 보존 | observation/ledger/identity/checkpoint append-only, Unknown·미완료 위험 목록 | 복원 뒤 삭제 거부, 임의 release/credential issuance/dispatch0 |
| fail-closed 운영 경계 | snapshot/state SHA pin, 격리 결과와 CLI 비밀 비노출 | snapshot/DB drift·비공개 credential 실패, process/start/issuance/dispatch 승인 false |
| 남은 V2 | 구버전 migration·외부 artifact/current cluster·회전/폐기·재개 | `support_accepted=false`, cluster/host/service 변경0 |

아래는 이전 단계 기록이다.

v0.103: **[첫 팀 지원 범위·수용 시험 plan](pilot-release-acceptance-plan.md)의 compiler를 구현했다.**
미정 수치는 null/blocker로 보존하며 입력 evidence의 byte pin을 실제 의미 수용과 구분한다.

| v0.103 요구 | 구현 | 검증 기준 |
| --- | --- | --- |
| 지원 범위 명시 | target/SLO/보존/RPO/RTO exact nullable contract | 누락/추가/bool/임의 기본값 거부, ENV-01..11 unresolved 보존 |
| 시험 예산 | 정상·동시 group, 장애7종, upgrade/restore, GPU/wall/namespace 최소값 | 부족 예산별 blocker, 첫 release 두 node·시간·GPU/capacity 경계 |
| 선행 증거 | P1-O3/V1/V2·P2-D1 및 ENV 파일 SHA pin | blocked에는 증거 금지, 변경/tamper/원본 binding 실패 |
| 불변 계획 | owner-private exact bundle·재계산 verifier | 8동시 생성1회, CLI path/content 비노출 |
| 오표시 방지 | declared readiness와 acceptance/semantic validity 분리 | `support_accepted=false`, `evidence_semantics_validated=false`, 외부 변경0 |

아래는 이전 단계 기록이다.

v0.102: **[process별 service-account·credential bundle](pilot-service-account-bundle.md)을 구현했다.** 단순
`User=` 분리가 아니라 process별 config/adapter projection과 systemd credential ID를 묶고 v0.101 복구에 연결했다.

| v0.102 요구 | 구현 | 검증 기준 |
| --- | --- | --- |
| OS process 격리 artifact | runtime4개의 distinct unprivileged user와 unit | 중복/root/nobody/잘못된 contract 거부, account 조회·생성0 |
| private input 최소화 | process별 config·adapter projection, `LoadCredential` target/source ID | unit/CLI raw secret·private source path0, 같은 source도 unit별 ID 분리 |
| immutable credential generation | source config/executable/release/file/unit/external secret SHA | config/DSN/key/token/projection/unit drift fail closed |
| 기존 설치 복구 | v1/v2 verifier와 manifest exact file set install/remove | v2 partial-copy/delete 및 files 없는 v0.101 삭제 의도 복구, inactive-only remove, v1 회귀 |
| 남은 D1 | account resolution·credstore materialize·service health/log/backup | `accounts_resolved=false`, host/systemd/DB/cluster/account mutation0 |

아래는 이전 단계 기록이다.

v0.101: **[pilot 내구 install root](pilot-install-root.md)를 구현했다.** 검증된 v0.100 bundle의 불변 설치,
append-only receipt, CAS 활성화/rollback과 중단 복구를 연결했다. active는 service-manager 상태가 아닌 로컬 영수증이다.

| v0.101 요구 | 구현 | 검증 기준 |
| --- | --- | --- |
| 내구 설치·재시작 | owner-private exact root, release 원자 rename, SHA event chain | intent/copy 중단 뒤 recover, event/unit 변조 fail closed |
| 멱등·경합 | canonical operation/request digest, directory lock, expected-current CAS | replay 동일 결과, UUID conflict 거부, 8동시 활성화1회 |
| rollback·제거 | installed/검증 release만 선택, inactive exact files만 제거 | stale CAS/active remove 거부, delete 중단 복구, user sentinel 보존 |
| 운영 경계 | status 경로/비밀 비출력, service/data/accounting contact0 | CLI lifecycle; systemd/DB/cluster/원장/Credit 변경0 |
| 남은 D1 | 실제 account/systemd health/log/backup/live adapter | 로컬 active SHA를 실제 service 활성화로 오표시0 |

아래는 이전 단계 기록이다.

v0.100: **[pilot private-adapter·service bundle](pilot-service-bundle.md)을 구현했다.** process별 private 입력을
최소화하고 pinned systemd staging bundle의 생성/검증/제한 제거를 연결했다. 실제 host apply와 backup은 미수용이다.

| v0.100 요구 | 구현 | 검증 기준 |
| --- | --- | --- |
| process credential 최소화 | runtime당 DSN1개, 필요한 catalog/provisioner만 load | 다른 DSN mode000에서도 API preflight 성공, administrative check는 실패 |
| private adapter preflight | private JSON·fixed HTTPS/UID·CA hash·bounded token/key | mode/hash/contract/symlink·placeholder path 거부, DB/cluster contact0 |
| 설치 artifact | pinned config/release/executable과 exact systemd unit4 | 8동시 생성1회, systemd-analyze, 추가/변조/실행파일 drift 거부 |
| restart/rollback/uninstall | bounded restart, 명시 stop/migrate/check/start 순서, verified bundle-only remove | 반복 preflight, tamper remove 거부, data/sentinel 보존 |
| log/backup 경계 | journal sink, 외부 retention/backup 미수용 표기 | secret Environment0; 실제 retention/disk-full/restore 통과로 오표시0 |

아래는 이전 단계 기록이다.

v0.99: **[pilot 배포 core](pilot-deployment-core.md)를 부분 구현했다.** local fixture와 strict pilot profile을
분리하고 immutable release/process별 DB credential/명시 migration·bootstrap·schema check/readiness를 연결했다.
실제 service manager·managed DB/backup·live cluster 설치는 P2-D1 후속이다.

| v0.99 요구 | 구현 | 검증 기준 |
| --- | --- | --- |
| FR-56/78 설치 artifact pin | 7-wheel manifest hash, Python patch/architecture, Kubernetes/Volcano/LWS version | missing/extra/mode/hash/platform drift 거부, wheel7/source447 대조 |
| NFR-03/14 private 운영 설정 | 0600 pilot config, private cursor/5 DSN, CA/cert/key hash | symlink/hardlink/mode/raw secret/TLS downgrade·override/다른 endpoint·공유 role 거부 |
| migration/bootstrap 주체 | DB-owner migration role, 명시 migrate, 기존 A1 apply, exact checksum check | 시험 TLS→SCRAM 새 DB의 migrate→bootstrap→5role check, 자동 migration/fixture seed0 |
| process 격리·실행 경계 | API/common/user-serving/scope worker DB identity 분리, registered-agents-only | privileged/shared role 거부, grant replay, fake_runtime 접근·unbound fallback 차단 |
| health 의미 | live=process, ready=DB 연결+exact schema only | DB/schema 오류503; cluster/GPU/authority readiness 주장0 |
| 남은 D1 | service/image/private adapter/log/backup/restart/rollback/uninstall | 실제 managed DB·controller/RBAC/CNI·process 재시작 미수용 명시 |

아래는 이전 단계 기록이다.

v0.98: **[provider-independent CLI credential 수명](cli-credential-lifecycle.md)을 구현했다.** 실제 IdP가
미정인 상태에서 외부 helper가 공급자 refresh credential을 소유하고 CLI는 짧은 access token만 원자 cache한다.
시험 issuer/loopback까지의 로컬 수용이며 실제 SSO/provider adapter와 운영 설치는 남는다.

| v0.98 요구 | 구현 | 검증 기준 |
| --- | --- | --- |
| FR-01 제공자 독립 CLI 로그인 | strict helper stdin/stdout v1, `gpuctl auth login/status/logout` | 실제 CLI subprocess→loopback API whoami/logout, provider token endpoint 내장0 |
| FR-70 credential 만료·교체 | context별 0600 cache/lock, fsync+rename, refresh 임계 | 8동시 caller에 refresh1회, expiry/refresh 실패 fail closed, 이전 cache 보존 |
| 현재 권한·claim 비신뢰 | 기존 서버 OIDC 서명과 DB mapping/권한 재검사 유지 | IdP admin claim 무시, cached token 뒤 principal disable·membership revoke 즉시 반영 |
| 비밀·사용자 격리 | refresh는 helper-owned, context/issuer/audience/helper hash pin | refresh token 응답 거절, 두 context 분리, helper stderr/access token 출력0 |
| 설치 경계 | 실제 provider helper/issuer/CA 배치는 P2-D1 | 실제 SSO·keyring·provider logout/revocation 미수용을 명시 |

아래는 이전 단계 기록이다.

v0.95: **[사용자 추론 engine profile 내구 registry](serving-engine-profile-registry.md)를 구현했다.**

| v0.95 요구 | 구현 | 검증 기준 |
| --- | --- | --- |
| 재시작 없는 운영자 등록 | schema055 profile generation·API/Python/CLI | publish→기존 group backend 승인→invoke, API process 재시작0 |
| 공개/private 분리 | DB의 literal IP/path/CA hash + private CA hash→파일 catalog | token/key/CA path/사용자 URL 입력 거절, CA bytes/catalog drift 차단 |
| 현재 승인·cache | approver revision/lease/tombstone·매 resolve 재검사 | 철회/만료/교체/권한 변경 뒤 stale cache·private fallback 차단 |
| backend provenance | 기존 serving backend descriptor의 profile generation/hash·rank witness | 새 generation에 새 backend 승인, 호출 중 변경 결과 Withheld·전송1회 |
| 회계 경계 | 기존 invocation/usage/release·원장·Credit만 유지 | 게시/갱신이 deadline/hold를 연장·반환하지 않음, audit rollback |

아래는 이전 단계 기록이다.

v0.94: **[사용자 LWS 관측 source·내구 원문·head/ACK 연결](user-serving-observation-links.md)을 구현했다.** NRI runtime 관측을 group/rank/Pod/container와 source epoch/revision/boot·보존 batch/head에 불변 pin하고 조회마다 현재성을 재검사한다. 기존 outbox/receipt/archive를 재사용하며 회계 적격·release/fence 권한은 모두 false다. 실제 callback/host 설치와 P1-O3 정산 bridge·V1/V2 실제 수용은 남으며 [현재 상태](status.md)를 따른다.

| v0.94 요구 | 구현 | 검증 기준 |
| --- | --- | --- |
| source 신원·능력 ceiling | NRI source/epoch/revision/key/build·cluster/node/boot, `runtime_events` only | CRI/PodResources/checkpoint/fixture를 allocation·fence 권한으로 승격하지 않음 |
| group/rank 원문 pin | schema054 link/revocation·context/LWS/Pod/container·session/sequence/hash/head | 잘못된 tenant/rank/node/graph/raw 거절, active rank/Pod/container 직렬화 |
| 내구 ACK·재전송 | 기존 SQLite outbox와 중앙 batch/receipt/head/archive 재사용 | ACK 유실/restart/same bytes replay, 다른 bytes conflict, Gap/stale/rollback 차단 |
| 현재 권한·CAS | admin/ACL·deployment revision·source/session/group graph 재검사 | source/approver/link 철회·epoch/boot/graph/state 변경 즉시 비현재 |
| 회계 경계 | 모든 link/evidence가 accounting/execution/release false | usage/ledger/Credit/hold/quota 테이블 불변; O3와 실제 수용은 후속 |
| O3 사전 부적격 판정 | observation-assessment API/Python/CLI·순수 runtime-only guard | missing rank/capability/currentness reason, usage/release null, 회계 쓰기0; eligible bridge는 후속 |

아래는 이전 단계 기록이다.

v0.93: **[사용자 LWS 자원량·UID 이력과 중앙 Credit 정산](user-serving-metering.md)을 연결했다.** CPU-only/GPU 승인 자원에 맞춘 사용량, 누락·지연·중복 보고와 독립 승인/원자 반환을 검증한다. 합성 증거 시험이며 실제 독립 관측/fence·GPU 정산 수용은 남는다. **[첫 팀 사용판의 완료 기준](pilot-release-plan.md)을 P1 추론 완결 → P2 설치/사용자 여정 → P3 배포 수용으로 고정했다.** [현재 상태](status.md)의 증거와 미완료 경계를 따른다.

아래는 이전 단계 기록이다.

v0.92: **[진행 중 요청 drain·현재 의존 객체/양 rank 관측·재시작 복구](user-serving-drain-recovery.md)를 구현했다.** API/Python/CLI의 불변 drain 기한, 새 호출 차단·기존 호출의 조건부 완료와 worker 중지를 연결한다. 권한 철회·기한·graph 이상은 즉시 중지가 우선하며 전송된 Credit은 독립 반환 증거 전까지 Unknown이다. [현재 상태](status.md)에서 실제 검증과 남은 범위를 확인한다.

| v0.92 요구 | 구현 | 검증 기준 |
| --- | --- | --- |
| API/CLI 정상 중지 유예 | drain request/status·Python client·CLI·schema053 | 0..30초·CAS·동일 key 현재 replay·연장 금지·cancel 권한 |
| 진행 중 호출과 권한 경쟁 | witness 전/issue tx/결과 tx에서 drain 및 현재 권한 재검사 | 새 호출0·기존 호출 완료 또는 Withheld/Unknown·재전송0 |
| worker 재시작/기한 복구 | 불변 DB deadline·slot·기존 stop/Unknown 회계 | 성공 slot 해제 후 중지·Unknown 기한 대기·권한 철회 즉시 중지 |
| 양 rank/의존 객체 drift | 외부 GET·DB 관측 baseline·5초 간격/신선도·UID 조건부 stop | rank0/1 변경·소실·Ready 회귀·관측 중 stop·느린 응답 거절 |
| 실제 수용과 보존 | 별도 CPU drain/rank scope·임시 DB·UID cleanup | 실제 호출·장애·bootstrap404·executor401·기존 stack/35DB 보존; GPU/독립 정산은 후속 |

아래는 이전 단계 기록이다.

v0.91: **[내구 placement 승인 registry·API/Python/CLI](serving-placement-registry.md)를 연결했다.** 승인 세대 CAS·불변 이력·철회·기한/승인자 재검사와 원자 quota/Credit 준비를 지원한다. 프로필 등록 뒤 API 재시작 없이 실행 준비하며 철회는 기존 중지 경로로 이어진다. graceful drain·독립 사용량/전체 반환/GPU 정산과 운영 배포는 남으며 [현재 상태](status.md)를 따른다.

| v0.91 요구 | 구현 | 검증 |
| --- | --- | --- |
| API/CLI만으로 승인 위치 운영 | placement publish/list/get/history/revoke, Python client | 실제 loopback API·CLI/Client 여정, operator 권한/엄격한 입력 |
| tenant 격리·현재 권한·기한 | 승인자 revision/lease·scope·local transport hash | 타 tenant 거절, 준비/경로 조회 중 변경, worker 재시작 |
| quota/Credit·감사 원자성 | schema052 불변 provenance, 기존 준비/중지 transaction 결합 | audit 실패 rollback·기존 hold 보존·Unknown 유지/Charge0 |
| 중복 요청과 장애 복구 | generation CAS·현재 replay·철회 tombstone·결과 Withheld | 동시 요청1세대·파일 fallback 차단·호출1회·SQL049/050/051 upgrade |
| 실제 멀티노드 추론 기반 | Volcano/LWS·TLS 제품 API/worker·registry | bounded CPU 계산·철회·새 scope 정리; GPU/독립 회계는 미수용 |

아래는 이전 단계 기록이다.

v0.89: **[운영 placement resolver·prepare API/Python/CLI](user-serving-placement.md)를 연결했다.** 현재 참조·권한/정책·CAS와 원자 quota/Credit 교체, 중복 요청·조회 중 철회 및 합성 cluster/engine을 사용한 제품 API 전체 흐름을 검증한다. 실제 클러스터 control/data-plane 배포·GPU/독립 반환 정산은 남으며 [현재 상태](status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.88: **[사용자 gateway NetworkPolicy·TLS 바인딩](user-serving-gateway-network.md)을 구현하고 실제 두 노드 CPU HTTPS 결과20/60과 잘못된 label/namespace 차단을 확인했다.** 전체69bootstrap 객체·executor를 정리하고 기존 controller/webhook·35DB를 보존했다. 제품 API 전체 클러스터 여정·운영 resolver·GPU/Credit은 남으며 [현재 상태](status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.87: **[사용자 실행 경로 등록·공개 실험 start·인증된 JSON gateway](user-serving-dispatch-gateway.md)를 API/Python/CLI와 전용 worker에 연결했다.** 현재 권한·승인 세대·양 Pod UID, 응답 유실/중지 뒤 재전송·결과 차단을 새 DB와 loopback TLS에서 검증했다. 실제 클러스터 gateway ingress/TLS·자동 참조 resolver·사용자 GPU/Credit 수용은 남으며 [현재 상태](status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.86: **[사용자 LWS 실행 어댑터·현재 의존 객체/webhook 검사](user-serving-runtime.md)를 구현하고 실제 두 노드 CPU 통신을 확인했다.** 양 rank 계산20/60, 응답 유실·중복 생성/타 UID 삭제 방지와 전용 scope 회수를 검증했다. 공개 start·인증된 HTTP gateway·사용자 GPU/Credit 실측은 남으며 [현재 상태](status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.85: **[사용자 LWS 추론 명세·API/CLI·원자 quota/Credit 예약·compiler·내부 그룹 준비](user-serving-contract.md)를 연결했다.** 현재 정책/권한 재검사, 미전송 중지/반환과 전송 불확실성의 Unknown 보존을 검증한다. 공개 start·사용자 gateway·실제 LWS/GPU 수용은 남으며 [현재 상태](status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.84: **[일반 사용자 두 GPU 학습·checkpoint 저장·복원](user-gpu-checkpoint-live-validation.md)을 실제 CUDA/NCCL로 수용했다.** 양 rank baseline/복원1.875, 잔여41초, SDK 보고/Restorable·전체 반환과 GPU/CPU Credit267,000μC를 대조했다. 사용자 LWS 추론·운영 OIDC/배포/HA·장기 실행은 남으며 [현재 상태](status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.83: **[OIDC 제공자 독립 인증](oidc-access-token-contract.md)과 [사용자 CPU checkpoint 실제 저장·복원](user-checkpoint-live-validation.md)을 연결했다.** 서명·명시 신원 매핑·현재 권한 검사와 CLI 인증을 검증했고, 두 노드의 baseline/save/restore·SDK 보고·잔여41초·Credit을 수용했다. 첫 DNS 지연 동반 timeout은 보존하고 ClusterIP rendezvous로 보완했다. 실제 SSO·사용자 GPU 학습/추론·운영 배포/HA는 남으며 [현재 상태](status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.82: **[사용자 학습의 종료 판정·실제 CPU 장애/재시작](user-training-fault-validation.md)을 보완했다.** 취소·기한 초과·rank1 예외·시작 확인 후 agent 재시작을 전체 반환/보고/Credit까지 검증했다. 조기 재시작의 StartWindowExpired는 별도 실패 경계로 보존했다. GPU·CSI checkpoint·운영 장애/HA 수용은 남으며 [현재 상태](status.md)를 따른다.

아래는 이전 단계 기록이다.

v0.81: **[일반 사용자 CPU 멀티노드 학습 수용](user-training-live-validation.md)을 완료했다.** 실제 Volcano·torchrun/DDP/Gloo로 두 사용자 입력의 수치 결과, SDK 보고 ACK·retirement, 전체 반환과 CPU Credit 정산을 검증했다. 초기 실패를 포함한 전용 scope4개를 정리했다. 실제 GPU·CSI checkpoint·장애 조합·실행 중 ETA 수용은 남으며 [현재 상태](status.md)를 따른다.

아래는 이전 단계의 기록이다.

v0.80: **[사용자 checkpoint·명시 복원](user-checkpoints.md)을 SDK/agent/API/Python/CLI에 연결했다.** 양 rank manifest·진척·종료 증거를 결합하고, 새 자식 작업에 남은 시간·현재 정책·quota/Credit을 다시 적용한다. 중앙은 artifact bytes를 직접 읽지 않으며 복원 SDK가 재검증한다. 실제 CSI·torchrun/GPU 수용은 남는다. [검증 JSON](../evidence/user-checkpoints-2026-09-21.json)과 [현재 상태](status.md)를 따른다.

아래 버전 설명은 당시 이력이다.

v0.79: **[사용자 학습 SDK·collector·ETA](user-training-reporting.md)를 API/Python/CLI에 연결했다.** 명시적 reporting route, rank 신원 고정, 내구 ACK·종료 watermark·만료/보존을 지원하며 보고는 quota/Credit/실행 기한을 바꾸지 않는다. 실제 torchrun/CSI/GPU와 checkpoint/restore는 후속이다. [검증 JSON](../evidence/user-training-reporting-2026-09-21.json)과 [현재 상태](status.md)를 따른다.

v0.78: **[사용자 학습의 rank별 저장소·Secret](user-training-references.md)을 API/CLI·route 선택·실행·취소·회계에 연결했다.** 공유 mode와 양 rank 권한·UID를 검증하고 참조/출력은 삭제하지 않는다. 초기 실패의 양 rank 미실행 반환도 보완했다. SDK/checkpoint는 [후속 계약](user-training-reporting-plan.md)이며 legacy 보고 우회 등록을 차단한다. 실제 CSI/GPU 수용은 남는다. [검증 JSON](../evidence/user-training-references-2026-09-20.json)을 따른다.

v0.77: **[사용자 멀티노드 학습 API·quota/Credit 연결](user-training-execution.md)을 구현했다.** 전용 training route·공개 API/Python/CLI·불변 attempt/rank 신원·양 rank 사용 구간/전체 반환·내부 Credit 정산과 migration046을 연결했다. 제한된2노드·60초·참조/report/checkpoint 없는 범위이며 실제 torchrun/GPU 수용은 남는다. [검증 JSON](../evidence/user-training-execution-2026-09-20.json)과 [현재 상태](status.md)를 따른다.

v0.76: **[사용자 torchrun 학습 실행 커널](user-training-kernel.md)을 구현했다.** Volcano Queue/PodGroup·두 rank의 suspended 생성 barrier·조건부 활성화·전체 중지·자원 구간 집계·재시작/UID 정리를 연결했다. 공개 runtime 등록/start 및 중앙 quota/Credit 정산은 아직 연결하지 않았고422 차단을 검증한다. 다음은 UW-TRAIN-API/ACCOUNT를 함께 연결하는 작업이다. 실제 클러스터/GPU 실행0이며 [검증 JSON](../evidence/user-training-kernel-2026-09-20.json)을 따른다.

v0.75: **[명시적 CPU agent route와 기존 Volcano agent 공존](agent-routing.md)을 구현했다.** pool·아키텍처·참조 권한·기한으로 유일 후보를 선택하고 agent/config 신원을 attempt·grant에 고정한다. 중복 후보/비활성·만료·설정 불일치를 거절하고 임의 재전송을 막는다. 운영자 route 초안/등록 CLI와 migration045를 추가했다. 실제 storage 수용은 Longhorn 전제 확인 후 진행하며 일반 torchrun 연결은 다음 단계다. [검증 JSON](../evidence/agent-routing-2026-09-20.json)을 따른다.

v0.74: **[공용 계약 분리·사용자 CPU 저장소/Secret 실행](user-cpu-references.md)을 구현했다.** 기존 domain Pydantic 의존7개를 제거하고 모델31개의 호환 경로/Schema를 보존했다. 운영자 PVC/PV UID·Secret UID/버전/key 매핑, 생성·활성화 전 검사와 비파괴 정리를 연결했다. 실제 mount/Secret 수용과 일반 Volcano 학습·다중 agent 선택은 후속이다. [검증 JSON](../evidence/user-cpu-references-2026-09-20.json)을 따른다.

v0.73: **[일반 사용자 CPU 실행](user-cpu-execution.md)을 실제 테스트 클러스터까지 연결했다.** API/CLI 시작·현재 권한/정책·quota/Credit·suspended Job 활성화/복구·취소/기한/정산을 구현했다. 실제 사용자 프로그램2개와 취소/시간 초과를 수용했고 최종4건의 보류0·Credit6,250μC·GPU0·자원 정리를 확인했다. 범위는 single-node CPU≤60초·참조 없는 container-v1이며 일반 Volcano/스토리지/추론 연결은 후속이다. 기존 도메인 Pydantic 의존성 경계 실패1건(변경 전과 동일)은 ARCH-01로 별도 보완한다. [검증 JSON](../evidence/user-cpu-execution-2026-09-20.json)을 따른다.

v0.72: FR-02/03/07/14/15/16/20/21/24/29/49/50/87·NFR-01/03·UR-02의 부분 증거에 [UW-03b1 예약/회수 계약](user-workload-reservations.md), [DB·동시성·회계·Unknown 시험](../../tests/test_user_reservations.py), [API/CLI 수용](../../tests/test_user_submissions.py), [검증 JSON](../evidence/user-reservations-2026-09-20.json)을 연결했다. 원자 회계 준비만 완료이며 실제 일반 실행/물리 반환 증거는 아니다. 원본268행과 운영 완료 판정은 보존한다.

v0.71: FR-02/03/07/14/15/16/20/21/24/29/49/50/87·NFR-01/03·UR-02의 부분 증거에 [UW-03a 서버 제출 계약](user-workload-submissions.md), [실제 DB/HTTP·권한/동시성/예산 시험](../../tests/test_user_submissions.py), [검증 JSON](../evidence/user-submissions-2026-09-20.json)을 연결했다. 실제 현재 정책 검증과 의도 저장이며 일반 실행/원자 회계 admission 완료는 아니다. 원본268행 판정은 유지한다.

v0.70: FR-02/03/07/14/15/16/20/21/24/29/49/50/87·NFR-01/03·UR-02의 부분 증거에 [UW-02a compiler 계약](user-workload-compiler.md), [바인딩/변조/참조/CLI 시험](../../tests/test_workload_compiler.py), [검증 JSON](../evidence/workload-compiler-2026-09-20.json)을 연결했다. 생성 결과는 suspended이며 live 권한·실행·회계·격리 수용 완료가 아니다. 원본268행과 운영 완료 판정은 유지한다.

v0.69: FR-02/03/07/14/15/16/20/21/24/29/49/50/87·NFR-01/03·UR-02의 부분 증거를 [UW-01 계약](user-workload-contract.md), [명세·정책·CLI 시험](../../tests/test_user_workloads.py), [검증 JSON](../evidence/user-workloads-2026-09-20.json)에 연결했다. 오프라인 schema/정책 비교/자원 계획이며 실제 권한·quota/Credit admission·일반 작업 실행의 완료가 아니다. 원본268행과 운영 완료 판정은 유지한다.

v0.68: FR-02/03/07/14/15/16/20/21/24/29/49/50/87·NFR-01/03·UR-02의 범위를 [사용자 정의 작업](user-workloads.md), [tensor 측정 계약](tensor-measurement-contract.md), [CPU 바이트·세대·서명·CLI 시험](../../tests/test_tensor_measurement.py)에 연결했다. UW-01~04는 후속 설계이고 measurement-core만 로컬 구현이다. 기존 v1 API/실행 gate와 원본268행의 운영 완료 상태를 유지한다.

v0.67: FR-02/03/05/07/14/15/16/26/49/50/87·NFR-01/03·UR-02에 R-04c3b4b-transport [provider 계약](serving-provider-contract.md), [분리 TLS·권한·CLI 시험](../../tests/test_serving_provider.py), [기존 API·DB 경계 시험](../../tests/test_serving_provider_integration.py), [검증 JSON](../evidence/serving-provider-2026-09-19.json)을 연결했다. 실제 observer/reader 설치·GPU·내구 fence·처리량 수용은 남으며 원본268행과 운영 완료 판정은 보존한다.

v0.66: FR-02/03/05/07/14/15/16/26/49/50/87·NFR-01/03·UR-02에 R-04c3b4a [독립 witness 계약](serving-witness-contract.md), [graph/서명/회수 시험](../../tests/test_serving_witness.py), [DB·TLS·호출 경합 시험](../../tests/test_serving_witness_integration.py), [검증 JSON](../evidence/serving-witness-2026-09-19.json)을 연결했다. 실제 runtime observer·내구 fence·GPU 수용은 후속이며 원본268행과 운영 완료 상태는 유지한다.

v0.65: FR-02/03/05/07/14/15/16/26/49/50/87·NFR-01/03·UR-02에 R-04c3c [요청 종료·복구 계약](invocation-recovery-contract.md), [수용/권한 시험](../../tests/test_invocation_recovery.py), [지연 전송·복원·CLI 시험](../../tests/test_invocation_recovery_boundaries.py), [검증 JSON](../evidence/invocation-recovery-2026-09-19.json)을 연결했다. 독립 provider의 합성 증언 수용이며 실제 GPU 종료·반환/과금의 완료로 올리지 않는다. 원본268행은 보존한다.

v0.64: FR-02/03/05/07/14/15/16/26/49/50/87·NFR-01/03·UR-02에 R-04c3b3 [수용 자료/catalog 계약](serving-catalog-contract.md), [서명/파일 시험](../../tests/test_serving_catalog.py), [DB/TLS 경합 시험](../../tests/test_serving_catalog_integration.py), [검증 JSON](../evidence/serving-catalog-2026-09-19.json)을 연결했다. 검토자의 증언/원본 무결성 검증이며 실제 GPU 시험·독립 live witness 수용을 대체하지 않는다. 원본268행과 운영 완료 판정은 유지한다.

v0.63: FR-02/03/05/07/14/15/16/26/49/50/87·NFR-01/03·UR-02에 R-04c3b2 [registry/audience 계약](serving-backends-contract.md), [통합 시험](../../tests/test_serving_backends.py), [경합/TLS/복원](../../tests/test_serving_backend_boundaries.py), [증거 JSON](../evidence/serving-backends-2026-09-19.json)을 연결했다. 모의 수용 catalog·임시 DB/실제 loopback 검증이며 실제 GPU/운영 catalog의 수용을 뜻하지 않는다. 원본268행과 전체 완료 판정은 유지한다.

v0.62: FR-02/03/05/07/14/15/16/26/49/50/87·NFR-01/03·UR-02와 R-04c3b1의 [철회·삭제 수용 표](serving-invocation-disposition-contract.md), [경합 시험](../../tests/test_serving_invocation_disposition.py), [복원 시험](../../tests/test_serving_invocation_restore.py), [검증 JSON](../evidence/serving-invocation-disposition-2026-09-19.json)을 연결했다. 실제 임시 DB/HTTP와 모의 엔진의 제한 구현이다. 원본268행·운영 완료 판정은 유지한다. 노드 건강 문제는 [실측 인계](workstation1-rebuild-handoff.md)를 따른다.

v0.61: FR-02/03/05/26/49/50/87·FR-75 부분·NFR-01/03·UR-02의 R-04c3a 증거를 [추론 호출 계약과 요구 표](serving-invocations-contract.md), [내구 호출·권한 시험](../../tests/test_serving_invocations.py), [고정 TLS 시험](../../tests/test_completion_backend.py), [HTTP/CLI 시험](../../tests/test_serving_invocations_cli.py), [schema037 업그레이드](../../tests/test_serving_invocations_upgrade.py)에 연결했다. 실제 GPU 모델·독립 deadline/반환·운영 backend 수용은 남는다. 원본268행은 유지한다.

v0.60: FR-02/03/05/07/14/15/16/26·NFR-01/03·UR-02의 C-OBS-03b 부분 증거를 [archive 계약](observation-archive-contract.md), [원문 제거·hold/권한 시험](../../tests/test_observation_archive.py), [수집기/DB restore 시험](../../tests/test_observation_archive_outbox.py), [검증 JSON](../evidence/observation-archive-2026-09-19.json)에 연결했다. 개발용 local profile 수용이며 독립 저장소/실제 authority/전체 운영 완료로 올리지 않는다. 원본268행은 유지한다.

v0.59: FR-02/03/05/07/14/15/16/26·NFR-01/03·UR-02의 C-OBS-03a 부분 증거를 [현재 판정·조사 계약과 요구 표](observation-review-contract.md), [현재 권한·보존 시험](../../tests/test_observation_review.py), [실행 문맥 연결 시험](../../tests/test_observation_bindings.py), [검증 JSON](../evidence/observation-review-2026-09-19.json)에 추가했다. 실제 authority/할당 세대·삭제 GC·운영 완료로 확장하지 않으며 원본268행을 유지한다.

v0.58: FR-02/03/05/07/14/15/16/26·NFR-01/03·UR-02의 C-OBS-01/02 부분 증거를 [관측 보존 계약](observation-retention-contract.md), [통합 시험](../../tests/test_observation_ingest.py), [내구 복구 시험](../../tests/test_observation_outbox.py), [검증 JSON](../evidence/observation-retention-2026-09-19.json)에 연결했다. 현재 권한·서명/출처·중복/rollback·기존 Credit/예약 불변의 제한 수용이다. 실제 authority/fencing/정산·운영 완료 판정과 원본268행은 유지한다.

v0.52: T-VOL-03b 전용 bootstrap/agent 권한과 T-VOL-03c 정상·실행 중 취소의 [실제2GPU 증거](volcano-agent-live-validation.md)를 추가했다. FR/NFR/AT 등 원본268행은 유지한다. 정상·취소/정산의 제한 수용이며 Pending 취소 복구·rank 장애·checkpoint/report/restore·독립 반환·운영 OIDC/HA의 완료로 확대하지 않는다.

v0.51: T-VOL-03의 [CPU scheduler 부분 수용](volcano-training-cpu-validation.md)을 추가했다. 실제2노드 rank Job+PodGroup의 gang 대기/해제·완료·Pending 취소·rank1 손실·UID 정리 증거다. 기존268행의 운영 완료 수준을 올리지 않으며 실제 GPU 학습·agent 권한·Credit·독립 반환은 별도 수용이다. [실측 JSON](../evidence/volcano-training-cpu-2026-09-19.json).

v0.50: [Volcano 학습 제어](volcano-training-control-contract.md)와 [추가 RBAC 검토](volcano-training-rbac-review.md)를 작성하고 API/CLI·worker·quota/Credit·내구 생성/중지/정리를 연결했다. smoke profile의 로컬 검증이며 실제 gang 학습·checkpoint/report 확장은 후속이다. [검증 JSON](../evidence/volcano-training-control-2026-09-18.json).

최신 v0.49: [v0.49 NRI 관측 wire](nri-observer-protocol-contract.md) · [학습 Volcano compiler](training-volcano-compiler-contract.md) · [중앙 ACK 설계](observation-ingest-contract.md). P-01 로컬 wire·T-VOL-01 offline compiler를 구현했고 M-04는 계약을 고정했다. 실제 배포/학습 gang·중앙 ACK/정산은 미완료다. 검증은 [실행 기록](../evidence/nri-training-integration-2026-09-18.json)을 따른다.


최신 구현(v0.48): [v0.48 할당 v2·callback 구현](allocation-lifecycle-v2-contract.md) · [Volcano 학습·추론 역할/학습 후속](volcano-training-integration.md).M-01~03의 로컬 모델·callback inbox·capability 조합을 구현했다. 신규80시험과 기존 회귀 결과는 [검증 JSON](../evidence/allocation-lifecycle-v2-2026-09-18.json)을 따른다. FR-02/03/05/07/14/15/16/26/49/50/87·NFR-01/03·UR-02의 제한 구현 증거이며 운영 완료 상태를 올리지 않는다. 다음은 P-01/M-04와 독립 학습 T-VOL-01이다.


v0.47 추가 추적: [v2 설계 수용 표](allocation-lifecycle-v2-design.md)에 FR-02/03/05/07/14/15/16/26/49/50/87·NFR-01/03·UR-02의 source/callback/세대·권한 분리를 연결했다. 이번은 연구/설계 증거이며 제품 구현 시험의 추가 완료로 세지 않는다. 원본268행은 유지한다.

v0.46 추가 추적: [경계 journal 요구별 수용 표](boundary-journal-contract.md)에 FR-02/03/05/07/14/15/16/26/49/50/87·NFR-01/03·UR-02의 합성 기반 시험을 연결했다. 물리 authority·운영 수용과 구분하며 원본268행의 완료 판정은 유지한다.

v0.45 추가 추적: [UID checkpoint 수용 표](device-checkpoint-contract.md)에 FR-02/03/05/07/14/15/16/26/49/50/87·NFR-01/03·UR-02 부분 구현을 연결했다. [경계 이벤트](allocation-boundary-contract.md)는 후속 구현/검증 조건이다. 원본268행과 전체 완료 판정은 유지한다.

v0.44 추가 추적: [장치 관측 요구별 수용 표](device-observer-contract.md)에 FR-02/03/05/07/14/15/16/26/49/50/87·NFR-01/03·UR-02의 부분 구현/시험을 연결했다. 현재 장치 관측과 UID-bearing 할당·반환·과금 증거를 구분한다. 원본268행의 완료 판정은 바꾸지 않는다.

v0.43 추가 추적: [노드 관측기 요구별 수용 표](node-observer-contract.md)의 FR-02/03/05/07/14/15/16/26/49/50/87·NFR-01/03·UR-02 부분 구현을 연결한다. 실제 CRI 관측·journal 무결성과 물리 allocation/fencing 수용을 구분하며 원본 268개 요구를 유지한다.

2026-09-16 / 기준: 인계 05 v0.6·06·10. FR 92, NFR 18, AT 56, EX 60, AR 24, RV 16 = **266개 ID**를 개별 행으로 연결했다. 후속 사용자 요청 UR-01·UR-02를 별도 추가하여 현재 추적 대상은 268개다(AC는 UR-01의 세부 시험이며 원본 AT 개수에 합산하지 않음). 원래 이름·우선순위·수용 조건은 원본을 보존한다. v0.3에서 첫 로컬 슬라이스를 구현·시험했다. **전체 요구사항의 완료 판정은 아직 없다.** 기존 표의 tests/acceptance 경로는 예정 경로이며 실제 코드·시험·부분 증거는 [개발 검증 기록](development-evidence.md)의 연결표를 따른다. 설계 배정 완료와 요구 충족 완료를 구분한다.

원문: [05 요구](../handoff/gpu-cluster-research/05-integrated-requirements.md), [06 AR/RV](../handoff/gpu-cluster-research/06-requirements-completeness-review.md), [10 WP](../handoff/gpu-cluster-research/10-requirements-implementation-map.md). 티켓·의존성·담당 역할은 [구현 계획](implementation-plan.md). 실제 담당자는 미배정.

P0 및 혼합 P0는 R-06 출시 gate다. M1 first E2E가 전체 완료가 아니다. P1/P2는 원래 범위 확장 비용/수요 확인을 위해 M6 배정; 미채택 확정이나 삭제가 아니다. FR-16 예산과 FR-87 분산 추론은 초기 필수 답변 시 앞당긴다. 모든 요구의 원래 개별 수용 기준 + 연결 AT/RV를 함께 통과해야 한다.

v0.8의 T-07/08/09 및 FR-03/07/14/15/34·AT-01/05/08/13 부분 증거는 [실제 CPU 검증](cpu-cluster-validation.md)에 있다. 실패 1건의 Unknown 예약도 보존하며, 기존 행을 전체 완료로 바꾸지 않는다.

v0.16의 FR-07/14/15/20/21/22/23/26/34/35·AT-03/04/08·UR-02 제한 구현/시험은 [2노드 DDP 계약](multinode-training-contract.md)과 [개발 검증 기록](development-evidence.md)에 연결한다. 전체268행의 원래 수용 조건과 완료 판정은 보존한다.

v0.18 FR-29/30/31/32/34와 AT-07/13/51의 부분 증거는 [실제 Pod 보고 계약](pod-reporting-contract.md) 및 [실측 증거](../evidence/pod-reports-cluster-2026-09-17.json)에 연결한다. 고정 hook/단절 수집/재전송은 검증했으며 mandatory 보고·ETA 오차·checkpoint 수용은 남는다.

v0.40 FR-02·03·05·07·14·15·16·26·46, UR-02의 내부 추론 예약 부분은 [예약 계약의 검증표](serving-reservations-contract.md)와 [실제 테스트](../../tests/test_serving_reservations.py)에 연결한다. FR-49·50의 실제 serving 실행/endpoint 수용 완료를 의미하지 않는다.

v0.41 FR-02/03/05/07/14/15/16/26/49/50/87·UR-02의 추가 부분 증거는 [GroupAttempt 계약](serving-groups-contract.md)과 [테스트](../../tests/test_serving_groups.py)에 연결한다. 실제 GPU 엔진·전체 rank 반환/정산·gateway 수용 완료로 계산하지 않는다.

v0.42 FR-02/03/05/07/14/15/16/26/49/50/87·NFR-01/03·UR-02의 추가 부분 증거는 [서명 정산 계약](serving-metering-contract.md)과 [합성 증거 통합 테스트](../../tests/test_serving_metering.py)에 연결한다. 실제 node 수집·물리 반환/fencing·GPU 모델 수용을 완료한 것으로 계산하지 않는다.

## FR: 개별 기능

| ID | 원래 기능 | 원래 우선순위 | 주관 WP / 구현 티켓 | 단계·설계 | 검증 연결 (각 FR 자체 수용 기준 포함) |
|---|---|---|---|---|---|
| FR-01 | 중앙 인증·SSO 및 사용자·팀 관리 | P0 | WP-03 / T-03/07/09; R-01 | M1~M3; [policy-and-accounting.md](policy-and-accounting.md) | AT-01·AT-39; `tests/acceptance/fr_01.py` |
| FR-02 | 개인·팀·프로젝트별 권한 | P0 | WP-03 / T-03/07/09; R-01 | M1~M3; [policy-and-accounting.md](policy-and-accounting.md) | AT-01·AT-38·AT-39·AT-49·AT-54; `tests/acceptance/fr_02.py` |
| FR-03 | 모든 실행 경로의 정책 강제 | P0 | WP-04 / T-03/07/09; R-01 | M1~M3; [policy-and-accounting.md](policy-and-accounting.md) | AT-01·AT-38·AT-54; `tests/acceptance/fr_03.py` |
| FR-04 | 기간 있는 quota·시간 예외 | P1 | WP-04 / X-01 | M6 / 초기 필수이면 재배정; [policy-and-accounting.md](policy-and-accounting.md) | AT-01; `tests/acceptance/fr_04.py` |
| FR-05 | 정책 미리보기와 감사 기록 | P0 | WP-04 / T-03/07/09; R-01 | M1~M3; [policy-and-accounting.md](policy-and-accounting.md) | AT-01·AT-36·AT-48·AT-49·AT-56; `tests/acceptance/fr_05.py` |
| FR-06 | 자원 인벤토리와 node pool | P0 | WP-05 / T-03/07/09; R-01 | M1~M3; [policy-and-accounting.md](policy-and-accounting.md) | AT-02·AT-36·AT-47; `tests/acceptance/fr_06.py` |
| FR-07 | 계층형 quota | P0 | WP-04 / T-03/07/09; R-01 | M1~M3; [policy-and-accounting.md](policy-and-accounting.md) | AT-02·AT-47·AT-56; `tests/acceptance/fr_07.py` |
| FR-08 | 기본 배분·대여·상한 분리 | P0 | WP-04 / T-03/07/09; R-01 | M1~M3; [policy-and-accounting.md](policy-and-accounting.md) | AT-02·AT-06; `tests/acceptance/fr_08.py` |
| FR-09 | 공정 배분과 장기 대기 관리 | P0 | WP-04 / T-03/07/09; R-01 | M1~M3; [policy-and-accounting.md](policy-and-accounting.md) | AT-02; `tests/acceptance/fr_09.py` |
| FR-10 | 과거 사용량 기반 배분 | P1 | WP-04 / X-01 | M6 / 초기 필수이면 재배정; [policy-and-accounting.md](policy-and-accounting.md) | AT-02; `tests/acceptance/fr_10.py` |
| FR-11 | 호환 GPU 유형 대체 | P1 | WP-04 / X-01 | M6 / 초기 필수이면 재배정; [policy-and-accounting.md](policy-and-accounting.md) | AT-02; `tests/acceptance/fr_11.py` |
| FR-12 | 외부 실행 승인 검사 | P0 | WP-04 / T-03/07/09; R-01 | M1~M3; [policy-and-accounting.md](policy-and-accounting.md) | AT-02·AT-18·AT-38·AT-47; `tests/acceptance/fr_12.py` |
| FR-13 | 단편화를 줄이는 배치 | P1 | WP-04 / X-01 | M6 / 초기 필수이면 재배정; [policy-and-accounting.md](policy-and-accounting.md) | 개별 수용 기준; `tests/acceptance/fr_13.py` |
| FR-14 | 작업별 최대 실행시간 | P0 | WP-11 / T-09 | M1~M3; [policy-and-accounting.md](policy-and-accounting.md) | AT-05·AT-08; `tests/acceptance/fr_14.py` |
| FR-15 | 자원시간 사용량 기록 | P0 | WP-11 / T-09 | M1~M3; [policy-and-accounting.md](policy-and-accounting.md) | AT-05·AT-11·AT-34·AT-50·AT-56; `tests/acceptance/fr_15.py` |
| FR-16 | 기간별 예산 hard limit | P1 | WP-11 / X-02·CR-01~05 | 후속 핵심 구현 / UR-02에 따라 앞당김; [policy-and-accounting.md](policy-and-accounting.md) | AT-11; `tests/acceptance/fr_16.py` |
| FR-17 | 사용량·비용 귀속 화면 | P1 | WP-11 / X-02 | M6 / 초기 필수이면 재배정; [policy-and-accounting.md](policy-and-accounting.md) | AT-11·AT-50; `tests/acceptance/fr_17.py` |
| FR-18 | 시간 예약과 미사용 반환 | P2 | WP-04 / X-01 | M6 / 초기 필수이면 재배정; [policy-and-accounting.md](policy-and-accounting.md) | AT-15; `tests/acceptance/fr_18.py` |
| FR-19 | 예약을 고려한 backfill | P2 | WP-04 / X-01 | M6 / 초기 필수이면 재배정; [policy-and-accounting.md](policy-and-accounting.md) | AT-15; `tests/acceptance/fr_19.py` |
| FR-20 | 표준 멀티노드 학습 실행 | P0 | WP-08 / T-07/10 | M0 PoC, M1~M2; [execution-contract.md](execution-contract.md) | AT-03·AT-32; `tests/acceptance/fr_20.py` |
| FR-21 | 그룹 자원 확보와 준비 확인 | P0 | WP-08 / T-07/10 | M0 PoC, M1~M2; [execution-contract.md](execution-contract.md) | AT-03·AT-04; `tests/acceptance/fr_21.py` |
| FR-22 | topology 필수·선호 조건 | P0 | WP-08 / T-07/10 | M0 PoC, M1~M2; [execution-contract.md](execution-contract.md) | AT-03; `tests/acceptance/fr_22.py` |
| FR-23 | 분산 통신 검사·진단 | P0 | WP-08 / T-07/10 | M0 PoC, M1~M2; [execution-contract.md](execution-contract.md) | AT-03·AT-04·AT-32; `tests/acceptance/fr_23.py` |
| FR-24 | 완전한 checkpoint 등록·복구 | P0 | WP-10 / T-11 | M2; [execution-contract.md](execution-contract.md) | AT-05·AT-18·AT-33·AT-44·AT-52; `tests/acceptance/fr_24.py` |
| FR-25 | 협조적 회수와 최소 실행 보호 | P0 | WP-10 / T-11 | M2; [execution-contract.md](execution-contract.md) | AT-05·AT-06·AT-08·AT-52; `tests/acceptance/fr_25.py` |
| FR-26 | 실패 유형별 재시도 | P0 | WP-10 / T-11 | M2; [execution-contract.md](execution-contract.md) | AT-04·AT-08·AT-48; `tests/acceptance/fr_26.py` |
| FR-27 | 탄력적 worker 수 | P2 | WP-08 / X-07 | M6 / 초기 필수이면 재배정; [execution-contract.md](execution-contract.md) | AT-15; `tests/acceptance/fr_27.py` |
| FR-28 | 비용을 고려한 작업 재배치 | P2 | WP-08 / X-07 | M6 / 초기 필수이면 재배정; [execution-contract.md](execution-contract.md) | AT-15; `tests/acceptance/fr_28.py` |
| FR-29 | 표준 상태 보고 SDK/API | P0 | WP-09 / T-11 | M1~M2; [reporting.md](reporting.md) | AT-07·AT-32·AT-51; `tests/acceptance/fr_29.py` |
| FR-30 | 제출·실행 중 보고 강제 | P0 | WP-09 / T-11 | M1~M2; [reporting.md](reporting.md) | AT-07·AT-51; `tests/acceptance/fr_30.py` |
| FR-31 | ETA 계산과 예측 불가 표시 | P0 | WP-09 / T-11 | M1~M2; [reporting.md](reporting.md) | AT-07·AT-30·AT-51; `tests/acceptance/fr_31.py` |
| FR-32 | 정지·유휴 판단 | P0 | WP-09 / T-11 | M1~M2; [reporting.md](reporting.md) | AT-07·AT-32·AT-51; `tests/acceptance/fr_32.py` |
| FR-33 | 템플릿과 실행 자산 조합 | P0 | WP-12 / R-02 | M1~M3; [domain-and-state.md](domain-and-state.md) | AT-09·AT-38; `tests/acceptance/fr_33.py` |
| FR-34 | 웹 UI·CLI/API와 사전 검사 | P0 | WP-15 / T-04/06; R-05 | M1~M5; [api-contract.md](api-contract.md) | AT-09·AT-13·AT-30; `tests/acceptance/fr_34.py` |
| FR-35 | 코드·환경·데이터 재현 기록 | P0 | WP-12 / R-02 | M1~M3; [domain-and-state.md](domain-and-state.md) | AT-09·AT-31·AT-44; `tests/acceptance/fr_35.py` |
| FR-36 | 복제·변경 비교·재실행 | P0 기본/P1 비교 | WP-12 / R-02; 심화 X-04 | M1~M3; 심화 M6; [domain-and-state.md](domain-and-state.md) | AT-09·AT-44; `tests/acceptance/fr_36.py` |
| FR-37 | 통합 로그·지표·artifact | P0 | WP-13 / R-02 | M1~M3; [reporting.md](reporting.md) | AT-09·AT-13·AT-32·AT-34·AT-55; `tests/acceptance/fr_37.py` |
| FR-38 | 개발 세션과 영구 작업공간 | P1 | WP-19 / X-03 | M6 / 초기 필수이면 재배정; [domain-and-state.md](domain-and-state.md) | AT-09·AT-31; `tests/acceptance/fr_38.py` |
| FR-39 | 데이터·모델·이미지 캐시 | P0 기본/P1 최적화 | WP-12 / R-02; 심화 X-04 | M1~M3; 심화 M6; [domain-and-state.md](domain-and-state.md) | AT-09·AT-34·AT-42·AT-43·AT-53; `tests/acceptance/fr_39.py` |
| FR-40 | 데이터 선택 조건 버전 관리 | P1 | WP-12 / X-04 | M6 / 초기 필수이면 재배정; [domain-and-state.md](domain-and-state.md) | AT-14·AT-38; `tests/acceptance/fr_40.py` |
| FR-41 | 단계별 Pipeline | P1 | WP-19 / X-03 | M6 / 초기 필수이면 재배정; [domain-and-state.md](domain-and-state.md) | AT-14·AT-33·AT-43; `tests/acceptance/fr_41.py` |
| FR-42 | 실험 묶음·배열·HPO | P1 | WP-19 / X-03 | M6 / 초기 필수이면 재배정; [domain-and-state.md](domain-and-state.md) | AT-14; `tests/acceptance/fr_42.py` |
| FR-43 | 모델 registry와 계보 | P1 | WP-12 / X-04 | M6 / 초기 필수이면 재배정; [domain-and-state.md](domain-and-state.md) | AT-14·AT-33·AT-43; `tests/acceptance/fr_43.py` |
| FR-44 | 대기·실패·회수 이유 설명 | P0 | WP-13 / R-02 | M1~M3; [reporting.md](reporting.md) | AT-13·AT-30·AT-49; `tests/acceptance/fr_44.py` |
| FR-45 | 일관된 상태 타임라인 | P0 | WP-13 / R-02 | M1~M3; [reporting.md](reporting.md) | AT-13; `tests/acceptance/fr_45.py` |
| FR-46 | 자원·예산·시간 요약 | P0 기본/P1 예측 | WP-11 / T-09; 심화 X-02/X-08 | M1~M3; 심화 M6; [policy-and-accounting.md](policy-and-accounting.md) | AT-13·AT-30·AT-51; `tests/acceptance/fr_46.py` |
| FR-47 | 이벤트 알림과 구독 | P0 | WP-13 / R-02 | M1~M3; [reporting.md](reporting.md) | AT-13·AT-37; `tests/acceptance/fr_47.py` |
| FR-48 | 자원 크기 추천 | P1 | WP-04 / X-01 | M6 / 초기 필수이면 재배정; [policy-and-accounting.md](policy-and-accounting.md) | AT-30·AT-32; `tests/acceptance/fr_48.py` |
| FR-49 | 운영 endpoint와 모델 버전 관리 | P0 | WP-14 / R-04 | M4; [serving.md](serving.md) | AT-10·AT-40·AT-53; `tests/acceptance/fr_49.py` |
| FR-50 | 최소 용량과 서비스 품질 보호 | P0 | WP-14 / R-04 | M4; [serving.md](serving.md) | AT-10·AT-40; `tests/acceptance/fr_50.py` |
| FR-51 | 부하 기반 확장·축소 | P1 | WP-14 / X-06 | M6 / 초기 필수이면 재배정; [serving.md](serving.md) | AT-14·AT-40; `tests/acceptance/fr_51.py` |
| FR-52 | 버전 전환과 롤백 | P1 | WP-14 / X-06 | M6 / 초기 필수이면 재배정; [serving.md](serving.md) | AT-14; `tests/acceptance/fr_52.py` |
| FR-53 | GPU 분할·공유 모드 | P2 | WP-19 / X-07 | M6 / 초기 필수이면 재배정; [execution-contract.md](execution-contract.md) | AT-15; `tests/acceptance/fr_53.py` |
| FR-54 | 노드 건강과 유지보수 | P0 | WP-05 / T-03/07/09; R-01 | M1~M3; [policy-and-accounting.md](policy-and-accounting.md) | AT-12·AT-36·AT-49·AT-54·AT-56; `tests/acceptance/fr_54.py` |
| FR-55 | 클러스터·팀 운영 대시보드 | P0 | WP-17 / T-04/06; R-05 | M3~M5; [api-contract.md](api-contract.md) | AT-12·AT-34·AT-37·AT-49·AT-55·AT-56; `tests/acceptance/fr_55.py` |
| FR-56 | 백업·복구·업그레이드 | P0 | WP-16 / T-12; R-03 | M1~M3; [recovery.md](recovery.md) | AT-12·AT-36·AT-37·AT-46·AT-56; `tests/acceptance/fr_56.py` |
| FR-57 | 보존·정리·프로젝트 종료 | P1 | WP-12 / X-04 | M6 / 초기 필수이면 재배정; [domain-and-state.md](domain-and-state.md) | AT-43·AT-54; `tests/acceptance/fr_57.py` |
| FR-58 | 멀티클러스터 dispatch | P2 | WP-19 / X-07 | M6 / 초기 필수이면 재배정; [execution-contract.md](execution-contract.md) | AT-15; `tests/acceptance/fr_58.py` |
| FR-59 | 통합 검색·태그·저장된 화면 | P1 | WP-17 / X-05 | M6 / 초기 필수이면 재배정; [api-contract.md](api-contract.md) | AT-22; `tests/acceptance/fr_59.py` |
| FR-60 | 빠른 시작과 소규모 확인 실행 | P1 | WP-15 / X-05 | M6 / 초기 필수이면 재배정; [api-contract.md](api-contract.md) | AT-23·AT-49; `tests/acceptance/fr_60.py` |
| FR-61 | 작업 메모·비교 보고서·팀 공유 | P1 | WP-17 / X-05 | M6 / 초기 필수이면 재배정; [api-contract.md](api-contract.md) | AT-22; `tests/acceptance/fr_61.py` |
| FR-62 | 초안 자동 저장·개인 preset | P1 | WP-17 / X-05 | M6 / 초기 필수이면 재배정; [api-contract.md](api-contract.md) | AT-22; `tests/acceptance/fr_62.py` |
| FR-63 | 정기 실행·시간대·중복 방지 | P2 | WP-19 / X-03 | M6 / 초기 필수이면 재배정; [domain-and-state.md](domain-and-state.md) | AT-24; `tests/acceptance/fr_63.py` |
| FR-64 | 작업·대기열 보류와 재개 | P1 | WP-04 / X-01 | M6 / 초기 필수이면 재배정; [policy-and-accounting.md](policy-and-accounting.md) | AT-24; `tests/acceptance/fr_64.py` |
| FR-65 | 일괄 동작 미리보기·개별 결과 | P1 | WP-17 / X-05 | M6 / 초기 필수이면 재배정; [api-contract.md](api-contract.md) | AT-24; `tests/acceptance/fr_65.py` |
| FR-66 | 정책 변경 모의 평가 | P2 | WP-04 / X-01 | M6 / 초기 필수이면 재배정; [policy-and-accounting.md](policy-and-accounting.md) | AT-25·AT-48; `tests/acceptance/fr_66.py` |
| FR-67 | 데이터·모델·이미지 사전 준비 | P1 | WP-12 / X-04 | M6 / 초기 필수이면 재배정; [domain-and-state.md](domain-and-state.md) | AT-26·AT-34·AT-42; `tests/acceptance/fr_67.py` |
| FR-68 | 진단자료 묶음과 지원 연결 | P1 | WP-13 / X-08 | M6 / 초기 필수이면 재배정; [reporting.md](reporting.md) | AT-27·AT-37·AT-55; `tests/acceptance/fr_68.py` |
| FR-69 | 작업·서비스 운영 담당자 이관 | P1 | WP-03 / X-10 | M6 / 초기 필수이면 재배정; [policy-and-accounting.md](policy-and-accounting.md) | AT-27; `tests/acceptance/fr_69.py` |
| FR-70 | credential 만료·교체 영향 관리 | P1 | WP-12 / X-04 | M6 / 초기 필수이면 재배정; [domain-and-state.md](domain-and-state.md) | AT-29·AT-39·AT-54; `tests/acceptance/fr_70.py` |
| FR-71 | 프로젝트 저장공간 quota·경고 | P1 | WP-12 / X-04 | M6 / 초기 필수이면 재배정; [domain-and-state.md](domain-and-state.md) | AT-26·AT-34·AT-47; `tests/acceptance/fr_71.py` |
| FR-72 | checkpoint 보존·고정·정리 | P1 | WP-10 / X-04 | M6 / 초기 필수이면 재배정; [domain-and-state.md](domain-and-state.md) | AT-26·AT-33·AT-43·AT-52; `tests/acceptance/fr_72.py` |
| FR-73 | 장애 영향 사용량 확인·정정 | P1 | WP-11 / X-02 | M6 / 초기 필수이면 재배정; [policy-and-accounting.md](policy-and-accounting.md) | AT-27; `tests/acceptance/fr_73.py` |
| FR-74 | 용량·수요 전망과 병목 보고 | P2 | WP-11 / X-02 | M6 / 초기 필수이면 재배정; [policy-and-accounting.md](policy-and-accounting.md) | AT-25; `tests/acceptance/fr_74.py` |
| FR-75 | 인퍼런스 호출자별 요청 한도 | P1 | WP-14 / X-06 | M6 / 초기 필수이면 재배정; [serving.md](serving.md) | AT-28·AT-40; `tests/acceptance/fr_75.py` |
| FR-76 | 배포 전 warmup·부하 검증·단계 전환 | P1 | WP-14 / X-06 | M6 / 초기 필수이면 재배정; [serving.md](serving.md) | AT-28·AT-33·AT-40·AT-41; `tests/acceptance/fr_76.py` |
| FR-77 | 외부 이벤트 webhook·자동화 연결 | P1 | WP-13 / X-08 | M6 / 초기 필수이면 재배정; [reporting.md](reporting.md) | AT-29; `tests/acceptance/fr_77.py` |
| FR-78 | 템플릿 검증·버전·폐기 수명주기 | P1 | WP-12 / X-04 | M6 / 초기 필수이면 재배정; [domain-and-state.md](domain-and-state.md) | AT-23·AT-36·AT-38·AT-46; `tests/acceptance/fr_78.py` |
| FR-79 | 간편·고급 제출 모드 | P1 | WP-17 / X-05 | M6 / 초기 필수이면 재배정; [api-contract.md](api-contract.md) | AT-30; `tests/acceptance/fr_79.py` |
| FR-80 | 유사 작업 중복 실행 경고 | P1 | WP-17 / X-05 | M6 / 초기 필수이면 재배정; [api-contract.md](api-contract.md) | AT-34; `tests/acceptance/fr_80.py` |
| FR-81 | 완료 기한을 고려한 실행 제안 | P2 | WP-04 / X-01 | M6 / 초기 필수이면 재배정; [policy-and-accounting.md](policy-and-accounting.md) | AT-35·AT-51; `tests/acceptance/fr_81.py` |
| FR-82 | 전력·발열 예산 관리 | P2 | WP-05 / X-09 | M6 / 초기 필수이면 재배정; [recovery.md](recovery.md) | AT-35; `tests/acceptance/fr_82.py` |
| FR-83 | 프로젝트 개설 자동화 | P1 | WP-03 / X-10 | M6 / 초기 필수이면 재배정; [policy-and-accounting.md](policy-and-accounting.md) | AT-39; `tests/acceptance/fr_83.py` |
| FR-84 | 인퍼런스 입력·출력 품질 변화 감시 | P2 | WP-14 / X-06 | M6 / 초기 필수이면 재배정; [serving.md](serving.md) | AT-41; `tests/acceptance/fr_84.py` |
| FR-85 | 학습 데이터 사전 품질 검사 | P1 | WP-12 / X-04 | M6 / 초기 필수이면 재배정; [domain-and-state.md](domain-and-state.md) | AT-42; `tests/acceptance/fr_85.py` |
| FR-86 | 실험 재현 패키지 내보내기·가져오기 | P2 | WP-12 / X-04 | M6 / 초기 필수이면 재배정; [domain-and-state.md](domain-and-state.md) | AT-44; `tests/acceptance/fr_86.py` |
| FR-87 | 멀티노드 인퍼런스 그룹 관리 | P2·수요 시 초기 범위 재검토 | WP-14 / X-06 | M6 / 초기 필수이면 재배정; [serving.md](serving.md) | AT-45; `tests/acceptance/fr_87.py` |
| FR-88 | 모델 상주·퇴거와 로딩 우선순위 | P2 | WP-14 / X-06 | M6 / 초기 필수이면 재배정; [serving.md](serving.md) | AT-45·AT-53; `tests/acceptance/fr_88.py` |
| FR-89 | 승인된 대체 모델 전환 | P2 | WP-14 / X-06 | M6 / 초기 필수이면 재배정; [serving.md](serving.md) | AT-46; `tests/acceptance/fr_89.py` |
| FR-90 | 안전한 성능 프로파일링 세션 | P1 | WP-13 / X-08 | M6 / 초기 필수이면 재배정; [reporting.md](reporting.md) | AT-50·AT-55; `tests/acceptance/fr_90.py` |
| FR-91 | 이종 역할의 동시 실행 복합 작업 | P2 | WP-08 / X-07 | M6 / 초기 필수이면 재배정; [execution-contract.md](execution-contract.md) | AT-52; `tests/acceptance/fr_91.py` |
| FR-92 | 공통 기본 모델과 Multi-LoRA 관리 | P2 | WP-14 / X-06 | M6 / 초기 필수이면 재배정; [serving.md](serving.md) | AT-53; `tests/acceptance/fr_92.py` |

## NFR: 품질·운영 계약

| ID | 요구 | 단계 / 티켓 | 설계 | 측정·검증 |
|---|---|---|---|---|
| NFR-01 | API 일관성·중복 방지 | M1~3 / T-04/05/09 | [api-contract.md](api-contract.md) | AT-17; DB  병렬 재전송·실행/차감 중복 0; `tests/nonfunctional/nfr_01.py` |
| NFR-02 | 관측과 제어 분리 | M2~3 / T-07/11; R-02 | [reporting.md](reporting.md) | AT-07·16; collector/API 장애 중 로컬 실행·시간 집행 유지; `tests/nonfunctional/nfr_02.py` |
| NFR-03 | 접근 격리 | M1~3 / T-03/07; R-01 | [policy-and-accounting.md](policy-and-accounting.md) | AT-01·18; object/child/secret 경로 권한 거절·비밀 비노출; `tests/nonfunctional/nfr_03.py` |
| NFR-04 | 복구 가능성 | M3 / R-03 | [recovery.md](recovery.md) | AT-12·17; 격리 restore 후 UID/원장·고아 대조; `tests/nonfunctional/nfr_04.py` |
| NFR-05 | 호환성과 지원 범위 | M0-V~M3 / T-01/07/10; R-03 | [compatibility.md](compatibility.md) | AT-03·20; exact version/digest 행렬별 결과; `tests/nonfunctional/nfr_05.py` |
| NFR-06 | 운영 관측성 | M3 / R-02 | [reporting.md](reporting.md) | AT-09·12; workload/attempt/op correlation 및 누락 표시; `tests/nonfunctional/nfr_06.py` |
| NFR-07 | 성능·규모 | M3 / R-06 | [recovery.md](recovery.md) | AT-19; ENV-06 현재/성장/상한 부하와 p95/lag, 목표 미정이면 gate 실패; `tests/nonfunctional/nfr_07.py` |
| NFR-08 | 사용자 이해도 | M5 / R-05/06 | [scope.md](scope.md) | AT-13; 대표 사용자 무도움 여정; 접근성 확장은 AT-31/M6; `tests/nonfunctional/nfr_08.py` |
| NFR-09 | 확장 인터페이스 | M1 계약/M6 다중 / T-06/07; X-07 | [execution-contract.md](execution-contract.md) | AT-21; fake/실제 adapter 공통 계약, backend 고유 capability; `tests/nonfunctional/nfr_09.py` |
| NFR-10 | 변경 통제 | M1~3 기본/M6 심화 / T-09; R-01 | [policy-and-accounting.md](policy-and-accounting.md) | AT-17·24; snapshot revision·현재 변경 적용 범위 대조; `tests/nonfunctional/nfr_10.py` |
| NFR-11 | API·이벤트·데이터 버전 | M3 / T-04/11; R-03 | [api-contract.md](api-contract.md) | AT-20; 지원 SDK/API/report 혼재와 과거 조회; `tests/nonfunctional/nfr_11.py` |
| NFR-12 | backend·runtime capability 선언 | M1~4 / T-07/10; R-04 | [compatibility.md](compatibility.md) | AT-21; 미지원/미검증 조합 거절; `tests/nonfunctional/nfr_12.py` |
| NFR-13 | 실행 소유권과 연결 단절 | M1~3 / T-05/07/10 | [execution-contract.md](execution-contract.md) | AT-16·17; unknown 소유권·late 명령에서 중복 실행/반환 0; `tests/nonfunctional/nfr_13.py` |
| NFR-14 | 의존 서비스 장애 정책 | M3 / R-03 | [recovery.md](recovery.md) | AT-16·18; DB/IdP/storage 각각 fail policy·bounded retry; `tests/nonfunctional/nfr_14.py` |
| NFR-15 | 과부하 억제와 장애 영향 제한 | M3 / R-02/06 | [reporting.md](reporting.md) | AT-19; 다른 팀 cancel 지연·필수 원장/감사 유실 0; `tests/nonfunctional/nfr_15.py` |
| NFR-16 | 위치·접근·이동 비용 모델 | M3 계약/M6 다중 / R-02; X-04/07 | [execution-contract.md](execution-contract.md) | AT-21; 데이터 접근 불가 cluster 선택 거절; `tests/nonfunctional/nfr_16.py` |
| NFR-17 | 교체 가능한 통합 경계 | M1~3 계약/M6 다중 / T-06/07; X-07 | [execution-contract.md](execution-contract.md) | AT-21; runtime/storage/notification port 동일 핵심 시험; `tests/nonfunctional/nfr_17.py` |
| NFR-18 | 버전 혼재·마이그레이션 | M3 / R-03 | [recovery.md](recovery.md) | AT-20; DB/CRD 변환·version skew·파괴적 rollback 경계; `tests/nonfunctional/nfr_18.py` |

## AT: 통합 수용 시험 56개

AT-01~10·12~13·16~21의 P0 부분은 초기 출시 필수다. AT-01 예외 P1, AT-09 개발 세션 P1, AT-21 실제 다중 backend P2는 각각 확장 단계에서 나머지 기준을 추가한다. AT-22~56은 원래 확장 단계에 배정하되 동일 불변 조건의 P0 기본 검증은 앞 단계에서 수행한다. 예: AT-54 전체 EX-55/56은 M6, 기존 P0 실행 신원·반환 안전은 T-07/10에서 필수다.

| ID | 시나리오 / 원문 연결 | 단계 / 티켓 | 시험 환경·예정 위치 | 합격 기준 (원문) |
|---|---|---|---|---|
| AT-01 | 두 사용자의 UI·CLI·API 제출 / FR-01~05 | M1~M3+M5; 예외 P1 M6 / T-03/04/07; R-01/05; X-01 | DB/API·실제 K8s·UI; `tests/acceptance/at_01.py` | 타 프로젝트·queue·node·secret 접근이 거절되고 감사 기록이 남는다. |
| AT-02 | 두 팀의 quota 경쟁과 유휴 대여 / FR-06~12 | M2~M3 / T-09/10; R-01 | DB 경쟁+실제 GPU; `tests/acceptance/at_02.py` | 상한 준수, 대여 가능 자원 활용, 반환 정책대로 회수, 대기 이유 일치 |
| AT-03 | 2노드 이상 실제 학습 / FR-20~23 | M0-V/M2 / T-10 | 실제 GPU 2노드; `tests/acceptance/at_03.py` | 모든 worker가 준비 후 진행하고 결과·rank별 로그·전체 종료를 확인한다. |
| AT-04 | 한 worker 준비 실패 / FR-21·23·26 | M2 / T-10/11 | 실제 GPU 2노드; `tests/acceptance/at_04.py` | timeout 후 부분 자원을 정리하고 정책대로 재대기·실패한다. |
| AT-05 | checkpoint 회수·재개 / FR-14·15·24·25 | M2 / T-09/11 | 실제 GPU+저장소; `tests/acceptance/at_05.py` | 완료된 checkpoint에서 학습 상태가 복원되고 논리적 작업의 시간·회계가 이어진다. |
| AT-06 | 반복 자원 회수 압력 / FR-08·25 | M2 / T-10/11 | 실제 GPU 경쟁; `tests/acceptance/at_06.py` | 최소 보호시간 안의 일반 회수를 방지하고 보호 만료 후 필요한 자원을 반환한다. |
| AT-07 | ETA 보고 누락·정지·수집기 장애 / FR-29~32 | M2 / T-11 | SDK/fake+실제 GPU; `tests/acceptance/at_07.py` | 개별 누락과 전역 장애를 구분하고 유예·경고·정책을 적용한다. ETA 알 수 없음이 표시된다. |
| AT-08 | 최대시간 만료와 사용자 취소 / FR-14·25·26 | M2 / T-09/10/11 | DB+실제 GPU; `tests/acceptance/at_08.py` | 저장·정리 유예 이후 전체 자원이 해제되고 자동 재시도가 작업을 부활시키지 않는다. |
| AT-09 | 작업 복제·캐시·결과 확인 / FR-33~39 | M3 / R-02 | API+storage+실제 GPU; `tests/acceptance/at_09.py` | 버전·권한을 유지해 재실행하고 로그·artifact·준비시간을 확인한다. |
| AT-10 | 학습 경쟁 중 운영 인퍼런스 / FR-49·50 | M4 / R-04 | 실제 serving+학습 GPU; `tests/acceptance/at_10.py` | 최소 용량 보호, 응답 지표 관측, 유휴로 인한 오종료 없음. 합의된 SLO 준수 |
| AT-11 | 동시 작업의 예산 경계와 재시도 / FR-15~17 | M6; 초기 필수면 M2~3 / X-02 | 실제 PostgreSQL+GPU; `tests/acceptance/at_11.py` | 중복 차감·예산 예약 경쟁을 처리하고 설정된 오차 안에서 실행을 제한한다. |
| AT-12 | GPU 오류·점검·control plane 재시작 / FR-54~56, NFR-04 | M3 / R-01/03 | 실제 K8s/GPU+격리 복원; `tests/acceptance/at_12.py` | 신규 배치 차단, 기존 작업 처리, 복구 후 고아·중복 자원 탐지, 정책·기록 보존 |
| AT-13 | 신규 사용자 대표 여정 / FR-34·37·44~47 | M1/M3+M5 / T-06; R-02/05 | 대표 사용자 CLI/UI; `tests/acceptance/at_13.py` | 도움 없이 제출·대기 이유·진행·결과·재실행을 수행하고 장애 시 다음 행동을 찾는다. |
| AT-14 | Pipeline·모델 배포·롤백 / FR-40~43·51·52 | M6 / X-03/04/06 | Pipeline+storage+serving; `tests/acceptance/at_14.py` | 단계별 자원 분리, 계보 추적, 실패한 배포에서 이전 버전 복원 |
| AT-15 | 고급 최적화 기능별 실험 / FR-18·19·27·28·53·58 | M6 기능별 / X-01/07 | 실제 GPU/추가 cluster; `tests/acceptance/at_15.py` | elastic·재배치·공유·예약·멀티클러스터 각각 학습 의미·권한·회계·서비스 품질 검증 |
| AT-16 | 관리 계층과 실행 클러스터 연결 단절 / NFR-13·14 | M1~M3 / T-05/07/10; R-03 | fake+실제 K8s/GPU 단절; `tests/acceptance/at_16.py` | 상태를 관측 불가로 표시한다. 실행 중복·성급한 quota 반환을 막고 재연결 후 상태와 회계를 정합화한다. |
| AT-17 | 명령·이벤트 중복·역순·controller 재기동 / NFR-01·04·13 | M1~M3 / T-04/05/07/08/09 | DB/fake+실제 K8s; `tests/acceptance/at_17.py` | 이전 세대의 명령이 최신 취소를 덮지 않는다. 중복 실행·차감 없이 원하는 상태로 수렴한다. |
| AT-18 | 저장소·레지스트리·예산 서비스 장애 / NFR-14, FR-12·24 | M2~M3 / T-11; R-02/03 | 의존성 장애 주입; `tests/acceptance/at_18.py` | 신규 실행을 정책대로 보류하고, 기존 작업은 장애 유형별로 처리한다. 불완전 checkpoint를 복원하지 않는다. |
| AT-19 | 특정 팀의 제출·로그 폭주 / NFR-07·15 | M3 / R-03/06 | 합의된 규모 부하; `tests/acceptance/at_19.py` | 제한·backpressure가 작동한다. 합의된 부하에서 다른 팀의 조회·종료 명령 목표 지연을 유지한다. |
| AT-20 | 구·신 API/SDK/controller와 스키마 변경 / NFR-11·18 | M3 / R-03 | 지원 버전 혼재 DB/K8s; `tests/acceptance/at_20.py` | 지원 버전 호환, 지원 불가 버전의 명확한 거절, 과거 작업 조회와 데이터 보존을 확인한다. |
| AT-21 | backend capability·데이터 접근 제약 / NFR-12·16·17 | M1/M3 계약; M6 다중 실제 / T-06/07; X-07 | fake+K8s; 후속 multi-cluster; `tests/acceptance/at_21.py` | 모의 backend에서도 핵심 계약을 검증하고 미지원 기능·접근 불가 데이터 요청을 거절한다. 실제 다중 클러스터는 P2 범위로 시험한다. |
| AT-22 | 저장된 화면·초안·협업 권한 / FR-59·61·62 | M6; 원래 P0 기본은 M1~M4 별도 / X-03/05 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_22.py` | 공유 링크로 타 프로젝트 데이터가 노출되지 않는다. 복구된 초안은 제출 시 최신 정책을 검사한다. |
| AT-23 | 빠른 시작·템플릿 버전 변경 / FR-60·78 | M6; 원래 P0 기본은 M1~M4 별도 / X-04/05 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_23.py` | 작은 확인 실행의 사용량을 기록하고, 검증 범위·폐기 안내·실행 버전 보존을 확인한다. |
| AT-24 | 정기 실행·queue 보류·일괄 처리 / FR-63~65 | M6; 원래 P0 기본은 M1~M4 별도 / X-01/03/05 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_24.py` | 중복·누락·시간대 정책이 적용된다. 보류와 실행 중 회수를 구분하고 부분 실패 결과를 남긴다. |
| AT-25 | 정책 모의 평가·용량 전망 / FR-66·74 | M6; 원래 P0 기본은 M1~M4 별도 / X-01/02 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_25.py` | 모의 실행이 배치·회계를 바꾸지 않는다. 상태 시점·가정·정책 제약과 물리 부족을 구분한다. |
| AT-26 | 사전 준비·용량 부족·checkpoint 정리 / FR-67·71·72 | M6; 원래 P0 기본은 M1~M4 별도 / X-04 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_26.py` | 필요 없는 GPU를 점유하지 않는다. 완료 검증·전송 제한·보존·활성 참조 보호를 확인한다. |
| AT-27 | 지원 진단·담당자 이관·사용량 정정 / FR-68·69·73 | M6; 원래 P0 기본은 M1~M4 별도 / X-02/08/10 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_27.py` | 진단자료에서 비밀을 제외한다. 이관 후 과거 소유·회계 유지, 장애 정정의 원본·사유·상쇄 이력을 확인한다. |
| AT-28 | 인퍼런스 호출 폭주·신규 버전 배포 / FR-75·76 | M6; 원래 P0 기본은 M1~M4 별도 / X-06 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_28.py` | 호출자 한도를 지키고 다른 호출자 영향을 관측한다. warmup·단계 전환·롤백을 시험 예산 안에서 수행한다. |
| AT-29 | credential 만료·webhook 재전달 / FR-70·77 | M6; 원래 P0 기본은 M1~M4 별도 / X-04/08 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_29.py` | 만료 영향·지원되는 갱신을 표시한다. 서명·이벤트 ID·수신 권한·중복 처리·전달 실패를 확인한다. |
| AT-30 | 실행 옵션 비교·대기 해결·모드 전환 / EX-01~03 | M6; 원래 P0 기본은 M1~M4 별도 / X-01/05 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_30.py` | 비교 후보의 권한·예산·불확실성을 표시하고 변경 제출을 재검사한다. 모드 전환으로 값이 유실되거나 정책을 우회하지 않는다. |
| AT-31 | 개발 환경 전환·접근성 여정 / EX-04~05 | M6; 원래 P0 기본은 M1~M4 별도 / X-03/05 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_31.py` | 변경 코드·환경을 고정한 새 작업에서 실행한다. 키보드와 화면 읽기 도구로 제출·상태·오류·취소를 수행한다. |
| AT-32 | 멀티노드 효율·느린 worker·학습 이상 / EX-06~08 | M6; 원래 P0 기본은 M1~M4 별도 / X-08 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_32.py` | 같은 학습 의미로 규모를 비교하고 고의로 지연시킨 rank를 관측한다. NaN·정체 탐지는 설정한 정책만 적용하며 계측 누락을 구분한다. |
| AT-33 | checkpoint 복구 리허설·품질 승격 / EX-09~10 | M6; 원래 P0 기본은 M1~M4 별도 / X-04 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_33.py` | 손상·누락된 복구본은 실패로 표시한다. 정상본은 지원 조합에서 학습을 이어가고 평가 미달·미확인 모델은 설정된 승격 조건을 통과하지 못한다. |
| AT-34 | 처리량·I/O 혼잡·중복 실험 / EX-11~13 | M6; 원래 P0 기본은 M1~M4 별도 / X-04/05/08 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_34.py` | 준비·실패 구간과 유효 처리량을 분리한다. 동시 저장·읽기 부하가 합의된 제한을 따르며 반복 seed 실험은 허용하고 타 팀 작업 정보는 노출하지 않는다. |
| AT-35 | 완료 기한·전력 제약 / EX-14~15 | M6; 원래 P0 기본은 M1~M4 별도 / X-01/09 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_35.py` | 기한 초과·예측 불가·시간대를 시험한다. 기한만으로 quota·예약을 우회하지 않는다. 전력 계측 누락과 제어 미지원·실패·원복을 구분한다. |
| AT-36 | 성능 저하·업그레이드·설정 불일치 / EX-16~18 | M6; 원래 P0 기본은 M1~M4 별도 / X-04/09 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_36.py` | 기준선 대비 저하를 탐지하고 변경 전후 동일 기준 작업을 비교한다. 허용된 차이와 무단 변경을 구분하며 안전한 중단·복구 경계를 검증한다. |
| AT-37 | 장애 알림 묶음·복구 훈련 / EX-19~20 | M6; 원래 P0 기본은 M1~M4 별도 / X-08/09 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_37.py` | 공통 장애에 알림을 묶되 개별 작업 상태와 접근 격리를 유지한다. 격리된 복구 훈련에서 원장·실행 정합성과 실측 RPO/RTO를 보고한다. |
| AT-38 | 보안 등급·이미지·데이터 정책 / EX-21~23 | M6; 원래 P0 기본은 M1~M4 별도 / X-04/09/10 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_38.py` | 직접 API·controller 경로에서도 정책을 검사한다. 검증 서비스 실패, 이미지 신뢰 철회, 데이터 권한 만료 시 정의한 처리를 적용하고 사유를 남긴다. |
| AT-39 | 외부 접근 만료·프로젝트 개설 실패 / EX-24~25 | M6; 원래 P0 기본은 M1~M4 별도 / X-10 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_39.py` | 만료 후 신규 접근을 막고 활성 세션·작업 정책을 적용한다. 개설 중 부분 실패 후 재시도해 중복 queue·볼륨·권한 확대가 발생하지 않는다. |
| AT-40 | 인퍼런스 취소·배치·서비스 등급 / EX-26~28 | M6; 원래 P0 기본은 M1~M4 별도 / X-06 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_40.py` | 대기·실행·streaming 중 취소와 지원 한계를 검증한다. 부하에서 배치·동시성 한도·등급별 응답 목표·기아 방지 기준을 충족한다. |
| AT-41 | 실제 요청 비교·품질 변화 감시 / EX-29~30 | M6; 원래 P0 기본은 M1~M4 별도 / X-06 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_41.py` | 허용된 표본만 복제하고 사용자 응답·외부 부작용과 격리한다. 기준 버전·표본 부족·정답 지연을 표시하며 승인 없는 재학습·배포가 없다. |
| AT-42 | 데이터 손상·품질 검사 / EX-31~32 | M6; 원래 P0 기본은 M1~M4 별도 / X-04 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_42.py` | 누락·체크섬 불일치·깨진 샘플·스키마 오류를 구분한다. 표본 검사를 전체 통과로 표현하지 않고 원본을 변경하지 않는다. |
| AT-43 | 삭제 영향·단계 결과 재사용 / EX-33~34 | M6; 원래 P0 기본은 M1~M4 별도 / X-03/04 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_43.py` | 활성·과거 참조와 조회 권한을 구분한다. 입력·환경·seed 변경, 결과 삭제·권한 회수 시 부적절한 재사용을 막고 캐시 hit도 출처를 남긴다. |
| AT-44 | 재현 패키지 이동·재현성 검증 / EX-35~36 | M6; 원래 P0 기본은 M1~M4 별도 / X-04 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_44.py` | 누락 자산·구버전·권한 없는 참조·secret 포함을 검사한다. 새 환경에서 새 실행으로 제출하고 동일성·허용 편차·검증 불가를 구분한다. |
| AT-45 | 멀티노드 serving·모델 로딩 / EX-37~38 | M6; 분산 추론 초기 필수면 M4 / X-06 | 실제 GPU 2+노드 모델 replica; `tests/acceptance/at_45.py` | 실제 2노드 이상 모델 replica의 부분 준비·worker 장애·교체를 시험한다. 준비 전 트래픽, 진행 중 강제 퇴거, 중복 로딩을 방지하고 용량 부족을 설명한다. |
| AT-46 | 대체 모델·외부망 차단 운영 / EX-39~40 | M6; 원래 P0 기본은 M1~M4 별도 / X-06/09 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_46.py` | 승인 범위 밖 전환·도구 부작용 중복·streaming 출력 혼합이 없다. 차단된 외부망에서 설치·업데이트·기준 실행을 검증하고 누락 의존성을 보고한다. |
| AT-47 | 보조 자원 고갈·희소 자원 확보 실패 / EX-41~42 | M6; 원래 P0 기본은 M1~M4 별도 / X-01/04/09 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_47.py` | 임시 저장소·파일 수·객체 수의 관측/강제 지원을 구분한다. 외부 슬롯 확보 실패·만료·중복 이벤트에도 GPU 장기 점유·중복 승인 없이 정리한다. |
| AT-48 | 대량 복구·정책 단계 적용 / EX-43~44 | M6; 원래 P0 기본은 M1~M4 별도 / X-01/09 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_48.py` | 다수 작업 복구 시 팀·클러스터 한도와 공정성을 유지한다. 정책 일부 적용·중단·되돌리기의 버전·실행 영향을 기록하고 회계를 초기화하지 않는다. |
| AT-49 | 정기 운영 점검·권한 설명 / EX-45~46 | M6; 원래 P0 기본은 M1~M4 별도 / X-08/09 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_49.py` | 제출부터 결과 저장까지 장애 단계를 식별한다. 실제 정책 결정과 설명이 일치하고 타 팀 정보·secret을 노출하지 않는다. |
| AT-50 | 프로파일링 충돌·공용 비용 배분 / EX-47~48 | M6; 원래 P0 기본은 M1~M4 별도 / X-02/08 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_50.py` | 세션 충돌·강제 종료·도구 실패 후 설정 복원과 결과 접근을 확인한다. 공용·작업·예약 유휴 비용의 중복·누락과 미배분액을 검증한다. |
| AT-51 | 진행 보고 이상·ETA 오차 평가 / EX-49~50 | M6; 원래 P0 기본은 M1~M4 별도 / X-08 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_51.py` | 다른 attempt·중복·역순·정상 재개·단위 변경을 구별한다. 당시 예측을 보존하고 완료·중단 표본을 분리해 미래 정보 유입 없이 오차를 평가한다. |
| AT-52 | 복합 역할 장애·비동기 checkpoint / EX-51~52 | M6; 원래 P0 기본은 M1~M4 별도 / X-04/07 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_52.py` | 역할 일부 준비 실패·생성 과잉·필수 역할 장애·전체 취소를 시험한다. 상태 staging과 영구 저장 완료를 구분하고 저장 중 실패·메모리 초과·동시 저장 한도를 검증한다. |
| AT-53 | adapter 권한·인퍼런스 캐시 / EX-53~54 | M6; 원래 P0 기본은 M1~M4 별도 / X-06 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_53.py` | 기본 모델·adapter 불일치와 무권한 요청을 거절한다. 다른 tenant·모델·설정의 캐시 오사용, 권한 회수·퇴거 중 진행 요청의 처리를 검증한다. |
| AT-54 | 실행 신원 만료·자원 반환 / EX-55~56 | M6; 원래 P0 기본은 M1~M4 별도 / X-09/10 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_54.py` | 잘못된 audience·소유 작업·만료 토큰을 거절한다. 단절 시 정해진 정책을 따르고 반환 후 잔존 프로세스·파일·마운트·자격 증명을 검사한다. 미확인 자원은 재배정하지 않는다. |
| AT-55 | 시계열 폭주·상세 수집 전환 / EX-57~58 | M6; 원래 P0 기본은 M1~M4 별도 / X-08 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_55.py` | 높은 라벨 조합과 수집 폭주를 제한한다. 필수 보고·회계·감사는 유지하고 상세 수집의 만료·강제 종료·수집기 재시작 후 한도와 원복을 확인한다. |
| AT-56 | 주 관리 경로 장애·지속 정합성 검사 / EX-59~60 | M6; 원래 P0 기본은 M1~M4 별도 / X-09 | 기능별 실제 통합/장애 환경; `tests/acceptance/at_56.py` | 비상 경로가 선언된 장애 범위에서만 제한적으로 동작하고 사후 감사가 남는다. 고아 자원·회계 누락·관측 지연을 구별하며 불확실한 상태를 임의 종료·반환·원장 삭제로 고치지 않는다. |

## EX: 확장 수용 조건 60개

모든 EX는 연결된 기본 FR을 대체하지 않는다. 단계는 원문 P1/P2를 보존한다. 초기 설계에 안전 원칙이 포함되어도 EX 전체 구현/검증 완료가 아니다.

| ID | 기능·원문 연결/단계 | 구현 배정 | 관련 시험 | 적용 이유·추가 수용 기준 |
|---|---|---|---|---|
| EX-01 | 실행 옵션 비교·보강 / FR-31·46·48 / P1 | X-01/05; M6, 원문 조건 충족 시 채택 | AT-30; `tests/extensions/ex_01.py` | 권한 내 후보의 대기·준비·실행·예상 완료시간과 자원시간을 각각 표시한다. 기준 측정·갱신시각·예측 범위·부족한 근거를 공개한다. GPU 증가에 비례한 속도 향상을 가정하지 않으며 후보 선택 후 재검사한다. |
| EX-02 | 문제 해결 동작 연결·보강 / FR-34·44 / P1 | X-01/05; M6, 원문 조건 충족 시 채택 | AT-30; `tests/extensions/ex_02.py` | 대기·실패 사유에서 자원 변경·허용 유형 선택·권한 요청으로 이동한다. 설정 diff·예산·회수 조건의 영향을 확인하고 최신 정책을 검사한다. 실행 변경에 재시작이 필요하면 명시한다. |
| EX-03 | 간편·고급 모드·신규 / FR-79 / P1 | X-01/05; M6, 원문 조건 충족 시 채택 | AT-30; `tests/extensions/ex_03.py` | 목적 중심 입력과 고급 입력 사이에서 값·검증 오류를 보존한다. 숨겨진 기본값을 최종 요약에서 확인할 수 있고 고급 옵션으로 조직 정책을 우회하지 못한다. |
| EX-04 | 개발 환경의 학습 전환·보강 / FR-35·38 / P1 | X-03/05; M6, 원문 조건 충족 시 채택 | AT-31; `tests/extensions/ex_04.py` | IDE·노트북의 코드 변경분·패키지·이미지·데이터 참조를 고정해 새 작업으로 제출한다. 저장되지 않은 셀 상태나 메모리 객체는 자동 재현되지 않음을 표시하고, secret은 복사하지 않고 권한 있는 참조를 사용한다. |
| EX-05 | 접근성·키보드 조작·보강 / NFR-08 / P1 | X-03/05; M6, 원문 조건 충족 시 채택 | AT-31; `tests/extensions/ex_05.py` | 제출·검색·상태 확인·오류 수정·취소를 키보드로 수행한다. 포커스 순서·입력 라벨·상태 텍스트·화면 읽기 지원을 검증하고 색상만으로 상태를 구분하지 않는다. 대상 도구와 세부 기준은 설계에서 고정한다. |
| EX-06 | 분산 학습 확장 효율·보강 / FR-20·48 / P1 | X-08; M6, 원문 조건 충족 시 채택 | AT-32; `tests/extensions/ex_06.py` | 모델·데이터·정밀도·학습량·global batch 조건을 기록해 1·2·4노드 등 가능한 규모를 비교한다. 처리량·완료시간·GPU-hour와 기준 대비 효율을 제시한다. batch 의미가 달라진 결과나 단일 노드에 안 들어가는 모델은 별도로 표시하고 가장 작은 실행 가능 구성을 기준으로 삼는다. |
| EX-07 | 느린 rank·worker 탐지·보강 / FR-23·37 / P1 | X-08; M6, 원문 조건 충족 시 채택 | AT-32; `tests/extensions/ex_07.py` | rank별 데이터 로딩·계산·collective 대기와 계측 범위·시각 오차를 표시한다. 지연한 rank와 원인 후보를 구분하고 계측 누락을 느린 worker로 확정하지 않는다. 관측 오버헤드를 측정하고 자동 격리는 별도 정책으로 제한한다. |
| EX-08 | 학습 이상 감지·보강 / FR-29·32 / P1 | X-08; M6, 원문 조건 충족 시 채택 | AT-32; `tests/extensions/ex_08.py` | 모델·단계별 NaN/Inf·loss 발산·진행 정체 기준과 유예를 설정한다. 기본 동작은 알림이며 중단은 명시적으로 설정한 정책에만 따른다. 수집 장애·정상 평가·저장 구간을 구별하고 변경 파라미터로 조용히 재실행하지 않는다. |
| EX-09 | checkpoint 복구 리허설·보강 / FR-24·72 / P1 | X-04; M6, 원문 조건 충족 시 채택 | AT-33; `tests/extensions/ex_09.py` | 원본을 변경하지 않는 검증 실행에서 모델·optimizer·진행 상태를 로드하고 다음 학습 단계를 수행한다. sharded checkpoint의 필요한 world size·메모리 조건을 유지하며 축소 검증 불가를 표시한다. 검증된 조합·시간·결과를 기록하고 원래 실행으로 이벤트·회계를 섞지 않는다. |
| EX-10 | 품질 기준별 모델 승격·보강 / FR-41·43·76 / P1 | X-04; M6, 원문 조건 충족 시 채택 | AT-33; `tests/extensions/ex_10.py` | 버전 있는 평가셋·기준 모델·지표·임계값으로 승격을 검사한다. 미달·평가 실패·정답 부족을 구분하고 통과로 처리하지 않는다. 예외 승인은 권한·사유를 남기며 서비스 지연 검사와 모델 품질 검사를 구분한다. |
| EX-11 | 유효 처리량 대시보드·보강 / FR-15·37·55 / P1 | X-04/05/08; M6, 원문 조건 충족 시 채택 | AT-34; `tests/extensions/ex_11.py` | samples/s·tokens/s와 할당 GPU-hour, 준비·실패·재계산 구간을 함께 표시한다. 비교 가능한 작업군만 집계하고 유효 완료량의 정의·계측 누락·공유 GPU 귀속 한계를 명시한다. 처리량 지표로 회계 원장을 대체하지 않는다. |
| EX-12 | 저장소·네트워크 혼잡 제어·보강 / FR-39·67·71 / P1 | X-04/05/08; M6, 원문 조건 충족 시 채택 | AT-34; `tests/extensions/ex_12.py` | 데이터 읽기·전송·checkpoint 쓰기의 동시성·대역폭 제어 가능 범위를 선언한다. 지원되는 준비·저장 작업의 폭주를 제한하고 운영 인퍼런스와 긴급 checkpoint의 보호 기준을 적용한다. 임의 사용자 I/O까지 강제하지 못하는 backend는 그 한계를 표시한다. |
| EX-13 | 유사 작업 중복 경고·신규 / FR-80 / P1 | X-04/05/08; M6, 원문 조건 충족 시 채택 | AT-34; `tests/extensions/ex_13.py` | 코드·이미지·데이터 버전·설정·seed의 비교 가능한 지문을 사용한다. 사용자가 볼 수 있는 실행만 안내하고 명시적인 반복 실험은 계속 제출할 수 있다. 유사성은 동일 결과의 보장이 아니며 전송 재시도 멱등성은 별도로 유지한다. |
| EX-14 | 완료 기한 기반 제안·신규 / FR-81 / P2 | X-01/09; M6, 원문 조건 충족 시 채택 | AT-35; `tests/extensions/ex_14.py` | 희망 완료시각·시간대·예산·허용 자원에 맞는 후보와 미달 가능성을 표시한다. 기한은 최대 실행시간·시작 예약과 별개다. 예측 불가를 허용하고, 기한 도달 시 자동 취소·우선순위 상승은 별도 정책 없이는 수행하지 않는다. |
| EX-15 | 전력·발열 예산·신규 / FR-82 / P2 | X-01/09; M6, 원문 조건 충족 시 채택 | AT-35; `tests/extensions/ex_15.py` | GPU·서버·랙의 센서 범위와 추정/실측을 구분하고 서로 다른 범위의 전력을 중복 합산하지 않는다. 검증된 장치에서만 전력 제한·배치 제어를 적용하며 설정 권한·공유 영향·원복을 기록한다. 하드웨어 보호 장치를 대체하지 않고 계측 단절을 정상값으로 처리하지 않는다. |
| EX-16 | 노드 성능 기준선·보강 / FR-06·54 / P1 | X-04/09; M6, 원문 조건 충족 시 채택 | AT-36; `tests/extensions/ex_16.py` | 같은 GPU·드라이버·전력 설정·네트워크 조건에서 기준 작업의 성능과 편차를 기록한다. 공유 부하·열 제한·계측 부족을 구분하고 반복 저하를 알린다. 재검사·격리·복귀 절차를 정의하며 사용 중 파괴적인 진단을 실행하지 않는다. |
| EX-17 | 소규모 업그레이드 검증·보강 / FR-56·78, NFR-05·18 / P1 | X-04/09; M6, 원문 조건 충족 시 채택 | AT-36; `tests/extensions/ex_17.py` | 일부 노드·테스트 환경에서 대표 멀티노드 학습·복구·인퍼런스·SDK 호환을 검증한다. 전후 결과와 영향 범위를 비교해 확대·중단한다. 되돌릴 수 없는 변경은 사전 복구 계획을 요구하고 무조건 롤백 가능하다고 표시하지 않는다. |
| EX-18 | 설정 불일치 탐지·보강 / FR-05·56, NFR-10 / P1 | X-04/09; M6, 원문 조건 충족 시 채택 | AT-36; `tests/extensions/ex_18.py` | 승인된 기준과 실제 설정의 차이·출처·최초 관측·예외 만료를 표시한다. 동적 필드·승인 예외를 구분하고 기본은 알림이다. 자동 복구는 선택된 설정에만 적용하며 관리자 긴급 조치를 무한히 덮어쓰지 않는다. |
| EX-19 | 장애 알림 묶음·상태 페이지·보강 / FR-47·55·68 / P1 | X-08/09; M6, 원문 조건 충족 시 채택 | AT-37; `tests/extensions/ex_19.py` | 공통 의존성 장애의 알림을 묶되 각 작업의 상태·오류를 보존한다. 원인 확정과 추정을 구분하고 진행·복구·해결 시각을 표시한다. 상태 페이지에도 프로젝트 접근 권한을 적용하고 외부 공개는 기본 동작이 아니다. |
| EX-20 | 복구 훈련·실측 목표·보강 / FR-56, NFR-04 / P1 | X-08/09; M6, 원문 조건 충족 시 채택 | AT-37; `tests/extensions/ex_20.py` | 격리된 시험 또는 승인된 훈련 범위에서 제어 계층·노드·저장소 상실을 재현한다. 실측 RPO(손실 데이터 시간 범위)·RTO(복구 소요시간), 중복 실행·원장 정합성·복구 불가 자산을 보고한다. 목표·훈련 범위·정리 책임자를 사전에 정한다. |
| EX-21 | 워크로드 보안 등급·보강 / FR-02·03, NFR-03 / P1 | X-04/09/10; M6, 원문 조건 충족 시 채택 | AT-38; `tests/extensions/ex_21.py` | 일반 연구·민감 데이터·운영 서비스의 컨테이너 권한·호스트 접근·네트워크·볼륨 정책을 버전 관리한다. 모든 제출 경로에 적용하며 등급 변경의 기존 실행 영향과 기간 있는 예외를 기록한다. 검증한 격리 수준과 한계를 명시한다. |
| EX-22 | 실행 이미지 신뢰 검증·보강 / FR-12·33·78 / P1 | X-04/09/10; M6, 원문 조건 충족 시 채택 | AT-38; `tests/extensions/ex_22.py` | 이미지 digest 기준으로 허용 저장소·서명·검사 결과·유효기간을 검사한다. 검증 서비스 장애 시 보류·예외 정책을 적용하고 신뢰 철회 시 신규 실행과 기존 실행 처리를 구분한다. 승인된 기준과 검사 도구 버전을 기록한다. |
| EX-23 | 데이터 사용 조건·보강 / FR-02·12·40 / P2 | X-04/09/10; M6, 원문 조건 충족 시 채택 | AT-38; `tests/extensions/ex_23.py` | 데이터의 사용 가능 프로젝트·목적·만료·재배포 조건을 버전 관리하고 준비·실행·공유 때 검사한다. 기존 작업·캐시·파생 모델의 만료 후 처리 정책을 정의한다. 목적 라벨만으로 실제 사용 목적을 완전히 검증할 수 있다고 주장하지 않는다. |
| EX-24 | 임시 외부 협업자 접근·보강 / FR-01·02·70 / P2 | X-10; M6, 원문 조건 충족 시 채택 | AT-39; `tests/extensions/ex_24.py` | 초대자·후원 담당자·프로젝트·만료일·연장 이력을 관리한다. 만료 후 신규 접근을 거절하고 활성 세션·토큰·실행 작업은 정한 정책대로 처리한다. 기존 결과의 소유·감사 기록을 유지한다. |
| EX-25 | 프로젝트 개설 자동화·신규 / FR-83 / P1 | X-10; M6, 원문 조건 충족 시 채택 | AT-39; `tests/extensions/ex_25.py` | 버전 있는 개설 템플릿으로 권한·queue·quota·저장소·담당자를 구성한다. 상위 조직 한도를 검사하고 요청 ID로 재시도를 중복 제거한다. 부분 성공·복구 가능한 단계·고아 자원을 표시하며 정리 중 사용자 데이터를 임의 삭제하지 않는다. |
| EX-26 | 요청 기한·취소 전파·보강 / FR-49·75 / P1 | X-06; M6, 원문 조건 충족 시 채택 | AT-40; `tests/extensions/ex_26.py` | 대기열·gateway·실행 엔진에 기한과 취소 신호를 전달한다. 대기 요청을 제거하고 실행 중·streaming 취소의 지원 범위와 자원 해제 확인을 표시한다. 즉시 GPU 연산 중단을 보장하지 않으며 취소 이후 사용량도 실제 계측대로 기록한다. |
| EX-27 | 배치·동시성 조정·보강 / FR-50·51·76 / P1 | X-06; M6, 원문 조건 충족 시 채택 | AT-40; `tests/extensions/ex_27.py` | 모델·엔진별 배치 방식, 최대 대기·배치 크기·동시성·메모리 상한을 검증한다. 처리량뿐 아니라 p95/p99 지연·오류·품질을 비교하고 설정 변경을 버전 관리한다. stateless 배치·상태 있는 요청·LLM 연속 배치의 지원을 구분한다. |
| EX-28 | 서비스 등급별 요청 처리·보강 / FR-50·75 / P1 | X-06; M6, 원문 조건 충족 시 채택 | AT-40; `tests/extensions/ex_28.py` | 인증된 호출자와 정책으로 대화형·배치 등급을 부여하고 별도 대기·용량·우선순위를 적용한다. 사용자가 헤더만 바꿔 등급을 올리지 못한다. 낮은 등급의 무기한 기아를 제한하고 등급별 응답 목표·과부하 처리를 시험한다. |
| EX-29 | 실제 요청 기반 비교 검증·보강 / FR-76 / P2 | X-06; M6, 원문 조건 충족 시 채택 | AT-41; `tests/extensions/ex_29.py` | 승인된 표본·비율·예산으로 요청을 새 버전에 복제하고 사용자 응답에는 반영하지 않는다. 민감정보·보존·정답 연결 정책을 적용하고 외부 도구 호출·쓰기 부작용을 차단한다. 품질·지연·실패를 비교하며 운영 용량을 침해하면 중단한다. |
| EX-30 | 입력·출력 품질 변화·신규 / FR-84 / P2 | X-06; M6, 원문 조건 충족 시 채택 | AT-41; `tests/extensions/ex_30.py` | 입력 분포 변화와 실제 품질 저하를 구분한다. 기준 버전·표본 수·시간창·정답 지연·계측 범위를 표시하고 최소 표본 미달은 미확인으로 둔다. 평가기 변경을 기록하고 자동 재학습·승격은 별도 승인된 정책으로만 연결한다. |
| EX-31 | 데이터·모델 무결성 검사·보강 / FR-39·67 / P1 / 외부 전송·공유 캐시·대형 자산. 신뢰할 수 있는 버전별 파일 목록·크기·체크섬 필요 | X-04; M6, 원문 조건 충족 시 채택 | AT-42; `tests/extensions/ex_31.py` | 누락·손상·부분 전송·검증 불가를 구분하고 실패한 버전은 사용 보류한다. 검증된 불변 버전과 실행 참조를 연결해 검사 후 파일 교체를 탐지하거나 방지한다. 체크섬 일치는 내용의 품질이나 출처 신뢰를 보장하지 않는다. 전체/표본 검사와 검사 비용을 표시한다. |
| EX-32 | 학습 데이터 품질 검사·신규 / FR-85 / P1 / 이미지·텍스트·표 등 지원 데이터 유형과 검사 규칙이 정의된 작업 | X-04; M6, 원문 조건 충족 시 채택 | AT-42; `tests/extensions/ex_32.py` | 깨진 샘플·빈 값·스키마·범위·라벨 형식 등을 버전 있는 규칙으로 검사한다. 샘플 수·검사 범위·실패 위치·규칙 버전을 기록하고 전체·표본·미검사를 구분한다. 의미상 정답 여부를 자동 보장하지 않는다. 원본 수정·샘플 제외는 별도 명시적 변환으로 새 버전을 만든다. |
| EX-33 | 변경·삭제 영향 조회·보강 / FR-43·57·72 / P1 / 데이터·모델·이미지·템플릿의 계보와 참조 목록 존재 | X-03/04; M6, 원문 조건 충족 시 채택 | AT-43; `tests/extensions/ex_33.py` | 현재 실행·서비스 참조와 과거 재현용 참조를 구분한다. 삭제 전 영향을 보여주고 실행 시 참조를 재검사해 동시 변경을 처리한다. 현재 접근 권한에 따라 정보를 숨기며 미추적 외부 참조는 미확인으로 표시한다. 복구용 고정 자산을 단순 정리로 삭제하지 않는다. |
| EX-34 | Pipeline 단계 결과 재사용·보강 / FR-39·41 / P1 / 반복 전처리·임베딩·평가. 코드·환경·불변 입력·설정·seed를 식별 가능 | X-03/04; M6, 원문 조건 충족 시 채택 | AT-43; `tests/extensions/ex_34.py` | 캐시 키와 원래 실행·결과를 기록한다. 결과 존재·무결성·현재 권한을 확인하고 삭제·권한 회수·의존성 변경 시 재사용하지 않는다. 비결정적 단계·외부 쓰기·변경 가능한 입력은 재사용 제외 또는 명시적 규칙을 요구한다. 캐시 hit를 새 계산으로 과금하지 않고 조회·전송 비용은 별도 기록한다. |
| EX-35 | 재현 패키지 이동·신규 / FR-86 / P2 / 팀 간 이관·새 클러스터·플랫폼 이전. 반출 범위와 대상 환경 정의 | X-04; M6, 원문 조건 충족 시 채택 | AT-44; `tests/extensions/ex_35.py` | 명세·이미지 digest·코드 변경분·데이터 참조·결과 목록·schema 버전을 내보낸다. 참조만 포함했는지 실제 자산까지 포함했는지 표시하고 secret 원문·접속 토큰을 제외한다. 가져오기는 누락·권한·호환성 보고부터 수행하며 자동 실행하지 않는다. 새 실행 ID·회계에 원본 출처를 연결한다. |
| EX-36 | 재현성 수준 표시·검증·보강 / FR-24·35·36 / P1 / 반복 실험·checkpoint 재개·하드웨어 전환. 기준 실행과 비교 지표 필요 | X-04; M6, 원문 조건 충족 시 채택 | AT-44; `tests/extensions/ex_36.py` | seed·난수 상태·정밀도·라이브러리·장치·데이터 순서를 지원 범위에서 기록한다. 동일 설정, 수치 허용 오차 내 일치, 통계적 유사성, 비트 단위 일치를 구분한다. 반복 수·허용 편차·미수집 상태를 보고하고 GPU나 worker 수 변경 시 자동 동일성을 주장하지 않는다. |
| EX-37 | 멀티노드 인퍼런스 그룹·신규 / FR-87 / P2·초기 수요 시 재검토 / 모델이 단일 서버에 들어가지 않거나 분산 serving 필요. 모델·엔진·네트워크의 검증된 병렬화 조합 | X-06; M6, 원문 조건 충족 시 채택 | AT-45; `tests/extensions/ex_37.py` | replica ID와 worker 집합을 연결하고 필요한 그룹의 준비 확인 후 트래픽에 등록한다. 부분 준비 timeout·worker 장애·전체 그룹 정리·재준비·교체를 시험한다. 미완료·streaming 요청의 실패/재시도 정책을 명시하며 부작용 있는 요청을 무조건 재실행하지 않는다. 확장 단위·그룹 topology·최소 서비스 용량을 검증한다. |
| EX-38 | 모델 상주·퇴거·로딩 우선순위·신규 / FR-88 / P2 / 여러 모델을 제한된 메모리에 운영. 엔진의 로드·언로드 지원 필요 | X-06; M6, 원문 조건 충족 시 채택 | AT-45; `tests/extensions/ex_38.py` | 상주/필요 시 로딩 정책, pinned 모델, 메모리 여유, 로딩 동시성·대기 상한을 관리한다. 진행 중 요청과 분산 worker 그룹을 보호하고 동일 버전 중복 로딩을 억제한다. OOM·로딩 실패·지원 불가를 구분하며 빈번한 퇴거·재로딩을 제한한다. cold start 응답 목표를 만족하지 못하면 대기·거절 정책을 적용한다. |
| EX-39 | 승인된 대체 모델 전환·신규 / FR-89 / P2 / 주 모델 장애·과부하. 사전 품질·API·데이터 위치·비용 검증을 통과한 대체 후보 | X-06/09; M6, 원문 조건 충족 시 채택 | AT-46; `tests/extensions/ex_39.py` | 호출자·프로젝트별 허용 대체 범위에서만 전환하고 응답 메타데이터·감사 기록으로 실제 모델을 식별한다. 전환·복귀 조건과 반복 전환 억제를 설정한다. 이미 시작된 streaming 출력을 다른 모델 출력과 이어 붙이지 않는다. 외부 도구 부작용·중복 청구·대체 자원 예산을 검증하며 승인 후보가 없으면 명시적으로 실패한다. |
| EX-40 | 폐쇄망 설치·업데이트 패키지·보강 / FR-56·78, NFR-14 / P1·폐쇄망 필수 시 초기 재검토 / 외부 인터넷·저장소가 제한됨. OS·장치·플랫폼 버전과 내부 인증·저장소·레지스트리 경로 정의 | X-06/09; M6, 원문 조건 충족 시 채택 | AT-46; `tests/extensions/ex_40.py` | 이미지·패키지·모델 등 승인된 의존성 목록·digest·설치 명세·호환 정보·업데이트 절차를 묶는다. 외부망을 차단한 환경에서 설치·업데이트·대표 실행을 검증한다. 누락 자산·외부 인증/라이선스 의존·지원 불가를 사전 보고하고 번들에 secret 원문을 포함하지 않는다. 되돌릴 수 없는 변경은 복구 경계를 명시한다. |
| EX-41 | 임시 디스크·파일·객체 제한·보강 / FR-07·71, NFR-15 / P1 / 로그·scratch·작은 파일·Pod/Job 폭증 우려. 노드 파일시스템·backend별 관측/강제 능력 확인 | X-01/04/09; M6, 원문 조건 충족 시 채택 | AT-47; `tests/extensions/ex_41.py` | bytes·inode/파일 수·Kubernetes 객체 수를 별도 관리한다. 프로젝트 한도와 노드 여유를 함께 보여주고 제한·경고·정리 정책을 검증한다. 계측 불가를 0으로 보지 않으며 강제 제한 미지원 항목을 명시한다. tmpfs의 메모리 사용 등 자원 귀속 차이를 기록하고 다른 팀 활성 데이터는 삭제하지 않는다. |
| EX-42 | GPU 외 희소 자원 확보·보강 / FR-06·12 / P2 / 특정 장치·상용 도구 실행 슬롯·외부 서비스 용량이 선행 조건. 확보·유효기간·해제 확인 API 필요 | X-01/04/09; M6, 원문 조건 충족 시 채택 | AT-47; `tests/extensions/ex_42.py` | GPU와 외부 자원의 확보 순서·보류 timeout·부분 실패 해제를 정의한다. 외부 슬롯 없이 GPU만 장기 점유하지 않도록 하고 유효하지 않은 슬롯으로 실행하지 않는다. 만료·연결 단절·중복 요청·작업 종료 후 해제를 검증한다. 서로 다른 시스템의 원자적 동시 확보를 가정하지 않고 예약 소유권·재확인·정합화 상태를 표시한다. |
| EX-43 | 전체 재시도·재시작 폭주 제어·보강 / FR-26, NFR-14·15 / P1 / 공유 저장소·레지스트리 복구 후 다수 작업이 재시작. 의존성 건강·실제 동시 복구량 관측 필요 | X-01/09; M6, 원문 조건 충족 시 채택 | AT-48; `tests/extensions/ex_43.py` | 개별 retry 외에 팀·클러스터·의존성별 동시 복구 한도와 분산된 재시도 시점을 적용한다. 재기동으로 한도가 초기화돼 폭주하지 않게 검증하고 복구 대기 이유를 표시한다. 우선순위와 장기 대기 보호를 유지하며 회계·최대시간을 리셋하지 않는다. |
| EX-44 | 정책 단계 적용·되돌리기·보강 / FR-05·66, NFR-10 / P1 / quota·보안·회수 규칙 변경. 적용 집합·정책 버전·중단 기준 정의 | X-01/09; M6, 원문 조건 충족 시 채택 | AT-48; `tests/extensions/ex_44.py` | 고정된 대상 집합에서 먼저 적용하고 범위를 확대한다. 요청·실행에 실제 적용한 버전을 남기며 신규 제출과 기존 실행의 영향을 구분한다. 되돌리기는 명시적 버전 변경으로 기록하고 이미 종료한 작업·삭제한 자산·정산을 자동 복원한다고 가정하지 않는다. 보안 긴급 조치는 별도 정책에 따른다. |
| EX-45 | 실제 운영 경로 정기 점검·보강 / FR-54·55·60, NFR-06 / P1 / 제어 API만 정상이어도 실행 경로가 고장 날 수 있는 운영 환경. 시험 계정·작은 데이터·예산·주기 정의 | X-08/09; M6, 원문 조건 충족 시 채택 | AT-49; `tests/extensions/ex_45.py` | 제출→권한 검사→queue→데이터 준비→실행→결과 저장→정리 경로를 점검한다. 정상 자원 대기·한도 거절과 실제 고장을 구분해 알리고 노드 수가 필요한 시험은 별도 범위로 둔다. 시험 자원을 회수하고 운영 데이터에 부작용을 남기지 않으며 사용량을 시험 프로젝트에 귀속한다. |
| EX-46 | 내 권한·제한의 적용 이유·보강 / FR-02·05·44 / P1 / 동일 팀 내 역할·프로젝트·예외 차이로 문의 발생. 실제 정책 판단과 같은 입력·버전 필요 | X-08/09; M6, 원문 조건 충족 시 채택 | AT-49; `tests/extensions/ex_46.py` | 역할·프로젝트 한도·기간 예외·거절 규칙의 적용 근거와 갱신시각을 보여준다. 현재 조건과 제출 당시 판단을 구분하고 예외 요청 경로를 연결한다. 사전 설명이 실행 승인을 대신하지 않으며 타 팀 자산·secret·비공개 정책 세부는 노출하지 않는다. |
| EX-47 | 성능 프로파일링 세션·신규 / FR-90 / P1 / 연구자가 직접 성능 병목을 조사. 도구·GPU·호스트별 계측 충돌과 권한 범위 확인 | X-02/08; M6, 원문 조건 충족 시 채택 | AT-50; `tests/extensions/ex_47.py` | 세션 소유자·대상 작업·시간·도구·결과 위치를 제한하고 충돌을 검사한다. host 전체에 영향을 주는 계측 중지는 별도 운영 권한을 요구하며 다른 세션이 중지한 수집을 임의 재개하지 않는다. 정상 종료·강제 종료·도구 실패 후 소유 설정 복원을 확인하고 미복원은 알린다. 결과의 입력 데이터·메모리 노출과 보존을 통제한다. |
| EX-48 | 공용 운영 비용 분리·보강 / FR-15·17 / P1 / 팀별 작업 사용량과 전체 운영 비용을 함께 설명해야 함. 비용 원천·기간·배분 규칙 필요 | X-02/08; M6, 원문 조건 충족 시 채택 | AT-50; `tests/extensions/ex_48.py` | 작업 사용·전용 예약 유휴·미예약 유휴·공용 서비스·검증 비용을 중복 없는 범주로 정의한다. 관측 GPU-hour와 금액 추정을 구분하고 기간·단가·배분 규칙 버전·미배분 비용을 표시한다. 원장 기록은 보존하며 과거 기간 재배분은 정정 이력을 남긴다. 비교 가능한 범위에서 총액과 귀속 합계를 검증한다. |
| EX-49 | 진행 보고 일관성 검사·보강 / FR-29·30·32, NFR-01 / P1 / 여러 rank·재시도·재개·단계가 보고하는 작업. 작업 신원·attempt·보고 순서·단위 계약 필요 | X-08; M6, 원문 조건 충족 시 채택 | AT-51; `tests/extensions/ex_49.py` | 다른 작업/attempt의 보고, 중복·역순·누락·단위 변경을 식별한다. rank별 합산·대표 rank·중복 작업량의 집계 규칙을 정하고 복구 지점으로의 정상 역행과 비정상 역행을 구분한다. 원본 보고·수신시각·판정 근거를 남기며 보정으로 과거 값을 숨기지 않는다. heartbeat·보고 신원 검증은 실제 유효 학습량의 증명이 아니며 교차 관측 불가 상태를 표시한다. |
| EX-50 | ETA 정확도 평가·보정·보강 / FR-31·46·81 / P1 / ETA 이력이 쌓인 작업군. 준비·학습·평가·저장 단계와 실제 완료 기준 필요 | X-08; M6, 원문 조건 충족 시 채택 | AT-51; `tests/extensions/ex_50.py` | 각 예측의 생성시각·입력 범위·방법 버전·예측 구간을 보존한다. 작업 유형·단계·예측 시점별 오차와 구간 포함률을 측정하고 완료 표본 수를 제시한다. 중단·실패·기간 내 미완료를 성공 완료로 간주하거나 감추지 않는다. 미래 정보로 과거 예측을 덮어쓰지 않으며 표본 부족·조건 변경 시 추정 불가 또는 넓은 구간을 표시한다. 보정이 시간 상한을 변경하지 않는다. |
| EX-51 | 이종 역할 동시 실행·신규 / FR-91 / P2 / 학습기·생성기·평가기·시뮬레이터가 동시에 필요한 작업. 역할별 자원·통신·진행 의미 정의 | X-04/07; M6, 원문 조건 충족 시 채택 | AT-52; `tests/extensions/ex_51.py` | 역할별 최소/최대 개수·필수/선택 역할·시작 의존·준비 조건을 하나의 논리적 작업에 연결한다. 순환 준비 조건을 검사하고 부분 준비 timeout과 필수 역할 장애 시 전체/부분 복구 정책을 정한다. 생성 과잉에는 유한 버퍼·역압을 적용하고 역할별 상태·전체 진행의 집계 근거를 표시한다. 전체 취소 후 보조 역할도 종료하며 공유 quota·예산·누적시간에 모든 할당을 반영한다. 부분 재시작의 학습 일관성은 지원 조합에서 검증한다. |
| EX-52 | 저장 주기 추천·비동기 checkpoint·보강 / FR-24·25·72 / P1 추천·P2 자동 조정 / 큰 checkpoint·장시간 학습·회수 가능 작업. 저장 지연·손실·메모리·I/O 비용 이력과 runtime 지원 필요 | X-04/07; M6, 원문 조건 충족 시 채택 | AT-52; `tests/extensions/ex_52.py` | 저장 비용·최근 손실·보호/회수 조건을 근거로 주기를 추천한다. 자동 변경은 명시적으로 허용한 최소/최대 주기·손실 목표 안에서만 수행한다. 일관된 상태를 staging한 시점과 영구 저장 완료를 구분하고, 후속 학습의 상태 변경이 저장본에 섞이지 않게 검증한다. 비동기 요청의 메모리·동시성·I/O 상한을 적용하고 완료 확인 전에는 복구본으로 등록하지 않는다. 종료 유예·저장 실패·불완전본 정리도 시험한다. |
| EX-53 | 공통 기본 모델·Multi-LoRA·신규 / FR-92 / P2 / 같은 기본 모델에 여러 미세조정 adapter를 제공. 모델·엔진·장치의 검증된 지원 조합 필요 | X-06; M6, 원문 조건 충족 시 채택 | AT-53; `tests/extensions/ex_53.py` | 기본 모델·tokenizer·adapter의 불변 버전과 호환 범위를 검증하고 요청 시 adapter 접근 권한을 검사한다. adapter별 로딩 한도·메모리·요청량·결과 귀속을 관리하며 기본 모델 공유 비용의 배분 규칙을 표시한다. 무권한 경로·동적 로딩 요청을 거절하고 진행 중 요청을 보호해 교체·퇴거한다. 호환 실패를 기본 모델로 조용히 대체하지 않는다. |
| EX-54 | 인퍼런스 캐시 격리·무효화·보강 / FR-39·49·88, NFR-03 / P1 / 응답·prefix·KV 캐시를 활용하는 서비스. 엔진별 캐시 키·격리·제거 지원 확인 | X-06; M6, 원문 조건 충족 시 채택 | AT-53; `tests/extensions/ex_54.py` | 캐시 종류별로 tenant·모델·adapter·tokenizer·요청 설정의 유효 조건을 정의한다. 권한·버전 변경 후 부적절한 재사용을 차단하고 격리나 무효화가 불가능하면 공유를 제한하거나 캐시를 비활성화한다. 응답 캐시의 freshness·확률적 생성 의미와 KV의 유효 조건을 구분한다. 삭제 완료/미확인·진행 중 요청 처리를 표시하며 캐시 hit가 타 사용자의 데이터 접근 권한을 부여하지 않게 시험한다. |
| EX-55 | 작업별 단기 실행 신원·보강 / FR-02·03·70, NFR-03 / P1 / 작업별 최소 권한·짧은 토큰 수명 필요. 발급자·검증자·외부 서비스의 지원 범위 정의 | X-09/10; M6, 원문 조건 충족 시 채택 | AT-54; `tests/extensions/ex_55.py` | 신원을 프로젝트·작업 또는 attempt·대상 서비스(audience)·유효기간에 연결한다. 발급·갱신·만료·권한 회수·종료 처리를 기록하고 raw token을 로그·복제·artifact에 남기지 않는다. 온라인 검증·자체 검증·캐시 사용에 따른 회수 지연을 명시하고 즉시 철회를 보장하지 않는 경로는 만료 및 차단 정책을 둔다. 발급자 단절 시 신규 접근과 기존 실행을 구분하고 단절을 무기한 권한 연장으로 처리하지 않는다. |
| EX-56 | 자원 반환 후 정리 검증·보강 / FR-54·57, NFR-04 / P1 / 사용자 간 노드·장치·로컬 저장소·실행 환경 재사용. 소유 자원과 정리 지원 수준 식별 필요 | X-09/10; M6, 원문 조건 충족 시 채택 | AT-54; `tests/extensions/ex_56.py` | 종료 신호 전송과 실제 프로세스·장치 점유 해제를 구분한다. 해당 작업의 임시 파일·마운트·credential·실행 컨텍스트 잔존을 지원 범위에서 확인한다. 영구 사용자 자산이나 다른 활성 작업의 파일은 정리 대상에서 제외한다. 정리 실패·관측 불가는 격리 상태로 두고 검증 전 재배정하지 않는다. 논리 삭제·접근 차단·매체 삭제의 보장 범위를 구분하며 전체 매체 완전 삭제를 암묵적으로 약속하지 않는다. |
| EX-57 | 지표 라벨·시계열 제한·보강 / FR-37·55, NFR-15 / P1 / 사용자 정의 지표와 rank·작업 수 증가. metric·label·series 수와 저장비용 관측 필요 | X-08; M6, 원문 조건 충족 시 채택 | AT-55; `tests/extensions/ex_57.py` | 프로젝트별 지표 수·라벨 이름/값 규칙·시계열 상한·보존기간을 관리한다. metric 개수뿐 아니라 라벨 값 조합 폭증을 검증하고 거절·집계·저장 중단 결과를 표시한다. 필수 상태 보고·회계·감사 데이터는 별도 보호 경로와 한도를 두며 임의 사용자 라벨이 이를 잠식하지 않도록 한다. 고정값 상한은 실제 부하 측정 후 정한다. |
| EX-58 | 관측 상세도 자동 전환·보강 / FR-37·68·90, NFR-06·15 / P1 / 상세 로그·trace 상시 수집 비용이 큼. 지원 계측 수준과 전환 영향·권한 정의 | X-08; M6, 원문 조건 충족 시 채택 | AT-55; `tests/extensions/ex_58.py` | 평상시 요약, 오류·지연 시 제한된 상세 수집을 적용하고 발동 근거·대상·기간·용량·샘플링 비율을 기록한다. 동시 발동·수집기 재시작 후에도 상한·만료·원복을 유지한다. 필수 heartbeat·원장·감사를 샘플링하지 않으며 상세 수집 실패가 작업 전체 종료를 유발하지 않게 한다. secret·입력 데이터 수집 범위를 제한하고 공유 profiler와 충돌하면 보류·설명한다. |
| EX-59 | 제한된 비상 운영 경로·보강 / FR-05·54·56, NFR-14 / P1 / 일반 UI·인증 연동 장애 중 긴급 대응. 실제 장애 범위·별도 접근 수단·담당자·승인 정책 정의 | X-09; M6, 원문 조건 충족 시 채택 | AT-56; `tests/extensions/ex_59.py` | 지원하는 장애 상황과 의존성을 명시한 최소 진단·제어 경로를 제공한다. 대상·동작·시간이 제한된 신원과 사유를 요구하고 활성화·행위·종료 기록을 남긴다. 주 감사 경로 단절 시 보호된 기록을 보존해 복구 후 정합화한다. 새로운 실행에는 실행 소유권·정책 계약을 유지하고 비상 모드가 상시 사용자 우회 경로가 되지 않게 만료·훈련을 검증한다. 같은 control plane까지 상실한 경우의 지원 한계를 명시한다. |
| EX-60 | 핵심 운영 규칙 지속 검사·보강 / FR-07·15·55·56, NFR-04 / 평상시 자원 누수·회계·정책 불일치 탐지. 사실별 원천·관측시각·허용 지연 정의. P1 탐지·P2 제한된 자동 수정 | X-09; M6, 원문 조건 충족 시 채택 | AT-56; `tests/extensions/ex_60.py` | 종료 작업의 잔존 자원, 소유자 없는 할당, 누락/중복 사용 구간, 승인 배치와 실제 배치 차이를 검사한다. 실행 권한·회계 원장·실제 자원의 책임 원천을 구분하고 정상 정합화 지연을 즉시 위반으로 보지 않는다. 증거·심각도·최근 확인·권장 조치를 남긴다. 기본은 탐지이며 자동 수정은 허용된 규칙과 최신 소유권 확인 후 멱등적으로 수행한다. 불확실한 실행을 종료로 추정하거나 원장을 삭제해 맞추지 않는다. |

## AR: 채택·미확인·재검토 조건

| ID | 원래 검토 항목 | 결정 | 책임 티켓·설계 | 검증 시점·근거 / 관련 RV |
|---|---|---|---|---|
| AR-01 | 사용자 신뢰 수준과 격리 등급 | 초기 경계 채택/환경 추가 확인 | R-01; [policy-and-accounting.md](policy-and-accounting.md) | M3 전: ENV-05 신뢰·root 접근; 외부 비신뢰 코드는 검증 없이 공용 pool 허용 안 함; RV-01 |
| AR-02 | 조직·프로젝트·작업·비용의 귀속 | 초기 채택 | T-02/09; [domain-and-state.md](domain-and-state.md) | M1: project billing snapshot, 개인 총량과 과거 원장 고정; RV-01 |
| AR-03 | 서버 편입·검증·폐기 | 초기 채택 | T-07; R-01; [execution-contract.md](execution-contract.md) | M3: node UID·격리/검사 후 편입; 이름 재사용 시험; RV-02 |
| AR-04 | 장치 식별·할당·분할 계약 | 초기 exclusive/확장 후속 | T-09; X-07; [policy-and-accounting.md](policy-and-accounting.md) | M1 모델, M6 공유: 실제 device/claim 단위·환산 검증; RV-02 |
| AR-05 | 통신 근접성과 장애 분산 | 초기 경계/환경 추가 확인 | T-10; R-04; [serving.md](serving.md) | M2/M4: ENV-03 topology와 서비스 장애 분산 입력; RV-03 |
| AR-06 | 저장소 접근 방식·공유 의미 | 초기 경계/환경 추가 확인 | T-11; R-02; [execution-contract.md](execution-contract.md) | M2: ENV-04 storage semantics/epoch writer·완료 manifest; RV-04 |
| AR-07 | endpoint·서비스 발견·접속 수명 | 초기 채택/IDE 후속 | T-10; R-04; X-03; [serving.md](serving.md) | M2/M4: rendezvous 내부 주소와 외부 TLS endpoint 분리; RV-03·RV-05 |
| AR-08 | 관리 계층 자원 보호·가용성 | 초기 채택/규모 추가 확인 | R-03/06; [recovery.md](recovery.md) | M3: ENV-06 관리 용량·학습 폭주 중 제어 지연; RV-03·RV-06 |
| AR-09 | 시계·기간·deadline 의미 | 초기 채택 | T-09/11; [policy-and-accounting.md](policy-and-accounting.md) | M2: clock 역행/reboot/월 경계·보수 소비 복원; RV-07 |
| AR-10 | 플랫폼 자체 인증서·키 수명 | 초기 경계/발급자 추가 확인 | R-01/03; [recovery.md](recovery.md) | M3: ENV-05/11 키 회전·철회·restore journal; RV-05·RV-07·RV-10 |
| AR-11 | 동시에 들어오는 변경과 장기 명령 | 초기 채택 | T-04/05; [api-contract.md](api-contract.md) | M1: ETag/idempotency/generation·operation 경합; RV-08 |
| AR-12 | 작업 성공과 결과 공개의 계약 | 초기 채택 | T-11; R-02; [domain-and-state.md](domain-and-state.md) | M2~3: 계산/공개/반환/정산 분리; RV-04·RV-09·RV-14 |
| AR-13 | 서로 연결된 데이터의 일관된 복원 | 초기 채택/목표 추가 확인 | R-03; [recovery.md](recovery.md) | M3: ENV-11 backup manifest·철회 대조·epoch 격리; RV-04·RV-10 |
| AR-14 | 부모·자식 작업과 여러 queue의 공정성 | 초기 상위 집계/부모 작업 후속 | T-09; X-03/07; [policy-and-accounting.md](policy-and-accounting.md) | M2 quota, M6 부모 작업: 작업 쪼개기·여러 queue 우회 거절; RV-11 |
| AR-15 | 대화형 접근 통제 — IDE·터미널·디버깅 제공 시 | 후속 채택 후보 | X-03; [policy-and-accounting.md](policy-and-accounting.md) | M6 IDE 제공 때: exec/port/file scope·만료·감사; M1은 세션 미제공; RV-01·RV-12 |
| AR-16 | 이미지 빌드·검증 서비스 — 사용자가 실행 환경을 직접 만들 때 | 추가 확인/후속 후보 | X-04; [compatibility.md](compatibility.md) | M6 사용자 이미지 빌드 수요 때; 초기 외부 registry digest template; RV-12 |
| AR-17 | 계획된 정전·전체 유지보수 — 시설/클러스터 중단이 있을 때 | 초기 수동 운영/자동화 후속 | R-03; X-09; [recovery.md](recovery.md) | M3 수동 drain/runbook, M6 시설 연동 필요 때; RV-13 |
| AR-18 | 기존 서버·작업의 편입 — 이미 SSH로 사용하는 서버를 옮길 때 | 추가 확인 | R-01; X-09; [environment.md](environment.md) | 실제 서버 편입 전 ENV-05 기존 SSH/프로세스 조사; 무중단 흡수 보장 없음; RV-13 |
| AR-19 | 항목 단위 배치 인퍼런스 재개 — 큰 입력 목록을 처리할 때 | 후속 채택 후보 | X-03; [domain-and-state.md](domain-and-state.md) | M6 대용량 배치 수요 때 item/shard 상태·멱등 결과; RV-09·RV-14 |
| AR-20 | 학습기·생성기 사이 모델 버전 배포 — RL/온라인 학습 시 | 후속 채택 후보 | X-07; [execution-contract.md](execution-contract.md) | M6 FR-91/RL 수요 때 가중치 publish/소비 버전; RV-14 |
| AR-21 | 특화 serving 실행 방식 — 분리된 처리 단계·여러 모델 협업이 필요할 때 | 후속 채택 후보 | X-06; [serving.md](serving.md) | M6 특화 engine 수요 때 역할별 준비/취소; 분산 기본은 ENV-09 별도; RV-15 |
| AR-22 | 변경 승인 분리·감사 보존 — 조직이 요구할 때 | 추가 확인/후속 후보 | X-10; [policy-and-accounting.md](policy-and-accounting.md) | M6 조직 승인 분리 요구 때; P0 감사는 R-01 유지; RV-16 |
| AR-23 | 사용자 정의 확장 배포 — 새 hook·policy·adapter를 설치할 때 | 초기 신뢰 통합/임의 코드 후속 | T-07; X-07; [execution-contract.md](execution-contract.md) | M1 내부 adapter만; M6 사용자 확장 수요 때 sandbox/timeout; RV-15 |
| AR-24 | 외부 클러스터·클라우드 임시 확장 — 보유 용량을 넘길 때 | 후속 채택 후보 | X-07; [execution-contract.md](execution-contract.md) | M6 외부 확장 수요/반출·비용 승인 후; 초기 자동 외부 dispatch 없음; RV-16 |

## RV: 교차 장애 시나리오

| ID | 시나리오 | 규칙·원문 연결 | 구현·시험 배정 | 상태/예정 위치 |
|---|---|---|---|---|
| RV-01 | 신규 사용자·팀 이동·권한 철회 | 데이터·작업·세션 권한과 과거 회계 귀속이 일치 / AR-01·02·15, AT-01·39·54 | T-03/04/07; R-01/05; X-01; X-09/10; X-10; P0 연결은 M1~M5, 확장 조합은 M6 | 미실행; `tests/scenarios/rv_01.py` |
| RV-02 | 신규 노드 추가·이름 재사용·GPU 교체 | 검증 전 배치 금지, 장치 ID·소유권·이력 유지 / AR-03·04, AT-12·36·54 | R-01/03; X-04/09; X-09/10; P0 연결은 M1~M5, 확장 조합은 M6 | 미실행; `tests/scenarios/rv_02.py` |
| RV-03 | 랙/스위치 장애 중 학습·serving | 학습 그룹 통신과 서비스 replica 장애 분산의 정책 충돌 설명 / AR-05·07·08, AT-03·10·45 | R-04; T-10; X-06; P0 연결은 M1~M5, 확장 조합은 M6 | 미실행; `tests/scenarios/rv_03.py` |
| RV-04 | 공유 볼륨 동시 쓰기·writer 단절 | 지원 접근 의미·완료본·쓰기 소유권 유지 / AR-06·12·13, AT-18·33·43 | T-11; R-02/03; X-03/04; X-04; P0 연결은 M1~M5, 확장 조합은 M6 | 미실행; `tests/scenarios/rv_04.py` |
| RV-05 | 인증서·서명키 교체 중 streaming | 허용된 갱신 범위와 연결·검증·복구 동작 / AR-07·10, AT-29·40·54 | X-04/08; X-06; X-09/10; P0 연결은 M1~M5, 확장 조합은 M6 | 미실행; `tests/scenarios/rv_05.py` |
| RV-06 | 사용자 폭주와 관리 노드 장애 | 취소·최대시간·원장·필수 인증의 최소 기능 유지 / AR-08, AT-19·48·55·56 | R-03/06; X-01/09; X-08; X-09; P0 연결은 M1~M5, 확장 조합은 M6 | 미실행; `tests/scenarios/rv_06.py` |
| RV-07 | 시계 역행·재부팅·월 경계 | 사용시간·예약·ETA·토큰의 시간 근거가 모순되지 않음 / AR-09·10, AT-08·11·24·51·54 | T-09/10/11; X-01/03/05; X-02; X-08; X-09/10; P0 연결은 M1~M5, 확장 조합은 M6 | 미실행; `tests/scenarios/rv_07.py` |
| RV-08 | 두 관리자 수정과 사용자 취소 경쟁 | 최신 의도·승인 버전·operation 결과 보존 / AR-11, AT-17·24·48 | T-04/05/07/08/09; X-01/03/05; X-01/09; P0 연결은 M1~M5, 확장 조합은 M6 | 미실행; `tests/scenarios/rv_08.py` |
| RV-09 | 학습 종료 직후 결과 저장 실패 | 계산 성공과 공개 완료 구분, 불완전본 소비 방지 / AR-12·19, AT-09·14·18 | R-02; T-11; R-02/03; X-03/04/06; P0 연결은 M1~M5, 확장 조합은 M6 | 미실행; `tests/scenarios/rv_09.py` |
| RV-10 | 이전 백업 복원 후 철회된 계정 접속 | 과거 권한·원장·실행을 맹목적으로 되살리지 않음 / AR-10·13, AT-12·16·37·56 | R-01/03; T-05/07/10; R-03; X-08/09; X-09; P0 연결은 M1~M5, 확장 조합은 M6 | 미실행; `tests/scenarios/rv_10.py` |
| RV-11 | 수천 개 작은 작업과 큰 gang 경쟁 | 부모 예산·프로젝트 공정성·큰 작업 대기·제어 부하 검증 / AR-14, AT-02·11·19·48 | R-03/06; T-09/10; R-01; X-01/09; X-02; P0 연결은 M1~M5, 확장 조합은 M6 | 미실행; `tests/scenarios/rv_11.py` |
| RV-12 | 빌드 secret·터미널·파일 전달 | 개발 경로에서도 정책·자원·데이터 접근 준수 / AR-15·16, AT-01·31·38·54 | T-03/04/07; R-01/05; X-01; X-03/05; X-04/09/10; X-09/10; P0 연결은 M1~M5, 확장 조합은 M6 | 미실행; `tests/scenarios/rv_12.py` |
| RV-13 | 계획 정전·일부 노드 복귀·기존 서버 절체 | 종료 확인·불확실성·이중 제어·재개 순서 처리 / AR-17·18, AT-08·12·16·48 | R-01/03; T-05/07/10; R-03; T-09/10/11; X-01/09; P0 연결은 M1~M5, 확장 조합은 M6 | 미실행; `tests/scenarios/rv_13.py` |
| RV-14 | 배치 일부 실패·RL 가중치 교체 | 결과 항목 중복·미완성 가중치·stale 소비를 계약대로 처리 / AR-12·19·20, AT-14·44·52 | X-03/04/06; X-04; X-04/07; P0 연결은 M1~M5, 확장 조합은 M6 | 미실행; `tests/scenarios/rv_14.py` |
| RV-15 | 특화 serving 역할 실패·확장 hook timeout | 전체 취소·진행 요청·중간 상태·제어 영향 제한 / AR-21·23, AT-40·45·53·56 | X-06; X-09; P0 연결은 M1~M5, 확장 조합은 M6 | 미실행; `tests/scenarios/rv_15.py` |
| RV-16 | 외부 확장 중 비용 초과·연결 단절·승인 예외 | 위치·예산·실행 소유권·감사 기록 유지 / AR-22·24, AT-11·15·16·21 | T-05/07/10; R-03; T-06/07; X-07; X-01/07; X-02; P0 연결은 M1~M5, 확장 조합은 M6 | 미실행; `tests/scenarios/rv_16.py` |

## 증거 갱신 규칙

후속 PR마다 해당 행에 구현 commit/code 링크, 실제 시험 경로, 실행 환경과 run evidence, 실패/미검증 이유를 추가한다. 전 ID 개수 일치만으로 내용/수용 시험 통과를 증명하지 않는다. 요구 하향/삭제·새 기능은 ADR과 사용자 범위 결정을 함께 기록한다. 원본 handoff의 미착수 표는 이력이며 새 상태의 근거는 이 문서와 status.md다.

## 사용자 후속 요구 UR-01·UR-02 — 원본 인계 이후 추가

| ID | 요구·근거 | 설계·책임 | 단계/예정 시험 | 상태 |
|---|---|---|---|---|
| UR-01 | 사용자별 클러스터 접근 제한 및 kube_config.yaml 발급·만료·회수. test_cluster.yaml 제공과 함께 사용자 제안 | [cluster-access](cluster-access.md), ADR-005; WP-03·04·07·15·18 / R-07 | M3 기본 gateway/CLI, 직접 native는 후속 검증; AC-01~08, `tests/security/test_cluster_access.py` | 부분 구현: lease·probe·[UID 증거](execution-objects-contract.md)·[TLS provider](reader-provider-contract.md)·[v0.31 세션/전용 인증/제한 조회](cluster-session-contract.md), [검사](../../tests/test_cluster_sessions.py); 실제 SA/중앙 DB 발급·회수 확인, kubectl/kubeconfig·실제 다중 사용자 객체 수용 미완료 |
| UR-02 | 자원별 Credit 차감과 사용자·팀·프로젝트별 차등 기간 예산; 사용자가 내부 사용 예산으로 확정 | [credit-budget](credit-budget.md), ADR-008; FR-07·14·15·16 / CR-01~05 | T-08d 조사 기반 다음 가격·예산 API·원자 hold/정산·Unknown 정정; AT-02·05·11·50·56 | CR-01~03 기반·관리·원자 예산 승인/정산 구현; [검증](credit-execution-contract.md). CR-04a 기간/승인 기반 금액 정정 추가; [계약](credit-corrections-contract.md). 미확정 원시 사용량/독립 반환·물리 hard ceiling/운영 gate는 CR-04b~05 |

FR-01~03·70, NFR-03·13·14, AR-01·10·15의 신원/권한 경계를 확장한다. 기본 P0 출시 gate R-06은 R-07도 포함한다. 기존 92개 FR/56개 AT 원본을 재번호하거나 수정하지 않는다. 지정 테스트 환경의 준비 상태는 environment 마지막 절을 기준으로 하고 원래 기본 context 관측을 혼용하지 않는다.

## v0.2 실제 대상·검토 보강 연결

기존 267개 ID/원래 FR 우선순위·AT/EX 수용 조건은 유지한다. 새 문서가 ID를 추가하거나 시험을 통과시킨 것은 아니다.

| 연결 범위 | 상세 보강 | 구현/검증 연결 |
|---|---|---|
| FR-06~08·20~23·49~50, NFR-05·12·16 | [테스트 cluster 배치](test-cluster-development.md): pool/physical cap·multiarch·통신/storage·serving 용량 | T-07/09/10, R-04; AT-02·03·10·21 |
| FR-02~03·07·12·14~15·24~26, NFR-01·04·10·13 | [transaction 상세](transaction-contract.md): C-01~12의 guard/ACK/예약/반환/원장 | T-02~11 해당 티켓; AT-01·02·05·08·16~18, RV-09 |
| UR-01, NFR-03·14 | [접근 gateway](cluster-access.md): route/DTO/stream·credential 예외 | R-07; AC-01~08 |
| FR-56, NFR-04·18 | T-12를 T-12a 패키징과 T-12b 복구/증거로 분리 | T-12a→R-03→R-07→T-12b→R-06; AT-12·20 |

[설계 검토 DR-01~11](design-review.md)은 이번 문서 검토 기록이며 요구 ID나 AT 결과가 아니다. G-DESIGN의 사용자 검토를 마친 뒤 개발 단계로 진행한다.


## v0.14 구현 증거 추가

원본268행 ID를 보존한다. CR-04b의 보존된 종료 증거 복구, quota/Credit 대조, 단일 GPU smoke adapter의 구현/검증/미완료 경계는 [연결 계약](release-recovery-and-gpu-contract.md), [전체 현황](development-progress.md), [실행 검증 기록](development-evidence.md)을 따른다. 실제 GPU·멀티노드·ETA·추론·제한 kubeconfig 수용 판정은 상향하지 않는다.


## v0.15 실제 GPU 증거 추가

원본268행을 유지한다. T-08c의 단일 GPU 실행과 Credit/독립 반환 복구의 제한된 실제 증거를 [GPU 검증 보고서](gpu-cluster-validation.md)에 추가했다. 양쪽 node를 사용하는 실제 학습, ETA/추론/제한 kubeconfig, node partition/운영 gate의 수용 판정은 그대로 미완료다.

## v0.17 구현 증거 연결 — 원본 행과 전체 수용 기준 유지

| 요구 묶음 | 추가한 부분 증거 | 남은 검증 |
|---|---|---|
| FR-14·25·26 / NFR-13 / AT-08·17·54 | [전체 rank 독립 복구](group-recovery-reporting-contract.md), [읽기 전용 관측/부정 시험](../../tests/test_group_recovery.py), 실제 양 rank 종료·원자 Credit/예약 해제 | node/API partition·독립 deadline·orphan/late create·범용 재시도 |
| FR-29·31·34·45 / AT-07·17 | [SDK·보고 API/CLI·ETA](group-recovery-reporting-contract.md), [순서/권한/재전송 시험](../../tests/test_progress_reporting.py), 실제 Pod UID에 연결한 합성 로컬 보고 | 실제 학습 Pod hook·전송·ETA 오차 분석·통합 타임라인 |
| FR-30·32·37·47 / AT-51·55 | 이번 변경은 이 요구의 전체 충족으로 계산하지 않음 | 보고 강제·정지/유휴 정책·통합 로그/artifact·알림·폭주/collector 장애 |
| FR-15·46 / UR-02 | [실제 50,000GPU-ms/50,000μC 복구 정산](../evidence/ddp-recovery-report-2026-09-17.json), 과거 Unknown 보존 | 일반 원시 구간 정정·물리 소비 ceiling·운영 복원 |


## v0.19 checkpoint/restore 부분 증거 — 원본268행 유지

| 요구 묶음 | 구현·검증 증거 | 남은 수용 조건 |
|---|---|---|
| FR-24/25/35, AT-33/44/52 | [checkpoint 계약](checkpoint-restore-contract.md), [27개 회귀](../../tests/test_checkpoints.py), [실제 양rank restore](../evidence/checkpoints-cluster-2026-09-17.json): model/optimizer/scheduler/RNG·원자 manifest·새실행 | 임의 모델/데이터·on-demand checkpoint/선점·FSDP/elastic·전원 장애 |
| FR-02/03/07/14/15, UR-02 | 현재 ACL·revision·단일자식/rollback·18초사용 후42초 재개·별도hold/원장·217,000μC 실제 정산 | lineage 통합조회·독립deadline·물리 지출상한·운영복원 |
| FR-20/23/26, AT-03/04/08 | AMD64+ARM64 CUDA·rank별RWO mount·저장중exit73→manifest누락거절·PVC/PV/Pod교체 거절 | RWX/다른CSI·node/API partition·late-create/orphan |
| FR-29/30/31/32 | v2 보고/ETA를 보존하고 v3 checkpoint 실행과 구분 | v3 실제보고·복원baseline/ETA통합·mandatory 정책 |

첫 baseline의 TimedOut 및 지연 원인 미확정을 증거에 유지했다. 고정 프로그램 성공을 범용 checkpoint·자동 선점·전체 요구 충족으로 계산하지 않는다.


## v0.20 연속 구현·검증 연결

| 요구 묶음 | 추가한 부분 증거 | 남은 수용 조건 |
|---|---|---|
| FR-24/25/29/31/34/35, AT-07/13/33 | [checkpoint 보고·계보 계약](checkpoint-reporting-contract.md), [새 회귀](../../tests/test_checkpoint_reporting.py): v4 baseline0/restore2·단계 끝·수행량·ETA·부모/자식 API/CLI | 임의 모델/학습 단계·ETA 오차 수용·on-demand checkpoint/선점 |
| FR-07/14/15/46, UR-02 | 단일 statement snapshot의 계보·원래 시간 한도·원시 usage/Charge posting/hold 합계, 읽기 권한·회계 불변·Unknown 유지 | 일반 정정 배분·장기 lineage·독립 deadline·물리 spending ceiling |
| FR-26/30/32, AT-08/17/51 | collector 단절/ACK 유실·재시작·스키마 전환 중단 회복, 중앙 contract 고정·실행 agent와 수집기 독립 프로세스 | node/API 네트워크 partition·mandatory 보고·운영 retention/GC |

원본268행과 전체 수용 판정은 유지한다. 실제 성공·실패·시험 도구 수정·정리는 [개발 증거](development-evidence.md)에 별도로 기록한다. 사용자의 최신 지침에 따라 테스트 통과 후 다음 의존 작업으로 연속 진행하며 기능마다 재승인을 요청하지 않는다.

v0.20 실제 통합 수용은 **미완료**다. [실패 포함 실측](../evidence/checkpoint-reports-cluster-2026-09-17.json)의 baseline/save 성공·55건보고·복원수치일치와 플랫폼 TimedOut/DNS지연을 구분한다. 다음 수용 조건에 GPU0 DNS/Endpoint 시점 진단과 독립daemon+collector outage 전체 재검증을 추가한다.


## v0.21 DNS 진단과 고정 통합 수용 — 원본268행 보존

| 요구 묶음 | 추가 부분 증거 | 남은 전체 수용 |
|---|---|---|
| FR-20/23/24/25/35, AT-03/04/33/44/52 | [연결 계약](rendezvous-contract.md), [GPU0 DNS 대조](../evidence/rendezvous-dns-2026-09-17.json), [v5 두GPU 통합](../evidence/checkpoint-clusterip-2026-09-17.json): model/optimizer/RNG 동일성과 새실행 복원 | 임의모델/데이터·gang·FSDP/elastic·선점·전원장애 |
| FR-26/29/30/31/34, AT-07/08/13/17/51 | 실제보고30건·offline4건·collector commit뒤exit73·재전송/6철회·단계baseline·API/CLI lineage | node/API network partition·mandatory 보고·collector 보존/GC·양수ETA오차수용 |
| FR-07/14/15/46, UR-02 | source21초→child39초/사용26초·원장148,000μC·잔여852,000μC·예약해제/정리 | 독립deadline·물리지출상한·운영정정/복원 |

v0.20 실패는 그대로 두고 새v5 고정여정의 수용을 별도로 추가한다. 일반학습·추론·사용자kubeconfig·운영수용은 완료로 바꾸지 않는다.


## v0.32 Kubernetes 제한 조회·credential 없는 kubeconfig 연결

| 요구 묶음 | 추가 부분 증거 | 남은 전체 수용 |
|---|---|---|
| UR-01, AC-01~07, R-07b3-a/b | [gateway 계약](kubernetes-gateway-contract.md), [검사](../../tests/test_kubernetes_gateway.py): 개발 TLS·현재 lease/attempt·Job/Pod discovery/list/get·CLI exec·수정된 server/CA 거절·원자0600 파일 | 운영 endpoint/CA·OIDC·실제 두 사용자 workload 격리·회수 SLO |
| NFR 권한/장애·기존 quota/Credit | 현재 세대/UID gate·중간 회수·DB 단절 차단·키/파일 검사, 읽기 전후 회계 불변 | watch/log 재인가·외부 restore anchor·HA/부하·보존/GC |

원본268행·11 handoff hash와 과거 실패/회계/클러스터 증거를 유지한다. 이번 실제 kubectl은 로컬 TLS fixture/임시 DB 여정이며 실행 cluster GPU workload를 새로 검증한 결과가 아니다.


## v0.33 실제 두 사용자 kubeconfig 수용

| 요구 묶음 | 추가 부분 증거 | 남은 전체 수용 |
|---|---|---|
| UR-01, AC-01~07, R-07b4-a | [실제 수용 계약](gateway-live-contract.md), [실측 JSON](../evidence/gateway-live-2026-09-18.json): 실제 CPU 두 사용자 본인 UID 조회/타인 거절·명시 위임·UID 교체·회수/만료·TLS agent | 운영 endpoint/CA·OIDC·watch/log·stream 회수 SLO |
| FR-07/14/15/46, UR-02·권한/장애 NFR | 실제 CPU Final 원장·Credit 대조, 접근 여정 전후 회계 불변, DB중단503·API 재시작, 전용 scope/SA 정리 | 물리 지출 상한·독립 deadline·node/network partition·HA·운영 복원 |

원본268행/11hash를 보존한다. 로컬 회수 관측을 운영 stream SLO로 계산하지 않으며 GPU/멀티노드 추론을 이번 CPU 결과로 대체하지 않는다.


## v0.34 — 연속 조회 추가 부분 증거

| 요구/티켓 | 구현·검증 | 남은 범위 |
|---|---|---|
| UR-01, AC-03/04, R-07b4-b1/b2-a | [stream 계약](stream-follow-contract.md), [실측 증거](../evidence/stream-follow-2026-09-18.json): sampled NDJSON API/CLI·권한/기한/UID 재검사·연결 중 회수·slow consumer/byte/실행 슬롯 제한 | native watch의 RV/cursor/재연결, 신규 명시 log profile·전용 provider·UID별 로그 |
| FR-07/14/15/46, UR-02 | 실제 CPU2개 Final Credit·stream 전후 원장/예약/조사 불변·SA 정리 | 물리 지출 상한·독립 deadline·운영 복구 |

원본268행·11hash를 보존한다. b2-w native watch → b2-l 신규 로그 권한/전송을 계약/구현/부정·장애 시험 단위로 이어간다. 운영 공개 endpoint/CA·OIDC·HA/전역 quota·부하는 미완료다.


## v0.35 — native watch 구현·검증

| 요구/티켓 | 구현·검증 | 남은 범위 |
|---|---|---|
| UR-01, AC-03/04, R-07b4-b2-w | [native watch 계약](native-watch-contract.md), [실측 증거](../evidence/native-watch-2026-09-18.json): 별도 watcher23권한·list/RV/event·scope cursor·410/relist·BOOKMARK·실제 kubectl·회수·재시작·UID 교체 | log profile/전용 provider·Pod UID/container별 로그, 운영 HA/전역 제한 |
| FR-07/14/15/46, UR-02 | 새 두 CPU 작업 Final 정산·접근 전후 원장 불변·전용 자원/SA 정리; 실패 시험은 별도 보존 | GPU 물리 소비 상한·독립 deadline·일반 실행/추론 |

다음 구현은 R-07b4-b2-l 명시 로그 권한/전송/부정·장애 검증 묶음이다. 원본268행·11hash와 과거 미확정 회계를 보존한다.


## v0.36 — 명시 로그 권한·API/CLI·실제 CPU 수용

| 요구/티켓 | 구현·검증 | 남은 범위 |
|---|---|---|
| UR-01, AC-03/04, R-07b4-b2-l | [로그 계약](pod-log-contract.md), [실측 증거](../evidence/pod-logs-2026-09-18.json): 신규 불변 profile·전용 logger23권한·UID/controller/containerID·ASCII NDJSON·회수/장애·실제 CPU API/CLI/위임/새 UID 차단 | GPU/DDP 로그 실제 수용, 운영 OIDC/HA/전역 제한 |
| FR-07/14/15/46, UR-02 | CPU2개 Final 정산·열람 전후 회계 불변·전용20자원/세 SA 정리; 실패3회 별도 중지 보존 | 물리 소비 상한·독립 deadline·범용 실행/추론 |

다음 R-07b4-c는 고정 GPU/DDP rank별 로그/권한/회수/회계 실제 수용이다. 구체적인 검증 기준과 후속 mandatory report/ETA는 [현재 인계](status.md)를 따른다. 원본268행·11hash와 과거 미확정 회계를 보존한다.


## v0.37 — Volcano/LWS 기반 추론 우선 통합

| 요구/티켓 | 구현·실측 | 남은 범위 |
|---|---|---|
| FR-49/50/87, UR-01, R-04a | [통합 계약](volcano-lws-integration.md): 현재 권한 계획 API/CLI, 고정 profile compiler·UID owner graph; 계획은 실행/예약 아님 | 지속 서비스 API·호출 권한/gateway |
| AT-45 준비, R-04b-CPU | [실측 증거](../evidence/volcano-lws-2026-09-18.json): 승인된63자원 설치,4 controller, 실제2노드 gang 용량 대기·해제·그룹 복구·시험 자원 정리 | R-04b-GPU 실제 모델 분할 추론. CPU 시험을 AT-45 전체 완료로 계산하지 않음 |
| FR-07/14/15/46, UR-02, R-04c | 기존 원장·quota/Credit·미확정 데이터 보존, 계획 API DB 무변경 회귀 | serving 원자 admission·시간·drain·전체 반환/정산 |

사용자 선택으로 R-04b-GPU→R-04c를 다음 우선 작업으로 삼고 기존 로그/ETA 후속도 보존한다. 저장소 준비 상태·설치 UID·다음 검증 기준은 [현재 인계](status.md)를 따른다.


## v0.38 후속 — 실행 전 제어 계층

[추론 초안 계약](serving-drafts-contract.md): R-04c1 지속 의도·create/list/get/stop·현재 권한·멱등·6quota/4Credit 사전 점검을 구현했다. R-04b-GPU 실제 모델 검증, R-04c2 원자 실행/정산, R-04c3 gateway/독립 deadline은 미완료다. schema028은 새 임시 DB만 대상으로 하며 기존18DB와 원본268요구·11hash는 유지한다.


## v0.39 R-04b-GPU 실행 준비

[수용 실행기 계약](inference-trial-contract.md): 환경/공간 gate·고정 모델 파일 hash·두 세대 rank/인증/요청·UID 정리/반환 관측을 구현하고 실제 서버 dry-run을 검증했다. 실제 GPU 모델 실행은 디스크 준비 대기이며 R-04b-GPU 수용 완료로 계산하지 않는다. R-04c2 원자 실행/회계·R-04c3 gateway는 계속 미완료다.


## v0.53 — Volcano 미배치 취소 복구

| 요구·검증 | 이번 증거 | 남은 범위 |
|---|---|---|
| FR-20·21·26 / AT-04·08 | [미배치 복구 계약](volcano-nonexecution-recovery.md), [경합·재시작 시험](../../tests/test_volcano_nonexecution.py): 전체 rank·UID·삭제 중 unbound·Job Failed/count 검증 | journal 소실·이미 배치된 Pod의 독립 물리 반환 |
| UR-02 / quota·Credit | 실제 v0.52 보류180,000μC→Released0청구, GPU2→예약0, 중복 정산 없는 재개 | 일반 분산 복구·운영 HA |
| NFR-01 / 장애 보존 | [범위 제한 복구 도구](../../scripts/recover_volcano_nonexecution.py), [도구 경계 시험](../../tests/test_volcano_recovery_tool.py), Foreground 삭제 대기 재시도 | T-VOL-03d 실제 장애 조합 수용 |

## v0.54 — Volcano 실제 장애 시험

| 요구·검증 | 이번 증거 | 남은 범위 |
|---|---|---|
| FR-20·21·26 / AT-04·08 | [장애 시험 결과](volcano-fault-live-validation.md): 실제 rank0 손실·POST 응답 유실2개·agent/worker 재시작, 같은 UID/deadline 유지 | rank1은2회 완료 경합으로 미수용, T-VOL-03d2 bounded probe |
| NFR-01·UR-02 / AT-17·11 | [주입·원장 대조 도구](../../scripts/validate_volcano_fault_live.py), [경계 시험](../../tests/test_volcano_fault_live.py): 중복 POST0·terminal 관측 재전송 원장 불변·6attempt76,000μC | 네트워크 partition·독립 물리 반환/회계·운영 HA |
| FR-14·15 / AT-05 | 고정GPU2·attempt60초·전체6attempt/9Job·Credit1,000,000μC, 잔여924,000μC·예약0·44객체404 | 독립 deadline 집행 및 checkpoint/report/restore |

## v0.55 — GPU 준비 후 rank1 장애 진단

| 요구/검증 | 구현·증거 | 남은 범위 |
|---|---|---|
| FR-20·21·26 / AT-04·08 | [진단 계약·실측](volcano-fault-probe.md), 양 GPUReady 후 rank1 DELETE, 양 exit137/전체 ReleaseVerified, 새 capability/template v2 | checkpoint/report/restore·독립 group recovery |
| FR-15·16 / AT-05·11 | 같은 pool/physical quota·60초·Credit, 23,000μC 정산·예약/hold0·관측 재전달 원장 불변 | node 전원·partition의 독립 물리 반환 |
| NFR-01 / 장애 보존 | [진단 실행기](../../scripts/validate_volcano_probe_live.py), 실패 원본 보존·같은 terminal 사건만 finalize, 실제21자원404·SA401 | 종료 로그 durable 수집/C-OBS; terminal collective 여부 미확인 |
| FR-34 / AT-20 | [template v2 예제](../../examples/ddp-volcano-fault-probe.json), schema033·capability 승인/관측 불일치 거절, [시험](../../tests/test_volcano_probe.py) | 실제 GPU 추론·OIDC/HA·ETA 전체 수용 |

## v0.56 — Volcano checkpoint·보고·복원

| 요구/검증 | 구현·증거 | 남은 범위 |
|---|---|---|
| FR-24·25·35 / AT-33·44·52 | [checkpoint 계약](volcano-checkpoint-contract.md), [통합 시험](../../tests/test_volcano_checkpoints.py): 양 rank receipt·불변 manifest·lineage·새 실행 복원 | Volcano 실제 GPU model/optimizer/scheduler/RNG 동일성 |
| FR-02·03·07·14·15 / UR-02 | 현재 ACL·quota·Credit, 부모 확정 잔여시간/자식 새 hold, UID/시간 경계 거절 | 일반 선점·운영 복원 정책 |
| FR-29·30·31·32 / AT-07 | Pod 보고 source/seq·ACK·재시작·Queue Closed 수집·restore baseline/ETA | terminal 로그 durable 수집·운영 ETA 수용 |
| FR-34 / AT-20 | template v3/명시 capability·API/CLI·migration034, [기존033 데이터 보존 시험](../../tests/test_volcano_checkpoint_upgrade.py) | 기존 운영 DB 적용·OIDC/HA |
| NFR-01 / 실제 검증 경계 | [시험 검토서](volcano-checkpoint-live-review.md), [오프라인 계획기](../../scripts/plan_volcano_checkpoint.py): 상한·고유 scope·최소 조회 권한 | T-VOL-02c CPU RWO 재마운트·실제 baseline/save/restore·정리 |

## v0.57 — Volcano 실제 저장소·GPU checkpoint 수용

| 요구/검증 | 이번 증거 | 남은 범위 |
|---|---|---|
| FR-24·25·35 / AT-33·44·52 | [실제수용](volcano-checkpoint-live-validation.md): RWO2개·CPU4Job, GPU baseline/save/restore·양 rank model/optimizer/scheduler/RNG 동일성 | 범용/elastic 학습·저장소HA·자동 선점 |
| FR-14·15 / UR-02 | 부모22초→자식38초/hold136,000, 실제26초·전체153,000μC/잔여847,000·보류/예약0 | 독립 deadline/fence·node전원/partition |
| FR-29·30·31·32 / AT-07 | ACK14/6/10·source철회2개씩·collector 새 프로세스 재개·계보/진행률 | C-OBS 원본/session/중앙ACK·terminal로그내구보존 |
| FR-34 / AT-20 | 실제 API/CLI·명시실험profile만 수용 표시, [실행기](../../scripts/validate_volcano_checkpoint_live.py)·[경계시험](../../tests/test_volcano_checkpoint_live.py) | OIDC/HA·공개운영gate |
| NFR-01 / 정리·장애 보존 | 기록52객체404·Longhorn하위객체0·SA401·controller4개 보존·DB23개 정지, 실패정리보존3시험 | journal소실·독립물리반환/C-OBS·실제GPU추론 |

## v0.79 — 사용자 프로그램 SDK·collector·ETA

원본268행의 완료 판정은 유지한다. 고정 시험 template에서 임의 사용자 phase/unit/total의 선택형 보고로 확장한 로컬 구현 증거다.

| 요구/티켓 | 구현·검증 연결 | 남은 수용 |
|---|---|---|
| FR-29·31·34·45 / AT-07·17 / UW-TRAIN-REPORT-1/2 | [보고 계약](user-training-reporting.md), [두 rank 신원·ACK·API 시험](../../tests/test_user_training_reporting.py), [실제 HTTP CLI](../../tests/test_user_training_cli.py) | 실제 사용자 이미지/torchrun·GPU SDK hook과 운영 ETA 오차 측정 |
| FR-26·30·32 / AT-08·17·51 | [중복/만료/철회/GC·ACK 유실 복구](../../tests/test_user_reporting_lifecycle.py), [untrusted stdout 경계](../../tests/test_user_reporting_wire.py), [이전 DB 보고/영수증 보존](../../tests/test_agent_routes_upgrade.py) | mandatory 보고·network partition·장기/대량 보고·운영 보존 |
| FR-24·25·35 / UW-TRAIN-CP-1/2 | [checkpoint 후속 계약](user-training-reporting-plan.md) | 사용자 artifact/양 rank commit·명시 restore·잔여시간/Credit·실제 CSI 수용 |


## v0.80 — 사용자 checkpoint·복원

| 요구사항/티켓 | 구현 증거 | 미완료 경계 |
|---|---|---|
| FR-24·35 / UW-TRAIN-CP-1 | `user_checkpoint.py`, 전용 collector, migration048, `test_user_checkpoint_sdk.py`, `test_user_checkpoints.py` | 실제 CSI 내구성·독립 storage 측정 |
| FR-14·15·24 / UW-TRAIN-CP-2 | 명시 restore/API/client/CLI, 부모 시간 내림·단일 계보, current policy와 quota/Credit 재심사 | 실제 GPU 모델/optimizer/RNG 복원 결과 |
| FR-25 / AT-05·08 | 성공·전체 반환만 허용하고 실패/불명은 거절 | 선점/timeout 저장·자동 재개는 미구현 |

[상세 계약](user-checkpoints.md)과 [검증 JSON](../evidence/user-checkpoints-2026-09-21.json)을 따른다. 기존 요구사항268행의 전체 완료를 뜻하지 않는다.


## v0.87 사용자 route·start·JSON gateway

| 요구·티켓 묶음 | 구현·검증 | 남은 수용 |
| --- | --- | --- |
| FR-49/50/87, UR-01, UW-LWS-2b/3a | [등록/호출 계약](user-serving-dispatch-gateway.md), API/Python/CLI·DB route/start·전용 worker·generic JSON TLS | 운영 resolver/prepare·실제 gateway ingress/TLS·두 사용자 프로그램 여정 |
| FR-02/03/14/15, UR-02 | 현재 caller/owner/승인자·정책/기한·등록 Pod 세대·Unknown/Withheld·단일 발송·미확정 hold 보존 | 지속 drift 감시·독립 종료/반환 증거·사용자 GPU/Credit |
| UW-LWS-3b/4 | [새 DB/loopback 증거](../evidence/user-serving-dispatch-gateway-2026-09-21.json), OIDC·동시 요청·감사 rollback·graph/TLS 부정 시험 | 실제 클러스터 drain·양 rank 장애·모델 정확도/분할·운영 SSO/HA |


## v0.88 gateway 네트워크/TLS 수용

| 요구·티켓 | 구현·검증 | 남은 수용 |
| --- | --- | --- |
| FR-49/50/87, UW-LWS-3c-network | [네트워크/TLS 계약](user-serving-gateway-network.md): 운영 namespace/SA/Pod·Secret pin, leader 전용 mount·정확한 정책 집합·DNS TLS 신원, 실제 CPU 두 노드20/60·CNI 부정 시험 | 전체 제품 API/CLI→클러스터 여정·GPU 모델 |
| FR-02/03, UR-01, UW-LWS-2c | 현재 route/승인자·Secret·gateway spec·정책 재검사, 원자 prepare binding·TLS 불일치 POST0 | 운영 placement/참조 resolver·control/data-plane 배포 |
| FR-14/15, UR-02, UW-LWS-3d/4 | [검증 JSON](../evidence/user-serving-gateway-network-2026-09-21.json), 보존35DB·69bootstrap 정리·기존 Credit 회귀 | 독립 사용량/반환·drain·사용자 GPU/Credit 실제 정산 |

## v0.89 운영 placement·prepare 추적

| 요구사항/작업 | 이번 구현·증거 | 남은 수용 |
|---|---|---|
| FR-49/50/87, UW-LWS-2c-prepare | [운영 placement 계약](user-serving-placement.md), [resolver 참조·gateway·private catalog 시험](../../tests/test_user_serving_placement_resolver.py), API/Python/CLI 준비 | 자동 최적 배치·내구 profile registry/폐기·자동 scope 준비 |
| FR-02/07/14/15/46, UR-02 | [새 DB prepare 경합 시험](../../tests/test_user_serving_prepare.py): 현재 admin/owner·정책 교체·revision·원자 hold 교체·중지 후 replay·Unknown 유지 | 실제 independent usage/fence와 물리 반환·Credit 정산 |
| FR-34, AT-13 준비 | [실제 CLI/Python loopback 시험](../../tests/test_user_serving_prepare_cli.py), 제품 API 전체 lifecycle+합성 cluster/engine | 실제 test cluster API/worker/HTTPS adapter 전체 여정·CNI ingress/DB/Kube API 정책 |

## v0.90 control-plane TLS·제품 조합

| 요구·티켓 | 구현·검증 | 남은 수용 |
|---|---|---|
| FR-49/50/87, UW-LWS-3c-control-network | [고정 frontend/DB/Kubernetes TLS 계약](serving-control-plane.md), versioned route·정확한 NetworkPolicy 집합·API Secret/CA pin | 운영 ingress/서비스 발견·IPv6·여러 frontend/HA |
| FR-02/03/34, UR-01 | 실제 API/worker용 config·독립 transport 검증, [시험 harness](../../scripts/validate_serving_composition_live.py), [TLS/정책 부정 시험](../../tests/test_serving_control_network.py) | 실제 OIDC/운영 DB·내구 catalog registry/폐기 |
| FR-14/15, UR-02, UW-LWS-3d/4 | 단일 invocation/replay·Unknown hold 보존, [실행 신원/default-false 검사](../../tests/test_user_gateway_graph.py) | drain·양 rank 장애/재시작·독립 전체 반환/fence·GPU 모델/Credit 정산 |

실제 클러스터 수용 결과와 실패/정리 이력은 [현재 상태](status.md)를 따른다. 기존268요구의 전체 완료를 뜻하지 않는다.

## v0.108 복원 current-authority disposition

| 요구·티켓 | 구현·검증 | 남은 수용 |
| --- | --- | --- |
| NFR-01, P3-V2 | [disposition 계약](restore-disposition.md), item inventory·target pin·current-anchor Ed25519 authority와 불변 bundle/verifier | 실제 운영 dump의 독립 restore 실행 관측·외부 artifact 복원·systemd 격리/승인 |
| FR-02·03·26, AT-04·08 | 현재 DB의 credential tombstone, lease Revoke event/CAS, command terminal, invocation termination/slot을 signed claim과 exact 대조 | current cluster owner UID/epoch/allocation·재개 후 중복 dispatch0 |
| FR-14·15·16, UR-02 | 기존 제품 처리 경로만 사용하고 Unknown reservation/Credit hold/execution을 유지; process/issuance/dispatch/release gate는 항상 false | 독립 allocation/accounting/runtime 증거에 따른 운영 Unknown 처분 |

이는 새 `/tmp` PostgreSQL과 합성 외부 authority/artifact의 로컬 검증이다. 원본268행이나 P3-V2 전체 완료를 뜻하지 않는다.

## v0.109 독립 restore 실행 관측·ACK

| 요구·티켓 | 구현·검증 | 남은 수용 |
| --- | --- | --- |
| NFR-01, P3-V2 | [실행 관측 계약](restore-execution-observation.md), 분리된 current observer의 command/read/exit/target raw chain과 contiguous ACK | 실제 v0.93 dump의 운영 observer 설치·권한·의미 수용 |
| FR-02·03·26, AT-04·08 | disposition/live DB/current authority 재검증, strict sequence·previous SHA·Ed25519 signature·target/time 대조 | 외부 journal/archive/key 복원과 current cluster owner UID/epoch/allocation |
| FR-14·15·16, UR-02 | 결정적 ACK 재전송·경합/재시작 검증; process/credential/dispatch/Unknown-release gate는 항상 false | systemd 격리·두 단계 승인·재개 후 중복 dispatch0와 운영 Unknown 처분 |

이는 새 `/tmp` PostgreSQL과 합성 observer journal의 계약 검증이다. `independently_observed=true`는 그 journal의
독립 신원·chain 검증 결과이며 `evidence_semantics_validated=false`라서 실제 restore나 P3-V2 전체 완료를 뜻하지 않는다.

## v0.110 외부 restore artifact staging

| 요구·티켓 | 구현·검증 | 남은 수용 |
| --- | --- | --- |
| NFR-01, P3-V2 | [외부 artifact 계약](restore-external-artifacts.md), 여섯 backup artifact의 별도 owner-private path/inode·exact bytes와 current 8-anchor receipt | 실제 운영 archive/journal/key store의 독립 restore 관측·의미 수용 |
| FR-02·03·26, AT-04·08 | v0.104~109 chain 재검증, source/staging/catalog/current evidence drift와 같은 inode·누락/추가 거부 | current cluster owner UID/epoch/allocation과 외부 authority reconciliation |
| FR-14·15·16, UR-02 | journal replay·signing-key 활성화·process/credential/dispatch/Unknown-release gate=false, 결정적 재전송·경합 | systemd 격리·두 단계 승인·재개 후 중복 dispatch0와 운영 Unknown 처분 |

이는 새 `/tmp` PostgreSQL과 합성 외부 bytes의 staging 계약 검증이다. bytes 일치는 external evidence 의미나 실제
restore 수용이 아니며 P3-V2 전체 완료를 뜻하지 않는다.
