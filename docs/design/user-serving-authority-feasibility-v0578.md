# 실제 authority 원문 가능성·첫 admission 예산 gate — v0.578

기준 `ce7b7b6` / schema062. [직전 실제 cleanup](user-serving-cleanup-pilot-acceptance-v0577.md)의 group `b522e6e5-6d6d-45d6-ba62-5eafbe41a030`/attempt `119289c9-96db-49a8-b90a-80ecce6b07d6`만 대조했다. [검증](../evidence/user-serving-authority-feasibility-v0578-2026-10-12.json)은 실제 READ ONLY와 로컬 합성 시험을 구분한다. 제품imagev0.576/source18d88f7·host570/source13·4는 변경하지 않았다.

## 실제 입력 확인: 등록과 원문은 다르다

현재 보호된 kubeconfig/subject·제품4 Ready/같은 Deployment UID/image·Secret data SHA/API·DB Pod UID·node UID/boot/helper를 확인했다. 공식 group/observation-assessment/metering GET와 gp_api native TLS `REPEATABLE READ, READ ONLY`에서 allocation source2/release source6이 존재하지만 session/snapshot/fact·runtime link·usage report·계량 source·candidate provenance·settlement·usage/ledger는0임을 확인했다. 현재 group ApiAbsent·Unknown hold180microcredits를 보존했다. 현재 Credit enabled/uncertain이며 기존 `CreditExecution.prepare`는 guaranteed pre-DML `CreditExposureUncertain`409다. 진단 Actor는 인증된 새 사용자 요청이 아니고 거래는 READ ONLY임을 재확인했다.

기존 read-only host root helper로 원래 양 노드의 source directory8을 inode/pin·public registration/중앙 ID/epoch/revision과 대조했다. SQLite `mode=ro/query_only`에서 raw·ACK·quarantine 모두0이며 원래 database file identity/mtime/ctime가 같다. source13·4의 등록 현재성과 **아직 생산하지 않은 원문**을 구분한다. key/token/FD내용/args/environ·GPU driver 읽기·source/epoch/FIRST/ACK·native/host/GPU 효과0이다.

직전575의 해시 보존 original frame2는 activation/frontend 미시도·no_runtime_attempt·정상 close/exit0를 기록한다. 이번에는 닫힌 FD/owner를 재발견하거나 새 frame으로 과거를 소급하지 않았다. 이 자료와 source8의 empty history는 확인한 경로의 입력 부재이며 모든 외부 원문 부재, NeverAllocated/물리 반환 증명은 아니다.

따라서 이 attempt의 **기존 원문 재전송만으로 비영 정산을 진행할 입력이 현재 확인되지 않는다**. 현재 API404/Pod0·권한 승인·새 key/epoch·합성 allocation/fact로 이를 채우지 않는다. batch recovery의 `require_batch`도 제거하지 않는다. 원래 native/custody·원문이 따로 확보되면 기존 중앙 후보/독립 심사/원자 usage·release·원장·Credit로 처리하되, 전체 과거 Unknown의 강제 해제를 첫 배포판 완료 조건으로 바꾸지 않는다.

## 미래 멀티노드 수용을 막는 실제 binding 불일치

현재 native source8은 **노드 안의4 source가 동일 binding**, 두 노드 사이 binding은 다르다. AMD `186f899e…`와 ARM `c6dbc165…`는 original node bootstrap/설치 출처에 묶인다. 서로 같은 값으로 재등록하거나 native 검사를 생략할 수 없다.

이 실제 public registration을 기존 relay `_source_set`의 pure gate에 넣어 `AuthoritySourceScopeMismatch`를 재현했다. registration/token reader는 명시적 TEST stand-in이고 실제 token·outbox·원문·remote는 사용하지 않았다. 이는 actual 원문의 수용이나 실제 allocation/fence/반환 권위가 아니다.

