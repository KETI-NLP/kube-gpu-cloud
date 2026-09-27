# v0.219 최신 소스 전체 로컬 회귀

2026-09-28 KST. [현재 상태](status.md),
[검증 기록](../evidence/local-full-regression-v0219-2026-09-28.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 범위와 분할

v0.218까지의 secure-import dry-run 내구 실행기를 포함한 현재 `faad2e6` 소스 전체를 P3-RC 로컬 회귀로
실행했다. pytest는 258개 Python 파일 중 256개 테스트 파일·5,069건을 수집했다. 파일별 case 수 내림차순으로
정렬하고 당시 누적 case 수가 가장 작은 shard에 차례로 배치해 1,268·1,267·1,267·1,267건의 비중복 네 shard를
만들었다. 각 shard는 정확히 64개 파일이며 파일 중복은 0이다.

각 pytest 프로세스는 자기 새 `/tmp/gputest-*` PostgreSQL·Unix socket·loopback fixture만 사용했다. 보존35DB를
시작하거나 migrate하지 않았고 실제 cluster/host/managed DB/GPU, production accounting과 credential에는 접촉하지
않았다. SQL001..061, `uv.lock`, 원본11문서 hash와 동결 자료도 변경하지 않았다.

## 실행 결과

우선 단일 프로세스로 시작한 실행은 93건 통과 뒤 예상 완료 시간을 줄이기 위해 의도적으로 KeyboardInterrupt하고,
그 fixture 프로세스가 남지 않았음을 확인했다. 이는 제품 실패가 아니며 최종 통과 수에 포함하지 않는다. 같은 현재
수집 목록을 네 비중복 shard로 새로 실행했다.

최종 결과는 shard별 **1,268/1,268**, **1,267/1,267**, **1,267/1,267**, **1,267/1,267**, 합계
**5,069/5,069 통과**다. 실패·오류·건너뜀은 모두 0이고 각 shard에서 기존 Starlette/httpx·AnyIO deprecation
경고 2개가 반복됐다. 종료 뒤 `gputest-*` PostgreSQL 프로세스 잔존은 0이다. collection, 파일별 count, shard 목록,
JUnit은 `.local/full-regression-v0219/`에 보존하고 tracked JSON에는 각 SHA-256을 기록했다.

v0.218 이후 제품 코드가 바뀌지 않았으므로 Ruff/format783, package mypy433+신규 script1, compileall 결과는
v0.218에서 그대로 유효하다. 이번 문서 증분은 JSON parse, design/link check와 diff check를 다시 수행한다.

## 해석과 다음 gate

이는 최신 소스 전체의 clean 로컬 회귀 근거이고 실제 pilot admission/import, node image, NRI source, 사용자 LWS,
GPU, managed DB 또는 P3 운영 수용 증거가 아니다. API404·Pod 종료·합성 fixture를 물리 반환이나 fence 권한으로
승격하지 않는다. H200은 이 로컬 회귀에 필요하지 않다.

다음 필수 gate는 v0.216에서 transcript에 노출된 unrelated Rancher machine credential을 회전하고, exact Secret
delivery와 `workstation1` containerd import 범위를 명시 승인한 뒤 fresh credential/plan/attempt로 v0.218 actual
dry-run→lifecycle create→TLS/ACK→v0.214 node ref/content→v0.215 CPU smoke→known UID cleanup을 수행하는 것이다.
그 다음 새 사용자 LWS/source와 별도 socket lease로 raw/head/ACK/replay를 기존 중앙 settlement·원장·Credit에
연결하고, 현재 클러스터의 실제 GPU로 P1-V2를 수용한다.
