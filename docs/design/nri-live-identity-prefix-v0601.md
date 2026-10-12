# v0.601 — node-observer-v2 실행 신원과 게시된 동기화 prefix

기준 `b51e383` / schema062. [직전 통합 순서](runtime-first-serving-sequence-v0600.md), [검증](../evidence/nri-live-identity-prefix-v0601-2026-10-12.json), [현재 상태](status.md). P1-O1/O2/O3의 실제 실행 진입 경로를 연결하는 보정이다. 새로운 source/회계/권위/SQL을 만들지 않는다.

## 발견·계약 보정

v591의 node-observer-v2 renderer는 노드별 `boundary-observer-<node UUID hex>` 계정을 만들지만 실제 `nri_canary → SourceIdentity`는 `boundary-observer1`만 허용했다. 두 현재 node UID에 해당하는 principal의 로컬 생성자 거절을 재현했다. RBAC 부족이나 노드 전원/GPU 종류 문제가 아니다. 기존 v586/v588 공급 이미지에는 이 보정이 없으며 실제 새 NRI 실행에 사용해서는 안 된다.

`SourceIdentity`의 기존 shared-observer-v1/7-field config는 유지한다. 명시적 node-observer-v2에서만 node-UID 이름을 허용하며, 등록 scope의 node UID suffix와 **등록 principal 전체**를 대조한 뒤 동일 SSR/cluster GET/exact node GET으로 현재 subject·cluster UID·node name/UID·boot·Ready/runtime을 검증한다. 잘못된 profile/principal 형태는 transport 생성 전에, 다른 등록 node UID/principal은 HTTP 요청과 outbox 생성 전에 거절한다. 새 권한/API 요청 종류를 추가하지 않는다. SA 이름을 임의로 채택하거나 물리 권위로 승격하지 않는다.

canary CLI의 `--identity-profile`과 renderer의 v2 명시 인자를 연결했다. 기존 v1 renderer/CLI 인자·계정·권한은 변경하지 않는다. TEST paired v3 AMD/ARM plan의 실제 CLI parser→실제 SourceIdentity/open_source를 잇고 current Kubernetes 응답만 TEST로 제공해, 이전 renderer-only 검증의 누락을 닫았다. 이 시험은 실제 NRI socket/GPU/클러스터 수용이 아니다.

## 기존 중앙 경로의 현재성 검사

`ObservationOutbox.synchronized_prefix_current`는 이미 보존된 **Synchronize 원문 prefix**·서명/envelope·immutable ACK를 재사용한다. 원래 outbox snapshot을 읽고 SQLite read transaction을 끝낸 다음 기존 authenticated central session/receipt GET을 수행한다. source ID/epoch/current_registration·Observing·contiguous head와 원문 hash·prefix의 local/central receipt 동일성을 대조하고 마지막에 중앙 상태와 local tail을 재검사한다. 업로드/ACK INSERT/quarantine/새 원문·source·SQL schema 변경0이다. `None`/API404·Gap·철회·head 미관측·ACK 미내구는 Ready가 아니며 물리 반환이나 예약 해제가 아니다.

첫 실행 전에 게시된 Synchronize prefix는 이후 정상 callback 한 건이 전송 대기 중이라는 이유만으로 취소하지 않는다. 움직이는 전체 tail을 매번 동결/완전 ACK 조건으로 만들지 않고, 중앙 current head는 알려진 local chain 안에 있어야 한다. local/central Gap, source/epoch 변경·권위 flag·hash/receipt 불일치는 계속 거절한다. 같은 ORIGINAL observer의 생존/현재 graph와 v600 on-node Ready 검사는 별도로 함께 필요하다. 이 반환값 역시 execution/accounting authority가 아니다.

예비 TEST의 signed envelope 필드 접근 오류를 보정했고, 새 `/tmp` DB에서 기존 intake commit 뒤 업로드 응답 유실→local ACK 미완료/Ready=false→publisher 재시작→기존 receipt lookup/추가 POST0→Ready=true를 수용했다. publisher outbox 재개는 observer/native PID/FD owner 재채택과 다르다. 새 회계기/중앙 usage/release·원장·Credit 변경0이다.

## 시험·offline 산출물

관련9파일 **319 수집/실행/통과**·신규26·failure/error/skip0·경고2다. literal node ID318 + 기존 import-time epoch UUID4 TEST1 대응을 분리했다. 전체593파일 **17,176 수집만/전수 실행0**이다. 예비 80pass/1fail·집중26·잘못된 시험 파일명 exit4는 최종에 합산하지 않는다. 고정 source1556·새 /tmp PG 종료/35DB 접촉0·SQL001..062/uv.lock·원본11/frozen45/native70 보존이다.

현재 소스의 wheel7/payload709를 offline 생성했다. 지정된 기존 AMD base/dependency/OS patch와 기존 ARM base/dependency를 재사용해 **NRI 후보2**를 준비했다. AMD는 no-pull/no-network build·immutable image ID의 nonroot/RO/dropALL/NNP/no-network CPU constructor/prefix-method smoke·save/full OCI tree 검증이다. ARM은 기존 cross assembler와 completed-artifact read-only verify이며 target 실행0이다. AMD 검증 helper가 tag를 digest-only full verifier에 전달한 최초 거절을 보존하고, 같은 archive의 실제 manifest digest로 검증했다. 재빌드/partial 채택/guard 완화0이다.

산출물은 `/tmp/gp601.FTbv2KMF`에 보존한다. AMD manifest `56c854ff55e1a0da296e223ad5fad6df9d6c35d8c771657ec6e4b6f973aadd1a`/config `51064495cc04bdad282cbca72a54893f34fbbf2d4277da9129e566e47100f75d`, ARM config `844ca957da9c43f4cb50f65bdda9786597827cd2cbc8519a57d3db57e04b4e70`이다. 기존 제품 API/worker image586·host native/source8r2·observer588 설치에는 쓰지 않았다. **클러스터/host/권한/source/key/epoch/예약/LWS/NRI/GPU/managed DB 변경·연결0**이며 이번 current 재검사는 로컬 소스·산출물에 한정한다.

## 다음 필수 작업

P1-O1/O2/O3: **준비한 후보2를 재빌드하지 않고** 현재 대상/승인/UID/영향을 대조해 기존 공식 TLS/import/ref-content/CPU smoke/known-UID cleanup으로 공급한다. 실제 source/publisher의 이 prefix 검사·node-observer-v2 lifecycle·같은 original native protocol adapter를 v600 순서에 연결한다. 준비 뒤 한 fresh 원래 수명을 reserve→same Draft actual scheduled member→paired publisher/observer Ready→whole/Create/Start/GPU→독립 반환/기존 비영 정산까지 유지한다. 다음 raw/ACK 유실·재전송·재시작/current·다중 노드→same P2/P3/RC·고정소스 전수 실행이다. 마친 RBAC/host root/source 등록·standalone custody 준비를 반복하지 않으며 **첫 배포판/실제 통합 GPU·정산은 미완료**다.
