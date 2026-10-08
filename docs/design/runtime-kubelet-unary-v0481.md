# v0.481 — 공통 상태·통계·metrics·config-ID 이미지 조회

기준 `c31aae24716e1b6b061c8c5c984fe5f5a90a87b6`/schema062.
[상태](status.md)/[남은 티켓](../handoff/sol-development/04-remaining-work.md)/
[검증](../evidence/runtime-kubelet-unary-v0481-2026-10-09.json).
기존 pilot/독립 설치457/image455/node471 보존·이번 소스 미배포다.

## 기존 원래 경로와 연결

v480의 same nonce 두 단계 IPC와 original primary unary buffer를 재사용한다.
common unary는 기존 목록3 + Status/ListContainerStats/ListPodSandboxStats/
ListMetricDescriptors/ListPodSandboxMetrics/ImageStatus의 **9개**다.
ContainerStats/PodSandboxStats의 exact original ID 요청은 기존 scoped query만 호출한다.
동결 descriptor/schema를 바꾸지 않고 message factory의 read 요청/응답 whitelist만 추가했다.
기존8개 query와 legacy15개 method 인덱스/GPCRI1·strict 생성 요청 decoder는 그대로다.
별도의 source/권한 provider/registry/journal/DB/회계기를 만들지 않는다.

**GPCRID04**로 old/new 전체 경로 혼합을 거절한다. 이전 owner가 Status를 primary-only로
분류하던 정책을 새 Go와 섞어 사용할 수 없다. legacy startup v1/v2와 명시 whole startup v3,
원래 FD/pidfd custody·sealed capless/NNP·primary retry guard는 유지한다.
새 정책도 current release pair/inventory/capsule 검증 뒤 같은 양쪽 버전으로 공급해야 한다.
부분 전체 경로를 실제 primary로 활성화한 것은 아니다.

## 상태: 건강과 실행 권한 분리

두 StatusResponse의 RuntimeReady/NetworkReady와 공통 조건은 AND다. 실제 false 조건의
reason/message를 보존하며, 한쪽 거절·누락·중복 조건·verbose/info는 성공 Ready로 바꾸지 않는다.
scoped의 default runtime handler를 ordinary default로 인수하지 않는다. 원래 명시 handler의
feature만 합치고 같은 이름의 모순은 거절한다. 구현 전체 supplemental_groups_policy는 양쪽이
확인한 경우만 true다. handler/condition 이름 중복과 합친 결과의 한계도 확인한다.

source/admission이 끝났어도 기존 중앙 Owned `state` 심사를 통과한 원래 daemon health 조회는 가능하다.
이는 새로운 생성/재실행 승인이 아니다. 원래 peer/transport/member가 불확실하거나 state 권한이
거절되면 unavailable/원래 refusal이다. Ready는 native daemon 건강 metadata이지 allocation/fence,
GPU 물리 반환·Unknown/예약/Credit/slot 해제·같은 사용자 LWS 정산 증거가 아니다.

## 통계·metrics: 원래 신원과 현재 read 권한

원래 SID/CID·Pod/container metadata·labels/annotations로 attributes를 확인한다.
Pod stats의 nested container도 원래 CID만 허용한다. Linux/Windows 동시 본문과 invalid sample
timestamp는 거절한다. 필터는 AND·scoped 요청은 full original ID/parent로 bound한다.
protected prefix의 ordinary/scoped ambiguity와 확인할 수 없는 parent-filter 결과를 인수하지 않는다.
locally unissued만 native IO 없이 빈 목록이다. consumed/lost original member는 빈 상태가 아니다.

중복 ID는 한쪽 내부에서 거절한다. 같은 원래 ID의 stats 샘플은 attributes가 같아야 하고,
공통 resource의 scoped 시각이 더 오래되거나 같은 시각의 값이 모순되면 거절한다.
정상적인 서로 다른 샘플 시각은 identity 충돌로 오인하지 않고 원래 scoped 최신 샘플을 선택한다.
nested container에도 같은 검사를 적용한다. 값을 합산해 별도 GPU usage/원장/예산을 만들지 않는다.

ListPodSandboxMetrics에는 native 필터가 없다. bounded 원문을 받은 뒤 원래 SID와 그 CID만
검증·노출하고 foreign store 항목은 제외한다. original Pod 아래 foreign CID는 거절한다.
live metric timestamp=0은 frozen CRI의 정상 의미이며 cached timestamp와 구분한다.
cached 동시 시각의 모순/더 오래된 scoped 캐시·metric type 충돌은 거절한다.
current live scoped 샘플은 두 조회 사이 값 변화가 가능하며 이를 충돌/결제/물리 권위로 오인하지 않는다.

같은 original scoped 소켓에서 현재 ListMetricDescriptors도 읽어 name와 label 개수를 확인한다.
새 registry/cache를 만들지 않는다. 두 read는 하나의 기존 timeout 예산을 공유하고 IO 전후
같은 current/Owned 심사를 수행한다. descriptor 실패/철회 시 metric 조회를 우회하지 않는다.
global descriptor 같은 이름의 다른 정의는 공통 조회에서 거절한다.
ordinary primary의 foreign metrics는 원래 backend 정보이며 scoped 소유권으로 인수하지 않는다.

