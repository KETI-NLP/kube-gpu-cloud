# v0.445 — 원래 GPU deadline 사실을 기존 독립 release source로 연결

기준 `bb65ab87c32c21a4a5cd7eb28f9dd21ad7d73dbb`/개발445/schema062.
[status](status.md)/[검증](../evidence/runtime-gpu-deadline-fact-v0445-2026-10-08.json).
이번 증분은 로컬 구현/시험이다. 실제 제품435/node436은 보존 이력이며 최신 실제 건강 상태로 표시하지 않는다.

## 범위와 독립성

P1-O3의 세 독립 release capability 중 **이미 armed된 원래 GPU deadline의 현재 사실 생산**을 구현했다.
원래 signed Open/Close와 같은 allocation을 대상으로, allocation source와 source ID·principal·public key가 모두 다른
기존 `independent-deadline-v1` 등록/키를 사용한다. native journal 키와 release 키도 달라야 한다.
scope·boot·authority binding·device 목록은 원래 Open과 같아야 한다. release source를 자동 등록/생성하거나 새 session을 발견하지 않는다.

독립 deadline은 사용자 target cgroup 밖의 원래 root PID1 OS manager/timer가 보유한 것이다.
그 신원을 기존 typed installation/held kernel로 검사한다. allocation과 다른 OS observer 프로세스를 이번에 설치한 것은 아니다.
등록 신원 차이와 signed replay만으로 실제 설치 출처나 중앙 독립성 수용을 선언하지 않는다. 실제 pilot 심사는 여전히 필요하다.
새 fence·driver/physical-return fact·GPU claim 해제·Credit 정산은 구현하지 않았다.

## 현재 사실 발행 계약

새 `OriginalGPUDeadlineFactIssuer`는 원래 `GPUNode`, `OriginalGPUAllocationIssuer`의 creation lease,
existing-only `RuntimeReleaseSource`, 명시 original session/bootstrap hash만 받는다.
public signed bootstrap의 target/custody/journal key·gpu_managed·native installation descriptor를 고정한다.
generic reader/callback/raw/time/path/긍정 boolean은 입력 포트가 아니다. 내구 원문만 복구하는 v444 경로와 별도다.

fresh `observe()`는 다음을 같은 원래 creator metadata lock/runtime state lease 아래 수행한다.

1. 원래 creator PID/claim/source 객체·파일·등록/key/token·signed policy와 native/outbox exact prefix를 확인한다.
2. 현재 중앙 source 등록을 조회하고 current permission/ownership·같은 target scope를 재검사한다.
3. 원래 `InstalledGPUCurrent`/`PrivateSystemdManager`/`GPUDeadlineKernelCustody`의 정확한 타입·객체·descriptor를 요구한다.
   manager는 원래 boot의 root PID1이어야 하고 controller/manager는 대상 cgroup 밖이어야 한다.
4. original service/timer invocation·held anchor/kernel·original root BPF custody와 OS deadline readback을 반복 대조한다.
   native read 뒤와 중앙 조회 뒤에도 current 권한·등록·신원과 native readback을 다시 검사한다.
5. 비감소 현재 clock을 다시 읽어 절대 deadline 전의 사실만 만들고, closed codec으로 검증한 뒤 native journal에 먼저 commit한다.
6. 같은 raw를 기존 release outbox에 복사한다. flush는 기존 current-registration/lookup-before-retry/ACK/quarantine을 재사용한다.

원래 프로그램의 새 admission이 아니므로 `start_before`/허가 만료의 **launch window**를 release raw 발행에 적용하지 않는다.
현재 관측 권한·ownership·source 등록·boot/creator/claim·타이머 현재성은 계속 요구한다. 절대 deadline은 연장하지 않는다.
same clock retry는 이미 커밋된 원문을 반환하고, clock이 전진하면 새 native 검사 뒤 같은 chain의 다음 사실을 만든다.

## 내구 기록·응답 유실·재시작

native record `GPUDeadlineFact`의 닫힌 profile은 `runtime-gpu-deadline-fact/v1`이다.
original source policy, exact closed allocation, 기존 release raw, original kernel hash, false authority flags를 가진 OS readback을 기록한다.
기존 `runtime_dispatch.replay`가 sequence/hash/signature·Open/Close/kernel·성공한 원래 anchor/timer invocation·stop 부재를 확인한다.
기존 native SQLite schema/table/trigger는 바뀌지 않는다. 새 state key는 해당 사실이 있을 때만 반환해 legacy shape를 보존한다.

