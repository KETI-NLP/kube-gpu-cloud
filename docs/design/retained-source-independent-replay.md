# 보존된 원래 source outbox의 독립 재전송

기준 `1d4af00d` / v0.829 후속 / schema064. [검증](../evidence/retained-source-independent-replay-2026-10-29.json). 이번은 **이미 원래 outbox에 내구화된 signed 원문**의 전송이다. native FD/creator/S1을 재구성하거나 원래 native journal에서 누락된 Close/fact를 새로 생산하지 않는다. 기존 source·outbox·중앙 relay/ACK를 재사용하며 새 source/epoch/session·회계기·SQL은 없다.

## 확인한 공백과 공식 경로

allocation source CLI는 status/registration 검사만 제공해, 원래 생산자와 native 사본을 잃은 뒤 원문 outbox만 재전송하려면 일반 relay 또는 native journal을 요구하는 copy 경로에 의존했다. release source는 독립 flush가 있었으나 로컬 custody 검사를 전체 flush 바깥에서만 수행해, 중간 GET/POST 동안 key가 바뀌어도 후속 POST/ACK가 기록될 수 있었다. allocation의 미구현 flush3개와 release3종×RPC3지점의 ACK/current 공백9개, 총12실패로 재현했다.

두 source에 같은 제한된 재전송 helper를 연결했다. 기존 설치자가 남긴 **원래 pinned private source declaration**을 사용한다. 새 source 설정·원문을 만들어 과거 이력을 소급 증명하지 않는다.

```text
python -m gpu_platform_agent.runtime_allocation_source --source ORIGINAL_PRIVATE_CONFIG --flush
python -m gpu_platform_agent.runtime_release_source --source ORIGINAL_PRIVATE_CONFIG --flush
```

allocation의 `--flush`와 `--check-registration`은 상호 배타적이며 기본 status는 전송하지 않는다. 기존 입력 profile/필드·source registration/key/token/CA·directory/DB pin·create=False를 유지한다. 새 helper는 정확한 기존 source 클래스만 허용하며 caller callback/provider를 받지 않는다. `-m`의 `__main__` 클래스 중복 로드가 이 검사를 거절하던 실제 CLI4실패를 확인하고, 타입 검사 완화 대신 정규 모듈 main으로 위임했다.

## 원문·현재성·경쟁 경계

재전송 시작 시 기존 outbox의 signed rows와 envelope를 검증·고정한다. 허용 RPC는 기존 registration/catalog/session/receipt 조회와 해당 domain의 원래 envelope 전송뿐이다. 각 RPC 전후 같은 source/원래 row prefix·파일·key/token/registration·연결 정책을 재검사하며, 전송 envelope는 고정된 원래 envelope와 정확히 같아야 한다. 유효하게 서명됐어도 보존 목록에 없는 새 row나 다른 domain 전송은 거절한다. 네트워크 응답을 잃거나 POST 수락 뒤 현재성이 달라지면 ACK를 추정하지 않고, 원문을 유지해 다음 원래 receipt 조회로 재개한다.

동시에 새 원문이 추가돼 고정 목록이 바뀌면 이번 전송은 거절된다. 새 source/승인 hash로 우회하거나 원래 생산자를 취소하지 않는다. 동일 source 객체의 replay/close는 RLock으로 직렬화하며 fork는 상속 mutex 전에 PID 검사로 거절한다. 기존 native writer의 cooperating metadata/lease 직렬화 계약은 유지한다. 이 mutex를 모든 프로세스의 global lease나 악의적 Root/직접 SQL에 대한 잠금으로 주장하지 않는다. SQLite transaction을 network IO 전체에 걸어 두지 않는다. 다른 객체/프로세스의 경쟁은 기존 중앙 멱등성·receipt/ACK/CAS 검사를 유지하며 실패 시 같은 이력으로 재조회한다.

기존 lookup-before-retry·현재 source 등록 재검사·중앙 head/receipt 비교·quarantine를 사용한다. 과거 timestamp를 바꾸거나 새 관측/종료 시각을 만들지 않는다. Open만 보존됐으면 Open만 전송하며, Close/fact·물리 반환·전체 재실행 차단·Credit 해제를 추정하지 않는다. 결과의 execution/accounting/release 및 추가 physical/settlement 권위는 false다.

## 원래 native 복구와의 구분

