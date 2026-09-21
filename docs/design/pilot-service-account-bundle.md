# v0.102 pilot process별 service-account·credential bundle 계약

2026-09-21. v0.101/schema057 install root 다음 P2-D1 로컬 묶음이다. 결과는
[검증 기록](../evidence/pilot-service-account-bundle-2026-09-21.json)과 [현재 상태](status.md)를 따른다.
실제 host account·`/etc/credstore`·systemd daemon·service를 변경하거나 수용한 기록은 아니다.

## 단일 Unix user를 없애는 방법

v0.100 unit의 `User=`만 네 이름으로 바꾸면 owner-private pilot config, DSN, key/token을 새 user가 읽지 못해
기동 불가능하다. v0.102는 `gpu-platform-service-accounts/v1` 입력에서 API/common worker/user-serving worker/
scope worker의 서로 다른 canonical user 이름을 받고, process별 설정 projection과 systemd credential binding을
함께 만든다. `root`, `nobody`, 중복 user와 예상 밖 필드는 거부한다.

계정 이름은 artifact 입력일 뿐 현재 host의 passwd/group과 대조하지 않는다. plan과 bundle은 항상
`accounts_resolved=false`, `host_accounts_contacted=false`를 반환한다. 실제 UID/GID, login shell 금지, home,
supplementary group, 파일 소유권은 host apply 전에 별도로 확인해야 한다.

## systemd bundle v2

`gpu-platform-systemd-bundle/v2`는 다음을 owner-private 새 staging directory에 원자 생성한다.

- 서로 다른 `User=`를 가진 unit 네 개. 모든 secret은 `LoadCredential=target:source-id`로만 받는다.
- process별 `pilot-config` projection과 필요한 signer/provider/catalog/provisioner projection.
- private `credential-sources.json`: 각 unit의 target→source ID, 외부 private file의 절대 경로·SHA-256 또는
  생성 projection의 bundle file·SHA-256.
- 전체 파일, executable, source pilot config, release/deployment/schema와 lifecycle을 고정한 `bundle.json`.

unit에는 원문 secret·DSN·private source 경로를 넣지 않는다. 실행 config는
`/run/credentials/<unit>/pilot-config`이며 credential source ID는 deployment/process/용도에 묶인다.
API는 자기 DSN, cursor, TLS key, access/cluster signer, reader/log, serving catalog만 받는다. common worker는
자기 DSN만, user-serving worker는 자기 DSN/catalog만, scope worker는 자기 DSN/provisioner만 받는다.
같은 운영 source가 두 process에 필요한 경우에도 서로 다른 credential ID/copy로 전달해 다른 unit의 runtime
credential directory를 읽을 필요가 없다.

generated projection에는 raw secret을 복사하지 않고 runtime credential path만 기록한다. 외부 private bytes는
source manifest의 SHA로 고정하지만 bundle 안에 포함하지 않는다. 실제 apply는 검증된 generated projection과
외부 source bytes를 root가 `/etc/credstore`의 고정 ID로 materialize한 뒤 계정별 접근을 확인해야 한다.
그 apply/삭제기는 이번 버전에 없다.

## 검증·install root·복구

`verify-service-bundle`은 v1을 계속 읽고 v2이면 exact file set, 모든 file/unit hash, 네 account의 고유성,
executable/source config/release binding, credential reference의 완전성, 외부 source와 generated projection hash를
다시 검사한다. 변경된 config·DSN·key/token·projection·unit에는 fail closed한다. plan/bundle/verify CLI 응답에는
source path나 secret을 반환하지 않는다.

v0.101 install root는 고정 다섯 파일 가정 대신 검증된 manifest의 exact file set을 복사한다. removal intent에
그 목록을 내구 기록하므로 v2의 부분 복사나 파일 삭제 뒤 재시작도 같은 hash/event/CAS 경계에서 복구한다.
inactive verified release만 제거하며 credential 원문, `/etc/credstore`, DB/archive/user data와 회계를 건드리지 않는다.
업그레이드 직전 v0.101이 `files` 없이 기록한 보류 removal은 release가 남아 있으면 v1 manifest를 다시 검증해
목록을 얻고, 이미 삭제된 경우에만 고정 v1 파일 집합으로 완료 receipt를 잇는다. v2에는 항상 기록된 exact 목록을
요구한다.

credential source는 release 세대별 불변 경로로 보존해야 한다. 원문을 제자리에서 rotate하면 과거 bundle 검증과
rollback이 의도적으로 실패한다. 새 credential은 새 source ID/bundle/install generation으로 게시한다.

## 명시적으로 남은 gate

local systemd 255의 `systemd-analyze verify`로 unit 구문을 확인했지만 daemon reload/enable/start와 account/credstore
materialize는0건이다. `/etc/credstore` 실제 복사·fsync·owner/mode·부분 실패/rollback, process 시작 후 다른
credential 접근 거부, journal retention/disk-full, DB/archive backup·restore와 health 관측이 남는다.

특히 `observation_archive`는 여러 process의 공유 storage ownership/backup 계약이 확정되지 않아 v2 생성에서
명시적으로 거부한다. 이는 archive를 삭제하거나 비활성화하는 경로가 아니다. 운영 책임을 정한 새 계약과 시험이
필요하다. gateway/access live adapter, managed DB, controller/RBAC/CNI와 P1 allocation/fence/release도 미수용이다.
