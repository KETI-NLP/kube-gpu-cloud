# pilot 자격 복구의 TLS와 역할 접속 검사

2026-10-02 KST. 기준 `a1b6ad4`, 개발 증분 v0.253, 제품 package/node image v0.248, schema062다.
[검증 기록](../evidence/release-pilot-credential-checks-v0253-2026-10-02.json)을 함께 읽는다.
[복구 운영자](release-pilot-credential-operator-v0252.md)에 읽기 전용 verify-credentials 단계를 연결했다.
새 API CA/호스트/정확한 leaf와 health, 옛 CA 거절, 다섯 역할의 새 로그인·금지 권한 거절·옛 비밀번호 인증 거절을
검사한다. 실제 pilot 접촉/회전/배포는0이다. 로컬 TLS/DB 성공을 실제 사고 복구나 첫 배포판 완료로 표시하지 않는다.

## 고정 입력과 기존 검사 재사용

[`release_pilot_credential_checks.py`](../../scripts/release_pilot_credential_checks.py)는 기존 private plan·Secret
보존 SHA·exact schema 검사와 loopback HTTPS 연결을 재사용한다. 새로운 인증 서버·회계기·DB 테이블·authority는
만들지 않는다. native libpq가 인증하며 별도 SCRAM 구현을 추가하지 않는다. 중앙 usage/release·원장·Credit·Unknown은
읽기 검사 때문에 변경되지 않는다. 권한 검사는 GRANT/migrate/bootstrap을 수행하는 경로가 아니다.

입력은 owner-private JSON과 외부 canonical SHA다. operator plan SHA, API loopback IP/port, DB loopback IP/port/
CA 파일, client CA 파일, original Secret 파일을 정확한 키로 고정한다. native 관리자 DSN의 route와 역할 probe route가
같아야 하며 CA bytes는 기존 DB CA와 일치해야 한다. 직접 새로운 host·DB·권한을 선택하는 입력이 아니다.
실제 tunnel이 현재 승인된 DB/API Pod로 향하는지는 운영자가 현재 대상과 수용 기록으로 별도 확인해야 한다.

original Secret은 기존 plan의 UID·전체 원본 data SHA와 일치해야 한다. 옛 비밀번호/CA는 이 private snapshot에서
읽으며 출력하지 않는다. 새 client CA 파일은 desired API CA bytes와 같아야 한다. 실제 검사 전후와 각 역할 사이에
입력 SHA/trust·subject/access·cluster/namespace/node/boot·DB Pod UID·4개 resumed spec·Secret desired·native DB desired를
재검사한다. drift가 있으면 결과를 성공으로 반환하지 않는다. 같은 directory의 기존 writer lock을 사용한다.
여러 시스템을 하나의 원자 snapshot이나 fence로 검사한다고 주장하지 않는다.

## API TLS와 health

기존 loopback 연결에서도 SNI와 HTTP Host는 고정 API service hostname을 유지한다. 새 CA만 지정한 기본 인증
context·호스트 검증·TLS 최소1.2를 유지하며, HTTP bytes 전송 전에 peer DER certificate가 desired leaf와 exact인지
확인한다. proxy/redirect·token 전송·새 인증서 정책은 추가하지 않는다. 두 GET은 `/health/live`와 `/health/ready`다.
200·application/json·유효 Content-Length·최대64KiB와 현재 pilot alive/ready body를 확인한다. 비밀이나 원문 body를
요약에 넣지 않고 경로·상태·인증서 SHA만 남긴다.

옛 CA로 같은 endpoint에 연결했을 때 issuer/chain 관련 SSLCertVerificationError만 거절 근거로 인정한다.
connection refused·timeout·호스트 불일치·일반 TLS 오류는 Unknown/실패이며 옛 trust 철회 성공이 아니다.
새 endpoint를 옛 CA로 신뢰할 수 없다는 증거는 모든 외부 client가 새 trust로 전환됐다는 증거가 아니다.
이 단계는 다른 client 설정을 쓰거나 옛 endpoint/자격 보관 사본을 삭제하지 않는다.

## DB 역할과 옛 비밀번호

desired private DSN의 host/user/database/verify-full을 유지하고 승인된 loopback route·봉인된 DB CA FD만 사용한다.
gssencmode=disable·ssl_min_protocol_version=TLSv1.2를 명시한다. 새 로그인은 실제 SSL 사용, current user/DB OID/owner,
안전한 role flags와 기존62 SQL checksum을 확인한다. READ ONLY transaction·statement5초/lock2초에서 control 읽기와
schema/DB/fake_runtime 권한을 대조한다. migration은 현재 DB/schema owner이고 runtime4역할은 CREATE와 fake_runtime
USAGE가 없어야 한다. `pg_authid LIMIT 0`의 실제42501 거절을 다섯 역할 모두 확인하며 verifier row를 읽지 않는다.

