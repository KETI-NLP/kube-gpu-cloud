# 노드 relay의 source 사전 확인

2026-10-03 KST, 기준 `9ec8c59`의 개발 증분 v0.269다. 제품 package v0.263·actual image v0.259/schema062는
유지한다. [앞선 lifecycle](observation-relay-lifecycle-v0268.md)에 필요한 source 인증과 중앙 readback을
[공식 읽기 전용 CLI](../../scripts/check_observation_node_relay_source.py)로 연결했다.
[검증 기록](../evidence/observation-source-check-v0269-2026-10-03.json)은 로컬 시험과 실제 pilot 조회를 구분한다.
source 조회는 수용했지만 node 원본 ACK·사용자 LWS 전체 현재성·GPU 정산은 아직 수용하지 않았다.

## 읽기 전용 계약

CLI는 기존 private plan과 SHA를 재검사하고 그 안의 source bearer·등록·CA hash만 사용한다. 기존
`ObservationRemote`의 고정 API origin8443·CA·원래 Host/SNI와 optional loopback TCP 연결을 재사용한다.
Secret 생성·관측 POST·outbox 생성자·SQL·ACK/witness 쓰기·source private key 접근은 없다.
성공 출력에는 등록·session/head·검증 개수·보관 store와 readback digest만 남고, 실패는 고정 오류로 출력한다.

protocol·source catalog·session을 전후 조회한다. 고정 session 하나의 source/epoch·현재 등록·연속 head와
서명 원문을 검사하고, 각 receipt의 등록 revision/digest·batch/envelope hash와 archive의 동일 등록/receipt·
서명·bytes/hash·store를 대조한다. 고정된 기존 보관의 `ArchiveVerified`·hot 원문·미purge 상태를 요구한다.
누락/다른 source·Conflict·head 변경·철회·archive drift는 실패이며 bool을 sequence/revision으로 받지 않는다.
등록의 canonical bytes도 비교해 Python의 `True == 1` 때문에 다른 등록을 같게 판단하지 않는다.

결과는 읽은 시점의 source snapshot이며 이후 쓰기의 권한 또는 lease가 아니다. 현재 writer 종료와 node 원본
상태는 검사하지 않으므로 `closed_writer_scope_verified`와 `node_original_outbox_read_or_written`은 false다.
Gap은 관측 연속성·fence·물리 반환·재실행 차단으로 승격하지 않는다. 중앙 usage/release·원장·Credit을 변경하거나
새 회계기를 만들지 않는다. 실제 relay는 적용 직전 현재 대상/권한과 원본 guard를 다시 검사해야 한다.

## 실제 pilot 조회

최종 조회는 2026-10-02 16:11:30~16:11:34 UTC다. 현재 주체·cluster/제품 namespace·workstation1 UID/boot·Ready와
API Service/Deployment/Pod UID·image ID를 고정하고 metadata GET16개로 대조했다. Service8443의 named
`targetPort=https`와 containerPort8443, 같은 API Pod·plan SHA를 전후 확인했다. 포워드는 이 Pod만 대상으로 했다.

최종 공식 CLI exit0이며 pinned TLS의 source GET38개로 receipt16·archive16·같은 등록/서명 연속 head16·store를
확인했다. source/session은 같은 epoch의 현재 등록이고 상태는 원래 Gap이다. 기존 source 자격을 같은 API에
제출했으며 새 Secret/Pod/정책·host exec·node ACK/witness·DB 직접 연결·OIDC 회전·GPU 실행은0이다.
원본 outbox의 초기 SHA는 역사적 pin이며 이번에 다시 읽은 SHA로 표시하지 않는다.

초기 private 증거 수집2회는 JSON-value 저장 helper에 bytes를 준 오류로 실패했다. source CLI 결과가 보존되기
전에 실패했으므로 수용 결과로 합산하지 않는다. 보정 뒤 선행 성공1회도 최종 조회와 합산하지 않는다. 생성한
owned TLS 터널4개는 모두 종료했고 loopback8443의 bind로 listener 부재를 확인했다. sandbox의 socket 권한
오류는 listener 존재나 클러스터 장애로 판단하지 않았다.

## 시험과 다음 작업

신규43개·최종 관련7파일 수집/실행/통과263/263/263·174.17초·exit0·실패/오류/건너뜀0·경고2다.
전체6,042는1.41초 수집만이다. 초기 sandbox PostgreSQL socket 제한의37통과/1오류와 선행38통과는 합산하지 않는다.
서명 fixture의 누락/드리프트·중간 철회/HEAD 변경·CLI 오류 redaction·plan 경쟁과 새 `/tmp` PostgreSQL의
모든 control table 불변을 시험했다. 실제 조회를 pytest 통과 수에 더하지 않는다.

다음은 P1-O2의 현재 closed-writer 범위와 node 원본 확인→공식 lifecycle dry-run/create/observe→ACK/witness→
같은 원본의 두 번째 Pod 재시작→known UID 정리다. 새 host ACK 쓰기/source bearer Secret 전달의 구체 범위 응답은
미수신이며 이번 snapshot으로 승인하지 않는다. 같은 승인 범위는 재승인하지 않는다. 이어 실제 사용자 LWS 전체
신원/철회/epoch/currentness·O3 독립 allocation/fence/반환·같은 실행 비영 정산·지원 GPU·동일 설치 P2/P3와
고정 RC 전체 회귀가 남는다. 첫 배포판은 미완료다.
