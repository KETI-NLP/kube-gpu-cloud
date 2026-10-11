# 원래 Canal 입력 공급과 source8 실제 연결 — v0.537

## 범위와 계약

기준 `29ba490` / v0.536 / schema062. [최신 상태](status.md)/[검증 증거](../evidence/runtime-canal-inputs-source-binding-v0537-2026-10-11.json). P1-O3의 전용 CNI 빈 경로를 실제 원래 입력으로 채우고, 이미 설치된 host536와 기존 source4를 연결했다. 기존 중앙 usage/release·원장·Credit·current/CAS/멱등·불변 이력·원자 감사는 그대로다.

기존 표준 라이브러리 installer의 `prepare-cni`는 prefix·manifest SHA·prefix pin·directory pins·inputs JSON을 받는다. CLI에 staging destination/original-root 우회는 없다. 함수의 두 명시적 root는 local file TEST만이다. 실제 host는 uid/euid0와 원래 DIR0700 device/inode/owner/mode·계산된 capsule prefix·host arch/glibc를 요구한다. 원래 cni/bin/conf의 held FD/path pin을 재검사한다.

첫 배포판의 실제 original Canal용 닫힌 `gpu-platform-original-canal-cni-inputs/v1` 선언이다. source paths는 `/etc/cni/net.d/10-canal.conflist`, `/opt/cni/bin/{loopback,calico,host-local,portmap,bandwidth}`, original `/etc/cni/net.d/calico-kubeconfig`만이다. strict pin/size/SHA·regular/nofollow/nlink1·root600 config/credential·root755 ELF와 ELF64/arch를 검사한다. 이 ELF header 검사는 실행 의미나 native 권위의 증명이 아니다.

원래 config의 `k8s-pod-network`/CNI0.3.1/`calico→portmap→bandwidth`/Kubernetes datastore/host-local IPAM/original kubeconfig 참조를 요구한다. exact config bytes를 그대로 복사한다. Calico credential은 원래 보호된 경로에서 hash/pin만 대조하고 복사·위임·원문 출력하지 않는다. 다른 provider/임의 plugin/profile/inline credential/대체 경로·arch는 받지 않는다. 이는 첫 지원 범위의 준비이지 새 CNI 구현/설치 권한이나 allocation/fence 권위가 아니다.

source 전체를 먼저 검증하고 bin/conf가 비었을 때 exclusive loopback 첫 파일을 생성한다. 32 경쟁에서 한 승자만 가능하다. bin5를 먼저 공급하고 conf1을 마지막에 쓴다. 각 write 전후 root/manifest/원래 source와 기존 copied inode/SHA를 재검사하고 파일·부모를 fsync한다. 원래 경로 교체를 새 pin으로 recapture하지 않는다. 부분 실패·이미 존재하는 파일은 보존/재시작 거절·자동 수리/채택/삭제가 없다. 새 marker/journal/DB/accountant는 없으며 Owned/read/cleanup에 새 생성 조건을 요구하지 않는다.

## 실제 환경·권한·source 연결

현재 actor user-25cp2/cluster·node UID/boot/helper·제품4/Secret/API·DB Pod·same Ready scope5/policy2/Credit를 효과 전에 확인했다. 같은 승인3-cap CPU installer(SYS_CHROOT/SYS_PTRACE/SYS_ADMIN)/hostPID/Unconfined/RO host root/RW exact parent·NNP/RuntimeDefault/tokenoff/privileged=false/hostNetwork=false·bounded CPU/memory/emptyDir다. 임시 Pod1과 session-label/current API-IP TCP8443 egress 정책1만 생성했다. original UID 조건 삭제 후 system Pod0·정책 부재를 확인했다. 기존 operator fixture token은 emptyDir뿐이며 기존 issuer/key/subject token을 재사용·새 token/제품/Rancher 자격/범위 만료 연장0이다.

source ID4/principal/profile/capability/device/scope를 유지해 공식 material-v2 CAS7→8을 수행했다. host536 prefix는 `/var/lib/gpu-platform/runtime-pilot-cdb7d5ee61934db68708d5eb723487de`, AMD manifest는 `b5aa392474f59db421ff31b8aba7da4679b7c4fc7a48ef1013933c53ff069ec3`, package payload697이다. 각 exact replay/FIRST/current reopen4·superseded token401×4/stale expected CAS412×4가 통과했다. retained/ACK/head0·central session0·native facts0이다. enrollment/copy를 실제 allocation/fence/물리 반환·정산으로 해석하지 않는다.

새 material/source leaf8·file28을 만들고 기존203을 보존해 총231이다. 과거 Gap/keys/outbox/history를 삭제하거나 새 epoch로 소급 증명하지 않았다. old AMD capsule14·원래 parent/link-pin mount/inode·host original source파일을 전후 대조했다. source loader4의 current TLS 재열기도 original UID 정리 뒤 통과했다. empty stage/Pod 부재는 emptyDir 물리 소거·GPU 반환 증거가 아니다.

## 실제 CNI 공급과 미실행 영향

original config.toml은 version3이며 CNI 경로를 명시하지 않았다. config-v3.toml 이름 추정이나 첫 split table 선택을 authoritative current CNI로 삼지 않았다. 실제 primary CRI info에서 `/etc/cni/net.d`/`/opt/cni/bin`·Canal config를 확인하고 protected config/ELF/credential inode/SHA를 읽었다. CNI 원문/credential 내용은 출력하지 않았다.