## 이미지: ref와 config ID의 같은 원래 대응

protected ImageStatus/ListImages는 shared-image를 고려하여 공통 read로 분류한다.
PullImage/RemoveImage는 보호된 기존 scoped effect 분류를 유지하며 unsupported 효과를 primary로 내리지 않는다.
원래 검증 archive의 pause/application config SHA를 해당 원래 reference 순서와 대응시킨다.
config 전체/algorithm 없는 형태/유일 prefix를 approved reference request로 좁혀 **IO 전에** 전달한다.
중복 prefix가 다른 config를 가리키거나 spec/annotations를 섞으면 거절한다.
원래 full primary raw는 유지하고 scoped response의 config ID·repo digest를 다시 검증한다.
양쪽 같은 이미지의 모순·native config 거짓말은 primary-only 결과로 바꾸지 않는다.
기존 scoped reference-only legacy query는 유지한다. alias 조회에만 기존 immutable image/member
snapshot을 사용하며 caller/response의 self-reported ID로 원래 이미지 승인을 재기준화하지 않는다.
허용 reference가 아닌 입력은 유효한 config-ID/prefix와 plain spec인지 snapshot 전에 검사한다.
foreign 이름/spec의 caller 오류를 snapshot 불확실성 `UNAVAILABLE`로 바꾸지 않는다.

## 시험·보존 기록

최종 고정 소스의 수집/실행/통과·Go race/양 arch offline compile·정적 검사·원문 hash는
연결된 검증 JSON에 기록한다. 전체 수집과 실행을 구분하며 이전 소스의 결과를 더하지 않는다.
관련25파일 **853 수집/실행/통과**(신규94=정책65/연결29·638.79초·fail/error/skip0)다.
Go race 최상위32(helper1)/하위86·신규1/9·2패키지는 Python 수에 미가산이다.
amd64/arm64 offline build는 통과했고 실제 node 실행은 아니다.
전체514파일 **13,942 수집만/전수 실행0**·installed node pytest/DB 시험0이다.
Ruff/format15/mypy9/gofmt2/vet2/descriptor 검사는 통과했고 시험 source pin과 최종 source가 일치한다.
실제 로컬 sealed Go/Python/Unix/pidfd 및 원래 scoped gRPC 소켓을 통과한다.
central/member snapshot/native 실행 효과는 명시 TEST이고 actual kubelet/containerd/GPU 수용은 아니다.

초기 집중 **294pass/15fail**은 제품의 stats filter에 없는 state 검사와 TEST Owned permission
초깃값 누락이었다. 보정 집중 **320pass/174.03초**는 최종 timeout/정책 surface 고정 전 결과라 미가산이다.
첫 관련 **851pass/2fail/642.02초**는 foreign 이미지 이름의 snapshot 선행으로 caller refusal을
unavailable로 바꾸던 문제였고, snapshot 전 이름/spec 검사로 보정했다. 이 결과도 최종 수에 더하지 않는다.
stat 시각 차이를 identity 충돌로 취급하지 않는 정책·live/cached metrics·이미지 alias/공통 충돌,
원래 current/Owned source 철회·실제 query IO·same owner worker 재시작·fallback0을 시험한다.
Ruff/mypy 진단과 native method surface/old protocol 거절도 최종 소스에 대해 재검사한다.

cluster/host/제품·보존35DB/GPU/source/자격/외부 network 접촉·변경0·DB 시험0·fresh /tmp PG parent empty다.
SQL/lock63·원본11/frozen45·old native66·원래 primary/custody/retry·중앙 회계·역사 signed raw·직전 private36 보존이다.
NET 추가 미답변/적용0·source458 old455 binding 자동 인수0·동일 승인 재질문 없음이다.

## 다음 필수 개발·시험

P1-O3 장기 GetContainerEvents의 두 원래 feed와 scoped current/신원 검증을 연결한다.
이벤트 순서/취소/EOF/양쪽 종료·철회/재시작·unary Stop과 경쟁 시 장기 IPC/execution lock 점유0·fallback0이다.
현재 GetContainerEvents merge는 명시 거절이며 event 전체 통합/whole-route production 수용은 잔여다.
이벤트를 상태 권위·GPU 물리 반환·fence·정산으로 해석하지 않는다.

이후 모든 helper current release inventory/pair/capsule/tamper·actual original kubelet/effective route,
두 architecture/CNI/NP·fresh node-global 영향/backup/rollback을 기존 pilot 보존과 대조한다.
같은 설치 actual GPU/독립 source/raw/head-ACK/current → 같은 사용자 LWS 비영 기존 중앙
usage/release·원장/Credit/claim·멀티노드 → same P2 설치/사용자/복구 → P3 운영/RPO/RTO/RC·전체 회귀다.
첫 배포판 미완료·선택 기능/목표 축소/근거 없는 완료율·완성 날짜 확정 없음이다.
