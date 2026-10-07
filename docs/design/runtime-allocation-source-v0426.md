# v0.426 — 운영 설정에서 원래 allocation source를 재사용

기준 `3d3a26fb7e45222052099ae5917ef317bb670e5e`/schema062.
[현재 상태](status.md)/[남은 티켓](../handoff/sol-development/04-remaining-work.md).
[검증](../evidence/runtime-allocation-source-v0426-2026-10-08.json).

## 기존 source를 열되 설치 이력을 생성하거나 수리하지 않는다

공식 GPU 기동 조립에는 원래 등록·서명 키·source SQLite를 운영 설정으로 공급하는 경로가 필요하다.
기존 AllocationOutbox의 기본 create 동작을 운영 재기동에 사용하면 누락된 source/history를 새로 만들 수 있다.
명시적 `create=False`는 기존 디렉터리/파일만 열고 SQLite `mode=rw`를 사용한다.
정확한 기존 schema/trigger·registration scope·DELETE journal mode·signed raw/ACK를 검증한다.
mkdir/file create/CREATE IF NOT EXISTS/scope INSERT/journal mode 변경은 하지 않는다.
재열기 때 사라지는 기존 16,384페이지 connection 제한은 DB 바이트 변경 없이 재적용하고 이미 초과한 DB는 거절한다.
기존 create 기본값과 기존 중앙 usage/release·원장·Credit 경로는 그대로다.

기존 mode는 원래 directory/file의 device/inode/owner/mode와 file nlink를 유지한다.
ancestor를 포함한 nofollow 경로 검사와 validate/append/flush/status 및 remote I/O 뒤의 재검사를 수행한다.
유실/교체/별칭을 발견하면 기존 연결이나 대체 파일에 ACK를 덧붙이지 않는다.
원래 custody가 cooperating reader/writer를 직렬화한다. hostile owner/root에 대한 OS lock이나 ABA 방어 증명은 아니다.

## 닫힌 source 운영 설정

`gpu-platform-runtime-allocation-source/v1`은 다음 필드만 받는다.

- profile, directory, directory_pin(device/inode/owner/mode).
- registration_file, registration_sha256, key_file, session_id, max_age_us.
- transport(server/token_file/ca_file/ca_sha256).

canonical JSON으로 분리해 크기·정확한 field set/타입·UUID/hash/정책 age·절대 canonical 경로를 파일 I/O 전에 검사한다.
HTTPS는 기존 pinned CA를 사용하고 HTTP는 loopback에만 허용한다. URL credential/query/fragment/path·비정상 port는 거절한다.
임의 module/callback/opener/current/clock·credential inline 공급은 받지 않는다. 기본 clock은 기존 UTC clock이다.
원래 private key를 읽고 등록 public key와 비교한다. 등록 digest와 기존 SQLite scope가 정확히 같아야 한다.
pin은 운영자가 retained 설치 custody로 공급한다. 관측한 새 경로를 승인 pin으로 자동 채택하지 않는다.

RuntimeAllocationSource는 기존 outbox를 threadsafe opt-in/create=False로 열고 같은 concrete AuthorityRemote를 유지한다.
열기 자체는 HTTP/flush/append/ACK repair·native 효과를 수행하지 않는다. nonempty history에 없는 session은 거절한다.
이미 등록된 empty source는 첫 Open 이전의 pending 상태로만 사용할 수 있으며 positive head나 새 session 이력을 만들지 않는다.
quarantine/foreign registration/key/session·부분 schema·원문/ACK 변조는 수리하지 않고 거절한다.
실패 시 새 connection만 닫는다. 원문/키/등록/namespace/GPU/Unknown은 삭제하거나 다시 만들지 않는다.

## 기존 native 입력·head·publisher와의 연결

