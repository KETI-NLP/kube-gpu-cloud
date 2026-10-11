# v0.527 — 현재 serving handler 호환성과 FIRST 사전 검증

기준 `9f2be2c` / v0.526 / schema062. 실제 API/worker image523은 유지한다.
[검증](../evidence/runtime-serving-handler-current-v0527-2026-10-11.json), [직전 host/source](runtime-current-host-source-supply-v0526.md), [manager](runtime-manager-member-resolution-v0524.md), [승인 전환 경계](runtime-kubelet-checked-activation-v0506.md).
P1-O3 실제 첫 기동의 확인된 결함을 수정하는 증분이다. 첫 배포판 또는 실제 GPU 수용 완료가 아니다.

## 원인과 계약

현재 공식 TLS placement의 RuntimeClass name/handler는 `gpu-platform-scoped`, object UID는 `9aba8580-3e6b-4b5c-aa3f-4c5c77996a4f`다.
실제 v526 host manifest를 SHA/mode로 대조하고 원래 config를 읽었더니 등록된 handler는 `gpu-platform`과 `runc`뿐이었다.
기존 sandbox RPC는 완전한 원래 Run을 handler 변경 없이 전달한다. pinned 공식 containerd v2.2.3 소스의 `GetSandboxRuntime`은 비어 있지 않은 handler를 map에서 그대로 찾고, 없으면 거절한다.
그러므로 Kubernetes 권한이나 노드 전원으로 해결되는 문제가 아니다. 당시 whole FIRST 검사에는 이 불일치를 S1 이전에 검출하는 조건이 없었다.

installer `runtime_config_policy`의 기존 두 handler 계약은 보존하고, 그 두 개에 고정 `gpu-platform-scoped` 하나를 더한 경우만 허용한다.
alias는 원래 `gpu-platform` row와 canonical JSON이 완전히 같아야 한다. boolean/integer, backend, shim/runtime path, native root, sandboxer/snapshotter와 제한 options를 구분한다. 임의 alias나 다른 권한 envelope를 허용하지 않는다.
원래 capsule profile v6·SQL/API·dispatcher·source 권위·회계·journal은 추가하지 않는다. legacy capsule의 해독 성공은 현재 handler의 호환성 인증이 아니다.

`runtime_daemon_process.runtime_handler_config`는 deny-only bytes 검사다. 현재 member binding의 runtime_class handler와 default row가 동일한 닫힌 backend/path/options인지 확인한다.
`runtime_kubelet_command._first_resources`는 actor/custody·원래 kubelet pidfd·primary·부모/ELF 검증 후, config를 기존 custody로 보유하고 SHA·handler를 검사·current를 재검사한다.
이는 manager/check-first/provision/checked activation의 공통 FIRST 경로이며 listener bind·첫 writable S1·native 기동 전에 거절한다. 수신 CRI handler로 정책을 만들거나 원래 Run을 rewrite하지 않는다.
config FD/path/inode·bytes 현재성은 후속 effect-time custody에서도 재검사한다. 원래 config 교체 시 foreign 파일을 지우거나 새 원본을 채택하지 않는다.
이미 signed Owned인 상태의 read/cleanup/recovery에는 새 creation 조건을 추가하지 않는다. 기본 daemon launch·native/OS/current/fence 승인과 중앙 usage/release·원장·Credit은 그대로다.

## 승인 범위와 증거

