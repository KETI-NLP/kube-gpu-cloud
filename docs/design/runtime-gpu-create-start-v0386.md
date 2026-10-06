# v0.386 — 원래 승인된 GPU Create → Start 연결

기준 `df741b5`, 개발 v0.386/DB schema062.
[검증](../evidence/runtime-gpu-create-start-v0386-2026-10-07.json).
actual image350/node payload9b8e9c8/native pair365는 유지한다. 첫 배포판은 미완료다.

## 이번 필수 구현

v385의 Start sender는 설치자가 독립 승인한 원래 CID를 외부에서 받았다. 새
`OriginalGPUCreateRPC`는 설치자가 독립 승인한 **전체 CreateContainer 원문과 원래
RunPodSandbox 원문/config·sandbox ID·같은 daemon destination**을 기존 pre-CID plan에
연결한다. hash 일치만으로 이미지·명령·mount·GPU·사용자 정책 승인을 만들지 않는다.
일반 사용자/첫 kubelet 요청을 받아 정책으로 채택하는 proxy/server가 아니다.

기존 원래 creator/daemon held handles·published enrollment·같은 metadata/RPC lock을
사용한다. 알려진 worker 미시작은 IO/attempt 예약 전 거절한다. worker를 시작한 후
같은 객체로 첫 전송은 가능하지만, 전송 이후 실패/응답 유실/timeout은 기존 creator의
불확실성을 소모하고 재전송을 막는다. 다른 객체/32개 경쟁 호출도 Create IO는 한 번이다.
새 journal/key/allocator/원장/회계기·stop/remove·Unknown 해제는 없다.

원래 CRI proto/descriptor를 보존하고 private pool에서 정확한 Create request/response만
추가로 파싱한다. canonical wire/크기/중복/unknown field·원래 sandbox config 동일성·engine/attempt0·
Linux 비특권·read-only root·no-new-privs·추가 capability 없음·binding의 비root UID/GID·
host namespace/target PID/interactive 없음을 검사한다. 기존 full OCI/image/program/env/storage/
network/GPU/current 검사는 그대로 필요하다. host observer 승인은 사용자 Pod 특권 승인이 아니다.

Create 응답 CID는 routing metadata로만 유지한다. 동일 객체의 `start()`는 같은 목적지와
같은 lease에서 이 CID의 Start request만 조립한다. Create가 등록된 plan은 외부 CID의
legacy Start로 우회하거나 다른 destination으로 바꿀 수 없다. 이후 원래 Go store의
CID·sandbox ID·Pod 이름도 생성 원문과 일치해야 하며, 원래 source/builder/중앙/current/
native 확인 없이 응답만으로 실행·Ready를 인정하지 않는다.

worker 재시작은 동일 listener/owner/plan/Create 객체와 응답을 유지한다. 전체 creator
손실을 새 client/pidfd로 채택하지 않는다. metadata close는 진행 중 효과를 cancel/delete/
반환하지 않고 Unknown/Credit/호출 slot을 풀지 않는다. 현재 권한·CAS·멱등성·불변 이력·
원자 회계/감사·usage/release/원장/Credit은 기존 경로를 유지한다.

## 증거 수준과 다음 티켓

### transport 시작 경합

기존 accept-loop의 `running` lock은 최초 현재성 검사가 완료되기 **전** 획득된다.
그 lock만 기다리는 client/TEST helper는 준비가 끝나기 전에 최초 교환을 시작할 수 있다.
새 `accept_ready`는 동일 owner의 최초 검사/큐 준비 후만 켜고 원래 run 종료 시 지운다.
중복 run의 거절은 원래 worker의 표시를 지우지 않는다. Create/Start는 이 표시도 no-IO
preflight에서 확인하며 source TEST helper도 최초 검사 완료를 기다린다. 매 요청의 기존
권한/원문/peer/current 검사·제품 IO10과 source 교환 제한은 그대로다.
이는 metadata transport startup 표시이며 native Ready/GPU/allocation/fence 권위가 아니다.
제어된 최초 검사 지연에서 두 client의 IO/예약0과 이후 같은 객체의 첫 생성만 확인한다.

보정 전 후속 289회귀는 기존 production IO10 시험의 **최초 source Begin**에서 1실패했다.
독립 진단 2개는 통과했고 정확한 최초 거절 원인은 재현되지 않았다. 준비 표시 경합은
별도 제어 시험으로 확인/보강한 구조적 문제이며 그 단일 실패의 원인이라고 단정하지 않는다.
이 실패와 진단은 최종 통과 수에 합산하지 않으며 실제 RC의 반복 안정성 검증 조건에 남긴다.

실제 로컬 Unix gRPC/kernel/pidfd와 원래 Go source fixture를 사용하지만 TEST Python
gRPC server는 held Go daemon 자체가 아니다. socket/response/CID를 v5 same-wire 설치나
실제 GPU allocation/current/fence/physical release/정산 권위로 올리지 않는다. wire 단독
시험은 synthetic이며 central/native/GPU/mount fixture는 실제 pilot 수용이 아니다.
초기 보정·최종 고정 관련·fresh wheel-only·전체 수집 결과는 검증 자료에 따로 기록한다.

이번 actual 접촉/host/GPU/RBAC/자격/DB/Unknown 변경 및 보존35DB 접촉은 0이다.
SQL001..062/uv.lock63·원본11·동결45·native62·역사 원문을 보존한다.

최종 고정1,219/관련13파일320 수집·실행·통과·실패/오류/skip0·159/161 원래 Popen exit0·
source 전후 동일이다. 새 wheel-only47/47·offline7/31/entrypoint27/payload593·공식 로컬
worker 재시작6/dump restore·mypy517/Ruff·format1,050·보존/CRI 원본을 확인했다.
전체404파일9,973은 수집만이며 초기/두 임시289/진단/설치 수는 최종320에 합산하지 않는다.
아직 **P1-O3 실제 cooperating GPU issuer/current와 원래 생성 경로의 운영 설치/kubelet
진입점**이 미완료다. installer-only sender를 운영 kubelet server로 간주하거나 RKE2 handler
추가만으로 완결하지 않는다. 다음은 이 두 필수 연결의 실패/경쟁/재시작 검증, 이어 same
GPU 독립 deadline/fence/physical release·비영 중앙 정산/멀티노드 → 동일 offline P2 공식
API/CLI/worker → actual P3 복구/RPO/RTO·고정 RC다. 선택 기능으로 범위를 늘리지 않는다.
