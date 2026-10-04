# Runtime 실행과 allocation source 현재 head 연결

2026-10-04 KST, 기준 `c09d602`, 개발 이력 v0.286이다. 기존 allocation outbox의 원래 실행 신원·서명 원문·ACK를
중앙의 fresh source/session/head/receipt와 대조하여 runtime guard의 신규 실행에 연결했다.
[최신 상태](status.md)와 [검증 기록](../evidence/runtime-allocation-head-v0286-2026-10-04.json)을 함께 읽는다.
이것은 source 현재성의 로컬 연결 구현이며 실제 독립 allocation/fence·생산 node 설치·GPU 반환 수용은 아니다.

## 원래 원문과 현재 head 대조

`RuntimeAllocationHeadReader`는 이미 열린 AllocationOutbox와 기존 AuthorityRemote를 받는다. 새 outbox·source·
키·grant를 생성하지 않는다. operator의 보존된 registration SHA·session ID·RuntimeTarget SHA·양의 timedelta
max_age 정책을 고정한다. freshness에 고정된 생산 초 값을 임의로 넣지 않는다. 재시작에서도 같은 정책·핀을 사용한다.

allocation_sha256은 원래 allocation row 전체의 canonical digest다. group/attempt/rank·allocation/generation·
cluster/node/boot·Pod/container, GPU UUID 목록·CPU/memory·started_at·ended_at=None을 포함한다. heartbeat snapshot의
sequence/observed_at이 바뀌어도 allocation row는 같아야 한다. ended_at이 생기거나 자원이 바뀐 원문을 같은 target에
재기준화하지 않는다. 새로운 heartbeat는 기존 append/flush 경로가 생산·전달하고 reader는 읽기만 한다.

읽기마다 기존 canonical/signature/chain 검증과 선택 session의 완전 ACK를 확인한다. 중앙 조회는 catalog→session→
정확한 receipt→session→catalog 순서이며 각 응답은 닫힌 필드/타입·정확한 source/epoch/session/head를 요구한다.
head=maximum=선택 로컬 sequence와 원문 hash가 같고 상태는 Current여야 한다. receipt는 로컬 불변 ACK와 전체
canonical bytes가 같고 Accepted여야 한다. 이전 Gap receipt를 Accepted로 고치지 않는다.

중앙에 로컬보다 높은 tail 또는 로컬에 없는 비영 session이 있으면 오래된 prefix 복원을 수용하지 않는다.
다른 session의 maximum0은 반환/미실행 증거로 삼지 않지만 불필요하게 현재 target을 막지도 않는다.
조회 전후 로컬 tail/registration/raw/ACK와 중앙 head/catalog를 다시 대조한다. 조회 후 clock·snapshot age·원래
allocation 시작 시각을 검증하여 미래/오래된 원문·clock regression·느린 조회를 거절한다. 결과는 frozen hash/신원
projection이며 raw·비밀·allocation/fence/release 권한 flag를 포함하지 않는다.

404·401·Gap·Conflict·철회/회전·ACK 불일치·현재성 실패는 RuntimeAllocationHeadRejected로 닫힌다.
reader는 append/flush·ACK repair·quarantine·cache·source 회전·회계 쓰기를 하지 않는다. AuthorityRemote는 기존
strict JSON decoder를 공유해 중복 키·비유한 숫자·손상된 응답을 고정 InvalidAuthorityResponse로 거절한다.

## 기존 실행과 복구 조건의 분리

RuntimeDispatchAuthority의 명시적 allocation_head_reader가 기존 같은 RLock/owner-process/flock custody 안에서
current_launch를 공급한다. AllocationOutbox의 threadsafe=True는 이 custody 아래의 직렬화에만 사용한다.
기존 SQLite schema·불변 trigger·append/flush/ACK7메서드와 SignedDispatchJournal은 그대로다. 새 store engine·
중앙 권위·usage/release·원장·Credit 계산기·SQL·기본 live provider·CLI/host installer는 만들지 않았다.

신규 Create/Start는 intent 전·intent 후·native 준비 후 직전·native 효과 뒤의 네 단계에서 fresh source를 읽는다.
중앙 조회가 끝난 뒤 기존 provider의 permission/ownership/allocation/deadline/fence를 다시 읽는다. 조회 전의
긍정 결과를 느린 I/O 이후로 가져가지 않는다. 원래 시작 기한/expiry/clock도 읽기가 끝난 뒤 다시 검사한다.
조회 시간이 시작 기한을 연장하지 않는다.
native 효과 뒤 source/권한이 변경되면 성공 Receipt를 commit하지 않고 Dispatch-only Unresolved를 보존한다.
이를 native 미실행·물리 반환으로 해석하거나 재실행하지 않는다.