실제 승인 RuntimeClass handler `gpu-platform-scoped`와 기존 전용 containerd의 `gpu-platform`/`runc` 두 handler가 맞지 않는 원인을 확인했다. 원래 Run handler 전달·고정 upstream lookup을 대조했다.
같은 backend/path/제한 options의 고정 alias만 installer에 추가하고, 공식 FIRST 경로가 원래 private config의 FD/inode/bytes SHA와 현재 member handler를 listener/S1/native 전에 검사하도록 보정했다. legacy 해독·Owned/read/cleanup 경계는 유지한다.
신규36 포함 관련15파일 **531 수집/실행/통과**·fail/error/skip0·동일 source/고유 nodeid/collection-JUnit exact·317.52초·경고2다. 전체549파일 **15,153 수집만/전수 실행0**이다.
보정 wheel7/dependency31/arch/whole ELF6/capsule2/payload695를 offline 빌드·양 node에 실제 설치했다. 새 prefix는 `runtime-pilot-ca632d9a3a1521010abe57a6206b9fe0`이다.
installed CLI27/artifact46/현재 handler 정책/native config dump·원래 FD 없는 frontend exit2/정리 전후 readback을 검증했다. 동일 source4 공식 CAS5→6/replay4/FIRST4/current reopen4/old-token401×4/stale-CAS412×4가 통과했다.
workstation1 기존 원문147/새28·capsule12와 ARM capsule8·원래 parent/mount/link pin/defaults inode·bytes/99 부재를 보존했다. 임시 Pod3/정책3은 원래 UID 조건 정리·system Pod0·emptyDir 물리 삭제나 GPU 반환으로 해석0이다.
actual device-plugin은 CDI annotations/CRI·UUID·PASS_DEVICE_SPECS=true다. 추측한 NVIDIA 환경변수 allowance는 추가하지 않았다. 실제 사용자 private user-spec은 공식 TLS CLI로 비공개 읽기만 했다.
같은 Draft1/placement1/Ready scope5/policy2/Credit 유지·제품 image523 유지·scope 만료 `2026-10-11T15:08:20.940314Z` 연장0이다. source 등록/빈 retained·ACK0/session0은 actual allocation/fence 증거가 아니다.
source1478 중 기존4 변경/신규 test1·native70·SQL/lock63·원본11/frozen45·signed history·직전private358 보존이다. 보존35DB/기존 pilot DB/수동 SQL·kubelet 설정/신호·새 예약/group/GPU0이다.
**first whole/Owned endpoint/GPU/독립 물리 반환/기존 비영 중앙 정산·첫 배포판은 미완료**다. 이번 공급은 실제 handler 결함 수정이며 완료 공급/rollout을 대체 작업으로 반복하는 것이 아니다.
**다음 P1-O3 개발·시험:** 이 prefix/source revision6를 사용해 독립 나머지 opaque/native·실제 group/Pod selector·원래 manager FD 수명→효과 직전 current scope/UID/boot/권한/primary feature/공유 Pod 영향→workstation1 checked first whole/조건부 원복·Owned 복구다.
static 준비 없이 새 Unknown을 만들거나 incoming packet/fixture를 자기 승인하지 않는다. 이어 양 arch CNI-NP/GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 usage/release·원장·Credit 비영 정산/멀티노드→같은 P2 사용자/복구→P3 운영/runbook/RC/최종 전수 실행이다. 동일 범위 재승인·Unknown 강제 해제·새 회계기·선택 기능·종료 조건 축소0이다.

현재 device-plugin main DS/Pod owner·UID/Ready와 configMap UID를 실제 GET으로 대조했다. 별도 MPS DS를 main device-plugin과 혼동했던 첫 읽기 선택 실패는 mutation 이전이었다.
host read의 binary/hash/device 후보와 GPU minor inventory는 독립 native authority나 물리 반환 증거가 아니다. 민감 user argv/environment와 source 자격은 private /tmp에만 보관한다.
실제 install은 기존 승인된 hostPID/Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root/RW exact platform-parent, privileged=false/NNP/RuntimeDefault/RO rootfs/hostNetwork=false/automount=false를 사용했다.
workstation1의 kubelet.conf.d RW·추가 cap·원래 held kubelet signal 승인은 이번에 사용하지 않았다. install/source Pod별 intent·once-only·원래 UID 정리·Unknown 무재전송을 유지했다.
새 prefix는 변경된 현재 Python payload SHA에서 파생한다. 이전 prefix나 pinned private root를 덮어쓰지 않았다. source4의 ID/principal/profile/capability/scope/device는 같고 새 manifest/build/epoch/key/token만 공식 CAS로 연결했다. 원래 Gap과 원문은 보존했다.

## 시험의 범위와 초기 실패

신규36은 legacy 해독/실제 missing handler 거절·fixed alias·backend/options/path/boolean-integer/추가 필드/임의 alias/잘못된 bytes·handler,
실제 private config/kernel FD의 FIRST fail-before-listener/S1·symlink/digest/교체·원래 FD flags 보존·32 읽기 경쟁·새 custody reopen을 검증한다.
공통 TEST fixture는 real 0600 config/0700 parent를 선언한다. native/중앙/Pod 긍정은 TEST이며 guard를 monkeypatch하지 않는다.
초기36 실행은20 통과/16 실패: TEST alias 복사가 options table을 빠뜨렸고, prepare 결과와 manifest/예외 형식을 혼동했으며, snapshot을 입력 파일 작성 전에 찍었다. TEST만 보정·제품 guard 완화0이다.
초기 기존109와 집중36 통과는 최종531에 중복 합산하지 않는다. 첫 관련 선택의 존재하지 않는 파일은 exit4/실행0·보존 후 실제15파일로 실행했다.
Ruff/check-format·mypy3 source·문서/원본 hash·OpenAPI/proto/diff도 최종 검증한다. 전체 수집을 전수 통과로 보고하지 않는다.
