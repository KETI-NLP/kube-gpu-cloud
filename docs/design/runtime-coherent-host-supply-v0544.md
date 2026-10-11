# v0.544 — 원래 입력을 보존한 coherent host 공급

기준 `16b1a94` / v0.543 / schema062. [현재 상태](status.md)/[검증](../evidence/runtime-coherent-host-supply-v0544-2026-10-11.json)/기존 [v6 설치·layout](runtime-private-layout-host-supply-v0536.md), [CNI](runtime-canal-inputs-source-binding-v0537.md), [RO 이미지](runtime-readonly-image-inputs-v0539.md), [native 키](runtime-native-journal-key-preparation-v0543.md)를 재사용한다.

## 변경 이유와 계약

기존 실제 host536은 payload697이며 개발539..542의 RO 이미지 처리·조회 전 검증·두 member recipe가 없었다. 원래 FD 실행을 구 버전으로 시도하지 않고, 현 source1492 그대로 제품 wheel7·의존31/arch·payload699·native ELF3/arch를 기존 offline v6 capsule로 한 번 묶어 공급했다. 제품 소스/API/SQL/lock/native 프로토콜 변경·새 profile/journal/권위/회계기는 없다. 원래 Python/host prefix/manifest·full payload·동결 frontend 입력/lock export/current를 대조하고 기존 설치물은 덮어쓰지 않는다.

host536 대비 package delta는 기존 `runtime_image.py`, `runtime_gpu_host_execution.py`, `runtime_member_resolution.py`, `runtime_sandbox_user.py`와 신규 `runtime_member_sandbox_policy.py`, `runtime_member_create_policy.py` 여섯 경로뿐이다. native 키 공급 명령543은 wheel API가 아니라 이번 exact installer script에 포함된다. native source70과 non-test build inventory38은 유지한다.

## 실제 공급과 보존

두 노드 새 prefix는 `/var/lib/gpu-platform/runtime-pilot-bea9163d28b56364c13a7fce785b2fc7`이다. AMD manifest SHA `d5080bf347293c32919a205b56ba076d3fff22988553959daef9499e499d5104`, ARM `ab3d8baee1f43e128df8cecc480315331751a2a2fb2e8a4675d71d8c1df77a96`다. 공식 설치 fresh wheel-only probe/CLI27·readback 파일46/payload699·버전/config dump·FD 없는 frontend exit2가 양 아키텍처 실제로 통과했다. 각 original prefix pin과 디렉터리29를 기록·독립 RO helper로 원래 UID 정리 전후 대조했다.

기존 승인3-cap(SYS_CHROOT/SYS_PTRACE/SYS_ADMIN)·hostPID·AppArmor Unconfined·RO host root/RW exact platform parent·CPU 제한·SA automountfalse·Never/no hostNetwork/not privileged·bounded emptyDir256Mi의 설치 Pod2와 label deny-all 정책2만 생성/원래 UID 정리했다. manifest/payload·source231/키2/old layout29·old capsule14/10·parent/link/mount는 보존한다. stage mountpoint는 비어 있으며 설치 prefix와 CNI 파일은 남긴다. raw credential/키를 출력·커밋·archive에 포함0이다.

AMD에서 기존 공식 prepare-cni로 원래 ELF5+설정1을 새 prefix에 최초 exclusive 공급·copied inode/hash6·원본 Calico 자격/설정/ELF pin을 독립 RO 대조했다. 자격은 원래 `/etc/cni/net.d/calico-kubeconfig` 그대로, 복사0/CNI ADD·DEL0/host network 변경0이다. ARM CNI 공급은 아직0이다. native journal key2는 host536 prefix의 원래 파일 그대로 재사용하며 새 prefix keys 생성/복사/회전0이다.

양 노드의 새 설치된 `runtime_image` SHA가 manifest package payload와 동일함을 검사하고 기존 old-prefix 사용자 원문과 새 pause를 SandboxImageApproval/from_archive/current로 RO 검증했다. 사용자 archive 원래 inode·full SHA와 manifest/config/tree가 기존539 기록과 같다. operator source injection/tempfile/재복사/다운로드/pull/import/실행0이다. 실제 host 검증이지 GPU 프로그램 실행은 아니다.

## 신원·현재성 증거의 한계

기존 source ID4/revision8 공식 TLS GET는 전후 current다. 그러나 revision8의 manifest/prefix binding은 host536이며 이번 source CAS0이다. **새 host544 설치 성공을 source8의 새 manifest current 수용으로 표시하지 않는다.** 다음 same-ID CAS8→9는 새 source 출처가 아니며 과거 Gap이나 native 권위를 소급 증명하지 않는다. head/ACK·central session0은 allocation/fence/반환 증거가 아니다.

