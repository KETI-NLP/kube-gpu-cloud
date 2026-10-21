# P2 — pilot 제한 접근 gateway의 API TLS 결속

2026-10-22 / 기준55ba79c / 개발v0.829 후속 / schema062.
[현재 상태](status.md) · [검증](../evidence/pilot-access-gateway-tls-2026-10-22.json).

## 실제 미구성과 재현한 결함

현재 주체/cluster·namespace/node UID·boot·Secret UID/비release/OIDC를 확인하고 기존 API 설정의 존재 여부만 읽었다. access_issuer·cluster_issuer·reader_provider·log_provider·gateway_tls는 모두 미구성이었다. 값/키/DSN은 출력·보존하지 않았고 이 설정 검사 단계의 제품 API/DB 호출·Kubernetes 변경0이다. 이어 같은 pinned issuer/원래 두 주체·API TLS로 실제 GET3회(operator.me/user.me/project inventory scopes)를 수행했다. 해당 project inventory scope 항목은0이며 이는 전역 agent 부재나 새 source 생성 허가가 아니다. API Pod UID/같은 image/Ready와 임시 tunnel 종료를 확인했고 비GET·신규 source/scope/lease/자격·Kubernetes/직접 DB 변경0이다. 이 사실을 GPU Unknown 차단의 원인으로 확대하지 않는다.

별도 LOCAL private 설정은 기존 API cert/key·올바른 pilot 계약을 사용해도 loader가 gateway_tls 존재만으로 무조건 거절했다. 원래55ba79c loader 함수의 동일 입력 거절을 재현했고 외부 I/O0이다. 기존 gateway는 local loopback 경로만 있었으며 pilot API의 별도 TLS listener와 결속하는 계약이 빠져 있었다. 단순히 local profile로 바꿔 이 조건을 우회하지 않는다.

## 기존 경로의 최소 결속

생산7파일·TEST2파일(기존1개 보정/신규1개)만 변경했다. 새 API/DB schema·issuer 상태 권위·물리 권위·회계기는 없다.

- contracts.access_gateway.gateway_origin은 고정 정규 HTTPS origin만 검사한다. DNS 조회·발견·redirect·현재 권한 수용을 하지 않는다. userinfo/path/query/fragment·비정규 IP/port·scope-zone/wildcard/공백은 거절한다.
- GatewayTLS의 legacy load는 기존 loopback 계약 그대로다. 명시 pilot_api_tls가 있으면 같은 API cert/key 경로·certificate SHA·listener port를 결속한다. private key를 다른 경로/키로 바꾸거나 인증서 hash를 바꿀 수 없다. advertised origin은 설정된 listener port를 사용하고 클라이언트가 정상 CA/hostname TLS를 검사한다. 별도 TLS 종료/L4 포트 변환/HA 지원을 추가하지 않았다.
- pilot loader는 api/openapi/check에서 이 결속을 검사한다. migration/worker 등은 API private gateway 키를 읽거나 설정을 넘기지 않는다. direct build도 issuer/DB 등 외부 구성 전에 gateway 오류를 거절한다.
- main의 pilot API는 기존 api_tls의 host/port/cert/key를 그대로 사용한다. legacy gateway의 loopback certificate override를 pilot에 적용하지 않는다. 동일 port의 DNS 이름이 localhost가 아니라도 legacy 분기로 되돌리지 않는다.
- 계정 분리 projection은 API에만 gateway를 남기고 이미 있는 API private-key credential 경로를 재사용한다. worker로 전파하거나 같은 키를 별도 복제 자격으로 만들지 않는다. root/owner 소유 non-writable CA/공개 cert와 owner-private key/token 조건을 분리했으며 provider token의 기존 조건은 유지했다.
- CLI kubeconfig/exec 경로는 고정 HTTPS origin/CA를 서버 descriptor와 정확히 대조한다. 임의 proxy-url/tls-server-name/insecure·OIDC token 내장/전달을 허용하지 않는다. 제품 HTTP client의 --connect-address는 client-go에 승계되지 않으므로 그 옵션을 사용한 kubeconfig export를 명시 거절한다. gpuctl의 기존 loopback TLS transport 자체는 변경하지 않았다.

gateway_tls는 기존 필드 형태를 유지한다. 예를 들어 아래 설정은 반드시 같은 raw api_tls.certificate_file/private_key_file 및 SHA/listener port와 결속해야 한다. 실제 연결 가능한 주소·SAN·CA·reader 신원은 실제 설치 수용에서 별도로 확인한다.

