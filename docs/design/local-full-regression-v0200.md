# v0.200 최신 소스 전체 로컬 회귀

2026-09-27 KST. [현재 상태](status.md),
[검증 기록](../evidence/local-full-regression-v0200-2026-09-27.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 범위와 분할

v0.199까지의 동일 설치·사용자/회계·복구·disposition 경로를 포함한 현재 소스 전체를 P3-RC 로컬
회귀로 실행했다. pytest는 247개 Python 파일에서 245개 테스트 파일·4,867건을 수집했다. 테스트 파일을
case 수 내림차순으로 정렬하고 그 시점에 누적 case 수가 가장 작은 shard에 차례로 배치해
1,217·1,217·1,217·1,216건의 비중복 네 shard를 만들었다. 파일 중복은 0이고 각 pytest process는
자기 새 `/tmp` PostgreSQL·Unix socket·loopback fixture만 사용했다.

보존35DB를 시작하거나 migrate하지 않았고 실제 cluster/host/managed DB/GPU, production accounting과
credential에는 접촉하지 않았다. 제품 코드·schema061·SQL001..061·`uv.lock`은 변경하지 않았다.

## 제한된 최초 실행과 최종 재실행

최초 sandbox 실행은 4,867건을 모두 종료했지만 Unix socket bind와 localhost transport가
`Operation not permitted`로 거절되고 임시 PostgreSQL `pg_ctl`도 시작하지 못했다. 합계는 2,820통과,
65실패, setup error 1,982건이었다. 이는 제품 판정으로 사용하지 않았으며 네 log/JUnit을 별도 보존했다.

같은 shard 목록을 보존 DB·cluster 접근 없이 sandbox 밖에서 다시 실행했다. 최종 결과는 shard별
1,217·1,217·1,217·1,216건, 합계 **4,867/4,867 통과**, 실패·오류·건너뜀 0이다. 각 shard의 기존
Starlette/httpx·AnyIO deprecation 경고 2개는 남아 있다. 제품 수정이나 allowlist 확대는 없었다.

## 정적·패키지 검증과 경계

Ruff, format 760파일, mypy 431 source, compileall, OpenAPI, design check, PodResources/NRI proto와
offline lock 57 packages가 통과했다. 현재 소스에서 제품 wheel 7개를 offline으로 다시 만들고 내부
503개 Python/SQL/proto/data 원문이 source tree와 바이트 단위로 같음을 확인했다.

CI의 Go checkpoint/NRI 독립 oracle은 이 개발 호스트에 `go` 실행 파일이 없어 빌드하지 못했다
(`exit 127`). proto descriptor와 전체 Python 회귀 통과를 Go wire 상호운용 통과로 바꾸어 표시하지 않는다.
Go toolchain이 있는 CI 또는 수용 host에서 두 oracle을 다시 실행해야 한다.

이는 최신 소스의 clean 로컬 회귀 근거이지 실제 P1/P2/P3 운영 수용은 아니다. 다음 티켓은 새 합성 기능이
아니라 전용 격리 target·현재 source/fence credential·managed DB/private authority를 고정한
P1-O3/P1-V1 동일 LWS 실행과 기존 settlement 수용이다. 이어 P1-V2 실제 GPU, 같은 배포의 P2 사용자 여정,
P3 host/managed DB 배포·복원 수용 및 Go oracle/원격 CI를 완료한다.
