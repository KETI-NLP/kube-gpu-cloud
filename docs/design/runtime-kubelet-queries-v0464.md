# v0.464 — 원래 실행·daemon에 한정된 CRI 조회

기준 `1683a611799f80daf30f60758264108347e380f8`/schema062.
[검증](../evidence/runtime-kubelet-queries-v0464-2026-10-08.json), [현재 상태](status.md),
[남은 티켓](../handoff/sol-development/04-remaining-work.md).
기존 pilot 보존·독립 신규 설치457 내부 P1→P2→P3 기준을 유지한다. actual image/node455 미재배포다.

## 계약과 기존 경로 재사용

v463의 사전 고정 kubelet pidfd/listener·상속 Go→원래 Python creator 진입점에 다음8개를 연결했다.
RuntimeService의 Version/Status/PodSandboxStatus/ListPodSandbox/ContainerStatus/ListContainers와
ImageService의 ImageStatus/ListImages다. 기존 세 생성 method/opcode는 그대로다.

`runtime_cri_queries.py`는 고정 CRI descriptor를 사용한 순수 wire 검사/조회 계획이다.
QueryScope/QueryPlan은 원래 사전 선언과 이미 발행된 ID를 한 호출에서 읽는 불변 값이며
새 실행/권한/journal/상태 저장소가 아니다. `runtime_kubelet_queries.py`는 기존
OriginalGPUHostExecution의 같은 단계 lock/current·source/native/권한 검사와
원래 private daemon의 pinned Unix gRPC socket을 사용한다. 새 daemon/observer/allocator/
회계기/SQL/source/key는 없다. 중앙 usage/release·원장·Credit/CAS/멱등/감사는 불변이다.

native IO 전·각 응답 후·최종 반환 전 current·원래 parent/socket pin을 검사한다.
foreign CID/image/label selector·verbose native debug·unknown field는 거절한다.
목록 요청은 daemon으로 보내기 전에 원래 sandbox/container ID로 한정한다.
ImageStatus는 승인된 원래 pause/engine ImageSpec만, 빈 ListImages는 그 두 이미지를
각각 조회하고 검증된 같은 ID/body만 중복 제거한다. daemon-wide 목록/discovery는 없다.
일반 응답32KiB·native send/receive32KiB·명시 timeout·gRPC retry/proxy off다.
외부 transport의 원래 절대70초 관측 한계는 연장하지 않는다.

응답의 정확한 ID/metadata/이미지/labels/annotations·상태 enum·요청 filter·bounded 목록을 검사한다.
Status의 RuntimeReady/NetworkReady는 daemon이 실제 반환한 값만 전달한다. true를 만들지 않는다.
native protobuf의 유효한 field/map 순서는 허용하고 검증된 parsed message를 canonical bytes로
반환한다. unknown/debug map과 protobuf last-value 의미에서 무시된 중복 wire field는 전달하지 않는다.
image/CRI state/빈 응답/Ready는 GPU allocation/fence/물리 반환·정산 증거가 아니다.

원래 실행에서 아직 발행하지 않은 ID의 목록만 IO 없이 빈 metadata로 반환한다.
원래 Run 응답 유실로 failed/Unknown인 실행은 current에서 거절하며 이를 미발행 빈 목록으로
바꾸지 않는다. native 조회 결과는 캐시하지 않는다. 조회 응답 유실은 실행 failed latch를
새로 만들거나 자동 조회/실행 재전송하지 않는다. 다음 명시 조회도 fresh current부터 검사한다.
metadata worker restart 뒤에도 native 상태는 다시 읽는다. close는 같은 lock 완료를 기다리며
borrowed handles/native/source/예약/Credit/slot을 해제하지 않는다.

이번 조회는 **active original** 경로다. 철회/failed/Unknown owner에 필요한 상태·Stop/Remove는
기존 Owned 권한/journal/서명 복구 경로에 연결해야 한다. 새 생성 권한/current gate로 정리를
차단하거나 이번 active 조회로 그 복구가 완료됐다고 주장하지 않는다. 현재11-method 부분
server를 kubelet primary endpoint로 배포하지 않는다.

