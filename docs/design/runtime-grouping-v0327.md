# v0.327 — GPU 앱의 CID-owned shim과 같은 offline build pair

2026-10-05 KST, 기준 `f781daa`, DB schema062. P1-O3/R2/R5의 필수 로컬 구현 증분이다.
[검증](../evidence/runtime-grouping-v0327-2026-10-05.json)의 고정 source/terminal/hash를 우선한다.
sandbox/pause 별도 권한·운영 installer/native provider·전체 manager crash 복구·실제 GPU 수용은 남는다.

## 두 실제 grouping 지점

containerd v2.2.3의 daemon `ShimManager.Start`는 앱의 SandboxID가 있으면 sandbox bootstrap/Address를 재사용한다.
shim의 Linux manager `Start`도 OCI runc group/sandbox-id annotation으로 socket group을 선택한다. 둘 중 하나만
분리하면 GPU 앱이 pause의 service/native mutex/lifetime을 여전히 공유할 수 있다. 이전 per-CID source registration은
이 grouping을 바꾸지 않았으므로 현재성이 같은 원래 member여도 별도 endpoint가 자동 보장되지는 않았다.

고정 원래 source의 overlay v2는 다음 두 지점을 함께 바꾼다.

- daemon은 전용 `io.containerd.gpu-platform.v1`에만 실제 `startShim`/`binary.Start`를 사용한다. inherited sandbox
  Address/version/bootstrap를 endpoint로 채택하지 않는다. 원래 store/CreateOpts의 SandboxID·Pod 신원·OCI는 지우거나
  다른 값으로 위장하지 않는다. 기존 TaskManager의 full source/current/graph 검사는 NewBundle 전에 그대로 필요하다.
- 전용 GPU shim은 실제 CID로 grouping하며 caller-selected runc group/CRI sandbox-id annotation은 그 group을 바꾸지
  못한다. 일반 runtime은 기존 label 우선순위와 sandbox bootstrap/주소 재사용을 유지한다. native Create/current/claim/
  Known/Unresolved의 원래 journal/중앙 회계는 바꾸지 않는다.

TaskManager·daemon ShimManager·Linux shim manager 원문 세 개의 정확한 hash를 출력 생성 전에 모두 검사한다.
변조/다른 version/이미 patched source에서는 partial overlay도 만들지 않는다. 원래 module cache·Go manifests는
편집하지 않고 private pristine copy와 별도 build.mod/sum view를 사용한다. 같은 generated overlay를 daemon과
shim에 적용해야 한다. Source v3/Pod UID enrollment/원래 metadata receipt 계약은 unchanged다.

## 공식 빌드 쌍과 실패 보존

기존 `scripts/build_runtime_daemon_overlay.py`의 `--build-architecture amd64 arm64`는 같은 offline view에서
daemon/shim을 각각 빌드한다. GOPROXY/GOSUMDB off·readonly module·CGO0/Linux·trimpath를 사용한다.
overlay/manifest/generated code/build.mod/sum의 hash를 I/O 전후 대조하고 두 artifact hash와 입력 hash의 immutable
`pair-linux-<arch>.json`을 출력한다. 이 파일은 build provenance이며 signed bootstrap/런타임 권위가 아니다.
기존 artifact/report를 덮어쓰지 않는다. 실패/중간 변조 시 partial artifact를 보존하고 새 generated output에서 다시
빌드해야 한다. 실행/설치/serve는 하지 않는다. 별도 ELF/architecture/version 검증의 결과는 연결된 증거를 따른다.

```bash
.venv/bin/python scripts/build_runtime_daemon_overlay.py \
  --upstream /absolute/private/v2@v2.2.3 \
  --output /absolute/private/new-output \
  --go /absolute/pinned/go \
  --build-architecture amd64 arm64
```

이 command는 완전 offline node installer 자체가 아니다. Go toolchain/cache·원래 listener/current/native provider와
source enrollment는 독립 installer 입력이다. metadata hash/pidfd/new PID/새 endpoint는 allocation exclusivity/fence/
물리 반환 권위가 아니다. 이전 CID의 stale record/Unknown을 삭제하거나 fresh plan으로 우회하지 않는다.
실제 배포에서는 GPU 앱 CID마다 별도 shim process/socket/stdio custody가 생긴다. daemon/shim 쌍 교체와
containerd restart·추가 process/FD/메모리 영향 및 원래 rollback/복구를 exact pilot host 승인과 대조하고 RC 부하로 검증한다.

