# v0.32 제한 Kubernetes gateway·kubeconfig·CLI exec

2026-09-18. R-07b3-a/b를 개발용 loopback TLS 범위로 구현한다. [v0.31 세션](cluster-session-contract.md)의 현재 승인·소유권·세대·단기 credential gate를 재사용한다. schema026을 유지하며 회계/Credit 원장·실행 이력은 변경하지 않는다. 운영 공개 endpoint·OIDC·일반 Kubernetes proxy는 후속이다.

## 경계와 모듈

`GatewayTLS` adapter는 명시 origin/CA/cert/private key 파일을 읽고, transport는 descriptor와 current 검사를 주입받는다. application의 `owner_objects`는 제품 로그인으로 현재 Active 소유자와 attempt 권한을 확인한다. `issue(..., attempt_id)`는 발급 트랜잭션 안에서도 attempt 권한을 재검사한다. Kubernetes transport는 요청 allowlist·응답 형식만 처리하고, upstream I/O·UID 필터·controller 검사·민감 필드 투영은 기존 reader adapter를 사용한다. CLI/client는 서버 package를 import하지 않는다.

API 설정의 `gateway_tls`는 다음 네 필드만 받는다. 서버는 HTTPS `127.0.0.1`와 명시 port에만 bind하며 origin은 listener와 같아야 한다. 개발용 TLS 인증서는 운영자가 준비한다. CLI도 명시 CA로 chain/hostname을 검증한다. key는 소유자만 읽는 일반 파일, 세 TLS 파일은 크기 제한·symlink 거절·현재 hash 재검사를 적용한다. 변경/삭제/권한 완화 시 gateway 요청을 차단한다. TLS 변경 후 서버 재시작·새 kubeconfig 생성이 필요하다. 운영 hostname/CA는 미확인으로 둔다.

```json
{
  "gateway_tls": {
    "origin": "https://127.0.0.1:8443",
    "ca_file": "/absolute/path/gateway-ca.pem",
    "cert_file": "/absolute/path/gateway-cert.pem",
    "key_file": "/absolute/path/gateway-key.pem"
  }
}
```

예시는 실제 배포 주소나 생성된 인증서가 아니다. upstream CA/SA와 downstream gateway CA/key는 별도 구성이다. worker/openapi는 TLS/private issuer 파일을 읽지 않는다. proxy headers와 access log는 비활성화한다. 열린 TLS 연결에 무한정 대기하지 않도록 graceful shutdown 상한은5초다. 이는 네트워크 응답 취소나 업무 트랜잭션 완료 보장이 아니며, 기존 명령/멱등성·회수 복구 규칙을 따른다.

## API와 객체 모델

| 경로 | 인증·결과 |
|---|---|
| GET /api/v1/cluster-access-leases/{lease}/attempts/{attempt}/gateway | 제품 로그인, 현재 Active 실제 소유자와 허용 attempt. server/CA base64/namespace/lease/attempt descriptor |
| POST 같은 경로의 :credential | descriptor의 server/CA를 명시 제출. 고정 구성 일치·현재 소유권 재검사 후 기존 최대60초 cluster credential. Idempotency-Key와 추가 body 필드 거절 |
| /kubernetes/{lease}/attempts/{attempt}/… | cluster credential만. discovery를 포함해 매 요청에서 lease/attempt 현재 권한 검사 |

Kubernetes server URL에는 lease와 attempt를 고정한다. 다른 attempt로 URL을 바꾸더라도 소유권·project 위임·agent 범위를 다시 확인한다. token의 권한 단위는 기존 lease이며 한 attempt에 암호학적으로 묶인 새 token 종류는 아니다. 따라서 같은 lease가 허용하는 다른 attempt는 권한 모델상 접근 가능하다. kubeconfig는 편의상 한 attempt를 선택한다.

| 지원 GET suffix | 결과 |
|---|---|
| /api, /apis, /apis/batch | APIVersions, APIGroupList, APIGroup |
| /api/v1, /apis/batch/v1 | pods 또는 jobs만 광고하는 APIResourceList; verbs get/list |
| /api/v1/namespaces/{승인 namespace}/pods[/{name}] | PodList 또는 최소 Pod |
| /apis/batch/v1/namespaces/{승인 namespace}/jobs[/{name}] | JobList 또는 최소 Job |

