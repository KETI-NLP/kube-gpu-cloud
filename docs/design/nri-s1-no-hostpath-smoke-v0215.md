# v0.215 NRI S1 import 후 no-hostPath 실행 수용 계약

2026-09-28 KST. [현재 상태](status.md),
[검증 기록](../evidence/nri-s1-no-hostpath-smoke-v0215-2026-09-28.json),
[v0.214 node import 검증](nri-s1-node-import-verification-v0214.md)을 함께 본다.

## 목적과 경계

containerd의 image reference와 content readiness는 그 image가 일반 Kubernetes Pod로 안전하게 시작된다는 증거가 아니다.
v0.215는 v0.214 영수증과 원래 import plan을 다시 대조한 뒤, 동일 target의 trial namespace에서 실행할 한 Pod plan과
create→terminal/log→cleanup 수명주기를 구현한다. 실제 cluster Pod는 이번 증분에서 만들지 않았다.

이 smoke는 image 실행 가능성만 판정한다. NRI socket 연결, source identity, raw/head/ACK, allocation/fence, GPU 실행·물리
반환, usage/release·원장·Credit·호출 slot 권한을 만들지 않는다. 후속 회계는 기존 중앙 경로만 사용한다.

## exact plan

`render_nri_s1_no_hostpath_smoke.py`는 current target, secure-import plan SHA, node-import receipt SHA, image tag·config ID·
node manifest digest를 한 immutable plan receipt에 묶는다. Pod는 다음을 exact하게 고정한다.

- trial namespace와 target `nodeName`, `imagePullPolicy: Never`, active deadline60초
- UID/GID/fsGroup10001, `runAsNonRoot`, RuntimeDefault seccomp, capability `ALL` drop
- privileged/allowPrivilegeEscalation false, read-only root filesystem
- ServiceAccount token·hostNetwork·hostPID·hostIPC·service links 비활성
- volume/volumeMount/hostPath와 `nvidia.com/gpu` request 없음
- `/usr/local/bin/python -I`로 installed `gpu_platform_agent.nri_canary` import 후 exact marker 한 줄 출력

renderer verifier는 source plan/receipt와 target을 매번 다시 읽어 internally valid하지만 다른 image ref나 boot로 바꾼
receipt도 거절한다. plan directory는 새 mode0700, 두 파일은 O_EXCL mode0600과 fsync로 만들며 경쟁 writer 하나만
성공한다.

## 내구 수명주기와 현재성

`nri_s1_no_hostpath_smoke_lifecycle.py`는 plan/source/target/attempt/expected subject를 owner-private SQLite scope에
고정하고 다음 event를 immutable hash-chain으로 보존한다.

1. `CreateIntent → CreateResponse → CreateCurrent`
2. `TerminalObserved`
3. `DeleteIntent → DeleteReply → DeleteAbsence`

모든 action은 operator가 직전 status에서 읽은 event head를 CAS 입력으로 요구한다. 새 pinned transport는 cluster/system/
trial namespace와 node UID·boot/runtime·health를 두 번 읽고, current subject/access를 action마다 다시 확인한다. terminal
수용은 journal UID와 planned spec, `Succeeded/Completed/exit0/restart0`, exact image ref와 config ID 또는 node manifest
identity, bounded log의 마지막 exact marker를 요구한다. log access는 pilot transport의 두 pinned namespace에만 허용한다.
안전한 terminal evidence에는 resourceVersion, finishedAt, runtime imageID와 log SHA만 남긴다.

POST 응답 유실은 UID를 모르므로 재전송·이름 채택·cleanup을 모두 막는다. response가 내구화되고 follow-up GET만 유실된
경우 exact UID로 reconcile한다. failed/marker mismatch terminal은 내구 기록하되 `smoke_accepted=false`이고 cleanup은
허용한다. terminal 미관측 operator cleanup도 가능하지만 성공으로 바뀌지 않는다. DELETE 응답 유실 뒤 API absence만
확인되면 같은 UID intent에 absence를 연결하며 두 번째 DELETE를 보내지 않는다. replacement UID, target drift, stale head,
plan/source 변조는 mutation 전에 닫힌다. API absence는 node image 제거, GPU/물리 반환이나 회계 권한이 아니다.

## 실제 로컬 확인과 시험

개발 host의 기존 tag를 read-only inspect해 image ID
`sha256:0eddcaa122830e6385a1cb2619d482fbde942f194c4de2471e23f4dba539574d`, AMD64, user10001:10001,
RepoDigest 없음이 v0.206 기록과 일치함을 확인했다. exact ID를 `--network none --read-only --cap-drop ALL
--security-opt no-new-privileges --user 10001:10001`, host mount0으로 한 번 실행해 installed canary import marker를 얻었고
`--rm`으로 transient container를 제거했다. 이는 local Docker 실행 증거이며 node import, Kubernetes Pod, registry pull,
ARM64/H200 수용이 아니다.

renderer/lifecycle/scoped-log 집중 **32/32**(신규25), 검증기를 포함한 관련 **673/673**이 socket 허용 환경에서 통과했다
(경고2). 전체 suite는 **5,032건 수집만** 했고 최신 전체 실행은 v0.200의4,867/4,867이다. Ruff/format, package
mypy433 source와 새 script2 source, compileall, design check를 통과했다. actual cluster object/node image/host permission/
GPU/DB·회계 변경은0이다.

## 다음 gate

다음 actual attempt는 새 credential/certificate/import plan/transfer/lifecycle을 사용한다. v0.214로 node ref/content를
수용한 뒤 이 smoke plan을 server-side dry-run하고, 매 event head를 검토하면서 trial Pod create→terminal/log→UID cleanup,
secure-import 네 객체의 역순 UID cleanup을 수행한다. runtime restart, old image/content delete/GC, NRI chmod/socket lease,
GPU, DB·회계는 포함하지 않는다. 그 actual receipt가 있어야 새 user LWS/source에 image/target을 묶고 별도 승인된 socket
lease→raw/head/ACK/replay→기존 중앙 settlement로 진행한다. H200은 이 CPU 기능 gate에 필요하지 않다.
