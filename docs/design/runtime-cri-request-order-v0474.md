# v0.474 — 실제 Go CRI 요청의 순서 호환성과 최초 원문 보존

기준 `9f4c923631d67bea23b083e2d0d0ef7a1393d593`/schema062.
[상태](status.md), [남은 티켓](../handoff/sol-development/04-remaining-work.md),
[검증](../evidence/runtime-cri-request-order-v0474-2026-10-09.json).
기존 pilot 보존·독립 설치457·제품 image455·node capsule471 설치 수용472를 유지한다.
이번 변경은 **local 구현/시험**이다. node471 설치물에 이번 코드가 포함됐다고 표시하지 않는다.

## 실제 요청을 막던 비교 오류

기존 ingress의 생성3단계는 승인된 전체 CRI 요청과 수신 원문을 byte-for-byte 비교했다.
고정 Go gRPC1.78.0의 기본 protobuf codec은 `UseCachedSize`를 사용하지만
`Deterministic`을 켜지 않는다. 동일한 labels/annotations/sysctls map도 바이트 순서가 달라질 수 있다.
따라서 Python deterministic 승인 원문과 바이트가 다르다는 이유만으로 실제 Go 요청이 거절된다.
이것은 추가 권한 부족이 아니라 **의미가 같은 요청의 직렬화 호환 결함**이다.

기존 `runtime_cri_wire`에 pure `incoming_request`를 두고 pinned descriptor의 알려진 Request만
검사한다. 고정32KiB·중첩16 한도 안에서 encoded-field tree를 읽어 field 순서와 map entry 순서만
무시한다. 반복 비-map 순서·message 존재·각 필드/값은 유지한다. 다음은 여전히 거절한다.

- 알 수 없는 필드, 중복 singular/oneof, 중복 map key/entry 필드.
- 잘못된 wire type·group·truncation·invalid UTF-8·비최소 varint/tag/length·overflow.
- protobuf parser가 병합/절단/제거할 표현과 명시 scalar default·합쳐질 packed chunk.

수신 tree와 deterministic serialization의 tree가 같아야 한다. 단순히 `FromString` 뒤
재직렬화한 값만 비교하여 중복/unknown/default를 조용히 버리는 방식은 아니다.
map/default/repeated 표현까지 일반적으로 동등하다고 수용하지 않으며, **오직 순서 차이만** 허용한다.
기존 strict `decode`·서명 원문·설치 승인 sandbox/template·직접 execution method의 계약은 그대로다.
기존 query8/Owned4의 parser/정리 계약도 변경하지 않는다.

## 같은 원래 실행기로만 전달

기존 `creation_request`는 현재 local pin·failed/retiring·단계 전제를 먼저 확인한다.
수신 생성 요청의 canonical copy를 전체 승인 요청과 비교한 뒤 기존 Run/Create/Start에 전달한다.
원래 sandbox CID를 template에 붙이는 기존 `bind_create_template`만 사용한다.
이미지·명령·인수·env·mount·자원·UID·labels·sandbox_config를 줄이거나 부분 whitelist로 승인하지 않는다.
fresh source/current/member·중앙 permission·native/lease 검토의 순서와 효과는 유지한다.

확인된 응답은 기존 `responses`/pin에 **최초 수신 원문 그대로**와 원래 응답을 보존한다.
동등한 순서의 재전송도 같은 원래 보존 tuple과 비교·fresh current 검사를 수행한 뒤 metadata만 반환한다.
tuple을 새로운 canonical 원문으로 덮어쓰거나 native RPC를 다시 수행하지 않는다.
새 durable journal·source/provider/key/상태 권위·회계 경로는 없다.
native 결과 유실은 failed/Unknown 경계 유지·생성 재발행0이고, 확인된 결과 뒤 client 응답 유실과 구분한다.
worker 재시작 시험은 **같은 owner/tuple**의 재전송이지 OS/whole-CRI 재시작 수용이 아니다.

## 증거 수준과 보호 범위

새 TEST Go helper는 제품의 동결 descriptor를 dynamic message로 읽고 **고정 기본 gRPC codec**으로
64회 직렬화한다. Python canonical과 다른 실제 Go packet들을 확인·모든 필드의 동일성만 수용한다.
별도 실제 local Go frontend/HTTP2/Unix/pidfd로 생성3단계와 동등한 재전송을 시험한다.
이 Go dynamic descriptor/client는 **actual node kubelet이 아니며**, source/native/중앙 권한 양성은 TEST다.