relay/receipt와 중앙 usage candidate/settlement bridge에는 전체 source의 단일 global binding 가정이 남아 있다. 원래 native 계약은 node-specific인 만큼 **노드별 exact binding을 끝까지 전달**하도록 보정해야 prospective GPU 원문도 멀티노드 후보로 연결할 수 있다. 한 노드 안의 scope/boot/device/authority 결합, source ID/principal/public-key 독립성·현재성·CAS/head/ACK·원자 회계는 유지해야 한다. legacy receipt/raw를 덮지 않고 닫힌 versioned 계약으로 수용한다. 이 증분은 불일치 재현까지이며 해당 보정은 다음 필수 구현이다.

## 독립적으로 완료한 운영 도구 보정

`scripts/admit_user_serving.py`는 기존 비변경/비구속 `:preflight`를 실제 reserve·placement/namespace/webhook/network 작업 **전에** 읽는다. deployment/revision(정수)/owner·quota/Credit·known-policy booleans와 reservation/execution/admission false·Credit binding false를 대조해 private transcript에 저장한다. 알려진 tenant Unknown이면 reserve intent·새 group/hold·네트워크 효과 없이 멈춘다. API/DB/schema/회계 경로를 추가하지 않았다.

positive preview는 authorization/lease나 물리 proof가 아니다. 실제 reserve/prepare/route/worker/native는 기존 현재 권한·CAS·quota·Credit·기한을 다시 심사한다. preview 뒤 경쟁 Unknown도 기존 reserve가 거절하며, 응답 유실·같은 transcript 재시작은 자동 재송신하지 않는다. 이전4 mutation과 실제 HTTP `POST :preflight`1을 구분한다. 이미 있는 Unknown의 해제·재실행·host 효과를 만들지 않는다.

## 시험·보존·다음 필수 작업

최종 관련5파일132 수집/실행/통과·JUnit364.404초·동일 source/collection-JUnit exact·fail/error/skip0·경고2다. 전체581파일16,717은 수집만/전수 실행0이다. 자체 새 /tmp PostgreSQL을 종료했고 정적/문서/OpenAPI/CRI/diff7 검사를 통과했다.

신규11은 preview 신원/권위 승격8·알려진 Unknown/재시작·preview 뒤 실제 worker Unknown 경쟁·응답 유실을 검증한다. 예비61의60 통과/1 TEST placement 누락과 보정 경쟁1 통과는 보존하며 최종 합산0이다. 최종 관련/전체 수집·실행·통과 수는 증거/status에 따로 기록한다. 양성 LWS/native/authority는 TEST이며 실제 물리 반환을 의미하지 않는다.

SQL001..062/uv.lock63·원본11/frozen45/서명 receipt·sqlite·native70·기존 source1,536 중 script/TEST2 외·직전46증거/private8,208를 보존했다. 보존35DB 접촉0·현재 설치/자격/RBAC·host/GPU/Unknown 변경0이다. 초기 READ ONLY 진단의 잘못된 table명/row adapter 오류도 보존하고 성공 수에 합산하지 않는다.

다음 **P1-O3 node-specific authority binding**: 닫힌 node map/legacy 호환 relay receipt→current source/head/ACK 재전송·재시작→중앙 rank별 runtime/allocation/release candidate→같은 기존 settlement bridge/receipt를 연결하고 잘못된 node/boot/binding·source 철회/경쟁·감사 rollback을 시험한다. 현재 없는 과거 원문을 이 수정으로 만들었다고 주장하지 않는다. 그 뒤 prospective 권위·NRI·계량 publisher·원래 full lifetime을 준비한 실제 GPU 수용을 수행한다. 현재 설치의 Unknown은 보존하며 필요 시 이미 승인된 **기존 pilot 보존/독립 신규 설치 수용** 경로에서 새 대상·민감 자격 목적지·host 영향 변경분을 대조한다. same-install P2→P3/RC/최종 전수와 실제 GPU·반환·비영 정산/다중 노드는 여전히 필수다. 선택 UI/지원 확대·같은 승인 재질의0이며 첫 배포판 미완료다.
