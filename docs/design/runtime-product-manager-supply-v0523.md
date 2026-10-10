# v0.523 — 최신 manager/Owned 경로의 offline 공급과 실제 제품 갱신

기준 `140a571` / v0.522 / schema062. [검증](../evidence/runtime-product-manager-supply-v0523-2026-10-11.json).
제품 package 소스는 이 commit 그대로이며 이번 코드 변경은 공식 updater의 검토 릴리스 `v0.523` 추가와 시험뿐이다.
v514..522의 deferred Run/Create·현재 member·Owned 복구·FD custody/manager 코드를 실제 제품 image에 공급했다.
**제품 image 설치와 native host manager 실행은 다르다.** 새 whole host prefix/manager 첫 기동·GPU·정산은 아직 미완료다.

## 공급물과 로컬 검증

원래 readonly hatchling backend로 wheel7을 빌드했다. lock/의존성31·SQL/data와 package payload694를 대조한다.
원래 native70을 수정하지 않고 같은 현재 Python/Go 입력으로 amd64/arm64의 daemon/shim/frontend ELF6을 offline 빌드했다.
각 arch의 v6 capsule을 새로 생성·로컬 stage하고 실제 ELF/file SHA·wheel target/태그·glibc floor를 검증했다.
AMD floor2.34/ARM2.27이며 ARM 실행 검증은 아니다. capsule에 credentials/key0이다.
AMD fresh offline wheel 설치와 console27을 실행했다. 기존 base를 보존하고 network=none/pull=false로 새 tag만 생성했다.

새 제품 image: `gpu-platform-pilot-runtime:local-v0523`.
config ID: `sha256:5c32f3e1d5bcbaa558c475464c6c83179c027b139b35cde5ad9eea1f21a34a90`.
이 값은 registry manifest digest가 아니다. base/layer prefix·source label·image payload694·실제 console27·pip check를 검증했다.
새 whole prefix는 `/var/lib/gpu-platform/runtime-pilot-ca8b960a1e6849d1529a13223f64f403`이며 **이번에는 로컬 capsule stage만** 했다.
기존 host prefix·source/current CAS·원래 observer/journal/key/outbox는 변경하지 않았다.

## 실제 범위와 수용

같은 승인 범위의 owner subject·cluster/node UID/boot·helper·독립 제품 namespace `gpu-platform-pilot-release-v0457`·제품4 UID/spec/Ready·Secret UID/SHA를 먼저 확인했다.
installed TLS API/CLI에서 same-user Draft1/placement1/Ready scope5/policy2/Credit을 읽었다.
scope 만료 `2026-10-11T15:08:20.940314Z`를 연장하지 않는다. 이전 GET/receipt는 다음 효과의 권한 lease가 아니다.

새 tag가 현재 native store에 없음을 GET으로 확인하고 기존 공식 materialize/render/server-dry-run/lifecycle을 재사용했다.
승인된 TLS/bearer `10.1.92.1:18766`·receiver `10.1.92.11/32`로 정확한 tar/gzip SHA 하나만 전송했다.
같은 원래 import Pod UID의 Succeeded/exit0·완료 marker·durable TLS ACK·native ref/content/config ID를 수용했다.
서버도 own Popen terminal exit0이다. 이번 import 시도는1이며 이전 v512 실패 import를 재해석하지 않는다.
성공 node-import receipt를 확인하기 전에는 정리 단계에 진입하지 않았다. 임시 import4는 original UID 조건으로 정리했다.
CPU smoke는 hostPath/GPU/SA token 없이 같은 image의 실제 성공 marker/원래 image ID를 확인했다.
첫 정리 receipt는 delete response 후 API 부재 미관측으로 거부됐다. 같은 journal/UID를 다시 GET해 absence를 내구화하고 receipt를 완결했다.
실제 DELETE는1회·새 Pod/재삭제0이며 원래 image·원문·실패 순서·receipt를 보존했다. API 부재는 GPU 물리 반환이 아니다.

공식 updater의 current 권한/target 재검사·대상4 사전 검증·UID/RV CAS로 release-only Secret1/Deployment4를 갱신했다.
동일 입력 rerun/receipt 재개는 수용됐고 새 Pod/image ID·current spec·Ready1을 다시 확인했다.
제품4 UID/SA·DB Pod UID·PVC2 UID/Bound·비release Secret material·dependency UID·양 노드 boot/helper는 보존했다.
DB 역할/DSN·OIDC·TLS·cursor·archive/catalog·scope 자격은 유지된다. raw Secret/token/key는 출력·커밋하지 않는다.
정상 rollout으로 Pod UID/full spec은 바뀐다. 이전 scope-worker full-spec/Pod-pin receipt를 현재 것으로 재사용하지 않는다.
같은 installed TLS API/CLI에서 Draft/placement/scope/policy·Credit 금액이 전후 동일임을 확인했다. Credit `as_of` 시각만 제외했다.
reserve/start/dispatch·새 group·GPU·source CAS·kubelet signal·host 설정 변경·수동 DB 접속0이다.
기존 v0235/보존35DB에는 접속·기동·migrate하지 않았다. 독립 제품 API의 정상 DB 경로를 수동 SQL 연결과 혼동하지 않는다.

## 회귀와 증거 수준

관련16파일 **588 수집/실행/통과**, 신규10, fail/error/skip0, 경고2, pytest326.37초/JUnit326.25초다.
response loss/재시작·schema062 유지·archive/non-release 보존·마지막 대상 drift 쓰기 전 거부·각 단계 현재 권한/boot 재검사·미검토 릴리스 거부를 포함한다.
secure import/transfer/lifecycle 및 기존 placement/member/LWS/compiler/설치 회귀를 실행했다. 긍정 원격/native port는 TEST이며 실제 위 공급 수용과 구분한다.
전체547파일 **15,038 수집만/전수 실행0**이다. 모든 관련 시험·수집은 동일 최종 source SHA다.
588중584는 collection/JUnit nodeid가 정확히 일치한다. 나머지4는 import 시 생성되는 random TEST 인증서의 key/serial/signature가 달라 raw ID가 다르다.
이4는 동일 불변 test source와 subject/issuer/SAN/CA/validity/signature algorithm·서로 다른4 변형을 대조했다. 생산 인증서 guard나 시험을 완화하지 않았다.
fresh /tmp PG fixture는 종료·제거했고 fixture process 잔존0이다. 집중95 통과는 최종588에 중복 합산하지 않는다.
source1475 중 updater/test2만 변경·나머지1473/native70·SQL/lock63·원본11/frozen45·signed history·직전 private48 SHA를 보존했다.

## 다음 필수 개발·시험

P1-O3: actual group/Pod selector·독립 opaque/native 입력과 같은 현재 capsule/source·manager original FD 수명을 연결한다.
효과 직전 scope/UID/boot/현재 권한/primary feature/영향을 확인→workstation1 checked first whole/조건부 원복→전체 endpoint/Owned 복구를 수용한다.
이미 끝난 image import/제품 rollout을 대체 작업으로 반복하지 않는다. standalone helper 설치만으로 whole 수용을 주장하지 않는다.
양 arch CNI/NP·지원 GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 중앙 비영 usage/release·원장/Credit 정산·멀티노드가 남는다.
이후 같은 P2 공식 offline/API·CLI·worker 사용자/장애·복구와 P3 운영/runbook/RC/최종 전수 실행을 수행한다.
같은 승인 범위 재질문·Unknown 강제 해제·새 회계기/SQL·범용 권한·선택 기능·종료 조건 축소0이다. 첫 배포판은 미완료다.
