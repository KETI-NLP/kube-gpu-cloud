# v0.155 최신 코드 로컬 전수 회귀와 격리 복원 중단 시험

2026-09-22 KST, 기반 `b952710`, schema057. [검증 원문](../evidence/local-full-regression-current-2026-09-22.json)을 따른다.
이번 변경은 시험 경합 수정과 로컬 회귀 기록이며 제품 권한·회계·실제 배포 수용 변경이 아니다.

## 실행과 실패

현재 `tests/`의 214개 파일에서 4,394개를 수집했다. 파일별 건수를 기준으로 중복 없는
네 묶음(1,099/1,099/1,098/1,098개)을 만들고 각각 별도 새 `/tmp` PostgreSQL
fixture로 실행했다. 최초 결과는 4,393통과·1실패·0오류·0건너뜀이다. 따라서 이 최초
실행을 전수 성공으로 부르지 않는다. 세 묶음은 각각 1,099/1,099/1,098건 통과했고,
네 번째는 1,097통과·1실패였다. 두 종류의 외부 라이브러리 deprecation 경고가 각
프로세스에서 반복됐다. 같은 코드·대상으로 실패 시험을 단독 재실행했을 때도 실패했고,
또 한 번은 통과하여 시간 경합임을 확인했다.

실패는 `test_sigterm_cleans_partial_start_or_restore_and_restart_succeeds[restore]`의
주입 방식에 있었다. 시험의 0.25초 thread timer가 부하 중 5초 대체 프로세스보다
늦게 실행되면, 복원이 비어 있는 DB에서 성공 종료한 것처럼 보인 후
`schema_migrations` 감사가 실패한다. 제품 `isolated_restore_drill.py`의 권한
판정이나 복원/정리 로직은 바꾸지 않았다. 대신 대체 복원 프로세스의 첫 `poll()`에서
SIGTERM을 동기적으로 주입하고 원래 `poll`을 복구한 뒤 프로세스 정리 경로를
검증하도록 시험을 수정했다. 전체 subprocess 제한은 15초에서 30초로 늘려 임시 DB
시작·정리 지연과 잘못 섞이지 않도록 했다. 최종 변경 후 해당 파일 7건 모두
통과(45.26초; 앞선 수정본도 7/7, 53.57초)했고 Ruff
검사·형식 검사도 통과했다. 이 7건은 최초 실패 1건을 포함한다. 수정 후 네 묶음
전체를 다시 실행하지는 않았으므로, 결과는 “최초 전수 4,393/4,394 + 수정 파일
7/7”로 남긴다. 4,394개 고유 case 모두에 적어도 한 번의 통과 증거는 있다.

## 경계와 다음 단계

`scripts/check_design.py`는 요구사항 268행·원본 인계 hash 11개·로컬 링크
2,539개·fence 균형을 확인했다. 새 임시 fixture만 사용했고 보존35DB 시작·migrate,
실제 cluster/host/managed DB/GPU 접촉 또는 회계 변경은 없었다. 실행 종료 후
`/tmp/gputest-*`·`/tmp/gpurestore-*` 잔여 디렉터리는 없었다. 이는 로컬 회귀
근거이며 P1 독립 allocation/fence·물리 GPU 반환/중앙 원장·Credit 대조, P2
동일 설치 사용자 여정, P3 실제 배포·복원 수용을 닫지 않는다.

다음 필수 티켓은 승인 범위를 명시한 격리 pilot host·managed DB·registry에서
S1 이미지의 공급망/PSA/RBAC/host 영향을 대조하고, 독립 source의 실제
allocation/fence 원문부터 중앙 usage/release·원장·Credit까지 검증하는 것이다.
현재 kubeconfig의 다른 H200 context를 대체 대상으로 사용하지 않는다.
