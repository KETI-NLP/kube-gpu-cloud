# v0.551 — 최신 실행 코드의 양 노드 실제 offline 공급

기준 `cf3cd0c` / v0.550 소스 / schema062. [현재 상태](status.md), [검증](../evidence/runtime-current-offline-host-acceptance-v0551-2026-10-11.json), [공식 compiler](runtime-member-offline-compiler-v0550.md), [기존 설치](runtime-coherent-host-supply-v0544.md), [source9 연결](runtime-coherent-source-current-v0545.md)을 잇는다. 이번 제품·시험 소스 변경0이며 이미 구현한 CDI/Options/metadata/compiler를 실제 설치물에 연결했다. 실제 공급·설치 CLI 검증과 사용자/native/GPU 수용을 구분한다.

## 계약·실제 설치

원래 offline v6 capsule/installer/layout/CNI 계약을 사용한다. 현재 wheel7·의존31/arch·전체 payload703·기존 native38 build 입력을 같은 whole inventory로 대조했다. host544 대비 package delta9개 중 신규4개다. 기존 native70/SQL001..062/uv.lock 변경0·새 profile/journal/source/권위/회계기0이며 중앙 usage/release·원장·Credit/current/CAS/멱등성/불변 이력/원자 회계·감사를 유지한다.

전체 Python payload가 달라진 옛 native pair를 이번 소스의 pair로 재표기하지 않는다. 원래 generate/build_pair를 offline cache로 실행해 새 ELF6·현재 pair2를 만들고 capsule whole inventory·wheel payload·lock export·arch/glibc를 exact 검사했다. dependency 다운로드·기존 build source/cache 수정0이다.

양 노드의 새 불변 prefix는 `/var/lib/gpu-platform/runtime-pilot-9c72e6314be6c8ecf355e5361e839bdf`다. AMD manifest `66af990452f3c443e20899be0436d884b9891caf3bf83cfea7d16e355a0c39b8`, ARM `5c90f188b0f68561941d52ad5992e3fc3378121e183e609977599c710ccd8c3b`다. 각각 공식 설치 fresh wheel-only probe/CLI27·파일45+manifest1·payload703·원래 FD 없는 frontend exit2/config dump/version·독립 helper readback을 실제 수용했다. module SHA/full payload와 새 compiler help도 설치된 interpreter에서 검사했다.

각 prefix에 layout29와 CNI ELF5/config1을 공식 exclusive 작성했다. 원래 Calico credential은 원래 경로 그대로이며 복사0·CNI ADD/DEL/IPAM/log/cache 효과0다. AMD의 원래 host536 키2와 ARM의 원래 host544 키2를 재사용·새 생성/복사/회전0이다. 기존 사용자 archive inode/full SHA·pause를 새 설치된 image verifier로 RO 검사·overlay/tempfile/다운로드/pull/import/이미지 실행0이다. 기존 layout58/node·옛 capsule15/11·AMD source259·parent/link/mount·CNI 원본/복사본·키/사용자 archive를 모든 공급 guard와 정리 전후 대조했다.

## 실제 영향·정리

효과 전 original Rancher protected FD/subject·namespace UID·권한·node UID/boot/helper·제품4 spec/Ready·scope Ready/revision5/만료를 확인했다. 동일 승인된 system namespace의 CPU installer Pod2/label deny-all 정책2만 생성했다. hostPID/AppArmor Unconfined·dropALL+SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·privileged=false/NNP/RuntimeDefault·RO host root/RW exact platform parent·automount=false/Never/hostNetwork=false·bounded emptyDir256Mi다. 기존 승인 native13으로 확대하거나 kubelet defaults RW를 추가하지 않았다.

Pod/정책은 원래 UID precondition으로 정리했고 독립 helper가 부재·stage 빈 상태·같은 설치물과 원래 pin/SHA를 재확인했다. 검증용 emptyDir의 TEST 파일은 임시 Pod와 함께 정리되는 산출물이며 제품 원문/PVC/키/설치물 삭제가 아니다. GET 부재를 물리 반환/emptyDir 안전 소거/NetworkPolicy enforcement 증거로 해석하지 않는다. native daemon/kubelet 신호/BPF/GPU/새 group·예약/수동 DB/보존35DB/old product API·DB 접촉0이다. 기존 scope snapshot의 old namespace UID GET-only는 구분한다.

공식 TLS API/CLI로 같은 Draft1/placement1/scope5/policy2/Credit을 공급 전후 읽었다. balance.as_of의 읽기 시각만 전진하며 금액/권한은 exact 보존한다. same-issuer/key/subject 1시간 fixture read token2만 갱신·Rancher/제품/CNI 자격 회전/RBAC/제품 rollout0·scope 만료 `2026-10-11T15:08:20.940314Z` 연장0이다. 제품 image523과 이번 설치된 host 소스550를 구분한다.

