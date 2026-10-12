# v0.607 — live publisher 내구 수명·새 executor 최소 GET·native NodeScope 재사용

기준 `4306c60` / schema062. [검증](../evidence/live-publisher-custody-native-reuse-v0607-2026-10-12.json), [현재 상태](status.md), [기존 scope/RBAC 수용](current-scope-catalog-acceptance-v0606.md). 증거 일자는 UTC 기준이다. 실제 제품 image586/host source586과 이미 공급한 NRI image604는 이번에 재설치하지 않았다.

## 실제 권한과 source 확인

같은 Ready5 scope/policy3/placement2/Draft1·제품/Secret/PVC/API·DB UID·두 node UID/boot/helper와 현재 예산을 읽었다. 새 executor UID에 기존 v595의 **자기 namespace StatefulSet GET·지정 RuntimeClass GET만** 공식 renderer/owner/current DB 검증·내구 journal로 연결했다. Role/Binding·ClusterRole/Binding4는 POST4/DELETE0, 재개 POST0/DELETE0, 역사 verify를 수용했다. native TLS의 해당 executor 자체 TokenRequest 자격으로 SSR1·GET5=200/UID 일치·SSAR13(허용3/거절10)을 확인했다. list/watch/write·다른 namespace/RuntimeClass·Secret·Pod create/exec는 계속 거절된다. 요청600초 token은 보호된 stdin·API Pod 임시 `/dev/shm` leaf에만 사용하고 같은 leaf를 정상 정리했다. original runtime FD/frame 자격을 재수용한 것이 아니다.

이전 v606의 “native source8 scope/정책 선언 연결”은 **user ServingScope와 native NodeScope의 구분**으로 보정한다. 실제 native registration의 scope는 `cluster_uid/node_uid/boot_id`이고 authority_binding은 NodeScope·장치·설치 manifest·기존 product namespace UID·principal 선언의 digest다. user namespace/scope ID·사용자 정책 generation은 이 선언에 없다. 보호된 v586 material intent8의 원래 digest/epoch와 실제 current 등록·node boot·host SHA를 대조해 같은 source8r2를 재사용했다. 새 사용자 scope라는 이유만으로 source·key·epoch를 회전하지 않았다. 이는 현재 **등록 선언**의 재사용이며 실제 allocation/fence/반환·closed native frame·과거 사실을 채택하는 것이 아니다.

NRI observation source는 별도다. 실제 group/member/LWS·user namespace·Pod UID를 포함한 prospective binding으로 연결되므로 native source8의 재사용을 과거 NRI 관측이나 새 사용자 실행의 증거로 확대하지 않는다.

## 로컬 구현

`scripts/live_observation_publisher_lifecycle.py`는 v604 renderer의 system namespace source-only Secret·정책2·CPU Pod4를 기존 `RelayJournal`의 SQLite hash-chain/불변 이력·CAS·current 권한/namespace/node/boot 검사·역순 UID 정리로 연결한다. 기존 closed relay의 FIRST/restart/terminal report·검증은 그대로다. 새 회계·source authority·API·SQL은 없다.

publisher plan은 owner-private 파일의 exact SHA와 같은 renderer 재계산으로 닫는다. source token/public registration/CA·이미지·namespace·권한·mount·시간/Pod 수를 바꾸거나 source key/host root를 추가하면 거절한다. 원래 nonce annotation을 검증하며, first CREATE 전에 current 원래 initialized outbox를 trusted adapter로 확인한다. source private key를 읽거나 fixture로 outbox를 생성·수리하지 않는다.

CREATE는 내구 intent 후 한 번만 발행한다. 응답 유실/재시작은 같은 exact marker/spec 객체를 현재 GET으로 확인해 원래 UID를 기록하고 추가 POST 없이 재개한다. 객체 부재·foreign nonce/spec·철회·stale head는 재생성/채택을 허용하지 않는다. 동시에 같은 head에서 경쟁하면 intent/POST 하나만 허용한다. 알 수 없는 CREATE는 UID 정리를 거절한다.

