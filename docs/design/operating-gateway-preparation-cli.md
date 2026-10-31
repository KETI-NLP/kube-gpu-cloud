# Gateway 입력 준비 CLI와 로컬 수용

2026-10-31 · 기준 e92157f7 · v0.829 후속 · DB schema066.
[검증 기록](../evidence/operating-gateway-preparation-cli-2026-10-31.json) ·
[직전 실제 R2 gateway 수용](operating-r2-gateway-acceptance.md).

## 이번 완료 범위

P2의 재현 가능한 설치 여정을 위해 기존 `scripts/release_pilot_serving_gateway.py`에
클러스터·DB 접속 없는 `prepare`와 `verify-prepared` 명령을 추가했다.
기존 설치 입력의 API/사용자 worker 역할, issuer, 개인키와 release manifest를 재사용한다.
새 DB·역할·자격·회계기를 만들지 않는다. 기존 phased install/현재 권한/UID 검증 함수와
오프라인 분기 뒤의 기존 main 본문은 AST 대조로 동일함을 확인했다.

기존 Python `prepare_inputs`/`initial`/`load_bundle` 계약을 그대로 사용한다.
원래 Secret 또는 List에서 지정 제품 namespace의 `gpu-platform-private-inputs` 하나를 고르고,
현재 pilot 계약/schema066·엄격한 JSON/base64·TLS PEM/서버 키쌍을 검사한다.
CA PEM과 키쌍 파싱은 실제 서버의 체인·SNI·유효기간·현재 권한 검증을 대신하지 않는다.
실행할 startup 코드는 저장소의 고정 모듈만 읽으며 입력 파일로 실행 코드를 지정하지 않는다.

새 출력은 owner0700 디렉터리, owner0600 `bundle.json`과 `preparation.json`이다.
입력 inode/바이트/소유자/권한과 출력 디렉터리를 작성 경계마다 재검사하고,
원래 디렉터리 FD를 유지한 exclusive 쓰기와 fsync를 사용한다.
symlink·hardlink·동일 바이트 inode 교체·작성 중 입력 변경·디렉터리 교체를 거절한다.
같은 출력에 동시 실행하면 한 번만 성공한다. 실패한 부분 출력은 보존하며 재개·덮어쓰지 않는다.
검증은 별도로 보관한 receipt SHA와 bundle SHA/본문/원래 inode를 대조하며 재실행 가능하다.
오류는 고정 문장만 출력하고 자격·키·원문·예외 본문은 출력하지 않는다.

receipt의 `cluster_mutation_performed`, `current_authorization_verified`,
`reservation_or_accounting_authority`는 모두 false다. SHA/receipt는 권한이나 allocation/fence 증거가 아니다.
성공 출력에는 receipt/bundle SHA와 namespace만 포함되며 원래 입력의 개인 값은 없다.

## 사용 방법

기존 설치 runbook의 의존성이 설치된 Python과 같은 저장소 체크아웃에서 실행한다.
plan은 기존 gateway plan 계약이며 현재 대상 metadata를 확인해 작성한 파일이다.
원래 private Secret bundle/release manifest와 이미 준비한 API/engine TLS 파일을 사용한다.
개인 입력의 바로 위 디렉터리는 owner0700, 파일은 owner0600이어야 한다.
TLS 디렉터리는 각각 `ca.crt`, `tls.crt`, `tls.key`를 포함한다.
다음 경로는 예시이며 실제 자격이나 자동 실행 지시가 아니다.

```sh
python -B scripts/release_pilot_serving_gateway.py prepare \
  --plan /absolute/private/plan.json \
  --original-bundle /absolute/private/original-secret.json \
  --release-manifest /absolute/private/release.json \
  --api-tls-directory /absolute/private/api-tls \
  --engine-tls-directory /absolute/private/engine-tls \
  --output-directory /absolute/private/new-gateway-bundle

python -B scripts/release_pilot_serving_gateway.py verify-prepared \
  --bundle /absolute/private/new-gateway-bundle \
  --preparation-sha256 RECEIPT_SHA_FROM_PREPARE
```

