# v0.475 — 중앙 승인 member·현재 Pod와 최초 전체 CRI 요청 연결

기준 `325f30dfd528d759ff3d46585d81890df761a81d`/schema062.
[상태](status.md), [남은 티켓](../handoff/sol-development/04-remaining-work.md),
[검증](../evidence/runtime-member-requests-v0475-2026-10-09.json).
기존 pilot 보존·독립 설치457·제품 image455·node capsule471을 유지한다.
이번 소스는 node에 재배포하지 않았다. 첫 배포판/P1 실제 GPU 정산 수용은 아직 미완료다.

## 기존 경로에 연결한 범위

기존 pre-CID `prepare_member` API가 이미 현재 사용자·operator 권한, binding/group/generation/rank,
quota/Credit 및 승인된 중앙 LWS template을 검토한다. 새 API·dummy CID·program 표현을 만들지 않는다.
기존 `OriginalMemberGraph`/`OriginalSandboxMemberPreparation.before_store`에서 같은 TLS/owner/Pod/LWS
그래프를 검증한 뒤 마지막으로 검증한 Pod 읽기의 detached canonical snapshot을 반환한다.
앞선 읽기의 일반 labels/annotations를 반환하지 않는다. CID/receipt/attempt/회계 상태를 바꾸지 않는다.

공식 `OriginalGPUHostExecution`은 원래 operator-approved **전체** sandbox/container template과
기존 runtime_environment를 `OriginalSandboxRPC`에 반드시 전달한다. CPU-only 기존 caller의 계약은 유지한다.
same creator lease와 원래 RPC frame 안에서 다음을 수행한다.

1. 기존 current·중앙 준비·실제 사전 Pod 그래프 확인.
2. 승인 template/실제 Pod/원래 전체 CRI packet의 의미 비교, exact bound Secret 읽기.
3. 같은 준비를 다시 수행하고 요청 관련 **전체** labels/annotations/spec/owner/UID의 동일성 확인.
4. fresh 원래 current 확인 뒤에만 기존 최초 Run RPC 진행.

원래 one-attempt/lease loss/Unknown 경계, native/program/current 검사, 서명 원문·최초 수신 raw·replay tuple은 유지한다.
새 packet compiler/first-request allocator/source/provider/key/journal/SQL/회계기·자동 재시도는 없다.
현 source458의 old455 binding을 새 설치물에 자동 인수하지 않는다.

## 비교 내용과 남겨 둔 원래 권위

