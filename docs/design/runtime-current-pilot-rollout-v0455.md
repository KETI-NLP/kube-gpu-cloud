# v0.455 — 최신 제품의 같은 pilot 배포·노드 설치

## 범위와 신원

기준 `19378c27490623209cc2e61471878a159c526418`/제품454/schema062다.
[검증](../evidence/runtime-current-pilot-rollout-v0455-2026-10-08.json)을 따른다.
이번 구현은 공식 rollout 도구의 승인 버전455 등록과 신규10 case이며 package/SQL/lock은 바꾸지 않았다.
이미지 label455와 제품 source454를 구분한다. 최신 중앙 receipt/정상 claim 구현을 실제 API/worker와 새 노드 prefix까지 배포했다.

현재 Rancher subject·cluster/namespace UID·두 노드 UID/boot/Ready·helper 신원·API Service/Deployment UID·권한·공간·임시 이름 부재를 재검사했다.
대상은 기존 `gpu-platform-pilot-release-v0235`, `gpu-platform-pilot-system-v0201`, `workstation1`이다.
개발 호스트 Docker build와 실행 노드 containerd 반입/설치를 구분한다. H200을 필수로 가정하지 않으며 이번 GPU 작업은0이다.

## 정상 배포 계약과 구현

1. 직전 검증된 정확한7 wheel/source를 대조하고 reviewed350 base를 보존해 network-none/pull-false 이미지를 생성했다.
   build는 context의 `Containerfile`을 `--file`로 명시한다. config ID는 registry manifest digest가 아니다.
   UID10001/read-only/no-network 이미지에서663 payload·31잠금 의존성·27 CLI/pip check를 검사했다.
2. 기존 공식 단기 TLS/bearer와 승인된 `10.1.92.1:18766`/수신 IP `10.1.92.11/32`만 사용했다.
   기존 journal/CAS로 server dry-run→임시4객체→원래 Pod terminal/exit0→exact ACK·node ref/content→known UID 정리다.
   같은 이미지의 no-hostpath/no-GPU CPU smoke가 terminal/exit0이고 원래 UID 정리 receipt가 있다.
3. [기존 rollout](../../scripts/update_release_pilot_runtime.py)에 승인455만 추가했다. 네 대상을 사전 검증하고 current 권한·UID/RV CAS로 release manifest와 배포 이미지/주석만 바꿨다.
   schema062·DB/역할·OIDC·TLS·archive·cursor·catalog·scope와 두 PVC를 보존했다. 실제 dry-run/apply/rerun이 성공했고 네 Pod/ReplicaSet/Deployment 신원이 apply/rerun에서 같다.
   신규10 case: 응답 유실/멱등1·동일 schema/archive2·foreign 마지막 대상1·subject/boot/namespace 철회3·미승인 인접 버전/개행3이다.
4. [기존 capsule](../../scripts/prepare_runtime_pilot_inputs.py)/[installer](../../scripts/install_runtime_pilot_inputs.py)를 재사용했다.
   새 `/var/lib/gpu-platform/runtime-pilot-ad9467ce714293ed08e9f559a3d12e86`에 once-only 설치했고 기존 prefix를 덮어쓰지 않았다.
   승인 hostPID·AppArmor Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root·RW exact platform-parent다.
   privileged/hostNetwork/GPU 요청·NET 권한·RBAC/노드 서비스 변경은0이다. Pod UID `7863f446-30ac-430a-b4d9-f80161f8c9a0`만 조건부 정리했다.
   663 payload/27 CLI·44 manifest 파일·최신 driver/admission/mappings/claim/reader SHA와 v3 profile을 actual 확인했다.

API actual TLS leaf/CA/UID·live/ready200·12 module SHA를 확인했다.
`/internal/v1/runtime-settlement:read` 무자격 POST401·불완전 POST422·두 source registration 무등록401이다. 양성 권위를 꾸미지 않았다.
byte/CLI/CPU smoke는 root/member attach·NVML/driver·allocation/fence/physical/claim/중앙 정산 수용이 아니다.