기존 원래 GPU infrastructure process3의 kernel process/cgroup handles와 Kubernetes UID/container/image binding2를 읽기 전후 검사했다. PID1 private socket은 원래 root-owned pin·SO_PEERCRED PID1·kernel SO_PEERPIDFD/independent pidfd·기존 executable SHA를 확인했다. diagnostic handles는 종료 시 닫는다. persistence unit의 fixed property 조회는 별도 systemctl 연결이므로 같은 authenticated private stream의 제품 manager unit 검사로 표시하지 않는다. 이 읽기는 helper namespace를 원래 caller로 채택하거나 한 retained original manager/primary/kubelet FD lifetime을 제공하지 않는다.

제품4/Secret/API·DB Pod/양 node UID·boot/helper와 공식 TLS API/CLI Draft/placement/scope/policy/Credit은 전후 같다. same-issuer/key/subject fixture read token2는 1시간·scope 연장0/제품·Rancher 자격 회전0이다. scope 만료 `2026-10-11T15:08:20.940314Z`를 효과 직전에 재검사한다. GPU request/native daemon/kubelet 신호/device BPF/새 group·예약/수동 DB/보존35DB/old pilot 접촉0이다.

## 시험과 실패 기록

최종 관련35파일1,573 수집/실행/통과·fail/error/skip0·동일 source/고유 case/전체 collection-JUnit exact다. 기존 installer/content/layout/CNI/native key/image/member/native input/kernel custody와 실패·경쟁·재시작 회귀를 선택했다. 신규 테스트0이며 과거/focused 통과를 더하지 않는다. 전체559파일15,779 수집만/전수 실행0이다. 새 /tmp PostgreSQL fixture만 사용·종료/자체 잔존0이다. Ruff/format/mypy/설계/OpenAPI/CRI descriptor/diff·문서 링크/비밀·private hash 검토는 evidence의 static_review를 따른다.

최종 관련 시험은 경고2·985.28초다. 감사의 두 exact 비교 실패는 collection 프로세스별 생성 UUID/합성 인증서 parameter ID15와 공식 balance의 `as_of` 조회시각 차이였다. 전체 같은 소스/함수별 parameter multiplicity를 대조하고 현재 관련1,573의 collection-JUnit exact는 그대로 유지했다. 사용자/Credit의 다른 모든 key/value는 exact이며 원래 두 `as_of`가 단조 증가함을 별도 검사했다. 첫 정적 검토의 PyYAML 미설치는 private 검사기 가정 오류·제품/시험 실패가 아니다. dependency/lock을 바꾸지 않고 기존 kubectl의 protected FD local config-view JSON/target 검사로 보정·원래 로그는 보존·새 sealed label로 검토했다.

첫 build는 module cache 내부 upstream overlay 금지, 다음은 offline dependency cache 누락으로 실패했다. 두 실패 산출물 보존·network download/host install0·정상 detached upstream와 기존 읽기 cache로 새 label의 build만 수행했다. 잘못된 시험 파일명 선택은 수집 exit4/실행0이다. private CNI dispatch의 처음 broad replacement는 읽기-only installed readback 분기를 탔고 CNI 생성0이었다. 이 출력은 prepare-cni.json으로 보존·정확한 mode 집합만 보정해 최초 공식 copy를 수행했다. 기존·부분 파일 덮어쓰기/실제 효과 재시도·제품 guard 완화0이다.

source1492/native70·SQL001..062/uv.lock·원본11/동결45/서명 이력·직전12증거/private1373를 hash 대조했다. 현재 public evidence의 private_references는 자격 원문이 아닌 원래 private file path/size/SHA뿐이다.

## 다음 필수 수용

같은 source ID4를 이번 manifest/prefix에 공식 CAS8→9로 연결·exact replay/FIRST/current reopen·old-token/stale-CAS 거절을 시험한다. 새 source/프로젝트로 우회하거나 source 등록을 native 권위로 취급하지 않는다. 남은 독립 Create fixed policy/native CRI·원래 caller incarnation·한 retained original manager/primary/kubelet FD 및 조건부 원복→공식 actual group/Pod selector→checked first whole/Owned다.

원문/키/user archive/CNI/layout/최신 package 공급은 이미 완료한 범위를 재실행하지 않는다. effects 직전 current source/권한/scope/node boot/feature 및 CNI credential/IPAM/log/cache/route/NP 영향과 기존 승인 범위를 대조한다. **설치와 진단 FD는 실제 native 권위가 아니다.** 이어 ARM 원래 CNI·실제 GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 중앙 usage/release·원장·Credit 비영 정산/다중 노드→동일 설치 P2 공식 사용자/복구→P3 운영/RC/최종 전수 실행이다. first whole/GPU/반환/정산·첫 배포판 미완료다. 같은 승인 재질의·완료 공급 반복·fixture/GET/ACK/Pod 종료의 권위 해석·Unknown/Credit/slot 강제 해제·선택 기능/종료 조건 축소0이다.
