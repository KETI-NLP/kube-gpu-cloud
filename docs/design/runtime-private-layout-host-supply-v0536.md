# 전용 빈 디렉터리 준비와 실제 양 노드 설치 — v0.536

## 범위와 제품 계약

기준 `7391bef` / v0.535 / schema062. P1-O3의 누락된 private layout 준비를 기존 `scripts/install_runtime_pilot_inputs.py`에 추가했다. 독립 source 신원·중앙 current·회계·daemon/native launch의 권한을 만들지 않는다. [최신 상태](status.md)와 [검증 증거](../evidence/runtime-private-layout-host-supply-v0536-2026-10-11.json)를 함께 읽는다.

표준 라이브러리만 사용하는 standalone 공식 installer에 `prepare-layout --prefix ORIGINAL_PREFIX --manifest-sha256 ORIGINAL_SHA --prefix-pin-json ORIGINAL_PIN_JSON`을 추가했다. 기존 capsule→Python 설치 CLI는 유지한다. CLI에는 destination 우회가 없고 함수의 명시적 destination은 로컬 파일 시험 staging뿐이다.

실제 host는 uid/euid0·원래 prefix의 strict device/inode/owner/mode(DIR0700)·1MiB 이하 manifest SHA·기존 content/frontend/whole profile의 계산된 prefix·host arch/glibc를 요구한다. 기존 nofollow private-parent/regular-file 검사와 manifest 파일의 mode/size/hash, runtime config 정책을 재사용한다. 설치 Python payload의 별도 검증은 원래 `install_python`과 실제 readback이 수행한다. 빈 구조 자체는 Python 설치나 실행 가능성을 증명하지 않는다.

생성 고정 이름은 state/root/native/cni, cni/bin/conf, state/netns, state/journal 및 host/sandbox/gpu, sandbox/gpu 각각 ports·sources/k8s.io·sources/enrollment/k8s.io·launches/k8s.io·bundles다. 총29개 root-owned0700 디렉터리이며 파일·키·token·journal 원문·CNI 프로그램/설정·socket·netns mount·프로세스는 없다.

네 top 이름이 모두 없을 때만 시작한다. 첫 state exclusive mkdir이 한 생성자의 경쟁 승자를 정한다. 모든 디렉터리 FD를 보유하고 경로/FD·원래 prefix/manifest를 각 write 전후 대조·parent와 모든 디렉터리를 fsync한다. 원래 prefix 교체를 새로운 pin으로 recapture하지 않는다. 생성 전후 capsule 파일 hash를 보존한다. 실패 시 일부 구조를 남기고 재실행/기존 file-dir-link를 거절한다. 별도 DB 상태나 중복 journal·자동 delete/repair/adoption은 없다.

이 생성 함수는 optional 설치 준비이지 Owned/read/기존 cleanup의 새 조건이 아니다. 기존 이력의 실제 pin/원문/기동·복구 계약이 계속 기준이다. mkdir 성공·inode·manifest hash·Pod 종료는 native/allocation/fence/물리 반환/정산 권한이 아니다.

## 실제 환경·권한·영향

실제 시험 직전 cluster/owner 권한·namespace/node UID·boot/helper·제품4/Secret/API·DB Pod·Ready scope5와 동일 승인 영향을 대조했다. 같은 기존3-cap installer(SYS_CHROOT/SYS_PTRACE/SYS_ADMIN)·hostPID·AppArmor Unconfined·RO host root·RW /var/lib/gpu-platform만 사용했다. privileged/hostNetwork=false·NNP·RuntimeDefault·SA token false·read-only container root·bounded CPU/memory/emptyDir·GPU request0이다. 기존 승인13 native parent의 실제 기동은 이번에 수행하지 않았다.

개발533/534/535가 마지막 host532에 없으므로 현재 조합을 기존 offline 빌드/설치 경로로 공급했다. 최종 선택 ELF6·제품 wheel7·의존31/arch·payload697·native builder 입력38을 양 arch로 고정했다. native 전체70·uv.lock과 export를 보존했다. 초기 typing 보정 전 build는 별도로 남기고 최종 ELF 수에 합산하지 않았다. 새 prefix는 `/var/lib/gpu-platform/runtime-pilot-cdb7d5ee61934db68708d5eb723487de`이다.

AMD manifest `b5aa392474f59db421ff31b8aba7da4679b7c4fc7a48ef1013933c53ff069ec3`, ARM manifest `71783cb9b4d129ccbda85b1d467bc76ce03586e5950d979d35c89abe4ad33f39`. 양 노드 실제 wheel-only Python/CLI27·capsule46·payload697/hash·handler/native config dump·ELF version·원래 FD 없는 frontend exit2를 검사했다. 새29개 inode와 하위 목록/파일0을 정리 전 임시 installer와 정리 후 기존 RO helper로 독립 대조했다.

