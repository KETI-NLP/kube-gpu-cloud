# 노드별 native authority와 원래 NRI 신원 연결 — v0.579

기준 `cfaec45` / schema062. [직전 실제 불일치](user-serving-authority-feasibility-v0578.md)를 보정한다. 실행 결과와 보존 해시는 [검증](../evidence/node-authority-bindings-v0579-2026-10-12.json)에 기록한다. 이 변경은 실제 GPU/물리 반환/첫 배포판 완료 선언이 아니다.

## 서로 다른 신원 영역을 정확히 연결

native allocation과 독립 launch-fence/deadline/physical-release source는 **같은 노드 안에서** scope(cluster/node/boot), devices, authority-binding이 같아야 한다. 두 노드의 original bootstrap/설치 digest는 같을 필요가 없다. 여덟 source의 ID/epoch/principal/public-key는 각각 독립이어야 한다. 실제 등록 값을 같게 재등록하거나 source/profile/키를 교체해서 해결하지 않는다.

NRI의 authority-binding은 node bootstrap이 아니라 해당 live observation bundle을 해시한다. 따라서 같은 rank의 NRI와 native digest도 같을 필요가 없다. 서로 다른 영역의 연결은 기존 서명·원문·source registration/epoch/digest/head에 더해 exact group/attempt/rank/node/**boot**/Pod UID/CID와 **원래 불변 NRI link의 source_authority_binding pin**을 대조한다. NRI pin은 기존 서버가 등록 원문에서 저장한 값이며 새 caller 권한이 아니다. pin이 존재하면 legacy layout에서도 반드시 일치해야 한다. 서로 다른 digest layout에서 pin 누락·변경은 거절한다. 기존 global digest 하나인 legacy fixture/원문과의 호환은 보존한다.

## 닫힌 영수증과 동일 중앙 경로

기존 relay spec/v1과 원문·outbox·head/ACK·재전송/재시작 알고리즘은 유지한다. global native digest가 하나이면 기존 acceptance/v1 형식을 그대로 작성한다. 노드별 digest가 다르면 acceptance/v2의 `node_authority_bindings`에 source에 나타난 정확한 두 node UID만 허용하고 각 값은 `{boot_id, authority_binding}`만 허용한다. global field와 map 동시 입력, 빠진/추가 node, 잘못된 UUID/hash, 권위 true를 거절한다. legacy receipt를 덮거나 재서명하지 않는다.

relay가 current/raw/head/ACK를 확인해도 `accounting_eligible`, `release_verified`, `settlement_authorized`, `physical_gpu_release_claimed`, 사용자 LWS/실제 수용 flag는 false다. relay 영수증은 allocation/fence 권한이 아니다.

중앙 usage candidate는 원래 NRI link와 native allocation의 exact boot/실행 신원을 연결한다. release candidate는 rank별 allocation과 세 독립 native source의 binding/scope를 대조하고, NRI pin을 원래 link/provenance에서 재검사한다. stopped group을 runnable로 바꾸지 않는다. 기존 immutable provenance/current registration/epoch/head·독립 publisher/reviewer·CAS를 유지한다.

settlement bridge는 기존 중앙 settlement·원장·Credit를 **READ ONLY**로 재계산하며 v2의 node별 digest/boot를 현재 등록과 대조한다. 내부 runtime receipt도 같은 등록 집합으로 map을 구성하되 원래 usage/release provenance의 registration digest/epoch/head를 재검사한다. 새 endpoint/SQL/migration/회계기·현재 권한 cache·Unknown timeout 환불은 없다. 실제 사용량/해제/정산은 기존 서명 report→challenge→attest→독립 decide의 원자 회계·감사 경로만 사용한다.

## 이번 실제 확인과 아직 남은 조건

실제 pilot의 같은 Ready4·Deployment/Secret/API·DB Pod·node boot/helper를 GET으로 확인했고, 공식 API와 gp_api native TLS READ ONLY에서 source2+6·원문/session/link/계량/정산/usage/ledger0·CreditExposureUncertain409를 확인했다. 실제 product imagev0.576/source18d88f7·host570/source13·4는 변경하지 않았다. 기존 ApiAbsent와 Unknown hold180도 유지한다.

현재 공개 source8 등록을 새 로컬 pure source-set gate와 node map에 대조해 기존 global mismatch가 해소되고 원래 node/boot가 일치함을 확인했다. registration/token reader는 명시적 TEST stand-in이며 실제 token/outbox/원문/remote/ACK는 사용하지 않았다. **실제 raw나 allocation/fence 수용이 아니다.** 이번에는 host source SQLite를 다시 읽거나 source/epoch를 변경하지 않았다. 직전578의 원래 raw/ACK0 증거를 해시 보존한다. 없는 과거 원문을 이 보정으로 소급 생산하지 않는다.

로컬 새 /tmp PostgreSQL의 TEST 서명/native/LWS 양성은 실제 물리 권위가 아니다. 신규27은 node별 relay/ACK/reopen·닫힌 v2 잘못된 입력·within-node scope/device/key drift·NRI pin/boot/Pod/CID/context/node/key drift·기존 비영 Credit 정산 및 read-only bridge/runtime receipt 재조회·현재 source 철회/head drift를 확인한다. 관련 회귀는 기존 동시 decide/receipt 작성·감사 rollback·불변 provenance·멱등 재시작도 포함한다. 실행 결과는 아래와 검증 자료에 구분한다.

최종 관련14파일 **239 수집/실행/통과**·JUnit623.118초·동일 source/collection-JUnit literal ID exact·fail/error/skip0·경고2다. 전체582파일 **16,744 수집만/전수 실행0**이다. 예비68은 구현 한 줄 보강 중 source drift가 있어 최종에 합산하지 않는다. 초기에 private 재사용 wrapper의 tokens mode 누락과 후속 token/catalog 부재로 종료한 진단도 보존한다. corrected once-only 라벨의 실제 조회 결과만 수용한다. 정적/문서/OpenAPI/CRI/diff7 검사와 기존 source1,536 중 구현7/TEST helper2 외 불변·신규TEST1/current1,537·native70/SQL·lock63/원본11/frozen45/서명 이력·직전47증거/private8,304를 검증했고 새 /tmp PostgreSQL을 종료했다. 보존35DB 접촉0이다.

다음 P1-O3는 이미 승인된 **기존 pilot 보존/독립 신규 설치 수용**의 exact 대상·자격 목적지·host 변경분을 대조하고, 이 고정 보정을 API/worker와 relay에 coherent offline 공급하는 것이다. 그 설치의 prospective 새 실제 실행에서 original native/NRI/publisher 전 수명→raw/head/ACK/current→GPU/독립 반환/기존 비영 정산·다중 노드를 수용한다. 기존 tenant Unknown을 새project/같은DB/SQL로 우회하지 않고 기존 pilot·원문·키·회계를 보존한다. 그 설치의 P2 공식 사용자·자격·복구→P3 fault/backup/recovery/RC와 최종 전수 회귀가 남는다. 동일 승인 재질의·선택 확대0이며 첫 배포판 미완료다.
