# v0.232 actual socket 복구와 runtime pin 보정

2026-09-28 KST. [현재 상태](status.md),
[검증 기록](../evidence/nri-s1-actual-recovery-runtime-pin-v0232-2026-09-28.json),
[v0.231 실패 격리](nri-s1-actual-session-recovery-v0231.md)를 함께 본다.

## 두 actual source의 same-inode 복구

승인된 격리 pilot의 current target, subject `user-25cp2`, node UID/boot/runtime과 socket
device26/inode2076240을 매 단계 다시 확인했다. v0.231에서 남은 source5 recovery의 첫 Pod는 host child가
root:10001인 것과 등록 원문이 root 소유인 불일치를 `PrivateSourceFileRequired`로 거절하고 host를 바꾸지 않았다.
등록 원문만 root:root0600 ConfigMap subPath로 투영한 두 번째 Pod는 기존 immutable plan/decision hash-chain을 재개해
`TimedOut`, `accepted:false`, `socket_restored:true`를 기록했다. 별도 read-only helper가 같은 inode의
root:root0755를 확인한 뒤 두 Pod와 ConfigMap을 기록 UID precondition으로 정리했다.

이어 현재 소스로 AMD64 image `sha256:a07adb14…ab47fb`를 network 없이 만들었다. Secret 포함 server dry-run4/4,
`10.1.92.1:18766` TLS exact transfer와 durable ACK, workstation1 containerd import, 독립 ref/content 검증,
non-root·read-only·hostPath0·GPU0 CPU smoke를 실제 통과했다. import4+smoke1 객체는 exact UID로 정리했고 listener는
닫혔으며 node image ref/content는 보존했다. runtime restart와 image GC는 하지 않았다.

새 CPU LWS/source `a52300bf-19cd-48fd-9c84-e66a7b99c3a3`은 결과20/20, 생성10/정리10으로 끝났다. exact 7객체
lifecycle에서 source-stage Job은 current imageID, exit0, restart0으로 수용됐다. session observer는 kubelet node status가
고정한 `containerd://2.2.3-k3s1`과 NRI ConfigureRequest의 build spelling `v2.2.3-k3s1` 차이를
`RuntimePinMismatch`로 거절했고 coordinator는 exit137이었다. 이는 runtime 이름/버전 drift가 아니라 같은 current
containerd의 두 공식 표기임을 node status와 node의 `ctr version`으로 독립 확인했다.

이 실패 source도 exact recovery Pod가 `TimedOut`, `accepted:false`, `socket_restored:true`를 내구 기록했고 별도 host
probe가 같은 inode root:root0755를 확인했다. 새 `--record-recovery` lifecycle action은 private plan→decision→receipt
digest, source/attempt/registration/node/boot, exact original device/inode/permission, current failed Pod UID와 post-recovery
host receipt를 모두 대조한다. API mutation 없이 recovery terminal을 head-CAS로 기록한 뒤에만 7객체 reverse UID cleanup을
허용했다. 최종 API 객체7개는 모두 부재한다. host source child는 별도 exact-file cleanup 전이라 보존했고
`host_source_cleanup_verified:false`다.

## 로컬 보정과 경계

observer는 등록 버전의 정확한 spelling 또는 **등록 값에만** 단일 `v` 접두사를 붙인 Configure 값만 허용한다.
sink에는 등록 spelling을 투영하며 다른 patch/suffix/name drift는 계속 거절한다. coordinator SIGTERM handler는
SQLite/flock/restore 실행 중 비동기 예외를 던지지 않고 추가 SIGTERM을 무시해, 최대30초로 이미 제한된 단일 durable
pass가 same-inode restore를 끝내도록 바꿨다.

독립 recovery 경로는 epoch, canonical registration digest, attempt, ready path, 1..30초와 issued/deadline 관계까지
검사한다. Pod terminal/API404/과거 coordinator log만으로 이 경로를 열 수 없고, recovery receipt와 current host receipt가
모두 필요하다. recovery는 `accepted:false`, `runtime_synchronized:false`이며 allocation/fence, GPU 반환, 중앙 usage/release,
원장 또는 Credit 권한이 아니다. 별도 회계기는 추가하지 않았다.

## 검증과 다음 gate

변경 집중 97/97, NRI+user LWS 관련 718/718가 socket 허용 환경에서 통과했다(경고2). 현재 전체 5,157건은
수집만 했고 최신 전체 실행은 v0.224의 5,070/5,070이다. Ruff/format, 변경 source mypy와 compileall을 통과했다.
보존35DB·managed DB·GPU·중앙 회계 변경은0이다.

따라서 actual same-inode recovery, current image import/CPU smoke, recovery-gated UID cleanup은 수용하지만 actual NRI
session과 raw/head/ACK·Gap/replay/restart, P1-O3/V1/V2는 미수용이다. 다음 티켓은 이 runtime spelling/SIGTERM 보정을
포함한 새 image를 rebuild/import하고 another fresh LWS/source에서 session을 실제 수락시키는 것이다. 그때 독립 host
restore와 current source raw/head/ACK를 확인한 뒤에만 기존 중앙 settlement bridge와 현재 지원 GPU P1-V2로 진행한다.
