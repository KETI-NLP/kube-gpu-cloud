# v0.478 — 원래 member 신원으로 CRI 요청 분류·기존 scoped 실행 연결

기준 `acaedf8b480e9a217c95239728dec8d284b0d01d`/schema062.
[상태](status.md)/[남은 티켓](../handoff/sol-development/04-remaining-work.md)/
[검증](../evidence/runtime-kubelet-domains-v0478-2026-10-09.json).
기존 pilot 보존·독립 설치457/image455/node471 유지·이번 코드 미배포다.

## 이번 구현과 다음 연결의 경계

새 registry/provider/source/key/journal/회계 대신 기존 `OriginalGPUHostExecution`과
`runtime_kubelet_owned.members`의 **원래 retained signed member**를 재사용한다.
원래 RPC 응답을 잃었거나 확인된 CID 필드가 없더라도 원래 signed node의 SID/CID를 보호한다.
소비된 enrollment의 원래 node가 없으면 Unknown/해석 불가이지 미발행/primary가 아니다.
현재 중앙 사용량·release·원장/Credit·claim/Unknown 경로는 변경하지 않는다.

`DomainRoute(primary/scoped/merge)`는 전달 범주일 뿐 호출·권한·실행·반환 승인서가 아니다.
동결 descriptor의 전체35개 method를 정확한 service/path로 조회·schema/기존 strict decoder 불변이다.
분류는 IO 없이 원래 frame lock 안에서 기존 local/member 확인→파싱→동일 원래 graph를 재확인한다.
확인된 RPC SID/CID가 있으면 원래 signed ID와 같아야 한다. fork/다른 frame·binding/generation/creator/node
교체와 분류 중 ID 변경은 재기준화 없이 거절한다. 원래 member가 살아 있는 동일 owner의 worker 재시작만
같은 참조로 재검토한다. 새 프로세스의 원래 참조 복구/인수 구현은 아니다.

기존 인증 `OriginalKubeletIngress.classify`는 원래 peer/transport를 전후 확인한다.
`dispatch_selected`는 scoped만 기존 `dispatch`로 연결하고 원래 전체 입력/current/native gate를 유지한다.
기존 Owned Stop/Remove는 별도 신규 source admission이 아닌 원래 ownership과 **매번 현재 권한**을 사용한다.
source가 철회돼도 적법한 원래 정리가 가능하지만 ownership/permission이 철회되면 native IO 전에 거절한다.
primary/merge·지원되지 않는 scoped method는 이 API에서 거절·primary fallback0이다.
최종 transport 재검사는 이미 일어난 효과의 rollback이나 재실행 허가가 아니다.

**Go main/기존 IPC·공식 startup primary FD와 아직 연결하지 않았다.** 기존 운영15개/IPC/상속 계약은 그대로다.
v477 whole-primary 전송과 이번 Python 분류/기존 scoped 호출은 각 구성요소 수용이다.
공통 status/list/image/stats/events의 production 합성·중복/충돌·한쪽 실패 처리와 whole-route 시작/복구는 잔여다.
Version/Status/RuntimeConfig 등의 현재 primary metadata 선택을 scoped Ready/health 권위로 사용하지 않는다.
Status의 scoped 상태 반영을 포함한 공통 응답 정책을 마친 뒤에만 whole-route를 활성화한다.

## 일반 경로를 보존하면서 격리 경로 우회를 차단

원래 runtime handler/Pod namespace/UID 중 하나라도 일치하면 scoped다. 나머지 필드가 잘못됐다고
일반 경로로 내리지 않는다. Create의 원래 sandbox ID와 직접 작업의 원래 SID/CID도 같은 원칙이다.
Exec/stats/resource-update/checkpoint 같은 아직 지원하지 않는 scoped 호출도 scoped로 남고 기존 gate에서 거절된다.

일반 raw는16MiB 한계 안에서 **최초 bytes 그대로** 보존한다. 기존 scoped32KiB/전체 승인 계약을 완화하지 않는다.
분류 carrier의 중복 ID·metadata/config/filter/image·잘못된 wire type/깊이/길이는 fail closed다.
일반 경로의 비신원 map/unknown 필드는 원래 backend의 의미를 위해 보존한다.
이 좁은 carrier 검사기는 scoped full packet 승인 parser를 대체하지 않는다.

