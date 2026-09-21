# 사용자 추론 control-plane TLS·실제 제품 조합

v0.90, 2026-09-21. 기반 `e76c6c6`. [시험 범위](serving-composition-live-review.md), [현재 상태](status.md)를 함께 읽는다.

## 계약과 모듈 경계

기존 `user-serving-gateway-binding-v1`/gateway route는 엔진 HTTPS 경로로 유지한다. 새 `user-serving-control-gateway-binding-v1`은 `user-serving-control-plane-v1`을 포함하고 `user-serving-control-route-v1`과만 결합한다. 구형 route로 내리거나 다른 binding의 transport를 사용하면 실행/호출을 거부한다. DB schema051과 기존 상태 전이는 바꾸지 않는다.

control-plane은 frontend literal IP, API listen port/DNS 이름/CA SHA256, API TLS Secret UID/resourceVersion, DB와 Kubernetes API의 literal IP/port/TLS 이름/CA SHA256을 고정한다. multicast·unspecified·loopback·link-local은 거절한다. DNS 서비스나 임의 URL을 새 목적지로 해석하지 않는다. 이번 실제 수용은 IPv4이며 IPv6/CNI 전반의 동작을 수용한 것은 아니다.

`serving_gateway_network`는 기존 engine/DNS 정책에 지정 frontend→API ingress와 DB/Kubernetes API egress만 더한다. 전체 정책 집합과 각 spec·UID를 기존 route 검사에서 대조한다. API TLS Secret은 gateway namespace에 있고 immutable/type/key 집합·CA hash·UID/resourceVersion을 검사한다. 현재 gateway Pod/SA/spec/Ready·restart 및 엔진 Secret 검사를 함께 적용한다. NetworkPolicy는 L3/L4 경계이며 TLS·사용자 인증은 별도로 필요하다.

`ServingControlTLS.load`는 private config를 읽어 CA hash/형식·API cert/key·명시 DNS SAN·비밀번호 파일 권한을 검사한다. DB는 `hostaddr`를 고정하고 `host`를 TLS 이름으로 사용해 `sslmode=verify-full`, `gssencmode=disable`로 접속한다. catalog의 모든 Kubernetes transport는 승인 주소/포트/CA와 같아야 한다. API는 해당 port의 TLS listener로 실행하고 proxy header 신뢰를 끈다. 일반 config의 loopback 기본값은 유지한다. `database_url`/기존 `gateway_tls`와 control 설정을 동시에 넣을 수 없다.

catalog는 로컬 설정과 완전히 같은 control binding만 engine에 연결한다. route reader는 외부 호출 직전 현재 정책·신원·승인·Pod 세대를 재검사한다. 이것은 시작 시 private catalog snapshot이며 내구 registry/hot reload나 지속 drift observer를 구현하지 않는다.

실제 Core Pod 응답에서 `hostNetwork`, `hostPID`, `hostIPC`의 false 값이 생략되는 것을 확인했다. 실행 신원 검사는 이 세 필드에만 생략=false를 적용한다. true·null·숫자0은 거절하고 나머지 격리 필드는 명세와 명시적으로 일치해야 한다. 일반 JSON projection 규칙은 완화하지 않는다.

gateway와 개발 DB의 동시 측정에서 DB가 약8~10ms 뒤에 있었고, 기존 `0 <= DB now - observed_at <= 5초` 검사가 정상 객체를 미래 관측으로 거절했다. catalog는 이제 짧은 별도 DB transaction에서 관측 시작 시각을 얻고 transaction을 닫은 뒤 두 번의 graph GET을 수행한다. DB 기준 시작 시각을 witness에 넣으며 5초 신선도 조건은 유지한다. 따라서 host 시계 차이를 허용하되 6초가 걸린 조회는 여전히 거절한다. ±1시간의 합성 host skew와 느린 읽기 거절, 외부 조회 중 transaction 부재를 시험한다. 호스트 시각을 수정하거나 NTP 정상 상태를 주장하지 않는다.

## 사용자 흐름·권한·회계

일반 사용자 draft→reserve, 운영자 prepare→route 등록, 사용자 start, 전용 user-serving-worker의 LWS 생성, 운영자 backend 등록, 사용자 invoke/replay→stop 흐름이다. 운영자 권한·owner/current policy·revision/If-Match·idempotency는 기존 서비스가 담당하며 TLS 경로가 이를 우회하지 않는다. CPU 프로그램/JSON은 사용자가 정한다. 운영자는 실행 위치·고정 transport·인증 자료를 승인한다.

실행 의도가 발송된 뒤 stop으로 LWS API404가 되어도 물리 반환 증거가 아니다. hold는 Unknown을 유지하고 Charge/환급을 만들지 않는다. invocation은 기존 내구 journal로 단일 발송·현재 상태 replay를 처리한다. 독립 양 rank 사용량/종료/fence에 의한 Credit 정산은 후속 티켓이다.

## 실제 검증 구성과 복구

개발 호스트가 새 임시 PostgreSQL과 orchestration을 실행하고 클러스터 gateway Pod는 실제 제품 API 및 전용 worker를 실행한다. frontend Pod가 literal gateway IP에 DNS SNI/CA를 검증하며 HTTPS로 접속한다. gateway는 실제 Kubernetes API와 실제 두 worker의 CPU 엔진에 연결한다. 테스트 프로그램은 sum/squares이며 실제 GPU 모델 수용과 구분한다.

```mermaid
flowchart LR
    F["frontend Pod · spark"] -->|"API TLS · 인증"| A["API + worker · workstation1"]
    A -->|"고정 CA/IP"| K["Kubernetes API · workstation2"]
    K --> L["LWS · 두 CPU rank"]
    A -->|"엔진 HTTPS"| L
    A -->|"verify-full TLS"| T["시험 TLS 종단 · 개발 호스트"]
    T -->|"private Unix · SCRAM"| D["새 임시 PostgreSQL"]
```

