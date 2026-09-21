# v0.101 pilot 내구 install-root 계약

2026-09-21. v0.100/schema057의 검증된 systemd staging bundle을 재사용하는 P2-D1 로컬 묶음이다.
[검증 기록](../evidence/pilot-install-root-2026-09-21.json)과 [현재 상태](status.md)를 함께 본다.
실제 systemd daemon·service account·운영 DB·cluster를 변경하거나 수용한 기록은 아니다.

## 목적과 경계

`gpu-platform-deploy`는 owner-private install root 안에서 검증된 release의 설치 이력과 운영자가 선택한
현재 release를 재시작 뒤에도 복구한다. install root의 `active_bundle_sha256`은 **배포 선택 영수증**이다.
systemd unit을 복사·reload·enable·start하거나 실제 process health를 관측했다는 뜻이 아니다. 실제 service-manager
apply는 별도 승인, service account, 대상 경로와 rollback 관측이 필요한 후속 gate다.

이 경로는 DB, observation archive, 사용자 저장소, 원장, Credit, quota, reservation, invocation slot을 읽거나
변경하지 않는다. release 제거도 inactive인 검증 release 파일 다섯 개만 대상으로 하며 append-only 이력과 모든
사용자 데이터를 보존한다. API404·process 종료·관측 누락을 GPU 반환이나 재실행 차단으로 해석하지 않는다.

## 디스크 계약

install root는 현재 사용자 소유 mode `0700` 디렉터리이며 정확히 다음 세 항목을 갖는다.

- `store.json`: `gpu-platform-install-root/v1`, deployment UUID와 schema057만 담는 불변 marker.
- `events/`: sequence가 연속인 owner-private regular JSON event. 파일명 SHA-256, 이전 event SHA-256,
  canonical operation UUID와 request SHA-256을 포함한다.
- `releases/<bundle-sha256>/`: v0.100의 exact unit4+`bundle.json` 다섯 파일. 복사 중에는 pending intent와
  일치하는 예약 `.install-<bundle-sha256>` 하나만 허용한다.

각 write는 새 파일 생성, file fsync, directory fsync를 거친다. event는 덮어쓰지 않으며 시작할 때 sequence,
파일 digest, hash chain, deployment binding, operation digest와 UTC timestamp를 전부 다시 검사한다. 같은 operation과
같은 request는 완료 상태를 replay하고 같은 UUID의 다른 request는 거부한다. source bundle 경로는 crash recovery를
위해 private event에만 보존하며 status/CLI 출력에는 노출하지 않는다.

초기화는 기존 경로를 점유하거나 정리하지 않는다. 새 root 생성 뒤의 실패만 자신이 만든 항목으로 제한해 정리한다.
symlink·hardlink·소유자/mode·추가 파일 또는 변조된 event/release는 fail closed한다.

## install·activate·rollback·remove

`install-release`는 source bundle을 먼저 기존 v0.100 검증기로 대조하고 `InstallRequested` intent를 내구 기록한다.
exact file을 release root의 bundle별 owner-private staging에 쓰고 fsync한 뒤 SHA 이름으로 원자 rename하고
`Installed`를 기록한다. intent 뒤, 부분 복사 중, rename 뒤 process가 중단되면 `recover-install-root`가 pending
intent와 일치하는 staging만 정리하고 같은 source/hash를 다시 검증해 완료한다. 알 수 없는 staging/file은 거부한다.
copy 전에 중단된 install을 복구하려면 event에 고정된 source bundle이 같은 경로와 bytes로 남아 있어야 한다.

`activate-release`와 `rollback-release`는 현재 active SHA에 대한 compare-and-swap이다. install-root directory lock으로
동시 writer를 직렬화하고 `expected-current`가 정확히 맞을 때만 append한다. 여러 caller가 같은 이전 SHA에서 새 SHA로
전환하면 한 caller만 성공한다. rollback 대상은 이전 active 이력이 있고 현재도 검증 가능한 installed release여야 하므로
운영자는 이전 bundle이 참조하는 config/release/executable을 그대로 보존해야 한다.

`remove-release`는 active SHA를 거부한다. inactive release에 먼저 `RemovalRequested`를 기록하고 exact 다섯 파일과
빈 release directory만 지운 뒤 `Removed`를 append한다. intent 뒤나 파일 삭제 뒤 중단은 recovery가 완료한다.
추가 파일이 있으면 directory 제거와 완료 event를 거부한다. event history와 active release는 삭제하지 않는다.

## CLI와 복구 순서

```bash
gpu-platform-deploy init-install-root --root /private/install \
  --directory /private/staging --bundle-sha256 BUNDLE_SHA
gpu-platform-deploy install-release --root /private/install \
  --directory /private/staging --bundle-sha256 BUNDLE_SHA --operation-id UUID
gpu-platform-deploy activate-release --root /private/install \
  --bundle-sha256 BUNDLE_SHA --expected-current none --operation-id UUID
gpu-platform-deploy install-status --root /private/install
gpu-platform-deploy recover-install-root --root /private/install
```

후속 release는 이전 SHA를 `--expected-current`로 지정한다. rollback도 별도 canonical operation UUID와 현재 SHA를
요구한다. 명령 오류는 private 경로나 원문을 출력하지 않는다. status는 hash·pending·event count와
`service_manager_contacted=false`, `data_removed=false`만 반환한다.

운영 복구는 (1) source/installed bundle 보존 확인, (2) `recover-install-root`, (3) `install-status`, (4) 별도 승인된
service-manager reconcile 순서다. install receipt만 보고 service가 실행 중이거나 DB schema가 준비됐다고 판단하지 않는다.

## 검증 수준과 남은 D1

로컬 임시 bundle에서 신규 10개, 직전 pilot/bootstrap과 합친 49개를 통과했다. install/activate/replay/rollback,
8동시 CAS의 성공1회, intent/부분-copy/rename/delete 중단 뒤 재시작, active remove 거부, event/unit 변조 차단, 기존 경로 보존,
CLI 전체 lifecycle과 비밀·경로 비출력을 포함한다. 관련 PostgreSQL 회귀는 새 `/tmp` fixture만 사용했다.

실제 install root·`/etc/systemd`·service user를 만들지 않았고 daemon reload/start/health/rollback은 0건이다.
단일 OS user 문제, process별 service-account/credential 접근, journald retention/disk-full, DB/archive backup·restore,
gateway/access live adapter, managed DB와 controller/RBAC/CNI 대조가 남는다. 이 로컬 receipt를 P2-D1 전체나 P3 배포
수용으로 계산하지 않는다.
