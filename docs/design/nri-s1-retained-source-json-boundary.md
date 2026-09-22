# S1 보존행·공용 source 응답의 엄격한 JSON 경계 — v0.153

2026-09-22 KST. [v0.152 중앙 CLI 응답 경계](nri-s1-central-response-boundary.md)에 이어
두 번째 source transport(`ObservationSourceClient`)와 SQLite outbox 재시작 경계를 묶었다.
서명/해시는 원문 바이트의 중복 필드 해석 차이를 자동 해소하지 않는다. 이전 구현은
보존 `raw`/`envelope`/`receipt`와 archive witness를 일반 `json.loads`로 읽었고,
공용 source client는 `httpx.Response.json()`을 사용했다. 두 경로 모두 정상적인
중앙 응답이나 서명 원장을 처리하기 전에 중복 키·NaN/Infinity·비유한 float 또는
과대 JSON을 거부해야 한다.

공유 `decode_retained_json`은 SQLite text를 UTF-8로 인코딩한 뒤 최대 131,072바이트와
유일 필드·유한 수를 검사한다. 시작 시 `validate()`가 기존 batch/ACK를 먼저
검사하므로 잘못된 행에서 원격 전송이나 로컬 ACK를 하지 않는다. flush 중 head·receipt
대조와 재전송 envelope에도 같은 파서를 쓴다. archive witness와 로컬 envelope도
엄격하게 읽고 witness 충돌은 격리한다. 원장 행을 삭제·수정하거나 서명/중앙
head를 재작성하지 않는다. 기존 불변 trigger·체인·receipt·archive 계약은 유지된다.

`ObservationSourceClient`에만 131,072바이트 엄격 응답 모드를 강제한다. 목록, 세션,
receipt, archive, batch POST 응답을 같은 기준으로 읽는다. 정상 404는 여전히 조회
부재로만 처리하며, 애매한 성공 응답은 ACK하지 않는다. POST가 중앙에서 반영된 뒤
응답만 망가진 경우에는 보존행을 유지하고 다음 재시작에서 먼저 receipt를 조회해
재POST 없이 회복한다. 일반 사용자 client의 응답 계약은 이번에 바꾸지 않았다.

이 변경은 JSON 파싱/재전송 경계이지 allocation authority, 독립 deadline,
future-launch fence, 물리 GPU 반환 또는 중앙 usage/release·원장·Credit 수용이 아니다.
실제 S1 이미지는 이 변경을 아직 포함하도록 재빌드/스캔하지 않았고 기존 로컬
image/Grype 위험 판정은 그대로다. 현재 셸 kubeconfig에는 고정된 `local` context가
없어 정확한 GET-only 대상 조회도 신원 검증 전에 중단됐다. 다른 context로 자동
전환하거나 실제 cluster/host/보존 DB에 쓰지 않았다. S1 `NotReadyForApproval`,
P1-O3/V1/V2 미수용이다. [검증 기록](../evidence/nri-s1-retained-source-json-2026-09-22.json)을 따른다.

다음 종료 조건은 선택 기능 추가가 아니라 정확한 격리 pilot host·관리 DB·registry
대상/허용 변경 범위, pullable image digest/취약점·license 판정, PSA/RBAC·host 영향
검토다. 그 뒤 별도 S1 canary와 독립 allocation/fence source의 실제 회계·GPU 추론을
수용해야 한다. 현재 합성 실패 시험은 그 권한으로 승격하지 않는다.
