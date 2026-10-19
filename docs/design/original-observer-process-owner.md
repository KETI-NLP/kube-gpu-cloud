# v0.794 — live source 준비·원문 읽기 어댑터의 원래 프로세스 경계

기준 `36da85a`/v0.793/schema062. [봉인 검증](../evidence/original-observer-process-owner-2026-10-20.json). 기존 paired controller는 이미 PID/thread 소유자를 검사했지만, 아래 구체 어댑터들은 독립 진입 시 상속된 객체를 거절하지 않았다. 정상 paired 경로가 이미 보호된 점과 하위 어댑터의 빈틈을 구분한다. 이 결함이 과거 실제 Unknown의 원인이었다고 소급 확정하지 않는다.

## 구현과 복구 경계

`ScheduledObserverFactory`, `PreparedObservationNode`, `LivePublisherLink`, `ObserverOutboxReader`, `RuntimeReadyFilesReader`가 생성 시 원래 PID를 보유하고 **상속된 연결·SQLite/journal 잠금·private source 파일·host exec 접근 전에** 현재 PID를 확인한다. 등록 최초 요청과 같은 key의 응답 유실 복구, source 인증 조회, publisher 생성/GET-only reconcile/현재성 읽기, 원래 Ready/원문 읽기를 포함한다. worker나 서명 source를 새로 만들거나 caller의 PID 값을 권위로 받지 않는다.

Known UID의 publisher 정리는 기존처럼 live observer/healthy source/생성 권한을 다시 요구하지 않는다. 다만 상속된 원래 링크는 fork 자식이 사용할 수 없다. 독립적으로 명시 준비한 기존 lifecycle/journal 기반 복구를 막거나 원래 객체를 PID metadata로 재채택하는 기능은 아니다. thread 제한·추가 외부 승인·timer retry/restart·자동 source/epoch 갱신은 추가하지 않는다.

중앙 등록의 현재 권한·CAS·동일 멱등 key/불변 audit, 기존 source/S1·archive/head/ACK와 usage/release·원장·Credit 경로를 유지한다. 새 table/journal/상태 권위·회계기·native 권한은 없다. 원격 host reader 함수와 publisher exec payload 문자열은 이전 commit과 AST/문자열 동일하다. 새 PID는 로컬 어댑터 속성이며 source 등록/wire/서명 원문에는 넣지 않는다. 기존 정확한 비-null 검사 뒤 type narrowing과 실제 `ObservationClient` 타입 표기도 보완했다.

## 시험 범위와 실제 미수용

신규20개는 실제 **로컬 fork**를 사용하지만 constructor의 source/host/transport는 TEST다. 다섯 구체 생성자의 원래 PID를 확인하고 각 진입점의 상속 접근을 poison 처리해 PID 거절 전에 접근하면 실패한다. fork 자식은 예상한 정확한 오류로 종료하고 부모의 FIRST 상태가 보존된다. 시험 harness의 제한시간 정리는 자기 순수 TEST 자식만 대상이며 live observer나 workload의 timeout 종료 정책이 아니다.

기존 실제 LOCAL PostgreSQL/API·SQLite 시험 두 건을 보강했다. 첫 등록 전 상속된 node의 등록을 거절해 source0을 유지하고, 원래 부모는 정상 등록한다. 서버 COMMIT 뒤 응답을 잃은 경우 자식의 같은 작업 복구도 거절해 source1/request1을 유지하며, 부모의 명시 reconcile만 같은 request/key로 성공한다. 등록 source1/audit1·새 source0을 대조한다. 별도 기존 시험이 권한 철회·source drift·GET-only 생성 복구·알 수 없는 create 재POST 거절·불완전 paired Ready·live source가 없어도 가능한 Known UID 정리를 계속 검사한다. Kubernetes/Ready/host 양성은 TEST이며 실제 pilot 권위가 아니다.

이번에는 실제 클러스터/host·제품 DB·Secret·RBAC·설치·이미지·원래 observer/source/key/epoch/Raw/ACK·Unknown/Credit/slot/정산을 변경하지 않는다. v0.793의 독립 실제 Spark SCM 두 건을 이번 source의 새 실제 시험으로 가산하지 않는다. whole factory/live 제품 source/S1·사용자 GPU/LWS·독립 allocation/end/fence·비영 중앙 정산 수용은 여전히 미완료다.

## 최종 시험·실패·보존 기록

고정 source1916의 **관련10파일378수집/실행/통과·신규20·기존 API 복구2건 보강·실패/오류/skip0**, 189+189 두 cohort의 경고3+3=6이다. lint/format/type/collection/diff 정적5exit0이며 **이번 전체 수집/실행0·build/rollout0**이다. 스크립트만 변경하고 기존 원격 프로그램·패키지 소스를 유지하므로 wheel/host 재설치는 반복하지 않았다.

준비 CPU20통과는 최종 통과에 가산0이다. 초기 lint의 lambda 할당5건을 보정했다. 넓힌 타입 검사에서 기존 오류3건을 확인했으며 원래 commit을 shadow-file로 검사해 동일3건임을 대조한 뒤 실제 client 타입/동일 비-null 검사 표기만 보완했다. 기존 동적 UUID parameter 하나는 interpreter마다 ID가 달라 한 cohort가 선택 단계 exit4/실행0으로 끝났다. 종료를 확인한 실패 cohort만 현재 수집 시 같은 종류를 선택하도록 사적 runner를 보정했다. 다른 cohort는 중단하지 않았고 제품/시험 소스·기대값은 바꾸지 않았다. 각 실행의 실제 literal ID와 JUnit을 정확히 대조했으며 두 cohort 합계는 해당 한 parameter의 UUID nonce만 정규화해 최초378종과 대조했다. UUID 값을 고정하거나 다른 parameter를 생략하지 않았다.

최종 reader 실행 중 source 변경·실행 중 시험의 timeout 중단/재시작은0이다. 사적 감사기의 동적 AST assignment 해석 실패1건도 원문 문자열 상수 선택만 보정했으며 시험 결과는 바꾸지 않았다. 로컬 DB는 새 `/tmp` Unix-socket PostgreSQL만 사용·모두 정상 종료했고 보존35DB I/O0이다.

사적 root `/tmp/gp794-owner.UdV6SQE0`의 원문103·audit `8cced19c`/result `ca8157bf`를 봉인했다. 이전 v793 원문218·SQL001..062/uv.lock/원본11/동결45 bytes를 보존했다. 실제 클러스터 I/O0·자기 잔여 시험/PG0·제품/Unknown/Credit/slot 변경0이며 최신 pilot 수용이나 전수 성공으로 올리지 않는다. 검토·커밋/main clean은 같은 root의 후속 review/postcommit 기록을 따른다.

## 다음 필수 개발·시험

**P1-O3/R2-A:** 이번 PID 거절·SCM/Memory/ALL/준비 checkpoint를 반복하지 않고 원래 whole native factory의 Create·anchor·Start/exit·재시작과 live 제품 관측 source/S1을 수용한다. 전체 FD/VMA/위임·지원 inventory/지연 완료·독립 allocation/end/fence와 같은 사용자 GPU/LWS의 비영 중앙 정산/지원 다중노드가 남는다. 이어 동일 설치 P2 API/CLI/worker·제한 자격/복구 여정 → 고정 P3 운영/배포/복구/RC·안정 source 전체 회귀를 완료한다. 기존 Unknown은 적격 근거 없이 해제하거나 새 project/source로 우회하지 않는다. **첫 배포판 미완료**다.