임시 CPU 설치 Pod2·label deny-all 정책2를 원래 UID DeleteOptions로 정리했다. durable prefix/원문은 그대로 보존한다. emptyDir stage는 helper view에서 원래 빈 host mountpoint로 보인다. 이를 Kubernetes emptyDir 물리 삭제나 GPU 반환으로 해석하지 않는다. old capsule AMD13/ARM9·AMD 원문203·원래 parent/link/mount·defaults inode/bytes·99 leaf 부재가 유지된다.

공식 installed TLS CLI로 Draft1/placement1/Ready scope5/policy2/Credit 금액을 전후 대조했다. fixture 동일 issuer/key/subject의 1시간 read token2 발급은 제품 자격/범위 연장·Rancher credential 회전이 아니다. scope 만료 `2026-10-11T15:08:20.940314Z`는 그대로다. 제품 image523·제품4 UID/spec/Ready1·Secret/API/DB Pod·node/boot/helper를 보존했다. 이번 source CAS0·새 group/reservation0·GPU0·kubelet signal/device BPF0·수동 DB/보존35DB/old pilot 접촉0이다.

## 최종 시험과 실패 기록

신규30 포함 관련8파일274 수집/실행/통과·fail/error/skip0·경고2다. 최종 source1486에 대해 unique case와 collection/JUnit를 정확히 대조했다. 전체555파일15,445 수집만/전수 실행0이다. 집중30와 보강 전274는 합산하지 않는다.

실제 로컬 파일 inode/empty tree/원본 보존·32 경쟁 단일 승자·mkdir/fsync 부분 실패·재실행·prefix 교체·manifest 변조/link/mode·standalone/module help·CLI override 거절을 검증했다. 기존/부분 file-dir-link12 경우는 새 isolated Python 프로세스도 거절하고 원본을 보존한다. ELF/wheel capsule fixture는 TEST이며 native 권한이나 actual GPU 수용이 아니다.

초기 존재하지 않는 시험 파일 선택은 exit4/실행0이었다. typing annotation1은 최종 capsule build 전에 보정했다. 실제 읽기/정리 첫 시도2는 시스템 Python의 jwt import 실패로 host 효과 전에 종료했고 기존 가상환경으로 원래 UID 검사 작업을 한 번씩 실행했다. 실패와 보정 전 source/tests/build를 private 증거로 남긴다. 제품 kernel/current/native/Credit guard 완화는 없다.

Ruff/format2·mypy1·설계/OpenAPI/CRI descriptor/diff 검사 통과. 기존 source1485 중 installer1 변경·다른1484·신규 test1로1486이다. native70·SQL/lock63·원본11/frozen45/history·직전 private529 refs를 보존했다. 자기 새 /tmp PostgreSQL fixture 종료/잔존0을 실행 호스트 proc에서 점검했다.

## 미완료와 다음 개발·시험

host 공급536은 실제지만 source4의 마지막 검증 revision7은 이전 host532 manifest에 연결되어 있다. 이번 source CAS나 원문/head/ACK/current 세션 수용을 새로 주장하지 않는다. 빈 cni/native/state/netns는 각각 actual CNI 설정·sealed key/source custody·native 소유자/기동을 대신하지 않는다. 첫 whole/Owned·실제 GPU·독립 반환/비영 중앙 정산·멀티노드·같은 P2/P3·첫 배포판은 미완료다.

다음 P1-O3는 이번 원래 pin을 보존하며 actual CNI·밀봉 자격·완전 독립 opaque/native를 준비한다. 동일 공식 source CAS7→8을 이번 manifest에 연결하고 replay/old-token/stale-CAS/current reopen을 검증한다. actual group/Pod selector·원래 manager FD 수명·조건부 original 복구가 준비된 뒤 checked first whole/Owned를 수행한다. static 준비 없이 Unknown이나 일회성 SELF probe를 만들지 않는다. 새 공급이나 guard 추가를 이 실제 수용 대신 반복하지 않는다.

효과 직전 현재 scope/권한/UID/boot/primary feature/공유 Pod 영향을 다시 확인한다. 같은 승인 범위는 재질문하지 않으며 대상/권한/민감 목적지 변경분은 기존 승인과 대조한다. 이어 P1 GPU/독립 raw/headACK/current/물리 반환/기존 usage-release/원장/Credit 비영 정산/멀티노드→같은 P2 공식 사용자/복구→P3 runbook/RC/최종 전수 실행이다. Unknown/Credit/slot 강제 해제·새 회계기·fixture/ACK/종료의 권위 해석·지원 범위 확대/선택 UI는 없다.
