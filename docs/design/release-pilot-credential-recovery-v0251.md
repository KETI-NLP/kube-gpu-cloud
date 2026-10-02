# pilot 자격 회전 준비와 부분 완료 복구

2026-10-02 KST. 기준 `3eb414d`, 개발 증분 v0.251, 제품 package/node image v0.248, schema062다.
[검증 기록](../evidence/release-pilot-credential-recovery-v0251-2026-10-02.json)을 함께 읽는다.
[v0.250 비밀 노출 사고](release-pilot-current-image-v0250.md)의 복구에 필요한 offline 준비 CLI와
기존 PostgreSQL 역할의 원자 회전·부분 완료 대조 함수를 구현했다. 실제 pilot 자격·Secret·CA/trust·제품은
변경하지 않았다. 이번 결과는 로컬 준비와 시험이며 사고 복구 완료나 첫 배포판 수용이 아니다.

## 회전 범위와 비밀 보존

[`prepare_release_pilot_credentials.py`](../../scripts/prepare_release_pilot_credentials.py)는 기존 private 파일·
bundle 저장·schema 검사·Secret CAS 도구를 재사용한다. 새 테이블·회계기·권한 source·상태 권위를 만들지 않는다.
prepare CLI에는 DB 연결이나 Kubernetes apply 기능이 없다. DB 함수는 현재 권한이 있는 외부 운영자가 대상과
제품 runtime Pod0 barrier를 별도로 확인한 뒤 제공하는 관리자 연결에서만 사용한다.

회전할 값은 migration/API/worker/user-serving-worker/serving-scope-worker의 비밀번호5개, API 인증서/개인키,
cursor secret이다. DB host/name/user/verify-full/CA 경로·역할 OID/flags·namespace/Secret UID는 바꾸지 않는다.
config는 API 인증서 SHA만 바꾸며 release/OIDC/archive/bootstrap/catalog와 DB CA는 byte 그대로 유지한다.
Secret request는 현재 전체 객체를 깊은 복사해 ownerReferences·finalizer·annotations·immutable=false를 보존한다.
immutable=true는 변경 요청을 준비하지 않는다. ordinary release update가 DB 자격을 보존하는 기존 계약은 유지한다.

입력은 owner-private parent0700·regular single-link file, symlink 거절과 bounded read를 적용한다. 새 출력은
canonical `/tmp` 경로의 새 directory0700과 O_EXCL 파일0600만 사용한다. plan과 Secret request는 비밀을 포함한다.
repr을 제한한 `PrivateRotationPlan`과 hash-only summary를 분리하며, 입력·예외·base64 자료를 stdout에 넣지 않는다.
새 자격은 한 번 생성해 plan SHA로 고정하고, 존재하는 출력 경로에 다시 생성하지 않는다.
쓰기 또는 directory fsync가 실패하면 성공으로 표시하지 않는다. 첫 plan 파일이 남아 읽히는 경우에도 전체 출력의
내구 성공을 뜻하지 않으며, 별도 보존한 SHA로 그 plan을 다시 열어 대조한다. 원본 파일을 덮거나 새 자격을 생성하지 않는다.

## API CA 유지와 사고 복구의 차이

같은 CA로 새 서버 개인키를 발급하는 일반 회전은 유효한 옛 인증서/개인키를 무효화하지 않는다.
현행 준비 경로는 CRL/OCSP나 새 인증서 pin 정책을 추가하지 않는다. 따라서 기본 사고 복구 모드는 기존과 다른
신뢰 공개키의 API CA를 명시 입력해야 한다. 같은 키로 다시 발급한 CA 인증서도 거절한다.
API CA·서버 키·클라이언트 trust 변경 범위는 별도 요청했고 승인 응답은 아직 없다. DB CA·OIDC·Rancher는 제외한다.

