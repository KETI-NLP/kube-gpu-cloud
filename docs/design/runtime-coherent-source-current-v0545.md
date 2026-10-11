# v0.545 — coherent host source 현재성과 PID1 typed stream

기준 `1001e2a` / v0.544 / schema062. [현재 상태](status.md)/[증거](../evidence/runtime-coherent-source-current-v0545-2026-10-11.json)/기존 [coherent host](runtime-coherent-host-supply-v0544.md), [material v2·CNI](runtime-canal-inputs-source-binding-v0537.md), [기동 자격](runtime-startup-credentials-current-v0538.md)를 재사용한다. 제품 source1492·API/SQL/lock/native70 변경0이며 새 profile/journal/권위/회계기를 만들지 않는다.

## 실제 source 연결

v544는 새 host prefix에 최신 코드699를 설치했지만 기존 source8은 old host536 manifest에 bound였다. 이번에는 allocation/launch_fence/independent_deadline/physical_release의 원래 ID4·principal·device·scope를 유지하고 명시적 CAS expected8→revision9와 새 epoch/public key/token을 기존 공식 material v2 CLI로 적용했다. 신규 source로 우회하거나 원래 Gap을 지우지 않는다. binding digest는 새 installed manifest를 포함한 독립 metadata의 canonical digest이며 네 source에 공통이다. 같은 device/scope 유지와 binding digest 보존은 다른 조건이다. 원래8 digest 그대로라고 표시하지 않는다.

AMD prefix `/var/lib/gpu-platform/runtime-pilot-bea9163d28b56364c13a7fce785b2fc7`, manifest SHA `d5080bf347293c32919a205b56ba076d3fff22988553959daef9499e499d5104`, source payload SHA `bea9163d28b56364c13a7fce785b2fc771c92c6a56cce11451d56178ea1f8897`에 실제 연결했다. prepare/register/exact replay/FIRST 각4·기존 loader/current reopen4·old8 token401×4/stale expected0 CAS412×4가 통과했다. stale 요청의 mutation0·옛 material은 loadable/원문 보존이다. registered/replayed 결과 동일·원래 request expected8과 actual public registration9를 설치된 loader로 별도 읽고 intended fixed fields·binding digest·TLS current를 재검사했다. raw key/token은 호스트 밖으로 출력하지 않았다.

새 material/source 디렉터리8·파일28과 원래231을 보존했다. retained/ACK0·quarantinefalse·accounting/release/executionfalse·central session0이다. FIRST는 원래 빈 outbox 초기화이지 첫 allocation 발생이 아니다. source 회전이나 ACK는 fence/물리 반환/정산 권위가 아니다.

## 실행 환경·영향·정리

현재 original Rancher private FD/subject·cluster/node UID/boot/helper·신규 product457 UID/spec/Ready1/Secret hash/API Pod/Service·Ready scope5와 만료를 효과 직전 확인했다. 승인된 격리 system namespace의 임시 CPU Pod1만 hostPID/AppArmor Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root/RW exact parent로 사용했다. hostNetwork/privileged/SA automount/GPU0·image523/Never·bounded stage emptyDir64Mi/기한3600초다. 새 source leaf8 외 host native 효과0이며 기존 CA를 그대로 재사용했다.

Pod 생성 전에 label NetworkPolicy1을 설치·ingress deny와 원래 신규 API service/Pod IP TCP8443만 egress 허용했다. operator fixture JWT는 이 Pod의 emptyDir에만 stage하고 source 권한은 기존 중앙 API로 심사했다. token2는 same issuer/key/subject의 1시간 fixture이며 제품/Rancher/CNI 자격 회전/RBAC 변경/범위 연장0이다.

기록된 Pod UID `d0b8c120-71b6-430b-a048-2be64c404606`와 NetworkPolicy UID `3e39c37a-8205-4935-897d-6ee6f427a594`에만 DeleteOptions UID precondition을 적용했다. Pod 부재 확인 후 정책을 정리하고 내구 source/material/outbox/CA는 남겼다. 이후 원래 helper의 독립 읽기로 current9/원문259/capsule15/layout29/CNI6·원본 Calico 자격/키2·원래 사용자 archive inode/full SHA·parent 기존 pin 및 기록된 새 leaf만 존재/stage 빈 상태를 대조했다. 새 capsule/CNI/key/image 공급·CNI ADD/DEL·daemon/kubelet 신호/BPF/GPU/새 group·예약/Unknown 변경0이다. 정리나 Pod 부재를 물리 반환으로 표시하지 않는다.

제품4/Secret/API·DB Pod/양 node/boot/helper·공식 API/CLI Draft1/placement1/Ready scope5/policy2/Credit 전후 유지다. Credit balance.as_of는 읽기 시각만 전진·나머지 fields exact다. 개발 /tmp DB 시험은 새 fixture만 사용·종료/자체 잔존0이다. preserved35DB와 old product API/DB 접촉0이며 기존 legacy scope snapshot의 old namespace UID GET-only는 별도로 구분한다.