## 실패·시험·보존

private actual `/tmp/gp455.iV37aa6j`, image `/tmp/gp455image.vxH1xJ9Q`, final `/tmp/gp455final.9iU3q7ef`다.
최초 Containerfile 미지정 build exit1→별도 resumed log/-f 성공, 반입 Pod 존재 중 installer preflight exit1→known UID 정리 후 새 preflight 성공이다.
최초455 rollout whitelist exit1은 변경 전에 종료했다. 위 구현/시험 후 정상 배포했다.
제한 실행환경 PID1/UID 차이로 build/static 검증은 시작 전 exit1이었다. terminal 확인 후 실제 개발 호스트에서 실행했다.
실패를 최종 성공에 합산하지 않으며 timeout을 재실행 권위로 취급하지 않았다. original tool/Popen terminal을 확인했다.

초기 source384 pass·installed384 실행/381 pass/3 fail은 별도 보존이다. 제품만 있던 TEST prefix의 CLI child에 cryptography가 없었다.
actual 이미지/capsule에는31 의존성이 이미 있다. 새 final prefix에 frozen31을 offline/no-index/require-hashes로 설치했다.
관련13파일 **source와 installed 각각384 수집/실행/통과**, fail/error/skip0·각 original4 Popen/JUnit·제품 import prefix를 확인했다.
raw case ID380개가 같고 기존 랜덤 X5094개는 원래 SAN IP/CA/유효기간으로 대조해 semantic384개가 같다. raw/JUnit는 보존했다.
scripts/dependencies bridge는 TEST이며 공식 P2 전체 여정이 아니다. 단독 예비73/75는 최종 수에 더하지 않는다.
전체482파일 **12,896 수집만/실행0**·Ruff/format1,205/mypy587 통과다. 고정1,369 중 이전454 대비 운영도구/시험2만 다르다.
이전776 pass를 최신 도구의 새 통과로 표시하지 않는다.

중앙07:26:27→07:36:41 UTC의 기존 gp_api/TLS verify-full/native password READ ONLY 공통 집계가 같다.
Unknown 예약/hold1·exposed tenant1·적격 group0·allocation source1/session0·release0·usage/ledger0이다. 전체 DB 행 불변 증명은 아니다.
worker rollout은 있었지만 Unknown/Credit/quota/slot을 SQL/timeout으로 해제하지 않았다.
기존 네 S1/log/prefix·433/436/452 capsule·source437 material/key/token/outbox·새 prefix를 정리 뒤 actual hash로 확인했다.
system Pod/임시 stage 부재·새 custody/S1/daemon 없음이다. 반입용 임시 자격 복사본3개만 삭제했고 원본/증거는 보존했다. secure erasure/recovery를 보장하지 않는다.
SQL/lock63·원본11·동결45·native62·historical raw·454 private89를 대조했다. 보존35DB 접촉0·비밀 공개/커밋0이다.

## 다음 필수 수용

P1-O3의 다음은 **완료한 최신 배포 반복이 아니라** 원래 CPU Unknown의 충분한 native/custody 증거·정상 복구/current 중앙 적격, 설치한 v3 original pre-pin·독립 source·actual root/member 집행이다.
이어 NVML 철회/재시작/VMM/DMA/부분·전체 반환→same 사용자 LWS 비영 기존 중앙 정산·정상 claim actual lifecycle·멀티노드 학습/추론/진척·ETA/중지/drain이다.
과거 Gap을 새 source로 소급 증명하거나 새 tenant/project로 Credit을 우회하지 않는다. API404·Pod 종료·ACK·fixture는 반환/fence 권위가 아니다.
그다음 same P2 공식 offline TLS/분리 DB/migrate→owner bootstrap→check/API·CLI·worker 여정→P3 운영/장애/upgrade/backup-restore/RPO-RTO/RC·고정 전체 회귀다.
첫 배포판 미완료·동일 승인 재질문·완료한 byte/local claim 반복·선택 기능 추가 없음이다.
