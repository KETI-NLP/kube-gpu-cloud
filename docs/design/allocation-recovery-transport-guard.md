# Allocation 원문 복구의 원격 호출 경계 검사

기준 `4e6b50ae` / v0.829 후속 / DB schema064. [검증](../evidence/allocation-recovery-transport-guard-2026-10-29.json). P1-O3/R2의 기존 committed raw 복구 경로에서 원문·source 변경을 원격 호출 사이에 늦게 감지하던 결함을 보정했다. 새 복구기·회계기·관측 권위가 아니다.

## 원인과 변경

`RuntimeAllocationRawRecovery.flush`는 기존 source/outbox 전체 전송 앞뒤에서 원래 bootstrap/S1/source를 검사했다. outbox 자체는 자기 DB를 검사하지만 native journal·bootstrap·token은 알지 못한다. 따라서 session/receipt 조회 도중 그 입력이 바뀌면, 마지막 검사에서 거절되기 전에 snapshot 두 개를 전송할 수 있었다. POST 수락 직후 바뀐 경우에는 마지막 거절 전에 local ACK까지 기록할 수 있었다. 로컬 disposable fixture 16개에서 불필요한 후속 append를 재현했다. 이 결함을 과거 실제 health 실패의 미기록 내부 예외와 같은 원인이라고 단정하지 않는다.

기존 [release 원문 복구](../../packages/agent/src/gpu_platform_agent/runtime_release_recovery.py)의 `_CommittedRemote` 패턴을 allocation에도 적용했다. 변경은 agent 한 모듈뿐이다.

- 원래 mutex 안에서 읽은 committed state를 고정하고 registration/session/receipt/append의 고정된 다섯 RPC 전후에 같은 원문·prefix·source current 검사를 수행한다.
- append 전에 기존 allocation 서명을 검증하고, 원래 journal의 projection에 속하며 같은 session/sequence의 보존 envelope와 canonical bytes가 정확히 일치하는지 확인한다.
- 기존 outbox의 lookup-before-retry·ACK·불변 이력·충돌 처리를 그대로 호출한다. 공통 read-only journal/원래 writer flock과 기존 source 신원·token/transport pin도 유지한다.

조회 응답 뒤 원문 변경을 감지하면 다음 append에 도달하지 않는다. 이미 서버가 수락한 POST 뒤 변경을 감지하면 그 수락을 취소했다고 주장하지 않으며, local ACK와 후속 POST를 진행하지 않는다. 원문은 남기고 명시적으로 실패한다. 이후 원래 정상 입력으로 새 복구를 열었을 때 기존 receipt 조회로 재전송 중복을 피한다. 제품은 손상 파일을 복원하거나 새 source/session/시간/누락된 Close를 만들지 않는다. 시험에서의 파일 복원은 disposable TEST fixture를 다음 재개방 사례에 돌려놓는 조작일 뿐 운영 절차가 아니다.

RPC와 로컬 검사는 분산 원자 트랜잭션이 아니다. 이미 진행 중인 네트워크 작업이나 악의적인 root의 변경을 즉시 취소한다는 보장은 없으며, 후속 검사에서 발견한 불확실성을 ACK/물리 권위로 바꾸지 않는 보정이다. 등록 철회는 기존 중앙 현재성 심사가 담당한다. 원문 복사·서명·ACK 모두 allocation grant·전체 GPU backing 종료·fence·정산 권위가 아니다.

## 실제로 실행한 로컬 시험

안정된 같은 4409파일 SHA에서 관련 **7전체파일 242수집/242실행/242통과**, 신규25개다. 실패/오류/skip0·경고2·JUnit575.919초·literal collection/JUnit exact다. 별도 신규25 예비 통과는 합산하지 않았다. 새 짧은0700 `/tmp` PostgreSQL fixture만 사용했고 teardown 뒤 해당 pidfile0과 확인한 fixture 프로세스 종료를 확인했다. 전체 프로젝트 회귀는 실행하지 않았다.

신규25개는 다음을 구분한다.

