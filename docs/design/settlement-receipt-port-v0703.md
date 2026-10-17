# v0.703 — 정산 영수증 포트 경계와 직접 참조 목록

기준 `e93fdf9bb84a841efccec7efc336ca91707e6379` / DB schema062. 같은 Git 저장소의 `codex/receipt-port-v0703` 분리 작업트리에서 구현했다. 원래 `main`의 source1707·HEAD·깨끗한 상태를 유지하므로, 실행 중인 원전수의 소스를 바꾸거나 결과를 새 소스의 결과로 재사용하지 않는다. 원전수 종료·실패 대조 후에만 통합한다. 신규 저장소·클러스터·회계기는 만들지 않았다.

## 수정 계약

애플리케이션의 정산 영수증 조회가 PostgreSQL 어댑터를 직접 import하고 `u.conn`을 전달하던 경계를 보정했다. 기존 `ServingMeteringRepository`에 `current_receipt` 한 메서드를 선언하고, 애플리케이션은 현재 인증·권한·원래 바인딩 심사를 마친 같은 UoW의 `u.serving_metering`을 호출한다. PostgreSQL 구현은 자신의 기존 `self.c`로 **원래 reconciler 한 개를 그대로** 호출한다.

기존 reconciler의 source/session/head·불변 이력·현재 권한·종료 실행·원장/Credit 재계산·감사 검증 코드는 변경하거나 복제하지 않았다. 새 연결·트랜잭션·상태 권위·회계기·정산 효과를 추가하지 않았고, 응답의 물리 반환/실행 권한 상한은 그대로 false다. 원래 거절과 제어 예외도 같은 객체로 전파한다.

- [애플리케이션](../../packages/server/src/gpu_platform/application/runtime_permissions.py)
- [기존 repository 구현](../../packages/server/src/gpu_platform/adapters/postgres/serving_metering.py)과 [포트](../../packages/server/src/gpu_platform/modules/serving/ports.py)
- [변경 없는 기존 reconciler](../../packages/server/src/gpu_platform/adapters/postgres/runtime_settlement_receipt.py)

S1 archive 검사는 scanner나 허용 조건을 넓히지 않고 TEST의 정확한 직접 참조 목록만 7→10으로 갱신했다. 기존 `runtime_kubelet_frontend`, `runtime_kubelet_manager`, `runtime_rm_dmabuf_recipient`의 총1127줄·고정 자식 실행·원래 FD/pidfd·현재 권한·정리 범위를 검토했다. 파일별 상대경로와 `subprocess` import만 가산했으며 wildcard는 없다. 문자열에 포함된 bootstrap·동적/native 전이의 도달성은 미입증이고, 이 어휘적 직접 참조 목록은 CVE clearance·설치 승인·allocation/fence/반환 권위가 아니다.

## 실패·경쟁·재시작 검증

신규7건은 기존 연결·인자·결과 객체 동일성, 기존 reconciler 단회 호출, ValueError/Problem/KeyboardInterrupt의 같은 객체 전파를 검사한다. 새 `/tmp` PostgreSQL 통합 시험은 애플리케이션의 raw `conn` 접근을 거절하는 UoW 대역 아래 실제 repository 연결이 원래 연결인지 확인한다. 두 원래 rank의 TEST 정산 영수증·현재 운영자 철회·기존 validator 거절과 중앙 원장/예약/Credit/감사 테이블 무변경을 검증한다. fixture의 비영 사용량은 실제 사용자 GPU 정산 수용이 아니다.

관련16파일은 경계·참조 목록8건을 먼저 실행한 뒤 영수증/권한/bridge/원장 소비자를 검사했다. 기존32개 동시 조회·새 서비스 재시작·source/권한/head 변경·원격 응답 유실 시험도 포함한다. 최종 실제 소스 **360 수집/360 call 실행/360 종료/360 통과·신규7·실패/오류/skip0**이며, 비중복4묶음의 실제 coordinator exit0과 원래 collection/report/JUnit 식별자 일치를 확인했다. source1709 전후SHA·기존1703 불변이다. private 후보11통과·이전 소스의 통과·환경 오류 시도의 통과를 합산하지 않는다.

