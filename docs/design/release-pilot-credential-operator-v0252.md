# pilot 자격 복구 운영자의 단계 실행과 재개

2026-10-02 KST. 기준 `17d77a8`, 개발 증분 v0.252, 제품 package/node image v0.248, schema062다.
[검증 기록](../evidence/release-pilot-credential-operator-v0252-2026-10-02.json)을 함께 읽는다.
[v0.251 준비 도구](release-pilot-credential-recovery-v0251.md)를 공식 단계 CLI에 연결했다. 현재 권한과 대상,
제품 정지, native DB 회전·세션 회수, Secret CAS, trust 파일과 제품 복귀를 로컬 검증했다. 실제 pilot 접촉이나
자격 변경은 수행하지 않았으며, API TLS·역할 로그인·클라이언트 trust의 실제 수용과 사고 복구 완료는 남는다.

## 고정 대상과 기존 경로

[`run_release_pilot_credential_operator.py`](../../scripts/run_release_pilot_credential_operator.py)는 기존 credential
plan·Secret CAS·runtime 대상/Ready 검증·private 파일 함수를 재사용한다. DB 테이블·새 회계기·authority는 추가하지
않는다. 기존 중앙 usage/release·원장·Credit·Unknown을 변경하지 않는다. 준비 도구가 만든 비밀번호·키를 재생성하지
않고 외부 SHA로 고정한 같은 private plan을 사용한다. 기본 사고 복구의 다른 신뢰 키 API CA 요구도 그대로 유지한다.

offline prepare 입력은 credential plan/외부 SHA, target JSON, 제품4개 Deployment의 현재 JSON이다. target은
cluster/namespace/node UID·node boot·Secret UID·postgres-0 UID·subject/context·runtime imageID를 고정한다.
Deployment는 기존4개 이름·고유 UID·replicas1·Recreate·component·runtime Secret 참조와 전체 spec을 검사한다.
개인 wrapper 외에 공식 `kubectl -o json`의 v1/List와 apps/v1/DeploymentList를 받는다. continuation 목록은 거절한다.
준비 단계는 cluster/DB를 호출하지 않는다. 과거 snapshot은 실행 단계의 현재성 검사를 대체하지 않는다.

새 `/tmp` directory0700와 operator plan0600을 O_EXCL로 기록하고 directory fsync한다. plan에는 original/paused/
resumed 전체 spec과 대상 pin이 있으며 private credential plan은 외부 참조다. resumed는 같은 spec에 credential
plan SHA annotation만 추가하고 replicas1로 복귀한다. image/release·DB route·archive·기타 template은 바꾸지 않는다.
CAS 요청은 현재 전체 metadata를 깊은 복사해 owner/finalizer를 보존하고 UID/resourceVersion을 포함한다.
기존 credential marker가 있는 설치의 새 회전 plan은 이번 prepare 범위가 아니다. 이를 임의 삭제해 우회하지 않는다.

## 현재 권한과 정지 조건

execute는 private kubeconfig를 FD로 열고 inode/bytes/mtime를 각 kubectl 실행 전에 대조한다. 현재 subject,
cluster/namespace/node UID·boot·건강, DB Pod UID와 get/list/update 권한을 매 변경 전후 확인한다. 권한을 생성하거나
승격하지 않는다. 제품4개 중 하나의 UID/spec가 다르면 첫 변경부터 거절하며 다른 관리자의 spec을 overwrite하지 않는다.

quiesce는 original에서 paused(replica0)로만 전환한다. 네 Deployment가 모두 paused인 상태에서 전체 ReplicaSet과
Pod 목록을 읽는다. 제품 component, 해당 Deployment의 RS owner 또는 runtime Secret의 직접/projected mount·
env/envFrom 참조가 있는 Pod는 모두 센다. terminating/Succeeded도0으로 생략하지 않으며 부분 목록은 부재 증거가 아니다.
DB Pod는 별도 native DB Secret을 사용하고 이 runtime 소비자 목록에 포함되지 않는다.

