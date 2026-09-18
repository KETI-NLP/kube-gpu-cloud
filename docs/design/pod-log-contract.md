# v0.36 명시 로그 권한·Pod UID 로그 조회 — R-07b4-b2-l

2026-09-18. 기존 [native watch](native-watch-contract.md)와 [sampled follow](stream-follow-contract.md)는 Job/Pod 요약이다. 이번 API는 로그 내용을 읽으므로 별도 승인과 별도 upstream 신원을 요구한다. API/CLI만으로 사용할 수 있으며 로그를 자동으로 수집·보관하는 제품은 아니다.

## 권한과 데이터 모델

schema027은 access_leases.profile에 `workload-log-reader@1`과 `project-log-reader@1`을 추가한다. 기존 observer 행·승인·회계 원장을 변경하거나 로그 권한으로 변환하지 않는다. profile/profile_version 변경을 막는 DB trigger를 두어 권한 종류를 바꾸려면 새 lease 요청과 운영자 승인이 필요하다. 갱신은 기존처럼 Requested로 돌아가며 재승인을 요구한다.

| profile | 실행 객체 범위 | 로그 |
|---|---|---|
| workload-observer@1 | 본인이 제출한 attempt의 기록된 UID 요약 | 403 |
| project-observer@1 | 승인 project의 기록된 UID 요약 | 403 |
| workload-log-reader@1 | 본인이 제출한 attempt의 기록된 UID 요약 | 해당 실행의 고정 container |
| project-log-reader@1 | 승인 project의 기록된 UID 요약 | 명시 승인된 project 범위의 고정 container |

현재 principal/membership/승인자·agent·lease/session/issuer·reader provider 권한 검사를 유지한다. 기존 cluster credential audience와 세션을 사용하되 로그 요청 때마다 **현재 DB profile**을 확인한다. profile 이름은 로그 내용을 승인한다는 의미이며 로그 안의 비밀을 자동으로 모두 지운다는 보장은 없다.

log provider는 `log_provider` 설정의 `restricted-log-v1`, 전용 `access-logger` SA다. 기존 `reader_provider`와 id·SA UID·token hash가 달라야 한다. 고정 cluster/namespace/agent/source pin, literal-IP TLS origin과 CA hash·0600 token 파일 규칙을 재사용한다. worker 프로세스는 두 provider의 credential을 읽지 않는다.

권한 검증은23개 SSAR이다. 허용은 이름이 고정된 두 namespace GET, 실행 namespace pods GET/LIST, pods/log GET뿐이다. Job GET/LIST·변경·watch, Pod watch/exec/create, default namespace 로그·민감 자원·권한 발급은 거절해야 한다. SSR로 전용 SA 이름/UID/그룹도 확인한다. 실제 모든 부정 요청을 실행한 증거와 SSAR를 혼동하지 않는다.

기존 provider registry·revision/epoch/hash·5분 검증 기한·관리자 권한 gate를 재사용하며 별도 `/api/v1/log-provider`와 `:verify`, `:activate`, `:revoke`를 제공한다. logger가 중지돼도 일반 reader 설정을 바꾸지 않는다. 로그 조회는 유효한 reader 세션과 현재 logger 활성 상태를 둘 다 요구한다.

## API·상태 모델

`GET /api/v1/cluster-reader/{lease}/attempts/{attempt}/pods/{pod_uid}/logs`

TLS gateway와 cluster credential을 요구한다. query는 `follow=true|false`(기본false), `tail=1..1000`(기본100), `seconds=1..30`(기본30)만 허용한다. Accept는 NDJSON 또는 wildcard다. 중복 query·container/name 선택·previous·since·selector·사용자 URL·impersonation은 거절한다. 이름 기반 `kubectl logs` proxy는 추가하지 않는다.

```json
{"version":1,"type":"chunk","sequence":0,"pod_uid":"UUID","container":"cpu","text":"cpu-smoke\n"}
{"version":1,"type":"end","sequence":1,"pod_uid":"UUID","container":"cpu","reason":"SourceClosed"}
```

Preparing → Streaming → Completed/Interrupted → Closed. 성공 종료는 SourceClosed 또는 DurationReached다. 시간 종료는 그때까지 읽은 부분 조회가 끝났다는 뜻이며 로그 전체를 받았다는 뜻은 아니다. 정상 source EOF에는 UTF-8 미완성 bytes가 없어야 한다. 장애/초과/회수에는 end 없이 연결을 종료하며 client는 LogInterrupted를 반환한다. 빈 로그의 end만 있는 응답도 정상이다. sequence는 연결 내부 순서이며 재생 cursor가 아니다.

로그 요청은 읽기 전후 현재 권한과 실행 증거를 검사한다. 로그 열람 준비가 승인되면 `cluster.logs.open` 감사에 request UUID·lease/profile/version·attempt/Pod UID·container·session/logger revision·tail/follow/seconds만 남긴다. 로그 내용·토큰·upstream 오류 text는 저장하지 않는다. 이 이벤트는 요청 승인 증거이며 client 수신 완료 증거가 아니다. profile 요청/승인/회수 이력에도 profile/version을 기록한다.

## UID와 container 연결

