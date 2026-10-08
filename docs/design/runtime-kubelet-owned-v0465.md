# v0.465 — 같은 원래 실행의 Owned CRI 종료·정리·상태

기준 `5672d5118692b258ea18408b3916b7d1cbec9e5d`/schema062.
[검증](../evidence/runtime-kubelet-owned-v0465-2026-10-08.json), [현재 상태](status.md),
[남은 티켓](../handoff/sol-development/04-remaining-work.md).
기존 pilot 보존·독립 신규 설치457 내부 P1→P2→P3 기준을 유지한다. actual image/node455 미재배포다.

## 원래 native·중앙 Owned 경로 재사용

기존 inherited kubelet pidfd/Go HTTP2/원래 creator 진입점에 StopContainer/RemoveContainer/
StopPodSandbox/RemovePodSandbox4개를 추가했다. opcode1..11은 보존하고12..15만 추가했다.
sandbox/container status/list4개는 failed/retiring 또는 생성 current가 거절될 때 같은 원래
Owned 경로로 심사한다. fallback도 정확한 transport/current·서명 node·중앙 Owned 권한을
검사하며 default-positive/새 원문·권한/임의 CID·snapshot cache를 허용하지 않는다.
Version/Status/image 조회와 생성은 이 정리 경로로 우회하지 않는다.

`runtime_kubelet_owned.py`는 같은 실행 resource·service·enrollment plan·member/control/first의
retained GPUNode/RestoredRuntime handler를 사용한다. 실제 최초 native 생성이 공급한
서명 custody·원래 journal binding·같은 central remote·Pod/scope/workload binding/
group/generation/rank를 대조한다. 이미 확인된 RPC CID가 있으면 같은 node여야 한다.
응답이 유실돼도 retained signed node가 있으면 그 원래 신원만 사용한다. 소비된 enrollment에서
node가 없으면 미발행 빈 목록으로 바꾸지 않고 기존 signed whole-owner 복구 조건으로 남긴다.
metadata enrollment/source/새 admission 검사를 cleanup 선행조건으로 다시 요구하지 않는다.

각 호출은 같은 execution stage lock에서 이루어진다. 원래 parent/Unix socket·실행 resource/
retained nodes·original creator/daemon handles를 IO 전·후·최종 반환 전에 재검사한다.
container 정리는 원래 engine, sandbox 정리는 기록된 원래 sandbox/engine 모두를 중앙 심사한다.
원래 CentralRuntimePermissions의 Owned state/terminate/kill/delete 검사를 재사용한다.
StopContainer timeout은0..60초 범위·grace가 있으면 terminate/kill, Remove는 kill/delete다.
권한/ownership 철회·foreign/unknown wire·잘못된 CID·local 변조는 실행 전 거절한다.

바깥 permission lease는 각 심사가 끝나면 **daemon IO 전에 해제**한다. 실제 BinaryName 작업자가
같은 original native journal lease를 취득해야 하므로 outer lease를 IO 동안 잡지 않는다.
native effect와 현재 native 권한·멱등·불변 intent/result는 기존 handler/journal이 담당한다.
새 lease 권위·동작 이력·allocator/observer/source/key/회계/SQL은 만들지 않는다.
중앙 usage/release·원장·Credit/CAS/감사는 변경하지 않는다.

정리 RPC 발행 전에 같은 실행의 process-local retiring latch를 세운다. 새 생성/시작/current·
metadata worker 재기동과 생성 확정 응답 재조회는 차단하고 Owned 상태/정리는 계속 심사한다.
`status()`도 retiring을 노출한다. 이 latch는 물리·durable 상태 권위가 아니며 native history는
원래 journal에만 남긴다. 응답 유실/거절 뒤 retiring을 지우거나 new owner로 생성하지 않는다.
정리 ACK는 unknown/debug 없는 빈 CRI response만 허용·cache/자동 RPC retry0이다.
명시 Stop/Remove 반복도 원래 중앙 Owned 심사와 daemon/native journal 경로를 다시 거친다.
빈 응답·목록/Pod 부재·삭제/종료는 GPU physical return/fence·Credit/slot 해제·정산 증거가 아니다.