`--planned-rotation`은 노출 사고가 아닌 일반 회전에만 사용한다. summary의
`compromised_api_key_recovery_requested`는 준비 목적이지 복구 성공이 아니다.
`previous_api_certificate_revoked=false`와 cluster/DB mutation false를 유지한다. 실제 복구 수용에는 모든 관련
클라이언트 trust의 전환, 옛 CA/인증서 거절, 새 TLS 성공과 실제 runtime 상태를 별도로 확인해야 한다.
옛 CA와 새 CA를 동시에 신뢰하는 전환을 사고 복구 완료로 인정하지 않는다.

기존 bundle의 `_signed_server_certificate`는 CA 인증서·서버 인증서·서버 개인키만 반환하고 CA 서명키를 출력물에
남기지 않는다. 운영자가 다른 경로에 키를 보관했는지는 이번에 확인하지 않았다. 키 확보 여부와 별개로 같은 CA를
유지한 새 leaf만으로 이번 노출 자격의 철회를 증명할 수는 없다. CA 서명키는 plan이나 제품 Secret에 넣지 않는다.

## DB 원자 교체와 재개

private DB snapshot에는 system identifier·DB OID/owner·고정5역할의 OID/flags/password verifier가 들어 있으므로
로그에 출력하지 않는다. administrator/session administrator가 postgres superuser인지 검사하고 현행062 migration
checksum을 대조한다. prepare는 Secret의 기존 비밀번호와 native SCRAM verifier 일치를 확인한다.

`rotate_database`는 외부 transaction을 거절하고 자체 transaction에서5역할을 순서대로 row lock한다.
현재 snapshot이 plan의 전체 original 또는 전체 desired와 일치할 때만 진행한다. original이면 native
SCRAM-SHA-256 verifier5개를 한 commit으로 변경하고 desired면 ALTER0으로 대조한다. identity·flags·부분 비밀번호
drift는 overwrite하지 않는다. lock2초/statement5초 제한을 두며 DB 오류는 outcome unknown 가능성을 보존한다.
긴 cluster I/O를 transaction 안에서 기다리지 않는다.

비밀번호 commit은 이미 열린 DB 세션을 종료하지 않는다. `request_database_session_revocation`은 desired 상태를
확인한 뒤 현재5역할의 PID/backend_start/role 조건이 맞는 세션에만 native 종료를 요청한다. 이 신호는 rollback되지
않으며 중간 실패에서 일부 효과가 남을 수 있다. 접수 수로 세션 부재를 추정하지 않는다.
별도 `verify_database_sessions_absent`의 READ ONLY 조회로 해당 시점의 부재를 확인한다. 제품 Pod0와 새 자격 발급
통제가 별도로 없으면 재접속을 막는 fence가 아니다. DB 세션 회수·Pod0·Secret CAS는 GPU 물리 반환 증거가 아니다.

| 관찰 상태 | 허용된 다음 조치 | 금지된 해석과 조치 |
| --- | --- | --- |
| DB original, Secret original | 현재 권한과 runtime barrier 뒤 고정 plan으로 DB 교체 | prepare snapshot을 실행 승인으로 사용 |
| DB desired, Secret original | 재접속한 관리자에서 ALTER0 대조와 기존 세션 회수·부재 확인 | 노출된 옛 비밀번호로 rollback 또는 제품 재개 |
| 세션 종료 요청 중 실패 | 현재 세션을 재조회하고 남은 적격 세션만 요청 | 전체 rollback 또는 접수 수만으로 부재 선언 |
| DB desired, Secret desired | 실제 CAS 결과·새 자격/TLS·trust·runtime 검증 | 응답 유실 때문에 키 재생성·무조건 replace |
| identity/UID/flags/data drift 또는 mixed DB | 제품 정지 유지와 변경 원인 확인 | 임의 입양·부분 overwrite·Unknown 해제 |