Known 결과 재조회·Unresolved 거절·owned Kill/Delete·fresh State에는 launch source I/O를 요구하지 않는다.
현재 exact permission/ownership·기존 이력/transport pin 검사는 유지한다. 원래 source가 없어도 안전한 복구가 가능해야
한다는 계약이며 Unknown 예약·Credit·slot의 강제 해제 허가가 아니다.

성공한 head 대조는 source_current만 공급한다. 현재 권한·actual allocation custody·OS 독립 deadline·fence를
positive로 바꾸지 않는다. 별도 actual producer가 없는 기본 경로는 여전히 launch를 거절한다. source 서명/ACK는
장치 배타 할당이나 직접 runtime 우회 차단 증명이 아니다. cooperating local writer는 같은 custody를 사용해야 하며,
HTTP 전후 조회를 중앙 철회와 native 효과 사이의 분산 원자 lease로 주장하지 않는다. 실제 handler/producer에서 이
소유·철회·복구 경계를 연결하고 우회/장애를 검증해야 한다.

## 검증 수준

신규91개는 로컬 signed SQLite·현재성·strict JSON과 실제 ELF subprocess·32경쟁/native1회·실패/재시작을 검증한다.
그중20개는 네 조회 단계마다 permission/ownership/allocation/deadline/fence 철회를 주입하여 조회 후 provider
재검사를 검증한다. source currentness의 성공으로 이 다섯 조건을 덮어쓰지 않는다.
별도의 새 /tmp PostgreSQL·실제 API TestClient/auth/UoW로 source 등록/수신과 read-only GET5회·철회·회전·중앙보다
오래된 prefix·Gap 보존을 검증했다. 이는 실제 네트워크 TLS/pilot source 또는 GPU allocation 증거가 아니다.
native ELF 시험의 permission/allocation/deadline/fence는 시험 전용으로 주입했다.

변경된 guard의 호환성을 실제 개발 host uid1000·rootless runc1.3.5/user manager/cgroup v2에서 정상/Receipt 유실
CPU2시험으로 확인했다. 각각 container1개·process2개·sealed Create/Start·State3회·원래45초 기한의 pidfd2개 종료·
helper 성공·stopped/Delete·unit5개 not-found다. source head reader는 이 두 실제 CPU 시험에 설정하지 않았고
launch positive boolean은 시험 전용이다. 지연29,570us/30,100us는 개별 측정이지 SLA가 아니다.
events ENODEV19/populated_zero=null을 유지하며 모든 generation/thread·GPU 반환으로 합성하지 않는다.

최종 관련24파일은 수집/실행/통과985/985/985·280.59초·실패/오류/건너뜀0·경고2다. 전체6,765는1.70초 수집만이며
실행/통과0이다. Ruff/format9파일·mypy5source를 통과했다. 초기 관련253통과/6실패와272통과/4실패, 중간276통과는
합산하지 않는다. 추가 clock read에 맞지 않은 유한 clock fixture와 strict decoder의 ProtocolError redaction을 보정했다.
중간965통과 뒤 검토에서 중앙 I/O 전에 읽은 provider 결과가 오래될 수 있음을 확인했다. provider 조회를 I/O 뒤로
옮기고20경쟁 시험을 추가하여 최종985를 실행했다. CPU2시험도 최신 코드에서 재실행했으며 앞선2시험은 합산하지 않는다.
전체 수집을 전체 실행이나 고정 RC 통과로 표시하지 않는다. 보존35DB는 기동/migrate하지 않고 SQL/lock63·원본11·동결45·원래 capture/
raw/key/outbox/Gap·Unknown을 보존한다. 실제 cluster/node/system-manager·source/Secret/GPU/managed DB·중앙 회계
변경은 없다. package v0.263·actual image v0.259/schema062는 유지하며 이번 새 reader는 미배포다.

## 다음 필수 작업

다음 P1-O3는 실제 allocation custody producer와 node handler·containerd/OCI 호출을 연결하고, 이번 reader를
그 원래 source/outbox/native custody에 조립하는 것이다. node system-manager 권한·지속성·config/reload/rollback 및
타 workload 영향을 concrete diff로 기존 격리 pilot 승인과 대조한다. 현재성의 로컬 연결이나 dev CPU 성공을 실제
GPU allocation/fence/반환·사용자 LWS 비영 중앙 정산으로 대신하지 않는다.

이어 직접 우회·단절·재시작·manager/clock 장애·모든 generation/thread·GPU 전체 반환, 같은 실행의 기존 중앙
비영 정산, 지원 GPU 다중 노드, 동일 설치 P2/P3와 source 고정 전체 RC를 수용한다. 완료한 dev bundle FD 검증·
읽기/relay/ACK/설치를 반복하거나 선택 기능을 늘리지 않는다. 첫 팀 사용 배포판과 전체 목표는 아직 미완료다.
