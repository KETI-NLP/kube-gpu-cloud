# v0.369 — 기존 creator/source에 원래 CRI 호출 연결

2026-10-06 KST, 기준 `01f5a87`, DB schema062.
[검증](../evidence/runtime-original-sandbox-rpc-v0369-2026-10-06.json).

## 구현 범위와 권위 구분

원래 creator RPC lease와 source callback은 있었지만 제품 Python의 RunPodSandbox 호출기는
없었다. 새 `runtime_sandbox_rpc.OriginalSandboxRPC`는 기존 service/구체 creator lease에 그
단발 호출만 연결한다. 설치기·daemon spawn·범용 CRI 관리자·stop/remove·새 key/journal·회계기는
추가하지 않는다. trusted installer가 원래 v5 ingress를 설치하고 원래 전체 요청을 독립 승인해야
한다. 요청 hash만으로 승인하거나 incoming 사용자 요청을 설치 정책으로 채택하지 않는다.

설치 입력은 same service/held creator/daemon/member, original-cid-v1의 기존 SandboxOCIApproval,
고정 Pod name·원래 요청 bytes와 별도 승인 SHA, private socket/parent pin 및 명시 RPC timeout이다.
socket pin은 owner/group·mode600/660·device/inode와 parent custody의 metadata 검사다.
**같은 gRPC wire의 SO_PEERPIDFD attestation이 아니다.** 별도 socket의 peer를 이 채널의 peer로
올리지 않는다. private installer 경로와 기존 독립 Go source의 kernel/receipt 검사는 계속 필요하다.

기존 grpcio/protobuf 의존성만 쓴다. pinned containerd v2.2.3의 cri-api v0.34.1 원문 api.proto와
Apache-2.0 license를 보존하고 locked compiler로 descriptor를 재현한다. 새 `runtime_cri_wire`는
private descriptor pool에서 CPU RunPodSandbox request/response만 사용한다. uv.lock 변경0이다.
32KiB·canonical/closed wire·unknown/duplicate 필드 거절·정확한 Pod name/UID/namespace/attempt0·
RuntimeClass handler·Linux/비privileged/허용 namespace mode를 검사한다. 전체 original 요청의
정책 승인은 여전히 설치기 책임이며 wire 검사가 native 권한을 대신하지 않는다.

## 같은 원래 실행의 단발 수명

호출기 lock은 한 시도만 허용한다. pristine/현재 service·lease·request·socket 검사 뒤 기존
`lease.rpc` 안에서 중앙/같은 Pod-LWS `before_store`를 재사용한다. source callback의 metadata
lock을 RPC IO 내내 잡지 않으므로 다른 thread의 원래 OCI/enrollment/source 진행을 막지 않는다.
IO 전에 attempted를 고정하고 retry/proxy를 끈 단 하나의 RunPodSandbox method만 호출한다.

응답은 CID metadata뿐이다. 같은 plan의 original_request와 독립 source/member CID·receipt·
preparation을 대조하고 기존 member.current/중앙 검사를 통과해야 기존 SandboxSourceTarget을
돌려준다. SandboxExecutionTarget/Ready/native first/allocation/fence grant를 새로 만들지 않는다.
실제 signed/native/OS/current grant·중앙 usage/release·Credit 경로는 기존 경로 그대로다.

응답 유실·wire 오류·foreign CID·source 없음·철회·중단은 기존 RPC coordinator를 소모하고 재실행을
거절한다. 대기 중인 중복 호출은 RPC frame 전에 거절하여 정상 첫 호출의 owner를 오염시키지 않는다.
metadata close는 RPC 종료를 기다리거나 borrowed FD/native 작업을 닫지 않는다. timeout/connection
종료·Pod/API 부재를 반환으로 올리거나 CNI/native/Unknown/Credit/slot을 강제 정리하지 않는다.
worker restart는 동일 service/plan/시도를 유지한다. 전체 manager 유실은 기존 signed Owned 복구이며
새 호출기·socket pin·creator recapture로 과거 기원을 채택하지 않는다.

