# GSP 원래 S1 진단 원문의 기존 observation relay 연결

2026-10-19 KST·v0.740·schema062 유지. P1-O3/R2의 로컬 구현 증분이다.
[이전 owned loader](gsp-owned-origin-loader.md)의 실제 ARM/공식 actor 수용과 구분한다.

## 계약과 신뢰 경계

기존 observation source·등록 revision/digest·서명 domain·outbox·중앙 불변 raw/receipt·archive·head/ACK를 재사용한다. 새 source/key/table/journal/회계기나 HTTP endpoint는 만들지 않는다. 기존 `nri-observation-v2/runtime_events` source가 추가 형식의 **진단 전달자**가 될 뿐 물리 권한을 얻지 않는다. source revision·epoch·자격의 현재성은 기존 중앙 인증에서 매 요청 재검사한다.

`gsp-diagnostic-projection-v1/NativeDiagnostic`는 NRI callback과 별개인 닫힌 형식이다. Configure/Synchronize/Create 등을 꾸미지 않는다. 원래 capture epoch UUID를 session ID로 쓰며 세션당 최대6개 Begin→Ready→Read→Raw→End→Cleanup을 공유 진단 상태기로 검증한다. 실패 End는 Ready/Raw가 없는 원래 실패 경로도 허용하지만 누락된 읽기나 원문을 창작하지 않는다. wire 보존/회계/release/execution은 false다.

각 배치는 원래 pod UID·native scope·공개 journal key·원래 서명 record를 그대로 보존한다. cluster/node/boot와 기존 source 등록·pod allowlist를 대조하고, 내부 서명/record ID/payload hash·raw hash/정확 길이·link/counter·인과 순서·중복·native sequence를 검사한다. 같은 인접 native sequence의 previous hash도 대조한다. 다른 S1 event가 사이에 끼면 진단 투영에 포함하지 않으며 `native_history_complete=false`다. 시간·순번·관측 번호로 실행 권한이나 generation을 만들지 않는다.

공급된 native 공개 키의 유효 서명과, 중앙에서 인증한 observer 송신자는 **원래 native 키의 독립적인 신뢰 인증이 아니다**. 따라서 `native_key_attested=false`, `native_history_complete=false`, `physical_authority=false`와 기존 native의 전체 false flags를 강제한다. Begin의 Open/Ready digest는 원래 전체 custody preimage를 전달·인증한 것으로 해석하지 않는다. frame은 기존 최대112+112 또는96+96byte이며 params[]·host 주소/private map stamp·자격을 추가하지 않는다.

## 원래 S1에서 복사와 재시작

`OriginalGSPObservationPublisher`는 정확한 기존 raw recorder와 기존 signer가 있는 `ObservationOutbox` 객체만 받는다. fork PID를 lock 전에 거절하고 원래 owner metadata→authority mutex 아래 전체 S1 서명 replay를 수행한다. 이미 커밋된 GSP records만 복사하며 새 epoch/timestamp·kernel sample·current 권한을 만들지 않는다. custody가 소실돼도 보존 원문 전달은 가능하되 관측을 재개하지 않는다. 원래 journal/target·등록 변경이나 outbox prefix 불일치는 확장 전에 거절한다. 기존 NRI session은 덮어쓰지 않는다.

원문 COMMIT→outbox COMMIT 이후 응답이 없어도 같은 bytes만 비교·재전송한다. 전체 프로세스 재시작 뒤 기존 outbox를 `existing_only=True`로 열어 **서명키 없이** 기존 envelope만 재전송한다. 원래 S1에서 아직 outbox로 복사하지 못한 원문의 전체 owner-loss 후 읽기 전용 recovery 연결은 이번 내부 publisher로 해결했다고 하지 않는다. 기존 authenticated remote의 lookup-before-retry·immutable ACK·원격 rollback quarantine·archive read-back/witness 규칙을 그대로 사용한다. Hot descriptor 조회는 ArchiveVerified 원문 회독이나 내구 witness와 다르다.

## 중앙 head·현재성·회계