- 16개: session 목록/단일 session/receipt/POST 뒤 bootstrap·동일 bytes 새 DB inode·SQLite sidecar·token 변경. read-side 변경에서는 append0, 이미 수락된 POST 뒤에서는 append1/ACK0·후속 append0이다. 원래 raw2는 유지한다.
- 2개: 실제 제품 API/저장소와 새 PG를 사용한 session 조회 뒤/POST 수락 뒤 중단. 생성 시 고정한 TEST HTTP transport로 실제 endpoint를 호출하며 실제 네트워크/TLS·클러스터 시험은 아니다. 새 복구 후 ACK2·전체 POST2·반복 delivered0·현재 등록 철회 거절·ledger/usage_intervals 행 수 불변·native journal bytes 불변을 확인한다.
- 1개: 기존 원격 receipt 조회 후 변경 시 ACK를 추측하지 않고, 재개방 후 seq2만 POST한다.
- 1개: 32회 동시 flush를 기존 mutex로 직렬화해 정확히 POST2/ACK2만 기록한다.
- 3개: 잘못된 서명·정상 서명인 다른 raw·아직 해당 outbox에 보존되지 않은 원래 raw의 append를 거절한다.
- 2개: 실제 자기 CPU 자식이 원래 signed journal/flock을 소유한 채 pipe에서 대기한다. 살아 있을 때 복구를 거절하고 자기 pidfd SIGKILL 뒤 공식 CLI로 이미 committed Close만 복사한다. Close 미기록이면 거절하며 TEST native private key 없이도 보존 원문만 사용한다. **pipe는 막힌 IO의 TEST 대역이며 실제 native IO/GPU 강제 취소·host loss 시험이 아니다.**

초기18실패 중16개는 제품 결함 재현이고2개는 TEST opener를 생성 후 교체해 기존 pin 검사에서 먼저 거절된 시험 연결 오류였다. 생성 시 연결로 바꾼 추가 API2개도 SQL059의 serving group FK에 필요한 fixture가 없어 실패했다. 최초 서명/provisioning 전에 정상 metered group/attempt를 연결해 해결했다. 제품 pin/FK/권한 gate는 완화하지 않았다. 이 초기 결과와 예비25는 최종242에 가산하지 않고 보존했다.

대상 lint/format/type·diff/design을 통과했다. 새 wrapper/import·`_guard`·`flush` 밖의 제품 AST 및 기존 시험 함수 본문은 기준과 같다. SQL001..064·uv.lock·원본11/동결45를 보존했다. [비공개 감사](../evidence/allocation-recovery-transport-guard-2026-10-29.json)의 49참조와 원래 실행 로그를 남겼다.

## 공급 수준과 다음 개발·시험

개발909 payload는 `616695aa60600bb4b402a290c294d75de2c1c43a5c86eefdf5fa7ffe14ab0f85`이며 직전 [실제 ARM b0b5](original-manager-arm-inactive-install.md)에서 allocation recovery 한 모듈만 바뀌었다. 새 wheel/캡슐/host·중앙 공급은 이번0이다. 기존 실제 ARM b0b5·중앙317을 이번 보정이 설치된 것으로 표시하지 않는다. 이번 cluster/host/GPU/source/키/Unknown/Credit/slot 변경·35DB 접근은0이며 실제 상태 재조회도 하지 않았다.

불필요했던 Ollama 정상 중지는 [별도 실제 이력](unneeded-work-and-stop-2026-10-28.md)이다. 실행 종료와 미정산 Unknown은 다르며, 그 서비스를 다시 중지하거나 Rancher를 이동할 이유로 삼지 않는다.

다음은 P1-O3/R2의 **전체 frontend 자식/host 소실·막힌 native in-flight에 대한 원래 S1/FD/Raw 내구 보존·복구의 남은 구현과 적격 실제 allocation/end/fence**다. 이번은 이미 committed Close의 전송 보정이지 그 전체 장애 복구의 완성이 아니다. 새 보정을 후보 공급에 포함하고 같은 실행 P1-O2 source/S1/Raw/archive/headACK 유실·재전송/재시작/current·기존 중앙 비영GPU/LWS/지원 다중노드 정산→동일P2 공식 여정·복구→P3/고정RC·최종 전수로 진행한다. 과거 Gap/Unknown을 승격·해제하거나 완료 설치 반복으로 대체하지 않는다. 첫 배포판 미완료다.
