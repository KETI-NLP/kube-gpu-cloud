# 실제 할당 전의 실행 준비와 할당 원문 연결

2026-10-05 KST, 개발 v0.306, 기준 `522cff6`, DB schema062.
[현재 상태](status.md)와 [검증 기록](../evidence/runtime-allocation-intent-v0306-2026-10-05.json)을 함께 본다.
이번 수정은 같은 native journal에서 할당 효과를 만드는 provider의 초기 순서 문제를 해소한다.
실제 할당 provider 설치나 GPU 수용을 완료했다는 뜻은 아니다.

## 초기 순서 문제와 변경

기존 snapshot-v1 target의 allocation_sha256은 시작·종료 시각을 포함한 allocation 원문 전체의 hash다.
첫 bundle의 cgroup 이름, OCI, target, custody와 bootstrap은 이 target에 묶인다. 초기 factory는 원래
allocation head/ACK와 current allocation을 요구했다. 외부 allocator가 이미 적격 원문을 공급하는 경우에는
이 순서가 유효하다. 하지만 같은 native journal에서 처음 할당 효과와 실제 시작 원문을 만들려는 provider는
원문 전에 journal이 필요하고, journal 전에 그 원문을 요구받는다. 시작 시각을 미리 적거나 effect 뒤 target을
다시 만들면 이 문제를 은폐하면서 원래 실행 신원을 바꾸게 된다.

새 intent-v2 target은 별도 runtime-allocation-intent/v1 도메인의 변하지 않는 할당 신원을 사용한다.
allocation/group/attempt/generation/rank, node/boot/Pod/container, full GPU UUID와 GPU/CPU/memory가 닫힌
계약의 모든 입력이다. CRI가 native task 생성 전에 지정한 container ID는 포함한다. 시작·종료 시각이나 권한
boolean은 intent 입력이 아니다. 이는 계획의 신원이지 할당 사실, 독점 권한 또는 청구 시작 시각이 아니다.

신규 trusted creator의 순서는 다음과 같다.

1. 원래 source/session 정책과 승인된 program/image/mount/network, 현재 permission/ownership, boot와
   시간 창을 검사하고 intent에 묶인 최초 bundle·claim·signed journal·bootstrap을 보존한다. 아직 설치/할당/
   Create/Start 효과는 없다. partial claim은 다른 journal/key/generation으로 재공급하지 않는다.
2. 실제 provider는 같은 원래 custody에서 할당 효과와 그 결과를 내구 기록하고, 실제 authority가 기록한
   시작 시각으로 기존 allocation-authority-v1 snapshot/outbox/relay를 사용한다. 이 단계의 live 구현·수용은
   남아 있다. 이번 코드가 device-allow Receipt나 임의 현재 시각을 allocation 원문으로 자동 발행하지 않는다.
3. 원문/ACK/current head가 생긴 뒤 기존 실행 gate를 모두 통과해야 Create/Start가 가능하다. 현재 할당,
   source, 독립 기한, fence와 권한·소유 검사를 생략하거나 intent만으로 true를 공급하지 않는다.

## 원문 시각과 구형 이력 보존

RuntimeAllocationHeadReader의 pending=True는 intent-v2의 완전히 비어 있는 원래 local outbox에서만
reader를 미리 구성한다. inspect는 여전히 원문과 ACK가 없으면 거절한다. 기존 raw나 미수신 ACK가 있는
이력을 이 옵션으로 건너뛸 수 없다. 같은 source/session 정책은 기존 signed bootstrap에 보존한다.

신규 profile의 head는 signed session의 첫 open allocation과 모든 후속 heartbeat가 정확히 같아야 한다.
따라서 intent hash가 같아도 후속 원문의 started_at, ended_at 또는 자원이 달라지면 거절한다. 재시작도 첫
원문을 다시 검사한다. 원문 전체 hash, snapshot/envelope/receipt hash, 연속 head, fresh 조회와 등록 철회/
Gap/Conflict·시각 범위 검사는 기존 경로에 남는다. 종료 원문 보존과 신규 실행 거절은 별개이며 종료는 반환 권위가 아니다.

기본값은 snapshot-v1이다. 구형 target record/hash, cgroup unit 이름, bootstrap body와 중앙 권한 reference에는
새 discriminator를 넣지 않는다. 구형 signed bytes와 journal은 재해석하거나 migrate하지 않는다. 신규 target,
unit, bootstrap 및 중앙 현재 권한 요청은 intent-v2를 명시하고, profile 제거/변경이나 구형 reader로의 downgrade를
허용하지 않는다. 중앙 API도 같은 target hash를 재구성하며 응답의 모든 native/accounting 권한 상한은 false다.

## 검증 수준과 남은 구현

신규 시험은 실제 local private OCI/image/key/journal/outbox, 서명과 sealed ELF를 사용한다. GPU/OS/BPF/
Kubernetes/current provider·creation lease와 긍정 native 권한은 명시적 fixture다. 중앙 권한 API 회귀는 실제
TestClient/auth/UoW와 새 /tmp PostgreSQL을 사용한다. actual installed containerd/GPU·물리 반환·비영 정산은 아니다.
전체 수집 수와 최종 관련 실행 수, 중간 실패와 보정 결과는 검증 JSON에서 구분한다.

최종 고정 소스 관련38파일1,530개를 모두 실행·통과했고 실패/오류/건너뜀0이다. 세 비중복 묶음의510/447/573개는
각 terminal exit0·경고2이며 신규52개를 포함한다. 전체334파일7,974는 수집만이다. fresh 완전 offline wheel7/
의존성31/module7/console27·추가 wheel-only module6/payload547, static/보호 자료와 최종 process0을 확인했다.
actual pilot 접촉/변경·보존35DB 기동/migrate0이며 첫 팀 배포판은 미완료다.

다음 P1-O3는 실제 sole creator가 이 준비 경로와 기존 원래 journal의 할당 effect/result·source 원문 발행·현재 native
provider를 연결하는 구현과 scoped 배포다. 첫 승인 OCI/cgroupfs·readonly image/Secret/mount/CNI, 설치 소유 launcher/
original shim·owner listener와 실제 OS/device 제어를 함께 공급한다. exact host 영향·권한·자격 목적지·restart/rollback은
기존 격리 pilot 승인에 직접 대조하며 같은 승인을 다시 요청하지 않는다. 현재 이 profile을 실제 node에 설치하지 않았다.

이어 actual GPU·직접 우회·기한/단절/재시작·모든 generation/thread/FD/context/DMA 반환과 같은 LWS의 기존 중앙
비영 정산을 수용한다. 다중 노드·진척/ETA·중지/drain, 동일 offline 설치 P2 사용자 여정, P3 복구/배포와 고정 전체
RC의 첫 팀 배포판 종료 조건은 유지한다. 새 회계기·SQL·source capability 승격·과거 Unknown 해제는 없다.