옛 비밀번호를 제외한 같은 DSN으로 native libpq 접속을 시도한다. 성공은 실패로 처리하고 통신 오류를 인증 거절로
취급하지 않는다. 서버 ErrorResponse의 구조화된 SQLSTATE28P01만 옛 비밀번호 거절 근거다. libpq 연결 실패 예외에
SQLSTATE가 없는 경우를 위해 native PQtrace를 메모리 FD에서만 판별한다. 번역된 오류 문자열을 검색하지 않는다.
backend/ErrorResponse·severity·message 이전 code·완전한 terminal이 맞아야 하며 Notice/다른 code/부분 trace는 Unknown이다.
앞뒤의 새 로그인·역할 음성 검사로 같은 경로를 다시 대조한다. 각 접속은 현재성 확인과 분리된 시점의 증거다.

trace는 SCRAM/인증 내용을 포함할 수 있으므로 출력·JSON·디스크에 남기지 않는다. Linux memfd0600·CLOEXEC에서만
128KiB로 고정하고 GROW/SHRINK/SEAL을 적용하며, 읽은 DB CA FD는 WRITE도 봉인한다. 종료 때 FD와 libpq 접속을
항상 닫는다. 연결 polling은 단조 deadline5초로 제한하고 truncation·지원되지 않는 libpq trace는 성공하지 않는다.
현재 Python 빌드가 os.memfd_create/fcntl 상수를 제공하지 않아 libc memfd_create와 확인한 Linux UAPI를 사용한다.
일반 파일이나 출력으로 fallback하지 않는다. 지원 scope는 기존 Linux pilot 운영자이며 libpq14 이상을 요구한다.

이 판별은 PostgreSQL의 [PQtrace 계약](https://www.postgresql.org/docs/18/libpq-control.html)과
[SQLSTATE 오류 분류](https://www.postgresql.org/docs/18/errcodes-appendix.html)를 따른다.

## 공식 명령과 결과 범위

기존 운영자의 verify 후 같은 private plan/lock을 사용한다. 아래는 실제 입력값을 담지 않은 placeholder다.
verification JSON의 contract는 gpu-platform-pilot-credential-path-checks/v1이며 필드는 스크립트 load_inputs를 따른다.
credential marker/Ready만으로 이 단계를 생략하거나 실패 결과를 성공으로 바꾸지 않는다.

입력의 형태는 아래와 같다. port와 경로는 형식 예시이며 실제 승인이나 대상 pin을 제공하지 않는다.

```json
{
  "contract": "gpu-platform-pilot-credential-path-checks/v1",
  "operator_plan_sha256": "REVIEWED_OPERATOR_SHA",
  "api": {"connect_address": "127.0.0.1", "port": 15443},
  "database": {"hostaddr": "127.0.0.1", "port": 15432, "ca_file": "/tmp/REVIEWED_PRIVATE/db-ca.pem"},
  "client_ca_file": "/tmp/REVIEWED_PRIVATE/client-api-ca.pem",
  "original_secret_file": "/tmp/REVIEWED_PRIVATE/original.private.json"
}
```

```bash
PYTHONPATH=. .venv/bin/python -m scripts.run_release_pilot_credential_operator execute \
  --credential-plan PRIVATE_ROTATION_PLAN --credential-plan-sha256 REVIEWED_ROTATION_SHA \
  --operation-plan PRIVATE_OPERATOR_PLAN --operation-plan-sha256 REVIEWED_OPERATOR_SHA \
  --kubeconfig PRIVATE_KUBECONFIG --admin-dsn-file PRIVATE_ADMINISTRATOR_DSN \
  --verification-file PRIVATE_VERIFICATION_JSON --verification-sha256 REVIEWED_VERIFICATION_SHA \
  --step verify-credentials
```

성공 결과는 API leaf/TLS/health·옛 CA·DB5역할 접속/음성 검사만 확인한다. 전체 external client trust handoff와
credential_recovery_accepted는 계속 false다. 운영자는 실제 승인 대상에서 모든 관련 client의 새 trust/옛 trust 거절과
자격 custody·노출 범위 회수를 별도로 수용해야 한다. GPU 반환·allocation/fence·정산 권한도 모두 false다.

## 로컬 시험과 다음 작업

새 `/tmp` native PostgreSQL을 기존 테스트 전용 TLS terminator의 loopback SSLRequest 경로로 연결했다.
관리자/역할 접속도 실제 verify-full을 사용하고 이전의 Unix-socket connector 치환은 없다. backend 자체 native SSL
설정·managed DB 수용은 아니다. API는 실제 TLS socket의 합성 health server, Kubernetes는 합성 runner다.
다섯 새/옛 로그인·42501, inspector 재실행·입력 변경·잘못된 route/CA/leaf/body·허용된 옛 로그인과 통신 실패의 거절을
검증한다. native fixture의 platform table/sequence는 불변이며 실제 cluster/DB 자격이나 보존35DB는 접촉하지 않는다.

최종 관련 시험과 전체 수집 수·초기 실패·source SHA는 연결 증거를 따른다. 전체 전수 회귀는 이번에 실행하지 않았다.
다음은 기존 승인 응답 대기인 실제 자격/API CA·trust 범위를 확정하고, current 대상/route·복구 운영자 적용·이 단계의
실제 수용·전체 client trust/custody를 완료하는 것이다. 이어 v0.248 rollout, 별도 승인 후 archive PVC/witness·same-store
재시작, node-side ACK/전체 사용자 현재성·O3 독립 authority/비영 정산·지원 GPU·P2/P3를 진행한다. 첫 배포판은 미완료다.