journal commit 전 실패하면 새 사실이 없다. journal commit 후 응답 유실이면 `recover()`가 정확한 missing raw만 복사한다.
outbox commit 후 유실은 exact retry다. 이미 커밋된 raw 복구에는 새 deadline metadata sample이나 새로운 timestamp가 없다.
같은 creator/custody의 source 객체 재열기 후 같은 original session/policy로 복구할 수 있다. policy/session/prefix 변경은 거절한다.
whole owner/원래 handles·native journal 유실 뒤 새 발행/adoption은 지원하지 않는다.
이 producer의 outbox prefix는 같은 target의 명시 original session 전용이다. 다른 session/target의 이력이 섞인 outbox는 거절한다.
여러 runtime이 하나의 release outbox를 공유하는 자동 라우팅/생산자 통합은 이번 수용 범위가 아니다.

release outbox의 opt-in `threadsafe=True`는 기존 mTLS worker thread가 **동일 creator lease 아래** 같은 connection을 사용하게 한다.
기본 thread restriction은 유지하고 bool 이외 입력은 IO 전에 거절한다. 외부 프로세스/공격적 writer를 막는 새 lock은 아니다.
해당 source를 공유하는 trusted caller는 use/flush/close를 같은 lease로 직렬화해야 한다.

## 운영 포트와 안전 경계

기존 내부 mTLS control의 닫힌 operation에 `release-deadline`/`release-deadline-recover`만 추가했다.
request는 기존 operation/target_sha256/custody_sha256 세 필드다. peer auth 후 같은 node의 exact issuer만 호출한다.
trusted deployment가 원래 node와 기존 release source를 주입해야 한다. 새 공개 API/listener/자격·host observer·installer는 없다.
`flush()`는 기존 중앙 relay이며 별도의 회계 경로/SQL/migration/새 source 생성이 아니다.

deadline 이후/원래 kernel 중지·읽기 오류·current 권한/등록 상실에는 새 긍정 사실을 발행하지 않는다.
deadline 이후에도 이미 커밋된 원문은 보존/복사할 수 있지만 현재 권위로 승격하지 않는다.
모든 status는 allocation/deadline/release/settlement authority false이며 원문/키/token을 출력하지 않는다.
ACK는 원문 수신일 뿐이다. 중앙 release eligibility는 기존 allocation·fence·deadline·모든 physical-return 출처를 다시 심사한다.
Unknown/예약/hold/quota/slot·기존 usage/release/원장/Credit·현재 권한/CAS/멱등/불변 이력/원자 감사는 그대로다.

## 검증과 남은 필수 조건

신규39는 signed journal/outbox의 실제 로컬 commit, 32경쟁/fork 거절, 원문 commit 전후 응답 유실,
same creator source 재시작, current 신원/claim/permission/registration 유실, native/HTTP 뒤 권한 경쟁,
launch window와 절대 deadline의 구분, closed contract tamper, 실제 mTLS dispatch를 시험한다.
새 `/tmp` PostgreSQL과 기존 실제 API에 원문을 전송하고 ACK·등록 철회·usage/ledger 증가 없음도 확인한다.
root PID1/GPU/kernel/BPF/설치 출처의 양성 값은 명시 TEST다. 이 시험은 actual deadline/fence/physical return 수용이 아니다.
고정1,342·관련20파일 source/새 offline prefix 각각 **875 수집/실행/통과**·fail/error/skip0이다.
원래4 Popen씩 terminal·460.227/472.124초·raw ID872/기존 import-time UUID3 정규화 후875 동일·원래 차이 보존이다.
7제품31의존성 offline wheel·제품 module382는 새 prefix다. TEST 의존성/scripts bridge이며 공식 P2 여정은 미수용이다.
Ruff/format1,178/mypy571·전체471파일 **12,426은 수집만**·최종 전체 회귀 실행0(관련875 별도)이다.
원래 private `/tmp/gp445.2d5faWIe`의 source/collection/plan·Popen/JUnit·예비/교정 원문·보존 해시를 연결 검증에 남겼다.
SQL/lock63·원본11/동결45/native62/history·v444 private72를 대조했다. 보존35DB 접촉0이다.
actual cluster/host/resource/credential/DB 연결·변경·Unknown/Credit/quota/slot 변경0·445 actual 배포0이다.

다음 P1-O3 필수 작업은 original **launch-fence/physical-release producer**, deadline 종료 뒤의 독립 사실,
original 중앙 적격 심사와 trusted 공식 설치 연결이다. handles 없는 미커밋 Close는 별도 독립 증거 없으면 Unknown을 유지한다.
이어 공식 최신 제품/node rollout·현재 UID/권한/영향 확인→same 적격 LWS/GPU/전체 반환/비영 중앙 정산·멀티노드
→same P2 offline TLS/분리 DB/migrate-owner bootstrap-check/API·CLI·worker→P3 복구/운영/RC·최종 전체 회귀다.
같은 승인 host 조합은 반복 승인하지 않으며 NET 권한/민감 목적지 확대를 추정하지 않는다. 첫 배포판은 아직 미완료다.