SQL/lock·원본11/frozen45/native64·중앙 reader/기타 제품/scripts/tests·역사 signed raw·직전 private 증거를 보존한다.
기존 RPC 시험은 아래 한 개의 오래된 가정만 보정하고 나머지 본문을 보존했다.
보존35DB·제품DB·클러스터/node/host·기존 pilot/Unknown/source437/458/S1/PVC를 변경하지 않는다.
실제 설치/GPU·physical/fence·비영 usage/Credit 정산·CNI/NetworkPolicy를 이번 결과로 수용하지 않는다.

## 실제 최종 시험 결과와 기존 시험의 불일치

관련13파일 **581 고유 수집/실행/통과 수용**·신규63 포함이다.
주 실행은 **580pass/1fail**·error/skip0·615.43초였다.
실패는 기존 `test_runtime_gpu_create_rpc`의 Stop/Remove message type 자체가 없어야 한다는 가정이다.
이 타입은 이미 이전 Owned 정리 구현에서 같은 shared descriptor에 열렸으며, 이번 변경 전에 존재했다.
기준 commit의 정확한 wire module과 원래 pure 시험 본문을 분리 namespace로 직접 실행해
같은 `DID NOT RAISE`를 재현했다. 기존 코드/정책을 새 제품으로 monkeypatch하지 않았다.

한 시험을 현재 계약에 맞게 수정했다. CID-only Stop/Remove 요청과 Create 응답의 **wire가 겹쳐도**
결과는 CID metadata일 뿐이며, 기존 creator RPC에는 Stop/Remove 인터페이스가 없다.
arbitrary ExecSync type은 계속 거절하고, 정리 권한 거절은 기존 Owned 회귀로 검증한다.
정확한 이 시험 **1pass/0fail/error/skip·1.42초**를 별도로 수용했다.
두 실행의 제품3모듈·신규63시험 bytes는 같고 다른580시험 본문은 그대로다.
**단일581-all-green 실행이 아니며** 두 실행의 attempts582를 고유 통과582로 합산하지 않는다.

초기 신규 시험46pass/fixture SHA9setup error→TEST 승인 wire SHA 보정 후55pass·초기 mypy2 타입 진단은
최종 수에 합산하지 않는다. 최초 baseline pytest는 offline cache autouse setup에서 실패했으므로
baseline 기능 실패 증거로 쓰지 않았고, 위 exact pure body 직접 재현을 별도로 기록했다.
모든 중간 결과와 마지막 main/retry 원문·JUnit·source SHA는 private 자료로 보존했다.

전체499파일 **13,484 수집만/전수 실행0**·installed node pytest0·클러스터 접촉0이다.
새 `/tmp` DB fixture parent는 종료 후 empty다. 이 결과는 PG/API/실제 제품 여정 수용 기록이 아니다.
Ruff/format5·changed3 scoped mypy·고정 CRI descriptor·설계/OpenAPI/diff·보존 검사를 수행한다.
로컬 Go toolchain은 실제 `go1.25.0 linux/amd64`이고 native module directive는1.24.3이다.
toolchain/descriptor/Unix 통과를 실제 node kubelet 또는 두 architecture 실행 수용으로 표시하지 않는다.

## 다음 필수 개발·수용

1. **P1-O3:** 실제 사전 Pod/member를 기존 graph/중앙 program·자원 승인과 전체 CRI 입력에 연결한다.
   current release/pair/capsule·명시 실제 kubelet incarnation/FD·effective scoped handler/route를 대조한다.
   두 architecture actual node·CNI/NP를 검증하며 부분15-method frontend를 primary로 설치하지 않는다.
   node-global 변경이 필요한 경우 구체적 영향/rollback과 승인 범위를 먼저 대조한다.
2. source458의 기존455 binding을 자동 인수하지 않는다. 같은 독립 설치 actual GPU/source/raw/head-ACK/current·
   철회/반환→같은 LWS 비영 **기존 중앙** usage/release·원장/Credit/claim·멀티노드를 수용한다.
3. same-install P2 full offline/API·CLI·worker 사용자/실패/재시작→P3 운영/복구/RPO/RTO/RC·전체 회귀다.

NET_ADMIN/NET_RAW 추가 미답변/적용0·전역 RKE2/kubelet/containerd 변경0·동일 승인 재질문 없음이다.
독립 신규 설치 기준은 유지하지만 필수 GPU·정산·사용자·복구 검증은 축소하지 않는다.
첫 배포판은 아직 미완료이며 완료율·날짜를 확정할 근거가 없다.
