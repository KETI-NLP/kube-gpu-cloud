# v0.224 current HEAD 전체 로컬 회귀

2026-09-28 KST. [현재 상태](status.md),
[검증 기록](../evidence/local-full-regression-v0224-2026-09-28.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 범위와 shard 무결성

v0.223의 release install verifier 수정과 package metadata 대조 시험을 포함한 current HEAD `c2c1a90`을
전체 수집했다. 258개 Python 파일, 256개 고유 테스트 파일에서 **5,070건**이 수집됐다. v0.219의
비중복 256파일 shard union과 현재 수집 파일 집합은 SHA256
`8cbe2ca4caaf149a63e6f436ede6bf6e0dd73dc432e77fc70a056d834ab46f67`로 정확히 같고 중복은 0이다.
새 시험은 기존 `test_release_install_smoke.py`에 추가됐으므로 검증된 파일 shard를 그대로 사용했다.

현재 case 분포는 1,268·1,267·1,267·1,268건이다. 네 pytest process는 각자 새 `/tmp` PostgreSQL,
Unix socket과 loopback fixture만 사용했다. 보존35DB를 시작·migrate·접촉하지 않았고 실제 cluster,
host, managed DB, GPU, production accounting에도 접촉하지 않았다.

## 실행 결과

socket 허용 환경에서 네 shard를 병렬 실행했다.

| shard | 파일 | 수집/통과 | 실패/오류/건너뜀 | 경고 | pytest 시간 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 64 | 1,268/1,268 | 0/0/0 | 2 | 2,721.24초 |
| 2 | 64 | 1,267/1,267 | 0/0/0 | 2 | 2,098.37초 |
| 3 | 64 | 1,267/1,267 | 0/0/0 | 2 | 3,049.86초 |
| 4 | 64 | 1,268/1,268 | 0/0/0 | 2 | 2,555.27초 |

합계 **5,070/5,070 통과**, 실패·오류·건너뜀 0이다. 경고는 각 process의 기존
Starlette/httpx와 AnyIO deprecation 2개다. 병렬 wall time은 가장 긴 shard 기준 약 3,053초다.
종료 뒤 `/tmp/gputest-*` process와 directory 잔존은 0이었다. collection, 파일 집합, shard 목록,
각 log와 JUnit SHA256은 evidence JSON에 기록하고 exact 임시 parent를 삭제했다.

## 판정과 다음 단계

v0.223 code/test 변경을 포함한 current-head P3 로컬 전체 회귀 gate는 통과했다. 이 결과는 실제 P1
authority·GPU, P2 pilot host/managed DB 사용자 여정, P3 live release candidate 또는 원격 CI가 아니다.
API404·Pod 종료·관측 누락·fixture 성공을 물리 GPU 반환이나 fence 권한으로 해석하지 않는다. H200은
이 로컬 gate에 필요하지 않다.

다음 필수 실행은 이전에 노출된 unrelated Rancher machine credential의 회전 확인과 exact Secret
delivery/containerd import 승인 뒤 fresh actual import→node ref/content→no-hostPath smoke→known UID
cleanup이다. 이어 새 LWS/source/socket lease를 기존 중앙 settlement·원장·Credit에 연결하고 현재 보유
GPU로 P1-V2를 수용한다. 이후 실제 pilot host/managed DB P2/P3와 원격 CI를 완료한다.
