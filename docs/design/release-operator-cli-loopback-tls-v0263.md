# 공식 운영자 CLI의 고정 TLS origin과 archive 재시작 검증

2026-10-02 KST, 기준 `1a5a236`, 개발 증분 v0.263·DB schema062다. 실제 제품 image는 v0.259 그대로다.
운영자 CLI에 pinned CA와 명시 loopback 접속을 연결해 archive intent/verify에 임시 TLS client 코드가 필요했던
공백을 해소했다. 기존 API·중앙 archive·감사·멱등 key·source witness를 재사용하며 새 권위나 회계기는 만들지 않는다.
로컬 새 DB의 재시작 여정과 실제 API의 만료 자격 거절을 수용했지만 실제 raw16 archive·GPU 정산 수용은 아니다.

[현재 상태](status.md) · [증거](../evidence/release-operator-cli-loopback-tls-v0263-2026-10-02.json) ·
[기존 실제 저장소 설치](release-pilot-archive-operator-v0262.md) · [수정계획](release-simplification-revision-plan.md).

## 공식 CLI 전송 계약

기존 Client의 HTTPTransport와 제품 gateway에서 사용 중인 SNI extension을 사용한다. source relay의 고정 origin
경계를 유지하되 agent 의존성을 CLI에 추가하지 않는다. `--connect-address`는 명시된 literal loopback TCP 목적지만
바꾸며 HTTP Host·TLS SNI·인증서 hostname 검사는 원래 `--url`을 따른다. `--ca-file`와 lowercase SHA256의
`--ca-sha256`를 함께 요구한다. HTTPS·단일 origin·단일 Host를 검증하고 URL credentials/path/query/fragment,
다른 origin/Host/SNI, non-loopback·IPv4-mapped IPv6 우회, 검증을 끈 TLS context를 거절한다.

CA는 bounded regular single-link/no-follow FD의 exact bytes·읽기 전후 변경·SHA를 확인해 memory context로 만든다.
새 CLI 프로세스는 교체된 파일을 다시 읽으며 옛 pin은 거절한다. proxy/ambient CA·redirect·자동 retry는 사용하지 않는다.
유효하지 않은 전송 조건은 CredentialManager의 갱신 전에 거절하고 token 파일 오류에서도 transport를 닫는다.
loopback 경로의 token 파일은 기존 owner-private reader를 사용한다. 기존 옵션 없는 CLI·OIDC provider 독립성·
cluster credential 발급 조건은 유지한다. 이 옵션은 제품 HTTP 전송이며 OIDC issuer나 Kubernetes 권한을 바꾸지 않는다.

같은 current Pod UID로 검토한 TLS passthrough/port-forward를 준비한 뒤 다음 공식 명령을 사용한다. SHA·session·sequence·
reason·key를 검토·보존하고 uncertain 응답 뒤 임의 새 key를 만들지 않는다. intent/verify는 현재 중앙 admin 심사를 받는다.

```bash
PYTHONPATH=. .venv/bin/python -m gpu_platform_cli.main \
  --url https://gpu-platform-api.gpu-platform-pilot-release-v0235.svc.cluster.local:15443 \
  --token-file /absolute/private/operator.token --ca-file /absolute/private/api-ca.pem \
  --ca-sha256 REVIEWED_CA_SHA256 --connect-address 127.0.0.1 \
  observation archive change SESSION_ID SEQUENCE intent \
  --reason 'reviewed archive retention' --key PERSISTED_INTENT_KEY
```

verify에는 별도의 보존된 key와 `verify` action을 사용한다. current `archive show`·source readback으로 현재 보관본을
대조한다. 과거 멱등 응답은 새 현재성 검증이 아니다. purge·PVC/보호 원문 삭제·source 등록·권한 확대는 이 절차에 없다.

## 로컬 여정과 실제 pilot 읽기 검증

새 `/tmp` PostgreSQL과 기존 제품 factory의 실제 TLS API 두 프로세스에서 공식 CLI로4건 intent/verify를 수행했다.
fixture의 원래 Gap/head4를 유지하며 중앙 commit 후 응답 실패를 주입해 CLI exit5·같은 key 재개를 확인했다.
같은 명령의 user 실행은 exit3으로 거절된다. 중앙 archive4/verifications4/audit8, source witness4와 hot raw 보존을
확인했다. 새 API PID와 같은 store에서 marker·object bytes·raw/envelope/receipt가 같고 추가 relay0이다.
비영 Held Credit와 usage_intervals/ledger/credit_holds/reservations/quota_buckets5테이블은 전후 같다.
서명 원문과 identity는 합성 fixture이며 실제 node ACK·GPU·독립 allocation/fence 권한이 아니다.

실제 검증 전 공식 archive 운영자로 current subject·권한·고정 대상/UID·Bound storage·전체4개 spec·Pod/RS를
다시 대조했다. 같은4개 Ready/restart0·API Pod UID `e03db97a-e907-42a1-81fe-3c66007969f6`·image v0.259다.
11:47:12 UTC 실제 API CA/Host/SNI에서 공식 CLI GET me는 stdout0·exit3/Unauthenticated이며 독립 Client도
HTTP401을 확인했다. 기존 token의 TTL3600초 만료를 값 비출력으로 대조했다. 이는 actual TLS 전송/거절 수용이지
current operator 인증 성공이 아니다. 이번 OIDC/JWKS·DB·Secret·Deployment·PVC·host/GPU·원문/회계 쓰기는0이다.
임시 tunnel의 정확한 소유/argv를 확인해 종료했고 terminal exit0·listener0·새 fixture DB/API process0을 대조했다.

## 시험과 설치물

신규40건, 최종19파일 수집/실행/통과156/156/156·365.95초·exit0·실패/오류/건너뜀0·경고2다. 전체5,792는1.35초
수집만이며 집중40·선행44통과는 최종에 합산하지 않는다. 초기 socket sandbox 거절2실패 및14실패/15통과, 명시
IPv4-mapped IPv6 거절 전28통과/1실패를 구분한다. 여정의 fixture 테이블명·Held/Consuming 혼동·Uvicorn 종료 상태·
SQL percent parameter 오류는 각각 실패했고 보정했다. 제품이나 실제 DB 사고로 해석하지 않는다.

Ruff·format847·제품 mypy440·compileall·OpenAPI/두 proto를 확인했다. 최신 wheel7을 offline 빌드해 source/wheel513
payload를 대조하고, 새 offline venv의 dependency31·module7·console25·pip check를 통과했다. 개발 dependency bridge는
사용하지 않았다. Python3.12.10/x86_64의 로컬 설치이며 installed513 전수 파일·새 image·arm64·actual host/P2 수용은 아니다.
SQL/uv.lock63·동결45·원본11hash·보존35DB·역사 source/key/outbox·Unknown을 유지한다.

## 미완료와 다음 작업

공식 공개 JWKS 회전의 추가 승인 응답은 대기다. 이를 우회하거나 기한을 늘려 자격을 갱신하지 않는다. 다음은 승인된
current operator 인증→이번 공식 CLI로 실제 raw16 intent/verify→source readback/witness→승인된 같은 PVC/API 재시작이다.
실제 서버 endpoint는 바뀌지 않았으므로 이 읽기/보관 검증을 위해 제품 image rollout을 반복할 필요는 없다.
이어 node-side ACK/전체 user currentness, O3 독립 producer/profile·동일 실행의 비영 중앙 정산·지원 GPU, 같은 설치
P2/P3와 고정 RC 전체 회귀가 남는다. 이번 local4건·실제 인증 거절을 raw16 보관이나 첫 배포판 완료로 확대하지 않는다.