DB와 Kubernetes Secret은 하나의 원자 transaction이 아니다. 이번 함수 시험은 운영자 권한 검사·제품 정지부터
trust 전환·제품 복귀까지의 실제 통합 실행을 대신하지 않는다. 실제 전체 적용용 공식 operator 흐름과 그 승인·
검증은 남아 있다. 원자 회계·감사·Unknown은 이 회전의 변경 대상이 아니다.

## 실행과 증거 수준

다음 명령은 승인된 운영자가 별도로 확보한 현재 private snapshot과 새 API CA/키로 **준비만** 수행한다.
실제 자격은 명령 인자에 넣지 않고 private 파일로 전달한다. 아래 경로·UID는 placeholder다.

```bash
PYTHONPATH=. .venv/bin/python -m scripts.prepare_release_pilot_credentials \
  --secret-snapshot PRIVATE_SECRET_JSON --database-snapshot PRIVATE_DB_JSON \
  --api-ca-key-file PRIVATE_NEW_API_CA_KEY --replacement-api-ca-file PRIVATE_NEW_API_CA_CERT \
  --namespace REVIEWED_NAMESPACE --secret-uid REVIEWED_SECRET_UID \
  --database-pod-uid REVIEWED_DB_POD_UID --output-directory NEW_PRIVATE_TMP_DIRECTORY
```

로컬 시험은 새 `/tmp` PostgreSQL의 SCRAM 인증에서5개 옛 비밀번호 거절/새 비밀번호 성공, 열린 옛 세션 존속,
부분 종료·stale backend identity·부재 재조회, third ALTER 실패의 전체 rollback과 billing graph 보존을 검증한다.
실제 fixture commit 뒤 합성 응답 유실을 주입하고 새 연결/plan readback으로 ALTER0을 확인한다. 두 운영자 경쟁은
native row lock에서5/0 결과다. 이는 실제 pilot DB 접촉이나 실제 통신 응답 유실 주입이 아니다.

TLS 시험은 합성 인증서와 OpenSSL MemoryBIO를 사용한다. 같은 CA의 옛/새 leaf 성공, 새 trust의 옛 leaf 거절과
새 leaf 성공을 확인한다. 기존 SAN-only fixture 호환을 위한 X509_STRICT 조정은 시험 client에만 적용하며
제품 TLS 정책은 바꾸지 않는다. CLI 일반/사고 복구 모드, 비밀 없는 summary와 target·DSN·TLS drift 거절도 검증한다.
최종 수집/실행/통과 수와 소스 SHA는 연결된 검증 기록을 따른다. 전체 회귀는 이번에 실행하지 않았다.

## 다음 필수 작업

1. 자격 회전/API CA·trust 변경의 구체 승인 뒤 현재 subject/access·namespace/Secret/DB Pod UID·DB identity를 재검사한다.
   제품4개를 현재 CAS로 정지하고 runtime Pod0를 확인한 뒤 고정 private plan의 DB5역할 회전·세션 회수/부재·Secret CAS,
   새 trust 전환과4개 제품 복귀를 검증한다. 옛 자격 거절과 새 역할별 positive/negative 검증을 포함한다.
2. 이미 반입한 v0.248 image의 current same-schema rollout/readiness/멱등성을 실제 수용한다.
3. 별도 storage/API 승인 뒤 전용 archive PVC owner/CAS와 retained raw16의 witness·same-store API 재시작 readback을 수행한다.
4. node-side ACK·전체 사용자 LWS source/currentness, O3 독립 allocation/fence와 비영 중앙 정산, 지원 멀티노드 GPU,
   같은 설치의 공식 P2 사용자 여정과 P3 배포/복구·최종 전체 회귀를 수용한다.

이번 실제 cluster/DB 접촉·Secret/CA/trust/rollout 변경·Unknown 해제는 모두0이다. v0.244 제품4개 상태는 v0.250의
마지막 GET 이력이며 이번에 현재 건강을 재확인한 것은 아니다. SQL001..062·uv.lock·동결45·원본11hash를 보존한다.