## 실제 실행한 검증과 실패 이력

최종 source8 고정, 비중복15파일 **484 수집/484 실행/484 통과**, 실패/오류/skip0이다.
rpc/wire55(신규26+29)/graph145/source89/member51/current52/release92다. 새 시험은 real Unix gRPC와
real held kernel creator/daemon 및 Go Begin을 사용하지만 **gRPC server는 TEST Python thread이며
held Go daemon이 아니다.** pre-store OCI 호출·Go store·Root/중앙/Pod/native는 명시 TEST다.
응답 metadata·source kernel 결합의 로컬 시험이지 실제 RunPodSandbox/native/OS/CPU/GPU 수용이 아니다.

최초51 중47통과/4실패와 단일 진단1실패씩2회·보정3통과 원문을 보존했다. TEST의 5초 gRPC 응답
관찰 제한이 결합 중 만료되어 owner가 소모되는 위치를 확인하고 TEST 대기만30초로 보정했다.
publication 전 control이 None인 TEST assertion도 고쳤다. 제품 소스/권한/deadline은 변경하지 않았다.
최종 소스의 첫 병렬484 실행은482통과/2 Go Begin 거절이었다. 모든 원래 terminal 뒤 동일 source8/
새 독립 fixture의 rpc55 단독 재검증은55통과다. 기존 native metadata 교환5초 제한도 그대로다.
이 병렬 거절을 해결된 실제 부하 수용으로 기록하지 않는다. 병렬 압력에서의 metadata 결합 지연과
예산 적합성은 actual full CPU/부하 검증에서 계측·확인해야 한다. 초기/재시험 통과를 합산하지 않는다.

전체392파일 **9,698 수집만**·전체 RC 실행/통과0이다. static5/mypy2(import skip), 원래 upstream
bytes/descriptor 재생성, fresh offline7wheel/31dependency/27console/590payload 및 새 두 module의
wheel-only import를 확인했다. SQL62+lock63/원본11/동결45/native61/manifests/역사 원문 보존이다.
같은 fixture host의 own pytest/새 /tmp PostgreSQL/native 잔여0·unrelated pytest1 변경0이다.
staged 기본 diff-check의7 trailing whitespace는 byte-identical upstream api.proto 원문에 있다.
SHA/reproduction 검사로 그 원문을 보존하고 해당 한 파일만 제외한 authored staged diff-check는
오류0이다. 전역 whitespace 규칙 변경·upstream 정리/해시 변경은 하지 않았다.

## 실제 pilot와 다음 필수 티켓

이번 actual cluster 접촉·Pod/host 설치·권한/mount/DB/Unknown 변경0이다. actual image350/nodepayload
9b8e9c8·기존 v365 pair/원문은 이번 로컬 설치물로 교체하지 않았다.
[v368 actual access/복원](runtime-native-access-live-v0368.md)과 v365 ingress/native suite/pair는
이전 증거이며 재실행한 full CPU/GPU 결과가 아니다. 같은 승인 범위의 반복 승인 요청은 하지 않는다.

다음 필수 **P1-O3**: 독립 original source/Owned 복구·현재 중앙 권한·같은 적격 LWS에 실제 v5
ingress/이 caller/lease/canonical CNI/native/OS/signed first를 연결한다. full CPU/absolute deadline/
단절/전체 manager 복원/철회/경쟁/부하 및 metadata IO 예산을 실제 검증한 뒤 GPU allocation/fence·
같은 LWS 비영 중앙 정산/멀티노드/진척·ETA/중지/drain → 동일 offline P2 공식 API/CLI/worker 여정
→ 실제 P3 복구/RPO/RTO·고정 전체 RC다. 과거 source 공백의 소급 증명·취소/기한 경과 group의
새 admission·SQL/timeout/새 tenant·project 우회·선택 기능 추가 없음이다. 첫 팀 배포판 미완료다.
