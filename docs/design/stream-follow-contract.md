# v0.34 연속 상태 조회·stream 권한 계약

2026-09-18. R-07b4-b1 설계와 b2-a **sampled snapshot follow** 구현이다. Python API/CLI로 승인된 Job/Pod 상태를 반복 관찰한다. 기존 [gateway](kubernetes-gateway-contract.md)·[실제 접근 수용](gateway-live-contract.md)의 현재 권한/UID 검사를 재사용한다. v0.35에서 [native watch](native-watch-contract.md)를 별도 구현했다. 이 문서의 sampled follow와 구분한다. Pod log는 명시 권한을 갖춘 후속 티켓이다.

## 권한과 호환 범위

기존 `workload-observer@1`/`project-observer@1`은 요약만 허용한다. 연속 조회에도 같은 범위, 현재 principal/membership/승인자·lease/session/provider/issuer 세대·DB 기한·cluster/namespace/객체 UID가 적용된다. 시작 시 권한·실행 증거를 고정하고 변화하면 연결을 닫는다. 권한 복구/재provision 뒤 이전 연결을 부활시키지 않는다. 현재 DB 권한을 확인할 수 없으면 데이터를 내보내지 않는다.

Kubernetes watch는 resourceVersion을 바탕으로 변경 이력을 연결한다([공식 API 개념](https://kubernetes.io/docs/reference/using-api/api-concepts/)). 현재 제한 reader의 목록은 그러한 cursor를 제공하지 않는다. 따라서 polling을 native watch로 가장하거나 ADDED/MODIFIED/DELETED 이력을 만들어 내지 않는다. 각 프레임은 그 시점에 검증된 전체 허용 snapshot이다. 표본 사이의 상태 전이는 빠질 수 있고 빈 목록은 현재 허용 UID가 관측되지 않았다는 뜻이다. Kubernetes `watch=true`는 계속 거절하며 discovery에 watch를 광고하지 않는다.

## API·데이터·상태 모델

`GET /api/v1/cluster-reader/{lease_id}/attempts/{attempt_id}/{jobs|pods}/follow?seconds=1..30`

cluster audience credential과 TLS gateway 구성이 필요하다. 제품 로그인 token을 이 경로에 직접 쓰지 않는다. 사용자 query는 seconds 한 개만 허용하고 중복·selector·resourceVersion·cursor·impersonation을 거절한다. Accept는 `application/x-ndjson` 또는 `*/*`다. 응답은 no-store, X-Accel-Buffering:no이며 OpenAPI에 NDJSON으로 명시한다.

```json
{"version":1,"type":"snapshot","sequence":0,"resource":"pods","items":[],"live_observation":true}
{"version":1,"type":"end","sequence":1,"resource":"pods","reason":"DurationReached"}
```

sequence는 연결 내부의0부터 연속 번호이며 재연결 cursor가 아니다. items는 기존 metadata/status allowlist뿐이며 spec/env/annotation/ownerReference/credential을 포함하지 않는다. 매번 current UID/controller·scope를 검사한다. 같은 이름의 다른 UID는 접근 권한을 상속하지 않는다. schema026 및 회계 모델은 유지한다.

연결 상태는 Preparing → Streaming → Completed 또는 Interrupted → Closed다. Preparing 오류는 일반 API 상태 코드(권한401/403/404, 용량429/503, 크기413)를 반환한다. Streaming 이후에는 HTTP status를 바꿀 수 없으므로 실패 시 성공 종료 프레임 없이 연결을 끝낸다. API error body나 예외 내용을 stream에 섞지 않는다. 정상 시간 종료 직전에도 재인가한 뒤 end를 보낸다. client는 end 없는 EOF·부분 JSON·순서 오류·크기 초과를 StreamInterrupted로 처리한다. 자동 토큰 갱신/재연결/재생은 하지 않는다.

## 수치 제한과 회수 판정

| 항목 | v0.34 개발 설정 | 의미 |
|---|---|---|
| 연결 수명 | 요청1~30초; 마지막 재인가/전송 최대1초 추가 | 사전 준비는 별도2.5초; 무기한 연결 없음 |
| snapshot 간격 | 이전 전송 후1초 | upstream 읽기 시간만큼 실제 간격은 길어짐 |
| 독립 권한 검사 | 0.5초 간격, 검사 deadline0.75초 | upstream 읽기/느린 send 중에도 실행 |
| snapshot 준비 deadline | 2.5초 | 늦게 완료된 결과는 폐기 |
| 각 ASGI send | 0.25초 | 느린 소비자에 대한 producer 대기 제한 |
| 프레임/연결 byte |64KiB/512KiB | UTF-8 NDJSON 포함; 초과하면 종료 |
| 연결 수 | lease당2개, process당8개 | process-local; HA 전역 quota로 주장하지 않음 |
| 동기 의존성 실행 | process당4개, 대기 큐0 | timeout/cancel 뒤에도 실제 함수가 끝날 때까지 슬롯 유지 |
| 연결 중 회수 수용 | 개발 TLS 시험에서 회수 ACK 이후2초 이내 종료 관측 | 운영 p99·네트워크 최종 byte 차단 SLO가 아님 |

단일 producer가 한 프레임씩 읽고 검사한 뒤 보낸다. 생산 queue는 없다. 별도 monitor가 권한 오류·시간 초과를 감지하면 producer/전송을 취소하고 보류 데이터를 버린다. 이미 transport/kernel/client에 전달한 bytes는 되돌릴 수 없다. ASGI send/disconnect 계약을 따른다([공식 ASGI HTTP 규격](https://asgi.readthedocs.io/en/latest/specs/www.html)). 헤더 전용 미들웨어는 pure ASGI로 변경해 별도 body reader나 중간 큐를 만들지 않는다.

동기 PostgreSQL/기존 TLS provider 호출은 별도 유한 executor에서 실행한다. cancellation은 실행 중인 Python thread를 강제 종료하지 않는다. 해당 thread는 기존 DB/network timeout까지 종료될 수 있으나 연결은 기다리지 않고 닫으며 추가 작업을 큐에 쌓지 않는다. 늦은 결과/예외는 전송하지 않는다. process shutdown은 executor 신규 작업을 중단한다. 운영 부하·HA·장시간 고장 시 처리량은 별도 수용 대상이다.

## CLI와 회계

```bash
.venv/bin/gpuctl --url https://127.0.0.1:PORT --ca-file /absolute/ca.pem \
  --token-file /absolute/private-login.token cluster access follow LEASE ATTEMPT pods --seconds 30
```

CLI는 소유자 전용0600 로그인 파일을 읽고 기존 발급 API로 cluster credential을 한 번 발급한다. stdout에는 한 줄당 snapshot/end JSON만 쓴다. 로그인/cluster token·upstream SA를 출력/파일 저장하지 않는다. Python client의 `follow_cluster_objects`는 generator이며 소비 중단 시 caller가 닫거나 context를 종료한다. 발급10회/lease/60초 한도는 그대로여서 짧은 연결을 반복해도 무제한 갱신할 수 없다.

연속 조회는 사용량·Credit·예약·조사 상태를 변경하지 않는다. 가격·quota 집행과 실행 종료 판정을 관찰 stream의 유무에 결합하지 않는다. 상태 보고/ETA 제품 API를 대체하지 않으며 실제 GPU 실행을 새로 입증하지도 않는다.

## 후속 native watch와 log 계약

| 티켓 | 구현 계약 | 검증 기준 |
|---|---|---|
| R-07b4-b2-w native watch | 별도 provider 권한 계약에 watch 추가; 안전한 초기 list와 upstream RV 연결; 외부 cursor는 principal/lease·세대·attempt·scope UID·필터·만료에 결합;410/재list/BOOKMARK 규칙 명시 | 실제 kubectl list→watch·끊김/재연결·UID 교체·다른 사용자 cursor·중간 회수; 상태 누락을 조용히 숨기지 않음 |
| R-07b4-b2-l 로그 권한 | `workload-log-reader@1`과 `project-log-reader@1` 등 명시 신규 승인 profile 및 migration/API/감사 추가; 기존 observer 승인에는 로그를 추가하지 않음; 별도 log provider 신원·최소 pods/log get 권한 검증 | 기존 observer403·본인/명시 project 위임·갱신/철회/키 회전·다른 컨테이너/namespace/UID 거절 |
| R-07b4-b2-l 로그 전송 | 경로는 Pod UID/attempt와 고정 실행 container를 선택; 이름으로 읽기 전후 및 chunk마다 UID/controller 재확인 후만 공개; raw terminal 제어문자 대신 JSON 문자열; follow30초·chunk64KiB·총256KiB·tail100줄 기본, previous/임의since/사용자 URL은 초기 거절 | 이름 재사용 중 다른 Pod bytes가 노출되지 않음; 늦은 chunk/slow consumer/DB단절 buffer 폐기; 로그 내용에 비밀이 있을 수 있음을 전제로 명시 권한 승인 |

로그 필드의 임의 비밀을 자동으로 모두 제거한다고 보장하지 않는다. 실제 Pod/컨테이너 선택 증거·새 권한/신원 계약이 먼저 필요하다. 운영 endpoint/CA·OIDC·전역 연결 제한·restore anchor·HA/부하는 별도 gate다.

## 검증과 재개

단위 검사는 늦은 동기 결과의 슬롯 유지·slow send·disconnect·회수·byte 한도·NDJSON decoder를 다룬다. 임시 PostgreSQL과 실제 loopback TLS/CLI 검사는 현재 권한·소유권·만료·gateway 변경·DB 장애 중 연결 종료와 회계 불변을 검증한다. 실행 cluster/GPU를 사용한 결과와 구분하며 결과는 [개발 증거](development-evidence.md)와 [상태](status.md)에 기록한다.

실제 지정 test cluster에서도 v0.34 전용 namespace/SA와 새 임시 DB에서 CPU2개/GPU0의 정상 실행 UID를 사용했다. Python client와 CLI의 본인 상태 연속 조회·타인404, 연결 중 회수0.373초, suspended 동일 이름 새 Job UID의 연속 조회 제외, 접근 전후 회계 불변을 검증했다. CPU는43,000μC 정산·잔액357,000μC·hold/열린 interval0이며, 모든 생성 자원/SA credential과 임시 DB를 정리했다. 수치는 이 개발 시험의 관측이며 운영 SLO가 아니다.


v0.36 후속 상태: 명시 로그 권한과 별도 전송을 [Pod 로그 계약](pod-log-contract.md)으로 구현했다. 기존 watch/follow의 요약 권한·전송 계약은 유지한다.
