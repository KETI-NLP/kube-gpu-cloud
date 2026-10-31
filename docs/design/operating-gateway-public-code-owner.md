# Gateway 공개 코드와 비밀 입력의 소유자 경계 보정

2026-10-31 · 기준 f1b7343c · v0.829 후속 · schema066.
[검증 기록](../evidence/operating-gateway-public-code-owner-2026-10-31.json) ·
[기존 준비 CLI](operating-gateway-preparation-cli.md) · [실제 R2 gateway 기록](operating-r2-gateway-acceptance.md).

## 결함과 수정

offline gateway 준비 CLI가 비밀 입력뿐 아니라 고정 공개 startup 모듈에도
운영자와 같은 소유자를 요구했다. 시스템 설치나 UID mapping으로 소유자가 다른,
이미 신뢰해 import한 공개 코드까지 거절하는 불필요한 설치 장벽이다.
현재 개발 호스트에서 이미 import한 공개 Python 모듈(owner65534/operator1000·0644·single-link)을
같은 바이트/inode/권한 그대로 읽어 원래 f1 helper의 거절과 보정 helper의 성공을 대조했다.
이것은 로컬 읽기 재현이며 실제 클러스터 설치 수용은 아니다.

`_preparation_read(private=False)`의 동일 소유자 조건 한 개만 제거했다.
공개 코드의 고정 경로·regular/single-link·NOFOLLOW·크기·world-write 거절과
FD/path inode/바이트/소유자 변경 재검사는 유지한다. 읽기 권한은 OS가 적용한다.
임의 startup 경로를 새로 허용하지 않으며 이미 import한 저장소 모듈만 사용한다.
**비밀 입력은 원래 private_fd의 운영자 소유·owner0700/0600·NOFOLLOW·single-link 검사를 그대로 유지한다.**
공개 코드의 소유자도 stamp에 남아, 최초 읽기 뒤 변경되면 계속 거절한다.

AST 대조로 해당 Boolean 조건 하나 외 모든 operator 함수/class와
private_fd 구현·설치/현재 권한/UID/CAS·원래 CLI 경로가 동일함을 확인했다.
새 권한·자격·DB·관측 source·회계기·상태 권위는 만들지 않았다.

## 검증 결과와 중단한 전체 회귀의 정확한 집계

최종 관련 **7전체파일 205수집/205실행/205통과**, 실패/오류/skip/잔여 TMP PG0이다.
기존202에 다른 소유자의 공개 코드 허용/비밀 입력 거절·world-write 공개 코드 거절3개를 추가했다.
소유자 차이 unit은 metadata 정책 시험이며 OS 권한 상승을 수행하지 않는다.
실제 Python 자식 CLI·부분 작성·경쟁·inode 교체·기존 gateway/network/catalog/route 회귀를 함께 실행했다.
TLS/HTTP는 로컬, DB는 새 `/tmp` PostgreSQL, Kubernetes 양성은 TEST다.
최신 전체 **33,791은 수집만**이며 직전33,788 ID 유지+신규3 ID를 대조했다.
이번 보정 소스의 전수 통과는 아직 없다. Ruff check/format2·mypy operator1(import 추적 제외)·diff를 확인했다.

직전 f1 전체 회귀의 결과는 현재 소스 통과에 더하지 않는다.

- 첫 직렬:33,788수집/93실행·통과 뒤 같은 전체 ID를 병렬화하려고 원래 pytest 하나에 pidfd SIGINT1회.
- 첫 병렬:33,788수집/113실행/112통과/1실행기 실패. multiprocessing spawn이 private worker를 다시 실행해 progress 파일을 중복 생성했다. 제품 실패가 아니다.
- 진입점 guard 보정 뒤 병렬:33,788수집/**실제 call1005통과/실패 보고0**.
  이 공개 코드 결함을 별도로 재현해 소스 수정 전에 원래8개 pytest에 pidfd SIGINT 각1회로 종료했다.
  JUnit에는 시작만 한5개가 더 있어1010 entry였으며, **1010을 실제 실행/통과 수로 사용하지 않는다.**
  group7은 SIGINT 처리 중 pytest tmp_path의 StashKey 정리 예외로 exit1, 나머지7은 exit2였다.
  8개 모두 terminal·새 PG pidfile 잔여0·수정 전 source snapshot 동일이다. timeout이나 관측 만료 때문에 재시작한 것이 아니다.

원래 중간 결과/실패/정리 로그와 snapshot을 보존했다.
실행기 guard 보정 뒤 기존20-process callback 경쟁 시험의 setup/call/teardown 통과도 확인했다.
최종205와 과거93/112/1005 또는 자식 프로세스 수를 합산하지 않는다.
전체 재개는 같은 파일/ID를 빠짐없이 분할하고 각 묶음의 독립 TMP PG·로컬 소켓·offline cache만 사용한다.

제품933파일 SHA `3ab4e1747590dbb9fe8a0d2a55ca9aab2b5dce4323ea042ebd18a4920c4b4657`·
SQL001..066·uv.lock·원본11·동결45를 유지했다. 보존35DB는 시작/migrate하지 않았다.
실제 cluster/DB/RBAC/host/native/GPU·기존 Unknown/Credit 변경0이며 image 재빌드/import도 하지 않았다.

## 미완료와 다음

앞선 실제 R2의 scoped canonical10/이번 미사용 generic10 원래 UID 철회는
자동 안전 검토 차단·명시 범위 확인 상태 그대로이며 이번에 재시도/우회하지 않았다.
직전 실제 GET-only 재확인에서는 기존3 namespace UID·gateway2 Pod Ready/restart0·RuntimeClass UID를 유지했고,
제안 scoped10 부재/기존 generic10 UID 보존을 확인했다. 더 높은 kubeconfig가 필요한 문제가 아니다.
이 현재성 검사는 권한 부여·GPU 실행·정산 수용이 아니다.

다음은 보정 소스 고정 뒤 전체 회귀 재개와 **P1-O3/R2**의 해당 권한 정합성 연결·현재성/정확 replay,
같은 Draft/scope/gateway의 member 읽기/placement/catalog·예약 전 원래 소비자 handoff다.
실제 source/NRI/raw/archive/headACK/current/유실·재시작/GPU/LWS/TLS·운영 종료/독립 심사·
기존 비영 원자 정산/다중노드 → 동일P2 공식 사용자/worker 여정 → P3 배포·장애·복구/RC를 완료해야 한다.
새 기준/완료 gateway/image/host 준비 반복·선택 기능 추가0이며 첫 배포판은 미완료다.