`runtime_member_requests`는 deny-only 검사다. 중앙 승인 image/명령/인수/workingDir/env,
UID/GID·capabilities/read-only/NNP, CPU/memory, 선언 mount의 목적지·read-only 플래그를 비교한다.
actual request/limit resource key set도 중앙 template과 정확히 같아야 하며 admission이 추가한 미승인 자원은 거절한다.
CRI sandbox labels는 Pod labels와 Pod identity를 함께 갖고, container labels는 Pod identity와 container name이다.
두 map을 같다고 가정하지 않는다. 근거는 pinned
[Kubernetes v1.34.1 labels.go](https://raw.githubusercontent.com/kubernetes/kubernetes/v1.34.1/pkg/kubelet/kuberuntime/labels.go)다.
이 소스 참조는 실제 노드의 kubelet 버전/실행 증거가 아니다.
후속 actual RO에서 두 kubelet은 `v1.35.5+rke2r2`로 확인했다. 참조 코드/동결 descriptor의
버전을 actual과 같다고 바꾸어 쓰지 않는다. v1.35.5 raw upstream 조회는 cache miss였으며
이번 증거에 해당 버전의 소스/실제 packet 호환 수용을 추가하지 않았다.

CRI runtime-only host path/content, DNS/CNI, device/image/final OCI, opaque container annotations는
여전히 원래 전체 operator 승인 및 native/current/program 검사의 대상이다. Pod metadata로 이 권위를 생성하지 않는다.
선언 mount 외에는 기존 kubelet runtime mount 목적지(/etc/hosts, /etc/hostname, /etc/resolv.conf,
terminationMessagePath)만 허용하고, 이것도 실제 host 파일/volume의 안전성 수용은 아니다.
고정 지원 CPU period100000/동일 request-limit 자원/2-member LWS 이외의 설정은 새로 추정하지 않고 거절한다.

Secret은 기존 OCI provision의 reader를 재사용한다. binding의 exact namespace/name/UID/resourceVersion,
Opaque/type/key/base64/UTF-8/8KiB/noNUL만 허용한다. request-selected 미등록 Secret/envFrom/fieldRef는 거절한다.
값은 비교용 메모리에만 존재하며 출력/새 journal에 남기지 않는다. 기존 compiler의 `$$` literal escaping만 되돌린다.
변수/셸/재귀 확장으로 프로그램을 바꾸지 않는다. LWS runtime env는 actual Pod와 동일한 원래 rank/size이어야 한다.
중앙 사용자 권한 철회와 실패 시 예약/Credit/slot의 기존 상태는 그대로 보존한다.

## 실제 Kubernetes quantity 표기 호환 보정

2026-10-08 **19:27:53.731650 UTC**(KST 10월9일) 현재 original subject/cluster와 두 node UID/boot/helper를
전후 확인했다. 승인된 system namespace의 create 권한 확인 후 CPU-only Pod **server-dry-run 1회**를 실행했다.
입력 cpu `1000m`는 server 응답에서 `1`이 되었다. memory `134217728`은 그대로였다.
실제 resource 생성/Pod exec/host/DB/GPU/source/credential 변경은 모두0이다. dry-run UID/응답은 실행 권위가 아니다.

추가 **19:58:17.884304 UTC** actual RO에서 original subject/두 node UID·boot/helper를 전후 확인했다.
두 configz primary endpoint는 `unix:///run/k3s/containerd/containerd.sock`, cgroup driver는 systemd다.
scoped RuntimeClass는 없고 독립 설치 namespace UID는 원래 값이다. API/worker3/OIDC/PostgreSQL의 **6 Pod Ready**다.
DB Pod의 API metadata를 읽었을 뿐 DB 연결/질의/변경은0이다. 이것은 actual 사용자 GPU 수용이 아니다.
node-global primary 변경은 조회 당시 nonterminal assigned Pod **workstation1 30개/spark-6bd6 42개**에
잠재 영향을 준다. 전자는 기존 pilot6/신규 설치6을, 후자는 Longhorn19를 포함한다.
namespace 분리를 kubelet/DB storage 수준의 격리로 혼동하지 않는다. 서비스/manifest 백업과 rollback 준비는
아직 수행하지 않았고, node-global primary 전환은 기존 승인 범위로 추정하여 실행하지 않았다.

기존 graph가 두 CPU 문자열을 다른 자원량으로 보는 결함을 quantity 필드에만 보정한다.
`containers[i].resources.{requests,limits}.*`와 `volumes[i].emptyDir.sizeLimit`에서 bounded exact Fraction을 비교한다.
SI/BinarySI/exponent의 고정 지원 범위만 허용하고 float·음수·overflow·비표준/무제한 표기는 거절한다.
labels/env/command/args 문자열에는 적용하지 않는다. memory bytes↔128Mi 등의 동등성은 **로컬 시험**이지
이번 실제 server 응답에서 관측한 결과가 아니다. 별도 회계/자원 할당기를 만들지 않는다.

## 시험·보존과 수용 수준

관련12파일 **550 수집/실행/통과**·신규81 포함·단일 최종 고정 source·fail/error/skip0·600.29초다.
전체502파일 **13,565 수집만/전수 실행0**·installed node pytest0이다. fresh /tmp PG를 종료/정리해 parent empty를 확인했다.
Ruff/format10·changed7 scoped mypy·동결 CRI descriptor·설계/OpenAPI/diff·보존 검사를 통과했다.
전체-project static/전수 회귀 성공으로 확대하지 않는다. 초기 related546pass와 review 단위69pass를 최종550에 가산하지 않는다.
신규 시험은 실제 중앙 compiler/pre-CID template, 새 /tmp PG·API·UoW, 실제 local Go/Unix/pidfd/RPC를 사용한다.
Kubernetes transport/creator-native 양성은 명시 TEST이며 실제 allocation/fence/물리 반환/정산 수용이 아니다.
변조된 canonical 승인 packet·Secret 교체/버전 변경·Pod 경쟁·현재 권한 철회·수량/문자열 구분을 검토한다.
초기 TEST 수량 조립 `1/4` 오류와 기존 membership fixture의 잘못된 호출은 private 원문 보존·최종 통과에 가산하지 않는다.
제품 parser를 분수 표기까지 완화하거나 실제 중앙 fixture를 fake 권위로 바꾸지 않았다.
추가 검토 시험3개에서 마지막 Pod 읽기의 일반 metadata 변경2종/추가 resource key가 거절되지 않음을 재현했다.
last verified snapshot 반환과 exact approved resource key set을 보정했다. 수정 전 실패3개는 최종 통과에 가산하지 않는다.

SQL001..062/uv.lock·원본11/동결45/native64·기존 중앙 reader·다른 제품/scripts/기존 시험·역사 signed raw·직전 private31을 보존한다.
보존35DB/제품DB는 연결하지 않고 PG는 새 /tmp fixture만 시작·종료한다. 기존 pilot/Unknown/source437/458/S1/PVC는 건드리지 않는다.

## 바로 다음 필수 개발·시험

P1-O3: 새 소스와 동일한 current release pair/capsule, 실제 명시 kubelet incarnation/상속 FD,
effective scoped handler/route·두 architecture 실제 node·CNI/NetworkPolicy를 연결한다.
부분15-method frontend를 node primary로 대체하지 않는다. node-global 변경은 기존 pilot에 대한 정확한 영향·롤백을 먼저 한정한다.
NET_ADMIN/NET_RAW 추가 미답변/적용0·기존 동일 승인 재질문 없음이다.
이번 비교기는 실제 kubelet packet을 production에서 조립/수집하거나 route를 설치한 것으로 수용하지 않는다.

같은 독립 설치의 actual GPU/source/raw/head-ACK/current·철회/반환→같은 사용자 LWS의 **비영 기존 중앙**
usage/release·원장/Credit/claim·멀티노드→same P2 offline/API·CLI·worker 사용자/실패/재시작 여정→
P3 운영/복구/RPO/RTO/RC·전체 회귀가 남았다. 선택 기능으로 종료 조건을 늘리거나 완료 날짜를 확정하지 않는다.