name은 UID 인가·투영이 끝난 목록에서만 선택한다. 동일 이름의 새 UID는 기존 권한을 상속하지 않는다. 목록은 기존 중앙 증거≤258개/고정 upstream 최대1000개·2MiB 제한을 따른다. spec/env/log/annotation/임의 label/hostIP는 노출하지 않는다. list metadata에 가짜 resourceVersion/continue를 만들지 않는다. Kubernetes 기본 namespace 목록이나 전체 namespace 조회도 지원하지 않는다.

응답은 JSON이다. kubectl의 Table/aggregated discovery 선호와 함께 plain JSON fallback이 있으면 JSON으로 응답한다. Table/protobuf만 요구하면406이다. GET 이외405, 미지원 resource·subresource404, watch/selector/continue/resourceVersion·중복/알 수 없는 query/impersonation400이다. `timeout=1s..60s`와 목록 `limit=0..1000`만 허용하며 query를 upstream으로 전달하지 않는다. timeout은 호환 입력이고 기존 upstream 자체 timeout을 바꾸지 않는다. limit보다 결과가 많으면413이며 `--chunk-size=0`으로 요청한다. 부분 결과를 완전한 목록처럼 반환하지 않는다. watch/log/exec/attach/portforward/write는 제공하지 않는다.

Kubernetes 경로의 처리된 오류는 Status/code/reason이며 DB 장애503, malformed UUID400, 잘못된 bearer401, 회수·기한/현재 승인 불일치403이다. 모든 응답은 no-store다. scope UID·current authority는 I/O 전후와 응답 직전에 재검사하며 권한 변경 중 수집한 buffer를 버린다. DB 잠금을 upstream I/O 동안 유지하지 않는다. discovery cache는 클라이언트의 경로 인식용일 뿐 서버의 현재 권한을 대신하지 않는다.

## kubeconfig·exec 흐름

CLI 생성은 현재 활성 소유자만 가능하다. JSON은 YAML의 부분집합이므로 결과는 `.yaml` 경로에서도 kubeconfig로 읽힌다. 파일에는 server/CA·namespace/context와 exec command/args만 있고 bearer·SA·관리자 credential·private key는 없다. 제품 로그인 token은 별도0600 소유자 파일 경로로 참조한다. Python interpreter/module와 파일 경로는 절대 경로로 기록하므로 해당 로컬 설치에 종속된다.

```bash
gpuctl --url https://127.0.0.1:8443 \
  --ca-file /absolute/path/gateway-ca.pem \
  --token-file /absolute/path/alice.token \
  cluster access kubeconfig LEASE_UUID ATTEMPT_UUID \
  --file /absolute/path/user-cluster.yaml
kubectl --kubeconfig /absolute/path/user-cluster.yaml get pods -o json
kubectl --kubeconfig /absolute/path/user-cluster.yaml get jobs -o json
```

부모 디렉터리는 먼저 존재해야 한다. 임시0600 파일→fsync→원자 게시를 사용하고 기존 경로는 `--overwrite` 없이는 거절한다. symlink 대상 덮어쓰기·token/CA와 같은 출력 경로를 거절한다. 기존 사용자 KUBECONFIG 파일 병합이나 전역 current-context 변경은 하지 않는다. 새 파일의 current-context만 설정한다.

exec는 client.authentication.k8s.io/v1, interactiveMode=Never, provideClusterInfo=true다. `KUBERNETES_EXEC_INFO`의 version·비대화형·server·CA와 TLS 우회/SNI/proxy 변경을 발급 전 검사한다. URL/CA가 수정된 kubeconfig에 credential을 내주지 않는다. 이어 고정 제품 API에 HTTPS로 접속해 같은 binding을 제출하고 서버에서 다시 검사한다. Python HTTP client는 환경 proxy/redirect를 사용하지 않는다. 제품 token은 private 일반 파일을 no-follow descriptor로 읽는다.