현재 로컬 pgserver 배포 바이너리는 native SSL을 지원하지 않는다. 시험 전용 `serving_composition_db_tls`가 PostgreSQL SSLRequest/TLS를 종단하고 소유자 전용 Unix socket으로 임시 DB에 연결한다. gateway/노드 SNAT 주소만 허용하고 SCRAM 비밀번호·TLS 검증을 적용한다. 임시 API 역할은 control 테이블 권한과 기존 미실행 검사에 필요한 `fake_runtime.executions` SELECT만 사용하며 superuser가 아니다. 네트워크 구간 TLS와 내부 Unix 구간을 구분해 기록한다. `pg_stat_ssl=false`는 Unix backend의 값이며 암호화된 네트워크의 증거는 TLS 종단 기록과 실제 verify-full 연결이다. 이것을 운영 PostgreSQL TLS/HA 배포로 사용하지 않는다. 잘못된 비밀번호·서버 이름·평문 연결 거부를 별도 시험한다.

catalog 변경은 이번 시험에서 API/worker 프로세스 재시작으로 적용한다. supervisor revision ACK 뒤 새 TLS readiness를 확인한다. Pod restart count는 0이어야 한다. 독립 bootstrap Pod deadline900초, engine 할당240초/시작창30초, GPU0, 새 scope만 사용한다. 정확한 quota·RBAC·25개 bootstrap 범위는 검토서를 따른다.

실패 시 소유 Pod 상태/로그와 임시 PG 로그를 보존한다. API/worker 중지, TLS 종단/임시 DB 종료, 소유 UID 조건부 삭제와 사후404, executor401, 기존 controller4/webhook2 설정 hash를 확인한다. 물리 반환/Credit의 증거로 대체하지 않는다. 파일/인증 자료는 private이며 검증 JSON에 토큰·비밀번호·키를 넣지 않는다.

## 후속 구현과 완료 기준

| 티켓 | 구현 대상 | 검증 기준 |
|---|---|---|
| UW-LWS-2d | 내구 placement registry·CAS/폐기·준비 조율 | 중복/경합/폐기 중 prepare가 현재 단일 승인만 사용, 외부 조회 중 DB lock 없음 |
| UW-LWS-3d | drain·실행 중 양 rank 장애/재시작·지속 drift 관측 | 새 호출 차단·진행 중 호출의 확정/Unknown 보존·타 UID 삭제0·재발송0 |
| UW-LWS-4-account | 독립 사용량/전체 반환·fence·Credit | 양 rank 구간과 rate snapshot 대조, 불명 hold 유지, 중복 보고/재시작에 이중 차감0 |
| UW-LWS-4-gpu | 사용자 실제 멀티노드 GPU 모델 추론 | 정확도·분할 실행·양 GPU 사용·중단/기한·사용량/정산을 같은 여정에서 대조 |
| OPS | 실제 OIDC·운영 DB/TLS·배포/backup/복구/HA | 제공자/운영 환경 확정 후 별도 수용; 현재 local-development를 운영 인증으로 간주하지 않음 |

## 근거

Kubernetes [NetworkPolicy 문서](https://kubernetes.io/docs/concepts/services-networking/network-policies/)에 따라 Service 주소 변환과 정책 적용 순서를 보편적으로 가정하지 않고 현재 literal endpoint/CNI에서 검증한다. PostgreSQL [SSL protocol flow](https://www.postgresql.org/docs/current/protocol-flow.html#PROTOCOL-FLOW-SSL)와 [message formats](https://www.postgresql.org/docs/current/protocol-message-formats.html)의 SSLRequest 구조를 시험 TLS 종단에 사용한다.

## 실제 시험에서 수정한 경계

실패마다 새 scope를 사용하고 정리한 뒤 재시험했다. 원시 기록은 `.local/workloads-v090/`에 보존한다.

| run | 관측 | 조치 |
|---|---|---|
| live-sum | 내장 PostgreSQL native SSL 미지원, bootstrap15개 회수 | 별도 fixture에서 재현하고 시험용 TLS 종단/Unix SCRAM 구성으로 분리 |
| live-sum-2 | Credit enforcement 요청428 | 시험 요청에 If-Match0 추가, 실제 API bootstrap 회귀 |
| live-sum-3 | prepare DB503 | 비-superuser 역할에 기존 미실행 검사 테이블 SELECT 추가 |
| live-sum-4 | 초기 API TLS readiness20초 초과 | 제한60초와 재시도 오류 기록 추가; 예약/실행 기한 유지 |
| live-sum-5 | webhook 선택 범위 불일치409 | 새 engine namespace의 기존 선택 라벨 누락 보완; 기존 webhook 변경0 |
| live-sum-6 | 실행 graph witness503 | 실제 Pod API의 생략된 host false 기본값만 허용; true/null/숫자 거절 |
| live-sum-7/8 | graph 일치 후 freshness409 | DB가 gateway보다 약8~10ms 뒤임을 직접 측정, DB 관측 시작 시각으로 수정 |
| live-sum-9 / live-squares | API 전체 여정·결과20/60·중단·정리 통과 | 각25bootstrap 정리·executor401·Unknown135,000μC 유지·Charge0 |

이 시험에서 발생한 DNS/프로세스 시작 지연과 초기 실패를 제외한 성공률이나 운영 SLA를 주장하지 않는다. native DB TLS/실제 SSO/독립 반환은 이 증거로 대체하지 않는다.