runtime Pod0은 해당 시점의 Kubernetes 관측이다. 클러스터 전체의 원자 snapshot·새 생성 차단·host process 종료·
GPU 반환·allocation/fence 증거가 아니다. 운영자는 승인된 유지보수 범위에서 다른 쓰기 주체와 자격 배포도 통제해야 한다.
DB/Secret 단계는 Pod0 barrier를 확인하기 전 DB 연결을 열지 않는다. 같은 directory의 writer flock은 동시 CLI를
거절하지만 다른 directory/관리자를 막는 분산 잠금은 아니다. 외부 경쟁은 현재 snapshot·native row lock·CAS로 거절한다.

## 단계와 부분 완료

각 외부 변경 전에 private 불변 intent를 파일과 directory에 fsync한다. intent는 plan SHA와 CAS UID/RV/request SHA만
보존한다. 재개에서도 같은 intent를 대조하고 다시 fsync하며, 과거 receipt가 아니라 현재 Kubernetes/DB 상태를 따른다.
새 상태 DB나 회계 권위를 만들지 않는다. DB와 Kubernetes를 하나의 원자 transaction이라고 주장하지 않는다.

| 단계 | 실제 실행 계약 | 완료로 승격하지 않는 것 |
| --- | --- | --- |
| inspect | current 대상과4개 spec·Secret original/desired 조회 | 승인·DB 상태·전체 복구 |
| quiesce |4개 exact CAS replica0·현재 Pod 수 확인 | Pod0 이전 DB 변경·host fence |
| database | Pod0→native5역할 원자 회전/ALTER0 대조→정확한 세션 종료 요청·별도 부재 조회 | 종료 신호 접수를 부재로 해석 |
| secret | Pod0·DB desired·세션0→기존 Secret CAS·현재 desired 대조 | DB/Secret 동시 원자성 |
| trust | desired Secret의 새 API CA를 private client-api-ca.pem으로 내구 저장 | 다른 클라이언트 trust 자동 전환 |
| resume | DB/Secret desired·새 CA 파일·내구 resume-start→같은4개 spec 복귀 | API TLS·역할 로그인 성공 |
| verify | desired 상태·새 marker Pod/RS·기존 exact image/Ready 검사 | 실제 사고 복구·P1/P2 완료 |

quiesce/database/secret/resume는 `--apply` 없으면 kubeconfig나 DB를 접촉하기 전에 거절한다. DB 연결은 private
administrator DSN의 postgres·고정 pilot DB/service host·verify-full과 유지한 DB CA bytes를 요구한다. 명시 loopback
hostaddr/port는 별도 승인된 tunnel에만 사용한다. 새 관리자 역할/권한이나 DB CA를 만들지 않는다. native system ID·
DB OID/owner·고정5역할 OID/flags/SCRAM·schema checksum도 plan과 대조한다. 입력/오류/private verifier는 출력하지 않는다.

DB commit 뒤 응답 유실이면 제품을 정지한 채 같은 plan으로 desired를 확인하고 ALTER0으로 재개한다. 열린 옛 세션은
비밀번호 commit만으로 소멸하지 않으므로 신호와 READ ONLY 부재 검사를 분리한다. Secret replace 뒤 응답 유실이면
현재 desired readback 후 추가 replace0이다. 부분 resume는 기존 resume-start intent와 desired 상태를 확인하고 아직
paused인 Deployment만 복귀한다. 이미 새 제품이 연 DB 세션을 종료하려고 정지 단계로 되돌리지 않는다.
새 plan 생성이나 노출된 옛 자격으로 rollback하지 않는다. 미적용 timeout 뒤 RV가 바뀌면 intent drift로 중단한다.

verify는 Ready 상태만 보지 않는다. 실제 Pod annotation의 credential SHA와 owner RS UID/template을 planned resumed
template과 대조해 옛 자격 Pod/RS를 거절한다. controller의 pod-template-hash label만 비교에서 제외한다. 성공 결과도
`api_tls_verified`, `runtime_role_logins_verified`, `client_trust_handoff_verified`, `credential_recovery_accepted`는
false다. 네 현재 runtime의 준비 상태와 실제 새 TLS/5역할 권한·옛 자격 거절을 별도로 수용해야 한다.

