# v0.114 pilot journal 운영 계약

2026-09-22. v0.113의 current API health receipt 다음에 수행하는 P2-D1 로컬 구현 묶음이다.
[검증 기록](../evidence/pilot-journal-operations-2026-09-22.json)과 [현재 상태](status.md)를 함께 본다.
이번 실행은 합성 journal export와 합성 ENOSPC 관측 계약을 검증했으며 실제 journald namespace를 설치·기동하거나
disk full을 주입한 기록이 아니다.

## unit 신원과 명시적 정책

process별 v2 unit은 기존 `StandardOutput=journal`, `StandardError=journal`에 다음을 추가한다.

- `LogNamespace=gpu-platform`
- unit 이름에서 `.service`를 제거한 고유 `SyslogIdentifier`

정책 입력 `gpu-platform-journal-policy/v1`은 owner-private regular file이며 UUID/revision, persistent storage,
SystemMaxUse/SystemKeepFree/SystemMaxFileSize, retention/file seconds, rate interval/burst와 최대 record bytes를 모두
양의 명시 값으로 요구한다. 제품이 운영 용량을 임의 기본값으로 정하지 않는다. compiler는 namespace 전용
`journald@gpu-platform.conf`를 만들고 compression/seal, UID split, 네 forwarding sink 비활성화를 고정한다.
file 크기가 total use보다 크거나 file 시간이 retention보다 길거나 record가 file보다 큰 입력은 거부한다.

이는 policy **compiler**다. 생성 파일을 `/etc/systemd/journald@gpu-platform.conf`에 설치하거나 daemon을
reload/start하지 않는다. 실제 host에서 effective merged config와 namespace storage ownership을 다시 확인해야 한다.

## current health·bounded export·redaction

`journal-acceptance-plan|bundle`은 current host materialization/service/API health를 같은 기존 verifier로 다시 읽고,
검사 대상 service bundle SHA가 current인지 확인한다. 네 unit 모두 namespace/identifier/journal sink를 가져야 한다.
bounded JSONL export는 다음 exact field만 받는다.

- `_SYSTEMD_UNIT`, `SYSLOG_IDENTIFIER`, `MESSAGE`
- `__CURSOR`, `__REALTIME_TIMESTAMP`, `_BOOT_ID`

모든 managed unit이 같은 boot에서 한 record 이상 있어야 하고 cursor는 중복될 수 없다. record/export 크기는 제한한다.
현재 credential source의 원문과 private source path, Authorization/Bearer, credential이 포함된 PostgreSQL URI와 private-key
header가 export bytes에 있으면 bundle을 만들지 않는다. raw export는 결과 bundle에 복사하지 않고 path/SHA만 private
manifest에 고정하며 verifier가 source와 current receipt를 다시 검사한다.

이 검사는 해당 bounded 표본에 알려진 credential이 없다는 증거다. 임의 사용자 프로그램이 자기 Secret을 출력하는 것을
원천 차단하거나 전체 retention 기간의 모든 로그가 안전하다는 보장은 아니다. 실제 pilot에서는 수집 시작/끝 cursor,
drop/rate-limit count와 전체 승인 창을 직접 수용해야 한다.

## disk-full 의미와 권한 경계

`gpu-platform-journal-disk-full-observation/v1`은 current service/health receipt, policy/boot, 전후 active unit4개,
restart delta0과 `ENOSPC`를 묶는다. 회계 mutation0, Unknown release=false, GPU physical return claim=false가 아니면
거부한다. 이번 contract는 `evidence_kind=synthetic`만 받는다. root가 작성했다는 사실만으로 실제 journald 관측이 되지
않으므로 `real-systemd-namespace` 문자열도 거부하고 결과의 `real_host_journal_validated`는 항상 false다.

journal 실패는 service 중지·migration·dispatch·reservation/Credit/slot/Unknown release 또는 GPU 반환/fence를 일으키는
권한이 아니다. 실제 disk full 수용기는 별도 승인된 host에서 namespace filesystem을 격리하고 service와 회계 원장을
동시에 관측하는 새 direct-observer contract로 구현해야 한다.

## 불변 bundle·재시작 검증과 남은 D1

결과 `gpu-platform-journal-acceptance-bundle/v1`은 새 owner-private directory에 O_EXCL/fsync로 policy와 summary,
manifest를 생성한다. manifest는 current service/API health receipt SHA, service bundle, policy, export, disk-full
observation과 boot를 고정한다. 동시 writer는 한 directory에서 하나만 성공하며 verifier는 외부 원문과 current state를
전부 다시 읽는다. source drift나 새 service generation 뒤 과거 bundle을 현재로 오인할 수 없다.

신규 시험은 policy 한계, unit4 identity, secret/pattern 누출, unit/boot/cursor 누락·충돌, ENOSPC 전후 service와
회계/Unknown/GPU 무변경, current receipt/source drift, 변조·동시 생성·CLI 비노출을 검증한다. 실제 `/`, journald,
systemd bus, cluster/GPU 또는 보존 DB는 변경하지 않았다.

P2-D1에는 승인된 pilot host에서 effective journald config·전체 redaction window·rate/drop/rotation·실제 ENOSPC 후
service/회계 무변경을 직접 수용하는 작업과 process credential 격리/worker restart/rollback이 남는다. 그와 독립적인
다음 로컬 티켓은 managed DB와 observation/archive backup 책임, RPO/RTO, 복원 검증 경로다.