공식 [Pod log API](https://kubernetes.io/docs/reference/kubernetes-api/workload-resources/pod-v1/#read-log)는 Pod 이름으로 요청한다. 따라서 이름만으로 권한을 부여하지 않고 다음 절차를 수행한다.

1. 현재 cluster session의 lease가 명시 log profile인지 검사한다. attempt 소유권/승인 project와 agent ACK에 기록된 execution_objects Pod UID·Job UID 증거를 조회한다.
2. agent runtime으로 container 이름을 결정한다: 고정 CPU→`cpu`, 고정 GPU/DDP→`gpu`. client가 container 이름을 넘길 수 없다. 이 mapping은 일반 임의 workload/sidecar 지원을 뜻하지 않는다.
3. pinned namespace의 bounded Pod list로 해당 UID를 찾고 cluster/namespace UID를 읽기 전후 확인한다. Pod controller는 기록된 Job UID의 Job/batch/v1 하나여야 한다.
4. restartPolicy Never, 단일 정상 container, 일치하는 containerStatus·restartCount0·비어 있지 않은 containerID를 확인하고 Pod 이름과 containerID를 고정한다. Pending/재시작/다중 container/알 수 없는 runtime은 거절한다.
5. 고정 이름/container의 upstream log를 읽는다. bytes는 먼저 대기 버퍼에 두고 Pod UID/controller/containerID 및 모든 현재 권한을 재확인한 뒤에만 공개한다. 매 출력 직전에도 다시 검사한다.
6. idle 중에도 독립 검사를 수행한다. 이름 재사용·namespace 교체·container 재시작·DB 장애·logger/reader/issuer/승인 회수는 연결을 닫고 대기 bytes를 폐기한다.

Kubernetes 이름 기반 log API에는 요청한 UID를 조건으로 넣는 필드가 없다. 검증 시점 사이의 변경을 단일 원자적 작업으로 만들었다고 주장하지 않는다. 불변 UID의 재사용이 없다는 Kubernetes 객체 신원 가정 아래, 매 공개 전에 동일 UID/container가 계속 관측되는 경우에만 내보낸다. 이미 socket/client에 전달한 bytes는 회수할 수 없다.

## 수치 한도와 전송 안전

| 항목 | 제한 |
|---|---|
| 수명 | 1~30초, 종료 직전 최종 검사/전송 최대1초 추가 |
| 권한/신원 검사 | idle0.5초 간격·검사0.75초; 각 공개 직전 검사 |
| 준비·send | 준비2.5초, send0.25초 |
| wire frame/연결 | 64KiB/256KiB, end 공간1KiB 예약, 초과 시 성공 종료 없음 |
| upstream bytes | 최대256KiB, 2048byte 조각으로 검증; UTF-8 incremental strict decoder |
| tail | 기본100, 최대1000줄; 무제한 전체 과거 로그 없음 |
| 연결·동기 작업 | follow/watch와 공유: lease2/process8, 동기4/queue0. timeout 뒤 실제 작업이 끝날 때까지 실행 슬롯 유지 |

upstream에 previous=false, insecureSkipTLSVerifyBackend=false, limitBytes=256KiB+1을 고정한다. Kubernetes의 limitBytes는 정확한 byte 수를 보장하지 않으므로 독립적인 실제 수신/JSON wire 상한을 적용한다. redirect·ambient proxy·임의 DNS·압축 응답을 거절한다. Kubernetes serializer 협상을 위해 요청 Accept는 `*/*`로 보내되 source 응답은 text/plain만 받고 product 응답은 no-store NDJSON만 내보낸다.

서버와 CLI는 ensure_ascii JSON 인코딩으로 ESC·제어문자·Unicode 방향 제어문자까지 escape한다. CLI에 raw 출력 옵션은 없다. Python client가 반환하는 dict의 text를 다른 프로그램이 표시할 때에도 JSON escaping을 유지해야 한다. 버퍼/연결 제한은 process-local이며 운영 HA 전역 quota나 부하 수용 결과가 아니다.

## API/CLI 사용과 회계

새 로그 profile로 lease를 요청하고 승인·세션 provision을 받은 뒤, 운영자가 logger를 검증/활성화한다. `cluster access log-provider-show`, `log-provider-verify|activate|revoke --revision ... --reason ... --key ...`로 관리할 수 있다. 기존 `objects` 명령에서 허용 Pod UID를 얻는다.

```bash
gpuctl --url HTTPS_GATEWAY --ca-file GATEWAY_CA --token-file PRIVATE_LOGIN_TOKEN cluster access logs LEASE ATTEMPT POD_UID --tail 100 --follow --seconds 30
```

Python `Client.pod_logs(...)`는 generator다. 단기 cluster credential을 한 번 발급하며 자동 재연결/갱신·로그 보관을 하지 않는다. 소비 중단 시 generator 또는 client를 닫는다. 로그 조회는 Credit·quota·할당 interval·종료 판정을 수정하지 않으며, 로그 접근 회수만으로 실행 중인 작업을 취소하지 않는다.

## 요구사항 추적과 후속

| 요구/티켓 | 구현·검증 기준 | 후속 경계 |
|---|---|---|
| UR-01, AC-03/04, R-07b4-b2-l | 명시 profile·불변 profile·별도 logger·본인/명시 project·observer403·타인404·현재 세대/만료 | 운영 OIDC·조직별 승인 정책 |
| R-07b4-b2-l 전송 | UID/controller/container 교체 시 bytes 차단·UTF-8/JSON escaping·end 없는 EOF·byte/시간/느린 소비자 | 임의 container/previous/보관·검색·범용 로그 수집 제외 |
| FR-07/14/15/46, UR-02 | 실제 CPU 로그·실행 중 회수·Credit 불변·별도 자원/SA 정리 | GPU/DDP 로그 실제 수용, 물리 소비 상한 |

검증 결과는 [개발 증거](development-evidence.md)와 [인계 상태](status.md)에 기록한다. 운영 endpoint/CA·OIDC·HA/전역 연결 제한·독립 deadline·범용 학습/멀티노드 추론은 별도 수용 대상이다.