두 명령은 kubeconfig·DB DSN 접속 인자를 요구하지 않으며 네트워크 작업을 하지 않는다.
이후 실제 설치는 기존 `--phase initial|bind|access|activate` 명령의 별도 현재 권한·UID·journal 검사를 유지한다.
이미 수용한 R2 gateway22·기존 bundle/키/journal은 이번 작업 때문에 재생성하거나 재설치하지 않는다.
새 receipt를 과거 설치 이력의 권위로 소급 채택하지 않는다.

## 실제 시험 결과와 실패 구분

최종 관련 **7전체파일 202수집/202실행/202통과**, 실패/오류/skip/잔여 TMP PostgreSQL0이다.
새 `test_pilot_gateway_preparation.py`의29개가 포함된다. 실제 Python 자식 CLI의 prepare/verify/help와
비밀 비출력, 입력 오류, 중단 후 재시도 거절, 동시 실행, 파일/디렉터리 교체를 검증했다.
나머지는 기존 gateway bundle/프로세스/네트워크/catalog/route 생성·정리 회귀다.
TLS/HTTP는 로컬 소켓, DB는 새 `/tmp` PostgreSQL, Kubernetes 양성은 TEST이며 실제 클러스터 수용은 아니다.

첫 신규25개 실행은 공유 checkout 코드의 정상664 권한까지 거절해13통과/12실패했다.
이미 실행 중인 공개 저장소 코드는 owner 확인·world-write 거절과 inode/바이트 고정을 유지하되
정상 group-write를 허용하도록 보정했다. 개인 입력의0600/0700 조건은 유지한다.
보정 후25개는 통과했고 추가 경쟁4개를 더한 최종 결과만202에 포함했다.
첫 관련 실행은 소켓 생성이 금지된 sandbox에서115통과/87 setup 오류였다.
이는 `Operation not permitted`였으며 로컬 소켓 허용 환경에서 같은7파일을 재실행했다.
중간 통과/실패/오류와 재실행 결과를 합산하지 않는다.

최신 전체 **33,788은 수집만**이며 이번 전수 실행·통과0이다.
직전33,759 ID를 모두 유지하고 신규29 ID만 증가했음을 대조했다.
동일4,683 파일 snapshot과 JUnit을 보존했고 non-doc 소스 SHA를 재확인했다.
Ruff check/format3파일, mypy의 해당 operator1파일(import 추적 제외), diff 검사를 통과했다.
제품933파일 payload SHA `3ab4e1747590dbb9fe8a0d2a55ca9aab2b5dce4323ea042ebd18a4920c4b4657`는 유지한다.
새 image 빌드/import·host/native/DB/기존35DB/Unknown/Credit 변경0이며 SQL001..066·lock·원본11·동결45를 보존했다.

## 미완료와 다음 티켓

이번 증분은 P2 로컬 입력 준비 단계이며 P1 실제 GPU 또는 전체 P2/P3 완료가 아니다.
직전 실제 R2 gateway/초안/scope 상태는 위 실제 수용 기록의 검증 시점 상태이며 이번에 새로 실측하지 않았다.
native용 `gpu-platform-scoped` canonical10 설치와 이번 미사용 generic10의 원래 UID 조건 철회는
앞선 자동 안전 검토 차단/명시 범위 확인 상태로 남았다. 다른 도구로 우회하지 않았다.

다음 필수 **P1-O3/R2**는 해당 범위 확인 뒤 이미 렌더한 권한 정합성 연결·현재 권한/UID/정확 replay 검증,
같은 Draft/scope/gateway의 member 읽기/placement/catalog·예약 전 원래 중앙 소비자 handoff다.
그 뒤 실제 source/NRI/raw/archive/headACK/current/유실·재전송·재시작/GPU/LWS/TLS·운영 종료/독립 심사·
기존 비영 원자 정산/다중노드 → 같은 설치의 P2 공식 사용자/worker 여정 → P3 배포·장애·복구/RC·최종 전수다.
완료한 gateway/image/host 준비를 반복하거나 선택 기능·새 회계 경로를 추가하지 않는다. 첫 배포판은 미완료다.
