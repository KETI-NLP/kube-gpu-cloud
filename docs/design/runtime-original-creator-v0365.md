# v0.365 — 전용 daemon의 원래 creator pidfd 입구

2026-10-06 KST, 기준 `773ed22`, DB schema062.
[검증](../evidence/runtime-original-creator-v0365-2026-10-06.json).

## 계약과 구현

기존 Python source는 원래 daemon을 확인하지만 그 daemon의 외부 Unix gRPC 입구는 같은 Root의
다른 프로세스를 구분하지 않았다. 별도 key/원장/journal 대신 trusted launcher가 이미 보유한
원래 creator의 kernel pidfd를 daemon 자식에게 명시적으로 상속하는 입구 제한을 구현했다.
요청 PID/UID/annotation이나 첫 요청을 creator 등록으로 채택하지 않는다.

`packages/agent/native/creatorport/custody_linux.go`는 원본 FD를 닫지 않고 CLOEXEC duplicate만
소유한다. bounded `/proc/self/fdinfo`·typed pidfd signal0·poll로 살아 있는 원래 process object를
확인한다. Unix peer의 SO_PEERCRED UID/GID/PID와 **같은 접속의 SO_PEERPIDFD(77)**를 대조한다.
숫자 PID를 다시 열거나 unsupported kernel/UID-only 경로로 fallback하지 않는다. Read 전후/Write 전,
gRPC unary/stream handler 입구에서 동일 custody를 다시 검사한다. Close/Clone은 재capture하지 않는다.
foreign 접속을 닫되 원래 listener를 없애지 않고, own FD만 닫는 current/close 경쟁을 직렬화한다.

공식 `scripts/build_runtime_daemon_overlay.py`의 `--original-creator-custody`는 기존
`--original-sandbox-producer`를 필수로 한다. 기존 v3/v4 기본 결과는 유지하고, 명시 v5 profile만
exact upstream `server.go` SHA를 확인해 server 초기화에 연결한다. trusted launch 환경의
`GPU_PLATFORM_ORIGINAL_CREATOR_PIDFD`는 canonical FD 번호이며 기본값/credential/권한 증거가 아니다.
없거나 잘못된 FD이면 plugin 초기화/RPC 전에 거절한다. 원래 top-level directory 준비까지
무효과라고 주장하지 않는다. gRPC/TTRPC Unix 입구를 제한하고 TCP/debug/metrics ingress를
비활성 조건으로 고정한다. CRI의 원래 in-memory service·shim TTRPC/source 입구는 변경하지 않는다.
새 Go 의존성/Go manifest/tidy, native59 원본 수정, 새 source/key/journal/회계기가 없다.

이 입구는 신뢰된 설치기/creator 경계다. 적대적인 Root 전체를 격리하는 정책이 아니며 creator는
접속 FD를 다른 주체에 위임하지 않아야 한다. SO_PEERCRED는 연결을 만든 kernel 주체를 증명한다.
creator 종료는 새 접속/RPC의 현재성을 잃는 것이지 이미 시작한 native 작업의 취소/물리 반환/
fence 증거가 아니다. 기존 source/current·중앙 AND·OS absolute deadline·signed first/restore·
Owned 정리·CAS/멱등/원자 회계는 계속 필요하다. 이 입구만으로 전체 creation lease가 수용되지 않는다.

## 실제 실행한 시험

최종 `/tmp/gp365final.9ByVcRmg`의 고정 source4에서 다음을 실행했다.

- Python 관련5파일/2shard: overlay49 + release92 = **141 수집/141 실행/141 통과**, 실패/오류/skip0.
  신규 Python9는 exact hash/반복 patch/type/조합/기존 profile/입력 drift 전 build 거절 계약이다.
- native 전체7package offline `-race`: **상위95 실행/95 통과**, 하위 포함515통과, 실패/skip0.
  새 package12 상위 시험 중1은 subprocess helper의 기본 entry다. 나머지는 실제 로컬 Unix/pidfd,
  malformed/pipe FD, original FD/CLOEXEC/Clone, 반복 unary/stream, same UID foreign process,
  creator 종료·dead FD 재채택 거절, unauthenticated handler 거절, 64회 FD 보존·32 current/close 경쟁이다.
  로컬 TEST 사용자/커널 시험이지 Root/native/OS/GPU authority fixture를 실제 수용한 것이 아니다.
- 전체388 Python 파일 **9,604 수집만**, 전체 실행/통과0. 고정 전체 RC는 아직 실행하지 않았다.
- static Python2/mypy1(import skip), diff check, Go format, upstream1409/SQL+lock63/원본11/동결45/
  원래 native59·manifests·역사 원문 보존. 같은 fixture own pytest/native/tmp PG 잔여0;
  관측된 unrelated pytest1는 변경하지 않았다.