## 공식 실행 절차

아래 파일·SHA는 placeholder다. 실제 자격은 명령 인자·stdout 대신 승인된 owner-private 파일로 전달한다.
target JSON의 정확한 키는 스크립트의 TARGET_KEYS를 따른다. 네 Deployment export의 각각은 현재 namespace/UID를
포함해야 한다. private plan·intent를 수정하거나 부분 완료 중 credential prepare를 다시 실행하지 않는다.

```bash
PYTHONPATH=. .venv/bin/python -m scripts.run_release_pilot_credential_operator prepare \
  --credential-plan PRIVATE_ROTATION_PLAN --credential-plan-sha256 REVIEWED_ROTATION_SHA \
  --target-file PRIVATE_TARGET_JSON --deployments-file PRIVATE_DEPLOYMENT_EXPORT_JSON \
  --directory NEW_PRIVATE_TMP_DIRECTORY
PYTHONPATH=. .venv/bin/python -m scripts.run_release_pilot_credential_operator execute \
  --credential-plan PRIVATE_ROTATION_PLAN --credential-plan-sha256 REVIEWED_ROTATION_SHA \
  --operation-plan PRIVATE_OPERATOR_PLAN --operation-plan-sha256 REVIEWED_OPERATOR_SHA \
  --kubeconfig PRIVATE_KUBECONFIG --admin-dsn-file PRIVATE_ADMINISTRATOR_DSN \
  --step database --apply
```

execute는 inspect→quiesce→database→secret→trust→resume→verify 순서로 명시 호출한다. quiesce의 Pod 수가 남으면
다음 단계로 가지 않고 같은 대상의 종료와 current barrier를 다시 확인한다. trust는 CA 파일 handoff 준비이며 실제
client 설정 변경·SNI/TLS 시험을 대신하지 않는다. 요약의 recovery false를 사람이 임의로 true로 바꾸지 않는다.

## 검증 범위와 다음 작업

새 `/tmp` PostgreSQL의 native 회전·세션·billing table/sequence 보존을 합성 Kubernetes runner와 연결했다.
일반 회전과 다른 API CA 사고 복구 모두 단계별 실행/재개를 시험한다. 실제 fixture commit 뒤 합성 응답 유실,
Secret CAS 응답 유실, 부분 quiesce/resume, fd·subject/access·UID/boot·spec·DB drift, writer 경쟁과 fsync 실패를
대조한다. 종료/terminal/Secret 소비 Pod와 pagination, 옛 marker 없는 Pod/RS는 안전하게 거절한다.
run 연결 시험의 TLS DSN은 검사하지만 fixture connector는 local Unix socket을 명시 사용한다. 실제 DB TLS 증거가 아니다.
최종 수집/실행/통과 수와 source SHA는 연결된 증거를 따른다. 이번 전체 suite는 수집만이며 실제 전수 회귀는 아니다.

다음 필수 작업은 자격/API CA·trust 범위 승인 뒤 current 대상/DB scope 재검사와 이 공식 운영자의 실제 적용,
옛5역할 비밀번호·옛 API trust 거절, 새 TLS/역할별 positive/negative·client trust/custody·제품 복귀 수용이다.
이어 v0.248 same-schema rollout/readiness/멱등성과 별도 storage/API 승인 후 PVC/archive witness·same-store 재시작이다.
node-side ACK·전체 사용자 LWS source/currentness·O3 독립 authority/비영 정산·지원 GPU·P2/P3도 남는다.
이번 actual cluster/DB 접촉·회전·rollout·Unknown 해제0이며 마지막 제품 v0.244 GET 이력을 현재 건강으로 표시하지 않는다.
보존35DB·SQL001..062·uv.lock·동결45·원본11hash·원문/key/outbox를 유지하고 첫 배포판은 미완료다.