## 설치된 CLI 검증과 실패 경계

실제 AMD/ARM의 설치된 공식 `python -I -B -m gpu_platform_agent.runtime_member_compile`로 **명시적 TEST** 선언2를 stage에 작성·컴파일했고 새 프로세스 재실행2회/노드가 기존 출력을 거절·원문 inode/SHA를 유지했다. 원래 fixture의 selector/source/caller/device/layout은 TEST이며 source URI `.invalid`/caller `/TEST/`를 검사했다. UID1000 개발 fixture의 owner 숫자만 시험 호출 UID0에 맞춘 새 label의 TEST pin이다. 실제 node/source/layout 정책이나 first-start/member/실행 권위로 채택하지 않았다. 이 검증은 실제 설치·arch CLI 호환성이지 실제 사용자 LWS/native/GPU 수용이 아니다.

초기 private capsule driver의 중첩 pair ref lookup 실패·다음 옛 pair/현재 whole payload mismatch는 host install0으로 종료했다. 원래 build 결과/실패를 보존하고 새 current pair를 빌드했다. private 중첩 driver syntax 오류는 host 실행0이다. API가 readOnly:false를 생략한 mount 비교 실패도 CLI 실행 전이며 같은 false 기본값만 exact 정상화·다른 mount/security 조건은 유지했다. 원래 UID1000 TEST pin을 root 호출에 전달한 CLI1은 기존 allocation_source.inputs owner 검사로 거절·compiled output0이었다. 비밀 없는 frame 진단으로 위치를 확인하고 제품 guard를 바꾸지 않았다. 원래 파일/실패/진단을 보존하고 새 root-TEST label만 실행했다. 성공2/의도된 재시작 거절4와 실패1을 구분·합산하지 않는다.

공급 후 source current의 private 재사용 wrapper는 기존 로그 이름과 충돌했고, 다음 변환은 HTTP 실행 전 assertion으로 중단됐다. 원래 로그를 덮어쓰지 않았다. 새 고유 label의 독립 읽기로 최신 설치된 reader의 `_load`/`_fresh`를 사용해 기존 material·공식 TLS 등록4를 재검사했고 최초 등록 metadata와 exact 동일함을 확인했다. source/host 효과 재시도나 회전은 없다.

## 회귀·현재성 한계·다음 필수 수용

현재 고정 source1504의 관련21파일 **1,042 수집/실행/통과**·신규0·fail/error/skip0·경고2·329.20초·고유 case/같은 source/collection-JUnit exact다. 전체563파일 **15,989 수집만/전수 실행0**이다. 새 /tmp PostgreSQL만 사용·종료/자체 잔존0이며 native70/SQL+lock63/원본11/frozen45/서명 이력·직전19증거 private2158을 검증한다. 과거 source/통과·이번 실제 CLI를 pytest 수에 더하지 않는다. 정적·문서·비밀/hash 검토는 최종 증거를 따른다.

기존 source9 네 개의 공식 TLS current는 이번 전후 fresh 읽기지만 **host544 manifest에 bound**다. source CAS/key/epoch/새 source0·새703 prefix의 manifest current binding은 미완료다. source 등록/서명/head/ACK/빈 retained/관측 부재를 allocation/fence/물리 반환·중앙 정산 권위로 해석하지 않는다. 아직 한 retained original manager/primary/kubelet FD lifetime이나 actual first whole/Owned가 없다.

다음 P1-O3 개발·시험은 같은 source ID4를 새 설치 manifest에 공식 CAS9→10으로 연결하고 replay/FIRST/current·old token/stale CAS 거절·옛 Gap/원문 보존을 수용하는 것이다. 공급된 compiler/CNI/키/archive를 재사용해 독립 actual first-start 입력·caller/native anchor·ARM source/infrastructure·원래 manager/primary/kubelet FD lifetime/조건부 원복→공식 actual group/Pod selector·checked first whole/Owned→실제 GPU/독립 allocation·fence/raw/headACK/current/적격 반환·기존 비영 중앙 정산/다중 노드다. 이어 동일 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수 실행이다. 효과 직전 current 권한/source/scope/UID/boot/version·host/CNI 영향과 기존 승인을 대조하며 같은 승인 재질의·완료 공급 반복·Unknown/Credit/slot 강제 해제·새 프로젝트 우회·선택 기능/종료 조건 축소0이다. 첫 팀 사용 배포판은 미완료다.