stdout에는 ExecCredential JSON(token/expirationTimestamp)만 출력한다. 오류는 credential 없는 stderr/비영 exit다. token은 client-go process의 메모리 cache에만 맡기고 kubeconfig나 CLI cache에 저장하지 않는다. 새 kubectl process마다 발급하므로 기존 lease당10회/60초 제한을 공유한다. 만료·회수·provider/issuer 변경 시 자동 lease 승인/provision/갱신은 하지 않는다. provider 증거300초/세션 기한과 소유자 재provision 규칙은 유지한다.

입출력 계약은 [Kubernetes exec authentication](https://kubernetes.io/docs/reference/access-authn-authz/authentication/#client-go-credential-plugins)과 [kubeconfig v1](https://kubernetes.io/docs/reference/config-api/kubeconfig.v1/)를 따른다. 설치된 kubectl v1.35.3으로 검증하며 전체 Kubernetes 기능 호환을 주장하지 않는다.

## v0.32 당시 검증·요구 추적·다음 티켓

[검사 코드](../../tests/test_kubernetes_gateway.py)는 임시 PostgreSQL과 TLS upstream fixture를 사용한다. 재현에는 PATH의 `openssl`과 `kubectl`이 필요하며 `.venv/bin/pytest -q tests/test_kubernetes_gateway.py`로 실행한다. 이 검사는 실행 cluster kubeconfig를 읽지 않는다. 실제 kubectl exec→제품 TLS API→UID 필터 reader→TLS upstream, Pod/Job 목록·단일 Pod·기본 출력, 재시작/회수, 다른 소유자·잘못된 attempt, 변조 binding·format/query·UID 교체·중간 회수·DB 단절·파일권한/원자 게시를 검사한다. 이 로컬 fixture는 두 TLS listener에 같은 시험 인증서를 사용한다. 각각의 origin과 사용자/SA credential 전달은 구분해 검사하지만 독립 운영 PKI 검증으로 계산하지 않는다. 실제 실행 클러스터의 workload나 SA를 새로 생성한 시험은 아니다. 이번에는 cluster/GPU 실행·설치·영속 DB 변경이 없다. [개발 증거](development-evidence.md)에 최종 수치와 최초 TLS 종료 실패/수정을 기록한다.

| 요구/티켓 | 이번 범위 | 남은 검증 기준 |
|---|---|---|
| UR-01, AC-01~07, R-07b3-a/b | API/CLI 전용 kubeconfig·현재 권한·제한 Kubernetes JSON read·개발 TLS | 운영 endpoint/CA·OIDC/배포·다중 사용자 실제 workload 격리 |
| R-07b4-a | 기존 세션/UID gate를 실제 kubectl 경로로 재사용 | 새 전용 시험 scope에서 두 실제 사용자/서로 다른 CPU workload·project 위임·UID 교체·회수/만료·DB/API 단절을 한 여정으로 측정; 모든 생성 자원 UID 정리 |
| R-07b4-b | 현재 bounded snapshot마다 재인가 | 회수 반영 SLO 수치와 장기 연결 timeout/backpressure/해제 정책을 먼저 결정한 뒤 watch/log 추가 |
| 운영·일반 실행 | 기존 quota/Credit·Unknown 회계·고정2-rank 학습 이력 유지 | 외부 restore anchor·HA/부하·일반 학습/멀티노드 추론·partition/fencing·독립 deadline |

광의 cluster_access=false를 유지하며 `kubernetes_reader=experimental-loopback-tls-exec-v1`은 TLS/issuer/provider/reader를 구성한 process에서만 표시한다. 원본268개 전체 요구의 완료율을 테스트 수로 환산하지 않는다.


## v0.33 실제 클러스터 연결 보완

[실제 접근 수용 계약](gateway-live-contract.md)에서 정상 CPU 실행 UID와 제한 kubeconfig 경로를 연결한다. upstream은 PodList/v1 또는 JobList/batch/v1을 먼저 검증한다. typed list의 개별 항목에서 생략된 kind/apiVersion만 상위 타입으로 보완하고 명시 충돌/null은 거절한다. 기존 UID/controller·현재 권한·민감 필드 제거 규칙은 그대로다. agent는 개발 loopback HTTPS에 명시 `--ca-file`로 연결할 수 있으며 별도 upstream CA와 혼용하지 않는다. 최종 실제 결과와 다음 stream 티켓은 새 계약/인계 문서를 따른다.