Running 검사는 read-only이며 같은 UID/spec·정확한 imageID·restart0·init exit0/current node·두 번 status 관찰을 요구한다. **published_prefix_verified=false**를 유지하며 source/archive/head/ACK 현재성·native/GPU 권위가 아니다. v603 paired barrier의 기존 prefix 검사와 함께 사용해야 한다. 종료/정리는 source/API/node의 과거 Ready나 원래 boot를 요구하지 않고 현재 정리 주체·해당 namespace·원래 UID/spec을 재검사한다. `PublisherKubernetes`는 DELETE에 original UID와 fresh resourceVersion을 함께 조건으로 넣는다. CPU Pod API 부재는 GPU 반환이 아니며 원문/outbox/key는 삭제하지 않는다.

## 실제·LOCAL 구분과 시험

이번 실제 cluster mutation은 승인된 member GET-only4뿐이다. 실제 native/source8 current·원래 host 파일595 SHA와 managed gp_api verify-full native TLS REPEATABLE READ READ ONLY 중앙0을 확인했다. 같은 Draft1/policy3/placement2/Ready5/계정 revision1·예산/예약0은 유지했다. 시험 issuer의 기존 token 만료 후 같은 원래 renderer key/kid/subject/audience로 로컬1h token2만 갱신했고 provider/issuer/JWKS·클러스터 credential·Secret 변경은 없다. 자기 원래 tunnel/relay만 terminal을 확인해 종료했다.

live publisher journal 양성은 **TEST Kubernetes/outbox + 실제 로컬 SQLite**다. 실제 publisher Pod·NRI source·사용자 LWS/reserve/native/GPU/정산0이다. caller의 실제 initialized-outbox/current adapter 연결과 최초 사용자의 한 original 통합 실행은 미완료다. 새 lifecycle은 개발 호스트 operator 코드이며 기존 이미지에 새 코드가 설치됐다고 표시하지 않는다.

최종 같은 source1565 관련10파일 **436 수집/실행/통과**·신규17·fail/error/skip0·경고2·collection/JUnit exact·JUnit309.524초다. 전체597파일 **17,308 수집만/전수 실행0**이다. 새 `/tmp` PostgreSQL fixture 종료·정리와 SQL/lock63·원본11/frozen45/native70·서명/직전75증거를 확인했다. 처음 불변 trigger에 대한 TEST 기대 오류와 sandbox DB socket 실패, 보정 중 source drift 실행1fail/435pass는 보존하되 최종에 합산하지 않았다. UPDATE/DELETE 이력 guard를 낮추지 않고 기존 immutable/retained 메시지만 TEST에 맞췄다.

최종 grant GET wrapper의 추가 SA metadata가 product route 계정을 가리키는 것을 검토에서 발견했다. grant4의 원래 UID/spec 결과는 보존하고 새 leaf에서 plan의 실제 executor namespace/이름/UID를 현재 GET으로 별도 대조했다. 기존 native 자체 credential 검사와 구분하며 재설치/자격 재발급/권한 변경은 하지 않았다.

## 다음 개발·실제 시험

이 Ready5/policy3/placement2/같은 Draft·member 최소 GET4·current native source8r2·이미 공급한 이미지2를 재사용한다. **source8 회전이나 마친 scope/RBAC/image/standalone FD 수용 반복은 하지 않는다.** 실제 lifecycle의 initialized-outbox/current adapter·v603 direct-parent·v600 admission 순서 연결을 완료한다. 예약 전에 전 수명/실패 원복을 준비하고 한 fresh original 수명에서 actual scheduled member·새 NRI binding/source/paired published-live Ready→checked whole/Create/Start/GPU→독립 allocation/반환·기존 비영 중앙 정산을 수용한다. 실제 raw/headACK 유실·재전송·재시작/current·다중 노드→같은 설치 P2 API/CLI/worker/자격/복구→P3 장애/backup/restore/runbook/RC·고정 소스 전수 실행이며 **첫 배포판 미완료**다.