## 최초 신원과 검증 수준

최종 고정 source5·관련21파일 수집/실행/통과652/652/652·실패/오류/건너뜀0이다.
비중복250/170/232는 각각 terminal exit0·경고2/3/4이고 전체354파일8,526은 수집만이다.
같은 paired overlay의 native5package race 검증 top60/leaf309(보조 no-op1 별도), 원래 upstream 두 package
top10/leaf26(core runtime8/19·Linux grouping2/7), vet/두 mod verify/gofmt·Go template format2를 확인했다.
공식 same-view daemon/shim amd64/arm64 static ELF·amd64 version only·Ruff/format3·mypy1·fresh offline
wheel7/dependency31/console27·wheel-only28module/563payload를 검증했다. version은 원래 upstream `2.2.3+unknown`이고
artifact의 identity는 paired hash를 사용한다. 개발 v0.327/실제 pilot image와 섞지 않는다.
이번 fixture pytest/새 /tmp PG 잔여0·무관한 pytest 관측0·무관한 프로세스 변경0이다.
보호63/원본11/동결45/raw/Go manifests와 pristine upstream1,409파일을 대조했다.

새 실제 CID endpoint에서는 기존 typed endpoint receipt의 독립 boot/ELF/namespaces와 현재 graph/lease를 확인한 뒤
기존 `endpoint.scope()`로 원래 Connect 신원을 얻고 같은 member에 보존한다. 최초 Task.Create 전에 이루어지며
first-client PID 채택은 없다. retained origin은 동일한 원래 endpoint에만 사용할 수 있다. 기존 post-mount 최초
factory/claim/current·Owned journal 복구 경로와 중앙 usage/release·원장/Credit은 유지된다.

검증은 actual local kernel/Go↔Python·TaskManager/NewBundle/daemon ShimManager/startShim/binary.Start/Task v3 RPC와
fixture bootstrap subprocess/Task service·central/Pod/HTTPS/current/OS/BPF/GPU·TEST root rename을 구분한다.
Linux runc manager의 grouping helper와 Start 연결 코드를 검증했지만 실제 runc manager Start/노드 daemon serve/
mount/GPU 생성·반환을 실행한 것이 아니다. ordinary startup read 역시 실제 sandbox 실행 권한 수용이 아니다.
초기 Go integration fixture의 runtime-path cache key 오류로 실패한 10 leaf와 보정 후 focused race,
focused Python/정적 setup 결과는 최종 고정 회귀에 더하지 않는다. 과거 RC 부하 지연 전체 원인은 아직 미확정이다.

이번 actual pilot 접촉/변경·node/host 권한/runtime restart·Secret/자격 목적지/GPU/managed DB 변경0,
보존35DB 기동/migrate0이다. local DB는 새 /tmp PG이고 SQL001..062/uv.lock/원본11/동결45/raw/Go manifests를 보존한다.

## 다음 필수 구현·시험

다음 P1-O3는 **pause의 독립 중앙 준비/current·원래 store/Pod UID·bounded CPU/OCI/image 정책과 별도 native 실행
권한**을 실제 installer에 연결하는 것이다. pause를 GPU 앱으로 승인하거나 GPU0/fake allocation·default runc
fallback을 만들지 않는다. 이어 원래 manager가 listeners/held handles/custody를 보유하고 기존 signed bootstrap/
journal Known/Unresolved 복구·GPU native current/allocation effect/result/Open을 조립한다.
손실/경쟁/재시작/Unknown·RC 부하/지연을 시험한다. 완료한 CID rendezvous/앱 grouping/build-pair를 반복하지 않는다.
이미 승인된 동일 범위는 다시 묻지 않고 실제 설치의 exact host/service/socket/권한/rollback 영향만 기존 승인과 대조한다.
offline scoped 실제 설치→GPU 전체 반환/같은 LWS 비영 정산·다중 노드/진척/ETA/중지/drain→같은 offline P2 공식
API/CLI/worker 여정→P3 장애/upgrade/backup/restore/RPO/RTO·고정 전체 RC 순서를 유지한다. 첫 배포판은 미완료다.