정적14개 관문은 실제 source1709에서 통과했고 mypy680 오류0이다. 새 전체679파일21475개는 **수집만 완료·새 소스 전수 실행/통과0**이며, 원래21468개 case 집합을 보존하고 신규7개만 가산했음을 대조했다. 실제 결과와 원문 SHA는 [증거](../evidence/settlement-receipt-port-v0703-2026-10-17.json)에 둔다.

## 환경 오류와 원래 전수 보존

첫 분리 작업트리 시험은 제한 환경의 Unix 소켓 bind 거부로 PostgreSQL이 기동하지 못했다. 실제360수집/135call/360종료/135통과/225setup오류·coordinator exit1과 원문을 보존한다. 새 `/tmp` 독립 진단에서도 `Operation not permitted`를 재현했고 서버는 종료됐다. 해당135통과는 후속 결과에 합산하지 않는다. 오류 단계에서 call이 없음을 후속 집계기가 구분하도록 수정했으며 제품 시험 조건을 변경한 것은 아니다.

Go build의 VCS 조회 실패는 호스트 실행에서도 재현되어 제한 환경만의 문제라는 초기 가설을 폐기했다. 실제 Go1.25.0 소스는 `.git` 디렉터리만 탐지해 linked worktree의 `.git` 파일 대신 상위 `/tmp`를 선택했다. 같은 작업트리의 `GIT_DIR`/`GIT_WORK_TREE`를 명시한 뒤14개 관문을 모두 통과했다. VCS stamping을 끄지 않았고 두 oracle의 build 정보에서 기준 revision과 `vcs.modified=true`를 확인했다. 첫 두 정적 시도의11번째 관문 실패도 보존한다.

원래 전수의 첫 계측기는 TEST가 바꾼 `os.open`과 `module.os.open`에 영향을 받아 두 묶음에서 INTERNALERROR가 났다. 같은 결함이 예정된 다른6묶음은 원래 pidfd 신원 확인 후 명시적으로 중단했고, 모든 첫 시도 부분 결과는 제외했다. 원본76파일 SHA를 보존한 수정 계측기로 원래8개 선택·순서를 다시 실행 중이다. 수정 계측기는 원래 open/write/close 수명을 유지하고 원래4개 pytest hook의 AST를 보존한다. 관측 만료 때문의 재시작은 없다.

현재 원전수에서 패키지 import 경계와 직접 참조 목록 두 실패를 확인했으며, 나머지 실행은 계속 보존한다. 과거 CPU publication/RPC bootstrap 실패의 역사적 원인은 이번 통과로 소급 해소하지 않는다. 원전수의 두 orphan `/tmp` fixture DB는 정확한 소유권·원래 실행 종료·현재 client 부재 확인 후 smart stop했고 데이터는 보존했다. 보존35DB와 기존 다른 DB는 접촉하지 않았다.

## 닫힌 검토

실제 review coordinator exit0·10개 검토 관문·source1709 SHA·정확한 변경16경로·새 private 참조138개와 이전 v702 참조·원본11/main 동결45 보존을 확인했다. 비밀 패턴 검사와 신규 시험의 억제 추가 없음도 확인했다. 닫힌 검토 원문은 증거의 `closed_review`에 기록한다. 이는 새 소스 전수나 실제 GPU/정산/첫 배포판 수용이 아니다.

## 실제 수용·남은 조건

이번은 LOCAL/TEST·분리 작업트리 수정이다. 실제 제품 image690/마지막 실제 수용694·후보697 철회를 유지하며 새 후보 승격·공급·배포·host hook·GPU·실제 사용자 비영 정산은0이다. SQL001..062·uv.lock·원본11·main의 동결45·native·역사 서명 원문·기존 dump·Unknown/예약/Credit/slot/oldGap을 보존한다.

다음 **CI/P1-O3:** 관련 검증과 검토·분리 branch 커밋을 마친 뒤 원전수의 실제 종료 결과를 대조하고 통합한다. 이후 고정된 보정 소스의 전수를 새로 실행한다. 대기 중인 전달 범위와 같은 build exporter/peer/core hook·전체 inventory/독립 current/end/fence/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 공식 사용자 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC를 완료해야 한다. 완료한 OS/설치를 반복하거나 과거 Gap/Unknown을 소급 해제하지 않는다. 첫 배포판은 미완료다.