같은 source의 `head_inputs`를 기존 OriginalGPUHostNativeInputs에 공급한다.
원래 final OCI handoff가 target을 확정하면 기존 RuntimeAllocationHeadReader와 signed bootstrap source_policy가 연결된다.
head inputs의 current도 기존-mode outbox path identity를 다시 검사한다. native/member/factory의 권한 검사는 유지된다.
source.publisher는 같은 final target/원래 authority reader·box/remote/session/policy를 확인한 뒤 기존 RuntimeAllocationPublisher만 만든다.
별도 publication engine·journal·allocation/fence/회계 권위는 없다. 원래 publisher의 raw→journal→outbox·lookup-before-retry는 그대로다.
borrower는 원래 custody를 사용하고 모두 drain한 뒤 source.close로 connection만 닫는다. 파일/PVC/원문은 보존한다.

## 검증 범위와 다음 구현

새 로컬 SQLite/파일·실제 canonical/signature·기존 API와 새 /tmp PostgreSQL을 시험한다.
원래 source 재시작/응답 유실/ACK lookup·서명 chain 연속성·입력 I/O 전 거절·foreign/damaged/missing source·경로 경쟁을 포함한다.
원래 final OCI/native/bootstrap/publisher와 같은 연결을 재사용하고 원래 authority lease의 cross-thread recovery를 시험한다.
중앙 HTTP/native/kernel/GPU 양성은 명시 TEST 포트이며 actual GPU/클러스터 수용으로 표시하지 않는다.
예비 fixture의 HTTP404·exact datetime·nofollow OSError 기대 오류와 helper import 지적은 원문/JUnit과 함께 별도로 보존한다.
추가 용량 probe 1건은 초기 existing-mode의 제한 누락을 재현했다. 초기 양쪽417 원래 Popen을 모두 종료한 뒤
제품 제한과 회귀 사례를 교정하고 최종 소스/새 설치본을 다시 검증했다. 초기 결과는 최종 수에 합산하지 않는다.
최종 고정 source/관련 source·새 설치본 결과와 전체 수집 전용 수는 위 증거를 따른다.

고정 source1,302·관련14파일 source418/418(262.033초)·새7제품31의존성 prefix418/418(254.046초),
신규62 양쪽 통과·원래4 Popen씩 terminal/JUnit·실패/오류/skip0이다. 신규62 raw ID는 같다.
기존 UUID parameter3 raw 차이는 원문을 보존하며 해당 표기만 정규화한418 unique 사례가 같다.
629payload·제품 module371 새 prefix·Ruff/format1,138/mypy553·보호63/11/45/native62/history·직전 private76 참조 항목 대조가 통과했다.
TEST dependency-site/peer repo import는 남으며 all-child wheel-only 여정은 아니다. 별도 -I 새 module import는 bridge 없이 통과했다.
전체449파일11,306은 수집만·전체 회귀 실행/통과0이다. actual cluster/host/제품 API/managed DB 접촉·mutation/rollout0·보존35DB 접촉0이다.

GPU startup CLI는 아직 metadata-only다. 이번 source loader는 공식 기동 전체 완료나 actual source 복구를 의미하지 않는다.
다음 P1-O3는 원래 admission/S1·signed first/restore custody·독립 승인된 late mount/mapping·same CNI 선언을 포함한
닫힌 전체 운영 설정을 기존 sandbox/GPU service와 OriginalSandboxRPC→OriginalGPUCreateRPC→OriginalGPUStartRPC에 공급한다.
원래 active RPC lease를 유지하며 kubelet 요청 채택·수신 OCI path 자동 승인·live7→legacy8 Known 채우기를 하지 않는다.
이어 actual GPU/whole-owner 소실/독립 fence/전체 반환/기존 중앙 적격 비영 정산/지원 멀티노드 → same P2→P3/RC·최종 전체 회귀다.
동일 승인 host 조합은 다시 묻지 않는다. 실제 실행 직전에 current target/UID/boot/권한/영향 범위를 대조한다.
첫 배포판은 미완료이며 v419 최초 pre-builder 거절 원인은 여전히 미확정이다.
