# v0.234 전체 로컬 회귀와 정적 gate 보정

2026-09-28 KST. [현재 상태](status.md),
[검증 기록](../evidence/local-full-regression-static-repair-v0234-2026-09-28.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 범위

v0.233 문서 commit `47c0cab`의 전체 Python 시험을 수집했다. 261개 고유 테스트 파일에서
5,157건이 수집됐고, 파일별 case 수를 큰 순서로 네 shard의 현재 최소 합계에 배치했다. shard
간 파일 중복은 0이고 합집합은 261개다. 각 pytest process는 자기 새 `/tmp/gputest-*`
PostgreSQL·Unix socket·loopback fixture만 사용했다. 보존35DB, managed DB, cluster, host,
GPU와 중앙 회계에는 접촉하지 않았다.

| shard | 파일 | 수집/통과 | 실패/오류/건너뜀 | 경고 | pytest 시간 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 66 | 1,290/1,290 | 0/0/0 | 2 | 2,323.001초 |
| 2 | 65 | 1,289/1,289 | 0/0/0 | 2 | 2,313.279초 |
| 3 | 65 | 1,289/1,289 | 0/0/0 | 2 | 2,768.607초 |
| 4 | 65 | 1,289/1,289 | 0/0/0 | 2 | 2,687.990초 |

합계 **5,157/5,157 통과**, 실패·오류·건너뜀 0이다. 병렬 wall time은 가장 느린 shard의
process 시간 2,773초이며 종료 뒤 pytest, 실제 `postgres` process와 `/tmp/gputest-*`
directory는 모두 0이었다. 경고는 각 process의 기존 Starlette/httpx와 AnyIO deprecation
두 건이다.

## 정적 gate에서 찾은 결함과 보정

전체 실행 뒤 current tree에 정적 gate를 적용해 두 종류를 확인했다.

- `nri_identity.py` 한 곳이 current Ruff formatter와 달랐다.
- agent 세 파일의 `from gpu_platform_evidence import <submodule>`가 runtime에는 동작하지만
  mypy package 공개 속성으로 해석되지 않아 4개 `attr-defined` 오류를 냈다.

formatter 결과를 적용하고 agent import를 명시적인
`import gpu_platform_evidence.<submodule> as ...`로 바꿨다. 관측 계약, wire, journal,
authority 또는 회계 동작은 바꾸지 않는다. 보정 뒤 Ruff check와 format 793파일, mypy
435 source, compileall, OpenAPI, PodResources와 NRI proto가 통과했다. 영향 범위의
device/checkpoint/NRI identity 시험은 **179/179 통과**했다.

5,157건 전체 실행은 이 네 파일 보정 직전 `47c0cab` tree의 결과이고, 보정 뒤에는 영향 범위
179건을 재실행했다. 둘을 합쳐 5,336건의 서로 다른 전체 시험이라고 세지 않으며, 보정 뒤
current tree에서 5,157건 전체를 다시 실행했다고도 표시하지 않는다.

## 판정과 다음 단계

v0.233까지 누적된 제품 동작은 전체 로컬 회귀를 통과했고, 그 실행에서 드러난 정적 gate
결함은 영향 회귀와 함께 보정했다. 이 결과는 actual NRI session, allocation/fence, GPU,
managed DB, pilot host 또는 원격 CI 수용이 아니다. API404·Pod terminal·관측 누락을 물리
반환이나 정산 권한으로 해석하지 않는다.

다음 필수 actual gate는 fresh NRI source signing private key를 exact system namespace
Secret으로 전송하고 reviewed 7객체를 실행하는 구체 승인이다. 승인 뒤 another fresh
LWS/source로 Configure/Synchronize, 독립 same-inode restore, raw/head/ACK와
Gap/replay/restart를 기존 중앙 settlement에 연결한다. 그 전에는 P1-O3/V1/V2를 actual
완료로 올리지 않는다.