- 공식 명시 v5 offline amd64/arm64 daemon/shim 쌍을 최종 source에서 새 경로로 빌드했다.
  두 architecture의 binary SHA는 최초 build/actual 입력과 동일했다. full fresh Python wheel,
  offline capsule 재포장/ARM node 설치/현재 제품 image 재배포는 이번에 하지 않았다.

최초 local Python141/141·native93/93와 actual original terminal 뒤 TEST만 stream/peer FD 경쟁 및
foreign 대신 원래 peer를 반환했는지 확인하는 assertion으로 강화했다. 최종 native95/95를 새 root에서
재실행했고 product source와 실제 binary는 변경되지 않았다. 최초 증거를 최종 수에 더하지 않는다.
private preflight의 helper namespace 오기로 난 NotFound와 verify wrapper groups 준비 오류는 보존했다.
이는 daemon/native 시험 실패나 노드 종료가 아니며 해당 driver 준비를 고친 뒤 새 로그로 확인했다.

## 실제 격리 pilot 범위

현재 target/subject·system namespace UID·두 node UID/boot/Ready·create/exec/delete 권한·원래 RO
helper UID/mount·44artifact·v363 root pin을 확인했다. 기존 승인인 hostPID·Pod-only AppArmor
Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root/RW platform-parent와 대조하고 같은
승인을 반복 요청하지 않았다. 새 격리 Pod의 server dry-run 뒤 해당 조합으로 실행했다.

새 node prefix `/var/lib/gpu-platform/runtime-creator-v0365`에 pair/config만 O_EXCL로 설치했다.
기존 `/var/lib/gpu-platform/runtime-pilot`의 payload9b8e9c8/44artifact/site-packages·v363 root/state/
로그/receipt는 덮어쓰지 않았다. exact released cgroup-view module은 메모리 실행했다.
한 thread만 원래 cgroup view에 진입하고 원래 creator kernel handle의 FD를 CapEff0/NNP1 daemon에
상속했다. missing inherited FD는 `RuntimeOriginalCreatorRejected`/exit1로 거절됐고, 유효한
원래 creator의 Version3회(재접속 포함)는 성공했다. 같은 Root UID/GID인 별도 process의 새 Version
접속은 UNAVAILABLE로 거절되며 그 뒤 원래 접속도 정상이다. foreign 관측 timeout은 release가 아니다.
원래 daemon SO_PEERPIDFD를 확인하고 own original child pidfd SIGTERM/terminal exit0·view 복원/
2namespace FD close를 확인했다. source·native Create·OS unit·GPU 호출0이다.

Pod **UID `5d53aa88-7ff0-4156-ae4d-10cba669f467`**만 조건부 정리하고 새 exact-name readback으로
부재를 확인했다. pair/config/root/state·Root0600 두 로그/receipt·빈 staging placeholder는 보존했다.
정리 후 RO helper로 원문 로그를 private fixture에 복사하고 hash/owner/mode·44artifact/v363 root pin/
원래 PID1/runc를 재확인했다. 두 node·기존 제품 API/worker4·OIDC1 Ready이며 ordinary RKE2/CNI/
unit/RBAC/Secret/DB/GPU·보존35DB·Unknown/Credit/slot 변경0이다. actual 사용자 CPU/GPU/정산
수용이나 전체 node 설치 upgrade가 아니라 **실제 original creator ingress 수용**이다.

## 다음 필수 티켓과 종료 조건

**P1-O3은 미완료**다. 이 명시 v5 pair/held creator 입구를 same 중앙 LWS member와 concrete Python
source owner/creation lease·canonical CNI·original native/OS·기존 signed first/restore에 연결한다.
full CPU/absolute deadline·controller/daemon/source 단절·전체 manager 복원·철회/경쟁/부하를 실제
검증하고, native에 필요한 capability/OS 효과의 변경분을 기존 격리 pilot 승인과 대조한다.
metadata worker restart/Owned 정리에 새로운 fresh-admission 요구를 붙이지 않는다.
이어 실제 GPU allocation/fence/Open·same LWS 비영 중앙 usage/release/Credit 정산·멀티노드·진척/
ETA/중지/drain → 동일 offline P2 공식 API/CLI/worker 여정 → 실제 P3 복구/RPO/RTO·고정 전체 RC다.
첫 팀 배포판/목표는 아직 완료하지 않았다. 선택 기능이나 별도 회계 경로를 추가하지 않는다.
