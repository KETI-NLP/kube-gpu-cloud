# v0.514 — 미래 Create 원문 선요구를 실제 요청 검증으로 분리

기준 `ffb1779401d9320ff03fb20b43b1bc9f531712ea` / v0.513 / schema062다.
[현재 상태](status.md)와 [검증 기록](../evidence/runtime-deferred-create-v0514-2026-10-11.json)을 따른다.
이번은 P1-O3 최초 효과 순서의 **로컬 구현·시험**이다. 실제 pilot 설치·GPU 실행·반환·정산 수용은 아니다.

## 해결한 제약과 남은 제약

기존 whole 선언은 writable S1 전에 full Run과 CID만 빈 full Create template을 요구했다.
실제 Create는 원래 Run에서 sandbox CID가 나온 뒤 kubelet이 보내므로 미래 전체 요청을 미리 선언하는 제약이 있었다.
새 경로는 full Create 선요구를 제거한다. incoming 요청을 정책으로 채택하거나 fixture를 실행 권위로 삼지는 않는다.

**actual group/attempt/Pod UID와 원래 canonical full Run 선요구는 여전히 남아 있다.**
실제 첫 Run의 인증·현재 중앙 member/Pod 결속과 immutable 입력 수명을 다음 묶음에서 연결해야 한다.
v513 실제 기록의 제품은 image512다. 이번에는 cluster 조회/rollout0이며
현재 클러스터 상태를 새로 재검증하거나 이 변경을 설치·활성화했다고 보고하지 않는다.
또한 실제 kubelet의 opaque mount/annotation 값이 Run 뒤에만 정해지는 경우,
그 값을 incoming에서 채택하면 안 된다. 원래 Run/store/host pin으로 독립 승인할 수 있는지 다음 실제 연결에서 확인한다.
그 승인 입력이 갖춰지지 않으면 이 모드는 실행 준비 완료가 아니다.

## 폐쇄형 계약과 승인 경계

[`runtime_gpu_host_execution.py`](../../packages/agent/src/gpu_platform_agent/runtime_gpu_host_execution.py)의
기존 v1/v2/v3 execution profile에 명시적 RPC `create_mode=current-member-and-approved-opaque-v1`을 추가했다.
새 모드의 RPC 선언은 기존 path/parent pin/pod name/full Run base64·SHA/timeout과
`create_mode`, `create_opaque_base64`만 갖는다. legacy full Create base64/SHA와 혼합하면 거절한다.
legacy 선언과 기존 전체 template 비교 경로는 보존한다. factory/provider/callback·권한 endpoint·SQL은 추가하지 않는다.

opaque는 trusted installer가 미래 요청과 독립적으로 승인한 canonical protobuf residue다.
[`runtime_cri_wire.py`](../../packages/evidence/src/gpu_platform_evidence/runtime_cri_wire.py)의 순수 projection은
기존 Run/CID·현재 프로그램 검증에서 검사하는 필드만 제외한다.

| 분류 | 실제 Create 전에 필요한 검사 |
| --- | --- |
| sandbox CID/config, engine metadata/attempt | 원래 Run CID·config와 정확히 일치, 기존 CRI privilege gate |
| 이미지·command/args/workdir/env/labels, CPU period/quota/memory | 현재 중앙 template·동일 Pod·원래 verified OCI archive로 기존 validator 검사 |
| 그 외 security·capability·device·mount host path·annotations/log path·추가 resources·ImageSpec extras | 사전 승인 opaque와 canonical bytes 일치, 기존 native/OCI/device/program 검사도 계속 필요 |

projection은 제거한 dynamic 필드만 남아 비게 된 image/resources/linux/config envelope를 정규화한다.
나머지 필드의 값·반복 순서·message presence는 보존한다. unknown wire·중복 필드·비canonical 원문은 기존 parser가 거절한다.
opaque 안에 CID/Run config/프로그램 값이 있으면 policy 자체를 거절한다. empty residue도 권위는 아니다.
mount/device opaque 일치나 metadata 검사 성공은 실제 host path/content·GPU allocation/fence 승인으로 승격하지 않는다.

## 실제 요청을 받았을 때의 순서

1. 기존 installer/current/source·image·CNI·creation lease·S1/native/child/transport 경계를 준비한다.
   준비 시점에는 원래 `before_store`로 현재 중앙/Pod를 검사한다.
   아직 없는 Run receipt를 요구하는 post-Run `current`를 준비 단계에 호출하던 순서도 바로잡았다.
2. 인증된 기존 ingress에서 원래 full Run과 일치하는 요청을 받고 원래 Run RPC를 한 번 전달한다.
   deferred Run은 미래 Create 없이 같은 현재 template/Pod와 검증된 원래 application image를 검사한다.
   요청 관련 Pod metadata/spec를 앞뒤로 읽고 변화를 거절한다. CPU-only legacy 호출도 유지한다.
3. 원래 Run 결과 CID가 나온 뒤 실제 Create의 구조·Run config/CID·opaque를 먼저 순수 검증한다.
   실패하면 Pod/native IO 없이 caller fault로 거절한다.
4. 동일 original preparation/receipt의 Pod name/UID·owner/template graph와 현재 중앙 권한을 다시 검사한다.
   `observed_pod`는 기존 accepted Run receipt를 요구하며 새 admission/store나 CID 재발급을 하지 않는다.
   recovery-only preparation은 새 Create 승인으로 쓰지 못한다.