이미 outbox에 복사된 원문에는 살아 있는 부모·native FD/journal을 요구하지 않는다. 반대로 **native journal→source outbox 복사**는 기존 `RuntimeAllocationRawRecovery`/`RuntimeReleaseRawRecovery`의 원래 signed prefix·writer lock·committed Close/fact 조건을 그대로 요구한다. 원래 부모 port를 사용할 때의 구체적인 custody 검사도 유지한다. 이번 전송 경로를 missing native 원문/FD의 대체 권위로 사용하지 않는다. 독립 FD 보존자·막힌 native IO·전체 host 장애 수용은 아직 아니다.

## 실제 시험·공급

같은4436파일 SHA의 관련 **10전체파일481수집/481실행/481통과(신규58)**다. 중복 없는306+175·실패/오류/skip0·경고4·JUnit 합885.518초이며 병렬 wall time이 아니다. 각 정확한 collection/JUnit과 source 전후 SHA를 대조했다. DB는 새/tmp PostgreSQL만 사용하고 teardown 후 pidfile0이다. 전체 프로젝트 수집/회귀·실제 GPU 시험0이다.

4개 domain(allocation·physical_release·launch_fence·independent_deadline)의 파일/서명/SQLite·32경쟁·close drain·fork 음성·각 RPC 현재성·prefix 변경·미보존 envelope/타 domain 거절을 검증했다. 실제 자기 CPU storage writer의 BEGIN IMMEDIATE 대기 중 SIGKILL→별도 공식 CLI→고정 CA/hostname/connect-address의 로컬 TLS→실제 API/새PG 수락 후 socket 응답 유실→새 CLI receipt lookup/ACK·중복 POST0→현재 source 철회 거절을 수용했다. 원래 rows는 동일하고 ledger/usage_intervals의 **행 수 불변**을 확인했다. 전체 Credit/DB 행 내용 불변 또는 실제 allocation/fence·GPU·비영 정산 검증으로 확대하지 않는다. source/native 권위 양성은 TEST이며 별도 unresolved native TEST 파일도 변경하지 않았다.

진단 baseline12실패·초기143통과·확장41중37통과/4실패·entry 보정12중8통과/4실패·TLS 진단1실패·API 결속4통과(총213실행)는 최종481에 가산하지 않는다. TLS POST503 진단은 TEST 원문이 SQL059/060의 실제 serving_groups FK와 연결되지 않은 원인이었다. 원문 생성/서명 전에 기존 로컬 API 사용자 여정으로 만든 group/attempt에 결속했다. 기존 signed 원문 수정·임의 SQL·FK/인가 검사 완화는 없다. 감사85참조에 초기 실패를 보존한다.

lint/format4/type3·diff/design·SQL001..064/uv.lock/원본11/동결45·기존 TEST 본문을 보존했다. `/tmp` 공간 확보는 사용자가 없는 종료된 과거 TEST ELF2개/각15,308,675bytes를 보존 볼륨으로 해시/bytes/owner/mode 대조 이동한 것뿐이다. 원문/SQLite/socket/현재 fixture 이동·삭제0이며 mapping은 비공개 감사에 보존한다. inode/실행 권위 보존으로 주장하지 않는다.

개발 payload는 **911 / 8125e3bb2b4424455f16a640057c873ca43199603d6e0596f3ab095ec7a2479a**, agent 기존2+신규1모듈·미공급이다. 기존 실제 ARM b0b5/중앙317은 이전 이력이며 이번 cluster/host/GPU/서비스/DB/source/Unknown/Credit 실제 조회·변경과 보존35DB 접근0이다.

## 다음 필수 개발·시험

완료된 source outbox 재전송과 open inventory 정리를 반복하지 않는다. outbox에 아직 복사되지 않은 원문, 원래 native FD·생산자 전체 소실의 독립 보존/제어·막힌 IO/전체 host 복구와 적격 실제 allocation/end/fence가 남는다. 같은 실행 P1 source/S1/Raw/archive/headACK 유실·재전송/재시작/current 및 기존 중앙 비영 GPU/LWS/지원 다중노드 정산→동일 설치 P2 사용자 여정→P3 배포/장애/복구·고정RC·최종 전체 회귀를 완결해야 한다. 다음 필요한 후보 공급에는 미공급 package/script 보정을 함께 고정한다. 완료 중지/같은 설치·Rancher 이동·선택 기능으로 대신하지 않으며 첫 배포판 미완료다.
