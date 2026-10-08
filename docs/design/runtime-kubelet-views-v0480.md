# v0.480 — 원래 primary와 같은 owner의 공통 unary 목록

기준 `6aa35c00dd9a14d8852c04767f0171af06647409`/schema062.
[상태](status.md)/[남은 티켓](../handoff/sol-development/04-remaining-work.md)/
[검증](../evidence/runtime-kubelet-views-v0480-2026-10-09.json).
기존 pilot/독립 설치457/image455/node471 보존·이번 코드 미배포다.

## 이번 구현

`ListPodSandbox`, `ListContainers`, `ListImages`의 공통 조회를 pure helper에만 두지 않고
원래 sealed Go frontend → 같은 Python ingress → 기존 query/Owned dispatch 경로에 연결했다.
새 source/registry/permission provider/journal/회계/SQL은 없다. 원래 signed member resolver와
원래 이미지 archive 검증 identity를 그대로 사용한다. 응답의 ID를 등록하거나 owner로 인수하지 않는다.

**GPCRID03**은 이전 단일 단계 GPCRID02와 명시적으로 다르다. header33/chunk16KiB/nonce16,
일반16MiB와 scoped32KiB 경계는 유지한다. old/new 조합은 decode 전에 거절되어야 한다.
이 구분 없이 code7을 old owner에 전달하면 method index로 해석될 수 있으므로 혼합을 허용하지 않는다.
legacy GPCRI1·startup v1/v2·기존15-method dispatch/handle_once·sealed FD custody는 유지한다.
startup v3 whole mode도 같은 양쪽 검증된 current release로 묶어야 한다. 역사적 pair 계약을 조용히 확장하지 않는다.

같은 request nonce 아래 다음 순서이며 ordinary raw는 primary에 처음 받은 그대로 전달한다.

1. complete request → 원래 owner의 분류·원래 scope/member snapshot.
2. supported common list만 MERGE6/empty → Go의 기존 original primary relay.
3. 원래 primary unary body/header/trailer를 buffer한다. native 거절은 ABORT8/empty,
   성공은 PRIMARY_REPLY7/body다. 재연결/재요청/partial primary-only 응답은 없다.
4. Python이 같은 nonce/phase와 원래 graph를 재검토하고 기존 scoped dispatch를 호출한다.
   scoped 요청만 full original ID/parent/approved reference로 bound한다. current/Owned gate를 우회하지 않는다.
5. 원래 graph·응답 scope·충돌을 검증하고 final current 또는 기존 Owned state review를 다시 검사한다.
   COMPOSED9/body 또는 기존 refusal1..4/empty다. Go도 원래 parent/kubelet/daemon guard를 유지한다.
6. 검증된 공통 응답만 client에 보낸다. original native refusal/status는 보존하지만 scoped 실패를
   primary 성공으로 바꾸지 않는다. ABORT의 끝까지 소진하여 다음 request와 phase를 섞지 않는다.

Go IPC mutex는 bounded unary round trip 전체를 보호한다. absolute deadline/재전송0을 유지한다.
Python의 원래 execution lock은 **non-reentrant**다. snapshot 때만 짧게 잡으며 query/Owned가
같은 lock을 직접 잡도록 IO 전후에 놓는다. 원래 graph가 바뀌면 결과를 거절한다.
정리·생성·장기 이벤트가 무한 대기할 lock으로 사용하지 않는다. 이벤트 자체는 이번 구현 범위 밖이다.

## 목록과 충돌 계약

primary repeated record 순서와 ordinary unknown fields를 보존하고 verified scoped record만 뒤에 붙인다.
같은 ID의 canonical record가 완전히 같을 때만 양쪽 간 dedup한다. 한쪽 내부 중복,
서로 다른 state/metadata/image/unknown 내용의 같은 ID는 fail-closed다. 최신 응답이 이긴다고 추정하지 않는다.
primary 원문 안의 repeated identity carrier도 기존 deny-only wire 검사로 검토하여 protobuf last-value로 숨기지 않는다.

원래 SID/CID는 기존 sandbox/container record 검증을 재사용한다. 다른 ID가 원래 Pod namespace+UID
또는 parent SID를 가리키면 외부 실행으로 받아들이지 않는다. state/label/ID/parent 필터를 AND로 확인한다.
protected short ID가 ordinary와 original 두 ID를 동시에 가리키면 거절한다. short ID로 효과 권한을 만들지 않는다.

이미지는 approved reference와 원래 **pause/application 순서의 config SHA**를 대응시킨다.
같은 reference의 다른 config ID, 대응 뒤바꿈, 같은 ID의 다른 record는 거절한다.
공통 tag/digest 충돌을 보고 기존 이미지 ownership/실행/fence/물리 반환 권위를 생성하지 않는다.
canonical record의 repeated tag/digest 순서까지 같아야 identical로 취급하는 보수적 정책이다.