```json
{
  "gateway_tls": {
    "origin": "https://api.team.example:8443",
    "ca_file": "/runtime/api-ca.pem",
    "cert_file": "/runtime/api.crt",
    "key_file": "/runtime/api.key"
  }
}
```

이 입력이 issuer를 활성화하거나 키/reader/RBAC를 생성하지 않는다. 실제 issuer/provider가 없는 현 pilot은 이번 코드만으로 발급 준비가 되지 않는다. 권한/세션·owner·원래 namespace/attempt/UID·현재 revision·철회 generation·exact server/CA의 기존 중앙 심사와 원자 감사는 그대로다. inference 사용량/usage-release·Credit 경로 및 NRI/Unknown 해제 조건을 바꾸지 않았다.

## 검증 수준

최종 source2109에서 관련9파일 **334수집/실제 call334/통과334(신규46/기존288),1002phase/550.473초·실패/오류/skip0·경고2·원래 pytest/driver exit0**다. 수집 literal/각 setup-call-teardown/JUnit/원래 PID birth·정상 종료/source 전후·새 /tmp PG pidfile0을 대조했다. 전체 프로젝트 수집/실행0이고 후보43/직전56·이전 소스 통과를 합산하지 않는다.

새 시험은 API-only loader와 계정 projection, 잘못된 origin/cert/key/hash/port 거절, 외부 constructor 이전 거절, 기존 listener 보존, 동시 current16개와 재구성·CA 변조 실패를 포함한다. LOCAL HTTPS는 실제 TLS handshake/정상 hostname 및 잘못된 hostname 거절·ambient proxy 미사용을 확인했다. TEST 새 /tmp PostgreSQL의 합성 사용자/reader/attempt에서 비소유자/잘못된 server binding 거절·재구성 후 기존 세션·철회 후 거절을 검증했다. 이것은 실제 pilot/OIDC provider·reader RBAC·GPU 수용이 아니다. 관련 기존 API/DB·native kubectl exec·process 재시작/철회·TLS/중앙 권위 회귀도 별도 실제 호출로 실행했다.

contracts/CLI/server wheel3개만 cached build tool161로 offline 재빌드하고 원래4개 SHA를 유지했다. 전체7 wheel/868 payload/RECORD/metadata/dependency·새 독립 환경의31 dependency/CLI27을 검증했다. 원래 wheel·image와 agent/native/node prefix를 덮어쓰지 않았다. 현재 실제 pilot은 authority-5947e17/867이며 새 image 빌드/반입/rollout·새 key/권한·실제 자격 발급·GPU/DB 변경0이다.

초기 private inspect.py의 표준 모듈 이름 충돌은 외부 조회 전 exit1이며 private entry 이름만 수정했다. format 전 정적 지적·후보43은 별도 보존한다. SQL001..062/uv.lock/원본11/동결45·직전122+외부 private3 SHA를 보존했고 감사114자료를 결속했다. 민감 현재 DB의 새 목적지 거절을 다른 경로로 우회하거나 새 dump를 받지 않았다.

## 다음 필수 개발·실제 수용

공식 Kubernetes 공급 경로에 API-only issuer/reader/gateway 입력과 worker에게 없는 private material을 연결한다. 현재 project inventory scope 항목0을 가짜 agent/source로 채우지 않는다. 먼저 기존 serving scope/실행 graph와 agent 기반 접근 target의 결속을 확인하고, 그 실제 scope/source/attempt와 dedicated GET-only reader의 실제 현재 신원/권한을 확인한다. write-capable route SA를 reader로 사용하지 않는다. 필요한 키/권한/대상 변경분은 구체 계획으로 기존 승인과 대조하며 준비·서명·ACK를 발급/실행/물리 권위로 승격하지 않는다.

그 뒤 같은 설치의 공식 API/CLI에서 요청→승인→소유자 제한 자격 발급/조회→비소유자·주소/CA 변조 거절→철회/재시작을 실제로 수용한다. canonical origin이 실제 client-go에서 도달 가능한지·같은 TLS/UID 격리인지도 확인한다. local TEST validator나 개인 driver를 실제 수용 절차로 대신하지 않는다.

P1 적격 원래 복구 또는 구체 공유 물리 위험 분리·현재 scope→동일 원래 source-S1/Raw/archive/headACK·유실/재시작→실제 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드, 동일P2 실행·P3 최신 dump 목적지 승인/동일 시점 복원·외부 source/key/epoch custody/고정 장애·RPO-RTO/최종 안정 source 전수는 남는다. 완료한 공급/rollback/기존 archive 복원·OS/ALL/같은 승인을 반복하지 않는다. DB35/Unknown 우회0·첫 팀 배포판/RC 미완료다.