5. 기존 `validate_requests`로 실제 중앙 프로그램·env/Secret·mount·자원·verified image를 검사하고,
   같은 Pod를 다시 읽어 request-relevant snapshot과 현재 원래 객체들을 대조한다.
6. 실제 canonical Create와 그 CID만 제외한 view를 같은 execution frame에 보관·identity pin한 뒤
   기존 OriginalGPUCreateRPC를 한 번 전달한다. Start도 원래 Create CID만 사용한다.

프로세스 내 frame lock은 동시 요청을 직렬화하지만 Kubernetes/DB 전체 원자 fence는 아니다.
원래 native RPC와 중앙 회계의 현재 권한·CAS·멱등성·불변 이력·원자 accounting은 유지한다.
새 raw journal/authority source/회계기는 없다. 기존 원문/head/ACK/재전송·서명 journal 경로도 변경하지 않았다.
incoming 첫 wire는 기존 ingress의 확정 응답 tuple에 그대로 남고, native 전달은 검증한 canonical bytes다.
이번의 materialized 요청은 같은 프로세스 frame 보관이며 별도의 durable full CRI capture 완료를 뜻하지 않는다.
worker 재시작과 전체 프로세스 재시작은 구분한다. 새 모드의 실제 Create view를 기존 custody/journal에서
원래 신원으로 복원하는 전체 프로세스 재시작·Owned 조회/중지 수용은 아직 미완료다.
복원 입력이 없으면 새 요청/CID를 추정하거나 Native RPC를 재전송하지 않는다. 실제 활성화 전에 이 연결도 검증해야 한다.

## Create 이전의 조회와 실패 수명

[`QueryScope`](../../packages/evidence/src/gpu_platform_evidence/runtime_cri_queries.py)는
Create 미발행이면 `create_raw=None`이고 container CID도 없다.
이미지 selector는 기존 verified archive의 reference와 승인 opaque ImageSpec extras만 사용한다.
가짜 Create config/placeholder CID를 만들지 않는다. 미발행 list는 로컬 빈 결과이며 물리 반환 증거가 아니다.
실제 Create가 resolved config digest를 쓸 때도 원래 reference·검증한 config SHA와 결속하며,
이미지·조회·domain/Owned 경로는 기존 scoped/native backend를 재사용한다. foreign primary fallback을 허가하지 않는다.

full Run·opaque·구조 오류는 native 효과 전에 거절한다. 현재 프로그램/Pod/authority 실패는 기존 frame 실패 latch를 유지한다.
Create가 효과 후 응답을 잃으면 보관한 원래 요청과 기존 Unknown custody를 유지한다. 새 CID·재시도·hold 해제는 없다.
동시32 Create에서 원래 materialization/native 시도는 하나다. worker 재시작은 worker만 재시작하며 RPC를 보내지 않는다.
확정 응답의 canonical-equivalent replay는 기존 original tuple과 현재성 검사 경로만 쓴다.
deferred 모드의 eager `start()`는 첫 효과 전에 거절하고 prepare→실제 Run→실제 Create→Start만 허용한다.

## 검증 구분과 다음 수용

신규 시험은 실제 로컬 Go helper/gRPC/Unix/pidfd와 기존 parser/central 프로그램 validator를 실행한다.
authority·native daemon/store·Pod transport의 긍정 입력은 명시적 TEST fixture다.
별도 RPC 시험은 기존 concrete original lease·Go/source·Run receipt 경로를 로컬에서 실행한다.
새 /tmp PostgreSQL에서는 receipt 전 거절, 같은 receipt/Pod와 중앙 권한 재검사·철회·회계 불변을 확인한다.
초기 fixture 비교/포트 연결/조회 함수 인자 오류와 Go cache build 오류는 실패 원문을 보존하며 최종 통과 수에 합산하지 않는다.
첫 관련927 실행은925 통과/2 실패였다. 정상 membership 철회의 감사1건을 검사 기준에 포함하도록 수정했다.
기존 before_store의 Pod bytes 반환 구현이 baseline과 동일함을 AST로 대조했고,
오래된 None 기대 시험을 실제32 snapshot/동일 Pod UID/중앙64 재검사/미발행 receipt 불변 검사로 수정했다.

최종 관련 회귀·전체 수집·정적 검증·보존 hash 결과는 연결된 검증 JSON과 status 상단을 따른다.
이번 cluster/native host/kubelet signal/source CAS/실제 DB DML/GPU 요청은0이며 기존 pilot·보존35DB에는 접속하지 않았다.
다음 필수 작업은 인증된 최초 Run 원문·actual member/Pod UID의 효과 전 결속,
기존 custody/journal을 재사용한 실제 CRI 원문·전체 프로세스 재시작/Owned 복원,
완전 입력의 coherent offline whole/current source 공급과 승인 workstation1 checked 전환/조건부 원복이다.
그 뒤 양 architecture CNI/NetworkPolicy·GPU·독립 관측/headACK/current/물리 반환과 같은 사용자 기존 비영 정산/멀티노드를 수용한다.
P2 설치/API·CLI·worker 장애·재시작 사용자 여정→P3 복구/runbook/RC/최종 전수 회귀는 그대로 남는다.
동일 승인 재질문·완료 catalog 반복·Unknown 강제 해제·선택 기능 추가·첫 배포판 종료 조건 축소는 하지 않는다.