기존 Owned `current()` 본문만 공유 함수로 옮겨 조회 결과 발행 직전에도 동일 중앙 `state` 심사를
다시 쓴다. 새 권한 클래스나 새 lease/journal은 없다. authority lease는 기존처럼 중앙 심사 중에만
잡으며 native query IO 동안 유지하지 않는다. 마지막 거절 시 이미 계산된 body도 폐기한다.
Unknown/예약/Credit/호출 slot/원래 이력·물리 반환 상태는 변경하지 않는다.

## 시험과 보정 기록

최종 소스의 수집·실행·통과, Go race/양 architecture offline compile, 정적 검사 및 원문 hash는
연결된 검증 JSON에 별도로 기록한다. 전체 수집은 전수 실행이 아니다. 실제 node kubelet/containerd,
GPU/독립 authority/같은 사용자 LWS 비영 중앙 정산을 검증한 것은 아니다.

관련23파일 **759 수집/실행/통과**·신규56(정책36/연결16/Owned4)·단일 최종 source·567.46초·fail/error/skip0이다.
포함 Go race2패키지 최상위31(helper1)/하위77·신규2/4·Python 수에 미가산·양 arch offline compile다.
전체512파일 **13,848 수집만/전수 실행0**·installed node pytest/DB 시험0·새 /tmp PG parent empty다.
Ruff/format8·mypy4·gofmt2·vet2·동결 descriptor·보존 검사는 통과했다.

실제 로컬 sealed Go/Python/Unix/pidfd/channel의 list round trip·16 동시 요청·worker 재시작,
양쪽 실패/거절 후 다음 요청·32KiB 초과 ordinary 응답·short ID 원문/좁힌 scoped copy를 시험한다.
scope/중복/metadata/필터/이미지 alias 충돌·원문 duplicate identity·final 권한 철회,
second phase nonce/code/abort-body/transport 유실·partial 결과 폐기도 포함한다.
central/member snapshot/native reply는 명시 **TEST**다. 기존 실제 typed resolver/권한/query 회귀도 함께 실행한다.
신규 Go buffer 시험은 실제 unary metadata 보류/복사/중복/한계·original deadline과 old protocol 거절이다.

초기 집중 시험 **54pass/6fail**은 빈 TEST labels, 생성 전에 worker restart를 요청한 TEST,
Port class를 dict처럼 사용한 철회 TEST 가정이었다. 이를 보정했다.
철회 시험 중 original execution lock 중첩 교착도 발견했다. 정확히 확인한 disposable pytest와
그 TEST 자식 두 개만 TERM으로 종료하고 partial stdout을 보존했다. 해당 중단을 성공으로 세지 않는다.
snapshot만 잠그도록 제품을 보정하고 TEST query도 같은 non-reentrant lock을 확인하게 했다.
보정 집중 **68pass**와 그 뒤 protocol 변경 전 관련 **758pass/570.09초** 실행은 최종 통과 수에 더하지 않는다.
old/new phase 혼합을 막기 위해 GPCRID03으로 분리한 뒤 최종 고정 source로 다시 회귀한다.
첫 runner 경로 결합 TypeError는 pytest 실행 전이었다. Ruff/mypy 진단도 보정 후 최종 재검사한다.

이번 cluster/host/제품·보존35DB/GPU/source/자격/외부 network 접촉·변경0이다.
새 /tmp fixture parent만 사용하고 DB 시험/기동0이다. SQL/lock63·원본11/frozen45·old native66,
원래 primary/custody/retry/legacy dispatch·중앙 회계·역사 signed raw·직전 private20을 보존한다.

## 다음 필수 개발·시험

P1-O3 공통 Status health policy·stats/metrics와 장기 events의 원래 scoped 검증을 연결한다.
이미지는 이번에 unfiltered 공통 ListImages를 연결한 것이며, protected config-ID 필터/ImageStatus의
기존 scoped 참조 계약과 shared-image 조회 정책은 추가 호환 검증이 필요하다. 전체 이미지 서비스 수용으로 표시하지 않는다.
event 순서/취소·양쪽 종료/철회·unary Stop과 경쟁할 때 장기 lock 점유0·fallback0이 필요하다.
현재 지원하지 않는 merge는 명시 FailedPrecondition이다. Status의 primary metadata를 scoped health로 쓰지 않는다.
공통 조회 세 가지의 로컬 통합은 whole-route production 수용이나 실제 primary 활성화가 아니다.

그 다음 모든 helper의 current release inventory/pair/capsule/tamper·actual original kubelet/effective route,
두 architecture/CNI/NP·node-global 현재 영향/backup/rollback을 수용한다. 기존 pilot을 보존한다.
NET_ADMIN/NET_RAW 미답변/적용0·과거 Pod30/42는 fresh inventory가 아니다·source458 old455 자동 인수0이다.
같은 설치 actual GPU/독립 source/raw/head-ACK/current → 같은 사용자 LWS 비영 기존 중앙
usage/release·원장/Credit/claim·멀티노드 → same P2 설치/사용자/복구 → P3 운영/RPO/RTO/RC·전체 회귀다.
첫 배포판 미완료·선택 기능/목표 축소/근거 없는 완료율·완성 날짜 확정 없음이다.
