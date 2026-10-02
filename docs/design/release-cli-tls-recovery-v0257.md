# 사용자 CLI의 TLS 거절과 재시작 복구 검증

2026-10-02 KST. 기준 `e9d8609`, 개발 증분 v0.257, DB schema062다.
[증거](../evidence/release-cli-tls-recovery-v0257-2026-10-02.json)를 함께 읽는다. 기존 Client가 3xx JSON을 성공으로
반환하는 결함을 실제 local TLS와 공식 CLI subprocess에서 재현하고, 2xx만 성공으로 받도록 보정했다.
사용자 CLI의 새 CA 접속·옛 CA/hostname 거절과 공식 API/worker/agent의 HTTPS 사용자 여정 및 API 재시작을
로컬 검증했다. 실제 pilot 자격/API trust 복구·전체 client custody·P2 동일 설치 수용은 여전히 남는다.
선택 기능이나 새 회계기·회복 권위·인증 서버를 추가하지 않았다. 첫 배포판은 미완료다.

## 3xx 응답의 성공 오인 보정

[`Client.request`](../../packages/client/src/gpu_platform_client/client.py)는 기존 `follow_redirects=False`를 유지한다.
종전에는 `response.is_error`가 아닌 3xx를 JSON 성공 결과로 반환했다. 보정 전 native TLS의302 응답에서 실제
`whoami`가 fixture identity를 출력하고 exit0으로 종료했다. 이제 `response.is_success`가 아닌 응답은 기존
`ApiError` 경로로 전달한다. 4xx/5xx의 기존 오류 body·exit code 분류와2xx 수용은 유지한다.

301/302/303/307/308의 JSON을 성공 사용자 identity나 mutation 결과로 사용하지 않는다. redirect target을 따라가거나
Authorization을 전달하지 않으며 POST를 자동 반복하지 않는다. 호출자가 새 Client로 명시 재시도하면 같은 persisted
idempotency key를 유지한다. HTTP reply만으로 중앙 mutation이 없었다고 단정하거나 Unknown을 해제하지 않는다.
CAS·중앙 journal·usage/release·원장·Credit 경로에는 변경이 없다.

## 공식 CLI의 실제 local TLS 시험

[`test_cli_tls.py`](../../tests/test_cli_tls.py)는 별도 공식 CLI 프로세스와 실제 OpenSSL/native httpx 연결을 사용한다.
API body는 합성 fixture이며 server memory의 HTTP 요청 목록과 자격 header를 대조한다. 새 CA만 지정한 접속은
성공하며 잘못된 proxy와 ambient CA 설정에 의존하지 않는다. 옛 CA·기본 CA·잘못된 hostname은 exit5이고
HTTP 요청0이다. handshake 실패를 서버 인증 철회나 전체 client custody 완료로 표시하지 않는다.

원자적으로 바꾼 CA 파일은 후속 두 CLI 프로세스에서 다시 읽고 옛 CA를 명시하면 계속 거절한다. 실행 중인 모든
장기 client가 trust를 hot reload한다고 주장하지 않는다. redirect5종 GET은 실패/exit5·원래 경로1회이며 POST5종은
각 명시 시도1회와 동일 key를 확인한다. fixture token이나 개인키가 CLI 출력에 포함되지 않는지 검사한다.

## 같은 로컬 DB의 사용자 여정과 API 재시작

[`test_cli_http.py`](../../tests/test_cli_http.py)의 기존 local 여정에 HTTPS 두 경우를 추가했다. HTTP 두 경우도 유지한다.
새 `/tmp` PostgreSQL에서 공식 API와 worker·선택 agent를 별도 프로세스로 실행하고 실제 CLI로 제출·동일 key 재시도·
상태/진단·quota·회원/주체 정책·stop·비영 usage 조회·거절/복귀를 대조한다. 실제 TLS는 기존 development gateway
계약으로 제공한다. DB는 local 단일 역할이며 pilot의 분리5역할/TLS·OIDC 계약이나 offline 설치 수용을 대신하지 않는다.
실행과 반환의 근거는 기존 local fake runtime이므로 비영 ledger도 실제 GPU allocation/fence·정산 증거가 아니다.

같은 DB/endpoint에서 새 fixture CA/leaf로 공식 API를 재시작한다. 옛 client trust는 실패하고 원자 CA 파일 교체 뒤
후속 CLI는 동일 사용자와 이미 정산된 실행을 읽는다. 두 번의 재조회에서 usage가 exact이며 platform의 table·sequence
snapshot은 재시작 전후 불변이다. 이 read-only 비교는 제품 회계를 새로 구현하거나 SQL로 복구하는 작업이 아니다.
agent의 TLS 실행은 여정 중 검증하며 재시작 후 모든 장기 agent/source의 trust 전환을 증명하지 않는다.

## 시험과 artifact 범위

신규17건은 native TLS15건과 HTTPS 사용자 여정2건이다. 최종 관련8파일60/60·124.22초·exit0·실패/오류/건너뜀0·
경고2이며 전체5,664건은1.38초 수집만이다. source/JUnit SHA는 연결 증거를 따른다. 보정 전302의1실패와 확장 전
14통과는 최종 합계에 더하지 않는다. test 확장 중 실행된 초기
cohort의 통과를 최종 table/sequence 비교의 통과로 표시하지 않는다. 전수 회귀는 RC 소스 고정 뒤 별도로 수행한다.

offline wheel7개와 현재 source/data512파일은 bytes exact다. 이번 Client 보정은 기존 실제 node image v0.254에 없다.
새 image/반입/rollout이나 fresh offline venv 설치는 수행하지 않았다. 기존 image의 반입을 이번 source 수용으로 반복
표시하지 않는다. SQL001..062·uv.lock·동결45·원본11 hash·보존35DB와 보호 원문/key/outbox를 유지한다.
이번 actual cluster/DB·제품 자격/CA/trust/PVC·GPU 변경·Unknown 해제0이다.
Ruff/format836·제품 mypy439·compileall·OpenAPI와 두 proto의 현재성을 검증했다. 요구268행·원본11hash·design3,107링크/
fence와 인계9문서/571링크, source4 SHA·JUnit60건·artifact5 SHA·wheel7을 대조했다. 새 `/tmp` DB 시험 프로세스는
종료됐다. 첫 단순 command 문자열 집계는 검사 shell 자체를 포함했으므로 실제 postgres comm만 재검사했다.

## 다음 필수 개발과 실제 시험

승인 응답 대기인 제품 자격·API CA/전체 client trust/custody와 storage/API 범위를 확인해야 한다.
공식 복구 운영자의 current 대상/route·옛 자격 거절·새 TLS/DB5역할·제품 복귀를 실제 수용하고, 이번 보정을 포함한
최종 source/wheel/image를 대조한 뒤 exact manifest/CAS rollout·readiness·멱등 재개를 검증한다.
별도 승인 후 영속 archive/PVC·same-store 재시작·실제 node ACK·사용자 전체 source/currentness를 연결한다.
독립 allocation/fence·동일 실행의 비영 중앙 정산·지원 GPU 다중 노드 학습/추론, 같은 설치의 공식 P2 사용자 여정,
P3 장애·배포·복구와 고정 RC 전체 회귀가 남는다. 새 source나 client 성공으로 과거 Unknown을 소급 해제하지 않는다.