## 시험·증거 경계

실제 개발 호스트 inherited Go/Unix/HTTP2/pidfd/pinned gRPC socket을 사용했다.
kubelet/daemon 응답·signed-node/native/central permission ports는 명시 TEST다.
typed retained graph 검사도 TEST binding으로 계약 실패만 검증하며 actual 서명/native 권한 양성이 아니다.
신규64/관련9파일406 수집/실행/통과·추가 중앙/CRI 복구/Owned3파일72 수집/실행/통과·각 fail/error/skip0·경고2다.
Go race 두 package14최상위(helper-only1)/13subcase 별도 통과·전체488파일13,187 수집만/실행0·installed0이다.
Ruff/format7/mypy4/gofmt1·고정 descriptor·설계/OpenAPI/diff 검증을 연결된 증거에 기록한다.
실제 cluster/host 설치/제품DB/GPU/source/key/자격 접촉·변경0·보존35DB0이다.
새 연결 시험은 PG가 필요 없고 추가 중앙 permission/CRI 복구/Owned 회귀3파일은
새 `/tmp/gp465.vUqsGydb/postgres-fixtures` 안의 PG만 사용해 실제 로컬 API/UoW를 검증한다.
그 시험의 native/current/OS/GPU는 TEST이며 실제 클러스터·GPU 양성이 아니다.
새 temporary PG 종료/directory 제거·전용 parent empty를 확인했다. 이전 실행/Go/actual 증거를 최종 pytest와 합산하지 않는다.

최초 TEST creator inspect 누락1 fail·중간42 pass·확장402 pass/2 fail은 원문을 보존하고
최종에 합산하지 않는다. local 변조는 요청 수신 전에 transport에서 거절되므로 정상 gRPC
응답을 기대하지 않고 직접 pre-IO guard를 시험했다. 지원 Stop wire를 미지원으로 기대하던
기존 시험은 여전히 미지원인 ExecSync로 바꿨다. 제품 identity/permission gate는 완화하지 않았다.
원래 binding/generation 대조를 명시화하고 최종 코드를 별도 release fixture에서 시험했다.

SQL001..062/uv.lock63·원본11/frozen45·history·직전 private19·고정 CRI schema/descriptor를 보존한다.
기존 native64 중63/Go manifests는 불변·method 분기1만 수정이다.
private `/tmp/gp465.vUqsGydb` 부모0700/로그·JUnit·audit0600·기존 image0755 gate/시험 umask022 유지다.

## 다음 필수 구현·수용

1. **P1-O3:** whole-owner signed 복구를 기존 Owned graph/handler에 연결·오류 응답 구분·
   사전 Pod/member actual wire·상속 런처/caps/NNP·유실/경쟁/재시작을 구현·시험한다.
   이번 same-owner 정리로 whole-owner 복구를 완료했다고 표시하지 않는다. 현재15-method 부분
   server를 node primary endpoint로 설치하거나 단독 private routing을 LWS 수용으로 바꾸지 않는다.
2. 실제 작업 전 scope TTL/UID/boot/권한·effective primary endpoint·두 architecture artifact/
   CNI·NP를 좁은 RO로 대조한다. 전역 kubelet/RKE2/containerd 전환은 기존 Pod 영향/롤백을
   별도로 한정한다. NET_ADMIN/NET_RAW 추가 미답변·적용0·동일 승인 재질문 없음이다.
3. 같은 새 설치의 실제 policy/image/argv/placement/route/network→FIRST/native/독립 source→
   GPU raw/head-ACK/current·철회/반환→같은 LWS 비영 기존 중앙 정산/claim·멀티노드→
   P2 완전 offline/API/CLI/worker 사용자·실패/재시작→P3 복구/RPO/RTO/운영/RC·전체 회귀다.

old Unknown/source437/S1/PVC 보존·timeout/SQL/새 source 소급 증명·선택 기능·목표 축소 없음이다.
첫 배포판 미완료·필수 actual 수용 통과 전 완료 날짜 확정 근거 없음이다.