공식 installer source SHA `e8a554231c38d2855072f73e38fb25e5a070ba879d85b9ea7d1f26c71f67ea96`를 검증한 뒤 workstation1의 준비된 private prefix에 CNI ELF5/config1을 실제 공급했다. 새로운 package wheel/Go ELF/capsule/제품 rollout은 필요 없어 실행0이다. host536 package697·manifest는 변하지 않는다. 신규 도구는 standalone으로 hash 확인해 실행한 것이며 기존 immutable Python payload를 최신 package 재설치했다고 표시하지 않는다.

copied6 inode/SHA·원래29 디렉터리 pin·다른 빈 구조·original CNI/credential 보존을 정리 전 installer/정리 후 독립 RO helper로 대조했다. 새 CNI 경로에 kubeconfig/token을 복사하지 않았다. ARM에는 이번 CNI를 공급하지 않았고 CNI ADD/DEL·NetNS 생성·host route/firewall/IPAM/cache/Calico endpoint·daemon·native first·kubelet 신호/device BPF·GPU 효과0이다. 파일 공급은 실제 host write지만 실제 CNI/NetworkPolicy 수용은 아니다.

원래 Canal의 IPAM/log/cache/host route와 existing credential 사용은 미래 실제 CNI 실행의 영향이다. 이를 이번 copy 승인이나 typed metadata만으로 승인/수용했다고 단정하지 않는다. first whole 효과 전에 구체적 경로·공유 Pod/NP 영향을 현재 승인과 대조한다. 가짜 isolated loopback을 실제 사용자 네트워크/NP 수용으로 대체하지 않는다.

## 최종 시험·실패·보존

신규25 포함 관련12파일628 수집/실행/통과·fail/error/skip0·경고2·338.88초다. 최종 source1487 고유 case/collection-JUnit를 정확히 대조했다. 전체556파일15,470 수집만/전수 실행0이다. 초기사례18/보강21·source 변경 중488 통과는 중복 합산하지 않는다. real local FS/pins·32 경쟁·partial/new interpreter 재시작 거절·source config/credential/binary와 copied bytes drift·directory 교체·strict malformed/foreign profile/arch/link·source CAS/replay/loss/current/native/CNI/주석 회귀다. ELF/capsule·positive 중앙/native/OS fixture는 TEST이고 실제 GPU 수용이 아니다.

초기 집중21 중18 통과/3 실패는 TEST intermediate directory의 inherited group-writable umask를 기존 private-parent guard가 거절한 결과다. TEST parent만0700으로 고쳤다. partial test는 실제 첫 loopback 파일이 생겼음을 추가 확인했다. 초기 typing annotation/unused import와 trace private module import 오류는 보존·계측은 TEST만이다. CNI metadata 탐색3 실패·첫 copy 전 kubeconfig FD guard 실패도 기록했다. 독립 새 FD에서 same inode/bytes/current actor를 확인했고 guard 변경 없이 새 precheck 뒤 최초 exclusive copy만 실행했다. 초기 FD 실패의 원인은 확정하지 않았다. 감사 driver의 stale-CAS 필드명 오류는 실제 registration_mutations0에 맞췄다. 제품 kernel/current/CAS/native/Credit guard 완화0이다.

Ruff/format2·mypy1·설계/OpenAPI/CRI descriptor/diff 검사 통과. source1486 중 installer1 변경·다른1485·신규 TEST1로1487이다. native70·SQL/lock63·원본11/frozen45/history·직전 private738 refs를 보존했다. 자기 새 /tmp PostgreSQL fixture 종료/잔존0을 실행 호스트 proc에서 점검했다. 보존35DB/기존 pilot DB/수동 SQL 접촉0이며 실제 중앙 CAS는 기존 API의 권한/CAS/UoW/감사 경로를 사용했다.

공식 TLS 사용자 조회 전후 제품4 UID/spec/Ready1·Secret/API/DB Pod·node/boot/helper·Draft1/placement1/Ready scope5/policy2/Credit가 같다. scope 만료 `2026-10-11T15:08:20.940314Z`를 연장하지 않았다. 제품 image523/host 공급536·source8·CNI 공급기537을 구분한다.

## 다음 필수 개발·시험

이번 current prefix/source8/AMD CNI pin을 유지하며 완료 공급/rollout/source 회전만 반복하지 않는다. first whole용 sealed bootstrap/permission 자격·완전 독립 opaque/native·actual group/Pod selector·원래 manager FD 수명/조건부 original 복구를 완성한다. source/scope/권한/UID/boot/primary feature와 실제 Canal credential/IPAM/log/cache/route/NP 영향을 효과 직전 확인해 checked first whole/Owned를 수행한다. static 준비 없이 Unknown이나 일회성 SELF probe를 만들지 않는다.

이어 ARM original CNI·실제 CNI-NP/GPU/독립 allocation-fence/raw/headACK/current/물리 반환/기존 usage-release·원장·Credit 비영 정산/다중 노드→같은 P2 공식 사용자/복구→P3 runbook/RC/최종 전수 실행이다. 아직 첫 whole/Owned/실제 GPU/독립 반환/기존 비영 정산·첫 배포판은 미완료다. 동일 승인 재질의·Unknown/Credit/slot 강제 해제·새 회계기·목표/지원 범위 확대·선택 UI는 없다.
