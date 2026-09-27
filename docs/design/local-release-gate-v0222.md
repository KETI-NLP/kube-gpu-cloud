# v0.222 현재 소스 로컬 release gate

2026-09-28 KST. [현재 상태](status.md),
[검증 기록](../evidence/local-release-gate-v0222-2026-09-28.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 범위

현재 `0047f47` source tree를 GitHub `checks.yml`의 Python 정적·생성물 계약과 동일한 로컬 도구로
재검사하고, lock만 사용하는 완전 offline 제품 wheel build를 수행했다. 마지막 전체 회귀
v0.219의 기준 `faad2e6` 이후 product/test/workflow 경로 변경은 0이고 문서만 변경됐다. 따라서
이번 gate는 v0.219의 **5,069/5,069** 전체 실행, v0.221의 offline Go oracle과 현재 정적·패키지
검사를 연결한다.

이 결과는 원격 CI runner 실행이나 실제 cluster/host/managed DB/GPU 수용이 아니다. 저장소에는
Git remote가 구성되어 있지 않아 원격 CI를 실행하거나 결과를 조회하지 않았다. H200은 이 로컬
gate에 필요하지 않으며, 현재 pilot의 일반 NVIDIA GPU 수용과 H200 전용 driver/NCCL·메모리·성능
수용을 구분한다.

## 정적·생성물 검사

Python3.12.10, Ruff0.15.22, mypy1.20.2, uv0.12.15의 현재 `.venv`를 사용했다.

- Ruff lint 통과, format 783파일 통과
- package 7개 source root의 mypy 433 source 통과
- `compileall` 통과
- OpenAPI, PodResources proto, NRI proto가 current
- design check `requirement_rows=268`, `handoff_hashes=11`, `local_links=2870`, fence balanced
- `uv lock --check --offline` 57 package 통과

제품 코드·SQL001..061·schema061·`uv.lock`은 수정하지 않았고 기존35DB를 시작하거나 접촉하지
않았다. `/tmp/gputest-*` 잔존 process/directory도 0이었다.

## offline wheel 검증

`uv build --all-packages --wheel --offline`으로 새 mode0700 `/tmp` directory에 제품 wheel 7개를
만들었다. 각 archive의 압축 무결성을 확인하고 dist-info를 제외한 payload를 package별 `src`
원문과 일대일로 비교했다. agent83, cli17, client6, contracts25, evidence32, server334,
training-sdk8, 합계 **505/505개**가 source와 바이트 단위로 일치했다. source 쪽 누락·wheel 쪽
추가 payload는 없었다.

첫 비교 명령은 마지막 package path를 `training_sdk`로 잘못 적어 그 wheel 비교 전에 종료됐다.
이는 build나 product failure가 아니며 실제 경로 `training-sdk`로 고친 뒤 마지막8개와 전체
합계505를 확인했다. wheel SHA256과 크기는 evidence JSON에 고정했고 검증 뒤 build/추출 임시
directory를 모두 삭제한다.

## 판정과 다음 단계

현재 local release gate는 통과했다. 정확한 결합 근거는 다음과 같다.

- v0.219: 전체 pytest 5,069/5,069, 실패·오류·건너뜀0, 새 `/tmp` PostgreSQL만 사용
- v0.221: checkpoint vector32/32와 NRI callbacks10/projection9의 offline Go wire oracle
- v0.222: 현재 tree 정적·생성물·lock·wheel505 원문 일치

이는 P1/P2/P3 live 또는 release candidate 완료 판정이 아니다. 다음 필수 실행은 unrelated Rancher
machine credential 회전 확인과 exact Secret delivery/containerd import 범위 승인 뒤 fresh credential로
actual dry-run→import→node ref/content→no-hostPath smoke→known UID cleanup을 수행하는 것이다. 이어
새 LWS/source/socket lease를 기존 중앙 settlement·원장·Credit과 연결하고 현재 보유 GPU로 P1-V2를
수용한다. 실제 pilot host/managed DB P2/P3와 원격 CI는 각각 해당 target과 remote가 준비된 뒤 별도
증거로 완료한다.
