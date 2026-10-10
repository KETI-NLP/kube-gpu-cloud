# v0.516 — 미래 full Run 없이 인증된 최초 요청을 현재 member에 결속

기준 `8f925e4739dcdd5943c48f0da4c515d179592bbb` / v0.515 / schema062다.
[현재 상태](status.md)/[검증 기록](../evidence/runtime-deferred-run-v0516-2026-10-11.json)을 따른다.
P1-O3 최초 효과 순서의 로컬 구현·시험이며 실제 pilot 설치·GPU·반환·정산 수용은 아니다.

## 제거한 선요구와 남은 조건

기존 whole 선언은 kubelet이 보내기 전의 full Run protobuf를 요구했다.
새 opt-in 경로는 그 요청을 미리 만들거나 incoming 설정을 승인 정책으로 채택하지 않는다.
실제 인증된 첫 요청이 도착하면 같은 원래 member·현재 Pod·중앙 프로그램을 검사하고
그 canonical 요청을 원래 frame에 고정한다. 최초 수신 bytes는 기존 S1 내구 저널에 보존한다.

**actual group/attempt/Pod UID를 whole 준비 전에 선언하는 조건은 아직 남아 있다.**
이번은 실제 UID 없는 dormant whole 기동이나 첫 실제 GPU 실행까지 해결한 것이 아니다.
실제 런타임의 log/DNS/hostname/security 등 opaque를 incoming과 독립적으로 승인해야 한다.
전체 endpoint 프로세스 재시작 후 Owned 조회/중지 연결도 미완료다.
실제 image512는 v513 마지막 수용 기록이며 이번 개발 소스를 설치하거나 현재 상태를 재조회하지 않았다.

## 폐쇄형 opt-in과 독립 opaque

기존 execution v1/v2/v3 RPC 선언에
`sandbox_mode=current-member-and-approved-sandbox-opaque-v1`, `sandbox_opaque_base64`를 추가한다.
이 모드는 기존 deferred Create와 `request_custody=original-host-cri-journal-v1`을 모두 요구한다.
legacy full Run base64/SHA와 혼합하거나 custody 없이 사용하면 IO 전에 거절한다.
기존 path/parent pin/pod name/timeout 및 member·source·permission 계약은 유지한다.
미지정 legacy 선언·full-wire 비교 경로도 그대로다.

[`sandbox_opaque`](../../packages/evidence/src/gpu_platform_evidence/runtime_cri_wire.py)는
기존 검증에서 exact member와 대조하는 metadata·runtime_handler만 제외한다.
labels·annotations·hostname·log_directory·DNS·port mappings·Linux resources/security·나머지 반복 순서와 presence는 보존한다.
현재 Pod의 full map 일치는 필요조건이지 런타임 설정의 독립 승인 권위가 아니다.
기존 graph의 non-platform metadata는 graph 권위가 아니므로, 두 map은 승인 opaque와도 정확히 같아야 한다.
identity만 제거해 비게 된 config envelope만 정규화한다. unknown/duplicate/noncanonical policy는 거절한다.
이 projection은 승인 생성기가 아니다. trusted 입력의 opaque와 실제 요청 residue가 정확히 같아야 한다.
opaque 일치·현재 Pod 일치는 native allocation/fence·GPU 물리 반환 권위를 만들지 않는다.

## Run 이전 조회 — 미래 protobuf 없이 현재 신원만

[`PendingSandboxIdentity`](../../packages/evidence/src/gpu_platform_evidence/runtime_cri_pending.py)는
원래 `before_store`가 검사한 현재 Pod의 name/UID/namespace·labels/annotations와 원래 handler만 갖는
불변 Python 읽기 전용 신원이다. protobuf·Run config·native 승인·CID·미래 요청이 아니며 serializer도 없다.
bounded/type/UUID/중복 map 검사를 유지하고 반환 map은 copy이므로 외부 변경이 원래 신원을 바꾸지 않는다.

[`QueryScope`](../../packages/evidence/src/gpu_platform_evidence/runtime_cri_queries.py)는
첫 Run 전 `sandbox_raw=create_raw=sandbox_id=container_id=None`이다.
신원은 deny-only domain 분류와 기존 Status/Version·검증된 archive 이미지 조회에만 사용한다.
unissued scoped list는 로컬 빈 결과다. 실제 native 부재/물리 반환 증거로 해석하지 않는다.
CID 없는 pending 신원으로 positive native sandbox/stats record를 검증할 수 없다.
외부 namespace/handler 변경으로 보호 domain을 primary fallback으로 넘기지 않는다.
실제 Run이 보관된 뒤에는 pending 신원 대신 그 실제 canonical 원문으로 기존 조회를 수행한다.

기존 deferred Create의 `ListImages` 병합에서도 미발행 Create.config를 접근하던 의존성을 제거했다.
원래 verified `application_image()` reference·config SHA와 aliases를 사용한다.
native query/current/socket pin·scope·응답 검증은 그대로이며 가짜 Create/Run을 만들지 않는다.

