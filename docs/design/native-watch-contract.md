# v0.35 실제 Kubernetes watch — R-07b4-b2-w

2026-09-18. [sampled follow](stream-follow-contract.md)와 별도로 native Job/Pod 변경 이벤트를 전달한다. Python API/CLI 및 기존 exec kubeconfig를 사용한다. 웹 UI나 새 GPU 실행 경로가 선행 조건이 아니다. [Kubernetes 공식 API 계약](https://kubernetes.io/docs/reference/using-api/api-concepts/#efficient-detection-of-changes)의 list → resourceVersion → watch, BOOKMARK, 만료410 규칙을 제한된 요약 gateway에 적용한다. 아래 API는 전체 Kubernetes proxy 또는 informer 호환을 뜻하지 않는다.

## 구성·권한·모듈 경계

- `reader_provider.contract` 생략 시 기존 `restricted-reader-v1`, 전용 `access-reader`의 get/list19개 검증을 그대로 사용한다. watch discovery와 capability는 꺼진다.
- 명시 `restricted-watch-v2`는 새 전용 `access-watcher` SA를 요구한다. 고정 namespace Job/Pod get/list/watch, 이름이 고정된 kube-system/실행 namespace get만 허용한다. 기존19개 SSAR 검사에 namespace의 watch2개 허용·default namespace watch 거절·pods/log get 거절을 더해23개를 검증한다. SSAR 증거는 실제 모든 거절 요청을 수행했다는 뜻이 아니다.
- provider descriptor/config_hash에 계약과 SA 이름이 포함된다. 운영자가 새 설정을 verify/activate하고 소유자가 세션을 새로 provision해야 한다. 기존 v1 활성 증거·세션을 v2로 재사용할 수 없다. 승인 profile은 기존 workload/project-observer의 **동일한 Job/Pod 요약** 범위다. spec/env/annotation/로그/exec/Secret은 추가하지 않는다.
- application의 `WatchCursors`는 네트워크·DB 독립적인 유한 저장소다. adapter `NativeWatch`는 현재 권한·UID 증거와 고정 Kubernetes transport를 결합한다. transport `NativeWatchResponse`는 소비 속도·재인가·취소·전송 상한을 처리한다. entrypoint가 v2 구성일 때만 주입한다. transport는 adapter를 직접 import하지 않는다.
- 새 SQL migration·DB 테이블·과금 이벤트는 없다. schema026 및 불변 회계/실행 증거를 그대로 사용한다.

## API와 데이터 모델

기존 `/kubernetes/{lease}/attempts/{attempt}/api/v1/namespaces/{namespace}/pods`와 `apis/batch/v1/.../jobs`의 collection GET에 적용한다. TLS와 별도 cluster credential이 필요하다. 제품 로그인 토큰·사용자 URL/selector를 upstream에 전달하지 않는다.

| 요청 | 결과 |
|---|---|
| collection GET, 선택 `limit=0..1000` | 고정 upstream list 한 번과 scope UID 전후 확인. 허용 UID/controller만 투영. metadata.resourceVersion은 `gw2.` opaque cursor |
| `watch=true&resourceVersion=CURSOR` | cursor의 upstream RV부터 실제 ADDED/MODIFIED/DELETED 이벤트. 폴링으로 이벤트를 만들지 않음 |
| `allowWatchBookmarks=true` | upstream BOOKMARK만 전달하며 RV를 opaque cursor로 바꿈. 주기나 존재는 보장하지 않음 |
| `timeoutSeconds=1..30` | 기본30초, 유한 연결. `watch`/bookmarks boolean은 true/false/1/0 지원 |
| 누락/원시 숫자/다른 범위/만료 cursor | HTTP410 Kubernetes Status. 새 list 필요 |
| upstream HTTP410 또는 ERROR/Status410 | stream ERROR/Status410 뒤 종료. 자동 재list나 누락 은폐 없음 |
| 이름별 GET | 기존 UID 요약 조회. 이름별 watch와 selector는 거절 |

`watch`에는 limit, continuation, label/fieldSelector, resourceVersionMatch, sendInitialEvents를 허용하지 않는다. list에는 resourceVersion/bookmark/timeoutSeconds를 허용하지 않는다. 발견 API에 get/list/watch를 표시하지만 지원 범위는 이 collection 계약뿐이다. 기존 `timeout=1..60s`는 client 호환 query이며 서버 수명 상한30초를 늘리지 않는다.

list는 Kubernetes가 반환한 collection RV와 **동일 응답의** 객체를 사용한다. list item RV도 동일한 gateway collection cursor로 투영한다. 이는 원본 객체 업데이트용 버전이 아니다. event RV는 해당 이벤트의 upstream RV에 대응한다. upstream 숫자를 비교·증가시키거나 최신 list RV로 몰래 대체하지 않는다. upstream pagination/continue 또는1000개 초과는 거절한다. 허용 객체가0개라도 scope와 collection RV를 확인한 빈 목록을 반환한다.

v2 provider 검증/활성화와 소유자 세션 provision 후 기존 CLI로 exec kubeconfig를 발급한다.

```bash
gpuctl --url HTTPS_GATEWAY --ca-file GATEWAY_CA --token-file PRIVATE_LOGIN_TOKEN cluster access kubeconfig LEASE_ID ATTEMPT_ID --file USER_KUBECONFIG
kubectl --kubeconfig USER_KUBECONFIG --request-timeout=30s get jobs --watch --output-watch-events -o json
```

서버는 유한 연결만 제공한다. kubectl 명령이 종료되면 새 명령으로 목록부터 다시 조회할 수 있다. 직접 API client는 마지막 cursor로 재연결하되410에는 목록을 다시 취득한다. 자동 무기한 watch/credential 갱신 client는 추가하지 않았다.

## Cursor와 상태 전이

cursor는 32바이트 난수이며 서버 내부에 `(만료, binding hash, upstream RV)`만 저장한다. binding hash에는 lease UUID(소유 principal에 귀속), attempt, resource, session/provider/lease revision, 현재 scope·UID/controller 증거와 provider config_hash가 포함된다. 갱신된 단기 토큰은 같은 유효 세션/범위이면 재연결할 수 있고 권한 세대가 달라지면 사용할 수 없다. 토큰 문자열은 저장하지 않는다.

프로세스별 최대4096개·발급 시점부터60초. 초과 시 오래된 것부터 제거한다. 만료/제거/재시작/다른 프로세스 연결은 동일한410이다. HA 공유 cursor나 sticky session은 이번 보장이 아니다. 원본 RV를 사용자 입력으로 복원할 수 없고, 다른 lease/attempt/resource/UID 증거에서 재사용할 수 없다.

`List → CursorReady → Watching → EOF → same-cursor/event-cursor reconnect`가 정상 경로다. cursor가 사라지거나 upstream history가 만료되면 `NeedsRelist`로 간다. 권한·기한·provider·gateway·DB·scope 변경은 `Closed`로 가고 현재 자격을 다시 확인해야 한다. 마지막으로 받은 RV로 재연결하면 전송 여부가 모호한 이벤트가 중복될 수 있으므로 exactly-once 전달을 주장하지 않는다. 재연결 시 다시 현재 권한을 검사한다.

## 격리·장애·자원 한도

같은 이름이어도 실행 ACK에 기록된 UID가 다르면 제외한다. Pod는 정확히 하나의 controller가 기록된 Job UID·Job/batch/v1과 맞아야 한다. DELETED 이벤트도 같은 검사를 받는다. 공개 값은 기존 상태 요약뿐이다. BOOKMARK는 resource 타입과 유효 RV만 가진다. upstream error의 message/details를 전달하지 않는다.

| 경계 | 수치·동작 |
|---|---|
| 연결 수명 | 기본/최대30초. 종료 시 진행 중 upstream read 취소 및 HTTP client 해제 |
| 재인가 | idle 포함0.5초 주기, 검사0.75초. 매 공개 직전 현재 세션/승인/DB·provider파일·gateway파일 및 두 namespace UID 재확인 |
| 준비/전송 | gateway 준비2.5초, 각 ASGI send0.25초. HTTP 헤더 이후 장애는 ERROR 또는 연결 종료 |
| 공개 버퍼 | 한 프레임64KiB, 연결512KiB. producer queue 없음, 소비자가 느리면 종료 |
| upstream | 한 JSON line2MiB, 연결8MiB/4096 events. JSON/identity encoding만 허용; redirect/proxy/임의DNS 없음; 미완성 마지막 line 거절 |
| 동시성 | sampled follow와 **공유** lease2/process8 연결, 동기 dependency4/대기열0. timeout 후 실제 동기 호출 종료까지 슬롯 유지 |
| cursor | process4096개/TTL60초. 조기 제거는410으로 드러냄 |

이미 socket/client로 전달된 bytes 회수는 보장하지 않는다. 로컬 연결 종료2초 수용 기준과 운영 p99·최종 byte 차단 SLO는 구분한다. DB 장애나 namespace 교체를 정상 빈 상태로 위장하지 않는다. 정상 native EOF는 성공 완료 표시가 아니라 재연결 가능한 연결 경계다. 외부 client는 마지막 cursor를 보존하고410에는 명시적으로 새 list를 수행한다.

## 검증과 다음 티켓

| 추적 | 코드/검증 기준 | 남은 경계 |
|---|---|---|
| UR-01, AC-03/04, R-07b4-b2-w | [기능 시험](../../tests/test_native_watch.py): list-RV 연결·실제 이벤트 종류·BOOKMARK·재연결·범위별 cursor·유효 UID/controller·410·v1 차단·TLS23검사 | 범용 informer 제외 |
| R-07b4-b2-w 장애 | [전송 시험](../../tests/test_native_watch_stream.py): idle 회수·늦은 이벤트·disconnect·느린 소비자·byte/frame·slot 반환 | process-local 상한, 운영 HA/부하 제외 |
| R-07b4-b2-w 실제 수용 | [실제 여정](../../scripts/validate_watch_live.py): 두 CPU 작업 UID·전용SA·kubectl·회수·재시작410·새 UID 제외·Credit 불변·정리 | [실측 기록](../evidence/native-watch-2026-09-18.json)을 기준으로 판정 |
| R-07b4-b2-l 다음 구현 | 별도 log profile/version·migration/API/감사·pods/log 전용 신원, Pod UID/고정 container·chunk 검증 | observer의 로그 권한 자동 확대 금지. [로그 설계](stream-follow-contract.md) 준수 |

운영 endpoint/CA·OIDC·HA/전역 연결 quota·자동 token 갱신·범용 informer·일반 학습/멀티노드 추론은 별도 gate다. 이번 결과를 전체 GPU 플랫폼 완료율로 환산하지 않는다.


v0.36 후속 상태: 명시 로그 권한과 별도 전송을 [Pod 로그 계약](pod-log-contract.md)으로 구현했다. 기존 watch/follow의 요약 권한·전송 계약은 유지한다.