고정 공식 [containerd container list](https://raw.githubusercontent.com/containerd/containerd/v2.2.3/internal/cri/server/container_list.go)는
단일 매칭의 짧은 ID를 정규화하며 ID/sandbox/state/label 조건을 AND로 적용한다.
[image store](https://raw.githubusercontent.com/containerd/containerd/v2.2.3/internal/cri/store/image/image.go)/
[시험](https://raw.githubusercontent.com/containerd/containerd/v2.2.3/internal/cri/store/image/image_test.go)은
algorithm 유무와 잘린 config digest 해석을 지원한다. 이번은 기존 고정 cache 읽기이며 HTTPS/실제 서버 호출0이다.
원래 ID의 prefix는 직접 효과의 primary 우회를 막는 용도로만 scoped에 예약한다.
native 요청을 full ID로 고치거나 prefix를 독점 ownership으로 추정하지 않는다. 기존 full-ID gate가 거절한다.
검증된 원래 config digest의 전체/짧은/algorithm 없는 표기도 예약·이미지 metadata를 source 권위로 승격하지 않는다.
원래 real OCI approval 객체/immutable pin·reference/architecture만 재사용한다. archive가 사라져도 ID 보호는 남지만
그것이 archive current/실행/물리 반환을 승인하지 않는다. 실제 IO는 기존 archive/current 검증을 별도로 통과해야 한다.

필터 없는 목록과 matching label/짧은 목록 ID는 **merge**다. label/prefix는 독점 신원이 아니다.
다른 sandbox AND 조건은 scoped container를 제외한다. scoped 조회 복사본의 ID/parent만 원래 full 값으로 좁히고
primary 최초 raw는 변경하지 않는다. 정확한 원래 ID는 잘못된 kind/다른 필터가 있어도 기존 scoped gate로 보낸다.
이벤트/metric의 공통 view도 merge로 명시한다. 아직 merge executor가 없으며 호출을 거절한다.
두 runtime에서 충돌하는 짧은 ID·공통 image ref/ID·events 순서/취소·unavailable view는 다음 compositor가 처리해야 한다.
ID collisions를 합성 fixture나 로컬 protobuf 결과로 실제 allocation/fence 권한으로 해석하지 않는다.

## 시험·실패 기록

관련18파일 **657 수집/실행/통과**·신규158(정책135/agent23)·단일 최종 고정 source·621.14초·fail/error/skip0이다.
포함 Go race2패키지 최상위25(helper1)/하위61 통과·Python 수에 미가산·offline 양 arch compile만이다.
전체507파일 **13,746 수집만/전수 실행0**·installed node pytest/DB 시험0·새 /tmp PG parent empty다.
Ruff/format6·scoped mypy4·동결 descriptor 검사를 통과했다. 실제 결과는 연결된 검증 JSON에 기록한다.
초기 정책101pass/2skip은 유효하지 않은 TEST 매개변수를 정리해
skip을 제거했고 초기 agent 포함113pass, 확장123pass는 최종 수에 미가산이다.
추가 검토의 **3fail**은 직접 짧은 ID primary 오분류·외부 sandbox 필터의 불필요한 merge·scoped parent 미정규화다.
제품 수정 뒤 정책104pass를 확인했고 image digest prefix/통계 목록/여러 직접 method/원래 ingress short-ID 거절 시험을 확장했다.
이 중간 결과도 최종 관련 회귀에 가산하지 않는다.

시험은 동결 descriptor와 실제 local Go/Unix/pidfd/gRPC·real OCI bytes를 사용한다.
signed member/source/중앙 binding/permission/native callback과 일부 frame 입력 guard는 **TEST**다.
원래 resolver·현재 권한 거절·graph 경쟁·응답 유실 ID·same-owner worker metadata 재검토·transport loss/no IO를 검증한다.
새 process의 원래 owner를 인수하거나 실제 kubelet/driver/GPU/source/fence/비영 중앙 정산을 검증한 것은 아니다.
보존35DB/제품DB·cluster/host·GPU/source/자격·외부 network 접촉/변경0이다.

SQL001..062/uv.lock63·원본11/frozen45·native66/Go manifests·기존 reader/verifier/중앙 회계·signed 역사 보존이다.
기존 wire/ingress 본문은 추가 metadata API/선택 호출 외에는 그대로다. 직전 public hash/private31도 그대로다.
release의 기존 frontend8 명시 pin 목록과 capsule/pair schema는 바꾸지 않는다.
새 Python 파일은 전체 package payload/wheel hash 범위에 속하며 ingress SHA 변경으로 이전 pair는 current가 아니다.
실제 새 capsule build/배포·installed pytest 수용을 주장하지 않는다.

## 다음 필수 개발·시험과 종료 조건

P1-O3: 상속 Go transport→동일 Python owner의 분류 IPC와 원래 primary FD lifecycle을 연결한다.
일반16MiB를 기존 작은 SEQPACKET 한 번으로 보내지 않는다. bounded framing/nonce·원래 FD/current·유실 재발행0을 검증한다.
공통 Status/목록/image/stats/events view의 scope/중복/short-ID 충돌·거절/실패/경쟁/재시작·fallback0을 시험한다.
current release pair/capsule/full request와 실제 kubelet incarnation/effective route·두 architecture/CNI/NP를 수용한다.
node-global 실제 현재 영향/backup/rollback 미준비·과거 v475 Pod30/42를 현재 inventory로 쓰지 않는다.
부분15-method primary 전환0·NET 추가 미답변/적용0·source458 old455 자동 인수0·동일 승인 재질문 없음이다.
그 뒤 같은 신규 설치 actual GPU/독립 source/raw/head-ACK/current·철회/물리 반환→같은 사용자 LWS 비영 기존 중앙
usage/release·원장/Credit/claim·멀티노드→P2 full offline/API·CLI·worker 사용자/실패/복구→P3 운영/RPO/RTO/RC·전체 회귀다.
독립 신규 설치 기준 승인은 이미 적용됐다. 기존 pilot/Unknown과 목표는 유지하고 선택 기능을 추가하지 않는다.
첫 배포판 미완료·완료율/날짜 확정 없음이다.