하나의 transport session은 NRI/GSP schema를 바꿀 수 없다. seq1 이전에 out-of-order 배치가 먼저 저장돼도 혼용은 Conflict로 보존하고 head를 진전시키지 않는다. 중앙 source lock/원자 transaction 아래 한정 prefix를 재검증한다. 잘못된 인과 순서·변조는 raw/Conflict 이력으로 남기며 기존 receipt를 고치지 않는다. 새 내부 서명 오류는 422로 거절하며 처리되지 않은 500으로 노출하지 않는다.

진단 Cleanup 이후 transport phase Closed는 **지역 진단 전송 종료**일 뿐 NRI Gap·GPU end·fence가 아니다. 기존 review의 node/event 현재성은 Unknown, allocation generation은 미확정이다. GSP 배치는 NRI synchronized readiness나 사용자 LWS의 pod/container 관측 link를 만족하지 못한다. 기존 usage/release·원장·Credit·예약·quota 경로를 건드리지 않는다. API404/exit/누락/timeout·복사 일치·누락0·ACK·archive·Cleanup을 physical authority로 승격하지 않는다.

## 실제 수용과 다음 작업

최종 **15파일504수집/실행/통과·신규96 포함·실패/오류/skip0·warning31·21명령 actual exit0**이다. 전체 **693파일22210수집만·최신 전수 실행0**이며 이전 통과를 옮기지 않는다. [봉인 검증 기록](../evidence/gsp-observation-relay-2026-10-19.json), private `audit-result.json`의0e4571 exit0으로 JUnit/88원문 참조/source1736 전후·이전1728불변/3보정/신규5·보존45와 기존 native 재생60조건의 정확한 상태/거절 동등성을 대조했다.

초기 계약 unit77통과/2실패에서 내부 native 서명 예외가 기존 API의 ValueError 거절 경로로 정규화되지 않음을 발견해 보정하고 실제 API422 시험을 추가했다. stage159통과/1실패/2 teardown 오류는 TEST archive store 미설정·Hot을 내구 witness로 기대한 오류·주입 fault의 patch 수명 때문이었다. TEST를 보정했고 중간/초기 통과·실패 원문은 보존하되 최종 수에 더하지 않는다. 새 PID guard 시험은 PID 대체를 사용하며 기존 raw 회귀의 실제 fork 시험과 구분한다.

로컬 실제 crypto/SQLite·새 `/tmp` PostgreSQL/API·불변 ACK/archive 시험과, 합성 kernel/sensor 입력은 구별한다. 실제 Spark/클러스터/host/GPU·중앙 제품 정산/Unknown/source196/DB35는 이번에 조회·변경하지 않는다. SQL001..062·uv.lock·원본11문서/보존45를 유지한다. 최종 시험 수와 raw 근거는 status·별도 증거 기록을 따른다.

다음 P1-O3/R2는 원래 FD-only actor의 rendezvous와 caller의 S1 custody를 분리한 공식 설치 연결, 미복사 S1의 읽기 전용 recovery, 기존 source 전달의 실제 설치 적격화다. actor mailbox에 authority lock/서명 callback을 옮겨 deadlock을 만들지 않는다. 실제 직전 동일 node/boot/module/helper/workload·권한·고빈도 OS-copy/cgroup/112byte/control RUN 영향을 승인 범위와 대조한다. 완료한 V6 전달/추가4hook·OS·과거 전수 반복과 notrace/protection 우회는 하지 않는다.

이어 같은 사용자GPU/LWS·원래 source/S1·독립 whole allocation/end/fence/host FD-VMA·기존 중앙 **비영** usage/release/원장/Credit·지원 다중노드 결과/진척·ETA/중지/drain→동일 설치P2 offline/TLS/분리DB/migrate→DB-owner bootstrap→check/API·CLI·worker/제한 자격·복구→고정P3 장애/경쟁/upgrade/민감 backup·restore/source 철회/RPO·RTO/runbook/RC다. 최신 source 고정 전수·새 payload/같은 설치 수용이 남고 첫 배포판은 아직 미완료다. 선택 기능을 늘리지 않는다.
