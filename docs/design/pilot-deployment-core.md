# v0.99 pilot 배포 core 계약

2026-09-21. P2-D1의 첫 로컬 구현 묶음이다. 기준은 v0.98/schema057이며 결과는
[검증 기록](../evidence/pilot-deployment-core-2026-09-21.json)과 [현재 상태](status.md)를 따른다.
이 버전은 설치 가능한 process/config/schema core를 만들지만 운영 DB·service manager·backup/restore·live
cluster 전체를 수용한 P2-D1 완료판은 아니다.

## local과 pilot의 분리

`profile=local`은 기존 fixture token, `init`, HTTP loopback, `DurableFakeRuntime`을 유지한다. `profile=pilot`은
별도 strict contract이며 local seed를 실행할 수 없다. pilot API/worker가 route 없는 작업을 받으면
`RuntimeRouteMissing`으로 닫힌 상태에서 실패하고 fake allocation으로 후퇴하지 않는다.

pilot 설정은 현재 사용자 소유 0600 regular file이어야 하며 symlink/hardlink를 거부한다. raw DB DSN이나 cursor
secret을 JSON 안에 넣지 않고 절대 경로의 private file을 참조한다. 오류는 입력 path, host, principal, password,
DSN을 출력하지 않는다. 기존 local config의 mode/형식은 개발 회귀 호환을 위해 강화하지 않으며 이 예외를 pilot
설정으로 사용할 수 없다. 기존 gateway TLS 설정은 pilot API의 고정 인증서/listener를 덮어쓸 수 있으므로 private
adapter 설치 계약이 수용될 때까지 pilot config에서 명시적으로 거부한다.

## 고정된 배포 입력

`gpu-platform-pilot-deployment/v1`은 다음 항목을 하나의 deployment UUID에 묶는다.

- schema057, `auth_mode=oidc-access-token`, 기존 고정 issuer/audience/JWKS 설정
- `runtime_mode=registered-agents-only`, `bootstrap_authority=database-owner-offline-v1`
- Python patch version과 architecture, Kubernetes/Volcano/LWS의 명시 version
- 일곱 wheel의 SHA-256을 담은 `gpu-platform-wheel-set/v1` manifest와 manifest 자체 SHA-256
- migration/API/common worker/user-serving worker/serving-scope worker의 **서로 다른** private DSN file과 DB principal
- 하나의 동일 DB host/hostaddr/port/name, `sslmode=verify-full`, 고정 CA path/hash, password credential
- 고정 API listen host/port, certificate path/hash, owner-private key와 실제 cert/key 일치
- private cursor secret, user-serving catalog와 serving-scope provisioner reference

DSN의 ambient service/passfile 또는 검토하지 않은 client cert/key/CRL override는 허용하지 않는다. 다섯 role은
LOGIN/INHERIT만 가진 비-superuser/non-CREATEDB/non-CREATEROLE/non-replication/non-BYPASSRLS여야 한다. migration
principal이 현재 DB owner여야 하며 runtime role과 공유할 수 없다.

`gpu-platform-deploy manifest`는 wheel directory에서 정확히 일곱 regular/non-writable wheel만 hash한다.
`gpu-platform-deploy plan`은 DB에 연결하지 않고 release/process/controller/schema binding만 출력하며 DSN·path·secret은
출력하지 않는다.

## migration·bootstrap·권한

API나 worker 시작은 migration을 자동 실행하지 않는다. 운영 순서는 다음과 같다.

1. 별도 DBA 절차로 전용 DB와 다섯 LOGIN role/password를 만들고 migration role을 DB owner로 둔다.
2. 검토한 wheel 7개로 release manifest를 만들고, 설정의 manifest hash/Python/architecture/controller version을
   변경 승인 자료와 대조한다.
3. `gpu-platform-deploy plan --config pilot.json`으로 비연결 plan을 확인한다.
4. 모든 process를 정지한 뒤 `gpu-platform-server migrate --config pilot.json`을 한 번 실행한다.
5. 기존 `gpu-platform-bootstrap apply --config pilot.json --spec operating-bootstrap.json`으로 A1 graph를 적용한다.
6. `gpu-platform-server check --config pilot.json`으로 다섯 credential의 SCRAM/TLS 연결과 exact migration checksum을
   확인한다.
7. API/common worker/user-serving worker/serving-scope worker를 각각 같은 immutable release와 자기 DB credential로
   시작한다.

`migrate`는 기존 advisory lock/checksum migration을 재사용한다. 성공 뒤 public의 control 접근을 회수하고 runtime
role에 control schema의 DML/sequence/function과 schema_migrations SELECT를 부여한다. fake_runtime 접근은 부여하지
않는다. 현재 UoW가 process별 table privilege를 분리하지 않아 네 runtime role의 control 권한 폭은 같다. 서로 다른
credential로 회수/교체 경계를 만들었지만 DB 침해 blast radius의 최소화는 아직 완료되지 않았으며 D1 후속에서
권한 행렬을 더 좁히거나 그 위험을 첫 배포판의 명시 제약으로 승인해야 한다.

운영 bootstrap은 pilot config의 migration DB owner credential을 재사용하되 기존 canonical plan hash,
advisory lock, atomic receipt/audit, replay/rollback 계약을 그대로 사용한다. 새 bootstrap 구현이나 회계기는 없다.

## process health·restart·rollback

`/health/live`는 HTTP process가 살아 있고 profile이 무엇인지 만 말한다. 새 `/health/ready`는 현재 process DB
credential로 연결해 package의 migration 001..057 이름과 checksum이 **정확히** 같은 경우만 200이다. DB 단절,
권한 부족, 누락/추가/변경 migration은 상세 비밀 없이 503이다. readiness는 agent route, cluster/GPU allocation,
source freshness, fence/release 권한 또는 사용자 작업 실행 가능성을 주장하지 않는다.

process restart는 migration을 실행하지 않으며 DB의 내구 command/receipt/lease를 기존 worker 복구 계약으로 다시
읽는다. schema downgrade는 지원하지 않는다. 배포 실패 시 새 process를 중지하고 schema057과 호환되는 검토된
동일 release로 되돌린다. config/service 제거와 DB·archive·사용자 PVC/모델 삭제는 서로 다른 작업이다. uninstall이
원장, Unknown hold, raw evidence 또는 사용자 저장소를 삭제·해제해서는 안 된다.

## 검증 범위와 남은 D1

새 `/tmp` PostgreSQL에서 시험 TLS 종단→SCRAM→Unix-only DB를 사용해 five-role
`migrate → A1 bootstrap → check`를 실제 subprocess로 수행했다. TLS proxy는 pgserver build의 OpenSSL 부재를
보완한 시험 도구이며 운영 DB topology가 아니다. private/symlink/mode/hash/cert-key/release/architecture/다른
endpoint·공유 role·TLS downgrade/override 부정 시험, role grant replay, fake_runtime 거부, live/readiness 분리와
기존 local subprocess 호환을 검증했다.

P2-D1은 아직 부분 완료다. 다음 D1 묶음은 실제 service/container manager와 immutable image 설치, catalog/
provisioner/access issuer private 파일 전체 preflight, log sink/retention/disk-full, 실제 managed DB TLS·backup 책임,
process별 더 좁은 DB 권한, restart/rollback/uninstall 실행기와 새 환경 문서 재현이다. 실제 controller version/RBAC/
CNI/cluster apply도 현재 승인과 대조하기 전에는 수행하지 않는다. P3 backup/restore 수용과 P1 실제 allocation/
fence/release는 별도 gate다.
