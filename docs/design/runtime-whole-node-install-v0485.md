# v0.485 — 현재 whole release의 두 실제 노드 offline 설치 수용

기준 `52137a78d9f02e745f5e6a14c02f7b11f6431eff`/제품 source v0.484/schema062.
[현재 상태](status.md)/[남은 티켓](../handoff/sol-development/04-remaining-work.md)/
[검증](../evidence/runtime-whole-node-install-v0485-2026-10-09.json).
이번은 **실제 설치·검증 증분**이다. 제품/packages/scripts/tests 1,430개 원문은 동일하다.
기존 pilot과 독립 설치457의 API/worker image455·source458 binding은 교체하지 않았다.

## 실제 설치와 승인 대조

v484의 CPU-complete capsule v6/pair v3를 두 원래 target에 최초 한 번씩 설치했다.
기존 공식 stdlib installer의 정확한 SHA를 전송·실행하며 기존 leaf/부분 설치는 인수하지 않았다.
같은 content-addressed 이름이라도 서로 다른 노드의 별도 prefix이며, 타 CPU capsule을 섞지 않았다.
새 prefix는 `/var/lib/gpu-platform/runtime-pilot-6d287ca7310d2775ab80c3cef4d8e07a`다.

| target | capsule SHA256 | manifest SHA256 | prefix inode / Python inode |
| --- | --- | --- | --- |
| workstation1 amd64 | `b3bc1a3b4f9acf698dd66a2f745100425612c86897a31d9a37511b41049fa16e` | `163637f023cf1f8de152428bf897b8326c1229b5e725dd750505e8f30026e8cd` | 2247465 / 2247517 |
| spark-6bd6 arm64 | `b5bd1bd31814c6044b6ba62095c80acf83f97e0df1a957e3a2106297cb8904dd` | `02db08ab280a9d8620d1ad7ab5c08ca96f3f989748c2b4aab768185019927581` | 11141409 / 11141461 |

두 노드 각각46 capsule regular file·제품 wheel7/dependency31·전체 payload683/native38·GPCRID05다.
실제 host/installed Python3.12.3·glibc2.39를 대조했다. native ELF와 wheel의 이전 빌드를 새 빌드로 가산하지 않는다.

cluster/subject/system·old pilot·독립 제품 namespace UID·node UID/boot/Ready·원래 helper UID/container,
제품4 deployment UID/spec SHA/Ready1을 단계마다 확인했다. 현재 create/delete/exec/NetworkPolicy
권한을 재검사하고 server dry-run 뒤 실제 UID를 기록했다. 같은 승인 범위를 다시 묻지 않았다.

system namespace의 per-node installer Pod는 이미 승인된 hostPID/root/Unconfined/
SYS_CHROOT·SYS_PTRACE·SYS_ADMIN·RO host root·RW 정확한 platform-parent다.
privileged=false/allowPrivilegeEscalation=false/read-only container root/RuntimeDefault,
hostNetwork=false/SA token 자동 mount=false/GPU request0을 유지했다.
이미 cached된 같은 toolkit image를 Never-pull로 사용했다. node별 bounded256Mi emptyDir에
capsule/installer 두 파일만 O_EXCL·length/SHA/fsync로 넣었다. 자격·source/key는 전송하지 않았다.
각 Pod label만 고르는 ingress/egress deny-all 정책은 **metadata**이며 실제 CNI 수용은 아니다.
설치는 원래 UV_OFFLINE/--offline/--no-index/--require-hashes/전용 cache/tmp·closed 환경 경로다.
새 persistent host 영향은 두 새 prefix와 두 emptyDir mountpoint leaf뿐이다.
primary/RKE2/kubelet/containerd 설정·unit·재시작·새 source/key/epoch/journal·중앙 회계/Unknown 변경0이다.

## 실제 설치본과 정리 후 보존

각 공식 설치가 exit0으로 fresh wheel-only 제품7/CLI27·전체683 payload·원래 image verifier를 수용했다.
실제 installed 전체 artifact SHA/owner/mode, 전체 package 원문·GPCRID05를 다시 대조했다.
양쪽 containerd/shim/uv의 native version 및 containerd `config dump`가 exit0이다.
실제 frontend ELF는 FD 없는 호출에 원래 exit2·출력0으로 거절했다. 이는 native 로더/입력 거절 확인이지
실제 kubelet inherited FD/CRI/serve 수용이 아니다. daemon은 기동하지 않았다.

workstation 기존 capsule5개 226파일·source437/458 35파일 SHA와 Spark 원래 runtime-pilot45파일을
설치 전/후/Pod 정리 후 검증했다. mount4635/private inode170930924와 mount3484/private163292026,
AMD partial inode1868683·parent inode를 그대로 대조했다. 원래/실패한 다른 leaf metadata도 보존했다.
source458의 old455 manifest binding을 새 prefix로 자동 인수·소급 증명하지 않았다.