## 실제 첫 요청과 효과 순서

1. 기존 source/owner·현재 중앙/Pod·verified image·S1·CNI·creation lease를 준비한다.
   미래 Run/Create 대신 위 pending 신원만 원래 frame에 보관·identity pin한다.
2. 같은 typed `OriginalKubeletIngress`의 원래 kernel peer·pidfd/transport에서 실제 요청을 받는다.
   순수 parser·exact name/UID/namespace/attempt0/handler·privilege gate·독립 opaque를 먼저 검사한다.
   caller wire 오류는 native/Pod IO·저널 intent 없이 거절하며 frame을 오염시키지 않는다.
3. frame lock 아래 원래 transport를 재검사하고 같은 preparation의 `before_store`를 수행한다.
   기존 `validate_sandbox_request`로 현재 중앙 template/Pod 프로그램·metadata를 검증한다.
   다시 `before_store`를 읽어 전체 request-relevant metadata/spec snapshot 변화와 권한 철회를 거절한다.
4. 원래 transport/runtime/source/image 현재성을 다시 검사한 뒤 actual canonical Run을 frame에 보관·pin한다.
   기존 `OriginalSandboxRPC`에 그 요청과 SHA를 전달한다. 새 native/authority/RPC client는 없다.
5. v515 기존 concrete RPC의 lease/current 검사를 수행하고 최초 수신 wire intent를 S1에 원자 commit한다.
   commit 뒤 권한을 재검사하고 SDK retry0의 원래 RPC를 한 번 호출한다.
   응답은 기존 result custody·receipt·native/source 검사를 계속 요구한다.
6. 원래 Run CID/config 뒤 실제 Create/Start를 기존 v514/v515 경로로 검사·전달한다.

프레임 lock은 로컬 경쟁 직렬화이며 Kubernetes/DB 전체 원자 fence가 아니다.
실제 member의 현재 중앙 검사·CAS·멱등성·불변 이력·원자 usage/release/원장/Credit은 변경하지 않는다.
새 DB/SQL/native ABI·store·source key·회계기·provider/callback·권한 endpoint는 추가하지 않았다.

## 실패·경쟁·재시작 경계

current Pod/프로그램/권한 실패는 기존 failed latch이며 materialization/native intent 전에 거절한다.
실제 Run 원문 보관 뒤 native 응답을 잃으면 기존 Unknown intent와 최초 wire를 보존하고 재전송하지 않는다.
확정 응답의 canonical-equivalent replay는 원래 최초 wire/응답 tuple과 현재성 검사만 사용한다.
32개 같은 authenticated dispatch는 원래 frame에서 native 효과 한 번만 수행한다.
worker 재시작은 worker만 재시작하며 새 Run을 보내지 않는다. eager start·인증 transport 없는 첫 Run은 거절한다.
전체 프로세스 endpoint 복구·actual member 동적 결속 완료와 혼동하지 않는다.
v515의 별도 프로세스 raw reopen·signed 공동 Owned 대조는 재사용하지만 새 실행 권위를 부여하지 않는다.

## 검증과 다음 필수 개발·시험

신규 시험은 실제 로컬 Go/Unix/gRPC/pidfd, 실제 S1 원자 저장과 원래 program/current validator를 실행한다.
Run 이전 Status/이미지 조회도 실제 disposable Unix gRPC daemon으로 실행한다.
host/native/central permission/Pod 긍정은 명시적 TEST fixture다. 실제 클러스터·GPU 수용으로 세지 않는다.
초기 tuple/list 비교 실패1과 유효한 empty map value를 invalid로 기대한 실패2를 보존했다.
제품 조건 완화 없이 시험 기대만 보정했다. 검토에서 labels/annotations의 현재 Pod 일치와 독립 승인을 구분하도록 보강했다.
보강 중 진행된 이전 회귀와 초기 통과는 최종 수에 더하지 않는다. 고정 소스의 관련 최종 실행·전체 수집·보존 hash는 연결된 evidence를 따른다.
로컬 DB 검증은 새 /tmp PostgreSQL만 사용한다. 보존35DB/기존 pilot DB·cluster/host/GPU/source CAS 접촉은0이다.

다음 P1-O3은 실제 group/attempt/Pod UID의 효과 전 결속과 whole 첫 기동 순서를 연결하고,
독립 runtime opaque 입력 및 기존 내구 원문/signed Owned를 전체 endpoint 조회·중지 복구에 연결하는 것이다.
coherent offline whole/current source→승인 workstation1 checked 전환/first whole/조건부 원복 후
양 architecture CNI/NetworkPolicy·지원 GPU·독립 raw/headACK/current·물리 반환·기존 비영 정산/멀티노드를 수용한다.
그 뒤 같은 P2 공식 설치/API·CLI·worker 장애·재시작→P3 배포/복구/runbook/RC/최종 전수 회귀다.
이미 승인된 동일 범위는 재질문하지 않는다. 완료 설치/catalog 반복·Unknown 강제 해제·목표 축소는 하지 않는다.