## PID1 조회의 진전과 경계

v544의 별도 systemctl persistence query를 같은 stream 수용이라고 취급하지 않았다. 이번에는 새 host544의 기존 PrivateSystemdManager로 original library/manager SHA·PID1 private socket 원래 pin·SO_PEERCRED/peer pidfd·현재 original channel/peer/bus를 검증하고 그 stream에서 gpu_infrastructure_unit 고정 property6(Id/InvocationID/MainPID/ControlGroup/ActiveState/SubState)을 실제 읽었다. 원래 unit 선언과 exact·original GPU infrastructure process3/Kubernetes binding2 전후 동일이다. LD_PRELOAD/LD_LIBRARY_PATH/LD_AUDIT는 interpreter·library 로드 전 transport env에서 제거했고 기존 제품 검사를 낮추지 않았다.

query 전후 manager._current와 동일 original stream/peer를 검사·host_dispatched empty/host_watchNone·unit/S1/native 효과0다. 임시 RO pre-CID plan만 사용·기존 native owner의 계획이라고 표시0·diagnostic handles는 닫는다. helper SELF/namespace를 미래 원래 shim caller로 채택하거나 원래 manager/primary/kubelet FD의 한 retained lifetime lease를 얻었다고 표시하지 않는다. 그 lifetime/accepted caller/독립 fixed Create/native 입력은 first whole 이전에 아직 연결해야 한다.

## 시험·실패·보존

관련15파일839 수집/실행/통과·fail/error/skip0·경고2/7·두 실행 361.56초/8.05초·same source1492/고유 case/전체 collection-JUnit exact다. 기존 material CAS/replay·source outbox/current/relay·allocation/release provider·native key/CNI/preflight/whole의 실패·경쟁·재시작 회귀이며 신규 시험0이다. 같은 source의 13파일630과 manager/infrastructure2파일209는 고유 case가 겹치지 않는 최종 실행이다. 추가 manager 시험의 제한 sandbox 실행209는13실패/196통과·SO_PEERCRED EPERM 등 커널 검사가 거절됐으며 실패 원문을 보존했다. 정상 개발 호스트의 새 fixture에서 같은 두 파일 전체209가 통과·제품 guard/코드 변경0·실패/중복 통과 합산0이다. 전체559파일15,779 수집만/전수 실행0·RC 소스 고정 후 전수는 필수다. 과거 통과와 합산하지 않는다. Ruff/format/mypy/설계/OpenAPI/CRI descriptor/diff·문서 링크/비밀/hash 검증은 evidence.static_review를 따른다.

첫 독립 RO exec 요청은 길어진 URI로 Rancher/nginx414가 실행 전에 거절했다. 원래 실패 출력/terminal을 보존하고 같은 코드·wire를 고정 small launcher의 stdin에 전달·새 output label로만 독립 읽기 성공했다. 호스트에 임시 script를 쓰거나 제품 guard를 낮추지 않았다. private 감사는 CLI result를 full registration으로 추정해 KeyError1·실제 loader의 public 등록/current를 읽어 원래 shape와 정확한 pinned payload SHA로 보정했다. 실제 source/native 효과 재시도나 실패를 통과에 합산0이다.

SQL001..062/uv.lock63/native70/원본11/frozen45/원래 서명 이력과 직전13 public evidence/private1593를 hash 대조했다. 공개 증거의 private 참조는 경로/크기/SHA뿐이며 실제 source token/key bytes·개인 credential을 커밋하지 않는다.

## 다음 필수 개발·시험

P1-O3: source9/host544와 이미 공급한 원문·CNI·layout·키를 재사용한다. 남은 독립 Create fixed policy/native CRI·원래 caller incarnation·한 retained original manager/primary/kubelet FD lifetime 및 조건부 원복을 연결하고, 공식 actual group/Pod selector→checked first whole/Owned를 검증한다. ARM 원래 CNI·키/source 준비와 실제 GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 중앙 usage/release·원장·Credit 비영 정산/다중 노드는 필수다.

이어 동일 설치 P2 공식 사용자·재시작/복구→P3 운영/runbook·RC·최종 전수 실행이다. first whole/GPU/반환/정산·첫 배포판 미완료다. 같은 승인 재질의·완료 공급/회전 반복·fixture/GET/ACK/Pod 종료를 권위로 해석·Unknown/Credit/slot 강제 해제·새 프로젝트 우회·선택 기능/종료 조건 축소0이다. 효과 직전 scope 만료 `2026-10-11T15:08:20.940314Z`·권한/current/UID/boot/feature 및 CNI credential/IPAM/log/cache/route/NP 영향과 기존 승인을 대조한다. source9/host544 공급과 native 키는 재생성하지 않는다.
