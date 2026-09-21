# v0.100 pilot private-adapter·service bundle 계약

2026-09-21. v0.99/schema057의 배포 core 다음 P2-D1 로컬 묶음이다. 결과는
[검증 기록](../evidence/pilot-service-bundle-2026-09-21.json)과 [현재 상태](status.md)를 따른다.
실제 host systemd 설치·관리형 DB·backup/restore·live cluster를 수용한 기록은 아니다.

## process별 최소 입력

pilot runtime config loader는 process가 필요로 하지 않는 private 원문을 열지 않는다.

| process | 읽는 DB credential | 추가 private 입력 |
| --- | --- | --- |
| API | api 1개 | cursor, API cert/key, serving catalog, 설정된 access/reader/log/cluster adapter |
| common worker | worker 1개 | 없음 |
| user-serving worker | user-serving-worker 1개 | serving catalog |
| serving-scope worker | serving-scope-worker 1개 | scope provisioner |
| migrate/check | 운영자 실행에서만 5개 | check만 전체 adapter/API TLS를 사전검증 |

공통 worker는 FastAPI·OIDC verifier·serving catalog를 조립하지 않고 자기 DB와 routed runtime만 만든다.
두 전용 worker도 자기 runtime adapter만 연다. 각 process preflight는 DB·cluster에 접촉하지 않고 private file의
owner/mode/symlink/hardlink, JSON 계약, HTTPS origin, cluster UID, CA hash, bounded token과 process DB DSN만 검사한다.

serving catalog와 scope provisioner는 더 이상 존재하지 않는 placeholder path로 통과하지 않는다. owner-private JSON,
고정 HTTPS origin, 공개 CA hash, owner-private bearer file을 실제로 읽고 검증한다. access issuer/reader/log/cluster
issuer를 pilot에 넣을 때도 inline secret dict가 아니라 owner-private JSON path를 사용한다. 기존 development
`gateway_tls`는 아직 pilot에서 거부되며 제한 kubeconfig gateway의 운영 설치 수용은 후속이다.

이 메모리 최소화가 OS 계정 격리를 뜻하지는 않는다. 현재 생성 unit 네 개는 하나의 명시 service user를 사용한다.
같은 Unix 사용자가 모든 파일을 읽을 수 있으면 process가 의도적으로 다른 credential path를 열 가능성까지 kernel이
차단하지 않는다. 별도 service user/credential broker 또는 동등한 격리는 D1 후속 gate다.

## systemd service bundle

`gpu-platform-deploy service-bundle`은 기존에 없는 owner-private staging directory에 다음 다섯 파일만 생성한다.

- API/common worker/user-serving worker/serving-scope worker의 systemd unit 네 개.
- 모든 unit·config/release/executable hash와 lifecycle을 담은 `gpu-platform-systemd-bundle/v1` manifest.

unit은 환경변수에 secret을 넣지 않는다. 시작 전 자기 process의 offline preflight를 실행하고, `Restart=on-failure`,
bounded start/stop, restart burst 제한, owner-private umask, no-new-privileges, private tmp/device, kernel/control-group 보호,
capability 제거와 journal 출력을 선언한다. agent·node/device/NRI observer는 중앙 unit에 몰래 포함하지 않고 별도 승인된
cluster route/host 설치 대상으로 manifest에 남긴다.

bundle 생성은 output directory 선점을 원자 gate로 사용하므로 동시 생성자 중 하나만 성공한다. 기존 directory나 파일을
덮어쓰지 않는다. `verify-service-bundle`은 운영자가 보존한 manifest SHA-256을 필수로 받고 exact file set, regular/
non-writable/no-hardlink, unit hash, 세 executable hash와 현재 deployment/release binding을 다시 검사한다.
`remove-service-bundle`은 같은 검증이 성공한 경우 다섯 staging file과 빈 directory만 제거한다. 변조/추가 파일에는
제거를 거부하며 DB, archive, ledger, Unknown hold, 사용자 저장소를 삭제하거나 해제하는 경로가 없다.

## migration·restart·rollback 순서

manifest는 실행 문자열이 아닌 argv 배열과 순서를 기록한다.

1. 네 process를 역순으로 정지한다.
2. 새 bundle/config/release hash를 검토하고 process별 preflight를 수행한다.
3. 별도 migration 주체가 `gpu-platform-server migrate`를 실행한다.
4. 최초 설치인 경우에만 private bootstrap spec으로 기존 A1 apply를 수행한다.
5. `gpu-platform-server check`로 다섯 DB role과 exact schema를 확인한다.
6. API→common worker→user-serving worker→scope worker 순으로 시작한다.

process restart는 migration이나 bootstrap을 실행하지 않는다. rollback은 schema057과 호환되는 검토된 bundle로만
process를 되돌리고 schema downgrade를 금지한다. bundle 제거는 data uninstall과 분리한다.

## 검증 수준과 남은 D1

새 `/tmp` PostgreSQL, loopback TLS, 임시 executable/unit directory에서 direct 39개와 확대 관련 300개를 통과했다.
process별 한 DSN 읽기, 다른 DSN unreadable 상태, catalog/scope CA·token·contract 실패, preflight 비밀 비출력,
8동시 bundle 생성 1회 성공, unit/executable/config 변조 거부, `systemd-analyze verify`, 반복 preflight, 제한 제거와
사용자 sentinel 보존, 기존 migrate→bootstrap→check 및 API/OIDC/reader/gateway/scope/serving 회귀를 포함한다.

실제 systemd daemon reload/enable/start/restart는 0건이다. journal retention·disk-full 정책과 DB/archive backup 주체는
manifest에서 `external-operator-policy-not-accepted`로 남긴다. 실제 service account 분리, gateway/access adapter 운영
수용, managed DB/backup/restore, install root 적용/health/rollback 실측, controller/RBAC/CNI 대조가 P2-D1/P3에 남아
있다. P1 allocation/fence/release와 Unknown 회계 경계는 변경하지 않았다.