## 실패·경쟁·재시작 시험과 실제 증거 수준

신규54·관련8파일 **342 수집/실행/통과**·fail/error/skip0·경고2다.
실제 개발 호스트의 inherited Go/kernel peer/Unix/HTTP2→원래 Python frame→실제 pinned
Unix gRPC TEST daemon을 통과했다. kubelet/daemon 응답·생성/source/native/current는 명시 TEST다.
actual cluster kubelet/native Ready/GPU/LWS 정산 수용으로 바꾸지 않는다.

모든8조회·원래 ID/image 한정·미발행/Unknown 구분·Ready false→true fresh 조회/worker restart·
unknown/foreign/verbose·조회 중 source 철회/socket 교체·응답 유실/명시 재조회·32 동시 조회/
단계 lock·close 대기·filter/잘못된 응답·native field 순서/무시된 중복 wire 제거를 시험했다.
초기 prepare 오류와 socket pin 진단은 각각1 setup error다. fixture socket을 기존 계약
`prefix/state/containerd.sock`에 맞춰 보정했으며 제품 gate를 완화하지 않았다.
중간50 pass·review 이전342 pass는 최종 결과에 합산하지 않는다. canonical 응답 검토 뒤
별도 `release-tests.xml/log`에서 안정화된 코드의342 pass를 다시 확인했다.

Go race 두 package 최상위14(helper-only1)/subcase13은 별도 통과다. 실제 새 opcode 전달은
Python의 real Go pipeline 시험에서 확인했다. 전체487파일 **13,123 수집만/실행0**·installed0이다.
Ruff/format6·mypy4·gofmt1·고정 descriptor check 통과다. private `/tmp/gp464.LeKtPm7o` 부모0700/
로그·JUnit·audit0600, 이미지 fixture는 기존 정확한0755 tree 계약을 유지해 시험 umask022다.
SQL001..062/uv.lock63·원본11·frozen45·history·직전 private44 보존, 기존 native64 중
63 불변/Go method 분기1 수정·고정 api.proto/api.pb/Go manifests 불변이다.
이번 actual cluster/host 설치/DB/GPU/source/key/자격 접촉·변경0·PG 필요 없음·보존35DB0이다.

## 바로 다음 필수 티켓

1. **P1-O3:** same-owner Owned 상태/StopContainer/RemoveContainer/StopPodSandbox/RemovePodSandbox·
   철회/Unknown·whole-owner signed 복구·오류 응답을 기존 journal/권한으로 연결하고
   유실/멱등/경쟁/재시작을 시험한다. 완료한 생성/active 조회를 재구현하지 않는다.
2. 사전 선언 Pod/member의 실제 kubelet wire·상속 런처/caps/NNP를 연결한다. 실제 시험 전
   현재 scope TTL/신원/권한·primary endpoint/effective 설정·두 architecture artifact·CNI/NP를
   좁은 RO로 대조한다. 전역 kubelet/RKE2/containerd 전환은 기존 Pod 영향/롤백을 별도로 한정한다.
   NET_ADMIN/NET_RAW 추가 질문 미답변·적용0·동일 기존 승인 재질문 없음이다.
3. 같은 새 설치의 실제 policy/image/argv/placement/route/network→FIRST/native/독립 source→
   GPU 원문/head-ACK/current·철회/반환→같은 LWS 비영 기존 중앙 정산/claim·멀티노드→
   P2 완전 offline/API/CLI/worker 사용자·실패/재시작→P3 복구/RPO/RTO/운영/RC·전체 회귀다.

old Unknown/source437/S1/PVC 보존·소급 증명/timeout/SQL 회수·선택 기능·목표 축소 없음이다.
첫 배포판은 미완료며 실제 필수 수용 통과 전 완료 날짜를 확정하지 않는다.