임시 Pod `32faa403-47c0-49da-b0c7-07c7b5d22dba`/`cb78af48-05ec-4ed5-b05f-36bf1c578c3a`와
정책 `ca463c25-6223-4098-890b-65bb235511ea`/`1377ecc5-cf2a-483a-ba78-1c0ed152bdeb`를 각각 UID precondition으로 정리했다.
Pod 소실 확인 전에는 정책을 유지했다. 실제 최종 GET에서 두 이름/UID 모두 부재·system Pod0이다.
emptyDir의 전송 복사본만 제거되었고 원문 capsule/설치기는 로컬 검증 자료에 보존되어 복구 가능하다.
두 영구 prefix와 빈 `runtime-node-bootstrap-stage-v0485-{amd64,arm64}` root0755 leaf는 보존했다.
정리 후 원래 RO helper의 설치 readback은 정리 전 결과와 같다. reboot/owner crash 수용은 아니다.
Pod 부재/정리/빈 leaf를 GPU 반환·fence·Unknown/Credit 해제 권위로 사용하지 않는다.

## 현재 실제 연결 준비 자료와 진단 실패

01:27:04 UTC post-install metadata에서 양 node 정상/원래 UID·boot·제품4 Ready1이다.
primary는 원래 `unix:///run/k3s/containerd/containerd.sock`/systemd·scoped RuntimeClass Absent다.
현재 nonterminal Pod30/42개와 기존 pilot·Longhorn 등의 영향 범위를 기록했다. namespace 분리는 host 격리가 아니다.

01:30:06 UTC 기존 RO helper에서 exact `pgrep -x kubelet`만 사용해 실제 kubelet pidfd/start ticks/
exe SHA를 읽었다. live configz의 원래 primary 소켓에 **RPC0**으로 연결해 SO_PEERCRED와
SO_PEERPIDFD·원래 containerd pidfd/start ticks/exe SHA·socket inode의 현재성을 대조했다.
raw argv/자격은 출력하지 않았다. 새 observer/프로세스를 설치하지 않았으며 FD는 읽기 후 닫았다.
이 metadata를 다음 startup의 재사용 FD/source 권위로 해석하지 않는다. 실제 시점에 다시 hold해야 한다.

첫 RO 진단은 endpoint가 argv에 명시될 것을 요구해 endpoint assertion에서 거절됐다.
두 실제 kubelet에는 그 CLI override가 없었고, effective endpoint는 live configz에서 확인했다.
새 독립 RO 조회는 argv override가 있으면 exact 대조하고 없으면 configz의 선언을 사용한다.
제품 승인/현재성 조건을 낮추거나 primary를 바꾸지 않았다. 첫 실패 log·script를 별도 보존했다.
최초 정리 후 GET 진단은 namespace name을 빠뜨려 List에 UID를 요구한 KeyError였다.
정확한 namespace GET으로 읽기만 보정했다. 설치/삭제 효과를 반복하지 않았다.

## 시험·보존·다음 필수 단계

동일 고정 source의 관련10파일 **370 수집/실행/통과**·29.91초·fail/error/skip0·기존 경고2다.
기존 tamper/경쟁/실패/재시작·bundled amd64 original IO3건은 로컬/TEST 중앙·native 포트다.
실제 node의 공식 CLI27/683 payload 검증과 pytest는 구분하며 installed node pytest0이다.
전체518파일 **14,077 수집만/전수 실행0**·신규 pytest0·이번 Go race/DB 시험0·새 /tmp PG parent empty다.
제품/scripts/tests1430·native70·SQL/lock63·원본11/frozen45·서명 이력·직전 private287을 보존했다.
제품·보존35DB 접촉0·새 key/provider/registry/회계0·외부 artifact 다운로드0이다.

다음 **P1-O3**는 실제 fresh held kubelet/connected primary FD와 same-owner 공식 startup/full packet,
현재 source-execution-manifest binding·effective whole route/RuntimeClass handler·두 arch/CNI/NP다.
node-global activation이 필요하면 그 당시 정확한 영향/backup/rollback과 기존 권한을 먼저 대조한다.
NET_ADMIN/NET_RAW 추가 미답변/적용0·node-global 설정/재시작 적용0이다.
same-install 실제 GPU/독립 source/raw/archive/head-ACK/current/철회·반환→같은 사용자 LWS 비영 기존 중앙
usage/release·원장/Credit/claim·지원 멀티노드→same P2 공식 API/CLI/worker 사용자/권한/실패/복구→
P3 지원/운영/장애/upgrade/backup/restore/RPO/RTO/RC·최종 전체 회귀가 잔여다.
첫 배포판 미완료·목표 축소/선택 기능 추가/근거 없는 완료율·날짜 확정 없음이다.
