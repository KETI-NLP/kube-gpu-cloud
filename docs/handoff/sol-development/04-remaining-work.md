# 04 — 남은 구현의 상세 티켓과 검증 기준

## v0.829 후속 현재 — NVML 미기입 출력 결함 보정 / 관련481 수용

[최신 상태](../../design/status.md) · [계약](../../design/nvml-physical-architecture-eligibility.md) · [검증](../../evidence/nvml-required-memory-output-2026-10-28.json).

반환 inventory와 FIRST 사전검사가 success 응답의 미기입 used/protected 값을 ctypes 초기0으로 받아들이던 결함을 재현·보정했다. 필수 필드는 unavailable sentinel로 시작하고 보고된 행만 기존 가용성 계약으로 거절한다. 실제 empty/기록된0·비영 readability는 유지하며 ALL/current/독립 end/fence·기존 회계 경로는 바꾸지 않는다. 제품2/TEST3파일·관련11전체파일481수집/실행/통과(신규15)·1443phase·exit0·경고3·정적3·초기4실패/집중10 가산0·전수0이다. 새/tmp PG teardown/범위 pidfile0·SQL64/lock/원본11/동결45·보존35DB 유지다.

개발909은5f35f904…이며 새 공급/실제 클러스터·GPU·source/Unknown 변경0이다. 실제 중앙317ef965와 현재 두 장비의 반환 backend 미수용은 그대로다. **바로 다음:** P1-O3/R2 적격 실제 allocation·전체 backing 종료·재실행 차단 생산 경로→같은 실행 P1-O2 source/S1/Raw/archive/headACK·유실/재전송/재시작/current·기존 비영GPU/LWS·지원 다중노드→동일P2/P3/고정 후보 공급·최종 회귀/RC다. 같은 진단/ALL/reset·빈 flush/새 프로젝트 우회로 대체하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 원래 outbox8 실제 대조 완료 / P1 실행 증거가 선행

[최신 상태](../../design/status.md) · [검증](../../evidence/current-source-outbox-readiness-2026-10-28.json) · [P1 조건](../../design/current-node-cohort.md).

중앙 observation source/session/batch/archive/link0·allocation/release source8의 session/raw0과 원래 노드 outbox8의 retained/ACK/quarantine0을 각각 실제로 확인했다. 지정8개 밖의 원본 부재 증명은 아니다. workstation1 등록4는 현재 boot 일치, Spark 등록4는 현재 boot 불일치다. 새 epoch/프로젝트나 빈 flush로 과거 Gap/Unknown·현재 tenant Credit/quota를 우회하지 않는다. 같은909 공급·전환·진단을 반복하지 않는다.

기록 DB26/host16명령 모두 exit0·읽기 전용 tunnel 종료·DB149 지문 직전 전환과 동일·4384 SHA/SQL64/lock/원본11/동결45 유지·35DB 접근0이다. 제품 변경/새 pytest 수집·실행·통과/새PG0이며 실제 source/S1/재전송/정산 수용은 아니다. 키·토큰을 여는 host writer·GPU/reset/Rancher 변경0이다.

**바로 다음:** P1-O3/R2 지원 backend의 실제 allocation·전체 backing 종료·재실행 차단과 적법한 실행 조건을 해결한다. 이후 같은 실행의 P1-O2 source/S1/Raw/archive/headACK·유실/재전송/재시작/current→기존 중앙 비영GPU/LWS·지원 다중노드 정산→동일P2 공식 사용자/복구→P3 고정 범위/후보 최종 회귀/RC다. 현재 추가 RBAC/관리 이동 승인이 필요한 것으로 바꾸지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 중앙909·DB149 보존 완료 / 실제P1이 다음

[최신 상태](../../design/status.md) · [공식 전환](../../design/observation-snapshot-central-image.md) · [검증](../../evidence/observation-snapshot-central-rollout-2026-10-28.json).

공유 release Secret1/기존 Deployment4 CAS5와 새 Pod4 Ready·원래 replay/추가CAS0·실제 설치909/317ef965·자기 역할4/TLS health2·DB149 전후 지문 보존을 수용했다. 실제 새 API GET14/HTTP200에서도 ExecutionUnknown revision6/held180·6 quota2/2·만료 scope·관측/정산 Ineligible이 유지된다. Rancher/host/GPU/source/회계 해제·schema migration0이다. 같은 제품/scripts/TEST bytes의 직전459결과는 재사용이며 이번 새 pytest/새PG/전체 회귀0이다. 로컬 잠금 초기1실패/원격0→같은 검사 순차 성공을 보존했다.

**바로 다음:** 새 완료 부모26dd5ee0…/head6dfaeae9…를 사용해 원래 적격 source/S1/내구 Raw/archive/headACK·응답 유실/재전송/재시작/current와 독립 allocation/end/fence·기존 중앙 비영GPU/LWS/지원 다중노드 정산을 수용한다. 완료 공급/중앙 전환을 다시 실행하지 않는다. 원래 Unknown/tenant Credit/quota·Gap 보존·추가 선택 진단/관리 이동은 제외한다. 동일P2 공식 사용자/복구→P3 고정 범위/후보 최종 회귀/RC는 남는다. SQL64/lock/원본11/동결45 유지·35DB 접근0·첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 중앙 이미지 공급 완료 / 공동 릴리스 전환이 다음

[최신 상태](../../design/status.md) · [계약](../../design/observation-snapshot-central-image.md) · [검증](../../evidence/observation-snapshot-central-image-2026-10-28.json).

현재909/317ef965의 Python3.12.14 이미지 검증과 실제 동일 node TLS import/ref-content·CPU canary·원래 UID 임시5개 정리를 완료했다. 관련12전체파일459수집/실행/통과·1377phase·exit0이며 초기447통과/11실패/PG setup1오류·옛 결과는 가산0이다. 새/tmp PG 잔여0·SQL64/lock/원본11/동결45 유지·Rancher/GPU/source/회계 변경0이다. 실제 중앙은 이전907이고 shared Secret/Deployment CAS0·GPU 수용/첫 배포판 완료가 아니다.

바로 다음은 **기존 완료 부모에서 새 공동 릴리스 전환**이다. fresh 권한/UID/boot/spec·실행 queue·기존 pilot DB149 읽기 전용 fingerprint→새 계획/서버 dry-run→공유 Secret1/기존 Deployment4 CAS→설치909/TLS/역할/Ready/replay를 수용한다. 같은 image import나 API-only 공유 manifest 변경·불필요한 schema migrate는 하지 않는다. 이후 적격 실제 P1 source/S1/Raw/headACK·응답 유실/재전송/재시작/current·독립 allocation/end/fence·기존 중앙 비영GPU/LWS/지원 다중노드 정산→동일P2 공식 사용자/복구→P3 고정 범위/후보 최종 회귀/RC가 남는다. Unknown/tenant Credit/quota·Gap 임의 해제와 Rancher 이동은 없다.

## v0.829 후속 이력 — 새 offline909/317ef965 및 installer umask 보정 수용

[최신 결과](../../design/status.md) · [공급·검증](../../evidence/observation-snapshot-offline-2026-10-28.json) · [공식 입력](../../design/observation-control-offline-inputs.md).

서버 스냅샷 보정1모듈을 새 wheel7/전체909·양 아키텍처 V6에 반영했고 console27/import51/복구help3·cold bytes·native6 동일을 확인했다. installer의 umask077 의존 결함은 새 inode의 FD fchmod/확인으로 고쳤다. 최종6파일316수집/실행/통과(신규5)·948phase·실패/오류/skip0이며 초기 pipeline/helper 오류·311 중1실패·옛66/311은 가산0이다. 정확 mode staging과16손상/경쟁/부분 재시작 사례는 실제 host/GPU 수용이 아니다. 새 전달본에는 보정 stdlib installer도 별도 pin한다.

다음은 Rancher 이동 없이 적격 실제 P1 선행과 source/S1/Raw/headACK·유실/재전송/재시작/current·독립 allocation/end/fence·기존 중앙 비영GPU/LWS/지원 다중노드→동일P2 공식 사용자/복구→P3 고정 지원 범위/후보 최종 회귀/RC다. 완료한 공급/진단 반복·기존 Unknown/tenant Credit/quota/Gap 임의 해제로 대신하지 않는다. 실제 클러스터/새PG/35DB 접근0·SQL64/lock/원본11/동결45 유지·첫 배포판 미완료다.

## v0.829 후속 이력 — 관리 배치 변경 제외 / P1-O2 조회 현재성 보정

[최신 결과](../../design/status.md) · [조회 스냅샷 검증](../../evidence/observation-read-snapshot-2026-10-28.json) · [계약](../../design/user-serving-observation-links.md).

사용자 결정으로 Rancher는 이동하지 않는다. 아래 관리 이동 승인 대기는 이력으로 전환하고 개발 필수 선행에서 제외한다. 특정 Rancher 배치/노드 전원 조작은 제품 완료 요건이 아니다. 관측 목록/원문/assessment의 source/link·session·head·graph 조회를 인증 전에 기존 DB 스냅샷으로 결속하는 P1-O2 보정을 진행했다. 새 요청의 권한·철회·원문/회계 보호는 유지하고 실제 GPU/authority 수용으로 승격하지 않는다.

관련4파일66수집/실행/통과(신규12)·실패/오류/skip0·exit0이며 별도 관련 수집66은 본문0이다. 초기 결함1실패/TEST 식별자 오류3실패와 보정 집중12는 별도 보존·최종 가산0이다. 다음 필수는 실제 source/S1/Raw/headACK·응답 유실/재전송/재시작/current와 적격 allocation/end/fence·기존 중앙 비영GPU/LWS/지원 다중노드→동일P2 사용자/복구→P3/후보 최종 회귀/RC다. 이전 소스의31,468 전수·offline909/b0cb를 이번 변경 후 통과/현재 공급으로 표시하지 않는다. Unknown/tenant Credit/quota·Gap 보존·SQL64/uv.lock/원본11/동결45 유지·35DB/실제 클러스터 변경0·첫 배포판 미완료다.

## v0.829 후속 이력 — 중앙 현재성 갱신 / 당시 관리 배치 검토

[최신 결과](../../design/status.md) · [전수 검증](../../evidence/full-development-regression-2026-10-28.json) · [실제 선행](../../design/current-node-cohort.md).

기준477f9cb8 후속 [CAS 로컬 모형](../../evidence/management-placement-feasibility-2026-10-28.json)은 응답 유실·재시작·전체 spec/UID/generation/RV 경쟁·원복20수집/실행/통과·실패/오류/skip0이다. old-looking GET도 자동 재전송 불허·affinity만 원복/digest 유지·재호출 거절을 확인했고 기존 preview11/제품 pytest 가산0이다. 외부 요청/서버 dry-run/실제 변경0이며 옛 writer 재생0이다. 다음은 이미 질문한 새 CPU 관리 변경 범위 확인 후 실제 guarded rollout/접속 검증이다. 추가 모형·같은 진단 반복을 새 필수 티켓으로 늘리지 않는다.

10월28일13:59 KST의 [관리·저장소 배치 검증](../../evidence/management-placement-feasibility-2026-10-28.json): 명시 metadata26/exit0·Rancher4/endpoint 전부 workstation1·Longhorn6 healthy/각3RW/engine 전부 workstation1/PDB0이다. workstation2 Ready/동일 amd64 digest cache·metrics는 실제 content/부하 수용이 아니다. Rancher 하나의 affinity와 같은 digest 고정만 직접 바꾸는 CPU 배치안은 합성 preview11통과·서버 dry-run/patch/pytest0이며 새 관리 대상 변경 범위는 미승인이다. 범위 확인→fresh subject/RBAC/UID/specSHA/RV→dry-run/CAS→실제 Ready/endpoint/인증 TLS·실패 시 affinity CAS 원복/digest 유지가 바로 다음이다. node drain/전원·DB/PVC/저장소·GPU/reset·Unknown/Credit·RBAC/Secret 변경은 포함하지 않고 PDB를 우회하지 않는다. 관리 이동만으로 P1 물리 분리/정산을 수용하지 않는다.

10월28일의 [원래 보관 자료·영향 확인](../../evidence/original-archive-and-node-impact-2026-10-28.json): 사용자는 완전 전원 OFF/ON은 Spark만이었다고 확인했다. gp615 한정 고정 응답20/metadata657 대조에서 적격 committed Close/fact를 찾지 못했으나 다른 보관소의 원본 부재는 미증명이다. workstation1은 비종료 Pod63/Rancher4/PVC참조6·pilot3 DB/API/LWS/Volcano가 있어 즉시 전원 조작하지 않는다. 생성 discovery cache69는 SHA 검증·복구 보관/명시 cache-dir로 바로잡았고 제품/자격/전원/회계 변경0이다. 다음은 별도 적격 원본 또는 현재 Rancher/control/storage 가용성을 보존하는 구체 물리 위험 분리·정확한 영향/기존 승인 대조다. 이 운영자 사실은 release/fence/Unknown 해제 권위가 아니다.

10월28일13:40 KST의 [중앙 GET14](../../evidence/actual-central-current-2026-10-28.json)는 전부 HTTP200·metadata16/exit0·임시 tunnel 종료다. 현재도 Unknown6/held180/exposure blocked·quota6범위2/2·만료 Ready5·ApiAbsent/기지 UID·관측/정산0·Ineligible이다. cleanup-only UID 복구의 현재 부적격을 기존 코드/로컬 계약으로 대조했으며 실제 복구 요청0이다. 영구 변경·새 pytest·35DB 접근0·전체 DB 불변/물리 권위 증명은 아니다. 아래13:35의 중앙 미조회는 당시 이력이다.

10월28일13:35 KST의 [새 kubeconfig 검증](../../evidence/replacement-credential-authentication-2026-10-28.json)에서 같은 endpoint/CA·새 토큰·기존 principal 인증을 수용했다. 권한4·GET7·namespace UID3/Node UID2/API UID 일치·두 Node/API Ready다. 추가 RBAC·영구 변경·제품 API GET/tunnel0이며 중앙 scope/Unknown/Credit/quota/source는 아직 미조회다. 신원/권한 review의 일시적 POST를 GET과 구분한다. 옛 자격의 [Unauthorized 이력](../../evidence/actual-authentication-recheck-2026-10-28.json)은 보존하되 현재 차단으로 반복하지 않는다.

eade442a·4372 SHA의 로컬 고유31,468개/94,404phase 검증은 완료했다. 원래 exit0 20,738+재개10,730·중복0·872 exit0묶음·정적5 각 시도·새/tmp PG 잔여0이다. 용량 중단3묶음 전체 재실행과 중복13통과 제외를 명시하며 단일 무중단 전수로 재라벨하지 않는다. 이 로컬 전수나 이미 끝난24,009 우선목록을 미완료로 반복하지 않는다.

**다음 실제 P1-O3/R2:** 원래 allocation/end/fence·전체 backing의 적격 복구 또는 구체 물리 위험 분리와 적법한 현재 scope/tenant Credit/quota가 필요하다. 이어 원래 source/S1/headACK·유실/재전송/재시작/current·실제 비영GPU/LWS/지원 다중노드→동일P2 공식 여정/복구→P3 배포/장애/복구/RC를 수용한다. 해결된 인증·완료한 전수와 같은 진단/설치·source/scope 회전을 반복하지 않는다. 실제 후보 변경/RC에 필요한 최종 검증은 별도다.

새 source로 과거 Gap 소급 증명·Unknown 임의 해제·새 프로젝트 우회·반복 GPU reset/같은 진단은 하지 않는다. 제품/scripts/TEST 변경·실제 환경/회계 변경·35DB 접근0·보존자료/909b0cb 유지·첫 배포판 미완료다.

## v0.829 후속 이력 — 개발 우선24,009 완료 / 전수·실제P1 잔여

[최신 결과](../../design/status.md) · [개발 검증](../../evidence/development-priority-regression-2026-10-27.json) · [실제 현재성 경계](../../design/current-node-cohort.md).

기준86467d3e·고정4370 SHA의24,009개 개발 탐색은 수집/실행/통과24,009·72,027phase·392 exit0·정적5·원래 작업 종료·새/tmp PG 잔여0으로 완료했다. 감사5642참조·옛 pass 가산0이다. 전체31,468 수집2회와 최종 전수 통과는 다르다. 같은 우선목록을 미완료 티켓으로 반복하지 않는다.

**다음 로컬 검증:** 후보 소스를 고정해 전체31,468 회귀를 수행한다. **다음 실제P1-O3/R2:** 같은 개발 클러스터에서 인증 가능한 자격으로 대상/UID/TLS/권한을 재확인한다. 현재 재조회는 Unauthorized로 GET0/tunnel0이며 이전07:20Z 상태를 새 관측으로 표시하지 않는다. 더 높은 RBAC·인증 완화·다른 관리자 자격 우회로 해결했다고 하지 않는다.

자격 복구 뒤에도 적격 원래 복구 또는 구체 물리 위험 분리·현재 scope/tenant Credit/quota가 필요하다. 이후 원래 source/S1/headACK·유실/재전송/재시작/current·실제 비영GPU/LWS/지원 다중노드→동일P2 공식 여정/복구→고정P3/RC를 수용한다. 모든 과거 Unknown의 강제 해제가 종료 조건은 아니며 새 프로젝트·timeout/임의 SQL·반복 진단/설치로 우회하지 않는다. 제품/scripts/TEST/실제 변경0·SQL64/lock/원본11/동결45/909b0cb·보존35DB 유지·첫 배포판 미완료다.

## v0.829 후속 이력 — 종료 동시 호출 회귀 수용 / 당시 다음 탐색24,009

[현재 결과](../../design/status.md) · [계약](../../design/exited-client-storage-retention.md) · [검증](../../evidence/terminal-cas-concurrency-2026-10-27.json).

고정4369 SHA·관련5전체파일162수집/실행/통과·486phase·3 exit0·정적5다. worker별 보호 API 밖 head 조회를 사전 고정으로 보정하고 stale 거절/정상 원래 owner의 단일 Read·Raw2사례를 추가했다. 제품 CAS/권한/회계 변경0이다. 첫 집중5통과/1실패·최종 집중6과 옛 전수7,378통과/1실패는 최종162에 합산하지 않는다. 원래 전수178작업과 이번 원래 작업 모두 종료·정확한 새/tmp PG 잔여0이다.

**다음 개발·시험:**24,009개는 옛 완료를 순서 결정에만 쓰고 이번 관련162와의 중복81을 뺀 개발 탐색 우선목록이다. 최신 전수 미통과 수라는 뜻은 아니며 후보 고정31,468 전체 회귀는 별도 필수다. 실제 P1-O3/R2 적격 원래 복구/물리 위험 분리·현재 scope/Credit/quota→원래 source/S1/headACK·유실/재전송/재시작/current·실제 비영GPU/LWS/지원 다중노드→동일P2/P3/RC도 남는다. actual64·설치 반복/Unknown 우회는 하지 않는다. 실제 변경/35DB 접근0·SQL64/lock/원본11/동결45·909b0cb 유지·첫 배포판 미완료다.

## v0.829 후속 이력 — 잔여5,099 완료 / 전체 회귀·실제 P1 필수 잔여

[현재 결과](../../design/status.md) · [로컬 검증](../../evidence/remaining-development-regression-2026-10-27.json) · [실제 GET](../../evidence/actual-startup-recheck-2026-10-27.json).

지정5,099사례의 개발 탐색은 기준cf139f67·고정4367 SHA에서 수집/실행/통과5,099·15,297phase·80 exit0·원래 프로세스 종료·새/tmp PG 잔여0으로 완료했다. 208모듈 전체 실행이나 최신 전수 성공이 아니며 이전13,850과 계측0은 가산0이다. 제품/scripts/TEST 변경0이다.

**다음 개발·시험:** 변경 없는 제품코드909/b0cb 후보의 현재 전체 회귀를 독립 수행한다. 전체31,466 수집 수를 통과 수로 쓰지 않는다. 실제 P1-O3/R2는10월27일 GET14/metadata16에서도 Unknown6·held180/exposure blocked·quota6범위2/2·만료 Ready5·정산 Ineligible이 유지됐다. 적격 원래 복구 또는 구체 물리 위험 분리와 적법한 현재 scope/tenant Credit/quota가 먼저다. 이후 원래 source/S1/headACK·유실/재전송/재시작/current·실제 비영GPU/LWS/지원 다중노드→동일P2/P3/RC를 수용한다.

Spark Ready/새 boot/API404·진단/설치 반복·source 회전·새 프로젝트/임의 SQL/timeout으로 대신하지 않는다. 실제 source 등록/host GPU/전체 DB 재검증은 이번 범위가 아니다. 보존35DB·SQL64/lock/원본11/동결45/909b0cb 유지·명시 실제 변경 요청0·첫 배포판 미완료다.

## v0.829 후속 이력 — 대용량 ID 보정 / 잔여5,099 개발 탐색

[결과](../../design/status.md) · [수정계획](../../design/release-simplification-revision-plan.md) · [검증](../../evidence/bounded-test-identities-2026-10-27.json).

시험 본문이 아닌 자동 표시 ID/환경 변수의 크기가 PG 종료를 E2BIG로 막았다. TEST11파일의 표시 ID12개만 보정·입력/본문/fixture/거절 AST 동일·제품/scripts/신규 시험0이다. 고정4366 SHA·11전체파일572수집/실행/통과·1716phase·3 exit0·정적5·감사99참조다. 실제 새/tmp PG 선행→대용량 사례 마지막의 별도2개도 통과했고572에 가산0이다. 처음2개 CPU-only smoke/감사 오류는 DB 수용에서 제외했다.

전체31,466 독립 수집2회의 고유 ID/순서는 동일·최대32,868byte이며 전체 실행 수용이 아니다. 기준60f의 개발 탐색 완료13,850과 용량 중단2회·마지막call479/teardown1오류·원래 종료를 보존한다. 이를 최신 소스 통과로 합산하지 않는다.

**다음 개발·시험:** 표시 ID12개를 명시 매핑한 잔여5,099개 개발 탐색부터 이어가고 발견 결함을 보정한다. 최종 후보 고정 뒤 전체 회귀는 따로 완료한다. 실제 P1-O3/R2 적격 원래 복구/물리 위험 분리·현재 scope→원래 source/S1/headACK·유실/재전송·재시작/current·비영GPU/LWS/지원 다중노드→동일P2/P3/RC는 필수 잔여다. 같은 actual 진단/설치나 Unknown 우회로 대신하지 않는다. SQL64/lock/원본11/동결45/909b0cb·보존35DB 유지·실제 변경0·첫 배포판 미완료다.

## v0.829 후속 이력 — joint 회귀 보정 / 미완료 개발 탐색 우선

[결과](../../design/status.md) · [수정계획](../../design/release-simplification-revision-plan.md) · [검증](../../evidence/joint-replay-stable-collection-2026-10-27.json).

joint TEST의 낡은 중복 decode 기대2함수와 무작위 UUID11개 표시 ID를 보정했다. 제품/scripts/입력 값·거절/fixture 변경0·TEST6·신규0·고정4365 SHA·관련8전체파일466수집/실행/통과·1398phase·4 exit0·정적5다. 독립 전체 수집2회 각각31,466개가 순서와 고유 ID까지 동일하다. 직전 전수12,566 call통과/1실패와 중간/도구 준비 결과는 가산0·최종 전수 미수용이다.

**다음 개발·시험:** 미완료573전체파일·18,949사례부터 개발 탐색을 이어간다. 이전 소스의 완료 파일은 순서 결정에만 사용하고 후보 고정 뒤 전체 회귀 수용은 따로 완료한다. 실제 P1-O3/R2의 적격 원래 복구/물리 위험 분리·현재 scope→원래 source/S1/headACK·재전송/재시작/current·비영GPU/LWS/지원 다중노드→동일P2/P3/RC도 남는다. 동일 actual 진단/설치나 Unknown 우회로 대신하지 않는다. 현재909/b0cb/SQL64/lock/원본11/동결45 유지·실제 환경/보존35DB 접근0·첫 배포판 미완료다.

## v0.829 후속 이력 — current offline909/b0cb 수용 / 전수·실제 P1 잔여

[결과](../../design/status.md) · [입력·해시](../../design/observation-control-offline-inputs.md) · [검증](../../evidence/recovery-offline-current-inputs-2026-10-27.json).

현재 wheel7/양 아키텍처 V6와 새 환경의 CLI27/import51/복구help3·전체909·캡슐45파일·실패/경쟁/재시작16사례를 완료했다. 고정4364 SHA·6전체파일311수집/실행/통과·933phase·exit0·정적5·감사573참조·native6/고정 의존성 유지·실제 설치0이다. 직전626/옛311 가산0·제품/TEST/실제 환경/35DB 변경·접근0이다.

**다음 개발·시험:** 새 current native pair로 전체 개발 회귀를 실행한다. 전체31,466 collect-only와 실제 통과를 구분한다. 실제 P1-O3/R2 적격 원래 복구/물리 위험 분리·현재 scope→source/S1/ACK·재전송/재시작·비영GPU/LWS/지원 다중노드→동일P2/P3/RC는 유지한다. 같은 실제 설치/진단·Unknown 우회로 대신하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — S1 재호출 시험 보강 / 현재 전수·설치물 잔여

[구현·검증](../../design/status.md) · [증거](../../evidence/s1-retained-graph-regression-2026-10-27.json).

기존 원래 graph를 재사용하는 계약에 맞춰24개 양성 함수와 공통 TEST 검증을 보강했다. 원문 COMMIT 뒤1회 해석, stale/current head 재호출의 원문/저널/센서 불변·모든 graph 객체 동일성을 확인한다. 제품/scripts 변경0·TEST25·나머지 함수/fixture AST 동일·새 gate/권위/회계0이다. 고정4363 SHA·29전체파일626수집/실행/통과·1878phase·4 exit0·직접50·정적5·감사228참조다. 초기 전수2실패/중단·sandbox 준비 실패·분할 전 부분 실행·과거 pass는 가산0이다.

**다음 개발·시험:** 현재 소스 전체 회귀와 공식 offline909/b0cb를 검증한다. 전체31,466 collect-only와 실제 통과를 구분하며 새 캡슐/실제 배포는 아직0이다. 실제 P1-O3/R2의 적격 원래 복구/물리 위험 분리·현재 scope→source/S1/headACK·재전송/재시작·비영GPU/LWS/지원 다중노드→동일P2/P3/RC는 유지한다. 실제 환경/Unknown/Credit/quota/slot·새PG/35DB 접근0·보존자료 유지·첫 배포판 미완료다.

## v0.829 후속 이력 — local backup 입력 보정 / 전체 회귀·실제 P1 잔여

[구현·검증](../../design/status.md) · [증거](../../evidence/local-backup-optional-password-2026-10-27.json).

기존 password 없는 Unix socket backup 거절은 보정했다. 신규3에서 명시 자격 보존·단일 staging·동시2/실패 재호출 거절, 관련6전체파일107수집/실행/통과에서 installed API/CLI/worker·기존 local-simulated 회계·실제 새/tmp dump/restore·재시작·닫힌 gate를 검증했다. 고정4362 SHA·321phase·exit0·정적5·감사46참조·예비3/직전918 가산0이다. 실제 GPU/독립 권위·provider RPO/RTO·전체P2/P3 수용은 아니다.

**다음 개발·시험:** 현재 소스/입력의 전체 회귀와 공식 offline 산출물을 검증한다. 전체31,466 수집만으로 통과를 선언하지 않는다. 실제 P1-O3/R2의 원래 적격 증거/물리 위험 분리·현재 scope 선행과 source/S1/headACK·재전송/재시작·비영GPU/LWS·지원 다중노드→동일P2/P3/RC는 유지한다. 실제 환경/35DB 접근0·SQL64/lock/원본11/동결45·역사 Unknown/Credit/slot 보존이며 첫 배포판 미완료다.

## v0.829 후속 이력 — 기존 복구·schema 검증 보정 / 전수 잔여

[구현·검증](../../design/status.md) · [증거](../../evidence/release-regression-recovery-2026-10-27.json).

agent-local COMMIT 뒤 중단 예외 보존과 기존 역할 checker의 공통 schema064/hash 검증을 고쳤다. import 이름 충돌만 고친 두 모듈은 정규화 AST가 같으며, graph 재사용/drain/legacy 추가2열 null TEST 계약을 보강했다. 고정4361 SHA·관련22전체파일918수집/실행/통과·신규39·2754phase·exit0·정적5·감사338참조다. 초기892의888/4 TEST 오류·전수 환경/기록기 실패는 별도이며 과거 pass를 가산하지 않는다. 현재 전체31,463 수집과 최종 전수 통과는 다르다.

**다음 개발·시험:** 기존 local populated backup helper의 password 없는 Unix socket DSN `KeyError` 보정과 installed API/CLI/worker·기존 회계→민감 dump/restore·닫힌 복구 gate다. 이후 현재 소스의 공식 설치물과 최종 전수를 고정한다. 실제 P1-O3/R2는 마지막 실제 GET24 기록의 적격 원래 증거/물리 위험 분리·현재 scope 선행을 유지하며 source/S1/headACK/재전송·실제 비영GPU/LWS·지원 다중노드→동일P2/P3/RC는 미완료다. 로컬 성공을 실제 수용으로 승격하지 않는다.

SQL64/lock/원본11/동결45·보존35DB 보존, 실제 cluster/GPU/source/제품DB/Unknown/Credit/slot·배포 변경0이며 첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 착수 전 중앙/boot 선행 차단

[원인·순서](../../design/current-node-cohort.md) · [검증](../../evidence/actual-startup-current-blockers-2026-10-26.json).

실제 GET24에서 Unknown revision6/held180·exposure blocked·6 quota 범위 GPU2/2, 만료 Ready5와 ApiAbsent group의 publisher0/usage 없음/link0/settlement0·assessment Ineligible을 확인했다. 원래4 source revision3은 인증 조회에 성공하지만 모두 이전 boot이며 현재 Spark boot와 다르다. API404/종료/등록 조회 성공·이전 로컬68batch 성공은 반환/실행 권한이 아니다.

**다음 개발·시험 P1-O3/R2:** 원래 Unknown의 적격 종료/fence/backing 자료를 통한 기존 중앙 복구 또는 구체 공유 물리 위험 분리와 실행 가능한 현재 scope가 먼저다. 그 뒤 전향적 원래 source boot/epoch/CAS→하나의 실제 primary/daemon/첫 Node/user/S1 Raw/archive/headACK·유실/재전송/재시작/current→기존 중앙 비영GPU/LWS 정산·지원 다중노드→동일P2/P3/RC·최종전수다. source만 회전·만료만 갱신·새 프로젝트/SQL/timeout 해제·동일 진단/설치 반복으로 우회하지 않는다.

고정4359 SHA·metadata 명령119성공/초기 catalog1실패·자기 tunnel2 종료·감사175참조·제품/TEST/pytest/전수/새PG/35DB 접근·실제 변경0이다. 초기 감사 lookup2/범용 catalog4개 기대 오류는 보존·원래4 ID로 보정했고 보존자료 유지·첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 진단 bytes의 격리 중앙 전송·복구

[범위·다음 단계](../../design/client-storage-active-window.md) · [검증](../../evidence/client-storage-content-central-2026-10-26.json).

직전 실제41frame/361104byte는 불변으로 두고 **TEST 생산자/S1·신원**의 기존 chunk/outbox→API/새/tmpPG/archive를 검증했다. 68batch·중앙 COMMIT 뒤 응답 유실1·키 없는 재개·68ACK/68archive/export 일치·ACK 뒤 재upload/재표본0·비영 Credit hold/원장/예약/quota 불변이다. 실제 pilot source/S1·물리/정산 수용이 아니다.

고정4358 SHA·외부 임시1파일1수집/실행/통과·3phase·exit0·감사28참조·새/tmpPG2 종료/잔여0이다. 초기1실패는 mode41 base64를 hex로 기대한 TEST 오류로 보존했고 기존 decode_frames를 사용했다. 저장소 제품/scripts/TEST/실제 변경·전수/35DB 접근0·과거601 가산0·보존자료 유지다.

**다음 개발·시험 P1-O3/R2:** 실제 원래 primary/daemon/첫 Node/user/source/S1 신원과 현재 위임으로 해시 조회→종료 Raw/archive/headACK·유실/재전송/재시작/current를 수용한다. TEST 신원/로컬 성공이나 같은 자기 진단·설치 반복으로 대체하지 않는다. 적격 전체 backend·기존 중앙 비영GPU/LWS 정산·지원 다중노드→동일P2/P3/RC·최종전수는 남으며 첫 배포판 미완료다.

## v0.829 후속 이력 — ARM 설치·원래 자식의 실제 활성64 수용

[실제 단회·다음 조건](../../design/client-storage-active-window.md) · [검증](../../evidence/client-storage-observed-child-actual-2026-10-26.json).

ARM711233 새 불변 prefix의909/파일45·CLI27/import51/새 함수 fresh import·native CPU·자기UID 정리 후 독립 재개방을 완료했다. 초기 원격 재개방1실패와 multiline 포장 오류의 로컬 재현/보정은 보존했고 재설치0이다. 기존39 manifest·현재parent/Secret/중앙5와 이전 Raw를 보존했다.

승인된 같은64·Root2/16KiB를 원래 post-arm 자식에서1회 실행했다. exit0·19.267초·miss0/capture/FD 복귀·응답732633byte fsync/재읽기 뒤 기존 decoder 수용이다. 41frame/361104byte·native13/task1·Root/storage2·storage Free 진입/반환2·미관측 Root0이다. typed firmware 응답0·미인증 source/전체 backing/end/fence 미해결·물리/S1/회계false를 유지한다.

같은4357 SHA·관련14전체파일 **601수집/601실행/601통과**(설치311/활성290, 중복0)·1803phase·각 exit0·감사636참조다. 설치395명령 중394 exit0/초기 재개방1 exit1, 활성90/90 exit0는 pytest와 별도다. 제품/scripts/TEST 변경·전체전수/새PG/35DB 접근0·보존자료 유지다.

**다음 개발·시험 P1-O3/R2:** 같은 진단/설치를 반복하지 말고 실제 원래 user/source/S1의 Raw/archive/headACK·유실/재전송/재시작/current와 적격 전체 backing/위임·지연/firmware·독립 end/fence를 수용한다. 기존 중앙 usage/release·원장/Credit 실제 비영GPU/LWS·지원 다중노드→동일P2 여정/복구→P3/RC·최종전수는 미완료다. 선택 gate 추가·ALL/reset 반복·Unknown 우회0이며 첫 배포판 미완료다.

## v0.829 후속 이력 — 관측 실행 자식의 새 공통 함수 offline 공급

[공급·검증·다음 실제 작업](../../design/observation-control-offline-inputs.md) · [검증](../../evidence/client-storage-child-offline-2026-10-26.json).

새 shared 함수를 포함한909 wheel7/양 아키텍처 V6·전체 staging·별도 로컬 보관본을 만들었다. native ELF6/고정 dependency31/tool161/upstream1409를 보존했고 wheel-only CLI27/import51/복구help3/전체909·14거절 선언과 새 exec의 설치된 함수 import를 검증했다. 실제 GPU/source/권위는 아니다.

고정4356 SHA·관련6전체파일311수집/실행/통과·933phase·exit0·감사428참조다. 최초311수집/309실행·통과/2 socket setup 오류는 권한 조정 뒤 같은 소스로 재실행했고 초기/과거290 가산0이다. 캡슐 실패/경쟁/재시작16사례(child18)는 별도다. 제품/scripts/TEST 변경·실제 효과/전수/새PG/35DB 접근0·보존자료 유지다.

**다음 개발·시험 P1-O3/R2:** 현재 승인·대상/권한/UID/boot·기존 완료parent/설치를 대조해 ARM711233 새 불변 prefix의 비활성 설치/독립 재개방/원래UID 정리, 이어 원래 자식의 실제 Raw/내구 보존/해석이다. 적격 전체 backend·실제 user/source/S1/headACK·유실/재전송/재시작/current·중앙 비영GPU/LWS/지원 다중노드→동일P2/P3/RC·최종전수는 미완료다. 같은 옛 공급/설치·ALL/reset 반복·Unknown 우회로 대체하지 않는다.

## v0.829 후속 이력 — 기존 initial-wake 실행 자식 연결

[계약·구현·시험·다음 실제 작업](../../design/client-storage-active-window.md) · [검증](../../evidence/client-storage-observed-child-2026-10-26.json).

같은64 arm 이후 고정 새 자식에서 기존 Root2/16KiB workload만 실행하도록 연결했다. 원래 pidfd/Popen·current RPC·기존 held task/native boundary·양성 종료/회수 뒤 seal/read하며 관측자/task 사후 채택·부모 BPF/자격 FD 상속·임의 source/command 입력은 없다. 기존 workload/정리의 AST 동일성과 물리/S1/회계false·내구 보존 전 decode0·권한 상실 뒤 자기 정리를 유지한다.

고정4355 SHA·관련8전체파일290수집/실행/통과(신규40)·870phase·exit0·정적검사·감사47참조다. CPU child/socket/pidfd는 실제 로컬이며 GPU/root/cgroup/boundary 양성은 TEST다. 최초50의49/1 TEST cgroup 구성 오류와 중간21/29/38은 보존/가산0이다. 제품2/TEST2 변경·새 센서/mode/source/회계/SQL0·전수/실제 효과/새PG/35DB 접근0·보존자료 유지다. 직전 실제 Raw 거절은 변경하지 않았다.

**다음 개발·시험 P1-O3/R2:** 새 shared 함수가 들어 있는 같은 소스의 공식 offline 설치물/CPU 검증→기존 설치 보존·현재 대상/권한/영향 대조→새 원래 자식의 실제 관측/Raw/해석 수용이다. 옛 설치물이나 부모-only overlay를 새 exec의 코드로 간주하지 않는다. 적격 전체 backend·실제 user/source/S1/headACK·유실/재전송/재시작/current·중앙 비영GPU/LWS/지원 다중노드→동일P2 여정/복구→P3/RC·최종전수는 미완료다. 선택 진단을 새 gate로 늘리거나 Unknown·ALL/reset으로 우회하지 않는다.

## v0.829 후속 이력 — 활성64 실제 단회 / 원문 보존·해석 거절

[실제 결과·구성 결함·다음 수정](../../design/client-storage-active-window.md) · [검증](../../evidence/client-storage-active-actual-2026-10-26.json).

명시 승인/현재 대상·권한·UID/boot·909/파일45 대조 뒤 Spark 같은64를1회 활성화했다. 원격exit0·19.208초·miss0·자기 정리/원래 FD 복귀·전후 신원 일치, private/tmp 응답732,632바이트·41 frame 361,104바이트를 fsync/재읽기 후 보존했다. 그러나 기존 의미 decoder는 DiagnosticError로 거절했다. native/task/storage birth0과 system-pages create-entry unclassified_guard1이며 빈 성공이나 물리/source/S1/정산으로 수용하지 않는다.

이미 실행 중인 관측자 workload와 arm 이후 자식 initial-wake 선택 계약의 불일치를 확인했다. 정확한 generic guard 내부 분기는 미확정이다. 실행 전 main adapter만 보정하고 원래 host source/packet 값/launcher·준비 승인false/시도0은 보존했다. 외부 임시39/39/39와 관련6전체파일229/229/229(신규6)·exit0·감사94참조는 별도이며 초기38/1·227/2 TEST 오류/과거 통과는 가산0이다. 제품/scripts 변경0·TEST1파일 보강·전수/새PG/35DB 접근0·보존자료 유지·실제 재전송/설치/서비스/DB/Unknown/Credit/slot 변경0이다.

**다음 개발·시험 P1-O3/R2:** 기존 원래 실행 자식/initial-wake·current·보유 종료/실패 정리 경로에 workload 수명을 연결하고 로컬 실패/경쟁/재시작을 검증한 뒤 실제 범위를 대조한다. 같은 잘못된 관측자 직접 실행 반복·task 사후 채택·새 센서/gate로 우회하지 않는다. 적격 전체 backend·실제 user/source/S1/headACK·유실/재전송/재시작/current·중앙 비영GPU/LWS/지원 다중노드→동일P2 여정/복구→P3/RC·최종전수는 미완료다.

## v0.829 후속 이력 — vendor API 버전 대조 / 실제 단계 유지

[전체 header 대조·정정·다음 조건](../../design/nvml-physical-architecture-eligibility.md) · [검증](../../evidence/nvml-contract-version-review-2026-10-26.json).

cgroup 한도 API는 전체 원본 기준580.178.04에 없고615.71.09/고정 main에는 있다. 웹 find 결과 부재로615 API도 없다고 본 오류와 최초 임시 checker의580 ALL enum 존재 기대는 원본/실패를 보존·정정했다. 현재 binary 지원·전체 backing/firmware·지속 fence 입증이 아니므로 새 fallback/setter/probe·드라이버 교체를 추가하지 않는다.

고정4352 repo SHA·공개 원본8개·정적 감사13참조·문서 검증이며 제품/scripts/tests 변경·pytest/전수·실제 효과·새PG/35DB 접근0이다. 고정 active64 packet·SQL64/lock/원본11/동결45/Unknown/Credit/slot은 그대로다. 과거 통과 가산0이다.

**다음 개발·시험:** 별도 확인 중인 활성 범위 확정→현재 대상/UID/boot/권한·영향 확인→준비된 packet 단회→private/tmp 원문 보존/기존 해석·실패 판정이다. 적격 전체 backend·실제 user/source/S1/ACK·유실/재전송/재시작/current·중앙 비영GPU/LWS/지원 다중노드→동일P2 여정/복구→P3/RC·최종전수는 미완료다. 새 API/ALL/reset 반복·Unknown 우회로 수용하지 않는다.

## v0.829 후속 이력 — 단회 활성 전달물·내구 원문 인수 준비

[고정 입력·실패 시험·다음 실제 작업](../../design/client-storage-active-window.md) · [검증](../../evidence/client-storage-active-packet-2026-10-26.json).

실제909 재설치 없이 두 해석기-only 메모리 overlay/공개130,678바이트 입력을 고정했다. 개발 host 원문은 기존 exclusive writer/파일 fsync→원래 dirfd/디렉터리 fsync→재읽기 대조 뒤 strict JSON/기존 의미 decoder로 해석한다. 옛 부분 파일·경로 교체·권한 상실·원격/의미 실패를 성공 inventory나 source/물리 권위로 올리지 않는다.

고정4351 repo SHA·별도10임시 입력·외부 임시 TEST1파일33수집/실행/통과·99phase·원래exit0·정적검사·감사33참조다. 최초26의23/3 TEST 예외 기대 오류는 별도 보존/가산0이다. 직전223은 재검사한 코드 SHA/감사이며 이번 통과 수에 가산0이다. 제품/scripts/tests 변경·실제 효과·전수·새PG/35DB 접근0·SQL64/lock/원본11/동결45/Unknown/Credit/slot 유지다.

**다음 개발·시험:** 활성 범위 확정→현재 대상/UID/boot/권한·설치물/영향 확인→고정 packet 단회→private/tmp 전체 원문 내구 보존→기존 해석·실패 판정이다. 준비 승인false/시도0은 보존하고 비활성 승인을 확대하지 않는다. 실제 user/source/S1/ACK·유실/재전송/재시작/current·적격 전체 allocation/backing/위임·FD/VMA/지연/firmware/end/fence·중앙 비영GPU/LWS/지원 다중노드→동일P2 여정/복구→P3/RC·최종전수가 필수 잔여다. ALL/reset 반복·Unknown 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 기존64 단회 활성·자기 공유 할당 원문 경로

[계약·구현·실패 시험·다음 실제 작업](../../design/client-storage-active-window.md) · [검증](../../evidence/client-storage-active-window-2026-10-26.json).

같은64 수집기와 기존 저수준 ABI로 고정 Root2/16KiB 공유 할당·복제·해제/FD 종료를 단회 관측하는 운영자 경로를 구현했다. 새 hook/mode/source/회계/SQL은0이다. 자기 의무 정리는 권한 상실 뒤에도 수행하고 모호한 Free/close는 재시도하지 않는다. 내구 원문 보존 전 decode0·항상 synthetic/unqualified/물리·S1/회계 권위false다.

고정4349 SHA·6전체파일223수집/실행/통과(신규34)·669phase·원래exit0·정적검사·감사29참조다. 초기192/4 TEST 실패와 중간223통과는 별도 보존·가산0이다. 동시8/cold2 포함·양성 host/ioctl/BPF는 TEST이며 새PG/35DB 접근·실제 효과·전수0·미배포다. SQL64/lock/원본11/동결45/Unknown/Credit/slot 유지다.

**다음 개발·시험:** 활성 범위와 현재 대상/UID/boot/권한을 대조→같은64 자기 할당 단회→개발 host private/tmp 원문 보존→기존 decoder로 원래 Root/storage/공유·Free/close·미관측/실패 경계를 판정한다. 비활성 승인을 활성으로 확대하거나 이를 실제 사용자/S1/물리 정산으로 올리지 않는다. 적격 전체 allocation/backing/위임·FD/VMA/지연/firmware/end/fence·실제 user/source/S1/ACK·재전송/재시작/current·중앙 비영GPU/LWS/지원 다중노드→동일P2 여정/복구→P3/RC·최종전수가 필수 잔여이며 첫 배포판 미완료다. ALL/reset 반복·Unknown 우회0이다.

## v0.829 후속 이력 — 같은 Root의 원래 파일·close 관측 결속

[구현·대조·다음 조건](../../design/original-root-lineage.md) · [검증](../../evidence/root-file-close-links-2026-10-25.json).

같은 Raw의 원래 PrivateFile/close 객체를 Root source/OS-info와41 사용자 계보에 결속했다. 숫자/동등한 복사본·다른 decode·중복 채택을 거절하며 반환 status/당시 private phase/후속 정리를 혼합하지 않는다. 새 hook/mode/wire/source/센서/권위·회계/SQL·정리 gate0이다. 고정4346 SHA·12전체파일221수집/실행/통과(신규25)·663phase·원래exit0/0/0·정적검사·새/tmpPG2/잔여0·감사104참조다.

첫 관련221의219통과/2실패는 직전 두 모듈에서도 같은 decode2회 TEST 기대 실패였다. TEST를 원래 첫 뷰/효과 없는 재사용 검사로 보강한 뒤 최종 전체를 재실행했다. 초기/예비/중간/대조는 가산0이다. 실제 metadata8명령/8 exit0·세 node Ready·같은 신원이지만 loaded module/exec/source/GPU 수용은 아니다. 초기 YAML import 실패는 API 전0이며 공식 JSON reader 재사용·lock 변경0이다. 실제909/SQL64/원본11/동결45/35DB·Unknown/Credit/slot 유지·실제 효과/전수0이다.

**다음 개발·시험:** 실제 같은 원래 primary/daemon/Node/user/source/S1·Raw/archive/headACK·유실/재전송/재시작/current와 적격 exact580 allocation/backing/공유·위임/지연/firmware·독립 end/fence를 수용한다. 이번 파일 close 결속을 전체 FD/VMA/반환 권위로 올리지 않는다. 중앙 비영GPU/LWS 정산·지원 다중노드→동일P2 공식 설치/사용자 여정·복구→고정P3/RC·최종전수는 필수 잔여이며 첫 배포판 미완료다. 완료 설치/actual64/CAS·ALL/reset 반복·Unknown 우회0이다.

## v0.829 후속 이력 — 원래 관측 TLS의 listener 전 상호 검증

[구현·다음 조건](../../design/observation-primary-frame.md) · [검증](../../evidence/observation-tls-preflight-2026-10-25.json).

형식/키/pin은 맞지만 CA·hostname·만료·인증서 용도가 잘못된5입력이 listener 생성까지 진행하던 결함을 재현·수정했다. 기존 양쪽 context로 네트워크 없는 실제 MemoryBIO handshake·정확한 DER·current를 검사하며 새 provider/자격/source/권위·회계·정리 조건은 없다. 코드 고정4344 SHA·14전체파일377수집/실행/통과(신규15)·1131phase·정적검사·새/tmpPG2/잔여0·감사49참조다. 재현5실패·예비5/15통과는 최종 가산0이다. 실제 cluster/host/GPU/source/DB/설치/전환·전수0·909/SQL64/lock/원본11/동결45/35DB 유지다.

**다음 개발·시험:** 같은 실제 원래 primary/daemon/첫 Node/user/source/S1의 Raw/archive/headACK·유실/재전송/재시작/current와 적격 exact580의 완전 allocation/backing/공유·지연/firmware·독립 end/fence를 수용한다. 로컬 TLS 검사를 실제 root frame/GPU 수용으로 올리지 않는다. 중앙 비영GPU/LWS 정산·지원 다중노드→동일P2 공식 여정/복구→고정P3/RC·최종전수는 필수다. 완료909 설치/actual64/CAS·ALL/reset 반복·Unknown 우회 없이 첫 배포판 미완료를 유지한다.

## v0.829 후속 이력 — 최신909 실제 Spark 비활성 설치·독립 재개방

[실제 설치·보존·다음 조건](../../design/observation-control-arm-inactive-install.md) · [검증](../../evidence/observation-control-arm-inactive-install-2026-10-25.json).

현재 완료parent/기존 공식 view 검증으로909 ARM V6를 새 Spark prefix에 단회 설치했다. CLI27·전체909/artifact45·import51/관측3모듈·14거절 선언/FD를 설치 뒤와 자기UID 정리 뒤 별도 프로세스에서 검증했다. 기존38manifest/parent/core5·새prefix/원본을 보존하고 자기 Pod/정책2개만 UID 조건 정리했다. 실제 명령371/371 exit0·driver12 exit0·같은4341 SHA·6전체파일311수집/실행/통과·감사477참조다. TMPDIR 오류는 pytest 생성 전 수집/실행0으로 별도 보존·가산0·새PG0/잔여0이다. 제품/scripts/TEST/SQL/lock 수정0·센서/GPU/source/DB/서비스/중앙 전환·전수0·원본11/동결45/35DB 유지다.

**다음 개발·시험:** 완료909 설치/공급을 반복하지 않고 실제 같은 primary/daemon/첫 Node/user/source/S1 해시/종료 Raw/archive/headACK·유실/재전송/재시작/current를 수용한다. 선언을 실제 source/physical 권위로 올리지 않는다. 적격 exact580 allocation/backing/firmware/독립 end/fence·중앙 실제 비영GPU/LWS·지원 다중노드→동일P2 여정/복구→고정P3/RC·최종전수는 필수다. 완료 actual64/동일907 반입/CAS·ALL/reset 반복·oldGap/Unknown 우회0이며 첫 배포판 미완료다.

## v0.829 후속 이력 — 관측 제어 최신909 offline 설치 입력

[공급·실패 이력·다음 조건](../../design/observation-control-offline-inputs.md) · [검증](../../evidence/observation-control-offline-inputs-2026-10-25.json).

기존907 이후 agent18개 변경을 포함한909 wheel7·AMD/ARM V6 캡슐/전체 staging·로컬 불변 보관본을 생성했다. native6 ELF bytes와 dependency31/도구161/upstream1409를 보존했다. 새 wheel-only CLI27/import51/복구help3·관측 모듈3/14거절 계약·실제 캡슐 복사본 실패/경쟁/재시작16사례(child18)를 검증했다. 같은4339 SHA·6전체파일311수집/실행/통과·감사427참조·새PG0/잔여0이며 pin 중복 helper1실패는 보존·pytest 가산0이다. 제품/scripts/TEST/SQL/lock 수정·실제 cluster/ARM/host 설치/GPU/DB/전수0·미배포·원본11/동결45/35DB 유지다.

**다음 개발·시험:** 공식 current completed-parent/desired view·Secret/UID/boot·영향 대조→909 Spark 새 prefix 설치/재개방→같은 실제 primary/Node/user/source/S1 해시/종료 Raw/archive/headACK·유실/재전송/재시작/current를 수용한다. 적격 exact580 allocation/backing/firmware/독립 end/fence·중앙 실제 비영GPU/LWS·지원 다중노드→동일P2 여정/복구→고정P3/RC·최종전수는 필수다. 완료 actual64/동일907 설치/CAS·ALL/reset 반복·oldGap/Unknown 우회0이며 첫 배포판 미완료다.

## v0.829 후속 이력 — 원래 첫 Node의 관측 해시 조회

[구현·실패 이력·다음 조건](../../design/observation-original-binding.md) · [검증](../../evidence/observation-original-binding-2026-10-25.json).

caller가 해시를 추측하지 않고 원래 단일 Node의 mTLS/current 위임으로 두 해시를 읽어 기존 관측 명령을 호출하도록 연결했다. selector/FD 채택·새 listener/자격 발급/source/센서/회계/SQL·정리 gate는0이며 조회가 Node dispatch/S1/outbox를 바꾸지 않는다. 같은4337 SHA·13전체파일362수집/실행/통과(신규43)·정적검사·새/tmpPG2/잔여0·감사56참조다. 중간 응답 기대값1실패는 별도 보존·가산0이며 로컬 Planned Raw/응답 유실/동일 재조회/ACK 양성·root/host/GPU/종료 인가는 TEST다. 실제 metadata/권한8조회/8 exit0·같은 신원/boot·세 node Ready지만 exec/GPU/DB/설치/전수0·미배포·SQL64/lock/원본11/동결45/35DB 유지다.

**다음 개발·시험:** 갱신 공식 설치물/현재 승인 범위의 실제 primary/daemon/Node/user/source/S1 해시→종료 Raw/archive/headACK·유실/재전송/재시작/current와 적격 exact580 allocation/backing/공유·위임/지연/firmware·독립 end/fence를 수용한다. 중앙 실제 비영GPU/LWS·지원 다중노드→동일P2 여정/복구→고정P3/RC·최종전수는 필수이며 완료 actual64/동일공급/반입/CAS·ALL/reset 반복·oldGap/Unknown 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 원래 primary 관측 입력·명령 연결

[구현·실패 이력·다음 조건](../../design/observation-primary-frame.md) · [검증](../../evidence/observation-primary-frame-2026-10-25.json).

공식 private TLS 입력과 기존 tmpfs/custody에 고정 loopback 임시 listener를 결속하고 원래 pipe에서 종료 원문·중앙 전송만 명시 요청한다. 요청 SHA·false 권위 flags·전후 current·응답 유실 뒤 같은 pending을 유지한다. 새 외부 endpoint 선택/자격 발급/source/센서/회계/SQL·정리 gate는0이다. 같은4334 SHA·12전체파일319수집/실행/통과(신규34)·정적검사·새/tmpPG2/잔여0·감사52참조이며 예비/중간 정적1실패는 별도·가산0이다. 로컬 TLS/Node/S1/API/ACK 양성·root/host/GPU 인가는 TEST·완전 root frame/실제 cluster/설치/전수0·미배포다. SQL64/lock/원본11/동결45/35DB 유지다.

**다음 개발·시험:** 갱신 공식 설치물/현재 승인 범위로 같은 실제 primary/daemon/Node/user/source/S1 종료 Raw/archive/headACK·유실/재전송/재시작/current를 fresh actual 수용하고 적격 exact580 allocation/backing/공유·위임/지연/firmware·독립 end/fence를 검증한다. 중앙 실제 비영GPU/LWS·지원 다중노드→동일P2 여정/복구→고정P3/RC·최종전수는 필수이며 완료 actual64/공급/반입/CAS·ALL/reset 반복·oldGap/Unknown 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 공식 관측 FD/TLS handoff·시작/정리 경쟁 보정

[구현·실패 이력·다음 조건](../../design/observation-installer-handoff.md) · [검증](../../evidence/observation-installer-handoff-2026-10-25.json).

기존 first-start preflight/custody와 manager gated child에 원래 관측 duplicate/TLS를 연결했다. FD 번호만 이전하고 현재 TLS 경로·동일 정책/source/peer를 유지한다. 실제 start/close 경쟁을 재현·기존 lock으로 보정했으며 새 bind/listen/자격/source/센서/회계/SQL·정리 권한 조건은0이다. 같은4331 SHA·10전체파일304수집/실행/통과(신규13)·정적검사·새/tmpPG1/잔여0·감사58참조다. 초기 TEST2실패·이전303통과·경쟁 재현1실패는 별도 보존·가산0이며 SQL64/lock/원본11/동결45/35DB 유지다. 로컬 child metadata이고 Native/host 진입은 음성·실제 cluster/설치·전수0·미배포다.

**다음 개발·시험:** 실제 primary installer frame의 승인 listener/TLS/명시 위임 입력 공급과 원래 daemon/첫 Node/user/source/S1의 종료 Raw/archive/headACK·유실/재전송/재시작/current를 fresh actual로 수용한다. 적격 exact580 allocation/backing/공유·위임/지연/firmware·독립 end/fence, 기존 중앙 실제 비영GPU/LWS·지원 다중노드→동일P2 공식여정/복구→고정P3/RC·최종전수는 필수다. FD 전달·TEST·native 거절을 물리 권위로 올리지 않고 완료 actual64/공급/반입/CAS·ALL/reset 반복·oldGap/Unknown 우회0이며 첫 배포판 미완료다.

## v0.829 후속 이력 — 원래 daemon 관측 제어 수명

[구현·실패 이력·다음 조건](../../design/observation-daemon-lifetime.md) · [검증](../../evidence/observation-daemon-lifetime-2026-10-25.json).

선택 private 입력의 상속 FD/TLS를 기존 execution→첫 Create Node→관측 수락기에 연결했다. DER/CRI actor를 구분하고 같은 pre-Create 중앙 reader/remote/current를 사용하며 main/실패/finally에서 원래 서비스·daemon보다 accepted 관측을 먼저 drain한다. 새 bind/listen/자격/source/센서/회계/SQL·정리 gate는0이다. 같은4328 SHA·13전체파일350수집/실행/통과(신규26)·정적검사·새/tmpPG2/잔여0·감사82참조다. 초기 call실패6/정리오류1·TMPDIR 오류는 보존·가산0이며 SQL64/lock/원본11/동결45/35DB 유지다. 긍정 host/kernel/GPU/controller scope·main host 포트는 TEST·실제 cluster/source/listener/설치·전수0·미배포다.

**다음 개발·시험:** 같은 실제 primary 설치의 공식 FD handoff와 TLS/명시 위임 입력, 원래 daemon/첫 Node/user/source/S1의 종료 Raw/archive/headACK·유실/재전송/재시작/current를 수용한다. 적격 exact580 allocation/backing/공유·위임/지연/firmware·독립 end/fence, 기존 중앙 실제 비영GPU/LWS·지원 다중노드→동일P2 공식여정/복구→고정P3/RC·최종전수는 필수다. main 함수/TEST/drain을 실제 배치·물리 증거로 올리지 않고 완료 actual64/공급/반입/CAS·ALL/reset 반복·oldGap/Unknown 우회0이며 첫 배포판 미완료다.

## v0.829 후속 이력 — 관측 제어의 제한 수락·drain

[구현·검증·다음 조건](../../design/observation-control-owner.md) · [검증](../../evidence/observation-control-owner-2026-10-25.json).

기존 공용 scheduler/registry로 이미 보유한 TCP listener의 duplicate·제한 worker·stop/drain을 연결했다. 원래 socket/server/Node/TLS/인가 신원을 검사하고 idle은 권한/source를 polling하지 않으며 매 요청 current를 유지한다. 새 bind/listen/자격/센서/회계/SQL·정리 gate는0이다. 같은4324 SHA·8전체파일210수집/실행/통과(신규16)·정적검사 통과·새/tmpPG2/잔여0·감사28참조다. 실제 metadata/권한8읽기/8 exit0·같은 신원/boot·세 node Ready이며 원격 exec/GPU/DB/source/listener/설치·전수0·미배포다. 긍정 service graph는 TEST·SQL64/lock/원본11/동결45/35DB 유지다.

**다음 개발·시험:** 실제 같은 설치의 원래 listener/TLS/current-peer 입력·main daemon lifecycle에 owner를 연결해 같은 service/first Node/user/source/S1의 종료 Raw/archive/headACK·유실/재전송/재시작/current와 적격 exact580 allocation/backing/공유·위임/지연/firmware·독립 end/fence를 수용한다. class/TEST graph/drain을 실제 배치·물리 증거로 승격하지 않는다. 기존 중앙 실제 비영GPU/LWS·지원 다중노드→동일P2 공식여정/복구→고정P3/RC·최종전수는 필수다. 완료 actual64/공급/반입/CAS·ALL/reset 반복·oldGap/Unknown 우회0이며 첫 배포판 미완료다.

## v0.829 후속 이력 — 원래 서비스와 관측 제어 결속

[구현·검증·다음 조건](../../design/service-observation-control.md) · [검증](../../evidence/service-observation-control-2026-10-25.json).

P1-O3/R2의 원래 GPU 서비스에서 첫 Create의 보존 Node만 기존 controller에 결속한다. 같은 원래 graph/current를 인가 전후 검사하고 명시 수집·전송만 허용한다. CID/경로 선택·새 listener/자격/센서/회계/SQL·state/Delete gate는0이다. 같은4319 SHA·6전체파일146수집/실행/통과(신규14)·정적검사 통과·새/tmpPG2/잔여0·감사38참조다. 초기 Go setup20오류/call13통과는 기존 잠긴 cache 지정 뒤 전체 재실행·가산0이다. 긍정 service graph는 TEST·실제 cluster/GPU/source/listener/설치/전환·전수0·미배포이며 SQL64/lock/원본11/동결45/35DB 유지다.

**다음 개발·시험:** 같은 실제 설치의 원래 서비스 accept/scheduler·TLS/current-peer 인가·첫 Node lifetime에 user/source/S1의 종료 Raw/archive/headACK·유실/재전송/재시작/current와 적격 exact580 allocation/backing/공유·위임/지연/firmware·독립 end/fence composite를 수용한다. class/TEST graph를 실제 배치로 승격하지 않는다. 기존 중앙 실제 비영GPU/LWS·지원 다중노드→동일P2 공식여정/복구→고정P3/RC·최종전수는 필수다. 완료 actual64/공급/반입/CAS·ALL/reset 반복·oldGap/Unknown 우회0이며 첫 배포판 미완료다.

## v0.829 후속 이력 — 인증된 관측 중앙 전송

[구현·검증·다음 조건](../../design/observation-controller-delivery.md) · [검증](../../evidence/observation-controller-delivery-2026-10-25.json).

P1-O3/R2의 기존 private controller에 `observation-flush`를 연결했다. 같은 원래 capture·사전 bound outbox/headACK/archive를 사용하고 전송 중 creator/journal 잠금을 놓으며 전후 graph/current·현재 peer 인가를 재검사한다. counts 응답은 전체 최신 prefix·archive 검증·물리 권위가 아니며 새 source/센서/mode/회계/SQL·state/Delete gate는0이다.

같은4316 SHA·6전체파일158수집/실행/통과(신규29)·474phase·원래exit0/0·정적검사 통과다. 초기 TEST 정리5오류·예비archive 기대값1실패/옛129통과는 별도 보존·가산0이다. 로컬 mTLS/S1/API·archive intent/verify/export·keyless/비영 hold 불변·새/tmpPG2/잔여0·감사53참조·보존35DB/SQL64/lock/원본11/동결45 유지다. 실제 cluster/GPU/source/listener/설치/전환·전수0·제품 미배포다.

**다음 개발·시험:** 같은 실제 원래 daemon/controller/user/source/S1 lifetime의 명시 종료 Raw→중앙 archive/headACK·유실/재전송/재시작/current와 적격 exact580 allocation/backing/공유·위임/지연/firmware·독립 end/fence composite를 수용한다. API class/TEST adapter는 실제 배치가 아니다. 기존 중앙 실제 비영GPU/LWS·지원 다중노드→동일P2 공식여정/복구→고정P3/RC·최종전수는 필수다. 완료 actual64/공급/반입/CAS·ALL/reset 반복·oldGap/Unknown 우회0이며 첫 배포판 미완료다.

## v0.829 후속 이력 — 인증된 원래 history 종료 제어

[구현·검증·다음 조건](../../design/exited-history-controller.md) · [검증](../../evidence/exited-history-controller-2026-10-25.json).

P1-O3/R2의 기존 private mTLS/controller에서 원래 mode41 Raw·Planned End/Cleanup·사전 bound outbox copy를 명시적으로 요청할 수 있다. requester가 source/경로/키/FD/provider/timeout을 선택하지 못하며 결과는 해시/metadata와 false 권위 flag뿐이다. creator metadata→journal 잠금 순서·issuer pin·원래 current를 유지한다. 미기록 End/Gap/ScopeLost 미승격·native Delete 비결합이며 새 센서/mode/source/회계/SQL은0이다.

같은4313 SHA·5전체파일+선택2의130수집/실행/통과(신규30)·390phase·원래exit0/0·정적검사 통과다. 초기 TEST 기대값1실패/예비16은 별도다. 로컬 mTLS·S1·API/archive/headACK·keyless/비영 hold 불변이며 GPU 양성은 TEST다. 새/tmpPG2/잔여0·감사41참조·보존35DB/SQL64/lock/원본11/동결45 유지·실제 cluster/GPU/source/DB/listener/설치/전환·전수0·제품 미배포다.

**다음 개발·시험:** 같은 실제 원래 daemon/controller/user/source/S1의 명령→종료 Raw→archive/headACK·재전송/재시작/current 및 적격 exact580 allocation/backing/공유·위임/지연/firmware·독립 end/fence composite를 수용한다. 관측 종료/복사를 반환 권위로 삼지 않는다. 기존 중앙 실제 비영GPU/LWS·지원 다중노드→동일P2 공식여정/복구→고정P3/RC·최종전수는 필수다. 완료 actual64/공급/설치/CAS·ALL/reset·oldGap/Unknown 우회0을 유지하며 첫 배포판 미완료다.

## v0.829 후속 이력 — 원래 pidfd 종료 뒤 mode41 원문 보존

[구현·시험·다음 조건](../../design/exited-client-storage-retention.md) · [검증](../../evidence/exited-client-storage-retention-2026-10-25.json).

P1-O3/R2의 최초 종료 관측을 명시 경로로 보완했다. 같은 원래 pidfd/보유 cgroup·Create cut·source/current를 확인하고 기존 S1/Raw·archive/headACK를 사용한다. live 실패/소멸을 종료로 바꾸거나 새 holder로 Read/Raw를 채택하지 않는다. Create/Start·Unknown/Credit/slot·physical gate는 유지하며 새 mode/source/회계/SQL은0이다.

8전체파일205수집/실행은203통과·2 TEST fork 준비 실패다. 제품 SHA 동일·TEST 함수1개 보정 뒤 최종17수집/실행/통과·51phase·원래exit0·정적검사 통과다. 최신 소스 전체205통과로 합산하지 않는다. 초기/중단/임시 overlay를 분리 보존했고 새/tmpPG2/잔여0·감사83참조·보존35DB/SQL64/lock/원본11/동결45 유지다. 실제 cluster/GPU/source/DB/설치/전환·전체전수0·제품 미배포다.

**다음 개발·시험:** 같은 실제 user/source/S1의 실행 전 관측과 명시 종료 Raw/archive/headACK·유실/재전송/재시작/current를 적격 exact580 allocation/backing/공유·위임/지연/firmware·독립 end/fence에 결합한다. Exited/진단 링크/free-return을 권위로 승격하지 않는다. 기존 중앙 실제 비영GPU/LWS·지원 다중노드→동일P2 공식여정/복구→고정P3/RC·최종전수는 필수다. 새 선택 probe·완료 actual64/공급/설치/CAS·ALL/reset 반복·oldGap/Unknown 우회0을 유지하며 첫 배포판 미완료다.

## v0.829 후속 이력 — 전체 backing alias와 저장소 수명 연결

[구현·시험·다음 조건](../../design/client-storage-backing-links.md) · [검증](../../evidence/client-storage-backing-links-2026-10-25.json).

P1-O3/R2의 전체 alias→원래 Root/저장소 연결을 로컬 구현했다. 사용자 Root만 필터한 목록으로 foreign/pre-cut alias의 미완료 상태를 숨기지 않는다. 동일 Raw 객체·전체 coverage·누락/중복/handle 재사용·Raw COMMIT 뒤 Gap·동시독자/새 interpreter를 검증했다. 새 mode/source/권위/회계·physical gate 변경0이다.

7전체파일183수집/실행/통과(신규33)·549phase·원래exit0·경고3·최종 새/tmpPG1/잔여0·정적검사 통과다. 초기 cold TEST1실패는 경로 전달을 고쳤고 예비 결과는 가산0이다. 실제metadata14/14 exit0·두 node Ready·helper 신원 대조이며 실제 exec/GPU/source/DB/설치/전환·전체전수0이다. SQL64/lock/원본11/동결45/35DB·Unknown/Credit/slot 유지·제품 수정은 아직 미배포다.

**다음 개발·시험:** 같은 실제 user/source/S1/current와 exact580의 allocation/backing/공유·위임/지연/firmware·독립 end/fence composite를 닫아야 한다. 관측 링크/free-return을 적격 backend로 승격하지 않는다. 기존 중앙 실제 비영GPU/LWS·지원 다중노드→동일P2 공식여정/복구→고정P3/RC/최종전수는 필수다. 새 선택 probe/mode·완료 actual64/공급/설치/CAS·ALL/reset 반복·oldGap/Unknown 우회0을 유지하며 첫 배포판은 미완료다.

## v0.829 후속 이력 — release source 자격 전 inventory 검사 / 실제 backend 잔여

[구현·실패 이력·다음 개발/시험](../../design/release-source-inventory-readiness.md) · [검증](../../evidence/release-source-inventory-readiness-2026-10-25.json).

P1-O3/R2의 조기 거절 순서 보완을 완료했다. 기존 concrete inventory 조회와 현재 권한/slot 재검사를 세 release source 자격 열기 전에 수행한다. 비영 관측을 거절하지 않고 성공을 물리/정산 증거로 저장하지 않는다. 기존 예약/claim 이전 전체 preflight 또는 exact580 지원 backend 완성은 아니다. 부분 source 보존·기존 Close/physical 재검사·RM 진단 거절·중앙 회계는 유지한다.

8전체파일309수집/실행/통과(신규34)·927phase·원래exit0·경고2·최종 새/tmpPG1/잔여0·정적검사 통과다. 최초 TEST 기대값1실패와 parent0775의3실패/97setup오류는 별도 보존했다. SQL64/lock/원본11/동결45/35DB·Unknown/Credit/slot 유지·실제 cluster/GPU/source/설치/전환·전체전수0이다. 제품 변경은 아직 직전907 배포본에 반영하지 않았다.

**다음 개발·시험:** 같은 P1-O3/R2의 적격 exact580 allocation/backing/end/fence backend·원래 실제 user/source/S1/Raw/archive/headACK/유실·재전송·재시작/current → 기존 중앙 실제 비영GPU/LWS·지원 다중노드 → 동일P2 공식여정/복구 → 고정P3/RC/최종전수다. 완료 actual64/공급/설치/CAS와 ALL/reset을 반복하거나 oldGap/Unknown을 우회하지 않는다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 최신907 중앙4개 CAS·DB149 보존 수용 / 실제 source·GPU 잔여

[실제 전환·보존·새 current·다음 개발/시험](../../design/storage41-central-runtime-rollout.md) · [검증](../../evidence/storage41-central-runtime-rollout-2026-10-25.json).

공식 prepare-live→dry-run→공용 Secret1+기존 Deployment4 CAS5→Ready/replay로 **실제 중앙4개를907/76e777a8로 전환**했다. 새Pod4/실행7·init7의 정확ID/restart0·새4역할 자기DSN/PID1·API TLS1.3 health2·설치51모듈/전체907SHA/41frame 선언/FD복귀를 수용했다. 실제DB149 객체의 전후 snapshot·테이블/sequence·원장·Credit·Unknown/graph·역할·명령 fingerprint는 동일하고 전환전 대기명령0이다. migrate/bootstrap/GRANT·source/키/GPU/host/RBAC 변경0이다.

새 current parent는 /tmp/gp-storage-rollout.2UZi4Sng/live-plan/plan.private.json, plan fdfa7ba3…681ed44/head810f4fa8…c8ddb4다. 옛64cea37b/3771f9d5는 보존 이력이지 새live current guard가 아니다. 최초apply의 Readyfalse를 완료로 추정하지 않고 같은전환을관측해 공식Ready를기록했으며 replay 추가CAS0이다. 기존Deployment UID·OIDC·비release/reader 자격·옛parent 보존이다.

같은4301 SHA·5전체파일 **324수집/324실행/324통과**·972phase·원래exit0·경고2·초기실패0이다. 실제943명령/943 exit0·감사1042참조·새/tmpPG fixture1/잔여pidfile0·제품/scripts/tests/SQL/lock 변경0·전체전수0·원본11/동결45/보존35DB·역사Raw/Gap/Unknown/Credit/slot 보존이다. 정상전환/역할·CPU 선언을 실제GPU/정산·전체P2/RC로 올리지 않는다.

**다음 P1-O3/R2:** 완료한 최신907 공급/ARM설치/반입/CPU/CAS/DB보존/actual64를 반복하지 않고 새current로 같은 실제 user/source/epoch/holder 실행 전 S1/Raw/archive/headACK/유실·재전송·재시작/current와 적격 exact580 allocation/backing/end/fence를 닫는다. 기존 중앙 실제 비영GPU/LWS·지원 다중노드→같은P2 공식여정/복구→고정P3/RC 최종전수는 필수 잔여이며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 최신907 중앙 node 반입·CPU 수용 / 당시 실제 중앙 CAS·GPU 여정 잔여

[실제 반입·보존·실패 이력·다음 개발/시험](../../design/storage41-central-node-import.md) · [검증](../../evidence/storage41-central-node-import-2026-10-25.json).

같은4299 source/907의 준비된 이미지76e777a8을 기존 승인 TLS·공식 secure-import journal로 workstation1에 반입했다. 다운로드1회/내구ACK·원래server exit0·같은import Pod Succeeded·node ref/content·정확 CPU canary image ID/marker/Succeeded/exit0/restart0을 수용하고 원래UID5개를 정리·부재 확인했다. 기존 중앙4개/DB/OIDC/parent/reader/shared Secret·node신원은 전후 같다. **중앙 실행은 여전히 기존9b591ea4이며 Secret/Deployment CAS0**·GPU/source/DB쓰기/새권한/host설정0이다.

관련8전체파일 **351수집/351실행/351통과**·1053phase·원래exit0·경고2다. 최초 제한환경의subject읽기1실패는 journal생성 전 실패로 보존하고 같은attempt로 허용환경에서 최초생성했다. 반입후 자기파일조회1거절도 별도 기록·재전송0이다. metadata/역할257기록/256 exit0/1 exit1·감사453참조·옛370/485/496·제품/scripts/tests/SQL/lock 변경0·새PG/전체전수0·원본11/동결45/35DB·Unknown/Credit/slot 보존이다.

**다음 P1-O3/R2 중앙 단계:** 완료한 ARM설치/반입/CPU/actual64를 반복하지 않고 같은 공식prepare-live→dry-run→Secret1+Deployment4 CAS→정확 실행ID/Ready/멱등 완료·실제DB 전후 fingerprint/원장·Credit·Unknown·역할 보존을 수용한다. 적격 exact580 physical backend·같은 실제 user/source/S1/Raw/headACK/재시작/current·비영GPU/LWS/지원 다중노드→같은P2/P3·고정RC 최종전수는 그대로 필수다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — 최신907 Spark 비활성 설치·ARM import51 수용 / 당시 실제 GPU·중앙 여정 잔여

[실제 설치·보존·실패 이력·다음 개발/시험](../../design/storage41-arm-inactive-install.md) · [검증](../../evidence/storage41-arm-inactive-install-2026-10-25.json).

기존 V6 전달/새경로 설치 승인과 installer/native/의존성 동일·공개 변경23을 대조해 최신907을 Spark 새 불변prefix에 **단회 비활성 설치**했다. CLI27·설치된 import51/41frame 선언·전체907/46파일 SHA·ARM CPU 점검·FD복귀와 UID 정리 뒤 같은inode14823489를 수용했다. 기존37manifest/152parent항목·중앙5 Deployment/parent/Secret은 보존했다. 자기 임시Pod/정책만 UID조건으로 삭제·부재 확인했으며 daemon·capture/arm/GPU/source/DB·중앙롤아웃0이다.

같은4297 SHA·6전체파일 최종 **311수집/311실행/311통과**·933phase·원래exit0·경고2다. 최초 캐시 환경/소켓 제약의30실패·279통과·setup오류2, 준비 KeyError와 별도 readback1실패를 보존·가산0이다. 임시 시험/읽기 보조 코드만 보정했으며 제품/scripts/tests/SQL/lock 변경0·실제389명령/388 exit0/1 exit1·감사485참조·옛370/742/71·SQL64/lock/원본11/동결45/35DB·Unknown/Credit/slot 보존이다.

**다음 P1-O3/R2:** 최신907 ARM 비활성 설치와 actual64는 완료했으므로 반복하지 않는다. 적격 exact580 physical backend의 완전 allocation/backing/end/fence, 같은 실제 user/source/S1/Raw/archive/headACK/유실·재전송·재시작/current 및 필요한 중앙907 전환의 CAS/데이터·역할 보존을 수용한다. 기존 중앙 실제 비영GPU/LWS·지원 다중노드→같은P2 공식 여정/복구→고정P3/RC 최종전수는 필수 잔여다. 이번 설치 component를 전체P2·물리/정산 권위로 올리지 않으며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — Spark 실제 비활성64 단회 통과 / 당시 P1 물리 backend·사용자 수용 잔여

[Spark 실제 단회 검증·실패 이력·다음 개발/시험](../../design/client-storage-actual64.md) · [검증](../../evidence/client-storage-actual64-2026-10-25.json).

승인된 최신23모듈의 고정 원문으로 사전 읽기1회와 **새 비활성64link1회가 실제 Spark에서 통과**했다. 전후 subject/namespace·node/helper UID/boot/spec/image/권한·기존897 설치물 보존,64 ID/tag·miss0·비활성 guard·자기 전체 FD303개 정리/원래 집합 복귀를 확인했다. 총32명령/32 exit0·원격 exec2이며 arm/표본/GPU/source/DB/설치·노드 변경0이다. synthetic scope이며 물리/정산 권위가 아니다.

관련10전체파일 최종 **375수집/375실행/375통과**·1125phase·원래exit0·경고2다. 최초 기록기 Path.open 모킹 충돌은286 call 통과 뒤 INTERNALERROR/exit1이었다. 임시 기록기만 고쳐 새 전체 실행했으며 초기/이전 결과는 가산0·실제 Spark 반복0이다. 제품/scripts/tests/SQL/lock 변경0·같은4295 SHA·감사71참조·옛77/63·동결45/원본11/35DB·Unknown/Credit/slot 보존이다.

**다음 P1-O3/R2:** 비활성64 항목은 완료했으므로 반복하지 않는다. 최신907 공식 실제 설치와 같은 실제 user/source/S1/Raw/archive/headACK/응답 유실·재전송·재시작/current, 특히 아직 해결되지 않은 적격 exact580 physical backend의 완전 allocation/backing/end/fence를 닫고 기존 중앙 비영GPU/LWS·지원 다중노드→같은P2/P3/고정 RC 최종전수로 간다. 추가 선택 hook 확장·NVML ALL/reset 반복으로 미루지 않는다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — 최신907·23모듈 전달물 보정 / 당시 실제64 범위 확인 대기

[현재 읽기·고정 전달물·로컬 검증·필요한 실제 범위](../../design/client-storage-current-packet-approval.md) · [검증](../../evidence/client-storage-current-packet-2026-10-24.json).

읽기7명령은 exit0이며 현재 subject/namespace3·Spark UID/boot/Ready·helper UID/spec/image/재시작3이 동결 시점과 같다. K8s상 Ready이며 GPU/host/prefix 재검증은 아니다. 옛 transport는 b21d3b12/906/15 agent-only를 강제해 최신 코드에서 실행 불가였다. 이를 보존하고 현재907의 정확한 공개23파일 allowlist로 로컬 전달물만 보정했다. host 차이는 수량/폐쇄 목록뿐이고 동일 finder AST·qualifier는 그대로다. **새 전송·원격 exec·probe/GPU/source/DB 작업0**이다.

새 고정 wire는 preflight208688byte/SHA a9f758fd…391b3d8, qualify208686byte/SHA 5a36f916…cfd3a5이며 전체 SHA·23파일·목적지는 연결 문서에 있다. 검증 구간45초는 앞뒤 hash/import/readback을 포함한 전체 exec wall 상한이 아니다. 실제 기존897 wheel을 새 /tmp에 설치하고 동일 finder+23 overlay의 새 독자4개에서 정상2회/기대 거절2회를 검증·설치897과 FD집합을 보존했다. 이는 source/S1/physical 권위가 아니다.

같은4293 SHA·10전체파일 **375수집/375실행/375통과**·1125phase·원래exit0·경고2다. 최초 CPU 누락 wire의 ImportError 분류 오류는 TEST helper만 보정했고 초기2/이전311·562는 가산0이다. 제품/scripts/TEST/SQL/lock 변경0·새PG/전수/Ruff/mypy0·감사77참조·옛63/동결45/원본11/35DB·Unknown/Credit/slot 보존이다.

**다음 필수 실제 단계:** 위 최신23 두 전달물의 동일 helper root-memory 전달·unarmed64 단회 범위 확인→승인된 원문 그대로 최신 current/UID/boot/exec 권한·source907/code/hash/prefix 검사→사전 읽기 성공 시 새64/miss/map-ID/소유 FD 복귀다. 62 승인이나 옛15 packet을 확대·우회하지 않는다. 독립 로컬 S1/TLS/최신 공급·이번 준비를 완료했지만 실제 단계 승인은 미수신이다. 실제 user/source/S1/headACK/재시작/current·적격 완전 allocation/backing/end/fence·중앙 비영GPU/다중노드→같은P2/P3/고정 RC 최종전수는 필수 잔여이며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 진단41 최신 V6·중앙 archive 공급 / 관련311 통과

[공식 공급·실제 artifact 실패/경쟁/재시작·다음 개발/시험](../../design/release-storage-offline-supply.md) · [검증](../../evidence/release-storage-offline-supply-2026-10-24.json).

같은907 payload의 AMD64/ARM64 native pair·V6 캡슐2개·중앙 image archive를 준비했다. native6 ELF와 native 입력38개는 이전과 동일하며 전체 Python 입력만 최신으로 결속했다. wheel7·정확 image ID는 동일 source bytes를 검증해 재사용했다. AMD 새 offline 환경의 CLI27/import51/복구help3/pip check와 두 캡슐의 manifest1/artifact45·전체907을 수용했다. **개발 호스트 공급 준비이며 실제 host 설치/ARM 실행/GPU/source 권위/RC 수용은 아니다.**

제품/scripts/TEST/SQL/lock 변경0·같은4291 SHA·6전체파일 **311수집/311실행/311통과**·933phase·원래exit0이다. 최초311의309통과/소켓 경로 setup오류2는 짧은 새/tmp fixture에서 전체 재실행해 해결·가산0이다. 별도 실제 캡슐 복사본16사례/새 child18개는 바이트 staging2·예상 거절16이며 pytest 수에 합산하지 않는다. 경쟁·완료/partial 재시작 미채택·pin/내부 변조/잘림 거절·원래46파일 보존을 확인했다. 감사370참조·직전321·SQL64/lock/원본11/동결45/35DB·Unknown/Credit/slot 보존이다.

**다음 P1-O3/R2 실제 단계:** 정확한 pending 공개 전달물/목적지 승인 경계→새 current/UID/boot/권한·영향 읽기→새64 단회 link/miss/map-ID/FD 복귀다. 현재907 공식 실제 공급/설치·같은 실제 user/source/S1/Raw/headACK/재전송/재시작/current·적격 독립 GSP/backing/end/fence·기존 중앙 비영GPU/다중노드→같은P2/P3/고정 RC 최종전수는 필수 잔여다. 거절된 원격 전달을 설치로 우회하거나 옛897/동결 packet을 최신 수용으로 올리지 않는다. 이번 실제 cluster/BPF/GPU/DB·새PG/전체 전수·완료62/notrace4/reset 반복0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 진단41 공식 설치 선언·offline907·로컬 이미지 / 관련562 통과

[구현·실제 설치/이미지·실패 이력·다음 개발/시험](../../design/release-storage-diagnostic-install.md) · [검증](../../evidence/release-storage-diagnostic-install-2026-10-24.json).

현재 공식 필수 import를42→51로 확장하고 명시41 mode/profile/v4 window·frame/무권위 선언을 실제 설치 코드에서 검사한다. 과거 schema062의39 import·생성 probe 전체 bytes/출력 계약과 기존 패키지/의존성/전체 payload 검사는 보존했다. 새 source/회계기/권위 경로는 없으며 등록된 개발 profile을 실제 source/GPU 권위로 올리지 않는다.

제품2모듈/scripts1/TEST8 변경·같은4289 SHA·10전체파일 **562수집/562실행/562통과(신규114)**·1686phase·원래exit0·정적4통과다. 새 wheel7/고정 의존31의 실제 offline 환경에서 CLI27/import51/복구help3/pip check·전체907 설치 바이트·cold 독자 정상→변조 거절→복구를 검증했다. 같은907 로컬 후보 image도 network none/nonroot/read-only/cap-drop/host mount0에서 공식 검사를 통과했고 기존 image42개는 보존했다. 실제 클러스터/ARM/GPU/source/DB/노드 설치·RC 승격/전수0이다.

초기 KINDS 검사1실패와 AST 추가 범위2실패·예비114/2는 보존·최종 가산0이다. 제품2모듈 mypy는 통과했으나 scripts의 기존 no-redef2개는 기준점에도 동일 재현됐으며 통과로 보고하지 않는다. 감사321참조·이전63/51/97/42참조·SQL64/lock/원본11/동결45/35DB·Unknown/Credit/slot 보존이다.

**다음 P1-O3/R2 공급 준비:** 최신907 payload로 기존 native pair/V6 manifest·AMD/ARM 캡슐·중앙 archive를 결속하고 공식 offline/설치 실패·재시작을 검증한다. 별도 정확한 승인 범위의 실제64 단회 link/miss/map-ID/FD 복귀와 같은 실제 user/source/S1/Raw/headACK/current/재시작·적격 독립 GSP/backing/end/fence·기존 중앙 비영GPU/다중노드→같은P2/P3/고정 RC 최종전수는 필수 잔여다. 옛897 설치/동결 packet을 최신 전체 release로 올리지 않으며 거절된 원격 재시도·완료62/notrace4/reset 반복0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 같은 사용자41 S1의 TLS relay 종료·복구 / 관련22 통과

[계약·로컬 복구·초기 반례·다음 개발/시험](../../design/client-storage-tls-recovery.md) · [검증](../../evidence/client-storage-tls-recovery-2026-10-24.json).

같은 held-user41 S1의 원래 Root/child mapping/storage graph에서 실제 로컬 TLS relay를 중간 Raw의 중앙 COMMIT 뒤 SIGKILL하고 새 keyless 공식 CLI2개의 경쟁·복구를 수용했다. source 철회401·잘못된 CA pin·archive 원문 유실503/동일 원문 복구를 직접/actor 두 경로8사례로 검증했다. Raw/서명·원래 S1·중앙 receipt·비영 Credit/예약/quota/원장은 보존했다. **native/OCI/GPU/source 입력은 TEST이며 실제 pilot·센서/GPU 재시작·물리/정산 권위는 아니다.**

TEST3파일만 변경·제품/scripts/SQL/lock 변경0이다. 같은4285 SHA·3전체파일 **22수집/22실행/22통과(신규8)**·66phase·두 원래exit0·정적3통과·새/tmpPG 정상 종료/잔여0이다. 초기2의1통과/1실패는 기본 ACK 전달 CLI에 archive read-back 옵션을 빠뜨린 TEST 준비 오류였다. 제품 기본값을 바꾸지 않고 첫 relay부터 기존 `--verify-archives`를 명시해 수정 확인1과 최종22를 분리했다. 초기/예비1·이전497은 합산0이고 과거 ACK를 현재 archive 원문/권위로 올리지 않는다. 동결 감사63/51/97참조·원본11/동결45/35DB·Unknown/Credit/slot 보존·실제 원격/BPF/GPU/source/설치·완료62/notrace4/reset 반복0이다.

**다음 P1-O3/R2 공급 준비:** 현재 공식 driver 중심42 import probe에서 빠진 새 storage/history/사용자 구간의 설치 import·명시41 profile/mode/frame/무권위 검사를 최신 경로에 결속하고 schema062 과거 계약은 보존한다. 새 offline wheel-only/정확 payload 검증→별도 정확한 승인 범위의 실제64 단회 link/miss/FD 복귀·최신 공식 공급·같은 실제 user/source/S1/Raw/headACK/재시작/current·qualified 독립 GSP/backing/end/fence·기존 중앙 비영GPU/다중노드→같은P2/P3/고정 RC 최종전수는 필수 잔여다. 동결 packet은 최신 전체 release 증거가 아니며 첫 배포판은 미완료다.

## v0.829 후속 이력 — 진단41의 같은 actor·사용자 구간 / 관련497 통과

[계약·로컬 검증·실패 이력·다음 개발/시험](../../design/client-storage-user-window.md) · [검증](../../evidence/client-storage-user-window-2026-10-24.json).

명시41 진단 프로파일을 기존 같은 actor·Raw COMMIT 뒤 동일 Root/typed-retain·원래 held-user cut·공식 VMA/mapping ABI 사전 검사에 연결했다. 새 user view는 원래 선택된 Root의 저장소 행/누락만 유지하며 기존 current/CAS·멱등성·불변 Raw/Gap·소유 정리를 재사용한다. 기존32 profile/19 window 매핑·wire bytes·옛 v1 payload 의미는 보존했다. **개발 소스의 진단 연결이며 실제 source/GPU/물리·정산 수용은 아니다.**

수정 뒤 같은4282 SHA·19전체파일 **497수집/497실행/497통과(신규76)**·1491phase·두 원래exit0·정적4통과다. 새/tmpPG 정상 teardown/잔여0이다. 최초31의13통과/18setup오류와 Create 뒤 binding을 시도한 TEST 준비 오류2사례의 두 실행 실패, 예비31/80/61/444/2는 보존·합산0이다. 제품 검사를 풀지 않고 binding 순서를 수정해 전체 관련을 다시 수용했다. 앞 동결 감사63/전달 감사51참조도 보존·재검증했고 실제 원격 재시도0이다. 동결 packet은 최신 wire/profile/actor 전체 release 증거가 아니다.

**다음 P1-O3/R2:** 같은 사용자41 S1의 TLS 중간 Raw COMMIT 뒤 실제 relay 종료·새 keyless CLI 경쟁/철회·archive 복구 연속 시험, 별도 정확한 승인 범위의 단회 실제64/miss/map-ID/자기 FD 복귀→최신 공식 공급·같은 실제 user/source/S1/Raw/headACK/재시작/current·qualified 독립 GSP/backing/end/fence·기존 중앙 비영GPU/다중노드다. 동일P2/P3/고정 RC 최종전수는 필수 잔여다. SQL64/lock/원본11/동결45/35DB·Unknown/Credit/slot 보존·실제 cluster/BPF/GPU/source/설치·완료62/notrace4/reset 반복0·첫 배포판 미완료다.

## v0.829 후속 이력 — 진단41의 기존 S1·중앙 전달 / 관련265 통과

[계약·로컬 검증·다음 개발/시험](../../design/client-storage-s1-delivery.md) · [검증](../../evidence/client-storage-s1-delivery-2026-10-24.json).

기존 공용 진단 계약1모듈에 명시41 frame/361104byte·getter 뒤 free2를 포함한64link를 추가했다. 기존 source/S1/CAS·Raw COMMIT·publisher/outbox·API·archive/headACK를 재사용하고 같은 원문·서명·Root parse·응답 유실·재전송·current 철회·비영 Credit 불변을 로컬로 검증했다. **live capture profile/actor·CLI는 활성화하지 않았으며 실제 source/GPU/물리·정산 수용은 아니다.**

동일4278 SHA·14전체파일 **265수집/265실행/265통과(신규41)**·795phase·JUnit534.703초·원래exit0·경고3·정적4통과다. 새/tmpPG 정상 teardown/잔여0·기존34 mode bytes/검사 결과 동일이다. 제한 환경 최초34의16통과/18setup오류와 예비35/2/5·이전 수는 보존·합산0이다. 원격15-module packet/component bytes·이전 감사63참조는 보존했고 승인 미수신/실제 전달0이다. 그 동결 packet에는 이번 wire가 없으므로 최신 전체 release 증거로 승격하지 않는다.

**다음 P1-O3/R2:** closed41 profile/actor/typed-retain·같은 held-user/current/CAS/Root·실패·재시작 로컬 구현, 별도 승인 범위의 단회 실제64/miss/소유 정리→최신 wire 공식 공급·같은 실제 source/S1/Raw/headACK/복구·qualified GSP/독립 backing/end/fence·중앙 비영GPU/다중노드다. 동일P2/P3/최종전수/RC 유지·SQL64/lock/원본11/동결45/35DB·Unknown/Credit/slot 보존·62/notrace4/reset/원격작업0·첫 배포판 미완료다.

## v0.829 후속 이력 — 비활성64 고정 검증 함수 / 관련375 통과·실제 장착0

[구현·검증·전달 승인 경계·다음 작업](../../design/client-storage-inactive-qualification.md) · [검증](../../evidence/client-storage-inactive-qualification-2026-10-24.json).

새 고정 내부 함수는 실제 같은39/storage 수집기를1회 열고64link metadata/native arm0·miss·FD 복귀를 검사·정리하며 arm/sample/GPU/source/DB를 호출하지 않는다. 같은4271 SHA·10전체파일 **375수집/375실행/375통과(신규34)**·1125phase·JUnit21.614초·원래exit0·정적4통과다. 예비33/34·직전868은 합산0이며 실제 로컬 cold process도 이전 양성 metadata를 scope/권한으로 채택하지 못한다.

같은 Spark/helper/UID/boot/kernel/driver의 읽기 확인16명령은 통과했다. 최초 sandbox subject 조회1실패를 포함한 실제 기록은18명령/17 exit0/1 exit1이다. **새15모듈을 원격 root 메모리에 전달하는 단계는 전체 payload/목적지의 명시 승인 확인 부족으로 자동 검토가 프로세스 생성 전 거절**했다. 우회/재시도·원격 코드 전달/새 장착0이며 기존62 단회 승인을 확대하지 않았다. 상세 문서의173473/173471byte 두 전달물과 SHA/동일 helper·45초·무설치/비활성 경계를 고정했다.

**다음 P1-O3/R2:** 정확한 전달물/목적지 승인→새 current/같은 코드·사전 읽기→새64 단회 비활성 link/miss/자기 정리·FD 복귀다. 같은 실제 source/S1/Raw/archive/headACK/재시작/current·deferred GSP/독립 backing/end/fence·기존 중앙 비영GPU/다중노드·동일P2/P3/최종전수/RC는 필수 잔여다. 보존35DB/SQL64/lock/원본11/동결45/역사 Raw/Unknown·Credit·slot 유지·새PG/설치/62/notrace4/reset 반복0·첫 배포판 미완료다.

## v0.829 후속 이력 — 같은39의 저장소 collector·명시41 해석 / 관련868 통과

[계약·로컬 검증·다음 개발/시험](../../design/rm-client-storage-collector.md) · [검증](../../evidence/rm-client-storage-collector-2026-10-24.json).

같은 원래39의 native에 저장소6 map/free2와 단일 getter의 opt-in binding을 연결하고 명시 로컬41 frame/같은 Root parse를 구현했다. owner/map-ID/current/seal/read-once·부분 실패/역순 정리·fork/thread·새 인스턴스 미채택·누락/세대 interval을 시험했다. 소유 정리는 권한 상실 뒤에도 가능하다. 저장소 관측이며 source/S1/physical/정산 권위는 아니다.

동일4267 SHA·27전체파일 **868수집/868실행/868통과(신규110)**·2604phase·JUnit189.215초·원래exit0·정적4통과다. 초기 TEST 필드명32setup오류/정리 기대1실패·예비/조기 감사는 보존·합산0이다. 이번 새 실제 cluster/BPF/GPU/source/DB/설치·새PG·전수0이며 SQL64/lock/원본11/동결45/35DB·원래 prefix/중앙·Unknown/Credit/slot 보존이다.

**다음 P1-O3/R2:** 같은 current/승인·추가 free2 영향 대조→새 경로 실제 비활성 link/miss/자기 정리→전향적 같은 사용자/source/S1/Raw/archive/headACK/재전송·재시작/current·deferred GSP/독립 backing/end/fence·기존 중앙 비영GPU/다중노드다. 동일P2/P3/최종전수/RC는 필수 잔여이며 완료62/notrace4/reset 반복·Unknown/옛 Gap 우회0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 양성 저장소 세대 CAS·불변 이력 / 관련675 통과

[계약·검증·다음 개발/시험](../../design/rm-client-storage-generations.md) · [검증](../../evidence/rm-client-storage-generations-2026-10-24.json).

양성 birth/free-return·원래 신원/이전 행·현재성/세대 CAS로 정상 주소 재사용을 허용하고 private/public 이력을 불변 보존했다. 진행 중/Gap/경쟁 패배·stale return은 새 세대를 완료하지 못하며 full RM/GSP/physical·회계 권위는 없다. 동일4259 SHA·20전체파일675수집/실행/통과(신규28)·2025phase·원래exit0·정적4통과·예비53/81/보조1 합산0이다. 같은 Spark map13/program6 실제 비장착 verifier/FD19 복귀·16명령exit0이며 실제 장착/source/DB/설치/62/notrace4/reset/전수0이다. 다음 P1-O3/R2는 소유39의6-map collector/명시 frame·같은 Root parse/실패·정리·재시작·현재성→비활성 actual link/miss/정리→적격 source/S1/headACK/current·deferred GSP/독립 backing/end/fence·중앙 비영GPU/다중노드·동일P2/P3/최종전수/RC다. Unknown/옛 Gap 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 원래 getter→client 저장소 수명 producer / 관련647 통과

[계약·검증·다음 개발/시험](../../design/rm-client-storage-carrier.md) · [검증](../../evidence/rm-client-storage-carrier-2026-10-24.json).

기존 getter 동일 callback의 원래 신원을 OS free entry/return에 결속하는 비장착 producer를 구현했다. 기본 getter4 bytes 보존·sticky 신원/중첩/CAS/누락 유지이며 저장소 반환을 full tree/ref/GSP/physical 권위로 올리지 않는다. 동일4256 SHA·19전체파일647수집/실행/통과(신규53)·1941phase·원래exit0·정적4통과·초기34 실패/예비34·83 합산0이다. 같은 Spark의 map12/program6 실제 비장착 verifier/FD18 복귀·16명령exit0이며 실제 장착/사용자/source/DB/설치/62/notrace4/reset/전수0이다. 다음 P1-O3/R2는 정상 storage 세대 재사용 CAS/불변 이력·경쟁→소유39 collector/새 명시 계약·비활성 actual link/miss/정리→적격 source/S1/headACK/current·deferred GSP/독립 backing/end/fence·중앙 비영GPU/다중노드→동일P2/P3/최종전수/RC다. Unknown/옛 Gap 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — perf notrace 실제 원인 확인·생성 전 거절 보정 / 관련558 통과

[실제 실패·보정·다음 개발/시험](../../design/rm-client-retirement-perf-policy.md) · [검증](../../evidence/rm-client-retirement-perf-policy-2026-10-24.json).

새4 등록은 perf EINVAL22/link0으로 중단·자기 FD10 정리·잔존 probe0이다. 현재 config/거절 메시지로 perf notrace 보호를 확인했고 직전 ftrace 판단의 누락을 고정 config SHA·생성 전 거절로 보정했다. 동일4252 SHA·17전체파일558수집/실행/통과(신규26)·1674phase·원래exit0·정적4통과·예비/과거 합산0이다. 실제90/89 exit0/1 read-only helper 실패는 별도 보존하며 등록/physical 수용이 아니다. 다음 P1-O3/R2는 같은4 재시도 대신 기존 OS carrier7/공개 compiled callsite의 같은 client generation·target deferred free/GSP producer와 실패/경쟁/재사용/누락→적격 source/S1/Raw/headACK/current·독립 backing/end/fence·기존 중앙 비영GPU/다중노드→동일P2/P3/최종전수/RC다. 보호 해제/Unknown/옛 Gap 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 ARM C16·비장착4 verifier 수용 / 관련532 통과

[범위·사전조건 보정·다음 개발/시험](../../design/rm-client-retirement-arm-qualification.md) · [검증](../../evidence/rm-client-retirement-arm-qualification-2026-10-24.json).

같은 Spark/helper/current의 공개 ARM C16·양성0/음성3×1, 비장착 map9/program4 실제 verifier·소유 FD13 복귀와 제품 사전조건4함수를 수용했다. ftrace 목록만으로 kprobe 불가능을 판단하던 가정은 새 closed 경로에서 고정 build·정확한 symbol/blacklist 검사로 바꾸고 다른 profile은 보존했다. 실제4link 등록/표본/GPU/source/DB 수용은 아니다. 동일4250 SHA·17전체파일532수집/실행/통과(신규32)·1596phase·원래exit0·정적4통과·예비/과거 합산0이다. 실제 기록82/81 exit0/1 exit1·설치/62/전수0이며 다음은 새4link 단회 비활성 등록/miss/정리→같은 실제42 source/S1/headACK·target GSP/독립 backing/end/fence·중앙 비영GPU/다중노드→동일P2/P3/최종전수/RC다. Unknown 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 같은 native seal의39+3 진단 수집기 / 관련500 통과

[구현·실제 경계·다음 개발/시험](../../design/rm-client-retirement-collector.md) · [검증](../../evidence/rm-client-retirement-collector-2026-10-24.json).

기존39를 유지한 진단42 collector/해석2모듈과 원래34 내부 helper를 연결했다. 소유 map/FD·단회 읽기/부분 실패/fork/thread·같은 Root 객체를 고정하며 실제 S1/source/physical 활성화는 아니다. 동일4246 SHA·16전체파일500수집/실행/통과(신규86)·1500phase·원래exit0·정적4통과다. 최초 수집 오류2/실행0·예비82/129·C 보조 alias 오류는 보존·합산0이며 공개9파일/native LP6414조건은 ARM 수용이 아니다. 새 실제 BPF/GPU/cluster/DB·공급/설치/62/전수0이다. 다음 P1-O3/R2는 parameter ARM/compiled 적격성·새4지점 실제 비활성 verifier/소유 정리→전향42 S1/Raw/headACK/current·target GSP/독립 backing/end/fence·중앙 비영GPU/다중노드→동일P2/P3/최종전수/RC다. Unknown 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 원래 client 신원의 지연 worker 수집 bytecode / 관련540 통과

[구현·검증 경계·다음 개발/시험](../../design/rm-client-retirement-bytecode.md) · [검증](../../evidence/rm-client-retirement-bytecode-2026-10-24.json).

비장착 생성기1모듈은 원래 Root 요청·generation/server/client를 지연 worker의 free 시도까지 결속하고 중첩·범위 밖 키 재사용·입력 변화·두 status를 보존한다. 동일4240 SHA의14전체파일540수집/실행/통과(신규72)·1620phase·원래exit0·정적4통과다. 초기 실패/58/67/535는 보존·합산0이며 최종은 요청 resource 대조5사례 보강 뒤 다시 실행했다. 실제 ABI/verifier/collector·source/S1/42frame 수용·새 cluster/GPU/DB/설치/62/전수0이다. 다음 P1-O3/R2는 소유 map/FD·단회 읽기 collector 실패/재시작·기존39+3 전향적 source/headACK·target GSP·독립 backing/end/fence·비영GPU 중앙 정산/다중노드→동일P2/P3/최종전수/RC다. Unknown/옛 Gap 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 클라이언트별 지연 정리 해석 후보 / 관련154 통과

[구현·증거 수준·다음 개발/시험](../../design/rm-client-retirement-candidate.md) · [검증](../../evidence/rm-client-retirement-candidate-2026-10-24.json).

로컬 후보1모듈은 원래 Root와 client birth/free의 세 요청 flag·두 status·누락/중첩을 구분하며 전체 트리 호출0도 반환 권위로 쓰지 않는다. 같은4236 SHA의6전체파일154수집/실행/통과(신규43)·462phase·원래exit0·정적4통과다. 예비42 합산0·실제 producer/S1·새 cluster/GPU/DB·공급/설치/62/전수0이다. 다음 P1-O3/R2는 원래 server/client 생성 신원→지연 worker의 target free/GSP producer·실패/경쟁/재사용·기존39 VMA/context 보존·실제 source/S1/headACK/복구·적격 독립 backing/end/fence·중앙 비영GPU 정산/다중노드다. 동일P2→P3/최종전수/RC·첫 배포판은 미완료이며 Unknown/옛 Gap을 우회하지 않는다.

## v0.829 후속 이력 — prefix 현재성의 동시 격리 재검사 / 관련238종 최종 통과

[결함·보정·검증 수준·다음 개발/시험](../../design/observation-prefix-current-quarantine.md) · [검증](../../evidence/observation-prefix-current-quarantine-2026-10-24.json).

공유 prefix 현재성 함수가 중앙 조회 중 다른 relay의 내구 격리를 놓치는 경쟁8건을 로컬로 재현하고, 마지막 quarantine/원문/ACK/tail을 하나의 새 읽기 snapshot으로 재확인하도록 제품1모듈을 보정했다. 원격 I/O 중 lock0·로컬 원문/ACK/회계 쓰기0·상위 publisher 재검사는 유지한다. 실제 pilot 실행 허용 사고나 독립 physical/fence 수용으로 주장하지 않는다.

같은 4232파일 SHA의 **10전체파일 고유238종 최종 통과(신규12)**다. 첫238수집/232call/231통과/1실패/6setup오류·exit1 뒤 시험 child umask만077→022로 맞춰 실패·미실행7종을7수집/실행/통과·exit0으로 확인했다. 실제 합계245수집/239call/238통과/1실패/6setup오류이며 단일 all-pass나 과거511 합산이 아니다. red10실패/샌드박스setup10오류도 별도 보존, 전체 프로젝트 전수0이다. 두 GPU 노드의 현재 메타데이터만 조회했고 새 arm/sample/GPU/source/DB/클러스터 변경0이다. 보정은 개발 소스이며 직전3d7913d9/중앙9b591ea4에 공급한 것으로 표시하지 않는다.

**다음 P1-O3/R2:** 보정 currentness의 실제 실행측 결속과 원래 실제 user/source/S1/Raw/archive/headACK/복구·적격 독립 backing/GSP/end/fence·기존 중앙 비영GPU 정산/다중노드 검증이다. 완료 비활성 설치/62 반복·Unknown/옛 Gap 우회0이며 동일 P2→P3/최종전수/RC는 계속 필수로 **첫 배포판 미완료**다.

## v0.829 후속 이력 — outbox CLI 보정본 실제 ARM 비활성 수용 / 관련511 통과

[공급·설치된 CLI 검증·경계·다음 개발/시험](../../design/outbox-cli-offline-inactive-acceptance.md) · [검증](../../evidence/outbox-cli-offline-inactive-acceptance-2026-10-24.json).

공식 wheel7·AMD/ARM V6의 최신897/3d7913d9를 준비하고 Spark 새prefix에 단회 비활성 설치했다. 설치된 ARM outbox CLI의16사례(누락/불완전10거절·정상6성공), 전체897 SHA/CLI27/import15·자기 TEST 파일/FD 정리와 UID 정리 뒤 같은inode14816890/빈stage를 수용했다. 기존36manifest/150parent항목·core5/중앙4Pod/완료parent/Secret 보존이다. agent wheel1개만 변경·다른wheel6/native6 동일이므로 중앙 image 빌드/반입/CAS·62 재장착0이다.

같은4229 SHA에서 겹치지 않는364+147=**12전체파일511수집/511실행/511통과**·1533phase·각원래pytest/driver exit0이다. 이전168 결과를 더하지 않았고 그 중 CLI16은 이번 관련 범위에서 새로 실행했다. 전체전수/신규TEST/제품수정0이다. AMD fresh wheel-only의 두 cold reader에서도 CLI16씩 검증했다. 초기 보조 검사3실패(PID1 namespace 과잉조회·TEST origin 라벨·자기 SQLite 연결 정리)는 원문 보존·제품 guard 변경 없이 수정했다. 실제 기록456명령/13driver exit0이며 source/S1·GPU/물리/정산 수용이나 운영DB149 재조회는 아니다.

**다음 필수 P1-O3/R2:** 같은 실제 사용자/source/epoch/holder 실행창의 S1/Raw COMMIT/archive/headACK·유실/재전송·키 없는 재시작/current와 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence를 연결·검증한다. 이번 비활성 CLI 설치를 운영 relay 전환·원래 source/센서 복구로 확대하지 않는다. 독립 backend 적격성 없이 새 LWS/Unknown을 만들거나 옛 Gap을 소급 증명하지 않는다. 기존 중앙 usage/release·원장·Credit의 비영GPU 정산/다중노드→동일P2 공식 API/CLI/worker 사용자여정→P3 무결성/공동복구/RPO-RTO/동시·in-flight/최종전수/RC가 필수 잔여이며 **첫 배포판 미완료**다. 완료 공급/설치/62/CAS는 반복하지 않는다.

## v0.829 후속 이력 — CLI 재개에서 원래 outbox 생성·보정 차단 / 관련168 통과

[결함·보정·검증 수준·다음 개발/시험](../../design/observation-outbox-cli-existing-recovery.md) · [검증](../../evidence/observation-outbox-cli-existing-recovery-2026-10-24.json).

공식 outbox CLI의 status/flush가 원래 저장소를 생성 가능한 mode로 열어 누락·빈 DB·scope/선택 archive schema 유실을 빈 정상 상태로 보정하는 결함을 실제 CLI red10으로 재현했다. 기존 existing_only 경로를 사용해 저장소/원문/등록/schema를 생성·수리하지 않고 로컬 실패를 중앙 통신 전에 거절하도록 제품1모듈만 보정했다. 상대 CLI 경로와 명시적 writer bootstrap·정상 빈 outbox는 유지했다. 새 권위·wire·schema·회계기·physical gate는 없다.

고정4227파일 SHA의 **9전체파일168수집/168실행/168통과(신규16)**·504phase·중복 없는42×4·원래pytest/driver4 exit0·정적5 통과다. 긴 ID의 OS argv 제한으로 미기동한 분할1/4만 같은 ID를 파일로 선택했고 이미 실행 중인2/3은 재시작하지 않았다. 원래 coordinator exit1/E2BIG·red16중10실패/6통과·예비16통과를 보존하고 최종 수에 가산하지 않았다. 전체전수0·새/tmpPG 정상 teardown/잔여0·실제 cluster/GPU/source/DB149 작업0이다.

**다음 개발·시험:** payload897 중 outbox CLI1모듈만 달라진 새3d7913d9의 공식 실행측/relay 공급·설치 호환성을 영향에 맞게 수용한다. 기존 Spark b310209f/중앙9b591ea4는 보정 전이며 중앙 parser/wire·회계/장착 코드는 같아 CAS/62를 자동 반복하지 않는다. 필수 P1-O3/R2의 같은 실제 사용자/source/epoch/holder S1/Raw/archive/headACK/복구·적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence·기존 중앙 비영GPU 정산/다중노드→동일P2 공식 사용자여정→P3 무결성/공동복구/RPO-RTO/동시·in-flight/최종전수/RC가 남는다. Unknown/옛 Gap 우회0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 같은 S1 조각의 relay 강제종료·새 CLI/TLS 복구 수용(로컬)

[새 프로세스 검증·경계·다음 개발/시험](../../design/mapping-context-relay-process-restart.md) · [검증](../../evidence/mapping-context-relay-process-restart-2026-10-24.json).

새 TEST1파일/6사례로 중앙의 중간 Raw 조각 COMMIT 직후 자기 relay 자식만 SIGKILL하고, signing key/관측 FD 없는 새 공식 CLI 두 개의 경쟁 재전송·lookup-before-retry·archive byte 복원·비영 Credit/원장 불변을 검증했다. source 철회 뒤 새 CLI는401, 잘못된 CA pin은 네트워크 전 거절되며 local ACK/원문과 중앙 prefix가 보존된다. 직접/설치 actor의 kernel/OCI/current/사용자 S1 양성은 TEST이고, TLS bridge는 실제 local socket→TEST proxy→실제 API TestClient/새/tmpPG다. 실제 pilot/source/GPU·물리/정산 수용은 아니다.

동일4224파일 SHA의 중복 없는1+18+18+17+17 분할로 **6전체파일71수집/71실행/71통과(신규6)**·213phase·원래pytest5/driver5 exit0을 확인했다. 앞서 시작한 단일1은 같은 소스로 나머지70과 중복 없이 포함했고 예비/과거85·495를 더하지 않았다. 전체 프로젝트 수집/전수 실행0·정적4 통과·새/tmpPG 정상 teardown/잔여0이다. 제품897/b310209f·기존TEST·wire·SQL64/lock 변경0이므로 공급/설치/중앙CAS/62를 반복하지 않았다.

**다음 필수 P1-O3/R2:** 같은 실제 사용자/source/epoch/holder 실행창의 원래 S1/Raw/archive/headACK/유실·재전송·재시작/current와 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence를 연결·검증한다. relay exec 복구를 원래 센서/holder 복구로 확대하지 않는다. 독립 backend 적격성 없이 새 LWS/Unknown을 만들거나 옛 Gap을 소급 증명하지 않는다. 기존 중앙 비영GPU 정산/다중노드→동일P2 공식 API/CLI/worker 여정→P3 무결성/공동복구/RPO-RTO/동시·in-flight/최종전수/RC가 필수 잔여이며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — history 보정본 offline 공급·Spark 비활성 설치 수용 / 관련495 통과

[공급·실제 설치·경계·다음 개발/시험](../../design/history-retry-offline-inactive-acceptance.md) · [검증](../../evidence/history-retry-offline-inactive-acceptance-2026-10-24.json).

달라진 agent wheel1개와 최신897/b310209f 결속의 공식 AMD/ARM V6를 준비하고 Spark 새prefix에 단회 비활성 설치했다. 다른wheel6/native6은 이전 SHA와 같아 중앙 image 빌드/반입/CAS·62 재장착0이다. 설치897 전체SHA/CLI27/import15·정리 뒤 같은inode11829457·빈stage·기존35manifest/148parent항목·core5/중앙4Pod/완료parent/Secret 보존을 확인했다. 임시 Pod·정책2개만 원래 UID 조건으로 제거하고 새prefix/원본 capsule은 보존했다.

같은4221 SHA에서 겹치지 않는 두 원래 실행348+147=**11전체파일495수집/495실행/495통과**·1485phase·각pytest/driver exit0이다. 단일명령/전체전수·신규TEST·새PG0·이전85 합산/재실행0이다. 새 AMD wheel-only 두 cold reader의 실제 설치 history `retain()` 합성8조합과 Spark 설치 helper의 TEST identity3은 실제 원래 S1/사용자/GPU/정산 증거가 아니다. 최초 로컬 검사기의 fixture bytes 변이 TypeError를 보존하고 공개 입력 deep copy만 보정해 두 새 reader로 검증했다. 기록416명령/12driver exit0·새 arm/sample/GPU/source/DB149조회/Unknown·Credit·slot 변경0이다.

**다음 필수 P1-O3/R2:** 같은 실제 사용자/source/epoch/holder 실행창의 S1/Raw COMMIT/archive/headACK·유실/재전송·키 없는 재시작/current와 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence를 연결·검증한다. 독립 backend 자격 없이 새 LWS/Unknown을 만들거나 과거 Gap을 소급 증명하지 않는다. 기존 중앙 usage/release·원장·Credit의 비영GPU 정산/다중노드→동일P2 공식 API/CLI/worker 사용자여정→P3 무결성/공동복구/RPO-RTO/동시·in-flight/최종전수/RC는 필수 잔여다. 완료 공급/설치/62/중앙 CAS를 반복하지 않으며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 같은 Raw 재호출의 객체 혼합 보정·실행측 미공급

[구현·실패·다음 개발/시험](../../design/retained-history-object-identity.md) · [검증](../../evidence/retained-history-object-identity-2026-10-24.json).

history1모듈에서 같은 Raw의 첫 정상 decode 그래프를 유지하도록 보정했다. current/권한·scope·Raw hash·원래 객체 재검사는 계속 수행하며, partial/fork/restart는 pin을 채택할 수 없다. red2 뒤 같은4219 SHA/5전체파일85수집·실행·통과(신규16)/255phase·4원래분할exit0·새/tmpPG2 정상 정리·정적4 통과다. 초기 setup오류/중단 후보는 보존·합산0·전체전수/이번 실제 cluster/source/GPU/DB149 작업0이다.

**다음 필수 P1-O3/R2:** payload897 중 달라진 history1모듈의 실행측 공식 공급물/설치 호환성을 수용한다. 새 b310209f는 미공급이며 기존209b6e2e/중앙9b591ea4에 보정이 있다고 주장하지 않는다. 중앙 parser/wire·장착 코드 불변과 배포 결속을 대조해 중앙 CAS/완료62/58을 자동 반복하지 않는다. 이어 같은 실제 사용자/source/epoch/holder의 S1/Raw/archive/headACK/유실·재전송·재시작/current·적격 독립 backing/GSP/end/fence·비영GPU 중앙정산/다중노드→동일P2→P3/최종전수/RC를 수용한다. Unknown 우회0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 실제62link 비활성 수용 / 다음은 같은 사용자 실행창

[실제 결과·다음 개발/시험](../../design/context-unarmed62-actual.md) · [검증](../../evidence/context-unarmed62-actual-2026-10-24.json).

추가 setter/resolver4지점 직접 승인 뒤 고정4425byte/SHA b013debe로 실제62link 단회 검증을 수용했다. miss0·추가FD291개 소유 정리/원래집합 복귀·같은 설치897/ABI·Spark/helper/core5/parent/Secret 보존·63명령/driver2개 exit0이다. 같은4217 SHA/관련3전체파일133수집·실행·통과/399phase·신규TEST/제품수정/새PG/전체전수0이다. arm/sample/GPU/source/DB변경0으로 실제 사용자·물리·정산 수용은 아니다. 이전 승인 대기는 해소됐고 완료62/58/비장착/설치/CAS를 반복하지 않는다.

**다음 필수 P1-O3/R2:** 기존 source/epoch/holder의 같은 실제 사용자 실행 신원·현재 권한을 공식 S1/Raw COMMIT/archive/headACK/유실·재전송·키 없는 재시작/current에 연결한다. 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence 출처를 같은 실행에서 검증한 뒤 기존 중앙 usage/release·원장·Credit의 비영GPU 정산/다중노드를 수용한다. 이번 단회 unarmed 응답을 arm/표본/source 활성화 승인으로 확대하지 않는다. 동일P2 공식여정/제한자격/복구→P3 실제무결성/공동복구/RPO-RTO/동시/최종전수/RC는 필수 잔여이며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 자식 계보의 로컬 S1·전달 공백 수용 / 당시 실제4지점 응답 대기

[구현·검증 수준·다음 개발/시험](../../design/mapping-context-child-s1-delivery.md) · [검증](../../evidence/mapping-context-child-s1-delivery-2026-10-24.json).

새 TEST1파일/8사례로 직접·설치 actor의 같은 COMMIT 뒤 자식/손자 계보·holder 상실/잘못된 부모의 Raw/Gap 보존·동일 S1 중간Raw 조각 ACK 유실/키 없는 재개/archive 재조립·비영 Credit/예약/quota/원장 불변을 수용했다. 같은4215 SHA의 겹치지 않는8+63=5전체파일71수집·실행·통과/213phase·새/tmpPG2 정리·정적3 통과다. 제품/SQL/wire 변경·공급/CAS 반복/실제 cluster/GPU/source·DB149조회/전체전수0이다.

**다음 P1-O3/R2:** 추가 setter/resolver4지점·공개4425byte/SHA b013debe/45초 unarmed62 응답은 미수신·시도0이다. 응답→새HEAD/current/같은 정확 설치·코드→단회 검증·원래 소유 정리다. 같은 실제 사용자/source/epoch/holder 실행창/S1/Raw/archive/headACK/유실·재전송·재시작/current·적격독립 backing/end/fence·비영GPU 중앙정산/다중노드→동일P2 공식여정/제한자격/복구→P3 실제무결성/공동복구/RPO-RTO/동시/최종전수/RC를 유지한다. 완료 사전검사/옛58/비장착/설치/CAS 반복·새tenant/source/SQL/timeout Unknown 우회0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 실행창 전 읽기수용·추가4지점 응답 대기

[실제범위·다음개발/시험](../../design/context-unarmed62-preflight.md) · [검증](../../evidence/context-unarmed62-preflight-2026-10-24.json).

실제30읽기명령exit0으로 새parent/current·제품4/OIDC/Secret·Spark 설치897 SHA/inode·공개joint/context ABI/loaded build·자기FD복귀를 확인했다. 중앙9b591ea4/CAS는직전완료·이번DB149재조회/새BPF/GPU/source/DB변경0이다. 다음62link는기존58+새setter/resolver4지점의실제장착이므로27map/14비장착 승인과구분해직접응답요청·미수신/실제시도0이다. 공개4425byte/SHA b013debe/45초unarmed정확범위와shape비용을봉인했다. 같은4212 SHA/compile2·AST/산술·새pytest/전수/PG0이다.

**다음필수 P1-O3/R2:** 해당응답→새HEAD/current/정확설치·코드→단회unarmed62·원래소유정리다. 이성공도실제사용자/source/epoch/holder 실행창/S1/Raw/archive/headACK/유실·재전송·재시작/current·적격독립allocation/backing/공유·위임/deferred/GSP/end/fence·비영GPU중앙정산/다중노드를대신하지않는다. 동일P2공식여정/제한자격/복구→P3실제무결성/공동복구/RPO-RTO/동시/최종전수/RC가남는다. 완료사전검사/옛58/비장착/설치/CAS반복·새tenant/source/SQL/timeoutUnknown우회0·**첫배포판미완료**다.

## v0.829 후속 이력 — CFG 제품CAS·DB149 보존 수용 / 실제 동일실행 증거 남음

[실제 범위·다음 개발/시험](../../design/context-cfg-central-runtime-rollout.md) · [검증](../../evidence/context-cfg-central-runtime-rollout-2026-10-24.json).

공식Secret1+Deployment4 CAS5로 새image9b591ea4/Pod4/실행·init7·7·Ready/restart0·재검증CAS0을 수용했다. 자기역할4개·API TLS2·설치15모듈/보정CFG299·217·DB149/원장/Credit/Unknown/역할/명령 fingerprint 전후동일과DB/OIDC/reader/비release/옛parent 보존이다. 새plan64cea37b/head3771f9d5가 current 기준이다. 같은4210 SHA/5전체파일324수집·실행·통과/972phase·새/tmpPG1종료·전체전수/새제품·TEST수정0이다.

**다음 필수 P1-O3/R2:** 현GPU/driver에서 같은 실제사용자/source/epoch/holder 실행창과 적격독립 allocation/backing/공유·위임/deferred/GSP/end/fence 연결·검증이다. 같은S1/Raw COMMIT/archive/headACK/유실·재전송·재시작/current·비영GPU 중앙정산/다중노드→동일P2 공식 사용자여정·제한자격·복구→P3 실제무결성/공동복구/RPO-RTO/동시/최종전수/RC를 수용한다. 완료보정공급/ARM/반입/CPU/CAS/비장착/064/uncordon/RW3 반복0·새source/tenant/SQL/timeout으로Unknown우회0이다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — CFG 중앙image 반입·CPU 수용 / 제품 CAS 남음

[실제 범위·다음 개발/시험](../../design/context-cfg-central-node-import.md) · [검증](../../evidence/context-cfg-central-node-import-2026-10-24.json).

새중앙image9b591ea4의 실제노드ref/content·CPU marker/image/exit0/restart0·역할4개 schema064/owner/기대5역할ACL·임시UID5개정리·원래중앙4개/DB Pod/OIDC/parent/Secret 보존을 수용했다. 같은4208 SHA/8전체파일351수집·실행·통과/1053phase·전체전수/새PG/제품·TEST수정0이다. 실제source-S1/물리/GPU정산 수용0·중앙4개는3912a4e0/CAS0이다.

**다음 필수 P1-O3/R2:** 새HEAD/current 권한·UID·parent/Secret/역할·영향 대조, 공식Secret+중앙4개 CAS 전환·실제image/Ready/API·worker·DB fingerprint/원장/Credit/Unknown 보존이다. 완료반입/CPU/ARM/비장착/064/uncordon/RW3를 반복하지 않는다. 이어 적격독립 allocation/backing/공유·위임/deferred/GSP/end/fence·같은 실제 사용자/source/S1/Raw/archive/headACK/유실·재전송·재시작/current·비영GPU 중앙정산/다중노드→동일P2→P3 무결성/공동복구/RPO-RTO/최종전수/RC다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — CFG 보정 ARM 비활성 설치 수용·중앙 공급 남음

[실제 설치·경계·다음 작업](../../design/context-cfg-arm-inactive-install.md) · [검증](../../evidence/context-cfg-arm-inactive-install-2026-10-24.json).

Spark 새prefix209b6e2e의 ARM897/CLI27/전체SHA·보정resolver299/217·native CPU를 수용했다. 임시UID2개 정리 후 같은inode/빈stage·기존34manifest/146parent항목·core5/원래중앙4Pod/parent/Secret 보존이다. 같은4206 SHA/7전체파일296수집·실행·통과/888phase·실제422명령exit0·전체전수/새PG/제품·TEST수정0이다. 실제source-S1/물리/GPU정산 수용0이다.

**다음 필수 P1-O3/R2:** 새중앙image9b591ea4의 current권한/UID/parent/Secret/역할·영향 대조, 공식 노드반입/CPU·데이터 보존/CAS/Ready/API·worker 수용이다. 중앙4개는 아직3912a4e0이며 완료ARM 설치/비장착/옛공급을 반복하지 않는다. 이어 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence·같은 실제 사용자/source/S1/Raw/archive/headACK/유실·재전송·재시작/current·비영GPU 중앙정산/다중노드→동일P2→P3 실제 무결성/공동복구/RPO-RTO/최종전수/RC다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — CFG 보정 공급물 준비·실제 공급 수용 남음

[산출물·검증 경계·다음 작업](../../design/context-cfg-offline-supply.md) · [검증](../../evidence/context-cfg-offline-supply-2026-10-24.json).

제품1모듈이 달라진 최신897/209b6e2e의 공식wheel7·AMD/ARM V6·로컬중앙image9b591ea4를 준비했다. nativeELF6은 동일·최신manifest/전체897 결속·AMD새설치/중앙image 보정CFG2개 수용·기존image41개 보존이다. 같은4204 SHA/8전체파일348수집·실행·통과/1044phase·전체전수/새PG/새제품·TEST수정0이다. ARM실행·실제새host설치/클러스터반입/제품전환/source-S1/GPU정산0이다.

**다음 필수 P1-O3/R2:** 새HEAD/current 권한·UID·boot/parent/Secret·기존 설치·영향 대조 후 정확 ARM 캡슐의 새prefix209b6e2e 비활성 설치·보정CFG/전체897/CLI/native·자기UID 정리를 수용한다. 새 중앙image는 공식 반입/CPU/역할·데이터 보존/CAS가 남는다. 기존0fabe6c6/중앙3912a4e0는 보정 전이며 완료 옛 공급을 반복하지 않는다. 이후 같은 실제 사용자/source/S1/Raw/archive/headACK/유실·재전송·재시작/current와 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence·비영GPU 중앙정산/다중노드→동일P2→P3 무결성/공동복구/RPO-RTO/최종전수/RC다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — resolver CFG 보정·실제27map/14program 수락

[원인·구현·증거 경계](../../design/context-unattached-verifier.md) · [검증](../../evidence/context-verifier-cfg-correction-2026-10-24.json).

제품1모듈의 중복 exit 점프 한 줄을 제거했다. 과거 두 resolver의 정확 SHA/도달 불가289·207을 재현하고 다른12개/27map·6/10 plan·loader/current/정리를 보존했다. 같은4203 SHA의7전체파일323수집·실행·통과(신규36)/969phase·정적4명령이다. 새91042byte/SHA8b9b82e7 보정 packet을 같은 승인 효과 범위/새current로 단회 실행해 실제 Spark의27map/14비장착 load 전부 수락·자기FD4→4·current/core5/parent/Secret 보존을 확인했다. 과거errno22는 보존하며 추가 로그/권한/driver/장착/GPU/설치/DB 변경0이다.

**다음 필수 P1-O3/R2:** 이 변경1모듈이 포함된 정확 offline/ARM·중앙 산출물 준비·검증→현재 영향/권한/UID/boot/parent 대조→공식 공급 수용이다. 기존 설치0fabe6c6/중앙3912a4e0에는 아직 보정이 없으므로 옛 설치 완료를 최신 소스 수용으로 부르지 않는다. 이후 같은 실제 실행/source/S1/Raw/archive/headACK/유실·재전송·재시작/current와 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence·비영GPU 중앙정산/다중노드→동일P2→P3 실제 무결성/공동복구/RPO-RTO/최종전수/RC를 완결한다. 장착/arm은 비장착 성공과 별개 범위이며 물리 권위를 추정하지 않는다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — 실제 비장착 검증의 resolver RETURN 실패 보정

[실제 결과·구현 경계](../../design/context-unattached-verifier.md) · [검증](../../evidence/context-verifier-actual-2026-10-24.json).

직접 승인 뒤 새7950576b/4201 guard와 동일 고정 packet을 단회 실행했다. map27개·앞12개 load는 실제 수락, `resolver:return`은 errno22 거절, 마지막 entry는 미시도다. 자기FD 정리/원래4→4·current/parent/Secret/core5 보존이다. 관련6전체파일287수집·실행·통과/861phase·전체전수0이며 실제 전체 qualification은 실패다. 이전 승인 미수신 차단은 해소됐고 새 hook/arm/GPU/설치/DB/source365/Unknown 변경0이다.

**다음 필수 P1-O3/R2:** verifier 원문/주소를 외부로 내보내지 않는 제한 메모리 진단을 준비하고, 원인 확정→최소 bytecode 보정→실패/경쟁/재시작 로컬 회귀→정확 새 packet/영향·현재 권한/UID/boot/parent 대조→비장착 실제 검증으로 이어간다. 현재 errno만으로 거절 원인을 확정하지 않으며 같은 실패 packet 자동 재시도·장착·권한/driver/reset 변경으로 대체하지 않는다. 변경 packet은 승인된 고정 바이트와 구분해 범위를 대조한다.

적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence·같은 실제 사용자/source/S1/Raw/archive/headACK/유실·재전송·재시작/current·비영GPU 중앙정산/다중노드→동일P2→P3 무결성/공동복구/RPO-RTO/최종전수/RC는 계속 필수다. **첫 배포판 미완료**이며 아래 승인 대기·공급 기록은 각 시점의 이력이다.

## v0.829 후속 이력 — P1 실제 비장착 BPF 범위 승인 대기

[실행 범위·차단·재개 조건](../../design/context-unattached-verifier.md) · [새 사전 검사 증거](../../evidence/context-verifier-current-preflight-2026-10-24.json).

새4200 SHA의 읽기66명령과 고정 packet compile/SHA 일치를 확인했지만 별도27map/14비장착 program·자기FD41개 정리의 직접 사용자 승인은 미수신이다. 원격 BPF/GPU/설치/DB 변경·새 pytest0이다. 같은 조건이 최근 세 목표 턴에 이어졌으며 현재 승인 안에서 추가 필수 구현 공백은 확인하지 못했다. 완료 공급/CAS·같은 사전 검사 반복이나 자동 계속 메시지의 승인 해석으로 대체하지 않는다.

다음 실제 단계는 명시 승인 후 새 HEAD/current 권한·UID·boot·parent와 같은 고정 packet의 단회 qualification이다. old guard 재생/다른 경로 우회0이다. 성공해도 P1-O3/R2 적격 독립 backing/end/fence·같은 실제 사용자/source/S1/Raw/headACK/비영GPU 정산·다중노드 수용은 별도 필수다. 동일P2/P3·최종 회귀/RC까지 **첫 배포판 미완료**이며 이 상태는 목표 축소·완료 선언이 아니다.

## v0.829 후속 이력 — 최신 중앙4개 CAS·DB149 보존 / 관련324 통과

[최신 실제 전환·보존·다음 개발/시험](../../design/mapping-ancestry-central-runtime-rollout.md) · [검증](../../evidence/mapping-ancestry-central-runtime-rollout-2026-10-24.json).

공식 dry-run5 뒤 Secret1+중앙4개 CAS5를 적용했고 새Pod4개·실행7/init7컨테이너의 정확image3912a4e0/Ready/restart0을 수용했다. API pinned TLS health2·자기역할/ACL/PID1 4개·설치15모듈 SHA/계보·DB149객체/원장/Credit/Unknown 전후fingerprint 동일·비release/reader/옛parent 보존이다. 같은4198 SHA의 **5전체파일324수집/324실행/324통과**·972phase·원래exit0/JUnit83.822초·새/tmpPG1 정리/잔여0이며 전체전수/이전결과합산0이다. 초기Ready대기/CAS0·보존보조잠금/로그충돌은 보존했고 최종직렬검사 통과·추가CAS0이다. 새BPF/source-S1/실제GPU정산 수용0이다.

다음 **P1-O3/R2**는 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence·같은 실제 사용자/source/S1/Raw/archive/headACK/유실·재전송·재시작/current·비영GPU 중앙정산/다중노드다. 완료한 최신 중앙반입/CAS·Spark 설치·064/uncordon/RW3는 반복하지 않는다. 별도27map/14program 비장착 BPF scope 승인 미수신·우회0이다. 동일P2 공식사용자여정/제한자격/복구→P3 무결성/공동복구/RPO-RTO/동시·in-flight/최종전수/RC·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 최신 중앙 이미지 실제 반입·CPU 수용 / 관련351 통과

[최신 실제 반입·경계·다음 개발/시험](../../design/mapping-ancestry-central-node-import.md) · [검증](../../evidence/mapping-ancestry-central-node-import-2026-10-24.json).

새 중앙image3912a4e0를 workstation1에 공식 TLS/journal로 반입했고 ref/content·CPU marker/image/exit0/restart0을 확인했다. 자기 역할4개의 schema064/owner/기대5역할 ACL 읽기 검증·임시UID5개 정리·원래 제품4개/DB Pod/OIDC/parent/Secret 보존이다. 같은4196 SHA의 **8전체파일351수집/351실행/351통과**·1053phase·원래exit0/JUnit35.571초이며 초기 sandbox340통과/11실패·보조 코드/로그 충돌·아직실행중 반입 거절은 보존/합산0이다. 제품/TEST/SQL/새PG/전체전수0·제품롤아웃/새BPF/source-S1/GPU정산 수용0이다.

다음 **P1-O3/R2 공급 단계**는 새 current 권한/UID/parent/Secret/역할·영향 대조와 공식 Secret+제품4개 CAS·실제 image/Ready/API·worker/기존 데이터 보존 검증이다. 완료 반입/CPU/Spark 설치/uncordon/RW3 반복0이다. 적격 독립 allocation/backing/end/fence·같은 실제 사용자/source/S1/Raw/archive/headACK/유실·재전송·재시작/current·비영GPU 중앙정산/다중노드→동일P2/P3 무결성/공동복구/RPO-RTO/동시·in-flight/최종전수/RC는 필수 잔여다. 별도27map/14program 비장착 BPF scope 승인 미수신·우회0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 최신 계보 ARM 비활성 설치 완료

[실제 수용·미완료·다음 개발/시험](../../design/mapping-ancestry-arm-inactive-install.md) · [검증](../../evidence/mapping-ancestry-arm-inactive-install-2026-10-24.json).

Spark 새prefix0fabe6c6의 ARM897/CLI27/전체SHA·정리 후 같은inode·기존33manifest/core5/중앙4Pod 보존을 수용했다. 같은4194 SHA/관련260수집·실행·통과·원래exit0·전체전수0이다. 새 중앙image3912a4e0의 실제 노드 반입/전환과 실제 source-S1/물리/GPU정산 수용은0이다.

**다음 필수 P1-O3/R2:** 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence·같은 실제 사용자/source/S1/Raw/archive/headACK/유실·재전송·재시작/current·비영GPU 중앙정산/다중노드다. 정확 새 중앙산출물 current 권한/UID/parent/Secret/DB역할·영향 대조/공식반입/CPU/CAS/보존도 남는다. 별도27map/14program 비장착 BPF scope 승인 미수신·우회0이다. 완료 설치/uncordon/RW3/Raw 행렬은 반복하지 않는다. 동일P2→P3 무결성/공동복구/RPO-RTO/동시·in-flight/최종전수/RC·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 최신 계보의 공급 준비 완료(개발 호스트)

[완료 산출물·증거 수준·다음 개발/시험](../../design/mapping-ancestry-offline-supply.md) · [검증](../../evidence/mapping-ancestry-offline-supply-2026-10-24.json).

현재897/제품2모듈 차이를 포함한 wheel7·AMD/ARM V6·새 local image를 준비했다. 새 AMD 환경/로컬 image의 CLI27/import42/help3·897파일/15모듈 SHA·합성8조합과 관련312수집·실행·통과/같은4192 SHA를 수용했다. ARM 실행·실제 노드 공급/설치/롤아웃/source-S1/GPU정산 수용은0이다. 초기 cache 실패2를 보존했고 이전209/과거312 합산0이다.

**다음 필수 P1-O3/R2:** 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence 생산자·실제 원래 실행창/current·같은 사용자/source/S1/Raw/archive/headACK/유실·재전송·재시작·비영GPU 중앙정산/다중노드와 정확 새 산출물의 현재 권한/UID/boot/parent/Secret/DB역할·영향 대조/공급 수용이다. 별도27map/14program 비장착 BPF scope는 승인 미수신·우회0이다. 완료된 옛 단독 설치/uncordon/RW3/Raw 행렬은 반복하지 않으며 동일P2→P3 공동복구/무결성/RPO-RTO/동시·in-flight/최종전수/RC·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 사용자 원래 mapping 계보 연결 완료(로컬)

[구현·증거 수준·다음 개발/시험](../../design/mapping-context-user-ancestry.md) · [검증](../../evidence/mapping-context-user-ancestry-2026-10-24.json).

같은 원래 mmap·joint 부모·문맥·ResourceLink 연결과 외부 동등 객체/재연결/cycle 거절을 구현했다. 신규38/관련209수집·실행·통과·같은4190 SHA/원래 두exit0이며 합성/로컬 수준이다. context S1의 빈 joint 표를 실제 자식 수용으로 바꾸지 않는다. 제품2모듈은 기존 설치와 다르고 새 빌드/공급/설치/롤아웃0이다.

**다음 필수 P1-O3/R2:** 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence 생산자·실제 원래 실행창/current·같은 사용자/source/S1/Raw/archive/headACK/유실·재전송·재시작·비영GPU 중앙정산/다중노드다. 별도 context 비장착 BPF scope는 승인 미수신·우회0·승인 후 새 HEAD/current/동일packet 대조가 필요하다. 부분 계보/quiet/free·새 source/프로젝트/SQL/timeout으로 대체하지 않는다. 완료 uncordon/RW3/단독 공급·중앙 전환/로컬 Raw 행렬 반복0이며 동일P2→P3 공동복구/무결성/RPO-RTO/동시·in-flight/최종전수/RC·**첫 배포판 미완료**다.

## v0.829 후속 이력 — Raw cold 복구의 로컬 잔여 경계 완료

[계약·실제/로컬 경계·다음 개발/시험](../../design/context-raw-cold-recovery.md) · [검증](../../evidence/context-raw-cold-recovery-2026-10-24.json).

기존 sequence4 가정을 보완해 원래 Raw 해시/offset의 첫·중간·마지막 ACK 유실을 선택한다. 실제 로컬 HTTP/API/PG/archive·키 없는 공식 새 CLI1/2 경쟁·현재 철회401/archive503·복구 재개와 비영 원장/Credit/예약/quota 보존을 신규10사례로 수용했다. 같은4187 SHA/겹치지 않는6전체파일62수집·실행·통과/186phase·원래 두exit0·새/tmpPG2 정리다. 제품 변경0·실제 source/S1/GPU 수용/전체전수/과거합산0이다.

**다음 필수 P1-O3/R2:** 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence 생산자와 실제 원래 실행창/current·같은 source/S1/Raw/archive/headACK/재전송·재시작·같은 사용자 LWS 비영GPU 중앙 정산/다중노드다. 별도 비장착 BPF scope 승인은 미수신·우회0이며 새 HEAD/current·동일 packet 검증이 필요하다. 완료한 설치/중앙 전환/064/uncordon/RW3·이번 로컬 행렬은 반복하지 않는다. 이어 동일P2→P3 공동복구/무결성/RPO-RTO/동시·in-flight/최종 전체 회귀/RC·**첫 배포판 미완료**다.

## v0.829 후속 이력 — ARM897 비활성 설치·정리 완료 / 관련260 통과

[실제 설치·경계·다음 개발/시험](../../design/context-arm-inactive-install.md) · [검증](../../evidence/context-arm-inactive-install-2026-10-24.json).

기존 승인 범위의 Spark 새prefix37a3a524에 공식 ARM897을 단회 비활성 설치했다. CLI27·전체artifact/payload SHA·설치15모듈/39형식·native버전/config·권위FD 없는 frontend 예상exit2를 수용했다. 임시 UID2개 부재·정리 전후 같은inode/빈stage·기존32manifest/parent항목·core5/원래 중앙4Pod/컨테이너 영수증을 보존했다. 새 BPF/장착/arm/source/키/daemon/GPU/DB 변경0이다.

최종 **6전체파일260수집/260실행/260통과**·780phase·원래exit0/JUnit23.226초·정적1파일 통과다. 초기178중2실패는 명시 old062 AST 계약을 반영하도록 TEST1만 보정했다. 추가readback namespace 오류/exit1·안전진단도 보존하고 정확 namespace로 전체검사를 통과했다. 각4184 SHA 전후동일·cohort 사이 TEST1차이/제품897·native·installer·lock동일·재설치0/전체전수0/과거합산0이다.

다음 **P1-O3/R2**는 적격 독립 allocation/backing/end/fence·실제 원래 실행창과 같은 source/S1/Raw/archive/headACK/유실·재전송·재시작/current·비영GPU 중앙정산/다중노드다. 별도 비장착 BPF scope 승인은 미수신·우회0·수신 후 새 HEAD/current·동일packet이 필요하다. 완료한 ARM897/중앙반입/4CAS/064/uncordon/RW3 반복0이며 동일P2→P3 무결성/공동복구/RPO-RTO/최종전수/RC가 남아 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 중앙4개 CAS 전환·DB149 보존 / 관련324 통과

[실제 전환·경계·다음 개발/시험](../../design/context-central-runtime-rollout.md) · [검증](../../evidence/context-central-runtime-rollout-2026-10-24.json).

공식 내구 전이로 Secret1+제품4개 UID/RV CAS5건을 적용했다. 새 Pod4개·실행7/init7컨테이너의 정확 image/restart0·자기 DB역할4개/PID1·API TLS health2·설치15모듈/39형식을 수용했다. 실제 DB149객체·원장/Credit/Unknown/graph/역할/명령 fingerprint 전후동일·원래 OIDC/reader/비release/옛 parent 보존·재검증 같은 완료head/CAS0이다. 새 BPF/source/S1/GPU/정산 수용은 아니다.

관련 **5전체파일324수집/324실행/324통과**·972phase·원래exit0/JUnit183.279초/source4182동일·새/tmpPG1 정리/잔여0이다. API역할의 전체snapshot 거절·사후 adapter 잠금/상속view 실패를 보존하고 권한/Guard 완화0·전체전수0·이전351/312 합산0이다.

다음 **P1-O3/R2**는 실행측 정확 문맥 공급/current·적격 독립 allocation/backing/end/fence와 같은 실제 source/S1/Raw/archive/headACK/유실·재전송·재시작/비영GPU 중앙정산·다중노드다. 완료한 중앙반입/4CAS/064 migrate/bootstrap/uncordon/RW3는 반복하지 않는다. 별도 비장착 BPF scope 승인은 미수신·우회0이며 이후에도 새 HEAD/current·동일packet이 필요하다. 동일P2→P3 무결성/공동복구/RPO-RTO/동시/in-flight/최종전수/RC는 남고 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 실제 노드 image·CPU 수용 / 관련351 통과

[실제 공급·경계·다음 개발/시험](../../design/context-central-node-import.md) · [검증](../../evidence/context-central-node-import-2026-10-24.json).
기존 schema064·runtime4역할/5역할 ACL을 읽기 검증했고 새 image를 workstation1에 반입했다. 공식 CPU smoke의 marker/새 image ID·exit0/restart0과 임시 UID5개 부재를 수용했다. artifact ACK는 source/S1 ACK나 물리 권위가 아니다. 제품4개는 기존 이미지·Secret/DB/parent 보존·롤아웃0이다.
관련 **6전체파일351수집/351실행/351통과**·1053phase·원래exit0/JUnit327.034초·source4180동일·새/tmpPG 정리/잔여0이다. 초기 adapter 역할1실패·즉시부재 가정2실패·추가빈정리 거절을 보존하며 전체전수0/이전312 합산0이다.
다음 **P1-O3/R2**는 새 current guard의 공식 Secret+제품4개 CAS 전환·Ready/image/API/worker·보존 검증이다. 이미064인 migrate/bootstrap·완료한 uncordon/RW3/반입을 반복하지 않는다. 별도 비장착 BPF 승인은 미수신·우회0이다. 적격 독립 backing/end/fence와 같은 실제 source/S1/Raw/headACK/비영GPU 중앙정산/다중노드→동일P2→P3 복구/무결성/RPO-RTO/최종전수/RC가 남고 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 897파일 offline·중앙 image 준비 / 관련312 통과

[공급 계약·실제 경계·다음 개발과 시험](../../design/context-offline-central-supply.md) · [검증](../../evidence/context-offline-central-supply-2026-10-24.json).

동일 제품897파일을 wheel7·AMD/ARM native 각3개·공식 V6 캡슐과 새 중앙 후보 image에 공급했다. AMD 새 offline 환경과 격리 image에서 각각 CLI27/import42/복구help3을 검증했고 image의 문맥15모듈 SHA·39frame 형식도 확인했다. 실행 클러스터 반입·설치·롤아웃·새 BPF/source/GPU/DB 변경은0이다.

최종 관련 **7전체파일312수집/312실행/312통과**·936phase·원래exit0·정적3파일 통과다. 빌드/시험 source4178은 각각 전후 동일하지만 사이에 TEST3 차이가 있으며 제품897/native/lock은 같다. 최초 환경 실패·204중1/312중3 실패·의도적 압축/대기queue exit143과 부분 파일을 보존했고 정상 압축 최종화는 exit0이다. 이전287/473 등 합산0·전체 프로젝트 전수/DB fixture0이다.

다음은 새 산출물의 현재 권한/UID/boot·parent/Secret·schema/DB역할·4지점 영향 대조와 공식 실제 공급 수용이다. 별도 비장착 BPF scope 승인은 아직 미수신이며 우회0·승인 후에도 새 HEAD/current guard와 동일packet이 필요하다. 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence와 같은 실제 사용자/source/S1/Raw/archive/headACK/재전송·재시작/current·비영 GPU 중앙 정산·다중노드 → 동일P2 → P3 무결성/복구/RPO-RTO/최종전수/RC는 필수 잔여다. SQL001..064/lock/원본11/동결45·보존35DB·역사 Raw/Gap·source365·Unknown/Credit/slot을 유지하며 **첫 배포판 미완료**다.

현재 P1-O3/R2의 공급 준비는 완료다. 같은897 제품 바이트의 새 캡슐/중앙 image를 현재 환경·schema/역할·승인 영향과 대조해 공식 수용할 차례다. 과거894의 빌드/단독 설치나 완료 cordon/복제 복구를 다음 작업으로 반복하지 않는다.

## v0.829 후속 이력 — context verifier287·현재성27 확인·실제 BPF 승인 대기

[구현·실제 경계·다음 개발과 시험](../../design/context-unattached-verifier.md) · [검증](../../evidence/context-unattached-verifier-2026-10-24.json).
기존6/10 plan을 보존한 명시 context27map/14program을 구현했다. 관련6전체파일287수집/실행/통과(신규75)·861phase·원래exit0/JUnit47.240초/경고2/source4176동일·정적2/1 통과·전체프로젝트전수/DB0이다. 모든map/load실패·현재성/변조·동시2/4·cold 재시작 거절을 검증했으며 예비/이전473 합산0이다.
실제 현재권한/UID/boot·parent/Secret/core5 조회27명령exit0 뒤, 공개91074byte 코드의 자기메모리 비장착 BPF 실행은 자동검토가 별도 승인 범위로 판단해 프로세스 생성 전 거절했다. 원격BPF실행/새hook/GPU/설치/운영DB/source 변경0·정확범위 승인 요청·우회0이다. 다음은 승인 후 새HEAD/current/동일packet 단회 검증이며 독립적인 정확offline/중앙39 준비는 계속한다. P1 적격 독립allocation/backing/공유·위임/deferred/GSP/end/fence·같은 실제 source/S1/Raw/headACK/비영GPU정산·다중노드→동일P2→P3 무결성/복구/RPO-RTO/최종전수/RC는 필수 잔여다. Unknown/Credit/source365/보존35DB·SQL001..064/lock/원본11/동결45·역사Raw/Gap 보존·첫 배포판 미완료다. 아래 진행/미공급 표기는 시점 이력이다.

## v0.829 후속 이력 — mapping-context 로컬 통합473 완료·다음 실제 생산자 검증

[계약·실제 경계·다음 개발과 시험](../../design/mapping-context-s1-integration.md) · [검증](../../evidence/mapping-context-s1-integration-2026-10-24.json).
원래 객체 보정 b40eb0bb와 후보63ff9ab3를 통합해 명시39frame/62link를 기존 S1/COMMIT/user/API/archive/headACK에 연결했다. 신규형식194/관련473수집·실행·통과·1419phase·정적34/15·새/tmpPG 정리다. 254+219는 중복 없는18전체파일이지만 두source의 TEST3필드 차이를 명시하고 main454/예비166/146/실패를 합산하지 않는다. 기존35/37/골든/현재성/불변Raw/중앙Credit 유지·새실제/GPU/설치0·첫 배포판 미완료다.
다음 개발·시험은 **P1-O3/R2 공식 context verifier의 명시plan/기존골든/모든 map·load 실패·현재성/소유 정리**, 정확 offline/중앙39 공급과 현재 권한/UID/boot·setter/resolver4지점 영향 대조·같은 실제 원래source/S1/Raw/archive/headACK/유실·재전송·재시작이다. 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence와 같은 실제 LWS/GPU 비영 정산·다중노드는 계속 필수다. P1→동일P2→P3 무결성/공동복구/RPO-RTO/동시·in-flight/최종전수/RC 순서다. 완료 cordon/복제 질의·단독 metadata/기존설치를 반복하거나 물리 권위로 올리지 않는다.

## v0.829 후속 이력 — 원래 객체 보정454 완료·mapping 통합 검증 중

[계약·증거 경계·다음 개발과 시험](../../design/original-resource-decode-identity.md) · [검증](../../evidence/original-resource-decode-identity-2026-10-24.json).
원래 allocation/native 공유와 동등 복사 거절은 신규20/관련454통과·원래terminal0/1362phase/4157SHA동일·정적4/3·새/tmpPG 정리로 완료했다. 별도 공개ELF/함수3조회108exit0과 owned capture/full39 후보146통과는 main454/실제 물리 권위에 합산하지 않는다. 같은 Git 통합 후보는 예비166통과 후 추가87사례85통과/TEST 가정2실패·원래exit1로 끝났다. 두 가정을 고친 최종 coherent 회귀 중이며 미병합·미설치다.
다음 개발·시험은 **P1-O3/R2 mapping-context coherent 통합**(기존35/37 골든/형식·S1/COMMIT/보유 객체/current/Gap·API/archive/headACK/유실·재송/재시작·비영 Credit 보존)→적격 독립 backing/allocation/공유·위임/deferred/GSP/end/fence다. 완료 metadata/단독 설치/cordon 질의는 반복하지 않는다. 실제 정확 공급·같은 source/사용자 GPU 정산/다중노드→동일P2→P3 복구/무결성/RPO-RTO/최종전수/RC가 필수 잔여다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — joint894 공급/unarmed58 완료·다음 독립 P1-O3/R2

[완료 경계·다음 개발과 시험](../../design/joint-vma-verifier-and-offline-install.md) · [검증](../../evidence/joint-vma-verifier-and-offline-install-2026-10-24.json).
joint verifier18map/10program·snapshot/변조/current/소유 정리와586수집/실행/통과(신규68)·정적3/1을 완료했다. 공식AMD/ARM894·Spark 단회 비활성 설치/CLI27/import19/native smoke·실제 verifier10/unarmed58/miss0/FD복귀·임시UID정리/기존31설치 보존도 완료다. 최초preflight/로그충돌은 보존·재설치0·전체/DB0·이전514 합산0이다. 완료 ABI/단독 verifier/설치/장착을 다음 티켓으로 반복하지 않는다.
다음 개발은 **P1-O3/R2 적격 독립 backing/allocation/공유·위임/pool/deferred/GSP/end/fence 생산자**다. 다음 시험은 그 실패/경쟁/재시작과 정확894 중앙37frame공급/current CAS·정상 admission/원래 source FD 창에서 같은실제사용자/source/S1/Raw/archive/headACK/유실·재전송/재시작/current·적격end/fence·비영중앙GPU정산/다중노드다. 이어 동일P2→P3 공동복구/무결성/RPO-RTO/최종전수/RC다. 현재 중앙image미전환·실제source/S1/물리/정산수용0·첫 배포판 미완료며 아래 미공급/병합 대기는 시점 이력이다.

## v0.829 후속 이력 — main 통합514 완료·다음 실제 P1-O3/R2

[완료 범위·다음 개발과 시험](../../design/joint-vma-main-integration.md) · [검증](../../evidence/joint-vma-main-integration-2026-10-24.json).
원래495 감사/커밋과 후보 병합·기존15시험 보존/통합source18파일514수집/실행/통과를 완료했다. 따라서 옛 원래회귀 대기/병합 티켓은 반복하지 않는다. 정적32/15·새/tmpPG1 정리·실제 변경/전수0·894입력 대조는 그 증거 수준만 수용한다. 다음 개발은 P1-O3/R2 적격 독립 backing/allocation/위임/pool/deferred/GSP/end/fence backend다. 다음 시험은 정확894공급/현재 권한·UID·boot/4지점 영향 대조 뒤 같은 실제 사용자/source/S1/Raw/archive/headACK/재전송/재시작/current·비영 중앙 GPU 정산/다중노드→동일P2→P3 복구/RPO-RTO/최종 전수/RC다. 첫 배포판 미완료다. 아래 미병합 표기는 시점 이력이다.

## v0.829 후속 이력 — 순수 해석149 통과·원래 회귀/병합 후 실제 P1

[계약·증거 수준·다음 개발/시험](../../design/joint-vma-pure-decode-scope.md) · [검증](../../evidence/joint-vma-pure-decode-scope-2026-10-24.json).
전후 실제 권한 검사·PID/thread/수명을 유지한 순수 해석 보정과149통과/신규17은 로컬 완료다. main 원래495 감사/보정 커밋→후보 병합/기존15시험 보존·combined 검증이 먼저다. dup/free 공개 ABI 단독 검사 반복0이다. P1-O3/R2 적격 독립 backing/allocation/end/fence·정확 새 공급/현재 영향 대조·같은 실제 source/S1/Raw/archive/headACK/재전송/재시작/current·비영 GPU 정산/다중노드→동일P2→P3 복구/RPO-RTO/전수/RC는 남는다. 부분 관측/Unknown 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 joint ABI 공백 해소·main/독립 backend 잔여

[실제 사전조건/미수용·다음 개발/시험](../../design/original-vma-joint-s1.md) · [검증](../../evidence/original-vma-joint-abi-2026-10-24.json).
기존 승인 Spark helper 자기 메모리에서 committed public_layout(joint=True)를 단회 실행해 dup/free 두 builtin 원형·compiled/loaded module·current를 실제 검증했다.28명령/driver exit0·파일/권한/observer/GPU/DB/source 변경0·pytest/전체0·앞선463 합산0이다. free 원형 직접 검증은 완료했으므로 독립 사전 검사만 반복하지 않는다. 먼저 main 원래495 terminal/감사/보정 커밋→후보 병합/기존15시험 보존·combined 검증이다. P1-O3/R2 적격 backing/allocation/위임/deferred/GSP/end/fence·정확한 새 모드 공급/현재성과4지점 영향 대조·같은 실제 source/S1/Raw/headACK/비영GPU 정산·다중노드→동일P2→P3 복구/전수/RC는 계속 남는다.

## v0.829 후속 이력 — joint S1 로컬 후보·main 회귀와 필수 backend 잔여

[구현·시험/미수용/다음 작업](../../design/original-vma-joint-s1.md) · [검증](../../evidence/original-vma-joint-s1-2026-10-24.json).
별도 같은 Git 후보에서37frame/58link의 원래 mmap/dup/open/close/free를 같은 native seal·S1/Raw COMMIT·user view에 연결했다. 기존35frame/회계·원래 불확실성·Gap/current를 유지했다. 로컬406+최종57은 중복 없는463사례/신규211이며 제품/TEST SHA 동등성과 FIRST script 변경을 구분한다. 로컬 API/archive/ACK·유실/재전송·keyless restart·철회/부분 chunk·동시 중복·비영 hold 보호와 새/tmp PG 정리를 수용했다. 실제 공급/source/GPU/물리 backend·전체 회귀 수용은0이다.

**먼저 main 원래495 terminal/phase/source-after→감사/문서/커밋→후보 병합과 기존15시험을 보존한 combined 검증**이다. main 실행 중에는3파일/HEAD/4132SHA를 바꾸지 않는다. 이어 P1-O3/R2 적격 독립 backing/allocation·공유/위임/pool/deferred/GSP/end/fence를 닫는다. 새 node-global4지점/ABI/current/비용과 기존 승인 대조·정확한 공식 산출물/중앙 parser 공급 후 같은 실제 source/S1/Raw/archive/headACK/current·비영 GPU 정산·다중노드→동일P2→P3 복구/RPO-RTO/최종 전수/RC다. helper/진단/부분 census를 추가해 종료 조건을 대체하지 않으며 Unknown 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 보정 공급 완료·적격 독립 backend 잔여

[실제 양 노드 설치/검사/실패](../../design/nvml-architecture-gate-actual-install.md) · [검증](../../evidence/nvml-architecture-gate-actual-install-2026-10-23.json).
e7ab293 gate를 양 노드 새 비활성 prefix75d7d814에 단회 설치했다. 각 CLI27/artifact45/payload891 SHA·정리 후 inode·기존29/30설치/제품5개를 보존했고 임시UID4개를 정리했다. 실제 TITAN arch6은 원래 helper의 committed FIRST에서 ALL 전 거절/metadata 종료·외부exit0이다. Spark NVML/ALL0·새 source/중앙image 전환0이다. 초기 검사 참조 오류2개·AMD pre-arch/검증기 KeyError/원래 NVML status 미수집과 storage JSON 필드 오류도 이력으로 보존한다. 원래 두 volume은 재검사에서도 healthy/RW3다.875명령exit0/3exit1·하위30exit0/3exit1·최종finish2exit0·이번 pytest/전체/DB0·직전406 재실행/합산0이다.
다음 **P1-O3/R2**는 완료 공급/순수 guard를 반복하지 않고 현재 두 GPU/driver의 적격 독립 반환 backend를 확정·구현하고 실패/경쟁/재시작 시험하는 것이다. RM quiet/부분 목록/Pod 종료/새 source/추가 reset으로 치환하지 않는다. 이후 정상 admission/원래 source FD 창→같은 실행 S1/Raw/archive/headACK/유실·재전송·재시작/current·적격 allocation/end/fence/비영 GPU 중앙 정산·다중노드→동일P2→P3 실제 무결성/공동 복구/RPO-RTO/최종 전체 회귀/RC다. 목표 축소/Unknown 우회0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — NVML 적용 범위 누락 보정·필수 backend 우선

[현재 driver/device 적격성·406 회귀·다음 개발/시험](../../design/nvml-physical-architecture-eligibility.md) · [검증](../../evidence/nvml-physical-architecture-eligibility-2026-10-23.json).
실제 metadata에서 Spark arch10/R580·TITAN arch6/R610을 확인했다(38명령exit0/ALL 재호출0). API 성공만으로 문서 적용 범위 밖 GPU를 완전한 반환 inventory로 채택하던 누락을 FIRST v3/실제 생산자에서 보정했다.9/10 전후 동일성·current/함수 신원·미기입/오류 거절을 추가하고 진단/v2·중앙 회계를 유지했다. 보정 전4실패→안정 후11전체파일406수집/실행/통과(신규46/경고3)·새/tmp PG 정리·정적 통과다. 새 guard 미설치·전체0·과거475 합산0·새 사용자/source/정산 수용0이다.
다음 **P1-O3/R2**는 단독 VMA/공급 반복보다 **현재 driver/device에 적격인 독립 반환 backend**의 확정·구현·검증이다. Spark의 기존 exact R580 ALL3 거절·TITAN의 현 NVML v1 미적격을 권한/추가 reset/부분 목록/RM quiet로 덮지 않는다. 현재 두 GPU/실제 다중노드 목표는 줄이지 않는다. 그 뒤 보정 포함 공식 산출물·정상 admission/원래 source FD 창→같은 실행 S1/Raw/archive/headACK/유실·재전송·재시작/current·적격 end/fence/비영 GPU 중앙 정산·다중노드→동일P2→P3 복구/최종 전체 회귀/RC다. Unknown 우회/모든 역사Unknown=0의 새 종료 조건0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — ARM891 설치/실제 clone 완료·다음 원래 source 연결

[실제 설치/검사/잔여](../../design/owned-vma-clone-actual.md) · [검증](../../evidence/owned-vma-clone-actual-2026-10-23.json).
보정 후보891을 기존 승인 범위의 새 prefix9f9ca35e에 공식 단회 비활성 설치했다. ARM CLI27/artifact45/payload891 SHA·원래29개 prefix 보존·임시UID2정리·제품5개 보존을 확인했다. 실제 자기16KiB CPU VMA clone은 부모 Unmap/root/FD 정리 뒤 자식 생존→release/exit86·FD3→3·외부exit0이다. 현재 source/S1/callback/physical/정산 수용과 구분하며 완료 설치/자기 probe는 반복하지 않는다.
사후 원래 두 volume healthy/RW3·API GET7/Unknown180/quota2/2 유지·403명령exit0·524참조·이번 pytest/전체/DB0이다. 직전475는 코드 SHA 같음만 검증했고 새 통과로 더하지 않는다. 다음 **P1-O3/R2** 정상 admission/원래 source·FD 창·독립 증거/구체 위험 분리→같은 실행 post-arm VMA/clone callback/S1/Raw/archive/headACK/유실·재전송·재시작/current·적격 allocation/end/fence/비영 GPU 중앙 정산·다중노드→동일P2→P3 실제 무결성/공동 복구/RPO-RTO/최종 전체 회귀/RC다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — 세 번째 복제본 복구 완료·P1 실제 연결 잔여

[실제 복구](../../design/longhorn-replica-placement-diagnosis.md) · [검증](../../evidence/longhorn-third-replica-restoration-2026-10-23.json) · [P1 현재 계약/보정 후보·475](../../design/p1-current-admission-and-corrected-candidate.md).
사용자의 cordon 불필요 답변에 따라 단일 필드 UID/RV CAS1회로 workstation2를 uncordon했고 원래 DB/archive가 각각 healthy/ScheduledTrue/RW3·3노드다. 전역 정책/replica3 유지·원래 UID/core4/parent/Secret 보존·사후GET7에서 Unknown180/quota2/2 유지다. cordon 의도 질의/해당 배치 장애는 완료했으며 반복하지 않는다. 원래 dry-run 기본false 생략 거절 이력과 성공138명령·전체 저장소184명령exit0은 검증에 분리했다.
최신 clone 보정을 포함한 offline 후보891·관련9전체파일475수집/실행/통과(신규0)·AMD CLI/import는 완료, 실제 설치/GPU/S1/전체/DB0이다. 다음 **P1-O3/R2**는 현재 정상 admission·원래 source/FD 보유 전향 실행창·독립 증거/구체 위험 분리→같은 실행 VMA/clone/S1/Raw/archive/headACK/재전송/current·적격 물리 증거/비영 GPU 중앙 정산·다중노드다. 새 프로젝트/timeout/SQL 우회나 모든 역사 Unknown=0의 새 종료 조건은 추가하지 않는다. 이어 동일P2→P3 실제 데이터/archive·backup/복구/RPO-RTO·동시/in-flight/최종 전체 회귀/RC다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — archive/DB 복제 배치 원인 확인·지원 영향 판단 필요

[실제 원인·변경 경계·다음 개발/시험](../../design/longhorn-replica-placement-diagnosis.md) · [검증](../../evidence/longhorn-replica-placement-diagnosis-2026-10-23.json).
두 원래 volume의 설정3/RW2/degraded는 세 번째 노드workstation2(control-plane/etcd)의 오래된 cordon·cordon 제외=true·node soft anti-affinity=false 조합과 일치한다. disk 여유/Ready 상태를 확인했지만 재빌드/무결성 수용은 아니다. 실제92명령exit0·core4/parent/Secret 보존·외부 변경/pytest/전체/DB0·직전157 합산0이다. cordon 의도를 질의했고 uncordon·전역 Longhorn 정책·replica3→2 지원 범위는 자동 변경하지 않았다.
다음 저장소 조치는 기존 cordon 의도/정확 지원 범위 확인 후 영향이 확정된 변경·원래 UID/정상 복제/DB/archive·복구 검증이다. **P1-O3/R2** 원래 실행창/source/S1/Raw/headACK·독립 증거/GPU 비영 정산/다중노드→동일P2→P3 최종 회귀/RC는 별도 남는다. 이번 admission/Credit 현재 재조회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 새 boot 수집 전송 보정 완료·P1 실제 실행창 잔여

[구현·실제 검증·다음 개발/시험](../../design/first-input-stdin-transport.md) · [검증](../../evidence/first-input-stdin-transport-2026-10-23.json).
기존 읽기 수집의 긴 exec 인자 nginx414를 짧은 SHA 고정 stdin으로 보정했다. 실제 ARM890 payload890/new boot metadata·core4/parent/helper 보존·37명령exit0, 관련5전체파일157수집/실행/통과(신규22)를 수용했다. 최초129통과/2실패/26setup 오류는 시험 소켓117바이트로 실패했으며 제품 한도107을 유지하고 basetemp만 줄여 같은157개를 통과했다. 전체/DB/외부 변경0·native root 없음·원래 live FD/source/S1/Raw/ACK/GPU 정산 수용은 아니다.
다음 **P1-O3/R2**는 새 boot operator/source와 정상 admission 가능한 원래 FD 보유 실행창→같은 실행 VMA/clone/S1/Raw/archive/headACK/재전송/current·독립 allocation/end/fence/비영 GPU 중앙 정산/다중노드다. 옛 owner 재구성/Unknown 우회·추가 reset은 하지 않는다. 동일P2→P3 storage scheduling/복구/무결성/최종 전수/RC는 남으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 접근/operand 원복 완료·다음 새 boot current/source

[실제 원복·남은 저장소 조건](../../design/spark-recovery-and-operand-restore.md) · [검증](../../evidence/spark-recovery-and-operand-restore-2026-10-23.json).
같은 Spark UID/새 boot1c87abbf·Ready/SSH·GPU identity query·서비스4 active를 확인했다. 세 GPU 라벨의 원래 값 CAS1/새 operand3 Ready·core4/parent/Secret 보존을 수용했다. 추가 reset/reboot·서비스/DB/PVC/source 변경0·이번 pytest/전체/DB0이다. 두 volume은 attached·RW2지만 설정3 대비 degraded·디스크 scheduling 실패이며 무결성/전체 건강 수용은 아니다.
다음 **P1-O3/R2**는 새 boot의 원래 current/source·실제 operator 입력/정확 산출물→유효한 전향적 실행창·같은 실행의 post-arm VMA/clone/S1/Raw/archive/headACK/재전송/current·적격 독립 증거/GPU 비영 중앙 정산/다중노드다. 옛 handle/source/Unknown 우회나 reset 반복은 하지 않는다. 동일P2→P3 storage scheduling/지원 범위·복구/최종 전수/RC는 남으며 첫 배포판 미완료다.

## v0.829 후속 이력 — Spark 복구 우선·clone 매핑 전 보정 완료

[계약·관련427·다음 작업](../../design/vma-clone-effect-free-preflight.md) · [검증](../../evidence/vma-clone-effect-free-preflight-2026-10-23.json).
후속 [접근 재검사](../../evidence/spark-recovery-access-recheck-2026-10-23.json)는 같은 UID/Ready Unknown·SSH `No route to host`/255다. 동일 장애3회 반복·직전 독립 로컬 보정 완료 뒤 현재 필수 실제 경로는 현장 복구 결과/기존 SSH 회복에 차단됐다. 이번 제품 변경/신규 pytest/전체/DB0이며 완료한 공급/로컬 시험 반복이나 새 source/Unknown 우회로 대체하지 않는다.
실제 node metadata1회에서도 Spark Ready Unknown·현장 복구/서비스·라벨 원복 미확인이다. 외부 변경/추가 reset0이며 복구가 우선이다. 독립 로컬에서는 clone=True의 thread/pidfd API 거절을 GPU 매핑 전으로 옮기고 실제 fork 직전 재검사를 유지했다.7전체파일427수집/실행/통과·신규6·전체/DB/실제GPU0·미설치다. 기존 ARM891 후보는 이 보정을 포함하지 않는다.
다음은 **현장 복구·GPU/서비스/RKE2/스토리지/제품 영향 확인·원래3라벨 CAS/operand Ready**, 이후 P1-O3/R2 원래 실행창/독립 증거·위험 분리→같은 source/S1/Raw/archive/headACK→GPU 비영 정산/다중노드→동일P2→P3/최종 전수/RC다. Unknown 우회/옛 receipt 채택0·첫 배포판 미완료다.

## v0.829 후속 이력 — Spark reset 단절·복구 우선

[실제 실패·복구 순서](../../design/spark-gpu-reset-interruption.md) · [검증](../../evidence/spark-gpu-reset-interruption-2026-10-23.json).
승인된 operand3 라벨 CAS/서비스3 stop 뒤 공식 reset1회에서 terminal 없이 스트림이 끝났다. Spark Ready Unknown·SSH timeout이며 reset 성공/실패 반환값·서비스/operand 원복은 미확인이다. 전송 exit0과 driver exit1을 구분하며 추가 reset/자동 reboot0·중앙 core4 UID/spec/Ready/parent/Secret은 사후 조회에서 유지됐다. 라벨3개는 false다. 신규 pytest/전체/DB0·제품 코드 변경0이다.
다음은 **현장 복구→실제 boot/driver/GPU·서비스/RKE2/스토리지/제품 영향 확인→원래 라벨 CAS 원복/3개 Ready**다. 이후 P1-O3/R2의 원래 실행창/적격 독립 증거·위험 분리→같은 source/S1/Raw/archive/headACK/재전송/current→실제 GPU 정산/다중노드→동일P2→P3 복구/전수/RC다. 재부팅/접속 단절을 fence·옛 Unknown 해제로 쓰지 않는다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — 후보891/봉인 준비 완료·다음 실제 원래 실행창

[산출물·151건 회귀·다음 개발/시험](../../design/vma-offline-startup-candidate.md) · [검증](../../evidence/vma-offline-startup-candidate-2026-10-23.json).
ARM891/wheel7/의존31/whole frontend 후보와 AMD CLI27·추가 import6·공식 startup 봉인 회귀151수집/실행/통과를 완료했다. 이전303 합산0·전체0·후보 미설치·실제 ARM/source/S1/GPU 작업0이다. 사전검사 소스는 host 설치가 아니라 현재 startup packet에 봉인한다.
다음 **P1-O3/R2**는 실제 operator 입력·유효한 원래 보유 window/적격 독립 증거·구체 위험 분리 대조→필요한 ARM891 단회 공급·공식 packet→같은 사용자/source/holder·post-arm VMA/clone·native seal/Raw/archive/headACK/재전송/current의 실제 수용이다. 완료 후보 조립/단독 helper/만료 reader를 반복하지 않는다. 실제 GPU 정산/다중노드→동일P2→P3 복구/최종 전수/RC는 남으며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 공식 VMA 진입 보정·다음 실제 연결

[계약·관련303·실패 이력](../../design/first-vma-observation-preflight.md) · [검증](../../evidence/first-vma-observation-preflight-2026-10-23.json).
공식 v2의 Root-Free 단독 허용 결함을 보정하고 기존 VMA 공개 ABI/current를 예약 전에 검사한다. v3 ALL/중앙 회계·Unknown 경계는 유지한다.13전체파일303수집/실행/통과·신규20·전체0·DB0·실제 cluster/GPU/source 작업0·새 코드 미설치다.
다음 **P1-O3/R2**는 정확한 frontend/산출물·실제 operator 입력과 유효한 원래 보유 실행창/적격 독립 증거 또는 구체 위험 분리→post-arm file birth/VMA/clone·같은 사용자/source/epoch/holder·seal/Raw/archive/headACK/유실/재전송/current의 실제 수용이다. 단독 helper/만료 reader를 대체 증거로 쓰지 않는다. 이어 적격 반환/fence·LWS/GPU 비영 정산/다중노드→동일P2→P3 복구·최종 전수/RC이며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 원래 실행창 현재 조회·clone 수명 로컬 구현

[계약·현재/로컬 경계·다음 개발/시험](../../design/owned-vma-clone-lifetime.md) · [검증](../../evidence/owned-vma-clone-lifetime-2026-10-23.json).

완료 parent/Secret/reader SA·core4 UID/spec/Ready와 원래 binding의 현재 API를 읽기 확인했다. reader 만료·LWS 부재·해당 namespace StatefulSet0/Pod0이며52명령exit0·외부 변경0이다. 이는 native/S1 owner 부재·물리 반환/fence의 증거가 아니다. 원래 보유 객체/Close를 확보하지 않고 옛 S1 재구성·arm·TokenRequest/Secret/CAS·Unknown 우회를 하지 않았다. 논리 plan identity0a63e6d2와 file SHA f69f6ecf를 구분한다.

독립적으로 필요한 고정 clone/open 수명 제공자를 구현했다. 기존 자기 Mapping의 단회 fork·원래 pidfd/pipe 신원·Ready 뒤 부모 정리/자식 생존→원래 exit86/단회 wait를 사용한다. 초기/직전 thread·현재성 전후 mapping/부모 close·foreign PID/TID/FD교체·유실 효과/새 wrapper 재시도를 거절하고, 자기 child 강제 정리는 실패로 남긴다. 명시 clone=True·기본 False·자식의 명시 GPU ioctl/데이터 접근·새 source/회계기/SQL/API0이다. 실제 callback/backing/물리/정산 flags는 false다.

최종5개 전체 TEST 파일 **270수집/270실행/270통과**(신규39/기존231)·810phase·JUnit1.726초·원래 pytest/driver exit0·실패/오류/skip0·경고2·정적검사 통과다. IPC 정리를 mapping admission과 분리하고 원래 fork receipt만 wait하도록 보강했다. 실제 로컬 fork/IPC/pidfd와 TEST mapping이며 실제 GPU clone/source-S1 수용이 아니다. 보정 전9파일393통과·후보124/138/145/중간268은 별도 보존/합산0·전체 프로젝트0·DB fixture0·source4106/도구161 동일이다. **새 clone 코드 미설치·이번 실제 GPU/관측 작업0**이다.

다음 **P1-O3/R2**는 유효한 원래 보유 객체/독립 allocation/fence 또는 구체 위험 분리·정확한 새 산출물로 prospective 실행창을 확보한 뒤 **arm 후 새 file birth·mmap/clone/open/close→같은 사용자/source/epoch/holder·native seal/Raw COMMIT/archive/head/ACK/유실/재전송/current**다. 단독 helper/만료 reader 갱신을 source 수용으로 대신하지 않는다. 적격 backing/GSP end/fence·같은 LWS/GPU 비영 정산/다중노드·P2 동일 설치·P3 복구/in-flight/최종 전수/RC가 남으며 **첫 배포판 미완료**다. 보존35DB/SQL/lock/원본·동결/Raw/Gap·Unknown/Credit/slot·source365를 보존했다.

## v0.829 후속 이력 — 자기 CPU VMA 실제 성공·소유 정리 수용

[실제/로컬 경계·다음 개발/시험](../../design/owned-rm-map-direct-actual.md) · [검증](../../evidence/owned-rm-map-direct-actual-2026-10-23.json).

실제 진단 status0/flags03008000·불일치 flags만과 NVIDIA sysmem DIRECT bit15 분기를 대조해 cache-only 기대값을 정확03008000으로 보정했다. 임의 mask·다른값 허용·재시도·회계 변경0이다. 보정71baa2e/source4100·ARM890 공식 offline 설치/CLI27/import16·native smoke·임시UID2정리·같은 inode 재개방·기존28설치/제품5개 UID/spec/image/Ready 보존을 확인했다. 별도 앞선 진단 임시2개도 정리했고 각 prefix/산출물은 보존했다.

설치 제품의 단회 **실제 EINVAL negative→정식 문맥/READ-only mmap→VMA close·원래 token Unmap·자기 root/FD 정리**가 외부exit0으로 성공했고 원래 FD 집합3→3·현재성을 확인했다. 새 hook/BPF/perf·arm/seal/source/S1/Raw COMMIT·실제 callback/clone·GPU 연산/물리 반환/정산 수용은 아니다.

보정 코드 최종4전체파일231수집/231실행/231통과(신규32/기존199)·693phase·원래 pytest/driver exit0·정적검사 통과다. 시험 중4099소스/도구161 동일, 문서 checkpoint 후4100 산출물의 제품/TEST SHA가 최종 시험과 같다. 이후 제품 변경/추가 pytest0·전체 프로젝트0·DB fixture0·이전199/734 합산0이다. 진단/성공 감사 각420참조·각 cluster271명령exit0과 probe 외부exit1/0을 구분한다.

다음 **P1-O3/R2**는 완료 공급/단독 probe 반복이 아니라 **원래 arm 뒤 알려진 작업자의 새 file birth·실제 성공 VMA/close·별도 clone/open/alias→같은 사용자/source/epoch/holder·native seal/Raw COMMIT/archive/head/ACK/재전송/current**다. 이어 독립 backing/GSP end/fence→같은 실제 LWS/GPU 비영 정산/다중노드→P2 동일 설치→P3 공동 복구/in-flight/최종 전수/RC가 남는다. 보존35DB/SQL/lock/원본·동결/Raw/Gap·Unknown/Credit/slot·source365 보존·첫 배포판 미완료다.

## v0.829 후속 이력 — DIRECT 원인 확정·정확 응답값 보정·다음 실제 수용

[계약](../../design/owned-rm-user-mapping.md) · [검증](../../evidence/owned-rm-map-direct-response-2026-10-23.json).

진단 산출물 a6c32b5의 실제 단회 응답 status0/flags03008000·불일치 flags만과 NVIDIA 공개 sysmem DIRECT bit15 분기를 대조했다. 원인은 cache DEFAULT만 기대한 검사이며 gate를 임의 mask로 풀지 않고 정확03008000으로 보정했다. 관련4전체파일231수집/231실행/231통과(신규32)·정적검사 통과·전체0·이전199/734 합산0이다. 실제 진단 설치/원래 UID2정리·기존27prefix/제품5개 보존은 확인했고 **보정 소스는 미설치**다.

다음 P1-O3/R2는 정확한 보정 공급·실제 자기 VMA/정리 수용→원래 post-arm file birth/close·clone/open/alias·같은 사용자/source/epoch/holder·S1/Raw COMMIT/archive/head/ACK/current다. 독립 backing/GSP end/fence·같은 LWS/GPU 비영 정산/다중노드·P2 동일 설치·P3 복구/전수/RC가 남으며 첫 배포판 미완료다.

## v0.829 후속 이력 — ARM890 설치 완료·실제 Map 거절·다음 원인 확정

[계약·실제/로컬 경계·다음 개발/시험](../../design/owned-rm-map-install-readback.md) · [검증](../../evidence/owned-rm-map-install-readback-2026-10-23.json).

9fd8b72의 정확한 ARM890 공식 설치/CLI27/import16·UID 정리·같은 prefix 재개방·기존26설치/제품5개 보존은 완료했다. 자기16KiB 실제 단회 검사는 EINVAL negative 이후 Map response gate에서 거절(exit1)됐고 positive mmap/원래 callback/source/S1/정산은 미수용이다. 현재성·FD3복귀는 확인했다. 불일치 필드/status는 기존 오류에 없어 원인 미확정이며, 공개 필드만 남기는 로컬 진단·관련199수집/199실행/199통과(신규8)·정적검사를 완료했다. 전체0·직전734 합산0·새 진단 미설치다.

**다음 P1-O3/R2:** 진단 변경의 정확한 공급→공개 readback/status 확정·근거 있는 보정/실패·경쟁·정리 시험→원래 post-arm 알려진 작업자의 새 file birth·성공 VMA/close·별도 clone/open/외부 alias→같은 사용자/holder/source/epoch·native seal/Raw COMMIT/archive/head/ACK/재전송/current다. 완료 중앙 mode/CPU CAS·단순 실패 반복·helper의 LWS 권위 승격·과거 Gap/Unknown 우회로 대체하지 않는다. 이후 독립 backing/GSP end/fence→같은 LWS/GPU 비영 정산/다중노드→P2 동일 설치→P3 복구/in-flight/최종 전수/RC가 남으며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — RM mmap/소유 정리 구현 완료·다음 고정 ARM/실제 S1

[계약·실제/로컬 경계·다음 개발/시험](../../design/owned-rm-user-mapping.md) · [검증](../../evidence/owned-rm-user-mapping-2026-10-23.json).

자기 새 FD/root/sysmem16KiB의 고정 EINVAL negative→정식 NVOS33/Unix56/4E 문맥→READ-only mmap→원래 token의32byte/4F Unmap·VMA/FD/root 정리 경로와 운영자 제공자를 구현했다. 기존 client/NO_MAP/정확한 driver profile을 재사용하고 새 source/wire/SQL/회계 권위를 만들지 않았다. 관련18파일734수집/734실행/734통과(신규70/기존664)·source4095 동일·새 /tmp fixture 정리·전체0이다. 실제 공급/driver/mmap/GPU 실행0이며 CPU/ARM888은 이 두 모듈을 포함하지 않는다.

**다음 P1-O3/R2:** 새 모듈을 포함한 정확한 ARM 산출물의 공식 offline 설치→원래 arm 후 알려진 작업자의 새 file birth·mmap 거절/성공·release를 실제 검증→같은 사용자/holder/source/epoch·native seal/Raw COMMIT·archive/head/ACK/재전송/current에 결속한다. 초기 mmap 성공을 clone/open callback 수용으로 올리지 않고 실제 clone/외부 alias도 별도 남긴다. 중앙35frame/mode는 이미 지원하므로 CPU rollout을 자동 반복하지 않는다. helper/합성 source·기존 FD 채택·Unknown/과거 Gap 우회0이다.

이어 독립 allocation/backing·GSP end/fence·승인된 위험 분리→같은 실제 LWS/GPU 비영 중앙 정산/지원 다중노드→P2 동일 설치 사용자 여정→P3 공동 복구/동시·in-flight·최종 전수/runbook/RC다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — 중앙 VMA 이미지 공급 완료·다음 실제 VMA/S1

[계약·현재 parent·검증/미완료 구분](../../design/vma-central-runtime-rollout.md) · [검증](../../evidence/vma-central-runtime-rollout-2026-10-23.json).

P1-O3/R2의 CPU888 후보 반입/ref-content/CPU smoke/임시5 UID 정리·공식 image-only CAS5·core4 Ready/restart0·실제 API VMA parser 등록을 수용했다. 기존 reader UID·분리 DB/TLS·DB149객체/역할5·명령 상태/PVC·비release Secret·OIDC가 전후 같다. 관련15파일537수집/537실행/537통과·source4089 동일·전체0·새 /tmp PG만 사용했다. 실제 VMA/source/S1/Raw COMMIT/GPU 정산 수용은 아니다.

**다음 미완료:** 원래 arm 이후 성공 file birth·적격 RM map-memory ABI/소유 정리 구현과 실패/경쟁/재시작 시험 → 실제 자기 VMA 성공/실패·callback을 같은 seal/Raw COMMIT·원래 source/head/ACK/재전송/current에 연결한다. 단순 mmap 실패·이전 FD 채택·합성 source·Unknown 우회로 대신하지 않는다. 완료된 공급/loader/설치를 반복하지 않는다. 이후 독립 backing/GSP end/fence·위험 분리→같은 LWS/GPU 비영 중앙 정산·지원 다중노드→P2 동일 설치 사용자 여정→P3 공동 복구/동시·in-flight·최종 전수/runbook/RC다. 첫 배포판 미완료다.

후속 현재 parent는 `/tmp/gp-vma-rollout.xq4gjZOX/live-plan/plan.private.json`/0a63e6d2·완료 head026a3f42다. reader token은 재발급/활성화하지 않았다. 세부 실패·보존·원래 receipt는 위 검증을 사용한다.

## v0.829 후속 이력 — 실제54link loader·API 미지원 확인·CPU888 후보

[실제/후보 경계·다음 개발/시험](../../design/vma-loader-and-central-parser-candidate.md) · [검증](../../evidence/vma-loader-and-central-parser-candidate-2026-10-23.json).

설치된 정확한 VMA 생산 수집기의 **실제54link·miss0·추가FD255의 소유 정리/원래 FD 집합 복귀**를 수용했다. 기존 helper/권한/node/boot·888개 설치 SHA 전후 확인·29명령 모두exit0다. 미등록 합성 Scope labels의 **unarmed component** 검증이며 arm/seal/sample·VMA/GPU·원래 source/S1/Raw COMMIT·정산 수용0이다. planned close를 관측 연속성이나 물리 반환으로 바꾸지 않는다.

실제 API product 컨테이너의 기존 recovery-c34b29e parser는 VMA mode/상수가 없다. Pod/이미지/spec/restart 전후 동일·33명령exit0의 설치 parser 조회이며 실제 새 관측 HTTP 전송0이다. 초기 api 이름 가정 wrapper는 exec 전exit1/15read로 보존했다. 같은 payload888/wheel7을 재사용한 CPU 후보 `local-v0829-vma-2398b1e`(local config9443c83b)에서 offline/비특권/RO·의존31/CLI27/import42/핵심14·새 mode 등록을 확인했다. gzip132,145,979byte/SHAa61a235b·기존이미지38 보존·**node import/제품 rollout0**이다. 신규 pytest/전체/DB 시험·새 PG0·이전490 재실행/합산0·DB/Unknown/Credit/slot·source365 반출0이다.

다음 P1-O3/R2는 **현재 공식 dry-run→같은 CPU 후보 WS1 반입/ref-content→공식 CAS rollout/분리 DSN·TLS·제품 보존**, 이어 원래 arm 이후 성공 file birth/적격 RM mapping context의 실제 자기 VMA 성공·실패/callback→같은 native seal/Raw COMMIT·source/head/ACK/재전송/current다. 단순 devctl mmap 실패·이전 FD 채택이나 완료 loader/설치 반복으로 대신하지 않는다. 이후 독립 allocation/backing·GSP end/fence·위험 분리→같은 실제 LWS/GPU 비영 중앙 정산·지원 다중노드/P2 동일 설치→P3 운영 공동 복구/동시·in-flight·최종 전수/runbook/RC다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — 최신 VMA ARM 고정 설치888·실제 비활성 수용

[공급·실제/로컬 경계·다음 개발/시험](../../design/vma-custody-immutable-arm-install.md) · [검증](../../evidence/vma-custody-immutable-arm-install-2026-10-23.json).

고정 source8967759/4085파일의 wheel7·ARM native3·payload888·의존31을 offline 조립하고 공식 v6 capsule(138,557,440byte/SHA1fead56e)을 새 불변 prefix `runtime-pilot-f292f3f987ed5e5822a5e3df61fd3dbf`에 단회 비활성 설치했다. ARM CLI27·설치 핵심14모듈 SHA/35frame 등록·native 버전3/config dump·FD 없는 frontend 거절을 실제 확인했다. 임시 Pod/정책은 원래 UID로 정리하고 같은 새 inode/manifest/payload를 다시 열었으며 기존25설치/parent를 보존했다. 제품 core4+기존OIDC5개 Ready·설치 후→정리 후 UID/spec/image가 같다. **원래 capture/hook/VMA/GPU/source-S1/정산 수용은 아니다.** 기존 CPU image는 recovery-c34b29e 그대로다.

새 AMD venv offline smoke도 통과했다. 신규 pytest/전체/DB 시험·새 PG0, 이전490 재실행/합산0이다. 초기 공용 uv cache 읽기전용 조립exit1은 전용/tmp cache를 쓴 새 driver로 해결했고 native/wheel 재빌드0다. 과거 전체 Deployment4 가정의 조회 wrapper exit1도 보존했으며 설치 전 snapshot은 저장되지 않았으므로 사후 비교로 소급 증명하지 않는다. DB/Unknown/Credit/slot·source365 반출0이다.

다음 P1-O3/R2는 **이 설치물의 전체 원래 parent48link/추가6hook loader·부착→arm 이후 원래 성공 file birth의 실제 자기 VMA 표본→동일 seal/Raw COMMIT/current·miss/소유 정리**다. 기존 열린 FD의 뒤늦은 채택·이번 설치/미부착 verifier 반복으로 대신하지 않는다. 중앙 수용 전 기존 CPU API의 새 profile 지원과 같은 source 공식 image/CAS 공급 필요성을 대조한다. 이어 독립 allocation/backing·GSP end/fence·위험 분리→같은 실제 LWS/GPU 비영 중앙 정산·지원 다중노드/P2 같은 설치 여정→P3 운영 공동 복구/동시·in-flight·최종 전수/runbook/RC다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — 실제 미부착 VMA verifier6·관련490

[구현·실제/로컬 경계·다음 개발/시험](../../design/unattached-vma-verifier-qualification.md) · [검증](../../evidence/unattached-vma-verifier-qualification-2026-10-23.json).

같은 Spark helper의 현재 권한/node/UID/boot·compiled/loaded module을 전후 확인해 빈 private 의존 map14개와 새 VMA 프로그램6개의 **실제 kernel verifier 수용·소유 FD 정리**를 완료했다. 고정40,843byte/SHA5112d919 코드·29명령 모두exit0다. 합성 Scope의 미부착 시험이며 hook/perf/link/pin·실제 VMA 표본·GPU 호출0, 제품 설치/호스트 파일/서비스/DB/Unknown 변경0·source365 반출0이다. 원래 source/S1·실제 capture·독립 allocation/end/fence·정산 수용이 아니다.

production builder를 재사용한 운영자 전용 고정 시험과 실패/현재성/소유 정리를 구현했다. 코드 안정 뒤9개 전체 TEST 파일 **490수집/490실행/490통과**(신규49/기존441)·1470phase·JUnit113.826초·source4083 동일·원래 pytest/driver exit0·실패/오류/skip0·경고2다. DB/새 PG·전체 프로젝트 수집/실행0·후보49/직전 결과 합산0이다. 초기 plugin 환경 누락·수집 전exit1은 보존했다.

다음 P1-O3/R2는 고정 제품 산출물의 전체 원래 parent48link와 추가6hook loader/부착·**arm 이후 원래 성공 file birth에서 실제 자기 VMA 표본→동일 native seal/Raw COMMIT/current·miss/소유 정리** 수용이다. 이전에 열린 actor FD를 나중에 채택하지 않고 필요 공급은 기존 불변 설치/CAS를 쓴다. 이번 미부착 검사를 반복하거나 GPU 반환으로 승격하지 않는다. 이어 독립 allocation/backing·GSP end/fence·위험 분리→동일 실제 LWS/GPU 비영 중앙 정산·지원 다중노드/P2 같은 설치 여정→P3 운영 공동 복구/동시·in-flight·최종 전수/runbook/RC다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — 같은 native seal·VMA Raw COMMIT/사용자 연결·고유408

[구현·실제/로컬 경계·다음 개발/시험](../../design/original-vma-custody-integration.md) · [검증](../../evidence/original-vma-custody-integration-2026-10-23.json).

기존의 정확한 Root 수집기/native/file maps를 합성하는 명시 VMA 프로파일을 연결했다. 기본/옛 profile은 유지하며 같은 S1 arm/seal/read·Raw COMMIT 뒤 해석·원래 사용자 객체와 기존 API/archive/head/ACK·키 없는 재전송을 재사용한다.35frame/351,632byte·54link이고 새 source/회계기/API/SQL0이다. clone 부모/backing·전체 FD/VMA·물리/회계 권위는 부여하지 않는다.

주 회귀19대상(전체17파일·기존 함수2/4case)408수집/408통과 뒤 제품 코드 변경 없이 API TEST의 비영 hold 비교만 보강해2수집/2통과했다. 최신 수용은 변경 없는406+최신API2=**고유408통과**(신규69/기존339), 원시410수집/410실행/410통과·전체 프로젝트0이다. 주1224phase/1123.698초·보강6phase/50.374초·각 source4079 동일/원래 exit0·실패/오류/skip0·경고 각2·새 /tmp PG 정리다. 비영 hold는 별도 합성 실행 보호이며 실제 같은 GPU 정산이 아니다. 초기 수집 오류/샌드박스 소유자 setup 거절·후보45/18은 보존/합산0이다.

실제 cluster·BPF/perf/hook/VMA/GPU·옛 DB/Unknown 변경0·실제 TLS/mTLS0다. 다음 P1-O3/R2는 현재 환경/권한·추가6hook/10map 영향과 기존 승인 범위를 대조한 실제 loader/map/verifier·최소 자기 VMA 표본 적격성이다. 필요 제품 공급은 기존 고정 산출물/CAS 경로로 하고 로컬 통과를 옛 pilot 수용으로 바꾸지 않는다. 이어 독립 allocation/backing·GSP completion/end/fence·위험 분리→동일 실제 LWS/GPU 비영 중앙 정산·지원 다중노드/P2 같은 설치 여정→P3 운영 공동 복구/동시·in-flight·최종 전수/runbook/RC다. 완료 ABI·로컬 COMMIT 연결·driver/서비스/미지원 hook 재시도·SQL/새 tenant Unknown 우회를 반복하지 않으며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 원래 VMA callback 세대·주소 재사용 로컬 구현·관련921

[구현·실패/경쟁/재시작 경계·다음 개발/시험](../../design/original-vma-callback-generations.md) · [검증](../../evidence/original-vma-callback-generations-2026-10-23.json).

원래 file/NVFP·VMA의 open/close paired 관측과 같은 native admission/seal/Gap·전체 stamp CAS를 재사용했다. open은 부모/backing 미확인의 독립 세대이며 mmap/open/미결속 close를 구분한다. close 반환은 저장한 원래 세대만 완료하고 VMA를 재역참조하지 않는다. 앞선 close 반환 뒤에만 퇴역 주소를 새 mmap/open 세대로 예약/CAS 게시하며 원래 행은 보존한다. 알려진 VMA의 변경 file을 다른 file로 무시하던 새 후보의 검사 순서도 보정했다.

고정 source4068의 관련25개 전체 TEST 파일 **921수집/921실행/921통과**(신규111/기존810)·2763phase·JUnit148.823초·실패/오류/skip0·경고2·원래 pytest/driver exit0다. 초기61수집/13통과/1실패/47미실행(TEST frame 겹침), 보정 중61수집/34통과/1실패/26미실행(변경 file 읽기 순서), 후보61/160통과는 보존/합산0이다. 전체 프로젝트 수집/실행0·DB 시험/새 PG0·실제 cluster 작업0이다. 직전 실제 ABI 검증 이력은 보존하되 이번 실제 hook/BPF/VMA/GPU 수용으로 쓰지 않는다. 새 loader/capture/wire/source/API/SQL/중앙 회계 변경0·Unknown 변경0이다.

다음 P1-O3/R2는 같은 원래 native capture의 arm/seal/read·current/holder·Raw COMMIT에 mmap/callback 표를 통합하고 기존 사용자 backing 뷰에 원래 객체 신원으로 연결하는 것이다. 부분 read·누락/경쟁·응답 유실·holder/current 상실·재시작에서 Raw/Gap 보존을 시험하며 opaque pointer로 clone/backing을 추정하지 않는다. 이어 실제 loader 적격성/승인 범위 대조→독립 allocation/backing·GSP completion/end/fence·위험 분리→동일 실제 LWS/GPU 비영 중앙 정산·지원 다중노드/P2 같은 설치 여정→P3 운영 공동 복구/동시·in-flight·최종 전수/runbook/RC다. 완료 ABI·driver/서비스/미지원 hook·SQL/새 tenant Unknown 우회를 반복하지 않으며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 실제 ABI 코드 검증 완료·초기 mmap 로컬 구현·관련499

[구현·실제/로컬 경계·다음 개발/시험](../../design/original-vma-mmap-attempts.md) · [검증](../../evidence/original-vma-mmap-attempts-2026-10-23.json).

사용자가 승인한 정확14,599byte/SHA709c34cd 코드의 기존 Spark helper 자기 메모리 검증을 완료했다. current 권한/UID/boot 전후·공개 VMA/file/mm/ops 타입·고정 module pin 검사29명령 모두exit0다. 이전 거절/pending 요청은 이력으로 보존하며 현재 승인 대기가 아니다. 새 hook/BPF/perf/VMA 표본·GPU/설치/서비스/제품/DB/Unknown 변경0·source365 반출0이다.

원래 live file/NVFP 전체 stamp·held file/mm 신원과 기존 native admission/seal/Gap를 재사용한 초기 mmap entry/성공·실패 반환 바이트코드 및 pointer 없는 행 판독기를 로컬 구현했다. 실패/pending/외부 작업자·NULL/opaque-private는 미확인으로 보존하고 CAS/한도/재사용/현재성 실패를 Gap로 남긴다. loader/capture/wire/source/중앙 회계 변경0이다. 관련17개 전체 TEST 파일 **499수집/499실행/499통과**(신규74/기존425)·1497phase·JUnit100.775초·source4062 동일·DB 시험0·전체0·후보41/직전378 합산0이다.

다음 P1-O3/R2는 원래 VMA open/close paired generation·clone/외부 이력과 fork/FD 전달/주소 재사용·NUMA/peer_io/지연·실패/CAS/holder-current/재시작 시험이다. 같은 opaque pointer만으로 backing을 채택하지 않는다. 이어 같은 native seal/Raw COMMIT/사용자 backing 연결·실제 loader 적격성→독립 backing/GSP completion/end/fence·위험 분리→동일 실제 LWS/GPU 비영 중앙 정산·지원 다중노드/P2 같은 설치 여정→P3 운영 공동 복구/동시·in-flight·최종 전수/runbook/RC다. 완료 ABI 승인·driver/서비스/미지원 hook·SQL Unknown 우회를 반복하지 않으며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 공개 VMA ABI 사전조건·다음 원래 paired 수집

[구현·실제 선언/미실행 경계·다음 개발/시험](../../design/public-vma-abi-precondition.md) · [검증](../../evidence/public-vma-abi-precondition-2026-10-23.json).

기존 bounded 공개 BTF 판독기와 compiled/loaded module pin을 재사용해 VMA192·file/mm/ops pointer·const·void open/close 타입·세 공개 함수 존재를 검사하는 내부 사전조건을 구현했다. 기본 export/file/task/Unix 모드·Raw/source/중앙 회계·물리 gate는 유지한다. 관련 **378수집/378실행/378통과**(신규64)/전체0·source4056 동일·DB 시험0·후보61/직전281 합산0이다.

실제 Spark의 현재 권한/UID/boot 전후 확인 뒤 module SHA/build·공개 BTF 선언을 조회했다(exit0/29명령). NVIDIA module BTF는 없으므로 private offset은 추정하지 않는다. 이 선언 조회와 새 production 코드 직접 검증은 다르다. 후자는 자동 검토의 구체 소스 반출 승인 부족으로2회 거절/실행0·14,599byte/SHA709c34cd·기존 Spark helper 자기 메모리 목적지 승인 대기다. 우회하지 않았으며 로컬 수집기 구현은 계속 가능하다. VMA 표본/hook/BPF/GPU 호출·권한/서비스/driver/DB/Unknown 변경0이다.

다음 P1-O3/R2는 승인 대기 중인 정확 코드/목적지의 자기 메모리 검증과 별개로, 원래 mmap 진입/성공 반환·open/close의 paired frame·VMA generation·원래 file/NVFP stamp 결속 수집기를 구현하는 것이다. 최초 mmap은 open과 별개로 관측하고 peer_io/private NULL·NUMA/지연 해제는 미확인으로 보존한다. FD 전달/재사용·동시/CAS·누락/오류·holder/current 상실·재시작을 시험한다. 이후 독립 backing/GSP completion/end/fence·승인된 물리/제어/예산 분리→동일 실제 LWS/GPU 비영 중앙 정산·지원 다중노드/P2 live→P3 운영 공동 복구/동시·in-flight·최종 전수/runbook/RC다. 완료된 SCM 양상/Root/backing/getter·미지원 내부 hook/ALL·서비스 중지·driver 교체·같은 방향 재승인·Unknown 우회를 반복하지 않으며 첫 배포판은 미완료다.

## v0.829 후속 이력 — 원래 import/file 수명 연결 완료·다음 VMA 수집

[구현·경계·실패/경쟁/재시작·다음 작업](../../design/original-user-import-backing-lifetimes.md) · [검증](../../evidence/original-user-import-backing-lifetimes-2026-10-23.json).

같은 원래 DMA-BUF getter/birth/file/exporter 객체를 기존 사용자 backing 의무와 연결했다. 외부/pre-cut/실패·미관측 birth를 보존하며 같은 file을 공유해도 native origin 의무는 합치지 않는다. file/exporter/callback 반환을 전체 FD/VMA·위임·물리 반환으로 승격하지 않고 기존 COMMIT/current/holder·Raw/Gap·중앙 회계를 유지한다. 관련 **281수집/281실행/281통과**(신규40)/전체0·source4052 동일·새 /tmp fixture 정리·후보66 합산0이다. 새 원문의 로컬 API(TestClient)/archive/ACK·비영 hold 보호를 검증했으며 실제 TLS/mTLS/GPU 정산 수용은 아니다.

실제 Spark의 기존 승인 helper·현재 권한·node/boot를 전후 대조한 읽기 조회에서 공개 VMA 함수3개는 정확한 목록 항목이 있고 내부2개는 없다. BPF/perf·VMA 표본·GPU ioctl·권한/서비스/노드/DB/Unknown 변경0이며 현재 ABI/BTF/attach·전체 반환 검증이 아니다.

다음 P1-O3/R2는 목록에서 확인한 공개 VMA 세 지점의 실제 ABI/BTF 적격성과 초기 mmap·peer_io·NUMA·지연 해제 분기 계약을 확정하고 원래 generation 수집/연결을 구현·시험하는 것이다. FD 전달/재사용·누락/실패·CAS/현재성/holder 상실·재시작을 검증한다. 이어 독립 backing/GSP completion/end/fence·승인된 물리/제어/예산 분리→같은 실제 사용자 LWS/GPU 비영 중앙 정산·지원 다중노드/P2 live→P3 운영 공동 복구/동시·in-flight·최종 전수/runbook/RC다. 완료 getter/file 연결·미지원 hook/ALL/서비스 중지·방향 재승인·새 tenant/SQL Unknown 우회를 반복하지 않으며 첫 배포판은 미완료다.

## v0.829 후속 이력 — callback graph 연결 완료·다음 외부 FD/VMA 수명

[구현·경계·실패/경쟁/재시작·다음 작업](../../design/original-user-resource-selection.md) · [검증](../../evidence/original-user-resource-selection-2026-10-23.json).

원래 page/import/SGT/DMA callback을 정밀 reference origin과 기존 backing에 연결했다. 외부 alias·task-only/미결속/실패·원래 parent/반환 flag·Raw/Gap/기존 회계를 보존한다. 새 원문의 로컬 API/archive/ACK·비영 hold 보호를 포함해 관련292수집/실행/통과(신규34)/전체0·새 /tmp fixture 정리·초기/중간 후보 합산0·실제 cluster/제품/Unknown 변경0다. 실제 TLS/mTLS 전송·GPU 비영 정산/반환 backend 수용은 아니다.

다음 P1-O3/R2는 원래 DMA-BUF getter/birth/file/exporter 수명과 callback/backing 연결, 외부 FD/VMA/위임/지연 완료 보완이다. 알려진/미관측 birth·서로 다른 반환·외부 alias/FD 전달·재사용/누락/실패·현재성/holder 상실·재시작을 시험한다. 실제 수집은 현재 환경/공개 ABI/관측 가능성과 추가 hook/host 영향을 기존 승인 범위와 대조한다. 이어 독립 backing/GSP completion/end/fence·물리/제어/예산 분리→실제 LWS/GPU 비영 중앙 정산·지원 다중노드/P2 live→P3 운영 공동 복구/동시·in-flight·최종 전수/runbook/RC다. 완료 Root/backing/callback 연결·미지원 hook/ALL/서비스 중지·동일 방향 재승인·새 tenant/SQL 우회를 반복하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — backing 의무 연결 완료·다음 원래 callback graph

[구현·경계·실패/경쟁/재시작·다음 작업](../../design/original-user-backing-selection.md) · [검증](../../evidence/original-user-backing-selection-2026-10-23.json).

원래 사용자 Root/reference를 기존 정밀 policy replay의 BackingObligation에 연결했다. 외부/이전 cut/전이 alias·실패 descriptor·전체 native unresolved를 보존하고 새로운 회계/물리 gate를 만들지 않는다. 관련302수집/실행/통과(신규33)/전체0·초기54/14통과/1합성 callback 누락 실패·중간56 보존/합산0·새 /tmp fixture 정리·실제 cluster/제품/Unknown 변경0다. GB10 물리 반환 backend 수용은 아니다.

다음 P1-O3/R2-A는 같은 원래 native invocation/generation과 기존 system/contiguous-pages·import/SGT/DMA callback graph를 backing 의무에 연결하는 구현/시험이다. task-only/미결속 resource를 task/시간만으로 채택하지 않고 외부 alias·다중 resource·부모 퇴역/지연·누락/실패·다른 capture·현재성/holder 상실·재시작을 검증한다. 이어 독립 backing/전체 FD-VMA·GSP completion/end/fence·승인된 물리/제어/예산 분리→실제 LWS/GPU 비영 중앙 정산·지원 다중노드/P2 live→P3 운영 공동 복구/동시·in-flight·최종 전수/runbook/RC다. 완료 Root/backing 선별·미지원 hook/ALL/서비스 중지·동일 방향 승인 질문·새 tenant/SQL 우회로 대체하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 사용자 Root 선별 완료·다음 backing 의무 연결

[구현·경계·실패/재시작·다음 작업](../../design/original-user-root-selection.md) · [검증](../../evidence/original-user-root-selection-2026-10-23.json).

원래 pidfd/cut·동일 decoded Raw/lineage의 cut 이후 Root 선별과 legacy UserView 보존을 구현했다. helper/이전 cut·같은 PID/source birth·다른 decode는 채택하지 않는다. 선별 직후 holder 상실의 Raw/Gap 보존/새 뷰 없음·종료 뒤 알려진 원문 재사용/새 Start 거절을 포함해 관련209수집/실행/통과(신규35)/전체0다. 초기73 합산0·새 /tmp fixture 정리·실제 cluster/제품/Unknown 변경0·GB10 물리 backend 미수용이다.

다음 P1-O3/R2-A는 같은 원래 Root/client generation과 allocation/reference를 기존 BackingObligation에 연결하는 구현/시험이다. pre-existing/외부 import·공유/export alias를 지우지 않고 descriptor 누락/실패·숫자 handle/PID 재사용·다른 capture·순서/중복·holder 상실·새 process를 검증한다. 이어 독립 backing/전체 FD-VMA·GSP completion/end/fence·승인된 대상의 물리/제어/예산 분리→실제 LWS/GPU 비영 중앙 정산·지원 다중노드/P2 live→P3 운영 공동 복구/동시·in-flight·최종 전수/runbook/RC다. 완료 Root 선별/미지원 hook/ALL/서비스 중지·동일 방향 승인 질문·새 tenant/SQL 우회로 대체하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 원래 Root 계보 연결·다음 UserView 선별

[구현·경계·실제 시험·다음 작업](../../design/original-root-lineage.md) · [검증](../../evidence/original-root-lineage-2026-10-23.json).

원래 S1의 task/private-file/native-client/reference 연결을 기존 COMMIT 뒤 decoder에 구현했다. 관련124수집/실행/통과(신규18)/전체0·초기35/1기대값 실패 보존/합산0·새 /tmp fixture 정리다. 원래 Raw/signature/Gap·독립 native/private/firmware 관측·false 권위는 유지한다. 실제 cluster/제품/Unknown 변경0·GB10 반환 backend 수용이 아니다.

다음 P1-O3/R2-A는 기존 원래 pidfd/process cut의 UserView에 동일 decoded Raw/lineage 객체와 cut 이후 invocation으로 Root 관측을 선별 연결하고 이전/helper·다른 batch/capture·동일 PID·holder 상실을 거절하는 시험이다. 그 뒤 backing/전체 FD-VMA·GSP completion/독립 end/fence 및 승인된 새 대상의 물리/제어/예산 분리→실제 LWS/GPU 비영 중앙 정산·지원 다중노드/P2 live→P3 운영 공동 복구/동시·in-flight·최종 전수/runbook/RC다. 새 설치/tenant/SQL·미지원 hook/ALL/서비스 중지 반복·승인 재질문으로 대체하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 승인 방향 구현·미지원 hook 제외·다음 P1

[구현/분리 설계·실제 미적격·다음 개발/시험](../../design/gb10-locked-client-candidate.md) · [검증](../../evidence/gb10-locked-client-candidate-2026-10-23.json).

위험 분리 새 수용/GB10 독립 backend 방향은 승인됐다. 필터 전 client 순회 건수 후보2모듈·관련321수집/실행/통과(신규104)·전체0을 완료했다. 실제 Spark의 후보 세 함수는 trace 가능 목록 일치0으로 현재 loader 미적격·hook/BPF/perf/census/GPU ioctl0이다. 기존 pilot/DB/PVC/Unknown·원문·기존 RM-only 거절은 보존하며 반환 backend 완료가 아니다.

다음 P1-O3/R2는 이미 검증된 공개 wrapper의 원래 client/객체/backing/FD-VMA·GSP/end/fence 경로 선정/연결과 구체 물리/제어/예산 분리다. 미지원 세 함수 attach·같은 root ALL/서비스 중지·방향 승인 질문을 반복하지 않는다. 실제 분리 전에 새 namespace/DB/tenant/LWS를 만들지 않으며 과거 hold를 해제하지 않는다. 이후 실제 동일 LWS/GPU 비영 중앙 정산·다중노드/P2 live→P3 운영 공동 복구/동시·in-flight·최종 전수/runbook/RC다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 현재 root ALL 기능과 독립 수용 조건 구분

[현재 root 기능 대조·실패/의미·다음 조건](../../design/spark-headless-quiesce-acceptance.md) · [검증](../../evidence/spark-headless-quiesce-acceptance-2026-10-23.json).

실제 root/ABI32·24/ALL3만의 새 진단은 WS1/610 ALL0·4행/memory0, Spark/580.178 ALL2/목록null이다. 양쪽 metadata 종료0·서비스 중지 반복/GPU job/DB/source 변경0·이번 pytest0/직전160 합산0다. v629 기능 차이의 현재 재확인이며 생산 구현/전체 반환·fence/정산 수용이 아니다.

다음은 (A) 원래 적격 입력 또는 이전 실행 재진입·물리/제어/예산 분리와 새 수용 범위, (B) GB10의 완전성 입증 가능한 독립 반환 경로/지원 실행 범위다. 두 조건을 서로 대체하지 않고 RM-only 거절을 flag 제거로 우회하지 않는다. 같은 실행의 전향적 S1/custody·실제 LWS/GPU 비영 중앙 정산·지원 다중노드/P2 live·P3 운영 복구/최종 전수/RC는 남는다. 첫 배포판 미완료다.

## v0.829 후속 이력 — Spark 정상 quiesce/원복 완료·P1 독립 증거 잔여

[실제 결과·의미/한계·다음 개발/시험](../../design/spark-headless-quiesce-acceptance.md) · [검증](../../evidence/spark-headless-quiesce-acceptance-2026-10-23.json).

즉시 중지 가능 답변→기존 승인 helper에서 gdm/Ollama만 stop→graphics2/0·현재 RM client4/memory0/자기 metadata 정리→start/active2·graphics2 원복을 수용했다. RKE2/runtime/스토리지·DB/PVC·재부팅/driver/reset/원문 반출0·제품4/DB149지문·Unknown1/180·중앙 정산0 보존이다. 관련160수집/실행/통과·신규0·전체0·현재 source4029 동일/원래 exit0/새 PG 종료다.

서비스 중지 승인/원복과 RM 진단을 다시 대기·동일 반복 작업으로 등록하지 않는다. 다음은 P1-O3/R2 독립 allocation/inventory/end/fence·host FD/VMA/전향적 S1-custody의 실제 적격성과 원래 복구 또는 구체 위험 분리/수용 범위 결정이다. RM memory0은 전체 물리 반환·fence/NVML ALL·Unknown 해제가 아니다. 이후 같은 실제 LWS/GPU 비영 중앙 정산·다중노드/P2 live→P3 운영 공동 복구/동시·in-flight·최종 전체 회귀/runbook/RC이며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — P1 차단·유지보수 범위 축소 근거 확인

[실측·회귀·두 노드 영향·다음 개발/시험](../../design/p1-current-admission-boundary.md) · [검증](../../evidence/p1-current-admission-boundary-2026-10-23.json).

노드 Ready2/GPU1씩·제품4·DB149지문 보존, Unknown1/180µCredit·tenant uncertain=true·원래 그룹 ApiAbsent/기한 초과·중앙 raw/usage/settlement0이다. 예산 추가/다른 프로젝트 후에도 Unknown·회계7테이블을 보존하는 신규4·관련20수집/20실행/20통과·전체0·실제 mutation0이다. workstation1 비종료 Pod62/PVC Pod6·Spark 비종료14이므로 노드 유지보수는 제품 외 서비스 영향도 있다.

후속 실제 READ ONLY에서 Rancher Ready4 모두WS1·Longhorn6 degraded/목표3중running2·instance-manager PDB2 중단허용0·Spark graphics2와 gdm/Ollama active를 확인했다. 양쪽 SSH boot·제품4/DB UID 보존·mutation0·이번 pytest0·직전20 재실행0이다. 다음 변경 창은 Spark gdm/Ollama만의 정상 quiesce/원복 검토로 좁히고, RKE2/runtime/storage/DB·drain/재부팅은 제외한다. 아직 창 답변/중지0이며 이는 Unknown·전체 fence 해결이 아니다.

다음 필수는 원래 적격 signed 복구 입력 또는 구체 유지보수/재진입 차단·물리/제어/예산 분리와 수용 대상 변경 결정이다. 이미 독립 설치한580을 또 설치하거나 새 tenant/source·예산 추가·재부팅만으로 Unknown을 우회하지 않는다. 결정 뒤 예약 전 관측/custody→실제 동일 LWS/GPU 비영 정산·다중노드/P2 live→P3 운영 공동 복구·동시/in-flight·최종 전수/RC다. source365/과거235 공동 복구는 현재580 S1의 대체가 아니며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — P3 catalog/로컬 복원 보완·P1/P2 live 및 운영 수용 잔여

[구현·실제 입력/로컬 수용·다음 개발/시험](../../design/pilot-database-privilege-audit.md) · [검증](../../evidence/pilot-database-privilege-audit-2026-10-23.json).

원본/복원본 owner·ACL·기본 ACL 대조/공식 CLI와 자기 fixture만의 DB ACL 복원을 구현했다. 관련 고유189수집/189통과(신규42)/전체0·실제 현재 catalog와 보존064 사본의 로컬 복원/재시작·역할5/149지문 일치다. 주186통과/3TLS skip 뒤 같은 고정 소스 보완3통과이며 원시 수집192·미검증0을 구분한다. 원래 DB·제품·Credit/Unknown·source/key·host/GPU 쓰기0이다.

다음 필수는 P1 원래 적격 물리 복구 또는 구체 공유 위험 분리→실제 LWS/GPU 비영 중앙 정산·지원 다중노드/P2 live 사용자 여정이다. 과거 signed Close/FD/Unknown을 새 source/tenant/SQL로 우회하지 않는다. source365 지정 반출 승인/같은 과거235 공동 복구와 P3 운영 password/membership·외부 key/epoch·custody/RPO-RTO·고정 규모/동시/in-flight·최종 안정 전체 회귀/runbook/RC는 남는다. 완료 image 전환·이번 catalog 로컬 복원을 반복하지 않으며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — runtime 전환 완료·P1/P2 live 및 P3 수용 잔여

[계약·실제 전환·다음 개발/시험](../../design/pilot-access-runtime-transition.md) · [검증](../../evidence/pilot-access-runtime-transition-2026-10-23.json).

완료 reader 이력의 parent/head/Secret UID에 image 전환을 결속했고 관련444(신규31)/전체0·실제 dry-run5/CAS5·새 Ready4·같은 head 재검증/CAS0을 수용했다. DB149객체/역할5·명령·원래 DB/PVC·Secret 비release·Credit/Unknown은 전후 같다. 새 현재 부모32e2fe5c/head8ca52004를 후속 공식 reader 세대에 사용하며, 옛 부모/이력 편집·조건 완화·새 회계기0이다. 완료 image 반입/전환을 다시 개발하지 않는다.

다음 필수는 P1 원래 적격 물리 복구 또는 구체 공유 위험 분리→실제 LWS/GPU 비영 중앙 정산·지원 다중노드/P2 live 사용자 여정이다. 만료 reader는 필요 시 새 완료 부모에서 기존 bounded 세대 절차로 재공급한다. source365 지정 두 파일/목적지 명시 승인과 과거235 DB/archive/key·epoch/철회 공동 복구는 별개다. 과거 Close/FD/Unknown 공백을 새 source/tenant/SQL로 우회하지 않는다. P3 지원 규모 고정·동시/in-flight·운영 공동 복구/custody/RPO-RTO·최종 안정 전체 회귀/runbook/RC가 남으며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — API projection 보정·reader/runtime 전환 결속 잔여

[실제 원인·보정/미실행 경계·다음 개발/시험](../../design/pilot-access-runtime-projection.md) · [검증](../../evidence/pilot-access-runtime-projection-2026-10-23.json).

현재 제품의 읽기 대조에서 worker3 준비는 성공하고 API만 기존 API-only materializer를 인식하지 못해 거절하는 결함을 확인했다. 초기 공급의 정확한 merge/copy helper를 재사용해 API-only Secret projection/mount를 보존하도록 보정했고, 같은 현재 입력의4개 메모리 준비 성공을 확인했다. 임의 구문·다른/중복 Secret·RW/노출 mount·worker/sidecar/init 직접 접근은 거절한다. 실제 서버 dry-run/CAS/Secret/제품·DB/GPU/Unknown·민감 원문 변경0이다.

관련413(신규24)/전체0·실제 CAS0다. 다음은 완료 reader 공급의 원래 parent/head/Secret UID에 runtime release 전환을 결속하고, 정확한 CAS·유실 재조정/경쟁/재시작·후속 reader 세대/Ready를 검증하는 것이다. 기존 plan의 source/spec/image 결속을 완화하거나 과거 이력을 편집하지 않으며 이 연결 전 실제 제품 전환은 하지 않는다. 이후 같은 설치의 서버 dry-run/공식 rollout·역할/Unknown 보존을 수용한다. source365 명시 반출 승인/과거235 공동 복구·P1 실제 LWS/GPU 비영 중앙 정산·다중노드/P2 live 여정·P3 운영 공동 복구/custody/RPO-RTO·최종 전수/RC는 남는다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — 복구 image 반입/CPU 완료·실제 custody 잔여

[실제 수용·경계·다음 개발/시험](../../design/pilot-recovery-image.md) · [검증](../../evidence/pilot-recovery-image-2026-10-23.json).

직전 wheel7을 재빌드하지 않고 새877 image f542c21e를 offline으로 검증·TLS 전송한 뒤 workstation1 실제 containerd ref/content와 동일 image의 no-hostPath/no-GPU CPU smoke를 수용했다. 개발 호스트 image에서는 제품7/의존31/import42/console27/복구 help3을 검사했고, cluster CPU는 기존 canary import/동일 ID marker다. 제품4의 옛 image85c34049·UID/spec/Ready는 보존했다. 임시 전송 Secret1 CREATE/정리와 별개로 제품 rollout·제품 DB/Secret·GPU/Unknown 변경 및 민감 source365 반출은0이다.

관련275/전체0·원래 UID5 정리/별도 부재·감사152다. 다음은 정확 두 파일/지정 목적지의 명시 반출 승인→source365 실제 custody·같은 과거235 DB/archive/key reference·epoch/철회 계보 공동 복구다. 자동 목표 계속을 반출 승인으로 취급하지 않는다. 필요한 제품 전환은 현재 공급 head/역할/schema064/Unknown과 후보 image를 대조한 기존 공식 CAS 경로다. 완료 image 반입/CPU를 반복하지 않는다. P1 적격 원래 복구/구체 위험 분리→실제 LWS/GPU 비영 중앙 정산·다중노드/P2 live 여정과 P3 동시/in-flight·운영 공동 복구/custody/RPO-RTO·최종 전수/runbook/RC는 남으며 **첫 배포판 미완료**다.

## v0.829 후속 이력 — 복구 offline 설치 수용·실제 custody 잔여

[구현·증거 구분·다음 개발/시험](../../design/recovery-offline-install.md) · [검증](../../evidence/recovery-offline-install-2026-10-23.json).

기존 설치/image 검사에 current42import·정확한 deploy dispatcher/하위 help3개를 연결했다. 실제 새 venv에 제품7/의존31을 offline 설치해42import/27console/3help·pip check를 수용했고, source/wheel877 payload·RECORD/metadata가 일치했다. agent/server2만 재빌드·다른5 재사용·옛06239/27 보존·새 image/실제 배포0다.

현재 같은 helper/source365 pin은 일치했지만 일반 승인이 정확한 원문/목적지 승인으로 인정되지 않아 export는 자동 검토에서 실행 전 거절·목적지 미생성이다. 우회·키 내용 읽기·DB/GPU/Unknown/보존35DB 변경0다. 다음은 registration871B/outbox81920B의 지정 목적지 보존·독립 검증에 대한 명시 승인→같은 source 실제 custody/과거235 DB·archive·epoch/철회 공동 복구, 검토된 wheel의 image 반영·CPU 검증이다. P1 적격 원래 복구/구체 위험 분리→같은 LWS/GPU 비영 정산·다중노드/P2 live 여정, P3 장애/운영 공동 복구/custody/RPO-RTO·최종 전수/runbook/RC는 남는다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — 원래 source 보존 확인·실제 반출 승인 잔여

[계약·진척·차단·다음 개발/시험](../../design/observation-outbox-custody.md) · [검증](../../evidence/observation-outbox-custody-2026-10-23.json).

source365의 실제 노드 내부 서명/ACK/head 검사와 원문16/ACK16/witness 개수16·원래 digest/Gap 보존을 확인했다. raw/key 반출0이며 실제 복사는 자동 검토에서 구체 payload/목적지 승인 부재로 미실행이다. 로컬 custody capture/verify·실패/4경쟁자/exit73/새process·canonical JSON 타입 경계는 관련179통과(신규22)/전체0다. 새 생산 source1/TEST1은 실제 image 미포함이다.

다음은 registration871B/outbox81920B의 승인 목적지 보존에 대한 명시 승인→현재 재검사·실제 custody 수용이다. 과거235 DB/archive·키reference/epoch·철회/미결 명령과 같은 계보로 공동 복구한다. 현재580/0640행이나 새 source/tenant/SQL로 우회하지 않는다. P1 적격 원래 물리 복구/구체 위험 분리→같은 LWS/GPU 비영 중앙 정산·다중노드/P2 live 전체 여정, 검토 공급·P3 지원 범위/동시·in-flight·운영 자격/custody/RPO-RTO·최종 전수/runbook/RC는 남는다. 첫 배포판 미완료다.

## v0.829 후속 이력 — archive 복구 검사 구현·실제 원문 공동 복구 잔여

[구현·실제 사본0행/로컬 양성 구분·다음 개발/시험](../../design/restore-observation-archive-audit.md) · [검증](../../evidence/restore-observation-archive-audit-2026-10-23.json).

P3-V2의 read-only archive 모드/공식 CLI·기존 DB/서명/등록/receipt 결속 검사와 관련164통과(신규25)를 완료했다. 실제064/과거062 사본의 관측6table은0행이며 원래 host journal 부재·외부 복구 양성은 아니다. 새 source3/TEST2는 실제 image85c34049 미포함·전체0다. 완료 로컬 역할 복원/DB 정상 재시작/이번 로컬 archive 검사를 반복하지 않는다.

다음은 원래 source journal/archive/key reference·현재 epoch/철회/미결 명령의 실제 보존본과 DB 계보 대조·독립 공동 복구다. 없는 원문을 새 서명으로 만들지 않는다. P1 원래 적격 물리 복구/구체 위험 분리→실제 source-S1/raw/headACK/current·독립 allocation/end/fence/FD-VMA·같은 LWS/GPU 비영 중앙 정산·다중노드/P2 live 전체 여정, 검토된 공급 반영·P3 지원 범위/동시·in-flight/운영 자격/custody/RPO-RTO·최종 전수/runbook/RC는 남는다. 과거 Unknown/tenant 차단을 새 source/tenant/SQL로 우회하지 않으며 첫 배포판 미완료다.

## v0.829 후속 이력 — 실제064 사본의 로컬 역할 복원·운영 공동 복구 잔여

[계약·실제 입력/로컬 실행·다음 개발/시험](../../design/local-database-role-restore.md) · [검증](../../evidence/local-database-role-restore-2026-10-23.json).

P3-V2의 독립 로컬 공백인 소유권/ACL 포함 복원→기존 역할5/전체149지문→실제 로컬 DB 재시작 재검증을 완료했다. 관련147수집/call/통과(신규19)·전체0·클러스터/Unknown 변경0다. 전역 role/password/membership·운영 TLS 자격·외부 artifact/키 공동 복구·RPO-RTO 수용은 아니다. 완료 데이터 전용 복원·DB 정상 재시작/870초·이번 로컬 역할 복원을 반복하지 않는다.

다음 필수는 P1 원래 적격 물리 복구 또는 구체 공유 위험 분리→실제 source-S1/raw/headACK/current·독립 allocation/end/fence/FD-VMA·같은 LWS/GPU 비영 중앙 정산·지원 다중노드와 P2 live 전체 사용자 여정이다. 과거 signed Close/FD 공백·tenant 차단을 새 tenant/source/SQL로 우회하지 않는다. P3는 외부 원문·키/epoch·철회·미결 명령 공동 복구/현재 권한·회계 대조, 지원 규모 고정·동시/in-flight 장애·운영 자격/custody/RPO-RTO·최종 전체 회귀/runbook/RC가 남는다. 첫 배포판 미완료다.

## v0.829 후속 이력 — DB 정상 재시작/새870초 수용·실제 실행/운영 잔여

[실제 수용·한계·다음 개발/시험](../../design/pilot-database-restart.md) · [검증](../../evidence/pilot-database-restart-2026-10-23.json).

현재064 사본/격리 복원149지문·DB UID/RV 교체1회·worker restart2 이력 보존/R3 분리·새870.55초/59표본/추가 변화0·최종Ready4/TLS200을 수용했다. 관련370통과/전체0다. Idle·정상 grace이며 실제 in-flight/GPU/전원상실/RPO-RTO가 아니다. 완료 client-go/경계·API/idle worker·DB 정상 재시작/이번 구간을 반복하지 않는다.

다음 필수: P1 적격 원래 물리 복구 또는 구체 공유 위험 분리→실제 source-S1/원문/headACK/current·독립 allocation/end/fence/FD-VMA·같은 LWS/GPU 비영 중앙 정산·지원 다중노드, P2 live 전체 사용자 여정이다. 과거 Gap/Unknown을 새 tenant/source/SQL로 우회하지 않는다. P3 지원 범위 고정·동시/in-flight·전원/DB/worker 장애·운영 역할/ACL 및 외부 artifact/key 공동 복구·custody/RPO-RTO·최종 안정 전체 회귀/runbook/RC는 남는다. 첫 배포판 미완료다.

## v0.829 후속 이력 — idle worker 복구 수용·실제 실행/장애 잔여

[구현·실제 수용·한계·다음 개발/시험](../../design/pilot-worker-recovery.md) · [검증](../../evidence/pilot-worker-recovery-2026-10-22.json).

P3의 독립 idle worker3 교체/원래 intent 읽기 전용 조정·old UID3 부재·Ready4를 수용했다. API/Secret/DB/PVC·금융18테이블·명령 상태 수 보존·관련322통과/전체0다. 실제 in-flight 또는 GPU/DB 장애 수용이 아니다. 완료 client-go/경계·동일 MAC/API 재시작·idle worker 교체는 반복하지 않는다.

다음 필수는 P1 원래 적격 물리 복구 또는 구체 공유 위험 분리→실제 source-S1/원문/headACK/current·독립 allocation/end/fence/FD-VMA·같은 LWS/GPU 비영 정산·지원 다중노드, P2 live 요약/전체 사용자 여정이다. signed Close/FD 부재·tenant 차단을 새 tenant/source/SQL로 우회하지 않는다. P3 지원 범위 고정·동시/in-flight·DB/worker 장애·민감 backup/restore·외부 source/key/epoch 회수/custody/RPO-RTO·최종 안정 전체 회귀/runbook/RC가 남는다. 첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 client-go/경계 수용·LWS/GPU 요약·정산 잔여

[실제 수용·실패/복구·다음 개발/시험](../../design/pilot-client-go.md) · [검증](../../evidence/pilot-client-go-2026-10-22.json).

P2 정상 Service DNS/8443 TLS·설치 CLI/실제 client-go discovery3종과 server/CA 바이트/attempt UID exec 거절, 별도 native UID3종/다른 CA TLS 거절을 수용했다. 같은 Pod/같은 진단 lease를 보존해 초기화 실패를 복구했고 최종 Revoked·임시2개 UID 정리·제품/회계 보존이다. 최신196통과/전체0다. 완료 client-go·CA/주소/UID 경계·동일 MAC/API 재시작을 반복 개발하지 않는다. 만료된 bounded native token은 다음 실제 작업 전에 기존 공식 세대 절차로 재공급한다.

**다음 필수:** (1) P1 원래 적격 물리 복구 또는 구체 공유 위험 분리→현재 LWS UID chain·GPU/LWS 비영 중앙 정산·지원 다중노드다. 원래 signed Close/FD 공백을 새 서명/반복 검색·새 tenant/source로 채우지 않는다. (2) P2 실제 LWS/StatefulSet/Pod 요약 성공을 위 실제 실행·현재 권위와 연결한다. discovery/ApiAbsent·예약 미해제는 실제 실행/반환이 아니다. (3) P3 지정 규모/시간·동시/in-flight·DB/worker 장애·외부 source/key/epoch 회수/custody/RPO-RTO·최종 안정 전체 회귀/runbook/RC다. 첫 배포판은 미완료다.

## v0.829 후속 이력 — 동일 MAC/API 재시작 수용·실제 LWS/GPU·native/client-go 잔여

[구현·실제 수용·한계·다음 개발/시험](../../design/pilot-same-mac-restart.md) · [검증](../../evidence/pilot-same-mac-restart-2026-10-22.json).

P2의 동일 만료 전 MAC 철회 직후/새 API403·현재 Revoked/신규 발급403을 실제 수용했다. source 재사용 함수·현재 공급 guard/내구 intent·Pod UID/RV DELETE1회이며 기존 Deployment spec/Secret·worker3/reader5/DB/PVC·금융18테이블을 보존했다. 원래 사용자/LWS 대상 진단 lease1개는 최종 Revoked다. 관련198통과(신규17)·전체0이다. 완료 세대 공급·이번 동일 자격/API 재시작을 반복하지 않는다.

**다음 필수:** (1) P1 원래 적격 물리 복구 또는 구체 위험 분리→실제 LWS UID chain·GPU/LWS 비영 중앙 정산·지원 다중노드다. signed Close/보유 FD의 과거 공백을 새 서명/반복 검색으로 채우지 않는다. (2) P2 실제 native 요약 성공·CA/주소/UID 교체 거절·고정 origin/client-go다. 현재 native503/LWS 부재·ApiAbsent/예약 미해제를 새 tenant/source/SQL로 우회하지 않는다. (3) P3 고정 규모/동시/in-flight·DB/worker 장애·외부 key/epoch 회수/custody/RPO-RTO·최종 안정 전체 회귀/첫 배포판이다. API-only 재시작을 이 전체 장애/복구 수용으로 확대하지 않는다.

## v0.829 후속 이력 — bounded reader 세대 공급 수용·실제 LWS/GPU·동일 MAC 재시작 잔여

[구현·실제 수용·한계·다음 개발/시험](../../design/pilot-reader-generation.md) · [검증](../../evidence/pilot-reader-generation-2026-10-22.json).

P2의 독립 필수 세대 공급은 구현/실패·경쟁·프로세스 재시작24사례와 실제 같은 pilot TokenRequest1·새 immutable Secret/API 참조 CAS·Ready·동일 head 재생·중앙 verify/activate로 수용했다. 이전 Secret/이력·원래 키·reader ID/binding·공유 Secret/worker3/reader5/DB/PVC·금융18테이블을 보존했다. API 교체 후 기존 Revoked lease의 소유자/비소유자 신규 발급403이며 동일 MAC의 거절을 대신하지 않는다. 관련295통과/전체0다. 완료 image/064/초기 공급/이번 세대 공급을 반복하지 않는다.

**다음 필수:** (1) P1 원래 signed Close/보유 FD 부재의 계약 한계를 유지하며 원래 적격 물리 복구 또는 구체 공유 위험 분리→실제 LWS UID chain·GPU/LWS 비영 중앙 정산·지원 다중노드다. 같은 journal 검색/새 서명으로 과거 공백을 채우지 않는다. (2) P2 실제 native 요약·CA/주소/UID 교체 거절·고정 origin/client-go·유효한 동일 MAC의 철회 후 제품 재시작 거절이다. 실제 원래 LWS는 부재/ApiAbsent·예약 미해제이며 새 tenant/source/SQL 우회0이다. (3) P3 고정 규모·동시/in-flight 장애·외부 key/epoch 회수/custody/RPO-RTO·최종 안정 전체 회귀/첫 배포판이다. 현재 proof300초/token3600초를 영구 활성으로 취급하지 않는다.

## v0.829 후속 이력 — 초기 접근 공급/중앙 연결 완료·현재 LWS/GPU·재시작/자격 재공급 잔여

[실제 수용·실패·구현·다음 개발/시험](../../design/pilot-access-actual.md) · [검증](../../evidence/pilot-access-actual-2026-10-22.json).

같은064 설치에 prepare-live→전용 접근 Secret/API CAS/verify·동일 이력 재생·issuer/reader 중앙 연결·원래 사용자 lease 요청/승인/session/자격/기록/철회·발급403을 수용했다. 금융18테이블·원장/Credit/Unknown·공유 Secret/worker3/DB/PVC 보존·관련429통과/전체0다. **완료 image/DB064/초기 공급/issuer 생성을 반복하지 않는다.**

**다음 필수:** (1) P1 원래 source-S1/독립 allocation/fence·물리 증거/원래 복구 또는 구체 공유 위험 분리→실제 LWS UID chain·GPU/LWS 비영 중앙 정산·지원 다중노드다. 현재 원래 LWS는 부재·그룹 ApiAbsent/예약 미해제이며 native 요약503이다. 과거 Recorded/404를 실제 실행·반환으로 승격하거나 새 tenant/source로 우회하지 않는다. (2) P2 실제 native 요약·CA/주소/UID 변조 거절·고정 origin/client-go·철회 후 제품 재시작/동일 자격 거절, 독립 가능한 bounded proof/token·epoch 공식 재공급의 실패/경쟁/재시작이다. reader proof300초/native token3600초이므로 최초-only immutable Secret을 임의 수정/재생성해 회전처럼 쓰지 않는다. (3) P3 고정 규모·동시/in-flight 장애·외부 key/epoch 회수/custody/RPO-RTO·최종 안정 전체 회귀/첫 배포판이다.

## v0.829 후속 이력 — 실제064/제품4 수용·다음 필수는 같은 설치 API-only 공급

[실제 전환·명령·보존·다음 개발/시험](../../design/pilot-live064-upgrade.md) · [검증](../../evidence/pilot-live064-upgrade-2026-10-22.json).

같은 pilot062→064 owner migrate·원래 bootstrap `created=false`·check/역할5와 제품4 CAS·새 image/Ready4를 수용했다. rollout 전 journal 외148객체/원장/Credit/Unknown 동일·원래 DB/PVC/Secret 비release 보존·임시4 UID/RV 정리다. 관련348수집/call/통과·전체0·제품/TEST 코드0·재build/import/새 dump0다. **완료 image 공급·같은 DB 전환을 다음 작업으로 반복하지 않는다.**

**다음 실제 순서:** 원래 key/epoch/target·reader 신원/현재성→공식 API-only prepare/inspect→전용 immutable 접근 Secret CREATE/원래 API CAS→native verify→중앙 reader/provider·실제 LWS/StatefulSet/Pod UID chain·같은 설치 공식 사용자 API/CLI 요청/승인/발급/조회·비소유자/CA/주소/UID 변경 거절·철회·제품 재시작이다. 공유 Secret/worker3개에 새 접근 키를 공급하지 않는다. 원래 Unknown은 보존하고 새 tenant/source/SQL/timeout으로 우회하지 않는다.

P1 원래 source-S1/독립 물리 증거/GPU/LWS 비영 중앙 정산·다중노드, P3 고정 규모/동시/in-flight 장애·key/epoch 회수·외부 custody/RPO-RTO·최종 안정 전체 회귀와 첫 배포판/RC는 남는다. Ready/404/Pod 종료/관측 누락/합성 fixture는 물리 반환이나 fence 권위가 아니다.

## v0.829 후속 이력 — 보정 image 실제 반입/CPU 수용·같은 pilot062→064 잔여

[실제 범위·보존·명령/다음 개발·시험](../../design/pilot-schema064-image.md) · [검증](../../evidence/pilot-schema064-image-2026-10-22.json).

보정875 image의 local 검증/기존36 보존·실제 TLS→containerd ref/content→같은 ID CPU smoke exit0를 수용했다. 임시5개 원래 UID/RV 정리/별도 부재·제품4 UID/spec/Ready/옛 ref 보존이다. 관련399수집/call/통과·전체0·소스3974 고정/fixture 종료·제품/TEST 변경0이다. 기존 제품·DB·제품 Secret·Unknown·DB35 변경·접촉0이며 live schema 재조회0·마지막 실제062/867과 후보064/875를 구분한다.

**다음 실제 순서:** 완료 image 공급은 반복하지 않는다. 현재 source/backup freshness·owner/분리5역할·쓰기 영향/원복·기존 승인 대조→보정 image의 공식 migrate/원래 bootstrap 필요 시 멱등 재생/check로 **같은 pilot062→064** 수용→Secret/제품4 CAS rollout/역할 보존→공식 API-only 공급의 실제 immutable Secret/API CAS/native verify→중앙 reader/provider·실제 LWS chain·같은 설치 API/CLI 사용자 요청/승인/발급/조회/거절/철회·제품 재시작이다. 새 namespace/tenant/DB bootstrap으로 기존 Unknown을 우회하지 않는다. P1 원래 S1/독립 물리 증거/GPU/LWS 비영 정산·다중노드, P3 고정 장애·key/epoch 회수·custody/RPO-RTO·최종 안정 전체 회귀와 첫 배포판은 남는다.

## v0.829 후속 이력 — 초기 API 공급 구현 수용·보정 image/같은 pilot 실제 전환 잔여

[구현·공식 명령·경계·다음 개발/시험](../../design/pilot-access-supply.md) · [검증](../../evidence/pilot-access-supply-2026-10-22.json).

기존 설치의 prepare/inspect/apply/verify를 구현했다. 전용 immutable 접근 Secret1개+원래 API CAS만 쓰며 공유 Secret/worker3개/DB/RBAC/host/Unknown은 변경하지 않는다. DB/TLS/release 원본 유지·access-only 조각 병합·기존 CREATE 이력/내구 CAS intent/hash-chain·현재 권한/UID/spec·응답 유실/변조/중단·새 process 재시작이다. 관련511수집/call/통과(신규39)·전체0·정적7·기존wheel7/875payload·새 offline CLI27/import40이다. 실제 native-response는 합성이며 운영 CREATE/CAS는 아직 미실행이다.

실제 RO7명령은 현재 endpoint/CA·주체/제품 UID·Ready 노드2/제품4·image ref5947e17·full mount4를 확인했다. live Secret/DB/exec/schema·image content 재검증/운영 변경0·DB35 접촉0이다. 기존 worker full mount에 키를 먼저 넣지 않도록 **공유 Secret 무변경·전용 API Secret**으로 직전 적용 제안을 대체했다.

**다음 구현·시험 순서:** 같은 pilot 보정875 image 공급·전환 시점 backup 보호/쓰기 영향/원복·기존 승인 대조→실제062→064 owner/check·역할 보존→공식 초기 access CREATE/API CAS/native verify→중앙 provider/epoch·실제 LWS chain·같은 설치 API/CLI 요청/승인/발급/조회/거절/철회/제품 재시작이다. 완료 operator/준비/backup/reader 인증 반복0이다. P1 실제 원래 source-S1/독립 물리 증거/GPU/비영 중앙 정산·다중노드, P3 고정 장애/외부 key·epoch 회수·custody/RPO-RTO·최종 안정 전체 회귀·첫 배포판/RC는 남는다. fixture/404/Pod 종료/ACK·새 tenant/source/SQL/timeout Unknown 우회0이다.

## v0.829 후속 이력 — 중앙 reader 준비 수용·설치된 Secret/API의 초기 CAS 공급 잔여

[계약·검증 경계·다음 개발/시험](../../design/pilot-serving-access-inputs.md) · [검증](../../evidence/pilot-serving-access-inputs-2026-10-22.json).

`restricted-serving-reader-v1`의 공식 API-only 준비를 기존 provider factory에 연결했다. 키/epoch/target·원래 bootstrap/DB/TLS/OIDC 보존·발행 중 drift/경쟁/중단·기존 CAS 요청 보존과 LOCAL API3회 재구성/철회 거절을 수용했다. 최종467수집/call/통과(신규24)·전체0·정적7·기존wheel7/875payload·새 offline CLI27/import40이다. 합성 LWS graph·새 /tmp DB/LOCAL TLS이며 실제 Secret/API rollout·중앙 활성화/LWS/GPU 수용은 아니다. DB35/실제 DB·host/Unknown 접촉·변경0이다.

**다음 구현·시험:** 기존 설치 초기 access CAS를 현재 주체/UID/resourceVersion·원래 이력/updater로 연결한다. worker3개 full mount가 남으면 공유 Secret에 접근 키를 먼저 넣지 말고 역할별 projection 선행·API만5/선택7파일을 받는 순서를 검증한다. 키/DB/TLS/catalog 보존·응답 유실 replay·drift/foreign·경쟁/중단/재시작이 필수다. 이어 같은 pilot 보정 image 공급·전환 시점 보호/영향/기존 승인 대조→062→064 owner/check·같은 설치 provider/실제 LWS chain·공식 API/CLI 발급/조회/거절/철회·제품 재시작이다. 완료 준비·backup·reader 인증 반복0이다.

P1 원래 source-S1/독립 물리 증거/GPU/LWS 비영 중앙 정산·지원 다중노드, P3 고정 동시/in-flight 장애·외부 custody/실제 RPO-RTO·최종 안정 전체 회귀는 남는다. fixture/404/Pod 종료/ACK·새 agent/source/tenant로 Unknown을 해제하지 않는다. 첫 배포판/RC 미완료다.

## v0.829 후속 이력 — owner/이전 import 보정 수용·같은 pilot 적용과 중앙 reader 공급 잔여

[계약·실패/경쟁/재시작·다음 개발/시험](../../design/pilot-migration-owner.md) · [검증](../../evidence/pilot-migration-owner-2026-10-22.json).

owner 거절 전 DDL 진행 결함과 이전062에 현재 전용 import를 요구하던 문제를 보정했다. 기존 단일 잠금/회계·SQL 재사용·현재40개/이전 고정39개·prefix 재개를 유지한다. 최종359수집/call/통과·전체0·실제 offline 공식062→064/역할5/TLS72·동시 migrate2·Credit 중복0/계획 DB 재시작을 수용했다. 같은 pilot의 실제 migration/rollout은 이번 미실행이며 최신 backup 수용을 지우거나 과거 소스 통과를 새 소스로 채택하지 않는다.

**다음 개발·시험:** 보정 wheel 실제 image 공급·전환 시점 현재성/backup·쓰기 영향/원복·기존 승인 대조→같은 pilot062→064 owner migrate/check·역할 보존이다. 독립 로컬 착수점은 공식 `pilot_api_access_inputs.prepare`의 기존 `restricted-reader-v1` 한정을 중앙 LWS `restricted-serving-reader-v1` 준비로 연결하는 것이다. 원래 키/epoch·현재 namespace/신원·CAS/실패/재시작을 유지한 뒤 같은 설치 중앙 provider·사용자 요청/승인/발급/조회/거절/철회·제품 재시작을 검증한다.

P1 실제 LWS root UID chain/사용자 실행·원래 source-S1/Raw/archive/headACK/현재성·독립 물리 증거/GPU/LWS 비영 중앙 정산·지원 다중노드와 P3 고정 동시/in-flight 장애·외부 custody/실제 RPO-RTO·최종 안정 전체 회귀는 남는다. 실제 cluster/DB/host/Unknown/DB35 접촉·변경0·완료 backup/보정 반복·가짜 agent/source/tenant 우회0·첫 배포판/RC 미완료다.

## v0.829 후속 이력 — 최신 실제062 data-only 수집/복원 수용·운영 전환은 잔여

[실제 범위·실패/복구·보존·다음 개발/시험](../../design/pilot-current062-backup-restore.md) · [검증](../../evidence/pilot-current062-backup-restore-2026-10-22.json).

이번 수용: 승인된 실제 READ ONLY 동일 snapshot dump1,389,834bytes→새 /tmp 복원062/migration62·149지문(sequence6)·원장/Credit/Unknown·계획 fixture 재시작 일치다. 전달 실패의 부분2파일을 보존하고 같은 승인 목적지의 새 출력·기존 unprivileged SSH·verify-full TLS로 완료했다. 관련53수집/call/통과·전체0·원본 DB/PVC/worker/Unknown/host/RBAC 변경0·DB35 접촉0이다. 이 data-only 보호를 미완료로 반복하지 않으며 owner/ACL·외부 custody/RPO-RTO/운영 복구 활성화 수용으로 확대하지 않는다.

**다음 구현·시험 순서:** 전환 시점 source/backup freshness·쓰기 영향/원복 접근·해당 승인 대조→같은 pilot062→064 DB-owner migrate/check·역할 보존→공식 API-only 접근 파일 공급/CAS→중앙 provider/epoch·같은 설치 공식 사용자 요청/승인/발급/조회/거절/철회·제품 재시작이다. 이번 백업 승인 자체는 운영 DDL·worker 정지·rollout 허가가 아니다. P1 실제 LWS root UID chain/사용자 실행·원래 source-S1/Raw/archive/headACK/현재성·독립 물리 증거/GPU/비영 중앙 정산·지원 다중노드, P3 고정 동시/in-flight 장애·외부 custody/실제 RPO-RTO·최종 안정 전체 회귀가 남는다. 선택 기능 추가·Unknown SQL/timeout/새 source-tenant 우회0·첫 배포판/RC 미완료다.

## v0.829 후속 이력 — 동일 snapshot 수집 구현 완료·실제062 보호/적용은 잔여

[계약·실행·실제 한계·다음 개발/시험](../../design/database-backup-capture.md) · [검증](../../evidence/database-backup-capture-2026-10-22.json).

공식 `capture-database-backup`/`verify-database-backup`과 기존 recovery journey를 같은 exported MVCC snapshot에 연결했다. 기존 snapshot·원장/Credit/balance/risk 검사를 재사용하고 새 회계/권위/SQL은 없다. 명시062/current064만 허용·source/CA/도구 drift 거절·새 private 출력5파일/최종 manifest·동시 한 winner·불완전 출력 보존/비재시도다. sequence 전후 차이는 거절하지만 동결/실제 복원 일치·WAL/RPO로 추정하지 않는다.

별도 새 offline 설치의 공식 recovery verifier도 exit0·역할5/schema064/LOCAL TLS36·같은 수집→기존 custody/quarantine→실제 격리 restore/재시작 일치·복구 단계 회계 변경0이었다. 외부 anchor/journal/ENOSPC는 합성이다. Ubuntu client/libpq16.15 두 archive는 keyring→cached InRelease→Packages→deb→native 파일3개를 대조해 /tmp에만 사용·패키지 설치0이다. 번들 도구의 TLS 미지원 때문에 TLS를 끄지 않았다.

이번 actual cluster/API/live DB 재조회·새 민감 dump·실행 host/GPU/Unknown/rollout0이다. 개발 호스트의 공개 APT 자료/임시 도구 검증과 실제 pilot 수용을 구별한다. 기존 거절된 민감 목적지 export는 재시도/우회하지 않았다. 마지막 실제062/image5947e17/867과 개발064/875·LOCAL 테스트를 구별하며 actual custody/RPO-RTO/운영 복구 활성화는 미수용이다.

최종 관련10파일 **176수집/176 call/176통과**(신규31·기존145)·528phase·JUnit377.582초·실패/오류/skip0·경고2·원래 pytest/driver exit0이다. source3959 전후 동일·새 `/tmp/g95t.IoiDcrub` fixture 종료 pidfile0을 확인했다. 전체 프로젝트 수집/실행0·후보/실패 합산0·정적8 exit0·875payload/서버wheel1+기존6·새 offline 제품7/의존31/CLI27/import40·SQL001..064/lock/원본11/동결45/도구161/직전72·감사396 보존이다.

**다음 개발·시험:** 승인된 민감 목적지의 최신 실제062 수집→별도 새 /tmp 실제 restore·같은 snapshot의 원장/Credit/Unknown 비교·복구 보호→같은 pilot 실제062→064 owner migrate/check·공식 API-only 공급/CAS·중앙 provider/epoch·같은 설치 공식 사용자 요청/승인/발급/조회·거절/철회·제품 재시작이다. source062 snapshot은 기존 명시 upgrade 검증으로 다루고 current064 custody/quarantine 입력으로 가장하지 않는다. 실제 LWS root UID chain/실행, P1 원래 source-S1/독립 물리 증거/GPU/LWS 비영 중앙 정산·다중노드와 P3 고정 동시/in-flight 장애/외부 custody/RPO-RTO·최종 안정 전체 회귀는 남는다. 완료 reader 공급/인증·OS/과거 archive 복원 반복·DB35/Unknown/새 source-tenant/timeout 우회0·**첫 배포판/RC 미완료**다.

## v0.829 후속 이력 — reader 실제 인증/빈 목록 수용·다음은 같은 설치 연결

[계약·실제 결과·한계·다음 개발/시험](../../design/serving-reader-native-probe.md) · [검증](../../evidence/serving-reader-native-probe-2026-10-22.json).

전용 reader의 실제 native bearer 인증을 공식 probe 두 process로 검증했다. SSR4·SSAR136(각 round 허용5/거절29)·namespace GET8·bounded LIST4가 통과했고, 원래 공급 UID5개/정확 권한·11event/head는 유지됐다. TokenRequest1회/600초 probe 자격은 private 파일에만 공급한 뒤 파일을 제거했다(서버 철회/실제 만료 검증 주장은 없음). 목록은 StatefulSet0/Pod0, 별도 operator의 원래 이름 LWS GET도 부재다. 실제 금지 API 요청/모든 권한·LWS UID chain·중앙 provider 활성화/사용자 여정은 아직 미수용이다.

제품 Deployment4 UID/image ref/Ready 보존·DB/Secret/기존 workload/host/GPU/Unknown/회계 변경0·live schema/이미지 payload/중앙 binding 재조회0·마지막 실제062/image5947e17/867이다. 부재나 probe 성공을 GPU 반환/fence/Unknown 해제로 해석하지 않는다.

최종 관련7파일 **201수집/201 call/201통과**(신규22·기존179)·603phase·JUnit249.990초·실패/오류/skip0·경고2·원래 pytest/driver exit0이다. source3955 전후 동일·새 `/tmp/g94t.69fQyova` fixture 종료 pidfile0을 확인했다. 전체 프로젝트 수집/실행0·후보22 합산0·정적7 exit0·874payload/기존wheel7 SHA 재사용·재빌드0·보호 SQL001..064/lock/원본11/동결45/직전117·감사72 보존이다.

**다음 개발·시험:** 최신 backup 목적지 권한/custody·동일 시점 복구 보호→같은 pilot 실제062→064 owner migrate/check→공식 API-only 공급/CAS→중앙 provider/epoch·같은 설치 공식 API/CLI 요청/승인/발급/실조회·비소유자/CA/주소/UID 변경 거절/철회·제품 재시작이다. 실제 LWS root UID chain/사용자 실행도 필요하다. 기존 dump 거절 재시도/우회·완료 reader 공급/인증/OS/과거 archive 복원 반복0이다. P1 원래 source-S1/독립 물리 증거/GPU/LWS 비영 중앙 정산·다중노드와 P3 고정 동시/in-flight 장애/custody/RPO-RTO·최종 안정 전체 회귀는 남는다. DB35/Unknown 우회0·**첫 배포판/RC 미완료**다.

## v0.829 후속 이력 — reader 공급 완료·다음은 실제 제한 자격 인증

[계약·운영·실제 경계·다음 개발/시험](../../design/serving-reader-supply.md) · [검증](../../evidence/serving-reader-supply-2026-10-22.json).

공식 create-only 공급으로 전용 ServiceAccount/Role/RoleBinding/ClusterRole/ClusterRoleBinding **5개를 실제 생성·보존**했다. 기존 installer의 현재 권한/대상·불변 CREATE 이력/잠금을 재사용하고, 재실행 새 intent0·원래 UID/head를 확인했다. 선택 SubjectAccessReview34는 허용5/거절29 모두 일치했다. 토큰 발급/reader 인증·SSR/SSAR/모든 권한·실제 금지 요청 수용은 아니다. 제품 Deployment4의 UID/image ref/Ready 보존·DB/Secret/기존 workload/host/GPU/Unknown/회계 변경0이며 live schema/이미지 payload 재조회0·마지막 실제062/image5947e17/867이다.

관련6파일 **179수집/179실행/179통과**(신규44·기존135)·537phase·252.118초·실패/오류/skip0·경고2·원래 pytest/driver exit0다. 전체 수집/실행0·후보41/3/107 합산0·정적8 exit0·874payload/서버wheel1+기존6·SQL001..064/lock/원본11/동결45/직전90·감사117 보존이다.

**다음 개발·시험:** 설치 완료 RBAC를 반복하지 않고 실제 SA UID·native endpoint/CA 결속→제한 토큰 공급·현재 신원/SSR+SSAR 검증을 독립 진행한다. 최신 민감 backup 목적지 권한/custody·동일 시점 복구 보호 후 실제062→064 owner migrate/check·공식 API-only 공급/CAS·같은 설치 공식 API/CLI 요청/승인/발급/조회/거절/철회·재시작을 수용한다. 기존 dump 거절 재시도/우회0이다. P1 원래 source-S1/GPU/LWS 비영 중앙 정산·다중노드, P3 고정 동시/in-flight 장애/custody/RPO-RTO·최종 안정 전체 회귀는 남는다. DB35/Unknown 우회0·**첫 배포판/RC 미완료**다.

## v0.829 후속 이력 — 공식 설치062→064 전환 수용·다음은 live 보호/적용

[구현·실제 경계](../../design/installed-pilot-upgrade.md) · [검증](../../evidence/installed-pilot-upgrade-2026-10-22.json).

공식 verifier에 이전062 wheel set의 명시 upgrade journey를 연결했고 두 설치물의 실제 CLI로 새 /tmp DB·분리역할5/경쟁2/기존 bootstrap·Credit 재생 중복0/구버전 check 거절/DB 재시작을 수용했다. 잠금 밖 역할 provisioning red1은 기존 migration 잠금으로 보정했다. 관련10파일226수집/call/통과·신규36/678phase/exit0·전체0·별도 installed CLI1회/정적8·874payload/서버wheel1+기존6·보호 자료 보존이다. 이번 actual 재조회/DB/host/rollout/새 dump0·마지막 실제062다. managed DB·실제 GPU/비영 정산/activation 수용은 아니다.

**다음 필수 티켓:** 최신 backup/custody·동일 시점 복구 보호 후 같은 pilot 실제062→064 DB-owner migrate/check·API-only 공급/공식 CAS, 전용 reader 신원/권한·실제 LWS/StatefulSet/Pod UID chain·공식 API/CLI 요청/승인/발급/실조회/거절/철회·재시작이다. 기존 민감 dump 목적지 거절을 우회/재시도하지 않는다. P1 원래 source-S1/GPU/LWS 비영 중앙 정산·지원 다중노드와 P3 고정 규모/동시·in-flight 장애·외부 custody/RPO-RTO·최종 안정 전체 회귀도 남는다. 완료 archive/같은 승인 반복·DB35/Unknown/새 source-tenant/SQL/timeout 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 기존 archive062→064 보존 수용·다음은 live 전환/여정

[구현·실제 경계](../../design/restore-database-upgrade.md) · [검증](../../evidence/restore-database-upgrade-062-2026-10-22.json).

명시062 복원 프로필을 기존053 도구에 연결했고, 실제 과거 백업을 새 /tmp DB에서064로 전환해 journal 외148지문·원장/Credit/Unknown·동시 migration/재실행/재시작을 검증했다. 관련9파일135수집/call/통과·신규22/405phase/exit0·전체0·874payload/서버wheel1+기존6/offline CLI27·보호 자료 보존이다. 현재 실제 RO11명령의 주체/UID/boot·제품Ready4/image5947e17은 일치했다. 운영 DB/Secret/exec/DDL/rollout0·live schema 재조회0·마지막 실제062다. 과거 archive라 최신 backup/복구 일치·분리 역할/activation/GPU/비영 정산 수용이 아니다.

**다음 P2/P3 선행 티켓:** 최신 backup 목적지/custody·동일 시점 복구 보호 후 같은 pilot의 실제062→064 DB-owner migrate/check·API-only 공급/공식 CAS, 전용 reader 신원/권한·실제 LWS/StatefulSet/Pod UID chain·공식 API/CLI 요청/승인/발급/실조회/거절/철회·재시작이다. 새 민감 dump 목적지의 기존 자동 보안 거절은 우회/재시도하지 않는다. **P1/P3 필수 잔여:** 원래 적격 source-S1/GPU/LWS 비영 중앙 정산·지원 다중노드, 고정 규모/동시·in-flight 장애·외부 custody/RPO-RTO·최종 안정 전체 회귀다. 완료 archive 전환/같은 클러스터 승인 반복·DB35/Unknown/새 source-tenant/SQL/timeout 우회0·첫 배포판/RC 미완료다.

## v0.829 후속 이력 — 중앙 LWS native reader 로컬 완료·다음은 동일 pilot 수용

[구현·운영·경계](../../design/serving-access-reader.md) · [검증](../../evidence/serving-access-reader-2026-10-22.json).

P2의 중앙 target→전용 reader/현재 UID chain→기존 provider/세션/단기 자격/native gateway 로컬 구현을 완료했다. 실제 loopback TLS/API/CLI/kubectl·process 재시작/철회·epoch/CAS·기존 접근/설치/복구/역할/watch를 관련31파일1038수집/call/통과(신규35)로 검증했다. 전체 수집/실행0·개발064/874payload·wheel2+기존5/offline CLI27·보호 자료 보존이다. 미설치 RBAC5/SSAR34는 실제 grant/금지 요청/할당·fence 권위가 아니다. 마지막실제062/image5947e17/867 보존·실제 조회/DDL/RBAC/rollout0이다.

**다음 P2 실제 티켓:** 현재 주체/대상 UID·환경·기존 승인과 민감 backup 목적지 상태를 대조한다. 실제062→064 전환/복구·owner migrate/check·API-only 공급/CAS→전용 신원/권한·실제 LWS/StatefulSet/Pod chain·동일 설치 공식 API/CLI 요청/승인/발급/실조회/비소유자·주소/CA·교체 거절/철회·재시작을 수용한다. 한 provider의 명시 group pin을 모든 project의 실제 수용으로 확대하지 않는다. **P1/P3 필수:** 적격 원래 복구 또는 구체 공유 물리 위험 분리 경계의 원래 source-S1/GPU/LWS 비영 중앙 정산·지원 다중노드, 고정 규모·동시/in-flight 장애·최신 backup/custody/복구·RPO-RTO·최종 안정 전체 회귀다. 같은 승인/완료 작업 반복·새 tenant/source/SQL/timeout Unknown 우회0·DB35 보존·첫 배포판 미완료다.

## v0.829 후속 이력 — 중앙 LWS 승인/기록 target 완료·다음은 native reader

[구현·운영·경계](../../design/serving-access-targets.md) · [검증](../../evidence/serving-access-targets-2026-10-22.json).

P2 중앙 target의 독립 로컬 구현은 완료했다. 기존 승인·권한 재검사/CAS/멱등/감사·local probe에 group/attempt/LWS/namespace UID를 연결하고 SQL063의 배타적 대상·불변 pin을 적용했다. 기록된 receipt/최신 Pod 목록만 투영하며 가짜 agent/source·회계기·Job/rank·실시간 존재/반환 추정0이다. legacy native session은 중앙 대상503·**실제 LWS reader/gateway 여정은 미완료**다. 관련21파일790수집/call/통과·신규31/2370phase/exit0·전체0·871payload/offline CLI27/보호 자료 보존이다. 개발063과 마지막실제062/image5947e17/867을 구별하며 이번 실제 조회/DDL/rollout0이다.

**다음 P2:** 전용 GET-only 신원의 LWS/StatefulSet/Pod 현재 UID chain·reader/provider·DB session/native gateway→같은 설치 공식 API/CLI 요청/승인/발급/실제 조회/비소유자·주소/CA·UID 교체 거절/철회·재시작이다. 쓰기 route 신원·합성 reader를 대체 수용하지 않는다. 실제063 설치 전 기존 승인·대상/UID/영향과 DB-owner migrate/check를 검증한다. **남은 필수 P1/P3:** 적격 원래 복구 또는 구체 공유 물리 위험 분리 경계의 원래 source-S1/GPU/LWS 비영 중앙 정산·지원 다중노드, 최신 백업/custody·고정 동시/in-flight 장애/RPO-RTO·최종 안정 전체 회귀다. 기존 승인/완료 작업 반복·DB35/Unknown/새 tenant-source 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — API 접근 공급 완료·다음은 LWS 제한 target 연결

[구현·운영·경계](../../design/pilot-api-access-inputs.md) · [검증](../../evidence/pilot-api-access-inputs-2026-10-22.json).

기존 bundle/bootstrap/DB/TLS/OIDC 신원을 보존한 접근 입력 사본·runtime 역할별 Secret.items·legacy/새 projection rollout 보존을 구현했다. 관리자 Job full mount는 기존대로이고 worker runtime에 API 키/접근 파일/다른 역할 DSN을 주지 않는다. 스크립트4/신규TEST1·관련8파일463수집/call/통과(신규41)·1389phase/exit0·전체0,3929파일 고정·runtime868/기존wheel7·보호 자료/직전114/감사56을 확인했다. 후보·초기 sandbox 실패 합산0·실제 공급/키·agent·RBAC/host/GPU/DB/rollout0이다.

**다음 P2:** agent-backed Job/Pod 접근 계약과 agent 없는 중앙 LWS graph의 제한 target 연결→같은 설치의 공급/CAS·전용 reader 현재 신원/GET-only 권한→공식 API/CLI 요청/승인/발급·조회/비소유자·주소/CA 변조 거절/철회·재시작이다. 가짜 agent/source 생성이나 설치된 namespace에 준비 사본 재설치로 우회하지 않는다. P1 실제 S1/GPU/LWS 비영 정산·다중노드, P3 최신 백업/외부 custody·고정 장애/RPO-RTO·최종 안정 전수도 남는다. 기존 승인/완료 작업 반복·DB35/Unknown 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — P2 pilot gateway의 API TLS 결속 보정 완료

[구현·실제 한계·다음 작업](../../design/pilot-access-gateway-tls.md) · [검증](../../evidence/pilot-access-gateway-tls-2026-10-22.json).

실제 pilot은 접근 issuer/reader/gateway 미구성이고 실제 GET3회에서 해당 project inventory scope 항목0이다. 별도 같은 API TLS의 LOCAL 설정까지 거절하던 loader를 보정했고 API cert SHA/키/listener port 결속·정규 HTTPS origin·API-only projection·현재 세션/소유자/철회·CLI exact server/CA 검증을 유지했다. 최종 관련334수집/실행/통과(신규46)/1002phase/exit0·전체0, wheel3 재빌드/4재사용·전체868/의존31/CLI27이다. TEST 합성 권한과 LOCAL TLS는 실제 restricted cluster access/GPU/정산 수용이 아니다. 현재 실제 image5947e17/867·Secret/키/RBAC/host/DB·Unknown은 변경0이다.

**다음 P2:** 먼저 기존 serving scope/실행 graph와 agent 기반 접근 경계의 결속을 확인하며 가짜 agent나 새 source로 항목0을 채우지 않는다. 공식 Kubernetes bundle/materializer에 API-only 접근 입력·기존 TLS/gateway/issuer/reader를 연결하고 worker에는 private 접근 키를 공급하지 않는다. 실제 사용자 실행의 scope/source/attempt와 제한 접근 target·전용 GET-only reader의 current 신원/권한을 확인한 뒤 같은 설치의 공식 API/CLI 요청·승인·소유자 발급/조회·비소유자/주소·CA 변조 거절·철회/재시작을 검증한다. 쓰기 route identity를 reader로 대신하지 않으며 필요한 권한/키/대상 변경은 구체 기존 승인 대조 후 수행한다.

P1-O3/R2-A의 적격 원래 복구 또는 구체 공유 물리 위험 분리·현재 scope→동일 원래 live frame source-S1/Raw/archive/headACK·유실/재시작→같은 사용자 실제 GPU/LWS 비영 정산·지원 다중노드, 동일P2 실행 여정과 P3 최신 dump 목적지 승인/동일 시점 복원·외부 custody·고정 동시/in-flight 장애/RPO-RTO·최종 안정 source 전수는 남는다. 기존 archive 복원/rollback/공급/OS/ALL/같은 승인 반복·DB35/Unknown 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 기존 승인 실제 백업의 격리 복원·현재성 한계 확인

[실제 복구 범위·절차](../../design/pilot-authority-default.md#후속-기존-승인-백업의-실제-데이터-격리-복원) · [검증](../../evidence/pilot-existing-backup-restore-2026-10-22.json).

기존 private719449byte archive를 새 /tmp PG에만 실제 복원했다. schema062/149지문·원장/Credit/Unknown 보존, 계획 재시작·손상 헤더 거절 뒤 동일 hash·fixture 정상 종료를 확인했다. 실제 원본 READ ONLY snapshot2개의149지문은 같고 제품Ready4/PG UID·PVC·비release/OIDC도 유지했다. 임시 감사 UID4 정리·독립 부재다. 관련5파일56수집/실행/통과·168 phase/exit0·전체0·생산/TEST/SQL0이다. 합성 TEST의 populated graph를 실제 비영 정산으로 취급하지 않는다.

**독립 P3 잔여:** 현재 DB의 새 private dump 목적지가 자동 보안 검토에서 별도 명시 승인 대상으로 거절돼 새 dump는0이다. 기존 승인 archive는 현재 source 등록/감사/멱등성6개 지문과 달라 최신 백업으로 수용하지 않는다. 새 목적지 명시 승인 후 같은 source UID의 READ ONLY dump→별도 새 /tmp restore→동일 시점149지문/원장/Credit/Unknown 일치와 외부 archive/spool·키/epoch/cursor/TLS/OIDC custody를 검증한다. 기존 archive 원복·임의 role/ACL 생성/activation·DB35 접촉0이다. RPO/RTO·provider WAL/PITR/서비스 복구는 이번 미수용이다.

**P1-O3/R2-A 및 첫 배포판 잔여:** 적격 원래 복구 또는 구체 공유 물리 위험 분리·현재 scope→같은 원래 live frame의 source-S1/Raw/archive/headACK·유실/재시작→같은 사용자 실제 GPU/LWS 비영 정산·지원 다중노드, 동일P2 공식 사용자/제한 자격/복구와 고정P3 동시/in-flight 장애/최종 안정 source 전수다. 완료 image 공급/rollback/idle worker/기존 archive 복원·OS/ALL/동일 승인 반복과 새 source-tenant/SQL/timeout Unknown 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — 기존 CAS rollback/replay·idle worker 교체 보존 완료

[절차·실제 한계](../../design/pilot-authority-default.md#후속-실제-rollback과-worker-pod-교체-보존) · [검증](../../evidence/pilot-rollback-restart-2026-10-22.json).

기존 cache2/ref-content와 현재 권한으로 rollback→재적용 dry-run10/CAS10·각 Ready4, 동일 요청 replay 쓰기0을 수용했다. 진행 명령0 관측 조건의 control-worker Pod3개 교체·동일 Deployment/ReplicaSet/new UID Ready/API Pod 불변, 역할12/API64·Unknown/held180/차단 보존과4회 READ ONLY DB snapshot의143table/6sequence·원장/Credit/state hash 동일을 확인했다. 임시 감사 UID8 정리·독립 부재, 최종 authority image/Ready4를 유지했다. 제품 pytest/전체0·LOCAL private 보조조건6·생산/TEST/SQL0·제품867/보호 자료/직전435 봉인 보존·감사1317이다. in-flight crash/GPU fence/비영 사용·정산/RTO-SLA 수용이 아니다.

**다음 독립 P3:** 동일 managed DB 민감 backup/private 목적지 범위 대조→새 /tmp PostgreSQL 격리 restore·원장/Credit/Unknown/외부 source/자격·격리/RPO-RTO를 확인한다. live DB 중단·migrate·복구 activation을 선행하지 않는다. **P1-O3/R2-A:** 적격 원래 복구 또는 구체 공유 물리 위험 분리·현재 scope→동일 원래 frame source-S1/Raw/archive/headACK·유실/재시작→같은 사용자 실제 GPU/LWS 비영 정산·다중노드, 동일P2 공식 사용자/자격/복구와 고정P3 동시/실행 중 장애/최종 전수는 남는다. 완료 rollback/공급/준비/OS/ALL·같은 승인 반복/새 source-tenant 우회0·DB35 보존·첫 배포판 미완료다.

## v0.829 후속 이력 — 실제 공급·공식 CAS 배포·역할/설치 검사 수용

[범위·잔여](../../design/pilot-authority-default.md#후속-실제-반입과-공식-cas-배포-수용) · [검증](../../evidence/pilot-authority-rollout-2026-10-22.json).

새 image `local-v0829-authority-5947e17`을 기존 승인 TLS/원래 import Pod exit0/ref-content/CPU smoke로 수용했다. server dry-run5·공식 CAS replace5·제품 Ready4/컨테이너7/restart0·기존 UID/비release/OIDC 보존, 실제 runtime4개의 DSN 격리/설치된 기본값/읽기 전용 role-schema062와 공식 CLI 관리 Job의5역할/exit0를 확인했다. 전후 API GET32의 원래 Unknown/held180/charged0/차단·quota/group/event·사용/관측/정산 공백은 `as_of` 외 동일하다. 임시 원래 UID7개 정리·독립 부재 확인 완료다. 생산/TEST/SQL 변경0·이번 pytest/전체0·직전350 합산0·제품867/DB35/보호 자료/직전207 봉인 보존·감사435다. root README만 source 인덱스의 문서1개로 갱신한다.

**다음 독립 P2/P3 검증:** 같은 설치의 기존 공식 CAS rollback→재적용과 worker 재시작에서 역할/설정·Unknown/원장/Credit 보존을 확인한다. **P1-O3/R2-A:** 적격 원래 복구 또는 구체 공유 물리 위험 분리·현재 scope→동일 원래 live frame의 source-S1/Raw/archive/headACK·유실/재시작→같은 사용자 실제 GPU/LWS 비영 정산/지원 다중노드가 남는다. 동일P2 공식 사용자 여정·격리 복구, 고정P3 동시/DB-worker 장애/backup/RPO-RTO·최종 안정 source 전수는 아직 별도 미완료다. 완료 공급/OS/ALL/키/준비·같은 승인·새 자료 없는 journal 탐색 반복과 Unknown/DB35 우회0·첫 배포판 미완료다.

## v0.829 후속 이력 — offline 이미지 검증 완료·다음은 독립 실제 공급

[범위·미완료](../../design/pilot-authority-default.md#후속-offline-이미지와-양-노드-보존-journal-확인) · [검증](../../evidence/pilot-authority-image-2026-10-22.json).

현재 source2107/제품867·wheel7의 새 offline image `local-v0829-authority-5947e17`를 완성했다. network none/pull false·전체 설치 payload/dependency31/CLI27·설치된 authority 기본값 검증·기존 image35 보존, 관련4파일350 수집/call/통과·1050 phase·20.87초·exit0다. 최초 runner 경로 setup315오류/35통과는 별도 보존한다. 생산/TEST 변경0·전체 수집/실행0·실제 반입/rollout/RC0이다.

같은 승인 두 노드의 보존 journal108/282행을 readonly로 확인했으나 원래 실행 UUID 일치0이다. 명시 제외 경로/외부 archive까지 부재로 주장하거나 현재 기록을 소급 서명하지 않는다. 새 source·host/DB/GPU/Unknown 변경0·보호 자료/직전114 봉인 보존·감사207이다.

**다음 P2 독립 공급:** 기존 승인 TLS 전송→workstation1 containerd import→ref/content/CPU smoke→기존 공식 Secret/제품4개 CAS rollout→실제 분리 DB 역할·설치 check/API/CLI/worker·UID/Unknown 보존을 수용한다. 이 작업은 P1 과거 복구를 기다릴 이유가 없다. **P1-O3/R2-A:** 적격 원래 복구 또는 구체 공유 물리 위험 분리·현재 scope→하나의 원래 live frame/source-S1/Raw/archive/headACK·유실/재시작→같은 사용자 실제 GPU/LWS 비영 정산/다중노드가 남는다. 구체 새 자료/상태 변화 없는 동일 journal 탐색·준비/OS/ALL·승인 반복0·DB35/Unknown 우회0·첫 배포판 미완료다. 이후 동일P2 사용자/복구→고정P3/RC·최종 안정 source 전수다.

## v0.829 후속 이력 — pilot authority 기본값 보정·원래 실행의 연결 증거 공백

[계약·실제 경계](../../design/pilot-authority-default.md) · [검증](../../evidence/pilot-authority-default-2026-10-22.json).

실제 GET16은 해당 group ApiAbsent/기존 UID·event9·publisher0/사용 보고 없음·link0/settlement0, Unknown6/held180·차단을 확인했다. 모든 노드 원문의 부재나 물리 반환 증거는 아니다. 현재 image829의 mount/원래 Secret은 이미 명시적 중앙 provider를 사용한다. 별도 LOCAL200 실패2에서 발견한 누락/null의 검증기 비활성화는 생산2/신규TEST1로 pilot 기본값을 기존 중앙 provider에 고정해 보정했다. local 호환·현재 권한/CAS/중앙 회계는 유지한다. 관련12파일210 수집/실행/통과·신규46·630 phase/exit0·정적5·서버 wheel1+기존6/전체867·새 offline CLI27, source2107/다른2104·보호 자료 보존·전체0다. 후보160/fixture 경로 실패1·초기 TEST 비UTC4는 별도 보존한다. 실제 설치 반영·S1/GPU/정산0이다.

**다음 P1-O3/R2-A/P2 개발·시험:** 단순 정산 재시도·새 source 생성으로 공백을 복구하지 않는다. 원래 적격 driver/end/fence·전체 FD-VMA/위임 수명에 의한 중앙 복구 또는 구체 공유 물리 위험 분리와 현재 scope가 필요하다. 하나의 원래 live frame에서 Begin/Ready→actual member Create/Start→동일 recorder source-S1/Raw/archive/headACK·응답 유실/재전송/재시작→같은 사용자 GPU/LWS 비영 정산/지원 다중노드→동일P2/P3/RC·최종 안정 전수다. 서버 보정의 실제 설치 반영은 남으며 node/native 코드가 바뀌지 않은 이번 변경으로 기존 node 준비/OS/ALL·같은 승인을 반복하지 않는다. DB35/Unknown 보존·**첫 배포판 미완료**다.

## v0.829 후속 이력 — current FIRST 준비와 전체 실제 기동 설정 결속 완료

[실제 경계·남은 차단](../../design/current-node-cohort.md#후속-새-current-prefix의-first-준비와-전체-설정-결속) · [검증](../../evidence/current-startup-binding-2026-10-22.json).

같은 승인으로 새 current867 경로의 공식 layout29/native-root1/CNI6를 준비했고 UID2개 정리·독립 RO30dir/6파일/기존 외부 key2 검증을 마쳤다. 실제 runtime/caller/kubelet·명시 infrastructure3·GPU mapping/기존 source revision3·원래 키/이미지로 full operator/resource/kubelet compiler가 통과했다. 별도 신원 재발급·native startup/S1/GPU/정산0·기존 host24/제품4+OIDC1/image829/원문 보존이다. source2106불변·생산/TEST 변경0·관련4파일110 수집/실행/통과·330 phase·17.25초·exit0·정적4·전체0다.

현재 GET9(`2026-10-21T21:09:06.593580Z`)의 만료 Ready5와 Unknown6/held180·charged0·차단·quota6범위2/2는 기동 설정과 별도 문제다. 준비 완료를 admission 허가로 표시하지 않는다.

**다음 개발·시험 P1-O3/R2-A:** 완료 FIRST/layout/CNI/설치·OS/ALL·같은 승인/닫힌 owner 검증을 반복하지 않는다. 적격 원래 driver/end/fence·전체 FD-VMA/위임 수명의 중앙 복구 또는 구체 공유 위험 분리와 현재 scope→한 원래 live frame의 signed Begin/Ready·실제 member Create/Start→동일 recorder source-S1/Raw/archive/headACK·응답 유실/재전송/재시작→같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드→동일P2/P3/RC·최종 안정 source 전수를 수용한다. SQL/timeout/새 source/project/tenant로 Unknown을 우회하지 않고 DB35 보존·**첫 배포판 미완료**다.

## v0.829 후속 이력 — current 전체 node cohort 수용·새 기동 대상 고정

[원인·실제 경계](../../design/current-node-cohort.md) · [검증](../../evidence/current-node-cohort-2026-10-22.json).

legacy770의 필수 모듈 부재와 보존867/current manifest의12파일 차이를 구분했다. source2106불변·생산/TEST 변경0으로 전체 wheel7/867·두 architecture ELF6/capsule2를 만들었고 관련226/678 phase/exit0·최종 정적4다. 실제 Spark의 새 prefix `runtime-pilot-b4f91b5603e8eedac9b49d45e8834530` FIRST 설치·원래 UID2개 정리·독립 전체 hash/import9·ARM CPU smoke를 확인했다. 기존 host24/제품4+OIDC1/키·원문·stage underlay 보존, image829 rollout·S1/GPU/정산0·전체0이다. 현재 GET9는 만료 Ready5/Unknown6/held180·차단을 확인했으며 초기 harness/timeout/정적 명령 실패는 별도 보존한다.

**다음 개발·시험 P1-O3/R2-A:** 새 current prefix의 필수 FIRST layout/native-root/CNI에 원래 source4/key2/외부 archive를 현재 재검사·결속한다(재발급0). 같은 원래 live FIRST current/custody·서명 Begin/Ready→actual member Create cut/Start current→source-S1/내구 Raw/archive/headACK·유실/재전송/재시작을 수용한다. 만료 scope/Unknown은 새 source/tenant/project로 우회하지 않는다. 적격 복구 또는 구체 물리 위험 분리·독립 driver/end/fence/전체 FD-VMA·같은 사용자 GPU/LWS 비영 정산/지원 다중노드→동일P2/P3/RC·최종 전수다. 완료 cohort/옛 prefix 공급·OS/ALL·같은 승인/닫힌 owner 반복0·DB35 보존·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 명시 기동 asset 선택 결속 보정·실제 입력 검증

[원인·범위](../../design/original-selected-asset-binding.md) · [검증](../../evidence/original-selected-asset-binding-2026-10-22.json).

공식 frame이 독립 key/image 선택을 무시하던2실패를 재현해 생산1/신규TEST1로 순수 binding·호출1개를 연결했다. 전체 compiler/current/native/journal/회계는 유지하며 관련242/신규21·726 phase/exit0·정적4다. 실제 현재 runtime/GPU mapping/명시 infrastructure3/kubelet resource-security 입력과 원래 key2·외부 사용자 이미지/현재 pause를 검증하고 최종 binder를 메모리 적용했다. 옛 파일이 존재하는 것을 확인했으며 외부 archive를 금지/재복사하지 않는다. 첫 readonly harness 문법 실패·후보 TEST 비교 오류는 별도 보존한다. host23/제품4+OIDC1/설치payload770/image829·보호 자료/옛 봉인 보존·host 쓰기0·전체0다.

**다음 개발·시험 P1-O3/R2-A:** 이 현재 operator/runtime/kubelet/source/키/layout/CNI/이미지를 같은 원래 live FIRST startup/서명 Begin/Ready→실제 member Create cut/Start current→동일 recorder source-S1/내구 Raw/archive/headACK·유실/재전송/재시작에 결속한다. 이번 actual 전체 native startup/S1/GPU/정산0이다. 적격 Unknown 복구 또는 구체 물리 위험 분리·독립 driver/end/fence/전체 FD-VMA·같은 사용자 GPU/LWS 비영 정산/지원 다중노드→동일P2/P3/RC·최종 전수가 남는다. 새 source/tenant/project 우회·옛 owner 재채택·완료 공급/OS/ALL/같은 승인 반복0·DB35 보존·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 실제 원래 Canal 인증·CNI FIRST 공급 완료 범위

[실제 계약·경계](../../design/original-cni-first-supply.md) · [검증](../../evidence/original-cni-first-supply-2026-10-22.json).

기존 source/key/layout을 재생성하지 않고 실제 Canal CA/native TLS 주체·고정 config/ELF5개를 인증해 공식 `prepare-cni`로 정확한 비활성 prefix에6파일을 공급·보존했다. credential 미복사·공급 CNI 미실행·서비스/GPU/회계 효과0이다. cap1/정확한 prefix RW/통신 차단 임시 UID2개 정리·독립 RO의 원래30dir/키2/CNI6 pin/hash·host23/제품4+OIDC1 보존이다. 기존 관련60/180 phase·exit0·정적4·source2105불변·전체0이며 설치payload770/image829는 바꾸지 않았다.

**다음 개발·시험 P1-O3/R2-A:** 원래 operator 정책·현재 runtime/kubelet/source/키/layout/CNI 입력으로 original FIRST startup/서명 Begin/Ready→실제 member Create cut/Start current→같은 recorder source-S1/내구 Raw/archive/headACK·유실/재전송/재시작을 수용한다. 적격 Unknown 복구 또는 구체 물리 위험 분리·독립 driver/end/fence/전체 FD-VMA·같은 사용자 GPU/LWS 비영 정산/지원 다중노드→동일P2/P3/RC·최종 전수가 남는다. source/project/tenant/SQL/timeout 우회0·DB35 보존·완료 source/키/layout/CNI/OS/ALL·같은 승인 반복0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 기존 source 현재성 보정·원래 source/key 입력 준비 완료 범위

[계약·경계](../../design/allocation-source-current.md) · [검증](../../evidence/allocation-source-current-2026-10-22.json).

source의 열린 뒤 파일/key/token 교체 누락을 보정하고 명시 GET-only inspection/CLI를 연결했다. local current/close·기존 head/publisher/회계는 유지한다. 관련296/신규33와 별도 기존 key28·각 exit0·정적4다. 실제 현재 boot source4개를 찾아 신규 등록/회전 없이 allocation revision3/원래 epoch·scope/TLS GET3·196파일을 보존했다. native journal 키2개만 FIRST 준비·보존, 임시 UID2개 정리·독립 RO에서 key2/layout30 pin·host23/제품4+OIDC1을 확인했다. checker1개 메모리 실행일 뿐 새 설치/image829 전체 반영은 아니다.

**다음 개발·시험 P1-O3/R2-A:** 기존 source와 원래 key/layout에 필수 operator/CNI/런타임 입력을 결속해 original FIRST startup/서명 Begin/Ready→실제 member Create cut/Start current→동일 recorder Raw/archive/headACK·유실/재전송/재시작을 수용한다. 기존 Unknown6/held180/차단·quota2/2의 적격 원래 복구 또는 구체 위험 분리는 별도 필요하고 새 source/project/tenant/SQL/timeout 우회0이다. 독립 적격 driver/end/fence/전체 FD-VMA·같은 사용자 GPU/LWS 비영 정산/지원 다중노드→동일P2/P3/RC·최종 안정 전수를 완료해야 한다. 완료 source 등록/키 준비·OS/ALL을 반복하지 않으며 실제 S1/GPU/정산·전체 회귀는 이번0·DB35 보존·**첫 배포판 미완료**다.

## v0.829 후속 이력 — v2 source 조립 보정·실제 FIRST 입력/경로 준비 완료 범위

[계약·경계](../../design/first-observation-preflight.md#공식-source-조립과-실제-first-준비-후속) · [검증](../../evidence/original-observation-source-binding-2026-10-22.json).

공식 v2의 반환 source3개 무조건 요구를 보정했고 v3/current/전체 compiler/ALL·회계를 유지했다. 관련264/신규19와 별도 기존 준비50·각 exit0·정적4다. 실제 입력 수집과 Unknown6/held180/차단·quota2/2 확인 뒤, read-only helper와 쓰기 scope를 구분해 정확한 비활성 prefix만 RW/cap1인 승인 방식으로 공식 layout29/native-root1을 준비했다. 원래30 pin·host23·제품4+OIDC1/UID/spec/Ready5와 임시 UID2개 부재를 readonly로 확인했다. 초기 읽기/readonly 거절·wrapper의5/4 계수 실패는 보존한다. 이 경로 준비를 다음 티켓으로 반복하지 않는다.

**다음 개발·시험 P1-O3/R2-A:** 실제 FIRST 입력에 관측용 source 설정·원래 startup/Begin/Ready를 결속하고 실제 member Create cut/Start current→동일 recorder Raw/archive/headACK·유실/재전송/재시작을 수용한다. 옛 Unknown의 원래 적격 복구 또는 구체적 위험 분리는 여전히 필요하며 새 source/project/tenant/SQL/timeout 우회0이다. 적격 독립 driver/end/fence/전체 FD-VMA·같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드→동일P2 사용자/복구→고정P3/RC·최종 안정 source 전수를 완료해야 한다. source/실행/물리 수용과 전체 회귀는 이번0·DB35 보존·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 기존 v2 관측 preflight 연결 완료·실제 원래 source 결속 잔여

[변경·검증 범위](../../design/first-observation-preflight.md) · [검증](../../evidence/first-observation-preflight-2026-10-22.json).

공식 startup이 정상 v2에도 v3 driver/ALL을 요구하던 결함을 보정했다. 전체 독립 template·scope 재검사 뒤 명시 v2 관측/v3 ALL을 나누며 새 실행/driver/권위 profile·fallback·물리/권한/회계 완화0이다. 새 tag는 readonly 보고 구분뿐이다. 관련245/신규27·735 phase/exit0·정적4다. 혼합 TEST 정책+실제 ARM readonly metadata의 GSP/V6·current27/효과0·전후 보존은 actual source-S1/GPU/정산 수용이 아니다. 후보/loader/owner 실패·감사80+44+44+43·다른2099/보호 자료/옛34 보존·전체0·DB35/Unknown 변경0이다.

**다음 개발·시험 P1-O3/R2-A:** 실제 독립 operator 입력·현재 권한으로 기존 v2 original startup→원래 signed Begin/Ready→Create user cut/Start holder-current→동일 recorder 실제 source-S1/내구 Raw/archive/headACK·유실/재전송/재시작을 수용한다. 같은 실행의 적격 독립 driver/end/fence/전체 FD-VMA·현재 중앙 심사·같은 사용자 GPU/LWS 비영 정산·지원 다중노드/진척·ETA/중지/drain→동일 설치P2 사용자/복구→고정P3/RC·RPO/RTO·최종 안정 source 전수다. v2 관측은 v3 반환 수용의 대체물이 아니다. 완료 kernel/OS/ALL/metadata/공급·동일 승인 반복과 새 source/project/tenant/SQL/timeout Unknown 우회0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — original retired fence 로컬 연결 완료·실제 결속 잔여

[변경·검증 범위](../../design/original-retired-launch-fence.md) · [검증](../../evidence/original-retired-launch-fence-2026-10-22.json).

종료한 원래 anchor를 다시 live로 요구하던 fence 결함을 보정했다. immutable Retired Close만 원래 양성 end를 사용하며 live armed/current/Root/claim·권한/회계·원래 deadline은 유지한다. v2 null readback·v1 원래 digest replay, 관련230/신규41·690 phase/exit0·정적4다. 시험 뒤 설명 문장만 정정·실행 로직 동일을 대조했다. 감사34/다른2098/보호 자료/옛124+67 보존·새 /tmp PG 정리·전체/actual GPU0·제품/DB35/Unknown 변경0이다.

**다음 개발·시험 P1-O3/R2-A:** 같은 원래 실행의 Root/descriptor·위임/지연 수명·적격 독립 driver/end/fence/전체 FD-VMA를 실제로 결속한다. 공식 source-S1/내구 Raw/archive/headACK·유실/재전송/재시작→같은 사용자 GPU/LWS 비영 중앙 정산·지원 실제 다중노드/진척·ETA/중지/drain→동일 설치P2 사용자/복구→고정P3/RC·RPO/RTO·최종 안정 source 전수 순서다. LOCAL end/fence·ACK를 actual 물리 권위로 승격하지 않는다. 완료 kernel/OS/metadata/ALL/공급 반복·동일 승인 재요청·새 source/project/tenant/SQL/timeout Unknown 우회0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 실제 original cgroup 종료 판독 완료·원래 driver/end/fence 잔여

[제품 보정·실제 한계](../../design/original-cgroup-deleted-end.md) · [검증](../../evidence/original-cgroup-deleted-end-2026-10-22.json).

실제 kernfs nlink2/양성 삭제 표시와 LOCAL1실패를 확인해 원래 held FD의 identity/표시/policy 대조를 추가했다. nlink0·현재 권한/Close/중앙 회계는 유지한다. 최종 관련253/신규23·759 phase/exit0·정적4, 실제 자기 cgroup/제한 자식의 live 거절·같은 pidfd 종료·Empty→Retired·경로 재생성/FD 교체 미채택·원복과 host23/제품4/Secret 보존이다. 첫 trial/controller1·조기 terminal0 오류·감사124+67·다른2098 source/보호 자료/옛106+91 보존·전체0·image829/GPU/기존 host/DB35/Unknown 변경0이다.

**다음 개발·시험 P1-O3/R2-A:** 완료 host metadata·원래 kernel-object 종료를 original claim/current 및 원래 Root/descriptor·위임/지연 수명·독립 적격 driver/end/fence와 결속한다. 실제 공식 Begin/Ready/Create cut/Start current/retain/relay→source-S1/내구 Raw/archive/headACK·유실/재전송/재시작→같은 사용자 GPU/LWS 비영 중앙 정산·지원 실제 다중노드/진척·ETA/중지/drain→동일P2→고정P3/RC·RPO/RTO·최종 안정 source 전수다. 이번 Retired만으로 물리 반환을 발행하거나 끝난 지원 검사/ALL/OS/kernel/공급을 반복하지 않는다. 같은 승인 재요청·새 source/project/tenant/SQL/timeout Unknown 우회0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — host census 실제 대조 완료·독립 driver/end/fence 잔여

[제품 보정·실제 한계](../../design/host-census-kernel-birth.md) · [검증](../../evidence/host-census-kernel-birth-2026-10-22.json).

실제 first cut의 kernel tick0 거절/진단·2실패를 보존하고 host 전용 parser를 분리했다. generic runtime/creator 정책과 kernel/current/중앙 회계는 유지한다. 최종 관련429/신규42·1287 phase/exit0·정적4, 같은 승인 Spark metadata task2132/FD51230/VMA113338·전후 cut 일치·major195/499 링크601/399를1.121140초에 확인했다. 고유 자원/idle/반환은 아니다. 감사106+91·다른2095 source/보호 자료/옛57 봉인·host23/제품4/Secret 보존·전체0·image829/DB35/Unknown 변경0이다.

**다음 개발·시험 P1-O3/R2-A:** 완료 metadata census를 반복하거나 발견한 보호 링크를 신뢰 목록에 자동 채택하지 않는다. 원래 Root/descriptor·위임/지연 수명·독립 end/fence의 적격 backend→공식 원래 Begin/Ready/Create cut/Start current/retain/relay→실제 source-S1/내구 Raw/archive/headACK·유실/재전송/재시작→같은 사용자 GPU/LWS 비영 정산·지원 실제 다중노드/진척·ETA/중지/drain→동일P2→고정P3/RC·RPO/RTO·최종 안정 source 전수다. 완료 kernel/capture·ALL/OS/공급 반복·같은 승인 재요청·Unknown의 새 source/project/tenant/SQL/timeout 우회0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 제품 host census 경쟁 보정·실제 backend/source-S1 잔여

[구현·한계·비용](../../design/host-census-membership.md) · [검증](../../evidence/host-census-membership-2026-10-22.json).

late process/thread 누락4실패를 재현하고 원래 membership/birth/cgroup cut의 전·중·후 대조를 생산3/TEST3에 반영했다. 소멸을 exit로 skip하지 않고 결과/journal/권한·kernel guard·중앙 회계는 유지한다. 최종341/신규32·1023 phase/exit0·정적4·감사57, 제한 proc의 real child/pidfd 포함1·full-host/GPU/pilot0이다. 초기 실패/중간 통과/감사 오류는 보존·합산0, 다른2093 source/보호 자료/옛 actual211+failed201·image829/DB35/Unknown 보존·전체0이다.

**다음 개발·시험 P1-O3/R2-A:** 원래 host census 실제 대조와 Root/descriptor·위임/지연 수명·독립 end/fence를 결속해 적격 backend를 연결한다. 두 cut을 원자 history/모든 transient fork·ABA·queued 위임 부재로 해석하지 않는다. 적격 원래 실행의 공식 Begin/Ready/Create cut/Start current/retain/relay→실제 source-S1/내구 Raw/archive/headACK·유실/재전송/재시작→같은 사용자 GPU/LWS 비영 정산·지원 실제 다중노드/진척·ETA/중지/drain→동일P2→고정P3/RC·RPO/RTO·최종 안정 source 전수다. 완료 kernel/capture·ALL/OS/공급 반복·같은 승인 재요청·Unknown의 새 source/project/tenant/SQL/timeout 우회0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 제출 작업/exit86 실제 검증·적격 backend/원래 source-S1 잔여

[구현·실패·경계](../../design/queued-kernel-exit-qualification.md) · [검증](../../evidence/queued-kernel-exit-qualification-2026-10-22.json).

기존 CPU gate pending과 구분되는 명시 queued kernel을 구현했다. 고정4M LCG·4096값/16KiB·CPU gate0이며 watchdog0 강제라는 시험의 불필요한 가정은 제거했다. 실제1 readback을 정보로 기록하고 노드 watchdog/driver/권한은 바꾸지 않았다. 최종96/신규24·288 phase/exit0·정적4, 실제 정상 native405/값/SDK 정리/자식0과 pending 뒤 native284/자식86/SDK 완료 없음의 독립 Raw31·fsync/current28·Root4 응답/consumer0를 확인했다. 정상 unresolved94/실패299·native ref4/retired0와 모든 false 권위를 유지한다. 실패2/수정 전94·실제211/실패201 감사와 보호 자료를 보존하며 전체0·제품/DB35/Unknown 변경0이다.

**다음 개발·시험 P1-O3/R2-A:** 원래 Root/descriptor·위임/지연 수명을 독립 end/fence/전체 FD-VMA와 대조하고 적격 backend를 연결한다. 선택된 first 준비 ALL 검사나 original Open/capture·current를 label/서명/Root 응답으로 우회하지 않는다. 적격해진 원래 실행의 공식 Begin/Ready/Create cut/Start current/retain/relay→실제 source-S1/Raw/archive/headACK·유실/재전송/재시작→같은 사용자 GPU/LWS 비영 정산·지원 실제 다중노드/진척·ETA/중지/drain→동일P2 사용자/복구→고정P3/RC·RPO/RTO·최종 안정 source 전수다. 이번 두 사례/OS/ALL/DB 공급 반복·새 회계기·Unknown 우회0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — original kernel/capture 구성요소 완료·실제 제품 source-S1 잔여

[구현·실제 경계](../../design/kernel-root-free-capture.md) · [검증](../../evidence/kernel-root-free-capture-2026-10-22.json).

GPU 전 arm·원래 user cut/pidfd와 실제 kernel1/4096값·native404/task4·단일 Raw31/347408bytes·private fsync/current28·Root4 고유 Free RX/consumer/status0를 연결했다. Free12/receipt6/outer34·unresolved94·native ref4/retired0와 모든 false 권위를 유지한다. 자기 정리/exit0·host23/제품4/UID/Secret/비-release 전후 보존이다. Root별 관측을 분리한 생산1/TEST3은 **최종 관련8파일127 수집·실행·통과(신규9)/381 phase·실패·오류·skip0·exit0·정적4**다. 9파일 지정/231 deselect·수정 전65/후보16·18은 합산하지 않는다. source2097/다른2093·보호 자료·새 PG 정리·실제108/최종26자료 감사, 전체0·image829 미반영·DB35/Unknown 변경0이다.

**다음 개발·시험 P1-O3/R2-A:** 기존 `OriginalRMHistoryCapture.start`의 Begin/Ready/arm→원래 Create 완료 `bind_process`/`process_window`→Start 전 `check_process_window`→동일 recorder `retain_rm_history`/relay 경로를 실제 제품 source 신원/S1/current/내구 Raw/archive/headACK·유실/재전송/재시작에 결속한다. private scope label·fsync ACK·소급 Raw는 signed 제품 source가 아니다. 이어 적격 독립 allocation/end/fence/전체 FD-VMA·같은 사용자 GPU/LWS 비영 중앙 정산/지원 실제 다중노드·진척/ETA/중지/drain→동일P2 사용자/복구→고정P3/RC·RPO/RTO/최종 안정 source 전수다. 동일 capture/OS/ALL/DB 공급 반복·새 조건/회계기·Unknown 우회0·**첫 배포판 미완료**다.

## v0.829 후속 이력 — 실제 kernel 구성요소 완료·original capture 결속 잔여

[구현·실제 범위](../../design/cuda-kernel-qualification.md) · [검증](../../evidence/cuda-kernel-qualification-2026-10-22.json).

memset/복사와 명시 사용자 kernel 검증의 차이를 닫았다. 기존 stream 도구의 명시 kernel 모드·단회 module 수명·기존16KiB/4096값 계약을 추가하고 최종 관련72/신규21·216 phase·실패/오류/skip0·정적4/exit0이다. 같은 Spark에서 실제 고정 kernel1회·4096값 일치·CUDA28(0:25/600:3)·원래 자식 pidfd/권한 축소/exit0·자기 자원 정리와 부모 FD 복원을 확인했다. 제품 source-S1/physical/중앙 정산 수용은 아니다. host23·제품4·UID/Secret/비-release·제품867/기존2095 source·보호 자료/옛264 봉인을 보존했다. source2097·전체0이며 준비70/다른 회귀를 합산하지 않는다.

**다음 개발·시험 P1-O3/R2-A:** 이번 kernel 실행을 GPU 전 원래 capture/user cut부터 같은 native/GSP 세대와 제품 source/S1/current/내구 Raw/archive/headACK에 결속해 실제 module/kernel 수명을 대조한다. bare kernel/RM memory0/SDK 정리를 독립 물리·fence로 승격하거나 source를 소급 채택하지 않는다. 이어 exact580 적격 독립 allocation/end/fence/전체 FD-VMA·같은 사용자 GPU/LWS 비영 중앙 정산/지원 실제 다중노드·진척/ETA/중지/drain→동일P2 사용자/복구→고정P3/RC·RPO/RTO/최종 안정 source 전수다. Unknown의 새 source/tenant/project/SQL/timeout 우회·완료 ALL/OS/공급/이번 bare 시험 반복0·DB35 보존·**첫 배포판 미완료**다.

## v0.829 후속 공급 이력 — 실제 자격 격리·관리5역할 완료, 실제 P1 잔여

[실제 적용·실패 보존·경계](../../design/pilot-runtime-database-projection.md) · [검증](../../evidence/pilot-runtime-database-rollout-2026-10-22.json).

통합917b487/관련419·기준 전수27404·실제 TLS/import/CPU를 고정해 dry-run5/CAS replace5·Ready4/일반7/init7/restart0·원래 UID/non-release 보존을 수용했다. 실제 runtime4 자기 DSN/0600·다른4 부재·설치 checker schema062와 관리 CLI5역할·원래 Job/Pod exit0까지 완료했다. 첫 wrapper route 투영 누락 exit2와 UID 정리는 보존하며 이번 임시 UID9/tunnel 정리·감사264/exit0다. API GET7 현재 Unknown6/held180/charged0/차단·quota6범위2/2는 유지된다. 공급 pytest0·새 전수0이며419와54449의27404를 합산하지 않는다.

**다음 개발·시험 P1-O3/R2-A:** 적격 원래 복구 또는 구체적 위험 분리 수용 경로에서 원래 source/S1/current/Raw/archive/headACK·유실/재전송/재시작·독립 allocation/end/fence/전체 FD-VMA·같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드를 검증한다. Unknown을 새 source/project/tenant/SQL/timeout/fixture로 우회하지 않는다. 이어 동일 설치P2 전체 사용자/복구→고정P3/RC·RPO/RTO·최종 안정 source 전수다. 완료한 반입/자격 검사를 다시 티켓으로 삼지 않는다. DB35/보호 자료 보존·같은 범위 재승인 요청0·**첫 배포판 미완료**다.

## v0.829 후속 통합 이력 — runtime DB 자격 격리 통합·공식 제품 적용 잔여

[계약·검증 경계](../../design/pilot-runtime-database-projection.md) · [증거](../../evidence/pilot-runtime-database-projection-2026-10-22.json).

기준54449의901/27404 전수/82212 phase·원래 전부 exit0와 실제 checker 이미지 TLS/ACK/import/ref-content·CPU smoke/원래 UID5 정리는 완료했다. 다시 다음 작업으로 반복하지 않는다. API의 migration DSN 가독 문제는 runtime4 자기 DSN 투영·관리5역할 유지와 기존 official CAS option으로 통합했다. 최종 관련7파일419/신규75·1257 phase·실패/오류/skip0·정적4/exit0, 새 PG 정리·제품867/다른2091 source/보호 자료 보존이다. 통합source2096 전체 실행0이며 첫 sandbox11오류/408통과·scratch·기준 전수와 합산하지 않는다.

**다음 개발·시험:** 통합 소스/419 기록 커밋→최신 대상·기존 UID/비-release 보존 dry-run→반입된 같은 이미지 official CAS rollout→실제 runtime UID10001의 자기 DSN/다른4 부재·설치 check와 관리5역할이다. 제품 적용은 현재0이다. 실제 P1-O3/R2-A의 적격 원래 복구/위험 분리·source/S1/current/Raw/archive/headACK·독립 allocation/end/fence/전체 FD-VMA·같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드→동일P2 사용자/복구→고정P3/RC·RPO/RTO·최종 안정 source 전수는 그대로 남는다. Unknown/Credit/slot/DB35 우회·변경0·동일 범위 재승인 요구0이다. **첫 배포판 미완료**다.

## v0.829 후속 이력 — P2-D1/V2 독립 로컬 보정·실제 P1 수용은 별도

[계약·실패 재현·결과](../../design/pilot-database-role-check.md) · [증거](../../evidence/pilot-database-role-check-2026-10-21.json).

Unknown의 적격 실제 복구 공백이 모든 로컬 구현의 선행조건은 아니다. 기존 P2-D1/P3-V2·수정계획 R4/R5에서 누락된 DB 역할 검사를 구현했다. schema 이력 읽기가 남아 있으면 API INSERT 철회를 기존 check가 놓쳤다. 별도 실제 dump/ACL 없는 복원은 데이터 대조와 역할 검사가 다른 범위임을 확인했다. 기존 CLI에 현재 credential/DB-owner·역할 분리·필수 권한의 읽기 전용 검사를 연결했고 자동 수리/새 회계/권위는 추가하지 않았다. 최종 관련6파일143/신규23·429 phase·실패/오류/skip0·exit0/정적4·감사68, 다른2090 source/보호 자료/옛 봉인 보존이다.

**다음 개발·시험:** 이번 최종 소스 전체901/27404 고정 실행·종료 감사→검토된 공급 반영. 현재는 전체 수집만·본문 실행0이며 배포된829에는 후속 코드 미포함이다. 기존27381 통과/중간48/실패를 합산하지 않는다. 실제 P1-O3/R2-A는 원래 source/S1/current/Raw/archive/headACK·유실/재전송/재시작·독립 allocation/end/fence/전체 FD-VMA·같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드, 옛 Unknown의 적격 복구 또는 구체적 위험 분리 경로가 남는다. 새 tenant/project/source/SQL/timeout 우회 없이 동일 설치P2→고정P3/RC·복구/RPO-RTO로 이어간다. **첫 배포판 미완료**다.

## v0.829 공급 이력 — 전수와 실제 공급 완료·P1 실제 권위/정산 잔여

[실제 결과·실패 보존·현재 경계](../../design/candidate829-live-supply.md) · [증거](../../evidence/candidate829-live-supply-2026-10-21.json).

고정2657/source2093 `31528b1e`의901/27381 수집·실행·통과/실패·오류·skip0·82143 phase/8driver exit0·실제 종료/새 PG/보호 해시를 감사했다. 같은 승인 대상의 TLS/import/ref-content·CPU smoke·원래 UID9 정리·최신 dry-run5/공식 CAS replace5와 제품829 Ready4/컨테이너7·init7/restart0·기존 UID/non-release 보존을 수용했다. 첫 연결 거절·private 기록/조기 검증·정리 거절을 보존했으며 봉인312/공급 pytest0·생산/TEST/산출물 bytes 변경0이다. 이 전수/반입/API 반영을 다시 다음 작업으로 반복하지 않는다.

**다음 P1-O3/R2-A 필수 증분:** 현재 Unknown rev6/held180µC·tenant 차단·GPU quota6범위2/2/만료 Ready와 원래 signed bootstrap/S1 입력 공백을 적격 복구 입력 또는 구체적으로 위험 분리된 수용 경로와 대조한다. 승인 자체를 누락 원문/물리 authority로 쓰지 않는다. 실제 원래 source/S1/current/내구 Raw/archive/headACK·유실/재전송/재시작·적격 독립 allocation/end/fence/전체 FD-VMA·같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드→동일 설치P2 사용자·복구 여정→고정P3/RC·RPO/RTO·최종 안정 source 전수가 남는다. 새 source/project/tenant/SQL/timeout/fixture로 차단을 우회하지 않고 완료 OS/ALL·Spark prefix 설치·bare 진단·선택 기능을 반복하지 않는다. **첫 배포판 미완료**다.

## v0.829 이력 — 전수 종료·TEST 준비 경쟁 보정·실제 수용 잔여

[원인·실제 결과·설치 경계](../../design/task-file-fork-fixture.md) · [증거](../../evidence/task-file-fork-fixture-2026-10-21.json).

원래901/27381 전수를27380통과/TEST1실패·오류/skip0·82143 phase로 실제 종료·감사했다. fork 뒤 child pipe close가 첫 FD 관측과 경쟁하는 TEST 한 곳만 보정했다. 관련4파일193/579 phase가 통과했고 최종901/27381은 새 수집만·실행0이다. 생산 guard·현재 권한/CAS/회계/Unknown은 같으며 TEST1 외2092 source/제품867/기존 산출물·보호 자료를 유지한다. 옛 실패를 새 통과로 합산하지 않는다.

독립 병행한 승인 Spark 비활성 새 prefix 설치·동일 inode 재개방·원래 UID 정리는 완료했다. 실제 설치281과 LOCAL 반입 준비9자료를 제품 source-S1/물리·fence/정산 수용으로 승격하지 않는다. 기존 전체23manifest/parent125·역사22 subset·private wrapper 오류2와 당시 제품718 불변을 구분해 기록했다. 완료 설치/OS/ALL은 반복하지 않는다.

**다음 P1-O3/R2-A 필수 증분:** 이 보정을 검토·커밋한 동일 코드 전수27381 고정/종료 감사 → 실제 통과 뒤 현재 UID/boot/권한/CAS·non-release/DB/archive 보존으로 기존 이미지 반입/ref-content/CPU smoke/원래 UID 정리·공식 API/worker 반영이다. 옛 실패 source26b의 준비 adapter를 그대로 녹색으로 재사용하지 않는다. Unknown6/held180·6범위 GPU quota2/2/만료 Ready와 원래 signed 원문 공백은 별도 미해결이다.

이어 실제 원래 source/S1/current/내구 Raw/archive/headACK/재전송·적격 독립 allocation/end/fence/전체 FD-VMA·같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드→동일 설치P2→고정P3/RC·복구·최종 안정 source 전수다. fixture·새 source/project/tenant/SQL/timeout으로 우회하지 않으며 **첫 배포판 미완료**다.

## v0.829 이력 — 전수 실패 최소 보정·같은 후보 실제 수용 계속

[실제 결과·계약·다음 시험](../../design/runtime-class-lock-publication.md) · [증거](../../evidence/runtime-class-lock-publication-2026-10-21.json).

원래901/27374 전수를27373통과/본문 실패1·오류/skip0·82122 phase로 실제 종료·감사했다. RuntimeClass lock inode 생성 뒤 빈 내용 경쟁을 한 곳의 sentinel 계약으로 보정했고 현재 권한/CAS·원래 이력·공통 원문 guard는 유지한다. 관련6파일362/신규7·1086 phase가 통과했고 최종901/27381은 수집만·실행0이다. 생산1/TEST1 외2091 source·제품867/native/산출물·SQL62/lock/원본11/동결45/옛 봉인은 같다.

**다음 P1-O3/R2-A 필수 증분:** 검토·커밋 후 최종27381 전수 고정/종료 감사를 수행한다. 기존 승인 Spark의 비활성 불변 prefix 전달/offline 설치만 독립 병행하고 runtime/config·API/worker/observer 활성화·source/key·GPU는 바꾸지 않는다. API/worker rollout은 새 전수 통과 후 현재 UID/CAS·non-release 보존을 확인한다. 전수 중 GET7 시점의 Unknown6·held180/차단·6범위 GPU quota2/2/만료 Ready와 원래 signed S1/bootstrap 공백은 적격 복구나 위험 분리 수용 대상 검토 없이는 해결되지 않는다. 새 source/project/tenant/SQL/timeout으로 우회하지 않는다.

이어 동일 공식 설치 actual 원래 source/S1/current/내구 Raw/archive/headACK·적격 backend/선행 witness/독립 allocation/end/fence/전체 FD-VMA·같은 사용자 GPU/LWS 비영 중앙 정산/지원 실제 다중노드→동일P2→고정P3/RC·복구/최종 안정 source 전수다. 완료 OS/ALL·bare 진단·선택 기능으로 종료를 미루지 않는다. **첫 배포판 미완료**다.

## v0.829 이력 — 실제 사전 검증 완료·전수 환경 보정 후 동일 설치 수용

[실제 결과·원인·다음 시험](../../design/candidate-offline-preflight-v0829.md) · [증거](../../evidence/candidate-offline-preflight-v0829-2026-10-21.json).

공식 server dry-run5/같은 Spark helper 읽기1·Secret1/Deployment4/기존22개 manifest 보존을 확인했다. 실제 적용/설치/GPU/업무/DB35 변경0이다. private Go cache 입력 누락으로 전체27374의 call330통과·setup 오류27을 관측했고 구체적 재현 뒤 자기8driver 명시 중단·실제 종료·shutdown 오류3/옛 봉인을 보존했다. 제품/TEST/SQL/lock 불변의 입력 복구 후 관련35건·105 phase·2driver exit0이다. 새 전수 최종 수용과 actual 설치/source-S1·physical·LWS 정산은 미완료다.

**다음 P1-O3/R2-A 필수 증분:** 기록 검토·커밋 후 같은 후보829/source2093의901/27374 전수를 보정 환경에서 고정 실행한다. 각 원래 pytest의 실제 cache 입력·setup/call/teardown 전체 결과·literal child ID/JUnit/exit·정리를 감사한다. 이후 같은 공식 설치 actual source/S1/current/내구 Raw/archive/headACK·exact580 적격 backend·선행 witness·독립 allocation/end/fence/전체 FD-VMA·같은 사용자 GPU/LWS 비영 중앙 정산/지원 실제 다중노드→동일P2→고정P3/RC·복구·최종 안정 source 전수다. Unknown/Credit/slot/oldGap 우회나 완료 OS/ALL·선택 기능 반복은 없다. **첫 배포판 미완료**다.

## v0.829 공급 계약 보정 이력 — 전수·동일 설치 실제 수용

[최신 계약·검증·다음 시험](../../design/candidate-rollout-contract-v0829.md) · [증거](../../evidence/candidate-rollout-contract-v0829-2026-10-21.json).

새 후보829의 공식 rollout 거절을 외부 I/O 전에 재현하고 정확한 한 literal만 보정했다. 관련588/신규10 수집·실행·통과, 전체27374은 수집만이다. 원래27364은 이 누락 확인 후 명시 중단한 call181통과·shutdown 오류4/종료 자료를 보존하며 새 전수 통과로 합산하지 않는다. 제품867/native 입력과 준비된 wheel/native/capsule/CPU image bytes는 같지만 actual 설치/source-S1/physical/LWS 정산 수용은 아니다.

**다음 P1-O3/R2-A 필수 증분:** 공급 계약·문서를 먼저 커밋해 같은 source 전수27374를 고정 실행하고 실제 종료/phase/JUnit/보존을 감사한다. 이후 같은 공식 설치 actual 원래 source/S1/current·내구 Raw/archive/headACK와 exact580 적격 backend·선행 witness·독립 allocation/end/fence/전체 FD-VMA·같은 사용자 GPU/LWS 비영 중앙 정산/지원 실제 다중노드→동일 설치P2→고정P3/RC·복구·최종 안정 source 전수다. Unknown·Credit·slot/oldGap을 SQL/timeout/새 source/project/옛 ACK로 우회하지 않는다. 완료 OS·동일 ALL 거절·선택 기능을 반복하지 않는다. **첫 배포판 미완료**다.

## v0.828 이력 — 단일 S1/current·LOCAL API/archive 연결 완료·실제 설치 수용 잔여

[계약·실제 결과·다음 시험](../../design/original-root-free-s1.md) · [검증](../../evidence/original-root-free-s1-2026-10-21.json).

새 명시 Root-Free profile은 원래 provenance를 모두 같은31frame347408byte S1에 보존하고 Raw COMMIT 뒤 실제 `_dispatch_scope`로 검사한다. 기존 actor/cut·v3/publisher/archive/headACK·중앙 회계를 재사용하며 별도 진단/옛 원문·한도는 유지한다. 실제 Spark는 단일 Raw fsync 뒤28회 live 검사·Root4/private2 Free pair/consumer/status0·자기 원복/오류0을 확인했다. 관련983 및 TEST만 추가한 동일 생산 source의 API11은 별도 수집·실행·통과, 전체27364은 수집만이다. 이 결과는 설치된 제품 source/S1·physical/fence·LWS 정산 수용이 아니다.

**다음 P1-O3/R2-A 필수 개발·시험:** 동일 공식 설치에서 실제 원래 source/S1/current·내구 Raw/archive/headACK와 exact580 적격 backend·선행 witness·독립 allocation/end/fence/전체 FD-VMA를 수용한다. 합성/ACK/exit·typed 응답만을 권위로 쓰거나 Unknown·Credit·slot을 새 source/project/SQL/timeout으로 우회하지 않는다. 이어 같은 사용자 GPU/LWS 비영 중앙 정산·지원 실제 다중노드 → 동일 설치P2 offline/TLS·분리 DB 역할·API/CLI/worker → 고정P3/RC·복구·최종 안정 source 전수다. 완료 OS·bare 진단·모든 미해결을 강제하는 새 gate·선택 기능을 반복/추가하지 않는다. **첫 배포판 미완료**다.

## v0.827 이력 — 대상 Root-Free 대응 관측 완료·기존 S1/current 통합 잔여

[계약·실제 결과·다음 시험](../../design/original-close-bound-root-free.md) · [검증](../../evidence/original-close-bound-root-free-2026-10-21.json).

기존 public hook 안의 shared collector를 구현했다. 실제 Spark는 Free94/expected-poll47 중 Root 호출4/private2의 TX/RX·consumer/status0을 연결했고 기존 native/close·오류0·자기 원복을 유지했다. 별도 kretprobe 후보의 native Gap은 보존했다. 관련496수집·실행·통과/실패·오류·skip0, 전체27296수집만이다. 추가 private Raw의 별도 live/source 심사·제품 S1·physical/fence·LWS 비영 정산은 미완료다.

**다음 P1-O3/R2-A 개발·시험:** 이 대상별 Root-Free 관측을 기존 product S1/source/current·내구 Raw/archive/headACK·응답 유실·재전송·재시작에 통합한다. 추가 decoder의 Scope-label callback을 실제 원래 current/권한 검사로 연결하고 필요한 provenance와 기존 Raw 한도를 유지한다. Root1/모든 child Free·진단 미해결231/621개를 일괄 완료하는 새 필수 gate는 만들지 않는다. 이어 exact580 적격 backend·선행 witness·독립 allocation/end/fence/전체 FD-VMA → 같은 사용자 GPU/LWS 비영 중앙 정산/지원 실제 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전수다. 동일 승인 범위는 재승인 없이 현재 신원·영향을 확인해 진행한다. 완료 OS/ALL 거절·bare 진단 반복·선택 기능 확대는 없다.

## v0.826 이력 — 외부 close·Root 연결 완료, typed firmware 응답 잔여

[계약·실제 결과·다음 시험](../../design/original-outer-close-root.md) · [검증](../../evidence/original-outer-close-root-2026-10-21.json).

원래 file/private 세대를 함께 검사하는 외부 close를 구현하고 같은 승인 Spark에서34/34 진입·반환과 Root 호출1/4의 source/client private1/2 연결을 확인했다. 반환 당시 phase3/7/27을 보존하고 반환0을 deferred/firmware 성공으로 쓰지 않는다. 이전 callback12/미관측22·미해결621·reference4/퇴역0·옛 Raw/Gap/Unknown은 그대로다. 관련849수집·실행·통과/오류·실패·skip0이며 전체27234은 수집만이다. 제품 source/S1·physical/fence·LWS 정산·첫 배포판 완료가 아니다.

**다음 P1-O3/R2-A 개발·시험:** 이번 원래 Root/private close에 typed firmware Root-Free 요청·기대 응답·consumer/status를 allocation generation으로 결속한다. 시간/sequence·숫자 handle만으로 unbound RPC를 뒤늦게 채택하지 않는다. 기존 Raw 한도 안에서 실패/경쟁/재시작과 실제 관측을 묶는다. 이어 원래 source/S1/current/내구 Raw/archive/headACK·선행 witness·독립 allocation/end/fence/전체 FD-VMA → 같은 사용자 GPU/LWS 비영 중앙 정산/지원 실제 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전수다. 같은 승인 안에서는 재승인을 기다리지 않으며 현재 신원·영향 확인은 유지한다. 완료 OS/ALL 거절·bare 진단/전역 완전성 조건·선택 기능 추가는 없다.

## v0.825 이력 — close12/34와 control-Root 공백·전송 보정

[계약·실제 결과·다음 시험](../../design/original-private-close-span.md) · [검증](../../evidence/original-private-close-span-2026-10-21.json).

원래 private-file CAS close span과 새 mode 전용 Ready/End 분할을 구현했다. 실제 Spark는34세대 중12 close 진입·반환,22 미관측이다. Root source 세대1/2는 여전히 이 callback 밖이며 원래 Raw/미해결621·Unknown을 보완/해제하지 않는다. 관련710은709통과/TEST1실패로 종료·감사했고, TEST1파일의3→4행만 고친 뒤 다른2074소스/제품13파일이 같은 최종 source에서 영향15건을 모두 통과했다. 두 결과는 합산하지 않는다. 전체27098은 최종 source 수집만이다. 실제 제품 source/S1·physical/fence·LWS 정산·첫 배포판 완료가 아니다.

**다음 P1-O3/R2-A 개발·시험:** 비활성 등록을 확인한 공개 `nvidia_close`의 file/private-data를 원래 세대에 결속해 control 분기·Root1/2를 먼저 포괄한다. 반환0만으로 deferred 정리를 확정하지 않고 기존 private-free/close span·typed firmware Root-Free의 allocation generation/응답/consumer/status를 연결한다. 이어 원래 source/S1/current/Raw/archive/headACK·선행 witness·독립 end/fence/FD-VMA와 같은 사용자 GPU/LWS 비영 중앙 정산/지원 실제 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전수다. 이미 승인된 동일 범위는 재승인 없이 진행하며 scope/영향/현재성 확인은 유지한다.

## v0.824 이력 — 원래 native/GSP 연결·574개 보존·Root 완료 증거 잔여

[계약·실제 결과·다음 시험](../../design/compact-original-queue-capture.md) · [검증](../../evidence/compact-original-queue-capture-2026-10-21.json).

기존46hook/권한으로 pending exit86을 native/GSP에 연결하니 unbound574개가 v1의512개 한도를 넘겨 sticky Gap이었다. 같은4096byte의 명시 v2(1024×4)와 전체 TX/RX 파생 뷰를 구현했다. v1 바이트·옛 Raw/Gap·기존 actor/S1/전송·중앙 회계를 유지한다. 새 hook·권한/host 설치·rollout·업무/Unknown/Credit/slot·DB35 변경0이다.

새 실제 Spark는 **native283/task4·bound copy148·unbound574·receipt74·control metadata27**, 원문 file+directory fsync 뒤 해석·오류/miss0·자기 FD/cgroup/controls/siblings 원복을 확인했다. **미해결621·native reference4/퇴역0은 유지**한다. private-file34 정리 반환·ACK·exit86은 전체 firmware/GPU 반환/fence·제품 source/S1·LWS 정산 수용이 아니다.

고정 source2067 SHA `6f3284cc`에서 **관련451 선택·수집·실행·통과(신규89)/실패·오류·skip0**다. 계획619 중 다른 기존 derived 변형168은 이번 선택 범위 밖이다. 전체884파일26970은 수집만·전수 실행0이다. 준비157/36통과·unsafe interpreter/umask 오류·반복 결과를 합산하지 않는다. offline wheel3/source byte/import1·정적검사/mypy10파일을 확인했고 설치0이다. 생산10/TEST10파일·다른2047 source 및 SQL62/lock/원본11/동결45/옛179·20·211·106을 보존했다. 종료327+이전90자료/audit `3f405ed7`/result `cca039e7`이다.

**다음 P1-O3/R2-A:** 원래 Root/client·private-file을 대상별 close/deferred 구간·typed firmware Root-Free 응답에 결속한다. 공개 함수 존재만 읽었으며 새 hook 등록/적격화는 아직0이다. 이어 exact580 적격 backend·원래 source/S1/current/Raw/archive/headACK·선행 witness·독립 allocation/end/fence/전체 FD-VMA → 같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전수다. bare exit/census·이번 용량 보정·완료 OS/ALL 거절 반복이나 진단 승격·새 전역 queue/heap 조건은 없다. **첫 배포판 미완료**다.

## v0.823 이력 — pending 비정상 종료 시험 완료·대상별 완료 증거 잔여

[계약·실제 결과·다음 시험](../../design/cuda-stream-completion-qualification.md) · [검증](../../evidence/pending-stream-abrupt-exit-2026-10-21.json).

생산 `9e6d4f9`/schema062를 유지하고 TEST1파일에 중단 회귀2건을 추가했다. 같은 승인 Spark580.178.04에서 GPU 전 원래 pidfd/birth를 보유한 UID65532 자기 자식을 pending event600 상태에서 의도적으로 exit86시켰다. unreaped 상태의 이후 RM6조회에서 자기 PID가 없었고 원래 waitpid86·부모 자기 Root/FD 정리 오류0·기존22prefix 보존을 확인했다. **RM PID 부재·비정상 종료는 firmware 완료/physical/fence·원래 제품 source/S1·LWS 정산 수용이 아니다.** 새 hook·권한/host 설치·rollout·업무/Unknown/Credit/slot·DB35 변경0이다.

최종 관련1파일 **51수집·실행·통과(신규2)/실패·오류·skip0·정적4통과**, 다른2064 source·SQL62/lock/원본11/동결45/옛179·20·211봉인을 보존했다. 이번 전체 수집/실행0이며 옛 전수를 새 녹색으로 표시하지 않는다. 초기49통과/2실패·GPU 전 준비 오류·반복51을 분리 보존했다. 종료106자료/audit `963fbcf4`/result `149935f7`이다.

**다음 P1-O3/R2-A:** 같은 abrupt 실행을 기존 원래 native/GSP capture·대상별 deferred cleanup/firmware 완료에 결속하고 exact580 적격 backend·원래 source/S1/current/Raw/archive/headACK·선행 witness·독립 allocation/end/fence/전체 FD-VMA를 수용한다. bare exit/census 반복·진단 승격·새 전역 queue/heap 조건은 없다. 이어 같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드→동일 설치P2→고정P3/RC·최종 안정 source 전수다. **첫 배포판 미완료**다.

## v0.822 이력 — 전수 감사·TEST 보정 완료·실제 필수 티켓 유지

[현재 status](../../design/status.md) · [구현·다음 시험](../../design/task-file-capacity-fixture.md) · [증거](../../evidence/task-file-capacity-fixture-2026-10-21.json).

원래 main `d15e757`의 **882파일26878수집·실행은26876통과/TEST2실패·오류/skip0**으로 모두 종료·감사했다. 실패2건은 TEST `_capacity` adapter 누락으로, 생산 guard를 유지하고 TEST1파일만 보정했다. 전수·watcher 종료/원문179봉인·실패 ID 대조 뒤 main `2963b82`에 통합해 원래 저장소 **8건 수집·실행·통과(신규1)/정적3통과**를 확인했다. 다른2064 source는 같다. 보정 소스 전체882파일26879는 수집만·전수 실행0이다. 서로 다른 소스/반복 통과를 합산하거나 옛 전수를 녹색으로 바꾸지 않는다. 이 전수 감사·보정/통합은 완료했으므로 다음 구현으로 반복하지 않는다.

필수 **P1-O3/R2-A** exact580 적격 backend·원래 실제 source/S1/current/Raw/archive/headACK/선행 witness·독립 allocation/end/fence/전체 FD-VMA→같은 사용자 GPU/LWS 비영 중앙 정산·지원 다중노드→동일 설치P2→고정P3/RC·최종 안정 source 전수는 남는다. 실제 환경15read와 TEST8통과는 이 수용을 대체하지 않는다. 기존 Unknown/Credit/quota/slot·DB35·보존 자료를 유지하고 완료 OS/ALL 거절·선택 진단을 반복하지 않는다. **첫 배포판 미완료**다.

## v0.821 이력 — 최신 offline 후보 준비 완료·실제 backend/수용 잔여

[현재 status](../../design/status.md) · [준비물과 수용 경계](../../design/current-source-offline-candidate-v0821.md) · [검증](../../evidence/current-source-offline-candidate-2026-10-21.json).

제품 `9e6d4f9`/schema062/source2065를 변경하지 않고 wheel7·양 아키텍처 native6·새 capsule2·LOCAL CPU 이미지821을 준비했다. payload858·capsule 각45+manifest/46regular·의존31·ELF/tar/stage/lock SHA를 대조했다. AMD fresh offline 및 CPU image의 각각 import39/CLI27·핵심5 installed import가 통과했다. ARM 실행·cluster/host 설치·node import/rollout·actual GPU/정산·DB35 접근0이다. **미승격 LOCAL 준비이지 P2 설치 수용 완료가 아니다.** 신규 pytest0이며 직전394통과·전체26878수집만 결과를 재실행으로 가산하지 않는다.

**다음 필수 P1-O3/R2-A:** exact580 적격 inventory/physical backend와 원래 실제 source/S1/current/Raw/archive/headACK·선행 witness·독립 allocation/end/fence·전체 FD-VMA를 수용한다. 공식 Spark R580 지원 경계를 보존하고 caller-client 자식 조회0xd05를 전체 반환 권위로 승격하지 않는다. 이 후보 조회와 상위 driver 문서 확인은 실제 API/OS/ALL 재시험이 아니다. 모든 대안 불가능이나 새 전역 GSP/queue 선행 조건도 선언하지 않는다.

이후 같은 사용자 GPU/LWS 비영 중앙 정산·지원 실제 다중노드→동일 설치P2의 완전 offline/TLS/분리DB/migrate→owner bootstrap→check/API·CLI·worker 사용자 여정→고정P3/RC·최종 안정 source 전수를 완결한다. 후보 공급·승격 전 같은 제품 소스 전수 회귀와 실제 환경/권한/영향 대조가 남아 있다. Unknown·Credit·quota·slot을 SQL/timeout/새 프로젝트/source로 우회하지 않는다. 선택 기능·완료 OS/같은 ALL 거절을 반복하지 않으며 **첫 배포판 미완료**다.

## v0.820 이력 — P1 선행 시각 증거 LOCAL 보정·실제 backend 수용 잔여

[현재 status](../../design/status.md) · [계약](../../design/runtime-gpu-physical-fact-v0450.md) · [검증](../../evidence/preclose-driver-witness-2026-10-21.json).

종료 전 원래 ALL inventory를 같은 signed Close에 결속하고, 새 physical v2/fresh claim CAS가 그 witness와 현재 독립 증거를 확인하도록 구현했다. late inventory/옛 logical Close의 소급 패턴은 거절한다. 기존 Close/v1 raw는 원문대로 replay하지만 새 반환 권위가 아니다. 관련14파일394수집·실행·통과(신규25)/실패·오류·skip0·정적5/mypy5 통과다. source2065·이전2057파일 불변, 전체882파일26878는 수집만이다. 실제 cluster/GPU/정산 수용0·보존35DB 시작/접속/migrate/신호0이다.

**다음 P1-O3/R2-A 필수 증분:** exact580의 적격 inventory/physical backend와 원래 실제 source/S1/current/내구 Raw/archive/headACK·선행 witness·독립 allocation/end/fence/전체 FD-VMA를 실제 수용한다. 합성 포트/ACK/Pod 종료/옛 서명/늦은 source를 actual 권위로 승격하지 않는다. 이후 같은 사용자 GPU/LWS 비영 중앙 정산·지원 실제 다중노드→동일 설치P2 공식 여정→고정P3/RC·최종 안정 source 전수다. Unknown·Credit·quota·slot을 SQL/timeout/새 프로젝트로 우회하지 않는다. 이번 시각 보정·guard/OS/같은 ALL 거절·선택 진단 반복0, **첫 배포판 미완료**다.

## v0.819 이력 — 정상 claim 회수 보정·P1 반환 시각 선행 증거가 다음

[최신 status](../../design/status.md) · [계약과 미해결 공백](../../design/runtime-gpu-claim-release-v0454.md) · [검증](../../evidence/claim-release-native-guard-2026-10-21.json).

정상 회수의 중앙→원래 native guard→같은 InstalledGPUCurrent 구성을 보정했다. 생산1/TEST1파일·다른2061 source 불변, 최종 관련9파일235수집·실행·통과(신규14)/실패·오류·skip0·정적5통과다. 전체880파일26853는 수집만이다. 구형163/후보45 통과·실패 재현과 합산하지 않는다. 현재 회수 보정은 실제 GPU/physical/fence/비영 LWS 정산 수용이 아니다.

**다음 P1-O3/R2-A 필수 증분:** 논리 Close 뒤의 늦은 inventory만으로 과거 `ended_at`를 `released_at`로 사용하는 LOCAL 계약 공백을 보정한다. 같은 원래 실행의 종료 시각 이전 적격 관측을 내구 S1에 결속하고 누락/늦은 관측/실패·경쟁·재시작·응답 유실을 검사한다. 과거 signed Close/fact/Gap은 수정하지 않으며 현재 관측으로 소급하지 않는다. LOCAL의 거절 기대 실패는 실제 GPU의 늦은 반환이나 잘못된 정산을 관측한 증거가 아니다.

이어서 exact580 적격 inventory/physical backend·독립 allocation/end/fence/전체 FD-VMA·원래 실제 source/S1/current/Raw/archive/headACK→같은 사용자 GPU/LWS 비영 중앙 정산·지원 실제 다중노드→동일 설치P2→고정P3/RC·최종 안정 source 전수를 수용한다. 기존 Unknown180·quota·Credit·slot을 SQL/timeout/새 프로젝트로 우회하지 않는다. 이번 actual 쓰기0·보존35DB 시작/접속/migrate/신호0이며 보존 자료와 옛 봉인1245개를 대조했다. 완료 guard/OS/ALL 거절·선택 진단 반복0, **첫 배포판 미완료**다.

## v0.818 이력 — 복구 연결 보정 완료·P1 실제 적격 backend와 정산 잔여

[최신 status](../../design/status.md) · [복구 계약](../../design/runtime-gpu-cri-recovery-v0401.md) · [검증](../../evidence/first-release-regression-2026-10-21.json).

GPU CRI의 중앙 mask/원래 native guard/같은 installed reader 연결과 Unknown의 guard-before-bind 순서를 보정했다. 생산3/TEST1파일·source2063 SHA `22ca1d15`, 다른2059파일은 동일하다. 실제 저장소 관련7파일227수집·실행·통과(신규18), 실패/오류/skip0이다. 원래 실패17 ID를 모두 재실행했다. 새 전체880파일26839는 수집만이며 전수 완료가 아니다.

구형 source의 실패 baseline은26821수집 중 완료 call보고20354건(20337통과/17실패)으로 보존하고 확인된 결함 때문에 명시 종료했다. 진입 후 중단/미착수 사례와 후보·초기 환경/보고기 실패·반복 통과를 최종227에 가산하지 않는다. local metadata 복구는 실제 GPU/원래 source-S1/독립 physical/fence·LWS 정산 수용과 다르다. 실제 원래 group의 공식6GET은 meter/usage/link/settlement0·Ineligible였고 Unknown180µC·6scope GPU2/2를 보존했다. 기존 모든 Unknown의 강제 해제를 새 종료 조건으로 삼거나 새 프로젝트/source로 우회하지 않는다.

**다음 P1-O3/R2-A 개발·시험:** exact580 적격 inventory/physical backend의 공유/위임/지연·전체 FD/VMA와 독립 allocation/end/fence, 같은 공식 설치의 원래 source/S1/current·내구 Raw/archive/headACK를 실제 수용한다. 이어 같은 사용자 GPU/LWS 비영 중앙 정산·지원 실제 다중노드 → 동일 설치P2 공식 사용자 여정 → 고정P3/RC·최종 안정 source 전수다. 완료 OS/ALL 거절·이번 metadata 복구·선택 진단을 반복하지 않는다. **첫 배포판 미완료**다.

## v0.817 이력 — P1-O3/R2-A 필수 사용자 연결 보정·실제 수용 잔여

[구현 계약](../../design/derived-user-window-binding.md) · [검증 기록](../../evidence/derived-user-window-binding-2026-10-21.json).

기존 page guard부터 control queue까지9개 파생 관측이 공식 Create callback의 원래 사용자 cut에 연결되지 않던 누락을 보정했다. native Create 전 명시 v2 intent, 원래 pidfd/task를 유지한 callback 안의 v4 cut COMMIT, 새 Start의 현재성 재검사, Raw COMMIT 이후 사용자 뷰를 기존 source/S1·publisher/outbox/API/archive/headACK 경로로 연결했다. 구버전 cut 누락 이력은 보존하고 새 Start만 거절하며 Owned 정리는 유지한다. 새 hook·Raw mode·source·회계기는 없다.

생산코드가 고정된 넓은 회귀는 **132파일4629건 수집·실행, 4625통과/4건 TEST fixture 실패, 오류/skip0**이다. 파생 fixture 안의 `material` 지역 import가 구형 task-file 생성 함수를 가린 이름 충돌이었다. 이후 변경은 TEST1파일의 import/호출 이름 두 곳뿐이고 다른2062파일·생산9파일은 같다. 수정 후 **영향5파일96건 수집·실행·통과, 별도 동일 실행 LOCAL 통합1건 통과**, 실패/오류/skip0이다. 기존 실패4 literal nodeid를 모두 재실행했다. 신규 전용205건(계약37/S1 162/전송6)은 넓은 회귀에서 모두 통과했고 재실행과 합산하지 않는다. **새 최종 source에서4629건 전부 녹색 또는 전체 회귀 완료라고 주장하지 않는다. 전체 수집/실행0**이다.

정적4+영향 수집1/mypy9·기존 BPF/wire/reference 호환268·구형 window27·동일 생산 bytes의 offline build3/import2·signed Raw520273/524288(여유4015)를 확인했다. 먼저 발견한 무결속 진단의 공통 뷰 노출 회귀는 producer에서 수정했다. 초기 후보723통과/13실패의 부분 실행·명시 SIGINT 취소, TEST capacity helper와 고정3묶음 전송 기대값 보정, 재현 실패·준비 로그는 보존하고 최종 통과에 가산하지 않았다.

실제 클러스터 작업은 같은 Spark/helper·권한/mount·기존 설치/제품의 **읽기 전용22+27명령**이다. 제품6/image718·payload770/regular46/기존22prefix·옛 봉인445/SQL62/uv.lock/원본11/동결45를 보존했다. 새 GPU/hook/host 설치·설정/RBAC·제품 rollout·업무 source/Unknown/Credit/slot/정산 쓰기·Unknown 재조회·DB35 접근0이다. LOCAL의 Ready→Create→v2/v4 binding→Start→32-frame Raw→사용자 뷰→API ACK 유실/keyless 재시작·window archive·비영 Credit 불변은 실제 GPU 반환/fence·제품 source/S1·LWS 정산 수용이 아니다. 구형 image718을 새 v2/v4 설치 수용으로 재표기하지 않는다.

최종 source2063 SHA `3e046061`(넓은 회귀 `82e67a8c`)·봉인602개/audit `5751b6ca`/result `b9936428`이다. private `/tmp/gp817-window.l5jEz682`에 source pin·literal nodeid/JUnit·준비/실패/취소·검토·커밋 후 대조를 구분해 보존한다. 자기 시험 live0이다.

**다음 P1-O3/R2-A 개발·시험:** exact580 적격 inventory/physical backend의 미해결 효과·공유/위임/지연·전체 FD/VMA와 독립 allocation/end/fence를 닫고, 같은 공식 설치의 원래 source/S1/current·native 실행 경계·내구 Raw/archive/headACK를 실제 수용한다. 이어 같은 사용자 GPU/LWS 비영 중앙 정산·지원 실제 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전체 회귀다. 이번9모드 연결·완료 OS/같은 ALL 거절을 반복하거나 선택 진단을 추가하지 않는다. 공용 queue birth를 모든 실행의 새 필수로 강제하지 않는다. **첫 팀 사용 배포판 미완료**다.

## v0.816 이력 — P1-O3/R2-A CPU consumer 연결·물리/source 수용 계속

[구현 계약](../../design/original-control-queue-receipt.md) · [검증 기록](../../evidence/original-control-queue-receipt-2026-10-20.json).

원래 native/task·공개 copy120에 private MQI ordinal·직접 CPU expected-poll을 연결했다. 새 명시 mode를 기존 actor/S1 COMMIT 후 해석·archive/headACK·재전송·철회/CAS·불변 Gap에 통합했다. 전역 guard2hook은 기존7개 LR-only site를 재사용하며 queue birth·모든 reset 부재를 인증하지 않는다. 직접 sample의 첫 추가 head read 실패도 시도를 소비하게 보강했다. 기본 profile·Core19·회계·옛 Raw/Gap은 유지한다.

고정 source2059에서 **관련113파일3880건 수집·실행·통과, 실패/오류/skip0**이다. 주 회귀112파일3875건의8개 literal shard/JUnit과 별도 필수 경계1파일5건을 대조했다. 신규 전용123건(program21/decode41/capture19/codec10/S1 18/delivery14)과 기존 copy의 초기 read-failure1건을 추가했다. 정적4+주 수집1/mypy9·기존 byte 호환268·offline build3/import2·최대 signed Raw520273/524288(여유4015) 통과다. **전체 수집/실행0**이며 준비/취소 결과와 과거 회귀를 합산하지 않는다.

새 최종 실제 Spark: native404/task4·copy240·관측 MQI1·bound poll120·control 응답 metadata32다. call34의 TX9/RX10/receipt5와 RPC/control status0·반환 rmctrlFlags66056/accessRight0을 연결했다. 공개 rpc.c의 TX zero 초기화/RX 반환 cache metadata 사용을 대조해 잘못된 출력-field 동등 비교를 고쳤다. 입력 scalar·paramsSize·rmapiRpcFlags 비교는 유지하고 출력 metadata를 권한/조회/무효과로 해석하지 않는다. unbound448(TX151/RX151/poll146)과 다른 function receipt88은 미해결이다. 첫 후보 Raw와32건 거절, 준비/중단 로그를 보존했다.

CUDA25(0:22/예상600:3)/16KiB·원래 pidfd 양성 Exited/waitpid exit0 뒤 seal·private Raw file+directory fsync ACK 후 해석·오류/miss0·자기 FD/cgroup/controls/siblings 원복을 확인했다. source92모듈 memory overlay이며 제품 source/S1·중앙 ACK·payload 전체/queue incarnation·firmware/GPU 반환·독립 fence·LWS 정산 수용이 아니다. 제품6/image718·설치770/46/22prefix·이전520/SQL62/uv.lock/원본11/동결45를 보존했다. DB35·host 설정/RBAC/권한·제품 rollout·업무 source/Unknown/Credit/slot/정산 쓰기·Unknown 재조회0이다.

봉인445개/audit `36242e0a`/result `4a51774c`·source2059 SHA `80fa45a7`를 감사 종료 후 재대조한다. private `/tmp/gp816-queue.UcXwJYE9`에 literal nodeid/JUnit·준비/취소·원문·ABI·정리·최종 검토와 커밋 후 상태를 구분해 보존한다. 자기 시험 live0이다.

**다음 P1-O3/R2-A 개발·시험:** exact580 inventory/physical backend의 원래 효과·unbound/payload 공백과 native 실행 전 실제 source/S1/current를 결속한다. 이번 CPU consumer 연결을 반복하지 않는다. 공용 queue birth는 선택 backend의 구체 공백에 필요할 때만 요구하며 모든 사용자 실행의 새 선행 조건으로 추가하지 않는다(기존 경계5건 재확인). 독립 allocation/end/fence·FD/VMA → 같은 사용자 LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수를 완결한다. 선택 진단 확대·완료 OS/같은 ALL/RPC 거절 반복으로 종료를 미루지 않는다. **첫 팀 사용 배포판 미완료**다.

## v0.815 이력 — P1-O3/R2-A 공개 control120 실제 연결·queue/전체 수용 잔여

[구현 계약](../../design/original-control-copy-prefix.md) · [검증 기록](../../evidence/original-control-copy-prefix-2026-10-20.json).

원래 native/task와 공개 복사2hook을 연결하고 S1 COMMIT 후 해석·전송/archive/headACK·canonical base64/legacy hex 호환을 구현했다. 구간 밖 entry는 미해결 metadata로 보존하며 늦은 채택·오류 무시·Core 확대·새 회계기는 없다. 고정 source2050에서 **관련106파일3751건 수집·실행·통과, 실패/오류/skip0**이다. 신규 전용123건, 정적5/mypy8·호환262·offline build3/import2·signed Raw516031/524288(여유8257) 통과, 전체 수집/실행0이다. 준비 sandbox3208통과/542오류/1실패는 별도 보존·가산0이다.

새 실제 Spark는 native404/task4·bound240/control120:64/opaque80:176·unbound entry302·오류/miss0다. call34 TX/RX120/scalar/992/flags0/status0/reserved-zero와 CUDA25/16KiB·원래 pidfd 양성 종료·private fsync ACK·자기 정리를 확인했다. ARM64 C ABI12도 통과했다. 제품 source/S1·중앙 ACK·payload 전체/queue incarnation/reply 소비·GPU 반환/fence·LWS 정산 증거는 아니다. 두 초기 실패 Raw를 고치지 않고 보존했다. 제품6/image718·설치770/46/22prefix·옛577/SQL62/uv/원본11/동결45, DB35·Unknown 불변이다.

**다음 필수 구현·시험:** P1-O3/R2-A의 원래 queue incarnation·reply consumer·전체 payload/불명확 효과·unbound302·FD alias/held reference/동시 close/OS-event/map/Host HAL/GSP 수명이다. 같은 공식 설치 실제 source/S1/내구 Raw/archive/headACK와 원래 사용자 종료 → 독립 allocation/end/fence → 같은 LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 사용자 여정 → 고정P3/RC·전수 순서를 유지한다. 반복 승인·완료 OS/RPC 실패 재시도·선택 기능으로 우회하지 않는다. **P1/첫 배포판은 아직 닫지 않는다.**

## v0.814 이력 — P1-O3/R2-A RPC 거절 확인·공개 복사 연결이 다음

[구간 계약과 실제/로컬 경계](../../design/firmware-control-interval.md) · [검증 기록](../../evidence/firmware-control-interval-2026-10-20.json).

BinaryApi call34의 원래 native/task/arg-copy·중첩/CAS·COMMIT 후 해석·기존 전송/archive/headACK 연결을 로컬 구현했다. 최종 source2041 관련17파일469건 수집/실행/통과(신규93), 실패/오류/skip0이다. 보강 전100파일3626통과는 준비 결과로만 보존한다. 전체 수집/실행0, offline build3/import2·호환262·정적5/mypy10 통과다. Raw523004/524288, 여유1284다. 원래 opaque/Gap·Unknown과 중앙 회계는 그대로다.

실제 같은 Spark의 RPC 비활성 entry 등록은 errno22로 거절됐고, 동일 조건의 공개 `os_mem_copy` entry/return 등록은 성공 후 FD 정리됐다. ftrace 누락만을 커널 금지로 해석하지 않고 symbol·blacklist768범위·실제 등록을 대조했다. enable/BPF/GPU·영구 host/RBAC/권한·제품 rollout/정산 변경0이다. RPC ABI5는 LOCAL/실제 ARM64, 공개 copy/control-prefix ABI12는 LOCAL만 통과했다(ARM64 추가2 timeout, 가산0). 제품6/image718·기존 설치 및 Raw·SQL62/uv/원본11/동결45 보존이다.

**다음 필수 구현·시험:** P1-O3/R2-A의 공개 복사120byte prefix와 원래 호출/queue 수명 결속, serialization·continuation·오류/경쟁/재시작·wire 한도 및 승인 범위의 실제 수집이다. 현재 RPC 진단 모드는 실제 수집 미수용이며 거절 지점을 재시도/offset 우회하지 않는다. 같은 공식 설치 source/S1/내구 Raw/headACK와 원래 사용자 종료 → 독립 allocation/end/fence → 같은 LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 사용자 여정 → 고정P3/RC·전수를 계속한다. 이 증분으로 P1 또는 첫 배포판을 닫지 않는다.

## v0.813 이력 — P1-O3/R2-A Subdevice 계약·BinaryApi/FD·물리 수용 잔여

[Subdevice Core 계약·우회 차단](../../design/subdevice-core-queries.md) · [검증 기록](../../evidence/subdevice-core-queries-2026-10-20.json).

원래 live class0x2080와 정확한 ABI에 결속한 6계약을 기존 native/policy replay·S1 COMMIT·전송/archive/headACK에 연결했다. 명시 replay의 class/ABI 거절 뒤 legacy READS fallback도 차단했다. 전역 READS·별도 legacy record와 기존 Core13 tuple은 보존한다. **BUS_GET_INFO_V2의 CLEAR selector와 불명확한 BinaryApi를 조회로 허용하지 않는다.** GID 캐시 초기화·FB/GPU_INFO의 선택 HAL/firmware 출력 미관측을 명시했다. 새 source·회계기·hook·wire·host/권한 변경0이다.

고정 source2033에서 **관련14파일585건 수집·실행·통과, 신규157(Core60/Subdevice65/S1 18/전송14), 실패·오류·skip0**이다. 8개 literal shard의 JUnit과 선택 nodeid를 대조했다. 정적6/mypy3·offline build3/import2·기존 BPF/wire/reference256 비교·최대 signed Raw522603/524288(여유1685) 통과다. 전체 수집/실행0이며 v0.812의3378건을 최신 통과 수에 합산하지 않는다. 준비257통과/2실패와 별도 focused17통과/2실패는 legacy 비교 기대값 오류로 보존/가산0이다. 새 /tmp PG/API/archive에서 재전송·ACK 유실·키 없는 재시작·동시 중복·철회·불변 Gap·비영 Credit/예약/quota 불변을 검증했다.

공개 archive30파일과 LOCAL/같은 Spark ARM64 C ABI19단언을 대조했다. ARM64는 읽기 전용 stdin syntax 검사이며 local fallback 보강 전 수행됐다. 같은 preprocessed SDK bytes를 사용하며 새 GPU/BPF 수집은 아니다. 현재 환경·권한/mount와 제품6/image718·payload770/regular46/기존22prefix 해시 보존을 확인했다. DB35·Unknown 재조회·제품 rollout/RBAC·업무 source/Unknown/Credit/slot/정산 쓰기0이다.

**봉인 v0.811 실제 Raw의 파생 재생**에서 Core12→16(FB30/31·GID32·기존 Device33)을 확인했다. reference4/퇴역 확정0·Free15 의무1/missing-object1·외부 수신자2·opaque/failed63·uncertain309은 남는다. 다음 미분류는 **call34/class0x2081/control0x20810108/992byte BinaryApi**다. 나머지 신규4계약의 실제 실행, 전체 FD/GPU/fence·제품 source/S1/중앙 ACK·LWS 비영 정산 수용은 주장하지 않는다. 원본 Raw/닫힌 Gap을 변경하지 않았다. raw271/audit `d20ad968`/result `e2a2abe7`·옛295/SQL62/uv.lock/원본11/동결45 보존·자기 live0이다.

**다음 P1-O3/R2-A 개발·시험:** BinaryApi call34의 원래 입력 출처·payload/dispatch·공개/firmware 경계를 검증한다. 미확인 효과는 건너뛰지 않고 BUS CLEAR도 원래 selector 없이 승격하지 않는다. FD alias/held reference·동시 등록/close·rollback·OS-event/map·Host HAL/output 및 전체 cached-client/GSP 수명도 잔여다. 이어 같은 공식 설치 source/S1/내구 Raw/headACK·user cut/pidfd 종료 → 독립 allocation/end/fence → 같은 사용자 LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. **첫 팀 사용 배포판 미완료**다.

## v0.812 이력 — P1-O3/R2-A Device 계약·Subdevice/FD·물리 수용 잔여

[Device Core 계약·예외](../../design/device-core-queries.md) · [검증 기록](../../evidence/device-core-queries-2026-10-20.json).

원래 live Device class0x80와 정확한 NVOS54/32byte header·6개 command/payload ABI·성공/입력 불변 조건을 **기존 native/policy replay·actor/S1 COMMIT·전송/archive/headACK**에 연결했다. 전역 READS/새 source·회계기·hook·host 설치·권한·과거 Raw/닫힌 Gap 변경0이다. Core 참조 의미만 분류하며 출력/전체 GPU 수명을 추정하지 않는다. class-list 캐시 초기화, channel invalid-ID 성공 및 Host SOC의 sizeof(pointer) 초기화 예외를 명시한다. 실제 모듈 SOC 길이8은 정적 확인했으나, 실제 HAL/출력 backing 범위/안전성은 미관측이다.

**관련92파일 3378건 수집·실행·통과, 신규143(Core60/Device51/S1 18/전송·wire14), 실패/오류/skip0**이다. source2030은 8개 literal shard·원문 재생·offline build에서 고정됐다. 정적5/mypy1·offline build3/import2·기존226+정책18+등록6+파일6 byte 호환·최대 signed Raw522603/524288(여유1685)을 통과했다. 기존 Core7 tuple 보존과 자동 parameter ID 순서 변경을 별도 검사했다. 준비229/초기 TEST descriptor·tuple/oracle·sandbox mapping·사적 helper 오류는 보존/가산0이며 **전체 수집/실행0**이다.

LOCAL 합성으로 6계약의 class/ABI/실패·퇴역·재사용·겹친 정책·duplicate 참조, S1 COMMIT/CAS·철회·fork·commit 불확실성·닫힌 Gap을 검사했다. 새 /tmp PG/API/archive에서 ACK 유실·키 없는 재시작·동시 중복·비영 Credit hold/예약/quota 불변을 검증했다. SDK/header/dispatch/handler26파일·의존 header11개와 LOCAL/현재 Spark ARM64 C ABI 단언19개를 대조했다.

**새 실제 CUDA 수집이 아니라 v0.811 봉인 실제 Raw의 재해석**이다. Core7→12는 Device call21/22/23 및 뒤의 기존 root query24/26이며, 원래 생성 call28/29를 처리해 진단 reference2→4(세대7/20/28/29)다. 퇴역 확정0·Free15 의무1/missing-object1·외부 수신자2·opaque/failed63·uncertain313·다음 미분류 call30/0x20801303/1028byte는 남는다. 실제 나머지 Device3계약·제품 source/S1·중앙 ACK·전체 FD/GPU allocation/end/fence·LWS 비영 정산 수용을 주장하지 않는다.

현재 환경·권한·설치 해시의 읽기 전용 재검사와 제품6/image718·payload770/regular46/기존22prefix 보존을 확인했다. 새 GPU/BPF 실행·host/권한·업무 source/Unknown/Credit/slot/정산 쓰기·Unknown 재조회·DB35 접근0이다. Raw24frame256528byte·기존41hook/66map/FD192 형식은 그대로다. raw295/audit `a8f052c9`/result `cc9861b1`·옛438/SQL62/uv.lock/원본11/동결45 보존·자기 live0이다.

**다음 P1-O3/R2-A 개발·시험:** Subdevice call30의0x20801303부터 이어지는 조회/상태 변경을 묶어 ABI·handler·GSP 경로·실패/경쟁/재시작을 검증한다. FD alias/held reference·실패 rollback/동시 등록/close·OS-event/map·Host HAL/output 미확인도 유지한다. 이어 같은 공식 설치 source/S1/내구 Raw/headACK·user cut/pidfd 종료 → 독립 전체 allocation/end/fence → 같은 사용자 LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. **첫 팀 사용 배포판 미완료**다.

## v0.811 이력 — P1-O3/R2-A 저장된 client 출처 수용·전체 FD/GPU 잔여

[원래 client 출처 계약](../../design/original-client-context.md) · [검증 기록](../../evidence/original-client-context-2026-10-20.json).

명시 client-context mode를 기존 actor/S1 COMMIT·v2 전송/archive/headACK에 연결했다. 보호된 constructor를 우회하지 않고 공개 getter 4hook에서 **실제로 저장된 ProcID와 clientOSInfo**를 원래 native/root/task/start 및 private-file 세대에 결속한다. 중첩 depth/선택·phase CAS, 재검사, 실패·누락·변조 Gap과 늦은 채택 금지를 유지한다. 새 source/회계기·host 설치/RBAC/권한·전역 READS 확대·옛 Raw/닫힌 Gap 변경0이다.

**관련89파일 3235건 수집·실행·통과, 신규104(program36/decode22/resolver·profile14/S1 18/전송·wire14), 실패/오류/skip0**이다. source2027은 8개 literal shard·실제 수집68modules·offline build에 걸쳐 고정됐다. 정적5/mypy10·offline build3/import2·기존226+정책18+등록6+파일6 byte 호환을 통과했다. Raw24frame256528byte는 그대로이며,41hook/66map/FD192·map-value866464byte(커널 오버헤드 제외)·private active80→128이다. 최대 signed Raw522603/524288(여유1685)다. 준비 실패/부분 성공·초기 ABI/VM/oracle/mypy·sandbox build 오류는 보존/가산0, **전체 수집/실행0**이다.

새 실제 Spark CUDA25(0:22/예상600:3)/16KiB에서 root 생성1/4의 저장된 PID가 원래 worker와 일치하고, pOSInfo/source가 각각 private 세대1/2에 결속됨을 확인했다. native404/task4·private34/정리 반환34·등록9·Core7·copied 정책2·miss0이다. 원래 pidfd 양성 종료/exit0 뒤 private Raw file+directory fsync ACK 후 해석했다. 자기 FD/cgroup/controller/sibling 원복과 제품6/image718·설치770/46regular/기존22prefix 해시 보존을 확인했다.

LOCAL 합성 S1 COMMIT/CAS·철회·fork·commit 불확실성·닫힌 Gap과 새 /tmp PG/API/archive의 ACK 유실·키 없는 재시작·동시 중복·비영 Credit hold/예약/quota 불변을 검증했다. **실제 private ACK와 cached 필드 관측은 제품 source/S1·중앙 ACK·전체 cached-client/FD/GPU 수명·독립 fence·사용자 LWS 정산 완료가 아니다.** reference2/퇴역 확정0·Free15 미확인 의무1/missing-object1·미분류 call21/control0x801402/3byte를 유지한다. DB35·업무 source/Unknown/Credit/slot/정산 쓰기·Unknown 재조회0이다.

raw438/audit `5ac35371`/result `5cde9726`·옛447/SQL62/uv.lock/원본11/동결45 보존·자기 live0이다.

**다음 P1-O3/R2-A 개발·시험:** 정확한 Device class0x80/control0x801402의 양쪽 handler·inline3byte ABI·wrapper와 실패/퇴역/재사용/경쟁 replay를 검증하고, FD alias/held reference·실패 rollback/동시 등록/close·OS-event/map 수명을 연결한다. 이어 같은 공식 설치물 source/S1/내구 Raw/headACK·원래 user cut/pidfd 종료 → 독립 전체 allocation/end/fence → 동일 사용자 LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. **첫 팀 사용 배포판 미완료**다.

## v0.810 이력 — P1-O3/R2-A private 파일 정리 수용·clientOSInfo/전체 FD 잔여

[파일 세대·정리 반환 계약](../../design/original-unix-file-generations.md) · [검증 기록](../../evidence/original-unix-file-generations-2026-10-20.json).

명시 Unix private-file mode를 **기존 actor/S1 COMMIT·v2 전송/archive/headACK**에 연결했다. 원래 성공 open만 새 세대를 만들고, 같은 공개 최종 정리 entry/return·전체 세대 CAS·재사용·held file 일치 및 모든 native 호출 출처를 연결한다. FD 숫자/kernel 주소를 내보내거나 늦게 객체를 채택하지 않는다. 공개4hook 추가로37hook/64map/FD178, map-value816224byte(커널 오버헤드 제외), private active64→80, Raw24frame256528byte다. 새 source/회계기·host 설치/RBAC/권한·전역 READS 확대·옛 Raw/닫힌 Gap 변경0이다.

**관련84파일 3131건 수집·실행·통과, 신규111(program40/decode28/layout11/S1 18/전송·wire14), 실패/오류/skip0**이다. 고정 생산 source에서 주72파일2359건을 실행한 뒤, 해당 cohort 밖의 오래된 공유 TEST fixture 기본값만 보완하고 12파일772건을 추가 실행했다. 생산 구현·실제 수집65modules는 두 snapshot에서 동일하며, 보완한 helper의 native 함수는 주 cohort에서 호출하지 않는다. 초기37실패/65통과를 BASE에서도 그대로 재현했다. 최종 source2019, 정적5/mypy12·offline build3/import2·기존226+정책18+등록6 byte 호환·최대 signed Raw521802/524288(여유2486) 통과다. 준비 실행·초기 producer/VM/fixture/mapping/사적 검증 실패는 봉인하고 가산0이다. **전체 수집/실행0**, 첫 배포판 전수 수용은 남는다.

LOCAL 합성 native로 S1 COMMIT/CAS·철회·fork·commit 불확실성·원래 Gap을, 새 `/tmp` PG/API/archive로 ACK 유실·키 없는 재시작·동시 중복·partial/revoked/missing/reorder/early-end·비영 Credit hold/예약/quota 불변을 검증했다. 합성 증거는 실제 source/fence/회계 권위가 아니다.

같은 승인 Spark의 공개 archive7파일·BTF/file184/private_data+24·실제 최종 free disassembly를 대조했다. **새 실제 CUDA25(0:22/예상600:3)/16KiB**에서 native404/task4·private 세대34/최종 정리 반환34·native 출처404/404·등록9건/target세대2·miss0을 관측했다. 원래 pidfd를 GPU 전에 보유하고 양성 종료/exit0 뒤 private Raw file+directory fsync ACK를 받았다. 자기 FD/cgroup/controller/sibling 원복과 제품6/image718·설치770/46regular/기존22prefix 해시 보존을 다시 확인했다. 보호된 rm_cleanup 지점은 disabled errno22 거절을 보존하며 우회0이다.

**private 저장소 정리 반환은 전체 Unix FD alias/참조 수명·cached ProcID·GPU 물리 반환·독립 fence·제품 source/S1·중앙 ACK·사용자 정산 완료가 아니다.** native reference2/퇴역 확정0·Free15 미확인 의무1/missing-object1·외부 수신자2·미분류 call21/control0x801402/3byte를 유지한다. DB35·제품 rollout/RBAC/host 설치·업무 source/Unknown/Credit/slot/정산 쓰기·Unknown 재조회0이다.

raw447/audit `72a9c15c`/result `946852fd`·옛391/SQL62/uv.lock/원본11/동결45 보존·자기 live0이다.

**다음 P1-O3/R2-A 개발·시험:** 이번 native/private 출처를 원래 root client 생성·clientOSInfo 선택·cached ProcID에 연결하고, FD alias/held reference·실패 rollback/동시 등록/close·OS-event/map·정확한0x801402를 검증한다. 이어 공식 같은 설치 source/S1/내구 Raw/headACK·원래 user cut/pidfd 종료 → 독립 전체 allocation/end/fence → 동일 사용자 LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. **첫 팀 사용 배포판 미완료**다.

## v0.809 이력 — P1-O3/R2-A 등록 연결 관측·FD 전체 수명 잔여

[원래 등록 연결 계약](../../design/original-unix-registration.md) · [검증 기록](../../evidence/original-unix-registration-2026-10-20.json).

정확한 root class0x41/0x202/40바이트 조회를 기존 native replay에 연결하고, **명시 Unix registration mode**를 기존 actor/S1 COMMIT·v2 전송/archive/headACK에 연결했다. 원래 kernel nvfp/argcopy의 entry/return에서 selector 분류·ctl/held file 존재·type·정확한 경계값 일치만 보존한다. FD 숫자/포인터를 내보내거나 늦게 FD를 채택하지 않는다. 기존33hook/57map/FD159·22frame255440byte이며 private active 값만32→64(+32768byte), map-value794560byte(커널 오버헤드 제외)다. 새 권한/host 설치/source/회계기·전역 READS 확대·옛 원문/닫힌 Gap 변경0이다.

고정 source2011에서 **관련67파일2248건 수집·실행·통과, 신규75(program16/decode24/S1 18/전송7/Core10)와 기존 추가 회귀26, 실패/오류/skip0**이다. 합성 S1 COMMIT/CAS·철회·fork·commit 불확실성·불변 Gap, 새 /tmp PG/API/archive의 ACK 유실·키 없는 재시작·동시 중복·비영 Credit hold/예약/quota 불변을 검사했다. 정적5/mypy12·offline build3/import2·기존226 BPF/wire/reference 비교·최대 signed Raw518800/524288(여유5488)도 통과했다. 준비2248·121/51/1과 worker oracle 형식 조기 거절 보강·초기 VM/MODE fixture·sandbox mapping/cache·사적 검증 예상 참조 수 오류는 별도 보존/가산0이다. **전체 수집/실행0**이며 first-release 전수 수용은 남는다.

공개 archive7파일·실제 module/disassembly와 LOCAL/실제 ARM64 C ABI 단언7개를 대조했다. **새 실제 Spark 단일 CUDA25(0:22/예상600:3)/16KiB**에서 source62modules·native404/task4·등록 연결9건·Core7·copied 정책2와 probe miss0을 검증했다. 원래 pidfd를 GPU 전에 보유하고 양성 종료/exit0 뒤 private Raw file+dir fsync ACK를 받았다. 자기 FD/cgroup/controller/sibling 원복과 제품6/image718·설치770/46/22prefix 보존을 확인했다.

관측 native reference2/퇴역 확정0·Free15 미확인 의무1/missing-object1·외부 수신자2·opaque-or-failed63/uncertain321을 유지한다. **등록9건은 완전한 FD generation/close-deferred·cached ProcID 증거가 아니며**, 다음 미분류는 call21/control0x801402/3바이트다. native release/프로세스 종료/private ACK는 제품 live source/S1·중앙 ACK·전체 GPU/독립 fence·사용자 정산 수용이 아니다. DB35·제품 rollout/RBAC/host 설치·업무 source/Unknown/Credit/slot/정산 쓰기·Unknown 재조회0이다.

raw391/audit `119edf5b`/result `18505194`· 옛150/SQL62/uv.lock/원본11/동결45 보존·자기 live0이다.

**다음 P1-O3/R2-A 개발·시험:** 원래 Unix FD generation/open-close/held reference/deferred cleanup·clientOSInfo/cached ProcID·OS-event/map과 정확한0x801402 계약을 연결하고 실패/rollback·동시 등록/close·FD 재사용·재시작/현재성·필요한 실제 수집을 검증한다. 이어 공식 같은 설치 source/S1/내구 Raw/headACK·원래 user cut/pidfd 종료 → 독립 전체 allocation/end/fence → 동일 사용자 LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. **첫 팀 사용 배포판 미완료**다.

## v0.808 이력 — P1-O3/R2-A Free 의무 보존·0x202/Unix 수명 잔여

[미관측 Free 계약](../../design/unobserved-native-free.md) · [검증 기록](../../evidence/unobserved-native-free-2026-10-20.json).

기존 copied-policy mode의 같은 native replay에서 **성공한 미관측 NVOS00 Free를 별도 미확인 의무로 기록**한다. 원래 live client·정확한0x29/16바이트·성공 status 두 개·불변 scalar·nonroot 조건에만 적용한다. 기존 `missing-object`는 삭제하지 않으며, 앞선 퇴역 generation은 후보일 뿐 현재 객체로 채택하지 않는다. 나중 root Free 뒤에도 의무가 남는다. 실패·입력 변경·이전 opaque·겹친 변경은 기존 차단을 유지한다. 미관측 Free만으로 무관한 관측 참조 전체를 오염시키지 않되, 캐시 무효화 가능성이 있으므로 read/no-op·객체 부재·물리 반환으로도 취급하지 않는다. 전역 READS/Raw/wire·새 source/회계기·과거 원문/Gap 변경0이다.

고정 source2004에서 **관련62파일2147건 수집·실행·통과, 신규65(Free58/전송7), 실패/오류/skip0**이다. 같은 합성 S1 COMMIT/CAS·철회·commit 불확실성·fork·닫힌 Gap, 전송/API/archive의 ACK 유실·키 없는 재시작·동시 중복·비영 Credit hold/예약/quota 불변을 새 /tmp fixture로 시험했다. 별도 합성 변형4096/삽입 Free85930은 native generation/parent/origin/퇴역 시계와 잔여 의무를 대조했으며 pytest 수에 가산0이다. 정적5·mypy2·offline build3/import2·기존226 BPF/wire/reference 비교·signed Raw518804/한도524288도 통과했다. 준비193/7·초기 mypy tuple/set 변수명 충돌을 별도 보존하며 **전체 수집/실행0**이다.

공개 archive7파일의 NVOS00 wrapper·compatibility NULL-resource 분기·object별 캐시 무효화를 대조했다. **새 실제 수집이 아닌 v0.807 Spark 원문의 재해석**에서 call15 의무1과 기존 missing-object1을 보존하고 call16 재생 뒤 **다음 미분류 call17/0x202/40바이트**를 확인했다. 관측 참조1/퇴역 확정0·Core6·외부 수신자2·후속 uncertain324/opaque-or-failed63을 유지한다. 실제 source/S1/headACK·cached ProcID·Unix FD·전체 GPU/독립 fence·정산 수용이 아니다. 이번 cluster GET/쓰기·설치/rollout/host/RBAC·업무 source/Unknown/Credit/slot/정산 쓰기·DB35 접근0이며 제품 live 상태는 재조회하지 않았다.

raw150/audit `49ecf44b`/result `8c2d5fb8`· 옛310/SQL62/uv.lock/원본11/동결45 보존·자기 live0이다.

**다음 P1-O3/R2-A 개발·시험:** 정확한0x202 class/ABI/handler, REGISTER_FD/OS-event/map과 실제 Unix FD generation·refcount/실패 rollback·close-deferred·cached ProcID 출처를 연결하고 실패·경쟁·재사용·재시작·필요한 새 실제 수집을 시험한다. 이어 공식 같은 설치 source/S1/내구 Raw/headACK·사용자 cut/원래 pidfd 종료 → 독립 전체 allocation/end/fence → 동일 사용자 LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. **첫 팀 사용 배포판 미완료**다.

## v0.807 이력 — P1-O3/R2-A Core 분류/새 실제 검증·Free/Unix 수명 잔여

[Core/Unix FD 경계 설계](../../design/core-control-fd-boundary.md) · [검증 기록](../../evidence/core-control-fd-boundary-2026-10-20.json).

원래 live root/object generation과 정확한 class/control/payload ABI에 결속한 **Core6건의 query/ID-validation 분류**를 기존 native replay에 연결했다. 전역 READS를 늘리지 않고 실패·입력 변경·퇴역/늦은 채택·겹친 정책·이전 불확실성을 보존한다. 여섯 명령은 RmGetDeviceFd의 기본 skip 경로이며 별도 device-ref 명령0xfd0104/0xe00101과 구분한다. Core0x215 검증은 Unix0xd4의 실제 FD 부착이 아니다. 기존 FD/REGISTER_FD 링크·close/deferred·cached ProcID·physical/accounting 권위는 여전히 미확립이다.

고정 source2002에서 **관련60파일2082건 수집·실행·통과, 신규76(Core S1 4 포함), 실패/오류/skip0**이다. 정적5·mypy3·offline build3/import2·기존226 BPF/wire/reference 비교도 통과했다. SDK archive13파일/실제 C header ABI6개를 대조했다. 최대 signed Raw518804/한도524288·여유5484byte는 그대로다. 준비154 두 번/초기 include·fixture 메타데이터·로그 충돌은 보존하고 최종 통과에 가산0, **전체 수집/실행0**이다.

같은 승인 Spark/node/helper/boot/module·권한/mount를 재확인한 **새 실제 실행**에서 source59 modules·기존33hook/57map/FD159·map-value761792byte·CUDA25(0:22/예상600:3)/16KiB를 검증했다. 원래 pidfd를 GPU 전에 보유하고 양성 종료/exit0 뒤 Raw22frame255440byte·private file+directory fsync ACK 후 해석했다. 자기 FD/cgroup/controller/sibling 원복·정확한 자기 빈 cgroup 제거와 제품6/image718·설치770/46/기존22prefix 보존을 확인했다. 초기 두 준비 시도는 로그 이름 충돌로 GPU 전 종료됐다. 제품 source/S1/중앙 ACK·물리 반환·비영 정산 수용은 아니다.

native404/task4·정책2건과 Core6건(call8..13)을 결속했다. **관측 reference1/퇴역 확정0**이며 call15 성공 Free의 `missing-object`·후속 uncertain326/opaque-or-failed63을 보존한다. descriptor18/참조0·virtual route18/참조0·system44/contiguous45/DMA109의 native release 표시는 전체 GPU/물리 권위가 아니다. Unix disabled qualification에서는 open/close/dev_get/dev_put와 outer `nvidia_unlocked_ioctl`의 entry/return 등록·FD 정리가 성공했다. 정확한 이름 nvidia_ioctl/RmGetDeviceFd는 symbol/ftrace에 없었다. 추가 Unix BPF/link/활성 sample·FD 수집은0이다.

raw310/audit `33c0364b`/result `7ff4a8fb`·옛157/SQL62/lock/원본11/동결45 보존·자기 live0·DB35/제품 설치/rollout/RBAC/새 host service/업무 source/Unknown/Credit/slot/정산 쓰기0이다.

**다음 P1-O3/R2-A 개발·시험:** 공개 build RS_COMPATABILITY_MODE=1의 미관측/idempotent Free(call15)를 모델링한다. 없는 resource도 NV_OK일 수 있으므로 상태 성공을 부재/물리 반환으로 해석하지 않되, 관측 참조와 미확인 외부 의무를 분리해 불필요한 전체 오염도 줄인다. 중복 Free·재사용·실패·경쟁·현재성·재시작·원래 Gap을 시험한다. 이어 정확한0x202/REGISTER_FD/OS-event/map·실제 Unix FD generation/rollback/close-deferred·cached ProcID와 필요한 새 실제 수집 → 공식 같은 설치 source/S1/Raw/headACK·user cut/원래 pidfd 종료 → 독립 전체 allocation/end/fence → 같은 사용자 LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. **첫 팀 사용 배포판 미완료**다.

## v0.806 이력 — P1-O3/R2-A PID 목록·참조 재생 / control·cached ProcID 잔여

[PID 정책·참조 계약](../../design/inherited-policy-replay.md) · [검증 기록](../../evidence/inherited-policy-replay-2026-10-20.json).

원래 성공한 copied-policy mode에서만 PID 상속 목록의 교체·COMPOSE·REQUIRE·REVOKE를 해석하고 **기존 native reference replay**에 연결했다. 초기 미관측 목록은 빈 목록과 구분하며, target 숫자는 수신 PID가 아니다. REQUIRE는 권리를 부여하지 않고 조건부 allow mask도 실제 권한은 아니다. 알려진 목록 변경과 native 생성/duplicate/retirement를 분리하되 실패·미지원·이전 opaque·겹친 변경의 불확실성은 유지한다. 원래 root 호출의 task generation/start 출처를 기록하지만 cached ProcID·process birth를 증명하지 않는다. `0xd04` READS 추가/새 회계기/새 hook·host 설치/과거 Raw·닫힌 Gap 변경0이다.

고정 source2000에서 **관련59파일2006건 수집·실행·통과, 신규93(정책/참조59·모델링된 S1 34), 실패/오류/skip0**이다. 정적5·mypy3·offline wheel build3/import2·기존226 BPF/wire/reference 비교도 통과했다. 준비117/153 및 초기 수집 오류·C harness 초기 빌드 오류·sandbox cache 접근 실패는 보존하되 최종 통과 수에 가산하지 않았다. **전체 수집/실행0**이다.

공개 archive8파일·함수 본문8개를 대조한 성공 경로 C/Python 비교16384회 중 알려진 목록16141회가 일치했고, 미확인 초기 상속243회는 미확인으로 유지했다. 권한/컨테이너 stub을 사용하는 로컬 비교이지 실제 커널 실행은 아니다. 같은 원래 S1의 COMMIT/CAS·철회·commit 불확실성·재시작·fork·원래 Gap 보존은 합성 native fixture로 검증했다.

**새 실제 수집이 아닌 v0.805 Spark 원문의 재해석**에서 call5/6의 PID allow mask1→5와 client generation4의 변경을 확인했다. legacy client2/reference0은 그대로 보존하고 refined client2/reference1(퇴역 미확인)·외부 수신자 unresolved2를 별도로 보고한다. 다음 call8 `SYSTEM_GET_FEATURES(0x1f0)`부터 여전히 미분류/불확실하며 descriptor18/참조0·virtual route18/참조0을 유지한다. cached ProcID·global/cached rights·외부 위임/FD/VMA·전체 GPU·실제 source/S1/headACK·물리/fence·비영 정산 수용은 아니다.

raw157/audit `9a523da8`/result `2e6e20e8`·옛315/SQL62/lock/원본11/동결45 보존·자기 live0이다. 이 증분의 cluster GET/쓰기·설치/rollout·host 권한 변경·DB35·업무 source/Unknown/Credit/slot/정산 쓰기0이다. 기존 제품 live 상태는 재조회하지 않았다.

**다음 P1-O3/R2-A 개발·시험:** 정확한 control ABI/구현과 원래 client/process 관측을 연결한다. call8의 조회 후보를 근거로 분류하고, call11 **Core0x215의 ID 검증과 실제 FD 부착 Unix0xd4를 구분한다.** Core 반환/0xd4 누락으로 부착 부재나 fence를 추정하지 않는다. 부착/분리·참조/지연 수명·실패 원복과 cached ProcID 출처를 모델링하고 실패·경쟁·재사용·재시작·필요한 새 실제 수집을 검증한다. 이어 공식 같은 설치 source/S1/Raw/headACK·user cut/원래 pidfd 종료 → 독립 전체 allocation/end/fence/whole live source → 같은 사용자 LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. **첫 팀 사용 배포판 미완료**다.

## v0.805 이력 — P1-O3/R2-A 실제 정책 copy/S1 연결·원래 client PID 정책 잔여

[복사·S1 계약/실제/잔여](../../design/inherited-policy-kernel-copy.md)·[봉인 검증](../../evidence/inherited-policy-kernel-copy-2026-10-20.json). 실제 등록 가능한 공개 os_memcpy_from_user를 원래 NVOS54 control/source주소/길이/slot에 결속하고 성공 반환 뒤 kernel 목적지11바이트(8+3, padding 제외)만 수집한다. 실패 copy는 payload 부재·중첩/누락/현재성/CAS는 Gap·사용자 포인터는 비교만 한다. 기존 descriptor tag3/private active·22frame255440byte를 재사용하고 명시 개발 profile을 **기존 FD actor/S1·원문 COMMIT/해석·v2 전송/archive/headACK**에 연결했다. 새 회계기/권위0·옛 mode/Raw/닫힌 Gap 불변이다.

고정 source1997 **관련57파일1913수집/실행/통과·신규116(program58/decode19/S1 32/전송7)·실패/오류/skip0·정적5/mypy12·offline build3/import2 exit0·기존226 BPF/wire/reference 동일·전체 수집/실행0**이다. 준비58/16/4/116 가산0·최종 reader 중 source 변경/중단0이다. 최대 signed Raw518804byte/한도524288/여유5484byte·33link/66 miss counter 상한도 통과했다. LOCAL S1/새 `/tmp` PG/API/archive/headACK의 native는 합성이다.

새 실제 Spark 33hook/57map/FD159·map-value761792byte에서 **원래 정책 요청2건의 성공한 kernel copy**를 수집했다. native404/error0/task4·system44/contiguous45/DMA109·typed 구성요소·CUDA25(0:22/예상600:3)/16KiB·probe miss0·GPU 전 보유한 원래 pidfd 양성 종료/exit0 뒤 private Raw file+dir fsync ACK·자기 FD/cgroup/controller/sibling 정리를 확인했다. 실패한 초기 타입 연결/시험 FD 집계 두 시도는 GPU 전 종료/정리됐으며 별도 보존·가산0이다.

두 요청은 원래 call5/6의 **PID type4·mask1/action0, mask4/action4**, copy/control status 모두0이다. 공개 source는 type4의 target 정수를 수신 PID로 쓰지 않고 source/destination RM client cached ProcID(특정 kernel destination은 current process)를 비교한다. target 숫자를 worker/cut PID에 매칭하거나 control0xd04를 READS로 넣지 않는다. **위임/소유권은 미완료**로 client2/reference0·unclassified-control1/후속 uncertain336/opaque-or-failed63·18 route 참조None·task출처23/DMA 미관측 backing20을 보존한다. 실제제품 source/S1·중앙 ACK·user window/종료 결속·물리/fence·LWS 비영 정산/다중노드 수용은 아니다.

raw315/audit `418e8232`/result `a89e685e`·옛312/SQL62/lock/원본11/동결45·770/46/22prefix/제품6/image718 보존·자기 live0·DB35/업무 source/Unknown/Credit/slot/정산 쓰기0·Unknown 재조회/제품 설치/rollout0이다.

**다음 P1-O3/R2-A:** 공개 PID 정책의 권리/action/REQUIRE/COMPOSE/REVOKE와 원래 RM client/process 신원을 모델링하고 native 참조 생성/duplicate/retirement와 미해결 외부 위임을 분리·실패/경쟁/재시작/같은 Raw/S1·실제2정책을 검증한다. 이어 공식 설치물의 원래 source/S1/headACK·user cut/각 자원 구간/원래 pidfd 종료 → 독립 전체 allocation/end/fence/whole live source → 동일 사용자 LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. Unknown 우회·선택 확대0·**첫 팀 사용 배포판 미완료**다.

## v0.804 이력 — P1-O3/R2-A kernel-owned 정책 진단·공개 복사 경계 구현 잔여

[계약·로컬 구현·실제 지점](../../design/inherited-policy-observation.md)·[봉인 검증](../../evidence/inherited-policy-observation-2026-10-20.json). 기존 native 호출/descriptor/private active 공간으로 kernel-owned 공유 정책11바이트(8+3, padding 제외)·반환을 결속하는 명시 진단 수집/해석을 구현했다. 1024 원래 호출·22frame/255440byte 그대로이며 CAS/현재성/누락/중첩/입력·반환 변경은 Gap·원래 Raw/닫힌 Gap 불변이다. control0xd04는 READS가 아니며 위임/참조·물리/회계 권위는 false다. **새 진단은 제품 source/S1 profile에 미등록**이다.

source1990(기존 소스 집합에 metadata/example/lock40 추가 검증+신규 Python5) **관련53파일1797수집/실행/통과·신규75(program60/decode15)·실패/오류/skip0·정적5/mypy7·offline build3/import2 exit0·기존226 BPF/wire/reference 동일·전체 수집/실행0**이다. 준비53/15/75 가산0·최종 reader 중 source 변경/중단0이다.

**실제 payload·새 BPF verifier 수용은 미완료**다. 같은 승인 Spark/module의 정확한 handler는 kallsyms에 있으나 ftrace에는 없고, disabled entry/return 등록도 각각 errno22로 거절됐다. 같은 속성의 기존 os_lock_user_pages는 모두 등록/정리에 성공했다. 따라서 ftrace 부재만을 근거로 막은 것이 아니라 실제 지점 제약을 대조했다. 공개 **os_memcpy_from_user는 ftrace 존재·disabled entry/return 등록/정리 모두 성공**했다. 이 시험은 BPF/link/enabled event/GPU/payload0이며 성공 사본이나 제품 source/S1·정산 증거가 아니다. 임의 offset·비슷한 함수·사용자 포인터 읽기 우회0이다.

raw312/audit `f6e6ff0a`/result `fadbdd01`·옛296/SQL62/lock/원본11/동결45·770/46/22prefix/제품6/image718 보존·자기 live0·DB35/업무 source/Unknown/Credit/slot/정산 쓰기0·Unknown 재조회/제품 설치/rollout0이다. 계획 hook2/map1(64byte)/FD7은 새 정책 수집의 계획 영향이며 실제 설치 수치가 아니다.

**다음 P1-O3/R2-A:** 실제 등록 가능한 공개 복사 경계의 원래 source/목적지/길이/slot을 entry에 private 결속하고 성공 반환 뒤 kernel-owned 목적지만 읽는다. 실패/부분 복사·다른 입력·중첩·세대/현재성/CAS·재시작·fresh actual payload를 검증한다. 이어 원래 source/S1·내구 Raw·head/ACK → 위임 이력 → user cut/각 자원 구간·원래 pidfd 종료·독립 전체 allocation/end/fence/whole live source → 동일 사용자 LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. **첫 팀 사용 배포판 미완료**이며 새 프로젝트/timeout/SQL Unknown 우회·선택 확대0이다.

## v0.803 이력 — P1-O3/R2-A root client 인식·공유 정책 관측 잔여

[계약·실제·잔여](../../design/public-root-class-normalization.md)·[봉인 검증](../../evidence/public-root-class-normalization-2026-10-20.json). 정확한 NVOS21/64 root 생성의 클래스0/1/0x41→0x41 출력 정규화를 원래 소유권 재생에 반영했다. 비교용 tuple만 바꾸고 원문·다른 입력·실패/overlap/live 재사용/duplicate·기존 생성 handle INOUT을 보존한다. 정확한 build-version query header만 비변경으로 구분하며 **공유 정책 변경0xd04는 READS에 넣지 않는다**. 새 hook/map/profile/전송/권한/회계기·설치0이다.

고정 source1945 **관련51파일1722수집/실행/통과·신규81(root/query44·S1 30·전송7)·기존 backing/S1/startup 추가 회귀55·실패/오류/skip0·정적5/mypy1·offline build3/import2 exit0·기존226 BPF/wire/reference 동일·전체 수집/실행0**이다. 준비78통과/1실패(TEST 중복 clock)·79/85/55건은 가산0이다. 원래 reader 실행 중 source 변경/중단0·Raw 한도/최대518406byte/여유5882byte 그대로다.

새 실제 Spark CUDA25(0:22/예상600:3)/16KiB에서 root client 세대1/4 두 개와 초기 client의 native retirement를 인식했다. native404/error0·task4/root404·system44/contiguous45/DMA109·virtual18/import0·typed 해석·probe miss0·원래 pidfd 양성 종료/exit0 뒤 private Raw fsync ACK·자기 FD/cgroup/controller/sibling 정리를 확인했다. 기존31hook/56map/FD152·22frame255440byte 그대로이며 다른 epoch와 합치지 않는다.

**참조·위임/전체 GPU 수용은 아직 미완료**다. 공유 정책 control1/그 후 uncertain-client336/opaque-or-failed63·reference0·18 route의 참조None·task출처23/DMA 미관측 backing20을 유지한다. 실제0xd04/12byte 요청은 client의 상속 공유 정책을 바꾸며 payload 대상/동작은 아직 관측하지 않았다. 성공/header/누락만으로 이를 무해한 query나 위임 종료로 해석하지 않는다. native Free·phase27·PID 종료/private ACK도 물리/fence·제품 source/S1·중앙 ACK·사용자 정산이 아니다.

LOCAL S1/새 `/tmp` PG/API/archive/headACK는 synthetic native이며, 보정된 순수 replay로 원래 닫힌 S1 Gap을 재개·재작성하지 못하도록 검증했다. raw296/audit `990cc3bb`/result `9808592f`·옛265/SQL62/lock/원본11/동결45·770/46/22prefix/제품6/image718 보존·자기 live0·DB35/업무 source/Unknown/Credit/slot/정산 쓰기0·Unknown 재조회/설치/rollout0이다.

**다음 P1-O3/R2-A:** 동일 원래 호출의 kernel-owned 공유 정책 payload·반환·현재성을 전향적으로 관측하고 기존 위임 이력과 연결·실패/경쟁/재시작 시험한다. user 포인터나 query whitelist로 우회하지 않는다. 이어 원래 user cut/각 자원 구간·원래 pidfd 종료의 동일 제품 S1 → 독립 전체 allocation/end/fence/whole live source → 같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. Unknown 우회·전역 heap0·선택 확대0·**첫 팀 사용 배포판 미완료**다.

## v0.802 이력 — P1-O3/R2-A 실제 typed 수용·root 정규화 계약 잔여

[계약·실제·잔여](../../design/nvos02-os-descriptor-routing.md)·[봉인 증거](../../evidence/nvos02-os-descriptor-routing-2026-10-20.json). 공개580.178.04 source7파일/원 archive를 대조해 command0x27/56byte/kind4/클래스0x71의 **가상 주소 등록 요청**과 DMA-BUF import 의무를 분리했다. wrapper FD/포인터 존재만으로 backing를 동일시하지 않는다. 같은 task-page mode의 정확한 ABI만 분류하고, 다른 ABI/옛 mode의 import 완전성·알려진 경로의 모순/Gap은 유지한다. 참조 세대 미확립은None·기존 미해결 사유를 보존하며 새 실행/물리/fence/회계 권위·profile·권한·설치0이다.

고정 source1942 **관련44파일1586수집/실행/통과·신규77(route40/S1 30/전송7)·실패/오류/skip0·정적5/mypy2·offline build3/import2 exit0·기존226 BPF/wire/reference 동일·전체 수집/실행0**이다. 준비37통과/2실패 두 회·39/51건과 새 참조 guard 순수 재생 거절은 별도 보존/가산0이다. 원래 독자 실행 중 source 변경/중단0·Raw 최대518406byte/여유5882byte 그대로다. LOCAL S1/새 `/tmp` PG/API/archive/headACK는 synthetic native이며, 고친 decoder로도 원래 닫힌 S1 Gap을 재개·재작성하지 못하도록 시험했다.

새 source의 실제 단일 CUDA25(0:22/예상600:3)/16KiB에서 **typed 관측 구성요소 해석이 통과**했다. native404/error0·task4/root404·system44/contiguous45/DMA109·virtual-request18/import0·관측 세대 모두phase27·probe miss0·원래 pidfd 양성 종료/exit0 뒤 private Raw fsync ACK와 자기 정리를 확인했다. 기존31 hook/56map/FD152·22frame255440byte 그대로이며 옛 epoch와 합치지 않는다. phase27/종료/private ACK는 물리 반환·제품 source/S1·중앙 ACK·정산 수용이 아니다.

**native 소유권과 전체 GPU 증거는 아직 미완료**다. 실제18 route의 참조 세대는None, client/reference0·changed-input2/uncertain-client339/opaque-or-failed63을 보존한다. sequence1/4 root 요청의 클래스0→0x41 정규화와 생성 handle 출력을 입력 변경으로 판정하고 있다. 공개 Unix source는 userspace root 클래스0/1/0x41을0x41로 정규화한다. task 출처23/DMA 미관측 backing20·user cut/양성 종료의 동일 제품 S1·독립 allocation/end/fence·사용자 LWS 비영 정산/다중노드는 이 typed 수용만으로 증명되지 않는다.

raw265/audit `a059deb4`/result `4eb1b5fe`·옛295/SQL62/lock/원본11/동결45·770/46/22prefix/제품6/image718 보존·자기 live0·DB35/업무 source/Unknown/Credit/slot/정산 쓰기0·Unknown 재조회/설치/rollout0이다.

**다음 P1-O3/R2-A:** 정확한 공개 root 클래스 정규화·생성 handle INOUT 계약을 원래 소유권 재생에 반영하고 임의 입력/클래스 변경·경쟁·재사용·실패/opaque·같은 Raw/S1/재시작/현재성을 시험한다. 이어 원래 user cut/각 자원 구간·원래 pidfd 종료의 동일 제품 S1 → 독립 전체 증거/whole live source → 같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. Unknown 우회·전역 heap0·선택 확대0·**첫 팀 사용 배포판 미완료**다.

## v0.801 이력 — P1-O3/R2-A 원래 task pages·실제 import 계약 잔여

[계약·실제·잔여](../../design/original-task-page-origins.md)·[봉인 증거](../../evidence/original-task-page-origins-2026-10-20.json). 새 명시 profile만 native 진입 출처와 기존 initial-wake의 정확한 task/birth 출처를 구분한다. task 진입·반환은 같은 ordinal/start/worker와 native 부재를 재검사하고, 기존 세대 CAS/실패·Gap을 유지한다. `invocation=None`·`native-invocation-not-observed`를 남기며 UserView/physical/fence/정산 권위는 추가하지 않는다. 기존31 hook/56 map/FD152·22frame255440byte·새 권한/설치/회계기0이다.

고정 source1938 **관련41파일1509수집/실행/통과·신규56(세대21/S1 28/전송7)·실패/오류/skip0·정적5/mypy16·offline build3/import2 exit0·기존226 BPF/wire/reference 동일·전체 수집/실행0**이다. 준비21/35·초기 collection/VM fixture 오류·lint7·원격 import 준비 실패/GPU0는 별도 보존/가산0이다. 원래 독자 실행 중 source 변경/중단0·v2 고정 최대 Raw518406byte/여유5882byte다.

같은 승인 Spark의 실제 단일 CUDA25(0:22/예상600:3)/16KiB·native404/error0·task4/root404에서 system44(native34/task1 출처10)·contiguous45(native32/task1 출처13)·DMA109·pages guard error0·관측 세대 모두phase27·probe miss0을 확인했다. 원래 pidfd 양성 종료/exit0 후 Raw fsync ACK·자기 FD/cgroup/controller/sibling 복원이다. 과거 epoch와 합치지 않으며 phase27/종료는 물리 반환이 아니다.

**전체 typed chain은 여전히 import 완전성 조건에서 거절**된다. kind4/클래스0x71 후보18개·import0개이며, 같은 Raw의18 descriptor는 pointer-present/FD-absent다. 클래스만으로 DMA-BUF import라고 단정하거나 검사 제거로 성공 처리하지 않는다. 실제 private ACK는 제품 source/S1·중앙 head/ACK가 아니고, LOCAL S1/새 `/tmp` DB 전송은 synthetic native다. 사용자 LWS 비영 정산/전체 제품 수용도 아니다.

raw295/audit `e9a394f6`/result `c61f750f`·옛295/SQL62/lock/원본11/동결45·770/46/22prefix/제품6/image718 보존·자기 live0·DB35/업무 source/Unknown/Credit/slot/정산 쓰기0·Unknown 재조회/설치/rollout0이다.

**다음 P1-O3/R2-A:** OS_DESCRIPTOR의 공개 pointer/FD backing와 실제 import 경로를 구분하는 완전성 계약·실패/경쟁 시험 → 원래 user cut/각 자원 구간·원래 pidfd 양성 종료의 동일 제품 S1 결속/재시작·현재성 경쟁 → 독립 전체 allocation/end/fence·whole live source/S1 → 같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. Unknown 우회·전역 heap0·선택 확대0·**첫 배포판 미완료**다.

## v0.800 이력 — P1-O3/R2-A native active 없는 할당·원래 양성 종료 S1 결속

[구현·실제/LOCAL·잔여](../../design/native-page-guard-s1.md)·[봉인 증거](../../evidence/native-page-guard-s1-2026-10-20.json). 실제 pages10/13을 create-entry/native_active_missing으로 확인했고 새 명시 진단22frame/255440byte를 기존 actor/원래 S1·bounded v2/archive/headACK에 연결했다. 기존 typed 실패는 같은 Raw·End=Gap으로 보존하며 새 user-window/authority/회계기0이다. source1933 관련38파일1453수집/실행/통과·신규195·정적5/build3/import2 exit0·기본218 byte 동일·전체 수집/실행0이다.

최종 실제22frame collector의 원래 pidfd 종료 후 수집·native404/task4·CUDA25·세대34/32/109 phase27·자기 정리·기존 설치/제품6 보존과 LOCAL S1/DB/중앙 전송 수용은 구분한다. 실제 제품 source/S1·원래 user 종료 증거의 S1 결속·독립 physical/fence·UserView/LWS 정산은 미수용이다. active 행 부재가 정상 dispatch 바깥 경로인지 누락인지 아직 결정하지 않으며 오류를 지우지 않는다.

**다음 필수 개발·시험:** 원래 task/실행 구간·dispatch 바깥 pages 생성/퇴역을 전향적인 소유·세대 계약으로 포괄한다. 늦은 native join·무시/자동 fallback은 없다. 원래 보유 user pidfd의 양성 종료와 종료 후 원문을 동일 S1에 결속하고, 현재 권한 상실·404·handle 교체·재시작·종료 경쟁과 실행용 live 검사를 분리한다. 이후 독립 allocation/end/fence·전체 FD/VMA/위임·opaque/deferred/GSP·whole factory/live source/S1 → 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. **첫 배포판 미완료**다.

## v0.799 이력 — P1-O3/R2-A 진입 guard 세분화·같은 제품 S1 연결

[구현·계약·실제 한계](../../design/typed-page-guard-postexit.md)·[봉인 증거](../../evidence/typed-page-guard-postexit-2026-10-20.json). 기존 guard를 재사용한 map2/3072byte·FD2 진단과 원래 pidfd 양성 종료 관측을 구현했다. 고정 source1929 관련34파일1176수집/실행/통과·신규43·정적5/wheel4exit0·전체 수집/실행0이다. 기본210 bytecode·이전 wire/회계·현재성/원래 CAS는 유지한다.

실제 한 실행에서 원래 child exit0 후에도 관측기를 유지해 system34/34·contiguous32/32·DMA109/109·전부phase27을 확인했다. pages10/13은 모두 create-entry/unclassified guard다. 할당 실패 반환이 이 오류 카운터의 원인은 아니지만, 정확한 진입 guard는 아직 모른다. 전체 typed chain은 거절하며 private Raw/종료/phase27을 제품 S1/physical/fence/정산으로 올리지 않는다. 기존 설치/제품6·SQL62/lock/원본/옛 원문과 Unknown/Credit/slot은 보존했다.

**다음 필수 개발·시험:** 같은 용량/음성 반환 실험 반복 대신 native active·scope·worker·ordinal/row·세대/CAS guard를 세분화하고, 실제 CUDA 경로와의 계약 불일치를 보정한다. 진단 bytes/원래 양성 종료 증거를 같은 제품 source/S1에 결속해 실패·부분/유실 ACK·재전송·재시작·현재 철회·종료 경쟁을 검증한다. 새 source/project·오류 삭제로 우회하지 않는다. 이후 독립 allocation/end/fence·전체 FD/VMA/위임·opaque/deferred/GSP·whole factory/live source/S1 → 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. **첫 배포판 미완료**다.

## v0.798 이력 — P1-O3/R2-A typed/S1 용량 이식 완료·실제 원인 분리 계속

[구현·실제/LOCAL·다음](../../design/typed-native-lineage-capacity.md)·[봉인 증거](../../evidence/typed-native-lineage-capacity-2026-10-20.json). 새 명시 profile의1024 native/descriptor/buffer-get/task binding과 기존 원래 S1/현재성·archive/head/ACK를 연결했다. task256·resource1024·기존256/v1 한도는 유지하며 새 전송은512KiB/64조각 고정이다. source1925 관련26파일622수집/실행/통과·신규86·정적5/wheel4exit0·기본210 vector byte 동일·전체 수집/실행0이다. 초기 실패는 봉인 자료에 별도 보존했다.

실제 Spark31hook/Raw20·249296byte/native404/error0/task4/원래 root연결404는 확인했다. 전체 typed chain은 system/contiguous 오류10/13으로 거절됐으며 private ACK/관측 close 뒤 자식 exit0을 제품 source/S1·exit callback·physical/fence·정산 수용으로 올리지 않았다. CUDA25·probe miss0·자기 FD/cgroup/자식 정리·기존770/46/22prefix/제품6/image718 보존이다. raw364/audit `1575a32d`/result `e88dcc78`·이전254/199/239/218/SQL62/lock/원본11/동결45·DB35/Unknown/Credit/slot 쓰기0·이번 Unknown 재조회0·rollout0이다.

**다음 필수 개발·시험:** typed pages10/13의 원래 callback 반환/phase 원인을 기존 guard provenance로 분리하고, 원래 pidfd 양성 종료와 최종 Raw 수집을 현재 실행 허가와 구분해 구현·실패/경쟁/재시작 검증한다. 정상 음성 반환인지 witness 실패인지 현재 원문만으로 결정하지 않는다. 완료한404 용량 실험 반복·기존 Gap 재명명·새 source/project로 Unknown 우회는 하지 않는다. 이어 opaque ABI/독립 전체 권위·whole factory/live source/S1 → 같은 사용자 GPU/LWS 비영 중앙 정산/다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전체 회귀다. **첫 배포판 미완료**다.

## v0.797 이력 — P1-O3/R2-A CUDA native 용량의 실제 원인/명시1024 lane

[구현·실제/LOCAL·다음](../../design/cuda-native-interval-capacity.md)·[봉인 증거](../../evidence/cuda-native-interval-capacity-2026-10-20.json). 기존31hook/256 lane은 실제 CUDA 첫 할당 전에 포화됐다. 첫 Raw의 Gap은 보존하고 별도 completion1024·신규 interval1024에서 각각404개/opaque63을 수집·해석했다. 기본/typed24 BPF vector byte 동일·새 권한/hook point/회계기0다. **새 lane은 native-only이며 typed/task/GSP와 공식 source/S1 선택을 바꾸지 않았다.** private fsync ACK/자식 생존 중 Raw는 실제 제품 head/ACK·exit callback·물리/fence 권위가 아니다.

관련13파일374수집/실행/통과·신규37·경고4·정적5/wheel2exit0·전체 수집/실행0이다. 자기 원래 pidfd/cgroup/UID65532·cap0·정리/exit0/FD·위치·controller/sibling 복원, 기존770/46/22prefix/제품6/image718 보존이다. raw254/audit `9284e015`/result `092162b7`·이전199/239/218/SQL62/lock/원본11/동결45·DB35/Unknown/Credit/slot 쓰기0·이번 Unknown 재조회0다. 준비37·타입3/사적 준비 오류는 별도/가산0이다.

**다음 필수 개발·시험:**1024 native 용량을 typed descriptor/backing/file/task 및 **같은 원래 source/S1의 bounded frame/chunk 계약**으로 이식한다. opaque mapping/등록·원래 pidfd 양성 종료와 Raw 순서·GPU kernel/deferred/GSP·전체 FD/VMA/위임·독립 allocation/end/fence → whole factory Create·anchor·Start/exit·재시작/live 관측 → 같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전체 회귀다. 완료한 세 실험 반복/과거 Gap 재명명·Unknown 새 project/source 우회·선택 확대0·**첫 팀 사용 배포판 미완료**다.

## v0.796 이력 — P1-O3/R2-A 실제 CUDA stream 지연·완료 구성요소

[계약·실제/LOCAL·잔여](../../design/cuda-stream-completion-qualification.md)·[봉인 증거](../../evidence/cuda-stream-completion-qualification-2026-10-20.json). 같은 승인 Spark의 원래 비특권 자식/pidfd/birth에서 pending recorded event destroy0 뒤 두 번째 event의 NOT_READY600을 확인하고, 자기 gate 명시 진행 뒤 event 완료·실제16KiB 데이터·자기 자원 정리/exit0을 검증했다. GPU kernel/driver 내부 deferred destruction·전체 FD/VMA/위임·물리/fence/source/S1·사용자 정산 수용은 아니다. 새 권한/hook/설치/중앙 회계0이다.

관련9파일386수집/실행/통과·신규49·경고2·정적5exit0·전체 수집/실행0·build/rollout0다. 기존1917source 동일·초기374통과/12 setup 오류와 재현12오류는 sandbox root-owner 매핑으로 추적했고, source/기대값/검사 변경 없이 원래 host 환경에서 최종386건을 모두 실행했다. 실제 API25회(0:22/600:3)·원문199/audit `87d0397b`/result `d1a0307b`·770/46/22prefix/제품6 보존·image718·이전239/103/218/SQL62/lock/원본11/동결45·DB35/Unknown/Credit/slot 쓰기0·이번 Unknown 재조회0다.

**다음 필수 개발·시험:** 완료한 OS/V6/ALL·동기 CUDA/IPC·event 실험 반복 대신 exact580 composite inventory/원래 native capture에 GPU kernel·driver deferred/GSP·전체 FD/VMA/위임과 독립 allocation/end/fence·원래 source/S1를 연결한다. whole factory Create·anchor·Start/exit·재시작/live 제품 관측 → 같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 공식 여정/복구 → 고정P3/RC·안정 source 전체 회귀다. Unknown 새 source/project 우회·불필요한 global heap0/전체 PID 안정성·선택 확대0·**첫 배포판 미완료**다.

## v0.795 이력 — P1-O3/R2-A RM 공개 dispatch와 실제 클래스 가시성

[계약·실제/TEST·잔여](../../design/rm-public-class-query-scope.md)·[봉인 증거](../../evidence/rm-public-class-query-scope-2026-10-20.json). 범용 Device 내부 분기는 공개 GET_PIDS의 Device query가 아니다. 실험용 선택지는 제거하고 지원 Subdevice 입력의 class/capacity/zero-row guard만 남겼다. 같은 Spark의 원래 비특권 자식/pidfd/birth에서 같은16KiB NO_MAP sysmem을 유지한 **가시성 false/false/true/false**를 각2회 확인했다. Subdevice 추가 전후의 자기 클래스 범위이며 전체 CUDA memory·물리/fence·정산 수용이 아니다. 새 unrelated global heap 조건도 추가하지 않는다.

관련7파일309수집/실행/통과·신규23·경고2·정적5/wheel2exit0·전체 수집/실행0이다. 초기 실험321 가산0·첫 Model/두 번째 실험 exit1과 단계 미수집·사적 build 실패를 별도 보존했다. 최종 자기 자식 exit0/부모·자식 FD복원/정리 오류0·새 hook/host/cgroup/mount/권한0·770/46/22prefix/제품6 보존·image718/rollout0·raw239/audit `09e7fb93`/result `c873497c`·이전103/218/SQL62/lock/원본11/동결45·DB35/Unknown/Credit/slot 변경0이다. 새 실제 전체 설치/전수 수용은 아니다.

**다음 필수:** Device80·같은 ALL/OS/준비 반복 대신 exact580의 지원 범위 composite inventory·전체 FD/VMA/위임·실제 CUDA/지연 완료·독립 allocation/end/fence·원래 source/S1를 적격화한다. whole factory Create·anchor·Start/exit·재시작/live 관측 → 같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 공식 여정/복구 → 고정P3/RC·안정 source 전체 회귀가 남는다. 기존 Unknown 해제/새 project·source 우회·선택 확대0·**첫 배포판 미완료**다.

## v0.794 이력 — P1-O3/R2-A 구체 live source 어댑터의 fork 거절/원래 복구

[계약·LOCAL/실제 한계·잔여](../../design/original-observer-process-owner.md)·[봉인 증거](../../evidence/original-observer-process-owner-2026-10-20.json). 기존 controller 소유 검사 아래 구체 어댑터5개에도 원래 PID를 연결해 상속된 source 파일/연결/journal/host exec 접근 전에 거절한다. Known UID 정리의 live source 독립·같은 등록 key/CAS/audit·원격 payload와 중앙 회계를 유지한다. 신규20/보강 API2를 포함한 관련10파일378수집/실행/통과·경고6·정적5exit0·전체 수집/실행0이다. 실제 LOCAL fork22·새 `/tmp` DB/API/SQLite 증거이며 Kubernetes/Ready/host는 TEST다. 실제 pilot/source/S1·사용자 GPU/정산 수용으로 올리지 않는다.

초기 CPU20·기존 타입3/초기 lint5·동적 UUID 선택 exit4/실행0·사적 감사 AST 오류는 별도 보존/가산0이다. 종료한 선택 실패만 보정했고 다른 live 시험/source/기대값은 바꾸지 않았다. raw103/audit `8cced19c`/result `ca8157bf`·이전218/SQL62/lock/원본11/동결45·자기 live0·DB35/실제 클러스터 I/O0·Unknown/Credit/slot/중앙 변경0이다. 최신 전체 설치/전수 수용은 아니다.

**다음 필수 개발·시험:** 완료된 PID/SCM/Memory/ALL/준비 검사를 반복하지 않고 원래 whole native factory의 Create·anchor·Start/exit·재시작·live 제품 source/S1을 통합 수용한다. 전체 FD/VMA/위임·지원 inventory/지연 완료·독립 allocation/end/fence와 같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 API/CLI/worker·제한 자격/복구 → 고정P3 운영/배포/복구/RC·안정 source 전체 회귀가 남는다. 기존 Unknown을 적격 근거 없이 해제하거나 새 project/source로 우회하지 않는다. **첫 배포판 미완료**다.

## v0.793 이력 — P1-O3/R2-A 사용자 import 수명 연결·실제 SCM 큐 양상

[계약·실제/LOCAL·잔여](../../design/original-user-import-lifetimes.md)·[봉인 증거](../../evidence/original-user-import-lifetimes-2026-10-20.json). 같은 원래 epoch/세대로 사용자 import와 file/exporter callback을 연결했다. 미해결 null·불일치/중복/역순 거절·원래 pidfd/cut·Raw COMMIT/재전송·중앙 회계 유지·새 권한/hook/source/회계기0이다. 같은 Spark의 독립 OCI 두 실행에서 자기 SCM 큐만 참조를 보유하면 GPU/DMA FD가 없어도 false/false, 별도 receive/close 실행은 true/true를 확인했다. 두 실행을 한 전후 이력으로 합치거나 callback을 물리/fence·회계 권위로 올리지 않는다. 자기 큐/metadata ABI 구성요소 검증이지 whole factory/live 제품 source/S1·사용자 LWS 수용이 아니다.

관련16파일249수집/실행/통과·신규16·경고11·정적5/wheel2exit0·전체 수집/실행0이다. 초기16/29·178/71 통과/setup 오류는 별도 보존하고 사적 interpreter/umask 보정 후 최종249만 집계했다. 실제2건 정상 종료/자기 정리·770/46/22prefix/sibling·제품6 이전 기준 보존·image718/rollout0·raw218/audit `c0e73686`/result `0f1e47dc`·이전 원문/SQL62/lock/원본11/동결45·DB35 I/O0이다. 기존 Unknown 업무 재감사는 하지 않았으며 중앙/Unknown/Credit/slot/정산 변경0이다.

**다음 필수 개발·시험:** 완료된 SCM/준비/ALL을 반복하지 않고 원래 whole native factory의 Create·anchor·Start/exit·재시작·live 제품 source/S1을 수용한다. 전체 FD/VMA/위임·지원 inventory/지연 완료·독립 allocation/end/fence와 같은 사용자 GPU/LWS 비영 중앙 정산/지원 다중노드가 남는다. 이어 동일 설치P2 API/CLI/worker·복구 여정 → 고정P3 배포/운영/RC·안정 source 전체 회귀다. 기존 Unknown 적격 복구 근거 없는 해제·새 source/project 우회·선택 확대0·**첫 배포판 미완료**다.

## v0.792 이력 — P1-O3/R2-A 예약 전 current 권한/UID 검사 보완

[계약·실제/로컬·잔여](../../design/original-native-current-access.md)·[봉인 증거](../../evidence/original-native-current-access-2026-10-20.json). 초기와 같은 SSAR/UID 정책을 원래 poll에도 적용해 예약 뒤에야 권한 철회/대상 교체를 발견하는 빈틈을 보완했다. 생성 권한과 명시 close는 분리하고 기존 활성화 후 handoff/current·중앙 회계는 유지한다. 관련9파일300수집/실행/통과·신규25·경고2·정적5exit0·전체 수집/실행0이다. 실제 같은 원래 초기/poll SSAR22/GET5·정상 close/exit0, 자기 UID 정리·825/46/28prefix/제품6/업무 상태 보존을 확인했다. 실제 RBAC 철회/사용자 GPU/정산 수용은 아니다. raw305/audit `853d8edd`/result `7010ec44`·이전 원문/SQL62/lock/원본11/동결45·DB35 I/O0이다.

기존 Unknown180·quota GPU2/2·exposure block을 보존했다. checked WS1 source4의 원문/ACK/quarantine0·원래 host S1 부재·native root 같은 pin/빈 상태·원래 tool handle missing이므로 committed-copy recovery를 실행하지 않았다. missing/빈 상태를 NeverAllocated/물리/fence로 해석하지 않으며 Spark/전체 group 재감사도 주장하지 않는다.

**다음 필수:** 이번 readonly 감사/Memory/ALL/준비 반복을 피하고 whole factory의 Create·anchor·Start/exit·재시작·live 관측 source/S1·전체 FD/VMA/위임·지원 inventory/지연 완료·독립 allocation/end/fence를 수용한다. 적격 복구 입력 없이 과거 Unknown 해제나 새 project/source 우회를 하지 않는다. 같은 사용자 LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수가 남는다. **첫 배포판 미완료**다.

## v0.791 이력 — P1-O3/R2-A 실제 준비 checkpoint/정상 종료, 사용자 실행 잔여

[계약·실패·실제/로컬·다음](../../design/original-bootstrap-header-scope.md)·[봉인 증거](../../evidence/original-bootstrap-header-scope-2026-10-20.json). 실제 S1 헤더의 scope3개와 target 전체를 펼친 startup 검증의 불일치를 수정했다. 전체 선언/digest는 계속 결속한다. 관련8파일275수집/실행/통과·신규5·경고2·정적5exit0·전체 수집/실행0이다. 첫 실제 거절/입력 종료와 수정 후 정상 close는 구분한다. 원래 PID1/kubelet/primary·제한 SSAR22/GET5/ALL3의 준비→poll→close→FD/namespace/자격 정리→원래 exit0을 확인했다. source4 현재/session0·S1 빈 이력2개 보존·자기 UID 정리·825/46/28prefix/제품6 보존·API 업무 필드 동일이다. raw508/audit `b3841384`/result `95657b91`·이전 원문/SQL62/lock/원본11/동결45 보존·DB35 I/O0다.

**다음 필수:** 기존 Unknown의 원래 S1/독립 allocation/end/fence 적격 복구 근거를 대조하고 현재 권한/scope와 구분한 whole native factory의 primary/Create·anchor·Start/exit·재시작·live 관측 source/S1을 수용한다. 전체 FD/VMA/위임·지원 inventory/지연 완료·같은 사용자 LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수가 남는다. 이번 준비는 사용자 실행/관측 source/S1·물리/정산 수용이 아니다. 기존 Unknown/만료 binding을 새 project/source로 우회하지 않는다. **첫 배포판 미완료**다.

## v0.790 이력 — P1-O3/R2-A Memory stage 전달 경계 구현·실제 검증

[계약·실제/TEST·다음](../../design/original-memory-credential-stage.md)·[봉인 증거](../../evidence/original-memory-credential-stage-2026-10-20.json). 기존 stage의 medium만 바꾸는 순수 계획과 공식 launch의 Memory/admitted spec 검사, 실제 pipe 첫 바이트 전 현재 Pod/RuntimeClass·SSAR·현재 readback을 연결했다. 원격 main은 모든 자격 파일 전에 root:root/0700·실제 tmpfs를 검사하고 원래 FD를 보유해 단회 쓰기 전후 pin/fstatfs를 확인한다. 경로 교체가 디스크 쓰기로 이어지지 않으며 부분 쓰기·Unknown·기존 중앙 회계는 우회하지 않는다.

같은 WS1/승인 native13/mount에서 Memory Pod1·deny-all 정책1만 사용했다. 실제 커널 tmpfs 쓰기/읽기·중복 거절·정리/FD복원과 디스크 main의 쓰기 전 거절, 공식 transport→send→원격 frame의 **단회 TEST 파일5개/0600**을 확인했다. manager 입력을 의도적으로 생략한 **예상 exit1은 native Ready가 아니다**. 실제 자격/CA 전송·새 source/key/S1/runtime/GPU/제품 DB/Secret/예약/Unknown/Credit/slot/정산 쓰기0다. 자기 UID Pod1/정책1 정리·빈 underlay1/설치/원문 보존·825/46/기존28prefix/sibling/제품6 Pod UID/image/Ready/restart 전후 동일·**image718/rollout0·최신 전체 설치/whole factory/live source/S1·GPU/비영 정산 미완료**다.

최종 source1913 **8파일270수집/실행/통과·신규35·경고2·실패/오류/skip0**·정적5exit0·**이번 전체 수집/실행0**이다. 준비 lint/타입 오류는 보정/별도 보존·과거 통과 가산0·raw259/audit `4a028e86`/result `d9f66ae8`·이전338/657/22·SQL62/lock/원본11/동결45 보존·자기 자격 사용 live0·DB35 I/O0다. **과거 디스크 stage의 잔존 원문 제거/회전과 tmpfs swap/hibernation 부재는 검증하지 않았다.** 검토/커밋/main clean은 같은 root 기록을 따른다.

**다음 P1-O3/R2-A:** 완료된 Memory 검사/공급/ALL/독립 bootstrap 반복이 아니라 현재 권한/scope/source와 기존 Unknown의 적격 복구 근거를 구분한 **whole native factory/primary/Create·anchor·Start/exit·재시작·live 관측 source/S1**, 독립 allocation/end/fence·전체 FD/VMA/위임·지원 inventory/지연 완료 → 같은 사용자 LWS **비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 최종 전수**다. Unknown·만료/404·새 source/project 우회·선택 확대0·**첫 배포판 미완료**다.

## v0.789 이력 — P1-O3/R2-A 실제 host bootstrap·빈 자기 parent 복구

[계약·실제/TEST·실패·다음](../../design/bootstrap-orphan-parent-recovery.md)·[봉인 증거](../../evidence/bootstrap-orphan-parent-recovery-2026-10-20.json). WS1의 공식 layout29·원래 PID1 stream/native13·자기 parent/creator/containerd Known/Ready를 실제 확인했다. non-TTY 입력 상실 후 기존 S1의 정확한 creator StopUnit JobRemoved(done)로 복구했고, 완결 creator 결과+독립 효과 직전 empty 검사로 **빈 자기 bootstrap parent만** 정리하도록 보완했다. 기존 Exited0·CAS/멱등·불변 이력은 유지한다. GPU/root/member 이력·불완전 job·populated는 거절하며 daemon Exited0·물리/fence·정산을 만들지 않는다.

실제 creator815350/parent815476 done·stage 자격 먼저 제거·자기 Pod1/정책1 UID 정리·빈 underlay1/설치/S1 보존이다. 수정 모듈은 새 복구 프로세스 메모리에만 적재했다. payload825/regular46·기존28prefix/sibling·제품6 Pod UID/image/Ready/restart 전후 동일·**image718/rollout0·최신 전체 설치/whole factory/live 관측 source/S1·사용자 GPU/비영 정산은 미완료**다. 현재 API의 ExecutionUnknown6·만료 Ready scope5는 강제 변경하지 않았다.

최종 source1912 **관련8파일466수집/실행/통과·경고2·실패/오류/skip0**, 정적5exit0·**이번 전체 수집/실행0**이다. 타입 선언 전466통과/사적 실패는 가산0·raw338/audit `abad60c2`/result `d6836268`·이전657/22·SQL62/lock/원본11/동결45 보존·자기 자격 사용 live 프로세스0·DB35 및 제품DB/Secret/source/key/예약/Credit/slot/정산 쓰기0다. 검토/커밋/main clean은 같은 root 기록을 따른다.

**자격 stage 주의:** 실제 emptyDir medium은 미지정(디스크)이며 Memory가 아니다. 파일 제거·Pod 정리와 저장매체 잔존 원문 제거·회전은 다르다. 다음 자격 전달 전에 Memory 선언/현재 admitted spec 강제 검사를 우선 보완한다.

**다음 P1-O3/R2-A:** 공급/ALL/독립 host bootstrap 반복이 아니라 기존 Unknown의 적격 복구 근거·현재 권한과 구분한 원래 **whole factory/primary/Create·anchor·Start/exit·재시작·live 관측 source/S1**, 독립 allocation/end/fence·전체 FD/VMA/위임·지원 inventory/지연 완료 → 같은 사용자 LWS **비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전수**다. Unknown·만료/404·새 source/project 우회·선택 확대0·**첫 배포판 미완료**다.

## v0.788 이력 — P1-O3/R2-A bootstrap 장치 접근 보완·WS1 새 설치/ALL 성공

[계약·범위·실패·다음](../../design/original-bootstrap-gpu-device-view.md)·[봉인 근거](../../evidence/original-bootstrap-gpu-device-view-2026-10-20.json). CPU installer의 GPU open4 EPERM/init999와 기존 helper의 같은 설치 ALL3 성공을 분리했다. 기존 capability/mount를 유지한 **지정 UUID+nvidia RuntimeClass holder에서도 ALL3 성공/current21/session 종료/FD복원**을 확인했다. 공개 순수 계획과 원래 transport의 current class UID/handler·SSAR 전후 검사를 추가했으며 all/index/다중 UUID·추가 cap/GPU resource request는 거절한다. source/회계기/권한 우회0이다.

package source99dde11의825파일/wheel7/native ELF3/의존31을 WS1의 새 불변 prefix `0054fe1c80da3149c4d299e9885e0a34`에 설치·CLI27/payload825/regular46/모듈12·정리 뒤 해시 재검증했다. 기존28prefix 보존·제품 **v0.718/Ready4·rollout0**이다. 현재 FIRST 입력은 읽고 닫았고 native 수명 핸들로 채택하지 않았다. **full native factory/live source/S1·사용자 GPU·독립 반환/비영 정산은 미완료**다.

검토에서 두 허용 변수 외의 명시 NVIDIA_* 제어를 거부했다. 최종 계획은 실제 요청/archived spec과 같으나 새 live 현재성 검증은 아니다. 보강 전 actual657/205통과는 별도 보존/최신 가산0이다. 최신 source1912 **관련6파일211수집/실행/통과·신규55·경고2·실패/오류/skip0**, 정적5/build10exit0이다. 초기61통과/TEST 기대1실패도 가산0이다. **이번 전체 수집/실행0**·이전24344 수집은 이력이다. 자기 Pod2/정책2 정리·빈 underlay2/설치/원문 보존, NP UID receipt 누락 후 current 대조의 제한과 사적 실패를 기록했다. actual657/audit `76adfe96`/result `f03c5e0b`·최종22/audit `7b6fa46d`/result `d29ed27a`·옛272/SQL62/lock/원본11/동결45 보존·DB35/제품DB·source/key/예약/정산 변경0이다.

**다음 개발·시험 P1-O3/R2-A:** 이번 설치/ALL을 반복하지 않고 원래 **native13 공식 bootstrap/manager/primary/Create·anchor·Start/exit·재시작·live source/S1**를 수용한다. 독립 allocation/end/fence·전체 FD/VMA/위임·지원 inventory/지연 완료 뒤 같은 사용자GPU/LWS의 **비영 중앙 정산·지원 다중노드 → 동일 설치P2 API/CLI/worker 여정 → 고정P3/RC·안정 source 최종 전수**다. Spark580의 ALL 우회/부분 fallback·Unknown 소급·새 source/project 우회·선택 확대0·**첫 배포판 미완료**다.

## v0.787 이력 — P1-O3/R2-A fork worker 관측 연결, 공식 수용 잔여

[계약·영향·실제/LOCAL·다음](../../design/original-user-task-lineage.md)·[봉인 증거](../../evidence/original-user-task-lineage-2026-10-20.json). 원래 init TGID만 고르던 누락을 같은 wake hook의 관측 initiator 세대·원래 pidfd·Start 전 origin cut으로 연결했다. 새 명시 profile만 사용하고 기존 source/S1·Raw COMMIT·archive/headACK·중앙 usage/release·원장·Credit을 재사용한다. 권한/hook/새 source·키·회계기0·모든 물리/회계 권위 flags=false다.

같은 승인 Spark에서 **GPU 없는 비특권 init1→fork 자식7 native14/file birth1/import1**, 원래 wake31·origin14/native0/clock0/task25 cut·같은 pidfd 생존 중 Raw 읽기·Root2 단회 Free·FD/자식/trace/자기 cgroup/tmpfs 정리·기존 controls/prefix 보존을 확인했다. 실제38body·31hook/54map/value574336byte/FD150·Raw92624byte/24조각29batch다. 이는 실제 OCI 구성요소이며 공식 full factory/live 제품 source/S1·LWS·독립 allocation/end/fence·비영 정산 수용은 아니다. LOCAL marker/재생·exit/ACK·callback 반환으로 승격하지 않는다.

관련76파일2294개 첫 실행2293통과/기대값1실패→독립 기대 상수 한 줄만 교정 후 해당6개 통과다. 생산14파일 불변·**고유2294 최종 통과 증거, 실제2300실행/2299통과/초기1실패/미해결0**·경고30+2다. 단일 시험 source snapshot 전부 통과와 구분한다. 최종 source1910·정적6exit0·wheel340/80/343source3build/3import·과거 LOCAL 서명1240/CPU/bytecode 동일이다. **전체803파일24344는 수집만/최신 전수0**이다. 원문272/audit `7a489d32`/result `14b85fb7`·옛777/SQL62/lock/원본11/동결45 보존·자기 잔여0·DB35 I/O0·Unknown/Credit/slot 쓰기0다.

**다음 필수 개발·시험 P1-O3/R2-A:** 원래 공식 Create/anchor/Start/exit·재시작·live source/S1, 전체 FD/VMA·dup/fork/shared table·SCM queue/위임·지원 inventory/다른 constructor/MIG·독립 allocation/end/fence·지연 완료다. 기존 필수 ALL 선행 조건은 유지하며 같은 실패/OS/승인 반복으로 대체하지 않는다. 이어 같은 사용자GPU/LWS의 기존 중앙 **비영 정산·지원 다중노드 → 동일 설치P2 API/CLI/worker 여정 → 고정P3/RC·안정 source 최종 전수**다. Unknown 소급·새 source/project 우회·선택 기능 확대0·**첫 배포판 미완료**다.

## v0.786 이력 — P1-O3/R2-A 실제 OCI 구성요소 통과, 공식 source/S1 수용 잔여

[원래 task 재사용 계약·복구](../../design/original-task-object-incarnations.md)·[봉인 증거](../../evidence/original-task-object-incarnations-2026-10-20.json). pointer+정확한 start ns의 불변 key로 실제 runc 주소 재사용을 교정하고 엄격한 typed 구체 클래스 연결을 보강했다. 원래 pidfd/cut·current/CAS·256한도·중복/부분/포화 Gap과 기존 source/S1·전달·중앙 회계를 유지한다.

동일 승인 Spark에서 실제 runc Create 이전 arm→target cgroup에 배치된 원래 init pidfd 보유→native0/clock0/task23 cut→Start→동일 pidfd 생존 중 Raw 읽기를 확인했다. UID/GID65532·capability5종0·NoNewPrivs1·원래 wake29/사용자task1/native14/file birth1/import1·Root2 단회 Free·33program load·31link/miss0·부모/사용자FD복원·정리 오류0이다. 자기16KiB NO_MAP export/dup/import이며 CUDA kernel 실행은 아니다. runc5명령과 전후 검사22명령exit0·기존22prefix/Pod/helper controller/sibling 보존·자기 cgroup/fixture/tmpfs 제거를 확인했다. 기존31hook/54map/value572288byte/관측FD150는 같고 private task key만2048byte 증가한다(kernel overhead 제외).

공식 full factory/live source/S1·LWS·physical/정산 수용은 아직 아니다. LOCAL cut/재생·callback 반환/exit/ACK로 반환을 추정하지 않는다. 초기 controller/stdio 실패·정확한 자기 init/3bits 복구와 최종 전후 byte 보존을 구분해 기록했다. 새 권한/OS/driver/제품DB·DB35 변경0이다.

고정 source1903 **관련71파일2204수집/실행/통과·신규26·실패/오류/skip0·경고29**·276×4+275×4다. 정적6exit0·offline wheel338/80/343source의3build/3import exit0·기존 CPU 원문/record ID·기본40/window4/buffer6/file8/옛wake1 byte·과거 LOCAL 서명1240 재생/파일 동일이다. **전체798파일24254는 수집만·최신 전수 실행0**이다.

사적 root `/tmp/gp786-oci-window.xjeqx49P`의 원문777·audit `217c248c`/result `4c1ebf9c`를 봉인했다. 옛 Raw265/SQL62/uv.lock/원본11/동결45 불변·자기 시험/PG/OCI 잔여0·DB35 I/O0·Unknown180/source196/oldGap/Credit/slot 보존이다. 검토/커밋/main clean은 같은 root의 review/postcommit 기록을 따른다.

**다음 개발·시험 P1-O3/R2-A:** 이번 실제 OCI 구성요소를 원래 공식 GPUProcess/GPUDriverProcess Create·anchor·Start/exit·재시작·live 제품 source/S1로 수용한다. 전체 FD/VMA·dup/fork/shared table·SCM queue/위임·지원 inventory/다른 constructor/MIG·독립 allocation/end/fence·지연 완료도 잔여다. 이어 같은 사용자GPU/LWS의 기존 중앙 **비영 정산·지원 다중노드 → 동일 설치P2 공식 여정 → 고정P3/RC·안정 source 최종 전수**다. 같은 승인/ALL3/OS 반복·진단 승격·Unknown 소급·새 source/project 우회·선택 확대0·**첫 배포판 미완료**다.

## v0.785 이력 — P1-O3/R2-A 보유 사용자/cut 구현, 공식 OCI·live source 수용 잔여

[원래 사용자창 계약](../../design/original-user-task-window.md)·[봉인 증거](../../evidence/original-user-task-window-2026-10-20.json). 원래 Create 완료의 보유 GPUProcess·같은 Begin/Ready/native cut을 기존 GPUDriverProcess와 source/S1에 결속했다. 새 Start/Raw 해석 전후 동일 pidfd/namespace/cgroup·권한/current를 검사하고 handle 상실의 재채택을 막는다. cut 이전 같은 PID 호출은 제외하되 Raw는 보존한다. 기존 전달/회계 재사용·새 source/key/table/journal/회계기0이며 물리/fence·정산 권위는 false다.

고정 source1902 **관련70파일2178수집/실행/통과·신규44·실패/오류/skip0·경고29**·정적6exit0·offline3build/3import exit0·옛 CPU/프로그램 byte 및 로컬 서명1240 불변이다. **전체797파일24228은 수집만·전수 실행0**이다. 같은 Spark의 읽기22+actual22명령exit0·36body·31hook/54map/150관측FD를 유지하며 원래 자기 자식 pidfd를 GPU 전 cut부터 Raw 읽기까지 보유해 이후14호출·task/file/import/typed 연결·정리를 확인했다. 실제 OCI/LWS/live source나 독립 physical 수용은 아니다. 실제 cgroup 이동0·지속 host/RBAC/OS/제품DB·DB35 변경0·22prefix/Unknown180/source196/oldGap/Credit/slot 보존이다. 준비 실패·첫 옛 의존 import 실패도 보존했으며 원문265/audit `adf6b7dc`/result `732ce06e`·자기 fixture 잔여0이다.

**다음 개발·시험:** 공식 기존 GPU runtime의 `rm_history_observation` 선택 경로를 사용해 원래 OCI 생성·anchor 이동·Start/exit·재시작과 live 제품 source/S1을 실제 수용한다. 전체 FD/VMA·dup/fork/shared table·SCM queue/위임, 지원 inventory/다른 constructor/MIG·독립 allocation/end/fence·지연 완료는 아직 닫지 않았다. 이후 같은 사용자GPU/LWS의 기존 중앙 **비영 정산·지원 다중노드 → 동일 설치P2 공식 여정 → 고정P3/RC·안정 source 최종 전수**로 끝낸다. 같은 승인/ALL3/OS 반복·Unknown 소급·새 source/project 우회·선택 기능 확장0·**첫 배포판 미완료**다.

## v0.784 이력 — P1-O3/R2-A task/file/typed 통합, 원래 사용자/source 수용 잔여

[원래 통합 계약·잔여](../../design/original-task-file-custody.md)·[봉인 결과](../../evidence/original-task-file-custody-2026-10-20.json). 원래 task 객체/start ns의 최초 기동을 같은 파일 생성·실제 get/import·typed/native 세대와 하나의 원래 native seal에 결속했다. 파일 생성자와 import 호출자는 별도로 보존하고 다르면 표시하며, 관측 worker/PID/FD/inode로 사용자 소유나 전달 종료를 추정하지 않는다. 기존 actor/S1 Raw COMMIT/current·archive/headACK·중앙 usage/release·원장·Credit을 재사용하고 새 source/key/table/journal/회계기0이다.

같은 승인 Spark의 읽기22+actual22명령exit0·최신33body로 **자식 task 기동1→같은 task의 file birth1/get/import slot12→typed5→동일 file/buffer callback 반환**을 확인했다. native14/참조5·첫 FD 등록201/4 보존·31link/miss0·33program load·부모current561/자식32·자기Root2 단회 Free/정확한 자식 회수/부모·자식FD복원/정리 오류0이다. 임시31hook·54map/value572288byte(커널 overhead 제외)·관측FD150(기존 file141+9)이며 새 capability/상주 observer·지속 host/노드/RBAC/OS/driver/서비스/설치/제품DB 변경0·22prefix 보존이다.

고정 source1896 **관련63파일2057수집/실행/통과·신규44 포함·실패/오류/skip0·경고29**·258+257×7이다. 정적6exit0·wheel337/79/343source의3build/2import exit0·CPU wire/기본40/window4/buffer6/file8/wake1프로그램 byte 동일·실제 Raw20frame90576byte의 LOCAL TEST 재생2회 동일을 확인했다. 전송은 실제23조각/28batch로 기존24조각 상한을 유지했다. **전체793파일24184는 수집만·최신 전수 실행0**이다.

초기 수집1오류·TEST import17실패/53통과→CPU70통과·integration41통과/조각 기대1실패·타입9오류·정렬1오류·sandbox offline cache의 build 이전 거절을 보존했다. 첫 actual은 perf FD 기대149/실제150 차이로 arm/GPU 이전 중단·정상 정리 후 private 기대만 보정했다. 첫 로컬 재생의 합성/실제 cgroup 불일치는 원문/decoder를 바꾸지 않고 wrapper만 보정했다. 준비 통과의 최종 가산·실행 중 source 변경·시험 중단/재시작0이다.

실제 helper 자식은 원래 OCI 사용자/LWS가 아니며 LOCAL TEST 재생은 원래 live 제품 source/S1 인증이 아니다. 같은 task·file·typed callback 관계도 전체 FD/VMA·SCM 수명 종료, 물리/fence 또는 비영 정산/다중노드·동일 설치P2/P3 수용은 아니다. 권위 flags는 고정 false다. 사적 root `/tmp/gp784-task-file.qW9Rqt4T`의 원문249·audit18556093/resulteba796d9·옛 Raw347/SQL62/lock/원본11/동결45 불변·자기 시험/PG/helper 잔여0·DB35 I/O0이다. Unknown180/source196/oldGap/Credit/slot 보존·검토/커밋/main clean은 같은 root의 review/postcommit 기록을 따른다.

**다음 개발·시험 P1-O3/R2-A:** 이 단일 task/file/typed 창을 원래 GPUProcess/GPUDriverProcess의 보유 신원·namespace/cgroup·현재 권한·source/S1에 결속하고 실제 OCI 사용자 생성/이동/재시작의 관측 범위를 검증한다. dup/fork/shared table·SCM queue/위임·VMA의 누락/경쟁/재시작·지원 inventory/독립 allocation/end/fence·지연 완료·원래 live source 실제 수용도 잔여다. 이어 같은 사용자GPU/LWS의 기존 중앙 **비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 최종 전수**다. 같은 승인/ALL3/OS 반복·진단 승격·Unknown 소급·새 source/project 우회·선택 기능 확장0·**첫 배포판 미완료**다.

## v0.783 이력 — P1-O3/R2-A 원래 task 기동 연결, 사용자/file/source 통합 잔여

[원래 task 계약·미완료 경계](../../design/original-kernel-task-generations.md)·[검증 결과](../../evidence/original-kernel-task-generations-2026-10-20.json). 원래 kernel task 초기 기동을 공개 BTF의 실제 task 객체/start_boottime ns와 함께 수집하고 native 진입·반환의 같은 생성 ordinal에 결속했다. 숫자 PID/늦은 snapshot으로 관측 이전 task를 채택하지 않으며 pointer 재사용·부분 발행·누락·포화는 Gap이다. 명시 opt-in profile이며 기존 기본 경로는 그대로다. 기존 actor/S1 Raw COMMIT/current·archive/headACK와 중앙 usage/release·원장·Credit을 재사용한다. **file/typed·원래 OCI 사용자/live source와의 최종 통합 및 physical/정산 권위는 아직 아니다.**

같은 승인 Spark의 읽기22+actual22명령exit0·최신30body·**자기 자식의 초기 task 기동1 → 같은 task/start ns → 원래 native14호출**을 확인했다. 첫 opaque FD 등록201/4도 보존·import slot12/참조5·3link/miss0·5program load·current44+32·관측FD20(별도pipe2/native2)·자기Root2 단회 Free·정확한 자식 회수/부모·자식FD복원·정리 오류0이다. native profile에 임시wake hook1개를 더한 총3hook·9map/value67464byte(kernel overhead 제외)이며 새 capability/상주 observer·지속 host/노드/RBAC/OS/driver/서비스/설치/제품DB 변경0·22prefix 보존이다.

고정 source1889 **관련59파일2013수집/실행/통과·신규60 포함·실패/오류/skip0·경고27**이다.252×5+251×3의 terminal/JUnit/동일 ID/전후SHA·정적6exit0·offline wheel334/79/343source의3build/2import exit0·CPU wire/기본40/buffer6/native window4프로그램 byte 동일을 확인했다. 실제 Raw4frame/54512byte·14조각/19batch의 LOCAL TEST 재생2회는 동일했고 원래 live source 인증과 구분한다. **전체789파일24140은 수집만·최신 전수 실행0**이다.

초기 관련2013의2001통과/12실패는 TEST map 보조 필드와 기존 GSP map의 이름/행 모양 충돌이었다. 모든 handle 종료 뒤 두 TEST 파일만 수정하고 동일2013 전부를 다시 통과시켰다. 생산30body/wheel byte는 동일하며 준비/확인75·옛 통과는 가산0이다. 앞선 실제 wrapper의 child scope 오기와13/14 기대 실패도 정리/원문과 함께 보존한다. 실행 중 source 변경·시험 중단/재시작0이다.

사적 root `/tmp/gp783-task-birth.KAEkv3RJ`의 원문347·audit8bf72d09/result84fb932c·옛 Raw189/SQL62/lock/원본11/동결45 불변·자기 시험/PG/helper 잔여0·DB35 I/O0이다. Unknown180/source196/oldGap/Credit/slot 보존·검토/커밋/main clean은 같은 root의 review/postcommit 기록을 따른다.

**다음 개발·시험 P1-O3/R2-A:** 새 task 생성 map/native slot을 기존 file/typed 원래 세대와 같은 수집 창에 통합하고 원래 GPUProcess/GPUDriverProcess 보유 신원·권한/current·source/S1에 결속한다. dup/fork/shared table·SCM queue/위임·VMA의 누락/경쟁/재시작·완전 지원 inventory/독립 allocation/end/fence·pool/firmware 지연 완료·원래 live source 실제 수용이 잔여다. 이어 같은 사용자GPU/LWS의 기존 중앙 **비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 최종 전수**다. 같은 승인/ALL3/OS 반복·진단 승격·Unknown 소급·새 source/project 우회·선택 기능 확장0·**첫 배포판 미완료**다.

## v0.782 이력 — P1-O3/R2-A 원래 파일 세대 연결, 사용자/위임·live 수용 잔여

[계약·실제/로컬 한계·다음](../../design/original-file-description-custody.md)·[봉인 증거](../../evidence/original-file-description-custody-2026-10-20.json). 원래 공개 DMA-BUF file 객체를 buffer/native/typed import 세대에 직접 결속했다. 숫자 FD/inode join 없이 공개 BTF file pointer만 검증하고 file release와 NVIDIA buffer release를 구분한다. 동일 pointer 재사용은 이전 같은 세대의 두 callback 반환 뒤에만 허용하며 부분 발행·교체·누락·seal 경쟁은 Gap이다. 기존 actor/S1 Raw COMMIT/current·archive/headACK·중앙 usage/release·원장·Credit을 재사용한다.

같은 승인 Spark의 읽기22+actual22명령exit0·최신27body·**file/buffer birth1→실제 get→원래 native import slot11→SGT/DMA→같은 file/buffer callback 반환**을 확인했다. native13/참조5/typed5·30link/miss0·32program load·current567·관측FD141·자기Root2 단회 Free/부모FD복원·오류0이다. 이전28hook보다2hook/4map/15,428valuebyte/10FD 증가한 임시30hook·48map/value558,396byte(커널 overhead 제외)이며 새 capability/상주 observer·지속 host/노드/RBAC/OS/driver/설치/제품DB 변경0·22prefix 보존이다.

고정 source1881 **관련54파일1953수집/실행/통과·신규54·실패/오류/skip0·경고27**,245+244×7·정적6exit0·wheel331/79/343source/5exit0·CPU wire/기본40/buffer6 byte 동일·실제 Raw81228byte/21조각/26batch의 LOCAL TEST 재생2회 동일이다. 초기56/26/보정27은 가산0·TEST 오류5와 타입/캐시 거절을 보존했다. 원문189/auditcbf43b9c/resultffcbe80e·옛 Raw131/SQL62/lock/원본11/동결45·자기 fixture 잔여0이다. **전체784파일24080은 수집만·최신 전수 실행0**이다.

같은 파일 callback은 전체 사용자 process birth/FD/VMA·SCM 위임/독립 backing·physical/fence·원래 live 제품 source/S1이나 사용자GPU/LWS 비영 정산/다중노드·동일 설치P2/P3 수용이 아니다. 고정 authority flags false·DB35/Unknown180/source196/oldGap/Credit/slot 보존·검토/커밋/main clean은 같은 root 기록을 따른다.

**다음 개발·시험 P1-O3/R2-A:** 이 원래 파일 세대를 원래 사용자 process/native/관측 source/S1에 결속하고 dup/fork/shared table·SCM queue/위임·VMA의 누락/경쟁/재시작을 닫는다. 지원 FD-export 제한·다른 constructor/MIG·완전 inventory/독립 allocation/end/fence·지연 완료·live source 실제 수용 뒤 같은 사용자GPU/LWS의 기존 중앙 **비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 최종 전수**다. 같은 승인/ALL3/OS 반복·진단 승격·Unknown 소급·새 source/project 우회·선택 기능0·**첫 배포판 미완료**다.

## v0.781 이력 — P1-O3/R2-A task FD/VMA 일관성 보강, 원래 사건 계보·live 수용 잔여

[구현·실제/TEST·다음](../../design/task-file-view-consistency.md)·[봉인 증거](../../evidence/task-file-view-consistency-2026-10-20.json). 같은 admission/End/observer 경로에서 두 metadata view를 비교하고 열거 후 FD 누락·동일 VMA 주소의 backing 교체를 거절한다. 원래 namespace/claim/root/member/pidfd/권한·CAS·중앙 회계를 보존하며 새 observer/hook/권한/source/회계기0이다. 기존 한도와 FD-export 정책을 유지하고 두 snapshot의 transient 메모리/읽기 비용을 명시했다.

source1874 **관련18파일736수집/실행/통과·신규38·실패/오류/skip0·경고18**·8×92·정적6/wheel328/79/343/5exit0·CPU wire/40기본프로그램 동일·이전 Raw120/원문131·auditd326d4b0/result94e9e3c0다. 실제 LOCAL6사례는 dup/fork·동일 FD slot 교체/close·thread 개별/공유 table·소켓 queue의 생존 참조이며 GPU/특권/VMA 양성은 TEST다. 예비214/7 가산0·전체780파일24026수집만/최신 전수0·DB35/제품DB/클러스터/host 변경0·보존 자료/Unknown/Credit/slot·자기 fixture 잔여0이다.

**다음 P1-O3/R2-A:** 원래 사용자 process/open-file-description birth·dup/fork/shared table/SCM queue/위임의 사건 계보를 native/typed/source/S1에 결속한다. 동일 inode와 두 시점 일치·빈 FD 목록은 전체 수명/반환이 아니다. FD-export 지원 제한을 지키며 다른 constructor/MIG·완전 inventory·독립 allocation/end/fence·지연 완료·원래 live source 실제 수용 뒤 같은 사용자GPU/LWS의 기존 중앙 **비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 source 전수**다. 반복 승인/ALL3/OS·oldGap/Unknown 소급·선택 확대0·**첫 배포판 미완료**다.

## v0.780 이력 — P1-O3/R2-A 참조의 내구 전달 완료(LOCAL), 실제 사용자 FD/VMA·live 수용 잔여

[계약·검증·다음](../../design/native-process-provenance-delivery.md)·[봉인 증거](../../evidence/native-process-provenance-delivery-2026-10-20.json). 기존 prospective source 정책과 원래 사용자/관측 결속 원문을 같은 outbox/API/archive/headACK·유실/재전송·원문/keyless 복구로 전달했다. 등록/Pod/capture-ready·native 서명/참조·현재 source 권한·불변 이력·중앙 회계 경계를 보존하며 새 source/회계기·hook/권한은 없다. 독립 옛 진단을 새 전체 S1 조건으로 막지 않는다.

source1873 **관련20파일496수집/실행/통과·신규35 포함·실패/오류/skip0·경고17**,8×62·정적6/wheel328/79/343/4exit0·CPU wire/40기본프로그램 동일·이전 Raw164·원문120/준비137·auditaf629047/resulta91a789a다. 초기407call통과/89실패/teardown1오류·예비25/8은 보존/가산0이며 모두 종료 뒤 같은496 전체를 보정 source로 재실행했다. 전체779파일23988수집만·최신 전수0이다. 실제 로컬 TLS/API/새 `/tmp` PG/archive/서명·restart 시험이지 실제 pilot/GPU/원래 live source·physical/정산 수용은 아니다. DB35/제품DB·host/클러스터 변경0·SQL62/lock/원본11/동결45·Unknown/Credit/slot 보존·자기 fixture 잔여0이다.

**다음 P1-O3/R2-A:** 실제 사용자 thread/FD/VMA의 dup/fork/shared table/SCM_RIGHTS·위임 수명을 이 참조와 원래 native/typed 세대에 결속한다. Create 완료·worker/PID/FD 번호·누적 관측/ACK를 전체 birth나 반환으로 승격하지 않는다. 다른 constructor/MIG·완전 inventory·독립 allocation/end/fence·지연 완료와 원래 live source 수용 뒤 같은 사용자GPU/LWS·기존 중앙 **비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 source 전수**다. 반복 승인/ALL3/OS·oldGap/Unknown 소급·새 source/project 우회·선택 확대0·**첫 배포판 미완료**다.

## v0.779 이력 — P1-O3/R2-A 사용자/관측 창 원문 연결, 신규 참조 전달·실제 FD/VMA 잔여

[계약·한계·다음](../../design/original-user-observation-binding.md)·[봉인 증거](../../evidence/original-user-observation-binding-2026-10-19.json). 새 GPU intent에 관측 결속을 선언하고 같은 원래 journal의 `GPUProcess → GPUDriverProcess → 성공 Receipt`를 연결했다. capture-start/ready·사용자 원문을 SHA로 결속하고 이후 target 관측의 참조 누락/교체/미래 참조를 거절한다. 새 Start 현재성·단회 발행/경쟁·Unknown·비소모 callback을 검증하며 Known/Owned 정리/독립 legacy 진단은 새 사용자/source를 요구하지 않는다. 새 hook/map/권한/source/key/journal/회계기0·기존 중앙 경로 재사용이다.

source1871 관련42파일 **1471수집/실행/통과·신규10 포함·실패/오류/skip0·경고18**,184×7/183의 terminal/JUnit/node ID/전후SHA·정적6/wheel328/78/3exit0이다. CPU 원문/record ID·40기본프로그램 동일·과거 LOCAL fixture journal1240 서명 재생/파일 동일·이전 원문142 보존·원문164/auditf0689e92/resultda736f19를 대조했다. 준비 보정/실패·예비2/8/2는 보존/가산0이다. **전체778파일23953은 수집만·최신 전수0**이다. 새 실제 pilot/GPU/source/S1/신규 kind archive/headACK/physical/정산 수용·지속 host/노드/RBAC/OS/driver/제품DB·DB35 변경0·보존 자료/Unknown/Credit/slot·자기 fixture 잔여0이며 검토/커밋/clean은 같은 root 기록을 따른다.

**다음 P1-O3/R2-A 개발·시험:** 이 원래 참조를 기존 source/S1·archive/headACK·유실/재전송/keyless 복구에 전달하고 사용자 thread/FD/VMA·dup/fork/shared table/위임의 실제 수명과 결속한다. 누적 관측 domain 연관을 모든 이벤트 소유·전체 birth나 물리 반환으로 승격하지 않는다. 다른 constructor/MIG·exact580 완전 지원·독립 allocation/end/fence·지연 완료 뒤 실제 사용자GPU/LWS·기존 중앙 **비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 source 전수**로 끝낸다. 같은 승인/ALL3/OS 반복·Unknown 소급·선택 범위 확대0·**첫 배포판 미완료**다.

## v0.778 이력 — P1-O3/R2-A 원래 GPU 사용자 init 결속, live source/FD·VMA 수명 잔여

[계약·로컬 범위·다음](../../design/original-gpu-process-custody.md)·[봉인 증거](../../evidence/original-gpu-process-custody-2026-10-19.json). CPU의 기존 pidfd/cgroup·고정 Create 완료 구현을 GPU에 재사용했다. 원래 사용자 init의 PID/start/boot/승인 nonroot UID·GID/namespace/OCI cgroup을 같은 dispatch journal의 `GPUProcess`에 내구 기록하고 새 Start 전에 같은 신원·현재 권한을 재검사한다. 설치/중앙 AND·CAS/불변 이력·Known/Unknown 및 기존 Owned 정리를 유지한다. 새 source/key/table/journal/회계기0이며 중앙 usage/release·원장·Credit을 재사용한다.

고정 source1869 관련27파일 **1000고유사례 통과·신규34 포함**이다. 처음996통과/4Go cache setup오류→같은 source4재통과이며 중간2setup오류/진단 로그 internal-error1도 보존했다. 총1008선택·실제 사례 기록1006·runner 포함JUnit1007·경고21·**단일1000 all-green은 아니다**. 이전 source945통과/51CPU분기 실패/4cache setup오류와 대표2/예비 수는 가산0이다. 정적6exit0·wheel328/77/3exit0·CPU 원문/record ID·40기본프로그램 byte 동일·원문142/준비90/옛 Raw165를 대조했다. **전체777파일23943은 수집만·최신 전수0**이다. 새 실제 pilot/GPU·whole 설치/live source/S1·physical/fence·비영 정산/다중노드 수용0·지속 host/OS/driver/RBAC/제품DB·DB35 변경0·보존 자료/Unknown180/source196/oldGap/Credit/slot·자기 fixture 잔여0이다. 검토/커밋/clean은 같은 root 기록을 따른다.

**다음 개발·시험 P1-O3/R2-A:** 원래 사용자 init을 관측 provenance/source/S1/current 및 FD/VMA·dup/fork/shared table/위임 수명에 직접 결속한다. Create 완료 신원을 전체 kernel process birth/worker 관측으로 승격하지 않는다. 다른 constructor/MIG·exact580 완전 지원·독립 allocation/end/fence·지연 완료도 잔여다. 이어 실제 사용자GPU/LWS의 기존 중앙 **비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전수**이며 같은 승인/ALL3/OS 반복·진단 승격·Unknown 소급·선택 범위 확대0·**첫 배포판 미완료**다.

## v0.777 이력 — P1-O3/R2-A 원래 buffer birth/lookup 실제 교정, 사용자 process/전체 FD·VMA custody 잔여

[계약·실제/로컬 구분·다음](../../design/original-buffer-custody.md)·[봉인 증거](../../evidence/original-buffer-custody-2026-10-19.json). exact580의 공개 DMA-BUF 생성 반환→실제 import lookup→원래 typed/native 세대를 결속하고 기존 process incarnation/pidfd로 관측 worker를 pin한다. 같은 native seal counter·원래 actor/S1 Raw COMMIT 후 decode/current·archive/headACK/재전송/재시작·중앙 회계를 재사용한다. 종류별1024/native256 상한을 줄이지 않은4byte typed safe map·Raw77000byte/20조각/25batch·기존40프로그램 byte 동일이다. 새 source/key/table/회계기0·physical/ALL 경계 보존이다.

같은 승인 Spark 읽기22+actual22명령exit0·current516·**buffer birth1→lookup1→같은 import/native slot11→SGT/DMA·같은 buffer release callback 반환**을 확인했다. native13/참조5/typed5세대·28link/miss0·30program load·FD131(own pidfd1 포함)·자기Root2단회Free/FD원복이다. 이전22hook 대비6hook/29FD 증가·23body 사적 메모리 실행·지속 host/RBAC/OS/driver/서비스/설치/제품DB 변경0·22prefix 불변이다. **관측 worker pin은 사용자 process birth/위임 custody가 아니며 whole 설치·원래 live 제품 source/S1·완전 GPU/physical/fence·GPU 비영 정산/다중노드 수용도 아니다.**

최종 source1867 **관련49파일1853수집/실행/통과·신규64 포함·실패/오류/skip0·warning17(3/3/4/7)**·464/463/463/463 terminal/JUnit/node ID/전후SHA·정적6/회귀4exit0·auditb6ff454b/result079b0a57/raw165다. 준비 실패/오류·stack key 보정·가짜 group LOCAL 재생 거절을 보존하며 준비 통과 수는 가산0이다. 실제원문 LOCAL TEST 재생2회·wheel328/76source/import3exit0·실제23body 생산 byte도 최종과 같다. **전체776파일23909는 수집만·최신 전수0**이다. SQL001..062/lock/원본11/동결45/옛 Raw137·서명·DB35/Unknown180/source196/oldGap/Credit/slot 보존·자기 pytest/fixture PG 잔여0이다. 검토/커밋/main clean은 같은 root 기록을 따른다.

**다음 개발·시험 P1-O3/R2-A:** 실제 FD/VMA 참조 수명을 dup/close·fork/shared table·SCM_RIGHTS/위임·재시작까지 닫고 사용자 실행의 원래 process birth·source/S1/current에 직접 결속한다. 관측 worker나 callback을 사용자 출처로 승격하지 않는다. 다른 constructor/MIG·독립 allocation/end/fence·pool/firmware 지연 완료 뒤 실제 사용자GPU/LWS·기존 중앙 **비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전수**다. 같은 승인/ALL3/OS 반복·진단 승격·Unknown 소급·선택 기능0·**첫 배포판 미완료**다.

## v0.776 이력 — P1-O3/R2-A typed/native 직접 연결 실제 교정, 외부 FD/process birth 결속 잔여

[생산 계약·실제/로컬 구분·다음](../../design/original-native-resource-chains.md)·[봉인 증거](../../evidence/original-native-resource-chains-2026-10-19.json). exact580 기존5종 typed 세대를 원래 native 실행에 결속했다. page/import는 동일 active slot/arg-copy/worker를, SGT/DMA는 진입의 원래 부모 세대 stamp를 반환에서도 재검사한다. 같은 seal counter·원래 actor/S1 Raw COMMIT 후 decode/current·내구 전달/재시작·중앙 회계를 재사용한다. 종류별1024상한을 유지한 safe1025×8·Raw90904byte/23조각/28batch·기본20프로그램 byte 동일이며 새 source/key/table/회계기0·physical/ALL 경계 보존이다.

동일 승인 Spark 읽기19+actual22명령exit0·current362·**native13/참조5·system-page1→DMA1, import1→SGT1→DMA2**·다섯 원래 자원 해제 반환·22link/miss0·tracingFD102·자기Root2단회Free/FD원복이다. contiguous-page 실제0은 CPU 양성과 구분한다. 기존5종 observer의 임시 통합이며 이전6hook/FD30 대비16hook/72FD 증가·19body private-memory 실행이다. 지속 host/RBAC/OS/driver/서비스/설치/제품DB 변경0·22prefix 불변이다. **whole 설치·원래 live product source/S1·외부 backing/process birth·physical/fence·GPU 비영 정산/다중노드 수용은 아니다.**

최종 고정 source1859 **관련43파일1659수집/실행/통과·신규72 포함·실패/오류/skip0·warning17(3/3/3/8)**·415/415/415/414 terminal/JUnit/node ID/전후SHA·정적6/회귀4exit0·audit345c5a0d/resultcaf49edb/raw137다. 준비45/46/9 가산0·offline wheel324/76source/import3exit0·실제원문 LOCAL TEST 재생2회·실제19body byte도 최종과 같다. **전체772파일23845는 수집만·최신 전수0**이다. SQL001..062/lock/원본11/동결45/옛 Raw193·서명·DB35/Unknown180/source196/oldGap/Credit/slot 보존·자기 pytest/fixture PG 잔여0이다. 검토/커밋/main clean은 같은 root 기록을 따른다.

**다음 개발·시험 P1-O3/R2-A:** 외부 FD 객체 birth·process birth·dup/import/위임 custody와 원래 typed/native 세대·source/S1/current 결속이다. PID/FD 재사용·close/dup/전달 경쟁·누락/실패/포화·재시작, 다른 constructor/MIG·독립 allocation/end/fence/FD-VMA·pool/firmware 지연 완료도 잔여다. 이후 실제 사용자GPU/LWS·기존 중앙 **비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전수**다. 같은 승인/ALL3/OS 반복·진단 승격·Unknown 소급·선택 기능 확장0·**첫 배포판 미완료**다.

## v0.775 이력 — P1-O3/R2-A 원래 import/native 결속 실제 교정, 외부 backing/SGT·DMA 결합 잔여

[구현·실제 범위·다음](../../design/original-native-import-generations.md)·[봉인 근거](../../evidence/original-native-import-generations-2026-10-19.json). exact580 기존 typed import의 생성 세대를 같은 native slot/arg-copy/worker에 진입부터 결속·반환 재검사한다. native seal callback counter/원래 actor/S1 COMMIT 후 decode/current·불변 Raw/Gap·기존 전달/복구/중앙 회계를 유지한다. 선택6hook·FD30·safe map 전체 복사·Raw82192byte/21조각/26batch이며 성공 import callback 누락은 Gap이다. 새 source/key/table/회계기0·기본 bytecode/physical/ALL 경계 보존이다.

같은 Spark 읽기19+actual22명령exit0·current87·native13/참조5/import1/원래 slot11·같은 import 해제 반환·6link/miss0·자기Root2단회Free/FD원복이다. 임시 자기16KiB NO_MAP/export/dup/import 관측이며 **whole 설치·원래 live source/S1·외부 backing/process birth·physical/fence·GPU 비영 정산/다중노드 수용은 아니다**. 실제원문 LOCAL TEST 재생2회·wheel321/76source/import3exit0·실제18body 생산 byte도 최종과 같다.

최종 source1852 **관련39파일1587수집/실행/통과·신규61 포함·실패/오류/skip0·warning15**·397/397/397/396 terminal/JUnit/node ID/전후SHA·정적6/회귀4exit0·auditf6dda592/result69c221cf/raw193다. 첫 회귀1365통과/222fixture 실패는 모두 종료 후 TEST3줄 보정·520 및 준비시험 가산0이다. 전체768파일23773수집만/최신 전수0·SQL001..062/lock/원본11/동결45/옛 Raw76/서명·22prefix/DB35/Unknown/oldGap/Credit/slot 보존·자기 pytest/fixture PG 잔여0이다.

**다음 개발·시험 P1-O3/R2-A:** 원래 import 세대와 기존 prospective SGT/DMA 생성 세대의 직접 결속, 외부 FD 객체/process birth·dup/import/위임 custody와 원래 source/S1/current다. 다른 constructor descriptor·누락/실패/포화/MIG·경쟁/재시작·독립 allocation/end/fence/FD-VMA·대상 pool/firmware 지연 완료를 닫아야 한다. native import 해제나 실제 교정 하나로 physical selector를 켜지 않는다. 이후 실제 사용자GPU/LWS·기존 중앙 **비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전수**다. 같은 승인/ALL3/OS 반복·Unknown 소급·새source 우회·선택 기능 확장 없이 **첫 배포판 미완료**다.

## v0.774 이력 — P1-O3/R2-A import 분류 누락 보정/복제 연결, 외부 신원 producer 잔여

[계약·구현·잔여](../../design/native-backing-obligations.md)·[봉인 근거](../../evidence/native-backing-obligations-2026-10-19.json). exact580 일반 constructor의 메모리 class0x3E/0x71에도 backing/import 미해결을 유지했다. 같은 원래 Raw의 origin/alias 구간을 연결하고 exporter native Free 뒤 수신 참조를 유지한다. 입력 FD/주소/limit의 사후 일치로 객체를 합치지 않으며 descriptor 없는 NVOS21 import도 명시 미해결이다. S1 COMMIT 후 decode/current·기존 원문/ACK/복구/중앙 회계 재사용·새 hook/mode/source/키/회계기0·physical/ALL 경계 byte 불변이다.

고정 source1845 **관련28파일715수집/실행/통과·신규34 포함·실패/오류/skip0·warning15**·179/179/179/178 terminal/JUnit/node ID/전후SHA·정적6/회귀4exit0·audit4738b558/resulta237d460/raw76다. 초기34 가산0·offline cache 거절 보존/별도 경로 빌드·wheel318/76source/import3exit0·전체764파일23712수집만/최신 전수0이다. 이전 실제 native13/descriptor1/참조2 원문을 로컬 TEST 두 번 재생한 것이며 **새 실제 source/S1·backing/physical/fence·GPU 비영 정산/다중노드 수용은 아니다**. SQL001..062/lock/원본11/동결45/옛 Raw152·서명/DB35/Unknown/oldGap/Credit/slot 보존·자기 pytest/fixture PG 잔여0이다.

**다음 개발·시험 P1-O3/R2-A:** 기존 `_Import`/SGT/DMA 원래 세대를 같은 prospective native active slot과 process/FD birth에 연결한다. 다른 constructor descriptor·외부 dup/import/위임·누락/실패/포화/MIG·경쟁/재시작·독립 allocation/end/fence/FD-VMA·대상 pool/firmware 완료는 잔여다. 모든 관측 native 참조 종료나 현재 파생 의무를 외부 backing 신원/physical 적격성으로 승격하지 않는다. 이어 실제 사용자GPU/LWS·기존 중앙 **비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전수**로 끝낸다. 같은 승인/ALL3/OS 반복·Unknown 소급·새source 우회·선택 기능 확장 없이 **첫 배포판 미완료**를 유지한다.

## v0.773 이력 — P1-O3/R2-A 원래 allocation descriptor 수집·실제 교정 완료/전체 적격성 잔여

[현재 계약·실제/로컬 구분·다음](../../design/exact580-allocation-descriptors.md)·[봉인 증거](../../evidence/exact580-allocation-descriptors-2026-10-19.json). 기존 native 호출의 NVOS02 descriptor를 원래 참조 세대와 결속했다. limit과 포인터/FD 존재 상태만 내보낸다. 주소·FD 번호는 원문에 보존하지 않고 주소 역참조·FD lookup·사용자 내용 읽기도 하지 않는다. 원래 S1 COMMIT 후 decode/current·actor/FD/CAS·기존 archive/headACK/재전송/keyless 복구·중앙 회계를 재사용한다. 기본 bytecode/옛 서명/한도 보존·새 source/key/table/회계기0이다. **descriptor 관측과 backing/physical 적격성은 구분**한다.

고정 source1844 관련27파일 **681수집/실행/통과·신규59 포함·실패/오류/skip0·warning14**·171/170/170/170 node ID/JUnit/전후SHA·정적6/회귀4exit0·audite20eb121/result8525a9b6/raw152다. 초기75/7/39 가산0·TEST2실패/fixture1오류 및 실제 준비 adapter의 GPU/hook 전 NameError를 보존/보정했다. 전체763파일23678수집만/최신 전수0·offline wheel318/76source와 실제 frame49264byte의 로컬 TEST 재생2회도 대조했다.

같은 Spark 읽기19+보정 actual22명령exit0·current47·13호출/참조5/descriptor1·limit16383·12tracingFD/2nativeFD·2link/miss0·자기Root2단회Free/FD원복이다. 자기 NO_MAP16KiB/복제1개의 native 계보이며 **whole 설치·원래 제품 live source/S1·backing/physical/fence·비영 GPU 정산/다중노드 수용은 아니다**. 지속 host/권한/RBAC/OS/driver/설치/제품DB 변경0·SQL001..062/lock/원본11/동결45/옛 Raw·서명/22prefix/DB35/Unknown/oldGap/Credit/slot을 보존한다.

**다음 개발·시험 P1-O3/R2-A:** 외부 backing의 실제 객체/FD 세대·process birth·dup/import/위임 소유권과 다른 allocation 경로의 descriptor 포괄성을 닫는다. 원래 source/S1/current·실패/누락/포화/MIG/경쟁/재시작·독립 allocation/end/fence/FD-VMA·대상 firmware/pool/deferred 완료를 결합해야 하며, 존재 bit/limit/Free0/부분 NVML로 대체하지 않는다. 이후 실제 사용자GPU/LWS·기존 중앙 **비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 source 전수**다. 새source 우회/Unknown 소급/선택 기능 확장 없이 **첫 배포판 미완료**를 유지한다.

## v0.772 이력 — P1-O3/R2-A native 참조 inventory 구성 요소 완료·전체 backend 잔여

[구현 계약·다음](../../design/exact580-native-reference-inventory.md)·[봉인 증거](../../evidence/exact580-native-reference-inventory-2026-10-19.json). exact580 native Root/객체 세대와 복제 계보를 기존 original Raw에서 재구성한다. 다른 client의 참조는 exporter Free로 지우지 않으며 slot/clock·핸들 재사용·INOUT 출력을 구분한다. 미확인 backing/import·위임·경쟁/실패는 unresolved다. 기존 S1 COMMIT 후 해석/current 재검사·불변 Raw·Gap/정리/전달/중앙 회계를 재사용하고 새 hook/API/mode/source/key/table/회계기는 없다. **완전 driver inventory/physical backend 적격화는 아직 미완료**이며 기존 RM v1과 새 파생 record 모두 실행/반환 권한이 아니다.

고정 source1836 **관련13파일447수집/실행/통과·신규45 포함·실패/오류/skip0·warning12**·112/112/112/111 node ID/JUnit/전후SHA·정적6/회귀4exit0·audit298853ca/resulta10b9cf4/raw142다. 최초 snapshot440·단위23/24/private41 가산0·전체758파일23619수집만/최신 전수0이다. 최종 offline wheel315/76source·import3exit0·이전 실제 원문 두 묶음의 로컬 새 interpreter2회 재생은 통과했지만 새 실제 명령/원래 제품 source/S1/physical/정산/설치 수용0이다. native 종료6/4는 반환 증거가 아니다. SQL001..062/lock/원본11/동결45/옛 서명·DB35/Unknown/oldGap/Credit/slot·22prefix 보존·host/RBAC/OS/driver/제품DB 변경0이다.

**다음 개발·시험 P1-O3/R2-A:** 원래 allocation descriptor와 외부 backing/dup/import 신원 producer를 source/S1/current에 결속한다. native scalar 계보만으로 포괄성을 선언하지 않고 class/경로별 parameter·누락/실패/포화/MIG/PID birth·경쟁/재시작 및 독립 end/fence/FD-VMA·대상 firmware 완료를 닫는다. 적격성 이전 selector 활성화·ALL 삭제/부분 fallback·진단 승격·oldGap/Unknown 소급은 없다. 이후 실제 사용자GPU/LWS·기존 중앙 **비영 정산/지원 다중노드 → 동일 설치P2 공식 여정 → 고정P3/RC·최종 안정 source 전수**로 종료한다. 선택 기능을 추가하지 않으며 **첫 배포판 미완료**다.

## v0.771 이력 — P1-O3/R2의 필수 경로 보정

[현재 결정·코드 근거·다음 구현](../../design/first-release-critical-path.md)·[봉인 기록](../../evidence/first-release-critical-path-2026-10-19.json). 공용 GPU engine queue의 생성과 사용자 실행별 source/native 자원의 생성을 분리한다. v770의 queue-birth 연구를 모든 실행의 추가 필수 조건으로 확대하지 않는다. 기존 코드도 GSP/RM history를 opt-in으로 두며 physical driver와 독립 deadline/fence/physical source는 여전히 필수다. 선택한 실패 capture/oldGap 삭제·RM diagnostic 승격·ALL 삭제/부분 fallback은 없다.

**다음 P1-O3/R2-A:** exact580의 명시적 지원 inventory/소유권 계약과 구체 producer를 구현한다. context-less·공유/복제/import/위임·기존 pool·지연/GSP·실패/포화/MIG/PID birth를 실제 원래 실행에 대조하고, 효과 이전 source/S1/current·독립 allocation/end/fence/host FD-VMA를 함께 닫는다. 공용 큐 증거는 후보 backend의 특정 공백을 해결하는 경우에만 사용한다. 적격 backend가 없는 동안 공식 실제 실행은 계속 거절하며 같은 ALL3/OS/완료 설치 실험을 반복하지 않는다.

현재 Spark 읽기44명령exit0·library 동일 SHA를 DATA로 재확인했다. persistence/Xorg/gnome-shell 등 FD 보유는 보였으나 안정 census/큐 수명/idle·물리/정산 증거가 아니다. 새 신뢰 whitelist·서비스 중지/reset·GPU 호출/hook·권한/OS/설치/제품DB 변경0이다. 생산 수정0·회귀 TEST1파일/5건 추가, source1833·관련7파일252수집/실행/통과·실패/오류/skip0·warning2·audit362d1613/resultbd0ae3d7/raw76이다. 초기 TEST 이름 오기2실패/3통과 가산0·전체757파일23574는 수집만이다. SQL001..062/lock/원본11/동결45/옛 서명·보존DB35/Unknown/Credit/slot·22prefix를 보존한다.

이후 같은 실제 사용자GPU/LWS·기존 중앙 **비영 정산/지원 다중노드 → 동일 설치P2 공식 offline/TLS/분리DB/API·CLI·worker/복구 → 고정P3 운영·장애/upgrade/backup·source 회수/RPO·RTO/runbook/RC·최종 안정 source 전수**로 닫는다. 원래 전체 목표의 축소·새 회계기·Unknown/oldGap 소급·새source/project 우회·선택 기능 확장0·첫 배포판 미완료다.

## v0.770 이력 — 관측 storage incarnation의 실행/S1/내구 경로 연결

[계약·실제 근거·잔여](../../design/gsp-observed-storage-incarnations.md)·[봉인 증거](../../evidence/gsp-observed-storage-incarnations-2026-10-19.json). 같은7hook에서 MQI key와 관측한 초기화/정리 entry를 append-only event·단일 state CAS·copy/receipt immutable tag로 결속했다. 주소·RPC 번호 재사용을 birth 이벤트로 구분하고, 생성 이전 큐는 Unknown·불가능 전이/경쟁/부분 발행은 Gap이다. retired/dead는 free entry 표지이며 free 성공이나 물리 종료가 아니다. 원래 actor/S1·Raw-before-decode·현재 lease/CAS·기존23조각/28batch 전달·API/archive/headACK·keyless 복구·중앙 회계를 재사용한다. 기존 mode/bytecode/서명/상한 보존·새 source/key/table/journal/회계기0이다.

source1832의 관련52파일 **1011수집/실행/통과·신규112 포함·실패/오류/skip0**, 겹치지 않는253/253/253/252·warning17·정적8/관련8명령exit0·audit8583510d/resultb616af4f/raw181이다. 전체756파일23569는 수집만이다. 초기40·비고정trial50·중간67은 가산0이며 trial 중 receipt bracket 보완을 보존했다. offline wheel agent314/evidence75source·실제 원문의 로컬 TEST 재생/새 interpreter2회도 byte 동일이다.

같은 승인 Spark 읽기18+actual각22명령exit0·단일15/36/18·두 thread8/24/12/overlap5·관측FD39·각7link/miss0·자기Root/FD복원이다. 실제 storage event0·미해결 incarnation54/36·qualified None이므로 **실제 생성/reset 양성이나 원래 source/S1·GPU/정산 수용은 아니다**. 새 권한/RBAC/OS/driver/설치/제품DB/보존35DB/Unknown/Credit/slot 변경0·SQL001..062/lock/원본11/동결45/옛 서명·22prefix 보존이다. 최종 staged 검토·커밋·main/clean은 같은 root 기록을 따른다.

다음 필수 **P1-O3/R2**는 실제 큐 생성 이전 원래 source/S1·성공 protocol 초기화·간접 allocator/reset/비동기/공유/위임/지연·exact580 명시적 완전 지원·독립 allocation/end/fence/FD-VMA다. 이어 같은 사용자 GPU/LWS·기존 중앙 **비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 소스 전수**다. 같은 승인/OS/ALL3 반복·partial 합집합·진단 승격·Unknown180/source196/oldGap 소급·새source/project 우회·선택 기능0·첫 배포판 미완료다.

## v0.769 이력 — global 큐 전이 무효화와 원래 Raw-before-Gap·관련899통과

[현재 구현·검증·잔여](../../design/gsp-queue-transition-window.md)·[봉인 근거](../../evidence/gsp-queue-transition-window-2026-10-19.json). 다른 cgroup의 큐 초기화/실패 정리/최종 정리7개 LR을 OS2hook에서 집계하며 원래 master sticky error→Raw COMMIT→Gap/소유 cleanup을 연결했다. 새7-frame/7-link closed profile만 추가하며 기존 mode·한도·서명·현재 lease/CAS·원래 S1·기존 전달/복구/중앙 회계를 보존한다. 실제 같은 Spark 단일15/36/18·두 thread8/24/12/overlap5쌍·전이0·7link/miss0·FD복원·읽기18+actual각22명령exit0다. 실제 reset 양성/생성 세대·여러 큐·다중노드·whole 설치/원래 source live 수용은 아니다.

같은 고정 source1822의 관련46파일899수집/실행/통과·실패/오류/skip0·warning12(8+4)다.450/449 실제 terminal/JUnit/nodeid/전후SHA·정적8/관련4명령exit0·audit d22aa8a0/result99363462/raw171을 대조했다. 신규76 포함·중간33/신규76 중복 가산0·초기 TEST 조기 decode1실패 보정/보존·보호 완화0이다. 전체750파일23457수집만/최신 전수0다. map12/FD35/value97680byte·추가 kernel payload/PID/포인터 역참조0·새 권한/OS/driver/설치/DB35/제품DB/Unknown/Credit/slot 변경0·SQL001..062/lock/원본11/동결45/옛 서명 보존이다.

다음 **P1-O3/R2**는 birth-bearing 원래 queue incarnation·재초기화·파괴/receipt 결속과 간접 allocator/reset·비동기/공유/위임/지연·원래 source/S1/current·내구 전달·exact580 완전 지원·독립 allocation/end/fence/FD-VMA다. 전이0을 그 증명으로 바꾸지 않는다. 이후 같은 사용자GPU/LWS·중앙 비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 소스 전수이며 선택 범위 확대·진단 승격·과거Gap/Unknown 소급·새source 우회 없이 첫 배포판을 닫는다. 현재 첫 배포판은 미완료다.

## v0.768 이력 — 기대 응답 receipt의 직접 MQI 결속·821통과+보정2재통과

[현재 계약·실제 범위·다음](../../design/gsp-direct-receipt-queue.md)·[봉인 근거](../../evidence/gsp-direct-receipt-queue-2026-10-19.json). 같은 호출/동번호의 여러 큐를 시간·last-RX로 합치지 않도록 공개 OBJRPC 필드와 원래 receipt slot을 직접 결속했다. 기존5hook에 map1/FD1·고정 읽기16byte만 추가하고 old mode/서명/한도·원래 actor/S1·Raw-before-decode·현재 lease/CAS·기존 전달/복구/중앙 회계를 보존한다.

실제 단일18/두 thread12건의 직접 결속·미해결/정리 오류0·FD복원·5link/miss0, preflight18+actual각22명령exit0다. 실제 큐그룹은 각각1개이며 두 thread는 한 Spark이지 다중노드가 아니다. 관련40파일823건 최초821통과/TEST 대상2실패·한 줄 보정 후2재통과로 고유823사례를 충족했다. 총 선택825실행이며 최종 단일 스냅샷823 all-green은 아니다. runtime production/다른TEST byte 불변·source1813·JUnit/nodeid/SHA·audit c9ebc98/result9b5bb338/raw221을 대조했다. 신규71 초기69/2와 중간 통과는 보존/가산0이다. 전체744파일23381수집만·최신 전수0·SQL001..062/lock/원본11/동결45/옛 서명·DB35/Unknown 보존이다.

남은 필수 **P1-O3/R2**: 실제 queue 생성/파괴/reset·주소 재사용·비동기/공유/위임/지연·원래 source/S1/current 내구 전달과 exact580 완전 지원·독립 allocation/end/fence/FD-VMA. 그 뒤 같은 사용자GPU/LWS·기존 중앙 **비영** 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 소스 전수로 종료한다. 같은 승인/완료OS/ALL3 반복·partial 합집합·진단 승격·Unknown/oldGap 소급·새source/project 우회·선택 기능0이며 첫 배포판 미완료다.

## v0.767 이력 — 원래 copy의 MQI 실제 결속·큐별 해석·관련752통과

[구현·시험·다음](../../design/gsp-queue-custody.md)·[봉인 기록](../../evidence/gsp-queue-custody-2026-10-19.json). 실제 copy slot의 MQI 인자를 고정 x20/x21에서 사적인 ordinal로 결속하고 기존 RPC pending/sequence·remote client 수명을 큐 domain별로 해석한다. MQI 포인터 역참조/주소 출력·새 payload 읽기는0이며 기본 mode bytecode는6개 고정 baseline hash와 같다. 새 closed queue profile을 같은 원래 actor/S1·Raw COMMIT/현재 lease·기존20조각/25batch 전달·유실/철회/keyless 복구에 연결했다. 기존 mode/서명/한도·mandatory ALL/전체 적격성·중앙 회계는 유지한다.

같은 승인 Spark에서 실제 단일 **native15/copy36·MQI 결속36/인식18**, 두 worker **native8/copy24·결속24/인식12·overlap5쌍**을 수용했다. 각각 관측 MQI 그룹1·미해결/정리 오류0·관측FD27/native3/4·자기Root3/2단회Free/FD복원·5link/miss0·preflight18+actual각22명령exit0다. 새 hook0(총5), map7→10/value96624byte·raw79136byte다. **두 worker는 한 노드 두 thread, 여러 실제 큐/다중노드·원래 제품 source/S1·fullGPU/physical/정산 수용은 아님**을 구분한다.

최종 고정 source1804의 **관련34파일752수집/실행/통과·신규72 포함·실패/오류/skip0·warning10(3+7)**, 겹치지 않는376/376 terminal/JUnit/nodeid·전후SHA·정적8/관련4명령exit0·auditd01f32/result99049f/raw220을 대조했다. **전체738파일23310수집만·최신 전수 실행0**이다. 초기 collection/TEST 음수 비교 실패·절대 경로 oracle 보정에 따른 명시 중단exit130/부분 통과·중간202는 보존/가산0·생산 보호 완화0이다. 초기 자기 `/tmp` PG2개만 정상 종료·data 보존·DB35 변경0이다.

실제15component는 최종 production byte와 같고, 원문의 로컬 TEST 재생은20조각/25batch 뒤 byte 동일·fresh interpreter2회다. agent307/evidence75source offline wheel byte/import3exit0·기존1787/SQL001..062/uv.lock/동결45/원본11/옛 서명 보존이다. 새 host권한/RBAC/OS/driver/whole설치/제품DB/Unknown/Credit/slot·production source/key/journal/table/회계기 변경0이다. 큐 그룹을 queue 생성 세대·주소 재사용 배제·전체 수명으로 승격하지 않는다.

다음 **P1-O3/R2**: 실제 queue 생성/파괴/reset·주소 재사용·직접 인식 귀속/동일 호출 다중 MQI fanout·비동기/공유/위임/지연을 원래 source/S1/current에 결속하고 exact580 명시적 완전 지원·독립 allocation/end/fence/FD-VMA를 닫는다. 이어 같은 사용자GPU/LWS·기존 중앙 **비영** 정산/지원 다중노드 → 동일 설치P2 공식 여정 → 고정P3/RC·최종 안정 소스 전수다. source/queue/전체GPU/physical/정산 권위는 false·첫 배포판 미완료이며 같은 승인/완료OS/ALL3 반복·partial/진단 승격·Unknown/oldGap 소급·새source 우회·선택 기능0이다.

## v0.766 이력 — 원래 S1·내구 전달/복구의 인식 mode·관련512통과

[계약·검증·다음](../../design/original-recognition-s1.md)·[봉인 기록](../../evidence/original-recognition-s1-2026-10-19.json). 새 명시 profile `runtime-original-rm-gsp-recognized-copies/v1`을 기존 원래 actor/S1에 연결했다. 원래 Begin의 source/revision/attempt/cgroup에서 scope를 유도하고 Ready→arm→Read intent→단회 seal/sample→Raw COMMIT→현재 lease/scope 재검사 뒤 응답 인식·기존 수명 해석을 수행한다. 기존8KiB fragment20개/총25batch·outbox/API/archive/headACK·유실/철회·원래 key 없는 복구를 재사용한다. 기본 opt-in/old mode bytes·서명·크기·ALL/전체 적격성 gate·중앙 회계를 유지한다.

고정 source1795의 **관련24파일512수집/실행/통과·신규79 포함·실패/오류/skip0·warning9(3+6)**다. 겹치지 않는256/256 실제 terminal/JUnit/nodeid·전후SHA·정적7/관련4명령exit0·audit04cb54/result5afb86/raw66을 대조했다. **전체732파일23238수집만·최신 전수 실행0**이다. 중간79통과/초기 runner 파일명 assertion은 보존·최종 가산0·생산 보호 완화0이다.

원래 S1/SQLite/actor/API/새 `/tmp` PostgreSQL/archive/복구는 실제 로컬이며 kernel/driver/권한 입력은 TEST다. 보존 actual78096byte·18건 인식은 **로컬 TEST 서명/라벨 재생**에서20조각/25batch byte 동일·fresh interpreter2회이며 새 live source/S1·GPU/physical/정산 수용이 아니다. agent305/evidence75source offline wheel byte/import3exit0·기존1785source/SQL001..062/uv.lock/동결45/원본11/옛 서명 보존·cluster/host/권한/OS/driver/설치/DB35/Unknown/Credit/slot 변경0·새 source/key/journal/table/회계기0이다.

다음 **P1-O3/R2**: 같은 승인 pilot의 prospective 원래 source/S1/current·새 fixed mode 실제 내구 전달 수용, exact580 명시적 완전 지원·queue 수명/비동기/공유/위임/지연·독립 allocation/end/fence/FD-VMA다. 이어 같은 사용자GPU/LWS·기존 중앙 **비영** 정산/지원 다중노드 → 동일 설치P2 공식 여정 → 고정P3/RC·최종 안정 소스 전수로 종료한다.9개 source/queue/firmware/params/linearization/generation/전체GPU/physical/정산 권위는 false·첫 배포판 미완료다. 같은 승인/완료OS/ALL3 반복·partial fallback/진단 승격·Unknown/oldGap 소급·새source 우회·선택 기능0이다.

## v0.765 이력 — 기대 응답 인식의 실제 결속·관련335통과

[구현·검증·다음](../../design/gsp-expected-response-recognition.md)·[봉인 근거](../../evidence/gsp-expected-response-recognition-2026-10-19.json). 같은 승인 Spark의 적격 `os_get_system_time`에 고정 witness1개를 더해 RX copy 뒤 드라이버의 현재 기대 function/sequence 인식을 원래 active native invocation에 결속했다. 내부 notrace 함수 attach/보호 우회·private queue/history struct·가변 params/user memory 읽기는 없다. 원래 clock/3frame은 보존하고 recognition frame만 추가한다. 앞선 history/async 완료나 semantic RPC success를 추정하지 않는다.

실제 단일 native15/copy36의 **응답 인식18/18**, 두 worker native8/copy24의 **12/12·실제 overlap5쌍**, 미해결/정리 오류0·FD복원·자기Root3/2단회Free·관측FD24/native3/4다. preflight/적격확인66+actual22+22명령exit0이며 두 worker는 **한 노드의 두 thread, 다중노드 아님**이다. 기존4→5hook/7map/value94568byte·raw78096byte의 같은 승인 독립 메모리 실행이다. 새 host권한/RBAC/OS/driver/whole설치/제품DB/DB35/Unknown/Credit/slot 변경0·새 source/key/journal/table/회계기0·기존1783/SQL001..062/uv.lock/동결45/원본11/옛 서명 보존이다.

고정 source1790의 **관련10파일335수집/실행/통과·새사례50 포함·실패/오류/skip0·warning2**, **전체727파일23159수집만·최신 전수 실행0**이다. 실제 terminal/JUnit/nodeid/전후SHA·정적8/관련2명령exit0·auditf27deb/result eae065/raw192·offline agent305source byte/import2exit0·fresh interpreter2회 동일 로컬 재해석을 대조했다. 초기 TEST byte-substring 우연 충돌1실패/중간50통과는 보존·최종 가산0·생산 보호 완화0이다.

다음 **P1-O3/R2**: 이 fixed mode를 prospective 원래 actor/source/S1/current·Raw-before-decode·기존 chunk/outbox/API/archive/headACK·owner loss/유실/철회/서명자 없는 재시작에 연결한다. 새 mode의 **원래 S1 연결은 아직 잔여이고 기존 S1 unknown-mode 거절을 유지**한다. exact580 명시적 완전 지원·queue/비동기/공유/위임/지연·독립 allocation/end/fence/FD-VMA를 닫은 뒤 같은 사용자GPU/LWS·기존 중앙 **비영** 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 소스 전수다.9개 source/queue/firmware/params/linearization/generation/전체GPU/physical/정산 권위는 false·첫 배포판 미완료다. 같은 승인/완료OS/ALL3 반복·진단 승격/partial fallback·Unknown/oldGap 소급·새source 우회·선택기능0이다.

## v0.764 이력 — native/remote의 다른 수명·lazy 재생성 분리·관련279통과

[계약·구현·다음](../../design/gsp-native-remote-lifetimes.md)·[봉인 기록](../../evidence/gsp-native-remote-lifetimes-2026-10-19.json). 같은 원래 S1의 Raw COMMIT/현재성 뒤 기존 native lineage로 GSP remote client/object의 별도 token 도메인·lazy 생성/Free/재생성을 해석한다. 누락·부분·status·공유 client overlap·queue/RPC 재사용·wrap은 미해결이며 native parent-Free0·숫자만으로 remote 수명을 추정하지 않는다. 기존 wire/서명/한도·outbox/API/archive/headACK·중앙 회계는 유지한다.

최종 source1784의 **관련7파일279수집/실행/통과·새사례49 포함·실패/오류/skip0·warning5**, **전체724파일23109수집만·최신 전수0**이다. 실제140/139 terminal/JUnit/nodeid/전후SHA·raw164/audit19db31/resultc95fc9·agent wheel303source byte/import를 대조했다. 초기 TEST 기대2실패·명시 중단·기존 repr 주소 우연성1실패와 중간 통과는 보존/가산0·생산 보호 완화0이다. 기존1779/SQL001..062/uv.lock/동결45/원본11/옛 서명 유지다.

actual15native/36copy의 로컬 재해석에서 native client3와 remote client3(연결 native2)/object6을 구분했고 fresh interpreter2회가 같다. 새 실제 source/S1·queue/firmware 소비/전체params/GPU/physical·정산 수용은 아니다. 이번 cluster/host/권한/OS/driver/설치/DB35/Unknown/Credit/slot 변경0·새 source/key/journal/table/회계기0이다.

다음 **P1-O3/R2**는 같은 승인 pilot의 prospective 원래 source/S1 실제 수용·exact580 명시적 완전 지원·queue 수명/비동기/공유/위임/지연·독립 allocation/end/fence/FD-VMA다. 이후 같은 사용자GPU/LWS·기존 중앙 **비영** 정산/지원 다중노드 → 동일 설치P2 공식 여정 → 고정P3/RC·최종 안정 소스 전수다. 같은 승인/완료 OS/ALL3 반복·진단 승격/부분 fallback·Unknown/oldGap 소급·새source 우회·선택 기능0·첫 배포판 미완료다.

## v0.763 이력 — 원래 S1 joint mode와 기존 내구 전달/복구 연결·관련802통과

[계약·구현·검증·다음](../../design/original-gsp-joint-s1.md)·[봉인 기록](../../evidence/original-gsp-joint-s1-2026-10-19.json). 명시 profile `runtime-original-rm-gsp-call-copies/v1`만 같은 원래 actor/history 포트/S1에 설치한다. 같은 Begin/source/attempt/cgroup·현재 권한/CAS·Ready 후 단회arm/Read 후 단회seal/sample·Raw commit 후 decode·원래 FD 정리와 기존 chunk/outbox/API/archive/headACK/복구를 재사용한다. 새 source/key/thread/table/journal/회계기0·기본 새 hook0·old mode/ALL gate/한도 불변이다.

관련 **26파일802수집/실행/통과·신규85 포함·실패/오류/skip0·warning8**, 같은 소스의 겹치지 않는85/717 실제 terminal/JUnit/nodeid/hash를 대조했다. 정적7+관련4명령exit0·source1781·audit3f611e/resulta0b076/raw81·offline agent302/evidence75source byte/import3exit0다. 최신 전체 **722파일23060수집만·전수 실행0**·초기 type/PG sandbox fixture54오류·중간20/31/이전 소스 가산0·기존1768/SQL001..062/uv.lock/동결45/원본11/옛 서명 보존이다.

실제 로컬 S1/SQLite/API/새 `/tmp` PostgreSQL/archive·유실/철회/원래 key 없는 재복구·비영 hold 불변과 TEST kernel/권한을 구분한다. 직전 actual69840byte의 로컬 재생18조각/23batch를 새 source/S1로 재명명하지 않는다. native client가 살아 있는 사이 remote class0 생성/Free/재생성 RPC가 관측됐으므로 다음 모델은 두 세대를 분리해야 한다. 이 증분의 새 cluster/host/권한/OS/driver/제품/DB35/Unknown/Credit/slot 변경0이다.

다음 **P1-O3/R2**: native/remote client 독립 세대·lazy 재생성·object/queue·비동기/공유/위임/지연과 새 mode의 실제 원래 source/S1·명시적580 완전 지원 범위/독립 allocation/end/fence/FD-VMA다. 같은 사용자GPU/LWS·기존 중앙 **비영** 정산/다중노드 → 같은 설치P2 → 고정P3/RC·최종 전수로 닫는다. 같은 승인/완료 OS/ALL3 반복·partial fallback·Unknown/oldGap 소급/새source 우회·선택기능0·첫 배포판 미완료다.

## v0.762 이력 — GSP 원래 호출 결속 실제 수용·원래 S1 새 mode가 다음

[계약·구현·실제·잔여](../../design/gsp-native-call-binding.md)·[봉인 기록](../../evidence/gsp-native-call-binding-2026-10-19.json). 같은 active native HASH에서 GSP copy 시점의 원래 slot/worker/phase를 읽고 반환/전체 clock을 대조한다. 사후 handle/TID/time-only join·새source/journal/회계기0이며 미결속/opaque/미지원과 누락/재진입/상한/현재성 실패를 숨기지 않는다.

같은 승인 Spark에서 **native15·GSP36(TX18/RX18, Free18/Allocation18)·102경계**, unmatched/opaque/unsupported0·자기 Root3단회Free/FD복원·관측FD19/nativeFD3·arm1/seal1/sample1/current56·link/miss0·actual exit0다. preflight18+actual22명령exit0·host/권한/OS/driver/제품/DB35/Unknown/Credit/slot 변경0이다. source9component 메모리 실행이지 whole 새 설치·원래 S1·전체GPU/queue/physical/정산 수용은 아니다.

관련 **11파일700수집/실행/통과·신규111·실패/오류/skip0**, 최신 전체 **717파일22975수집만·최신 전수 실행0**다. 정적7+관련2exit0·source1776·auditfd23ff/resulta93e5a/raw135·offline agent wheel302source byte/import2exit0·기존1770/SQL001..062/uv.lock/동결45/원본11 보존이다. 초기 CPU slot/scratch 충돌은 실제 시험 전 보정·TEST/style/도구 진단과 중간 통과 가산0이다.

다음 **P1-O3/R2**는 새 명시 mode를 원래 actor/source/S1의 prospective 수명·Raw-before-decode·기존 chunk/outbox/API/archive/headACK·유실/철회/재시작에 연결하고 queue/client/object 수명·비동기/공유/위임/지연·exact580완전범위/독립 allocation/end/fence/FD-VMA를 검증하는 것이다. 이어 같은 사용자GPU/LWS·기존 중앙 **비영** 정산/다중노드 → 같은 설치P2 → 고정P3/RC·최종 전수로 닫는다. 같은 승인/완료 OS/ALL3 반복·partial fallback·Unknown/oldGap 소급/새source 우회·선택기능0·첫 배포판 미완료다.

## v0.761 이력 — 실제 커널 호출 전후 구간·서로 겹친 두 worker 수용·GSP/S1 잔여

[계약/실제/다음](../../design/rm-kernel-call-windows.md)·[봉인 기록](../../evidence/rm-kernel-call-windows-2026-10-19.json). 공개 wrapper1488/1492에서 full pid_tgid·같은 kernel arg_copy/command/size로 입력과 출력을 묶었다. 새 bounded map/단회 발행·arm/seal/read·source loss/재진입/미완성/누락/마지막 slot/원래 FD 정리를 검증했고, 완료 순번이나 reused handle을 RM/GSP 인과관계로 바꾸지 않는다. 기존 source/key/table/journal/회계기·옛 S1/wire/ALL gate 변경0이다.

같은 승인 Spark의 단일 worker **15개 actual native 입력/출력 쌍/30경계/Root3**, 별도 두 worker **4쌍/8경계/actual cross-worker overlapping2쌍/Root2**다. observingFD11/nativeFD3 또는2·status0·arm/seal/sample각1·link/miss0·자기 단회Free/FD집합 복원·actual exit0·preflight18+actual22각2=62명령exit0이다. whole설치/host/권한/OS/driver/DB35/Unknown/중앙 정산 변경0이며 metadata 결과·seal은 GPU 반환/fence가 아니다. 관련9파일 **589수집/실행/통과·신규63·실패/오류/skip0·warning2**, 최신1771의 **715파일22864수집만·최신 전수 실행0**이다. 정적7+관련2/오프라인 agent wheel299source byte/import2명령exit0·audit955ead/resultb12d7f/raw139·기존1767/SQL001..062/lock/동결45/원본11 유지·중간 통과 가산0이다.

다음 **P1-O3/R2**: 같은 활성 kernel call에서 실제 GSP copy의 invocation ID를 남기고 client/object·queue 수명·비동기/unmatched 응답·유실/위임/지연을 구분한다. 이 새 mode를 원래 actor/source/S1 및 기존 raw-before-decode/chunk/outbox/API/archive/headACK·철회/재시작에 결속해야 한다. 옛 actual 원문을 새 source/S1 수용으로 재명명하지 않는다. 이어 exact580 명시적 완전 지원 범위·독립 allocation/end/fence/FD-VMA→같은 사용자GPU/LWS·중앙 **비영** 정산/지원 다중노드→동일 설치P2→고정P3/RC·최종 안정 소스 전수다. 동일 승인/완료 OS/ALL3 반복·partial fallback/ALL삭제·Unknown/oldGap 소급/새source 우회·선택기능0·첫 배포판 미완료다.

## v0.760 이력 — 같은 original actor/S1 연결 구현·관련507통과·actual 결속 잔여

[계약/구현/다음](../../design/original-rm-history-actor.md)·[봉인 증거](../../evidence/original-rm-history-actor-2026-10-19.json). 기존 actor의 고정 history port와 원래 호출자 권한 rendezvous를 재사용해 Begin/Ready→단회 arm→Read intent→단회 seal/sample→Raw commit 후 decode를 연결했다. 공식 선언의 명시적 opt-in만 Create 전에 설치하고 기존 relay/outbox/API/archive/headACK를 사용한다. 원래 actor가 종료되면 같은 스레드 terminal을 join하고 final links/close metadata만 인계한다. 새 source/key/thread/table/journal/회계기는 없다.

Ready 미commit의 link identity 때문에 정리 기록이 거절되던 공통 결함을 수정했다. 자체 FD는 먼저 닫고 미저장 Ready를 만들지 않고 Gap/빈 links만 기록한다. 권한 상실 때 서명 receipt 권한을 면제하지 않는다. 관련16파일 **507수집/실행/통과·신규67·실패/오류/skip0·warning5**, 최신1767의 **713파일22801수집만·최신 전수 실행0**이다. 실제 local S1/SQLite/서명/스레드/outbox와 TEST kernel/권한을 구분한다. 정적7+관련2exit0·terminal/수집/JUnit/해시 대조·audit556282/resulta281e0/raw81·기존1756/SQL001..062/uv.lock/동결45/원본11 유지다. offline agent wheel297source byte 일치/새 모듈 wheel import2명령exit0이며 전체 설치/GPU 수용이 아니다. 초기 실패/중간통과/의도 중단47/감사기 행 가정 보정은 보존·최종 가산0이다.

다음 **P1-O3/R2**: 같은 승인 pilot의 prospective original actor/source/S1 live 수용·GSP allocation/Free/queue의 causal 결속·exact580 명시적 전체 범위(DUP/SHARE/legacy/XFER/위임/지연·실패/상한)·독립 allocation/end/fence/FD-VMA다. 완료 순서를 RM linearization으로 가정하지 않는다. 이어 같은 실제 사용자GPU/LWS·기존 중앙 **비영** 정산/지원 다중노드→동일 설치P2→고정P3/RC·최종 안정 소스 전수로 닫는다. SQL001..062/uv.lock/보존45/원본11/DB35/Unknown/oldGap·ALL gate는 유지하며 같은 승인/완료 OS 반복·새 source 우회·선택기능0·첫 배포판 미완료다.

## v0.759 이력 — S1 원문/제한 chunk·로컬 중앙 연결/복구 완료·actual actor 잔여

[구현/계약/다음](../../design/rm-history-s1-chunks.md)·[봉인 기록](../../evidence/rm-history-s1-chunks-2026-10-19.json). 기존 원래 S1의 source/attempt/cgroup 유도·Read intent/Raw 선 commit과 같은 outbox/API/archive/headACK로 큰 native 이력을 전달한다. 기존32768byte 한도·원래 native 서명/bytes를 유지하는8KiB분할·재조립 뒤만 Raw/FSM 검증·부분 ACK false 권위다. 새 source/key/table/journal/회계기를 만들거나 Unknown/oldGap을 해제하지 않는다.

관련17파일 **531수집/실행/통과·신규37·실패/오류/skip0**, 최신1762의 **710파일22734수집만**이다. 같은 S1→실제 로컬API·새 `/tmp` DB/SQLite/서명/원래 key 없는 복구·조각/HTTP 응답 유실·순서/중복/철회/archive·기존 비영 hold/원장 불변을 검증했다. kernel/권한은 TEST다. 과거 실제65616byte의 로컬17조각/22batch 재생은 새 actual source/S1가 아니다. SQL001..062/uv.lock/동결45/원본11/기존1752 유지·정적7+관련2exit0·초기 오류/중간 통과 가산0이다. 기존1751/22448전수는8구간 actual terminal·전부통과/감사95547b 뒤 v758까지 main 통합했으며 최신1762 전수로 가산0이다.

다음 **P1-O3/R2**: 같은 original actor의 고정 history port·단회 arm/seal/raw-before-decode·정리 인계와 prospective S1의 실제 결속, GSP allocation/Free/queue의 causal 세대·명시적580 전체 범위/DUP/SHARE/legacy/XFER/위임/지연·독립 allocation/end/fence/FD-VMA다. 새 live mode/전체 inventory/physical/사용자LWS·정산은 아직 미수용이다. 같은 사용자GPU/LWS·중앙 **비영** 정산/다중노드→같은 설치P2→고정P3/RC·최종 안정소스 전수로 종료한다. 기존 ALL gate/Unknown/DB35/현재 권한/CAS 경계 유지·동일 승인/OS/설치 재시험·선택기능0·첫 배포판 미완료다.

## v0.758 이력 — bounded native 이력 실제 수용·원래 S1/chunk 연결 잔여

[구현/실제/다음 계약](../../design/rm-native-dispatch-history.md)·[봉인 기록](../../evidence/rm-native-dispatch-history-2026-10-19.json). 덮어쓰기 없는1024×64byte·명령/ABI opaque 보존·CAS publication/단방향 seal·inflight/순서/포화/유실·로컬 epoch+sequence 세대를 구현했다. 기존source1755 불변/현재1758·새 source/key/회계기0이며 원래 source/S1·전체 GPU·physical·정산 권위는 없다.

같은 승인 Spark의1hook·state328+event64KiB·관측FD7/nativeFD3·arm1/seal1/batch1에서 **15개 kernel dispatch/root3·객체6세대/객체 숫자 재사용 구분/parameter·native0/current46/miss0/자기 root3단회Free/FD복원/exit0·22명령exit0**다. GPU application/host/권한/OS/driver/whole설치/DB35/Unknown/중앙정산 변경0이다. 관련13파일 **904수집/실행/통과·신규59·실패/오류/skip0**, 최신 전체 **707파일22697수집만**이다. 초기 오류/중간·이전 통과 가산0·보존45/원본11/SQL001..062/uv.lock 유지다. 기준1751/22448 원래전수는 같은46489·04:05:29UTC20993 닫힌통과/실패·skip0/7terminal·1live이며 실제 terminal/감사 전 main 통합0이다.

다음 **P1-O3/R2**: 원래 actor/source/S1·GSP allocation/Free/queue의 causal 결속, 기존32768byte envelope에 대한 원문/원래 서명·순서 보존 chunk를 기존 journal/outbox/raw/archive/headACK에 연결·부분/중복/순서 역전/응답 유실/철회/재시작·상한 거절을 검증한다. 고정 raw65616byte를 그대로 넣거나 한도를 높여 우회하지 않는다. 실제 DUP/SHARE/legacy/XFER/지연·전체 범위 적격성/독립 allocation/end/fence/FD-VMA는 잔여다. 이어 같은 사용자GPU/LWS·중앙 **비영** 정산/다중노드→같은 설치P2→고정P3/RC·최종 안정소스 전수로 종료한다. 과거 Gap/Unknown 소급·새 source 우회·같은 ALL3/OS/재승인/선택기능0·첫 배포판 미완료다.

## v0.757 이력 — 커널 완료 출처 실제 수용·완전 native 이력/S1 연결 잔여

[구현/실제/다음 계약](../../design/rm-kernel-dispatch-witness.md)·[봉인 검증](../../evidence/rm-kernel-dispatch-witness-2026-10-19.json). 사용자 버퍼 반환 재독이 아니라 공개 trace 가능한 OS wrapper의 RM CALL 직후+1492에서 실제 kernel `arg_copy`의 scalar24byte만 읽었다. 자기 native root와 kernel dispatch/parameter0·반환 handle/worker 일치·1hook/map328/관측FD5/nativeFD1/단회 arm/read·current23·link/miss0·profiler/FD복원·Free0/exit0·22명령exit0이다. root 한 건의 성공 출처이며 원래 source/S1/세대/연속 inventory/physical/LWS/정산 수용은 아니다.

**관련12파일845수집/실행/통과·신규101·실패/오류/skip0**, 전체 **706파일22638수집만·새전수 실행0**이다. 원문 C assertion15/합성3·정적7+관련2명령exit0·raw96감사·초기 오류/중간81 보존·이전692 가산0이다. source1755/나머지1750·보존45/원본11/SQL001..062/uv.lock 유지·DB35/Unknown/oldGap/기존 중앙 회계 변경0·같은 설치물은 보존/whole최신화0이다. 원래1751/22448전수는 같은46489 유지·03:41:16UTC19536 닫힌통과/관측실패·skip0/2live·6terminal이며 reader 종료/감사 전 main 통합0이다.

다음 **P1-O3/R2**: 여러 root/client/object의 완전 bounded native 이력/재사용 세대·다른 alloc/XFER/legacy/오류/경쟁/공유/위임/지연·유실/상한/재시작을 구현·시험하고 원래 source/S1/current·GSP allocation/Free/queue custody→기존 내구 raw/headACK/archive·철회/응답유실에 연결한다. 단일 동결 witness를 완전 inventory로 바꾸거나 mutable user readback·notrace core hook을 되살리지 않는다. 명시적580 전체관측/독립 allocation/end/fence/FD-VMA→같은 사용자GPU/LWS/중앙 **비영** 정산/다중노드→동일 설치P2→고정P3/RC·최종 안정소스 전수로 종료한다. 같은580 ALL3/OS/단일 root 반복·새 config 질문·선택 기능0·첫 배포판 미완료다.

## v0.756 이력 — 실제 자기 Free쌍 완료·원래 성공 generation 연결 잔여

[실제 결과/계약/다음](../../design/gsp-free-actual-capture.md)·[봉인 기록](../../evidence/gsp-free-actual-capture-2026-10-19.json). 기존 loader로 같은 승인 Spark/helper의 자기 정상 root/Device/Subdevice→Free를 실제 실행했다. TX/RX96+96byte의 checksum/sequence/native 대상 일치·RX status3개0·native 호출/exit0·2hook/400byte/관측FD8/nativeFD2/arm1/read1/current40·link/miss0·profiler/FD집합 복원을 확인했다. capture22명령exit0·생산/TEST 변경0이며 원래 source/S1·완전 generation/queue·physical/end/fence/사용자LWS/정산 권위는 아니다.

다음 **P1-O3/R2**: exact580 공개 ioctl과 실제 읽기 전용 eligible 목록에서 확인한 `nvidia_unlocked_ioctl [nvidia]`를 바탕으로, 원래 실행 생성 전 entry/return·parameter status·성공 root/client/object generation·XFER/legacy/실패/경쟁/공유/위임/지연·전체 coverage를 구현/시험한다. 읽기 전용 추가22명령exit0·새 hook/RUN/GPU ioctl0이며 이 확인만으로 source 권위를 만들지 않는다. 기존 actor/S1/current→내구 raw/headACK/archive·철회/응답유실/재시작 및 명시적580 완전 관측/독립 allocation/end/fence/FD-VMA를 잇는다.

같은 구현의 이전 관련692통과/22537전체수집은 이번 새통과가 아니다. 기준1751의22448 전수는 같은 원래8partition/session46489 유지·03:25:48UTC13831 닫힌통과/관측실패·skip0/7live·1terminal 뒤 두 번째 partition exit0을 확인했다. 실제 terminal/감사 전 main 고정 경계를 유지해 별도 branch 검토/커밋·통합 대기한다. 같은 사용자GPU/LWS·중앙 **비영** 정산/다중노드→동일 설치P2→고정P3/RC·최종 고정소스 전수로 종료한다. SQL/uv.lock/동결45/원본11·DB35/Unknown/oldGap/기존 중앙 회계 유지·같은 승인 재질문/ALL3·OS 반복/선택 기능0·첫 배포판 미완료다.

## v0.755 이력 — Free owned-loader·정리 receipt 소유권·관련692통과

[구현/실제 verifier/잔여](../../design/gsp-free-owned-loader.md)·[봉인 근거](../../evidence/gsp-free-owned-loader-2026-10-19.json). 기존 Free emitter/parser/raw projection을 같은 FD/link/current/atomic-arm/정리 경로와 연결했다. 새 source/key/epoch/table/회계기·원래 실행/physical 권위0이다. 타 thread/fork의 close 거절이 원래 cleanup receipt를 바꾸는 결함은 red로 재현하고 결과 변경 앞의 원래 PID/TID 검사로 보정했다. 기존328byte emitted arm은32입력에서 같다.

**관련14파일692수집/실행/통과·신규89·실패/오류/skip0·warning4**, 새 source1753의 전체 **705파일22537수집만·전수 실행0**이다. 초기8실패/close red1/fixture77오류·중간/이전/smoke162는 보존/가산0이다. 실제 같은 Spark/helper에서 새400byte private map/216명령 arm을 load만 수용·자기FD최대2/복원/current8·22/22명령exit0이며 hook/RUN/GPU·host 파일/권한·source/S1/정산 수용은 아니다. 새 whole payload 배포0·DB35/Unknown/oldGap·중앙 회계 변경0이다.

기준cd649fd/1751의 원래22448 전수는 동일 session46489/8partition live다. 03:05:11UTC5141 닫힌통과/관측실패·skip0/8live·0terminal이며 **새1753 소스의 전수 통과가 아니다.** main 고정HEAD/clean/source/frozen45를 유지하려고 별도 구현 branch에서 검토/커밋·실제 terminal 뒤만 통합한다.

다음 **P1-O3/R2**: 원래 성공 allocation/client/object 세대·queue custody→이 Free binding의 실제 TX/RX, 원래 source/S1/current→기존 내구 raw/headACK/archive·철회/응답유실/재시작, exact580 명시적 완전 범위·독립 allocation/end/fence/FD-VMA를 검증한다. 같은580 ALL3 반복·부분mode합집합/기존diagnostic 승격·Unknown 우회는 없다. 같은 사용자GPU/LWS·기존 중앙 **비영** 정산/지원 다중노드→동일 설치P2→고정P3/RC·최종 안정소스 전수로 닫는다. 선택 기능0·첫 배포판 미완료다.

## v0.754 이력 — 최신 whole ARM payload·ALL 입력 거절 원인·전수 진행

[설치/버전 원인/다음 구현](../../design/current-arm-r580-mode-diagnosis.md)·[봉인 증거](../../evidence/current-arm-r580-mode-diagnosis-2026-10-19.json). sourcecd649fd/1751의 actor/root decoder를 포함한770payload를 같은 승인 envelope의 새 불변 ARM prefix에 실제 설치·정리 뒤 해시 재검증했다. 기존22prefix·원문 보존·임시 Pod/정책 원래UID 정리·208/208명령exit0이다. 공식 GSP/V6 readonly→ALL2 거절/current36·부모FD 복원·actor생성0이며 API/worker rollout·source/S1·GPU/정산 수용은 아니다.

exact580의 실제 NVML SHA와 같은 Ubuntu 서명 공개 ELF를 DATA로 분석해 mode>2의 status2 거절이 GPU별 dispatch보다 앞선 입력 검사임을 확인했다. 공식header ABI와28정적 assertion을 대조·통과했다. **같은580 ALL3·권한 추가·OS/hook 반복은 다음 작업에서 제외한다.** partial mode 합집합·기존 RM diagnostic 승격이나 ALL삭제/자동fallback은 하지 않는다.

Go 일반/race 각각 **고유664통과·실패/skip0**·계약검사4exit0다. Python **704파일22448수집 뒤 동일8partition 실제 실행 중**, 02:41:33UTC1587 닫힌 통과/실패·skip0·8live/0terminal snapshot이며 최종전수 아니다. reader의 main exactHEAD/clean/source1751/frozen45를 유지하기 위해 문서 전용 작업트리에서 검토·커밋하고 실제 terminal 전 main 통합0이다. 이전21492/21544/관련565가산0·관측timeout 재시작0이다.

다음 **P1-O3/R2**: exact580 CLASS/Subdevice의 새 명시적 적격 계약·context-less/공유/위임/지연/GSP·포화/MIG/개별오류/PID경쟁·독립 allocation/end/fence/FD-VMA를 함께 검증한다. 원래 source/S1/current custody→실제capture→기존 내구 raw/headACK/archive·철회/응답유실/재시작을 잇는다. 그 뒤 동일 사용자GPU/LWS·기존 중앙 **비영** 정산/지원 다중노드→동일 설치P2→고정P3/RC 및 현재전수 terminal감사다. Unknown/DB35/중앙 회계·권한/CAS 경계 유지·첫 배포판 미완료다.

## v0.753 이력 — 추가 수집 승인 해소·실제 root 요청 포착·다음은 원래 source 결속

[실제 검증/보정](../../design/gsp-root-request-actual-capture.md)·[봉인 기록](../../evidence/gsp-root-request-actual-capture-2026-10-19.json). 승인된 같은 Spark/helper의2hook/328byte/최대8FD/arm RUN1/선택224byte를 실제 실행했다. root class0의 기존 decoder 거절을 공개580 원문과 대조해 한정 보정하고 실제 재시험에서 byte 일치/오류·miss0/FD복원·자기CUDA16KiB/API15회0·Free/context/exit0을 확인했다. 첫 실패도 보존했다. 추가 수집 승인 대기는 해소됐으며 같은 범위를 다시 질문하지 않는다.

생산1/TEST1·신규10 포함 **관련11파일565수집/실행/통과·실패/오류/skip0**, 전체 **704파일22448수집만·전수 실행0**이다. 현재 decoder만 독립 메모리 namespace에서 시험했고 기존 설치물은 바꾸지 않았다. 원래 source/S1·whole 최신 payload·GPU object/성공 generation·전체 반환/fence/정산 수용은 아니다. 실제 시험과 합성·로컬 시험을 구분하고 DB35/Unknown/Credit/slot·현재 권한/CAS·기존 중앙 회계를 유지한다.

다음 **P1-O3/R2**: 고정 새 payload의 원래 source/S1/module custody→실제 수집→기존 내구 raw/headACK/archive·철회/응답 유실/재시작; exact580 적격 전체 inventory·독립 allocation/end/fence/FD-VMA와 ALL status2 해소 조건. 이후 같은 사용자GPU/LWS·중앙 **비영** 정산/지원 다중노드→동일 설치P2→고정P3/RC·최종 전수/같은 설치 수용이다. root 요청/SDK Free0·miss0을 authority로 승격하지 않고 ALL 삭제/fallback·Unknown 소급·완료 OS 반복·선택 기능0·첫 배포판 미완료다.

## v0.752 이력 — 실제 opt-in preflight 수용·당시 source capture 승인 대기

[실제 순서/범위](../../design/gsp-v6-readonly-actual-preflight.md), [봉인 기록](../../evidence/gsp-v6-readonly-actual-preflight-2026-10-19.json). 같은 Spark/helper/boot/module의 공식 opt-in에서 GSP/V6 readonly 호환을 통과하고 그 뒤 기존 ALL status2 거절을 확인했다. v749 driver-only 검증과 다르며, capture Ready/원래 source/S1·전체 반환/fence·사용자LWS/정산 수용은 아니다. 모듈8은 current SHA가 같고 actor1파일은 이전 설치 bytes로 생성0/whole 배포0임을 명시했다. current36/parent FD/profiler 복원·Kubernetes11성공·생산/TEST 수정0·새pytest/수집/전수0·이전274/22438가산0이다.

**승인 대기인 다음 실제 P1-O3/R2:** 같은 Spark/helper의 os_mem_copy2global hook·private328byte map·최대8FD·단회 arm RUN·선택 prefix112byte 진입/반환(최대224byte). params[]/다른 사용자 원문·Unknown/예약/Credit/호출 slot 변경0, 새 보호 우회/권한/driver 변경0이다. v750/v751/v752 세 작업에서 같은 범위를 대조했고 독립 로컬 구현/실제 IPC/readonly는 완료했다. 별도 답변 없이 기존 V64hook 승인으로 진행하지 않는다. 필요한 것은 추가 관측 영향 범위 확인이지 새 admin config/OS 작업이 아니다.

그 뒤 원래 source/S1/module 실제capture·현재성/CPU/worker/link/miss/철회·raw/headACK/archive와 exact580 적격 전체 inventory/독립 allocation/end/fence/FD-VMA·같은 사용자GPU/LWS·기존 중앙 **비영** 정산/다중노드→동일 설치P2→고정P3/RC·안정 source 전수/달라진 payload/같은 설치 수용이다. schema062/SQL001..062/uv.lock/보존45/원본11·DB35/제품 source/Unknown/oldGap·현재 권한/CAS·중앙 회계 경계를 유지하며 선택 기능·완료 V6/OS 반복·ALL 삭제/fallback0·첫 배포판 미완료다.

## v0.751 이력 — 원래 actor/S1 terminal 인계 보정·실제 P1 잔여

[재현/실패/보정](../../design/actor-terminal-cleanup-handoff.md), [봉인 기록](../../evidence/actor-terminal-cleanup-handoff-2026-10-19.json). mutex 전 종료와 finally 진행 중의 같은 actor 경쟁을 실제 로컬 thread로 재현했다. 같은 원래 thread를 join해 terminal을 확인한 뒤 기존 links/close만 인계하며 새 mailbox·스레드·FD 재시도0·불확실 정리 false/재설치·재arm·재독 거절을 유지한다. S1의 불필요한 Planned→Gap/cleanup false를 고쳤지만 기존 Gap/Unknown 이력을 소급 변경하거나 물리 권위를 만들지 않았다.

다음 **P1-O3/R2**는 원래 source/S1/module의 실제 제한capture·기존 raw/headACK/archive와 exact580의 적격 포괄 범위·위임/지연/GSP·독립 전체 allocation/end/fence/FD-VMA다. 생산 actor bytes가 바뀌었으므로 다음 실제 고정 payload를 예전 설치물로 재명명하지 않는다. 별도 OS-copy2hook 요청을 완료 V64hook 승인으로 바꾸지 않는다. 같은 사용자GPU/LWS·기존 중앙 **비영** 정산/다중노드→동일 설치P2→고정P3/RC·안정 source 전수/달라진 payload/같은 설치 수용이 남는다.

신규16 포함 **관련274통과·12파일·실패/오류/skip0**, 전체 **704파일22438수집만**이다. 초기6실패/teardown1·중간6통과·추가2실패/2통과는 보존/가산0·생산1/TEST2보정·source1751/보존45/원본11/SQL001..062/uv.lock 유지다. 이번 actual cluster/host/GPU/hook/DB35/제품 source/Unknown/정산 접근·변경0·선택 기능·완료 V6/OS 반복·ALL 삭제/fallback·회계 우회0·첫 배포판 미완료다.

## v0.750 이력 — 실제 IPC 공유 수용·원래 source/전체 end/fence 잔여

[실제 결과/남은 범위](../../design/rm-cuda-ipc-sharing.md), [봉인 기록](../../evidence/rm-cuda-ipc-sharing-2026-10-19.json). 같은 Spark GB10/고정 새 설치물의 자기2context/2MiB IPC·byte 일치·API26회 status0을 확인했다. importer memSharedDuped 증분과 ordered Close→exporter 데이터 유지→Free/context 종료, 자기 child2/parent FD/RM9session 정리를 대조했다. 실제 공유 한 양성이지 전체 권위·원래 source/S1·사용자LWS·비영 정산 수용은 아니다.

다음 **P1-O3/R2**는 원래 source/S1/module의 실제 제한capture·현재성/CPU/worker/link/miss/철회/FD·기존 raw/headACK/archive 및 exact580의 명시적 포괄 범위·위임/지연/GSP·독립 전체 allocation/end/fence/FD-VMA다. 별도 OS-copy2hook 요청을 완료 V64hook 승인으로 바꾸지 않는다. 이어 같은 사용자GPU/LWS·기존 중앙 **비영** 정산/지원 다중노드→동일 설치P2→고정P3/RC·안정 source 전수/같은 설치 수용으로 닫는다.

신규 합성8/관련210통과·전체704파일22422수집만·생산0/TEST1보강·source1751/보존45/원본11/SQL001..062/uv.lock 유지다. 초기 원격GPU 전 NameError·sandbox12setup오류·감사 lock가정 실패는 보존/보정했고 이전/중간 가산0이다. 새 hook/host설치/권한/driver/OS/DB35/제품 source/Unknown/정산 변경0·ALL 삭제/fallback/diagnostic 승격·완료 V6/OS/같은 설치 반복·선택 기능0·첫 배포판 미완료다.

## v0.749 이력 — 새 고정 ARM 설치/공식 entry 수용·실제 P1 잔여

[설치·실패·남은 조건](../../design/current-arm-offline-preflight-install.md), [봉인 원문](../../evidence/current-arm-offline-preflight-install-2026-10-19.json). sourcebf06c79/1751의 새770payload·wheel7/의존31/ARM native3 capsule을 새 불변 prefix에 실제 설치했다. CLI27/신규14모듈/정리 뒤 SHA를 확인했고 원래 metadata helper에서 공식 entry가 ALL까지 도달해 구형 GSP 모듈 부재를 해소했다. ALL status2는 미해소·부모FD 복원은 metadata일 뿐 사용자GPU/전체 end/fence/정산 수용이 아니다. installer 자체는 device open EPERM1/init999로 거절돼 권한을 추가하지 않았다.

다음 **P1-O3/R2**는 exact580 새 명시적 inventory 범위·포화/MIG/오류/PID churn·공유/위임/지연/GSP와 독립 전체 allocation/end/fence/FD-VMA, 원래 source/S1 제한capture·기존 raw/archive/headACK다. 별도 OS-copy2hook 요청을 V64hook 승인으로 바꾸지 않는다. 이어 같은 사용자GPU/LWS·기존 중앙 **비영** 정산/지원 다중노드→동일 설치P2→고정P3/RC·안정 source 전수/같은 설치 수용이다.

생산/TEST 수정·이번 pytest/재수집/전수0·이전252/22414가산0·source1751/보존45/원본11/SQL001..062/uv.lock 유지다. 임시 Pod/정책 원래UID 정리·새 prefix/빈 root staging/원문·기존21manifest/parent121메타데이터 보존·DB35/제품 source/Unknown/oldGap/정산 접근0이다. 완료한 같은 설치/V6/OS 반복·권위 승격/ALL 삭제/fallback·선택 기능0·첫 배포판 미완료다.

## v0.748 이력 — NVML metadata 수명 격리 구현·공식 설치/전체 증거 잔여

[계약/실패/다음 시험](../../design/nvml-preflight-process-lifetime.md), [봉인 기록](../../evidence/nvml-preflight-process-lifetime-2026-10-19.json). 원래 caller current를 부모에 남기고 mandatory ALL metadata만 fresh exec로 격리했다. 신규23 포함 관련252통과·전체22414수집만·low-level probe/오류 AST 동일·source1751/이전1746불변/보존45/원본11/SQL001..062/uv.lock 유지다. 긴 TEST socket의2실패/26setup오류는 같은 소스의 짧은 새 `/tmp`28통과로 대체했고 이전/중간 가산0이다.

실제 같은 Spark에서 직접 격리 port의 ALL status2 거절·부모 current14회/FD 복원은 확인했다. 공식 entry는 구형 설치의 GSP 모듈 부재로 실패했다. 전체 공식 기동·ALL 지원·사용자GPU/정산 수용으로 표시하지 않는다. 다음 **P1-O3/R2**는 새 고정 payload의 공식 preflight/원래 source/S1 실제capture·기존 raw/headACK/archive 및 exact580 새 명시적 범위·공유/위임/지연/GSP·독립 전체 allocation/end/fence/FD-VMA다. OS-copy2hook 요청을 V6 4hook 승인으로 바꾸지 않는다.

이어 같은 사용자GPU/LWS·기존 중앙 **비영** 정산/다중노드→동일 설치P2→고정P3/RC·안정 source 전수/같은 설치 수용이다. DB35/제품 source/Unknown/oldGap/정산 접근·새 hook/host설치/OS/driver/RBAC/applicationGPU 변경0·diagnostic 승격/ALL 삭제/fallback·선택 기능0·첫 배포판 미완료다.

## v0.747 이력 — 실제 CUDA memory 양성 완료·원래 사용자/전체 증거 잔여

[실제 결과·다음 수용](../../design/rm-cuda-memory-visibility.md), [봉인 기록](../../evidence/rm-cuda-memory-visibility-2026-10-19.json). 현재 Spark GB10의 자기 context1개/16KiB 왕복 복사·API15회 status0·두 child exit0/부모FD 복원을 실제 확인했다. Free0 뒤 context memory 비영과 context 종료 뒤 PID 생존 중6필드0을 구별했다. **사용자 LWS/원래 source/S1·독립 전체 end/fence·비영 중앙 정산은 아직 수용되지 않았다.** 신규 합성20/관련202통과·전체22391수집만이며 생산0/TEST1신규·이전1749불변/현재1750·보존45/원본11/SQL001..062/uv.lock 유지·DB35/Unknown/source/oldGap/정산 접근0이다.

다음 **P1-O3/R2**는 이 양성을 포함한 exact580 새 명시적 범위 계약 가능성·공유/위임/지연/GSP·포화/MIG/개별오류/PID churn·독립 전체 allocation/end/fence/host FD-VMA와 공식 preflight의 NVML metadata process/FD 수명이다. diagnostic 승격/ALL 삭제/자동 fallback은 없다. 원래 source/S1/module 제한capture·기존 raw/headACK/archive가 남으며 별도 OS-copy2hook 요청을 V6 추가4hook 승인으로 대체하지 않는다.

이어 같은 사용자GPU/LWS·기존 중앙 **비영** 정산/지원 다중노드→동일 설치P2→고정P3/RC·안정 source 전수/새 payload/같은 설치 수용이다. 승인 V6 새 설치/4hook·전체 owner-loss는 v724/v726 완료로 반복0·새 hook/OS/driver/권한 변경0·선택 기능0·첫 배포판 미완료다.

## v0.746 이력 — CLASS/Subdevice의 실제 양성·아직 full authority 아님

[실제 범위·실패·다음 구현](../../design/rm-contextless-client-visibility.md), [봉인 기록](../../evidence/rm-contextless-client-visibility-2026-10-19.json). 기존 승인 metadata helper와 설치된 exact580 RM 모듈로 같은 자기 PID/birth의 metadata 전/중/후를 대조했다. RM은 없음→있음→없음, 부분 NVML3mode는 모두status0이나 그 child가 없었다. CLASS/Subdevice의 context-less 양성은 확인됐지만 전체 반환/fence와 ALL 동등성은 미입증이다. 자기 root/FD·부모 FD집합과 두 child exit0을 확인했고 NVML shutdown0 뒤 FD6개는 임시 프로세스 격리로 다뤘다. initial414/부모FD실패를 보존·최종actual/audit8c4bcc exit0·Kubernetes13성공/2실패다.

다음 **P1-O3/R2**는 exact580의 새 명시적 적격 계약이 가능한지 원래 memory 양성/공유·위임·지연/GSP·포화/MIG/개별 오류/PID churn/실패·종료와 독립 allocation/end/fence/전체 FD-VMA로 심사한다. 기존 RM diagnostic을 승격하거나 ALL 삭제/자동 fallback·부분 mode합집합을 쓰지 않는다. 공식 preflight의 NVML metadata 프로세스/FD 수명도 검증한다. 추가 os_mem_copy2hook/328byte/최대8FD/112byte/control RUN 영향 답변은 가정하지 않으며 원래 source/S1/module 실제capture·기존 raw/headACK/archive가 남는다.

이번 source1749/SQL001..062/uv.lock·보존45/원본11 불변·새 pytest/전수/전체수집0·기존570/22371 가산0이다. 새 hook/GPU application/host 설치/권한/driver/DB35/Unknown/source/정산 변경0·자기 metadata 내부 관리는 있었고 물리 권위는 없다. 같은 사용자GPU/LWS·중앙 비영 정산/다중노드→동일 설치P2→고정P3/RC·안정 source/달라진 payload 수용·첫 배포판 미완료를 유지한다.

## v0.745 이력 — Free 세션의 실제 fork 재시작 결함 보정·실제P1 잔여

[재현/구현/시험](../../design/gsp-free-session-process-owner.md), [봉인 기록](../../evidence/gsp-free-session-process-owner-2026-10-19.json). 기존 offline Free-copy 세션은 PID 검사 없이 부모 TX/상태를 자식에 상속하거나 잠금에서 멈췄다. 실제 fork6red를 보존하고 잠금 전·callback 전후 소유권 검사·foreign 예외의 불변 상태로 보정했다. 신규8 포함 **관련9파일570통과·실패/오류/skip0·15명령/audit189e49 exit0·전체702파일22371수집만**이다. source1749/이전1747불변·1보정/1신규·보존45/원본11/SQL001..062/uv.lock·동일PID36조건/나머지 선언 AST·기존 ARM5template bytes를 대조했다.

다음 **P1-O3/R2**는 원래 source/S1/module의 실제 os_mem_copy 제한 capture·full pt_regs/x19/LR/CPU/worker/link/miss/철회/FD 정리·기존 raw/headACK/archive 및 지원 driver ALL/독립 완전 inventory·allocation/end/fence/host FD-VMA다. 추가2hook/328byte/최대8FD/112byte/control RUN 범위는 이전에 제시했고 새 답변을 가정하지 않는다. 이번 actual cluster/helper/host/GPU/DB35/제품 source/Unknown/정산 접근0·ARM 재로드0이며 local fork 수용을 실제 collector/physical 수용으로 쓰지 않는다.

같은 사용자GPU/LWS·기존 중앙 비영 usage/release/원장/Credit·지원 다중노드→동일 설치P2 공식 여정/복구→고정P3/RC·안정 source 전수/달라진 payload·같은 설치 수용이 남는다. 역사 Unknown/oldGap 보존·source/회계 우회/선택 기능/완료 V6·OS·과거 전수 반복0·첫 배포판 미완료다.

## v0.744 이력 — 실제 ARM load-only 수용·다음 실제capture/독립 전체 증거

[실제 실패·최소 보정·다음 시험](../../design/gsp-arm-load-verifier.md), [봉인 기록](../../evidence/gsp-arm-load-verifier-2026-10-19.json). 기존 Spark/helper/boot/module 대조 뒤 실제 unattached load5개 중 Free return만 unreachable182로 거절됐다. 같은 local CFG red를 추가하고 dead jump1개 제거·해당1개 ARM 재로드 수용/자기 FD 정리를 확인했다. **관련10파일530통과·신규7 포함·실패/오류/skip0·16명령/audit211b7f exit0·전체701파일22363수집만**이다. source1748/이전1746불변·1보정/1신규·보존45/원본11/SQL001..062/uv.lock을 유지했다.

다음 **P1-O3/R2**는 원래 source/S1/module 아래 실제 os_mem_copy entry/return2global hook·328byte map·최대8FD/control RUN·112byte 제한 capture와 full pt_regs/x19/LR·CPU/worker/link/miss/철회/FD 정리·기존 raw/headACK/archive다. 완료 V6의4hook과 다른 영향이므로 추가 범위를 제시했고 답변을 임의로 가정하지 않는다. 이번 실제 attach/RUN/pin/GPU/host 설치/권한/driver/DB35/정산 변경0이며 합성 scope의 실제 verifier 통과를 원래 source/allocation/end/fence로 승격하지 않는다.

현재 지원 driver ALL/독립 완전 inventory 조건은 남아 있고 이번 NVML matrix 재실행0이다. 부분 NVML/RM·copy/FD cleanup을 전체 반환으로 바꾸지 않는다. 같은 사용자GPU/LWS·독립 whole/end/fence/host FD-VMA·기존 중앙 비영 정산·지원 다중노드→동일 설치P2 공식 여정·복구→고정P3/RC·안정 source 전수/달라진 payload·같은 설치 수용을 진행한다. 제품718/Unknown180/source196/oldGap 본체 새 조회/해제0·선택 기능/완료 V6/OS/전수 반복0·첫 배포판 미완료다.

## v0.743 이력 — 공식 observer 연결 완료(로컬)·다음 실제ARM/ALL 적격화

[계약/구현/시험/잔여](../../design/gsp-official-observer-binding.md), [원문](../../evidence/gsp-official-observer-binding-2026-10-19.json). 같은 bootstrap/Open 뒤 원래 observer/source/epoch/outbox를 결속하고 같은 actor를 설치한다. Begin/Ready를 로컬 보존·재검사한 뒤 native Create로 진행하며 Raw/terminal prefix도 같은 outbox에 복사한다. worker 간 SQLite 연결을 넘기지 않고 명시적 network flush는 metadata lock 밖에서 기존 headACK/archive를 쓴다. **관련15파일429통과·신규23 포함·실패/오류/skip0·21명령 exit0**·전체700파일22356수집만이다. source1747/이전1738불변·7보정·신규2/보존45/원본11/SQL001..062/uv.lock·기본 native/close AST·descriptor79조건·raw81/JUnit 감사d189c2 exit0이다.

다음 **P1-O3/R2**는 고정 새 코드의 실제 ARM verifier/full pt_regs/x19/LR·CPU/worker/link/miss/FD·원래 source 전달 및 현재 driver ALL/독립 전체 inventory 적격화다. 실제 직전 helper/module/workload·capability/현재 권한과 OS-copy/cgroup/112byte/control RUN 추가 영향을 승인 범위에 대조한다. 현재 metadata/exec SSAR4명령은 기존 UID/boot/helper/restart2·exec yes만 확인한 것이며 실제 loaded module·ARM/GPU/물리 권위가 아니다.

같은 실제 사용자GPU/LWS·독립 whole allocation/end/fence/host FD-VMA·기존 중앙 **비영** usage/release/원장/Credit·지원 다중노드→동일 설치P2→고정P3/RC·안정 source 전수/새 payload/같은 설치 수용이 남는다. 새 exec/host/hook/GPU/DB35/제품 source/Unknown/정산 변경0·제품718/Unknown180/source196/oldGap 새 검증/해제0·첫 배포판 미완료다. 완료 V6/추가4hook·OS·과거 전수 반복·보호 우회·선택 기능0이다.

## v0.742 이력 — 미복사 원문 recovery 구현·다음 공식 observer 결속/실제ARM

[계약/구현/실패·경쟁·재시작](../../design/gsp-original-raw-recovery.md), [원문](../../evidence/gsp-original-raw-recovery-2026-10-19.json). 기존 S1에 원래 observer/source/epoch/outbox/목적지를 소비 전에 결속하고, owner 소실 뒤 기존 signed bootstrap/S1의 커밋 bytes만 읽기 전용으로 복구한다. 기존 head/receipt/ACK/archive·중앙 경로를 재사용하며 native key/센서·없는 Raw/End·새 source/회계기는 없다. **관련15파일491통과·신규83 포함·실패/오류/skip0·warning31·최종 선택21명령 exit0**·전체699파일22333수집만이다. source1745/이전1737불변·4보정·신규4/보존45/원본11/SQL001..062/uv.lock·106원문/JUnit/공통 reader AST·legacy34재생을 audit771dc9 exit0으로 대조했다. 초기 실패·중단/이전·중간 통과는 별도 보존·가산0이다.

다음 **P1-O3/R2**는 공식 원래 observer 설정/결속·새 고정 payload의 실제 ARM verifier/full pt_regs/x19/LR·CPU/worker/link/miss/FD·기존 source 전달 적격화다. binder/CLI의 로컬 수용을 실제 설치물의 observer 신원/현재성이나 사용자 GPU·물리/정산 수용으로 부르지 않는다. 실제 직전 현재 module/helper/boot/workload·권한과 OS-copy/cgroup/112byte/control RUN의 추가 영향을 승인 범위에 대조한다. 원래 파일이 소실된 새 inode 복원은 이 owner-loss 복구의 수용 범위가 아니다.

이어 같은 사용자GPU/LWS·독립 whole allocation/end/fence/host FD-VMA·기존 중앙 **비영** usage/release/원장/Credit·지원 다중노드→동일 설치P2→고정P3/RC·안정 source 전체 회귀/같은 설치 수용이 남는다. 이번 실제 cluster/host/hook/GPU/DB35/제품 source/Unknown/정산 접근0·제품718/Unknown180/source196/oldGap 새 검증/해제0·첫 배포판 미완료다. 완료 V6 전달/설치/추가4hook·OS·과거 전수 반복/보호 우회/선택 기능0이다.

## v0.741 이력 — 원래 actor/공식 설치 구현·다음 미복사 recovery와 실제ARM

[계약/구현/시험/잔여](../../design/gsp-original-actor-install.md), [원문](../../evidence/gsp-original-actor-install-2026-10-19.json). 고정 공식 선언·예약 전 읽기 전용 호환성·기존 필수 ALL·원래 Open 후/native Create 전 GSP 설치·동일 actor의 명시적 읽기·terminal 정리를 연결했다. S1/권한은 대기 호출자에 남기고 요청별 rendezvous를 사용한다. **관련20파일640통과·신규40 포함·실패/오류/skip0·26명령 exit0**·전체697파일22250수집만이다. source1741/이전1728불변·8보정·신규5/보존45/원본11/SQL001..062/uv.lock·raw114/기본 actor5조건·두 scope bytecode/map 동등성 감사31b412 exit0이다. 초기/중간 실패·통과는 별도 보존·가산0이다.

다음 **P1-O3/R2**는 owner-loss 전에 outbox로 복사하지 못한 기존 signed bootstrap/S1의 읽기 전용 recovery다. native key나 sensor를 재구성하지 않는다. 새 고정 코드의 실제 ARM verifier/full context/x19/LR·CPU/worker/link/miss/FD·기존 observer/source 전달은 현재 환경/권한/workload·OS-copy/cgroup/112byte/control RUN 영향과 승인 범위를 대조한 뒤 적격화한다. 메타데이터 조회4개 명령에서 같은 namespace/노드/Spark boot/helper·Ready3/exec SSAR yes를 확인했지만 loaded module·GPU/물리/정산 수용은 아니다.

같은 사용자GPU/LWS·독립 whole allocation/end/fence/host FD-VMA·기존 중앙 **비영** usage/release/원장/Credit·지원 다중노드→동일 설치P2→고정P3/RC·안정 source 전수/새 payload/같은 설치 수용이 남는다. 실제 host/hook/GPU/DB35/제품 정산/Unknown/source 변경0·제품718/Unknown180/source196/oldGap 본체 새 해제0다. source 진단 전송·복사/ACK/cleanup을 독립 native 키 인증·성공/generation/physical로 바꾸지 않는다. 첫 배포판 미완료·완료 V6/OS/전수 반복·선택 기능·보호 우회0이다.

## v0.740 이력 — 기존 relay의 로컬 구현 완료·다음 공식actor/실제 설치 적격화

[계약/구현/시험/잔여](../../design/gsp-observation-relay.md), [원문](../../evidence/gsp-observation-relay-2026-10-19.json). 기존 source/key/outbox/raw/receipt/archive/headACK를 재사용해 원래 signed S1 진단의 중앙 전달·응답 유실/정확 재전송·키 없는 outbox 재시작·archive 검증·혼용/순서 거절·회계 불변성을 구현/검증했다. **관련15파일504통과·신규96 포함·실패/오류/skip0·21명령 exit0**, 전체693파일22210은 수집만이다. source1736/이전1728불변·3보정·신규5/보존45/원본11/SQL001..062/uv.lock·native 재생60조건 동등성·raw88참조 감사0e4571 exit0다. 초기 실패/중간/이전 통과 가산0이다.

다음 **P1-O3/R2**는 원래 FD-only actor/공식 설치 연결과 owner-loss 전 미복사 원문의 읽기 전용 recovery다. actor에 authority lock/서명 callback을 옮기지 않는다. 실제 기존 observer/source 전달·ARM verifier/full context/x19/LR·worker/CPU/link/miss/closure/FD 정리는 환경/영향/권한·승인 범위를 대조한 뒤 적격화한다. 중앙에서 인증한 진단 송신자는 원래 native 키의 독립 인증이 아니며 `native_key_attested/native_history_complete/physical_authority=false`를 유지한다. NRI/LWS readiness를 진단 ACK로 대체하지 않는다.

이후 같은 사용자GPU/LWS·독립 whole allocation/end/fence/host FD-VMA·기존 중앙 **비영** usage/release/원장/Credit·지원 다중노드→동일 설치P2→고정P3/RC·안정 source 전수/새 payload/같은 설치 수용이 남는다. 이번 실제 Spark/cluster/host/hook/GPU/DB35/정산/Unknown/source 조회·변경0·제품718/Unknown180/source196/oldGap 새 해제0이다. 로컬 수용과 실제 클러스터 수용을 구분하며 첫 배포판 미완료·V6/OS/전수 반복·선택 기능·보호/회계 우회0다.

## v0.739 이력 — 내부 owned loader 구현·다음 공식actor/실제ARM·기존relay

[계약/구현/시험/잔여](../../design/gsp-owned-origin-loader.md), [원문](../../evidence/gsp-owned-origin-loader-2026-10-19.json). 기존 loader/link/역순 FD 정리를 재사용하고 disarmed 설치→내구 Ready→한 word atomic arm→소비 Read/raw→원래 End/별도 Cleanup을 연결했다. 원래 S1/current/CAS·부분 실패·응답 유실·누락·철회 End COMMIT 실패·재설치/타 thread/fork 거절까지 구현했다. lease/journal 장애의 정리 차단3건을 재현·보정했으며 **최종 관련12파일797통과·신규107 포함·실패/오류/skip0·exit0**·legacy/raw/JUnit/source 감사0이다. 전체690파일22114는 수집만·중간793/795 가산0이며 source1731/보존45/원본11/SQL001..062/uv.lock 유지다.

다음 **P1-O3/R2**는 이미 구현한 이 내부 port를 원래 actor/공식 설치에 연결하고 실제 ARM verifier/context/x19/LR·CPU/worker/link/miss/FD 정리를 적격화하는 것이다. 기존 raw archive/source relay/head·ACK의 응답 유실/재전송/재시작과 원래 observer source/key/epoch/독립 현재성도 남는다. Free의 소유·성공/generation/전체 inventory를 요청 copy로 대체하지 않는다. 실제 같은 사용자GPU/LWS·독립 whole allocation/end/fence/host FD-VMA·기존 중앙 비영 정산·지원 다중노드→동일 설치P2→고정P3/RC·고정 source 전수/새 설치물 수용이 남는다. 실제 새hook/control RUN/GPU/DB35/정산/Unknown/source 조회·변경0이며 kernel IO는 TEST 대체다. 새 영향은 기존 승인과 대조·oldGap/Unknown 보존·V6/OS/전수 반복/선택 기능0·첫 배포판 미완료다.

## v0.738 이력 — 원래 S1 내구 raw 구현·다음 owned loader/기존 relay

최종 **관련11파일660통과·신규116 포함·실패/오류/skip0·각 명령 exit0**·raw/legacy/JUnit/source 감사 exit0다. 전체688파일22007은 수집만이며 최신 전수 실행0이다. 이전1720불변/기존1보정·신규6/source1727·보존45/원본11/SQL001..062/uv.lock 유지·초기 fixture/fork red/중간 통과 가산0이다.

[구현/실패·경쟁·재시작/잔여](../../design/gsp-original-raw-journal.md), [원문](../../evidence/gsp-original-raw-journal-2026-10-19.json). 기존 S1 signed SQLite의 CAS/불변 이력/원래 custody를 재사용해 진단 Begin/Ready/소비 Read intent/Raw/End를 구현했다. RPC 해석 전 제한 raw·주소 없는 문맥을 저장하고 commit-response 유실은 동일 bytes만 재생한다. 읽기 불확실성/권한 상실/누락은 영구 GAP·재arm0이며 fork lock 문제도 보정했다. source label·복사·miss0·reported cleanup을 source 인증/성공/generation/물리·회계 권위로 쓰지 않는다. 새 source/key/table/journal/회계기는 없다.

다음 **P1-O3/R2**는 원래 source/S1/NRI/cgroup과 qualified owned loader를 연결해 실제 full context/x19/LR·link/program/miss·철회/계획 종료/owned FD 정리를 대조하고, **기존 archive/head·ACK**로 원문 전달·응답 유실·재전송·재시작을 검증하는 것이다. 현재 내부 callback/SQLite replay만으로 이 실제 경로를 완료했다고 하지 않는다. 원래 요청 발행자→공유 handle 소유권·성공/generation·전체 inventory/독립 현재성은 별도다. 이후 실제 같은 사용자GPU/LWS·독립 전체 allocation/end/fence/FD-VMA·기존 중앙 비영 정산·지원 다중노드→동일 설치P2→고정P3/RC·최신 source 고정 전수/새 설치물 수용이다. 새 실제 hook/host/GPU/DB35/중앙 정산/Unknown/source 조회·변경0·완료 V6/OS/전수 반복0·첫 배포판 미완료다.

## v0.737 이력 — 수동 핸들 없는 요청 출처 포착·다음 qualified loader

[구현/실제 읽기/시험/잔여](../../design/gsp-allocation-origin.md), [원문](../../evidence/gsp-allocation-origin-2026-10-19.json). 현재 Spark의 RM core 후보는 notrace라 제외했다. 기존 OS-copy의 원래 ancestor cgroup·GSP103/첫 element/entry-return112byte 메타데이터로 원래 issuer/핸들 후보를 취득한다. params[] 수집0·완료한 한 요청 동결·원래 source 인증/성공/generation/전체 inventory/physical false다. 신규95 포함 **관련8파일821통과·실패/오류/skip0·exit0**, C/ELF/Free byte동일성·raw45감사 exit0다. 전체685파일21891은 수집만·최신 전수 실행0이다. 초기 TEST/checker 실패·중간/이전 source를 합산하지 않는다.

다음 **P1-O3/R2**는 원래 source/S1/cgroup custody를 확인하는 qualified loader와 기존 내구 raw journal/archive/headACK의 실패·경쟁·재시작 연결이다. 실제 full context/LR·owned links/miss/closure/철회/계획 종료·FD 정리를 검증하고 요청 발행자와 공유 handle 소유권·성공 allocation/재사용 generation·완전 inventory/독립 현재성을 별도 입증한다. 실제 부착 전 현재 환경·새 OS-hook/cgroup·112byte read 영향과 승인 범위를 대조한다. 이어 같은 사용자GPU/LWS·독립 전체 allocation/end/fence/FD-VMA·기존 중앙 비영 정산·지원 다중노드→동일 설치P2 사용자 여정/복구→고정P3/RC다. DB35/Unknown/source/oldGap 유지·새 회계기/보호 우회/완료한 V6·OS·전수 반복0·첫 배포판 미완료다.

## v0.736 이력 — native 제한 수집 완료·다음 원래 신원/loader

[구현/시험/잔여](../../design/gsp-free-native-capture.md), [원문](../../evidence/gsp-free-native-capture-2026-10-19.json). 공개 signed ELF의 실제 인수로 TX CALL+292/LR+296을 보정하고 CC+500/AAD4byte와 구별했다. x19 첫 element·target4/20/96byte·다른 cleanup worker/진입·반환·CAS/철회/유실/재시작 검사를 구현했다. 신규119 포함 **관련7파일726통과·실패/오류/skip0·exit0**, 공개 ELF29/4·변조3·C ABI·raw46감사 exit0다. 전체684파일21796은 수집만·최신 전수 실행0이다. 이전 통과·중간 source를 합산하지 않는다.

다음 **P1-O3/R2**는 원래 사용자 allocation→client/parent/object/generation의 source binding과 qualified loader다. 자기 root label/합성 seed/관측 queue 번호는 원래 신원·현재성 인증이 아니다. owned links/누락/정리/철회·기존 내구 raw journal/headACK의 로컬 실패·경쟁·재시작 시험 후 실제 full pt_regs/x19·원래 LR·entry/return 순서와 새 OS-copy/RPC read의 현재 영향/승인 범위를 대조한다. 아직 실제 부착/physical profile/새 회계기0이다. 같은 사용자GPU/LWS·원래 source/S1·독립 전체 allocation/end/fence/FD-VMA·기존 중앙 비영 정산·지원 다중노드→동일 설치P2 사용자 여정/복구→고정P3/RC가 남는다. DB35/Unknown/source/oldGap 유지·완료한 V6/OS/전수 반복0·첫 배포판 미완료다.

## v0.735 이력 — 제한 decoder 완료·다음 native 수집 필터

[구현/시험/잔여](../../design/gsp-free-copy-decoder.md), [원문](../../evidence/gsp-free-copy-decoder-2026-10-19.json). P1-O3/R2의 로컬 Free decoder는 실제 public ABI·96byte/길이/count/XOR checksum·dual sequence·client/object generation label·현재 전후 검사·CAS/멱등 재전송·GAP을 구현했다. 잘못된 타입의 equality 우회7사례 보정 포함 **신규133/관련14파일587통과·실패/오류/skip0·exit0**, C 선언5/정적11/합성2 대조·raw 감사 exit0다. 최신 전체683파일21677은 수집만이다. 이전 source 전수21544·중간580·실패를 합산하지 않는다.

다음 개발/시험은 native collector의 정확 CALL/LR 정규화·원래 execution/client/queue generation 필터·최대96byte·entry/return 유실·비소유 미출력·재시작 GAP의 로컬 bytecode 검증이다. label equality/합성 입력을 원래 source 인증이나 actual completion으로 바꾸지 않는다. 실제 전역 OS copy hook/RPC 접근은 같은 node/boot/module/helper·영향을 재검사하고 기존 V6 승인과 구체적으로 대조한 뒤다. 실제 같은 사용자GPU/LWS/원래 source/S1·독립 전체 allocation/end/fence/FD-VMA·기존 중앙 비영 정산·지원 다중노드→동일 설치P2 사용자 여정/복구→고정P3/RC가 남는다. 실제 설치/GPU/DB35/Unknown 변경0·새 회계기/새 physical profile0·첫 배포판 미완료다.

## v0.734 이력 — 최신 전수 통과·다음 P1-O3/R2 실제 적격화

**다음 로컬 구현 구체화:** [GSP copy 후보](../../design/gsp-queue-copy-boundary.md). 공개 source/ELF 경로와 실제 동일 Spark의 `os_mem_copy` trace 적격성을 읽기 전용으로 확인했다. helper4 MODEL20통과·ELF 제어5는 실제 RPC/GPU 완료가 아니며 새 부착/권한/메모리 수집0이다. 실제 ABI·원래 실행/client/object generation·callsite/queue/boot·완전 frame/checksum/queue+RPC sequence/결과를 함께 심사하는 제한 decoder와 부분·stale/중복·오염·유실/재시작·owner/source 교체 거절을 먼저 구현/시험한다. 새 collector의 고빈도 hook·RPC 접근 영향은 정확히 제한해 기존 V6 승인과 대조하고, notrace 우회나 copy0/consume0의 physical 승격은 하지 않는다. 첫 배포판의 실제 P1/P2/P3 범위는 그대로다.

[최종 결과·근거·잔여](../../design/current-full-closure-v0734.md). 같은10037은682파일21544수집/call/teardown/통과·실패/오류/skip0·actual exit0, 8worker 모두0으로 종료됐다. 독립 감사72478 exit0의 raw/순서/phase/JUnit/source1714 전후 대조 완료다. 이전 source21524통과/실패1·관련353·MODEL22 합산0·종료된 handle 재poll/재실행0이다.

전수 대기는 해소됐다. 기록 검토·커밋·정상 통합 뒤 **P1-O3/R2**의 지원 범위 공식 완료 출처/동일 실행 귀속 적격화와 실제 사용자GPU/LWS·원래 source/S1·독립 전체 allocation/end/fence/FD-VMA·기존 중앙 비영 정산·지원 다중노드가 다음이다. 이어 동일 설치P2 사용자 여정·복구→고정P3/RC다. 로컬 통과를 실제 GPU/정산으로 승격하지 않으며 새 권한·notrace 우회·완료한 V6/OS 반복0, Unknown180/source196/oldGap 보존·첫 배포판 미완료다. 아래 전수 대기·부분 수치는 당시 이력이다.

## v0.734 이력 — 새 payload 설치물 준비 완료·동일 최신 전수 대기

**추가 P1-O3/R2 판정:** [GSP 완료 출처 검증](../../design/gsp-completion-source-cases.md). 원문5helper/1macro MODEL22통과는 transport/firmware 오류와 no-RPC0·RPC 실패 뒤 destructor·child 오류를 잃는 상위 drain0을 구별했다. 실제 Spark 읽기3회와 양성14/공개 symbol7 대조에서 정확 후보7개는 기존 notrace 적격성을 통과하지 못했다. 새 hook·capability·OS/driver 변경0이며 이 후보 부착/보호 우회는 다음 작업이 아니다. 현재 지원 범위의 다른 공식 완료 출처와 같은 실행 귀속을 확정해야 하고 적격 증거 없는 예약/source 반복0다. CI10037의 새 봉인 부분795실행/종료/call통과·관측 실패0는 최종 전수 통과가 아니다. 같은 실제 사용자GPU/LWS·독립 전체 증거/기존 중앙 비영 정산·지원 다중노드→동일 설치P2→고정P3/RC를 유지한다.

[현재 구현·검증·잔여](../../design/reopen-fixed-offline-inputs-v0734.md). source c74f51a/1714를 사용한 wheel7/native6/캡슐2/새 LOCAL CPU732-reopen의 payload756·import39/CLI27/의존31/RO/non-root/no-network·기존11이미지/이전캡슐4를 audit21514 exit0으로 대조했다. 새 host 설치/rollout/실제GPU·정산0·새 production/TEST/pytest0다. 기존 닫힌v732 계약은 완료됐으므로 다시 구현하지 않는다.

**CI:** main443d691을 고정한 같은10037·682파일21544수집·봉인 부분95실행/종료/call통과/관측 실패0이며 최종 전체 통과가 아니다. 실제8exit·전체 raw/순서/phase/JUnit/source를 감사하고 모든 실패를 보존한다. 이전57080은21524통과/실패1·exit1로 종료했으므로 재시작/재poll0다. 이번 문서는 reader를 피해 별도 branch만 검토/커밋한다.

**P1-O3/R2:** 다음 개발은 지원580의 해당 실행 GSP·위임/공유·지연 경로의 귀속/완료/오류를 증명하는 적격화다. 단순 census0/일부 typed free나 완료한 V6 전달/4hook/owner-loss 반복으로 대체하지 않는다. 실제 사용자GPU/LWS·원래source/S1·독립 전체 allocation/end/fence/host FD-VMA·기존 중앙 비영 usage/release/원장/Credit·지원 다중노드 결과/진척·ETA/중지/drain→동일 설치P2 공식 사용자 여정/복구→고정P3/RC가 남는다. 제품718/Unknown180/source196/oldGap 보존·첫 배포판 미완료다.

## v0.733 이력 — v732 계약·journal 재열기 통합/최신 전수·설치물 준비

**통합 대기 해소:** `c74f51a` main fast-forward·source1714/보존45/원본11·596참조/깨끗한 양 작업 트리 대조를 완료했다. [통합 기록](../../evidence/v0733-main-integration-2026-10-18.json). 다음은 기록 후 고정 최신21544 전수·새 payload의 wheel/native6/캡슐2/CPU 준비다. 통합의 새 actual cluster/GPU/정산0·이전 LOCAL732 재사용/승격0·P1/P2/P3 종료 조건은 그대로다.

**원래 CI 종료:** [모든8worker·독립 대조](../../design/original-full-closure-v0733.md). 57080 실제 exit1·원래21525실행/21524통과/실패1이며 raw/collection/순서/JUnit/source1713를 감사했다. 원래 reader 고정만 해소됐고 최신21544 전수 통과는 아니다. 종료된 handle을 다시 시작하지 않고 검토·커밋 후 정상 main 통합/고정 최신 전수·새 payload 설치물을 이어간다.

[수정·원문·다음 시험](../../design/rollout-version-reopen-v0733.md). 닫힌 rollout732 literal 외 권한/CAS/Secret/응답 유실 계약은 그대로다. related351은 재열기 EX/barrier 교착을 발견해 local PID만 종료·통과 미수용했으며 결정적 재현 뒤 최초 생성EX/기존 재열기SH로 분리했다. 최신13파일353통과·신규12·journal9·최신21544수집만이다. 원래 전수57080의 실제8exit/raw/source 감사가 끝났으므로 수정 통합/고정 최신 전수·새 설치물을 진행한다. journal payload가 달라 이전 LOCAL732를 재사용/승격하지 않는다. 그 뒤 **P1-O3/R2** 사용자GPU/LWS/원래 source/S1/독립 전체 allocation-end-fence/FD-VMA·기존 중앙 비영 정산/다중노드→동일 설치P2→고정P3/RC다. oldGap/Unknown180·보존 자료를 임의 해제/재생성하지 않는다.

## v0.732 이력 — journal 초기화 경쟁 로컬 보정·최종 통합 대기

**LOCAL 준비 완료/다음 작은 필수 계약:** [동일 source b43a185의 설치물](../../design/fixed-journal-offline-inputs.md). wheel7/ARM·AMD ELF각3/캡슐2·AMD fresh offline import39/CLI27/의존31·CPU LOCAL v732 RO/non-root/network-none smoke를 대조했다. 실제 제품718/cluster·GPU/정산0·새 pytest0이다. 공식 rollout은 v732를 아직 거절하므로 단일 allowlist literal과 현재 권한/CAS/네 대상 사전 검증/응답 유실·멱등 재시작/비정상 버전 거절을 묶어 보정한다. package/native 입력이 동등하다면 이 준비물을 다시 빌드하지 않고 해시로 검증 수준을 구분한다. 원래 전수 실제 종료/전체 감사·실패 보존·main 통합/최종 고정 소스 전수 후에만 다음 실제 수용으로 진행한다.

[수정·시험·수용 경계](../../design/delete-journal-initialization-v0732.md). 빈 파일 노출 뒤 status/step의 scope 조회 경쟁2개를 결정적으로 재현하고 constructor 전에 기존 private directory의 비차단 SH/EX lock을 추가했다. 신규 실패/경쟁/프로세스 종료/명시적 fresh-CAS 재시작7통과·관련12파일148통과·다른1712source/보존 자료 불변이다. busy/불완전 crash 원문은 fail-closed·자동 DELETE/SQL 복구/Unknown 해제0이다. 수정 소스21532는 수집만이며 설치물/제품은 아직718이다. 원래 전수57080/source f6f698f의 실제 실패1을 보존하고 마지막 reader 종료 후 최종 감사→수정 통합/새 고정 전수·공식 설치물 준비를 먼저 마친다. 그 뒤 **P1-O3/R2**의 같은 실제 사용자GPU/LWS/source/S1/독립 적격 allocation/end/fence/전체 대상/FD-VMA·기존 중앙 비영 정산/다중노드→동일 설치P2→고정P3/RC다. 목표나 physical 권위를 축소하지 않는다.

## v0.731 이력 — 실제 환경 유지·지원 계약 적격화 미완료

**새 우선순위·실제 V6 대조:** [같은 실행 대조/회귀 실패](../../design/paired-v6-census-comparison.md). actual55724 exit0·기존42hook/170FD·새 함수/권한/pin0·자기16KiB/metadata root4개·census2회다. census0인 import 유지 중에도 V6 private/page/DMA/import/SGT pending이 보이고 종료 뒤 같은 private free1/chain1을 확인했다. 사용자GPU/전체 물리 권위/정산은 아직 미수용이다. local MODEL6통과·기존설치/FD 정리 보존이다. 원래 전체57080은 봉인 부분14184 call 중14183통과/실패1이며 `same_head_competitors_issue_only_one_delete[0]`의 read-only journal `no such table: scope`를 먼저 보정해야 한다. main은 reader 종료까지 고정·원래 전체 종료 감사 후 초기 schema/scope publication의 결정적 경쟁 재현→durable publication 직렬화/실패·경쟁·재시작/DELETE 최대1회·Unknown 비재시도 회귀를 우선한다. 실제 GPU 수용을 통과시킬 목적으로 기존 진단을 승격하거나 경쟁 오류를 삼키지 않는다.

**새 실제 근거:** [같은 실행의 census/import 비교](../../design/rm-census-import-live-comparison.md). 승인된 자기16KiB/기존 helper에서 단회6단계 census를 수집했다. source root 종료 뒤 import root를 아직 유지해도6필드0인 단계가 실제 있었다. 자기 root/FD 정리·기존22prefix/196source·제품718 current guard 보존·새 hook/설치/권한/driver/source/예약/정산0이다. local MODEL17통과와 실제6관측을 pytest21525/사용자GPU/물리 반환 수용에 가산하지 않는다. **P1-O3/R2**는 같은 실제 사용자 실행의 위임/import/지연 완료를 원래 source/S1·독립 allocation/end/fence/FD-VMA에 연결해야 한다. 이번에 없는 같은 실행 V6를 과거 v726으로 대체하지 않는다.

**P1-O3/R2 추가 근거:** [exact580 helper CPU 실험](../../design/rm-census-source-cases.md)에서 PID 변환 불가·메모리 클래스 제외·owned/duped 차이를 원문5helper/9파일 대조와10개 MODEL 사례로 확인했다. 최종 같은 ASan/UBSan/LSan 바이너리의10실행/10통과·초기 adapter/ptrace 실패 보존·가산0·새 제품/TEST/pytest/실제GPU 수용0이다. 기존 ALL/RM 유사성만으로 새 backend를 켜지 않는다. 실제 대상이 독립 end/fence/FD-VMA 후에도 남는다는 실측은 아니며 원래 실행·위임/지연/GSP 완료 출처와 연결하는 적격 경로가 여전히 필요하다. 전수57080/21525건에 모델 통과를 가산하지 않는다.

[현재 실제 근거·다음 개발/시험](../../design/pilot-scope-support-readback-v0731.md). GET-only 총12회·초기 namespace 가정 오류 exit1 보존/보정6 GET exit0이다. node UID/boot/Ready·제품718 원래4Pod UID/imageID·Ready/restart0·gpu-operator 원래 helper 유지다. host/driver/TLS/DB/PVC/Unknown 재검증·Secret/DB35/변경0·새 생산/TEST/pytest0이다. 공식 OS8.1은 Spark upgrade 대안이 아니고 NVML 지원 문서/WS1 status0/공개 정적 경로는 전체 반환 수용과 다르다.

**P1-O3/R2** 지원580의 query/실패·경쟁/MIG·대상/GSP/공유/지연 완료와 원래 source/S1·독립 allocation/end/fence/전체 FD-VMA 적격화가 남는다. 이어 실제 같은 사용자GPU/LWS/기존 중앙 비영 정산·지원 다중노드→동일 설치P2→고정P3/RC다. **CI** 같은57080/8worker 실제 종료·전체 raw/JUnit/source 감사가 남는다.21525수집/봉인 부분2157통과는 최종 전수 통과가 아니며 main 고정·문서 branch만 검토/커밋·reader 종료 전 통합0·Unknown180/oldGap 보존·첫 배포판 미완료다.

## v0.730 이력 — exact580 후보의 범위·완료 적격화

[정적 대조·남은 계약/시험](../../design/nvml-rm-scope-comparison-v0730.md). 서명된 공개610 NVML의 non-vGPU ALL3 mapper/정적 table/control이 같은 Subdevice query 후보로 연결된다. internal/kernel 제외만으로 RM이 ALL보다 열등하다고 단정하지 않는다. 실제 dispatch/exact580·대상/GSP/공유/지연 완료는 미확정이고 기존 RM diagnostic의 physical 거절·ALL/current/독립 증거·중앙 회계는 그대로다. 정적24확인·새 생산/TEST/pytest·OS/driver/host 변경0이다.

다음 **P1-O3/R2:** exact580 후보를 새 명시적 profile로 구현하기 위한 범위/오류/경쟁/MIG/공유/지연 계약·원래 source/S1/독립 allocation/end/fence/전체 FD-VMA를 확정한다. 기존 원문 승격/자동 fallback 없이 실제 같은 사용자GPU/LWS/중앙 비영 정산·지원 다중노드→동일 설치P2→고정P3/RC를 수용한다. **CI**는 같은57080/8worker 실제 종료·전체 raw/JUnit/source 감사다.21525수집·봉인 부분1552실행/종료/통과는 최종 통과가 아니다. main 고정·별도 문서 branch만 검토/커밋·reader 종료 전 통합0·Unknown180/oldGap 보존·첫 배포판 미완료다.

## v0.729 이력 — 전체 회귀 진행·부적격 inventory 대안 제외

[정적 근거·진행·잔여](../../design/driver-inventory-qualification-v0729.md). exact580 공개 source8파일/배포 module을 대조해 debug-only FB allocation·합계·root/close-only를 완전 반환 backend로 채택하지 않았다. 전처리5/symbol5는 정적 확인이며 새 production/TEST/pytest 사례·loaded API/GPU 수용0이다. 기존 ALL/physical/current/end/fence·중앙 회계를 완화하지 않는다.

**CI:** main/source f6f698f/1713 고정 새 전수57080·681파일21525수집·원래8worker 실행 중이다.113 call/closed/call pass의 봉인 snapshot은 최종 전체 통과가 아니다. 같은 handle 실제 종료·phase/JUnit/source를 감사한다. 종료 전 별도 문서 작업트리만 검증/커밋·main 통합/승격0·이전21512/관련442 가산0이다.

**P1-O3/R2:** 지원 driver의 대상/GSP·위임/공유/지연까지 구분하는 전체 inventory/독립 allocation/end/fence/FD-VMA 적격화가 남는다. 이어 실제 사용자GPU/LWS/source/S1/raw/archive/headACK/current·기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지/drain→동일 설치P2/P3/RC다. 제품718/Unknown180은 v728 근거 참조·이번 새 cluster0·첫 배포판 미완료다.

## v0.728 이력 — P1 예약 전 driver 거절 원인 식별 보정

[구현·실제 대조·잔여](../../design/pre-reserve-driver-status-v0728.md). 공식 probe의 NVML 실패를 닫힌 API/숫자 상태로 구분하되 기존 ALL/ABI/현재성·동일 metadata 정리·physical source 거절은 유지했다. 현재 root 조회의 WS1/610.43.02 ALL3=0, Spark/580.178.04 ALL3=2이며 Spark의 보정 공식 probe도 V6 호환 검사 뒤 정확히2로 거절했다. 예약/S1/사용자GPU/새 source/key/권한·driver 변경0이다. 읽기 성공은 GPU 반환/정산이 아니다.

관련10파일442수집/call/종료/통과·신규13·실패/오류/skip0·정적10명령/mypy680 통과다. 최신 전체681파일21525수집만·전수0이며 수정 전 소스21512/예비35를 합산하지 않는다. 제품718/설치39·22prefix/196source/Unknown180/예약/Credit·원본/동결은 보존했다.

다음 **P1-O3/R2**는 현재 Spark 지원 driver의 완전 inventory와 독립 allocation/end/fence/host FD-VMA 적격화다. source 회전/재설치·관측 callback 수만 늘려 이 선행 조건을 대체하지 않는다. WS1 읽기 성공만으로 다중노드 요구를 줄이지 않으며 실제 사용자GPU/LWS/공식 source/S1/raw/archive/headACK/current·기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지/drain→동일 설치P2/P3/RC를 완료해야 한다. first release 미완료·oldGap/Unknown 소급 해제0이다.

## v0.726 이력 — 전체 V6 원래 owner-loss 복구·자기 참조 수용

[실제 결과·남은 조건](../../design/installed-v6-owner-loss-acceptance-v0726.md). 기존 승인 helper에서42hook/44map/170FD·128핀의 실제 owner exit0/pidfd→같은 keyless 원래 receipt 복구·재부착0·자기16KiB NO_MAP import–SGT–DMA 해제 연결1/exporter-private free-return1·miss/error0·명시적128핀 retire/256이름 부재를 수용했다. 기존22prefix/196source·helper/boot·제품718 Ready4/restart0·사용자TLS·Unknown180/예약/Credit/DB/PVC 보존·임시 Pod/정책2개 원래 UID 정리다. 새 pytest/생산TEST 변경0·이전 source 동일 전수21512 합산0이다.

일반 관측 Pod는 CAP_SYSLOG 부재/kptr_restrict1로 exporter 신원에 실제 실패했고 자기153FD 정리/종료를 확인했다. 새 capability/sysctl 부여0이며 helper 수용으로 일반 Pod/공식 S1·사용자GPU/물리 반환/fence/비영 정산을 대신하지 않는다. 다음 **P1-O3/R2**는 공식 prospective source/key/epoch/raw/S1 custody·독립 전체 inventory/allocation/end/fence/host FD-VMA를 현재 사용자GPU/LWS로 연결하는 것이다. 이어 기존 중앙 비영 usage/release/원장/Credit·지원 다중노드/진척·ETA/중지/drain→동일 설치P2 공식 여정/복구→고정 범위P3 장애/upgrade/backup·restore/RPO·RTO/runbook/RC를 수용한다. oldGap/Unknown180 소급 해제·완료한 OS/설치/전수/owner-loss 반복0·첫 배포판 미완료다.

## v0.724 이력 — 승인된 Spark V6 설치·추가hook 검증 완료

[실제 결과·미완료 조건](../../design/arm-v6-export-private-acceptance-v0724.md). 명시적 승인 대기는 해소됐으며 같은 공식 ARM capsule/새 불변 prefix의 설치39 SHA·payload756/CLI27/layout29·기존21prefix/196source 보존을 실제 수용했다. 추가4hook/5map/17FD·새pin0·miss/error0·자기16KiB NO_MAP export의 duplicate-held pending1→마지막 자기 참조 같은 private 세대 free-return1/pending0·모든 자기FD 정리를 확인했다. 임시 Pod/정책2개 원래 UID 삭제/부재·원래 helper 독립 재검증·제품718 Ready4/restart0·사용자TLS/Unknown180/예약/Credit/DB/PVC 불변이다. 신규 pytest0·같은 source 이전 전수21512 합산0이다.

짧은 자기 stat는871.938→1118.883→874.802ns/op로 부착 중28.32% 증가했다. 전체 성능/SLA나 GPU 물리 반환/fence/정산 수용이 아니며 backing/client/device/whole 권위 false를 유지한다. 다음 **P1-O3/R2**는 같은 승인 범위의 전체 V6 capture/128pin·owner-loss·keyless 같은 receipt 복구→실제 사용자GPU/독립 allocation/end/fence/전체 inventory/host FD-VMA/S1/raw/archive/headACK/current·기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지/drain이다. 이어 동일 설치P2 공식 여정/복구→고정 범위P3 장애/upgrade/backup·restore/RPO·RTO/runbook/RC로 끝낸다. 이미 받은 승인 재요청·완료한 OS/설치/CPU/전수 반복·oldGap/Unknown180 해제0·첫 배포판 미완료다.

## v0.722 이력 — 동일 후보718 실제 공급·기동 완료

현재 P1-O3/R2의 다음 외부 변경은 [명시적 승인 대기 범위](../../design/spark-v6-approval-scope.md)다. 같은 ARM V6 캡슐의 Spark 전달/새 불변 설치와 추가4hook·전역 kfree 영향을 기존 승인과 구분한다. 자동 목표 재개는 승인으로 해석하지 않으며, 이전 거절 재포장/실제 실행·완료한 CPU/OS/전수 반복0이다. 사용자 답변 뒤 실제 시작 전 current/권한/영향을 다시 검증한다.

[실제 결과·미완료 조건](../../design/candidate718-pilot-acceptance-v0722.md). 같은 source5bdb283/후보718의 공식 TLS→WS1 import/ref-content·no-hostpath CPU smoke·release-only CAS·제품4 Ready/restart0·설치39 SHA·사용자 TLS GET·멱등 Pod/ReplicaSet UID·DB/PVC/non-release/Unknown180 보존을 실제 대조했다. 임시5개 원래 UID 정리/최종 부재·서버 종료다. DELETE 지연 전 영수증/선행 dry-run 중단도 보존하며 actual 조기 apply/재생성·DELETE 재발행0이다. 실제 제품718·신규 pytest/생산TEST 변경0·기존 전수21512통과 합산0·첫 배포판 미완료다.

다음 **P1-O3/R2:** 같은 build 공식 ARM V6 불변 설치/관측 코드 전달·전역 core hook 영향과 기존 승인/거절 대조→실제 user GPU/독립 allocation/end/fence/전체 inventory/host FD-VMA/S1/raw/archive/headACK/current·기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지/drain→동일 설치P2 공식 여정/복구→P3 고정 범위 장애/upgrade/backup·restore/RPO·RTO/runbook/RC다. 이번 CPU 수용을 Spark/새 hook 권한으로 확대·거절 재포장·OS/반입 반복·oldGap/Unknown180 소급 해제0이다.

## v0.721 이력 — 고정 source 전체 회귀 종료·실제 수용으로 전환

**9ecbb9d main 통합·통합 후 검토 완료**, source1713/보존45·봉인358개 고유 참조·양 작업트리 clean을 대조했다. [통합 기록](../../evidence/v0721-main-integration-2026-10-18.json). 종료된77364를 재시작하지 않고 같은 후보의 다음 실제 수용으로 이어간다.

[실제 결과·미완료 조건](../../design/corrected-candidate-full-closure-v0721.md). 같은77364/worker8 모두 actual exit0·681파일 **21512수집/call/종료/통과·실패/오류/skip0**이다. 독립 감사92547 exit0·raw/collection/JUnit/source1713/보존45 exact·이전/관련/진단 통과 가산·전수 재시작/timeout 변경0이다. 같은 source 후보718/native6/capsule2·기존5대상 dry-run은 준비 완료이나 제품690/수용694·새 배포/GPU/정산0·첫 배포판 미완료다.

다음 **P1-O3/R2:** 현재 환경·같은 build 실제 전달 승인/거절/core-hook 영향 범위→실제 user GPU/독립 allocation/end/fence/전체 inventory/host FD-VMA/S1/raw/archive/headACK/current·기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지/drain→동일 설치P2 공식 여정/복구→P3 고정 범위 장애/upgrade/backup·restore/RPO·RTO/runbook/RC다. 종료된77364 재poll/재시작·OS/빌드 반복·거절 전달 우회·oldGap/Unknown180 소급 해제0이다.

## v0.720 이력 — 후보718 실제 admission 사전 검증·현재 topology

[실제 검증·미완료 조건](../../design/current-candidate-pilot-dryrun-v0720.md). 같은 승인 Secret1/Deployment4 UID·현재 신원/boot를 고정해 실제 server dry-run5건 exit0·전후 불변을 확인했다. 실제 apply/import/Pod 재시작/GPU/정산0·Secret 원문 메모리만이다. 제품4/DB/OIDC Ready/restart0·DB/archive 각WS1/Spark RW2·기존 desired3/degraded는 유지한다. label만으로 복구/목표 변경·새 노드를 추가하지 않는다. 생산/TEST·새 pytest0·같은77364/21512건 최종 결과 대기·main 고정/문서 branch만 커밋이다.

다음 **CI/P1-O3/R2:** 같은77364 실제 종료·모든 실패/raw/collection/JUnit/source1713/worker8 대조→같은 build 현재 권한·남은 전달/core-hook 영향 범위→실제 user GPU/독립 allocation/end/fence/전체 inventory/host FD-VMA/S1/raw/archive/headACK/current·기존 중앙 비영 정산/지원 다중노드→동일 설치P2/P3/RC다. 거절 전달 우회·전수 재시작·과거 통과 소급·OS/설치 반복·oldGap/Unknown180 해제0·첫 배포판 미완료다.

## v0.719 이력 — 동일 소스 공식 offline 준비 완료·전수 대기

[실제 빌드·검증 수준](../../design/fixed-source-offline-candidate-v0719.md). 같은 고정 source5bdb283로 ARM/AMD native각3·capsule각1·CPU 후보718을 LOCAL 준비/독립 대조했다. payload756/native38/의존31/import39/CLI27·image pip check·이전 이미지9/capsule2/보존45 불변이다. 생산/TEST·신규 pytest0·실제 배포/host/GPU/정산0이며 같은77364/21512건 최종 수용은 대기다. 기록은 별도 branch만 커밋·reader 종료 전 main 통합/승격0이다.

다음 **CI/P1-O3/R2:** 같은77364 실제 종료·모든 실패/raw/collection/JUnit/source1713 대조→같은 build 현재 환경·권한·남은 전달/core-hook 범위 검토→같은 실제 user GPU/독립 allocation/end/fence/전체 inventory/host FD-VMA/S1/raw/archive/headACK/current·기존 중앙 비영 정산/지원 다중노드→동일 설치P2/P3/RC다. 원래 전수 재시작/과거 통과 소급·거절 전달 재포장 우회·OS/설치 반복·oldGap/Unknown180 해제0·첫 배포판 미완료다.

## v0.718 이력 — 같은 후보/설치자 계약과 최종 source 고정

**4a64082 main 통합·커밋/통합 후 검토 완료**·양 작업트리 clean·source1713/native38/payload756/보존45/원문 참조 대조다. [통합 기록](../../evidence/v0718-main-integration-2026-10-17.json). 문서 후속까지 고정한 HEAD의 전수21512건 단회 실행·최종 수용으로 진행하며 통합 자체의 새 전수 통과0이다.

[구현·시험·미완료 조건](../../design/corrected-candidate-contract-v0718.md). 닫힌 설치자에718 한 literal과 새10조건만 추가했다. red3통과/7실패→green10통과·정적13명령 통과이며 관련19파일 **782수집/call/종료/통과·실패/오류/skip0·actual exit0**·원문/source 대조 완료다. 다른 source1711개/native38/payload756/wheel7 불변·전체21512건은 수집만이다. 후보718 이미지/native capsule은 아직 빌드·승격·실제 설치하지 않았다.

다음 **CI/P1-O3/R2:** 관련 최종 대조·검토/커밋/통합→같은 후보/설치자 고정 source 전수1회·같은 source 공식 offline 준비(미승격 LOCAL만 병행)→실제 user GPU/독립 allocation/end/fence/전체 inventory/host FD-VMA/S1/raw/archive/headACK/current·기존 중앙 비영 정산/지원 다중노드→동일 설치P2/P3/RC다. 종료된10765·40805 재시작·과거 통과 소급·거절 전달 우회·OS/설치 반복·oldGap/Unknown180 해제0·첫 배포판 미완료다.

## v0.717 이력 — 실제 syscall EINTR 보정·관련/경쟁 시험 완료

검토·커밋 후 재검토를 거쳐 **b337ea0 main 통합 완료**·source1713 SHA/보존45/원문 참조 일치·양 작업트리 clean을 확인했다. [통합 기록](../../evidence/v0717-main-integration-2026-10-17.json). 종료된10765·40805를 다시 실행하지 않고 아래 동일 후보/설치자 묶음으로 진행한다.

[근거·구현·실제 결과](../../design/bounded-pidfd-eintr-v0717.md). 자기 process/thread의10초 kernel probe에서 alive pidfd Poll(0)의 EINTR8931회를 확인하고 같은0-timeout 읽기만 최대3회로 제한했다. 다른 오류/peer 종료/current·신원·RPC·회계 경계 불변이다. Go red10중6실패→green10통과·전체 native664/race664·Python5파일125통과·정적13명령 통과다. 초기112 VCS fixture setup 오류·원래 실패는 보존/가산0이다. source1713의 전체21502건은 수집만이다.

순서 진단40805는 actual exit1·885실행/종료·884통과/별도 Begin 실패1이며 원래 Finish는 미재현·정확한 과거 원인 미확정이다. 이전 main/source1712 원전수10765도 actual exit1·21502수집/call/종료·21501통과/1실패·오류/skip0으로 끝났고 raw/JUnit/source/보존45를 대조했다. 그 통과를 수정 source1713으로 소급하지 않는다. 모든 원래 source reader 종료 후 검토/커밋·통합으로 전달한다.

다음 **CI/P1-O3/R2:** 같은 후보/native/닫힌 설치자까지 묶어 RC source 고정·관련 검증·전수1회→같은 실제 user GPU/독립 allocation/end/fence/전체 inventory/host FD-VMA/S1/raw/archive/headACK/current·기존 중앙 비영 정산/다중노드→동일 설치P2/P3/RC다. 제품690/수용694·후보712 LOCAL/697 철회·oldGap/Unknown180·첫 배포판 미완료를 유지한다.

## v0.716 이력 — 전수 초기 Finish 실패·보정 전 원인 규명

[원래 실패·미재현·미완료 조건](../../design/full-finish-failure-v0716.md). 같은 전수10765/full-7의 allocation 사례는 변조 주입 전 초기 Finish에서 실패했다. 원래 phase/exception/raw prefix를 보존했고 단독1/직전2 진단 exit0은 원인 재현·해결이 아니다. 진단 호출3/고유2·원전수/전체 통과 가산0이다. 생산/TEST·timeout·현재 권한/회계 변경0·고정31파일/885선택 진단40805 진행 중이다.

다음 **CI/P1-O3:** 원전수·고정 순서 진단 실제 종료·모든 실패/raw/source 대조→원인·결정적 재현/최소 보정·실패/경쟁/재시작 관련 시험→고정 보정 source 전수1회→같은 build 실제 user GPU/독립 allocation·end·fence/전체 inventory/host FD-VMA/S1/raw/archive/headACK/current·기존 중앙 비영 정산/지원 다중노드→동일 설치P2/P3/RC다. main5bbf899/source1712 고정·원전수 재시작/attach0·현재21502건 최종 수용/후보 승격0·제품690/수용694·후보712 LOCAL/697 철회·oldGap/Unknown180·첫 배포판 미완료를 유지한다.

## v0.715 이력 — AMD64 offline 설치물 LOCAL 준비 완료

[실제 빌드·독립 대조·순서 분리](../../design/amd64-local-preparation-v0715.md). 동일 payload756/native38의 native3와 새 capsule·파일45+manifest를 확인했고 공식 fresh offline wheel7/의존31/import39/CLI27 실행이 exit0이다. AMD64 최소 glibc2.34·ARM capsule/보존45 불변·이전 sealed265refs 대조다. 미승격 로컬 준비만 전수와 병행하며 실제 배포 순서는 유지한다. 생산/TEST 변경/신규 pytest·원격 전달/host 설치/runtime 기동/GPU·정산0이다.

다음 **CI/P1-O3/R2:** 같은10765/21502건 실제 종료·실패/raw collection/report/JUnit/source 대조→같은 build 현재 환경/권한/영향·남은 실제 전달/core-hook 검토→같은 user GPU/독립 allocation·end·fence/전체 inventory/host FD-VMA/S1/raw/archive/headACK/current·기존 중앙 비영 정산/지원 다중노드·진척/ETA·중지/drain→동일 설치P2/P3/RC다. main5bbf899/source1712 고정·준비 기록 별도 커밋·reader 종료 전 통합0·제품690/수용694·후보712 LOCAL/697 철회·oldGap/Unknown180 보존·첫 배포판 미완료다.

## v0.714 이력 — 공개 compiled ABI 입력 대조·실제 수용은 별도

[검증·비권한 범위](../../design/public-driver-abi-v0714.md). Ubuntu 서명 사슬로 공개 정확 버전 package2개를 로컬 추출했고 signed module의 전체 SHA/build ID가 생산 pin/과거694와 일치했다. release75/export319/ops5·기존 BTF56/16/48을 정적으로 대조했다. 새 host read/반출/설치/observer·현재 loaded 검증·physical authority/GPU/회계 효과0·생산/TEST 변경/신규 pytest0이다.

다음 **CI/P1-O3/R2:** 같은10765/21502건 전수 종료·실패/raw collection/report/JUnit/source 대조→같은 source AMD64 native/capsule→현재 환경/권한/실제 전달/core-hook 영향·같은 user GPU/독립 allocation·end·fence/전체 inventory/host FD-VMA/S1/raw/archive/headACK/current·기존 중앙 비영 정산/다중노드→동일 설치P2/P3/RC다. private ELF 반출 없이 정적 입력을 대조했지만 실제 관측 code 전달/긍정 실행 조건은 별개다. 원래 실패/oldGap/Unknown180·첫 배포판 미완료를 유지한다. 전수 source는 고정·문서 branch 통합은 실제 종료 후다.

## v0.713 이력 — 새 후보712 설치자·실제 dry-run 완료

[최소 구현·시험·범위](../../design/reviewed-candidate-installer-v0713.md). 같은 제품 source4e970bb의 후보712 image/CPU·변경 없는 ARM capsule을 대조하고 닫힌 설치자에712만 추가했다. 신규10건 red7실패→green10통과·최종 관련14파일647통과·정적10명령/mypy680 통과다. 실제 기존 namespace server dry-run5건·전후 상태 불변이며 apply/import/host/GPU/정산0이다.

다음 **CI/P1-O3/R2:** 검토·커밋 고정 설치자 source 전수1회(전체21502건 수집만·현재 통과0)→같은 build 배포/설치자·남은 전달/core-hook 범위 검토→같은 실제 user GPU/독립 allocation·end·fence/전체 inventory/host FD-VMA/S1/raw/archive/headACK/current·기존 중앙 비영 정산/다중노드·진척/ETA·중지/drain→동일 설치P2/P3/RC다. 제품 source 전수21492를 설치자 변경 source로 소급하지 않는다. 제품690/수용694·697 철회·과거 거절 우회0·oldGap/Unknown180·첫 배포판 미완료다.

## v0.712 이력 — 고정 전수 수용·ARM offline 준비 완료

[실제 종료/산출물·남은 조건](../../design/fixed-source-regression-arm-v0712.md). 같은44636은 실제 exit0으로 종료했고 681파일21492수집/call/종료/통과·실패/오류/skip0이다. 원문 수집/report/JUnit/source1712를 독립 대조했다. 이어 같은 source ARM native3/v6 capsule·파일45+manifest/총46·payload756/의존31/native38·upstream1409를 확인했다. 실제 ARM 실행/원격 전달/host 설치/배포/GPU/정산은 아니다. 종료된44636은 다시 poll/재시작하지 않는다.

다음 **P1-O3/R2:** 같은 build 공식 offline 설치자·현재 환경/권한/영향 및 남은 전달/core hook 범위 검토→같은 실제 user GPU/독립 allocation·end·fence/전체 inventory/host FD-VMA/S1/raw/archive/headACK/current·기존 중앙 비영 정산/지원 다중노드·진척/ETA·중지/drain→동일 설치P2/P3/RC다. 과거 거절 우회·완료한 OS/기존 설치 반복0·제품690/수용694·후보697 철회·oldGap/Unknown180·원래 CRI 원인 미확정·첫 배포판 미완료를 유지한다.

## v0.711 이력 — LOCAL CPU 준비 완료·전수 수용 대기

[완료한 준비·조건·다음 시험](../../design/fixed-source-cpu-staging-v0711.md). source4e970bb의 미승격 staging image에서 설치 payload756·import39·CLI27·의존31/pip check를 실제 검증했고 기존 이미지7개·main/source1712를 보존했다. 전수와 병행한 LOCAL 준비이며 신규 pytest/원격 전달/실제 배포/GPU/정산0이다.

다음 **CI/P1-O3:** 같은44636/21492건 실제 종료·실패/raw collection/report/JUnit/source 대조→수용된 동일 source 공식 후보/native/ARM capsule·설치자→동일 실제 user GPU/독립 allocation·end·fence/전체 inventory/host FD-VMA/S1/raw/archive/headACK/current·기존 중앙 비영 정산/다중노드·진척/ETA·중지/drain→동일 설치P2/P3/RC다. 전수 종료 전 main 통합/후보 승격0·제품690/수용694·후보697 철회·oldGap/Unknown180 보존·첫 배포판 미완료다.

## v0.710 이력 — wheel7 준비·같은 전수 대기

[완료한 준비와 미완료 조건](../../design/fixed-source-wheel-staging-v0710.md). source4e970bb/1712파일을 바꾸지 않고 wheel7을 새 `/tmp`에 빌드했다. 실제 각 exit0·756개 source/wheel 파일·RECORD/metadata/의존 선언/진입점27개 대조·도구161 SHA 보존이다. 설치/import/CLI 실행/image/ARM/실제 pilot 수용은 아니며 신규 pytest0·부분 전수 통과 가산0이다.

다음 **CI/P1-O3:** 같은44636/21492건 전수의 실제 종료·원문/실패/source 대조→수용된 동일 source의 새 공식 후보 CPU 설치·import/CLI/의존·image/native/ARM capsule/설치자→실제 사용자GPU/독립 allocation·end·fence/전체 inventory/host FD-VMA/S1/raw/archive/headACK/current·기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지/drain→동일 설치P2/P3/RC다. main 고정·준비 기록 별도 커밋·전수 종료 전 통합/승격0이며 제품690/수용694·후보697 철회·oldGap/Unknown180 보존·첫 배포판 미완료다.

## v0.709 이력 — 모듈 그래프 보정·고정 전수 착수

[계약·실제 LOCAL 검증](../../design/native-module-graph-v0709.md). 기존 require40개 버전·checksum236행을 보존하고 참조22개/hash37개를 보정했다. 원래 입력 완전 해석과 실제587패키지/57모듈 동일·생산/TEST 구현 변경0이다. native 전체10패키지 readonly 빌드/vet·Go654/별도race654, Python 관련10파일187건 통과다. 전체21492건은 수집만이며 과거 소스/초기 환경 실패의 통과를 가산하지 않는다.

다음 **CI/P1-O3:** 커밋 고정 source 전수1회→새 공식 offline 후보/설치자→동일 실제 사용자GPU/독립 allocation·end·fence/전체 inventory/host FD-VMA/S1/raw/archive/headACK/current·기존 중앙 비영 usage/원장/Credit·지원 다중노드/진척·ETA/중지/drain→동일 설치P2/P3/RC다. 과거 CRI 원인 미확정·제품690/수용694·후보697 철회·oldGap/Unknown180 보존·첫 배포판 미완료다. OS/설치 반복이나 새 회계기·권위 우회를 하지 않는다.

## v0.708 이력 — 취소 경계 결함 보정·모듈 그래프 잔여

[실제 계약·검증](../../design/metadata-current-cancellation-v0708.md). current 검사 도중 취소되는 세 결정적 결함을 보정했다. 신규Go5건 red3실패/green5통과·관련Go384/race384·Python7파일123건 통과는 별도 집계다. source1712 중 기존1709개 불변·Python 전체21492건은 수집만이다. deadline·전송 재시도·native drain·현재 권한/CAS·원래 중앙 회계는 변경하지 않았다.

다음 **CI/P1-O3:** readonly diff에 드러난 Go 전체 모듈 참조/checksum 정합화를 현재 선택 버전과 대조해 최소 보정→readonly 전체 Go 시험→고정 소스 Python 전수1회다. go.mod/go.sum은 이번 변경0이며 관련384건은 전체 Go 통과가 아니다. 과거 CRI line194 원인 미확정/실패 원문을 유지하고 긴 재현을 반복하지 않는다. 이후 새 공식 offline 후보/설치자·실제 사용자GPU/독립 증거/중앙 비영 정산/다중노드·진척/ETA/중지/drain·동일 설치P2/P3/RC를 완료해야 한다. 첫 배포판 미완료·제품690/수용694·후보697 철회·oldGap/Unknown180 보존이다.

## v0.707 이력 — CRI stdio 환경 보정, 원래 실패 미해결

[계약·128건 실제 관련 검증·다음 개발/시험](../../design/cri-test-interpreter-v0707.md). TEST 한 함수의 `.venv` 경로 고정을 실제 실행 인터프리터로 보정했다. 관련2파일128수집/실행/통과·신규0이며 전체21492건은 수집만이다. 생산/fixture/CLIENT·deadline·현재 권한·회계 변경0이다.

원본629/39파일 순서 재현48746은 **1160수집/call/종료·1159통과/환경 오류1**로 실제 종료했다. [독립 원문 대조](../../evidence/cri-ordered-prefix-closure-2026-10-17.json)에서 목표 CRI의 factory/Finish는 정상이며 원래 실패는 미재현이다. 실행기의 마지막 항목 가정 오류는 pytest 실패에 가산하지 않는다. 정상 로그 I/O 없는 고정8회 진단도 정상이며 회귀 통과 채택0이다. 종료된48746을 다시 poll/재시작하지 않는다.

다음 **CI/P1-O3:** 같은 원래 peer의 메시지 수신 중단·deadline/current/FD 정리를 분리 재현해 CRI 원인을 보정한다. 실제 EINTR/timeout/peer/factory 원인은 아직 특정하지 않는다. 환경 보정128건을 원래 실패 해결이나 전수 통과로 쓰지 않는다. 이후 고정 소스 전수→새 공식 offline 후보/설치자→실제P1 GPU·독립 증거·중앙 비영 정산/다중노드→동일 설치P2/P3/RC를 유지한다. 제품690/수용694·후보697 철회·oldGap/Unknown180 보존·첫 배포판 미완료다.

## v0.706 이력 — 원전수 실패2 보존·보정 main 통합

검토와 커밋 후 재검토를 거쳐 **e4917da main 정상 fast-forward 통합 완료**다. branch/main source1711 SHA·이전 검증 원문과 보존45·SQL001..062/uv.lock을 대조했다. [실제 통합 기록](../../evidence/v0706-main-integration-2026-10-17.json). 통합은 새 시험 통과·제품 배포가 아니며 CRI 원인 미확정/보정 source 전수 미실행·첫 배포판 미완료를 유지한다.

[실제 종료 대조](../../evidence/integrated-regression-failure-audit-v0706-2026-10-17.json). 원래 main629/source1710 전수는 **21490 수집/21490 call 실행/21490 종료·21488 통과/2실패·오류/skip0**, 실제 coordinator exit1로 종료했다. 8개 worker와 raw collection/report/JUnit ID·source1710 전후SHA를 독립 대조했다. 긴 V4 두 항목도 재시작 없이 실제 통과했지만 보정 source의 새 통과나 성능 보장으로 소급하지 않는다. **종료된74763은 다시 poll/재시작하지 않는다.**

gRPC 종료 표현은 v705 TEST 보정·관련170건으로 확인했으나 보정 source 전수는 미실행이다. CRI line194 실패의 원인은 아직 미확정이며 v706 실패 계약 관련73건·추가 문맥 진단을 원래 실패 해결로 표시하지 않는다. [계약과 다음 개발/시험](../../design/installed-finish-uncertainty-v0706.md). 정확한39파일 순서는 원본629의 독립 작업트리/session48746에서 진단 중이고 main 소스를 읽는 전수와 분리한다.

통합된 보정 source1711은 기존 v706 관련 source와 같고 전체681파일 **21492개는 수집만·새 전수 실행/통과0**이다. 이번 통합 완료 기록은 문서만 변경했다. 원래 실패/과거 소스 통과·단독/진단 결과를 새 전수에 가산하지 않는다. SQL001..062/uv.lock·원본11/보존45·native·서명 원문/dump·oldGap/Unknown180을 보존하며 제품 마지막 실제 image690/수용694·후보697 철회·새 배포/GPU/정산0·첫 배포판 미완료다.

다음 **CI/P1-O3:** 독립39파일 순서 진단의 실제 실패 위치로 CRI 원인을 보정한다. 현재 실패가 남은 동안 후보 승격이나 전수 반복을 하지 않는다. 그 뒤 고정 보정 source 새 전수→새 공식 offline 배포물/설치자 검토→같은 build의 독립 allocation/end/fence/전체 inventory/host FD-VMA·같은 실제 user GPU/S1/raw/archive/headACK/current·기존 중앙 비영 정산/다중노드→동일 설치P2/P3/RC다. 완료한 OS/설치 반복·Unknown 소급 해제0이다.

## v0.706 이력 — 설치된 Finish 불확실 오류 계약 검증

추가 진단: 원래 CRI line194 실패는 단계별16건·full-1 수집 문맥/단독 각1건·직전 두 모듈 순서42건에서 재현되지 않았다. 정상 대조를 원래 실패 보정으로 채택하지 않는다. [별도 증거](../../evidence/cri-failure-context-diagnostics-2026-10-17.json)와 원본629 독립 작업트리의39파일 순서 재현(session48746)을 이어 확인한다. 원전수74763과 다른 실행이며 두 live handle의 관측 만료를 종료/재시작 근거로 삼지 않는다. 신규 구현/기본 시험/최신 소스 전수 통과0인 문서 후속 기록이다.

[계약·원인 미확정·LOCAL/실제 구분](../../design/installed-finish-uncertainty-v0706.md). 같은 설치 Go client→원래 owner/factory의 Finish ACK 손실·다른 요청 digest 거절을 신규2건으로 검증했다. 원래 node/journal·게시 원문/inode·시도1·native/GPU 실행0·같은 helper 재요청 거절을 확인했다. 일반 오류를 native 거절 확인으로 인정하지 않으며 기존 양성 시험의 기대값·생산/fixture/CLIENT·제한 시간·권한·회계 변경0이다.

최종 관련5파일 **73 수집/73 call 실행/73 종료/73 통과·신규2·실패/오류/skip0**, collection/report/JUnit exact·source1711 전후SHA/기존 v705 source1710 불변이다. 정적9개 관문·mypy680 오류0이며 새 전체681파일 **21492개는 수집만·전수 실행/통과0**이다. 단독2·관측 harness24·이전170·main 부분 통과를 합산하지 않는다.

main 원전수는 알려진 실패2건을 보존한 같은 실행이다. CRI의 원래 line194 실패 원인은 **미확정**이며 별도 정상 재현은 보정 증거가 아니다. 이번은 실패 계약 TEST 보강이지 원래 실패 해결이 아니다. main 소스/HEAD를 바꾸지 않으며 제품 마지막 실제 image690/수용694·후보697 철회·새 배포/GPU/정산0·첫 배포판 미완료다.

다음 **CI/P1-O3:** 원래 전수 실제 종료·모든 실패 대조와 CRI 원인 보정→source reader 종료 뒤 branch 통합→고정 보정 source 새 전수다. 이어 새 공식 배포물·독립 allocation/end/fence/전체 inventory/host FD-VMA·같은 실제 user GPU/S1/raw/archive/headACK/current·기존 중앙 비영 정산/다중노드·동일 설치P2/P3/RC다. 완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.705 이력 — deadline 취소 경합의 TEST 보정

[계약·진단/실제 구분](../../design/grpc-deadline-cancellation-oracle-v0705.md). 원래 main 전수에서 deadline 기대값 대신 CANCELLED/RST8이 나온 실패1건을 보존했다. 같은 원래 생산 소스의 별도12회 진단에서 두 표현을 모두 관측하고 전송 오류1회·loss latch·실행 open·효과/호출 증가0·재시도 거절을 확인했다. 고정 grpc-go1.78.0의 deadline RST_CANCEL 경로와 일치한다. TEST 두 함수만 두 종료 표현을 정확히 허용하고 먼저 안전 상태를 검증하도록 보정했다. 생산 코드·fixture/CLIENT·timeout·권한·회계 변경0이다.

최종 관련6파일 **170 수집/170 call 실행/170 종료/170 통과·신규0·실패/오류/skip0**, collection/report/JUnit exact·source1710 전후SHA/기존1708 불변·mypy680 포함 정적9개 관문 통과다. 전체680파일 **21490개는 수집만·보정 source 전수 실행/통과0**이다. 진단12와 원래 main 부분 통과는 가산하지 않는다. 원래 main의 실패1건 전수는 아직 실행 중이며 새 결과로 소급 통과 처리하지 않는다. 제품 마지막 실제 image690/수용694·후보697 철회·새 배포/GPU/정산0·첫 배포판 미완료다.

12경로 최종 검토10개 관문·private116/이전138·176개 SHA·보존45개·생산/fixture/timeout 불변도 확인했다. 다음 **CI/P1-O3:** 원래 전수 실제 종료·실패 대조→main 통합→고정 보정 source 새 전수다. 이어 새 공식 배포물·설치자 검토, 같은 build의 독립 allocation/end/fence/전체 inventory/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애·backup/restore·RPO/RTO·runbook·RC다. 완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.704 이력 — 새 journal 단일 replay·main 통합

[구현·LOCAL/실제 구분](../../design/fresh-journal-single-replay-v0704.md). shared journal이 같은 새 원문을 두 번 replay하던 중복만 제거했다. 모든 호출의 새 원문 읽기·완전한 서명/한도/현재 binding 검사와 append의 기존 prospective 검증·SQL은 유지한다. 상태/권한 캐시·ELF 해시 생략·새 회계기0이다. 최종 관련17파일 **540 수집/540 call 실행/540 종료/540 통과·신규15·실패/오류/skip0**, 원래 collection/report/JUnit ID 일치다. 신규15의 수정 전13통과/2실패·보정 후15통과는 별도 기록하며 합산하지 않는다. source1710/기존1708 불변·mypy680 포함 정적14개 관문 통과다. 전체680파일21490개는 **수집만·새 소스 전수 실행/통과0**이다.

원래 e93 전수는 **21468 수집/call/종료·21466 통과/2실패·오류/skip0**으로 끝났다. 두 실패는 v703에서 보정한 패키지 경계·정확한 참조 목록이다. 원래 긴 V4 항목도 재시작 없이 통과했으나 새 소스 통과/성능 보장으로 소급하지 않는다. 별도 한도 진단·현재성을 no-op으로 바꾼 합성 호출 모델의 수용 채택0이다. 제품 마지막 실제 image690/수용694·후보697 철회·새 배포/GPU/실제 정산0·첫 배포판 미완료다.

검토10개 관문·커밋 후 재검토를 거쳐 **b935c2f main 통합 완료**다. 통합 source1710과 검증 branch SHA·private176/이전138·SQL001..062/uv.lock/보존45개를 대조했다. 문서 작성 시점 새 전수 통과0이며, 준비된 원래677파일 순서+신규3파일/22건의 새 전수를 별도로 실행한다. 이전 관련/원전수 통과를 가져오지 않는다.

다음 **CI/P1-O3:** 고정 보정 소스21490건 전수다. 이어 같은 build의 독립 allocation/end/fence/전체 inventory/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애·backup/restore·RPO/RTO·runbook·RC다. 완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.703 이력 — 영수증 포트·참조 목록

[구현·LOCAL/실제 구분](../../design/settlement-receipt-port-v0703.md). 애플리케이션의 DB 직접 참조를 기존 repository 포트로 옮기고 같은 UoW 연결의 원래 중앙 reconciler를 재사용했다. 검토된 직접 참조 TEST 목록은 정확한 상대경로3개만 가산해7→10으로 갱신했으며 scanner/CVE·권위 판정은 변경하지 않았다. 같은 Git 저장소의 분리 작업트리에서 관련16파일 **360 수집/360 call 실행/360 종료/360 통과·신규7·실패/오류/skip0**, source1709 전후SHA/기존1703 불변·mypy680 포함14 gate 통과다. 새 전체679파일 **21475개는 수집만·새 소스 전수 실행/통과0**이다. 원래 main의 source1707/HEAD/깨끗한 상태와 진행 중 전수는 별도로 보존하며 통합은 종료 대조 후다. 환경 오류 시도·private 후보·이전 소스 통과는 합산하지 않는다. 제품 마지막 실제 image690/수용694·후보697 철회·새 배포/GPU/실제 정산0·첫 배포판 미완료다.

다음 **CI/P1-O3:** 원래 전수의 실제 종료·모든 실패를 대조한 뒤 수정 branch를 통합하고 고정 보정 소스의 전수를 새로 실행한다. 이어 같은 실제 user GPU/독립 allocation·end·fence·전체 inventory·host FD-VMA/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3/RC다. OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.702 이력 — bootstrap 제어 예외 보존·전수 대기

[구현·LOCAL/실제 구분](../../design/bootstrap-control-flow-v0702.md). CPU 서비스 생성자가 원래 정리 후 KeyboardInterrupt/SystemExit까지 일반 bootstrap 거절로 감싸던 경로를 보정했다. 기존 creator lease처럼 제어 예외는 같은 객체로 전파하고 일반 오류 비공개 처리·현재 권한·CAS·원래 close/drain·소비 lease는 유지한다. 실제 고정 source 관련10파일 **327 수집/327 call 실행/327 통과·신규6·실패/오류/skip0**, 원래 collection/report/JUnit ID 일치·source1707 전후SHA/기존1705 불변·mypy680 포함14 gate 통과다. 이전 source 순서 재현273통과·분리 후보6통과는 합산하지 않는다. 최신 전체677파일 **21468개는 수집만·전수 실행/통과0**이다. 원래 CPU publication 거절과 과거 RPC bootstrap 실패의 역사적 원인은 미확정이다. 제품690/마지막 수용694·새 배포/GPU/정산0·후보697 철회·첫 배포판 미완료를 유지한다.

다음 **CI/P1-O3:** 커밋 고정 source21468건을 새로 전수 실행하고 원래 CPU publication/bootstrap 거절의 문맥·단계 증거를 대조한다. 관측 만료만으로 재시작하거나 부분 통과로 후보를 승격하지 않는다. 대기 중인 전달 범위와 같은 build exporter/peer/core hook·전체 inventory/독립 current/end/fence/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3/RC가 남는다. OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.701 이력 — 타입 계약·재생 보정, 전수 미통과

[구현·LOCAL/실제 구분](../../design/type-contract-replay-repair-v0701.md). 전체 타입 오류178건/29파일을 기존 범위·억제 변경 없이 보정했다. 원래23프로파일188 BPF 출력·8개 MRO/메서드 소유자를31개 시험으로 고정했다. TEST FD 번호 재사용·CLI 정책 시계와 V5/V6 두 번째 서명 관측의 graph 참조 누락을 보정했다. 최종 관련10선택 **244 수집/244 call 실행/244 통과·신규37·실패/오류/skip0**, source1706 전후SHA/기존1672 불변·mypy680 포함14 gate 통과다. 최신 전체676파일 **21462개는 수집만·전수 실행/통과0**이다. 이전 전수는21456 수집/16969통과/3실패, 다음 전수는21460 수집/6653통과/3실패에서 중단했다. CPU metadata/서비스 bootstrap 거절은 원인 미확정이며 단일·파일·16회 반복 통과가 원본 실패를 대신하지 않는다. 실제 제품690/수용694·새 배포/GPU/정산0·후보697 철회 유지·첫 배포판 미완료다.

다음 **CI/P1-O3:** 원래 CPU metadata/서비스 bootstrap 거절의 순서·문맥/단계 진단과 원인 보정→고정 source 전수 완주를 우선한다. 전수 통과 전 새 후보를 승격하지 않는다. 대기 중인 전달 범위와 같은 build exporter/peer/core hook·전체 inventory/독립 current/end/fence/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 사용자 여정/복구→P3/RC가 남는다. 완료한 OS/설치를 반복하거나 oldGap/Unknown을 소급 해제하지 않는다.

## v0.700 이력 — 실제 original OCI wire 호출 계약 보정

[구현·LOCAL/실제 구분](../../design/original-oci-real-wire-contract-v0700.md). 전체 CI 점검에서 실제 GPU pre-store OCI 호출의 keyword-only sandbox_id/원래 정책 누락과 CPU 공통 메서드 서명 불일치를 확인해 보정했다. 느슨한 binder 대역을 실제 CRI wire 검증으로 교체하고 CPU GPU-only 입력·현재 wire/재전송·실패 latch 거절을 유지했다. 관련126파일 **4956 수집/4956 통과/0 skip·실패/오류0·신규21**·8개 비중복 shard·source1705 전후SHA/기존1698 불변이다. 전수 pytest는0이며 전체 mypy는180/31파일→178/29파일로 여전히 실패한다. 기존 후보697은 알려진 결함으로 승격 보류·설치자 허용 철회·원문 산출물 보존이며 재빌드0이다. 실제 제품690/마지막 수용694·새 actual GPU/배포/정산0·첫 배포판 미완료다.

다음 **CI/P1-O3:** 남은29파일178건의 타입 계약을 검사 범위/오류 억제 변경 없이 한 묶음으로 보정하고 고정 source 전수 회귀를 수행한다. 이후 새 보정 후보를 준비한다. 후보697을 보정된 것처럼 재표기하거나 승격하지 않는다. 대기 중인 전달 범위 응답과 같은 build exporter/peer/core hook·전체 inventory/독립 current/end/fence/host FD-VMA→실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3/RC가 남는다. 완료한 OS/설치 반복·부분 metadata 권위 승격·과거 Gap/Unknown 소급 해제0이다.

## v0.699 이력 — V6 후보 release-only 설치자 LOCAL 준비

[구현·LOCAL/실제 구분](../../design/v6-release-installer-readiness-v0699.md). 공식 release-only CAS 설치자의 닫힌 목록에 검토된 후보697 한 개만 추가했다. 응답 유실·재시작/멱등성·same-schema/archive/non-release 보존·마지막 target 경쟁·쓰기 사이 권한/boot/namespace 상실 및 미검토696/698/개행 거절을 검증했다. 관련14파일 **643 수집/643 실행/643 통과·신규10**·경고2·실패/오류/skip0·collection/JUnit exact·source1704 전후SHA 일치/기존1702 불변·전체0이다. 기존 후보697의 payload756/ARM 전체 입력과 v698 private91 SHA가 일치해 재빌드0이다. LOCAL/TEST이며 실제 제품690/마지막 수용694·공급/배포/host/GPU/정산0·첫 배포판 미완료다.

다음 **P1-O3/R2:** 대기 중인 데이터 전달 범위 응답을 확인하고 같은 build의 exporter/peer 마지막 참조·전역 core hook 영향을 검증한다. 준비된 공식 V6 후보와 새 불변 ARM 설치를 같은 원래 capture에 연결하며 설치만 반복하지 않는다. 전체 inventory/독립 current/end/fence/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 부분 metadata 권위 승격·과거 Gap/Unknown 소급 해제0이다.

## v0.698 이력 — 통합 V6 offline 후보·ARM capsule LOCAL 준비

[구현·LOCAL/실제 구분](../../design/v6-offline-candidate-inputs-v0698.md). 고정 sourcee1bcd81의 통합 V6를 wheel7·새 image697/비특권 RO CPU·756-payload ARM native3/v6 capsule에 묶어 검증했다. import39/CLI27/의존31·source1704 SHA·도구161/upstream1409·기존6이미지/host 설치물을 보존했다. 이번은 문서만 변경·신규 pytest/전체0이며 v697 관련3865 고유 항목 통과·신규/확장75는 참조만 한다. 실제 제품690/마지막 수용694·ARM 실행/host 설치/재배포/새 hook/GPU/정산0이다. 데이터 전달 미응답·ALL/RM USER 및 부분 metadata 반환 거절·oldGap/Unknown180 보존·첫 배포판 미완료다.

다음 **P1-O3/R2:** 대기 중인 데이터 전달 범위를 해결한 뒤 같은 build의 exporter/peer 마지막 참조와 전역 core hook 영향을 검증하고, 준비된 공식 V6 image/39-module 새 불변 설치물을 같은 원래 capture에 연결한다. 설치만 반복하지 않는다. preexisting/pool/deferred/firmware·전체 inventory/독립 end/fence/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/빌드 반복·과거 Gap/Unknown 소급 해제0이다.

## v0.697 이력 — exporter 원래 capture·S1·128pin 복구

[구현·LOCAL/실제 구분](../../design/exporter-original-capture-v0697.md). exporter 관측을 명시적 V6의 원래 grant 전 capture·5-port actor·서명 S1·128개 원래 pin·keyless RO 복구에 연결했다. V5 import→SGT→DMA는 재사용하고 별도 RM_exports/4hook만 추가한다. 공개 ABI/ops의 예약 전 RO preflight와 실제 시작 재검사를 유지하며, raw native state와 보고 메서드를 분리했다. 공식 fresh-install import는37→39이다. 관련 **3865 고유 항목 수집/실행/최종 통과·신규·확장75**·실패/오류/skip0·collection/JUnit exact다. 초기10shard의 TEST 기대값1 보정 뒤 해당 파일·공유 fixture 소비 파일33개를 재검증해 대체했다. 보정 source1704 전후SHA/다른1703 불변·기존1683 불변이며 초기 실패/반복·예비 결과는 합산하지 않는다. 이번은 LOCAL/TEST이며 새 실제 hook/GPU/원문 공급/정산0·제품 마지막 image690/수용694·전체 회귀0·첫 배포판 미완료다.

다음 **P1-O3/R2:** 기존 데이터 전달 범위의 미응답 확인 후 같은 build의 exporter/peer 마지막 참조·전역 core hook 영향을 공식 V6/39-module 설치물의 원래 capture와 함께 실제 검증한다. preexisting/pool/deferred/firmware·전체 inventory/독립 end/fence/host FD-VMA→같은 실제 사용자 GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 부분 metadata 권위 승격·완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.696 이력 — 원래 exporter-private 세대·양성 파괴 관측

[구현·LOCAL/실제 구분](../../design/export-private-generation-v0696.md). 원래 NVIDIA exporter의 공개 ops/priv 신원과 성공 생성→같은 세대 kfree 복귀를 연결하는 명시적 관측을 구현했다. callback 조기 복귀·FD/프로세스 종료는 해제로 세지 않는다. 기존 세대 CAS/불변 이력/owned FD를 재사용하고 V1~V5·ALL/RM USER 거절·S1/중앙 회계를 보존한다. 실제 Spark 공개 BTF와 bpftool 선언의56/16/48 배치를 대조했으며, 새 hook/GPU/S1/물리 반환/정산 수용은0이다. 관련 **3585 수집/3585 실행/3585 통과·신규150**·8개 비중복 shard·collection/JUnit exact다. TEST fixture 보정 뒤 core2818 재검증/다른1701 SHA 불변·최종 source1702 전후SHA 일치/기존1692 불변·전체0이다. 예비 실패/통과·계획 중단한 단일 capture는 합산하지 않는다. 실제 제품 image690/마지막 수용694와 구분하며 첫 배포판 미완료다.

다음 **P1-O3/R2:** 같은 build의 exporter 양성 파괴·peer 참조와 전역 kfree 관측 영향을 검증하고, 적격 보정 묶음으로 원래 grant 전 capture/actor/S1/pin 복구를 연결한다. preexisting/pool/deferred/firmware·지원 전체 inventory/독립 end/fence/host FD-VMA→같은 실제 사용자 GPU/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 부분 관측의 반환 권위 승격·완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.695 이력 — 원래 live anchor/member 종료 경쟁 보강

[구현·LOCAL/실제 구분](../../design/original-anchor-member-end-v0695.md). 원래 live end의 `/proc` 1회 열거가 늦은 fork/exit 자식을 놓칠 수 있음을 재현하고, 같은 원래 cgroup FD/pidfd에서 anchor 단독·자식 subtree의 양성 empty를 host FD/VMA census 전후 확인하도록 보강했다. retired end·wire·중앙 usage/release/원장/Credit·ALL/RM USER 거절은 그대로다. 관련13파일 **527 수집/527 실행/527 통과·신규56**·경고3·실패/오류/skip0·collection/JUnit exact·source1698 전후SHA 일치/기존1694 불변·전체0이다. 예비 재현/TEST mode 오류·좁은114 통과는 합산하지 않는다. LOCAL/TEST 증거이며 새 actual host/GPU/배포/정산0·제품 마지막 실제 image690/v694·Unknown/oldGap 보존이다. 첫 배포판 미완료다.

다음 **P1-O3/R2:** 지원 driver 전체 inventory·독립 end/fence/host FD-VMA의 적격 경로를 검증하고, 보정 묶음이 고정된 뒤 공식 offline 설치물/같은 실제 사용자 GPU·S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit을 수용한다. ALL 미지원·RM USER-only 거절을 부분 관측으로 우회하지 않는다. 이어 지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/V5 설치/owner 상실 반복·중복 회계기·oldGap/Unknown 소급 해제0이다.

## v0.694 이력 — 공식 V5 원래 pin·owner 상실·SGT/DMA 관측

[설계·실제/LOCAL 구분](../../design/installed-v5-owner-loss-acceptance-v0694.md). 설치된 공식 V5에서 원래115 pin/38hook/153trace FD를 생성하고 owner의 실제 pidfd 종료 뒤 같은 영수증을 RO 복구했다. 자기16KiB NO_MAP/import의 원래 SGT→DMA 사슬을 관측했으며 최종 미연결 DMA0/SGT0·양성 완결 import/SGT/DMA 사슬1이다. 명시적115pin 종료·자기230이름 부재·원래 Pod/정책 UID 정리·기존 capsule21/source196 SHA·제품690 Ready4/사용자 TLS/Unknown180을 확인했다. 관련11파일 **430 수집/430 실행/430 통과·신규0**·경고2·source1697 불변·전체0이다. 이번 관측을 과거 V4 입력의 소급 증명이나 전체 반환/사용자 S1/비영 정산 권위로 삼지 않는다. 첫 배포판 미완료다.

다음 **P1-O3/R2:** 지원 driver의 전체 inventory와 독립 end/fence/전체 host FD-VMA 실행 가능성을 검증하고, 이번 V5 사슬을 포함한 exporter-peer/preexisting/pool/deferred/firmware 범위를 기존 physical fact issuer에 적격화한다. ALL-driver 미지원·RM USER-only 거절을 부분 typed metadata로 우회하지 않는다. 같은 실제 user GPU/raw/archive/headACK→기존 중앙 비영 usage/원장/Credit·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/설치/단순 owner 상실 반복·새 회계기·oldGap/Unknown 소급 해제0이다.

## v0.693 이력 — ARM offline 설치·공식 V5 import 수용

[설계·실제/LOCAL 구분](../../design/arm-offline-v5-host-acceptance-v0693.md). 준비된754-payload V5 ARM capsule을 Spark의 새 불변 prefix에 공식 offline 설치하고 dependency31/CLI27/원래 pause archive·핵심 import37 SHA·V5 profile·native 버전/FD 없는 frontend exit2·빈 layout29를 실제 검증했다. 임시 Pod/정책은 원래 UID 정리·후속 부재 확인 후 원래 RO helper에서 같은 설치를 재검증했다. 기존 prefix20/source196 SHA·제품690 Ready4/사용자 TLS·Unknown180/예약/Credit·oldGap을 보존했다. 제품/설치자/시험 코드 변경0·관련8파일 **350 수집/350 실행/350 통과·신규0**·경고2·실패/오류/skip0·source1697 전후SHA 일치/전체0이다. observer/source 회전/사용자 GPU·반환·비영 정산/P2 전체/RC는 미수용·첫 배포판 미완료다.

다음 **P1-O3/R2:** 설치된 공식 V5의 원래 actual capture/115pin/owner 상실·DMA 입력 출처를 fresh build/target/current 권한·hook/map/pin/FD 영향 대조 후 검증하고 shared/exporter-peer/preexisting/pool/deferred/firmware 완전성을 원래 end/fence/전체 host FD-VMA와 적격화한다. 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 V5 설치/OS·불필요한 source 등록 반복과 oldGap/Unknown 소급 해제0이다.

## v0.692 이력 — V5 후보 실제 공급·같은 설치 기동 수용

[설계·실제/LOCAL 구분](../../design/v5-candidate-pilot-acceptance-v0692.md). 고정 제품 source75d4796/image690을 기존 승인 TLS→workstation1 import/ref-content→no-hostpath CPU smoke로 실제 공급하고 같은 v0580 설치의 release-only CAS 갱신·Ready4/restart0·핵심 import37 SHA·사용자 API TLS GET·멱등 재검증을 수용했다. 개발692는 검토된690 literal/관련 시험만 변경한다. 임시 import4/smoke1은 원래 UID 정리·후속 GET 부재 확인·원래 서버 exit0/listener 종료이며 이미지/원문은 보존한다. 관련14파일 **619 수집/619 실행/619 통과·신규10**·경고2·실패/오류/skip0·collection/JUnit exact·source1697 전후SHA 일치/기존1695 불변·전체0이다. ARM V5 capsule은 LOCAL 준비만·host 설치/actual V5 hooks/GPU/비영 정산0이다. Unknown180/예약/Credit·oldGap/RM USER 및 V5 metadata-only 반환 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 준비된 V5 ARM capsule을 fresh 동일 범위 대조 후 새 불변 prefix에 공식 설치/import37하고 원래 actual V5/pin115/owner 상실·DMA 입력 출처·exporter-peer/preexisting/pool/deferred/firmware·current/end/fence/전체 host FD-VMA를 적격화한다. 같은 실제 user GPU/raw/archive/headACK→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한690 공급/OS·구 prefix 덮어쓰기·과거 Gap/Unknown 소급 해제0이다.

## v0.691 이력 — 통합 V5 offline 후보·ARM capsule LOCAL 준비

[구현·LOCAL/실제 구분](../../design/v5-offline-candidate-inputs-v0691.md). 고정 source75d4796의 통합 V5를 wheel7·새 image690/비특권 RO CPU·754-payload ARM native3/v6 capsule에 묶어 검증했다. import37/CLI27/의존31·source1697 SHA·도구161/upstream1409·이전5이미지/기존 설치물을 보존했다. 이번은 문서만 변경·신규 pytest/전체0이며 v690의 관련1925 수집/실행/통과를 새 실행으로 합산하지 않는다. 실제 제품684/마지막 수용688·ARM 실행/host 설치/재배포/observer/GPU/정산0이다. oldGap/Unknown180/예약/Credit·RM USER 및 V5 metadata-only 반환 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** image690를 기존 release-only CAS 설치자에서 검토하고 fresh 동일 target/권한/영향을 기존 승인과 대조해 공식 공급·import·같은 설치 CPU 기동·새 불변 ARM prefix import를 수용한다. 이어 원래 actual V5/pin115/owner 상실·DMA 입력 출처·exporter-peer/preexisting/pool/deferred/firmware·원래 current/end/fence/전체 host FD-VMA를 적격화한다. 같은 실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/독립 SGT 재포장·구 prefix 덮어쓰기·과거 Gap 소급0이다.

## v0.690 이력 — 원래 import→SGT→DMA capture·복구

[구현·LOCAL/실제 경계](../../design/original-import-sgt-dma-capture-v0690.md). 전향적 SGT backing 세대를 DMA 진입/복귀에 연결하고 명시적 V5의 원래 capture·actor·signed S1·115pin/RO owner 상실 복구를 구현했다. 모호성·재사용/늦은 연결·부분 시작/pin/Ready 응답 유실·권한/이력 경쟁·재시작을 거절한다. 기존 V1~V4/bytecode16·중앙 경로 보존·공식 import closure33→37이다. 관련32파일 **1925 수집/1925 실행/1925 통과·신규175**·4 shard 경고 총8회·실패/오류/skip0·collection/JUnit exact다. TEST2 보정 뒤 core1799 재검증/이전 core는 미합산·생산 포함 나머지1695 불변·기준1676 불변·전체0이다. 실제 kernel/GPU·설치/재배포·중앙 정산0·제품684/마지막 실제 수용688이며 첫 배포판 미완료다.

다음 **P1-O3/R2:** 이 통합 V5의 고정 source로 공식 후보·전체 ARM capsule을 준비하고 fresh 지원 build/target/current 권한·증가분(hook4/map5/pin13/FD17)을 기존 승인과 대조한다. 같은 새 불변 설치의 import37·원래 actual V5/pin115/owner 상실·양성 세대 사슬로 DMA 입력1의 출처를 판별한다. exporter-peer/preexisting/pool/deferred/firmware·원래 current/end/fence/전체 host FD-VMA 적격화→같은 실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/설치 반복·부분 metadata 권위 승격·oldGap/Unknown 소급 해제0이다.

## v0.689 이력 — 원래 import→SGT 등록 세대 연결

[구현·LOCAL/실제 경계](../../design/original-import-sgt-registration-v0689.md). 고정 NVIDIA580.178.04 공식 archive/file4를 대조하고, 공개 nv_register_sgt/nv_unregister_sgt의 원래 import→등록 신원을 세대 CAS·보존 history·양성 해제로 연결했다. 진입 import stamp의 복귀 재검사·미관측/늦은 주소 연결 거절·partial native 정리·sticky 관측 실패를 구현했다. 기존 V4 resource bytecode12/wire·중앙 경로 보존, 새 경로의 실제 kernel/GPU·설치·S1/pin 통합0이다. 관련23파일 **1501 수집/1501 실행/1501 통과·신규137**·경고2·당시 source1692 전후SHA 일치다. 새 TEST만 서식 변경 후 AST동일/나머지1691 SHA불변·137 수집/실행/통과를 별도 재검증했으며 두 실행을 합산하지 않는다. 기존1684 불변·전체0이다. 실제 제품684/마지막 수용688이며 DMA 입력1의 실제 원인·전체 반환/정산·첫 배포판은 미완료다.

다음 **P1-O3/R2:** 원래 import→SGT→DMA 전체 사슬의 전향적 backing 세대·모호성/해제/재사용 경쟁을 구현하고 새 명시적 capture/actor/pin/RO-owner-loss profile에 묶는다. 통합 후 같은 지원 build의 실제 원래 관측으로 DMA 입력1 출처를 판별한다. 독립 SGT만 재포장/재배포하지 않는다. exporter-peer/preexisting/pool/deferred/firmware·current/end/fence/전체 host FD-VMA 적격화→같은 실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·다중노드/ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.

## v0.688 이력 — 공식 V4 원래 pin·owner 상실 복구 수용

[설계·실제/LOCAL 구분](../../design/installed-v4-owner-loss-acceptance-v0688.md). 설치된 공식 V4에서 원래102 pin을 생성하고 owner의 실제 pidfd 종료 뒤 같은 영수증을 RO 복구했다. 자기16KiB NO_MAP/import 참조 유지→양성 page free1/DMA unmap2/import release1과 OS154/RW2 종료·오류0을 관측했다. 명시적102pin 종료·자기204이름 부재·원래 Pod/정책 UID 정리·기존 capsule20/source196 SHA·제품684 Ready4/사용자 TLS/Unknown180을 확인했다. 관련7파일 **118 수집/118 실행/118 통과·신규0**·경고2·source1689 불변·전체0이다. DMA 입력1 미연결·전체 반환/실제 사용자 S1/중앙 비영 정산은 미수용·첫 배포판 미완료다.

다음 **P1-O3/R2:** 실제 V4에 남은 미연결 DMA 입력1의 원래 import/backing 출처와 exporter-peer/preexisting/pool/deferred 범위를 규명하고 세대·실패/경쟁/재시작 시험으로 보강한다. 같은 원래 current/end/fence/전체 host FD-VMA와 적격화한 뒤 실제 user GPU/raw/archive/headACK→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수로 진행한다. 완료한 OS/설치/단순 owner 상실 반복·균형 counter의 반환 권위 승격·oldGap/Unknown 소급 해제0이다.

## v0.687 이력 — 보정 ARM offline 설치·공식 V4 import 수용

[설계·실제/LOCAL 구분](../../design/corrected-arm-offline-v4-host-acceptance-v0687.md). 준비된750-payload V4 ARM capsule을 Spark의 새 불변 prefix에 공식 offline 설치하고 dependency31/CLI27/원래 pause archive·핵심 import33 SHA·V4 profile·native 버전/FD 없는 frontend exit2·빈 layout29를 실제 검증했다. 임시 Pod/정책은 원래 UID 정리·후속 부재 확인 후 원래 RO helper에서 같은 설치를 재검증했다. 기존 prefix19/source196 SHA·제품684 Ready4/사용자 TLS·Unknown180/예약/Credit·oldGap을 보존했다. 제품/설치자/시험 코드 변경0·관련8파일 **322 수집/322 실행/322 통과·신규0**·경고2·실패/오류/skip0·source1689 전후SHA 일치/전체0이다. observer/source 회전/사용자 GPU·반환·비영 정산/P2 전체/RC는 미수용·첫 배포판 미완료다.

다음 **P1-O3/R2:** 설치된 공식 V4의 원래 actual capture/pin/owner 상실을 fresh build/target/current 권한·hook/map/pin/FD 영향 대조 후 검증하고 shared/exporter-peer/preexisting/pool/deferred/firmware 완전성을 원래 end/fence/전체 host FD-VMA와 적격화한다. 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 V4 설치/OS·불필요한 source 등록 반복과 oldGap/Unknown 소급 해제0이다.

## v0.686 이력 — V4 후보 실제 공급·같은 설치 기동 수용

[설계·실제/LOCAL 구분](../../design/corrected-v4-candidate-pilot-acceptance-v0686.md). 고정 제품 sourcef42659a/image684을 기존 승인 TLS→workstation1 import/ref-content→no-hostpath CPU smoke로 실제 공급하고 같은 v0580 설치의 release-only CAS 갱신·Ready4/restart0·핵심 import33 SHA·공식 사용자 API TLS GET·멱등 재검증을 수용했다. 개발686는 검토된684 literal/관련 시험만 변경한다. 임시 import4/smoke1은 원래 UID 정리·후속 GET 부재 확인, 원래 서버 exit0/listener 종료·이미지/원문 보존이다. 관련14파일 **581 수집/581 실행/581 통과·신규10**·경고2·실패/오류/skip0·collection/JUnit exact·source1689 전후SHA 일치/기존1687 불변·전체0이다. 보정 ARM V4 capsule은 LOCAL 준비만 완료·host 설치/GPU0이다. Unknown180/예약/Credit·oldGap/RM USER-only release 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 준비된 V4 ARM capsule을 fresh 동일 범위 대조 후 새 불변 prefix에 공식 설치/import하고, 원래 V4 actual capture/pin/owner 상실·shared/exporter-peer/preexisting/pool/deferred/firmware 완전성·원래 end/fence/전체 host FD-VMA를 적격화한다. 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한684 공급/OS·자기 컴포넌트 실험 반복과 oldGap/Unknown 소급 해제0이다.

## v0.685 이력 — 콜백 보정 V4 offline 후보 준비

[구현·LOCAL/실제 구분](../../design/corrected-v4-offline-candidate-inputs-v0685.md). 고정 source f42659a의 콜백 보정을 새 wheel7·image684/RO CPU·전체750-payload ARM native3/v6 capsule에 묶어 검증했다. import33/CLI27/의존31·source1689 SHA·도구161/upstream1409·기존350/657/675/680 이미지·원문을 보존했다. 이번은 문서만 변경·신규 pytest/전체0이며 같은 source의 v684 관련631 수집/실행/통과를 새 실행으로 합산하지 않는다. 실제 제품은680/마지막 ARM 설치v683·보정의 host 설치/재배포/observer/GPU/정산0이다. oldGap/Unknown180/예약/Credit·RM USER-only 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 보정 image684를 기존 release-only CAS 설치자에서 검토하고 같은 승인 범위의 fresh 권한/target 대조 후 공식 공급·import/CPU 기동·새 불변 ARM prefix 설치/import를 수용한다. 이어 실제 V4 선언/pin102/owner 상실·shared/exporter-peer/preexisting/pool/deferred/firmware 완전성·원래 end/fence/전체 host FD-VMA→같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/펌웨어·구 capsule 재설치/덮어쓰기·개인 overlay·과거 Gap 소급0이다.

## v0.684 이력 — V4 선언 거절·소유 callback 결함 보정

[설계·실제/LOCAL 구분](../../design/v4-owned-generation-callback-fix-v0684.md). 실제 설치 V4 actor가 start 뒤 pin 선언에서 거절되어 원래 선언/known pin·GPU 작업은0이었다. 원래 exec terminal1과 자기 pin204이름 부재·원래 Pod/정책 UID 정리·mount/기존 prefix18/source196 보존을 확인했다. 생산 세대 pack에 없는 current를 TEST 대역만 제공한 결함을 native 계약으로 재현하고 OS/RW 소유 trace callback 대조로 수정했다. 제품은 아직 sourcecf9b2d3/image680이며 보정의 실제 재배포/102pin·owner 상실 수용은0이다. 관련16파일 **631 수집/631 실행/631 통과·신규6**·경고2·실패/오류/skip0·source1689 전후SHA 일치/기존1684 불변·전체0이다. 이전 중단/예비 결과는 합산하지 않는다. 제품680 Ready4/사용자 TLS·Unknown180/예약/Credit·oldGap/RM USER-only 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 보정 source를 고정해 공식 후보/전체 ARM capsule을 공급하고 같은 승인 범위에서 실제 V4 선언·pin/owner 상실을 다시 검증한다. 구 설치물 덮어쓰기/개인 overlay·과거 Gap 소급0이다. shared/exporter-peer/preexisting/pool/deferred/firmware 완전성·원래 end/fence/전체 host FD-VMA→같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다.

## v0.683 이력 — ARM offline 설치·공식 V4 import 수용

[설계·실제/LOCAL 구분](../../design/arm-offline-v4-host-acceptance-v0683.md). 준비된750-payload V4 ARM capsule을 Spark의 새 불변 prefix에 공식 offline 설치하고 dependency31/CLI27/원래 pause archive·핵심 import33 SHA·V4 profile·native 버전/FD 없는 frontend exit2·빈 layout29를 실제 검증했다. 임시 Pod/정책은 원래 UID 정리·후속 부재 확인 후 원래 RO helper에서 같은 설치를 재검증했다. 기존 prefix18/source196 SHA·제품680 Ready4/사용자 TLS·Unknown180/예약/Credit·oldGap을 보존했다. 제품/설치자/시험 코드 변경0·관련8파일 **322 수집/322 실행/322 통과·신규0**·경고2·실패/오류/skip0·source1689 전후SHA 일치/전체0이다. observer/source 회전/사용자 GPU·반환·비영 정산/P2 전체/RC는 미수용·첫 배포판 미완료다.

다음 **P1-O3/R2:** 설치된 공식 V4의 원래 actual capture/pin/owner 상실을 fresh build/target/current 권한·hook/map/pin/FD 영향 대조 후 검증하고 shared/exporter-peer/preexisting/pool/deferred/firmware 완전성을 원래 end/fence/전체 host FD-VMA와 적격화한다. 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 V4 설치/OS·불필요한 source 등록 반복과 oldGap/Unknown 소급 해제0이다.

## v0.682 이력 — V4 후보 실제 공급·같은 설치 기동 수용

[설계·실제/LOCAL 구분](../../design/v4-candidate-pilot-acceptance-v0682.md). 고정 제품 sourcecf9b2d3/image680을 기존 승인 TLS→workstation1 import/ref-content→no-hostpath CPU smoke로 실제 공급하고 같은 v0580 설치의 release-only CAS 갱신·Ready4/restart0·핵심 import33 SHA·공식 사용자 API TLS GET·멱등 재검증을 수용했다. 개발682는 검토된680 literal/관련 시험만 변경한다. 임시 import4/smoke1은 원래 UID 정리·후속 GET 부재 확인, 원래 서버 exit0/listener 종료·이미지/원문 보존이다. 관련14파일 **571 수집/571 실행/571 통과·신규10**·경고2·실패/오류/skip0·collection/JUnit exact·source1689 전후SHA 일치/기존1687 불변·전체0이다. ARM V4 capsule은 LOCAL 준비만 완료·host 설치/GPU0이다. Unknown180/예약/Credit·oldGap/RM USER-only release 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 준비된 V4 ARM capsule을 fresh 동일 범위 대조 후 새 불변 prefix에 공식 설치/import하고, 원래 V4 actual capture/pin/owner 상실·shared/exporter-peer/preexisting/pool/deferred/firmware 완전성·원래 end/fence/전체 host FD-VMA를 적격화한다. 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한680 공급/OS·자기 컴포넌트 실험 반복과 oldGap/Unknown 소급 해제0이다.

## v0.681 이력 — V4 offline 후보·ARM capsule LOCAL 준비

[구현·LOCAL/실제 경계](../../design/v4-offline-candidate-inputs-v0681.md). 고정 source cf9b2d3의 wheel7·잠금 의존31·payload750/import33/CLI27을 새 offline AMD image680/비특권 RO CPU smoke로 검증했다. 같은 전체 payload750의 ARM native3·v6 capsule을 새 `/tmp` stage에서 검증했고 기존 도구161/upstream1409·base/657/675·prefix/원문을 보존했다. ARM 실행/host 설치/cluster·DB/observer/GPU/정산0·실제 제품675 마지막 수용v678이다. 이번 repo는 문서만 변경·신규 pytest/전체0이며 기존 동일 runtime source1689 SHA의 v680 관련1151 수집/실행/통과는 새 실행으로 합산하지 않는다. oldGap/Unknown180·Credit/예약·RM USER-only release 거절 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 검토된680 release literal/현재 권한·같은 target를 기존 승인과 대조해 공식 공급/import·같은 설치 CPU 기동·새 불변 ARM prefix import를 수용하고, 원래 V4 실제 attach/pin/owner 상실·shared/exporter-peer/preexisting/pool/deferred/firmware 완전성을 end/fence/전체 host FD-VMA와 적격화한다. 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애·복구/RPO·RTO/runbook/RC·고정 source 전수다. 로컬 포장 성공을 권위로 올리거나 완료한675/OS/빌드를 반복하지 않는다.

## v0.680 이력 — 원래 typed 자원 capture·signed S1·pin 복구

[구현·LOCAL/실제 경계](../../design/original-resource-capture-recovery-v0680.md). 명시적 V4에만 page/contiguous/DMA/import graph를 grant 전 원래 capture·actor·signed S1·pin102/RO owner 상실 복구에 연결했다. live/RO 공통 decoder와 두 전체 이력 대조·현재 권한·원래 object/zero-miss를 유지한다. partial attach·Ready/부분 pin 응답 유실·동시 호출·private 이력 경쟁·재시작을 검증했으며 새 observer 재기동/과거 Gap 소급0이다. 기존 V1~V3/bytecode·중앙 usage/release/원장/Credit·RM USER-only release 거절은 보존한다. 관련28파일 **1151 수집/1151 실행/1151 통과·신규131**, 경고2·실패/오류/skip0·source1689 전후SHA 일치/기존1666 불변·전체0이다. 예비 오류/실패는 최종에 합산하지 않는다. 실제 observer/GPU/원격host/운영DB 접근·재배포0·cluster GET-only에서 원래 UID/boot·Spark Ready·제품runtime4 Ready/image675 확인이다. 제품 마지막 실제 수용v678·Unknown180/oldGap 변경0·첫 배포판 미완료다.

다음 **P1-O3/R2:** V4 import33의 새 공식 후보·ARM capsule과 원래 V4의 실제 supported-build attachment/pin/owner 상실·shared/exporter-peer/preexisting/pool/deferred/firmware 완전성을 end/fence/전체 host FD-VMA와 함께 적격화한다. 이어 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애·복구/RPO·RTO/runbook/RC·고정 source 전수다. 부분 graph를 반환 권위로 올리거나 완료한 OS/capsule/source 등록을 반복하지 않는다.

## v0.679 이력 — typed page/DMA/import 세대 보존·전향적 graph

[구현·LOCAL/실제 경계](../../design/typed-resource-generation-graph-v0679.md). system/contiguous page·DMA map·DMA-BUF import의 성공 publication/양성 free 복귀를 세대 CAS·보존 이력으로 묶었다. DMA backing은 map 진입 당시 종류/세대만 고정하고 복귀에 재검사해 늦은 주소 연결·재사용 혼동을 차단한다. 부분 setup 실패는 원래 FD를 정리하고, owner·scope·map·16hook 관측 실패는 sticky 거절하며 원래 owner의 명시적 close까지 FD를 보존한다. 재시작/재채택0이다. 기존56 bytecode·V1/V2/V3 S1·중앙 usage/release/원장/Credit·RM USER-only release 거절을 유지한다. 관련27파일 **1623 수집/1623 실행/1623 통과·신규265**, 경고2·실패/오류/skip0·source1679 전후SHA 일치/기존1675 불변·전체0이다. 예비 sandbox270 setup error는 최종에 합산하지 않는다. 실제 observer/GPU/원격host/cluster/운영DB 접근·재배포0·제품675 마지막 실제 수용v678·Unknown180/oldGap 변경0·첫 배포판 미완료다.

다음 **P1-O3/R2:** 이 전향적 typed graph를 원래 grant 전 capture·actor·signed S1·pin/owner 상실 복구에 연결하고 shared/exporter-peer/preexisting/pool/deferred/firmware 완전성과 원래 end/fence/전체 host FD-VMA를 검증한다. 이어 같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애·복구/runbook/RC·고정 source 전수다. 부분 graph를 반환 권위로 올리거나 완료한 OS/capsule/source 등록을 반복하지 않는다.

## v0.678 이력 — 새boot/V3 source binding CAS·세대 회수 수용

[설계·실제/LOCAL 구분](../../design/current-boot-v3-source-binding-v0678.md). 같은 Spark source ID4개/principal/device/project를 유지해 새boot·745-payload manifest binding을 기존 중앙 CAS2→3으로 갱신했다. 공식 material/v2 prepare→register/exact replay→빈 FIRST outbox를 사용하고, 정리 후 원래 RO helper에서 current4·중앙 session/raw/ACK0·직전 epoch 자격4개의401·원래168파일 SHA/새28파일을 확인했다. 기존 공개 CA 재사용·관리자 자격은 격리 Pod emptyDir에만 전달·원래 UID 정리/부재 확인이다. 제품675 Ready4/사용자 TLS·Unknown180/예약/Credit·oldGap 유지다. 관련7파일 **440 수집/440 실행/440 통과·신규4**·경고2·실패/오류/skip0·source1676 전후SHA 일치/기존1675 불변·전체0이다. 등록/빈 outbox는 GPU·fence/물리 반환·정산 권위가 아니다. RM USER-only release 거절은 유지하며 첫 배포판 미완료다.

다음 **P1-O3/R2:** 지원 target의 shared/import/export/preexisting/pool/deferred/DMA 완전성을 원래 end/fence/완전 host FD-VMA와 묶어 적격 반환 producer를 통합·검증한다. RM 부분 목록·V3 import/등록/균형 counter를 반환 권위로 승격하지 않는다. 이어 같은 실제 사용자 GPU/S1/current/raw/archive/headACK→기존 중앙 비영 정산·지원 다중노드 학습·추론/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애·복구/runbook/RC·고정 source 전수다. 필요 없는 capsule/binding 반복과 oldGap/Unknown 소급 해제0이다.

## v0.677 이력 — ARM offline 설치·공식 V3 import 수용

[설계·실제/LOCAL 구분](../../design/arm-offline-v3-host-acceptance-v0677.md). 준비된745-payload ARM capsule을 Spark의 새 불변 prefix에 공식 설치하고, dependency31/CLI27/원래 image·핵심 import28 SHA·V3 profile·native 버전/FD 없는 frontend exit2·빈 layout29를 실제 검증했다. 임시 Pod/정책은 원래 UID로 정리하고 원래 RO helper에서 같은 설치를 다시 열어 검증했다. 기존 prefix17/source168·제품675 Ready4/사용자 TLS·Unknown180/예약/Credit·oldGap 보존이다. 기록 파일 이름 충돌 뒤 설치 재실행 없이 완전 readback으로 결과를 확인했다. 개발677은 오래된 AST 동일성 시험을 보정하고 원래 검사 보존의 가산 검증1개를 추가했다. 관련7파일 **286 수집/286 실행/286 통과·신규1**, 경고2·실패/오류/skip0·source1676 전후SHA 일치/기존1675 불변·전체0이다. daemon 시작/source 회전/사용자 GPU·반환·비영 정산/P2 전체/RC는 미수용·첫 배포판 미완료다.

다음 **P1-O3/R2:** 설치된 공식 V3 profile을 fresh node/source binding·원래 실행 권한과 연결해 같은 실제 사용자 GPU/S1/current/end/fence/완전 host FD-VMA/raw/archive/headACK→기존 중앙 비영 정산을 수용한다. 완료한 capsule 재설치·자기 컴포넌트 반복·oldGap/Unknown 소급 해제0이다. 지원 다중노드 학습·추론/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애·복구/runbook/RC·고정 source 전수로 이어간다.

## v0.676 이력 — 후보675 실제 공급·같은 설치 기동 수용

[설계·실제/LOCAL 구분](../../design/runtime-candidate-pilot-acceptance-v0676.md). 고정 제품 source8d66ad3/image675를 기존 승인 TLS→workstation1 import/ref-content→no-hostpath CPU smoke로 실제 공급하고, 같은 v0580 설치의 release-only CAS 갱신·Ready4/restart0·핵심 import28 SHA·공식 사용자 API TLS GET·멱등 재검증을 수용했다. 개발676은 설치자 allowlist/TEST만 변경한다. 임시 import4/smoke1은 원래 UID 정리·후속 GET 부재 확인, 이미지/원문은 보존했다. 관련13파일 **525 수집/525 실행/525 통과·신규10**·경고2·실패/오류/skip0·collection/JUnit exact·source1676 전후SHA 일치/기존1674 불변·전체 회귀0이다. ARM native3/745-payload capsule은 LOCAL 준비만 완료·host 설치/GPU0이다. Unknown180/예약/Credit·oldGap 유지·첫 배포판 미완료다.

진단 glob 실수로 임시 artifact 전송 bearer의 Secret 원문이 도구 출력에 포함됐다. 원래 서버 exit0·listener 종료·원래 Secret UID 정리/부재를 확인했고 해당 bearer/서버 재사용0이다. 제품/OIDC/Rancher 자격과 별개이며 비밀 값은 문서·Git에 기록하지 않는다.

다음 **P1-O3/R2:** 준비된 ARM capsule을 새 불변 prefix로 설치/import 검증한 뒤 공식 V3 profile·같은 실제 사용자 GPU/S1/current/end/fence/완전 host FD-VMA/raw/archive/headACK→기존 중앙 비영 정산을 수용한다. 완료한675 공급·자기 컴포넌트 실험 반복/oldGap·Unknown 소급 해제0이다. 다중노드 학습·추론/진척·ETA/중지·drain→같은P2 사용자 여정/복구→P3 장애·복구/runbook/RC·고정 source 전체 회귀로 이어간다.

## v0.675 이력 — V3 설치 import closure·고정 후보 검증

[설계·LOCAL/설치 구분](../../design/release-generation-import-closure-v0675.md). 기존 공식 설치 probe의 닫힌 import 목록에 V3의 지연 로딩 의존13개를 추가해 핵심28개를 실제 import·fresh 경로/원문 SHA·같은 wheel의 단일 regular member로 검증한다. 재귀 plugin/CLI main 탐색·GPU/host/DB port 호출·새 회계/권위는 없다. wheel7·새 venv의 import28/CLI27을 확인했지만 개발 dependency bridge이며 완전 offline 수용과 구분한다. 고정 source8d66ad3의 새 offline AMD 후보675를 network=none/pull=false로 빌드하고 비특권/RO/no-host-mount CPU smoke에서 payload745·import28·CLI27/의존31을 검증했다. config-ID는 registry digest가 아니며 기존 base/657 이미지·원문을 보존했다. 관련8파일 **271 수집/271 실행/271 통과·신규92**·경고2·실패/오류/skip0·collection/JUnit exact·source1676 전후SHA 일치/기존1674 불변·전체 회귀0이다. 실제 제품657·Unknown180/예약/Credit 유지(마지막 live 확인674)·첫 배포판 미완료다.

다음 **P1-O3/R2:** 이 후보의 지원 ARM host import/공식 V3 실행 profile과 같은 설치 실제 사용자 GPU·원래 S1/current/end/fence/완전 host FD-VMA/raw/archive/headACK→기존 중앙 비영 정산을 수용한다. 제품657 재공급·컴포넌트 귀속 실험 반복·import 성공의 실행/반환 권위 승격·oldGap/Unknown 소급 해제0이다. 이어 다중노드 학습/추론·진척/ETA·중지/drain→같은 P2 공식 여정/복구→P3 장애/복구/runbook/RC·고정 source 전수다.

## v0.674 이력 — 원래 세대 capture·pin·owner 상실 복구

[설계·실제/LOCAL 구분](../../design/original-generation-capture-recovery-v0674.md). 보정된 OS/RW 세대 이력을 명시적 V3 capture·원래 actor·signed S1 Start/intent/known/Ready·pin50·읽기 전용 복구에 연결했다. V1/V2 wire·기존56 bytecode·중앙 usage/release/원장/Credit은 보존한다. 실제 original actor의 pidfd 종료 뒤 새 자기 RM3/UVM2·OS63/RW3 양성 생성/free·이전 세대26·오류/미종료0을 같은 pin에서 검증하고 명시적 planned stop으로 pin50/FD를 정리·원래 UID의 임시 Pod도 정리했다. 사용자 GPU·전체 target/물리 반환/fence·실제 사용자 S1/중앙 비영 정산 수용은 아니다. 관련43파일 **2646 수집/2646 실행/2646 통과·신규51**·경고 총16회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1675 전후SHA 일치/기존1655 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** V3의 새 import closure를 포함한 후보 공급·실행 profile을 검증하고, 지원 target의 shared/import/export/preexisting/pool/deferred 전체 경계와 원래 S1/current/end/fence/완전 host FD-VMA를 연결해 실제 공식 사용자 GPU/raw/archive/headACK→기존 중앙 비영 정산을 수용한다. 제품657 재공급·단순 자기 귀속/owner 실험 반복·부분 ALL fallback·host-heap-zero 새 gate·oldGap/Unknown 소급 해제0이다. 이어 실제 다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 여정/복구→P3 장애/복구/runbook/RC·고정 source 전수다.

## v0.673 이력 — 양성 free·세대 CAS 보정 실제 자기 probe 완결

[설계·실제/LOCAL 구분](../../design/rm-positive-free-correction-v0673.md). 공개 RW free 복귀를 원래 OS 관측에 반영하는 별도 명시적 보정 모드를 구현했다. 세대+상태 단일 word CAS와 write-once 신원/단조 stage 이력으로 key 삭제·과거 오류 지우기 없이 재사용/늦은 free 복귀를 구분한다. 최종 실제 정상175/SIGKILL174 생성·free 진입·free 복귀가 일치·오류/미종료0·이전 세대90/95 보존·두 전체 자기 probe terminal0/component 균형이다. GPU 계산·전체 target/물리 반환·S1·중앙 정산 수용은 아니다. 기존48 bytecode/과거 거절5·3/중앙 경로를 보존했다. 관련36파일 **2421 수집/2421 실행/2421 통과·신규122**·경고 총17회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1670 전후SHA 일치/기존1663 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 보정된 세대/history를 기존 OriginalTargetDriverLifecycle·actor/pins·원래 S1 capture에 연결하고 지원 target의 shared/import/export/preexisting/pool/deferred 완전성과 owner 상실/경쟁/재시작을 검증한다. 단순 자기 귀속 실험 반복이나 component 균형의 물리 권위 승격0이다. 같은 원래 current/end/fence/완전 host FD-VMA→실제 공식 user GPU/raw/archive/headACK/기존 중앙 비영 정산·다중노드→같은P2/P3/RC·고정 source 전수로 진행하며 oldGap/Unknown 소급 해제0다.

## v0.672 이력 — 원래 publication 세대·RW 양성 파괴 연결

[설계·실제/LOCAL 구분](../../design/rm-publication-generation-v0672.md). 원래 OS 성공 publication에만 private 단회 표식을 붙여 같은 RW 생성 frame/공개 반환/양성 free 복귀를 연결했다. 최종 실제 정상/SIGKILL 각각 실패 뒤 OS 행이 같은 원래 표식의 RW phase3과 연결1·RW 생성2/free2/오류0이다. 같은 module SHA의 기존 compiled free(kfree/vfree·os_free_mem call 없음) 근거와 대조했다. 단 실패 삽입과 뒤 조회의 원자성·전체 GPU 반환은 미입증이다. OS errors5/3와 terminal1 거절·원문을 보존했고 key 강제 삭제/정산 승격0·기존40 bytecode/중앙 경로 유지다. 관련35파일 **2299 수집/2299 실행/2299 통과·신규116**·경고 총16회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1667 전후SHA 일치/기존1658 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 확인된 공개 typed free 경계를 원래 OS 수명 관측에 세대 안전하게 반영한다. lookup→delete를 CAS로 간주하지 않고 불변 실패 이력·재사용/겹침/누락/owner 상실/재시작·전체 target probe를 검증한다. 동일 귀속 진단 반복이 아니라 원래 S1/current/end/fence/완전 host FD-VMA→실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·다중노드→같은P2/P3/RC·고정 source 전수로 진행한다. oldGap/Unknown 소급 해제0다.

## v0.671 이력 — 원래 OS 삽입 충돌·실패 위치 구분

[설계·실제/LOCAL 구분](../../design/rm-os-error-provenance-v0671.md). 원래 OS guard의 실패 위치·공개 helper errno·자기 map phase를 분리했다. 실제 정상/SIGKILL은 object-insert -EEXIST1·실패 뒤 같은 key 조회 phase1(mask2)과 nested_create4/2로 오류5/3이 정확히 나뉜다. 전체 probe는 둘 다 terminal1 거절이며, 기존 key를 지우거나 양성 반환/정산으로 올리지 않았다. 원래 자원 종류·해제 경로·세대 동일성·실제 오류 인과 순서는 아직 미입증이다. 기본36 bytecode/중앙 경로를 보존했다. 관련34파일 **2183 수집/2183 실행/2183 통과·신규106**·경고 총17회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1664 전후SHA 일치/기존1657 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 같은 충돌 key/원래 세대를 기존 typed 양성 파괴·고정 binary의 공개 free 경로에 연결한다. RW-lock/cache·물리 잔존·free-return gap으로 추정하거나 map 강제 삭제로 통과시키지 않는다. 세대 안전한 실패/경쟁/재시작·전체 target/원래 S1/current/end/fence/완전 host FD-VMA→실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·다중노드→같은P2/P3/RC·고정 source 전수로 이어간다. oldGap/Unknown 소급 해제0다.

## v0.670 이력 — child import 양성·전체 OS guard 거절 보존

[설계·실제/LOCAL 구분](../../design/linux-dmabuf-child-import-v0670.md). 원래 자기 child가 수신 FD를 새 자기 root로 import하고 FD를 먼저 닫는 경로를 구현했다. 실제 정상/SIGKILL 두 순차 실행의 원래 typed 관측은 import1·page1·DMA2 유지→같은 import release1/page free1/unmap2·exact backing link1을 보였으나, 전체 probe는 원래 OS 오류5/3·entry/return 불일치로 둘 다 terminal1 거절이다. 실패를 성공/반환 권위로 올리지 않고 원문·원래 guard·36 bytecode·중앙 경로를 보존했다. 관련33파일 **2077 수집/2077 실행/2077 통과·신규89**·경고 총16회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1661 전후SHA 일치/기존1654 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 원래 OS 오류5/3와 create-entry/return 불일치의 공개 ABI·중첩/반환 실패/세대 출처를 규명한다. ABA/cache/누수로 추정하거나 guard를 우회하지 않는다. 전체 target preexisting/pool/deferred/peer·exporter/observer 상실/경쟁/재시작→같은 원래 S1/current/end/fence/완전 host FD-VMA→실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·다중노드→같은P2/P3/RC·고정 source 전수다. 완료한 단순 child/자기 import 반복·oldGap/Unknown 소급 해제0다.

## v0.669 이력 — 다른 자기 process의 DMA-BUF 참조·양성 해제

[설계·실제/LOCAL 구분](../../design/linux-dmabuf-child-reference-v0669.md). 원래 자기 child 한 개에만 검증된 DMA-BUF FD를 전달하는 소유권·단회 전송·pidfd barrier를 구현했다. 실제 정상/강제 종료 두 순차 시험에서 부모 root2/일반FD/원본·복제exportFD 종료 뒤에도 child가 page1/DMA1을 유지했고, child 종료 뒤 같은 원래 page free1/unmap1·exact link1을 확인했다(오류/누락0·각60 trace FD/export2FD/child·socket·pidfd 정리). 종료만을 반환 증거로 쓰지 않는다. 원래 OS89/88/pending1·Incomplete/36 bytecode/중앙 경로 보존·전체 target/정산 권위 false다. 관련32파일 **1988 수집/1988 실행/1988 통과·신규100**·경고 총17회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1659 전후SHA 일치/기존1655 불변·전체0다. 제품657/Ready4/사용자 TLS/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 외부 process importer·원래 exporter 상실과 target preexisting/pool/deferred 참조 완전성·원래 observer owner 상실/경쟁/재시작을 검증한다. 같은 원래 S1/current/end/fence/완전 host FD-VMA→실제 공식 user GPU/raw/archive/headACK→기존 중앙 비영 정산/다중노드→같은 P2/P3/RC·고정 source 전수로 연결한다. 완료한 단순 child FD-holder 반복·oldGap/Unknown 소급 해제0다.

## v0.668 이력 — same-GPU DMA-BUF importer·두 해제 순서

[설계](../../design/linux-dmabuf-import-release-v0668.md)/[증거](../../evidence/linux-dmabuf-import-release-v0668-2026-10-16.json). P1-O3/R2의 자기 same-GPU FD importer 두 순서는 완료했다. 실제 외부 peer·preexisting/pool/deferred/전체 target·원래 user S1/필수 반환/중앙 정산은 남는다. 같은 GPU의 다른 자기 root로 FD import를 구현하고 같은 opaque import 객체의 양성 release를 관측했다. 두 실제 순서에서 importer-first 해제 뒤에도 exporter가 page1/DMA1을 유지했고, importer-last는 exporter FD2 종료 뒤 page1/DMA2를 유지하다 마지막 import 해제 뒤 모두 반환됐다(오류/누락0·각75 trace FD/export2FD 정리). 초기 실제 관측의 인자 슬롯 오류는 거절·원문 보존 후 공개6번째 인자로 수정했고, 최종 두 실행의 module SHA는 최종 소스와 일치한다. 외부 peer/전체 target 반환·정산 권위 false·원래 OS Incomplete/32 bytecode/중앙 경로 보존이다. 관련31파일 **1888 수집/1888 실행/1888 통과·신규165**·경고 총16회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1657 전후SHA 일치/기존1650 불변·전체0다. 제품657/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 실제 외부 peer·preexisting/pool/deferred 참조와 원래 target graph 완전성·owner 상실/경쟁/재시작을 검증한다. 같은 원래 S1/current/end/fence/완전 host FD-VMA→실제 공식 user GPU/raw/archive/headACK→기존 중앙 비영 정산/다중노드→같은 P2/P3/RC·고정 source 전수로 연결한다. 완료한 자기 exporter/importer 순서 시험 반복·oldGap/Unknown 소급 해제0다.

## v0.667 이력 — Linux DMA-BUF exporter·원래 FD 정리

[설계](../../design/linux-dmabuf-export-lifetime-v0667.md)/[증거](../../evidence/linux-dmabuf-export-lifetime-v0667-2026-10-16.json). P1-O3/R2의 새 자기 Linux DMA-BUF exporter 두 사례는 완료했다. importer/peer·preexisting/pool/deferred·원래 target graph와 같은 S1/실제 user GPU/중앙 정산은 남는다. 연속·비연속 두 순차 자기 메모리에서 실제 Linux DMA-BUF FD와 복제본의 exporter/size/inode 일치·root2/일반 FD/원본 export FD 종료 뒤 page1/DMA1 유지·마지막 복제 FD 뒤 같은 free1/unmap1을 확인했다(오류/누락0·각 trace60FD/export2FD 정리). raw GPU ioctl217/2608 ABI와 기존 FD 소유권·정리를 공유하며, 모호한 출력의 채택/재시도·불완전 setup의 clean report를 거절한다. 실제 module SHA는 최종 소스와 일치한다. importer/peer/전체 target 반환·정산 권위는 false·원래 OS Incomplete/32 bytecode/중앙 경로 보존이다. 관련29파일 **1723 수집/1723 실행/1723 통과·신규87**·경고 총16회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1653 전후SHA 일치/기존1648 불변·전체0다. 제품657/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 실제 importer/peer·preexisting/pool/deferred 책임과 원래 target graph 완전성·owner 상실/경쟁/재시작을 검증해 적격 반환 출처를 닫는다. 같은 원래 S1/current/end/fence/완전 host FD-VMA→실제 공식 user GPU/raw/archive/headACK→기존 중앙 비영 정산/다중노드→같은 P2/P3/RC·고정 source 전수로 연결한다. 완료한 자기 RM/DMA-BUF exporter 실험 반복·oldGap/Unknown 소급 해제0다.

## v0.666 이력 — RM export 참조·마지막 복제 FD

[설계](../../design/rm-export-reference-lifetime-v0666.md)/[증거](../../evidence/rm-export-reference-lifetime-v0666-2026-10-16.json). P1-O3/R2의 자기 일반 RM export/import/dup 사례는 완료했고 실제 Linux DMA-BUF/exporter-peer·preexisting/pool/deferred와 전체 target/사용자 GPU/정산은 남는다. 연속·비연속 두 순차 자기 메모리에서 root2·일반 FD 종료 뒤에도 export FD/복제본이 page1/DMA1을 유지했고, 마지막 복제본 close 뒤 같은 page free1/unmap1을 확인했다(오류/누락0·각 trace60FD/export2FD 정리). Linux DMA-BUF/전체 target 반환·정산 권위는 false다. 실제 overlay 뒤 최종 소스는 마지막 관측 오류 거절 한 줄만 추가했고 해당 오류 주입은 LOCAL로 검증했다. 원래 OS Incomplete·32 bytecode·중앙 경로를 보존한다. 관련28파일 **1636 수집/1636 실행/1636 통과·신규98**·경고 총17회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1651 전후SHA 일치/기존1647 불변·전체0다. 제품657/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 실제 Linux DMA-BUF/exporter-peer·preexisting/pool/deferred 책임과 원래 target graph 완전성·owner 상실/경쟁/재시작을 확인해 적격 반환 출처를 닫는다. 같은 원래 S1/current/end/fence/완전 host FD-VMA→실제 공식 user GPU/raw/archive/headACK→기존 중앙 비영 정산/다중노드→같은 P2/P3/RC·고정 source 전수로 연결한다. 완료한 자기 RM export 실험을 반복하거나 oldGap/Unknown을 소급 해제하지 않는다.

## v0.665 이력 — P1-O3/R2: 새 backing의 DMA/contiguous 완료·전체 target 미완료

[설계](../../design/rm-page-DMA-lifecycle-v0665.md)/[증거](../../evidence/rm-page-DMA-lifecycle-v0665-2026-10-16.json). 이번 두 자기 변형의 exact page↔DMA/마지막 참조 반환은 완료했다. imported/exporter/preexisting/pool/deferred와 같은 original S1/실제 user grant/독립 반환·중앙 정산은 남는다. 원래 OS Incomplete·28 bytecode·중앙 경로 보존·전체 DMA/반환 권위 false다. 관련27파일 **1538 수집/1538 실행/1538 통과·신규191**·경고 총17회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1649 전후SHA 일치/기존1641 불변·전체0다. 제품657/Unknown180·Credit/예약 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** target의 imported/exported/preexisting/pool/deferred 참조와 exporter 책임을 실패/경쟁/재시작에서 검증하고, 같은 원래 S1/current/end/fence/완전 FD-VMA·실제 user GPU→기존 중앙 비영 정산/다중노드→같은P2/P3/RC·고정 source 전수로 연결한다. 완료한 자기 page/DMA 실험·OS/lock 진단을 반복하거나 부분 ALL/관측만으로 oldGap·Unknown을 소급 해제하지 않는다.

## v0.664 이력 — P1-O3/R2: shared page 양성 해제·전체 target 미완료

[설계](../../design/rm-shared-system-pages-v0664.md)/[증거](../../evidence/rm-shared-system-pages-v0664-2026-10-16.json). 같은 객체1은 첫 root 후 보존·마지막 shared root 후 양성 free1이다. OS 미완료/원래 Gap을 보존하며 이 component를 전체 반환으로 승격하지 않는다. 실제 shared page1→마지막 참조 뒤 free1·오류/누락0·원래 OS Incomplete 보존이다. 관련25파일 **1347 수집/1347 실행/1347 통과·신규100**·경고3종(8 shard 총17회)·실패/오류/skip0·collection/JUnit exact·source1646 전후SHA 일치/기존1641 불변·전체0다. 제품657/Unknown180·Credit/예약 보존·첫 배포판 미완료다.

다음 **P1-O3/R2:** target의 contiguous/import/export/preexisting/pool/deferred/DMA 지원 경계·같은 원래 signed S1/current/end/fence/완전 FD-VMA를 연결하고 실제 user GPU→기존 중앙 비영 정산/다중노드→같은P2/P3/RC·고정 source 전수를 수용한다. 부분 ALL fallback·host-heap-zero 새 gate·oldGap/Unknown 소급 해제0다.

## v0.663 이력 — P1-O3/R2: RW-lock 진단 완료·실제 GPU target/필수 반환

[실제/LOCAL 결과](../../design/rm-rwlock-positive-destruction-v0663.md)/[증거](../../evidence/rm-rwlock-positive-destruction-v0663-2026-10-16.json). 같은 RW-lock2의 양성 free2·원래 OSpending2 exact pointer 일치와 compiled kfree/vfree 경계 차이를 확인했다. 이 자기 진단을 idle/종료 대기로 반복하지 않는다. 다음은 실제 GPU target/shared/export/preexisting/pool/deferred/DMA·지원 build 관측 경계와 같은 user grant 전 capture/GPU/S1/raw/archive/headACK/current·독립 end/fence/완전 FD-VMA→기존 중앙 비영 정산/다중노드·같은P2/P3/RC·고정 source 전수다. lock 진단/부분 ALL을 전체 반환 권위로 승격하지 않는다. 관련904 수집/실행/통과/new79·전체0·제품657/Unknown180 보존·첫 배포판 미완료다.

## v0.662 이력 — P1-O3/R2: RW-lock 생성 경로 확인·typed 파괴 대조

[실제/LOCAL 결과](../../design/rm-lock-call-provenance-v0662.md)/[증거](../../evidence/rm-lock-call-provenance-v0662-2026-10-16.json). actual40 bytes×2의 `portSyncRwLockCreate→serverAllocClient` 경로를 확인했다. `os_alloc_rwlock`/`os_free_rwlock` normal ftrace 제공은 RO 확인했으나 attach/free 검증은 아니다. 다음은 public typed output과 같은 원래 block·free 진입/복귀, compiled inline/중복 callback/누락/경쟁/재시작이다. 부재를 잔존으로 단정하거나 lock/cache를 임의 제외하지 않는다. 관련825 수집/실행/통과/new80·전체0·제품657/Unknown180 보존·같은 user GPU/전체 shared/export/deferred/DMA/기존 비영 정산·다중노드→같은P2/P3/RC·첫 배포판 미완료다.

## v0.661 이력 — P1-O3/R2: 요청40 bytes×2·자원 귀속 미완료

[최신 실제/LOCAL 결과](../../design/rm-os-request-sizes-v0661.md)/[증거](../../evidence/rm-os-request-sizes-v0661-2026-10-16.json). 실제 잔여130/128/pending2의 공개 요청 크기40 bytes×2를 식별했다. 다음은 공개 호출 경계·정확한 vendor source/build의 독립 근거로 실제 block 종류·귀속을 연결하고 shared/export/preexisting/pool/deferred/DMA 완전성과 누락/경쟁/재시작을 검증하는 것이다. 크기만으로 cache 제외·누수 단정·새 host-heap-zero gate/부분 ALL fallback을 하지 않는다. 관련745 수집/실행/통과/new82·전체0·제품657/Unknown180 보존·같은 실제 user GPU/기존 중앙 비영 정산/다중노드→같은P2/P3/RC·첫 배포판은 미완료다.

## v0.660 이력 — P1-O3/R2: 종료 가설 대조 완료·자원 귀속 미완료

[최신 실제/LOCAL 결과](../../design/rm-shared-owner-exit-v0660.md)/[증거](../../evidence/rm-shared-owner-exit-v0660-2026-10-16.json). 자기 child 정상 exit0·원래 pidfd를 확인해도 동일 부모 map130/128/pending2가 유지됐다. 단순 종료 대기를 반복하지 않는다. 다음 구현/시험은 공개 allocator 인자·제한된 호출 맥락/source/build로 잔여 자원 종류·귀속을 식별하고, 주소 비출력/누락/ABA/실패/경쟁/재시작과 shared/export/deferred/DMA 완전성을 검증하는 것이다. 보조 cache 추정 제외나 host-heap-zero 새 gate는 금지한다. 관련663 수집/실행/통과/new60·전체0·제품657/Unknown180 보존·같은 실제 user GPU/기존 중앙 비영 정산/다중노드→같은P2/P3/RC·첫 배포판은 미완료다.

## v0.659 이력 — 공유 RM 수명·root 종료 뒤 잔여 관측

[계약·실제/로컬 경계](../../design/rm-shared-lifetime-boundary-v0659.md)/[증거](../../evidence/rm-shared-lifetime-boundary-v0659-2026-10-16.json). 기존 root624/UVM 기본 bytecode8개를 보존하고 명시적 RM OS-block 관측·자기 공유 sysmem probe를 구현했다. 정상 자기 FD 등록과 root/FD의 단회 정리를 시험했다. 실제 자기 root1/1 종료 뒤에도 마지막 FD close 후 OS block69/68·pending1이 남아 **Incomplete로 거절**했다(오류/누락0·자기 정리 완료). 잔여1의 GPU/보조 metadata 구분은 미입증이며 새 제품 반환 gate가 아니다. 최종 관련10파일 **686 수집/686 실행/686 통과·신규125**·경고2·실패/오류/skip0·collection/JUnit exact·source1636 전후SHA 일치/기존1630 SHA 불변·전체 회귀0이다. 후속 제품4 Ready/사용자 TLS·Unknown180/예약/Credit 차단 보존·제품source7b63306/image657 유지·실제 user GPU/물리 반환/비영 정산/RC·첫 배포판은 미완료다.

다음 필수 **P1-O3/R2:** 잔여 OS block의 정체와 target shared/export/deferred/DMA 완전성을 검증해 적격 반환 출처를 정한다. 보조 cache로 추정해 제외하거나 all-host-heap-zero를 새 release 조건으로 삼지 않는다. 같은 원래 user grant 전 capture/GPU/S1/raw/archive/headACK/current·독립 end/fence/host FD-VMA→기존 중앙 비영 정산→실제 다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 여정/복구→P3 장애/복구/runbook/RC·고정 source 전수로 이어간다. oldGap/Unknown 소급 해제·ALL 부분 목록 fallback·완료한657 공급 반복0이다.

## v0.658 이력 — runtime657 같은 설치 실제 공급·기동 수용

[계약·실제/로컬 경계](../../design/runtime-candidate-pilot-acceptance-v0658.md)/[증거](../../evidence/runtime-candidate-pilot-acceptance-v0658-2026-10-16.json). 제품 source7b63306/image657을 재빌드 없이 기존 승인 TLS→workstation1 import/ref-content→no-hostpath CPU smoke로 실제 공급하고, 같은 v0580 설치의 release-only CAS 갱신·Ready4/restart0·핵심 import15 SHA·공식 사용자 API TLS GET·멱등 재검증을 수용했다. 개발658은 설치자 allowlist/TEST만 변경한다. 임시 import4/smoke1은 원래 UID 정리 완료·이미지/원문 보존이다. 관련12파일 **423 수집/423 실행/423 통과·신규10**·경고2·실패/오류/skip0·collection/JUnit exact·source1632 전후SHA 일치/기존1630 SHA 불변·전체 회귀0이다. non-release Secret/PVC/DB UID·SQL001..062/lock/원본/동결·Unknown180/oldGap 유지·새 GPU/물리 반환/비영 정산/ARM 설치/P2 전체/RC 수용은 아니다. 첫 배포판 미완료다.

다음 필수 **P1-O3/R2:** 지원580의 적격 shared/export/deferred/DMA 전체 반환 출처·원래 end/fence/완전 host FD-VMA와 기존 ALL 호환 경계를 닫고, 같은 user grant 전 capture/GPU/S1/raw/archive/headACK/current→기존 중앙 비영 정산을 실제 수용한다. 다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 여정/복구→P3 장애/복구/runbook/RC·고정 source 전수로 이어간다. 완료한657 공급을 반복하거나 ACK/pin/Pod 종료로 과거 Gap·Unknown을 승격·해제하지 않는다.

## v0.657 이력 — offline runtime import closure·새 고정 소스 CPU 후보

[계약·로컬/실제 경계](../../design/release-runtime-import-closure-v0657.md)/[증거](../../evidence/release-runtime-import-closure-v0657-2026-10-16.json). 공식 fresh venv/image 설치 검증에서 실행·관측·복구 핵심 module15개를 실제 import하고 정확한 fresh 경로/원문 SHA를 같은 wheel의 단일 regular member와 대조하도록 구현했다. 누락/의존 오류·외부 shadow·변조/중복/symlink/크기 초과를 거절하며 기존 payload/lock/CLI 검사는 유지한다. 관련7파일 **179 수집/179 실행/179 통과·신규15**·경고2·실패/오류/skip0·collection/JUnit exact·source1632 전후SHA 일치/기존1627 SHA 불변·전체 회귀0이다. source7b63306에서 외부 다운로드 없는 wheel7·새 venv(개발 dependency bridge 명시)·offline AMD 후보657을 만들고 network=none/비특권/RO/no-host-mount에서 payload724·핵심 import15·CLI27/pip check를 수용했다. base/기존 archive 보존·클러스터 import/rollout/GPU/운영DB/35DB 접촉0이다. 실제 ARM·사용자 GPU·반환/정산·P2 동일 설치·RC 수용은 아니다. 제품 마지막 수용 b401f05/image616·SQL/lock/원본/동결/Unknown180/oldGap 유지·첫 배포판 미완료다.

다음 필수 **P1-O3/R2:** 지원580 대상의 shared/export/deferred/DMA·독립 end/fence/완전 host FD-VMA의 적격 반환 출처와 기존 ALL 호환 경계를 닫는다. 공식 같은 user grant 전 capture/S1·GPU/raw/archive/headACK/current→기존 중앙 비영 정산·다중노드 학습/추론·진척/ETA·중지/drain→같은 P2 공식 여정/복구→P3 runbook/RC·고정 source 전수다. 새 offline 후보나 import 성공을 GPU 권위로 승격하거나 oldGap/Unknown을 소급 해제하지 않는다. 이 후보의 target 공급/ARM 설치와 실제 수용은 별도 현재성·영향 검증이 필요하다.

## v0.656 이력 — 공식 예약 전 target 관측 호환성 검사

[계약·실제/로컬 경계](../../design/target-driver-before-reserve-v0656.md)/[증거](../../evidence/target-driver-before-reserve-v0656-2026-10-16.json). 공식 native 준비에서 opt-in target 관측의 읽기 전용 kernel/module 호환 검사를 기존 bootstrap ready·중앙 예약 앞으로 연결했다. 기존 exact context/compiled/loaded 검사와 packet SHA를 재사용하며, 뒤의 NVML ALL 및 원래 capture/Ready/grant 검사는 유지한다. 실제 기존 RO Spark helper에서 v1/v2 module SHA/build-id/srcversion·UVM 버전 일치를 확인했다. GPU FD/BPF/Pod/mount/RBAC/OS/제품/DB 효과0이며 실제 capture·ALL·user GPU/S1/반환/정산 수용은 아니다. 관련9파일 **277 수집/277 실행/277 통과·신규22**·경고2·실패/오류/skip0·collection/JUnit exact·source1631 전후SHA 일치/기존1625 SHA 불변·전체 회귀0이다. 예비94pass·초기 import 실패는 최종과 분리·원문 보존했다. 제품 b401f05/image616·35DB/SQL/lock/원본/동결/Unknown180/oldGap 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 지원580의 대상 shared/export/deferred/DMA·독립 end/fence/완전 host FD-VMA의 적격 반환 출처와 기존 ALL 호환 경계를 닫는다. 공식 같은 user grant 전 capture/S1·GPU/raw/archive/headACK/current→기존 중앙 비영 정산·다중노드 학습/추론·진척/ETA·중지/drain→같은 P2 공식 여정/복구→P3 runbook/RC·고정 source 전체 회귀다. 호환 metadata·pin·계획 정리·부분 목록을 반환 권위로 승격하거나 oldGap/Unknown을 소급 해제하지 않는다.

## v0.655 이력 — 원래 pin 계획 정리·owner 상실 뒤 새 이벤트 실제 검증

[계약·실제/로컬 경계](../../design/original-pin-planned-retirement-v0655.md)/[증거](../../evidence/original-pin-planned-retirement-v0655-2026-10-16.json). 원래 signed S1의 명시적 관측 종료와 현재 delete/Owned를 요구하는 Known pin 정리 profile을 구현했다(LOCAL). 기존 writer lock/read-only 원문과 no-replace rename을 재사용해 inode 대조·부분/철회/경쟁 보존·기본 read 동작을 유지한다. ACTUAL component는 원래 pin26개 보존→원래 pidfd로 FD owner 종료 확인→그 뒤 새 자기 RM3/빈UVM2 생성·종료의 원래 map counter 3/3/3/3·2/2/2/2, 오류0을 독립 검증했다. Known26 정리·자기 FD close·임시 Pod 원래 UID 정리 후 RO helper에서 original/quarantine52 이름 부재·기존 mount 보존을 확인했다. 실제 user S1/중앙 delete·GPU 계산·deferred/전체 반환·정산 수용은 아니다. 관련6파일 **187 수집/187 실행/187 통과·신규23**·경고 shard별2(총6회/2종)·실패/오류/skip0·collection/JUnit exact·source1629 전후SHA 일치/기존1625 SHA 불변·전체 회귀0이다. 제품 b401f05/image616·35DB/SQL/lock/원본/동결/Unknown180/oldGap 보존·첫 배포판 미완료다.

다음 **P1-O3/R2:** 이 실제 kernel 객체 수명을 공식 user grant 전 capture/S1·동일 GPU 실행·raw/archive/headACK/current에 연결한다. 기존 ALL/first-driver gate와 shared/export/deferred/DMA·독립 end/fence/완전 host FD-VMA의 적격 반환→기존 중앙 비영 정산을 수용한다. 이어 다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 여정/복구→P3 runbook/RC·고정 source 전체 회귀다. pin 존재/계획된 정리나 새 source로 과거 Gap·Unknown을 승격/해제하지 않는다.

## v0.654 이력 — 새 boot 전용 bpffs 실제 설치·원래 출력 보존

[계약·실제/로컬 경계](../../design/boot-scoped-link-mount-v0654.md)/[증거](../../evidence/boot-scoped-link-mount-v0654-2026-10-16.json). 새 boot에서 과거 전용 bpffs가 소실되고 원래 ext4 경로만 남은 것을 확인했다. 기존 stdlib 설치기에 boot UUID로 고정한 opt-in v3 출력만 추가해 과거 출력·같은 boot의 부분/Unknown 이름을 보존했다. 같은 승인 hostPID/Unconfined/CHROOT·PTRACE·ADMIN/RO host root/RW platform-parent 조합으로 Spark 새 전용 mount1/private child를 실제 설치·새 process check·원래 UID의 임시 Pod/ConfigMap 정리·기존 RO helper readback까지 수용했다. 설치 receiver/check exit0·mount6363/private4965892·과거 경로 불변이며 임시 wrapper 실패는 원문 보존·CREATE/mount 재전송0으로 분리했다. 관련6파일 **181 수집/181 실행/181 통과·신규23**·경고2/실패·오류·skip0·collection/JUnit exact·source1627 전후SHA 일치/기존1624 SHA 불변·전체0이다. 실제 BPF pin/owner 상실 연속성/GPU 반환·정산은 아직 아니다. 제품 b401f05/image616·35DB/SQL/lock/원본/동결/Unknown180/oldGap 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 원래 새 boot receipt를 기존 pin port/builder에 공급하고 알려진 객체·명시적 관측 종료의 정리와 실제 pin→FD owner 상실→**그 뒤 새 RM/빈 UVM 생성·종료** 양성 대조를 검증한다. 같은 boot mount 재설치·옛 receipt 채택·pin 존재/누락0만으로 연속성 승격0이다. 이어 실제 user GPU/기존 중앙 비영 정산·다중노드→같은 설치 P2 공식 여정/복구→P3 runbook/RC·고정 source 전수다.

## v0.653 이력 — 원래 signed S1·현재 권한의 보존 capture 읽기

[계약·CLI·경계](../../design/original-capture-read-recovery-v0653.md)/[증거](../../evidence/original-capture-read-recovery-v0653-2026-10-16.json). 원래 signed bootstrap/S1·독점 writer.lock·read-only DB를 재사용해 보존 receipt를 읽는 공식 Python/CLI를 구현했다(LOCAL). 자격 읽기 전 managed GPU/worker/origin/ref·완전 Pins/Ready를 검사하고 매 kernel I/O 전후 원래 신원과 현재 중앙 Owned 권한을 재검사한다. 키·binary·bundle 재구성/새 observer·source·fact·회계기·pin 삭제0·출력의 연속성/반환/정산/실행 권위 false다. 관련6파일 **212 수집/212 실행/212 통과·신규31**, 경고2·실패/오류/skip0·collection/JUnit exact·source1626 전후SHA 일치/기존1623 SHA 불변·전체0이다. 새 /tmp PG만·35DB/SQL/lock/원본/동결/oldGap/Unknown180 보존이다. ACTUAL은 SSH/cluster RO 사전조회뿐이며 Spark 새boot/7.0-1019/580.178/RKE2 active·Node3 Ready·기존 bpffs를 확인했다. host/RBAC/mount/OS/배포/운영 DB 변경0·제품 b401f05/image616 유지·첫 배포판 미완료다.

다음 **P1-O3/R2:** 실제 private 목적지/helper/권한·쓰기 영향을 기존 승인과 대조한 뒤 원래 객체 pin·owner 상실 **후 새 RM/빈 UVM 생성·종료**로 수명/연속성을 검증한다. 적격 terminal의 알려진 pin 정리·전향적 독립 복구 fact와 같은 실제 user GPU/기존 중앙 비영 정산→다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수는 남는다.

## v0.652 이력 — 원래 S1 pin 이력·관측 스레드·grant 전 준비 연결

[계약·구현·경계](../../design/target-trace-durable-ready-v0652.md)/[증거](../../evidence/target-trace-durable-ready-v0652-2026-10-16.json). 기존 공식 runtime의 관측 profile+원래 root pin 목적지를 재사용해 Start(pins필수)→PinIntent→완전 Pins→Ready(hash)→기존 attempt/claim/grant/Open을 연결했다(LOCAL). 순수 object 계약을 공유하고 caller의 원래 lock/현재 권한 검사를 fixed actor 작업의 rendezvous로 수행·actor에 callback/journal/권한 잠금을 보내지 않는다. 권한 검사 밖 취소도 caller finally의 명시적 신호로 같은 worker 정리를 기다린다. 부분 pin/append 응답 유실·철회·취소는 같은 원래 이력/Unknown을 보존·재pin/재채택/새 actor·grant 거절이다. 기존 기록 생략 shape·원장/Credit/ALL/end/fence 경계를 유지한다. source1624·관련11파일 **331 수집/331 실행/331 통과·신규41**·경고2/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/기존1614 SHA 불변·전체0다. 실제 pin/owner 상실 연속성·물리 반환/정산 수용은 아니다. 실행 클러스터/노드·실제 GPU/운영 DB 접근·배포0이다.

다음 **P1-O3/R2:** 원래 read-only bootstrap/S1 lock·현재 권한으로 보존 receipt 소비/owner 상실 복구와 알려진 적격 terminal 정리를 구현·시험한다. fresh 대상/bpffs/승인 영향 대조 후 실제 pin·원래 FD owner 상실 수명을 검증한다. 동일 실제 user GPU/S1/raw/archive/headACK/current·shared/export/deferred/DMA·독립 end/fence/완전 host FD-VMA→기존 중앙 비영 정산·다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수는 남는다. 제품 b401f05/image616·35DB/Unknown180/oldGap 보존·첫 배포판 미완료·v651 이하는 이력이다.

## v0.651 이력 — 원래 관측 객체 pin 보존·읽기 전용 복구 포트

[계약·구현·경계](../../design/original-trace-pin-custody-v0651.md)/[증거](../../evidence/original-trace-pin-custody-v0651-2026-10-16.json). 기존 private bpffs pin IO를 재사용해 원래 RM/UVM map/program/link22개(v1)/26개(deferred v2)의 닫힌 보존·복구 포트를 구현했다. exact boot/namespace/inode/object·누락0·현재 권한을 I/O 전후 검사하고 map은 readonly로 열어 count만 읽는다. 부분/응답 유실 재시도·재채택/주소 출력/새 observer·source·key·회계기0다. 공식 startup/actor/S1 intent·완전 receipt→Ready/grant 통합과 실제 pin/owner 상실 연속성·GPU 반환/정산은 아직 아니다. LOCAL source1621·관련8파일 **424 수집/424 실행/424 통과·신규69**·경고2/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/기존1618 SHA 불변·전체0이다. 기존 production1개 보정+production/test2개 추가·실제 pin/cluster/DB/GPU 효과0·별도 SSH 환경 RO 확인만 수행했다.

다음 **P1-O3/R2:** 원래 S1의 grant 전 pin intent→완전 receipt→Ready와 원래 전용 actor·읽기 전용 복구 소비/알려진 적격 종료 정리를 연결·시험한다. fresh 대상/bpffs/권한·영향 대조 후 실제 pin/owner 상실 수명을 검증한다. 원래 Gap·ALL/end/fence/완전 host FD-VMA를 유지하고 동일 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 정산·다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수로 진행한다. 제품 b401f05/image616·35DB/Unknown180 보존·첫 배포판 미완료·v650 이하는 이력이다.

## v0.650 이력 — 별도 PID target 생성·종료 실제 대조·불필요한 변경 배제

[실제/LOCAL 경계·다음](../../design/target-cross-process-observation-v0650.md)/[증거](../../evidence/target-cross-process-observation-v0650-2026-10-16.json). 기존 승인 helper의 같은10hook/36FD에서 observer/actor와 다른 CPU19 자식 PID가 자기 RM3/빈UVM2를 생성·종료했고, 살아 있을 때 생성3/2·종료0→종료 후3/2 일치·오류/누락0·FD36 정리/child exit0를 확인했다. create의 perf TID 배치를 사용자 BPF selector로 오인한 초기 판단은 kernel 소스/actual로 정정·제품 코드/권한 변경0이다. 실제 user GPU 계산/원래 pilot S1·전체 shared/deferred/DMA 반환/중앙 정산·owner 상실 수용은 아니다. LOCAL source1619·관련5파일 **309 수집/309 실행/309 통과·신규24**·경고2/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/기존1617 SHA 불변·전체0이다. TEST interpreter1개 확장+새 시험1개이며 실제/합성을 합산하지 않는다. 후속 Rancher Ready4·원래DB Ready·Longhorn6에 WS1/Spark RW각1/degraded 유지·배포/DB/Unknown 변경0이다.

다음 **P1-O3/R2:** 생성 hook 배치의 추측 수정 대신 원래 kernel capture 수명의 내구화·fact commit 전 owner 상실의 적격 독립 반환/복구다. 기존 S1/current·원래 Gap·ALL/end/fence/전체 host FD-VMA를 보존한다. 같은 실제 user grant 전 capture→GPU/S1/raw/archive/headACK/current·target shared/export/deferred/DMA→기존 비영 정산/다중노드 학습·추론·진척/ETA·중지/drain→같은 설치 P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수는 남는다. 35DB/Unknown180 보존·첫 배포판 미완료·v649 이하는 이력이다.

## v0.649 이력 — owner 상실 뒤 commit된 release 원문만 복구

[계약·구현·복구 입력](../../design/runtime-release-raw-recovery-v0649.md)/[증거](../../evidence/runtime-release-raw-recovery-v0649-2026-10-16.json). 원래 owner 상실 뒤 이미 signed S1에 commit된 deadline/fence/physical fact만 같은 release outbox로 복구한다. 기존 allocation recovery의 read-only bootstrap/S1·writer lock을 공유하고, 자격 읽기 전 원래 source.json·FIRST initializer SHA·등록/session/목적지를 검사한다. 기존 현재 등록·lookup-before-retry·ACK/quarantine과 모든 remote I/O 전후 원래 신원 검사를 재사용한다. 새 fact/time/source/key/owner·물리 권위·회계기0이며 fact 전 owner 상실/Gap의 적격 복구는 미완료다. LOCAL source1618·관련11파일 **429 수집/429 실행/429 통과·신규36**·경고3/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/이전1615 SHA 불변이다. 새 /tmp PG/API·CLI·경쟁/재시작을 검증했으며 GPU/kernel/end 긍정은 TEST·실제 cluster/host/GPU/제품 배포·실제 DB 접속/새 실제 수용0·전체 프로젝트 수집/실행0이다.

다음 **P1-O3/R2:** fact commit 전 owner 상실의 적격 독립 반환/복구, target shared/export/deferred/DMA·원래 end/fence/전체 host FD-VMA와 같은 실제 user grant 전 capture→GPU/S1/raw/archive/headACK/current 수용이다. 기존 중앙 비영 정산·다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 offline/TLS/분리 역할/API·CLI·worker/복구→P3 runbook/RC·고정 source 전수다. 35DB/Unknown180/oldGap 보존·첫 배포판 미완료·v648 이하는 이력이다.

## v0.648 이력 — grant 전 capture 시작·준비의 내구 이력

[계약·구현·잔여](../../design/target-driver-durable-capture-v0648.md)/[증거](../../evidence/target-driver-durable-capture-v0648-2026-10-16.json). 기존 member signed S1에 Start(관측 FD 이전)/Ready(원래 probe 준비 이후)를 기록하고 profile·creator/GPUMap/device/cgroup·prefix·zero-miss descriptor를 고정했다. 기존 allocator의 claim/attempt·native grant·Open 전에 같은 살아 있는 capture/현재 probe coverage·전후 현재성을 재검사한다. 첫 raw 전 두 메모리 slot 상실도 signed Start로 검출해 재생성·새 grant·Close·physical 승격을 거절한다. Start/Ready는 연속성/반환 권위가 아니며 whole-owner 적격 복구는 미완료다. 기존 Open/Close 원문 복구·과거 replay shape·v647 종료 순서/ALL/end/fence·중앙 usage/release/원장/Credit을 유지한다. S1 kind2개 확장 외 서버 API/SQL/중앙 release wire·새 key/회계기0다. LOCAL source1616·관련21파일 **666 수집/실행/통과·신규40**·경고3/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/이전1609 SHA 불변·전체0다. 실제 cluster/host/GPU/제품 배포·실제 DB 접속/새 실제 수용0이다.

다음 **P1-O3/R2:** whole-owner 상실 뒤 원래 Gap을 보존한 적격 독립 반환/복구, target shared/export/deferred/DMA·원래 end/fence/전체 host FD-VMA와 같은 실제 user grant 전 capture→GPU/S1/raw/archive/headACK/current 수용이다. 기존 중앙 비영 정산/다중노드 학습·추론·진척/ETA·중지/drain→같은P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수다. 35DB/Unknown180/oldGap 보존·첫 배포판 미완료·v647 이하는 이력이다.

## v0.647 이력 — 완료 raw를 먼저 보존한 뒤 새 불변 Close

[계약·구현·잔여](../../design/target-driver-prospective-close-v0647.md)/[증거](../../evidence/target-driver-prospective-close-v0647-2026-10-16.json). 기존 producer가 원래 live/명시적 retired end를 재검사하며 완료 nonterminal을 먼저 보존한다. 미완료면 Open·원래 시각·claim·같은 actor/outbox를 유지하고 Close를 기록하지 않는다. 완료 뒤 현재 권한/slot을 재검사해 새 불변 Close→같은 counter의 terminal을 기록한다. 기존 Close/응답 유실은 원문·시각 그대로 복구한다. physical interlock은 완료 raw의 Close 이전/terminal의 이후 순서를 요구하며 early planned end·늦은 완료를 반환 권위로 승격하지 않는다. 기존 ALL/end/fence·중앙 usage/release·원장/Credit/SQL/wire는 유지한다. LOCAL source1615·관련15파일 **473 수집/실행/통과·신규25**(새 파일24+기존 parameter1)·경고3/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/이전1609 SHA 불변·전체0다. 실제 cluster/host/GPU/제품 배포·실제 DB 접속/새 실제 수용0이다.

다음 **P1-O3/R2:** grant 이전 durable capture 시작/연속성·전체 owner 상실 복구, target shared/export/deferred/DMA·원래 end/fence/전체 host FD-VMA 적격 독립 반환이다. 같은 실제 user GPU/S1/raw/archive/headACK/current→기존 비영 정산/다중노드 학습·추론·진척/ETA·중지/drain→같은P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수다. 35DB/Unknown180/oldGap 보존·첫 배포판 미완료·v646 이하는 이력이다.

## v0.646 이력 — 원래 end 후 관측 유지·반환 모순 거절

[계약·구현·잔여](../../design/target-driver-post-end-v0646.md)/[증거](../../evidence/target-driver-post-end-v0646-2026-10-16.json). 기존 issuer의 signed Close/원래 end 검사를 먼저 처리하고 미완료 RM/UVM/deferred 관측은 같은 actor에 유지한다. 기존 live-end 또는 명시적 retired-end로 종료 후 현재성을 검사하며 path 부재 fallback/재채택0다. controller lock은 원래 metadata→journal로 맞추고 fork는 lock 전에 거절한다. 기존 physical 경로는 관측의 pending/failed/논리 end만 있음/slot 유실 및 signed 이력과 두 slot 동시 유실을 거절한다. 동일 완료 raw가 Close 이전에 있어야 하며 늦은 완료를 이전 반환시각으로 소급하지 않는다. 이는 deny-only 검사이며 ALL/end/fence·중앙 회계 조건을 대체하지 않는다. LOCAL source1614·관련13파일 **407 수집/실행/통과·신규29**·경고3/실패·오류·skip0·collection/JUnit exact·전후SHA 일치/이전1608 SHA 불변·전체0다. 실제 cluster/GPU/DB 접속·제품 배포0·과거 actual 재합산0다.

다음 **P1-O3/R2:** 완료 관측과 원래 불변 allocation end 시각의 전향적 연결·grant 이전 durable capture 시작/연속성·전체 owner 상실 복구와 target shared/export/deferred/DMA·원래 end/fence/전체 host FD-VMA 적격 독립 반환이다. 관측 raw 첫 commit 전 전체 metadata 유실까지 해결했다고 주장하지 않는다. 같은 실제 user GPU/S1/raw/archive/headACK/current→기존 비영 정산/다중노드·진척/ETA·중지/drain→같은P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수다. 35DB/Unknown180/oldGap 보존·첫 배포판 미완료·v645 이하는 이력이다.

## v0.645 이력 — 지원 UVM 관측 진척·실제 user/적격 독립 반환은 남음

[계약·구현·경계](../../design/target-uvm-deferred-lifecycle-v0645.md)/[증거](../../evidence/target-uvm-deferred-lifecycle-v0645-2026-10-16.json). 명시적 closed v2로 UVM create/destroy/deferred 수명을 기존 원래 actor·signed S1/startup에 연결했다(LOCAL). durable terminal 뒤 과거 멱등 값의 재관측도 조회 전에 거절한다. 기본 v1/필드 생략·원래 권한/lock·claim·중앙 회계는 유지한다. actual helper RM3/UVM2·retired2·deferred0·10hook 누락0·metadata pool2/조회16/36FD 정리다. 실제 deferred 분기/사용자 GPU/원래 pilot S1/전체 shared·export·DMA 반환/중앙 정산 수용은 아니다. 최종 source1613·관련21파일 **1022 수집/실행/통과·net 신규99**·경고3/실패·오류·skip0·collection/JUnit exact·전후SHA 일치·이전1600 SHA 불변·전체0다.

다음 **P1-O3/R2:** 지원 target shared/export/deferred/DMA 완전성·원래 end/fence/완전 host FD-VMA의 적격 독립 반환과 동일 실제 user grant 전 capture→GPU/S1/raw/archive/headACK/current 수용이다. 기존580 ALL/first-driver gate를 생략하지 않는다. 이어 기존 비영 정산/다중노드 학습·추론·진척/ETA·중지/drain→같은P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수다. 첫 배포판 미완료·35DB/Unknown180/oldGap 보존·v644 이하는 이력이다.

## v0.644 이력 — 공식 grant 전 공급·동일 실제 user/독립 반환 수용 다음

[계약·구현·검증](../../design/target-driver-official-startup-v0644.md)/[증거](../../evidence/target-driver-official-startup-v0644-2026-10-16.json). 명시적 설치 profile→같은 현재 member/bound 선언→deadline/capture/grant/Open/S1과 기존 control의 관측/논리 종료를 연결했다(LOCAL). 원래 FD 전용 thread를 metadata worker 교체와 분리해 actual helper RM3/UVM2·pool2/조회16·누락0/30FD 정리를 확인했다. 전체 사용자 GPU/원래 pilot S1/물리 반환·정산 수용은 아니다. 최종 관련1330 수집/실행/통과·신규33·경고3·전체0다.

다음 **P1-O3/R2:** 동일 실제 user 수명의 grant 이전 capture→GPU 실행→기존 S1/raw/archive/headACK/current와 target shared/export/kernel deferred·DMA/원래 end-fence/완전 host FD-VMA의 적격 독립 반환을 수용한다. 기존580 ALL/first-driver gate를 건너뛰지 않는다. 이어 기존 비영 정산/다중노드 학습·추론·진척/ETA·중지/drain→같은P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수다. metadata restart 때 새 capture 재채택/별도 회계/oldGap·Unknown180 해제0·35DB/보호자료 보존·첫 배포판 미완료·v643 이하는 이력이다.

## v0.643 이력 — 원래 target/S1 LOCAL 연결·공식 실제 사용자 수명 다음

[계약·구현·실패/경쟁/재시작](../../design/target-driver-lifecycle-s1-v0643.md)/[증거](../../evidence/target-driver-lifecycle-s1-v0643-2026-10-16.json). 원래 creator/GPUMap/cgroup subtree·grant 전 S1 head를 고정한 다중 RM 후보/UVM 관측을 기존 signed kind에 연결했다(LOCAL). actual은 기존 helper 자기 RM3/UVM2·다른 CPU/thread·오류/여덟 hook 누락0·자기30FD 정리이며 사용자 GPU/전체 반환/원래 pilot S1/정산 수용은 아니다. 관련17파일1014 수집/실행/통과/new142·source1608/이전1599 SHA 불변·전체0다. offline cache env 누락의 첫995pass/19setup error는 별도 보존·같은 source 전부 재실행·검사 완화0다.

다음 **P1-O3/R2:** provider를 공식 offline/원래 startup의 grant 이전에 공급하고 동일 실제 user group/GPU/S1/raw/archive/headACK/current를 검증한다. 원래 main-thread FD custody를 보존하고 임의 metadata worker 재채택을 허용하지 않는다. shared/export/kernel deferred·DMA·독립 end/fence/완전 host FD-VMA의 적격 반환→기존 중앙 비영 정산/다중노드·진척/ETA/중지/drain→같은P2 공식 사용자 여정·복구→P3 runbook/RC·고정 source 전수다. 논리 종료/candidate count를 전체 GPU 반환으로 승격하지 않는다. 제품616·35DB/Unknown180/oldGap 보존·첫 배포판 미완료·v642 이하는 이력이다.

## v0.642 이력 — RM root block 실제 연결·전체 사용자 범위 다음

[계약·구현·시험](../../design/rm-root-class-lifecycle-v0642.md)/[증거](../../evidence/rm-root-class-lifecycle-v0642-2026-10-16.json). exact build의 필수624-byte allocation과 생성 구간 유일성으로 자기 root만 선택·동일 free1/1·create1/1·오류/누락0·다른 CPU/thread·FD 정리를 실제 수용했다. 공유 backend의 UVM actual 회귀도 성공·protected hook/private layout/새 권위·회계기0이다. 관련9파일640 수집/실행/통과/new88·source1603/기존1600 SHA 불변·전체0·35DB/Unknown 보존이다.

다음 **P1-O3/R2:** 이 단일 root 진단을 전체 반환으로 승격하지 말고 원래 실행의 RM roots/UVM 전체 target·shared/export·지연 정리를 생성 때부터 기존 original owner/GPUMap·signed S1·kernel/pidfd/cgroup·완전 host FD/VMA에 연결한다. 실패/경쟁/재시작/current→실제P1 GPU/NRI/raw/archive/headACK·적격 반환·기존 비영 정산/다중노드→같은P2 공식 사용자 여정/설치·복구→P3 runbook/RC·고정 source 전수다. 실제 사용자 GPU/정산·첫 배포판 미완료·과거 Gap/Unknown180 소급 해제0다. v641 이하는 이력이다.

## v0.641 현재 — 정확한 UVM 객체·다른 CPU/thread 파괴 실제 성공·관련552pass

[구현·실제/로컬 구분·다음](../../design/uvm-object-lifecycle-v0641.md)/[증거](../../evidence/uvm-object-lifecycle-v0641-2026-10-16.json). 공개 ABI의 성공한 create output으로 자기 새 UVM 객체만 선택하고 다른 thread의 정확한 destroy 진입·복귀를 연결했다. 최종 같은 소스 actual은 빈 VA1개·create1/1/destroy1/1·CPU0 anchor/CPU19 close·오류0·네 hook의 kernel/BPF missed0·own FD 정리다. 초기 per-CPU 중복 BPF19오류는 거절·별도 보존 후 함수당 단일 global event/link로 보정했다. 새 source/key/회계기·notrace 우회는 없다.

최종8파일 **552 수집/실행/통과·신규78**, collection/JUnit exact·source1601/기존1599 SHA 불변·전체 회귀0다. 원래 thread/boot/namespace/driver/current·device·CPU/link 신원과 누락을 검사하고 start 중단/늦은 worker·timeout에도 같은 FD를 재차 닫지 않는다. 실제 ARM/로컬 공개 UAPI assertion13개씩은 pytest 수에 더하지 않는다. 기존 helper 승인 범위·자기 일회용 thread affinity만 사용·신규 CAP/RBAC/host 파일/배포/DB·Unknown/원장 변경0이며 Rancher4/원래 DB Pod Ready/volume6 양 node RW각1·degraded 유지다.

**아직 실제 사용자 GPU·RM 전체 반환·kernel deferred 분기·original S1/중앙 정산 수용은 아니다.** 다음 P1-O3/R2는 이 UVM 관측의 original owner/target·기존 S1 연결과 지원 OS allocation/free/worker 경계의 RM root/전체 자원·지연 정리 증거를 닫고 현재성·실패/경쟁/재시작을 검증하는 것이다. 기존 kernel/pidfd/cgroup·전체 host FD/VMA 결합→실제 P1 GPU/기존 비영 정산·다중 노드→같은 P2/P3/RC·고정 source 전수다. UVM 하나/control/wrapper return을 전체 반환으로 승격하거나 oldGap/Unknown180을 소급 해제하지 않는다. 첫 배포판 미완료다.

## v0.640 이력 — 실제 kernel control·NVIDIA notrace 거절·관련474pass

[구현·실제 반례·다음](../../design/rm-cleanup-probe-policy-v0640.md)/[증거](../../evidence/rm-cleanup-probe-policy-v0640-2026-10-16.json). 자기 main thread·고정 함수의 bounded BPF/perf callback 진단과 부분 실패/권한 상실 시 own FD 정리를 구현했다. 최신 소스 실제 kernel control은 진입1/복귀1/depth0/error0·정리 성공이다. 그러나 **NVIDIA destructor 수용은 아니다**. core 함수는 현재 notrace 보호/ftrace 비노출로 EINVAL이며 kernel/wrapper 대조군 생성은 성공했다. 보호 설정/주소·offset 우회 없이 현재 config SHA·whitelist 사전검사로 GPU FD/root 생성 전에 거절한다.

최종7파일 **474 수집/실행/통과·신규85**, collection/JUnit exact·source1599/기존1597 SHA 불변·전체 회귀0다. 기존 승인 helper/권한만 사용·새 CAP/RBAC/host 파일/제품 배포·DB/Unknown/원장 변경0이다. 후속 Rancher4/원래 DB Pod Ready/volume6 양 node RW각1 유지·desired3/actual2 degraded는 남는다. 직전 답변의 OS 재확인 요청과 달리 새boot/스케줄링 복구는 이미 수용된 이력이다.

다음 **P1-O3/R2:** 보호된 core probe 재시도/추가 OS 교체를 반복하지 않고 지원 OS allocator/worker·UVM 경계와 원래 target RM root/지연 정리의 전향적 연결을 정확한 source/ABI·실제 관측으로 검증한다. 기존 kernel/pidfd/cgroup·전체 host FD/VMA와 결합하는 적격 독립 반환/실패·경쟁·재시작→실제 P1 GPU/기존 비영 정산·다중 노드→같은 P2/P3/RC·고정 source 전수다. control/wrapper return·FD 누락을 물리 반환으로 승격하거나 oldGap/Unknown180을 소급 해제하지 않는다. 첫 배포판 미완료다.

## v0.639 이력 — 원래 RM/S1 관측·조회 경합 보정·반환 승격 거절

[구현·실제 반례·다음](../../design/original-rm-observation-v0639.md)/[증거](../../evidence/original-rm-observation-v0639-2026-10-16.json). RM component를 공유 agent 구현으로 옮기고 원래 creator/GPUMap/current·source inode/SHA에 묶어 기존 signed S1 `GPUDriverObservation`에 기록한다. content 멱등·불변 replay·현재 권한/claim 재검사·닫힌 driver의 기존 raw 읽기와 새 관측을 구분한다. 동시 조회의 GPU metadata FD와 idle 검사가 겹치는 경합을 같은 owner RLock으로 보정했다. **이 연결은 LOCAL이며 actual original-owner/S1·중앙 archive/headACK 수용은 아직 아니다.**

실제 Device class 진단은 목록/자기 PID 검사에서 거절됐고, 공개 handler가 해당 class를 Device iterator로 연결하지 않음을 확인했다. 별도로 명시한 지원 Subdevice 조회는 client7/비영 memory row3·자기 session 정리 성공·Rancher4/원래DB Ready/volume6 RW각2 유지다. 이를 전역 완전성·물리 반환으로 확대하지 않고, RM의 공식 실행/preflight/release-source·quiescence와 ALL/v1 선언 laundering을 거절한다. 미배포 physical 승격 prototype은 폐기·private 보존·기존 반환/원장/Credit/Unknown 해제0이다.

관련10파일 **355 수집/실행/통과·신규61**, source1597/기존1584 SHA 불변·명시9보정+새4·collection/JUnit exact·새 /tmp PG만·35DB/SQL/lock/원본/동결 보존·전체0다. 예비/폐기 prototype 통과는 최종에 합산하지 않았다. 다음 **P1-O3/R2**는 기존 kernel/pidfd/cgroup·완전 FD/VMA와 vendor 지연 client 정리의 **대상 allocation 수명**을 닫는 적격 독립 증거/실제 검증이다. 관련 없는 모든 kernel client 부재·전역 GPU free를 새 조건으로 강제하지 않는다. 이어 실제P1 GPU/기존 비영 정산/다중노드→같은P2/P3/RC·고정 source 전수·첫 배포판 미완료다.

## v0.638 이력 — Spark580 RM 관측 후보 실제 성공·관련140pass

[계약·실제 관측·잔여](../../design/spark-rm-client-probe-v0638.md)/[증거](../../evidence/spark-rm-client-probe-v0638-2026-10-16.json). 공식580.178.04 RM ABI의 별도 진단 profile을 구현하고 같은 새boot GB10에서 사용자 client7개/비영 memory row3개·own metadata session 정리 성공을 확인했다. internal/kernel client는 제외되므로 전역 GPU 무활동·반환/fence/기존 ALL inventory로 승격하지 않는다. 기존 root/hostPID·RO helper와 정상 GPU FD만 사용·새 CAP/RBAC/mount/상주 observer·회계기0이다.

관련4파일 **140 수집/실행/통과·신규40**, collection/JUnit exact·source1593/기존1591 SHA 불변·전체0·새 /tmp PG만 사용·35DB 보존이다. 초기102pass/38setup error 두 실행은 private runner의 umask077 상속으로 기존 rootfs0755가0700이 된 문제였다. 기존 fixture만077 실패/022 성공 재현 후 시험 자식만022로 지정·보안/제품/기존 TEST 변경0·예비/분리 통과 중복 합산0이다. 로컬/실제ARM ABI assertion24개씩은 pytest에 더하지 않는다. 후속 volume6 RW각2/Rancher4/원래DB Ready·목표3의 degraded 유지다.

다음 **P1-O3/R2**는 명시적 RM profile→retained-original kernel/current·기존 독립 release-source 통합과 실패/경쟁/재시작·새boot 전향적 source 신원 검증이다. 아직 물리 반환/실제 사용자 GPU/기존 비영 정산/멀티노드 수용은 미완료·oldGap/Unknown180 보존이다. 이어 같은 설치 P2 공식 API/CLI/worker·offline/TLS/분리 역할/복구→P3 runbook/RC·고정 source 전수다. 추가 OS 강제교체·선택 확대 없이 첫 배포판은 아직 미완료다.

## v0.637 이력 — 단회 스케줄링 원복·양 노드 RW 복구·관련93pass

[계약·실제 복구·잔여](../../design/spark-scheduling-storage-recovery-v0637.md)/[증거](../../evidence/spark-scheduling-storage-recovery-v0637-2026-10-16.json). 기존 승인 Spark 유지보수에서 새boot/Ready·현재 권한·대기/active GPU0·원래 spec을 재검사하고 server dry-run/불변 intent/UID·RV·boot·old-value CAS로 unschedulable만 true→false 원복했다. controller의 instance-manager running→WO→**volume6 모두 WS1/Spark RW각1 복구·후속 GET 유지**를 확인했다. 목표3/실제2로 degraded는 기존대로 남으며 HA/RPO-RTO 수용은 아니다. Longhorn 설정/수동 replica/DB/회계/Unknown 변경0이다.

false 생략·표준 taint timeAdded 처리를 순수 저장소 계약으로 추가·기존 custom taint/spec/Ready/신원/현재성·no-resend 유지다. 관련3파일 **93 수집/실행/통과·신규32**, collection/JUnit exact·source1591/기존1589 SHA 불변·전체0·35DB 보존이다. actual retained patch/응답/GET 대조는 추가 PATCH0이며 새CLI 실행/물리 권위가 아니다. 다음 P1-O3/R2는580 ALL 호환 관측/적격 독립 recovery 계약·구현·시험과 새boot 전향적 신원 검증→실제P1 GPU/기존 비영 정산/다중노드→동일P2/P3/RC·전수다. 첫 배포판 미완료·oldGap/Unknown180 보존이다.

## v0.636 이력 — 새boot/firmware3 성공·저장소 복제/ALL 잔여

[실제 진단·다음 티켓](../../design/spark-new-boot-acceptance-v0636.md)/[증거](../../evidence/spark-new-boot-acceptance-v0636-2026-10-15.json). 같은 Spark UID/새boot740756ad·kernel7.0-1019/driver580.178/RKE2 active·fwupd 현재버전/이력 EC/SoC/USB-C PD 목표3개 일치·Success/error없음을 확인했다. Rancher Ready4/원래 WS1 관리 UID·DB UID/Ready·양 nodeReady다. OS/firmware 재부팅 확인은 완료지만 첫 배포판/GPU 수용은 아니다.

**현재 Longhorn6은 WS1 RW각1/단일 copy·degraded이며 Spark replica CR0이다.** Longhorn node/disk Ready이나 cordon으로 instance-manager가 Unschedulable/error임을 확인·자동 uncordon/설정변경0이다. 새boot NVML 비특권 uid1000 조회는 mode0/1/2 성공·ALL3/invalid4 오류2로 ALL 미해결·부분합성/반환권위0이다. 다음 P1-O3/R2는 저장소 복제 복구/현재성·GPU 위험격리/스케줄링 원복 범위 확인과580 관측/적격독립 recovery 계약·시험→실제P1 GPU/기존 비영 정산/다중노드→동일P2/P3/RC·전수다. source1589/35DB/Unknown 보존·이번 agent RO only·새pytest 수집/실행/통과0/0/0·전체0다.

## v0.635 이력 — refresh no-op 해석 정정·실제 firmware3 대상 확인

[원인·실제 후보·다음 명령](../../design/spark-firmware-target-review-v0635.md)/[증거](../../evidence/spark-firmware-target-review-v0635-2026-10-15.json). metadata 최신 안내는 firmware 최신이 아니다. fwupd2.0.20의 refresh NOTHING_TO_DO/nonzero로 이전 안내의 && 뒤 조회가 건너뛰어진다. 별도 GET/JSON exit0에서 EC→0x03000508·SoC→0x02009b0b·USB-C PD→0x00000516, stable LVFS/trusted metadata·signed-payload/require-ac/needs-reboot를 확인했다. CAB 검증/실제 설치·새boot 완료는 아니다. v634 cached 업데이트 없음은 당시 이력이며 새 cluster/DB 수용 주장은 없다.

다음 기존 승인 범위의 사용자 `sudo fwupdmgr upgrade`→정상 완료 후 reboot→새boot 장치 적용/API/ABI/ALL/runtime·현재 관리/storage/독립 recovery다. 전원 유지·강제/검사우회/자동 -y0·보고 업로드N·actual 결과 미입력이다. 이어 실제P1 GPU/기존 중앙 비영 정산/다중노드→동일P2/P3/RC·전수·첫 배포판 미완료다. source1589/35DB/Unknown 보존·agent firmware/OS/cluster/회계 변경0·새pytest 수집/실행/통과0/0/0·전체0다.

## v0.634 이력 — OS 7.6 설치 확인·firmware 조회/재부팅 다음

[실제 결과·다음 명령](../../design/spark-os-install-acceptance-v0634.md)/[증거](../../evidence/spark-os-install-acceptance-v0634-2026-10-15.json). 실제 Spark OS7.6/driver580.178/kernel7.0-1019 패키지5개 ii·dpkg audit/의존 점검 exit0·APT/DPKG 부재·새 kernel/initrd·RKE2 active다. 현재 실행 kernel6.11/기존 boot·reboot-required는 재부팅 전 상태다. Rancher Ready4/원래 WS1 관리 UID·DB UID/Ready·Spark cordon 유지·현재 engine6에 양 노드 RW각1·volume6 degraded다. 중단 중 WS1 단일 copy 위험은 남는다.

cached firmware 조회는 업데이트 없음/exit2지만 fresh metadata 수용은 아니다. 다음 사용자 `sudo fwupdmgr refresh && fwupdmgr get-updates`→성공 후 업데이트 없음이면 별도 reboot·있으면 대상 검토 후 공식 적용이다. 이후 **P1-O3/R2** 새boot current/API/ABI/ALL/runtime·관리/storage·적격 독립 recovery→실제P1 GPU/기존 중앙 비영 정산/다중노드→같은P2/P3/RC·전수다. 실제 firmware/reboot·GPU/회계 수용0·자동 uncordon/Unknown 해제0·source1589/SQL/lock/원본/동결/native/서명/35DB 보존·새pytest 수집/실행/통과0/0/0·전체0·첫 배포판 미완료다.

## v0.633 이력 — 원복 보관 완료·사용자 실제 설치 결과 다음

[실제 결과·설치 명령](../../design/spark-factory-repack-acceptance-v0633.md)/[증거](../../evidence/spark-factory-repack-acceptance-v0633-2026-10-15.json). 사용자 root의 factory +1000/arm64 deb2에서 원래 모듈/문서9개 전체 bytes/SHA/mode/uid/gid·control 전체·원래 dir/root0755를 확인했다. usr-merge 경고는 diversion 표시 줄이며 모듈 누락0다. 최초 dpkg-deb temp 생성은 기존 RO에서 거절·공개 deb2만 새 개발host /tmp로 복사해 검사·RO 우회/키·사용자데이터 반출0이다. 로컬 repack은 vendor 서명/실제 boot 원복이 아니다.

캐시793 full SHA 재검증·WS1 CA/SNI TLS2/cluster UID·Rancher Ready4/원래 WS1 UID·DB UID/Ready·engine6에 양 노드 RW각1을 확인했다. **승인된 Spark 유지보수의 UID/RV CAS·dry-run·단회 intent로 Spark만 cordon(false→true)**·eviction/drain/worker/Longhorn 설정/다른 노드 변경0·자동 uncordon0다. 일반 admission preflight 완화·GPU fence/반환/Unknown180 해제0다. 다음은 SSH/tmux 안에서 GUI stop 성공 후 `sudo apt-get --no-download dist-upgrade`의 사용자 실제 결과이며 아직 설치/GUI/firmware/reboot0이다. 이후 새boot API·ABI·ALL/runtime/독립 recovery→실제P1 GPU/기존 정산/다중노드→같은P2/P3/RC·전수다. source1589/SQL/lock/원본/동결/native/서명/35DB 보존·새pytest 수집/실행/통과0/0/0·전체0·첫 배포판 미완료다.

## v0.632 이력 — 다운로드 수용 완료·원래 factory 패키지 보관 다음

[실제 검증·다음 블록](../../design/spark-package-cache-acceptance-v0632.md)/[증거](../../evidence/spark-package-cache-acceptance-v0632-2026-10-15.json). 사용자 download-only 완료·APT/DPKG 종료를 확인하고 같은 Spark에서 현재 후보793개와 캐시793개/3,578,330,246 bytes의 전체 Size/SHA256을 대조했다. 메모리 APT 표시만·commit/install0·pytest793pass로 세지 않는다. no-download 모의745/48/2/6·실제580.95/6.11/OS7.2.3·기존 boot 유지다. 앞선 cache lock은 작업 종료로 해소·삭제/kill/autoremove0다.

다음 P1-O3/R2는 삭제 예정 factory +1000 모듈2개를 원래 설치 상태의 deb로 보관·검증하는 것이다. 공식 dpkg-repack=1.52의 모의는0갱신/1신규/0제거·의존 추가0이며 승인된 root 터미널용 단일 블록을 제공·실행 결과 미입력이다. 로컬 repack을 vendor 서명/실제 boot 원복으로 승격하지 않는다. 이어 원문key/quarantine·현재 degraded storage/관리→공식 설치/새boot API·ABI·ALL/runtime/독립 recovery→실제P1 GPU/기존 비영 정산/다중노드→같은P2/P3/RC·전수다. source1589/SQL/lock/원본/동결/native/서명/35DB/Unknown 보존·새pytest 수집/실행/통과0/0/0·전체0·첫 배포판 미완료다.

## v0.631 이력 — 키 복구 완료·실제 maintenance/P1 잔여

후속 [실제 cache lock 진단](../../evidence/spark-download-cache-lock-v0631-2026-10-15.json): 같은 download-only PID3582285가 다른 터미널pts/1에서 이미 실행 중·자식 HTTP(S)6·최근 완료 cache 파일 변경/173개 관찰이다. 재실행2회/autoremove는 잠금 거절·제거0다. **현재 next는 원래 작업의 종료 결과 확인**이며 lock 삭제/kill/추가 autoremove/동시 재실행이 아니다. 전체 다운로드 완료와 실제 설치/재부팅/GPU 수용은 아직 없다.

[실제 결과·다음 명령](../../design/spark-workbench-key-acceptance-v0631.md)/[증거](../../evidence/spark-workbench-key-acceptance-v0631-2026-10-15.json). 사용자 sudo의 공개 키 교체/strict apt update가 오류 없이 완료됐고 agent도 같은 boot의 새 키/원래 백업 SHA·미변경580.95/6.11을 확인했다. cp 호환성 경고는 실패가 아니다. 새 모의745갱신/48신규/2제거/6보류·Rancher Ready4/원래 WS1 UID 유지·Longhorn6은 모두WS1 attached/degraded/양 노드 running replica각6·Spark47/Running42다. 키 복구 대기는 해소됐으나 OS/GPU/회계 변경0이다.

다음 사용자 명령은 `sudo apt-get --download-only dist-upgrade` 한 줄이며 **파일 다운로드만·실제 결과 미입력**이다. 설치/firmware/reboot와 구별한다. 이어 P1-O3/R2 실제 원복/원문key/quarantine·현재 관리/저장소→승인된 공식 유지보수/새boot API·ABI·ALL/runtime/독립 recovery→실제 P1 GPU/기존 비영 정산/다중노드→같은P2/P3/RC·전수다. source1589/직전private29/과거100/기존dump SHA 보존·새pytest 수집/실행/통과0/0/0·전체0·35DB 불변·Unknown180 해제0·첫 배포판 미완료다.

## v0.630 이력 — 저장소 인증 복구 후 실제 유지보수/P1 진행

[원인·실행·미완료](../../design/spark-workbench-key-recovery-v0630.md)/[증거](../../evidence/spark-workbench-key-recovery-v0630-2026-10-15.json). Workbench 만료 키는 별도 확인된 오류다. 공식 동일 전체 지문/실제 InRelease 서명 검증·사용자 sudo용 단일 키 백업/교체 블록 제공까지 완료·실제 적용 결과 대기다. 전체 모의745/48/2/6·OS7.6/driver580.178/kernel7.0-1019이며 구 cached580.159/570 Inst를 최신으로 사용하지 않는다. 새pytest/전수0·source1589 보존·OS/GPU 변경0이다.

**다음 P1-O3/R2:** 키 복구/strict apt update 확인→실제 factory 원복·원문key/quarantine·현재 Rancher/Longhorn→승인된 공식 유지보수/새boot API/ABI/ALL/runtime·독립 recovery→실제 NRI/raw/headACK/재전송/current/GPU/적격 반환·기존 비영 정산/다중노드→동일 설치 P2/P3/RC·고정 source 전수다. 기존 승인 재질의·610 강제/서명우회/부분 inventory 합성·Unknown180 해제/새 예산 우회0·첫 배포판 미완료다.

## v0.629 이력 — ALL 요구/API 호환성·공식 Spark 업데이트 조건

[실제/공식 경계](../../design/spark-official-update-compatibility-v0629.md)/[증거](../../evidence/spark-official-update-compatibility-v0629-2026-10-14.json). 사용자 직접root 실행과 조건부 공식 업데이트 요청을 반영한다. ARM exact SDK ABI 일치/580 loaded library·kernel 일치/부분모드 성공·ALL3 Invalid Argument를 확인했다. 공식 Spark 최신 안내도580.159.03이며 exact헤더에ALL없음·업데이트만으로해결 보장0다. cached 공식식 simulation은 Inst570/Remv2/Conf570 및 현재 factory module 제거를 포함·실제 적용0다.

**다음 P1-O3:** 사용자 root의 `apt update`/`apt-get -s dist-upgrade` 최신 결과를 확보 → 기존 원문key/DB 보존·quarantine와 실제 factory 원복/관리·Longhorn 현재성 → 승인된 공식 Dashboard/CLI 업데이트와 새boot API/ABI/ALL·runtime/독립 recovery 검증이다. 과거 generic610 force-install·RO helper 우회·부분목록 합성/Unknown 해제0다. 공식 업데이트 후에도ALL불가면 적격 독립 증거 경로/관측 계약을 검토한다. 그 뒤 실제 NRI/raw/headACK/current/GPU/적격 반환·기존 비영 정산/다중노드 → 동일 설치 P2/P3/RC·고정 source 전수다. source1589/새pytest0·실제 제품616/Unknown180 유지·첫 배포판 미완료다.

## v0.628 이력 — terminal S1 표현 보정 완료·actual root/물리 복구 남음

[구현·시험](../../design/native-closure-prepared-journal-v0628.md)/[증거](../../evidence/native-closure-prepared-journal-v0628-2026-10-13.json). S1 준비 후 frontend 미시작을 무효과로 표시하던 terminal을 보정·기존 runtime 시도/false authority·원문·재시작 거절 유지·관련159/159pass/new5다. 실제 제품616/Unknown180/DB/PVC 유지·새 보정 미공급·전체0다.

**다음 P1-O3:** 같은 Spark boot의 sudo password 요구로 실제 root 실행 경로 입력이 필요하다. 기존 RO helper mount를 바꾸거나 우회하지 않는다. 원문/key 보존·quarantine/실제 factory root 원복 → 승인된610/6.17/headers/DKMS 실제 install/build/load/필요 boot·GB10 ALL/headless/native/독립 recovery → 같은 두 노드의 actual NRI/raw/headACK/current/GPU/적격 반환·기존 비영 정산/다중 노드 → 동일 설치 P2/P3/RC·고정 source 전수다. 이번 metadata 보정은 독립 guardian/physical recovery 완료가 아니다. 마친 DB 백업/복원·public archive·수용 공급/RBAC 반복·새GPU 필수화/Unknown 해제0·첫 배포판 미완료다.

## v0.627 이력 — DB 백업/로컬 복원 완료·실제 maintenance/P1 남음

후속 [실제 root 접속 확인](../../evidence/spark-root-maintenance-access-v0627-2026-10-13.json)에서 같은 boot의 기존 SSH는 연결되지만 sudo password 요구와 root 키 인증 거절이 확인됐다. 기존 승인된 root 실행 경로가 필요하며 현재 read-only helper의 mount 변경/우회·OS 실행0이다. 별도 writable 유지보수 actor를 사용할 경우 새 host 권한/목적지를 기존 승인과 대조하고 변경 범위를 명시해야 한다. 일반 유지보수 승인을 반복 요청하지 않는다.

[실제 결과](../../design/pilot-maintenance-database-restore-v0627.md)/[증거](../../evidence/pilot-maintenance-database-restore-v0627-2026-10-13.json). exact 사용자 승인 후 readonly dump를 지정 private 경로에 보관·새 `/tmp` DB만 복원했다. schema062/기존 원장·Credit·잔액 대조·후보 재검증/Unknown180 유지·fresh PG 정리·관련17/17pass다. 제품/DB/PVC/Secret/Rancher/보호자료 보존·전체0·GPU/회계 변경0이다. 실제 사용량0·운영 ACL/역할·공동 원문/key snapshot/RPO/RTO는 미수용이다.

**다음 P1-O3:** 기존 원문/key 보존·quarantine와 승인된 root 유지보수/실제 factory 원복 경로를 연결한다. SSH 비대화형 sudo 부재·기존 helper RO mount를 우회하지 않는다. 이후 검토된610/6.17/headers/DKMS actual install/build/load/필요 boot·GB10 ALL/headless/native/독립 recovery → same-node 실제GPU/NRI/raw/headACK/current/적격 반환·기존 비영 정산/다중노드 → 동일 설치 P2/P3/RC·고정 source 전수다. 완료한 백업/로컬 복원·public archive 반복0·새GPU 필수화/선택 확대/Unknown 해제0·첫 배포판 미완료다.

## v0.626 이력 — target27 공개자료 준비 완료·민감DB 승인/실제maintenance 남음

[현재 실제](../../design/spark-target-package-cohort-v0626.md)/[증거](../../evidence/spark-target-package-cohort-v0626-2026-10-13.json). newheaders/common 포함610/6.17 solver exit0·CUDA21/Ubuntu cache5/BaseOS cache1 signature chain·public deb27 전체bytes/SHA/identity 검증이다. currentOS/키/nodecopy/build/boot/GPU/회계0·source1589/새pytest0·제품/Rancher4/Unknown180 유지다. freshBaseOS misses/압축파일/key이름/성급한27일치 설명을 정정·source현재성/권위 승격0다.

**다음 P1-O3:** 기존 exactv580 DB 민감반출/newlocal `/tmp/gp625.27xsvzI5/maintenance-database.dump`·격리restore 승인 답변(여전히없음·backup접속/dump/우회0)→DB/원문/keybackup/quarantine·factory 실제root원복/허용root운영→이번exactcohort current install/DKMS build/load/필요boot·same-node ALL/headless/native/독립recovery→실제GPU/NRI/raw/headACK/반환/기존비영정산/다중node→그 동일설치 P2/P3/RC·고정source전수. 마친archive/metadata를 반복하거나 선택확대/Unknown해제0·첫배포판 미완료다.

## v0.625 이력 — signed rollback20 완료·민감DB 반출/실제root 원복 남음

[실제·남은 경계](../../design/spark-signed-rollback-preparation-v0625.md)/[증거](../../evidence/spark-signed-rollback-preparation-v0625-2026-10-13.json). driver14+kernel/header/common6=20 exactdeb의 trusted Ubuntu 서명체인 확인·+1000 factory module2 원본파일9/metadata RO백업/local bytes/mode replay9·related17pass/freshPG 정리다. signedvendor/package/root/boot 원복 승격0·source1589/제품/Rancher4/Unknown180/DB/PVC/보호자료 유지다.

**다음 P1-O3:** 현재v580 민감dump의 exact 신규private `/tmp/gp625.27xsvzI5/maintenance-database.dump`/격리restore 승인(자동검토 실행전 거절·DB접속0·구체 질문 대기·우회0)→DB/원문/key backup/quarantine·factory 실제root 원복/승인된root운영·driver/kernel/headers/DKMS 검토/적용/필요재시작→same-node actual ALL/headless/native/독립recovery·GPU/NRI/raw/headACK/반환/기존비영정산·다중node→그 동일설치 P2/P3/RC·고정source전수. 새GPU/선택HA/중복회계/Unknown해제0·첫배포판 미완료다.

## v0.624 이력 — 유지보수 승인·관리 backend 실제 확보·원복/스토리지 남음

[실제 변경·잔여](../../design/spark-maintenance-management-acceptance-v0624.md)/[증거](../../evidence/spark-maintenance-management-acceptance-v0624-2026-10-13.json). same Rancher CAS replicas3→4·WS1 추가 Ready/endpoint·외부 TLS2/2/exact backend2/2·기존3/template/WS2 cordon·제품/Unknown180/DB/PVC 보존을 실제 수용했다. SSH alias/current boot 확인·sudo password 요구 및 사용자의 부팅 실패 현장 복구 대응을 분리한다. 원래580 archive의 부분 다운로드는 성공0이고 전체SHA/deb 검증분만 집계한다. source1589/새pytest0·GUI/driver/kernel/restart/GPU0·첫 배포판 미완료다.

**다음 P1-O3 필수:** 이미 승인된 Spark 유지보수에서 정확한 kernel/module·서명/의존성 원복 archive와 Longhorn degraded volume6의 현재 replica/백업/복구·root 운영 경로를 완결→GUI/검토된driver/kernel 적용/필요재시작·same-node actual ALL/headless/native/independent recovery→GPU/NRI/raw/headACK/독립 반환/기존 비영 정산·다중노드→그 동일 설치 P2/P3/RC·고정 source 전수. 같은 승인 반복 질의/WS2 자동uncordon/스토리지 replica 축소/Unknown 해제/새GPU 필수화/선택기능 확대0다.

## v0.623 이력 — 새 유지보수 승인·관리 접속·원복 artifact 준비 필요

[구체 순서](../../design/spark-maintenance-recovery-plan-v0623.md)/[증거](../../evidence/spark-maintenance-recovery-plan-v0623-2026-10-13.json). 새 actual RO 결과: workstation2 cordon·Rancher3/PDB0 모두Spark·workstation1 server cache 메타데이터 미확인·Spark current kernel/initrd/modules/headers 존재/driver/kernel deb cache0다. 문서 증분/source1589 unchanged/새pytest0·actual 변경0다.

다음 P1-O3 필수: 요청한 Spark GUI/driver610/kernel6.17/restart·관리/스토리지/원복 변경 scope 승인 연결→정확한 old580 원복 archive/boot·console 경로→workstation1 실제 Rancher Ready/TLS 확보(WS2 자동uncordon0)→same-node actual ALL/headless/native·independent recovery·GPU/NRI/raw/headACK/반환/기존 비영 정산→그 동일 설치 P2/P3/RC·전수다. 승인 없이OS/Rancher를 변경하지 않고 계획을HA/복구 수용으로 표시하지 않는다. oldUnknown/DB/PVC/원문 유지·첫 배포판 미완료다.

## v0.622 이력 — 실제 Spark ALL/그래픽 충돌과 유지보수 영향 확인

[계약·실제·다음](../../design/same-node-driver-readability-v0622.md)/[증거](../../evidence/same-node-driver-readability-v0622-2026-10-13.json). AMD610 ALL0/ARM580 ALL2와 부분모드0·Xorg/gnome-shell을 실제 확인했다. 기존 원문/journal 누락을 반환 증거로 쓰거나 partial 목록을 합치지 않는다. readonly ABI probe를 S1 ready/중앙 발행 전에 연결·actual component AMD success/ARM reject·related147/new21pass·source1589·DB/whole0·actual 변경0다.

다음 필수 P1-O3는 **Spark GUI·driver610.43.02/커널6.17/firmware/DKMS 교체·재시작의 구체 범위/롤백/관리 가용성 승인 연결**이다. apt simulation만 exit0·설치/지원/복구 수용 아님이다. 해당노드47 Pod기록/Running42·Rancher3 모두해당노드·DB는workstation1이다. 같은 두 노드로 actual ALL/headless/native gate·independent recovery→old pilot/Unknown/DB/원문 보존 수용 경계의 실제 P1 GPU/NRI/raw/headACK/반환/기존 비영 정산→same P2/P3/RC·전수를 진행한다. 새GPU/H200 필수 요구·oldUnknown 강제 해제·OS 권한 암묵 확장·마친 공급 반복0다.

## v0.621 이력 — 수명 내 실패 관찰/중앙 stop 연결 완료·독립 물리 복구 남음

[구현·범위](../../design/original-failure-central-stop-v0621.md)/[증거](../../evidence/original-failure-central-stop-v0621-2026-10-13.json). 같은 driver의 original current 실패 차단과 known group 공식 중앙 stop/GET-only 복구를 분리했다. Unissued 취소는 기존 원자 회계, Issued/ApiAbsent는 Unknown·예약 유지·권한401/CAS412·응답 유실/no-resend·원복 경계를 검증했다. same source1587·181수집/실행/통과/new18·fresh PG 정리·전수0·actual 변경0이다.

**다음 필수 P1-O3/R2:** 같은 TITAN RTX/GB10의 actual current 제어 provenance·qualified prospective physical/native gate와 기존 independent recovery 입력을 연결·검증한다. 부모 전체 상실 뒤 복구는 원래 journal/독립 authority로 검증하며 이번 중앙 stop 성공을 물리 반환으로 대체하지 않는다. old pilot/Unknown180·DB/원문 보존 및 수용 예산·자격 분리 경계에서 실제 P1 NRI/raw/headACK/current/GPU/독립 반환·기존 비영 정산/다중 노드→그 동일 설치 P2/P3/RC·전수가 남았다. 새 GPU 필수화·namespace/예산 우회·마친 공급/로컬 준비 반복·선택 확대0다.

## v0.620 이력 — 발행 전 내구 준비 완료·owner-loss guardian 남음

[설계·구현](../../design/first-bootstrap-durable-journal-v0620.md)/[증거](../../evidence/first-bootstrap-durable-journal-v0620-2026-10-13.json). startup attempt 디렉터리 누락·기존 S1 exclusive 준비/원래 read-only reader·새 versioned checkpoint/fresh poll을 보정했다. 관련274/new38pass·same source1586·fresh PG 정리·전수0·actual 변경0이다. partial 재사용/소급 권위0·기존 이력/회계 보존이다.

**다음 필수 P1-O3/R2:** 발행 직후/관측 준비 중 original owner loss의 guardian 및 기존 S1/authority로 가능한 내구 복구를 구현·실패/경쟁/재시작 시험한다. 이어 같은 TITAN RTX/GB10 두 노드의 current 제어 provenance/qualified prospective physical gate를 실제 검증하고, old pilot/Unknown180·원문/DB를 보존한 수용 예산·자격 분리 경계를 확정한다. metadata/header/namespace만으로 격리·반환을 인정하지 않는다. 실제 P1 NRI/raw/headACK/current·GPU/독립 반환/기존 비영 정산/다중 노드→그 동일 설치 P2/P3/RC·전수가 남았다. 새 GPU/H200 필수 요구·마친 공급/RBAC 반복·선택 확대0이다.

## v0.619 이력 — 동일 두 GPU 노드 재사용·original lifetime/risk 경로 보정

[원인·구현·재개 계획](../../design/first-admission-recovery-hardening-v0619.md)/[증거](../../evidence/first-admission-recovery-hardening-v0619-2026-10-13.json). 사용자가 위험 격리 복구로 재개·same TITAN RTX/GB10을 기본안으로 지정했다. 새 노드/클러스터/H200은 필수 아님이다. 실제 DeadlineExceeded holder143/native137·journal 미생성/정확한 health 예외 미상·Unknown180 유지다. original current를 각 admission/NP effect 직전에 연결·176same-source 비중복pass/new11·새 PG 정리·이번 전수0이다.

다음 P1-O3/R2는 **같은 두 노드의 원래 제어 provenance/current ownership과 guardian/내구 early-owner-loss 실패 경로**를 기존 S1/authority로 보정하는 것이다. 그 뒤 독립 DB/상위 예산/자격과 전향적 physical/native gate의 실제 검증을 바탕으로 새 수용 설치를 진행한다. oldUnknown/원문 보존·namespace/metadata만으로 격리/반환 승인0·reset기본값0이다. 실제 P1 GPU/비영 정산→그 동일 설치 P2/P3/RC/전수 목표를 유지하며 마친 공급/RBAC를 반복하지 않는다.

## v0.618 이력 — 기존 recovery 적용 불가·외부 재개 입력 필요

[적용성 감사](../../design/terminal-unknown-recovery-applicability-v0618.md)/[증거](../../evidence/terminal-unknown-recovery-applicability-v0618-2026-10-12.json). 실제 Ready4/사용자 TLS/Unknown180과 native terminal2·원래 S1 journal 부재를 current RO로 재확인했다. 기존 raw Close/GPU root/CPU Owned/joint CRI/UID cleanup은 필수 입력이 없거나 적용 범위가 다르며 새 권위/환불0이다. 기존 거절 시험10/10·same source1584·문서 증분·전수0·첫 배포판 미완료다.

다음은 **실제 원래 signed 복구 자료의 보관 입력** 또는 **공유 위험 격리 근거와 대상·영향이 명시된 독립 검증 수용 환경 변경 검토**다. 원본/Unknown 보존·budget/project/tenant 우회0이다. 없는 입력을 소급 생성하는 로컬 구현을 만들지 않는다. 이후 실제 P1 GPU/정산→그 동일 설치 P2/P3/RC 목표를 유지하며 마친 공급/RBAC/로컬 registry·bootstrap/auth를 반복하지 않는다.

## v0.617 이력 — 제품 보정 공급 완료·terminal/no-Close Unknown 복구

[실제 수용](../../design/health-candidate-pilot-acceptance-v0617.md)/[증거](../../evidence/health-candidate-pilot-acceptance-v0617-2026-10-12.json). 같은 설치의 제품 source b401f05/image616·TLS/import/ref-content/CPU/known UID 정리·CAS/Ready4/모듈SHA/사용자 API GET 수용·Unknown180/예약 보존이다. original handle74303 native2는 terminal137·재기동/FD 채택0·물리 반환 증거 아님이다. 개발617 related304/new10 통과·이번 전수/DB0·첫 배포판 미완료다.

다음 P1-O1/O2/O3는 **issued-before-native/no-Close/원래 수명 종료 Unknown의 적격 독립 recovery와 실제 authority 경로**다. 기존 copy 입력 부재·소급 source/metadata/404/timeout/SQL/예산 우회0이다. 보정 후보/RBAC/공급을 반복하지 않고 actual NRI/raw/headACK/current·GPU/독립 반환/기존 비영 정산·다중 노드→same P2/P3/RC·전수를 완결해야 한다.

## v0.616 이력 — 기존 raw-copy 적용 불가·현재 Unknown의 independent recovery

보정된 offline candidate v0.616(source `b401f05`)의 wheel7/payload709/CLI27/basic install·동일 health CPU/spec 변경 검출/모듈 SHA를 수용했다. 실패615/base/archive 보존·target import/rollout0이다. 후보 재빌드를 반복하지 않고 actual 공급/current 영향과 이 Unknown의 적격 independent recovery가 다음이며 image586/원래 수명/hold180은 유지한다.

[계약·실제 감사](../../design/unknown-source-audit-snapshot-v0616.md)/[증거](../../evidence/unknown-source-audit-snapshot-v0616-2026-10-12.json). source8 currentr2/raw·ACK·session0/이번 host journal2 부재를 RO로 확인·existing committed-Close recovery 입력 없음이다. 같은 handle74303/original2/Unknown180/예약·CPU·NP 보존·종료 거절 우회0이다. source615 offline 후보 추가 health CPU alias 실패→snapshot deepcopy/신규3 보정·failed 후보 보존/import·rollout0이다. 구 source recovery172/새 policy136 각각 통과·합산0·전체17,469 수집만·첫 배포판 미완료다.

다음 P1-O1/O2/O3는 **같은 현재 handle과 유한 원래 수명·issued-before-native/no-Close Unknown의 적격 independent recovery**를 확인하는 것이다. 원문 없는 기존 copy를 복구로 표시·metadata/404/new source/backfill/새 project/예산 우회0이다. corrected 후보 로컬 검증 완료 뒤 current 영향 확인→actual 공급·recovery/NRI/whole/GPU/독립 반환/기존 비영 정산·다중 노드→same P2/P3/RC·전수는 미완료다.

## v0.615 현재 — 실제 발행 후 Unknown 복구가 다음 필수 gate

[실제·LOCAL 수준](../../design/actual-lws-health-policy-v0615.md)/[증거](../../evidence/actual-lws-health-policy-v0615-2026-10-12.json). 같은 원래 수명2에서 기존 중앙 admission→LWS UID/Pod2/Volcano 스케줄까지 수행했으나 health stop/Delete Unknown→ApiAbsent·ExecutionUnknown6/active reservation/Unknown hold180·exposure blocked다. 원래 activation/frontend/NRI/검증 GPU/정산0·close 안전 검토 거절/실행0·frame/CPU·NP 보존이다. live tool74303/parent828603/root `/tmp/gp615.5UsRTz8Z`의 **같은 current handle**을 먼저 관찰한다. 파일/PID만으로 FD 채택·Unknown 환불/새 예약·budget/project 우회0이다.

health quota RV/status false-positive LOCAL 재현/보정은 실제 원인의 확정이 아니며 image586 미배포다. current dependencies24 GET200은 historical diagnostic only. related181/new15 pass·전체17,466 수집만·새 /tmp PG 정리·직전83증거 보존·첫 배포판 미완료다. 다음 P1-O1/O2/O3: **현재 이 실행의 실제 독립 allocation/fence/회수·기존 recovery 가능성**을 확인하고 원본/Unknown을 보존한다. actual 보정 공급/current safe code·관측 준비창→실제 NRI/raw/headACK/current/paired Ready/whole/GPU/독립 반환/기존 비영 정산·다중 노드→same P2/P3/RC·전수다. 이벤트/404/empty history/새 소급 source를 권위로 채택하거나 close 거절을 우회하지 않는다.

## v0.614 현재 — 실제 native 준비2 수용·새 scope 선택 불일치 보정

[실제 계약·다음](../../design/actual-original-namespace-selection-v0614.md)/[증거](../../evidence/actual-original-namespace-selection-v0614-2026-10-12.json). 공식 같은 부모에서 original frame2·native SSR2/SSAR44/GET10/FD/template/route 준비를 실제 확인했다. admission은 새 namespace의 LWS webhook 선택 표지 누락으로 reserve 전에 거절·GPU/정산0이다. 원본 close/FD/namespace/credential/동일 terminal0·독립 정상 readback·CPU UID4 부재를 수용했다. 명시 installer label/current owner/UID/hash/rules/권한·UID/RV/full labels CAS·GET-only lost-response recovery helper와 실제 표지1개 보정·actual preflight/placement 성공·same Draft1/Ready5/policy3/placement2/예산을 보존했다. related196/new23 통과·전체17,451은 수집만·첫 배포판 미완료다.

다음 필수 P1-O1/O2/O3: **보정된 같은 namespace/Draft/배치·보존 route NP/current pins/source8/이미지2**에서 선택 검사→fresh CPU/Memory original2의 actual member/NRI source/paired published-live Ready/whole/GPU/독립 반환/기존 비영 정산이다. closed owner 채택·이미 마친 표지/RBAC/공급/standalone 수용 반복0·Unknown 강제 해제0이다. 이어 actual raw/headACK 유실/재전송/재시작/current·다중 노드→same P2 공식 설치자/사용자/복구→P3/RC·전수다.

## v0.613 현재 — RBAC10은 완료·직접 부모 전송 구현과 holder dry-run

[계약](../../design/original-installer-transport-v0613.md)/[증거](../../evidence/original-installer-transport-v0613-2026-10-12.json). 승인 RBAC10은 실제 원래 UID/spec GET으로 현존 재확인·재설치0이다. exact holder/current exec 권한 전후 검사에서 원래 binary Popen/startup/same-parent에 연결했고 spawn/adapter 실패 no-retry/reopen·child 보존을 구현했다. 기존 승인 holder Pod2/NP2 server dry-run 통과·같은 scope Ready5/policy3/placement2/Draft1 유지다. 관련196 수집/실행/통과·신규14·전체17,428 수집만/전수 실행0·실제 native/GPU/정산0·첫 배포판 미완료다.

다음 필수 P1-O1/O2/O3: 이 holder/직접 부모와 실제 factory·운송·실패 원복을 예약 전에 모두 준비→같은 Draft의 한 fresh original2를 actual member/NRI source/paired Ready/whole/GPU/독립 반환/기존 비영 정산까지 유지→실제 raw/headACK 유실/재전송/재시작/current·다중 노드→same P2→P3/RC·전수다. RBAC/이미지/standalone FD 준비 수용·같은 승인 질의 반복0·Unknown 강제 해제/closed owner 채택0이다.

## v0.612 현재 — same-parent driver와 실제 current 입력 조합

[계약·실제 경계](../../design/same-parent-current-inputs-v0612.md)/[검증](../../evidence/same-parent-current-inputs-v0612-2026-10-12.json). startup2/Popen/pipe와 기존 admission·actual member·observer/paired Ready/native/원복을 같은 부모에 연결했다. 실제 current 입력2·GPU/인프라/자원/DNS/security·source8/current/key/raw/layout·기본 route와 양쪽 외부 CNI credential SHA-only native TLS projection·같은 Ready5/policy3/placement2/Draft1/예산·현재 scope 입력 조합을 수용했다. 새 native frame/owner·예약/NRI/GPU/정산0·host/키/epoch/권한 변경0이다. related243 수집/실행/통과·신규8·전체603파일17,414 수집만·source1579·직전80증거 보존·첫 배포판 미완료다.

다음 **P1-O1/O2/O3**는 이 current 입력·원래 준비물을 사용해 예약 전 승인 holder/transport·whole original 수명/원복→실제 한 fresh original2 안의 actual member/NRI source/paired Ready/whole/GPU·독립 반환/기존 비영 정산→raw/headACK/current·다중 노드→same P2/P3/RC·고정소스 전수다. 마친 공급/권한/standalone 수용 반복0이다.

## v0.611 현재 — actual member-bound 관측 준비 순서 로컬 연결

[구현·실제 수준](../../design/scheduled-observer-preparation-v0611.md)/[검증](../../evidence/scheduled-observer-preparation-v0611-2026-10-12.json). current group/project/tenant·Pod/LWS/boot·original admission route를 기존 prospective 등록/CAS/멱등·NRI7/publisher4 journal/원래 reader에 연결했다. explicit advance·읽기 전용 paired Ready·source 철회/graph 변경 거절·unknown NRI no-rePOST·known UID readback·원문/키 보존이다. 최종304 수집/실행/통과·신규17·literal303/epoch UUID4 1·source1577·전체602파일17,406 수집만·새 /tmp PG 정리·직전79증거 유지다. 실제 pilot은 같은 제품/노드/Ready5/policy3/placement2/Draft1/예산 GET만·새 source/observer/native/GPU/정산0이다.

다음 **P1-O1/O2/O3**는 이 factory/pump/readonly Ready를 v610 직접 부모/v600 admission에 연결해 예약 전 whole original 수명/원복→한 fresh actual member/NRI source/paired Ready/whole/GPU·독립 반환/기존 비영 정산→실제 raw/headACK/current·다중 노드→same P2/P3/RC·고정소스 전수다. 이미 마친 공급/권한/standalone 수용 반복0·첫 배포판 미완료다.

## v0.610 현재 — 저장소 native 기동·원래 부모 startup 연결

[계약·실제 경계](../../design/original-installer-startup-v0610.md)/[증거](../../evidence/original-installer-startup-v0610-2026-10-12.json). hash-bound 기존 native 기동 코드를 저장소로 옮기고 current subject/IP/node/class/stage·fresh attempt·strict bounded JSON/driver SHA로 연결했다. 새 부모 adapter는 same Popen/pipe의 준비 응답/신원을 확인해 기존 port/순서로 연결한다. timeout 같은 buffer 관찰·partial write no-resend·자동 restart/terminate/회계/권위0이다. 관련298 수집/실행/통과·신규34·전체601파일17,389 수집만·source1574·SQL/lock/원본/frozen/native/직전78증거 보존이다. 실제 helper2 import/compile·원래 boot/manifest·current 제품/같은 Ready5/policy3/placement2/Draft1/예산 GET만이며 actual native main/새 frame/GPU/정산0이다.

다음 **P1-O1/O2/O3**는 이 공식 직접 부모 startup을 actual observer preparation·원래 파일/publisher reader·v600 순서에 연결해 예약 전 전체 original 수명/원복을 준비→한 fresh actual member/NRI binding/source/paired Ready/whole/GPU·독립 반환/기존 비영 정산→실제 raw/headACK/current·다중 노드→same P2/P3/RC·고정소스 전수다. 닫힌 private wrapper/원래 FD 채택·마친 공급/권한/standalone 수용 반복0·첫 배포판 미완료다.

## v0.609 현재 — 원래 root plan/observer ready 파일 읽기 연결

[구현·실제 수준](../../design/original-observer-ready-files-v0609.md)/[검증](../../evidence/original-observer-ready-files-v0609-2026-10-12.json). root plan0600과 observer ready0600을 기존 승인 RO host helper·원래 UID/spec/current·dirfd/해시/boot pin으로 읽고 기존 publisher callback에 연결했다. 권한/mode·Secret/key·NP/RBAC/host/회계 변경0이다. 관련224 수집/실행/통과·신규33·literal223/기존 epoch UUID4 1 대응·전체600파일17,355 수집만·source1571·새 /tmp PG 정리다. 실제 helper2 compile/import/원래 manifest/boot·current 제품·같은 Ready5/policy3/placement2/Draft1/예산 GET 수용이며 실제 NRI/publisher/GPU/정산0이다.

다음 **P1-O1/O2/O3**는 같은 준비물에서 예약 전 original 전체 수명/실패 원복→actual member/NRI binding/source·observer/이 reader/publisher·paired Ready→whole/GPU·독립 반환/기존 중앙 비영 정산→실제 raw/headACK 유실/재전송/재시작/current·다중 노드→same P2/P3/RC·고정소스 전수다. 완료 RBAC/공급/standalone 수용을 반복하지 않고 첫 배포판은 미완료다.

## v0.608 현재 — original outbox/publisher 현재성 adapter 로컬 완료

[계약·실제 경계](../../design/original-outbox-publisher-current-v0608.md)/[검증](../../evidence/original-outbox-publisher-current-v0608-2026-10-12.json). observer 초기화는 원래 signed raw/ready 파일을 local-only로 읽고, 게시 현재성은 원래 publisher의 기존 token/CA와 중앙 GET/head/ACK로 읽는다. 기존 journal/current/UID/CAS·v603 barrier callback 재사용·새 NetworkPolicy/RBAC/host/source/key/회계0이다. 관련450 수집/실행/통과·신규14·전수599파일17,322 수집만이다. 실제 current 제품/source8/Ready5/policy3/placement2/같은 Draft1/READ ONLY 중앙0 재검사와 LOCAL/TEST adapter 양성을 구분한다. 실제 observer/publisher/LWS/GPU/정산0·첫 배포판 미완료다.

다음 **P1-O1/O2/O3**는 동일 승인/유효 scope·원래 Draft/source8/이미지2에서 예약 전 original 전체 수명·원복 준비→actual member/NRI binding/source/observer/publisher·paired current Ready→whole/GPU·독립 반환/기존 중앙 비영 정산이다. raw/headACK 유실/재전송/재시작/current·다중 노드→same P2→P3/RC·전수이며 catalog10·공급·standalone 수용 반복0이다.

## v0.607 현재 — live publisher 내구 수명·executor 최소 GET·native source 재사용

[구현·실제 경계](../../design/live-publisher-custody-native-reuse-v0607.md)/[검증](../../evidence/live-publisher-custody-native-reuse-v0607-2026-10-12.json). 같은 기존 relay current/CAS/이력·UID/RV cleanup으로 publisher4 수명과 유실/reopen/경쟁을 구현했다. 실제 새 executor GET-only4/native TLS GET5·SSAR13·source8r2/current·원래 SHA·Ready5/policy3/placement2/같은 Draft1·READ ONLY 중앙0을 확인했다. source8은 NodeScope이고 user namespace/정책은 native 선언에 없으므로 새 user scope만으로 회전0이다. NRI source는 actual member binding으로 별도 연결한다. 최종436pass/597파일17,308 collect-only·source1565/신규17·실제 publisher/NRI/GPU/정산0·첫 배포판 미완료다.

다음 **P1-O1/O2/O3**는 실제 initialized-outbox/current adapter·이 publisher lifecycle/v603 direct-parent/v600 순서 연결이다. 현재 native source8과 scope/권한/이미지를 재사용해 예약 전 원복을 완료→한 fresh 수명 actual member/NRI source/paired published-live Ready/whole/GPU·독립 반환/기존 비영 정산→raw/headACK/current·다중 노드→같은 설치 P2→P3/RC·전수다. 불필요 source8/key/epoch 회전·이미 완료한 scope/RBAC/image/standalone FD 수용 반복0이다.

## v0.606 이력 — 유효 scope·승인 RBAC·같은 Draft 배치 연결 실제 수용

[실제 범위·실패](../../design/current-scope-catalog-acceptance-v0606.md)/[검증](../../evidence/current-scope-catalog-acceptance-v0606-2026-10-12.json). 같은 프로젝트 공식 새 scope Ready5/11객체·원래 worker CAS 복구·GET/DELETE-only4·승인 route RBAC10/재개 POST0·실제 자체 SSR2/GET32/SSAR20을 수용했다. 같은 Draft1 유지·정책3/placement2·dependency-check/비구속 preflight 적합성·Credit revision1/예약0·managed native TLS READ ONLY 중앙0이다. 옛 scope Absent152/Unknown·제품 image586·source8r2/원문/키/이력·공급 완료 최신 이미지2는 보존했다. native/NRI/GPU/정산0·첫 배포판 미완료다.

다음 **P1-O1/O2/O3**는 이 Ready5/policy3/placement2/같은 Draft/최신 이미지2에서 새 executor 최소 member GET과 native source8의 현재 scope·정책 선언 연결이다. 그 뒤 live publisher4×2 actual current/UID journal·v603 direct-parent→원복 준비를 예약 전에 완료→한 fresh original actual member/paired Ready/whole/GPU/독립 반환·기존 비영 중앙 정산→실제 raw/headACK 유실·재전송·재시작/current·다중 노드→같은 설치 P2 API/CLI/worker·자격/복구→P3 운영/장애/backup/restore/RC·전수다. source8 current/빈 ACK·SSAR/placement를 allocation/fence로 채택하거나 마친 scope/RBAC/image 준비·같은 승인 질의를 반복하지 않는다.

이번 같은 source1563 관련8파일 **197 수집/실행/통과**, fail/error/skip0·경고2·collection/JUnit exact·새 `/tmp` PG 정리 확인이다. 이번 전수 수집/실행0·직전596파일17,291 수집만·SQL/lock63/원본11/frozen45/native70/직전74증거 보존이다.

## v0.605 이력 — 최신 후보2 실제 공급 완료·scope 만료/Absent152 대조

[실제 수용·다음 조건](../../design/live-publisher-image-acceptance-v0605.md)/[검증](../../evidence/live-publisher-image-acceptance-v0605-2026-10-12.json). 후보 재빌드0·actual TLS/import/ref-content/CPU smoke2/원래 임시10 UID 부재·독립 post-cleanup2·source8r2/current/원래 SHA·제품4/Secret/PVC/DB UID·managed TLS READ ONLY 중앙0 수용이다. 실제 Draft1·scope Absent152·namespace 부재/placement inactive를 확인·ready13 재사용0·새 예약/NRI/GPU/정산/SQL/권한/host 변경0이다. 이번 source1563 불변/pytest0·직전529pass/17,291 collect-only 보존·원본/frozen/native/직전73증거 유지·goal active다.

다음 **P1-O1/O2/O3**는 이미 공급한 최신 이미지2와 같은 프로젝트/클러스터에서 **현재 group/권한/예산·회수/승인 대조→기존 공식 새 immutable scope plan/apply·policy·Draft/placement의 유효 수명**을 준비하는 것이다. 기존 ID TTL 수정/재계획·expired metadata 실행·Unknown/hold/slot 해제·새 project 우회0이다. 변경될 namespace/UID/native source/권한/민감 목적지를 기존 승인과 대조해 live publisher4×2의 actual current/UID journal·v603 direct-parent를 연결→한 fresh original actual member/paired published-live Ready/whole/GPU/독립 반환·기존 비영 정산→실제 raw/ACK/current·다중 노드→same P2 공식 사용자/자격/복구→P3 배포/장애/backup/restore/RC·전수다. 마친 공급/closed FD/standalone 준비 수용 반복0·첫 배포판 미완료다.

## v0.604 이력 — bounded live publisher 구현·같은 환경 읽기·최신 후보2 준비

[구현·실패·실제 수준](../../design/live-observation-publisher-v0604.md)/[검증](../../evidence/live-observation-publisher-v0604-2026-10-12.json). closed readback-only relay는 유지하고 existing-only/no-create/no-repair/no-signer의 기존 outbox consumer·bounded 원문/archive/ACK 게시·system CPU/Secret/NP plan을 구현했다. actual same-install GET/TLS/current Draft/placement/Ready13/예산·readonly host input2/CNI SHA-only 회전2 수용·새 실제 예약/NRI/GPU/정산0이다. 최종 related529/신규32 통과·전체17,291 수집만·최신 후보2 offline/AMD CPU·ARM artifact 검증·35DB/SQL/lock/원본/frozen/native/직전72증거 보존·goal active다.

다음 **P1-O1/O2/O3**: 준비된 이 후보2의 실제 공식 공급/UID cleanup → live publisher4×2의 actual current/journal·v603 direct-parent 연결 → 한 fresh 수명 reserve/actual member/paired published-live Ready/whole/GPU/독립 반환·기존 비영 정산이다. 관측기 초기화가 만든 원래 outbox만 mount하고 pipeline 준비 전 reserve를 만들지 않는다. 마지막 scope expiry **2026-10-12T13:42:52.153424Z**를 현재 API/정책/deadline과 재검사하고 기존 공식 API/현재 권한·CAS에서만 수명 갱신/복구를 다룬다. 임의 TTL·Unknown/hold/slot 해제·project 우회·닫힌 FD 채택0이다. 실제 raw/ACK/current·다중 노드→same P2 공식 사용자/자격/복구→P3 운영/장애/backup/restore/RC·고정소스 전수·첫 배포판 미완료다.

## v0.603 이력 — same-original 실행·사용자별 관측 barrier 로컬 연결 완료

[구현·실패·실제 수준](../../design/runtime-serving-original-barrier-v0603.md)/[검증](../../evidence/runtime-serving-original-barrier-v0603-2026-10-12.json). 직접 원래 native pipe adapter와 실제 group/LWS/member에 묶인 live observer·node-v2 source·원래 ready/socket-plan SHA·기존 raw/headACK 현재 검사를 v600 순서에 연결했다. late/partial 응답·원본 보존/재발행 거절·명시 원복·현재성 경쟁·정상 Running/RV churn과 새 /tmp 실제 API/outbox의 commit 뒤 ACK 유실·reopen을 시험했다. 최종 related497/신규83 통과·전체17,259 수집만·실제 cluster/managed DB/예약·GPU/정산 변경0·SQL/lock·원본11/frozen45/native70/직전 증거71 유지·goal active다.

다음 **P1-O1/O2/O3**는 이미 공급한 이미지2/같은 source8/Ready13/Draft/승인 RBAC로 이 adapter의 실제 direct-parent/publisher/lifecycle·현재 UID/boot/deadline·원복 준비를 연결하고, 한 fresh 수명 reserve→actual scheduled member→paired published/live Ready→checked whole/GPU→독립 반환/기존 비영 정산을 수행하는 것이다. 실제 raw/ACK 유실·재전송·재시작/current·다중 노드→same P2 사용자/API/CLI/worker/자격/복구→P3 장애/backup/restore/runbook/RC/고정소스 전수다. 이번 LOCAL/TEST를 실제 authority로 해석하지 않고 완료 공급/권한/원본 준비 수용 반복·닫힌 FD 채택·Unknown timeout 해제0·첫 배포판 미완료다.

## v0.602 이력 — 후보2 실제 공급 완료·다음은 same-original 실행 연결

[실제 수용·현재 조건](../../design/nri-paired-image-acceptance-v0602.md)/[검증](../../evidence/nri-paired-image-acceptance-v0602-2026-10-12.json). 같은 승인/current UID·boot로 v601 이미지2의 실제 TLS/import/ref-content/CPU smoke·원래 UID 임시10 부재·독립 정리 뒤 ref/content2를 수용했다. 제품4/Ready13/source8r2·원래 파일/UID·native DB READ ONLY 중앙0 유지·새 NRI/user LWS/GPU/정산0·source1556 불변/이번pytest0·직전319pass/17,176 collect-only 보존·goal active다.

다음 P1-O1/O2/O3는 **이미 공급된 이 이미지2/기존 host/source8/Ready13/같은 Draft**의 실제 v601 publisher prefix/headACK·node-v2 lifecycle·같은 original native protocol adapter를 v600 순서에 연결하는 것이다. 준비 뒤 한 fresh 수명 reserve→actual scheduled member→paired Ready→whole/GPU→독립 반환/기존 비영 정산을 유지하고 raw/ACK 유실·재전송·재시작/current·다중 노드→same P2/P3/RC/전수로 진행한다. 이미지/권한/root/source 재공급·standalone 원본 준비 반복0·첫 배포판 미완료다.

## v0.601 이력 — node-v2 canary 신원·게시 prefix 현재성·후보2 준비 완료

[구현·실제 경계](../../design/nri-live-identity-prefix-v0601.md)/[검증](../../evidence/nri-live-identity-prefix-v0601-2026-10-12.json). renderer가 아닌 실제 canary의 공유 계정-only 누락을 보정하고 v2 node/등록 principal/current 신원·기존 중앙 원문/ACK prefix GET 검사를 연결했다. 정상 움직이는 tail을 불필요한 Ready 실패로 만들지 않으며 Gap/철회/ACK 유실은 거절·usage/release/원장/Credit 재사용이다. related319/신규26 통과·전체17,176 수집만·NRI AMD/ARM offline 후보2 준비/AMD 로컬 CPU smoke/ARM artifact 검증·실제 클러스터/NRI/GPU/정산0·goal active다.

다음 P1-O1/O2/O3는 **이 후보2의 현재 환경/승인 대조→기존 공식 공급/TLS/ref-content/CPU smoke/UID cleanup**이다. 이전 image의 v2 진입 거절을 hotpatch/재표시하지 않는다. 그 뒤 source/publisher prefix·node-v2 lifecycle·같은 native original adapter를 v600 순서에 연결하고 한 fresh 수명에서 reserve→actual scheduled member→paired Ready→whole/GPU→독립 반환/기존 비영 정산까지 유지한다. raw/ACK 유실·재전송·재시작/current·다중 노드→same P2/P3/RC/전수·마친 권한/host/source/후보 재준비0·첫 배포판 미완료다.

## v0.600 이력 — 통합 순서·in-flight 관측 Ready 로컬 구현 완료

[계약·실패·실제 수준](../../design/runtime-first-serving-sequence-v0600.md)/[검증](../../evidence/runtime-first-serving-sequence-v0600-2026-10-12.json). 같은 원래 frame2에 기존 admission/actual member/paired Ready/bind/activation/frontend 순서를 연결하고 read-only `ObserveReady`를 추가했다. 새 /tmp DB의 실제 API/worker·TEST native/NRI 구분·원본 유지/명시 원복/효과 중복 거절·중앙 중복 회계0이다. related353/신규63 통과·전체17,150 수집만·새 실제 GPU/정산0·기존 제품과 RBAC10의 GET-only 재검사/쓰기0·goal active·첫 배포판 미완료다.

다음 P1-O1/O2/O3는 **이 순서에 기존 실제 source/publisher/headACK 현재 검사·node-observer-v2 lifecycle와 같은 original native protocol adapter를 연결**하고, 준비 뒤 한 fresh 수명에서 reserve→same Draft actual scheduled member→paired Ready→whole/Create/Start/GPU→독립 반환/기존 비영 정산까지 유지하는 것이다. on-node Ready를 중앙 publisher 현재성·물리 권위로 승격하지 않는다. raw/ACK 유실·재전송·재시작/current·다중 노드→same P2/P3/RC/전수·마친 권한/공급/원본 준비 반복·닫힌 FD 채택·같은 승인 재질의0이다.

## v0.599 이력 — 실제 original 수명 수용 closed·다음은 한 수명의 통합 실행

[설계·실제 경계](../../design/runtime-current-original-custody-v0599.md)/[검증](../../evidence/runtime-current-original-custody-v0599-2026-10-12.json). 같은 승인 holder2/private Memory credential·original FD frame2·native 두 frame의 native principal 검증/SSAR44/GET10/template/route-plan2·조기 activation 거절/원본 유지·정상 close2/FD 종료/namespace원복·독립 read4/UID 정리4를 수용했다. 현재closed·예약/사용자LWS/NRI/GPU/신호/SQL0·source1553 불변·이번pytest0/직전315pass/17,087 collect-only 보존·Ready13/source8r2/제품/Unknown/중앙0 유지·goal active·첫 배포판 미완료다.

다음 P1-O1/O2/O3는 같은 검증한 계약/현재입력/root/image/source/권한으로 **한 fresh original 수명 안에서 reserve→same Draft actual scheduled member→node-observer-v2 Ready→checked 첫 whole/Create/Start/GPU→독립 반환/기존 비영 정산까지 유지**하는 통합 실행이다. 이번 closed owner/FD 채택이나 단순 수명 준비 수용 반복0이다. raw/headACK/유실/재전송/재시작/current·다중 노드→same P2/P3/RC/전수·같은 승인 재질의0이다.

## v0.598 이력 — source8 입력 조합·CNI 현재성 해결·다음은 live 원본 FD

[설계·실패/실제 수준](../../design/runtime-current-cni-projection-v0598.md)/[검증](../../evidence/runtime-current-cni-projection-v0598-2026-10-12.json). actual GPU/인프라/PID1·kubelet 자원/DNS/보안 입력2·ARM CNI 외부 회전의 원래 identity/config/ELF/CA/UID와 native TLS principal 검증·SHA 한 필드 projection·source8 r2/current/layout/archive/key 조합을 수용했다. 공식 readonly tool·신규35/related315 통과·전체17,087 수집만·원문/자격/host/권한/예약/GPU/SQL 변경0·Ready13/제품/source/Unknown/중앙0 유지다. 이번 live 수명은 미착수·goal active·첫 배포판 미완료다.

다음 P1-O1/O2/O3는 같은 root·이번 current 입력/CNI projection으로 **예약 전 fresh original manager/primary/kubelet/credential FD 수명·실패 원복**→same Draft actual member·node-observer-v2 Ready→첫 Create/Start/GPU/raw/headACK/재전송/재시작/current·독립 반환/기존 비영 정산·다중 노드→same P2/P3/RC/전수다. 완료한 공급/권한/root/source 반복·닫힌 owner/FD 채택·같은 승인 재질의0이다.

## v0.597 이력 — 양 노드 root 최초 준비 완료·다음은 fresh 원본 FD 수명

[설계·실패/실제 수준](../../design/runtime-native-root-first-acceptance-v0597.md)/[검증](../../evidence/runtime-native-root-first-acceptance-v0597-2026-10-12.json). current parent/boot/manifest·exclusive mkdir0700/fsync·existing/partial 보존/restart 거절 구현·신규20/related239 통과·전체17,052 수집만이다. 같은 승인 범위를 exact state RW/manifest RO로 좁힌 dropALL/nohostPID/token/network/GPU CPU Pod2의 실제 empty root2 생성·terminal0/imageID/marker·독립 정리 전후 pin/empty·UID 정리4/부재4를 수용했다. 최초 NP dry-run 빈 배열 생략 거절/영속POST0·예비 wrapper 오류는 보존했다. source8r2/Ready13/제품/Unknown·중앙0 유지·host 신호/예약·GPU/SQL0·goal active·첫 배포판 미완료다.

다음 **P1-O1/O2/O3**는 같은 root pin과 설치/Draft/source/image/host로 **예약 전 fresh original manager/primary/kubelet/credential FD 수명·실패 원복**→actual scheduled member·node-observer-v2 Ready를 첫 Create/Start 전에 연결→GPU/raw/headACK/재전송/재시작/current·독립 반환/기존 비영 정산·다중 노드→same P2/P3/RC/전수다. 완료한 mkdir/권한/공급 반복·닫힌 owner/FD 채택·빈 root/Pod 성공을 물리 권위로 승격·같은 승인 재질의0이다.

## v0.596 이력 — 입력 공식 수집기 완료·다음은 root 최초 준비와 fresh 수명

[설계·실패/실제 수준](../../design/runtime-first-input-collector-v0596.md)/[검증](../../evidence/runtime-first-input-collector-v0596-2026-10-12.json). 공식 strict/bounded 읽기 collector·atime-only 허용/나머지 내용·신원·dirfd 경합 거절·신규26/related207 통과·전체17,032 수집만이다. 최종 같은 source의 actual AMD/ARM 입력2는 성공했고 같은 prefix native-runc 부재2를 확인했다. 이전 token 만료 실패→같은 issuer 로컬token2 갱신→actual current/DB TLS READ ONLY 성공·Ready13/source8r2/Unknown/중앙0/제품image 불변·권한/host/예약/GPU/SQL 변경0이다. goal active·첫 배포판 미완료다.

다음 P1-O1/O2/O3는 같은 prefix의 **현재 parent/boot/manifest pin에 묶인 빈 native-runc 최초 준비2·fresh original manager/primary/kubelet/credential FD 수명·실패 원복을 예약 전에 연결**하는 것이다. 이어 same Draft actual admission/scheduled member·node-observer-v2 Ready를 첫 Create/Start 전에 연결→GPU/raw/headACK/재전송/재시작/current·독립 반환/기존 비영 정산·다중 노드→same P2/P3/RC/전수다. root 없음/빈 상태를 권위로 쓰거나 닫힌 owner/FD를 재채택하지 않으며 마친 RBAC/공급/source 반복·같은 승인 재질의0이다.

## v0.595 이력 — 권한 공급 완료·다음은 fresh 수명과 실제 LWS/NRI/GPU

[설계·실제 검증](../../design/catalog-native-permission-acceptance-v0595.md)/[검증](../../evidence/catalog-native-permission-acceptance-v0595-2026-10-12.json). 사용자 명시 RBAC10 승인으로 이전 차단 해소·목표 **active**다. 원래 plan/current owner/scope/consumer 검사로 POST10/DELETE0·재개0·actual own SSR2/GET20=200/SSAR20·installed CLI placement-check 성공을 수용했다. 기존 승인된 native member-graph GET-only4도 안전 검토 허용 뒤 공급·재개0·실제 GET5/SSAR13 수용, wrapper 정리 exit1과 task token leaf 별도 제거 exit0을 구분한다. policy2/Draft1/placement1/Ready13/source8r2/API586/ARM588/host/parent·Unknown과 중앙0 유지·reserve/host/GPU/SQL0이다. source1547 불변·related150 수집/실행/통과·이번 전수0·직전17,006 수집만 유지다.

다음 **P1-O1/O2/O3**는 같은 설치·원래 Draft로 **예약 전 fresh original 실행 수명/FD custody·실패 원복**→수정 operator admission/actual scheduled member·node-observer-v2 publisher/observer Ready를 첫 Create/Start 전에 연결→actual GPU/raw/headACK·유실/재전송/재시작/current·독립 반환/기존 비영 정산·다중 노드다. 이후 same P2 사용자/자격/복구→P3 fault/backup/restore/RC/고정소스 전수 실행·첫 배포판 미완료다. 닫힌 actor/FD 재채택·이미 완료한 metadata/권한/공급 반복·같은 승인 재질의0이다.

## v0.594 이력 — 당시 첫 예약 전 실제 catalog 의존성 gate 연결·승인 차단 (v595 해소)

**당시 목표 상태(2026-10-12): blocked (v595에서 해소).** 같은 catalog RBAC10 특정 승인이 세 연속 목표 turn까지 도착하지 않았고, current GET10=404·원래 API UID/image 유지·클러스터 쓰기0을 확인했다. v594의 독립 필수 보정/검증은 완료·아래 두 번째 turn/active는 당시 이력이다. 남은 actual P1→same P2/P3/RC는 해당 권한을 필요로 한다. 선택 구현/재준비·시험 반복/권한 우회0이다. 재개 시 원래 plan의 현재 만료/승인/UID를 재심사한다. [운영 상태](../../design/status.md)를 우선한다.

[구현·시험·현재 미완료](../../design/user-serving-catalog-pre-reservation-v0594.md)/[검증](../../evidence/user-serving-catalog-pre-reservation-v0594-2026-10-12.json). 기존 non-binding GET을 official admission의 reserve 앞에 연결해 known catalog 거절 때 불필요한 예약/hold/network PATCH를 만들지 않는다. positive 이후 기존 prepare/worker/native 재심사·30초·Unknown·중앙 회계 유지·새 권한/SQL0이다. related178/신규16 통과·전체17,006 수집만·actual helper GET503/예약0·grant/GPU/정산0이다.

다음 P1-O1/O2/O3는 **같은 v593 catalog RBAC10 특정 승인**→원래 plan/current execute·실제 own GET/SSAR/placement-check→기존 Draft·수정 operator script·예약 전 original custody/원복·actual member/observer Ready→GPU/raw/headACK/재전송/current·독립 반환/기존 비영 정산/다중 노드→same P2/P3/RC/전수다. 이전 정책/Draft/배치/예산/image/source/parent를 재생성하지 않는다. 같은 승인 차단 두 번째 turn·독립 필수 결함 보정 완료·첫 배포판 미완료다.

## v0.593 이력 — 실제 policy/Draft/placement 완료·다음은 catalog 권한

[설계·정확한 재개 범위](../../design/official-user-serving-foundation-v0593.md)/[검증](../../evidence/official-user-serving-foundation-v0593-2026-10-12.json). 기존 승인 요청은 해소되어 same-install 공식 CLI policy2/Draft1/placement generation1·profile expected Reserved2를 실제 게시했다. local239/신규2·전체16,990 수집만이다. actual consumer GET20=403·현재 owner canonical catalog RBAC10 준비, execute는 구체적 영속 권한 승인 부족으로 프로세스 전에 거절·POST0/우회0이다.

다음 **P1-O1/O2/O3**는 같은 v580 route SA/Ready13 scope의 기존 canonical RBAC10 특정 승인→원래 plan/current execute·own GET/SSAR/placement-check 수용→예약 전 original custody·actual member/node-observer-v2 Ready→실제 GPU/raw/headACK/재전송/current·독립 반환/기존 비영 정산·다중 노드→same P2/P3/RC/전수다. 완료한 정책/Draft/배치·quota/Credit·image/source/parent 준비를 반복하지 않는다. Unknown·scope/host/GPU/DB 쓰기0·첫 배포판 미완료다.

## v0.592 이력 — 공식 준비 CLI 확인·동일 특정 승인 대기

[준비 runbook](../../design/official-user-serving-cli-preparation-v0592.md)/[검증](../../evidence/official-user-serving-cli-preparation-v0592-2026-10-12.json). existing installed help6/TLS GET4·local related134를 수용했고 개인 mutation driver/새 준비 도구를 추가하지 않았다. product source1547/권한/예산/정책/host/DB 변경0·actual NRI/GPU/정산0이다. 다음은 v591과 같은 policy1→2/첫 Draft·placement 승인 후 공식 CLI→original custody·actual member/observer→GPU/raw/headACK/기존 정산/다중 노드→same P2/P3/RC/전수다. 이미 있는 quota/Credit/명령을 다시 구현하지 않는다.

## v0.591 이력 — paired NRI 신원/시간 구현·정책 변경 승인 대기

[설계·정정·미완료](../../design/nri-node-scoped-identity-v0591.md)/[검증](../../evidence/nri-node-scoped-identity-v0591-2026-10-12.json). node-scoped receipt2/GET-only/두 source 원래 journal·100초/150초·legacy8 동일을 구현했다. 관련306/신규17·전체16,988 수집만·actual 신규 NRI/GPU/정산0이다. 개인 Credit 숨김과 관리자 quota 범위를 부재로 해석한 것을 정정했고 실제 기존1M/사용자 quota/가격을 확인·변경0이다.

다음 P1은 같은 프로젝트9a97/pool e169/Ready13의 policy1→2(registry docker.io, AMD+ARM, scope 이하 만료)/첫 Draft·placement 특정 승인이다. 자동 검토가 실제 쓰기 명령의 프로세스 시작 전에 거절했고 우회하지 않았다. 승인 후 기존 설치/source/image/parent를 재사용해 original custody/actual scheduled member→source/publisher/observer Ready→실제 GPU/raw/headACK/재전송/current·독립 반환/기존 정산·다중 노드→P2/P3/RC/전수다. 기존 예산/quota/Unknown·project/scope/host 변경0·첫 배포판 미완료다.

## v0.590 이력 — ARM lifecycle/host 부모 차단 해소·실제 관측 연결이 다음

[구현·실제 영향·미완료](../../design/arm-live-session-preconditions-v0590.md)/[검증](../../evidence/arm-live-session-preconditions-v0590-2026-10-12.json). actual TLS의 ARM lifecycle 고정 거절 보정/GET8 수용·v2 유지, 같은 승인 exact parent에 누락 root mkdir1/원래 UID CPU 객체 정리/독립 stat 수용이다. source8r2/제품/current/595SHA/중앙0 유지·socket lease/NRI/GPU/정산0이다. related215 통과/신규24·전체16,971 수집만이다.

다음 **P1-O1/O2/O3**는 같은 설치·기존 image588·지금 존재하는 parent/host-impact를 재사용해 예약 전 original custody/현재 권한/원복→actual admission/Submitted scheduled member→prospective stage/register/publisher/observer Ready를 first Create/Start 전에 연결하는 것이다. 이어 실제 GPU/raw/headACK·유실/재전송/재시작/current·독립 반환/기존 비영 정산/다중 노드→same P2/P3/RC/전수다. 마친 mkdir/공급/타입을 반복하지 않으며 첫 배포판 미완료다.

## v0.589 이력 — 타입 보정 완료·같은 설치 실제 관측 연결이 다음

[구현·시험·수용 경계](../../design/arm-offline-typed-streams-v0589.md)/[검증](../../evidence/arm-offline-typed-streams-v0589-2026-10-12.json). builder 타입 오류5 보정/target5 통과·실패4 추가·related409 통과/전체16,947 수집만이다. 기존 ARM image bytes/readonly 결과 보존·새 build/cluster 요청/SQL/회계0이다.

다음 **P1-O1/O2/O3**는 same v580/Ready13/API586/a762/source8r2/기존 ARM image로 original custody·현재 권한/배치→actual admission/Submitted scheduled member·prospective observer/publisher Ready→first GPU/실제 raw/headACK·유실/재전송/재시작/current·독립 반환/기존 비영 정산/다중 노드다. 이후 same P2/P3/RC/전수 실행·첫 배포판 미완료다. 이미 마친 타입 보정/공급을 다시 다음 작업으로 사용하지 않는다.

## v0.588 이력 — ARM coherent observer 공급·CPU 수용

[수용 수준·미완료](../../design/arm-observer-offline-acceptance-v0588.md)/[검증](../../evidence/arm-observer-offline-acceptance-v0588-2026-10-12.json). same pilot의 ARM assembler/verify·명시 v3 architecture/common validator·legacy v2 AMD 유지, 실제 TLS/import/ref-content·canonical alias·새 UID CPU smoke/known UID cleanup을 수용했다. 관련405 통과/신규58·전체16,943 수집만이다. API586/a762/native source8r2/Unknown 보존·actual NRI/GPU/정산0이다. 새 builder mypy IO/None 오류5는 미완료다.

다음 **P1-O1/O2/O3**는 타입 보정/정적 회귀→이미 공급한 같은 ARM image/ref와 같은 설치에서 original custody/admission/actual Submitted member/prospective observer Ready→first GPU/raw/headACK/유실·재전송·재시작/current→독립 반환/기존 비영 정산·다중 노드→same P2/P3/RC/전수다. 공급·source/epoch를 반복하거나 metadata/fixture를 물리 권위로 쓰지 않는다.

## v0.587 이력 — 준비된 image 실제 공급·같은 설치 current 완료

[구현·실제 수용](../../design/prospective-image-pilot-acceptance-v0587.md)/[검증](../../evidence/prospective-image-pilot-acceptance-v0587-2026-10-12.json). 같은 v580/Ready13에 이미 준비한 image586/source25ea를 TLS/import/ref-content/CPU smoke·공식4Deployment/Secret CAS/Ready·멱등으로 공급했다. 원래 Deployment/Secret/PVC/DB UID·비-release 설정·source8 revision2와 Unknown 보존이다. 관련364 실행/통과·신규10·전체16,885 수집만이며 actual 관측/GPU/정산0이다.

다음 **P1-O1/O2/O3**는 같은 현재 설치/image586/a762/source8을 재사용해 ARM NRI observer·stage/runtime coherent offline 공급→original custody/같은 설치 actual admission/member/prospective observer Ready→first GPU/raw/headACK/유실·재전송·재시작/current→독립 반환/기존 비영 정산·다중 노드→same P2/P3/RC/최종 전수다. 준비/공급 완료한 AMD image와 source를 반복하지 않으며 첫 배포판은 미완료다.

## v0.586 이력 — 양 노드 공급·같은 source ID8 CAS 완료

[수용 수준·다음 필수 경로](../../design/prospective-host-source-acceptance-v0586.md)/[검증](../../evidence/prospective-host-source-acceptance-v0586-2026-10-12.json). 같은 v580/Ready13에 offline payload709/ELF6·a762 prefix를 공식 공급하고 기존 source8을 same-ID CAS1→2·replay/FIRST/current·옛 이력 보존으로 연결했다. actual403/412/401 각8·이력/audit/idempotency16·중복0·원래 UID Pod4/정책4 정리 후 독립 current·Unknown 보존이다. 관련479 실행/통과·전체16,875 수집만이다. 실제 제품image579 유지·AMD 후보image586 준비만·ARM observer image 미공급·actual 관측/GPU/정산0이다.

다음 **P1-O1/O2/O3**는 같은 설치/Ready13/이미 설치한 a762/source8 revision2를 재사용한다. 준비된 AMD 후보 image의 공식 공급·ARM observer coherent offline 공급→original custody/같은 설치 actual admission/member/prospective observer Ready→first Create/Start/GPU·actual raw/headACK/유실·재전송·재시작/current→독립 반환/기존 비영 정산·다중 노드→same P2/P3/RC/최종 전수다. 새 설치/scope/source ID 반복·producer 불변인데 epoch 회전·이미 공급한 root/rebuild 반복·역사 backfill·선택 확대0·**첫 배포판 미완료**다.

## v0.585 이력 — prospective source 로컬 구현·기존 원문/ACK 연결

[계약·수용 수준](../../design/nri-prospective-source-v0585.md)/[검증](../../evidence/nri-prospective-source-v0585-2026-10-12.json). 별도 scheduled/Pending·실제 caller UID·사전 node pin·CID 없는 prospective/v1을 구현했다. history/물리/fence/회계/실행 false·strict live/v1 유지·기존 creator/wire/stage/outbox/intake·CLI 재사용이다. local TEST callback CID/raw5·ACK 유실/재시작/lookup·POST5/ACK5/중복0을 수용했다. 관련453 실행/통과(신규63)·전체16,875 수집만이다. actual source8/Ready13/두pilot/Unknown 보존·actual observer/raw/GPU/정산0·보정미설치다.

다음 **P1-O1/O2/O3**는 같은 설치/native source8의 보정을 coherent offline 공급하고 실제 producer/build 변경시에만 기존 same-ID CAS·옛 이력을 유지하는 것이다. original custody→공식 same-install admission/actual Submitted/scheduled UID/member→prospective observer Ready→first Create/Start/GPU·actual raw/headACK/유실·재전송·재시작/current→독립 반환/기존 비영 정산·다중 노드→same P2/P3/RC/최종 전수다. hotpatch/옛 ELF 재표시·별도 설치/scope/source ID 반복·CID/과거 Start 발명·선택 확대0·**첫 배포판 미완료**다.

## v0.584 이력 — NRI node 사전 pin·prospective 준비 의존성

[구현·실행 순서](../../design/nri-prior-node-pin-v0584.md)/[검증](../../evidence/nri-prior-node-pin-v0584-2026-10-12.json). workstation1 고정 대신 node name/UID/boot/runtime 사전 pin을 필수로 현재 대조하고 두-rank graph 선택·exact Pod2·기존 live/CID 조건을 유지했다. 신규25·관련262 실행/통과·전체16,812 수집만이다. actual source8/Ready13/제품4/원문/키/Unknown 보호는 유지했고 actual NRI/관측 원문/GPU/정산0·보정 미설치다. 기본 mypy import3파일51오류와 target 통과를 구분한다.

다음 **P1-O1/O2/O3**는 현재 Running/CID handoff와 별개로 **실제 Submitted LWS/scheduled Pod UID·사전 node pin에 묶는 versioned prospective binding**이다. 미래 CID/UID나 과거 Start를 생성하지 않는다. 같은 v580/Ready13/a33/source8·original custody→공식 same-install admission/member→prospective observer/publisher Ready→first whole/GPU·actual raw/headACK/유실·재전송·재시작/current→독립 반환/기존 비영 정산·다중 노드→same P2/P3/RC/최종 전수다. source 재준비/회전·legacy CPU 별도namespace·선택 확대0·**첫 배포판 미완료**다.

## v0.583 이력 — 같은 설치 독립 source8 최초 수용

[실제 수용·미완료 경계](../../design/independent-source-first-acceptance-v0583.md)/[검증](../../evidence/independent-source-first-acceptance-v0583-2026-10-12.json). 같은 v0580/Ready13/a33에 공식 material/register/replay/FIRST로 새 독립 source8·binding2를 수용했다. actual403/412 각8·독립 helper 정리 전후 current/파일SHA 동일·중앙 등록이력/audit/idempotency 각각8/중복0·원래 UID Pod-first 정리·기존 source13/4/두pilot/Unknown 보존이다. 관련385 실행/통과·전체16,787 수집만이다. raw/ACK/session·실행/정산은 아직0이다.

다음 **P1-O1/O2/O3**는 **이 source8와 같은 설치/Ready13/a33**의 prospective NRI/live node/device observer·publisher→같은 API/TLS·original live custody→actual raw/headACK/유실·재전송·재시작/current→GPU/독립 native 반환/기존 비영 정산·다중 노드다. 과거 source/누락을 소급하지 않는다. 이후 same-install P2→P3 운영/fault/backup/restore/RC/최종 전수다. 완료한 source 준비/회전·host 공급·새 설치/scope/rebuild·선택 기능을 반복하지 않으며 **첫 배포판/actual GPU/정산 미완료**다.

## v0.582 이력 — 같은 설치 양 노드 host 공급 수용

[실제 수용·미완료 경계](../../design/independent-host-acceptance-v0582.md)/[검증](../../evidence/independent-host-acceptance-v0582-2026-10-12.json). 같은 v0580/Ready13과 이미 준비한 capsule을 재사용해 AMD/ARM 새 a33 prefix 실제 공급·payload708/CLI27/layout29/CNI6/RO archive·원래 UID 임시 정리·정리 후 readback을 수용했다. 옛 prefix19/15/source371/112/키·제품4/Secret/scope11·기존두pilot/Unknown hold180 보호를 유지했다. 원래 runtime·source/key 등록·daemon/CNI/GPU 실행·회계 변경0이다. 관련311 실행/통과·전체16,787 수집만이다.

다음 **P1-O3**는 **이미 설치한 이 prefix/같은 scope**의 fresh 독립 native source8/NRI/publisher→같은 API/TLS·original live custody→actual raw/headACK/응답 유실·재전송·재시작/current→GPU/독립 반환/기존 비영 정산·다중 노드다. 과거 source/누락을 새 DB에 소급하지 않는다. 이후 same-install P2 사용자/제한 자격/복구→P3 배포/fault/backup/restore/RC/최종 전수다. host 공급 재반복·새 설치/scope/rebuild·선택 기능·동일 승인 재질의0이며 **첫 배포판/actual GPU/정산 미완료**다.

## v0.581 이력 — 같은 설치 scope 정상 복구·native 제한 자격 수용

[실제 scope·복구 계약](../../design/independent-scope-recovery-v0581.md)/[검증](../../evidence/independent-scope-recovery-v0581-2026-10-12.json). 기준 `7de8f83` / schema062·같은 v0580/imagev0.579/source03df041. actual installed CLI/TLS의 사용자403·관리자 plan/replay·stale412를 수용했다. pause 중 종료 Pod와 Apply의 경쟁으로 같은 scope Unknown11/원래 Apply Failed9/create_attempts0가 됐고, **불변 실패 이력을 보존한 공식 reconcile→owner prepare/execute/verify**로 같은 scope **Ready13/원래11객체**를 수용했다. SQL reset/새scope/예산·물리 해제0이다.

공식 worker-access는 해당 known resourceNames **GET/DELETE-only** 역할/Binding4개다. cluster-wide CREATE/bind/escalate0·현재 scope-worker 원래 full spec CAS 복구/새Pod Ready·다른3제품 Pod UID 불변이다. 실제 native CA/TLS·600초 executor/workload 토큰으로 SSR2/SSAR15 허용·거절을 확인하고 private leaf를 제거했다. 원래 plan/apply key replay·same Failed/Done command2·중복0·현재 scope Pod/workload/group/hold/authority/usage/ledger0·기존두pilot/Unknown hold180·CreditExposureUncertain 유지다. 원래 로컬 DB relay만 terminal0·listener 부재로 정리했고 역사적 다른 proxy 디렉터리는 보존했다.

owner CLI는 알려진 local scope Problem code9개만 출력하고 message/details/미지·원격 code는 type-only로 남긴다. 최종 관련4파일 **73 수집/실행/통과**(신규12·JUnit156.490초·동일 source·collection/JUnit exact·fail/error/skip0·경고2), 전체583파일 **16,787 수집만/전수 실행0**이다. 예비61·조정 harness의 UID/종료 관찰·Failed prepare/초기 wrapper/purpose 충돌·역사적 proxy 가정 거절은 보존하며 합산0이다. 새 /tmp PG 종료·SQL/lock63/원본11/frozen45/native70/signed history·기존source1,539 중 script/TEST2 외·직전49증거/private8,797 보존·35DB 접촉0이다.

현재 payload708/wheel7/의존성31·source-bound AMD/ARM ELF6/upstream1409의 v6 capsule을 준비·로컬 stage/target/AMD offline CLI 검사했다. 후보prefix a33daf4d…는 **준비물이며 host 설치0/source8등록0/actual GPU0**이다. 기존 host570/source13·4/원문·키는 그대로다.

**다음 개발·시험:** 같은 v0580/Ready13 scope와 이미 준비한 capsule을 재사용해 검토된 새 prefix host 공급·독립 native source8/NRI/publisher의 새 API/TLS 연결→예약 전 original live custody→실제 raw/headACK/재전송/current→GPU/독립 반환/기존 비영 정산·다중 노드→같은 P2 사용자/제한 자격/복구→P3 운영/fault/backup/recovery/RC/최종 전수다. 또 새 설치/scope/공급물 재빌드 반복·선택 확대·같은 승인 재질의0·**첫 배포판/실제 GPU/반환/정산 미완료**다.

## v0.580 이력 — 공식 create-only 설치·독립 실제 API/CLI/DB 수용

[실제 설치·계약](../../design/create-only-independent-install-v0580.md)/[검증](../../evidence/create-only-independent-install-v0580-2026-10-12.json). 기준 `03df041` / schema062. 공식 create-only installer는 기존 renderer/current 권한·UID·private 불변 journal을 재사용한다. 원래 intent가 있는데 GET 부재면 Unknown으로 멈추며 자동 재CREATE/patch/delete·회계기/SQL 추가0이다. replay의 현재 CREATE 권한·exact UID/spec/Secret·Job owner/spec/image/terminal0·migrate→owner bootstrap→check 순서를 유지한다.

이미 승인된 독립 product/trial **v0580**를 생성하고 고정 **imagev0.579/source03df041**를 offline wheel7/payload708/의존성31/CLI27→TLS/import/ref/content→CPU smoke로 공급했다. 새 PostgreSQL5Gi/archive1Gi·별도 DB/API/OIDC TLS/신원·세 Job terminal0·제품4 Ready/restart0·module13 SHA·TLS health200·분리5역할 schema062/native DB TLS READ ONLY·실제 installed gpuctl 운영자/사용자 whoami를 수용했다. 전송 원래 Popen terminal0·임시 import4/CPU smoke1만 원래 UID로 정리했고 이미지/설치/PVC/원문·키는 보존했다. 새 RBAC/host source/native/GPU/source epoch 변경0이다.

기존 두 pilot의 선택16 UID/spec/Secret hash와 원래 node boot/helper를 보존했다. 기존 v0457의 등록2+6·원문/계량/정산/usage/ledger0·ApiAbsent/Unknown hold180·CreditExposureUncertain409는 그대로다. 새 설치의 중앙 실행/hold/authority/usage/ledger0·Credit enabled는 과거 반환 증명이 아니다. 과거 source/Unknown을 새project/같은DB로 우회하지 않았다.

최종 관련4파일 **78 수집/실행/통과**(신규31·동일 source·collection/JUnit exact·fail/error/skip0·경고2), 전체583파일 **16,775 수집만/전수 실행0**이다. 예비24/24/25·잘못된 TEST 파일명 exit4/실행0·조기 smoke cleanup receipt/잘못된 Observe 거절은 보존하며 합산0이다. 정상 같은 UID Delete reconciliation은 추가 DELETE 없이 완료했다. 새 /tmp PG 종료·기존source1,537 불변/신규script·TEST2의 현재1,539·native70/SQL·lock63/원본11/frozen45/서명 이력·직전48증거/private8,399 보존·35DB 접촉0이다.

**다음 개발·시험:** **이 v0580 설치를 재사용**해 공식 scope/RBAC·허용 program/placement와 한 coherent host 공급·독립 native source8/NRI/publisher를 새 API/TLS 목적지에 연결한다. 예약 전 original live custody→실제 raw/headACK/재전송/current→GPU/독립 반환/기존 비영 정산·다중 노드→같은 설치 P2 사용자/자격/복구→P3 fault/backup/recovery/RC/최종 전수다. 또 새 설치/준비 반복·선택 확대·같은 승인 재질의0이며 **실제 GPU/반환/정산과 첫 배포판은 미완료**다.

## v0.579 이력 — 노드별 native authority·원래 NRI 신원 연결

[구현·계약](../../design/node-authority-bindings-v0579.md)/[검증](../../evidence/node-authority-bindings-v0579-2026-10-12.json). 기준 `cfaec45` / schema062. P1-O3의 global native binding 가정을 **노드별 exact scope/boot/devices/binding**으로 보정하고 closed acceptance/v2 node map을 연결했다. 원래 global layout의 v1 영수증은 보존한다. NRI는 별도 live bundle digest이며 원래 불변 link pin과 exact group/attempt/rank/node/boot/Pod/CID로 native 원문에 연결한다. 기존 current registration/epoch/head·독립 source/key·CAS·멱등성·불변 provenance·중앙 usage/release·원장/Credit·원자 감사 유지, 새 endpoint/SQL/회계기0이다.

최종 관련14파일 **239 수집/실행/통과**(신규27·동일 source·collection/JUnit exact·fail/error/skip0·경고2), 전체582파일 **16,744 수집만/전수 실행0**이다. 예비68 통과/source drift는 보존하며 최종에 합산0이다. 새 /tmp PG 종료·기존source1,536 중 구현7/TEST helper2 외 불변·신규TEST1의 현재source1,537·native70/SQL·lock63/원본11/frozen45/서명 이력·직전47증거/private8,304 보존·35DB 접촉0이다.

실제 GET/API/native DB TLS READ ONLY에서 같은 제품4 Ready/Secret/API·DB Pod/node boot/helper·imagev0.576/source18d88f7·host570/source13·4·원문/session/link/계량/정산/usage/ledger0·ApiAbsent/Unknown hold180·CreditExposureUncertain409를 유지했다. 현재 공개 등록8을 새 **로컬 pure gate/TEST reader**에 대조해 노드별 layout·boot 일치를 수용했지만 실제 raw/ACK/allocation/fence 수용은 아니다. 신규 보정 미설치·host/source/epoch/권한/GPU 변경0·기존 과거 원문 backfill/Unknown 해제0이다.

**다음 개발·시험:** P1-O3 이미 승인된 기존 pilot 보존/독립 신규 설치의 exact 대상·자격 목적지·host 변경분을 대조하고 고정 보정의 coherent offline API/worker/relay 공급→prospective original native/NRI/publisher 전 수명과 실제 raw/headACK/current→GPU·독립 반환/기존 비영 정산·다중 노드다. 기존 Unknown은 보존하며 이미 승인된 기존 pilot 보존/독립 신규 설치 수용의 대상·민감 목적지·host 변경분을 대조한다. 새project/같은DB 예산 우회·같은 승인 재질의·선택 확대0이다. 그 설치 P2 공식 사용자/자격/복구→P3 fault/backup/recovery/RC/최종 전수·**첫 배포판과 실제 GPU/반환/정산은 미완료**다.

## v0.578 이력 — 실제 authority 입력 가능성·예산 preflight

[구현·실제 재현](../../design/user-serving-authority-feasibility-v0578.md)/[검증](../../evidence/user-serving-authority-feasibility-v0578-2026-10-12.json). 기준 `ce7b7b6` / schema062. 공식 첫 admission 도구가 기존 **비변경·비구속 :preflight**를 예약/placement/네트워크 전에 읽어 deployment/revision/owner·quota/Credit/권위 false를 대조한다. 알려진 tenant Unknown이면 reserve intent 없이 중단하고, positive preview 뒤 Unknown 경쟁은 기존 원자 reserve가 재심사한다. 새 endpoint/회계/SQL·권한/host/GPU 효과0이다.

현재 실제 imagev0.576/source18d88f7·host570/source13·4/같은 Ready4·Secret/API·DB/node/helper를 유지했다. 공식 관측/계량 GET·native DB TLS READ ONLY와 원래 source8 directory/pin/public 등록·SQLite mode=ro에서 **등록2+6/원문·ACK0**을 확인했다. runtime link/계량 source/report/후보/settlement/usage/ledger0·Unknown hold180·기존 tenant CreditExposureUncertain409다. 원래575 frame2는 activation/frontend 미시도·정상 close였으며 재채택0이다. 이 자료를 NeverAllocated/GPU 반환으로 승격하거나 새 source로 과거를 소급하지 않는다.

실제 source8의 binding은 노드 안4개 동일/노드 사이2개 상이하다. 기존 relay pure source-set gate의 **AuthoritySourceScopeMismatch**를 이 public metadata와 명시적 TEST reader로 재현했다. global binding 가정이 prospective 멀티노드 relay/중앙 후보·bridge도 막는다. 이 재현은 actual 원문/권위 수용이 아니다.

최종 관련5파일 **132 수집/실행/통과**(신규11·동일 source/collection-JUnit exact·fail/error/skip0·경고2), 전체581파일 **16,717 수집만/전수 실행0**이다. 예비61의60/TEST placement 누락1·보정 경쟁1·진단 table/row adapter 오류는 보존하고 합산0이다. 새 /tmp PG 종료·기존 source1,536 중script/TEST2만 변경·native70/SQL·lock63/원본11/frozen45/서명 이력·직전46증거/private8,208 보존·35DB 접촉0이다.

**다음 개발·시험:** P1-O3 node-specific authority binding을 닫힌 versioned relay receipt/headACK/재시작→중앙 rank별 runtime/allocation/release candidate→기존 settlement bridge로 일관 연결한다. within-node 신원/boot/device/binding·source/key 독립성·현재성/CAS·원자 회계/감사를 유지하고 legacy raw/receipt는 보존한다. 없는 과거 원문을 이 수정으로 생성하지 않는다. prospective 실제 권위/NRI/계량 publisher/full lifetime→GPU·적격 반환/비영 정산·다중 노드→same-install P2→P3/RC/최종 전수다. 필요 시 이미 승인된 기존 pilot 보존/독립 신규 설치 수용의 대상·민감 목적지·host 변경분을 대조한다. 새project/Credit 우회·같은 승인 재질의·선택 확대0·**첫 배포판과 실제 GPU/반환/정산 미완료**다.

## v0.577 이력 — 같은 설치의 실제 cleanup UID 복구·offline 반영

[실제 범위·계약](../../design/user-serving-cleanup-pilot-acceptance-v0577.md)/[검증](../../evidence/user-serving-cleanup-pilot-acceptance-v0577-2026-10-12.json). 기준 `18d88f7` / schema062. 고정 제품source18d88f7의 **imagev0.576**·wheel7/payload708·의존성31/CLI27을 network-none 검사→승인된 TLS 전송/원래 import journal·ref/content→CPU smoke→같은 설치4Deployment/Secret image·release-only CAS/Ready4로 수용했다. closed rollout의 검토된 v0.576만 추가하고 비-release bytes·원래 Deployment/Secret/PVC/DB Pod·node/helper를 보존했다. API/worker Pod는 정상 교체됐다. DB migrate/새 RBAC·host/source/epoch·회계기0이다.

기존 실제 Unknown 하나에서 공식 owner stop→현재 비관리자403→공식 gpuctl recover-object/current twoGET/CAS를 수용했다. 원래 command/lease1·LWS UID의 **cleanup-only** receipt/revision5·동일 key replay를 보존했다. 기존 worker 첫 Delete Unknown→같은 Delete command의 정상 journal 조정→Done/epoch3·group ApiAbsent·배포ExecutionUnknown6이다. 정리 뒤 replay/비관리자403과 native DB TLS READ ONLY에서 UID event1/감사1/Delete1, 원래 CreateUnknown1/Cancelled1·reservation/hold 각각 Unknown1/Released3·authority/usage/ledger0을 확인했다. LWS404/Pod0를 GPU 반환/fence/정산으로 쓰지 않고 admission policy/원문·키·이력을 보존한다. 최초 read-only /tmp CLI 준비 실패는 POST0이며 같은 private tmpfs 자격leaf를 정상 정리했다. 실제 관리자 철회는 미실행/로컬 증거와 구분한다.

최종 관련10파일 **320 수집/실행/통과**(신규4·동일 source·수집/JUnit316 literal ID exact+합성 certificate4 계약 ID 대응·fail/error/skip0·경고2), 전체581파일 **16,706 수집만/전수 실행0**이다. 예비316·초기 closed 입력 거절·조기 import/receipt/DB Done 기대 거절은 보존하며 합산0이다. 직전379와 중복29도 더하지 않는다. 새 /tmp PG 종료·source1,536 중script/TEST2만 변경·native70/SQL·lock63/원본11/frozen45/서명 이력·직전45증거/private7,807 보존·기존35DB 접촉0이다.

**다음 개발·시험:** P1-O3 이 실제 attempt의 독립 allocation/fence/raw/headACK·재전송/current·적격 반환과 기존 중앙 Unknown resolution/비영 정산이다. APIAbsent/cleanup UID를 반환 권위로 대체하거나 새 project/Draft로 우회하지 않는다. 현재 권위 충족 뒤 actual checked/fresh/whole/GPU·다중 노드→같은 설치 P2 사용자/자격/복구→P3 운영/RC/최종 전수다. 같은 승인 재질의·선택 UI/지원 확대0·**첫 배포판과 실제 GPU/반환/정산 미완료**다.

## v0.576 이력 — 취소 Unknown의 공식 cleanup 객체 UID 복구

[계약·현재성 경계](../../design/user-serving-cleanup-object-recovery-v0576.md)/[검증](../../evidence/user-serving-cleanup-object-recovery-v0576-2026-10-12.json). 기준 `056f2ee` / schema062. 공식 API/Client/CLI recover-object는 현재 관리자·revision/key·원래 Unknown Create/lease·취소된 실행을 재심사하고, 고정 catalog/원래 manifest의 두 GET과 네트워크 뒤 CAS로 **cleanup용 UID만** 기존 bind_uid/stop_group/Delete journal에 연결한다. Create Unknown/예약·Credit와 불변 이력을 유지한다. Running Unknown 재기동·caller 선택 URL/UID·새 권위/회계기/SQL migration·timeout 환불0이다. 만료 launch/owner submit 조건과 원래 UID 정리를 분리하되 현재 관리자·transport 권한을 replay까지 재검사한다.

최종 관련12파일 **379 수집/실행/통과**(신규29·JUnit601.460초·동일 source/collection-JUnit exact·fail/error/skip0·경고2), 전체581파일 **16,702 수집만/전수 실행0**이다. 초기20의18/TEST2 실패·예비26의25/TEST import1 실패·오류 파일명 exit4/실행0·source drift 관련379 통과는 보존하며 최종 합산0이다. 자체 새 /tmp PG 종료·직전44증거/private7,662·source1,536/native70/SQL·lock63/원본11/frozen45/서명 이력을 보존했다. 고정 source의 wheel7/payload708·새 venv 제품module7/CLI27 bridge 검증은 완전 wheelhouse/실제 pilot 수용이 아니다. 정적·설계/OpenAPI/CRI/diff7 검사를 통과했다.

실제 pilot은 이번 GET/API/events/native DB TLS READ ONLY만 수행했다. 기존 ExecutionUnknown4/group Unknown/LWS UID null·Create Unknown1/Cancelled1·reservation/hold 각 Unknown1/Released3·authority/usage/ledger0·제품4/Secret/API·DB Pod/node/helper를 확인했다. 실제 제품 image523·host570/source13·4를 유지했고 새 recovery는 **미설치/actual 실행0**이다. API404·객체 UID/삭제·fixture를 GPU 반환/fence/정산으로 쓰지 않는다.

**다음 개발·시험:** 고정 source의 같은 설치 offline API/worker 보정 공급→이 실제 Unknown의 공식 recover-object·원래 UID 조건부 Delete/관측·replay/권한 철회 거절과 Unknown 회계 보존→독립 allocation/fence/raw/headACK/재전송/current·적격 반환/기존 비영 정산이다. 현재 권위 충족 뒤 actual member/checked/fresh/whole/GPU·다중 노드→같은 설치 P2 사용자/자격/복구→P3 운영/RC/최종 전수다. 새 Draft/project/source 우회·같은 승인 재질의/선택 확대0·**첫 배포판과 실제 GPU/반환/정산 미완료**다.

## v0.575 이력 — 실제 LWS Create·CPU 수량 대응과 Unknown 보존

[구현·실제 영향](../../design/user-serving-actual-create-cpu-projection-v0575.md)/[검증](../../evidence/user-serving-actual-create-cpu-projection-v0575-2026-10-12.json). 기준 `a9bd3e5` / schema062. 같은 사용자·프로젝트·Ready scope3에 새 공식 Draft/배포별 placement1을 구성하고 dependency-check를 수용했다. 양 노드 fresh original FD/manager/primary·native TLS SSR/SSAR22·GET5·current를 예약 전에 유지하고 실제 reserve→prepare→정책 UID/RV/spec CAS→route→사용자 start까지 수용했다. worker Create Unknown1·중앙 ExecutionUnknown4/group Unknown/LWS UID null이다. current GET의 실제 LWS UID와 양 노드 scheduled Pending Pod2를 확인했지만 actual member bind/checked/fresh/whole/SELF/GPU0이다.

실제 원래 manifest와 LWS는 CPU requests/limits 네 필드의 `1000m` 대 `1`만 달랐다. 기존 정확한 수량 파서·128자리 Decimal로 명시적인 CPU 필드만 비교하고 다른 값/metadata/UID/hash/명령/security·리스트 계약은 유지한다. generic projection·원래 manifest/hash·중앙 회계 변경0이다. Create/graph reader가 같은 비교를 재사용한다. 최초 CREATE status/예외 상세는 미보존이므로 당시 예외를 단정하지 않는다. 현재 실제 객체는 보정 비교에서 일치하지만 새 서버 보정은 **미설치**(제품 image523/host570/payload706/source13·4 유지)다. 실제 DTO의 ranks/runtime nodes→관측 Pod UID/독립 boot selector 연결 및 fresh 할당 전 실패의 같은 원래 frame 명시적 restore 시험도 보강했다.

최종 관련18파일 **663 수집/실행/통과**(신규76·JUnit 1175.872초·동일 source/collection-JUnit exact·fail/error/skip0·경고2), 전체580파일 **16,673 수집만/전수 실행0**이다. 예비 소스·source drift396/659 통과·sandbox 부분117 통과/PG setup 오류2는 보존하며 최종 합산0이다. 자체 /tmp PG 종료·직전43증거/private7212·기존source1531 중8파일 외 불변·신규TEST2의 현재source1533/native70/SQL·lock63/원본11/frozen45/서명 이력과 설치570 원문을 보존했다.

원래 frame2 정상 close/FD 종료/namespace 복원/자격 leaf 제거/exit0·독립 old kubelet/defaults/drop-in 부재/root pin·empty를 확인했다. 이번 CPU holder2/CPU policy2만 원래 UID/RV/spec로 정리하고 **Unknown 사용자 LWS/Pod2·admission policy·원문/키/route plan/root를 보존**했다. native DB TLS READ ONLY 최종은 Create Unknown1/Cancelled1·reservation Unknown1/Released3·hold Unknown1/Released3·authority/usage/ledger0이다. 임의 SQL/timeout Unknown 해제·새 프로젝트 우회0이며 현재 객체/CPU 대응은 반환/fence/정산 권위가 아니다.

**다음 개발·시험:** P1-O3 이 실제 Unknown의 원래 command/lease/manifest/current 권한·CAS를 재심사하는 **공식 cleanup용 LWS UID receipt 복구**와 응답 유실/경쟁/재시작 시험이다. Unknown 회계·불변 이력을 유지하고 private driver/SQL bind나 새 Draft 반복으로 우회하지 않는다. 같은 설치 offline 보정 공급→원래 UID 중지/정리·독립 allocation/fence/raw/headACK/재전송/current·적격 반환/기존 비영 정산→현재 권위 충족 뒤 actual member/checked/fresh/whole/GPU·다중 노드→같은 설치 P2 공식 사용자/복구→P3 운영/RC/최종 전수다. 같은 승인 재질의/선택 확대0·**첫 배포판과 실제 GPU/반환/정산 미완료**다.

## v0.574 이력 — 실제 첫 admission과 LWS namespace 적용 범위 보정

[계약·실제 영향](../../design/user-serving-webhook-namespace-preflight-v0574.md)/[검증](../../evidence/user-serving-webhook-namespace-preflight-v0574-2026-10-12.json). 기준 `6b298af` / schema062. 양 노드 fresh original FD/manager/primary·native TLS SSR/SSAR22·GET5·current를 예약 전에 유지했다. 실제 reserve→prepare→원래 정책 UID/RV CAS 뒤 route가 거절돼 start0이다. 기존 pilot webhook의 UID/hash는 같지만 신규 실행 namespace에 selector 표지가 없음을 확인했고, **해당 namespace 한 개**에 `gpu-platform.dev/serving-test=true`를 UID/RV/labels CAS로 연결했다. 공용 webhook/RBAC/PSA/quota/host/GPU 조건 완화0이다. 같은 installed catalog의 의존 GET24·새 namespace preflight GET3을 수용하되 만료 group의 진단을 현재 admission 권위로 취급하지 않는다.

운영 script는 공식 등록 placement의 `active` 및 알려진 namespace UID/Active·webhook UID/hash/namespace/CREATE rules를 **reserve 전에** 검사한다. 미래 UID/manifest·새 권위/회계기0이며 실제 object selection/full coverage/current/CAS는 기존 서버가 재검사한다. HTTP 정수 status/로컬 allowlist code만 기록하고 원격 message/미지 code/비밀을 제외한다. file-only placement로 조용히 fallback하지 않는다.

최종 관련12파일 **323 수집/실행/통과**(신규10·JUnit645.978초·동일 source/collection-JUnit exact·fail/error/skip0·경고2), 전체578파일 **16,597 수집만/전수 실행0**이다. 예비50의24/26실패 두 차례·49/1 TEST 기대 오류·source drift 관련322/1은 보존하며 최종 합산0이다. 자체 /tmp PG 종료·직전42증거/private6833·현재source1531 중 기존2파일 외 불변·native70/SQL·lock63/원본11/frozen45/서명 이력·설치570/payload706/image523을 보존했다.

실제 기존 worker의 **durable unissued** 검사로 group Stopped·배포 Stopped4·Ready Create1→Cancelled/epoch1·발행0·예약2/hold2 Released를 API/native DB TLS READ ONLY에서 확인했다. Unknown timeout/SQL 강제 해제0·authority/usage/ledger/route/start0이다. owner stop 도구는 이미 Stopped라 POST 전에 거절됐다. 원래 frame2 정상 close/FD 종료/namespace 복원/격리 자격 정리, 독립 old kubelet/config 불변·drop-in 부재·native-root pin/empty와 원래 UID/RV CPU Pod2/정책2·자체 admission 정책1 정리를 확인했다. 표지·원문/키/route plan·empty root·중앙 불변 이력은 보존한다. 실제 checked activation/signal/whole/SELF/GPU/LWS Create·source CAS/회전0이며 물리 반환/비영 정산 완료가 아니다.

**다음 개발·시험:** P1-O3 같은 설치/source/scope를 재사용해 **새 공식 Draft/현재 placement**를 구성한다(기존 Draft는 Stopped4·재예약/폐쇄 owner 채택0). 새 preflight와 예약 전 fresh original FD/자격 수명→actual Submitted LWS/Pod UID bind→checked 전환·독립 fresh pidfd/whole/GPU·원래 실패 원복→독립 allocation/fence/raw/headACK/재전송/current·적격 반환·기존 비영 정산/실제 다중 노드 학습·추론→같은 설치 P2 공식 사용자/복구→P3 운영/RC/최종 전수다. 표지/공급/metadata 준비 반복·같은 승인 재질의0이다. **첫 배포판과 실제 GPU·반환·정산은 미완료**다.

## v0.573 이력 — 최초 checked 전환·원래 manager·최소 원복 연결

[구현·운영 계약](../../design/runtime-first-kubelet-driver-v0573.md)/[검증](../../evidence/runtime-first-kubelet-driver-v0573-2026-10-12.json). 기준 `b0ee803` / schema062. 신뢰된 같은 live installer의 원래 custody/primary/kubelet을 빌려 기존 checked activation→fresh pidfd handoff→원래 whole manager→최소 원복·별도 정상 Ready 확인을 연결했다. dirfd 독점/fsync 원문과 같은 private FD를 보유하며, 응답 유실 후 재시작·metadata 채택0이다. 옛 FD 소실은 새 기동을 막지만 같은 frame의 원래 frontend 종료/최소 원복을 막지 않는다. 기존 중앙 current/CAS/멱등성/불변 이력/원자 usage·release/원장/Credit는 변경0이다.

최종 관련12파일 **428 수집/실행/통과**(신규25·JUnit 465.17초·동일 source/collection-JUnit exact·fail/error/skip0·경고2), 전체578파일 **16,587 수집만/전수 실행0**이다. 초기12·예비14의12 통과/2 TEST 응답 필드 오류·보정14·중간21/25·source drift 관련424 통과는 보존하며 최종에 합산0이다. 자체 /tmp PostgreSQL 종료·기존source1529/native70·SQL/lock63·원본11/frozen45·서명 이력·직전41증거/private6704를 보존했다. library/TEST2개를 추가한 현재source1531이며 양 노드 설치570/payload706·whole ELF·image523 재공급0이다.

실제 pilot은 공식 API/CLI TLS·native DB TLS READ ONLY 전후 조회만 수행했다. 같은 제품/Secret/API·DB Pod/node boot/helper·Ready3/placement2/Draft1/policy2/Credit·중앙0을 유지했다. 이번 실제 live installer/예약/start/worker Create·Pod/RBAC/host/kubelet signal/GPU/source CAS·새 키/DB 쓰기0이다. 로컬 실제 /tmp route·자기 disposable child의 pidfd TERM/exit/handoff/원복과 TEST bootstrap/root/Ready/manager 양성을 구분한다. 이 결과는 allocation/fence/물리 반환/실제 GPU 수용 권위가 아니다. 보존35DB·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 이 driver를 **예약 전 fresh original live installer에 연결**해 원래 actor/view/PID1 manager/primary/credential 전 수명을 유지한다. 같은 admission→공식 actual Submitted LWS/scheduled Pod UID completion→checked 전환/원래 실패 원복→양 노드 first whole/SELF/GPU→독립 allocation/fence/raw/headACK/재전송/current·적격 반환·기존 비영 정산/실제 다중 노드 학습·추론→같은 설치 P2 공식 사용자/복구→P3 운영/RC/최종 전수다. 닫힌569 owner 채택·완료 공급/metadata-only 준비 반복·같은 승인 재질의0이다. **실제 GPU/반환/정산과 첫 배포판은 미완료**다.

## v0.572 이력 — 사용자 LWS 최초 admission 자동화

[구현·운영 순서](../../design/user-serving-first-admission-v0572.md)/[검증](../../evidence/user-serving-first-admission-v0572-2026-10-12.json). 기준 `f953ac8` / schema062. 새 운영 스크립트는 기존 사용자 reserve→운영자 prepare→실제 group/binding compiler→원래 policy UID/spec hash·현재 namespace와 UID/RV CAS→route→start를 연속 호출한다. 미래 group/attempt/Pod UID·binding·deadline을 만들지 않고 반환 revision을 사용한다. 새 권위/profile/source/회계기·timeout 연장·자동 retry/refund0이며 중앙 current/CAS/멱등성/원자 quota·Credit/감사/불변 이력은 그대로다. start 의향은 dispatch/실제 GPU 완료가 아니다. private output 독점 생성·ancestor symlink/.. 거절·실패/유실 후 기존 history 조회를 사용한다.

최종 관련9파일 **236 수집/실행/통과**(신규40·JUnit 290.786초·동일 source/collection-JUnit exact·fail/error/skip0·경고2), 전체577파일 **16,562 수집만/전수 실행0**이다. 초기21의14 통과/7 실패·보정26 통과·예비234의233 통과/1 TEST 기대 오류·중간234 통과는 보존하며 최종 합산0이다. 새 /tmp PostgreSQL 종료·기존source1527/native70·SQL/lock63·원본11/frozen45·서명 이력·직전40증거/private6598을 보존했다. 운영 script/TEST2개만 추가해 현재source1529이고 양 노드 설치570/payload706·whole ELF·image523은 재공급0이다.

실제 pilot은 공식 API/CLI TLS·native DB TLS READ ONLY 조회만 수행해 같은 제품/Secret/API·DB Pod/node boot/helper·Ready3/placement2/Draft1/policy2/Credit·중앙0을 전후 대조했다. 이번 실제 policy PATCH/예약/start/worker Create·Pod/RBAC/host/GPU·kubelet signal·source CAS/키/DB 쓰기0이다. 양성 Kubernetes/정책 CAS/Submitted/Unknown은 합성이며 allocation/fence/물리 반환 권위가 아니다. 보존35DB·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 같은 설치570/source13·4/현재 scope3·placement2에서 fresh original actor의 manager/primary/kubelet/credential 전 수명과 checked 전환·exact 실패 원복 driver를 **예약 전에** 준비한다. 이 admission 자동화 뒤 공식 worker의 actual Submitted LWS/scheduled Pod UID member wire→양 노드 first whole/SELF/GPU→독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/실제 다중 노드 학습·추론→같은 설치 P2 사용자/복구→P3 운영/RC/최종 전수다. 닫힌569 owner 채택·완료 공급/metadata 준비 반복·같은 승인 재질의0이다. **실제 GPU/반환/정산과 첫 배포판은 미완료**다.

## v0.571 이력 — 정리·원본 수명 보정의 양 노드 실제 공급

[실제 계약·다음 실행](../../design/runtime-current-retention-host-supply-v0571.md)/[검증](../../evidence/runtime-current-retention-host-supply-v0571-2026-10-12.json). 기준 `17bfe26` / schema062. v568 빈 parent 정리와 v570 불확실 drain의 원본 프로세스 보존을 같은 source570의 offline v6 wheel7·payload706·source-bound whole ELF6으로 양 노드의 새 불변 prefix `runtime-pilot-461732e457f0954641bb39256a3313f8`에 공급했다. 실제 CLI27/arch·전체 payload/layout/CNI/archive·옛 설치18/14·원문343/84·원래 키를 검증했다. 같은 source ID/principal/scope/device의 material v2 CAS AMD12→13·ARM3→4 각4, exact replay·FIRST/current·old token401/stale CAS412 각8과 원래 UID 정리 후 독립 current8을 수용했다. 빈 source/ACK는 allocation/fence/물리 반환 권위가 아니다.

최종 관련16파일 **526 수집/실행/통과**(신규0·JUnit 692.308초·동일 source/collection-JUnit exact·fail/error/skip0), 전체576파일 **16,522 수집만/전수 실행0**이다. 앞 sandbox 실행526의 247 통과·35 실패·244 setup 오류는 보존하며 최종에 합산0이다. 같은 kernel inspector의 실제 자기 신원은 sandbox에서 거절/기존 로컬 환경에서 수용됐고 guard 완화0이다. 제품/TEST 소스1527 변경0·native70·SQL/lock63·원본11/frozen45·직전39증거/private5952·서명 이력을 보존했다.

임시 CPU Pod4/정책4만 원래 UID 조건으로 정리했다. 독립 RO helper가 옛 S1 전체 상태/Unknown false·원래 host history 파일과 native-root pin·빈 상태를 재확인했다. 제품 image523·제품4/Secret/API·DB Pod/node/helper·Ready3/placement2/Draft1/policy2/Credit·native DB TLS READ ONLY 중앙0은 유지했다. 설치 코드는 source570이며 개발 기록571과 구분한다. 기존 material v2는 새 epoch별 signing key/token/material/source8을 생성하고 옛 파일·native key는 보존했다. 새 RBAC/native key 회전/CNI ADD·DEL/SELF·S1·native daemon/whole·kubelet route·signal/GPU·사용자 group·예약0, 보존35DB·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 설치570/source13·4와 같은 current scope3/placement2를 재사용한다. 예약 전 자동화와 fresh original manager/primary/kubelet 전 수명 → 공식 actual group/Pod member wire·checked 전환/실패 원복·first whole/SELF/GPU → 독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 공식 사용자/복구 → P3 운영/RC/최종 전수다. 새 결함이 없는 공급/metadata 준비 반복·같은 승인 재질의·새 owner/profile/회계기0이다. 불확실 원본 보유는 복구 완료가 아니다. **실제 GPU·정산과 첫 배포판은 미완료**다.

## v0.570 이력 — 불확실 drain의 원본 프로세스 수명 보존

[구현·증거 경계](../../design/runtime-uncertain-process-retention-v0570.md)/[검증](../../evidence/runtime-uncertain-process-retention-v0570-2026-10-12.json). 기준 `652a9cc` / schema062. 최초 whole/기존 Owned frontend의 drain 실패 후 전역 목록에 원본을 넣고 오류를 반환하면 공식 자식의 SystemExit가 FD·객체를 소실시킬 수 있는 경로를 보정했다. 같은 원래 tuple/ExitStack을 현재 프로세스·호출 frame에 유지하고 SIGINT/TERM·interrupt/SystemExit·진단 sink 유실·전역 목록 소실을 종료/반환으로 사용하지 않는다. 새 기동·재시도·timeout 해제·자동 native 정리·새 owner/profile/source/journal/회계기0이다. 정상 종료·기동 전 거절과 기존 현재 권한/CAS/불변 이력/중앙 usage/release·원장·Credit는 유지한다. 보유는 복구·GPU 반환 완료가 아니며 SIGKILL/host loss에도 영속 수명을 보장하지 않는다.

최종 관련9파일 **289 수집/실행/통과**(신규19·JUnit 461.641초·동일 source/collection-JUnit exact·fail/error/skip0), 전체576파일 **16,522 수집만/전수 실행0**이다. 신규19는 실제 로컬 isolated 자식·original pidfd/private FD/원래 stack 미종료를 대조했다. lifecycle/native/permission 양성은 TEST이고 SIGKILL은 정확한 자기 disposable 자식 종료에만 사용했다. 초기31·source drift 예비 관련 실행/16,517 수집은 최종에 합산0이다. source1527 중 기존 제품2/TEST2 수정·TEST1 추가, 다른 기존1522/native70·SQL/lock63·원본11/frozen45·서명 이력·직전38증거/private5896 보존·자체 /tmp PG 잔존0이다.

실제 pilot은 API/CLI TLS·native DB TLS READ ONLY만 수행했다. 제품4/Secret/API·DB Pod/node/helper·같은 Ready3/placement2/Draft1/policy2/Credit·중앙 group/예약/hold/authority/usage/ledger0을 전후 확인했다. 제품 image523·host source566/payload706은 변경하지 않았다. 보정570은 미설치이며 actual native/whole/GPU 기동·kubelet signal·source CAS/FIRST/rawACK·host/RBAC/Pod 변경0이다. 보존35DB·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 v568/v570 보정을 한 coherent offline 공급물로 연결하되 옛 prefix/원문·키·source ID/이력은 보존한다. 같은 current scope/placement의 예약 전 준비 → 공식 actual group/Pod·원래 manager/primary/fresh kubelet 전 수명·checked 전환/실패 원복·first whole/SELF/GPU → 독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. 완료한 metadata/준비 반복·같은 승인 재질의·선택 기능 확대0이다. **실제 GPU·정산과 첫 배포판은 미완료**다.

## v0.569 이력 — 실제 제한 native 자격·예약 전 원본 준비

[실제 범위](../../design/runtime-native-pre-reservation-custody-v0569.md)/[검증](../../evidence/runtime-native-pre-reservation-custody-v0569-2026-10-12.json). 기준 `1d545ab` / schema062. 같은 설치566/source12·3에서 AMD/ARM의 fresh original credential FD·manager/primary/kubelet 수명을 유지하며 native TLS SSR, SSAR22(허용8/거절14), 지정 GET5와 current poll 각2를 수용했다. 현재 설치/layout·plugin·kubelet 자원/보안/DNS/mount 입력으로 예약 전 template2를 작성했다. 미래 group/Pod selector·binding·deadline은 만들지 않았고 prepared hash는 실행 권위가 아니다. 기존 작성기/중앙 usage/release·원장·Credit 재사용·제품/시험 소스 변경0·새 profile/source/회계기0이다.

원래 세션2는 자격 만료 전 정상 exit0/FD 종료/namespace 복원했다. 같은 격리 emptyDir의 exact 임시 leaf14(자격10 포함)·원래 UID/RV CPU Pod2/정책2를 정리했다. 승인된 같은 클러스터 native Service443/endpoint6443만 한정 egress에 연결했다. 새 RBAC/Secret/hostNetwork/privileged0이다. current prefix의 native-root0700 두 개는 원래 pin·빈 상태로 보존했다. 독립 RO helper의 직전 S1 불변 이력/Unknown false·source current8·원문28/layout29/키/CNI/archive·제품4/Secret/API·DB Pod/node/helper·Ready3/placement2/Draft1/policy2/Credit·중앙0을 재확인했다. 이번 SELF/S1/native daemon/CRI/CNI/BPF/GPU/route/signal/group/예약0이다. 닫힌 actor를 다음 owner로 채택하지 않는다.

최종 관련6파일 **192 수집/실행/통과**(신규0·JUnit 208.977초·동일 source/collection-JUnit exact·fail/error/skip0), 전체575파일 **16,503 수집만/전수 실행0**이다. source1526/native70·SQL/lock63·원본11/frozen45·서명 이력·직전37증거/private5727 보존·자체 /tmp PG 잔존0이다. 제품 image523·host source566/payload706은 개발569와 구분한다. 보존35DB·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 같은 설치/source/scope/placement에서 공식 actual group/Pod member wire와 fresh original full execution/SELF/whole을 연결하고 원래 kubelet의 checked 전환·실패 원복을 수행한다. 완료한 예약 전 준비/metadata 기동/공급 반복·guard 완화·같은 승인 재질의0이다. actual GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. **실제 GPU·정산과 첫 배포판은 미완료**다.

## v0.568 이력 — 실제 원본 자격·SELF 수명과 중지된 빈 parent 정리

[구현·실제 범위](../../design/runtime-original-live-custody-empty-parent-v0568.md)/[검증](../../evidence/runtime-original-live-custody-empty-parent-v0568-2026-10-12.json). 기준 `450edc8` / schema062. AMD/ARM의 실제 한정 자격 private FD·original PID1 manager/primary stream/kubelet pidfd를 같은 actor에 유지하고 native13·현재 bootstrap·SELF·daemon Known·current poll 각2·원래 daemon Exited0/namespace 복원을 수용했다. 같은 승인 Rancher 목적지·격리 emptyDir만 사용·새 RBAC0이다. 중지된 빈 bootstrap parent 정리는 metadata/rootful 두 프로필의 exact host operations·Known/Exited0·현재 invocation/cgroup empty·원래 JobRemoved·CAS/불변 이력을 그대로 요구한다. member/GPU/creator/root/Unknown·fence/물리 반환·Credit 조건은 완화하지 않았다.

양 노드 실제 parent JobRemoved done과 독립 RO helper의 같은 S1/Unknown false·source12/3 TLS current8·원문/키/CNI/archive 유지·임시 Pod/정책 부재/host mountpoint empty를 확인했다. 임시 자격 leaf12·CPU Pod2/정책2만 원래 신원으로 정리했다. 제품 image523·host source566/payload706은 불변이며 보정 cleanup module만 검증 SHA의 메모리에서 실행했다(새 wheel 설치 아님). original actor는 CLOSED·재채택 불가다. 제품4/Secret/API·DB Pod/node/helper·Ready3/placement2/Draft1/policy2/Credit·native DB TLS READ ONLY 중앙0을 유지했다.

최종 관련9파일 **331 수집/실행/통과**(전체 수집 순증31·JUnit 260.660초·경고2·fail/error/skip0·동일 source/collection exact), 전체575파일 **16,503 수집만/전수 실행0**이다. 집중112·source drift 예비300은 합산0이다. source1526의 기존3파일만 변경·native70/SQL·lock63/원본11/frozen45/서명 이력/직전36증거/private5541 보존·자체 /tmp PG 잔존0이다. 수동 SQL·보존35DB·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 같은 설치566/source12·3/Ready3/placement2를 재사용해 official actual group/Pod wire와 한정 native Kubernetes/operator 자격을 **예약 전에** 준비한다. 종료한 actor/S1 owner 채택·완료한 metadata-only 기동 반복 없이 별도 fresh S1 attempt의 한 original full execution+whole frontend+SELF를 연결한다. actual CRI/OCI·조건부 원복·GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. 같은 승인 재질의0·선택 기능 확대0·**첫 배포판과 실제 GPU/반환/정산은 미완료**다.

## v0.567 이력 — 최신 kubelet 작성기 양 노드 공급·같은 source 현재성

[실제 범위·다음 절차](../../design/runtime-coherent-kubelet-host-acceptance-v0567.md)/[검증](../../evidence/runtime-coherent-kubelet-host-acceptance-v0567-2026-10-12.json). 기준 `e8d6c1c` / schema062. 현재 source566의 wheel7·payload706과 새 whole ELF6을 공식 offline v6로 양 노드의 새 불변 prefix `runtime-pilot-9498dfbeddcfeee9ac3d7ae3fb0b76fe`에 설치했다. 실제 CLI27/arch·전체 payload/layout/CNI/archive·옛 설치17/13·원문315/56·키를 검증했다. 같은 source ID/principal/device/scope의 material v2 CAS AMD11→12·ARM2→3 각4·exact replay·FIRST/current·old token401/stale CAS412 각8을 수용하고 원래 UID 정리 뒤 독립 current8을 재확인했다. source 초기화/빈 ACK는 allocation/fence/반환 권위가 아니다.

이번 관련7파일 **237 수집/실행/통과**(신규0·75.431초·경고2·fail/error/skip0·동일 source/collection-JUnit exact), 전체575파일 **16,472 수집만/전수 실행0**이다. source1526/native70·SQL/lock63·원본11/frozen45·서명 이력·직전35증거/private4953 보존이다. 실제 CPU Pod4/정책4만 알려진 UID로 정리했다. 제품 image523·제품4/Secret/API·DB Pod/node/helper·Ready scope3/placement2/Draft1/policy2/Credit와 native DB TLS READ ONLY 중앙0은 유지했다. 새 RBAC/원래 키/CNI 실행·kubelet signal·GPU·수동 SQL·보존35DB·Unknown/Credit/slot 강제 해제0이다. 과거 scope GET 오류·필수 CLI 인자 누락·다른 설치 Pod 존재 거절은 변경 전에 보존하고 guard를 낮추지 않았다.

**다음 개발·시험:** P1-O3 설치566/source12·3과 같은 Ready3/placement2를 재사용한다. 한정 live Kubernetes/operator 자격 custody·fresh original SELF/caller·manager/primary/kubelet 전 수명 → 공식 실제 group/Pod·full CRI/OCI·first whole/Owned·조건부 원복 → GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. 종료한 actor/SELF 채택·완료한 작성기/공급 반복·같은 승인 재질의0이다. **실제 GPU/반환/정산과 첫 배포판은 미완료**다.

## v0.566 이력 — 독립 kubelet 보안·DNS·mount 입력 연결

[구현·실제 경계](../../design/runtime-independent-kubelet-fields-v0566.md)/[검증](../../evidence/runtime-independent-kubelet-fields-v0566-2026-10-12.json). 기준 `0146227` / schema062. 기존 compiler에 독립 보안·DNS·known mount 작성기와 `--prepare --kubelet-inputs`를 연결했다. fsGroup 보조 그룹·AppArmor 필드 부재·CPU thermal masked 경로·최종 SELinux 활성 조건을 정확히 작성한다. 기존 정책 덮어쓰기·received CRI/Pod 정책 채택·guard 완화·새 source/profile/권위 journal/회계기0이다.

원래 kubelet PID/start ticks/실행 파일과 pidfd를 유지해 읽은 입력에서 AMD thermal16·ARM0, host search `.`와 양 노드 SELinux 비활성을 확인했다. 최종 owner-root pure 준비2가 통과했다. 영구 image523/host557(payload705·source11/2)·RBAC/Secret/Pod·native/signal/GPU/DB 변경0이며 actor/SELF는 CLOSED다. 실제 full CRI/Allocate/GPU/적격 반환/비영 정산 수용은 아니다.

최종 관련13파일 **670 수집/실행/통과**(신규63·JUnit235.22초·경고3·fail/error/skip0·source1526/collection exact)다. 전체575파일 **16,472 수집만/전수 실행0**이다. 초기196·보정 전662 통과/16,464 수집은 합산0·새 /tmp DB fixture 종료다. 공식 user API/CLI TLS·gp_api native DB TLS READ ONLY의 동일 Ready scope3/placement2/Draft1/policy2/Credit·중앙0·제품4/Secret/API·DB Pod/node/helper 유지다. 다른source1523/native70·SQL/lock63·원본11/frozen45·서명 이력·직전 private4808 보존·보존35DB/Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 한정 live Kubernetes/operator 자격 custody·fresh original SELF/caller·manager/primary/kubelet 전 수명 → 한 coherent 공급/current → 공식 실제 group/Pod·full CRI/OCI·first whole/Owned·조건부 원복 → GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. 완료한 resource/CDI/control/security/DNS/mount 작성기 반복 확장·같은 승인 재질의0·첫 배포판 미완료다.

## v0.565 이력 — 독립 plugin 제어 환경·원래 중앙 program 연결

[구현·실제 경계](../../design/runtime-device-plugin-controls-program-v0565.md)/[검증](../../evidence/runtime-device-plugin-controls-program-v0565-2026-10-12.json). 기준 `55c3239` / schema062. 독립 세 bool flag로 정확한 `NVIDIA_GDRCOPY/GDS/MOFED=enabled`만 작성하고 기존 manager `gpu.runtime_environment`를 원래 startup·ServingProgram·full CRI·최종 OCI 검사에 연결했다. 받은 요청에서 정책을 만들지 않고 누락/추가/변경/중복·중앙 env 충돌·고정 후 drift를 거절한다. 원래 중앙 draft/intent hash·current/CAS/멱등성·불변 이력·usage/release/원장/Credit·원자 회계/감사 유지·새 source/profile/권위 journal/회계기0이다.

양 노드 원래 plugin PID1 실행 파일/argv·allowlisted flag 환경·동일 바이너리 기본값을 독립 읽어 세 flag=True를 확인했다. 직전 후보의 제어 literal3만 추가한 owner-root pure 준비2가 통과했다. Allocate RPC·RDMA/device/hook/native 권위·실제 GPU/반환/정산 수용은 아니다. 제품 image523/host557(payload705·source11/2) 설치는 그대로이고 original actor/SELF는 종료 상태다. 같은 승인 재질의·plugin DS/host/권한/GPU/DB 쓰기·새 source current 수용0이다.

최종 관련15파일 **625 수집/실행/통과**(507+118·신규61·JUnit511.08초·경고4·fail/error/skip0·source1525/collection exact)다. 전체574파일 **16,409 수집만/전수 실행0**이다. 초기1fail/93pass·보정94pass 합산0·원래 producer 고정 전 TEST 입력 순서만 보정·guard 완화0·새 /tmp DB fixture 종료다. 다른source1518/native70/SQL·lock63/원본11/frozen45/서명 이력/직전 private4720 보존이며, 공식 user TLS·gp_api native DB TLS READ ONLY의 동일 Ready scope3/placement2/Draft1/policy2/Credit·중앙0·제품4/Secret/API·DB Pod/node/helper를 확인했다. 보존35DB·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 남은 독립 security/DNS/mount·full actual CRI/OCI·한정 live Kubernetes 자격 custody를 연결한다. 완료 control/GET/source 공급 반복·새 사용자 Draft/placement 생성0이다. fresh original SELF/manager-primary-kubelet 전 수명과 한 coherent 공급/current → 공식 actual group/Pod → first whole/Owned·조건부 원복 → 실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. 선택 기능 확대0·첫 팀 사용 배포판 미완료다.

## v0.564 이력 — 실제 member GET 연결·MOFED metadata 권위 분리

[구현·실제 경계](../../design/runtime-member-reads-mofed-metadata-v0564.md)/[검증](../../evidence/runtime-member-reads-mofed-metadata-v0564-2026-10-12.json). 기준 `50970d6` / schema062. 기존 scope/catalog/current·불변 install journal로 실행 SA의 자기 namespace StatefulSet·지정 RuntimeClass **GET-only4개**를 실제 설치·보존했다. reopen POST0·현재 권한/UID 재검사, native TLS SSR1·SSAR22(허용8/거절14)·지정 GET5(200·UID 일치)를 확인했다. list/watch/write·다른 대상·Secret/Pod 생성 권한은 추가하지 않았다. 같은 승인 재질의0이다.

기존 CDI 비교기에 명시적 `mofed_metadata_only=True`의 정확한 ARM 추가 이름 하나만 허용했다. legacy·full GPU UUID/ordered opaque/S1·중앙 환경/usage/release/원장/Credit·현재 권한/CAS/멱등성·불변 이력·원자 회계/감사를 유지했다. 실제 양 노드 pure 정적 준비2가 통과했지만 RDMA/device/hook/mount/env/OCI 권위는 추가0이다. original actor/SELF는 종료 상태이며 제품 image523/host557(payload705·source11/2) 설치 변경0·full actual CRI/OCI/GPU/반환/정산 수용은 아니다.

최종 관련12파일 **448 수집/실행/통과**(434+14·신규55·JUnit306.82초·경고4·fail/error/skip0·source1523/collection exact)다. 전체573파일 **16,348 수집만/전수 실행0**이다. 초기 실패2+3·중간44/51/92pass 합산0·새 /tmp DB fixture 종료다. 다른source1517/native70/SQL·lock63/원본11/frozen45/서명 이력/직전 private4584를 보존했다. 제품4/Secret/API·DB Pod/node/helper·같은 Ready scope3/placement2/Draft1/policy2/Credit·native DB TLS READ ONLY 중앙0을 확인했다. private relay pidfd 종료/port 폐쇄·임시 shm token 정상 정리 확인, host/GPU/DB 쓰기·보존35DB/Unknown/Credit/slot 강제 해제0·이번 fresh source TLS current 수용0이다.

**다음 개발·시험:** P1-O3 device-plugin 제어 환경의 독립 중앙 program 계약·security/DNS/mount·전체 실제 CRI/OCI·한정 live Kubernetes 자격 custody를 연결한다. fresh original SELF/manager-primary-kubelet 전 수명과 한 coherent 공급/current → 공식 actual group/Pod → first whole/Owned·조건부 원복 → 실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. 완료 GET/source 공급 반복·선택 기능 추가0·첫 팀 사용 배포판 미완료다.

## v0.563 이력 — 실제 device-plugin CDI 계약·실행 계정 TLS 검증

[구현·실제 경계](../../design/runtime-device-plugin-cdi-access-v0563.md)/[검증](../../evidence/runtime-device-plugin-cdi-access-v0563-2026-10-12.json). 기준 `3c86f28` / schema062. 원래 CDI 비교기에 명시적 `k8s.device-plugin.nvidia.com/gpu=` qualifier만 추가했다. legacy 기본값·전체 ordered opaque/S1·현재 권한/CAS/멱등성·중앙 usage/release/원장/Credit는 유지·새 profile/source/회계기0이다.

현재 plugin/CDI/GPU mapping을 독립 읽어 AMD pure 정적 준비1을 수용했으나 ARM의 실제 `mofed=all` 추가 class는 기존 guard로 거절했다. 기존 실행 SA의 native TLS SSR1·SSAR13과 named GET4(200·UID 일치)를 확인했다. 지정 RuntimeClass GET403·자기 namespace StatefulSet GET 거절이 남는다. 진단 오류와 임시 shm token 파일1의 정확한 SHA/owner/0600 제거·최종 정상 정리도 보존했다. 제품 image523/host557(payload705·source11/2)·종료한 actor를 구분한다. 새 RBAC·host 쓰기·설치/GPU/예약/DB 변경0이며 실제 first whole/Owned·물리 반환·정산 수용은 아니다.

최종 관련10파일 **558 수집/실행/통과**(신규37·188.00초·경고2·fail/error/skip0·동일 source·collection/JUnit exact)다. 전체571파일 **16,293 수집만/전수 실행0**이다. 초기95·정렬 전558을 합산0·새 /tmp DB fixture 종료·다른source1519/native70/SQL·lock63/원본11/frozen45/서명 이력/직전 private4478 보존이다. 최종 공식 user TLS·gp_api native DB TLS READ ONLY의 같은 Ready scope3/placement2/Draft1/policy2/Credit·중앙 group/예약/hold/authority/usage/ledger0·제품4/Secret/API·DB Pod/node/helper를 확인했다. 보존35DB·Unknown/Credit/slot 강제 해제0·이번 fresh source TLS current 수용0이다.

**다음 개발·시험:** P1-O3 지정 RuntimeClass·namespace StatefulSet GET-only를 기존 공식 scope/catalog/current/CAS에 연결하고 ARM 추가 CDI의 opaque 비교와 OCI/RDMA/device 권위를 최소 계약으로 분리한다. 남은 독립 security/DNS/mount/full CRI·OCI·live 자격 custody → fresh original SELF/manager-primary-kubelet 전 수명 → 예약 전 검사/공식 actual group·Pod → first whole/Owned·조건부 원복 → 실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 → P3 운영/RC/최종 전수다. 같은 승인 재질의·완료 공급 반복·선택 기능 확대0·첫 팀 사용 배포판 미완료다.

## v0.562 이력 — 독립 Guaranteed 자원 작성

[구현·운영 계약](../../design/runtime-independent-guaranteed-resources-v0562.md)/[검증](../../evidence/runtime-independent-guaranteed-resources-v0562-2026-10-12.json). 기준 `f579bcf` / schema062. P1-O3의 독립 Guaranteed 자원 작성과 공식 `--prepare --kubelet-resources`를 연결했다. 여섯 키/네 빈 slot·현재 member/native 심사·중앙 usage/release·원장·Credit를 유지한다. 기존 resource 정책 덮어쓰기·새 profile/source/journal/회계기0이다.

양 노드 실제 configz/MemoryQoS metric/원래 kubelet·host hugepage 순서/swap controller를 독립 읽고, 최종 pure 작성기5개를 stdin 메모리에서만 사용해 owner-root 정적 검사2를 수용했다. 후보 OOM -998→-997·미확인 OOM-group 제거·각 node hugepage zero limit을 보정했다. 제품 image523/host557(payload705·source11/2) 설치 변경0·이전 actor/SELF lifetime은 종료 상태다. 전체 CRI/OCI·first whole/Owned/GPU/적격 반환·비영 정산 수용은 아니다.

최종 관련8파일 **463 수집/실행/통과**(신규82·177.66초·경고2·fail/error/skip0·동일 source·collection/JUnit exact)다. 전체570파일 **16,256 수집만/전수 실행0**이다. 초기66·중간450/462 통과와 최초 CLI 회귀460통과/2시험 예외 오류를 최종에 합산하지 않는다. 기존 guard를 유지하고 시험 예외 기대값을 수정·CPU int64 곱셈 경계를 보강했다. 새 /tmp DB fixture 종료·다른source1517/native70·SQL/lock63·원본11/frozen45/서명 이력·직전 private4342 보존이다. 공식 사용자 TLS·gp_api native DB TLS READ ONLY에서 같은 Ready scope3/placement2/Draft1/policy2/Credit·중앙 group/예약/hold/authority/usage/ledger0·제품4/Secret/API·DB Pod/node/helper를 확인했다. 이번 source TLS current 새 수용0·host/cluster/DB 변경·보존35DB/Unknown·Credit·slot 강제 해제0이다.

**다음 개발·시험:** 완료한 자원 작성·설치/source 공급은 반복하지 않고 P1-O3 남은 독립 security/DNS/mount/CDI/OCI 호환과 live operator·한정 Kubernetes TLS custody를 연결한다. 같은 scope3/placement2에서 fresh original SELF/caller·manager/primary/kubelet의 전 수명 유지→예약 전 검사→공식 actual group/Pod→first whole/Owned·조건부 원복→실제 GPU·독립 allocation/fence/raw/headACK/current/적격 반환·기존 비영 정산/다중 노드→같은 설치 P2→P3 운영/RC/전수다. 같은 승인 재질의0·첫 팀 사용 배포판 미완료다.

## v0.561 이력 — 양 노드 실제 예약 전 template 준비

[실제 수행·운영 경계](../../design/runtime-actual-pre-reservation-template-v0561.md)/[검증](../../evidence/runtime-actual-pre-reservation-template-v0561-2026-10-12.json). 기준 `58ccd79` / 제품 소스560 / schema062. 동일 승인 native13·격리 system namespace의 CPU Pod2에서 양 노드 original PID1 manager/primary stream/kubelet pidfd를 같은 live parent에 보존하고 각3회 current poll했다. source11·2/설치557·caller/layout/driver/infrastructure 입력을 담은 candidate template2가 기존 예약 전 pure API/private-FD 발행을 통과했다. 미래 group/Pod selector/name/binding/deadline/CID0·네 slot은 원래 빈 값이다. operator plan/release session nonce는 권위가 아니다. 새 source/profile/journal/key/회계기0이다.

native root와 shim routing root를 분리해 현재 prefix `state/native-runc`0700 leaf2만 최초 준비·원래 pin/빈 상태로 보존했다. 검증된 개발560 순수 작성기4개는 임시 stdin 입력뿐이며 host/native 설치557 덮어쓰기0이다. 원래 holder2는 정상 FD close/cgroup-view 원복/exit0 했으므로 지금 live lifetime을 주장하지 않는다. 이번 Pod2/NetworkPolicy2만 UID/RV 조건 정리·독립 부재4를 확인했다. source TLS current 준비 전8/정리 후8·원문28/layout29/key2/노드·제품4/Secret/API·DB/node/helper와 같은 Ready scope3/placement2/Draft1/policy2/Credit·중앙 group/예약/hold/authority/usage/ledger0을 확인했다. 부재·빈 ACK/원문·prepared hash는 물리 권위가 아니다.

**이번 pytest 수집/실행/통과0**·제품source1519/native70 변경0이다. 직전 동일 source 관련1,152 통과/전체16,174 수집만은 이전 결과이며 새 통과로 재표시0이다. 문서/design/OpenAPI/CRI/diff·링크/비밀 검토 및 SQL·lock63/원본11/frozen45/서명 이력/직전 private4224 보존을 확인한다. 초기 AMD namespace-relative cgroup identity 거절은 host 쓰기 전 실패로 보존했고 기존 OriginalCgroupView 진입/원복으로 새 label을 검증했다. guard 완화0이다.

actual CRI/OCI byte/의미 호환·live transport·retained SELF lifetime·first whole/Owned/GPU/반환/정산은 **미완료**다. 후보의 DNS/security/resource/mount/CDI와 아직 공급하지 않은 token/CA 경로를 actual 수용으로 해석하지 않는다. 같은 승인 재질의·source CAS/FIRST/raw/ACK·키/CNI/capsule 재공급·kubelet route/signal/BPF/GPU/reserve·manual DB/보존35DB/Unknown·Credit·slot 강제 해제0이다.

**다음 개발·실제 시험:** P1-O3 같은 scope3(`d6554cc2-8358-4da8-824d-382bb528c0e7`, 만료 `2026-10-12T14:21:25.133645Z`)/placement2/설치557/source11·2에서 독립 actual CRI/OCI 정책·live transport를 완결하고 fresh original parent의 실제 caller/SELF·manager/primary/kubelet를 전체 수명 유지→예약 전 검사→공식 actual group/Pod→first whole/Owned·조건부 원복→GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드다. 종료한 owner/FD metadata를 채택하지 않는다. 그 뒤 같은 설치 P2→P3 운영/runbook·RC/전수다. **첫 팀 사용 배포판은 미완료**다.

## v0.560 이력 — 예약 전 독립 입력 검증·실제 selector 후속 연결

[구현·운영 순서](../../design/runtime-pre-reservation-member-preparation-v0560.md)/[검증](../../evidence/runtime-pre-reservation-member-preparation-v0560-2026-10-12.json). 기준 `0e45f7d` / schema062. 기존 compiler에 예약 전 `--prepare`와 실제 `--member` 연결을 추가했다. selector/Pod name은 None·빈 값으로도 만들지 않고 네 빈 slot·원래 operator template을 보존한다. 준비 결과는 기동 선언이 아니며 기존 startup/Owned/member 조회가 거절한다. 실제 selector를 붙일 때 모든 정적 검사를 다시 수행하고 기존 compiler와 byte-exact 같은 unbound 선언을 만든다. 이후 원래 중앙/graph/권한/native 심사를 생략하지 않는다. 새 실행 profile/source/journal/회계기0·기존 Pod-bound termination UUID/path·중앙 usage/release·원장·Credit 유지다.

관련25파일 **1,152 수집/실행/통과**(800+352·신규53·고유 case·동일 source·collection/JUnit exact), fail/error/skip0·경고4·합산720.64초다. 전체569파일 **16,174 수집만/전수 실행0**이다. 초기 시험 alias 오류2·sandbox kernel fixture 오류17·시험명 collection exit4/실행0과 release FIRST에 없는 session 참조 거절은 최종에 합산하지 않는다. 새 /tmp fixture 종료·자체 PostgreSQL 잔존0·source1519 중 기존4 변경/신규test1·다른1514/native70/SQL·lock63/원본11/동결45/서명 이력/직전 private4141 보존이다.

실제 readonly host 입력에서 양 node UID/boot·설치557/manifest/native ELF·원래 kubelet/primary/PID1·driver/GPU mapping·infrastructure3/노드를 확인했다. 같은 AMD source11·ARM2의 실제 TLS current 각4와 원문28/layout29/CNI6/key2/노드·기존 user/pause archive를 검증했다. 공식 user TLS 및 gp_api native TLS READ ONLY에서 같은 Ready scope3/current placement2/Draft1/policy2/Credit·group/예약/hold/authority/usage/ledger0을 확인했다. 제품4 UID/fullspec/Ready1·API/DB Pod/Secret·node/helper 보존이며 scope-worker 원래 Pod 보존은 주장하지 않는다.

제품 image523 / 실제 host557(payload705·source11/2) / 개발560을 구분한다. 새 기능 host 영구 설치·완전 actual first-start template·retained original native lifetime·first whole/Owned·GPU·반환·정산은 미완료다. 이번 cluster/host 쓰기·source CAS/FIRST/append/ACK·capsule/CNI/key 재공급·native/kubelet signal/BPF/GPU/start/reserve0·보존35DB/DB 수동 변경/Unknown·Credit·slot 강제 해제0다. 새 fixture 읽기 token2는 같은 issuer/key/subject·private /tmp뿐이며 제품 자격 회전0이다. 같은 승인 재질의0·읽기/준비/fixture를 물리 권위로 해석0이다.

**다음 개발·실제 시험:** P1-O3 같은 Ready scope3(`d6554cc2-8358-4da8-824d-382bb528c0e7`, 만료 `2026-10-12T14:21:25.133645Z`)/placement2/설치557/source11·2에서 original parent/SELF·manager/primary/kubelet와 독립 actual 입력을 고정→예약 전 검증→공식 actual group/Pod selector→기존 first whole/Owned·조건부 원복→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드다. 이후 같은 설치 P2 사용자/복구→P3 운영/runbook·RC/최종 전수다. operator 작성기만을 이유로 완료 공급/source 회전을 반복하거나 optional 범위를 늘리지 않는다. **첫 팀 사용 배포판은 미완료**다.

## v0.559 이력 — 만료 scope 정리·같은 사용자 placement의 현재 연결

[실제 수용·운영 절차](../../design/runtime-current-user-scope-placement-v0559.md)/[검증](../../evidence/runtime-current-user-scope-placement-v0559-2026-10-12.json). 기준 `061750b` / schema062. 공식 TLS/READ ONLY DB에서 이전 scope Absent3·활성/Unknown group/예약/hold0을 확인했다. 같은 프로젝트·두 노드·기존 quota의 공식 새 scope `d6554cc2-8358-4da8-824d-382bb528c0e7`를 최초 생성11회로 Ready3 수용하고 scope-worker 원래 Deployment UID/full spec/Ready1을 복구했다. 새 namespace `gpu-platform-p-e120bd32-d6554cc28358`, 만료 `2026-10-12T14:21:25.133645Z`다. 이전 scope의 만료 연장·새 프로젝트/Unknown 우회0이다.

공식 named4/catalog10 설치·GET-only reopen, 원래 kube-system GET-only2 보존·실제 scoped subject2/worker subject1의 native TLS SSR와 SSAR43을 확인했다. 만료 scope의 잔여 named2/catalog8만 원래 UID/RV로 삭제·전체 target4/10 부재를 확인했다. 과거 private 원본 변경0이며 별도 metadata 사본에서 정리했다. 같은 placement ID `db5d581c-7536-4759-9bc3-8c438e9dc0e9`의 generation1→2 CAS/정확 재전송/Forbidden·stale CAS·키-body 충돌 거절/현재 dependency-check를 실제 수용했다. 기존 Draft1/policy2/Credit·그룹/예약/hold/usage/ledger0을 유지했다. dependency-check는 admission/execution 권한이 아니다.

관련14파일 **264 수집/실행/통과**(202+62·고유 case·동일 source·collection/JUnit exact), 신규0·fail/error/skip0·경고4·697.90초다. 전체568파일 **16,121 수집만/전수 실행0**이다. 최초 sandbox socket 거절(1fail/81pass/120error), 부재 미확인 거절과 relay 참조 날짜 오류는 보존·최종 통과 합산0이다. 새 /tmp fixture DB 종료·자체 잔존0, source1518/native70/SQL·lock63/원본11/동결45/서명 이력/직전 private3791 보존이다.

제품 image523와 v558의 host557/payload705/AMD source11·ARM2를 구분한다. 이번 host/source current 새 수용·capsule/CNI/key 공급/CAS/FIRST 반복0·native daemon/kubelet signal/BPF/GPU/start/reserve0이다. scope-worker Pod의 정상 교체는 원래 Pod 보존이나 GPU 반환이 아니다. 효과 전 subject·UID/boot·영향을 동일 승인과 대조했고 같은 승인 재질의0·Secret/DB PVC 변경0·manual SQL/보존35DB/Unknown·Credit·slot 강제 해제0이다. own loopback relay는 원래 pidfd terminal/port 폐쇄를 확인했다.

**다음 개발·실제 시험:** P1-O3 새 Ready3/current placement2와 설치557/source11·2를 재사용해 독립 actual recipes·공식 실제 group/Pod selector와 한 retained original manager/primary/kubelet first whole/Owned·조건부 원복을 연결한다. 효과 직전 source/current scope/권한/UID/boot 재검사→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 비영 정산/다중 노드→같은 설치 P2 사용자/복구→P3 운영/runbook·RC/최종 전수다. 준비 없이 scope를 반복 생성하지 않고 optional 기능을 늘리지 않는다. **first whole/GPU/반환/정산·첫 팀 사용 배포판은 미완료**다.

## v0.558 이력 — 양 노드 GPU 소비 코드 공급·같은 source 현재성 연결

[실제 수용·경계](../../design/runtime-current-gpu-consumer-host-acceptance-v0558.md)/[검증](../../evidence/runtime-current-gpu-consumer-host-acceptance-v0558-2026-10-12.json). 기준 `8e9f612` / schema062. 고정 v557 AMD/ARM pair와 현재 wheel7·의존31/arch·payload705를 기존 공식 offline v6 설치물로 공급했다. 새 불변 prefix `runtime-pilot-fa84dc54c1e3783e8c11c0f145cade55`의 설치 CLI27·전체 payload·layout29·CNI6/arch·원래 archive/pause를 실제 검증했다. 기존 ID/principal/device/scope를 유지하여 공식 material v2 CAS AMD10→11·ARM1→2 각4·exact replay·새 epoch source 초기화/current·old token401/stale CAS412 각8을 수용했다. 원래 UID 정리 뒤 독립 helper가 TLS/current8·옛 파일/원문·키·설치와 빈 stage를 재검사했다. **first whole/Owned·실제 GPU·적격 물리 반환·비영 중앙 정산/다중 노드는 아직 미완료**다.

관련6파일 **174 수집/실행/통과**·신규0·fail/error/skip0·경고2·89.48초·같은 source/고유 case/collection-JUnit exact다. 전체568파일 **16,121 수집만/전수 실행0**이다. 이번 새 Go build0·직전 동일 소스 ELF6을 정확히 재사용했다. 제품/시험 source1518 변경0·native70/SQL·lock63/원본11/동결45/서명 이력/직전 private3229를 보존했다. 중간 실패·과거 시험·실제 설치를 pytest 통과에 합산0이다.

양 노드 원래 CNI 자격의 과거 SHA 불일치를 공급 전에 거절했다. 파일 신원/config/ELF는 동일했고 독립 원래 CA·protected API service/Canal SA와 실제 TLS SelfSubjectReview로 현재 principal을 인증했다. 자격 원문 출력/복사·자체 회전0·과거 SHA 기록 수정0이며 새 bounded 공급은 현재 입력을 exact 고정했다. 동일 승인 installer3cap·RO host root/RW exact parent의 임시 CPU Pod4/정책4만 사용·원래 UID 정리했다. 제품 image523와 host source557를 구분하며 제품4/Secret/API·DB Pod/node UID·boot/helper·공식 사용자 Draft/scope/policy/Credit는 전후 보존했다. scope 만료 `2026-10-11T15:08:20.940314Z` 연장0·native daemon/kubelet signal/BPF/CNI ADD/DEL/GPU/group/예약·수동 SQL·보존35DB 시작/migrate·Unknown/Credit/slot 강제 해제0이다. 빈 ACK·등록/CAS·GET 부재를 allocation/fence/반환 권위로 보지 않는다.

**다음 개발·실제 시험:** P1-O3 설치된557/AMD11·ARM2를 재사용해 독립 actual first-start/native recipes·원래 manager/primary/kubelet lifetime→retained first whole/Owned·조건부 원복→실제 CUDA·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 비영 정산/다중 노드다. 효과 직전 현재 scope·권한·UID/boot/source·영향을 승인과 대조한다. 이어 같은 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수다. 완료 공급/CNI/key/archive/source FIRST 반복·동일 승인 재질의·선택 기능 추가0·첫 팀 사용 배포판 미완료다.

## v0.557 이력 — 원래 Go/containerd GPU 생성 전 원문 소비 연결

[구현·경계](../../design/runtime-original-gpu-oci-consumer-v0557.md)/[검증](../../evidence/runtime-original-gpu-oci-consumer-v0557-2026-10-11.json). 기준 `3755ac4` / schema062. 원래 full Create protobuf/unknown fields·SandboxStore/CNI·image/config·numeric user와 기존 pinned Python source를 Go 생성부에 연결했다. 같은 연결의 bounded 네 검사에서 현재 Create·중앙 program/환경·원문을 재검사한다. 기본 CDI/spec 대신 원문을 NRI·snapshot·store 전에 연결하고 NRI drift는 고쳐 쓰지 않고 거절한다. 불확실한 name/IO/directory/store/snapshot은 원래 containerd GC lease로 expiration 없이 보존하며 실패 context fallback·lease adoption이 없다. 기존 CPU/일반 처리·full handoff·중앙 usage/release/원장/Credit를 유지한다. **로컬 연결 완료이며 실제 creator/native/GPU·적격 반환·정산/다중 노드 수용은 미완료**다.

관련10파일 **231 수집/실행/통과**(신규19)·fail/error/skip0·경고2·332.10초·동일 최종 source/고유 case/collection-JUnit exact다. 별도 새 Go case event103(실제 client/specopts46×새 프로세스2·full Create/GC lease API11)은 Python 통과에 합산0이다. 실제 로컬 Go/Python kernel peer와 TEST store/snapshot/central/native를 구분한다. 전체568파일 **16,121 수집만/전수 실행0**이다. 초기 실패·보정 전 회귀/빌드는 최종 성공에 합산0이다. 최종 offline AMD/ARM daemon/shim/frontend ELF6·원래 upstream1409 전후 보존·source1518 중 기존2 변경/신규6·다른1510/native70/SQL·lock63/원본11/동결45/서명 이력/직전 private3129 보존이다.

이번 fresh cluster/API TLS/host 읽기·설치/source CAS·group/예약·kubelet signal·native/CNI/BPF/GPU 효과0이다. image523/host550 payload703·AMD source10/ARM source1은 이전 설치 증거이지 이번 current 수용이 아니다. 개발 payload705·새 ELF는 미설치다. GC lease/metadata·TEST/ACK를 allocation/fence/물리 반환으로 취급하지 않는다. 새 authority profile/journal/key/회계기·보존35DB 시작/migrate·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·실제 시험:** P1-O3 호환된 source/pair/payload 한 묶음의 공식 offline 공급과 같은 source material CAS/current를 연결한다. 효과 직전 현재 scope·권한/영향·UID/boot/source·원래 manager/primary/kubelet를 승인과 대조한다. retained first whole/Owned·조건부 원복→실제 CUDA/독립 allocation·fence/raw/headACK/current/적격 물리 반환/기존 비영 정산·다중 노드→같은 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수다. 완료 archive/CNI/키/source FIRST 반복·동일 승인 재질의·scope 연장·선택 기능 추가0·첫 팀 사용 배포판 미완료다.

## v0.556 이력 — 원래 GPU 생성 전 Python 원문 source 연결

[구현·경계](../../design/runtime-original-gpu-oci-source-v0556.md)/[검증](../../evidence/runtime-original-gpu-oci-source-v0556-2026-10-11.json). 기준 `60e3e2f` / schema062. 같은 원래 execution·GPU plan lease·이미지/CNI·현재 활성 Create 요청에 typed producer를 연결하고 기존 enrollment 채널로 생성 전 OCI 원문을 제공한다. 실제 Pod 전후·중앙 program/환경·Create SHA·numeric user/current를 재검사한다. producer I/O 전에 단 하나의 CID/입력·최초 시도를 보존하며 실패 후 재생성은 거절하고 동일 원문 재전송만 허용한다. store 이후 기존 전체 handoff에 원문 SHA를 대조하며 명시된 SHA를 덮어쓰지 않는다. **Go/containerd GPU 생성부의 소비 연결과 실제 GPU 수용은 아직 미완료**다.

관련22파일 **780 수집/실행/통과**(신규41)·fail/error/skip0·경고2·1414.55초·동일 최종 source/고유 case/collection-JUnit exact다. 실제 로컬 seqpacket/kernel peer·응답 유실·fork와 명시적 TEST execution/lease/central/native 포트를 구분한다. 전체567파일 **16,102 수집만/전수 실행0**이다. 초기 fixture 실패/중간 source-drift 및 집중 시험은 최종 통과에 합산0이다. 새 /tmp PostgreSQL 종료·source1512 중 기존6 변경/신규2·다른1504/native70/SQL·lock63/원본11/동결45/서명 이력/직전 private3063 보존이다.

이번 실제 cluster/API TLS/host 읽기·설치/source CAS·Go build·group/예약·native/CNI/BPF/GPU 효과0이다. image523/host550 payload703·AMD source10/ARM source1은 이전 설치 증거를 이어온 상태이지 이번 fresh current 수용이 아니다. 개발 payload705는 미설치다. 기존 중앙 usage/release·원장·Credit와 old bound/readonly/Owned 조건은 유지·새 profile/권위/회계기·보존35DB 시작/migrate·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 원래 Go/containerd GPU pre-store consumer를 연결한다. full Create protobuf SHA·현재 SandboxStore/image/config/CNI/user·pinned source를 대조하고 받은 원문을 실제 store 입력으로 연결하며 NRI 변경은 store 전에 거절한다. 부분 실패/응답 유실/재시작의 원래 시도 보존·동결 native70 보존·고정 upstream overlay/AMD·ARM paired build 및 실제 SpecOpts/transport 시험을 묶는다. 호환성 확보 후 한 번의 coherent 공급/current→retained first whole/Owned·조건부 원복→실제 GPU/독립 allocation·fence/raw/headACK/current/적격 반환/기존 비영 정산·다중 노드→동일 설치 P2 공식 사용자/복구→P3 운영/RC/최종 전수다. 완료 archive/CNI/키/source FIRST 반복·동일 승인 재질의·scope 연장·선택 기능 추가0·첫 팀 사용 배포판 미완료다.

## v0.555 이력 — 원래 GPU OCI 생성기 공통화·기존 발행 guard 유지

[구현·남은 연결](../../design/runtime-original-gpu-oci-renderer-v0555.md)/[검증](../../evidence/runtime-original-gpu-oci-renderer-v0555-2026-10-11.json). 기준 `1cdd819` / schema062. 독립 GPUSpec/DeadlinePlan/ServingProgram의 pure OCI 생성기를 기존 `prepare_bundle`과 공통화했다. 이전 commit과 발행 bytes/정책이 같고, 손상된 hook·추가 GID·namespace·환경·프로그램·자원·장치 rule은 기존 전체 spec 검사에서 파일 생성 전에 거절한다. 이미지/current/lease·원래 발행/cleanup·중앙 usage/release·원장·Credit는 유지한다. **GPU pre-store source/creator 연결과 실제 CUDA 수용은 아직 미완료**다.

관련12파일 **518 수집/실행/통과**(신규27)·fail/error/skip0·경고2·424.58초·동일 최종 source/고유 case/collection-JUnit exact다. 전체566파일 **16,061 수집만/전수 실행0**이다. 중간 source drift 회귀509/집중 시험은 최종 통과 수에 합산0이다. 새 /tmp PostgreSQL 종료·source1510 중 기존1 변경/신규 test1·다른1508/native70/SQL·lock63/원본11/동결45/서명 이력/직전 private3018 보존이다.

이번 fresh cluster/API TLS/host 읽기·source CAS·설치·group/예약·native/CNI/BPF/GPU 효과0이다. image523/host550 payload703·AMD source10/ARM source1은 이전 증거를 이어온 상태이지 이번 current 수용이 아니다. 개발 payload704·이번 함수는 미설치이며 v554 ELF6을 이번 소스의 빌드로 재표시하지 않는다. 새 권위/회계기·보존35DB 접촉·수동 SQL·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** P1-O3 원래 GPU pre-store source/creator transport에 actual CID/accepted Create·이미지/CNI/retained lease/current를 동일 생성 시도로 연결하고 sole-first/원자 claim·불일치·응답 유실/재전송/경쟁/새 프로세스 재시작 경계를 검증한다. 호환성 확보 후 한 번의 coherent 공급/source current→실제 retained first whole/Owned·조건부 원복→GPU/독립 allocation·fence/raw/headACK/current/적격 반환/기존 비영 중앙 정산·다중 노드다. 이어 동일 설치 P2 공식 사용자/복구→P3 운영/RC/최종 전수다. 같은 승인 재질의·완료 archive/CNI/키/source FIRST 반복·scope 연장0·첫 배포판 미완료다.

## v0.554 이력 — 최초 사용자 OCI namespace 생성 연결

[구현·경계](../../design/runtime-original-application-namespaces-v0554.md)/[검증](../../evidence/runtime-original-application-namespaces-v0554-2026-10-11.json). 기준 `6fbcddd` / schema062. 고정 containerd의 전용 application 최초 spec 생성에서 private IPC/UTS와 원래 sandbox CNI 경로를 작성한다. 받은 OCI/CRI 원문을 바꾸거나 namespace·GPU 권위를 채택하지 않는다. 새 unbound compiler는 독립 Run/Create namespace ABI를 조회·효과 전에 거절/검사하며 old bound/Owned/current 조건·중앙 usage/release·원장·Credit는 그대로다. 일반 런타임·동결 native70/SQL·lock/원본11/동결45/직전 private2870 보존이다.

신규45 포함 관련17파일 **792 수집/실행/통과**·fail/error/skip0·경고2·254.56초·동일 source/고유 case/collection-JUnit exact다. 전체565파일 **16,034 수집만/전수 실행0**이다. 별도 실제 Go SpecOpts27 case를 새 프로세스2에서 시험했으며 Python 통과 수에 합산0이다. 동일 원문1409 전후 보존·AMD64/ARM64 daemon/shim/frontend ELF6 offline 빌드 성공은 cluster/native/GPU 수용이 아니다.

실제 양 노드의 원래 GPU infrastructure3씩·typed PID1 읽기·driver610.43.02/580.95.05·mapping/보호 major·CDI3/4·Pod/DS binding·configz/UID/boot/제품4/Secret/API·DB Pod를 읽고 전후 대조했다. FD는 진단 후 닫았으며 retained native lifetime이 아니다. 제품 image523/host550 payload703·source AMD10/ARM1은 이전 공급 기준으로 유지·이번 source CAS/host 설치/group/예약/native/GPU 효과0이다. 개발 payload704·namespace 수정은 아직 미설치다. 실제 CDI metadata의 hook·추가 장치/GID/env는 기존 closed GPU OCI와 맞지 않으며 실제 사용자 OCI 관측으로 표시하지 않는다.

**다음 개발·시험:** P1-O3의 남은 CUDA/CDI 최초 OCI 생성 경로를 독립 정책으로 닫고 임의 hook/graphics/장치 권한 확대 없이 기존 fullwire/current/CAS/S1를 보존한다. 호환성이 갖춰진 한 묶음으로 coherent 공급/source current→실제 group/Pod selector·원래 manager/primary/kubelet의 retained first whole/Owned·조건부 원복→실제 GPU/독립 allocation·fence/raw/headACK/current/적격 반환·기존 비영 정산/다중 노드를 검증한다. 이어 동일 설치 P2 사용자/복구→P3 운영/RC/최종 전수다. 같은 승인 재질의·완료 source FIRST/CNI/키/archive 반복·scope 연장·Unknown/Credit/slot 임의 해제0·첫 배포판 미완료다.

## v0.553 이력 — ARM source FIRST·원래 FD 시작 준비 실제 수용

[실제 준비·경계](../../design/runtime-arm-source-original-preparation-v0553.md)/[검증](../../evidence/runtime-arm-source-original-preparation-v0553-2026-10-11.json). 기준 `4939915` / schema062. 승인된 AMD native13 CPU Pod에서 기존 typed manager/primary/kubelet kernel FD5를 한 세션으로 유지·current2회·close/원래 cgroup namespace 복구했다. 이 준비 세션은 native owner/accepted caller/first whole lifetime lease가 아니다. 양 노드의 실제 anchor/caller ELF·원래 PID1/kubelet 입력을 독립 수집했다.

ARM source4를 최신 host551 manifest/payload703에 공식 material v1 FIRST CAS0→1·exact replay·빈 source initialize/current reopen으로 처음 연결했다. stale CAS412×4·추가 변경0·정리 후 독립 TLS current8(AMD10/ARM1)·AMD 원문287/ARM 새28·capsule16/12/layout29/CNI6/key2/archive/parent pin 보존이다. 임시 CPU Pod2/정책2는 원래 UID 정리·실제 부재 확인, 제품4/Secret/API·DB Pod/node UID·boot/공식 사용자/scope/policy/Credit 보존이다. 빈 retained=ACK0·central session0을 allocation/fence/GPU/물리 반환 권위로 해석하지 않는다.

관련13파일 **669 수집/실행/통과**·신규0·fail/error/skip0·경고7·354.98초·동일 최종 source/고유 case/collection-JUnit exact다. 전체563파일 **15,989 수집만/전수 실행0**·source1504 변경0다. 효과 전 private 이미지 대조/전체-stat 비교 실패와 이전 입력 probe 실패를 보존했고 제품 guard/old Gap 완화·수정0이다. 새 회계기/권위0·보존35DB/수동 SQL/Unknown·Credit·slot 강제 해제0다.

**다음 개발·시험:** P1-O3 AMD source10/ARM source1·이미 공급된 compiler/CNI/키/archive를 재사용한다. 남은 독립 ARM infrastructure/native 선언·actual first-start recipes를 조합하고 공식 actual group/Pod selector→원래 manager/primary/kubelet를 실제 first whole 동안 유지하는 checked startup/Owned·조건부 원복→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 중앙 정산/다중 노드를 검증한다. 이어 동일 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수다. 완료한 공급/source FIRST/준비 세션 반복은 다음 작업이 아니다. 첫 배포판 미완료·scope 만료 연장0·동일 승인 재질의0·효과 직전 현재 권한/UID/boot/source/영향 대조는 유지한다.

## v0.552 이력 — 최신 manifest에 기존 source4 실제 연결

[실제 연결·경계](../../design/runtime-current-manifest-source-acceptance-v0552.md)/[검증](../../evidence/runtime-current-manifest-source-acceptance-v0552-2026-10-11.json). 기준 `3a05e34` / schema062. 기존 AMD source ID4·principal/device/scope를 유지하고 공식 material v2 CAS9→10으로 host551의 payload703/current manifest에 연결했다. exact replay/FIRST/current reopen4·old token401×4/stale CAS412×4·원래 UID Pod/정책 정리 후 독립 TLS current4가 실제 통과했다. 옛 원문259+새28·옛 capsule16/layout29/CNI6/key2/user archive·parent/link·제품4/Secret/API·DB Pod/node UID·boot·공식 사용자/scope/policy/Credit 보존이다.

관련14파일 **686 수집/실행/통과**·신규0·fail/error/skip0·경고2·370.09초·동일 최종 source/고유 case/collection-JUnit exact다. 전체563파일 **15,989 수집만/전수 실행0**이다. 제품·시험 source1504 변경0·새 회계기/상태 권위/원래 Gap 수정0이다. 빈 retained=ACK0·central session0은 실제 allocation/fence/GPU/물리 반환·정산 권위가 아니다. 제품 image523/실제 host source550·AMD source10과 ARM source 미수용을 구분한다. 같은 설치물 재공급·동일 source 재회전은 다음 작업이 아니다.

**다음 개발·시험:** P1-O3 공급된 compiler/CNI/key/archive/source10으로 독립 actual first-start 입력·원래 caller/native anchor·ARM source/infrastructure·한 retained original manager/primary/kubelet FD lifetime/조건부 원복→공식 actual group/Pod selector·checked first whole/Owned→실제 GPU/독립 allocation·fence/raw/headACK/current/적격 반환·기존 비영 중앙 정산/다중 노드다. 이어 동일 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수다. 첫 배포판 미완료·scope 만료 연장0·효과 직전 current 권한/UID/boot/source와 영향 대조·동일 승인 재질의/Unknown·Credit·slot 강제 해제/새 프로젝트 우회0이다.

## v0.551 이력 — 최신 코드의 양 노드 실제 offline 공급

[실제 설치·경계](../../design/runtime-current-offline-host-acceptance-v0551.md)/[검증](../../evidence/runtime-current-offline-host-acceptance-v0551-2026-10-11.json). 기준 `cf3cd0c` / schema062. 제품·시험 source1504 변경0이며 source550의 CDI/Options/metadata/compiler를 기존 v6 capsule/공식 installer로 실제 양 노드에 공급했다. 각 payload703/CLI27/layout29/CNI6·설치된 RO 사용자 archive/pause 검증·원래 UID 정리/독립 readback을 수용했다. 키/Calico 자격/옛 capsule15·11/AMD 원문259·원래 layout/parent/link·제품4/Secret/API·DB Pod/node UID·boot·공식 TLS 사용자/scope/policy/Credit 보존·새 권위/회계기0이다.

관련21파일 **1,042 수집/실행/통과**·신규0·fail/error/skip0·경고2·329.20초·같은 최종 source/고유 case/collection-JUnit exact다. 전체563파일 **15,989 수집만/전수 실행0**이다. 설치된 양 아키텍처 공식 compiler의 TEST 선언2 성공/재시작 거절4는 실제 first-start/member/native/GPU 수용이 아니다. 원래 root owner guard의 TEST 거절1과 private driver 실패를 보존·guard 완화0이다. source9 TLS current 전후 fresh·CAS0이며 아직 host544 manifest binding이다. 제품 image523·host source550의 실제 설치와 개발/사용자 수용 수준을 구분한다.

**다음 개발·시험:** P1-O3 같은 ID4의 새 manifest 공식 CAS9→10·replay/FIRST/current/old token/stale CAS 거절·옛 Gap/원문 보존→이미 공급된 compiler/CNI/키/archive로 독립 actual first-start 입력·caller/native anchor·ARM source/infrastructure·한 retained original manager/primary/kubelet FD lifetime/조건부 원복→actual group/Pod selector·checked first whole/Owned→실제 GPU/독립 allocation·fence/raw/headACK/current/적격 반환·기존 비영 중앙 정산/다중 노드다. 이어 같은 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수다. 첫 배포판 미완료·scope 만료 연장0·효과 직전 current/권한/UID/boot/source와 host/CNI 영향 대조·동일 승인 재질의/완료 공급 반복/Unknown·Credit·slot 강제 해제/새 프로젝트 우회0이다.

## v0.550 이력 — 공식 offline member compiler·기동/복구 경계

[구현·경계](../../design/runtime-member-offline-compiler-v0550.md)/[검증](../../evidence/runtime-member-offline-compiler-v0550-2026-10-11.json). 기준 `4dba313` / schema062. 독립 설치 config·CRI 설정을 기존 unbound 선언의 빈4 slot에만 작성하는 공식 CLI를 연결했다. 같은 원래 caller predicate는 새 member 조회 전에만 적용하고 bound/readonly/Owned에는 새 gate를 넣지 않는다. 원래 exact fullwire/S1/current/lease/CAS·중앙 usage/release/원장/Credit 유지·새 profile/journal/source/권위/회계기0다.

신규56 포함 관련21파일 **1,082 수집/실행/통과**·실패/오류/skip0·경고2·300.35초·동일 최종 source/고유 case/collection-JUnit exact다. 전체563파일 **15,989 수집만/전수 실행0**이다. 실제 양 노드 설치 config/manifest/ELF3를 RO 대조하고 같은 설정으로 개발 호스트 공식 CLI의 TEST 선언2/새 프로세스 재시작 거절2를 실행했다. 실제 first-start/member/native/GPU 수용이 아니다. AMD source9 네 개의 공식 TLS current는 이번 fresh 읽기·새 token/key/CAS0다. 초기 오류·53/56 집중·변경 전1,034 통과는 최종 합산0이다.

**다음 개발·시험:** P1-O3 공식 compiler로 독립 실제 first-start 입력 조합·남은 caller/native anchor·ARM source/infrastructure·한 retained original manager/primary/kubelet FD lifetime/조건부 원복→새547..550 포함 coherent 설치/source current→공식 actual group/Pod selector·checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 중앙 비영 정산/다중 노드다. 이어 같은 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수 실행이다. image523/host544 payload699/source9 유지·새 코드 미설치·이번 공식 사용자 API/CLI 새 읽기0·첫 배포판 미완료다. 같은 승인/CNI/key/archive 재사용·Unknown/Credit/slot 임의 해제/새 프로젝트 우회0·효과 직전 현재 권한/source/scope/UID/boot/version 및 영향 대조는 유지한다. 과거 다음 작업이나 TEST/GET/TLS를 실제 수용으로 대체하지 않는다.

## v0.549 이력 — P1-O3 첫 Create metadata 작성 완료

[구현·경계](../../design/runtime-member-container-metadata-v0549.md)/[검증](../../evidence/runtime-member-container-metadata-v0549-2026-10-11.json). 직전 다음 작업의 Create metadata/log 독립 작성은 구현했다. 중앙 preparation·현재 Pod로 결정하는 항목만 작성하고 기존 exact opaque/fullwire/S1/current/CAS·중앙 회계를 유지한다. P1 전체/첫 배포판 완료로 표시하지 않으며 아래 과거 다음 작업을 그대로 반복하지 않는다.

신규60 포함 관련19파일 **907 수집/실행/통과**·실패/오류/skip0·경고2·388.90초·동일 최종 source/고유 case/collection-JUnit exact다. 전체562파일 **15,933 수집만/전수 실행0**이다. 실제 양 노드 v1.35.5+rke2r2·UID/boot 및 기존 API Pod hash2의 로컬 Go equality는 호환성 진단이며 사용자 Create/native/GPU 수용이 아니다.

**다음 개발·시험:** P1-O3 독립 first-start 선언 조합·남은 opaque/native/caller·ARM source/infrastructure·한 retained original manager/primary/kubelet FD와 조건부 원복→새547..549 포함 coherent 설치/source current→공식 actual group/Pod selector·checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드다. 이어 같은 설치 P2 사용자/복구→P3 운영/runbook·RC/최종 전수 실행이다. image523/host544/source9 유지·새 코드 미설치·source9 최신 실제 TLS current는 직전547·이번 공식 사용자 CLI/source TLS 읽기0·첫 배포판 미완료다. 같은 승인/CNI/key/archive 재사용·Unknown/Credit/slot 강제 해제0·효과 직전 current 권한/source/scope/UID/boot/version과 영향 대조는 유지한다.

## v0.548 이력 — P1-O3 독립 native 옵션 준비 완료

[구현·경계](../../design/runtime-native-options-authoring-v0548.md)/[검증](../../evidence/runtime-native-options-authoring-v0548-2026-10-11.json). 직전 남은 native 입력 중 옵션 작성 경로를 구현·실제 설치 설정으로 검증했다. 완전한 첫 실행 선언/retained native lifetime을 완료했다고 표시하지 않는다. P1-O1/O2나 과거 다음 작업을 반복하지 않는다.

신규36 포함 관련10파일 **600 수집/실행/통과**·실패/오류/skip0·경고2·481.99초·동일 최종 source/고유 case/collection-JUnit exact다. 전체561파일 **15,873 수집만/전수 실행0**·초기26 중복 합산0이다. 양 노드의 기존 설치 config에서 독립 Options2개를 로컬 작성하고 원래 upstream bytes 전체/CPU·GPU validator4회가 수용했다. 이것은 실제 입력 custody/오프라인 검증이며 native Task/Create나 GPU 수용이 아니다.

**다음 개발·시험:** P1-O3 남은 Create fixed opaque·ARM source/infrastructure·원래 caller incarnation·한 retained original manager/primary/kubelet FD lifetime 및 조건부 원복을 연결한다. 새547/548 구현을 포함한 coherent 설치/source current를 실제 효과 전에 확인→공식 actual group/Pod selector와 checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 중앙 비영 정산/다중 노드다. 이어 같은 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수 실행이다. image523/host544 payload699 유지·새 코드 미설치·source9의 최신 실제 current는 직전547 증거·이번 공식 사용자 CLI/source TLS 읽기0이다. 이미 공급한 CNI/키/archive는 재사용하며 동일 승인 재질의·Unknown/Credit/slot 강제 해제0다. 효과 직전 현재 환경·권한·source/scope/UID/boot와 영향을 기존 승인과 재대조한다. 첫 배포판은 미완료다.

## v0.547 이력 — P1-O3 CDI 독립 비교 완료·실제 실행 미완료

[구현·경계](../../design/runtime-cdi-create-policy-v0547.md)/[검증](../../evidence/runtime-cdi-create-policy-v0547-2026-10-11.json). 직전 다음 작업이었던 독립 CDI Create 연결은 구현·경쟁/ACK 유실/재시작/거절 회귀까지 완료했다. 실제 plugin GET는 호환성 입력이며 allocation/fence/물리 반환 권위가 아니다. 아래 과거 버전의 다음 작업을 그대로 반복하지 않는다. P1 전체 및 첫 배포판 완료로 표시하지 않는다.

최종 관련28파일 **1,405 수집/실행/통과**·신규58 포함·실패/오류/skip0·동일 최종 source/고유 case/collection-JUnit exact다. 겹치지 않는 두 실행은 507통과(578.00초·경고2)와 898통과(595.72초·경고2)다. 전체560파일 **15,837 수집만/전수 실행0**·이전 실패/중복 통과 합산0이다. SQL001..062/uv.lock63/native70/원본11/동결45/서명 이력·직전 private1895를 보존했다.

**다음 개발·시험:** P1-O3 남은 독립 Create fixed/native 입력·ARM source/infrastructure·원래 caller incarnation·한 retained original manager/primary/kubelet FD lifetime 및 조건부 원복을 연결한다. 새 CDI 구현을 포함한 coherent 설치/source current를 실제 효과 전에 확인→공식 actual group/Pod selector와 checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 중앙 비영 정산/다중 노드다. 이어 같은 설치 P2 사용자·복구→P3 운영/runbook·RC/최종 전수 실행이다. image523/host544 payload699/source9 유지·새547 코드 미설치·첫 whole/GPU/반환/정산/첫 배포판 미완료다. 이미 공급한 CNI/키/archive 반복·같은 승인 재질의·Unknown/Credit/slot 강제 해제0이다. 효과 직전 현재 환경·권한·scope·UID/boot/source와 영향 범위를 기존 승인과 재대조한다.

## v0.546 이력 — P1-O3 ARM CNI·키 준비 완료

[실제 준비·경계](../../design/runtime-arm-native-input-preparation-v0546.md)/[검증](../../evidence/runtime-arm-native-input-preparation-v0546-2026-10-11.json). 기준 `3393465` / schema062. 기존 host544 ARM prefix에 공식 installer로 CNI ELF5/config1·native journal 키2를 최초 공급했다. 원본 CNI 자격 복사/ADD·DEL/native daemon/GPU0·키 원문 export0·새 source/CAS0다. 원래 UID 임시 CPU Pod1/deny-all 정책1 정리·실제 부재·독립 RO inode/full SHA·capsule11/layout29/old layout29/user archive/parent·link pin 보존을 확인했다. AMD source9 네 개의 공식 TLS current·제품4/Secret/API·DB Pod/양 node·helper·기존 공식 사용자 Draft1/placement1/Ready scope5/policy2/Credit 유지다. 사용자 읽기는 공급 후와 직전545 읽기의 대조이며 이번 공급 전 사용자 읽기라고 표시하지 않는다.

관련10파일 **464 수집/실행/통과**·fail/error/skip0·경고2·60.82초·고유 case/최종 source/JUnit exact·신규0다. 전체559파일 **15,779 수집만/전수 실행0**이다. 잘못된 시험명 collection exit4/실행0·RO exec URI414 실행 전 거절·private wrapper 변환 assertion을 보존하고 통과에 합산하지 않았다. source1492 변경0/SQL·lock63/native70/원본11/동결45/서명 이력/직전 private1792 보존·새 /tmp DB 종료/자체 잔존0이다. image523/host544/source9·scope 만료 `2026-10-11T15:08:20.940314Z` 연장0·보존35DB/수동 SQL/old product API·DB 접촉0다. 기존 snapshot의 old namespace UID GET-only는 구분한다.

실제 nvidia-device-plugin 설정은 `cdi-annotations,cdi-cri` / UUID이며 클러스터 설정 변경0·실제 사용자 Create 수신/GPU allocation 관측0이다. CDI 이름과 임의 request UUID를 미래 수신 packet에서 자체 승인하지 않는다. native FD lifetime/ARM source/first whole/GPU/반환/비영 정산·첫 배포판은 미완료다. 다음 P1-O3 개발·시험은 실제 CDI-only(annotations+CRI) 설정에 맞는 독립 Create 검증 연결이다. 독립 승인 device 목록과 일치하는 UUID annotation만 비교하고 원래 전체 wire/S1/current/native·중앙 usage/release·원장·Credit를 유지한다. 이어 ARM source/infrastructure·원래 caller incarnation·한 retained original manager/primary/kubelet FD와 조건부 원복→공식 actual group/Pod selector→checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·비영 정산/다중 노드다. 동일 설치 P2 사용자·복구→P3 운영/RC/최종 전수 실행 순서와 첫 배포판 종료 조건을 유지한다.

## v0.545 이력 — P1-O3 source9 연결, 실제 실행 미완료

[최신 상태](../../design/status.md)/[실제 검증](../../design/runtime-coherent-source-current-v0545.md)/[증거](../../evidence/runtime-coherent-source-current-v0545-2026-10-11.json). same-ID CAS8→9/exact replay/FIRST/current reopen4·old-token401×4/stale-CAS412×4·정리 후 독립 원문259/기존 pin 검증·같은 PID1 authenticated typed stream unit 조회를 실제 확인했다. 관련839 수집/실행/통과·전체15,779 수집만·image523/host shadow544/source9다. native lifetime lease/first whole/GPU/반환/비영 정산은 미완료다.

**다음 개발·시험:** P1-O3: source9/host544와 이미 공급한 원문·CNI·layout·키를 재사용한다. 남은 독립 Create fixed policy/native CRI·원래 caller incarnation·한 retained original manager/primary/kubelet FD lifetime 및 조건부 원복을 연결하고, 공식 actual group/Pod selector→checked first whole/Owned를 검증한다. ARM 원래 CNI·키/source 준비와 실제 GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 중앙 usage/release·원장·Credit 비영 정산/다중 노드는 필수다. source9/host544 공급 반복0·current/권한/scope 만료/UID/boot/feature와 효과를 기존 승인과 대조한다. 이어 동일 설치 P2 공식 사용자·재시작/복구→P3 운영/runbook·RC·최종 전수 실행이다. first whole/GPU/반환/정산·첫 배포판 미완료다. 같은 승인 재질의·완료 공급/회전 반복·fixture/GET/ACK/Pod 종료를 권위로 해석·Unknown/Credit/slot 강제 해제·새 프로젝트 우회·선택 기능/종료 조건 축소0이다.

## v0.544 이력 — P1-O3 최신 host 코드 공급, 실제 실행 미완료

[최신 상태](../../design/status.md)/[실제 설치·경계](../../design/runtime-coherent-host-supply-v0544.md)/[검증](../../evidence/runtime-coherent-host-supply-v0544-2026-10-11.json). host536에 없던 image/preflight/member 코드를 기존 offline v6로 양 노드에 공급했다. payload699/CLI27·layout29/AMD CNI6·installed RO user/pause·원래 UID 정리/독립 재검증·관련1,573 통과·전체15,779 수집만이다. 같은 제품/사용자/Credit/source4 revision8 전후 유지·CAS0·새 manifest/source current 연결은 미완료다. image523/host shadow544/source8 old536 binding이다.

**다음 P1-O3 개발·시험:** 같은 source ID4를 이번 manifest/prefix에 공식 CAS8→9로 연결·exact replay/FIRST/current reopen·old-token/stale-CAS 거절을 시험한다. 새 source/프로젝트로 우회하거나 source 등록을 native 권위로 취급하지 않는다. 남은 독립 Create fixed policy/native CRI·원래 caller incarnation·한 retained original manager/primary/kubelet FD 및 조건부 원복→공식 actual group/Pod selector→checked first whole/Owned다. effects 직전 current 권한/source/scope/UID/boot/feature·CNI/IPAM/log/cache/route/NP 영향을 승인과 대조·scope 만료 `2026-10-11T15:08:20.940314Z` 연장0이다.

이어 ARM 원래 CNI·실제 GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 중앙 usage/release·원장·Credit 비영 정산/다중 노드→동일 설치 P2 공식 사용자/복구→P3 운영/RC/최종 전수 실행이다. first whole/GPU/반환/정산·첫 배포판 미완료다. 같은 승인 재질의·완료 공급 반복·fixture/GET/ACK/Pod 종료의 권위 해석·Unknown/Credit/slot 강제 해제·선택 기능/종료 조건 축소0이다.

## v0.543 이력 — P1-O3 native journal 키 준비, first whole 미완료

[최신 상태](../../design/status.md)/[계약·구현](../../design/runtime-native-journal-key-preparation-v0543.md)/[검증](../../evidence/runtime-native-journal-key-preparation-v0543-2026-10-11.json). 기존 installer 명시적 native 키 준비·실제 AMD 새 파일2·독립 RO 검증·임시 CPU Pod/deny-all 정책 원래 UID 정리·source8/CNI/제품/node 보존을 완료했다. 관련348 실행/통과·신규28·전체15,779 수집만이다. 키 생성은 native/allocation/fence/반환/정산 권위가 아니다.

다음 **P1-O3 개발·시험:** 이미 만든 원문/CNI/layout/키를 재사용하고 남은 독립 Create fixed policy/native CRI·원래 infrastructure PID1/FD lease/caller incarnation을 완성한다. 필요한 coherent code539..543/source current 연결→공식 actual group/Pod selector·한 retained original manager/primary/kubelet FD·조건부 원복→checked first whole/Owned다. 효과 직전 current 권한/source/scope/UID/boot/feature·CNI credential/IPAM/log/cache/route/NP 영향과 기존 승인 대조·동일 승인 재질의/완료 공급·회전 반복/준비 전 SELF probe·Unknown0이다. scope 만료 `2026-10-11T15:08:20.940314Z` 연장0이다.

이어 ARM CNI·실제 GPU·독립 allocation/fence/raw/headACK/current·물리 반환·기존 중앙 비영 정산/다중 노드→동일 설치 P2 공식 사용자/복구→P3 운영/RC/전수 실행이다. image523/host536/source8 유지·첫 배포판 미완료·Unknown/Credit/slot 강제 해제/새 프로젝트 우회/선택 기능/종료 조건 축소0이다.

## v0.542 이력 — P1-O3 Create 경로 연결, first whole 미완료

[최신 상태](../../design/status.md)/[구현·경계](../../design/runtime-member-create-policy-v0542.md)/[증거](../../evidence/runtime-member-create-policy-v0542-2026-10-11.json). 닫힌 recipe로 실제 중앙/같은 Pod graph의 scratch·hosts host path 두 개만 작성한다. 독립 runtime/기존 종료 파일·S1/native/중앙 usage/release·원장·Credit 유지·새 profile/journal/권위/회계기0이다. 신규53·전체15,751 수집만·최종 관련21파일은 증거를 따른다. 실제 RO 제품/node/runtime/root pin 전후 보존·source/사용자/Credit 이번 TLS API 재검사0·image523/host536/source8 유지다.

다음 **P1-O3**는 두 member recipe/공급 원문/static pin 재사용·나머지 독립 Create fixed policy/native/journal/caller/anchor·원래 infrastructure PID1/FD lease→필요한 coherent offline/source current 연결→공식 actual group/Pod selector·한 retained original manager/primary/kubelet FD·조건부 원복→checked first whole/Owned다. 효과 직전 current 권한/source/scope/UID/boot/primary feature·host/CNI credential/IPAM/log/cache/route/NP 영향과 기존 승인 대조·같은 승인 재질의/완료 공급·회전 반복/준비 전 SELF probe·Unknown0·scope 만료 `2026-10-11T15:08:20.940314Z` 연장0이다.

이어 ARM CNI·실제 GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 중앙 비영 정산/다중 노드→동일 설치 P2 공식 사용자/복구→P3 운영/RC/전수 실행이다. **첫 배포판 미완료**·fixture/GET/ACK/Pod 종료의 권위 해석·Unknown/Credit/slot 강제 해제/새 프로젝트 우회/선택 기능/종료 조건 축소0이다.

최종 관련21파일 **1,110 실행/통과**·신규53·경고2·430.42초·전체15,751 수집만이다. 수정 전 회귀1109 통과는 source drift로 별도 보존·최종 합산0이다.

## v0.541 이력 — P1-O3 실제 member 정책 연결, first whole 미완료

[최신 상태](../../design/status.md)/[계약·구현](../../design/runtime-member-sandbox-policy-v0541.md)/[증거](../../evidence/runtime-member-sandbox-policy-v0541-2026-10-11.json). 기존 unbound 선언의 닫힌 recipe로 실제 중앙/같은 Pod graph에서 member 종속 필드만 작성하고 독립 운영자 runtime 정책을 보존한다. recipe 제거/full inputs 재검사·incoming/다른 Pod 정책 채택0·새 profile/journal/권위/회계기0이다. 신규55 포함 관련924 수집/실행/통과·전체15,698 수집만이다. 실제 RO node configz/source4/revision8/CNI·공식 TLS 사용자 전후 보존이다. base 후보는 완전한 선언·실제 user Run/first whole/Owned/GPU/반환/비영 정산 수용이 아니다. image523/host536/source8 유지·coherent code539/540/541 설치 미완료다.

다음 **P1-O3**는 이번 recipe/base 후보·기존 실제 static/공급 원문 재사용→남은 Create opaque/native/journal/caller/anchor·원래 infrastructure PID1/FD lease→필요한 coherent offline/source current 연결→공식 actual group/Pod selector·한 retained original manager/primary/kubelet FD·조건부 복구→checked first whole/Owned다. 효과 직전 current 권한/source/scope/UID/boot/primary feature·host/CNI credential/IPAM/log/cache/route/NP 영향을 기존 승인과 대조·같은 승인 재질의0이다. 완료 공급/회전 반복·준비 전 SELF probe/Unknown0이다.

이어 ARM CNI·실제 GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 중앙 비영 정산/다중 노드→동일 설치 P2 공식 사용자/복구→P3 운영/RC/최종 전수 실행이다. scope 만료 `2026-10-11T15:08:20.940314Z` 연장0·Unknown/Credit/slot 강제 해제/새 프로젝트 우회/선택 기능/종료 조건 축소0·**첫 배포판 미완료**다. fixture/GET/ACK/Pod 종료는 native/fence/반환·정산 권위가 아니다.

## v0.540 이력 — P1-O3 독립 입력의 조회 전 검증, first whole 미완료

[최신 상태](../../design/status.md)/[계약·구현](../../design/runtime-independent-input-preflight-v0540.md)/[실제·로컬 증거](../../evidence/runtime-independent-input-preflight-v0540-2026-10-11.json). 기존 native/source/layout/GPU/Kubernetes/V2-V3 오류 검사를 미해석 선언에도 공유·중앙 조회 전 거절한다. 새로운 profile/journal/authority/accountant·가짜 Binding/time/member SHA0이다. 관련705 수집/실행/통과·신규109·전체15,643 수집만이다. 실제 RO host536/runtime metadata·source4/revision8/CNI·동일 공식 TLS 사용자 전후 보존이다. 완전한 실행 선언·first whole/Owned/GPU/반환/기존 비영 정산 수용은 미완료다. 기존 API Pod opaque는 미래 사용자 정책이 아니며 새로운 권위를 제공하지 않는다. image523/host536/source8 유지·code539/540 coherent host 설치 미완료다.

다음은 **P1-O3**이다. 이번 private static 입력과 공급된 사용자/pause/CNI 원문을 재사용한다. 남은 독립 sandbox/create opaque·journal/caller/native anchor와 infrastructure 원래 PID1/FD 협력→필요한 coherent verifier539/preflight540 설치/source current 연결→공식 actual group/Pod selector→retained original manager/primary/kubelet FD·조건부 복구→checked first whole/Owned를 진행한다. current scope/권한/source/UID/boot/primary feature 및 Canal credential/IPAM/log/cache/route/NP 영향을 효과 직전 기존 승인과 대조·같은 승인 재질의0이다. 완료 공급/회전만 반복하거나 준비 전 SELF probe/Unknown을 만들지 않는다.

이어 ARM CNI·실제 GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 중앙 usage/release·원장·Credit 비영 정산/다중 노드→동일 설치 P2 공식 사용자/복구→P3 운영/RC/최종 전수 실행이다. scope 만료 `2026-10-11T15:08:20.940314Z` 연장0이다. Unknown/Credit/slot 강제 해제·새 프로젝트 우회·선택 기능/종료 조건 축소0·**첫 배포판 미완료**다. 과거 검사/fixture/ACK/GET/Pod 부재를 실제 native/fence/반환·정산 권위로 취급하지 않는다.

## v0.539 이력 — P1-O3 사용자 이미지 입력 공급, first whole 미완료

[최신 상태](../../design/status.md)/[계약·구현](../../design/runtime-readonly-image-inputs-v0539.md)/[검증](../../evidence/runtime-readonly-image-inputs-v0539-2026-10-11.json). 숨은 임시 디스크 의존성을 보정·실제 양 노드에 동일 v507 사용자 원문을 공급하고 원래 UID 정리 뒤 독립 RO 검증했다. 관련435 통과·전체15,534 수집만이다. image523/host536/source8 유지·verifier539는 operator-side이며 새 coherent host 설치는 미완료다.

다음 **P1-O3 개발·시험**은 이미 공급한 사용자/pause/CNI 원문 재사용→결함 보정 verifier와 남은 독립 opaque/native 정적 입력의 기존 coherent offline 조합/source current 연결→actual group/Pod selector·retained original manager FD/조건부 원복→checked first whole/Owned다. 효과 직전 현재 권한/source/scope/UID/boot/primary feature·Canal credential/IPAM/log/cache/route/NP 영향을 승인 범위와 대조한다. 같은 승인 재질의·완료 원문 재전송·정적 준비 전 Unknown/일회성 SELF probe0이다.

이어 ARM CNI·실제 GPU·독립 allocation/fence/raw/headACK/current·물리 반환·기존 중앙 비영 정산/멀티노드→같은 설치 P2 공식 사용자/복구→P3 운영/RC/최종 전수 실행이 필수다. 첫 배포판 미완료·원문 공급/fixture/Pod 부재를 native/반환/정산 수용으로 취급0이다.


## v0.538 이력 — P1-O3 기동 자격 준비 완료, 실제 실행 미완료

[최신 상태](../../design/status.md)/[계약·결과](../../design/runtime-startup-credentials-current-v0538.md)/[검증](../../evidence/runtime-startup-credentials-current-v0538-2026-10-11.json). 기존 Rancher 자격의 private 추출과 실제 TLS bootstrap current, source4/revision8·원문231·CNI6 보존을 확인했다. 관련349 통과·전체15,515 수집만이다. image523/host536/source8을 유지하며 추출 자격의 host staging·host entry/S1/first whole/Owned는 아직 수행하지 않았다.

다음 **P1-O3 개발·시험**은 남은 독립 opaque/native 정적 입력 완성→공식 사용자 start의 actual group/Pod selector 연결→한 retained original manager의 FD 수명/조건부 원복→checked first whole/Owned다. 현재 자격/source/scope/권한/UID/boot/primary feature와 실제 CNI credential/IPAM/log/cache/route/NP 영향을 효과 직전에 확인한다. 완료한 capsule/dir/CNI/source 공급을 반복하거나 정적 준비 없이 Unknown을 만들지 않는다. 같은 승인 범위는 재질의하지 않는다.

그 뒤 ARM CNI·실제 CNI/NP·GPU·독립 allocation/fence/raw/headACK/current·물리 반환·기존 중앙 비영 정산/멀티노드→같은 P2 공식 사용자/복구→P3 운영/RC/최종 전수 회귀가 필수다. 아직 첫 배포판 수용 조건을 충족하지 않았다.

## v0.537 이력 — 원래 Canal 입력 공급과 source8 실제 연결

[계약·구현](../../design/runtime-canal-inputs-source-binding-v0537.md)/[실제 source/CNI·최종 회귀](../../evidence/runtime-canal-inputs-source-binding-v0537-2026-10-11.json). 기준 `29ba490` / v0.536 / schema062다.
P1-O3 준비된 전용 경로에 기존 공식 installer의 `prepare-cni`를 구현했다. 원래 current prefix/manifest·CNI 디렉터리 inode와 보호된 original Canal 설정/ELF5/자격 메타데이터를 검사해 exact bytes6만 exclusive copy/fsync한다. 원래 Calico kubeconfig 경로는 유지·자격 복사/위임0·CNI ADD/DEL/daemon/native/host network 효과0이다. 기존/부분 생성은 보존·재시작/채택/자동 복구 거절·Owned/read/cleanup의 새 조건/새 journal/회계기0이다.
**실제 workstation1**에서 기존 source ID4·principal/device/scope를 유지하고 공식 source CAS7→8을 host536 manifest/prefix에 연결했다. 각 exact replay/FIRST/current reopen4·old-token401×4/stale-CAS412×4가 통과했다. 기존 원문203/새28·material/source leaf8·old capsule14·parent/link/mount를 보존했다. retained/head ACK0·central session0은 allocation/fence/물리 반환 권위가 아니다.
같은 승인3-cap/hostPID/Unconfined/RO host root/RW exact parent 임시 CPU Pod1/API-IP TCP8443 egress 정책1을 사용했다. official installer SHA를 검증하고 AMD prefix `runtime-pilot-cdb7d5ee61934db68708d5eb723487de`의 CNI ELF5/설정1을 실제 공급했다. 원래29 디렉터리 pin·copied6 inode/SHA·원본 CNI/자격과 다른 빈 구조를 원래 UID 정리 전후 independent RO helper로 대조했다. system Pod0·Calico 자격/원문/Unknown/기존 제품은 보존했다. **ARM CNI 공급/실제 CNI 실행은 아직0**이다.
신규25 포함 관련12파일 **628 수집/실행/통과**·fail/error/skip0·경고2·최종 source/고유 case/collection-JUnit exact다. 전체556파일 **15,470 수집만/전수 실행0**이다. 32 경쟁·부분 실패/새 프로세스 재시작 거절·원본/복사 bytes drift·directory 교체·malformed pin/profile/ELF/link를 시험했다. 초기사례18/보강21/변경 중 회귀488은 중복 합산0이다. Ruff/format2·mypy1·설계/OpenAPI/CRI descriptor/diff 통과다.
source1486 중 installer1 변경·다른1485/native70·SQL/lock63·원본11/frozen45/signed history·직전 private209+98+46+42+343 보존·새 /tmp 시험 PostgreSQL 잔존0이다. source1487·신규 test1·package payload697/host wheel/capsule/native ELF 변경0·새 build/rollout0이다. 최초 fixture 부모0775 거절3은 TEST private0700으로 보정·제품 guard 완화0이다. CNI metadata 경로 추정 실패3/FD 사전 guard 실패1/감사 필드명 오류를 기록했다. 실제 CRI info로 original CNI 기본 경로를 확인·FD guard 변경 없이 독립 같은 inode/bytes/actor 확인 뒤 최초 copy만 실행했다. FD 실패 원인은 미확정이다.
공식 TLS CLI 전후 제품4 UID/spec/Ready1·API/DB Pod/Secret hash·node/boot/helper·Draft1/placement1/Ready scope5/policy2/Credit 유지다. 기존 fixture read token2 재사용·새 token/제품/Rancher/CNI 자격·scope 연장0·만료 `2026-10-11T15:08:20.940314Z`다. 제품 image523/host 공급536 유지·source8·CNI 공급기537이며 host write는 실제다. 새로운 user group/예약/GPU/first whole/기존 비영 정산·kubelet 신호/device BPF·수동 DB/보존35DB/old pilot 접촉0이다.
**완전한 독립 입력·checked first whole/Owned·실제 GPU·독립 물리 반환·기존 비영 중앙 정산·첫 배포판 미완료**다. copy/source 등록/빈 ACK/Pod 부재를 native/fence/반환/회계 권위로 해석0이다.
**다음 P1-O3 개발·시험:** 이번 prefix/source8/AMD CNI 실제 pin을 유지·다음 capsule/source 공급을 반복하지 않는다. first whole에 필요한 sealed bootstrap/permission 자격·완전한 독립 opaque/native·actual group/Pod selector·원래 manager FD 수명/조건부 복구를 연결한다. 효과 직전 source/scope/권한/UID/boot/primary feature·실제 Canal의 credential/IPAM/log/cache/host route·NP 영향을 기존 승인과 대조→checked first whole/Owned다. static 준비 없는 Unknown/일회성 SELF probe0이다.
이어 ARM original CNI/실제 CNI-NP·GPU/독립 allocation-fence/raw/headACK/current/물리 반환·기존 usage/release/원장/Credit 비영 정산/멀티노드→같은 P2 공식 사용자/복구→P3 운영/RC/최종 전수 실행이다. 같은 승인 재질의·Unknown/Credit/slot 강제 해제·선택 기능/종료 조건 축소0이다.

## v0.536 이력 — 전용 빈 디렉터리 준비와 양 노드 실제 설치

[계약·구현](../../design/runtime-private-layout-host-supply-v0536.md)/[실제 두 노드·최종 회귀](../../evidence/runtime-private-layout-host-supply-v0536-2026-10-11.json). 기준 `7391bef` / v0.535 / schema062다.
P1-O3 explicit private layout을 기존 offline installer의 `prepare-layout`으로 구현했다. 원래 prefix inode/manifest·기존 capsule 전체 hash를 검사하고 고정 빈 디렉터리29만 exclusive mkdir/FD pin/fsync로 만든다. 기존·부분 생성은 보존/재실행 거절·자동 채택/복구/정리0이다. Owned 복구의 새 조건이나 새 journal·권위·회계기를 만들지 않는다.
개발533/534/535를 포함한 coherent offline ELF6·제품 wheel7·의존31/arch·payload697을 새 prefix `runtime-pilot-cdb7d5ee61934db68708d5eb723487de`로 **workstation1/AMD64와 spark-6bd6/ARM64에 실제 설치**했다. 공식 CLI27/파일46·payload697·native version/config dump·원래 FD 없는 frontend exit2를 검증했다. 노드별29개의 실제 원래 inode/빈 구조를 임시 자원 정리 전후 대조했다. 이는 실제 host write이며 first native/GPU 수용은 아니다.
기존 승인3-cap installer/hostPID/AppArmor Unconfined/RO host root/RW exact parent 범위다. 임시 CPU Pod2/label deny-all 정책2만 만들고 원래 UID 조건으로 정리했다. old capsule13/9·AMD 원문203·parent/link/mount/defaults/99 부재와 제품4 UID/spec/Ready1·API/DB Pod/Secret hash·node/boot/helper를 보존했다.
신규30 포함 관련8파일 **274 수집/실행/통과**·fail/error/skip0·경고2·최종 source/고유 case/collection-JUnit exact다. 전체555파일 **15,445 수집만/전수 실행0**이다. 32 경쟁 단일 승자·mkdir/fsync 부분 실패/재실행·기존 파일/dir/link의 새 격리 프로세스 거절12·prefix 교체/manifest 변조를 시험했다. 집중30/보강 전274를 중복 합산0·Ruff/format2·mypy1·설계/OpenAPI/CRI descriptor/diff 통과다.
source1485 중 기존 installer1만 변경·다른1484/native70·SQL/lock63·원본11/frozen45/signed history·직전 private98+46+42+343 보존·새 /tmp 시험 PostgreSQL 잔존0이다. source1486·신규 test1이다. 초기 존재하지 않는 시험 선택 exit4/실행0·typing1·시스템 Python import 실패2는 기록·제품 guard 완화0이다.
공식 TLS CLI 전후 Draft1/placement1/Ready scope5/policy2/Credit 유지다. 같은 issuer/key/subject의 1시간 fixture 읽기 token2만 사용·제품/Rancher 자격 회전/범위 연장0·만료 `2026-10-11T15:08:20.940314Z`다. 제품 image523 유지·host supply536·source 마지막 revision7 유지/**이번 CAS0**다. 원문·journal 내용·키·CNI 실행 설정·daemon·kubelet 신호/device BPF·새 예약/group/GPU·수동 DB/보존35DB/old pilot 접촉0이다.
**완전한 독립 입력·checked first whole/Owned·실제 GPU·독립 물리 반환·기존 비영 중앙 정산·첫 배포판 미완료**다. 빈 디렉터리/설치/ACK/Pod 정리를 allocation/fence/반환/회계 권위로 해석0이다.
**다음 P1-O3 개발·시험:** 이번 원래 pin을 유지하고 actual CNI/밀봉 자격/완전 독립 opaque·native 선언을 준비→같은 공식 source CAS7→8을 이번 manifest/prefix에 연결·replay/old-token/stale-CAS/current reopen→actual group/Pod selector/원래 manager FD 수명/조건부 복구→checked first whole/Owned다. 완료 공급 반복·static 준비 없는 Unknown/일회성 SELF probe0이다.
이어 실제 GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 usage/release/원장/Credit 비영 정산/멀티노드→같은 P2 공식 사용자/복구→P3 운영/RC/최종 전수 실행이다. 같은 승인 재질의·Unknown/Credit/slot 강제 해제·선택 기능/종료 조건 축소0이다.

## v0.535 이력 — 실제 kubelet·CNI 주석의 닫힌 비교 계약

[계약·구현](../../design/runtime-kubelet-annotation-contract-v0535.md)/[실제 읽기·로컬 회귀](../../evidence/runtime-kubelet-annotation-contract-v0535-2026-10-11.json). 기준 `713ebfe` / schema062다.
P1-O3 actual 입력 수집에서 기존 API Pod의 kubelet-local 진단2와 API-only CNI 결과3의 차이를 확인·닫힌 opt-in 비교 계약을 구현했다. 미래 timestamp/RPC를 만들거나 incoming/주석을 정책·native 권위로 채택0이다.
deferred Run/Create+original custody에만 적용·same-frame 선언/독립 opaque를 RPC 직전 재검사·immutable 정책 고정이다. 받은 first raw/canonical 실제 Run/sandbox config/S1과 full Pod 전후 검사를 보존한다. 일반주석/network 입력·hostpath/security/device·current 권한/중앙 graph/native·회계 검사 완화0·legacy exact 그대로다.
신규80 포함 관련14파일 **693 수집/실행/통과**·fail/error/skip0·경고2·같은 최종 source/고유 case/collection-JUnit exact다. 전체554파일 **15,415 수집만/전수 실행0**·집중76/초기59·97/중단84 중복 합산0이다.
초기 집중2·다음 fixture4 실패와 검토 보강 전 회귀 exit2 중단을 보존했다. tuple/list assertion·Start 누락·시험 loop 위치를 보정·제품 current/kernel/native guard 완화0이다. 최종 Ruff/format6·mypy4·설계/OpenAPI/CRI descriptor/diff 검사 통과다.
실제 GET·공식 TLS CLI 전후 제품4 UID/spec/Ready1·API/DB Pod/Secret hash·node UID/boot/helper·Draft1/placement1/Ready scope5/policy2/Credit 보존이다. 같은 기존 fixture read token2 재사용·새 token/만료 연장0이다.
양 노드 configz와 AMD 기존 RO helper로 host532 payload695/hash·GPU mapping1/CDI3/driver/file/directory pin·known primary API sandbox config를 읽었다. host exec는 실제·host write/새 resource/source CAS/group/예약/GPU/first native·kubelet 신호/device BPF·수동 DB/보존35DB/old pilot 접촉0이다.
처음 access 인자 오류·crictl status NotFound2·direct Python quoting 실패·사용자 읽기 참고 경로 오류를 보존했다. typed actual Pod UID selector+same sandbox Status 및 보정된 공식 CLI 읽기가 성공했다. NotFound를 Pod 부재/반환으로 해석0이다.
기존 source1483 중 제품3/test1 변경·다른1479/native70·SQL/lock63·원본11/frozen45/history·직전 private46+42+343 보존·새 /tmp fixture 종료/자체 PostgreSQL 잔존0이다. 신규 제품1/test1·source1485다.
현재 image523/AMD host532·마지막 source7·개발535 미설치다. **완전한 독립 입력·checked first whole/Owned/GPU/물리 반환/기존 비영 중앙 정산·첫 배포판 미완료**다. 새 prefix native/state/netns 부재를 보존·미래 inode/PID/Pod/receipt 작성0이다.
**다음 P1-O3 개발·시험:** 기존 승인 RW parent의 explicit private layout 준비→실제 pin/나머지 독립 opaque/native·actual group/Pod selector·원래 manager FD 유지/조건부 복구→이번 필요한 변경을 한 coherent 공식 offline 설치/source current CAS로 묶어 checked first whole/Owned를 실행한다. 완료한 공급만 반복·static 준비 없는 Unknown/일회성 SELF probe0이다.
이어 실제 GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 usage/release/원장/Credit 비영 정산/멀티노드→같은 P2 공식 사용자/복구→P3 운영/RC/최종 전수 실행이다. 같은 승인 재질의·Unknown/Credit/slot 강제 해제·목표 축소0이다.

## v0.534 이력 — 독립 런타임 opaque 정책의 닫힌 작성 경로

[계약·구현](../../design/runtime-cri-policy-authoring-v0534.md)/[로컬·실제 읽기 검증](../../evidence/runtime-cri-policy-authoring-v0534-2026-10-11.json).
기준 `237dee1` / schema062다. 독립 runtime 잔여 필드 dict를 원래 opaque bytes로 작성하는 `runtime_cri_policy.sandbox_policy/create_policy`를 제품 Python 패키지에 추가했다. 미래 full RPC/member/CID/program을 만들거나 전송0이다.
동결 descriptor·기존 opaque 검사를 재사용하고 unknown/alias/null/coercion·금지된 member/program/중앙 resource 필드는 empty/default여도 거절한다. 반복 순서·message presence·나머지 runtime/security/mount/device/annotations를 보존한다. 자동 승인 출처·새 source/profile/API/console·journal·회계기0이다.
신규52 포함 관련7파일 **354 수집/실행/통과**·fail/error/skip0·경고2·같은 source/고유 case/collection-JUnit exact다. 전체553파일 **15,335 수집만/전수 실행0**·초기 집중50 중복 합산0이다. 32 경쟁과 두 새 프로세스의 작성/원본 보존을 시험했다.
기존 source1481 전부/native70·SQL/lock63·원본11/frozen45/history·직전 private42+343 보존·새 /tmp fixture 종료/자체 PostgreSQL 잔존0이다. 새 제품1/test1·source1483이며 기존 ingress/중앙 current/native/회계 코드 변경0이다.
실제 GET·공식 TLS CLI로 제품4 UID/spec/Ready1·API/DB Pod/Secret hash·node UID/boot/helper·Draft1/placement1/Ready scope5/policy2/Credit 전후를 보존했다. 같은 fixture issuer/key/subject 1시간 읽기 token2만 private 발급·제품 자격/범위 만료 연장0이다.
actual cluster resource 변경·pilot host exec/write·source CAS/새 group/예약/GPU·kubelet 신호/device BPF·수동 DB/보존35DB/old pilot DB 접촉0이다. 제품 image523/current 읽기와 마지막 host532/source7 검증을 구분·이번 host prefix/source readback0/개발534 host 설치0이다.
**완전한 실제 opaque/native 선언·first whole/Owned/GPU/독립 물리 반환/기존 비영 중앙 정산·첫 배포판 미완료**다. 작성 성공·TEST literal·hash를 native/반환 승인으로 해석0이다.
**다음 P1-O3 개발·시험:** 이번 제품 함수를 operator-side 준비에 사용해 실제 독립 runtime 값으로 완전한 정책/native 입력을 준비하고 actual group/Pod selector·원래 manager FD 유지/조건부 original 복구→coherent prefix `runtime-pilot-f08b9ecbfab824c91bf9c0d8f4cf67ed`/source7의 한 retained owner checked first whole/Owned를 연결한다. 작성기만을 위한 완료 공급/rollout 반복·static 준비 없는 Unknown·일회성 SELF probe0이다.
효과 직전 current scope/권한/UID/boot/primary feature/공유 Pod 영향→실제 GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 usage/release/원장/Credit 비영 정산/멀티노드→같은 P2 사용자/복구→P3 운영/RC/최종 전수 실행이다. 같은 승인 재질의·Unknown/Credit/slot 강제 해제·목표 축소0이다.

## v0.533 이력 — 미해석 자원·RPC의 중앙 조회 전 거절

[계약·구현](../../design/runtime-member-input-preflight-v0533.md)/[로컬 검증](../../evidence/runtime-member-input-preflight-v0533-2026-10-11.json).
기준 `be7d5e2` / schema062다. P1-O3 미해석 선언의 device/자원·RPC 검사가 중앙 멤버 조회 뒤였던 순서를 보정했다. 기존 intent/RPC 검사를 공통 순수 함수로 재사용해 조회·operator 자격 보유 전에 거절한다.
미래 Binding/attempt/generation/time/Pod/native 권위를 생성0·중앙 current/graph/실제 Pod·effect-time/lease/S1/CAS·기존 usage/release/원장/Credit 경계는 그대로다. 모든 나머지 static 입력 준비나 실제 first 수용을 완료했다고 표시0이다.
신규45 포함 관련14파일 **585 수집/실행/통과**·fail/error/skip0·경고2·고유 case/같은 source/collection-JUnit exact다. 전체552파일 **15,283 수집만/전수 실행0**·집중163 중복 합산0이다.
초기 baseline45 실패와 sandbox 집중30 실패/133 통과를 보존했다. 선언 JSON tuple/list 비교22는 TEST assertion을 보정·기존 kernel 신원 거절8은 같은 제품 검사를 실행 호스트에서163 통과로 검증했다. 제품 kernel/native guard 완화0이다.
source1481 중 기존 제품3 변경/신규 test1·기존 다른1477/native70·SQL/lock63·원본11/frozen45/history·직전 private343+69 보존·새 /tmp PostgreSQL fixture 종료/자체 잔존0이다.
이번 실제 cluster 읽기/변경·pilot host exec/write·source CAS/새 예약/GPU·kubelet 신호/device BPF·수동 DB/보존35DB/old pilot DB 접촉0이다. 마지막 실제 image523/host532/source7을 이번 current snapshot으로 표시0·개발533 미설치다.
**첫 whole/Owned/실제 GPU/독립 물리 반환/기존 비영 중앙 정산·첫 배포판 미완료**다.
**다음 P1-O3 개발·시험:** coherent prefix `runtime-pilot-f08b9ecbfab824c91bf9c0d8f4cf67ed`/source7을 유지하고 나머지 독립 opaque/native·실제 group/Pod selector·원래 manager FD 유지/조건부 original 복구→한 retained owner의 workstation1 checked first whole/Owned를 연결한다. 공급/rollout 반복·static 준비 없는 Unknown/일회성 SELF probe0이다.
효과 직전 current 권한/scope/UID/boot/primary feature/공유 Pod 영향 재검사→GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 중앙 비영 정산/멀티노드→같은 P2 공식 사용자/복구→P3 운영/RC/최종 전수 실행이다. 같은 승인 재질의·Unknown/Credit/slot 강제 해제·새 회계기·fixture/ACK/Pod 종료로 실제 수용 추정0이다.

## v0.532 이력 — 현재 FIRST 검사의 양 노드 설치와 source CAS 연결

[공급·계약·영향](../../design/runtime-current-guard-host-supply-v0532.md)/[실제·로컬 검증](../../evidence/runtime-current-guard-host-supply-v0532-2026-10-11.json).
기준 `bc52b45` / schema062·source1480/native70 변경0이다. installed host527에 없던 개발528/529 native floor·전환 전 FIRST 검사를 기존 공식 offline 경로로 양 node에 실제 설치했다.
wheel7/dependency31/arch·whole ELF6·paired manifest2/v6 capsule2·현재 payload695/lock export를 offline 빌드/대조했다. selected native builder input38과 repository native70은 별도 수다.
새 prefix `runtime-pilot-f08b9ecbfab824c91bf9c0d8f4cf67ed`의 fresh Python/CLI27/artifact46·handler·native version/config dump·원래 FD 없는 frontend exit2·같은 현재 guard 모듈을 검증했다. 원래 UID 정리 후 같은 readback이다.
기존 install3-cap/hostPID/Unconfined/RO root/RW exact parent/NNP 설정/RuntimeDefault·privileged=false/hostNetwork=false·SA token0 경계다. installer3을 actual native parent13/CNI child 실행으로 표시0이다.
같은 source ID4/principal/profile/capability/device/scope의 공식 TLS CAS6→7·exact replay4/FIRST4/current loader4·old-token401×4/stale-CAS412×4가 통과했다. 새 raw/retained·ACK0/central session0은 allocation/fence/반환 권위가 아니다.
기존 원문175/Gap/key/outbox/history·AMD 과거 capsule12/ARM8·원래 parent/mount/pin을 보존했다. 새 source leaf8/file28·총203이다. 임시 Pod3/정책3 original UID 정리·system Pod0·정리 후 source4 current TLS reopen이다.
초기 source preflight는 local private directory0775를 거부·외부 효과0/실패 보존 후0700 보정·제품 guard 완화0이다. 새 prefix/stage/source leaf 쓰기는 실제 host 영향이며 host write0이라고 표시하지 않는다.
관련4파일 **128 수집/실행/통과**·fail/error/skip0·경고2·74.95초·같은 source/고유 case/collection-JUnit exact다. 전체551파일 **15,238 수집만/전수 실행0**·신규0·이전349/449 중복 합산0이다.
제품4 UID/spec/Ready1·API/DB Pod·Secret hash·node UID/boot/helper·공식 TLS Draft1/placement1/Ready scope5/policy2/Credit 금액 전후 보존·만료 `2026-10-11T15:08:20.940314Z` 연장0이다.
SQL/lock63·원본11/frozen45/history·직전 private69+371 보존·이번 DB fixture 기동/잔존0이다. 수동 DB/보존35DB/old pilot DB·기존 host 설정/kubelet 신호/device BPF·제품 rollout·새 group/예약/GPU/native facts0이다.
installed image523/host532/source7이다. **현재 host/source 공급 완료·첫 whole/Owned/실제 GPU/독립 물리 반환/기존 비영 중앙 정산·첫 배포판 미완료**다.
**다음 P1-O3 개발·시험:** 이번 coherent prefix/source7을 다시 공급하지 않고 독립 나머지 opaque/native·실제 group/Pod selector·원래 manager FD 수명/조건부 복구를 연결한다. static 준비 없이 Unknown을 만들거나 일회성 SELF probe로 parent/S1을 소비하지 않는다.
한 retained owner에서 효과 직전 current scope/권한/UID/boot/primary feature/공유 Pod 영향→workstation1 checked first whole/조건부 원복·Owned 복구→실제 GPU/독립 allocation·fence/raw/headACK/current/물리 반환·기존 usage/release·원장·Credit 비영 정산/멀티노드다.
이어 같은 P2 공식 사용자/복구→P3 운영/RC/최종 전수 실행이다. 동일 승인 질의·Unknown/Credit/slot 강제 해제·중복 회계기·fixture/ACK/Pod 종료로 실제 수용 추정·선택 기능/종료 조건 축소0이다.

## v0.531 이력 — 실제 GPU device 거절 원인과 SELF 기동 순서 검증

[계약·실제 원인](../../design/runtime-device-policy-cause-v0531.md)/[실제·로컬 검증](../../evidence/runtime-device-policy-cause-v0531-2026-10-11.json).
기준 `b0c397e` / schema062다. 기존 승인13을 같은 workstation1 전용 Pod에 적용·동일 권한 재승인0이다. privileged=false/hostPID/RO host root/RW exact parent/hostNetwork=false 경계다.
실제 root→SELF cgroup5의 원래 FD·identity·direct/effective IDs를 전후 대조했다. 상위4에는 program0·container leaf에는9581/9585 두 개가 있고 원문55/64 instructions를 보존했다.
BPF13/15/16 읽기만·load/attach/detach/test-run0·원래 cgroup view 복원이다. 실제 /dev/null 읽기 성공·NVIDIA3 open EPERM과 offline12 contexts/24 evaluations가 일치한다. write/mknod syscall0이다.
두 leaf device 정책은 GPU 거절의 충분한 원인·추가 capability는 device 허가가 아니다. 다른 LSM/driver 배제나 배치 뒤 접근 성공·root/ancestor의 미래 허가를 증명하지 않는다. 임의 filter 변경/privileged 우회0이다.
기존 제품 순서는 parent Known→creator Known→원래 SELF custody→원래 handle→daemon/owner→GPU driver다. unplaced Pod의 진단 실패와 실제 전체 경로의 성공/실패를 구분한다.
정상·parent/creator 응답 유실·SELF/handle 실패의 신규5는 원래 local pidfd/S1/child를 사용·PID1/배치는 TEST다. 실패 후 daemon intent/spawn·같은 session 재시도0·S1 pending 보존이다.
관련5파일 **349 수집/실행/통과**·fail/error/skip0·경고2·64.88초·같은 source/고유 case/collection-JUnit exact다. 전체551파일 **15,238 수집만/전수 실행0**·집중5 중복 합산0이다.
초기 offline context 집계 AssertionError와 잘못된 시험 경로 exit4/실행0을 보존·제품 guard 완화0이다. source1480 중 시험1만 변경·제품/native70·SQL/lock63·원본11/frozen45/history·직전 private71+77+94 보존이다.
Pod1/정책1 original UID 정리·제품4 UID/spec/Ready1·Secret hash·API/DB Pod/node/helper 전후 보존이다. 현재 공식 TLS Draft1/placement1/Ready scope5/policy2/Credit은 직전530 종료 snapshot과 대조·이번 시험 전 snapshot으로 표시0이다.
DB fixture 기동/잔존0·수동 DB/보존35DB/old pilot DB·host 파일 쓰기/process 이동/kubelet 신호/S1/새 예약/GPU/source CAS0이다. API 부재/Pod 종료/ACK를 반환으로 해석0이다.
installed image523/host527/source6 유지·개발529 미설치다. **first whole/Owned/실제 GPU/독립 물리 반환/기존 비영 중앙 정산·첫 배포판 미완료**다.
**다음 P1-O3 개발·시험:** 확인한 leaf 원인 진단·완료 제품 rollout 반복 대신 개발529 coherent 설치 조합과 독립 opaque/native/source·실제 group/Pod selector·원래 manager FD/조건부 복구를 준비한다. 일회성 SELF probe로 parent/S1을 소비하지 않는다.
한 retained whole owner에서 효과 직전 current scope/권한/UID/boot/primary feature/공유 Pod 영향을 재확인→checked first/조건부 원복·Owned→실제 GPU/독립 allocation·fence/raw/headACK/current/물리 반환·기존 usage/release·원장·Credit 비영 정산/멀티노드다.
이어 같은 P2 공식 사용자/복구→P3 운영/RC/최종 전수 실행이다. 동일 승인 반복 질의·Unknown/Credit/slot 강제 해제·중복 회계기·선택 기능·종료 조건 축소0이다.

## v0.530 이력 — 승인13의 실제 전달과 원래 FD 준비 검증

[최신 상태](../../design/status.md)/[계약·실제 영향](../../design/runtime-native-parent-envelope-acceptance-v0530.md)/[검증](../../evidence/runtime-native-parent-envelope-acceptance-v0530-2026-10-11.json).
기준 `0974883` / schema062·제품 source1480 변경0이다. 이번 실제 사용자 응답으로 workstation1 전용 Pod의 추가7을 승인받아 부여·검증했다. 같은 변경분을 다시 묻지 않는다.
기존6 + CHOWN/DAC_OVERRIDE/FOWNER/KILL/SETGID/SETUID/MKNOD7의 실제 CapEff/Prm/Bnd가 기존 native+CNI13과 정확히 일치·NNP1/Seccomp2다. 비특권/hostPID/Unconfined/RO host root/RW exact parent/hostNetwork=false 경계를 유지했다.
같은13-cap Pod의 OriginalCgroupView 진입·원복, 원래 kubelet/primary kernel FD 보유·현재 신원 대조·닫기가 통과했다. 이는 기술 입력 준비이지 FIRST/S1/Owned·allocation/fence/반환 권위가 아니다.
GPUMap 수집은 실패했고, 별도 진단에서 `/dev/nvidiactl`, `/dev/nvidia0`, `/dev/nvidia-uvm` open EPERM·nvidia-smi exit255를 확인했다. 정확한 device-policy 원인·완전 native 생성 경로는 미검증·임의 device 허용/privileged 우회0이다.
임시 Pod1/정책1을 원래 UID 조건 정리·제품4 UID/spec/Ready1·Secret hash·node/helper·Draft1/placement1/Ready scope5/policy2/Credit 금액을 보존했다. 만료 연장0·API 부재를 GPU 반환으로 해석0이다.
관련3파일 **111 수집/실행/통과**·fail/error/skip0·경고2·66.19초·같은 source/고유 case/collection-JUnit exact다. 전체551파일 **15,233 수집만/전수 실행0**·신규 시험0·이전449 중복 합산0이다.
source1480/native70·SQL001..062/uv.lock63·원본11/frozen45/history·직전 private77+94 보존·이번 DB fixture 기동0/잔존0이다. host 파일 쓰기/kubelet 신호/S1·새 예약/GPU 작업/source CAS·수동 DB/보존35DB·old pilot DB 접촉0이다.
installed image523/host527 유지·개발529 미설치다. **첫 whole native/Owned/GPU/독립 물리 반환/기존 비영 중앙 정산·첫 배포판 미완료**다.
**다음 P1-O3 개발·시험:** 추가7 재승인이 아니라 실제 device 접근 경계와 기존 관리 creator/S1 순서 대조→독립 원문/opaque·current coherent 조합·actual group/Pod selector·원래 manager FD 준비→효과 직전 권한/UID/boot/scope/primary feature/공유 Pod 영향→checked first whole·조건부 원복·Owned다.
이어 실제 GPU/독립 allocation·fence/raw/headACK/current/물리 반환·기존 중앙 비영 정산/멀티노드→같은 P2 공식 사용자·복구→P3 운영/RC/최종 전수 실행이다. Unknown 강제 해제·새 회계기·fixture/ACK/Pod 종료로 실제 수용 추정0이다.

## v0.529 이력 — FIRST native 사전 검사와 전환·bind 이전 거절

[최신 상태](../../design/status.md)/[계약](../../design/runtime-kubelet-native-preflight-v0529.md)/[검증](../../evidence/runtime-kubelet-native-preflight-v0529-2026-10-11.json).
기준 `ea1a698` / schema062다. 개발528의 S1 이전 검사만으로는 checked activation의 원래 kubelet 전환보다 먼저 부족을 거절하지 못하는 코드 순서를 확인했다. 실제 전환은 실행하지 않았다.
기존 `_validate_launch_envelope`를 FIRST 공통 current에 재사용·atomic listener bind 직전 재검사한다. manager constructor/check/provision/checked activation이 동일 기존 native/CNI13을 검사하며 새 mask·권위·회계기0이다.
metadata/read/기존 recorded resources close에는 NEW native admission을 요구하지 않는다. 그 읽기 성공은 실제 signed Owned 복구나 native authority가 아니다.
신규35 포함 관련13파일 **449 수집/실행/통과**·fail/error/skip0·경고2·동일 final source/고유 case/collection-JUnit exact다. 전체551파일 **15,233 수집만/전수 실행0**이다.
root/cap/central·metadata producer early-floor 긍정은 TEST이며 실제 kernel/pidfd/Unix/원래 FD·leaf 보존과 구분했다. 기존 실제 unprivileged writable-S1/native 거절과 신규 실제 부모의 child/publication 이전 거절은 유지한다.
source1480 중 기존5 변경/신규 test1·native70/SQL-lock63/원본11/frozen45/history/직전private94 보존·시험 실행 호스트의 새 /tmp PostgreSQL 잔존0이다.
이번 actual cluster GET/변경·host exec/write·kubelet 신호·추가 capability·source CAS/새 예약·GPU·수동 DB·보존35DB/old pilot 접촉0이다. 개발529 미설치·마지막 실제 제품 image523/host527/source6와 구분한다.
**첫 native/Owned/GPU/독립 물리 반환/기존 비영 중앙 정산·첫 배포판 미완료**다. v528에서 실제 확인한 기존6 대비 CHOWN/DAC_OVERRIDE/FOWNER/KILL/SETGID/SETUID/MKNOD7의 workstation1 전용 Pod 변경분은 여전히 미승인·부여0이다.
**다음 P1-O3 개발·시험:** 위7 변경분 확정→current coherent 설치 조합/독립 opaque·actual group/Pod selector/원래 manager FD 준비→효과 직전 scope/권한/UID/boot/primary feature·공유 Pod 영향→checked first whole/조건부 원복·Owned→GPU/독립 allocation·fence/raw/headACK/current/물리 반환/기존 비영 중앙 정산·멀티노드다.
이어 같은 P2 공식 사용자·복구→P3 수용/RC/최종 전수 실행이다. 동일 승인 반복 질의/새 Unknown 성급한 생성·강제 해제/원장·Credit 우회/optional 기능/종료 조건 축소0이다.

## v0.528 이력 — 실제 native capability 차이 확인과 S1 이전 거부

[최신 상태](../../design/status.md)/[계약](../../design/runtime-native-launch-envelope-v0528.md)/[검증](../../evidence/runtime-native-launch-envelope-v0528-2026-10-11.json).
기준 `6832866` / schema062·실제 제품 image523/host Python527/source revision6 유지다. 개발528 사전 검사는 아직 실제 host에 설치하지 않았다.
workstation1의 기존 승인6-capability 임시 Pod에서 실제 CapEff/Prm/Bnd·NNP1/Seccomp2를 읽었다. CNI 검사는 통과하지만 기존 native+CNI 고정13 요구 중 CHOWN/DAC_OVERRIDE/FOWNER/KILL/SETGID/SETUID/MKNOD7이 없다.
`_configured`의 첫 writable S1 전에 기존 native/CNI mask를 함께 검사한다. 새 capability·권위·회계기0·native 효과 직전 재검사/metadata-only/read/Owned 경계 유지다.
신규45 포함 관련14파일 **553 수집/실행/통과**·fail/error/skip0·경고2·고유 case/동일 final source/collection-JUnit exact다. 전체550파일 **15,198 수집만/전수 실행0**이다.
실제 GPUMap/NVML/CDI 원문3·device-plugin/DCGM 현재 프로세스 후보2를 읽었다. 이는 다음 실행자·allocation/fence/물리 반환 권위가 아니다. native/state/netns 경로는 아직 부재다.
임시 Pod1/NetworkPolicy1은 원래 UID 조건 정리·제품4 spec/Ready와 원래 node/helper 보존이다. 추가 capability/host write/kubelet 신호/source CAS/새 group·예약·GPU·수동 DB/보존35DB·기존 pilot DB 접촉0이다.
source1479 중 기존1 변경/신규 test1·native70/SQL-lock63/원본11/frozen45/history/직전 private371 보존이다. **첫 native/Owned/GPU/독립 물리 반환/기존 비영 중앙 정산·첫 배포판 미완료**다.
**다음 P1-O3 개발·시험:** 기존 승인6과 다른 위7의 workstation1 전용 Pod capability 변경분을 먼저 확정한다. scoped native parent13과 metadata child CNI3을 구분·privileged=false/NNP/RO host root/RW exact parent/hostNetwork=false/DB·다른 node 변경0 경계다.
그 뒤 current coherent 설치 조합과 독립 opaque·actual group/Pod selector·original manager FD를 준비→효과 직전 권한/UID/boot/scope/primary feature·공유 Pod 영향→checked first whole/조건부 원복·Owned 복구→GPU/독립 raw/headACK/current/물리 반환·기존 중앙 usage/release·원장·Credit 비영 정산/멀티노드→같은 P2 사용자·복구→P3 수용/최종 전수 실행이다.
동일 승인 재질문/기존 공급·rollout만 대체 작업으로 반복/새 예약의 성급한 Unknown 생성/강제 해제/guard 완화/선택 기능·종료 조건 축소0이다.

## v0.527 이력 — 실제 serving handler 결함 보정과 첫 기동 사전 검증

[설계](../../design/runtime-serving-handler-current-v0527.md)/[검증](../../evidence/runtime-serving-handler-current-v0527-2026-10-11.json). 기준 `9f2be2c` / schema062·제품 image523 유지다.
실제 승인 RuntimeClass handler `gpu-platform-scoped`와 기존 전용 containerd의 `gpu-platform`/`runc` 두 handler가 맞지 않는 원인을 확인했다. 원래 Run handler 전달·고정 upstream lookup을 대조했다.
같은 backend/path/제한 options의 고정 alias만 installer에 추가하고, 공식 FIRST 경로가 원래 private config의 FD/inode/bytes SHA와 현재 member handler를 listener/S1/native 전에 검사하도록 보정했다. legacy 해독·Owned/read/cleanup 경계는 유지한다.
신규36 포함 관련15파일 **531 수집/실행/통과**·fail/error/skip0·동일 source/고유 nodeid/collection-JUnit exact·317.52초·경고2다. 전체549파일 **15,153 수집만/전수 실행0**이다.
보정 wheel7/dependency31/arch/whole ELF6/capsule2/payload695를 offline 빌드·양 node에 실제 설치했다. 새 prefix는 `runtime-pilot-ca632d9a3a1521010abe57a6206b9fe0`이다.
installed CLI27/artifact46/현재 handler 정책/native config dump·원래 FD 없는 frontend exit2/정리 전후 readback을 검증했다. 동일 source4 공식 CAS5→6/replay4/FIRST4/current reopen4/old-token401×4/stale-CAS412×4가 통과했다.
workstation1 기존 원문147/새28·capsule12와 ARM capsule8·원래 parent/mount/link pin/defaults inode·bytes/99 부재를 보존했다. 임시 Pod3/정책3은 원래 UID 조건 정리·system Pod0·emptyDir 물리 삭제나 GPU 반환으로 해석0이다.
actual device-plugin은 CDI annotations/CRI·UUID·PASS_DEVICE_SPECS=true다. 추측한 NVIDIA 환경변수 allowance는 추가하지 않았다. 실제 사용자 private user-spec은 공식 TLS CLI로 비공개 읽기만 했다.
같은 Draft1/placement1/Ready scope5/policy2/Credit 유지·제품 image523 유지·scope 만료 `2026-10-11T15:08:20.940314Z` 연장0이다. source 등록/빈 retained·ACK0/session0은 actual allocation/fence 증거가 아니다.
source1478 중 기존4 변경/신규 test1·native70·SQL/lock63·원본11/frozen45·signed history·직전private358 보존이다. 보존35DB/기존 pilot DB/수동 SQL·kubelet 설정/신호·새 예약/group/GPU0이다.
**first whole/Owned endpoint/GPU/독립 물리 반환/기존 비영 중앙 정산·첫 배포판은 미완료**다. 이번 공급은 실제 handler 결함 수정이며 완료 공급/rollout을 대체 작업으로 반복하는 것이 아니다.
**다음 P1-O3 개발·시험:** 이 prefix/source revision6를 사용해 독립 나머지 opaque/native·실제 group/Pod selector·원래 manager FD 수명→효과 직전 current scope/UID/boot/권한/primary feature/공유 Pod 영향→workstation1 checked first whole/조건부 원복·Owned 복구다.
static 준비 없이 새 Unknown을 만들거나 incoming packet/fixture를 자기 승인하지 않는다. 이어 양 arch CNI-NP/GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 usage/release·원장·Credit 비영 정산/멀티노드→같은 P2 사용자/복구→P3 운영/runbook/RC/최종 전수 실행이다. 동일 범위 재승인·Unknown 강제 해제·새 회계기·선택 기능·종료 조건 축소0이다.

## v0.526 이력 — 최신 host 설치와 기존 source의 실제 CAS 연결

[설계](../../design/runtime-current-host-source-supply-v0526.md)/[검증](../../evidence/runtime-current-host-source-supply-v0526-2026-10-11.json).
P1-O3의 current host 조합2/source4 연결은 **실제 완료**다. 관련700 실행/통과·제품 image523 유지·새 group/예약/GPU0·actual first whole/Owned endpoint/GPU/독립 반환/기존 비영 정산은 **미완료**다.
**즉시 다음:** installed `runtime-pilot-d0e785662b8e6d26fbddc00ecc0ed9e0`와 current source revision5를 그대로 사용하고 공급/CAS/완료 image rollout을 대체 작업으로 반복하지 않는다.
독립 나머지 opaque/native 입력·actual group/Pod selector/원래 manager FD 수명→효과 직전 current scope/UID/boot/권한/primary feature/공유 Pod 영향→승인 workstation1 checked first whole/조건부 original 원복·Owned endpoint 복구다. static 준비 없이 새 Unknown을 만들거나 fixture/incoming packet로 native 권위를 자기 승인하지 않는다.
이어 양 arch CNI-NP/GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 중앙 비영 usage/release·원장·Credit/멀티노드→같은 P2 공식 설치·사용자·장애/복구→P3 운영/runbook/RC/전수 실행이다.
동일 범위 재승인/Unknown timeout·임의 SQL 해제/새 회계기·선택 기능/첫 배포판 종료 조건 축소0이다.

## v0.525 이력 — 현재 kubelet termination 파일의 제한적 late binding

[설계](../../design/runtime-termination-mount-v0525.md)/[검증](../../evidence/runtime-termination-mount-v0525-2026-10-11.json).
P1-O3 첫 기동의 미래 임의 termination-log 경로 선행 조건을 구현·관련859 실행/통과로 보정했다. 다른 opaque/current/native 승인·첫 원문 S1/Unknown은 그대로다.
실제 제품 image523 유지·개발525 미설치·새 host prefix/first whole/Owned endpoint/GPU/독립 반환/기존 중앙 비영 정산은 **미완료**다. 현재성 읽기/합성 native를 실제 수용으로 세지 않는다.
**즉시 다음:** 독립 나머지 opaque/native 입력·coherent capsule/source·actual group/Pod selector/원래 manager FD 수명→승인 workstation1 checked first whole/조건부 원복·Owned 복구다.
static 입력 준비 없이 새 group/Unknown을 만들지 않고 이미 완료된 제품 image import/rollout·standalone helper 반복으로 대체하지 않는다.
이어 양 arch CNI-NP/GPU·allocation/fence/raw/headACK/current/물리 반환·기존 중앙 usage/release·원장·Credit 비영 정산/멀티노드→같은 P2 설치·사용자·장애/복구→P3 운영/runbook/RC/최종 전수 실행이다.
동일 승인 범위 재질문/Unknown timeout·임의 SQL 해제/선택 기능/종료 조건 축소0이다.

## v0.524 이력 — 부모 manager와 현재 member 해석 연결

[설계·계약](../../design/runtime-manager-member-resolution-v0524.md)/[검증](../../evidence/runtime-manager-member-resolution-v0524-2026-10-11.json). 기준 `240ba3a` / schema062·actual 제품 image523 유지다.
manager가 승인된 완전 SELF·원래 kubelet/primary FD를 먼저 확인하고 기존 공식 현재 member 해석을 직접 호출한다. caller의 binding/attempt/generation/시간 재조립·새 권위/회계기0이다.
기존 중앙→실제 Pod/LWS graph→중앙/graph 재검사와 private credential/current를 재사용·해석은 detached 입력·기존 signed S1/원문/Unknown/first-attempt 경계 유지다.
신규16은 실제 로컬 Unix/pidfd/private 파일·격리 제품 child/publication·32 경쟁/실패/새 reader 재검사다. 중앙/Pod/opaque/native 긍정은 TEST·실제 native preflight 거절은 수용 성공이 아니다.
관련17파일 **602 수집/실행/통과**·fail/error/skip0·동일 final source/고유 case/collection-JUnit602 exact·fresh /tmp PG 종료/제거다. 집중31 통과·초기30 통과/1 TEST tuple-list 비교 실패는 중복 합산0이다.
전체547파일 **15,054 수집만/전수 실행0**·source1475/기존1473/native70·SQL/lock63·원본11/frozen45/history/직전private164 보존이다.
actual owner/cluster/양 노드 UID·boot/helper·제품4 Ready1/Secret UID·원래 kubelet ELF/argv/start-ticks·defaults inode/bytes/99 부재 재확인이다. configz endpoint는 원래 primary다.
RO helper로 기존 capsule10/source119·원래 parent/link-pin mount·빈 stage를 SHA/inode/mode 대조했다. 보존 확인은 현재 source/fence 권위나 새 설치 수용이 아니다.
featureGates 미표시만으로 추정0·같은 보유 ELF의 `--help` 기본 EventedPLEG=false와 원래 argv override0을 대조했다. 진단 PID는 실행 권위가 아니며 효과 직전 재검사는 필수다.
같은 installed TLS 사용자/운영자 Draft1/placement1/Ready scope5/policy2/Credit 금액 유지·scope 만료 `2026-10-11T15:08:20.940314Z` 연장0이다.
**개발524 연결 미설치·new whole host prefix/manager native·GPU/독립 물리 반환/중앙 비영 정산·첫 배포판 미완료**다. host 설정/원래 kubelet signal/source CAS/새 예약·group/dispatch/수동 DB·보존35DB/기존 pilot DB 접촉0이다.
**다음 P1-O3 개발·시험:** actual group/Pod selector·독립 opaque/native 입력·같은 capsule/source·원래 manager FD 수명을 연결→효과 직전 scope/UID/boot/권한/feature/영향→workstation1 checked first whole/조건부 원복·Owned endpoint 복구다.
완료 image import/rollout·standalone helper 반복이나 fixture UID/Run 자기승인으로 대체0·양 arch CNI-NP/GPU·allocation/fence/raw/headACK/current/물리 반환·기존 비영 중앙 정산/멀티노드→같은 P2 사용자/복구→P3 운영/runbook/RC/최종 전수 실행이다. 동일 승인 재질문/Unknown 강제 해제/선택 기능·종료 조건 축소0이다.

## v0.523 이력 — 최신 manager/Owned 경로의 offline 공급과 실제 제품 갱신

[설계·공급·경계](../../design/runtime-product-manager-supply-v0523.md)/[검증](../../evidence/runtime-product-manager-supply-v0523-2026-10-11.json).
제품 source `140a571`의 wheel7·현재 payload694·amd64/arm64 whole ELF6/v6 capsule2를 offline 빌드·로컬 stage했다. host prefix/manager native 기동은 아직 아니다.
새 `local-v0523` image의 원래 base/layer·source label·payload694·console27/pip check를 검증했다. capsule은 credential/key0·ARM native 실행0이다.
actual owner/cluster/node UID·boot·helper/제품4·Secret·scope를 재확인→승인 TLS 전송→same original import Pod Succeeded/exit0/marker·durable ACK/native ref/content 수용→CPU smoke 성공이다.
임시 import4/smoke1은 original UID 조건으로 정리했다. smoke 첫 receipt는 API 부재 미관측으로 거부→같은 journal/UID GET으로 완결·실제 DELETE1/재발행0이다. 이미지·원문·이력은 보존했다.
기존 공식 updater의 current 권한·4대상 prevalidate·UID/RV CAS로 release-only Secret1/제품4를 갱신·같은 입력 rerun 수용·새 Pod/image ID/current spec/Ready1 재확인했다.
제품 UID/SA·PVC2 UID/Bound·DB Pod UID·비release Secret/DB역할·OIDC/TLS/archive/catalog/scope 자격·dependency UID/노드 boot/helper는 보존했다. 과거 worker full-spec/Pod-pin receipt 재사용0이다.
같은 installed TLS API/CLI의 Draft1/placement1/Ready scope5/policy2/Credit 금액 전후 동일·scope 만료 `2026-10-11T15:08:20.940314Z` 연장0이다.
관련16파일 **588 수집/실행/통과**·신규10·fail/error/skip0·경고2·326.37초·같은 final source SHA·fresh /tmp PG 종료/제거다. focused95 통과는 중복 합산0이다.
전체547파일 **15,038 수집만/전수 실행0**·source1475/기존1473 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private48 보존이다.
collection/JUnit584 nodeid exact·random TEST 인증서4는 동일 source·subject/issuer/SAN/CA/validity/algorithm/변형으로 대조·제품/시험 guard 완화0이다.
**actual 제품 image523 설치 완료·new whole host prefix/manager first native/GPU/물리 반환/중앙 비영 정산 미완료·첫 배포판 미완료**다. 이번 source CAS/host 설정 변경/kubelet signal/GPU/수동DB접속0이다.
**다음 P1-O3 개발·시험:** actual group/Pod selector·독립 opaque/native 입력과 같은 capsule/source/manager original FD 수명 연결→효과 직전 scope/UID/boot/current 권한/primary feature/영향 검사→workstation1 checked first whole/조건부 원복·전체 endpoint/Owned 복구다.
완료 image import/제품 rollout·standalone helper만 반복하지 않고 양 arch CNI-NP/GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 중앙 비영 정산/멀티노드→같은 P2 사용자/복구→P3 운영/runbook/RC/전수 실행으로 진행한다.
동일 승인 재질문·보존35DB/기존 pilot DB 접속/기동/migrate·Unknown 강제 해제·추가 회계기/SQL/권한·선택 기능/종료 조건 축소0이다.

## v0.522 이력 — 원래 frontend의 부모 manager와 제품 자식 기동

[설계·계약](../../design/runtime-kubelet-manager-v0522.md)/[검증](../../evidence/runtime-kubelet-manager-v0522-2026-10-11.json).
승인된 부모 SELF가 원래 kubelet/primary FD를 보유하고 고정 제품 자식을 gate로 기동하는 내부 Python API를 연결했다.
own Popen child의 실제 pidfd/신원·NoNewPrivs/capability envelope를 검증하고 private 입력 fsync 후 공식 first serve→v521 publication을 실행한다.
원래 signed S1/creator/원문·현재 권한·회계는 그대로다. 첫 시도/ACK 유실/unknown signal 재시도0·live/uncertain custody 폐기0·원래 leaf/borrowed FD 보존이다.
신규15는 actual 로컬 Unix/kernel/pidfd/SCM_RIGHTS·isolated 제품 child/공식 first serve·32 경쟁/실패/변조 시험이다. 실제 unprivileged native preflight가 첫 writable S1 전에 거부한다.
bootstrap/native 선언·primary backend/sleeping producer는 TEST·metadata publication/child exit는 native readiness·물리 반환·GPU 정산이 아니다.
관련16파일 **544 수집/실행/통과**·최종 fail/error/skip0·세 분할 같은 final source SHA/고유 case·각 경고2다. PostgreSQL fixture 의존성/기동/접속0이다.
전체547파일 **15,028 수집만/전수 실행0**·source1475/기존1472 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private99 보존이다.
초기14 passed/fixture teardown error2와 focused14 통과는 보존·최종 수 합산0·제품 guard 약화0이다.
이번 actual cluster GET/mutation·host exec/변경·kubelet signal·GPU·제품DB 연결/source CAS0·마지막 actual v513/image512와 구분한다.
**개발 v522 미설치·실제 installed manager 수명/whole endpoint·GPU/독립 물리 반환/중앙 비영 정산 미완료·첫 배포판 미완료**다.
**다음 P1-O3 개발·시험:** coherent offline wheel/capsule 공급·actual group/Pod selector/독립 opaque와 installed manager original FD 수명을 연결한다.
같은 승인 범위에서 효과 직전 scope/UID/boot/current 권한/primary feature/영향 대조→workstation1 checked first whole/조건부 원복→양 arch CNI-NP/GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 중앙 비영 정산/멀티노드다.
그 뒤 같은 P2 offline/API·CLI·worker 사용자/장애·복구→P3 운영/runbook/RC/최종 전수 실행·동일 승인 재질문/보존35DB 접촉/Unknown 강제 해제/추가 회계기/선택 기능/종료 조건 축소0이다.

## v0.521 이력 — 원래 frontend 자원의 manager 전달

[설계·계약](../../design/runtime-kubelet-fd-custody-v0521.md)/[검증](../../evidence/runtime-kubelet-fd-custody-v0521-2026-10-11.json).
원래 listener·kubelet pidfd·primary 서버 pidfd를 이미 알고 있는 manager에 SCM_RIGHTS로 전달하는 구현을 추가했다.
양쪽 실제 kernel peer/독립 보유 원래 객체·closed metadata를 확인하고 copies를 ACK 전에 보존한다. ACK 유실·32 경쟁은 재전달/새 producer 채택0이다.
공식 v4 first serve는 최초 writable S1/native startup 전에 publication/current를 확인한다. inspect/check/checked activation은 publication0·inherited 복구 설정은 first-start hook 제거다.
원래 producer 종료 후 받은 FD로 기존 v520 recovery 입력/같은 원래 primary 서버의 새 wire를 구성한다. 원래 signed creator/원문·현재 권한·회계 경로는 그대로다.
신규38은 실제 로컬 Unix/SCM_RIGHTS/kernel/pidfd·자체 TEST producer 종료·ACK 유실/변조·32 경쟁·FD flags/변조/거부와 공식 순서 시험이다. bootstrap/native/current 긍정·CLI lifecycle/publication 성공 seam은 TEST다.
관련15파일 **529 수집/실행/통과**·최종 fail/error/skip0·세 분할 동일 최종 source SHA/고유 case 중복0·각 경고2다. PostgreSQL fixture 의존성/기동/접속0·임시 DB 잔존0이다.
전체546파일 **15,013 수집만/전수 실행0**·source1473/기존1470 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private81 SHA 보존이다.
초기 identity JSON 배열/tuple 비교 결함·TEST primary mode 실패·ACK boolean/integer 검토 보강 전 실행은 보존·최종 수 합산0이다.
실제 pilot readonly 재확인: 원래 cluster/subject/노드 UID·boot/제품4 UID·spec·Ready1/Secret UID·data SHA/dependency UID 동일·actual image512 유지다. Secret 출력0·제품 DB 연결/클러스터 mutation/host exec·변경/GPU/source CAS0이다.
**실제 installer manager launcher/FD 전달 설치·actual 전체 endpoint/GPU·독립 물리 반환·중앙 비영 정산은 미완료**·개발 v521 미설치·첫 배포판 완료 아님이다.
**다음 P1-O3 개발·시험:** 실제 launcher의 original FD publication/상속 연결→actual group/Pod selector·독립 opaque/coherent offline 공급이다.
동일 승인 범위에서 효과 직전 scope/UID/boot/권한/primary feature/영향 재검사→workstation1 checked first whole/조건부 원복→양 arch CNI-NP/GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 중앙 비영 정산/멀티노드다.
이어 같은 P2 offline/API·CLI·worker 사용자/장애·복구→P3 운영/runbook/RC/최종 전수 실행이다. 동일 승인 재질문·보존35DB/기존 pilot DB 접속·Unknown 강제 해제·추가 회계기·선택 기능·종료 조건 축소0이다.

## v0.520 이력 — 원래 signed Owned의 whole unary endpoint 복구

[설계·계약](../../design/runtime-kubelet-recovery-v0520.md)/[검증](../../evidence/runtime-kubelet-recovery-v0520-2026-10-11.json).
v518 scoped broker·v519 요청 단위 native worker와 기존 sealed Go/whole ingress를 같은 원래 signed S1·CPU/GPU 공동 Owned로 연결했다.
원래 manager listener/kubelet pidfd·primary 서버 pidfd/socket pin을 보존하고 새 recovery SELF·own metadata child만 검증/종료한다.
이미 소비된 HTTP/2 wire 재사용 결함을 실제 로컬 프로세스 종료 시험으로 발견·수정했다. successor는 같은 원래 server에 새 metadata wire만 만들고 SO_PEERPIDFD/전후 original socket pin을 확인·numeric PID 채택/요청 replay0이다.
original signed image alias·fresh 현재 권한·native flock 해제 후 RPC/ACK·Known 멱등 receipt 유지·Run/Create/Start/native admission/새 journal/추가 회계기0이다.
공식 --serve-owned-kubelet의 private 입력/FD 상속·SIGTERM/INT own metadata stop·accepted drain·최종 fresh Owned 검사·기존 deny-only uncertain custody 보존을 연결했다.
원래 listener 공유 OFD flags를 고치지 않고 보존·보호 domain 실패는 primary-only 성공으로 우회하지 않는다.
실제 로컬 kernel/pidfd·Unix·sealed Go·Python owner 종료/successor 재시작과 별도 signed joint SQLite/native IPC·flock·기존 receipt 결합을 검증했다.
메타데이터 프로세스 시험의 signed/native/current ports와 joint 긍정 OS/native/current/daemon mapping은 TEST다. CLI 종료 seam도 TEST·이를 실제 production/GPU authority나 완전 subprocess E2E로 합치지 않는다.
GetContainerEvents/Evented PLEG stream은 이 복구 mode에서 FAILED_PRECONDITION·실제 kubelet feature 요구는 pilot 적용 전에 확인한다.
관련28파일 **873 수집/실행/통과**·신규58·최종 fail/error/skip0·세 분할 동일 최종 source SHA/고유 case 중복0·각 경고2·fresh /tmp PG 종료/제거다.
전체545파일 **14,975 수집만/전수 실행0**·source1471/기존1463 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private125 SHA 보존이다.
초기 consumed HTTP/2/STREAM-peer helper 결함과 TEST message/status/예외/fixture 위치 오류·검토 중 source 변경 실행은 보존·최종 회귀에 합산0이다.
**실제 manager의 원래 FD publication/전달·actual endpoint 복구/first GPU는 여전히 남음**·개발 v520 미설치·이번 actual cluster/host/GPU/source CAS/제품DB mutation0이다.
마지막 실제 v513/image512와 구분·실제 물리 반환/정산·첫 배포판 완료를 주장하지 않는다.
**다음 P1-O3 개발·시험:** 같은 manager FD publication/전달·actual group/Pod selector·독립 opaque/coherent offline 공급을 연결한다.
승인 scope/UID/boot/권한/primary feature/영향 대조→workstation1 checked first whole/조건부 원복→양 arch CNI-NP/GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 중앙 비영 정산/멀티노드다.
같은 P2 offline/API·CLI·worker 사용자/장애·복구→P3 운영/runbook/RC/최종 전수 실행 회귀·기존 승인 재질문/보존35DB·기존 pilot DB 접촉/Unknown 강제 해제/선택 기능·종료 조건 축소0이다.

## v0.519 이력 — 원래 native worker의 요청 단위 Owned 복원

[설계·계약](../../design/runtime-host-owned-cri-worker-v0519.md)/[검증](../../evidence/runtime-host-owned-cri-worker-v0519-2026-10-11.json).
원래 retained shim pidfd·listening FD와 signed CPU/GPU 공동 Owned를 사용해 native worker를 요청 단위로 복원한다.
kernel caller를 native 복원 전에 인증하고 원래 CID의 state/terminate/kill/delete만 허용·create/start/admission0이다.
idle native flock0·효과와 최종 native/current 검사까지 원래 lease 유지·모든 native flock 해제 뒤 ACK다.
ACK는 원래 permission reference의 fresh 중앙 Owned·kernel/private custody 검사만 사용·긍정 grant 캐시/전체 native 재복원0·기존10초 유지다.
공식 --serve-owned-native-cri는 원래 FD 복제본만 사용·공유 OFD 비차단 flags 보존·종료 시 accepted drain/최종 fresh 권한 검사·자동 native cleanup0이다.
실제 로컬 signed SQLite/별도 프로세스 flock/Unix IPC/FD flags·32 제안 경쟁/새 worker reopen·철회/Unknown/ACK 유실을 검증했다.
새 joint 긍정 held/caller/native/current는 TEST·원래 fixture shim 종료·real kernel prefix/외부 parent 음성 검사와 기존 실제 peer 회귀는 별도다.
관련18파일 **579 고유 사례 검증**·신규27다. 최초579 실행은577 통과/TEST 연결 실패2·실제 CLI HTTP 철회 연결 보정 뒤 영향 파일27 수집/실행/통과다.
제품/다른 시험 SHA·공유 fixture/기타 AST 불변을 대조했다. 회귀 실제606 실행/604 통과·초기 실패2 보존·고유 사례 중복 통과 합산0·각 실행 경고2·fresh /tmp PG 종료/제거다.
전체543파일 **14,917 수집만/전수 실행0**·source1468/기존1463 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private55 SHA 보존이다.
초기 typed routing/ACK-flock·IPC budget/shared OFD 결함과 TEST Unknown/경쟁 기대 오류·검토 중 source 변경 실행은 보존·회귀 수 합산0이다. TEST 보정 뒤18파일 전수 재실행은 하지 않았다.
**whole frontend/Go ingress와 native worker의 전체 endpoint 프로세스 복구는 여전히 남음**·개발 v519 미설치·이번 actual cluster/host/GPU/source CAS/제품DB mutation0이다.
마지막 실제 v513/image512와 구분하며 실제 GPU/물리 반환/정산·첫 배포판 완료를 주장하지 않는다.
**다음 P1-O3 개발·시험:** 원래 manager의 frontend listening FD/kubelet pidfd publication·Go ingress를 이 worker와 v518 scoped broker에 연결해 전체 endpoint 장애/재시작을 검증한다.
같은 actual group/Pod selector·독립 opaque/coherent offline 공급→승인 workstation1 checked first whole/조건부 원복→실제 CNI-NP/GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 비영 중앙 정산/멀티노드다.
같은 P2 offline/API·CLI·worker 사용자/장애·복구→P3 운영/배포/runbook/RC/최종 전수 회귀·동일 승인 재질문/보존35DB·기존 pilot DB 접촉/Unknown 강제 해제/추가 회계기/선택 기능·종료 조건 축소0이다.

## v0.518 이력 — 원래 signed Owned의 scoped CRI 조회·중지

[설계·계약](../../design/runtime-host-owned-cri-v0518.md)/[검증](../../evidence/runtime-host-owned-cri-v0518-2026-10-11.json).
기존 readonly S1/최초 원문·signed CPU/GPU 공동 Owned·현재 중앙/native 권한을 사용해 8개 scoped 조회·중지를 연결했다.
원래 복구 flock은 외부 containerd RPC 전에 완전히 닫고, 호출 앞뒤 새 reader로 현재 권한·서명·같은 S1 원문을 재검사한다.
Start ACK 유실은 signed CID의 조회·중지를 허용하지만 Unknown/result/history는 그대로·생성/Start 재전송0이다.
공식 --invoke-owned-cri는 private 입력/token/CA/승인 actor custody와 daemon pidfd·socket pin을 확인하고 SHA만 출력한다.
실제 로컬 signed SQLite·별도 프로세스 flock·Unix gRPC·pidfd·32 경쟁/새 reader reopen·철회/응답 유실/변조 시험이다.
host/native/current 긍정과 joint daemon mapping은 TEST·실제 kernel listener TEST snapshot도 native 권위로 사용하지 않는다.
관련10파일 **306 수집/실행/통과**·신규32·최종 fail/error/skip0·세 batch 같은 source SHA/고유 사례 중복0·각 경고2다.
전체542파일 **14,890 수집만/전수 실행0**·fresh /tmp PG 종료/제거·source1466/기존1460 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private70 SHA 보존이다.
초기 TEST 디렉터리 모드 실패·검토 중 source 변경 preflight/초기 수집은 보존·최종 통과 수에 합산0이다.
**whole frontend/native worker 전체 프로세스 복구는 아직 미완료**·개발 v518 미설치·실제 cluster/host/GPU/source CAS/제품DB mutation0이다.
v513 마지막 실제 image512와 구분하며 GPU 물리 반환·정산·첫 배포판 완료를 주장하지 않는다.
**다음 P1-O3 개발·시험:** 원래 frontend listening FD/kubelet pidfd publication·native worker의 Owned 복원을 이 scoped broker에 연결해 실제 전체 endpoint 장애/재시작을 검증한다.
actual group/Pod selector·독립 opaque/coherent offline whole/current source→승인 workstation1 checked 전환/first whole/조건부 원복이다.
실제 양 arch CNI-NP/GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 비영 중앙 정산/멀티노드→같은 P2 설치/API·CLI·worker 사용자/복구→P3 runbook/RC/최종 전수 회귀다.
동일 승인 범위 재질문·보존35DB/기존 pilot DB 접속·Unknown 강제 해제·추가 회계기·선택 기능/종료 조건 축소0다.

## v0.517 이력 — 현재 중앙 member 해석·효과 전 공식 기동 연결

[설계·계약](../../design/runtime-current-member-resolution-v0517.md)/[검증](../../evidence/runtime-current-member-resolution-v0517-2026-10-11.json).
기존 operator-only member 조회·같은 잠금/권한/예약/Credit 검사로 실제 binding/attempt/generation/시간을 읽어 수작업 중복 입력을 제거했다.
공식 opt-in whole 기동은 private 입력/credential·실제 pre-entry SELF pidfd/boot→현재 중앙 member→기존 실제 Namespace/Node/RuntimeClass/LWS/Pod graph 앞뒤 대조를 host/S1 효과 전에 수행한다.
기존 deferred Run/Create·독립 opaque·S1 내구 원문·효과 직전 creator/native 검사 유지·중앙 결과는 Pod/boot/allocation grant가 아니다.
두 rank·철회·exact 시간 경계/Stop·응답 변조·32 경쟁/새 reader 재시작·graph/404/central-after·설정/token/CA 교체·유실·SELF 실패를 시험했다.
관련39파일 **1,573 수집/실행/통과**·신규68·최종 fail/error/skip0·세 batch 같은 source SHA/고유 case 중복0·각 경고2·fresh /tmp PG 종료/제거다.
전체541파일 **14,858 수집만/전수 실행0**·source1464/기존1456 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private73 SHA 보존이다.
초기 TEST import/기대 실패와 중앙 UTC 변환 결함·검토 중 source 변경 실행은 보존·최종 통과 수에 합산0이다.
**실제 group/Pod UID selector·독립 runtime opaque·전체 endpoint 프로세스 Owned 복구·coherent offline 실제 공급은 남음**·개발 v517 미설치다.
이번 실제 cluster/host/GPU/source CAS/제품DB mutation0·v513 마지막 실제 image512 기록과 구분·첫 배포판 미완료다.
**다음 P1-O3 개발·시험:** 같은 Draft의 실제 group/Pod 관측/첫 기동 순서와 기존 signed S1/raw의 whole endpoint scoped 조회·중지 복구를 연결한다.
coherent offline whole/current source→승인 workstation1 checked 전환/first whole/조건부 원복→양 arch CNI-NP/GPU·독립 raw/headACK/current/물리 반환·기존 중앙 비영 정산/멀티노드다.
그 뒤 같은 P2 공식 offline/API·CLI·worker 사용자/장애·재시작→P3 배포/복구/runbook/RC/최종 전수 회귀다.
동일 승인 재질문·완료 catalog 반복·보존35DB/기존 pilot DB 접속·Unknown 강제 해제·추가 회계기·목표 축소0다.

## v0.516 이력 — 미래 full Run 선요구 제거·현재 member와 첫 원문 결속

[설계·계약](../../design/runtime-deferred-run-v0516.md)/[검증](../../evidence/runtime-deferred-run-v0516-2026-10-11.json).
명시적 opt-in으로 미래 Run protobuf 없이 인증된 첫 실제 Run을 현재 member/Pod·중앙 프로그램·독립 opaque와 대조한다.
Run 이전 Status/이미지/domain 조회는 불변 Python 신원만 사용·가짜 Run/config/CID/native 권위는 없다.
현재 Pod 앞뒤 검사→actual canonical Run pin→기존 RPC·S1 intent/current 재검사·최초 field-order 원문/Unknown 무재전송을 재사용한다.
실제 로컬 Go/Unix/gRPC/pidfd·S1·새 /tmp PG·실패/철회/32 경쟁/worker 재시작 시험이며 host/native/권한/Pod 긍정은 TEST다.
관련29파일 **1,231 수집/실행/통과**·신규64·최종 fail/error/skip0·세 batch 같은 source SHA/중복 case ID0·각 경고2다.
최종 분할 회귀: 599 passed, 2 warnings in 431.89s (0:07:11) / 358 passed, 2 warnings in 439.06s (0:07:19) / 274 passed, 2 warnings in 447.37s (0:07:27)·fresh /tmp PG 최종 종료/제거다.
전체539파일 **14,790 수집만/전수 실행0**·source1460/기존1453 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private61 SHA 보존이다.
초기 기대 실패3·harness 긴 Unix 경로 setup error19·검토 보강 중 이전 회귀 source 변경은 보존·최종 수에 합산0이다.
**actual group/attempt/Pod UID 선요구·전체 endpoint 프로세스 Owned 복구는 남음·개발 v516 미설치**·실제 cluster/host/GPU/source CAS/DB mutation0이다.
v513 마지막 실제 image512 기록과 이번 로컬 검증을 구분한다. 실제 GPU/물리 반환/정산·첫 배포판 완료는 아니다.
**다음 P1-O3 개발·시험:** 실제 member/Pod UID의 효과 전 결속·whole 첫 기동 순서·독립 runtime opaque와 기존 내구 원문/signed Owned의 endpoint 조회·중지 복구를 연결한다.
coherent offline whole/current source→승인 workstation1 checked 전환/first whole/조건부 원복→양 arch CNI-NP/GPU·독립 raw/headACK/current/물리 반환·기존 비영 정산/멀티노드다.
그 뒤 같은 P2 공식 offline/API·CLI·worker 사용자·장애·재시작→P3 배포/복구/runbook/RC/최종 전수 회귀다.
동일 승인 재질문·완료 catalog 반복0·보존35DB/기존 pilot DB 접속0·Unknown 강제 해제·추가 회계기·목표 축소0다.

## v0.515 이력 — 첫 CRI 원문 내구 보존·기존 signed Owned 대조

[설계·계약](../../design/runtime-host-cri-custody-v0515.md)/[검증](../../evidence/runtime-host-cri-custody-v0515-2026-10-11.json).
명시적 opt-in으로 최초 Run/Create/Start wire·응답을 **기존 S1 SQLite**에 원자 보존한다.
원래 intent commit→현재 RPC 권한 재검사→한 번 전달·field-order 최초 bytes 유지·응답/ACK 유실 Unknown 무재전송이다.
별도 프로세스 raw reopen·fork/파일 교체/불변 chain·32 worker 경쟁과 실제 로컬 Go/gRPC/pidfd·concrete lease/source를 시험했다.
기존 signed CPU/GPU 공동 Owned 복구에서 actual member/CID·양쪽 현재 중앙 권한을 재검사하고 공식 CLI는 SHA만 출력한다.
host/native/Pod/권한 긍정은 TEST이며 actual cluster/host/GPU/물리 반환/정산·전체 CRI endpoint 복구 수용은 아니다.
관련31파일 **1,169개 고유 사례 검증**·신규56다. 최초1,169 실행은1,168 통과/1 실패였고 TEST fixture1줄 보정 후 영향70 수집/실행/통과다.
제품 코드/다른 시험 불변 SHA·AST와 case ID를 대조했다. 실제1,239 실행/1,238 통과·초기 실패1 보존·중복 통과 합산0·각 실행 경고2·fresh /tmp PG 종료/제거다.
전체538파일 **14,726 수집만/전수 실행0**·source1458/기존1443 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private38 SHA 보존이다.
초기 TEST import/fixture parameter/tuple-list 오류와 누락 no-custody 필드 실패를 보존한다. fixture 보정 뒤31파일 전체 재실행은 하지 않았다.
**full Run 및 actual group/attempt/Pod UID 선요구는 남음·개발 v515는 아직 미설치**·이번 실제 cluster/host/source CAS/DB/GPU mutation0이다.
**다음 P1-O3 개발·시험:** 인증된 최초 Run/actual member의 효과 전 결속·full Run 선요구 제거·실패/경쟁/재시작과 독립 runtime opaque 검증이다.
이번 내구 원문/Owned view를 전체 endpoint scoped 조회·중지 복구로 연결하고 coherent offline whole/current source를 공급한다.
승인 workstation1 checked 전환/first whole/조건부 원복→양 arch CNI-NP/GPU·독립 raw/headACK/current/물리 반환·기존 비영 정산/멀티노드다.
그 뒤 같은 P2 공식 offline/API·CLI·worker 사용자·장애·재시작→P3 배포/복구/RC/최종 전수 회귀다.
승인 범위 재질문·완료 catalog/설치 반복0·보존35DB/기존 pilot DB 접속0·Unknown 강제 해제·추가 회계기·목표 축소0·첫 배포판 미완료다.

## v0.514 이력 — 미래 Create 선요구 제거·현재 프로그램과 opaque 검증

[설계·계약](../../design/runtime-deferred-create-v0514.md)/[검증](../../evidence/runtime-deferred-create-v0514-2026-10-11.json).
명시적 deferred 모드로 미래 full Create 대신 독립 승인 opaque residue와 기존 중앙 프로그램·현재 Pod 검사를 연결했다.
원래 Run CID 뒤 실제 canonical Create를 보관·pin하고 기존 native RPC를 한 번 전달한다. legacy full-wire 경로는 유지다.
준비 단계는 receipt 전 before_store·Create 단계는 기존 accepted Run receipt/current graph로 분리했다.
Create 이전 조회는 가짜 config/CID 없이 기존 verified image로 수행·응답 유실/경쟁/worker 재시작·Unknown 보호 유지다.
실제 로컬 Go/gRPC/Unix/pidfd 및 기존 concrete lease/source 경로·fresh /tmp PG 중앙 재검사 시험이다. native/Pod/authority 긍정은 TEST다.
관련21파일 **927 수집/실행/통과**·신규41·927 passed, 2 warnings in 846.81s (0:14:06)·fail/error/skip0·경고2·fresh /tmp PG 종료/제거다.
전체535파일 **14,670 수집만/전수 실행0**·source1454/기존1438 unchanged/native70·SQL/lock63/원본11/frozen45/history/직전private163 SHA 보존이다.
초기 fixture 비교/포트 연결/인자 오류·Go cache build 실패를 보존·초기 통과는 최종 수에 합산하지 않는다.
**actual group/attempt/Pod UID와 full Run 선요구는 남음·개발 v514는 아직 미설치**·이번 cluster/host/GPU/DB mutation0이다.
**다음 P1-O3 개발·시험:** 인증된 최초 Run 원문·actual member/Pod UID의 효과 전 결속과 실패/경쟁/재시작/원문 보존을 연결한다.
기존 custody/journal을 통한 실제 Create view·전체 프로세스 재시작/Owned 복원과 실제 runtime opaque 독립 승인은 아직 미완료다.
완전 입력/coherent offline whole/current source→승인 workstation1 checked 전환/first whole/조건부 원복→양 arch CNI-NP/GPU·독립 raw/headACK/current/물리 반환·기존 비영 정산/멀티노드다.
그 뒤 같은 P2 공식 offline/API·CLI·worker 사용자·장애·재시작→P3 배포/복구/RC/최종 전수 회귀다.
보존35DB/기존 pilot DB 접속0·완료 catalog/승인 반복0·Unknown 강제 해제·추가 회계기·목표 축소0·첫 배포판 미완료다.

## v0.513 이력 — 같은 scope catalog 권한·실제 철회/재설치 수용

[설계·명령](../../design/serving-catalog-scope-access-v0513.md)/[검증](../../evidence/serving-catalog-scope-access-v0513-2026-10-11.json).
기존 canonical v2 route 정책·owner Ready snapshot·exact transport·내구 intent/UID pin/조건부 cleanup을 재사용한 공식 설치기를 추가했다.
실제 동일 Ready5/제품 route SA/API·user-worker에 RBAC10 설치→original UID 철회→새 journal/UID 재설치·최종 보존을 수용했다.
각 단계 두 consumer GET20/SSAR20·200→403→200·같은 placement-check 성공→ServingScopeUnavailable→성공이다.
완료 reopen POST0/DELETE0·실제 경쟁 한쪽 flock 거절·Secret/owner 자격 제품 전달/범용 권한0이다.
동일 Draft1/정책2/scope5/placement1/Credit·제품4 image512 UID/full spec/Ready1·Secret hash·node boot/helper·기존 worker 권한 유지다.
중앙 gp_api verify-full/READ ONLY·source4 revision4/등록16·예약/group/workload/hold/session/fact/usage/ledger0·relay 원래 pidfd 종료다.
관련10파일 **256 수집/실행/통과**·신규31·439.45초·fail/error/skip0·경고2·fresh /tmp PG 종료/제거다.
전체534파일 **14,629 수집만/전수 실행0**·source1453/기존1451/native70·SQL/lock63/원본11/frozen45/history/직전private258 SHA 보존이다.
**다음 P1-O3 개발·시험:** 같은 Draft의 actual group/attempt/Pod UID와 authenticated full Run/Create 최초 효과 순서·opaque 필드/중앙 프로그램 승인·실패/경쟁/재시작을 연결한다.
완전 입력/coherent whole/current source→승인 workstation1 checked 전환/first whole/조건부 원복·양 arch CNI-NP/GPU·독립 raw/headACK/current/물리 반환·기존 비영 정산/멀티노드다.
그 뒤 같은 P2 공식 offline/API·CLI·worker 사용자·장애·재시작→P3 배포/복구/RC/최종 전수 회귀다.
이번 reserve/start/GPU/host/kubelet signal/source CAS/DB DML0·보존35DB/기존 pilot DB0·완료 공급/게시/catalog 반복·Unknown 강제 해제·종료 조건 축소0·첫 배포판 미완료다.

## v0.512 이력 — 새 계약 실제 공급·동일 사용자 배치 게시·catalog 자격 잔여

[설계·절차](../../design/runtime-product-offline-delivery-v0512.md)/[검증](../../evidence/runtime-product-offline-delivery-v0512-2026-10-11.json).
오프라인 wheel7/image512·whole ELF6/capsule2/각 dependency31·현재 payload685를 검증했다. whole은 로컬 준비만·node 신규 설치/source CAS0이다.
실제 TLS/native import·CPU smoke·original UID 정리·독립 제품4/release-only Secret CAS·same UID/desired-spec/Ready1/reopen을 수용했다.
첫 import 조기 정리 오류는 성공으로 세지 않음·실패 원문 보존·현재 native blob/config 검증 뒤 같은 SHA 비GPU 멱등 import 별도 시도 성공이다.
새 installed API/CLI의 미래 attempt/deadline 없는 계약·same Draft1/정책2/scope Ready5·placement generation1 게시/replay·권한/CAS/멱등 충돌 거절이다.
**placement-check는 실패**: 실제 catalog subject product-route SA의 정확한 GET10 모두403·ServingScopeUnavailable·scope/executor/worker 권한을 빌리지 않았다.
Draft/scope/정책/Credit 금액 유지·reserve/start/GPU/정산0·새 RBAC/host 설정/kubelet signal0·기존 pilot/보존35DB 접속·시작·migrate0이다.
관련11파일 **472 수집/실행/통과**·신규10·321.33초·fail/error/skip0·경고2·fresh /tmp PG 종료/제거다.
전체533파일 **14,598 수집만/전수 실행0**·source1451/변경2/기존1449/native70·SQL/lock63/원본11/frozen45/서명 이력/직전private25 SHA 보존이다.
**다음 P1-O3 개발·시험:** 동일 Ready scope의 정상 제한 catalog/API/user-worker 자격 결속·현재 subject/UID/권한·CAS/회전/철회/실패/경쟁/재시작·위 GET10/placement-check 실제 수용.
그 뒤 actual Pod UID/full Run/Create 최초 순서→완전한 입력의 coherent node/current source 결속→승인 workstation1 checked 전환/first whole/조건부 원복이다.
실제 GPU/양 arch CNI-NP·독립 raw/headACK/current/물리 반환·same-user 기존 비영 정산/멀티노드→같은 P2/P3/RC/최종 전체 회귀다.
이미 완료 공급/게시/승인 반복0·owner 자격/범용 권한/미래 wire fixture/Unknown 강제 해제/종료 조건 축소0·첫 배포판 미완료다.

## v0.511 이력 — 미래 실행 입력 제거·원자 admission 수명 보정

[설계·계약](../../design/serving-placement-lifetime-v0511.md)/[검증](../../evidence/serving-placement-lifetime-v0511-2026-10-11.json).
배치 승인에서 아직 없는 attempt/deadline 필수 입력을 분리했다. legacy 값은 불변 이력/호환일 뿐 실행 권위가 아니다.
기존 원자 admission의 실제 attempt/deadline만 사용·실행 만료는 min(원래 승인 만료, 실제 deadline)·사용자60초/tenant 보호 유지다.
실제 native/compiler WorkloadBinding은 attempt/deadline 필수·approval 타입 거절·새 authority/source/회계/SQL0이다.
관련8파일 **299 수집/실행/통과**·신규9·314.91초·fail/error/skip0·경고2·fresh /tmp PG 종료/제거·보존35DB0이다.
전체533파일 **14,588 수집만/전체 실행0**·source1451/변경4/신규1/기존1446/native70·SQL/lock63/원본11/frozen45/history/직전private78 SHA 보존이다.
실제 installed gpuctl/TLS·schema 조회에서 Draft1/정책2/scope Ready5/placement0·구 API의 attempt/deadline 필수 요구를 확인했다.
**개발 v511 계약은 아직 미설치**·제품4 UID/spec/Ready1·node boot/helper/endpoint/RuntimeClass UID 유지·직접 DB 접속/cluster·host/GPU mutation0이다.
**다음 P1-O3 개발·시험:** 새 approval/checked native를 coherent offline 제품·whole로 공급하고 같은 현재 Draft/scope placement/engine·실제 group/attempt/Pod UID를 연결한다.
full Run/Create 원문 선요구와 actual authenticated kubelet/중앙 프로그램/opaque 필드·native 효과 순서를 해결·실패/경쟁/재시작·승인 workstation1 전환/first whole/원복 수용이다.
양 arch CNI/NP·지원 GPU/독립 raw/headACK/current/물리 반환·same-user 기존 비영 정산/멀티노드→같은 P2/P3/RC/최종 전체 회귀를 유지한다.
승인 반복/미래 UID·wire fixture 대체/Unknown 강제 해제/선택 기능/목표 축소0·첫 배포판 미완료다.

## v0.510 이력 — RuntimeClass 설치 완료·실제 Pod/full wire 최초 startup 잔여

[설계·명령](../../design/runtime-class-install-v0510.md)/[실제 검증](../../evidence/runtime-class-install-v0510-2026-10-11.json).
공식 owner 설치기로 `gpu-platform-scoped` RuntimeClass1을 생성·원래 UID `9aba8580-3e6b-4b5c-aa3f-4c5c77996a4f`를 보존했다.
POST1/DELETE0·완료 reopen POST0/DELETE0·선택자 metadata만 수용하며 node handler/GPU/fence/정산 권위는 아니다.
관련7파일 **172 수집/실행/통과**·신규33·289.90초·fail/error/skip0·경고2·fresh /tmp PG 종료/제거·보존35DB0이다.
전체532파일 **14,579 수집만/전체 실행0**·source1450/기존1448/native70/SQL·lock63/원본11/frozen45/history/직전private143 SHA 보존이다.
제품4 UID/full-spec/Ready1·두 node boot/helper/원래 endpoint 유지·RBAC/host/kubelet signal/DB 접속/source CAS/GPU 요청0이다.
같은 Draft1/정책2/Ready scope·만료2026-10-11T15:08:20.940314Z/사용자60초 유지·scope 반복 생성/삭제0이다.
현재 whole은 실제 Pod UID/full Run/Create 입력과 원래 prepared execution을 요구한다. 최초 LWS 생성 순서와의 연결은 미완료다.
**다음 P1-O3 개발·시험:** 같은 Draft의 현재 placement/engine·실제 group/attempt/Pod UID/full CRI wire와 first startup 순서를 구현·실패/경쟁/재시작 시험으로 연결한다.
완전한 원래 source/native 입력→공식 whole/current 결속→승인 workstation1 checked 전환/first whole/조건부 원복이다.
양 arch CNI/NP·지원 GPU/독립 raw/headACK/current/물리 반환·same-user 기존 비영 정산/멀티노드→같은 P2/P3/RC/최종 전체 회귀를 유지한다.
동일 승인 반복/fixture 미래 UID·wire 대체/Unknown 강제 해제/선택 기능/목표 축소0·첫 배포판 미완료다.

## v0.509 이력 — 실제 사용자 scope/원래 worker 연결 수용·GPU startup 잔여

[설계](../../design/user-execution-scope-pilot-v0509.md)/[검증](../../evidence/user-execution-scope-pilot-v0509-2026-10-11.json).
같은 Draft1/정책2의 scope `1827ef49-bbf0-4665-8826-0bd7a05005b4` Ready5·원래 owner11/worker named4/UID·권한 수용이다.
초기 pause 순서 경합/CreateRejected/Failed 보존→같은 scope 정상 Reconcile로 복구·새 scope/프로젝트/SQL 우회0이다.
actual SA SSR/SSAR15·원래 worker GET11/SSAR28·reopen POST0/DELETE0·scope-worker full spec/Ready1/나머지3제품 보존이다.
관련5파일 **99 수집/실행/통과**·신규0·전체 이번 수집/실행0(직전14,546은 수집만)·fresh /tmp PG 종료/제거·보존35DB0이다.
source1448·SQL/lock/native/원본·동결/history/private 보존·실제 node/사용자 GPU/비영 정산 미완료다.

1. **P1-O3 다음 개발·실제 시험:** 이번 Ready scope/원래 worker를 보존하고 같은 Draft에 현재 placement/engine/RuntimeClass를 연결한다.
   scope 만료는 2026-10-11T15:08:20.940314Z·사용자60초 제한 유지·TTL 자동 연장/과거 UID 인수0이다.
   실제 group/attempt/Pod UID/full CRI wire와 최초 whole/native startup 의존 순서를 대조·미래 입력을 fixture로 채우지 않는다.
   완전한 입력의 공식 whole/current source 결속→승인 workstation1 한 node checked 전환/first whole/비소유 packet/조건부 원복.
2. 양 arch CNI/실제 NP·지원 GPU·독립 raw/archive/headACK/재전송/current/철회·물리 반환.
3. 동일 사용자 LWS 기존 비영 usage/release·원장·Credit 정산/normal claim·멀티노드/진척·ETA/중지·drain.
4. 같은 P2 offline/API·CLI·worker 사용자·장애·재시작→P3 배포/운영/복구/RPO·RTO/RC·최종 전체 회귀.

새 scope/owner/named 설치·이미 완료 identity·GET-only2·worker 삭제시험 반복0·승인 반복/Unknown 강제 해제/목표 축소0이다.

## v0.508 이력 — 예약 없는 공식 배치 검사·fresh 실행 범위 연결 잔여

[설계](../../design/serving-placement-check-v0508.md)/[검증](../../evidence/serving-placement-check-v0508-2026-10-11.json).
기존 registry/resolver·현재 권한/정책·API/CLI/client로 예약 없는 placement-check를 구현·새 권위/회계/필수 gate0이다.
조회 뒤 재검사·16경쟁/변경/철회/재시작·검사 성공 후 실제 prepare 재거절·기존 hold 보존 시험을 포함한다.
실제 같은 Draft1/정책2/placement0·과거 scope2 Absent·READ ONLY 중앙/회계0·source4 이력 보존이다.
RO NVIDIA metadata2는 TITAN RTX/610.43.02와 GB10/580.95.05·GPU 실행/native 반환 권위가 아니다.
관련7파일 **130 수집/실행/통과**·신규22·fail/error/skip0·fresh /tmp PG 종료/제거·전체14,546/531파일 수집만이다.
보존35DB0·제품4/node/원래 endpoint 유지·신규 check 실제 공급/실행0·설치 v504/image455·RuntimeClass 부재다.

1. **P1-O3 다음 개발·실제 시험:** 같은 사용자/프로젝트/Draft·실제 이미지로 startup 준비 시점의 fresh TTL scope plan/apply·공식 owner/worker를 연결한다.
   현재 scope UID/자원/자격·placement generation/RuntimeClass·정상 reserve/prepare/route/start·실제 attempt/group/Pod UID/full CRI wire를 결속한다.
   완전한 native/permission/driver/infrastructure/source 입력→whole 공식 조합 공급/같은 source current CAS→승인 workstation1 한 node checked 전환/first whole·조건부 원복이다.
   과거 Absent UID 인수/실제 입력 대신 fixture/검사 metadata 사용/미완전 입력 signal/만료한 준비 반복0이다.
2. 양 arch CNI/실제 NP·지원 GPU·독립 raw/archive/headACK/재전송/current/철회/물리 반환.
3. same-user LWS 기존 비영 usage/release·원장·Credit 정산/claim·다중 노드 학습/추론/진척·ETA/중지·drain.
4. 같은 P2 offline/API·CLI·worker 사용자/장애·재시작→P3 운영/upgrade/backup·restore/RPO·RTO/RC·최종 전체 회귀.

동일 승인 재질문/중복 회계/Unknown 강제 해제/새 프로젝트 우회/목표 축소/선택 기능0·첫 배포판 미완료다.

## v0.507 이력 — 실제 사용자 이미지/정책/Draft 연결·완전한 startup/한 node actual 잔여

[설계](../../design/user-serving-offline-inputs-v0507.md)/[검증](../../evidence/user-serving-offline-inputs-v0507-2026-10-11.json).
기존 OCI/planner/정상 API·CLI·현재 권한/CAS/멱등/감사 재사용·실제 양 arch 원문과 정상 사용자 Draft를 연결했다.
같은 프로젝트 정책 CAS1→2·상한/60초 유지·actual Draft `047288f2-3937-420f-b2e5-b38bdb317454`/revision1·예약/dispatch/GPU0이다.
actual exact replay/403/412/409·READ ONLY 중앙 감사·old policy/source 불변 이력·회계0 보존이다.
관련7파일230 실제 통과·신규35·전체14,524/530파일 수집만·fresh /tmp PG 종료/제거·보존35DB0이다.
제품4/node/endpoint 유지·설치 v504/image455·RuntimeClass 부재·node 전환/실제 사용자 LWS·GPU/비영 정산 수용은 아니다.

1. **P1-O3 다음 개발·실제 시험:** 보존한 동일 사용자 Draft/실제 이미지로 정상 scope/placement/RuntimeClass/LWS를 연결한다.
   정상 API의 실제 group/attempt·실제 Pod UID/boot/full CRI wire·원래 source/native/permission/driver/infrastructure를 결속한다.
   완전한 정식 startup→whole/wheel/v6/동일 source current CAS→승인된 workstation1 한 node original/fresh FD·checked 전환/first whole/비소유 packet·조건부 원복.
   같은 config-dir RW/6caps/원래 pidfd 범위 재질문·단독 helper 공급·완료 identity/worker/RBAC 반복0·미완전 입력 signal0이다.
2. 양 arch CNI/실제 NP→지원 GPU/독립 raw/archive/headACK/재전송/current/철회/물리 반환.
3. same-user LWS 기존 usage/release·원장·Credit 비영 정산/claim·멀티노드/진척·ETA/중지/drain.
4. 같은 P2 offline/API·CLI·worker 사용자·복구→P3 배포/운영/backup/restore/RPO/RTO/RC·최종 전체 회귀.

artifact/registry/정책/Draft/metadata≠native 실행/반환/fence 수용·Unknown 강제 해제/임의 SQL/중복 회계0·첫 배포판 미완료다.

## v0.506 이력 — 실제 승인 envelope/FD 준비 완료·user startup/한 node actual 잔여

[설계](../../design/runtime-kubelet-checked-activation-v0506.md)/[검증](../../evidence/runtime-kubelet-checked-activation-v0506-2026-10-10.json).
같은 과정의 whole 입력 check→원래 held kubelet FD→기존 activate 연결·readonly check 불변·원래 exit race는 실제 pidfd event만 최대50ms 관측이다.
관련16파일501 실제 통과·신규26·전체14,489/529파일 수집만·PostgreSQL/보존35DB0이다.
pending workstation1 RW/추가3caps/전환·원복 승인 해소·실제 임시 Pod에서6caps/NNP/seccomp/cgroup view 복원/live pidfds/SO_PEERPIDFD 검사 수용이다.
원래 UID Pod/정책 정리·제품/node/endpoint 유지·old capsule10/source119/defaults/pin 보존·새 CLI 공급/99 발행/실제 signal/GPU/정산0이다.

1. **P1-O3 다음 개발·실제 시험:** 실제 사용자 LWS/binding/source/native/permission/driver/infrastructure/원문에 결속된 완전한 정식 startup 입력을 준비한다.
   기존 whole/wheel/v6·동일 source current CAS로 개발/설치 bytes 차이와 실제 전환을 한 번 묶는다.
   same-process original FD/activate-checked→원래 exit→독립 fresh held kubelet→first whole/비소유 full packet·공백/실패 운영 원복.
   승인 대기는 해소됐다·같은 config-dir RW/6caps/원래 pidfd 범위를 재질문하지 않는다. probe나 legacy PID 숫자를 실행 authority로 쓰지 않는다.
   defaults/containerd/NVIDIA/DB/PVC/old pilot/원문/Unknown 보존·단독 helper 설치/CAS·완료 GET-only/identity/worker 반복0이다.
2. RuntimeClass/양 arch CNI·실제 NP→지원 GPU/독립 raw/archive/headACK/재전송/current/철회/물리 반환.
3. same-user LWS 비영 기존 usage/release·원장·Credit/claim·멀티노드/진척·ETA/중지/drain/정산.
4. 같은 P2 offline/API·CLI·worker 사용자·권한·복구→P3 runbook/upgrade/backup/restore/RPO/RTO/RC·최종 전체 회귀.

이번 probe≠완전한 user/native 첫 시작 사전 검사·actual node/GPU 수용·snapshot/ACK/404/Pod/timeout≠fence/반환 권위다.
Unknown 예약/Credit/slot 강제 해제0·첫 배포판 미완료다.

## v0.505 이력 — 최초 whole 입력 사전 검사/FD 정리 완료·한 node actual 다음

[설계](../../design/runtime-kubelet-preflight-v0505.md)/[검증](../../evidence/runtime-kubelet-preflight-v0505-2026-10-09.json).
기존 v4/bootstrap/current/first-start 검사 공유·정식 check·실패/interrupt duplicate 정리·원래 연결/flags/foreign inode 보존이다.
관련15파일475 실제 통과·신규34·전체14,463/528파일 수집만·PostgreSQL/보존35DB0·actual GET-only2 원래 UID/정책 유지다.
설치 v504/image455 보존·새 check 실제 공급/기동/전환/GPU/정산0·권한/source/host 변경0이다.

1. **P1-O3 다음 개발·실제 시험:** 한 node 전환/공백/비소유 pass-through/실패 운영 원복·same-process original→fresh held kubelet/connected primary→최초 whole listener.
   설치/개발 bytes 차이·현재 source 결속·operator 입력/FD/사전 검사/실제 전환을 한 수용 묶음으로 처리한다.
   새 kubelet.conf.d RW/추가 SETPCAP·NET_ADMIN·NET_RAW/한 node 재기동·공유 Pod30/42 변경분은 미적용·현재 요청 응답 대기다.
   기존 SYS/mount/RBAC 재질문/단독 helper 공급/CAS/완료 GET-only·identity·worker 반복0·원래 defaults/containerd/NVIDIA/DB/PVC/old pilot·FD 보존이다.
2. RuntimeClass/full packet/양 arch CNI·실제 NP→지원 GPU/독립 raw/archive/headACK/재전송/current/철회/물리 반환.
3. same-user LWS 비영 기존 usage/release·원장·Credit/claim·지원 멀티노드/진척·ETA/중지/drain/정산.
4. 같은 P2 offline/API·CLI·worker 사용자/권한/복구→P3 지원/장애/upgrade/backup/restore/RPO/RTO/RC·최종 전체 회귀.

snapshot/ACK/Pod/404/fixture를 fence·반환 권위로 승격0·Unknown/Credit/slot 강제 해제0·첫 배포판 미완료다.

## v0.504 이력 — 안정 조합 공급/동일 source CAS 완료·한 node 실제 전환 다음

[설계](../../design/runtime-stable-supply-binding-v0504.md)/[검증](../../evidence/runtime-stable-supply-binding-v0504-2026-10-09.json).
실제 AMD/ARM 새 prefix each once/full payload685/CLI27/artifact46·동일 source4 CAS3→4/replay/current/401/412·이력12 보존/등록·감사·멱등16이다.
원래 capsule/source91/Gap·새 file28 보존·known UID Pod3/정책3 정리·제품/node/endpoint 유지·actual GPU/정산0이다.
관련21파일985 실제 통과·신규0·전체14,429/527파일 수집만·fresh /tmp PG 종료·보존35DB0이다.

1. **P1-O3 다음 개발·시험:** 한 node actual 전환/공백/비소유 pass-through/실패 운영 원복·fresh original kubelet/connected primary FD→최초 whole listener를 수용한다.
   새 kubelet.conf.d RW/SETPCAP·NET_ADMIN·NET_RAW/한 node 재기동·공유 Pod30/42 영향은 아직 미적용·원래 backup/rollback/현재 권한과 기존 승인을 대조한다.
   기존 SYS/mount/RBAC 재질문0·이번 안정 조합 공급/CAS와 완료 GET-only/identity/named worker 반복0이다.
   원래 defaults/containerd/NVIDIA/DB/PVC/old pilot·원래 FD/Unknown 보존·listener/PID adoption/전체 RKE2 재시작 추론0이다.
2. RuntimeClass/full native packet/양 arch CNI·실제 NP 격리→지원 GPU/독립 raw/archive/headACK/재전송/current/철회·물리 반환.
3. same-user LWS 비영 기존 usage/release·원장·Credit/claim·지원 멀티노드/진척·ETA/중지/drain/정산.
4. 같은 설치 P2 공식 offline/API·CLI·worker 사용자/권한/재시작 복구→P3 지원 범위/장애/upgrade/backup/restore/RPO/RTO/RC·최종 전체 회귀.

metadata/help/current/CAS/빈 outbox/Pod를 native/GPU 권위로 승격0·Unknown/Credit/slot 강제 해제0·첫 배포판 미완료다.

## v0.503 이력 — 원래 Known SELF/pidfd custody 연결·공급/binding 다음

[설계](../../design/runtime-actor-self-custody-v0503.md)/[검증](../../evidence/runtime-actor-self-custody-v0503-2026-10-09.json).
기존 S1 Known parent/creator/plan.response·SAME actor pidfd로 확정 SELF만 한 번 연결·원래 wire/actor/history 불변이다.
현재 권한/정확 incarnation 유지·Unknown/새 guard 인수/자동 재시도 거절·파일 변경/유실/경쟁/uncertain drain 로컬 시험이다.
actual GET/configz/기존 GET-only2 UID·정책 유지·host/권한/source/DB/GPU 변경0·actual SELF/GPU 수용 아님이다.
관련18파일 **657 수집/실행/통과**·신규 SELF44/stage parameter1·전체527파일 **14,429 수집만/전수 실행0**이다.

1. **P1-O3 다음 개발·시험:** 이 안정 조합을 기존 whole builder/wheel/v6 capsule로 한 번 공급하고 동일 source4 official material/current CAS로 결속한다.
   source/원문/Gap/옛 capsule 보존·전체 readback/epoch/replay/current/old token/stale CAS·중간 helper별 설치/CAS 반복0이다.
2. 한 node actual 전환/공백/비소유 pass-through/실패 원복·fresh original kubelet/primary FD→최초 whole listener를 수용한다.
   새 kubelet.conf.d RW/SETPCAP·NET_ADMIN·NET_RAW/한 node 재기동·공유 Pod30/42는 아직 미적용·기존 SYS/mount/RBAC 재질문0이다.
   새 영향/current 권한/backup/rollback 대조·원래 defaults/containerd/NVIDIA/DB/PVC/old pilot 보존·listener/PID adoption0이다.
3. RuntimeClass/full native packet/양 arch CNI·NP→지원 GPU/독립 raw/archive/headACK/재전송/current/철회·반환→same-user LWS 비영 기존 정산·멀티노드.
4. 같은 설치 P2 offline/API·CLI·worker 사용자/권한/복구→P3 배포/장애/upgrade/backup/restore/RPO/RTO/RC·최종 전체 회귀.

현재 SELF 배치 양성은 TEST·local kernel/S1/Go를 actual GPU authority로 승격0·Unknown/Credit/slot 강제 해제0·첫 배포판 미완료다.

## v0.502 이력 — fresh FD/v4 transport 연결 완료·같은 SELF custody 먼저 교정

[설계](../../design/runtime-kubelet-handoff-v0502.md)/[검증](../../evidence/runtime-kubelet-handoff-v0502-2026-10-09.json).
원래 route/exited 기록·fresh held pidfd·실제 actor custody/이미 연결된 primary→기존 v4 first whole 경로를 연결했다.
정상 Ready/권한/user/native 심사 유지·guarded transport의 Ready 순환만 분리·entry-only host 거절/uncertain FD 보존이다.
관련530/14파일 통과·신규49·전체14,384/526파일 수집만·actual GET만/host writes0·DB/보존35DB0이다.

1. **P1-O3 다음 개발·시험:** 기존 S1의 원래 Known creator 응답/held kernel SAME SELF 배치와 actor custody 연결.
   runtime.start의 parent/creator는 같은 실행자를 SELF cgroup으로 이동한다. 현재 pre-placement full actor 검사는 그 후 거절될 수 있다.
   lifecycle 긍정은 TEST·이 실제 이동/최초 기동 완료를 증명하지 않는다. 정확 PID/start/UID/GID/boot/ELF/namespaces·plan/확정 응답·현재 권한을 유지한다.
   실패/모호한 응답/foreign cgroup/경쟁/재시작/불확실 drain·old identity/PID adoption 거절 시험·별도 journal/상태 권위0이다.
2. 이를 교정한 안정 조합을 기존 whole builder/wheel/v6 capsule 공급·동일 source4 official material/current CAS로 한 번 결속한다.
   중간 helper별 설치/CAS 반복0·옛 listener 인수/전체 RKE2/containerd 재시작 추론0·원래 defaults/containerd/NVIDIA/DB/PVC/pilot 보존이다.
   새 kubelet.conf.d RW/SETPCAP·NET_ADMIN·NET_RAW/한 node 재기동·공유 Pod30/42는 아직 미적용·기존 SYS/mount/RBAC 재질문0이다.
   새 변경분/current 권한/backup/rollback 대조 뒤 한 node actual 전환/공백/pass-through/실패 원복을 수용한다.
3. RuntimeClass/full native packet/양 arch CNI·NP→GPU/독립 raw/archive/headACK/재전송/current/철회·반환→same-user LWS 비영 기존 정산·멀티노드.
4. 같은 설치 P2 offline/API·CLI·worker 사용자/권한/복구→P3 배포/장애/upgrade/backup/restore/RPO/RTO/RC·최종 전체 회귀.

로컬 kernel/Go/HTTP·lifecycle TEST를 actual GPU 권위로 승격0·완료 identity/worker/옛 CAS 반복0·Unknown/Credit/slot 강제 해제0·첫 배포판 미완료다.

## v0.501 이력 — 파일·종료 요청·운영 원복 연결 완료·fresh whole 시작 잔여

[설계](../../design/runtime-kubelet-transition-v0501.md)/[검증](../../evidence/runtime-kubelet-transition-v0501-2026-10-09.json).
기존 route/concrete bootstrap/held pidfd로 activate/observe/restore/check·원래 SIGTERM1회/유실 재전송0·최소 root rollback·fresh endpoint/Ready 재검사를 구현했다.
관련387/9파일 통과·신규35·전체14,335/525파일 수집만·actual version RO exec2/host writes0·제품/node/회계 유지다.

1. **P1-O3 다음 개발·시험:** fresh original kubelet/connected primary FD를 같은 승인 creator의 기존 v4 최초 whole 시작에 연결한다.
   조합을 안정시킨 뒤 기존 official 공급/source binding을 묶어서 갱신한다. 중간 helper마다 설치/CAS 반복0이다.
   새 kubelet.conf.d RW/추가 SETPCAP/NET_ADMIN/NET_RAW/한 node 재기동·공유 Pod30/42 영향은 아직 적용하지 않았다.
   기존 SYS/mount/RBAC 승인 재질문0·실제 적용 전 변경 범위/backup/rollback 대조·한 node씩 공백/pass-through/실패 운영 원복 검증이다.
   원래 defaults/containerd/NVIDIA/DB/PVC/pilot 보존·옛 listener/PID adoption·전체 RKE2/containerd 재시작 추론0이다.
2. RuntimeClass/full native packet/양 arch CNI·NP→지원 GPU/독립 raw/archive/headACK/재전송/current/철회·반환→same-user LWS 비영 기존 정산·멀티노드다.
3. 같은 설치 P2 offline/API·CLI·worker 사용자/권한/복구→P3 배포/장애/upgrade/backup/restore/RPO/RTO/RC·최종 전체 회귀다.

local child/pidfd/root·HTTP TEST를 actual kubelet/native/GPU 수용으로 표시0·완료 identity/worker/source CAS 반복0·Unknown/Credit/slot 강제 해제0·첫 배포판 미완료다.

## v0.500 이력 — 같은 source4 새 manifest 결속 수용·operator 전환 잔여

[설계](../../design/runtime-route-source-binding-v0500.md)/[검증](../../evidence/runtime-route-source-binding-v0500-2026-10-09.json).
실제 공식 v2/current CAS2→3·replay4/current reopen4·old token401×4/stale CAS412×4·옛 등록8/원문/Gap 보존·새 등록4다.
등록/감사/멱등 각12·회계0·known UID Pod/정책 정리·제품/node/source 유지·관련404/6파일 통과·전체14,300/524파일 수집만이다.

1. **P1-O3 다음 개발·시험:** operator 전환/실패 운영 원복 통합·실패/경쟁/재시작 시험.
   실제 적용 전 새 kubelet.conf.d RW·추가 SETPCAP/NET_ADMIN/NET_RAW·한 node kubelet 재기동/공유 workload 영향을 대조한다.
   새 범위 적용0·기존 SYS/mount/설치/RBAC 승인 재질문0·원래 defaults/containerd/NVIDIA/DB/PVC/pilot 보존이다.
   fresh original kubelet/connected primary hold→같은 creator의 기존 v4 최초 whole listener·공백/pass-through/실패 운영 원복이다.
   파일 철회≠kubelet Ready/운영 원복·옛 listener/진단 PID adoption·whole RKE2/containerd 재시작 추론0이다.
2. RuntimeClass/full native packet/양 arch CNI·NP→지원 GPU/독립 raw/archive/headACK/재전송/current/철회·반환→same-user LWS 비영 기존 정산·멀티노드다.
3. 같은 설치 P2 offline/API·CLI·worker 사용자/권한/복구→P3 배포/장애/upgrade/backup/restore/RPO/RTO/RC·최종 전체 회귀다.

완료 공급/source CAS/identity/named worker lifetime 반복0·빈 outbox/current/ACK는 실제 GPU 권위 아님·Unknown/Credit/slot 강제 해제0·첫 배포판 미완료다.

## v0.499 이력 — actual 새 payload 공급 완료·현재 source binding 연결 잔여

[설계](../../design/runtime-route-node-supply-v0499.md)/[검증](../../evidence/runtime-route-node-supply-v0499-2026-10-09.json).
current payload684/ELF6/wheel7/v6 capsule actual AMD/ARM 새 prefix 설치·route 모듈/전체 readback 수용이다.
관련857/18파일 통과·신규0·전체14,300/524파일 수집만·fresh PG 종료·Pod2/정책2 UID 정리/원래 source63/제품/node 유지다.

1. **P1-O3 다음 개발·시험:** 기존 같은 source ID4에 새 installed manifest를 official material v2/current 중앙 CAS로 연결.
   기존 current epoch는 v490 manifest에 묶여 있어 새 설치물만으로 자동 인수하지 않는다.
   새 epoch/key/token·정확 replay/current reopen·old token 거절/stale CAS·불변 등록/감사·원래 outbox/raw/Gap 보존을 수용한다.
   이번 새 공급/설치는 완료됐다·다시 빌드/재설치하거나 완료 identity/named worker/옛 CAS 시험을 반복하지 않는다.
2. operator 전환/실패 운영 원복 통합·한 node actual/fresh original kubelet/connected primary hold→같은 creator의 기존 v4 최초 whole listener.
   새 kubelet.conf.d RW/추가 SETPCAP·NET_ADMIN·NET_RAW/kubelet 재기동·공유 Pod30/42 영향은 아직 적용하지 않았다.
   기존 SYS/mount/설치/RBAC 승인 재질문0·원래 defaults/containerd/NVIDIA/DB/PVC/pilot 보존·옛 listener/PID adoption/whole RKE2 재시작 추론0이다.
3. RuntimeClass/full packet/양 arch CNI·NP→지원 GPU/독립 raw/archive/headACK/재전송/current/철회·반환→same-user LWS 비영 기존 정산·멀티노드→같은 P2/P3/RC·최종 전체 회귀.

fixture/help/Pod/404/설치물은 allocation/fence/반환/Unknown 예약·Credit·slot 해제 권위가 아니다·첫 배포판 미완료다.

## v0.498 이력 — 단일 drop-in 파일 custody 완료·actual operator 연결 잔여

[설계](../../design/runtime-kubelet-route-v0498.md)/[검증](../../evidence/runtime-kubelet-route-v0498-2026-10-09.json).
고정99 leaf 내구 발행/원래 inode·bytes 철회·유실/경쟁/프로세스 종료 재개 구현/로컬 시험 완료다.
관련210/7파일 실제 통과·신규41·전체14,300/524파일 수집만·actual node/DB/서비스 변경0·installed v490/source binding 갱신0이다.

1. **P1-O3 다음 개발·시험:** 새 module의 공식 공급/source binding·operator 전환/실패 원복 통합.
   실제 적용 전 current owner/node UID/boot/config 원본/공유 workload 영향·기존 승인을 대조한다.
   새 kubelet.conf.d RW·추가 SETPCAP/NET_ADMIN/NET_RAW·한 node kubelet 재기동은 아직 적용하지 않았다·기존 SYS/mount/RBAC 재질문0이다.
   전환 뒤 fresh original kubelet/connected primary hold→동일 creator의 기존 v4 최초 whole listener·공백/pass-through/실패 원복 실제 시험이다.
   원래 defaults/containerd/NVIDIA/DB/PVC/pilot 보존·옛 listener/진단 PID adoption/whole RKE2·containerd 재시작 추론0이다.
2. RuntimeClass/native full packet/양 arch CNI·NP→지원 GPU/독립 raw/archive/headACK/재전송/current/철회·반환→same-user LWS 비영 기존 정산/Credit/claim·멀티노드.
3. 같은 설치 P2 offline/API·CLI·worker 사용자/권한/복구→P3 배포/장애/upgrade/backup/restore/RPO/RTO/RC·최종 고정 전체 회귀.

파일 철회≠노드 운영 원복/현재 route/GPU 권위·완료 identity/worker lifetime/과거 설치/source CAS 반복0·Unknown 예약/Credit/slot 강제 해제0·첫 배포판 미완료다.

## v0.497 이력 — live route/drop-in 대상 확인·공식 전환/원복 연결 잔여

[설계](../../design/runtime-live-route-preflight-v0497.md)/[검증](../../evidence/runtime-live-route-preflight-v0497-2026-10-09.json).
양 노드 actual dump/live CRI runtime·CNI 일치/Ready true·원래 kubelet config-dir/defaults hash·계획99 부재 확인이다.
scoped RuntimeClass/whole endpoint 전환은 아직 없음·원래 primary에 scoped runc 추가는 기존 whole routing 계약에 맞지 않는다.
이번 pytest 수집/실행/통과0·문서 검증·host/서비스/권한/DB/GPU 변경0·source/보존 입력 유지다.

1. **P1-O3 다음 구현·시험:** 공식 단일 kubelet drop-in의 내구 발행/원래 inode·bytes 원복·유실/실패/경쟁/재시작 로컬 시험.
   실제 kubelet 재기동 뒤 fresh original kubelet/connected primary hold→기존 v4 최초 listener/whole frontend 순서를 연결한다.
   새 RW kubelet.conf.d·추가 SETPCAP/NET_ADMIN/NET_RAW·노드 공유 경로(현재 Pod30/42) 영향은 실제 적용 전 해소한다.
   한 노드씩/current·원본 defaults/containerd/NVIDIA/DB/PVC/기존 pilot 보존·whole RKE2/containerd 재시작을 추론하지 않는다.
2. native full packet/whole route/RuntimeClass·양 arch CNI/NP→지원 GPU/독립 raw/archive/head-ACK/재전송/current/철회·반환→same-user LWS 비영 기존 정산/Credit/claim·멀티노드.
3. 같은 설치 P2 공식 offline/사용자/권한/복구→P3 배포/장애/upgrade/backup/restore/RPO/RTO/RC·최종 전체 회귀.

완료 identity/worker lifetime/설치/source CAS/옛 회수 반복0·Status/metadata/PID/fixture로 GPU 권위·Unknown 예약/Credit/slot 해제0·첫 배포판 미완료다.

## v0.496 이력 — named worker 실제 관측/정리 완료·native/GPU 필수 잔여

[설계](../../design/scope-worker-lifetime-pilot-v0496.md)/[검증](../../evidence/scope-worker-lifetime-pilot-v0496-2026-10-09.json).
같은 project GPU0 단기 control-plane scope를 정상 API/owner로 구성·현재 UID/TTL/승인 named 설치4·원래 SA TLS 조회/거절 수용이다.
정상 Delete→자동 원래 worker Absent148·고유11 UID/삭제72·이력253 정확 대조·임시 권한4 철회·GET-only2 보존이다.
관련7파일 **149 수집/실행/통과**·신규0·전체523파일 **14,259 수집만/전수 실행0**·fresh PG 종료다.
제품4 UID/spec/Ready1/pilot8/node/helper·과거 Absent58/원문114/source/native/SQL/lock/회계 유지다.
실제 control-plane 수용이며 GPU 실행·비영 정산 수용은 아니다.

1. **P1-O3 다음 개발·시험:** 현재 설치/source binding의 fresh held original FD·공식 native startup/whole route/RuntimeClass·양 arch CNI/NP.
   현재 정확 host 영향/backup/rollback·추가 SETPCAP/NET 범위를 대조한다. 이미 승인된 SYS/mount/GET-only 범위는 반복 질문하지 않는다.
   이번 control-plane 수용은 GPU launch와 분리돼 완료됐으므로 같은 시험/CLI를 반복하지 않는다. launch scope TTL은 실제 준비 후 시작한다.
2. 지원 GPU·독립 raw/archive/head-ACK/재전송/current/철회·물리 반환→same-user LWS 비영 기존 usage/release/원장/Credit/claim·지원 멀티노드.
3. 같은 설치 P2 full offline/API·CLI·worker 사용자/권한/복구→P3 runbook/upgrade/backup/restore/RPO/RTO/RC·최종 전체 회귀.

404/Pod/SSAR/fixture를 GPU 반환/fence/Unknown 예약·Credit·slot 해제 권위로 표시하지 않는다.
완료 identity/정책 CLI/이번 lifetime/공급·설치/source CAS/옛 scope 회수 반복0·목표 축소/선택 기능/완성 날짜 추정0·첫 배포판 미완료다.

## v0.495 이력 — named worker 설치/복구/철회 공식 CLI 완료·실제 lifetime 잔여

[설계](../../design/scope-worker-reconcile-access-v0495.md)/[검증](../../evidence/scope-worker-reconcile-access-v0495-2026-10-09.json).
기존 이름 한정 정책/내구 pin/UID 처리를 재사용·current 승인/TTL/scope11/worker3/subject를 생성 전후 재검사하는 공식 CLI를 구현했다.
철회는 원래 UID만·DB/TTL/worker 부재에도 좁은 정리 가능·새 중앙 상태/회계/worker CREATE 권한0이다.
관련7파일 **149 수집/실행/통과**·신규32·전체523파일 **14,259 수집만/전수 실행0**·fresh PG 종료다.
실제 GET-only original/product4/pilot8/v494 GET-only2 보존·이번 새 scope/RBAC/host/DB/GPU 변경0이다.

1. **P1-O3 다음 개발·시험:** launch-ready 같은 project 현재 scope owner 최초 구성/worker-access→이번 공식 prepare/execute/current worker 관측·UID 정리/revoke 실제 수용.
   fresh held original FD/native startup/whole route/RuntimeClass·양 arch CNI/NP·현재 host 영향/backup/rollback/추가 SETPCAP/NET 승인 대조다.
   v494 GET-only 승인을 새 DELETE/host 범위로 확대0·기존 SYS/mount 재질문0·scope TTL 선소모/과거 Ready 재사용0이다.
2. 지원 GPU·독립 raw/archive/head-ACK/재전송/current/철회·물리 반환→same-user LWS 비영 기존 usage/release/원장/Credit/claim·지원 멀티노드.
3. 같은 설치 P2 full offline/API·CLI·worker 사용자/권한/복구→P3 runbook/upgrade/backup/restore/RPO/RTO/RC·최종 전체 회귀.

이미 완료 identity/공급/설치/source CAS/옛 scope 회수/이번 로컬 CLI를 반복하지 않는다.
TEST/receipt/404/Pod/ACK는 실제 GPU 권위가 아니며 Unknown/Credit/slot 임의 해제0·첫 배포판 미완료다.

## v0.494 이력 — 최소 worker 신원 실제 수용 완료·scope/native/GPU 잔여

[설계](../../design/scope-worker-identity-pilot-v0494.md)/[검증](../../evidence/scope-worker-identity-pilot-v0494-2026-10-09.json).
GET-only2 생성/원래 UID 철회/재설치/최종보존 명시 승인·공식 CLI 실제403→200→403→200·각 금지5 유지·두 완료 재개 POST/DELETE0이다.
원래 worker Pod/제품4/node/helper·기존 pilot8 hash 보존·최종 최소권한2보존·scope/DB/host/GPU 변경0이다.
관련6파일 **117 수집/실행/통과**·신규0·전체522파일 **14,227 수집만/전수 실행0**·새 /tmp PG 종료다.
동일 승인 범위 재질문 없이 진행·이 신원 설치/철회 수용을 다음 작업으로 반복하지 않는다.

1. **P1-O3 다음 개발·시험:** launch-ready 같은 project 정상 scope의 공식 owner 최초 구성→v492 named reconcile 실제 worker 관측/원래 UID 정리 수용.
   fresh held original FD/native startup/whole route/RuntimeClass·양 arch CNI/NP·현재 host 영향/backup/rollback/추가 SETPCAP/NET 승인 대조.
   GET-only 승인으로 추가 capability/node-global 권한을 확대하지 않는다. 기존 SYS/mount 재질문0·scope TTL 선소모0이다.
2. 지원 GPU·독립 원문/archive/head-ACK/재전송/current/철회·물리 반환→같은 사용자 LWS 비영 기존 usage/release/원장/Credit/claim·지원 멀티노드.
3. 같은 설치 P2 offline/API·CLI·worker 사용자/권한/복구→P3 runbook/upgrade/backup/restore/RPO/RTO/RC·최종 전체 회귀.

실제 identity/SSAR·TEST 유실/경쟁·GPU 권위를 구분한다. Unknown/예약/Credit/slot 해제0·첫 배포판 미완료·선택 기능/목표 축소0이다.

## v0.493 이력 — 최소 신원 설치/철회 CLI 완료·실제 부여 승인/수용 잔여

[설계](../../design/scope-worker-identity-v0493.md)/[검증](../../evidence/scope-worker-identity-v0493-2026-10-09.json).
2026-10-09 차단 감사: 최초 거절 및 두 자동 연속 턴에서 동일 승인 미확인/Role·Binding404/실행0을 재확인했다(3턴).
독립 구현·관련 회귀는 완료됐으며 현재 실제 단계를 승인 없이 진행할 수 없어 자동 목표 차단 임계가 충족됐다.
승인 응답 후 원래 private plan/현재 UID를 다시 검증하고 아래1번을 재개한다. P1/P2/P3 전체 목표는 축소하거나 완료로 표시하지 않는다.
공식 owner 최소 GET-only2·current cluster/worker UID/spec/subject·내구 plan/pin/receipt·create/delete 유실·원래 UID 철회/재생성 거절을 구현했다.
관련6파일 **117 수집/실행/통과**·신규24·전체522파일 **14,227 수집만/전수 실행0**·새 /tmp PG 종료다.
실제 worker native TLS403/거절5·owner prepare/server dry-run 수용·RBAC 생성은 구체적 승인 미확인으로 실행 전 자동 거절·GET404/생성0·우회0이다.

1. **P1-O3 다음 개발·시험:** pending 질문의 정확한 Role/Binding2 GET-only 범위 승인 응답 이후 공식 execute→worker original TLS200/거절 유지→known UID revoke/403→동일 최소 권한 재설치/최종2보존.
   새 scope 없이 신원만 수용·launch-ready 같은 project 정상 scope owner 최초 구성→v492 named reconcile 설치/UID 기록/철회·worker lifetime 수용이다.
   native/fresh held original FD/whole route/RuntimeClass·양 arch CNI/NP·SETPCAP/NET 추가 범위/당시 host 영향/backup/rollback 대조.
   이미 완료된 source CAS/양 node 설치/만료 scope 회수/로컬 CLI 반복0·광범위 CREATE/bind/escalate 우회0이다.
2. 지원 GPU·current source native custody/독립 원문/archive/head-ACK/재전송/current/철회·반환→같은 사용자 LWS 비영 기존 usage/release/원장/Credit/claim·지원 멀티노드.
3. 같은 설치 P2 offline/API·CLI·worker 사용자·권한/거절/철회/중지/복구→P3 runbook/upgrade/backup/restore/RPO/RTO/RC·최종 전체 회귀.

TEST 정책/receipt/GET404/Pod 종료를 GPU 물리 반환·fence·Unknown/Credit/slot 해제 권한으로 쓰지 않는다. 첫 배포판 미완료다.

## v0.492 이력 — bounded worker 권한 CLI 완료·실제 worker/native/GPU 수용 잔여

[설계](../../design/scope-worker-named-access-v0492.md)/[검증](../../evidence/scope-worker-named-access-v0492-2026-10-09.json).
공식 owner 완료 후 current 승인/TTL/plan/cluster/scope UID/body/worker UID/spec/subject를 재검사해 이름 한정 GET/DELETE만 생성한다.
관련5파일 **93 수집/실행/통과**·신규26·전체521파일 **14,203 수집만/전수 실행0**·새 /tmp PG 종료다.
실제 GET-only original/product4/worker SA/기존 pilot8 full hash 보존·이번 RBAC/새 scope/host/DB 변경0이다.

1. **P1-O3 다음 개발·시험:** 같은 project 정상 scope 공식 owner 최초 구성→현재 UID와 영향 범위 대조→named RBAC 실제 설치/UID 기록/철회·worker TLS 관측/원래 UID 정리 수용.
   CREATE는 이름 한정 불가하므로 기존 owner 경로·광범위 scope-worker CREATE/bind/escalate 우회0이다.
   native startup/fresh held FD/whole route/RuntimeClass·양 arch CNI/NP·당시 host 영향/backup/rollback·추가 SETPCAP/NET 범위를 대조한다.
   이번 CLI/기존 source CAS/양 node 설치/회수 완료를 다음 작업으로 반복하지 않는다.
2. 지원 실제 GPU·current source native custody/독립 원문/archive/head-ACK/재전송/current/철회·반환→같은 사용자 LWS 비영 기존 usage/release/원장/Credit/claim·지원 멀티노드.
3. 같은 설치 P2 offline/API·CLI·worker 사용자/권한/거절/철회/중지/복구→P3 runbook/upgrade/backup/restore/RPO/RTO/RC·최종 전체 회귀.

생성 파일·TEST RBAC·현재 등록·ACK·Pod/404/timeout을 actual allocation/fence/반환이나 Unknown/Credit/slot 해제 권위로 표시하지 않는다.
첫 배포판 미완료이며 선택 기능/목표 축소·근거 없는 완료율/날짜를 추가하지 않는다.

## v0.491 이력 — 실제 same-source CAS/current 연결 완료·native 실행/GPU 수용 잔여

[설계](../../design/runtime-source-rotation-v0491.md)/[검증](../../evidence/runtime-source-rotation-v0491-2026-10-09.json).
기존 source4 공식 v2 새 epoch/key/token·현재 v490 manifest binding·실제 CAS1→2/정확 replay·old token401/stale CAS412 수용이다.
기존35 원문/키/Gap·옛 등록4 불변·신규 등록4/감사·멱등 합8·새 빈 outbox4·Pod/정책 UID 정리·기존 pilot 보존이다.
관련6파일 **404 수집/실행/통과**·전체520파일 **14,177 수집만/전수 실행0**·새 /tmp PG 종료다.

1. **P1-O3 다음 개발·시험:** 같은 project의 정상 현재 실행 scope·fresh held original kubelet/primary FD·공식 actual startup/full packet을 준비한다.
   effective whole route/RuntimeClass handler·양 arch CNI/NP·당시 exact host 영향/backup/rollback/authority를 대조한다.
   같은 current source의 실제 native initial/restore custody·allocation/fence/deadline/physical raw/archive/head-ACK/재전송/current/철회·물리 반환이다.
   이번 source CAS·이미 완료된 양 node 설치/v488 scope 회수를 다음 작업으로 반복0·추가 SETPCAP/NET 이 증분 적용0·기존 SYS/mount 재질문0이다.
2. same-install 지원 GPU 실행→같은 사용자 LWS 비영 기존 usage/release·원장/Credit/claim·지원 멀티노드.
3. 같은 설치 P2 offline/API·CLI·worker 사용자/권한/거절/철회/중지/실패·재시작 복구→P3 지원/운영/장애/upgrade/backup/restore/RPO/RTO/RC·최종 전체 회귀.

현재 등록/빈 outbox/ACK/서명/metadata/Pod/404/timeout을 native allocation/fence/반환 또는 Unknown/Credit/slot 해제 권위로 사용0·첫 배포판 미완료다.

## v0.490 이력 — rotation 코드 양 node 설치 완료·실제 source CAS/current 연결 잔여

[설계](../../design/runtime-rotation-node-supply-v0490.md)/[검증](../../evidence/runtime-rotation-node-supply-v0490-2026-10-09.json).
현재 공식 ELF6/wheel7/양 capsule·실제 두 node 설치·fresh v4/v2/CLI27/payload683·정리 후 같은 readback이다.
기존 pilot/capsule/source/mount 보존·Pod2/정책2 UID 정리·제품4 Ready1·source epoch/daemon/GPU 변경0이다.
관련17파일 **816 수집/실행/통과**·전체520파일 **14,177 수집만/전수 실행0**·새 /tmp PG 종료다.

1. **P1-O3 다음 개발·시험:** 같은 source ID 네 개의 공식 v2 새 epoch/key/token을 현재 설치 manifest에 실제 중앙 CAS/current로 등록한다.
   기존 source458 선언/키/token/outbox/원문/Gap 보존·old token 거절/replay/현재 public/불변 등록 이력 검증이다.
   이번 whole 공급/양 node 설치·v488 scope 회수 완료를 다시 다음 작업으로 반복하지 않는다.
   같은 project의 정상 현재 scope·fresh held original FD/공식 actual startup/full packet·whole route/RuntimeClass handler·양 arch CNI/NP다.
   추가 SETPCAP/NET 이 증분 적용0·당시 정확한 host 영향/backup/rollback/authority 대조·기존 SYS/mount 재질문0이다.
2. same-install 실제 GPU/독립 raw/archive/head-ACK/재전송/current/철회·물리 반환→같은 사용자 LWS 비영 기존 usage/release·원장/Credit/claim·지원 멀티노드.
3. 같은 설치 P2 offline/API·CLI·worker 사용자/권한/거절/철회/복구→P3 지원/운영/장애/upgrade/backup/restore/RPO/RTO/RC·최종 전체 회귀.

node 설치/material/현재 등록/ACK/404를 실제 allocation/fence/반환·Unknown/Credit/slot 해제 권위로 사용0·첫 배포판 미완료다.

## v0.489 이력 — same-source 새 epoch material 구현, 현재 actual binding/실행 수용 잔여

[설계](../../design/runtime-material-rotation-v0489.md)/[검증](../../evidence/runtime-material-rotation-v0489-2026-10-09.json).
기존 FIRST-only material에 명시 v2 추가·same source/new epoch/key/token/current CAS·v1 불변·중앙 API/회계/이력 경로 불변이다.
관련6파일 **404 수집/실행/통과**·신규56/302.44초·전체520파일 **14,177 수집만/전수 실행0**이다.
실제 cluster GET-only·원래 UID/boot/primary/제품4 spec/Ready1 유지·v2 host 배포/source 교체0·fresh PG 종료/parent empty다.

1. **P1-O3 다음 개발·시험:** 이번 제품 source 변경을 반영한 공식 whole pair/wheel/capsule·target 설치·현재 manifest binding.
   같은 source의 v2 material 새 epoch를 실제 중앙 CAS/current로 등록·old455/source458 키/token/registration/Gap/outbox 보존.
   옛 v487 설치물을 새 source 수용으로 표시하거나 v1 loader에 v2 수동 주입0. 공급은 새 source에 필요한 단계이지 옛 완료 작업 반복이 아니다.
   같은 기존 project의 현재 scope를 공식 API/owner로 준비·v488 Absent58 회수 반복/Unknown 우회/옛 불변 scope ID·TTL 수정0.
   추가 SETPCAP/NET_ADMIN/NET_RAW 미답변/적용0·기존 SYS/mount 재질문0·fresh original held FD/공식 same-owner actual startup/full packet.
   실제 whole route/RuntimeClass handler·두 arch CNI/NP·필요한 현재 host 영향/backup/rollback/authority 대조.
2. same-install 실제 GPU/독립 source/raw/archive/head-ACK/재전송/current/철회·물리 반환→같은 사용자 LWS 비영 기존 usage/release·원장/Credit/claim·지원 멀티노드.
3. same P2 full offline/API·CLI·worker 사용자/권한/거절/철회/실패·복구→P3 지원/운영/장애/upgrade/backup/restore/RPO/RTO/RC·최종 전체 회귀.

material/현재 등록/ACK/metadata를 실제 allocation/fence/반환 또는 Unknown/Credit/slot 해제 권위로 사용0·첫 배포판 미완료다.

## v0.488 이력 — 기존 만료 scope 회수 완료, 현재 실행 준비·GPU 수용 잔여

[설계](../../design/scope-expired-owner-recovery-v0488.md)/[검증](../../evidence/scope-expired-owner-recovery-v0488-2026-10-09.json).
기존 scope Unknown13/TTL 만료를 정상 관리자/CAS API Delete와 공식 exact owner로 실제 Absent58까지 회수했다.
이력114개/과거36 동일·11 path GET 부재·worker 원래 spec 복원/제품4 Ready1·기존 pilot8 SHA 보존이다.
관련4파일 **67 수집/실행/통과**·신규2/130.17초·전체519파일 **14,121 수집만/전수 실행0**이다.
광범위 worker grant0·현재 native worker403은 유지한다. owner-mediated 회수/자동 worker 권한/GPU 반환을 구분한다.

1. **P1-O3 다음 개발·시험:** 실제 Absent가 수용된 동일 기존 project의 현재 실행 범위를 공식 API/owner 경로로 준비.
   옛 scope ID 불변 계획/TTL 변경0·새 project로 Unknown 우회0·이미 회수한 scope 정리 반복0.
   현재 v487 manifest에 같은 source의 공식 CAS 새 epoch/material binding·old455/source458 원문/Gap 유지·자동 인수0.
   미답변 SETPCAP/NET_ADMIN/NET_RAW 추가 적용0·기존 SYS/mount 재질문0·fresh held original FD/공식 actual startup/full packet.
   실제 whole route/RuntimeClass handler·두 arch CNI/NP·필요한 현재 node-global 영향/backup/rollback/authority 대조.
2. same-install 실제 GPU/독립 source/raw/archive/head-ACK/재전송/current/철회·반환→같은 사용자 LWS 비영 기존 usage/release·원장/Credit/claim·지원 멀티노드.
3. same P2 full offline/API·CLI·worker 사용자/권한/거절/철회/실패·복구→P3 지원/운영/장애/upgrade/backup/restore/RPO/RTO/RC·최종 전체 회귀.

scope Absent/404를 GPU·fence·Unknown 예약/Credit/slot 해제 권위로 사용0·첫 배포판 미완료다.

## v0.487 이력 — v4 공급·양 node 설치 완료, 현재 정상 입력 복구/실행 수용 잔여

[설계](../../design/runtime-v4-node-supply-v0487.md)/[검증](../../evidence/runtime-v4-node-supply-v0487-2026-10-09.json).
현재 ELF6/wheel7/양 capsule·실제 공식 v4 설치/CLI27/payload683·UID 정리 후 readback 동일을 수용했다.
기존 pilot/capsule/source/mount 보존·primary/daemon/GPU/Unknown 변경0이다.
관련11파일 **412 수집/실행/통과**·신규0/77.86초·전체519파일 **14,119 수집만/전수 실행0**이다.
actual source4 old455 binding 불일치·SETPCAP/NET launch 부재·scope Unknown13/TTL 만료/36이벤트·worker identity GET403을 확인했다.

1. **P1-O3 다음 개발·시험:** 기존 정상 bounded owner/operator 경로의 scope-worker cluster identity 권한/만료 Unknown lifecycle 복구.
   알려진 UID·현재 권한/CAS/멱등·불변 감사·실패/경쟁/재시작 검증. scope 재생성/새 tenant/임의 SQL/광범위 RBAC 우회0.
   같은 source의 공식 CAS 새 epoch/material을 현재 manifest에 연결·old455/source458 원문 보존/자동 인수0.
   별도 질문한 SETPCAP/NET_ADMIN/NET_RAW 추가 적용0·기존 SYS/mount 재질문0·node-global 권한으로 확대0.
   fresh held original FD/공식 same-owner actual startup/full packet·whole route/RuntimeClass handler·양 arch CNI/NP·필요 node-global 현재 영향/backup/rollback/authority 대조.
2. same-install actual GPU/독립 source/raw/archive/head-ACK/재전송/current/철회·반환→같은 사용자 LWS 비영 기존 usage/release·원장/Credit/claim·지원 멀티노드.
3. same P2 full offline/API·CLI·worker 사용자/권한/거절/철회/실패·복구→P3 지원/운영/장애/upgrade/backup/restore/RPO/RTO/RC·최종 전체 회귀.

공급/v4 양 node 설치를 다시 다음 티켓으로 반복0·scope Unknown으로 GPU Unknown/반환 추정0·첫 배포판 미완료다.

## v0.486 이력 — 공식 whole 최초 listener 연결, 실제 활성화/GPU·전체 수용 잔여

[설계](../../design/runtime-kubelet-whole-resources-v0486.md)/[검증](../../evidence/runtime-kubelet-whole-resources-v0486-2026-10-09.json).
명시 startup v4→기존 whole v3 FD·원래 connected primary/peer pidfd/current/custody·최초 listener atomic bind다.
기존 source/provider/회계 추가0·original borrowed FD·기존 leaf·실패/drain/Unknown 보존·v1..v3 유지다.
관련12파일 **386 수집/실행/통과**(신규42·397.02초·fail/error/skip0·경고2)·전체519파일 **14,119 수집만/전수 실행0**이다.
실제 local Unix/pidfd/sealed Go full packet·TEST source/native/중앙/lifecycle ports다. actual node v485에는 이번 v4 미배포다.
schema062·기존 pilot/독립 설치457/image455/source458·node prefix·SQL/lock63/원본11/frozen45/native70/history/private130 보존이다.

1. **P1-O3 다음 개발·시험:** 현재 전체 source pair/wheel/capsule·manifest/source-execution binding을 검증한다.
   fresh held original kubelet/connected primary FD로 공식 actual startup/full packet·effective whole route/RuntimeClass handler·두 arch/CNI/NP다.
   필요한 node-global 현재 영향/backup/rollback/authority를 대조한다. 기존 pilot 보존·source458 old455 자동 인수0이다.
2. same-install actual GPU/독립 allocation/fence/physical-return source·raw/archive/head-ACK/재전송/current/철회,
   같은 사용자 LWS 비영 기존 중앙 usage/release·원장/Credit/claim·지원 멀티노드를 수용한다.
3. same P2 full offline/API·CLI·worker 사용자/권한/거절/철회/실패·복구→P3 지원/운영/장애/upgrade/backup/restore/RPO/RTO/RC·최종 전체 회귀다.

이번 external/DB/GPU 접촉0·PG parent empty·NET 추가 적용0·fixture/ACK/Pod/404/timeout으로 fence/반환/Unknown 해제0이다.
동일 승인 재질문/선택 기능/목표 축소/완료율·날짜 확정 없음·첫 배포판 미완료다.

## v0.485 이력 — 두 실제 node 설치 수용, actual route/GPU·전체 수용 잔여

[설계](../../design/runtime-whole-node-install-v0485.md)/[검증](../../evidence/runtime-whole-node-install-v0485-2026-10-09.json).
현재 v484 source1430 불변·v6 whole release를 두 node 새 prefix에 공식 offline installer로 각각 한 번 설치했다.
양 node CLI27/payload683/image·46 artifact SHA/mode/owner·native version/config dump·FD 미제공 frontend 거절을 수용했다.
Pod2/정책2 UID 조건부 정리·최종 actual 이름/UID 부재/system Pod0·정리 전후 installed readback 동일이다.
AMD old capsule5/source35·ARM old45파일·mount/pin/partial/기존 leaf 보존·새 prefix/빈 stage leaf2만 persistent 영향이다.
original kubelet/primary connected peer pidfd/start/ELF/socket 현재성 RO 확인·RPC0·descriptor는 닫힘·실행/source 권위 아님이다.
관련10파일 **370 수집/실행/통과**·29.91초·fail/error/skip0·경고2·전체518파일 **14,077 수집만/전수 실행0**이다.
installed node pytest/신규 pytest/Go race/DB 시험0·새 /tmp PG parent empty·기존 pilot/독립 제품 image455/source458 유지다.

1. **P1-O3 다음 개발·시험:** fresh original held kubelet/connected primary FD·same-owner 공식 startup/full packet·현재 source-execution-manifest binding이다.
   effective whole route/RuntimeClass handler·실제 두 arch/CNI/NP를 수용한다. snapshot FD를 재사용하거나 old source binding을 자동 인수하지 않는다.
   node-global activation이 필요하면 당시 정확한 영향/backup/rollback과 기존 authority를 대조한 뒤 변경한다.
2. same-install actual GPU/독립 source/raw/archive/head-ACK/current/철회·반환→같은 사용자 LWS 비영 기존 중앙 usage/release·원장/Credit/claim·지원 멀티노드다.
   fixture/ELF/CLI/metadata/ACK/Pod/404/timeout을 fence/물리 반환/Unknown 해제 권위로 쓰지 않는다.
3. same P2 공식 offline/API·CLI·worker 사용자/권한/거절/철회/실패/재시작 복구→P3 지원/운영/장애/upgrade/backup/restore/RPO/RTO/RC·최종 전체 회귀다.

SQL/lock63·원본11/frozen45·native70/제품/runtime/중앙 회계/history/직전 private287 보존·보존35DB 접촉0이다.
NET 추가 미답변/적용0·node-global 변경/재시작0·같은 승인 반복 질문/선택 기능/목표 축소 없음·첫 배포판 미완료다.

## v0.484 이력 — 두 CPU 설치 재료 완료, 실제 target·전체 수용 잔여

[설계](../../design/runtime-dependency-target-v0484.md)/[검증](../../evidence/runtime-dependency-target-v0484-2026-10-09.json).
기존 v6/v3/wheel manifest·target CPU/CP312/ABI/libc/uv ELF·entry filename/count/SHA·host 사전 검사다.
관련10파일 **370 수집/실행/통과**(신규53·최종 source·28.34초·fail/error/skip0·기존 경고2)다.
실제 두 arch capsule46파일·각 wheel7/dependency31·payload683/native38·불변 stage·amd64 fresh CLI27이다.
v483 pair 전 입력 검증 재사용·이번 ELF 빌드0/arm64 release 실행0·초기 혼입 amd64 uv capsule 보존/최종 거절이다.
전체518파일 **14,077 수집만/전수 실행0**·이번 Go race/DB 시험0·새 /tmp PG parent empty다.
실제 두 node 정상/UID·boot·제품4 Ready1·Pod30/42·원래 primary/systemd·RuntimeClass Absent다.
RO helper exec2·양 host Python3.12.3/glibc2.39·새 prefix 부재·AMD old455/47145/46파일/source35 SHA 보존이다.
arm old runtime은 parent metadata만·byte hash 미수용·새 Pod/권한/host/DB/GPU/source/자격 변경0이다.

1. **P1-O3 다음 개발·시험:** fresh exact arm64 기존 runtime/source/path SHA와 설치 영향/승인 범위를 대조한다.
   두 target의 기존 공식 installer·whole release readback→actual original kubelet/effective whole route·두 arch/CNI/NP다.
   기존 pilot/node leaf/부분 출력 보존·node-global fresh exact 영향/backup/rollback/authority 후 필요한 변경이다.
2. same-install GPU/독립 source/raw/archive/head-ACK/current·철회/반환→같은 사용자 LWS 비영 기존 중앙 usage/release·원장/Credit/claim·멀티노드다.
   source458 old455 자동 인수0·fixture/metadata/ACK/event/404/Pod/timeout을 fence/반환/Unknown 해제 권위로 쓰지 않는다.
3. same P2 offline/API·CLI·worker 사용자/권한/실패/복구→P3 지원/운영/장애/upgrade/restore/RPO/RTO/RC·최종 전체 회귀다.

SQL/lock63·원본11/frozen45·native70/제품 runtime/중앙 회계/history/직전 private276 보존이다.
공개 준비 network 사용·lock/version 불변·NET 추가 미답변/적용0·동일 승인 재질문/선택 기능/목표 축소 없음·첫 배포판 미완료다.

## v0.483 이력 — 현재 구현 공급 검증, arm64 capsule·실제 target/전체 수용 잔여

[설계](../../design/runtime-whole-artifacts-v0483.md)/[검증](../../evidence/runtime-whole-artifacts-v0483-2026-10-09.json).
로컬 완료: 신규 capsule v6/pair v3·기존 source/wheel verifier 공유·전체683 payload/native38·기존8-module 계약 유지다.
관련9파일 **317 수집/실행/통과**(신규38·최종 고정 source·28.02초·fail/error/skip0·기존 경고2)다.
실제 offline amd64/arm64 ELF6·현재 wheel7·amd64 v6 capsule46파일·payload683/native38·dependency31·불변 로컬 stage·새 wheel-only CLI27을 검증했다.
전체517파일 **14,024 수집만/전수 실행0**·이번 Go race/installed node pytest/DB 시험0·새 /tmp PG parent empty다.

1. **P1-O3 다음 개발·시험:** arm64 완전 offline capsule·불변 stage→fresh exact node/helper/설치물/승인 범위 대조다.
   기존 pilot/기존 node leaf 보존·새 target 설치/readback→actual original kubelet/effective whole route·두 arch/CNI/NP다.
   arm64 compile만·실제 primary 활성화0·node-global fresh exact 영향/backup/rollback 잔여다.
2. same-install actual GPU/독립 source/raw/head-ACK/current·철회/물리 반환→같은 사용자 LWS 비영 기존 중앙 usage/release·원장/Credit/claim·멀티노드다.
   source458 old455 자동 인수0·fixture/metadata/event/ACK/EOF/404/Pod/timeout을 fence/반환/Unknown 해제 권위로 쓰지 않는다.
3. same P2 완전 offline/API·CLI·worker 사용자/권한/실패/복구→P3 지원 범위·운영/장애/upgrade/restore/RPO/RTO/RC·최종 전체 회귀다.

SQL/lock63·원본11/frozen45·native70/제품 runtime/중앙 회계/history/직전 private66 보존이다.
이번 cluster/실행 host/제품·보존35DB/GPU/source/자격 접촉·변경0·NET 추가 미답변/적용0이다.
동일 승인 재질문/역사 계약 조용한 확장/선택 기능/목표 축소 없음·첫 배포판 미완료다.

## v0.482 이력 — 장기 두 feed 로컬 연결, current 배포·실제 GPU 수용 잔여

[설계](../../design/runtime-kubelet-events-v0482.md)/[검증](../../evidence/runtime-kubelet-events-v0482-2026-10-09.json).
로컬 완료: GetContainerEvents→원래 Go primary/same Python owner/scoped read·기존 current/Owned `state`다.
GPCRID05·짧은 IPC·capacity1 queue·primary 첫 bytes 동일성/phase·current/원래 ID·취소/EOF/거절·동시 Stop/restart·fallback0이다.
관련27파일 **897 수집/실행/통과**(신규44=정책28/연결15/Owned1·단일 최종 source·696.32초·fail/error/skip0·기존 deprecation 경고2)다.
포함 Go race35(helper1)/101·신규3/15·2패키지·Python 수에 미가산·amd64/arm64 offline compile만이다.
전체516파일 **13,986 수집만/전수 실행0**·installed node pytest/DB 시험0·새 /tmp PG parent empty다.

1. **P1-O3 다음 개발·시험:** 모든 current helper inventory/pair/capsule/tamper 수용을 연결한다.
   역사 profile을 조용히 확장하지 않고 exact 새 설치/소스·helper pair를 검증한다.
   actual original kubelet/effective route·두 architecture/CNI/NP·node-global fresh exact 영향/backup/rollback을 기존 pilot 보존과 대조한다.
   이번은 actual primary 활성화0·whole-route/실제 GPU/fence/반환/중앙 정산 수용 아님이다.
2. same-install actual GPU/독립 source/raw/head-ACK/current·철회/물리 반환→같은 사용자 LWS 비영 기존 중앙 usage/release·원장/Credit/claim·멀티노드다.
   source458 old455 자동 인수0·fixture/event/ACK/EOF/404/Pod/timeout을 fence/물리 반환/Unknown 해제 권위로 쓰지 않는다.
3. same P2 완전 offline/API·CLI·worker 사용자/권한/실패/복구→P3 지원 범위·운영/장애/restore/RPO/RTO/RC·최종 전체 회귀다.

이번 cluster/실행 host/제품·보존35DB/GPU/source/자격 접촉·변경0·새 /tmp PG parent empty·DB 시험0이다.
SQL/lock63·원본11/frozen45·old native66/원래 primary/중앙 회계/history/직전 private30 보존이다.
NET 추가 미답변/적용0·동일 승인 재질문/선택 기능/목표 축소 없음·첫 배포판 미완료다.

## v0.481 이력 — 공통 unary 연결, 장기 이벤트·실제 수용 잔여

[설계](../../design/runtime-kubelet-unary-v0481.md)/[검증](../../evidence/runtime-kubelet-unary-v0481-2026-10-09.json).
로컬 완료: 공통 unary9·exact stats2→원래 Go primary/same owner/query/Owned·GPCRID04다.
Status 양쪽 health AND·원래 stats/metrics/동일 소켓 descriptor·이미지 config-ID/유일 prefix·현재 권한/Owned·fallback0이다.
관련25파일 **853 수집/실행/통과**(신규94=정책65/연결29·단일 최종 source·638.79초·fail/error/skip0)다.
포함 Go race32(helper1)/86·신규1/9·2패키지·Python 수에 미가산·amd64/arm64 offline compile만이다.
전체514파일 **13,942 수집만/전수 실행0**·installed node pytest/DB 시험0·새 /tmp PG parent empty다.

1. **P1-O3 다음 개발·시험:** 장기 GetContainerEvents의 두 원래 feed·scoped scope/current다.
   순서/취소/EOF/양쪽 종료·철회/재시작·동시 unary Stop·장기 IPC/execution lock 점유0/fallback0을 시험한다.
   현재 events merge는 명시 거절·actual primary 활성화0·새 registry/source/회계0이다.
   모든 current helper inventory/pair/capsule/tamper→actual original kubelet/effective route·두 arch/CNI/NP다.
   node-global fresh exact 영향/backup/rollback·역사 계약 조용한 확장0·기존 pilot 보존을 대조한다.
2. same-install actual GPU/독립 source/raw/head-ACK/current·철회/물리 반환→같은 사용자 LWS 비영 기존 중앙 정산/claim·멀티노드다.
   source458 old455 자동 인수0·fixture/health/stats/metrics/ACK/404/Pod/timeout을 GPU/fence/Unknown 해제 권위로 쓰지 않는다.
3. same P2 완전 offline/API·CLI·worker 사용자/실패/복구→P3 운영/RPO/RTO/RC·최종 전체 회귀다.

이번 cluster/실행 host/제품·보존35DB/GPU/source/자격 접촉·변경0·새 /tmp PG parent empty·DB 시험0이다.
SQL/lock63·원본11/frozen45·old native66/원래 primary/중앙 회계/history/직전 private36 보존이다.
NET 추가 미답변/적용0·동일 승인 재질문/선택 기능/목표 축소 없음·첫 배포판 미완료다.

## v0.480 이력 — 공통 unary 목록 연결, Status/stats/events·actual 수용 잔여

[설계](../../design/runtime-kubelet-views-v0480.md)/[검증](../../evidence/runtime-kubelet-views-v0480-2026-10-09.json).
로컬 완료: ListPodSandbox/ListContainers/ListImages→원래 Go primary/same Python owner·기존 query/Owned·GPCRID03/same nonce다.
metadata 보류·ID/Pod/필터/이미지 충돌·late current/Owned review·교착/phase 유실 보정·partial/fallback/재연결0이다.
관련759/신규56·단일 최종 source 통과·포함 Go race31(helper1)/77·신규2/4 미가산·전체13,848 수집만이다.

1. **P1-O3 다음 개발·시험:** 공통 Status health·stats/metrics·장기 events의 원래 scope/current와 연결한다.
   protected image config-ID 필터/ImageStatus·shared-image 정책도 검증한다. 이번 이미지는 unfiltered 공통 ListImages 범위다.
   stream 순서/취소·양쪽 종료/철회·unary Stop과 경쟁/재시작·장기 lock 점유/fallback0을 시험한다.
   현재 unsupported merge는 FailedPrecondition·primary Status metadata는 scoped health 아님·actual primary 활성화0이다.
   모든 helper current release inventory/pair/capsule/tamper→actual kubelet/effective route·두 arch/CNI/NP다.
   node-global fresh 영향/backup/rollback·역사8-module contract 조용한 확장0·기존 pilot 보존이다.
2. same-install actual GPU/독립 source/raw/head-ACK/current·철회/물리 반환→같은 사용자 LWS 비영 기존 중앙 정산/claim·멀티노드다.
   source458 old455 자동 인수0·fixture/ACK/404/Pod/timeout/metadata/latch를 실행/fence/반환/Unknown 해제 권위로 쓰지 않는다.
3. same P2 full offline/API·CLI·worker 사용자/실패/복구→P3 운영/RPO/RTO/RC·전체 회귀다.

cluster/host/제품·보존35DB/GPU/source/자격 접촉0·새 /tmp PG parent empty·DB 시험0·SQL/lock/원본/동결/history/직전 private20 보존이다.
NET 추가 미답변/적용0·동일 승인 재질문/새 source/회계/선택 기능/목표 축소 없음·첫 배포판 미완료다.

## v0.479 이력 — 같은 owner 분할 IPC·primary FD 연결, 공통 view/actual 수용 잔여

[설계](../../design/runtime-kubelet-routed-v0479.md)/[검증](../../evidence/runtime-kubelet-routed-v0479-2026-10-09.json).
로컬 완료: Go 명시 whole mode/CLI v3·same Python owner→기존 scoped dispatch/원래 primary FD·16MiB framing이다.
관련703/신규46·단일 최종 source 통과·포함 Go race29(helper1)/73·신규4/12 미가산·전체13,792 수집만이다.

1. **P1-O3 다음 개발·시험:** 공통 Status/list/image/stats/events view·scope/중복·short-ID/공통 image 충돌이다.
   양쪽 실패/권한 철회·stream 순서/취소·경쟁/재시작·fallback0을 시험한다. 현재 merge는 FailedPrecondition·실제 primary 활성화0이다.
   새 mode helpers 모두 current release inventory/pair/capsule/tamper 검증·역사8-module contract 조용한 변경0이다.
   이후 actual kubelet incarnation/effective route·두 architecture/CNI/NP·node-global 현재 영향/backup/rollback이다.
2. same-install actual GPU/독립 source/raw/head-ACK/current·철회/물리 반환→같은 사용자 LWS 비영 기존 중앙 정산/claim·멀티노드다.
   source458 old455 자동 인수0·fixture/ACK/404/Pod/timeout/metadata/latch를 실행/fence/물리 반환/Unknown 해제 권위로 쓰지 않는다.
3. same P2 full offline/API·CLI·worker 사용자/실패/복구→P3 운영/RPO/RTO/RC·전체 회귀다.

기존 pilot/Unknown 보존·cluster/host/제품·보존35DB/GPU/source/자격 접촉0·새 /tmp PG parent empty·SQL/lock/원본/동결/history/직전 private21 보존이다.
NET 추가 미답변/적용0·동일 승인 재질문/새 source/회계/선택 기능/목표 축소 없음·첫 배포판 미완료다.

## v0.478 이력 — 원래 domain 분류/기존 scoped 연결, 전체 경로·actual GPU 정산 잔여

[설계](../../design/runtime-kubelet-domains-v0478.md)/[검증](../../evidence/runtime-kubelet-domains-v0478-2026-10-09.json).
로컬 완료: 원래 signed member/Unknown/응답 유실 ID→CRI35 domain 분류·동일 ingress→기존 scoped dispatch/Owned current 권한이다.
short ID/verified image prefix·AND 목록/primary 원문 보존·graph 경쟁/transport 유실·fallback0이다.
관련657/신규158·단일 최종 source 통과·포함 Go race25(helper1)/61 미가산·전체13,746 수집만·actual GPU/정산 아님이다.

1. **P1-O3 다음 개발·시험:** 기존 Go transport→같은 원래 Python owner 분류 IPC/일반16MiB bounded framing·primary FD lifecycle이다.
   공통 Status/list/image/stats/events view와 short-ID 충돌·ownership/권한 철회·실패/경쟁/재시작·fallback/재발행0을 검증한다.
   이번 main/IPC/startup primary 미연결·기존15 유지·새 registry/source/journal/권위/회계0·부분 primary 전환0이다.
   이후 current release pair/capsule/full input·actual kubelet/effective route·두 architecture/CNI/NP·node-global 현재 영향/backup/rollback이다.
2. same-install actual GPU/독립 source/raw/head-ACK/current·철회/물리 반환→같은 사용자 LWS 비영 기존 중앙 정산/claim·멀티노드다.
   source458 old455 자동 인수0·fixture/ACK/404/Pod/timeout/ID/metadata를 실행/fence/물리 반환 권위로 쓰지 않는다.
3. same P2 full offline/API·CLI·worker 사용자/실패/복구→P3 운영/RPO/RTO/RC·전체 회귀다.

보존35DB/제품DB/cluster/host 접촉0·새 /tmp PG parent empty·SQL/lock/원본/동결/native/history/직전 private31 보존이다.
독립 신규 설치 기준 승인 적용·기존 pilot/Unknown/목표 유지·NET 추가 미답변/적용0·동일 승인 재질문/선택 기능 없음·첫 배포판 미완료다.

## v0.477 이력 — whole primary 전송 완료, domain/startup·actual GPU 정산 잔여

[설계](../../design/runtime-primary-relay-v0477.md)/[검증](../../evidence/runtime-primary-relay-v0477-2026-10-09.json).
로컬 완료: 원래 FD/pidfd·기존 custody→CRI35/events/raw/status·빈 요청 retry 차단이다.
관련175/신규 Python3·포함 Go race25(helper1)/61·신규 Go10/41 미가산·전체13,588 수집만·actual route/GPU/정산 수용 아님이다.

1. **P1-O3 다음 개발·시험:** 공식 인증 frontend/startup의 primary FD custody/domain 선택→기존 scoped15/whole35다.
   현재 중앙 member/handler·원래 ID·Unknown/Owned·공통 조회/image/events를 분리·거절/철회/유실/owner loss의 primary 우회0을 시험한다.
   이번 main/startup/domain 미연결·새 authority/journal/회계0·기존15 유지·부분 primary 대체0이다.
   이후 current release/full request·실제 kubelet/effective route·두 architecture/CNI/NP·node-global 현재 영향/backup/rollback이다.
2. same-install actual GPU/독립 source/raw/head-ACK/current·철회/반환→같은 LWS 비영 기존 중앙 정산/claim·멀티노드다.
   source458 old455 자동 인수0·fixture/ACK/NotFound/Pod/timeout/metadata를 실행/fence/물리 권위로 쓰지 않는다.
3. same P2 full offline/API·CLI·worker 사용자/실패/복구→P3 운영/RPO/RTO/RC·전체 회귀다.

기존 pilot/DB/Unknown/source/PVC 보존·클러스터/host/DB/외부 network 접촉0·SQL/lock/원본/동결/history 보존이다.
NET 추가 미답변/적용0·동일 승인 재질문/목표 축소/선택 기능 없음·첫 배포판 미완료다.

## v0.476 이력 — 실제 버전 이미지 ID 보정, 전체 연결/actual GPU 정산 잔여

[설계](../../design/runtime-member-image-v0476.md)/[검증](../../evidence/runtime-member-image-v0476-2026-10-09.json).
완료: v1.35.5 source6 수집·CRI schema 동결 bytes 동일·중앙 참조/architecture와 검증된 archive config ID→기존 준비/원래 RPC다.
관련490/신규20·단일 최종 고정 source 통과·전체13,585 수집만·actual GPU/정산 수용 아님·코드 미재배포다.

1. **P1-O3 다음 구현·시험:** 원래 primary를 보존하는 전체 실제 연결 계약과 실패/경쟁/재시작 경로를 우선한다.
   current release pair/capsule/full request 제공·실제 kubelet incarnation/FD/effective scoped route·두 architecture/CNI/NP다.
   schema 교체는 필요 없음이 확인됐다. 부분15-method frontend를 primary로 대체하지 않는다.
   v475 당시 Pod30/42·기존 pilot/Longhorn/DB에 대한 node-global 구체 영향과 backup/rollback을 한정 후 승인 범위와 대조한다.
2. same-install actual GPU/source/raw/head-ACK/current·철회/물리 반환→같은 LWS 비영 기존 중앙 usage/release·원장/Credit/claim·멀티노드다.
   source458 old455 자동 인수0·fixture/ACK/이미지 ID/Pod/404/timeout을 실행/fence/반환 권위로 승격하지 않는다.
3. same-install P2 full offline/API·CLI·worker 사용자/실패/재시작/복구→P3 운영/RPO/RTO/RC·전체 회귀다.

보존35DB/제품DB·클러스터·host 접촉0·새 /tmp PG 종료/정리·SQL/lock/원본/동결/native/verifier/reader/history/직전 private36 보존이다.
NET 추가 미답변/적용0·동일 승인 재질문/새 회계/선택 기능/목표 축소 없음·첫 배포판 미완료다.

## v0.475 이력 — 중앙 승인/실제 Pod와 전체 요청 검토 완료, production 제공·route/GPU 잔여

[설계](../../design/runtime-member-requests-v0475.md)/[검증](../../evidence/runtime-member-requests-v0475-2026-10-09.json).
완료: 기존 중앙 pre-CID API/현재 graph/creator lease·bound Secret reader→최초 전체 CRI 의미 검토·공식 GPU 경로 필수 연결이다.
마지막 Pod snapshot/해석 뒤 현재성·exact quantity 필드/승인 resource keys·CPU legacy/full operator/native 경계 유지다.
관련550/신규81·단일 최종 source 통과(600.29초)·전체13,565 수집만·actual server-dry-run CPU1000m→1·실제 생성/GPU0이다.
actual RO 새 설치6 Ready·scoped class 없음·primary 기존 containerd·actual kubelet1.35.5와 참조1.34.1/동결 descriptor 구분이다.

1. **P1-O3 바로 다음 개발·시험:** 같은 current release pair/capsule·production full packet 제공과 실제 kubelet incarnation/상속 FD를 연결한다.
   effective scoped handler/route·두 architecture 실제 node/CNI/NP다. 이번 deny-only 비교기는 production packet compiler/actual 실행 수용이 아니다.
   node-global 잠재 영향은 당시 workstation1 30/spark42 Pod·백업/rollback 미준비다. 기존 pilot 보존과 대조 후 영향/롤백을 한정한다.
   부분15-method frontend를 primary로 대체하지 않는다. namespace 분리를 node/Longhorn/DB 격리로 추정하지 않는다.
2. same-install actual GPU/source/raw/head-ACK/current·철회/물리 반환→같은 LWS 비영 기존 중앙 usage/release·원장/Credit/claim·멀티노드다.
   source458 old455 binding 자동 인수0·fixture/ACK/Pod/404/timeout을 권위로 승격하거나 Unknown/Credit/slot을 해제하지 않는다.
3. same-install P2 full offline/API·CLI·worker 사용자/실패/재시작/복구→P3 운영/RPO/RTO/RC·전체 회귀다.

새 /tmp PG 종료/정리·보존35DB/제품DB 연결0·SQL/lock/원본/동결/native/reader/history/직전 private31 보존이다.
NET_ADMIN/NET_RAW 추가 미답변/적용0·동일 기존 승인 재질문/새 회계/선택 기능/목표 축소 없음·첫 배포판 미완료다.

## v0.474 이력 — Go 요청 순서 호환 완료, 실제 전체 member 입력/route·GPU 정산 잔여

[설계](../../design/runtime-cri-request-order-v0474.md)/[검증](../../evidence/runtime-cri-request-order-v0474-2026-10-09.json).
완료: 고정 Go codec의 field/map 순서만 canonical copy로 보정·전체 승인 입력 비교·최초 수신 raw/기존 tuple 보존이다.
중복/unknown/nonminimal·repeated 순서 변경/의미 변조 거절·경쟁32/같은 owner worker 재시작/철회/유실 재실행0이다.
관련581 고유 수용=main580pass/기존 stale시험1fail→baseline pure body 재현/정확한1시험1pass·**단일581-green 아님**이다.
제품/신규63시험 동일·전체13,484 수집만/전수 실행0·클러스터 접촉0·새 소스 미재배포·actual GPU/정산 수용 아님이다.

1. **P1-O3 바로 다음 개발·시험:** actual 사전 Pod/member를 기존 graph/중앙 program·자원과 전체 CRI 입력에 연결한다.
   current release pair/capsule·실제 명시 kubelet incarnation/FD·effective scoped handler/route·두 architecture/CNI/NP다.
   부분15-method frontend를 primary로 설치하지 않고 필요 node-global 변경의 영향/rollback을 한정한다.
2. source458 old455 binding 자동 인수0·same-install actual GPU/source/raw/head-ACK/current·철회/반환→
   같은 LWS 비영 기존 중앙 usage/release·원장/Credit/claim·멀티노드다. fixture/ACK/Pod/404를 권위로 쓰지 않는다.
3. same-install P2 full offline/API·CLI·worker 사용자/실패/복구→P3 운영/RPO/RTO/RC·전체 회귀다.

NET_ADMIN/NET_RAW 추가 미답변/적용0·동일 승인 재질문 없음·기존 pilot/Unknown/source437/458/S1/PVC·보존35DB·SQL/lock/
원본/동결/native/reader/history/직전 private23 보존·새 provider/회계/선택 기능/목표 축소 없음·첫 배포판 미완료다.

## v0.473 이력 — FD 마련 경로와 actual kubelet 크기 보정 완료, actual member/route 잔여

[설계](../../design/runtime-kubelet-resources-v0473.md)/[검증](../../evidence/runtime-kubelet-resources-v0473-2026-10-09.json).
완료: 기존 CLI startup v2의 명시 원래 incarnation/private listener FD→기존 v1 실행기·현재 custody/경쟁/부분/재시작 거절이다.
actual kubelet84,279,520-byte ELF의64MiB metadata 불호환 발견·고정 kernel128MiB·source64MiB 보존이다.
관련368 수집/실행/통과(신규47 포함·단일 실행·fail/error/skip0·146.97초)·전체13,421 수집만/전수 실행0이다.
native/source/permission 양성은 TEST·실제 host RO exec1/handler scoped 없음·새 소스 미재배포/actual native GPU 수용 아님이다.

1. **P1-O3 바로 다음 개발·시험:** current release/actual 사전 Pod/member wire·명시 실제 kubelet incarnation/FD를 연결한다.
   effective scoped handler/route·두 architecture 실제 node·CNI/NP·부분15-method primary/전역 RKE2 변경의 영향/rollback 한정이다.
   새 socket/path/size SHA/Ready/fixture가 실제 current/source/native/physical/fence 권위가 되지 않는다.
2. source458 기존455 binding 자동 인수0·same-install actual GPU/source/raw/head-ACK/current→같은 LWS 비영 기존 중앙 정산/claim·멀티노드다.
   NET_ADMIN/NET_RAW 추가 미답변/적용0·Unknown/예약/Credit/slot 강제 해제 없음이다.
3. same-install P2 full offline/API·CLI·worker 사용자/실패/복구→P3 운영/RPO/RTO/RC·전체 회귀다.

기존 pilot/Unknown/source437/S1/PVC·보존35DB·SQL/lock/원본/동결/native/history/직전 private71 보존·첫 배포판 미완료다.

## v0.472 이력 — 새 frontend capsule actual node 설치 수용, actual member/FD·handler 잔여

[설계](../../design/runtime-kubelet-node-install-v0472.md)/[검증](../../evidence/runtime-kubelet-node-install-v0472-2026-10-09.json).
완료: 기존 pilot/old455를 보존한 새 v471 content prefix 실제 offline 설치·payload674/세 ELF/current8모듈 SHA다.
actual host Python3.12.3·7product/31dependency·fresh CLI 도움말27·actual node smoke·knownUID 임시 Pod/정책 정리다.
관련215 수집/실행/통과(단일 실행·fail/error/skip0·51.89초)·전체13,374 수집만/전수 실행0·installed node pytest0이다.
정확한 빈 host stage leaf는 보존·source35파일 SHA/원래 mount/parent inventory·이전 pilot과 source458 old455 binding 보존이다.
제품 image455/primary 기존 containerd·RuntimeClass Absent·실제 GPU/정산 수용은 잔여다.

1. **P1-O3 바로 다음 개발·시험:** 실제 사전 Pod/member wire·원래 inherited FD provision·현재 source/실행 binding이다.
   effective scoped handler/route·CNI/NP·두 architecture node 실제 실행을 검증한다. 새 설치물만으로 source 인수하지 않는다.
   부분15-method primary/전역 RKE2 전환0·node-global 영향/rollback 한정·기존 동일 승인 재질문 없음이다.
2. same-install actual GPU/source/raw/head-ACK/current·철회/반환→같은 LWS 비영 기존 중앙 정산/claim·멀티노드다.
   NET_ADMIN/NET_RAW 추가 미답변/적용0·artifact/Ready/Pod 삭제/404/fixture/ACK로 물리/정산 권위를 추정하지 않는다.
3. same-install P2 full offline/API·CLI·worker 사용자/실패/복구→P3 운영/RPO/RTO/RC·전체 회귀다.

제품/scripts/tests·SQL/lock/원본/동결/native/history/직전 private49·보존35DB/Unknown/source437/S1/PVC 보존·첫 배포판 미완료다.

## v0.471 이력 — 같은 release frontend 설치물 구현, actual member/FD·handler 수용 잔여

[설계](../../design/runtime-kubelet-artifacts-v0471.md)/[검증](../../evidence/runtime-kubelet-artifacts-v0471-2026-10-09.json).
완료: 기존 builder/capsule/installer에 same creator overlay 세 ELF·native/Python/current wheels pin·v5/ELF architecture·불변 staging이다.
amd64/arm64 총6 ELF 실제 offline 빌드·실제 amd64 pair launcher 시험·current payload674/7wheel·31dependency·fresh CLI 도움말27이다.
관련215 수집/실행/통과(신규32 포함·단일 최종 실행·fail/error/skip0·50.23초)·전체13,374는 수집만/전수 실행0이다.
actual RO의 새 API/worker4 Ready·primary는 기존 containerd·정확한 scoped class Absent·host/GPU 수용 아님이다.

1. **P1-O3 바로 다음 개발·시험:** 실제 사전 Pod/member wire·원래 inherited FD provision을 연결한다.
   effective scoped kubelet handler/route·CNI/NP·두 architecture 실제 node 실행을 현재 UID/boot/권한/TTL로 대조한다.
   부분15-method primary 설치/전역 RKE2 전환0·정확한 node-global 영향/rollback 한정·기존 동일 승인 재질문 없음이다.
2. **실제 연결:** same-install GPU/source/raw/head-ACK/current·철회/반환→같은 LWS 비영 기존 중앙 정산/claim·멀티노드다.
   NET_ADMIN/NET_RAW 추가 미답변/적용0·artifact SHA/Ready/Pod 종료/404/fixture/ACK로 물리/정산 권위를 추정하지 않는다.
3. **같은 신규 설치 P2→P3:** 완전 offline/API·CLI·worker 사용자/실패/복구→RPO/RTO/운영/RC·전체 회귀다.

기존 pilot/Unknown/source437/S1/PVC·보존35DB·SQL/lock/원본/동결/native/역사 원문 보존·선택 기능/목표 축소 없음이다.

## v0.470 이력 — 공식 상속 launcher 구현, actual member/FD provision 수용 잔여

[설계](../../design/runtime-kubelet-launcher-v0470.md)/[검증](../../evidence/runtime-kubelet-launcher-v0470-2026-10-09.json).
완료: 기존 startup/runtime/execution prepare→원래 inherited kubelet/frontend ingress·private 현재 actor/FD/pin/ELF preflight다.
한 번의 sealed child·pidfd 먼저/EOF·caps E/P/I/A0/NNP1·기존 Owned current/IO drain·Unknown/회계 경계를 유지한다.
관련12파일483 수집/실행/통과(신규37 포함·단일 최종 실행·fail/error/skip0·301.05초)다.
전체495파일13,342 수집만/전수 실행0·actual 설치/GPU 수용0·PG/API/UoW 실행0·보존 및 static 통과다.

1. **P1-O3 바로 다음 개발·시험:** 독립 설치 실제 사전 Pod/member wire·상속 FD provision을 연결한다.
   effective scoped handler·같은 Python/Go 두 architecture artifact·CNI/NP를 현재 UID/boot/권한/TTL로 대조한다.
   공식 상속 launcher가 node primary/whole-CRI restart까지 수용됐다고 표시하지 않는다.
2. **실제 연결:** same-install actual GPU/source/raw/head-ACK/current·철회/반환→같은 LWS 비영 기존 중앙 정산/claim·멀티노드다.
   부분15-method primary/전역 RKE2 변경0·NET_ADMIN/NET_RAW 추가 미답변/적용0·동일 기존 승인 재질문 없음이다.
3. **같은 신규 설치 P2→P3:** 완전 offline/API·CLI·worker 사용자/실패/복구→RPO/RTO/운영/RC·전체 회귀다.

기존 pilot/Unknown/source437/S1/PVC·보존35DB·SQL/lock/원본/동결/native/역사 원문 보존·선택 기능/목표 축소 없음이다.

## v0.469 이력 — 원래 CRI 오류 경계 구현, actual member/launcher 연결 잔여

[설계](../../design/runtime-kubelet-outcome-v0469.md)/[검증](../../evidence/runtime-kubelet-outcome-v0469-2026-10-09.json).
완료: 같은 ingress/execution·기존 요청 계약·중앙 Owned 심사로 caller 오류/원래 전제조건/검증된 negative 권한/불확실성을 구분한다.
error-body/unknown protocol/nonce/현재 peer 검토·최초 native 유실 뒤 새 생성 차단·Unknown/기존 이력/회계 경계 유지다.
관련335 수집/실행/통과(신규25 포함·단일 최종 실행·fail/error/skip0·255.48초)·Go race15최상위(helper1)/20subcase 별도 통과다.
전체493파일13,305 수집만/전수 실행0·actual 설치/GPU 수용0·PG/API/UoW 실행0·보존 검사 및 static 통과다.

1. **P1-O3 바로 다음 개발·시험:** 사전 Pod/member actual wire·상속 launcher/caps/NNP를 연결한다.
   현재 primary/effective scoped handler·두 architecture artifact/CNI·NP·유실/부분 실패/경쟁/재시작을 시험한다.
   공식 원래 signed 복구/오류 코드가 whole-CRI/kubelet 수용인 것처럼 표시하지 않는다.
2. **실제 연결:** 같은 검증 Python/Go release 쌍·현재 UID/boot/권한/TTL·영향/롤백을 한정한다.
   부분15-method primary/전역 RKE2 변경0·NET_ADMIN/NET_RAW 추가 미답변/적용0·기존 동일 승인 재질문 없음이다.
3. **같은 신규 설치 P1→P2→P3:** 실제 GPU/source/raw/head-ACK/current·철회/반환→같은 LWS 비영 기존 중앙 정산/claim·멀티노드→
   완전 offline/API·CLI·worker 사용자/실패/복구→RPO/RTO/운영/RC·전체 회귀다.

기존 pilot/Unknown/source437/S1/PVC·보존35DB·SQL/lock/원본/동결/native/역사 원문 보존·선택 기능/목표 축소 없음이다.

## v0.468 이력 — 공식 원래 복구 명령 구현, CRI/실제 launcher 연결 잔여

[설계](../../design/runtime-host-owned-command-v0468.md)/[검증](../../evidence/runtime-host-owned-command-v0468-2026-10-09.json).
완료: 공식 inspect/check/cleanup-owned·private 입력/current actor/pidfd/credential custody·원래 signed origin/CAS·기존 공동 Owned 정리 재사용이다.
원래 PIN 목적지/경쟁 owner/출력 유실 Known replay·Unknown 미완료·새 admission/회계/journal/권위 없음이다.
관련5파일162 수집/실행/통과(신규23 포함·단일 최종 실행·fail/error/skip0·539.95초)·중간 결과 미가산이다.
전체492파일13,280은 수집만/전수 실행0·Ruff/format3/mypy2/descriptor 및 보존 검사 통과다.
실제 S1/signature/flocks/무해 ELF·Root/OS/BPF/현재 권한은 TEST·이번 PG/API/UoW 실행0·actual 재배포/클러스터/DB/GPU 수용0이다.

1. **P1-O3 바로 다음 구현·시험:** CRI 복구/오류 경계·사전 Pod/member actual wire·상속 launcher/caps/NNP를 연결한다.
   유실/부분 실패/경쟁/재시작을 시험·자동 host namespace 진입/전체 kubelet 복구를 이미 수용했다고 표시하지 않는다.
2. **실제 연결:** 현재 primary/effective scoped handler·두 architecture artifact/CNI·NP를 UID/boot/권한/TTL로 대조·영향/롤백을 한정한다.
   부분15-method primary/전역 RKE2 변경0·NET_ADMIN/NET_RAW 추가 미답변/적용0·기존 동일 승인 재질문 없음이다.
3. **같은 신규 설치 P1→P2→P3:** 실제 GPU/source/raw/head-ACK/current·철회/반환→같은 LWS 비영 기존 중앙 정산/claim·멀티노드→
   완전 offline/API·CLI·worker 사용자/실패/복구→RPO/RTO/운영/RC·전체 회귀다.

기존 pilot/Unknown/source437/S1/PVC·보존35DB·SQL/lock/원본/동결/native/역사 원문 보존·선택 기능/목표 축소 없음이다.

## v0.467 이력 — 원래 CPU/GPU 공동 복구 구현, 운영/CRI 실제 진입점 잔여

[설계](../../design/runtime-host-owned-v0467.md)/[검증](../../evidence/runtime-host-owned-v0467-2026-10-09.json).
완료: 같은 S1·원래 signed 참조/closed GPU graph·binding/group/generation/rank/Pod/boot·공동 flocks/현재 Owned 검토·GPU 앱 뒤 CPU 정리다.
별개 원래 실행 혼합/부분 실패·양쪽 ACK 유실/Unknown·경쟁/재시작 보존·새 accountant/journal/권위 없음이다.
관련5파일119 수집/실행/통과(신규23 포함·단일 실행·fail/error/skip0)·확장15pass/8deselect는 별도·전체13,257는 수집만이다.
새 /tmp PG 종료/임시 DB 제거·전용 parent empty·Ruff/format/mypy/고정 descriptor 통과다.
actual 설치/GPU·kubelet/전체 CRI 복구 수용 아님·기존 pilot 보존·독립 설치457·actual runtime 미재배포다.

1. **P1-O3 바로 다음 구현·시험:** 공동 Owned session을 승인된 원래 복구 운영 진입점/CRI 오류 경계로 연결한다.
   사전 고정 Pod/member actual wire·상속 launcher/caps/NNP·유실/부분 실패/경쟁·재시작을 시험한다.
   참조 없는 과거 설치 adopt/새 creator·incoming provider·Unknown 자동 retry 없음이다.
2. **실제 연결:** 확인된 primary와 scoped handler/effective runtime·두 architecture artifact/CNI·NP를 현재 UID/boot/권한/TTL로 대조·영향/롤백을 한정한다.
   부분15-method primary 설치/독립 namespace 승인으로 전역 RKE2 전환 추정 없음·NET_ADMIN/NET_RAW 추가 미답변/적용0·동일 기존 승인 재질문 없음이다.
3. **같은 신규 설치 P1→P2→P3:** 실제 GPU/source/raw/head-ACK/current·철회/반환→같은 LWS 비영 기존 중앙 정산/claim·멀티노드→
   완전 offline/API·CLI·worker 사용자/복구→RPO/RTO/운영/RC·전체 회귀다.

기존 pilot/Unknown/source437/S1/PVC·보존35DB·SQL/lock/원본/동결/역사 원문 보존·선택 기능/회계 중복·목표 축소 없음이다.

## v0.466 이력 — 원래 CPU 내구 참조/Owned 복구 완료, 같은 GPU graph 조합 잔여

[설계](../../design/runtime-sandbox-host-recovery-v0466.md)/[검증](../../evidence/runtime-sandbox-host-recovery-v0466-2026-10-09.json).
완료: deadline/native 전 original signed CPU 참조→기존 S1 CAS·실패/ACK 유실/legacy 비인수·원래 dispatch/installed/중앙 Owned 복구다.
죽은 생성 lease 재요구만 signed recovery-only에서 분리·현재 권한/불변 이력/Unknown 보존이다. CPU 복구를 전체 GPU owner 수용으로 표시하지 않는다.
신규47 pass·관련 고유557 수용(475pass+setup 오류82개의 정확한 재실행82pass; 단일557-green 아님)·전체13,234 수집만이다.
actual configz RO로 두 원래 Ready node primary `unix:///run/k3s/containerd/containerd.sock`/systemd를 확인·host/config/DB/GPU 변경0·재배포0이다.

1. **P1-O3 바로 다음 구현·시험:** 같은 S1의 CPU 원래 참조 복구와 기존 closed Owned GPU graph를 조합·
   원래 Pod/binding/group/generation/rank·공동 종료 순서·부분 실패/현재 권한 철회·경쟁/재시작을 시험한다.
   whole-owner·CRI 오류 응답·사전 Pod/member actual wire·상속 런처/caps/NNP를 연결한다. 참조 없는 과거 설치를 adopt하지 않는다.
2. **실제 연결:** 확인된 primary와 지원 scoped handler/effective containerd 설정·두 architecture artifact/CNI·NP를 대조한다.
   scope TTL/UID/boot/현재 권한·전역 영향/롤백을 한정·부분15-method 서버 primary 설치 없음이다.
   NET_ADMIN/NET_RAW 추가 미답변/적용0·이미 승인된 동일 hostPID/RO 범위는 재질문하지 않는다.
3. **같은 신규 설치 P1→P2→P3:** 실제 image/policy/placement/route/network→FIRST/native/독립 source→GPU raw/head-ACK/current·
   철회/반환→같은 LWS 비영 기존 중앙 정산/claim·멀티노드→완전 offline/전체 API·CLI·worker 사용자/복구→P3/RPO/RTO/RC·전체 회귀다.

기존 pilot/Unknown/source437/S1/PVC·보존35DB·SQL/lock/원본/동결/역사 원문 보존·회계 중복/timeout·SQL 우회/선택 기능/목표 축소 없음이다.

## v0.465 이력 — same-owner Owned 정리/상태 완료, whole-owner/actual 잔여

[설계](../../design/runtime-kubelet-owned-v0465.md)/[검증](../../evidence/runtime-kubelet-owned-v0465-2026-10-08.json).
완료: same-owner Stop/Remove4개·철회/failed/retiring 상태4개→original signed nodes/fresh 중앙 Owned·기존 native journals·retiring/new creation 차단이다.
신규64/관련406 pass·추가 중앙/복구/Owned3파일72 pass 별도·Go race14최상위(helper1)/13subcase·전체13,187 수집만·actual image/node455 미재배포다.

1. **P1-O3 바로 다음 구현·시험:** whole-owner signed 복구를 기존 Owned graph/handler로 연결·오류 응답 구분·사전 Pod/member actual wire와
   상속 런처/caps/NNP·유실/멱등/경쟁/재시작이다. 이번 same-owner cleanup으로 전체 owner 복구를 수용하지 않는다.
   완료한 생성/active 조회/Owned 정리를 다시 구현하거나 부분15-method server를 primary endpoint로 설치하지 않는다.
2. **실제 연결:** scope TTL/UID/boot/권한·현재 primary endpoint/effective 설정·두 architecture artifact/CNI·NP를 RO 대조·전역 영향/롤백을 한정한다.
   NET_ADMIN/NET_RAW 추가 미답변/적용0·동일 기존 승인 재질문 없음이다. 독립 namespace 승인을 전역 RKE2/runtime 전환으로 확대하지 않는다.
3. **같은 신규 설치 P1→P2→P3:** 실제 policy/image/argv/placement/route/network→FIRST/native/독립 source→GPU raw/head-ACK/current·철회/반환→
   같은 LWS 비영 중앙 정산/claim·멀티노드→완전 offline/전체 API·CLI·worker 사용자/실패·재시작→복구/RPO/RTO/운영/RC·전체 회귀다.

기존 pilot/Unknown/source437/S1/PVC 보존·SQL/timeout 우회·metadata 반복·선택 기능·목표 축소 없음이다. 첫 배포판 미완료다.

## v0.464 이력 — active original CRI 조회 완료, Owned/actual 잔여

[설계](../../design/runtime-kubelet-queries-v0464.md)/[검증](../../evidence/runtime-kubelet-queries-v0464-2026-10-08.json).
완료: 동일 owner/private daemon Version/Status/sandbox·container status/list/image8개·전후 current/socket pin·원래 ID/image 한정·캐시/자동 재전송0이다.
신규54/관련342 pass·Go race14최상위(helper1)/13subcase 별도·전체13,123 수집만·actual image/node455 미재배포다.

1. **P1-O3 바로 다음 구현·시험:** 기존 Owned 권한/journal으로 철회/failed/Unknown 상태·StopContainer/RemoveContainer/StopPodSandbox/RemovePodSandbox와
   whole-owner signed 복구/오류 응답을 연결한다. 유실·멱등·경쟁·재시작/foreign을 시험한다. 생성용 current gate로 정리를 막지 않는다.
   이번 active query/생성 단계를 다시 구현하거나 현재11-method 부분 server를 kubelet primary endpoint로 설치하지 않는다.
2. **실제 설치 연결:** 사전 Pod/member 실제 wire·원래 handles 상속 런처/caps/NNP·현재 primary endpoint/effective 설정/두 architecture artifact/CNI·NP를 대조한다.
   전역 전환은 기존 Pod 영향/롤백을 별도 한정·NET_ADMIN/NET_RAW 추가 미답변/적용0·동일 기존 승인 재질문 없음이다.
3. **같은 신규 설치 P1→P2→P3:** scope TTL/current policy/이미지/argv/placement/route/network→FIRST/native/독립 source→GPU raw/head-ACK/current·철회/반환→
   같은 사용자 LWS 비영 중앙 정산/claim·멀티노드→완전 offline/전체 API·CLI·worker 사용자/실패·재시작→복구/RPO/RTO/운영/RC·전체 회귀다.

기존 pilot/Unknown/source437/S1/PVC 보존·SQL/timeout 우회·완료한 설치/metadata 반복·선택 기능·목표 축소 없음이다. 첫 배포판 미완료다.

## v0.463 이력 — 인증 ingress·확정 metadata 완료, 전체 CRI/actual 잔여

[설계](../../design/runtime-kubelet-ingress-v0463.md)/[검증](../../evidence/runtime-kubelet-ingress-v0463-2026-10-08.json).
완료: 사전 고정 original kubelet pidfd/상속 listener→same creator3단계·확정 응답/current/Unknown·신호 관측 보정·신규50/관련288 pass다.
Go race14최상위(helper1)/13subcase 별도·전체13,069 수집만·actual image/node455 미재배포다.

1. **P1-O3 바로 다음 구현·시험:** same-owner CRI Version/Status/List/image/status·Owned Stop/Remove/복구·사전 Pod/member 실제 wire·상속 런처/caps/NNP다.
   실제 kubelet 신원 공급/재시작과 실행 source/native 권위는 분리한다. 첫 요청 enrollment/UID0 허용/미확정 RPC 재전송 없음이다.
   현재3-method server를 kubelet primary endpoint로 사용하지 않는다. 이미 완료한 stages/ingress를 다시 구현하지 않는다.
2. **실제 설치 연결:** 현재 primary endpoint/effective 설정·두 architecture artifact/CNI·NetworkPolicy를 RO 대조하고 영향/롤백을 한정한다.
   전역 RKE2/containerd/기존 Pod 영향 변경을 private prefix/독립 namespace 승인에서 추정하지 않는다. NET_ADMIN/NET_RAW 미답변·적용0이다.
3. **같은 신규 설치 P1→P2→P3:** scope TTL/current policy/이미지/argv/placement/route/network→FIRST/native/독립 source→GPU raw/head-ACK/current·철회/반환→
   같은 LWS 비영 중앙 정산/claim·멀티노드→전체 API/CLI/worker·offline 사용자/실패·재시작→복구/RPO/RTO/운영/RC·전체 회귀다.

기존 Unknown/source437/S1/PVC 보존·SQL/timeout 우회·완료한 설치/빈 metadata 반복·선택 기능 확대 없음이다. 첫 배포판 미완료다.

## v0.462 이력 — 원래 owner의 단계별 CRI 실행 연결

[설계](../../design/runtime-kubelet-stages-v0462.md)/[검증](../../evidence/runtime-kubelet-stages-v0462-2026-10-08.json).
완료: 기존 원래 조정기의 same-owner prepare→Run→Create→Start 연결·일괄 경로 재사용·신규50/관련359 pass다.
실제 kubelet CRI 진입점/전체 lifecycle/CNI·LWS GPU 수용은 미완료·전체13,019는 수집만이다.

1. **P1-O3 바로 다음 구현·시험:** 현재 kubelet 신원/사전 승인 Pod/member와 same-original creator 단계들을 연결한다.
   CRI 상태/조회·종료/Owned 복구·확정 응답 재조회와 유실 응답 Unknown을 처리한다. 첫 요청 enrollment/원래 pidfd gate 완화 없음이다.
2. **실제 설치 연결:** 좁은 RO 범위에서 primary endpoint/현재 설정/두 architecture artifact·클러스터 CNI/NP를 대조한다.
   전역 kubelet/runtime 전환은 기존 Pod에도 영향을 줄 수 있어 private prefix/독립 namespace 승인과 구분한다.
   NET_ADMIN/NET_RAW 추가 답변 미수신·적용0·기존 승인 재질문 없음이다.
3. **같은 신규 설치 actual P1→P2→P3:** current policy/실제 image/argv/placement/route/group-network·TTL 재검사→
   FIRST/pre-pin/source/native/GPU raw/head-ACK/current·철회/반환→같은 LWS 비영 중앙 정산/claim·멀티노드→
   전체 사용자/실패·재시작/offline→복구/RPO/RTO/운영/RC·최종 전체 회귀다.

기존 Unknown/source437/S1/PVC 보존·SQL/timeout 우회·완료한 설치/metadata 반복·선택 기능 추가 없음이다. 첫 배포판 미완료다.

## v0.461 이력 — named RuntimeClass route RBAC·실제 class Absent

[설계](../../design/runtime-route-class-read-v0461.md)/[검증](../../evidence/runtime-route-class-read-v0461-2026-10-08.json).
완료: 기존 renderer v2 class NAME=UID/get 한정·v1 바이트/별도 custody 이름·original cleanup/history/restart·신규31/관련99 pass다.
actual 두 node/helper 정상·정확한 class Absent·변경0이다. actual native/image/node455 유지·전체12,969는 수집만이다.

1. **P1-O3 바로 다음:** 실제 지원 class·두 노드 kubelet→원래 scoped native handler 경로와 installed artifact를 대조하고 구체 host 영향·기존 승인 범위를 한정한다.
   RuntimeClass 객체를 만들거나 private CRI routing을 성공시킨 것만으로 LWS/native/GPU를 수용하지 않는다. RKE2/global runtime/host network 변경 권한을 추정하지 않는다.
2. **사용자 연결·actual:** 새 scope의 actual image/argv/current policy/placement/route/group-network·실제 class UID/named SA GET을 공식 경로에 연결한다.
   추가 NET_ADMIN/NET_RAW는 답변 미수신·적용0이다. FIRST/pre-pin/v3/독립 source→GPU/raw/head-ACK/current/철회·부분/전체 반환→같은 LWS 비영 중앙 정산/claim·멀티노드다.
3. **same P2→P3:** 전체 사용자·거절/철회/경쟁·재시작·offline/복구→backup/restore/RPO/RTO/운영/RC·최종 전체 회귀다.

scope TTL/현재 권한을 다시 확인한다. 기존 Unknown/source437/S1 보존·새 source/SQL/timeout 우회·완료한 설치/metadata/빈 outbox 반복·선택 기능 추가 없음이다. 첫 배포판 미완료다.

## v0.460 이력 — FIRST 이전 CNI envelope 거절 구현·관련278

[설계](../../design/runtime-launch-envelope-v0460.md)/[검증](../../evidence/runtime-launch-envelope-v0460-2026-10-08.json).
완료: 기존 root/capability predicate→writable S1 이전 deny·original launch 재검사 유지·readonly/Owned/Unknown 경계 시험이다.
신규30/관련278 pass·전체12,938은 수집만·actual RO 신원 일치·image/node455 미재배포다. 실제 GPU/LWS 정산 수용은 아니다.

1. **다음 P1-O3 연결:** 새 scope의 실제 허용 image/argv/current policy/placement/route/group-network·Pod/member와 signed first/pre-CID creator/pre-pin/native v3·독립 source4를 연결한다.
   이전 source437/S1 adoption·단독 CRI routing을 LWS 실행/GPU 양성으로 표시하지 않는다. 이번460 installed bytes 검증도 필요하다.
2. **CNI 실제 수용:** 임시 Pod private netns의 NET_ADMIN/NET_RAW 추가 범위는 질문했으나 답변 미수신·적용0이다. 기존 세 capability 승인은 재질문하지 않는다.
   추가 범위 승인 시 current UID/boot/artifact/policy/egress를 확인하고 원래 daemon/CNI 기동·실패/재시작→actual GPU/원문/head-ACK/current·철회/부분·전체 반환을 시험한다.
3. **P1 종료→P2/P3:** 같은 사용자 LWS 비영 기존 중앙 정산/claim·두 노드 학습/추론/진척·ETA/중지/drain→같은 설치 전체 사용자/실패·복구→backup/restore/RPO/RTO/운영/RC·최종 전체 회귀다.

scope TTL12시간과 현재 권한을 재검사한다. Unknown/SQL/timeout 우회·완료한 설치/키/scope 반복·선택 기능 추가 없음이다. 첫 배포판 미완료다.

## v0.459 이력 — 새 scope 실제 수용·다음은 원래 native 실행 연결

[설계](../../design/runtime-independent-scope-v0459.md)/[검증](../../evidence/runtime-independent-scope-v0459-2026-10-08.json).
완료: 공식 scope plan/CAS/apply/owner11객체·Ready3/current replay·scopeworker pause/복구·실제 native 제한SA SSR/SSAR15개다. 관련65 pass·이번 제품/시험 변경0이다.
원래 source4 등록/빈 outbox와 이번 scope는 실제 GPU allocation/fence/물리 반환/비영 정산이 아니다. 기존 pilot/source437/Unknown 예약·hold1은 보존한다.

1. **P1-O3 바로 다음 개발·시험:** signed first host bootstrap/pre-CID 원래 creator/native pre-pin·v3를 신규 scope `64f17ede-d18e-42d5-9ec4-382f2f68e2fd`와 독립 source custody에 연결한다.
   최초 공급과 장애/Owned 복구를 분리하고 이전 S1/source437/owner를 adopt하지 않는다. actual source authority/원문/head-ACK/current·kernel/root/member failure/restart를 수용한다.
2. **같은 scope 사용자 P1:** 실제 multiarch 이미지/argv·허용 자원/저장소/current policy·placement/route/group network를 공식 API/CLI/worker로 구성한다.
   이번 private 진단 SA 토큰을 사용자 자격이나 worker transport에 재사용하지 않는다. actual GPU 철회·재시작/VMM/DMA/부분·전체 반환→같은 LWS 비영 기존 중앙 정산/normal claim CAS·두 노드 학습/추론/진척·ETA/중지/drain이다.
3. **same P2→P3:** 전체 사용자/거절·철회·실패/경쟁/재시작·offline 신규 host/복구→backup/restore/RPO/RTO/운영/RC·고정 전체 회귀다.

scope TTL은12시간이다. 현재 권한/TTL·원래 UID를 다시 확인하고 만료/Unknown을 새 ID나 임의 SQL로 우회하지 않는다.
완료한 설치·키 공급·scope 생성 반복/선택 기능 추가·과거 Unknown 복구를 새 설치 선행조건으로 회귀·근거 없는 날짜 약속 없음이다. 첫 배포판 미완료다.

## v0.458 이력 — 독립 source4 actual 완료·다음은 새 원래 실행 연결

[설계](../../design/runtime-independent-sources-v0458.md)/[검증](../../evidence/runtime-independent-sources-v0458-2026-10-08.json).
완료: 새 설치의 네 독립 material/register/exact replay/FIRST/current existing reopen·중앙 audit/멱등4·빈 outbox/원문0·UID 임시 자원 정리다.
기존 source437/Unknown/8자원 보존·관련348 수집/실행/통과·이번 제품/시험 변경0·전체/installed 실행0이다. 키 공급은 실제 authority/GPU/정산 수용과 다르다.

1. **P1-O3 바로 다음 개발·시험:** 새 설치의 실제 사용자 LWS와 허용 이미지/명령/자원/저장소·scope/policy/current 적격을 공식 admin/worker 경로로 구성한다.
   signed first bootstrap/pre-pin/원래 execution custody/native v3와 이번 독립 source를 연결한다. live old S1/source437을 adopt하지 않는다.
   실제 원문/head-ACK/재전송/current 검증→root/member/GPU 철회·재시작/VMM/DMA/부분·전체 반환→같은 LWS 비영 기존 중앙 정산/normal claim CAS다.
2. **P1 잔여:** 두 번째 노드 current 지원 profile/installed bytes·실제 다중 노드 학습/추론/결과·진척/ETA·중지/drain. TITAN RTX/Spark 지원을 검증하며 H200만을 요구하지 않는다.
3. **같은 설치 P2→P3:** 전체 공식 API/CLI/worker 사용자·실패/경쟁/재시작 여정→offline 신규 host/복구·backup/restore/RPO/RTO/운영/RC·고정 전체 회귀다.

완료한 설치/키 공급/빈 source 확인을 반복하지 않는다. 기존 Unknown 입력 부족은 새 설치 선행조건이 아니며 과거 예약·hold1은 보존한다.
새 native 양성 입력을 합성하거나 ACK/Pod 부재로 실제 반환을 추정하지 않는다. 첫 배포판 미완료·현재 날짜 확정 근거 없음이다.

## v0.457 이력 — 승인된 독립 신규 설치에서 P1-O3 재개

[설계](../../design/runtime-independent-install-v0457.md)/[검증](../../evidence/runtime-independent-install-v0457-2026-10-08.json).
기존 pilot을 보존한 독립 신규 설치 수용 기준 변경을 사용자에게 승인받고 실제 설치 기초를 완료했다.
새 DB/migrate-owner-bootstrap-check·API/worker3·TLS/installed SHA·운영자/사용자 gpuctl 인증 읽기까지 actual이다. 신규12/최종143 pass·전체12,908 수집만이다.
기존 Unknown/hold1/원문/8자원 보존·새 설치 Unknown0이다. 새 tenant를 기존 DB에 추가하거나 source437을 재등록/소급 증명하지 않았다.

1. **P1-O3 actual:** 새 설치의 원래 execution 신원/current 중앙 적격에 official pre-pin·독립 source 등록/원문/ACK를 연결한다. 이전 source/key/owner를 새 설치로 adopt하지 않는다.
   actual root/member 집행·NVML 철회/재시작/VMM/DMA/부분·전체 반환→사용자 LWS 비영 중앙 정산·normal claim CAS·멀티노드/진척/ETA/중지/drain을 수용한다.
2. **같은 새 설치 P2:** 완료한 기초 설치를 반복하지 말고 실제 API/CLI/worker의 사용자 프로그램 여정·허용 이미지/명령/자원/저장소·현재 권한/실패/경쟁/재시작을 수용한다.
   이미지 캐시 기반 offline 설치 증거는 외부망 차단한 완전 신규 호스트/복구 수용과 다르다. issuer는 시험용이고 제공자 독립 계약을 유지한다.
3. **같은 새 설치 P3:** 운영/장애/backup-restore/RPO/RTO/배포·고정 RC·최종 전체 회귀다. 실제 수용되지 않은 필수 범위를 TEST로 대체하지 않는다.

기존 Unknown 복구는 원래 적격 입력이 있을 때만 별도 정상 경로로 처리한다. 그 입력 부족을 새 설치의 선행조건으로 반복하지 않는다.
Unknown/Credit/slot 강제 해제·과거 복구 성공 주장·권한 경계 완화·선택 기능 추가·동일 승인 재질문 없이 첫 배포판은 미완료다.

## v0.456 이력 — P1-O3 입력 부족 판정·반복 배포 중지

[설계](../../design/runtime-original-unknown-gate-v0456.md)/[검증](../../evidence/runtime-original-unknown-gate-v0456-2026-10-08.json).
현재 노드/API·worker 정상이며 host 승인 부족이 아니다. 원래 CPU Unknown의 중앙 allocation/release/usage/provenance·정산은0이다.
Create Done/ApiAbsent/Cancel/deadline 경과라 batch recovery·미발행 환불·NewAdmission을 적용하지 않는다. current Credit RO guard409다.
기존 관련4 수집/실행/통과·새 /tmp PG/합성 LWS다. 코드/재배포0·전체/installed 실행0이며 직전12,896은 이전 전체 수집만이다.

1. **P1-O3 다음 입력:** 원래 실행의 보존 native/custody·signed 원문/provenance 확보 및 기존 중앙 검증/심사/정산의 실제 복구 시험.
   현재 중앙 입력만으로 정상 복구를 완료할 수 없다. 외부 원문이 전역적으로 없다고 단정하지도 않는다.
2. **입력 확보 뒤 actual P1:** current 적격→설치한 v3 pre-pin/독립 source/root-member·GPU 철회/재시작/VMM/DMA/부분·전체 반환→same LWS 비영 정산·claim·멀티노드/진척·ETA/중지/drain.
3. **same P2→P3:** 공식 offline TLS/분리 DB/migrate-owner-bootstrap-check/API·CLI·worker→운영/장애/복구/RC·최종 고정 회귀.

입력 없이 같은 배포/권한/부재 진단을 반복하지 않는다. 새 source의 소급 증명·Unknown/새 tenant/project 우회 없음이다.
대상/안전 경계/배포 수용 경로 변경은 별도 결정이 필요하다. 첫 배포판 미완료·동일 host 승인 재질문 없음이다.
별도 결정의 대안은 기존 pilot/Unknown을 보존한 독립 신규 설치의 최초 구성부터 실제 수용이다.
현재 실행 권한이나 기존 Credit 우회가 아니며, same-install 목표/새 DB·자격 목적지/영향 대조를 먼저 결정해야 한다.

## v0.455 이력 — 최신 same-target 배포 완료·actual P1-O3 다음

[설계](../../design/runtime-current-pilot-rollout-v0455.md)/[검증](../../evidence/runtime-current-pilot-rollout-v0455-2026-10-08.json).
actual API/worker image455·node455 제품454/663 payload/27 CLI를 공식 배포·CAS/멱등·TLS/해시·CPU smoke·UID 정리로 확인했다.
관련13파일 양쪽384 final pass·신규10·전체12,896 수집만이다. Unknown 예약/hold1·적격0·usage/ledger0 유지다.

1. **다음 필수 actual P1-O3:** 원래 CPU Unknown의 충분한 native/custody 증거·정상 복구/current 중앙 적격→설치한 v3 original pre-pin/독립 source·actual root/member/NVML 철회·재시작/VMM/DMA/부분·전체 반환.
2. **same 사용자 P1:** LWS 비영 기존 중앙 정산·normal claim actual E2E·멀티노드 학습/추론/진척·ETA/중지/drain.
3. **same P2→P3:** 공식 offline TLS/분리 DB/migrate→owner bootstrap→check/API·CLI·worker 여정→운영/장애/upgrade/backup-restore/RPO-RTO/RC·최종 고정 전체 회귀.

완료한 최신 배포/byte 설치/local claim·reader/O1/O2 반복·same 승인 재질문·Unknown/새 tenant/project 우회 없음이다. 첫 팀 배포판 미완료다.

## v0.454 이력 — local 정상 claim lifecycle 완료·actual P1 다음

[설계](../../design/runtime-gpu-claim-release-v0454.md)/[검증](../../evidence/runtime-gpu-claim-release-v0454-2026-10-08.json).
original Closed/독립 원문/current native·중앙 receipt를 기존 S1 intent/result·creator claim CAS에 연결했다. local 실패/경쟁/SQLite reopen·mTLS 시험이다.
새 consumer 양성은 TEST이며 actual authority/GPU/LWS/claim 수용은 아니다. 신규31·관련776의 양쪽 최종 실제 수는 검증 JSON·전체12,886은 수집만이다.

1. **다음 필수 actual P1-O3:** 공식 최신 same-target 배포/중앙 연결·원래 CPU Unknown의 충분한 native/custody 증거·정상 복구/current 적격→v3 original pre-pin/root/member·독립 source·NVML 철회/재시작/VMM/DMA/부분·전체 반환.
2. **same 사용자 P1:** LWS 비영 중앙 정산·이 정상 claim의 실제 수용·멀티노드 학습/추론/진척·ETA/중지/drain.
3. **same P2→P3:** 공식 offline TLS/split DB/migrate→owner bootstrap→check/API·CLI·worker 여정→운영/장애/upgrade/backup·restore/RPO-RTO/RC·고정 전체 회귀.

local453/454를 actual435/node452 제품451과 구분한다. local claim/reader/O1/O2 반복·새 tenant/project·임의 SQL/timeout Unknown 우회·동일 승인 재질문 없음이다. 첫 팀 배포판 미완료다.

## v0.453 이력 — 중앙 receipt reader 완료·정상 claim CAS 다음

[설계](../../design/runtime-settlement-receipt-v0453.md)/[검증](../../evidence/runtime-settlement-receipt-v0453-2026-10-08.json).
기존 bridge/회계 검증으로 원래 Approved/current source/두 allocation을 읽는 API·agent reader를 구현했다. receipt로 physical/native 권한을 승격하지 않는다.
신규86·관련21파일516 case의 최종 양쪽 결과는 검증 JSON이다. 전체12,855는 수집만이며 실제 pilot GPU/정산 수용이 아니다.

1. **다음 필수 P1-O3 local:** 같은 original Closed/retained fact/current custody·중앙 receipt→기존 S1/journal의 immutable intent/result·원래 claim CAS·멱등/응답 유실/경쟁/재시작 정상 lifecycle을 구현한다. 현재 claim 제거/이력은 미구현이다.
2. **actual P1:** 원래 CPU Unknown custody/native 증거·정상 복구/current 중앙 적격→v3 pre-pin/source provenance/root-member/NVML 철회·재시작/VMM/DMA/전체 반환·same LWS 비영 정산·멀티노드/진척/ETA/중지/drain.
3. **same P2→P3:** 공식 offline TLS/split DB/migrate→owner bootstrap→check/API·CLI·worker 여정→운영/장애/복구/RPO/RTO/RC·고정 전체 회귀.

이전 actual API/worker435·node452 제품451과 local453을 구분한다. 동일 승인 재질문·Unknown/새 tenant/project 우회·완료한 O1/O2/observer/byte 설치 반복 없음이다. 첫 팀 배포판 미완료다.

## v0.452 이력 — 최신 byte 설치 완료·원래 Unknown/actual v3 gate

[설계](../../design/runtime-offline-node-current-v0452.md)/[검증](../../evidence/runtime-offline-node-current-v0452-2026-10-08.json).
최신 공식 capsule의 실제 node 설치/659 payload/27 CLI/해시·기존 원문 보존/known UID 정리를 완료했다. GPU authority·반환/정산 수용은 아니다.
현재 같은 tenant의 Unknown 예약/hold1씩·적격 group0·usage/ledger0이며 두 노드/API는 정상이다.

1. **P1-O3 actual:** 원래 CPU Unknown custody/native 서명 이력·정상 복구 계약과 현재 중앙 적격 경로를 처리한다. SQL/timeout/새 tenant·project로 우회하지 않는다.
   설치한 v3의 원래 pre-pin 배치/독립 source provenance·root/member 집행·NVML 철회/재시작/VMM/DMA/부분/전체 반환을 수용한다.
2. **same 사용자 P1:** LWS 전체 allocation 반환·비영 중앙 정산·수용 receipt/CAS 정상 claim lifecycle·멀티노드/진척/ETA/중지/drain.
3. **same P2→P3:** offline TLS/분리 DB/migrate→DB-owner bootstrap→check/API·CLI·worker 여정→운영/장애/복구/RPO/RTO/RC·최종 전체 회귀.

이번 pytest 실행0·직전 같은 소스 각1,064 통과/전체12,769 수집만은 이전 회차다. 완료한 byte 설치/local observer/O1/O2를 반복하지 않는다.
동일 승인 재질문/NET 확대·보존35DB/Unknown 해제 우회 없음이다. 첫 배포판 미완료다.

## v0.451 이력 — local original observer 경계 완료·actual 공식 설치부터

[설계](../../design/runtime-gpu-observer-boundary-v0451.md)/[검증](../../evidence/runtime-gpu-observer-boundary-v0451-2026-10-08.json).
기존 공식 시작의 pre-pin SELF placement를 driver에 강제하고 session 외부 private FD/VMA·불확실 종료를 deny한다. 새 root 예외/observer/회계기 없음이다.
신규29·관련 source/새 prefix 각각1,064 수집/실행/통과·fail/error/skip0이다. 전체12,769은 수집만이다.
actual standalone SELF reader 성공은 공식 v3 root device 접근·독립 source 권위·GPU 반환 수용이 아니다.

1. **다음 필수 P1-O3 actual:** 공식 v3 pre-pin original 배치/current 중앙 적격·독립 source provenance·원래 root/member 집행을 실제로 수용한다.
   실제 NVML init/query/shutdown·철회/재시작/부분/종료 후 GPU contextless VMM/queued DMA/full-return을 검사한다. old root/부재/TEST/ACK를 새 권위로 adopt하지 않는다.
2. **same 사용자 P1:** LWS 모든 allocation 반환·기존 비영 중앙 정산·수용 receipt/CAS·불변 이력에 따른 정상 claim lifecycle·멀티노드/진척/ETA/중지/drain을 수용한다.
3. **same P2→P3:** 공식 offline TLS/분리 DB/migrate→DB-owner bootstrap→check/API·CLI·worker 사용자 여정→운영/장애/복구/RPO/RTO/RC·고정 RC 최종 전체 회귀다.

완료한 local observer/ALL capability·O1/O2를 반복하지 않는다. 동일 승인 재질문/NET 확대·보존35DB/Unknown 해제·새 tenant/project 우회 없음이다. 첫 팀 배포판 미완료다.

## v0.450 이력 — P1-O3 local driver/physical 원문·v3 배선

[설계](../../design/runtime-gpu-physical-fact-v0450.md)/[검증](../../evidence/runtime-gpu-physical-fact-v0450-2026-10-08.json).
기준 `275fc4e449c5d0bf9a23613269797ba755325de5`/개발450/schema062. original ALL/end/independent source→기존 journal/outbox/head/ACK/중앙 경로를 구현했다.
신규90·관련27파일 source/새 prefix 각각1,035 수집/실행/통과·fail/error/skip0이다. 전체12,740은 수집만이다.
실제 current pilot UID/boot/helper/API/exec metadata만 확인했다. 최신 actual rollout/physical authority/비영 정산은 미수용이다.

1. **다음 필수 P1-O3:** original observer의 root device 접근/수명을 kernel 정책과 current FD/VMA 계약에 연결한다. 현재 root program은 managed parent/명시 세 infrastructure만 허용하므로 경계 밖 creator의 NVML init/query는 거절될 수 있다.
   pin 후 creator 이동/adoption·root/name wildcard·임의 observer whitelist를 쓰지 않는다. 최소 원래 신원/권한·철회/PID·cgroup 재사용/재시작/부분·실패를 시험하고 승인된 범위와 영향 대조를 기록한다.
2. **actual P1:** 공식 v3 설치/current 중앙 적격·독립 source provenance→실제 root/member 집행·supported GPU contextless VMM/DMA/부분/종료/재시작→same 사용자 LWS 전체 반환·기존 비영 중앙 정산.
   중앙 수용 receipt/CAS/불변 이력에 따른 정상 claim lifecycle·멀티노드/진척/ETA/중지/drain까지 수용한다. source ACK로 claim/Unknown을 해제하지 않는다.
3. **same P2→P3:** offline TLS/분리 DB/migrate→DB-owner bootstrap→check/실제 API·CLI·worker 여정→운영/복구/RPO/RTO/RC·최종 전체 회귀다.

완료한 ALL capability probe·로컬 세 source 배선·O1/O2를 다시 구현하지 않는다. 첫 배포판 미완료·동일 승인 재질문/NET 확대/보존35DB·Unknown/새 tenant·project 우회 없음이다.

## v0.449 이력 — P1-O3 VMA 검사 연결·actual ALL capability

[설계](../../design/runtime-gpu-mappings-v0449.md)/[검증](../../evidence/runtime-gpu-mappings-v0449-2026-10-08.json).
기준 `0f069271695daf0d15c0e7120488f7ab0b2226fb`/개발449/schema062.
닫힌 GPU FD 뒤 VMA를 원래 admission/end에 연결했다. Linux `/proc/TID/map_files`의 rdev를 검사하고 실패/경쟁/초과는 deny한다.
실제 같은 TITAN RTX/driver610.43.02의 ALL mode3 조회가 동작했다. 최종 VMA82,844/incomplete0은 물리 반환이나 정산 수용이 아니다.
62 신규 case·고정1,352·관련17파일 source/새 prefix 각각667 수집/실행/통과·fail/error/skip0이다. 전체12,650은 수집만이며 최신 전체 회귀 실행0이다.
필수 다음은 concrete original library/boot/GPU UUID의 **ALL inventory→독립 physical-release issuer**다.
부분/unsupported/unreadable/driver 교체·원래 claim/종료 후 custody·현재 권한/경쟁/재시작·committed raw 재전송을 검증한다.
기존 signed journal/outbox/head/ACK와 중앙 usage/release·원장·Credit을 재사용한다. NVML 빈 목록/VMA 부재/관측자 종료로 positive를 만들지 않는다.
그다음 공식 trusted 설치/current 적격·실제 root/member enforcement→same LWS/GPU 반환/비영 정산·멀티노드→same P2→P3/RC다.
보존35DB·Unknown 해제/새 tenant 우회·NET 확대·동일 승인 재질문 없음이다. 완료한 FD 출처/인프라 호환성/VMA 경로/probe는 반복하지 않는다.

## v0.448 이력 — original GPU 인프라·kernel/FD 호환성 연결

[설계](../../design/runtime-gpu-infrastructure-v0448.md)/[검증](../../evidence/runtime-gpu-infrastructure-v0448-2026-10-08.json).
기준 `75e242ef5c9d8df7033934f7dd366e0a2e7f00f7`/개발448/schema062.
명시 original GPU 인프라를 trusted host 실행·kernel policy·admission/end FD census·기존 signed journal에 연결했다.
device plugin/DCGM/persistence의 같은 pidfd·cgroup/ELF FD, Pod/container/image/DaemonSet UID 또는 PID1 invocation을 대조한다.
원래 creator metadata slot CAS·I/O 전후 current 권한/신원·서비스 교체/철회/FD 이동/재시작 실패를 유지한다.
root/name/PID wildcard·자식/descendant·추가 minor·인프라 mknod 허용은 없다. generic shim64MiB/legacy policy는 보존했다.
kernel TGID/cgroup/rdev branch만으로 완전한 process 수명·driver 반환을 증명하지 않는다. 더 강한 신원 검사는 원래 held custody가 담당한다.
신규126(새 infrastructure113+기존 journal13)·고정1,350·관련41파일 source/새 prefix 각각 **1,984 수집/실행/통과**·fail/error/skip0이다.
원래7 Popen씩 terminal과 비중복 case ID를 대조했다. 7제품31의존성 offline wheel·TEST bridge이며 공식 P2 여정은 미수용이다.
Ruff/format1,186/mypy577·전체473파일 **12,588은 수집만**·최종 전체 회귀 실행0이다. 예비 실패/format 전 cohort는 합산하지 않는다.
실제 같은 workstation1/helper/boot/exec 권한과 세 관리 process·Pod/서비스 원래 신원을 재확인했다.
Linux6.8에서66 instructions 미부착 BPF load 성공→FD close다. managed parent 부재로 verifier 전용 TEST ancestor를 썼다.
actual kernel 임시 load1이며 완전한 read-only/커널 작업0은 아니다. root/member attach0·노드/서비스/자격/DB 변경0이다.
actual allocation/fence/deadline/물리 반환·LWS 비영 정산·공식 최신 배포는 미수용이다. 제품435/node436은 보존 이력이다.
SQL/lock63·원본11/동결45/native62/history·직전447 private31 보존·보존35DB 접촉0·Unknown/Credit/quota/slot 변경0이다.
다음 P1-O3는 공식 trusted installation/current 중앙 적격·실제 root/member enforcement와 독립 driver 모든 context/VMA·부분/종료 후 반환 생산자다.
이어 같은 actual LWS/GPU 전체 반환·비영 중앙 정산·멀티노드→같은 P2 offline TLS/split DB/migrate-owner-bootstrap-check/API·CLI·worker→P3 운영/복구/RC·최종 전체 회귀다.
완료한 compatibility/FD 출처/로컬 deadline·fence·committed raw 복구를 반복하지 않는다. 첫 배포판 미완료·같은 승인 재질문/NET 확대/SQL·timeout 해제/새 tenant 우회 없음이다.

P1-O1/O2 완료 경로를 다시 만들지 않는다. 이번 호환성 로컬 구현/actual verifier 검증은 완료됐지만 원래 managed parent/root 정책 실제 설치와 driver 반환 producer는 미완료다.
현재 중앙 적격·독립 실제 사실 없이 Unknown을 해제하거나 새 tenant/project를 만들어 검증을 우회하지 않는다.

## v0.447 이력 — actual GPU 인프라 FD 출처·필수 호환성 보정

[설계](../../design/runtime-gpu-system-holder-provenance-v0447.md)/[검증](../../evidence/runtime-gpu-system-holder-provenance-v0447-2026-10-08.json).
기준/제품 소스 `78035b655151ba7fc86ef82e82fee89ca235a029`/개발447/schema062·actual 제품435/node436은 보존 이력이다.
446 구현 뒤 같은 승인된 기존 workstation1/helper/RO host와 Kubernetes 선택 메타데이터를 읽었다. 신규 node exec2·서비스/정책/DB 변경0이다.
보호 FD 보유자3: NVIDIA device plugin·DCGM exporter·host `nvidia-persistenced`다. executable SHA/원래 start ticks/cgroup을 재대조했다.
앞2개는 current Pod UID→container ID/image digest→original DaemonSet UID, 뒤1개는 systemd MainPID/InvocationID/cgroup/active와 연결됐다.
task2,306·FD stat50,085·thread FD 참조386·race1·unreadable0이다. shared FD 중복이며 unique FD/GPU 작업386개가 아니다.
선별 NVIDIA VMA metadata0도 driver context/allocation/물리 반환 증명은 아니다. args/environ/FD 내용/Secret/DB는 열지 않았다.
현재 권한/노드 문제가 아니라 **정상 GPU 인프라와 전역 protected FD=0/root deny 계약의 호환성**을 실제로 식별했다.
현재 신원은 미래 trust/lifetime 권위가 아니다. PID/root/name whitelist·서비스 정지·root/member policy 완화·Unknown 변경은 하지 않았다.
필수 다음 P1-O3는 exact original 인프라 참여/현재 권한/lifetime·재시작/철회 실패 계약의 구현·시험, driver 모든 context/VMA·부분 반환 생산자다.
완료한 FD 출처 점검·deadline/fence 로컬 생산자·committed raw 복구를 반복하지 않는다. 공식 설치/중앙 적격→actual same LWS/GPU/전체 반환/비영 정산·멀티노드→P2/P3/RC다.
제품1,346 source hash 불변·447 신규 관련/전체 시험 실행0이다. 직전446 source/새 prefix 각각1,000 통과·전체12,462 수집만은 보존한 이전 시험이다.
447은 actual 증거/문서 증분이며 문서·OpenAPI·링크·원문 hash·비밀 미노출을 검증한다. SQL/lock63·원본11/동결45/native62/history·v446 private83 유지다.
host/resource/credential/권한/Unknown/Credit/quota/slot 변경·DB 접속/보존35DB 접촉·actual 배포/authority/물리 반환/정산 수용0·첫 배포판 미완료다.
동일 승인 범위 재질문/NET 확대·임의 whitelist/foreign kill·SQL/timeout·새 tenant/project 우회 없이 기존 중앙 회계/CAS/멱등/불변 이력/원자 감사 유지다.

1. **P1-O3 인프라 compatibility/독립 반환:** 아래 design의 exact current service/Pod/container/kernel original 신원으로 명시 참여 계약을 구현한다.
   start/PID/cgroup 재사용·Pod/container/DaemonSet/service invocation/image 변화·현재 권한 철회·부분 반환·race/restart 실패 시험을 묶는다.
   root/member program은 그 계약과 일치해야 하며 driver all-context/VMA/반환 사실은 독립 검증한다. 이름/UID0만으로 skip하지 않는다.
2. **same 실제 P1:** official trusted 최신 묶음 rollout/현재 중앙 적격→same LWS/GPU/모든 allocation 반환/비영 정산·멀티노드·진척/ETA/중지/drain이다.
3. **same P2→P3:** 완전 offline TLS/분리 DB/migrate→DB-owner bootstrap→check/실제 API·CLI·worker→배포/복구/운영/RPO/RTO/RC·최종 전체 회귀다.

## v0.446 이력 — original live launch-fence 사실·actual 읽기 전용 출처 점검

[설계](../../design/runtime-gpu-fence-fact-v0446.md)/[검증](../../evidence/runtime-gpu-fence-fact-v0446-2026-10-08.json).
기준 `eacbd75a436ca857852d91154a57d208b08c2429`/개발446/schema062·actual 제품435/node436은 보존 이력이다.
원래 Closed allocation·retained claim·root/member deny·PID1 deadline과 현재 protected FD census를 독립 source 원문에 연결했다.
deadline/fence 두 concrete class만 공유 private journal→기존 outbox/lookup-before-retry/ACK를 사용한다. generic provider/새 회계기 없음이다.
현재 권한/등록/ownership/descriptor/kernel을 native·remote I/O 뒤 다시 확인한다. safe census churn은 허용하고 마지막 새 census를 기록한다.
fence ID는 원래 allocation/generation/kernel의 안정적 digest이며 시각은 현재 관측이다. live 정상 Close·deadline 전만 fresh 발행한다.
committed raw 복구·same creator source 재열기는 새 census/시각/regrant 없이 동일 원문만 재전송한다. deadline 기존 계약은 유지한다.
신규36·고정1,346·관련23파일 source/새 offline prefix 각각 **1,000 수집/실행/통과**·fail/error/skip0이다.
원래4 Popen씩 terminal·551.208/516.378초·raw ID997/기존 import-time UUID3 정규화 후1,000 동일·차이 원문 보존이다.
7제품31의존성 offline wheel·제품 module385는 새 prefix다. TEST 의존성/scripts bridge이며 공식 P2 여정은 미수용이다.
Ruff/format1,182/mypy574·전체472파일 **12,462는 수집만**·최종 전체 회귀 실행0(관련1,000 별도)이다.
실제 로컬 signed SQLite/outbox/경쟁/fork/mTLS와 새 /tmp PG API ACK/철회를 시험했다. root PID1/GPU/kernel/BPF 양성은 TEST다.
actual scope/현재 두 노드·helper 신원/exec 권한을 읽기 전용 확인하고 기존 workstation1 helper에서 host 명령2개를 실행했다.
task2,308·FD stat50,427·보호 FD 참조386(195:286/238:100)이 선언 parent 밖에 있다. 스레드별 shared FD 중복이므로 작업/프로세스386개가 아니다.
race1·unreadable0·FD 내용/args/environ/Secret 미열람·driver context/VMA/holder 출처·서비스 수명은 미검증이다.
host/resource/credential/DB/Unknown/Credit/quota/slot 변경0·DB 접속/보존35DB 접촉0·actual 배포/authority/물리 반환/정산 수용0이다.
SQL/lock63·원본11/동결45/native62/history·v445 private82를 대조했다. actual 원래44/root mount/partial 자료도 보존한다.
다음 P1-O3 **실제 FD holder 출처·소유권/명시 trusted 서비스 수명**→physical-release 모든 context/VMA·부분 반환/종료 후 독립 사실·공식 설치/중앙 적격이다.
이어 공식 최신 rollout→same LWS/GPU/전체 반환/비영 중앙 정산·멀티노드→same P2/P3/RC·최종 전체 회귀다.
첫 배포판 미완료·현재 권한/CAS/멱등/불변 이력/원자 감사 유지·동일 host 승인 재질문/NET 확대·임의 whitelist/foreign kill·SQL/timeout·새 tenant 우회 없음이다.

다음 순서의 필수 티켓만 진행한다.

1. **P1-O3 실제 provenance→독립 physical-release:** 현재 보호 FD holder의 executable/cgroup/Pod UID·소유권과 trusted 서비스 참여/수명을 비밀 없이 읽기 전용 대조한다.
   이미 완료한 deadline/fence 로컬 원문 생산자나 committed Close raw 복구를 반복하지 않는다. actual root/member 설치·regrant 경계는 별도 수용이다.
   모든 allocation/context/VMA·부분 반환·deadline 후 독립 사실·current 권한/철회/경쟁/재시작을 시험하고 기존 중앙 release 심사에 연결한다.
2. **same 실제 사용자 수용:** 공식 최신 공유 release/CAS 설치·제품/node rollout/current UID/권한/영향→적격 same LWS/GPU·전체 반환·비영 정산·멀티노드/진척/ETA/중지/drain이다.
3. **same P2→P3:** 완전 offline TLS/분리 DB/migrate→DB-owner bootstrap→check/실제 API·CLI·worker→배포/복구/운영/RPO/RTO/RC·최종 전체 회귀다.

부재/읽기 실패/FD aggregate/ACK/TEST를 physical-return/fence로 승격하지 않는다. 과거 CPU Unknown과 새 GPU 권위를 분리한다.
FD 출처 확인 전 임의 whitelist/root policy 완화·외부 작업 중지·SQL/timeout 해제·새 tenant/project 우회는 하지 않는다.

## v0.445 이력 — original GPU deadline 사실·기존 독립 source

[설계](../../design/runtime-gpu-deadline-fact-v0445.md)/[검증](../../evidence/runtime-gpu-deadline-fact-v0445-2026-10-08.json).
기준 `bb65ab87c32c21a4a5cd7eb28f9dd21ad7d73dbb`/개발445/schema062·actual 제품435/node436은 보존 이력이다.
다른 source ID/principal/key의 기존 release source로 original root PID1/held GPU timer의 현재 deadline 사실을 발행한다.
현재 권한·등록·original boot/creator/claim/kernel/OS readback을 native/HTTP 뒤 다시 확인한다. 새 launch window와 구분하고 절대 deadline은 유지한다.
signed journal→기존 release outbox/lookup-before-retry/ACK다. committed raw 복구와 same creator source 재시작에는 새 deadline sample/시각이 없다.
fresh positive는 deadline 전의 원래 armed kernel만 지원한다. 종료된 kernel/whole-owner 유실·부재를 긍정 사실로 만들지 않는다.
신규39·고정1,342·관련20파일 source/새 offline prefix 각각 **875 수집/실행/통과**·fail/error/skip0이다.
원래4 Popen씩 terminal·460.227/472.124초·raw ID872/기존 import-time UUID3 정규화 후875 동일·원래 차이 보존이다.
7제품31의존성 offline wheel·제품 module382는 새 prefix다. TEST 의존성/scripts bridge이며 공식 P2 여정은 미수용이다.
Ruff/format1,178/mypy571·전체471파일 **12,426은 수집만**·최종 전체 회귀 실행0(관련875 별도)이다.
로컬 signed SQLite/outbox/경쟁/fork/mTLS와 새 /tmp PG의 실제 API ACK·등록 철회를 시험했다. root PID1/GPU/kernel/BPF 양성은 TEST다.
예비 fixture cleanup/API group FK/mTLS 호출을 교정했다. 원래 예비와 예비 source 고정 기록은 보존하고 최종 수에 합산하지 않는다.
actual cluster/host/resource/credential/DB 연결·변경0·Unknown/Credit/quota/slot 변경0·보존35DB 접촉0·445 actual 배포0이다.
SQL/lock63·원본11/동결45/native62/history·v444 private72를 대조했다. deadline ACK는 실제 fence/물리 반환/정산 수용이 아니다.
다음 P1-O3 original launch-fence/physical-release producer·종료 후 독립 사실·공식 설치 연결/중앙 적격→actual same LWS/GPU/전체 반환/비영 정산·멀티노드→P2/P3/RC다.
첫 배포판 미완료·기존 중앙 usage/release/원장/Credit 재사용·동일 host 승인 재질문/NET 확대·SQL/timeout·새 tenant/project 우회 없음이다.

다음 필수 작업은 완료한 armed deadline 생산자를 반복하지 않고 아래 순서로 진행한다.

1. **P1-O3:** original launch-fence/physical-return 출처·driver/전체 allocation census·부분 반환/current 등록/권한/race/restart를 구현·시험한다. 종료 후 독립 deadline 사실과 공식 trusted 설치 연결을 완결한다.
2. **실제 P1:** 공식 최신 제품/node rollout/current UID·권한·영향 확인 후 same 적격 LWS/GPU/전체 반환/기존 비영 정산·멀티노드 학습/추론·진척/ETA/중지/drain을 수용한다.
3. **P2→P3:** 같은 offline TLS/분리 DB/migrate-owner bootstrap-check/API·CLI·worker 여정→복구/운영/RPO/RTO/RC·최종 전체 회귀다.

이번 producer는 같은 target/session 전용 prefix다. shared outbox 자동 라우팅/whole-owner handle adoption을 수용했다고 표시하지 않는다.

## v0.444 이력 — owner 유실 뒤 committed Close 원문 복구

[설계](../../design/runtime-allocation-raw-recovery-v0444.md)/[검증](../../evidence/runtime-allocation-raw-recovery-v0444-2026-10-08.json).
기준 `df85abbf12935d5924393ea78abf5aaf5f672e2b`/개발444/schema062·actual 제품435/node436은 보존 이력이다.
원래 bootstrap/public key·exclusive noncreating lock으로 native journal을 읽기 전용 검증한다.
이미 committed된 Close 원문만 원래 source/outbox에 복사하고 기존 publisher/lookup-before-retry/ACK/중앙 회계를 재사용한다.
미커밋 Close·owner/handle 부재·deadline으로 종료나 반환을 만들지 않는다. claim/Unknown/Credit/quota/slot 유지다.
다음 순서의 필수 티켓만 진행한다.

1. **P1-O3 독립 fact producer/원래 중앙 적격:** launch-fence/deadline/physical-release 원문을 원래 source/custody와 연결한다.
   Close 자체가 미커밋이고 handles가 유실된 경우는 별도 독립 사실이 필요하다. 이번 raw replay를 양성 종료/반환으로 보지 않는다.
   실패·권한/owner/source 유실·race/restart·부분 반환/비영 중앙 정산 시험을 묶는다.
2. **same 실제 사용자 수용:** 공식 최신 제품/node rollout/current UID/권한/영향을 확인한 뒤 적격 same LWS/GPU·모든 allocation 반환·비영 정산·멀티노드/진척/ETA/중지/drain을 수용한다.
3. **same P2→P3:** offline TLS/분리 DB/migrate→owner bootstrap→check/API·CLI·worker→복구/운영/RPO/RTO/RC·최종 전체 회귀다.

완료한 committed Close 원문 복구를 다시 구현하지 않는다. 과거 CPU Unknown과 새 GPU 증거를 분리한다.
신규33·고정1,339·관련19파일 source/새 offline prefix 각각 **651 수집/실행/통과**·fail/error/skip0이다.
원래4 Popen씩 terminal·699.566/690.991초·raw ID648/기존 import-time UUID3 정규화 후651 동일·원래 차이를 보존한다.
7제품31의존성 offline wheel·제품 module374는 새 prefix다. TEST 의존성/scripts bridge이며 공식 P2 여정은 미수용이다.
Ruff/format1,175/mypy569·전체470파일 **12,387은 수집만**·최종 전체 회귀 실행0(관련651 별도)이다.
예비 JSON text/bytes·bootstrap inode 검사와 ACK 기대 오류를 보정했다. 원래 예비9 중8통과/1실패·보정 tail7통과는 최종 수에 합산하지 않는다.
actual cluster/host/resource/credential/DB 연결·변경0·보존35DB 접촉0·444 actual 배포0이다.
SQL/lock63·원본11/동결45/native62/history·v443 private72를 대조했다. 실제 GPU 반환/fence/정산 수용은 아니다.
다음 P1-O3 독립 launch-fence/deadline/physical-release producer/원래 중앙 적격→공식 rollout/same LWS·GPU·전체 반환·비영 정산·멀티노드→P2/P3/RC다.
첫 배포판 미완료·동일 승인 host 조합 재질문/NET 확대·SQL/timeout·새 tenant/project 우회 없음이다.

## v0.443 이력

[설계](../../design/runtime-gpu-allocation-retired-v0443.md)/[검증](../../evidence/runtime-gpu-allocation-retired-v0443-2026-10-08.json).
같은 creator가 원래 kernel handles를 유지한 deadline 후 종료/Close 재전송을 로컬 구현했다. 신규68 포함 관련 source/새 prefix 각각693 수집/실행/통과·전체12,354 수집만이다.
actual 연결/배포0·claim/Unknown/Credit 유지·실제 cgroup FD 호환성/driver 반환/fence 수용0이다. 완료한 retained pidfd 경로를 반복하지 않는다.

1. **P1-O3 original retained custody/독립 release producer:** whole-owner·handle 유실 뒤의 원래 signed custody/원문 복구를 분리하고
   lost kernel handle 재발견/adoption·부재를 positive로 삼지 않는다. 독립 launch-fence/deadline/physical-release 사실과 기존 중앙 심사를 연결한다.
   실패·경쟁·재시작·부분 반환·현재 권한/owner/source 상실을 시험한다. claim 해제/정산은 적격 독립 사실과 기존 중앙 원자 경로만 허용한다.
2. **same 실제 사용자 수용:** 최신 제품/node를 기존 공유 release/CAS/공식 설치로 배포하고 current UID/권한/영향을 확인한다.
   same 적격 LWS/GPU·모든 allocation 반환·기존 비영 정산·멀티노드 학습/추론·진척/ETA·중지/drain을 실제 수용한다.
3. **same P2→P3:** offline 분리 DB/migrate→owner bootstrap→check/API·CLI·worker→배포·복구/RPO/RTO/RC·최종 전체 회귀다.

과거 CPU Unknown 조사와 새 GPU 권위를 분리한다. 동일 승인 host 조합 재질문/NET 확대·SQL/timeout·새 tenant/project 우회 없음이다.
모든 과거 Unknown 강제 해제·선택 기능 추가로 첫 배포판 종료 조건을 바꾸지 않는다. 첫 배포판 미완료다.

## v0.442 이력

[설계](../../design/runtime-gpu-allocation-close-v0442.md)/[검증](../../evidence/runtime-gpu-allocation-close-v0442-2026-10-08.json).
original **live anchor 정상 종료** Close/재전송을 로컬 구현했다. 신규79 포함 관련 source/새 prefix 각각593 수집/실행/통과·전체12,286 수집만이다.
actual 연결/배포0·GPU claim 유지·독립 물리 반환/fence 수용0이다. 완료한 정상 Close를 다시 구현하지 않는다.

1. **P1-O3 original 종료 recovery/독립 release producer:** deadline에 anchor가 이미 중지된 경우와 whole-owner loss를
   retained original kernel/owner 이력으로 처리한다. cgroup/API 부재를 성공으로 보지 않는다. 독립 launch-fence/deadline/physical-release 사실과 claim 해제의 기존 중앙 심사를 연결한다.
   실패·경쟁·재시작·부분 반환·현재 권한/ownership 상실을 시험한다. 이번 live-anchor path가 이 복구를 이미 지원한다고 표시하지 않는다.
2. **same 실제 사용자 수용:** 최신 제품/node를 기존 공유 release/CAS/공식 설치로 배포하고 current UID/권한/영향을 확인한다.
   same 적격 LWS/GPU·모든 allocation 반환·기존 비영 정산·멀티노드 학습/추론·진척/ETA·중지/drain을 실제 수용한다.
3. **same P2→P3:** offline 분리 DB/migrate→owner bootstrap→check/API·CLI·worker→배포·복구/RPO/RTO/RC·최종 전체 회귀다.

과거 CPU Unknown 조사와 새 GPU 권위를 분리한다. 동일 승인 host 조합 재질문/NET 확대·SQL/timeout·새 tenant/project 우회 없음이다.
모든 과거 Unknown 강제 해제·선택 기능 추가로 첫 배포판 종료 조건을 바꾸지 않는다. 첫 배포판 미완료다.

## v0.441 이력

[설계](../../design/bounded-serving-metering-v0441.md)/[검증](../../evidence/bounded-serving-metering-v0441-2026-10-08.json).
현재 bounded compiler/중앙 metering의 자원 불일치를 재현·수정했다. 신규71 source/새 offline prefix 통과·관련 최종 원문은 검증이다.
전체12,207 수집만·441 실제 배포/권위/정산 수용0이다. 완료한 namespace 자원 계약 제안이나 이번 중앙 보정을 반복하지 않는다.

1. **P1-O3 original allocation Close/독립 release producer:** 원래 live custody·실제 grant의 종료 fact와 각 독립 launch-fence/deadline/physical-release 사실을 연결한다.
   device deny/Pod 종료/404/metadata/ACK는 Close/반환이 아니다. 응답 유실·재시작·current 권한/ownership·부분 반환 실패와 기존 중앙 심사를 시험한다.
2. **same 실제 사용자 수용:** 필요한 최신 제품/node 묶음을 기존 공유 release/CAS/공식 설치로 배포하고 current UID/권한/영향을 확인한다.
   적격 same 사용자 LWS/GPU·전체 allocation 반환·기존 중앙 비영 정산·멀티노드·진척/ETA·중지/drain을 실제로 수용한다.
3. **same P2→P3:** offline 분리 DB/migrate→owner bootstrap→check·실제 API/CLI/worker 사용자 여정→배포/복구/RPO/RTO/RC·최종 전체 회귀다.

원래 CPU Unknown의 보존6자료/34events는 node/container 신원이 없다. unissued/batch-only 복구에 부적격이다.
현재 apiserver args audit flag 없음은 과거 audit 부재 증명이 아니다. 원래 증거 조사는 별도이며 새 GPU 사실로 소급 수리하지 않는다.
모든 과거 Unknown 강제 해제를 종료 조건으로 삼지 않는다. Unknown/Credit/slot·SQL/timeout·새 tenant 우회 없음이다.
같은 승인 host 조합은 재질문하지 않는다. NET_ADMIN/NET_RAW 확대·선택 기능 추가 없이 첫 배포판 종료 조건을 따른다.

## v0.440 이력

[설계](../../design/runtime-gpu-allocation-observe-v0440.md)/[검증](../../evidence/runtime-gpu-allocation-observe-v0440-2026-10-08.json).
원래 GPU issuer의 live continuation·같은 mTLS/journal/outbox/head/ACK 연결과 관련 시험을 완료했다.
신규31·source/새 offline prefix 각각398 수집/실행/통과·전체12,136 수집만이다. actual GPU/반환/정산 수용은 아니다.
actual RO로 같은 tenant Unknown이 과거 **GPU0 CPU pilot**임을 원래 v243 이력과 대조했다.
동일 Pod1 Pending·Create/Delete Done·원래 권위 raw 없음은 미실행/반환 증거가 아니다. Unknown/Credit/slot을 유지한다.

1. **P1-O3 original CPU Unknown 복구 적격:** 원래 group/Pod UID·controller/dispatch 이력과 원래 node/container member·집행 증거를 대조한다.
   v243 보존 자료와 현재 중앙 심사를 연결해 가능한 공식 복구 조건을 확정한다. 새 GPU source/원문으로 과거 CPU를 소급 증명하지 않는다.
   현재 host/권한/영향은 실제 조사 전 확인한다. 관측 누락/404/Pending·SQL/timeout·새 tenant/project로 반환하거나 실행을 우회하지 않는다.
2. **P1-O3 original GPU 실행/독립 release:** 적격 same 실행의 원래 first/restore custody·관측/head/ACK를 연결하고,
   actual allocator Close·독립 launch-fence/deadline/physical-release issuer와 기존 중앙 심사를 검증한다.
   Close는 device-deny/Pod 종료로 자동 생성하지 않는다. 사용자 LWS 최초 실행·응답 유실·worker 재시작·drain을 수용한다.
3. **actual P1→same P2/P3:** 실제 GPU/전체 반환/기존 중앙 비영 정산·지원 멀티노드·진척/ETA
   →같은 offline 분리 DB/API·CLI·worker 공식 여정→배포·장애·복구/RPO/RTO·RC·최종 전체 회귀.

첫 배포판 미완료다. 완료한 material/FIRST·과거 자원 계약 수정 제안·같은 승인 질문을 반복하지 않는다.
NET_ADMIN/NET_RAW 확대·선택 기능 추가·Unknown 강제 해제는 없다. 과거 제안과 현재 미완료 티켓을 구분한다.

## v0.439 이력

[설계](../../design/runtime-release-source-v0439.md)/[검증](../../evidence/runtime-release-source-v0439-2026-10-08.json).
release existing-only/pin/current·공유 FIRST 엔진·운영 재열기/flush CLI 구현과 관련 시험을 완료했다.
신규186·source/새 offline prefix 각각581 수집/실행/통과·전체12,105는 수집만이다.
actual RO는 같은 tenant Unknown 노출1/eligible0·release source0·원래 key/source/S1/pin을 확인했다.
개발439는 actual 제품435/AMD capsule436에 배포하지 않았다. 독립 native/GPU/반환/정산 수용은 아직 없다.

1. **P1-O3 실제 독립 출처 연결:** 원래 issuer/key/binding·custody/집행과 해당 allocation의 사실을 공식 경로에 연결한다.
   source 등록/빈 FIRST/ACK를 독립 권위로 채택하지 않는다. 과거 Unknown/Gap은 원래 이력으로 조사/집행한다.
   실제 공급 시 현재 scope/권한/영향을 대조하고 기존 release material/FIRST 경로를 사용한다. SQL/timeout/새 tenant 우회는 없다.
2. **P1-O3 same 사용자 실행:** 원래 증거의 기존 중앙 심사와 같은 tenant 실행 적격을 확인한 뒤
   보존된 allocation source/key/FIRST로 signed first/restore custody→LWS 최초 실행·응답 유실·worker 재시작·drain을 수용한다.
3. **actual P1→same P2/P3:** GPU/whole-owner·독립 fence/전체 반환/중앙 비영 정산·지원 멀티노드·진척/ETA
   → 동일 offline 분리 DB/API·CLI·worker 공식 여정→배포·장애·복구/RPO/RTO·RC·최종 전체 회귀.

첫 배포판 미완료다. 완료한 existing-only/FIRST 구현·actual allocation 키 생성은 반복하지 않는다.
같은 승인 재질문·NET_ADMIN/NET_RAW 확대·선택 기능 추가는 없다.

## v0.438 이력

[설계](../../design/runtime-release-material-v0438.md)/[검증](../../evidence/runtime-release-material-v0438-2026-10-08.json).
release 키/token/고정 등록 요청 공급을 동일 material 엔진·원래 중앙 CAS/멱등·감사에 연결했다. metadata는 권위가 아니다.
신규135·관련 source/새 offline prefix 각각369 수집/실행/통과다. 전체11,919는 수집만이다.
actual Credit 집행1/tenant Unknown 노출1·시간/상태 eligible group0·release source0·custody 부재다.
새 admission·키/source/host/DB 변경 없이 원래 allocation FIRST와 S1/pin을 보존했다.

1. **P1-O3 독립 출처·원문 공급:** release의 existing-only loader/FIRST를 기존 ReleaseOutbox/relay/중앙 심사에 연결한다.
   실제 독립 issuer/key/binding·custody/집행을 확인한다. 등록 metadata·404/Pod 종료·빈 outbox는 fence/반환 권위가 아니다.
   과거 Unknown/Gap의 원래 이력을 독립 조사/집행한다. 새 source로 과거 allocation을 소급 생성하지 않는다.
2. **P1-O3 same 사용자 실행:** 적격 원래 증거와 중앙 심사·동일 tenant 실행 적격을 확인한 뒤
   보존된 allocation source/key/FIRST로 signed first/restore custody→LWS 최초 실행·응답 유실·worker 재시작·drain을 수용한다.
   Unknown/hold의 SQL/timeout 해제·새 tenant/project 우회는 없다. 현재 blocker를 해결했다고 주장하지 않는다.
3. **actual P1 GPU→same P2/P3:** whole-owner·독립 fence·전체 반환·기존 중앙 적격 비영 정산·지원 멀티노드·진척/ETA
   → offline 분리 DB/API/CLI/worker 여정→배포·장애·복구/RPO/RTO·RC·최종 전체 회귀.

첫 배포판 미완료·완료한 allocation source/키/FIRST 생성은 반복하지 않는다. 동일 승인 재질문·NET_ADMIN/NET_RAW 확대는 없다.

## v0.437 이력

[설계](../../design/runtime-allocation-first-pilot-v0437.md)/[검증](../../evidence/runtime-allocation-first-pilot-v0437-2026-10-08.json).
actual 공식 material 등록/FIRST는 완료했다. source1/등록1/멱등1/감사1·session0·retained/ACK0이다.
관련119 통과·전체11,784 수집만·이번 새 prefix 시험0이다. native/GPU/custody/정산은 미수용이다.
known UID 임시 Pod/정책 정리·내구 key/token/원문/CA·원래 네 S1/pin 보존·Unknown/hold1씩 유지다.

1. **P1-O3 actual signed custody와 사용자 실행:** 이미 공급한 source/key/pin/원문을 그대로 사용해
   signed first/restore custody를 원래 native/RPC/중앙에 대조하고 적격 사용자 LWS를 연결한다.
   최초 실행·응답 유실·worker 재시작·drain을 검증한다. 중앙 source 등록 ACK/빈 outbox는 native 권위가 아니다.
   과거 Unknown/Gap은 원래 신원/권위 이력으로 독립 조사/집행한다. SQL/timeout/새 tenant/project 우회는 없다.
2. **actual P1 GPU:** whole-owner·독립 fence·전체 반환·기존 중앙 적격 비영 정산·지원 멀티노드·진척/ETA·중지/drain.
3. **same P2→P3:** offline 분리 DB/API/CLI/worker 여정→배포·장애·복구/RPO/RTO·RC·최종 전체 회귀.

첫 배포판 미완료·완료한 source 생성/등록/FIRST를 반복하지 않는다. 동일 승인 재질문·NET_ADMIN/NET_RAW 확대는 없다.

## v0.436 이력

[설계](../../design/runtime-allocation-material-v0436.md)/[검증](../../evidence/runtime-allocation-material-v0436-2026-10-08.json).
내구 키/token/등록 원문 공급·기존 CAS/멱등 중앙 등록·FIRST 연결의 로컬 구현/시험을 완료했다.
source/새 offline prefix 각각207 통과·신규79·전체11,784 수집만이다.
실제 node capsule436의 모듈 hash/격리 CLI 조회와 UID 정리·S1/pin 보존은 수용했다.
actual 유효 source 등록/custody/GPU/정산은 미수용이다. source0·Unknown/hold1씩·eligible0을 유지한다.

1. **P1-O3 actual 원래 공급:** 같은 현재 node와 원래 실행/provider binding에 material 등록 template를 대조한다.
   새 실제 material의 기존 중앙 등록/응답 유실 동일 요청 재전송→FIRST→signed first/restore custody→적격 사용자 LWS를 검증한다.
   metadata/새 source로 과거 Unknown/Gap을 증명하지 않고 원래 신원/권위 이력은 독립 조사/집행한다.
   같은 current/native/RPC에서 최초 실행·worker 재시작·drain을 수용한다. SQL/timeout/새 tenant/project 우회는 없다.
2. **actual P1 GPU:** whole-owner·독립 fence·전체 반환·기존 중앙 적격 비영 정산·지원 멀티노드·진척/ETA·중지/drain.
3. **same P2→P3:** offline 분리 DB/API/CLI/worker 여정→배포·장애·복구/RPO/RTO·RC·최종 전체 회귀.

첫 배포판 미완료·완료한 내구 공급 구현/API 보정 배포를 반복하지 않는다. 동일 승인 재질문·NET_ADMIN/NET_RAW 확대는 없다.

## v0.435 이력

[설계](../../design/runtime-source-pilot-rollout-v0435.md)/[검증](../../evidence/runtime-source-pilot-rollout-v0435-2026-10-08.json).
API350 보정 배포는 완료됐다. same 제품4개 image435/Ready/restart0·Secret non-release/PVC 보존이다.
actual import/CPU smoke0·멱등 같은 UID·등록 GET2 미등록 자격401이다. 유효 source/custody/GPU/정산 수용은 아니다.
source/새 offline prefix 각각358 통과·신규3·전체11,705 수집만·원래 S1/history/pin 보존이다.
현재 중앙 allocation/release source0·runtime-custody 부재·Unknown 예약/hold1씩·eligible group0다.

1. **P1-O3 original 공급과 사용자 실행:** 원래 node-bound 등록/키·지속 자격을 공식 경로로 공급하고
   FIRST source→signed first/restore custody→same host/current central/native/RPC→적격 사용자 LWS를 검증한다.
   새 source로 과거 Unknown/Gap을 증명하지 않는다. Unknown 원래 신원·권위 이력은 독립 조사/집행으로 검증한다.
   최초 실행/응답 유실/worker 재시작/drain을 수용하며 SQL/timeout/새 tenant/project 우회는 없다.
2. **actual P1 GPU:** whole-owner 소실·독립 fence·전체 반환·기존 중앙 적격 비영 정산·지원 멀티노드·진척/ETA·중지/drain.
3. **same actual P2→P3:** 공식 offline 분리 DB/API/CLI/worker 여정→배포·장애·복구/RPO/RTO·RC·최종 전체 회귀.

첫 배포판 미완료·actual 제품435와 node capsule433/로컬 FIRST를 구분한다.
완료한 API350 보정 배포·동일 승인 질문을 반복하지 않는다. NET_ADMIN/NET_RAW 확대 해석은 없다.

## v0.434 이력

[설계](../../design/runtime-allocation-source-install-v0434.md)/[검증](../../evidence/runtime-allocation-source-install-v0434-2026-10-08.json).
FIRST 빈 source CLI·인증 공개 등록 GET을 기존 중앙 auth/키/outbox에 연결했다. loader는 existing-only다.
source/새 offline prefix 각각481/481·신규41·전체11,702 수집만·기존/부분 root·중앙 이력은 거절·보존한다.
actual RO는 custody 부재·API350 새 route 부재 확인이다. 새 source/GPU/정산·DB/rollout0이다.

1. **P1-O3 actual 배포·original 공급·사용자 실행:** 같은 API를 보정 배포하고 원래 등록/키/session을 공식 경로로 공급한다.
   정식 FIRST source CLI→원래 signed first/restore custody→same host/current central/native/RPC→사용자 LWS를 검증한다.
   최초 실행/응답 유실/worker 재시작/drain을 수용한다. metadata/Known 채우기·새 source로 과거 Gap/Unknown 증명·SQL 우회는 없다.
2. **actual P1 GPU:** whole-owner 소실·독립 fence·전체 반환·기존 중앙 적격 비영 정산·지원 멀티노드·진척/ETA·중지/drain.
3. **same actual P2→P3:** 공식 offline 분리 DB/API/CLI/worker 여정 → 배포·장애·복구/RPO/RTO·RC·최종 전체 회귀.

첫 배포판 미완료·API350/개발434/local FIRST와 actual 사용자 GPU 수용을 구분한다. 동일 승인은 재질문하지 않는다.

## v0.433 이력

[설계](../../design/runtime-execution-tls-v0433.md)/[검증](../../evidence/runtime-execution-tls-v0433-2026-10-08.json).
Rancher proxy/literal TLS 연결을 보정했다. source/운영자 분리·원래 TLS/현재 권한·중앙 회계는 유지한다.
source/새 offline 설치본 각각366/366·신규54·전체11,661은 수집만이다.
actual 새 설치본 Rancher 정상 GET5·잘못된 hostname/token 부재 거절, UID 정리·네 원래 S1/log/prefix 보존이다.
실제 source/custody/사용자 LWS/GPU/정산 수용은 아니다. 보존35/managed DB·새 daemon/source/S1 변경0이다.

1. **P1-O3 original 공급과 적격 사용자 실행:** 승인 범위의 원래 source 등록/키/session/내구 원문과 signed first/restore custody를 공식 경로로 준비한다.
   host custody 부재를 matching metadata/Known으로 채우거나 새 source로 과거 Gap/Unknown을 증명하지 않는다.
   같은 정식 host 환경·별도 운영자 자격·original RPC/native/central로 사용자 LWS 최초 실행/응답 유실/worker 재시작/drain을 검증한다.
2. **actual P1 GPU:** whole-owner 소실·독립 fence·전체 반환·기존 중앙 적격 비영 정산·지원 멀티노드·진척/ETA·중지/drain.
3. **same actual P2→P3:** 공식 offline 분리 DB/API/CLI/worker 여정 → 배포·장애·복구/RPO/RTO·RC·최종 전체 회귀.

첫 배포판 미완료·API350/개발433/읽기 전용 실제 TLS와 GPU 수용을 구분한다. 동일 승인은 재질문하지 않는다.

## v0.432 이력

[설계](../../design/runtime-host-environment-v0432.md)/[검증](../../evidence/runtime-host-environment-v0432-2026-10-08.json).
정식 host entry가 original cgroup view/TLS를 처리했다. actual 준비 응답/exit0·view 복원·Owned Exited0·새 Unknown false다.
token 부재에서도 원래 empty parent job done·복원, UID 정리 후 네 S1/log/prefix 보존을 확인했다.
source/새 offline 설치본 각각363/363·신규42·전체11,607은 수집만이다. GPU/사용자 LWS/정산 수용은 아니다.

1. **P1-O3 적격 사용자 실행 연결:** 같은 정식 host 환경에 original source/session·signed first/restore custody·user LWS를 연결한다.
   현재 권한·원래 active RPC/native/central 경로와 최초 기동/응답 유실/worker 재시작/drain을 검증한다.
   Known/Unknown/Gap·tenant/Credit은 보존한다. 죽은 owner/metadata adoption·fixture 권위·SQL 우회는 없다.
2. **actual P1 GPU:** whole-owner 소실·독립 fence·전체 반환·기존 중앙 적격 비영 정산·지원 멀티노드·진척/ETA·중지/drain.
3. **same actual P2→P3:** 공식 offline 분리 DB/API/CLI/worker 여정 → 배포·장애·복구/RPO/RTO·RC·최종 전체 회귀.

첫 배포판 미완료·API350/개발432/정식 metadata와 GPU 수용을 구분한다. 동일 host 승인은 재질문하지 않는다.

## v0.431 이력

[설계](../../design/runtime-canonical-bootstrap-v0431.md)/[검증](../../evidence/runtime-canonical-bootstrap-v0431-2026-10-08.json).
새 actual admission exact class 거절을 canonical module entry로 수정했다. 검사 완화나 owner 채택은 없다.
최종 source/새 offline 설치본 각각306/306·신규15·전체11,565는 수집만이다. 실제 metadata 준비 응답/CLI exit0·Owned Exited0이다.
서로 다른 원래 S13/parent job done을 보존하고 Pod/정책은 known UID로 정리했다. GPU/정산 수용은 아니다.

1. **P1-O3 정식 환경·적격 사용자 실행 연결:** 개인 driver 없이 host cgroup/TLS entrypoint 설치를 구현·검증한다.
   original source/session·signed first/restore custody·user LWS를 현재 권한과 중앙 경로로 연결한다.
   최초 기동/복구를 구분하고 Known/Unknown/Gap·tenant/Credit을 보존한다. 죽은 owner/metadata adoption·SQL 우회는 없다.
2. **actual P1 GPU:** whole-owner·독립 fence·전체 반환·기존 중앙 적격 비영 정산·지원 멀티노드·진척/ETA·중지/drain.
3. **same actual P2→P3:** 공식 offline 분리 DB/API/CLI/worker 여정 → 배포·장애·복구/RPO/RTO·RC·최종 전체 회귀.

첫 배포판 미완료·API350/개발431/metadata 기동과 GPU 수용을 구분한다. 동일 승인 범위는 재질문하지 않는다.

## v0.430 이력

[설계](../../design/runtime-node-parent-cleanup-v0430.md)/[검증](../../evidence/runtime-node-parent-cleanup-v0430-2026-10-08.json).

metadata-only exact empty parent 종료와 closed/redacted 기동 단계 진단을 기존 S1/job 엔진에 연결했다.
actual 원래 v429 S1의 parent StopUnit1·JobRemoved done·CLI exit0·새 S1 Unknown false다. GPU cleanup/중앙 회계는 그대로다.
최신632 payload/27 entrypoint/image를 새 leaf에 설치, 임시 Pod는 known UID로 정리하고 원문/이력/pin은 보존했다.
관련12파일 source/새7제품31의존성 prefix 각각372/372·신규44 양쪽 통과·전체11,550은 수집만·예비 실패 별도다.
새 owner/daemon/GPU/CNI/user LWS/비영 정산·DB/rollout0이다. 실제 GPU/사용자 여정 수용은 아니다.

1. **P1-O3 actual fresh bootstrap 단계 진단·정식 host cgroup/TLS 환경 계약:** 원래 known parent 종료/S1/history를 보존한다.
   새로 승인된 최초 설치 시도에서 닫힌 실제 실패 단계를 확인하고 정식 entrypoint 환경을 구현·실패/경쟁/재시작 검증한다.
   죽은 owner 재기동·현재 metadata 채택·가짜 Known/GPU 참조·새 source로 과거 Gap 증명·tenant/project/SQL 우회는 없다.
2. **actual P1 GPU:** 적격 original source/session·signed first/restore custody·user LWS → GPU/whole-owner 소실/
   독립 fence/전체 반환/기존 중앙 적격 비영 정산/지원 멀티노드·진척/ETA/중지/drain.
3. **same actual P2→P3:** 공식 offline API/CLI/worker·분리 DB 사용자 여정 → 배포/장애/복구/RPO/RTO·RC·최종 전체 회귀.

첫 배포판 미완료다. node capsule430/원래 parent control 종료와 API350·실제 GPU 반환을 구분한다.
동일 host 승인은 재질문하지 않으며 CNI NET_ADMIN/NET_RAW는 별도 승인과 대조한다.
v429 post-Known 구체 단계와 v419 최초 원인은 미확정이다.

## v0.429 이력

[설계](../../design/runtime-pilot-content-bootstrap-v0429.md)/[검증](../../evidence/runtime-pilot-content-bootstrap-v0429-2026-10-08.json).

capsule v4를 새 payload-addressed 고정 leaf에 한 번 설치했다. 기존/부분 설치·원래 history를 보존했다.
실제 parent/creator/daemon은 Known, 이후 current 거절·CLI exit1·Ready 미출력이다.
원래 daemon은 기존 Owned TERM에서 Exited0·새 S1 Unknown false, 구체 원인은 미확정이다.
Known parent와 S1/log/prefix는 보존, 임시 Pod/정책/private 자격만 known UID로 정리했다.
관련10파일 source/새7제품31의존성 prefix 각각401/401·신규26 양쪽 통과·전체11,506은 수집만이다.
631payload/module373·정적/보호/history 통과·예비 진단 보존·DB/rollout/GPU/user LWS/비영 정산0이다.

1. **P1-O3 post-Known/current 원인 확정과 metadata-only Owned 수명:** 원래 S1/head/log/parent를 보존한다.
   죽은 owner relaunch·metadata adoption은 하지 않는다. 정식 entrypoint의 cgroup/TLS 환경 계약을 구현·실패/경쟁/재시작 시험한다.
   GPU claims 없는 node-bootstrap parent/creator lifecycle은 같은 S1 engine에서 별도 계약으로 처리한다.
   가짜 GPU 참조·Known 채우기·live7/legacy8·새 tenant/project/SQL·임의 systemd cleanup으로 우회하지 않는다.
2. **actual P1 GPU:** 적격 원래 source/session·signed first/restore custody·user LWS → GPU/whole-owner 소실/
   독립 fence/전체 반환/기존 중앙 적격 비영 정산/지원 멀티노드·진척/ETA/중지/drain.
3. **same actual P2→P3:** 공식 offline API/CLI/worker·분리 DB 사용자 여정 → 배포/장애/복구/RPO/RTO·RC·최종 전체 회귀.

첫 배포판 미완료다. node capsule429의 Known/Owned abort와 API350·실제 GPU 수용을 구분한다.
동일 host 조합은 재질문하지 않고 CNI NET_ADMIN/NET_RAW는 이 승인에서 추정하지 않는다.
creator 부재·Pod 삭제·daemon exit/ACK는 fence/물리 반환/정산이 아니다. v419 최초 원인도 미확정이다.

## v0.428 이력

[설계](../../design/runtime-gpu-node-bootstrap-v0428.md)/[검증](../../evidence/runtime-gpu-node-bootstrap-v0428-2026-10-08.json).

node 초기 기동은 명시 bootstrap과 기존 S1 엔진으로 처리하고 legacy8/10 CREATE·닫힌 live7과 구분한다.
현재 TLS/subject/access/UID/boot·token FD·원래 전송 신원을 유지하고 생성 효과와 원래 응답·Owned 정리 조건을 분리했다.
기존 user LWS/source/head/signed custody·중앙/native 경계와 회계는 유지한다. 새 source/key·회계기·Unknown 우회는 없다.
관련21파일 source/새7제품31의존성 prefix 각각703/703·신규64 양쪽 통과·전체11,480은 수집만이다.
631payload/module385·정적/보호/history 통과·초기636 중605/22실패/9오류와 예비 진단 보존이다.
현재 두 node/API350와 host 실행물·bpffs pin을 RO 대조했고 최종 새 설치 제품의 실제 scope/TLS/권한 검사를 통과했다.
host RO exec5·resource/host mutation·host unit/daemon/GPU·제품 API/DB·rollout0이다. 실제 GPU 수용과는 다르다.

1. **P1-O3 actual node-bootstrap 최초 기동:** 같은 승인 pilot의 고정 소스 설치물·자격 목적지·원래 scope/pin을 연결한다.
   실제 HostIntent→SELF/PID1→daemon 시작·응답 유실·동일 시도 실패/복구·Owned 종료를 검증한다.
   source/custody 부재를 Known으로 채우거나 live7/legacy8·새 tenant/project/SQL로 기존 Unknown을 우회하지 않는다.
   새 설치 권한 철회가 이미 받은 원래 응답·Owned 정리를 막지 않는지 실제 확인한다.
2. **actual P1 GPU:** 적격 원래 source/session·signed first/restore custody·user 실행 → GPU/whole-owner 소실/
   독립 fence/전체 반환/기존 중앙 적격 비영 정산/지원 멀티노드 결과·진척/ETA·중지/drain.
3. **same actual P2→P3:** 공식 offline API/CLI/worker 사용자 여정·분리 DB → 배포/장애/복구/RPO/RTO·RC·최종 전체 회귀.

첫 배포판은 미완료다. 마지막 image350/capsule416·이번 scope 검증·actual GPU 수용은 다르다.
같은 host 조합은 재질문하지 않고 CNI NET_ADMIN/NET_RAW는 별도 기존 승인과 대조한다.

## v0.427 이력

[설계](../../design/runtime-gpu-host-execution-v0427.md)/[검증](../../evidence/runtime-gpu-host-execution-v0427-2026-10-08.json).

닫힌 execution/startup/명시 CLI에서 원래 source·별도 운영자 permission transport·same owner/lease/service/native와 세 원래 RPC를 연결했다.
Create 원문의 sandbox CID만 late 공급하며 중앙/native/CRI/mount·단일 시도·부분 보존·동일 worker restart·Owned cleanup을 유지한다.
관련22파일 source/새7제품31의존성 prefix 각각776/776·신규110 양쪽 통과·전체11,416은 수집만이다.
630payload/module387·정적/보호/history 통과·초기771 중770/help1 실패·타입/fixture/편집 진단은 별도 보존했다.
actual scope/subject/node UID·boot/API350는 RO 확인했고 mutation/host exec/GPU/제품 API/managed DB/rollout0이다.

1. **P1-O3 실제 운영 입력·기동 수용:** 같은 승인 pilot의 host/runtime/image/config, 별도 현재 운영자 token과
   원래 live source/S1/first custody를 명시 --serve-execution 설정에 대조·연결한다.
   source profile/원문·head 현재성, 실제 authority와 active original RPC, 부분 기동/응답 유실/같은 worker 재시작/drain을 검증한다.
   live7→legacy8 fixture Known 채우기·새 source/key/journal로 과거 Unknown 증명·tenant/project/SQL 우회는 하지 않는다.
   동일 host 조합은 재승인하지 않으며 CNI NET_ADMIN/NET_RAW를 별도 기존 승인과 대조하고 actual 효과 직전 scope/영향을 확인한다.
2. **actual P1 GPU:** 독립 allocation/fence·whole-owner 소실·전체 반환·기존 중앙 적격 비영 정산·지원 멀티노드 결과/진척/ETA/중지/drain.
3. **same actual P2→P3:** 공식 offline API/CLI/worker 사용자 여정·분리 DB → 배포/장애/복구/RPO/RTO·고정 RC·최종 전체 회귀.

첫 배포판은 미완료다. 마지막 image350/capsule416·v418 Unknown을 개발427/fresh 실행 수용과 구분한다.

## v0.426 이력

[설계](../../design/runtime-allocation-source-v0426.md)/[검증](../../evidence/runtime-allocation-source-v0426-2026-10-08.json).

닫힌 source 설정에서 기존 등록/키/SQLite/transport/session만 열어 같은 native head/bootstrap/publisher에 공급한다.
누락된 source/history/schema/scope를 만들거나 수리하지 않으며 원래 경로·원문/ACK·connection cap을 유지한다.
관련14파일 source/새7제품31의존성 prefix 각각418/418·신규62 양쪽 통과·전체11,306은 수집만이다.
629payload/module371·정적/보호/history 통과다. UUID parameter3 raw 차이·예비 fixture/cap/편집/helper 오류를 보존했다.
초기 양쪽417은 cap correction 전 결과이며 최종 수에 합산하지 않는다. 이번 실제 접촉/rollout/Unknown 변경0이다.

1. **P1-O3 전체 공식 기동 설정:** 원래 source loader/admission/S1·signed first/restore custody·독립 승인된
   late mount/mapping·same CNI를 기존 sandbox/GPU service와 원래 SandboxRPC→GPUCreateRPC→GPUStartRPC에 공급한다.
   GPU startup CLI는 metadata-only다. 같은 active RPC lease/원래 시도·FD·원문을 보존한다.
   잘못된/부분 설정·변경·경쟁·기동/응답 유실·worker 재시작·drain 실패를 함께 검증하고 actual current 환경/권한/영향을 별도 대조한다.
   fixture Known/live7→legacy8 gate 채우기·새 source/key/journal·tenant/project/SQL 우회는 하지 않는다.
2. **actual P1 GPU:** 독립 allocation/fence·daemon/whole-owner 소실·전체 반환·기존 중앙 적격 비영 정산·지원 멀티노드 결과/진척/ETA/중지/drain.
3. **same actual P2→P3:** 공식 offline API/CLI/worker 사용자 여정·분리 DB → 배포/장애/복구/RPO/RTO·고정 RC·최종 전체 회귀.

첫 배포판은 미완료다. 마지막 image350/capsule416과 개발426을 구분하며 동일 승인 host 조합은 다시 묻지 않는다.

## v0.425 이력

[설계](../../design/runtime-gpu-host-network-v0425.md)/[검증](../../evidence/runtime-gpu-host-network-v0425-2026-10-08.json).

같은 original sandbox CNI와 accepted GPU application graph의 CID/Pod/store hash를 연결해 경로를 late 공급한다.
held namespace FD·원래 preparation·current graph를 유지하며 OCI path를 승인으로 채택하거나 새 CNI를 생성하지 않는다.
관련15파일 source/새7제품31의존성 prefix 각각382/382·신규20 양쪽 통과·전체11,244는 수집만이다.
628payload/module365·정적/보호/history 통과다. 예비 setup 오류·타입 지적을 별도 보존했다.
이번 실제 접촉/rollout/Unknown 변경0이다. typed CNI 연결은 공식 GPU CLI·actual GPU 수용 완료가 아니다.

1. **P1-O3 공식 actual 기동 연결:** 원래 source/admission/S1·signed first/restore custody와 독립 승인된
   late mount/mapping 및 same CNI 선언을 닫힌 운영 설정에서 기존 service·canonical CNI/native OS에 공급한다.
   GPU startup CLI는 metadata-only다. node 초기 metadata와 적격 user LWS 조건을 분리한다.
   live7→legacy8 Known·gate 채우기·새 key/journal·tenant/project/SQL 우회는 하지 않는다.
   source/원문/ACK 현재성·잘못된 설정/입력 변경/경쟁/기동 유실/worker 재시작을 관련 시험하고 actual 환경을 별도 대조한다.
2. **actual P1 GPU:** daemon/whole-owner 소실·독립 집행·전체 반환·기존 중앙 적격 비영 정산·지원 멀티노드 결과/진척/ETA/중지/drain.
3. **same actual P2→P3:** 공식 offline API/CLI/worker 사용자 여정·분리 DB → 배포/장애/복구/RPO/RTO·고정 RC·최종 전체 회귀.

첫 배포판은 미완료다. 마지막 image350/capsule416과 개발425를 구분하며 동일 승인 host 조합은 다시 묻지 않는다.

## v0.424 이력

[설계](../../design/runtime-gpu-host-oci-v0424.md)/[검증](../../evidence/runtime-gpu-host-oci-v0424-2026-10-08.json).

원래 shim 수신 전 최종 OCI hash를 요구하던 입력을 정확한 managed GPU creation/plan lease에서 지연 확정한다.
같은 원문 descriptor/target·기존 의미적 승인·active RPC plan bind/head/first claim/signed custody를 재사용한다.
명시 hash 불일치·권한/경로 변경·경쟁·claim 유실은 원래 시도/bytes를 보존하며 거절한다. mount/netns 자동 승인은 없다.
관련11파일 source/새7제품31의존성 prefix 각각341/341·신규21 양쪽 통과·전체11,224는 수집만이다.
628payload/module374·정적/보호/history 통과다. 예비20통과/plan4회 실패/교정1통과를 최종 수에 합산하지 않는다.
이번 실제 접촉/rollout/Unknown 변경0이다. 수신 hash 연결은 공식 GPU CLI·actual GPU 수용 완료가 아니다.

1. **P1-O3 공식 actual 기동 연결:** 원래 source/admission/S1·signed first/restore custody와 독립 승인된
   late mount/netns/mapping을 닫힌 운영 설정에서 기존 service·canonical CNI/native OS에 공급한다.
   GPU startup CLI는 metadata-only다. node 초기 metadata와 적격 user LWS 조건을 분리한다.
   live7→legacy8 Known·gate 채우기·새 key/journal·tenant/project/SQL 우회는 하지 않는다.
2. **actual P1 GPU:** daemon/whole-owner 소실·독립 집행·전체 반환·기존 중앙 적격 비영 정산·지원 멀티노드 결과/진척/ETA/중지/drain.
3. **same actual P2→P3:** 공식 offline API/CLI/worker 사용자 여정·분리 DB → 배포/장애/복구/RPO/RTO·고정 RC·최종 전체 회귀.

첫 배포판은 미완료다. 마지막 image350/capsule416과 개발424를 구분하며 동일 승인 host 조합은 다시 묻지 않는다.

## v0.423 이력

[설계](../../design/runtime-gpu-host-head-v0423.md)/[검증](../../evidence/runtime-gpu-host-head-v0423-2026-10-08.json).

CID 이전의 원래 outbox/transport·registration/session/max_age/clock 선언을 같은 final bundle의 기존 head reader에 연결했다.
same native inputs/lease의 첫 시도를 보존하고 기존 claim/journal/signed bootstrap source_policy·restore 검사를 재사용한다.
head로 source 생성/ACK 수리·실행/fence/반환/정산 권위를 만들지 않는다. 두 정책·변경·유실은 거절한다.
관련13파일 source/새7제품31의존성 prefix 각각468/468·신규32 양쪽 통과·전체11,203은 수집만이다.
628payload/module365·정적/보호/history 통과다. UUID parameter3개의 raw ID 차이·예비 실패도 보존한다.
이번 실제 접촉/rollout/Unknown 변경0이다. typed head 연결을 공식 CLI/actual GPU 수용 완료로 올리지 않는다.

1. **P1-O3 공식 actual 기동 연결:** head 선언과 원래 source/admission/S1·signed first/restore custody를 운영 설정에서 읽어
   기존 service를 시작하고 canonical CNI/native OS에 연결한다. GPU startup CLI는 metadata-only다.
   node 초기 metadata와 적격 user LWS 조건을 분리한다. live7/legacy8 Known·새 key/journal·tenant/project/SQL 우회를 하지 않는다.
2. **actual P1 GPU:** daemon/whole-owner 소실·독립 집행·전체 반환·기존 중앙 적격 비영 정산·지원 멀티노드 결과/진척/ETA/중지/drain.
3. **same actual P2→P3:** 공식 offline API/CLI/worker 사용자 여정·분리 DB → 배포/장애/복구/RPO/RTO·고정 RC·최종 전체 회귀.

첫 배포판은 미완료다. 마지막 image350/capsule416과 개발423을 구분하며 동일 승인 host 조합은 다시 묻지 않는다.

## v0.422 이력

[설계](../../design/runtime-gpu-host-metadata-v0422.md)/[검증](../../evidence/runtime-gpu-host-metadata-v0422-2026-10-08.json).

원래 service/lease·authenticated plan/receipt에서 concrete pre-native metadata reader를 구성한다.
매번 현재 중앙 nonce/권한/false ceiling·actual original Pod graph를 검증하고 초기 positive를 cache/fallback하지 않는다.
allocation/source/deadline은 항상 false·launch는 허용하지 않으며 native reader/회계/Unknown은 변경하지 않는다.
관련15파일 source/새7제품31의존성 prefix 각각504/504·신규27 양쪽 통과·전체11,171는 수집만이다.
628payload/module381·정적/보호/history 통과다. 예비/첫 회귀 실패·manifest 차이를 최종 green으로 올리지 않는다.
이번 실제 접촉/rollout/Unknown 변경0이다. metadata 현재성을 GPU/S1/first-restore custody 수용으로 표시하지 않는다.

1. **P1-O3 공식 actual 설치 연결:** 같은 original source/session의 final-target allocation head·signed first/restore custody를
   닫힌 운영 설정에 공급하고 canonical CNI/native OS·actual startup에 연결한다. CLI 자동 GPU service 공급은 미완료다.
   node 초기 metadata와 current user LWS 조건을 분리하고 live7/legacy8 Known·새 key/journal·tenant/project/SQL 우회를 하지 않는다.
2. **actual P1 GPU:** daemon/whole-owner 소실·독립 집행·전체 반환·기존 중앙 적격 비영 정산·지원 멀티노드 결과/진척/ETA/중지/drain.
3. **same actual P2→P3:** 공식 offline API/CLI/worker 사용자 여정·분리 DB → 배포/장애/복구/RPO/RTO·고정 RC·최종 전체 회귀.

첫 배포판은 미완료다. 마지막 image350/capsule416과 개발422를 구분하며 같은 승인 host 조합은 재질문하지 않는다.

## v0.421 이력

[설계](../../design/runtime-gpu-host-service-v0421.md)/[검증](../../evidence/runtime-gpu-host-service-v0421-2026-10-08.json).

같은 original runtime/lease·concrete assembly/member/source를 네 private listener·enrollment CAS·준비 확인·worker drain/재시작에 연결했다.
첫 I/O 전 service/attempt를 고정하며 다른 builder·동시 설치·부분 실패 뒤 rebind를 거절하고 원래 객체/이력을 보존한다.
관련18파일 source/새7제품31의존성 prefix 각각573/573·신규19 양쪽 통과·전체11,144는 수집만이다.
627payload/module384·정적/보호/history 통과다. 예비 실패와 v419 원인 미확정은 지우지 않는다.
이번 실제 접촉/rollout/Unknown 변경0이다. trusted service API를 startup CLI나 actual GPU 수용 완료로 올리지 않는다.

1. **P1-O3 공식 actual 설치 연결:** node 초기 metadata와 current user LWS 조건을 분리하고 원래 source/admission/S1·
   signed first/restore custody를 이 서비스의 운영 시작 경로와 canonical CNI/native OS에 공급한다.
   CLI 자동 GPU service 공급은 미완료다. live7/legacy8 Known 교체·새 key/journal·tenant/project/SQL 우회는 하지 않는다.
2. **actual P1 GPU:** daemon/whole-owner 소실·독립 집행·전체 반환·기존 중앙 적격 비영 정산·지원 멀티노드 결과/진척/ETA/중지/drain.
3. **same actual P2→P3:** 공식 offline API/CLI/worker 사용자 여정·분리 DB → 배포/장애/복구/RPO/RTO·고정 RC·최종 전체 회귀.

첫 배포판은 미완료다. 마지막 image350/capsule416과 이번 개발421을 구분하며 같은 host 승인은 재질문하지 않는다.

## v0.420 이력

[설계](../../design/runtime-gpu-host-input-identity-v0420.md)/[검증](../../evidence/runtime-gpu-host-input-identity-v0420-2026-10-08.json).

원래 입력 equality 결함을 수정 전9건 중8실패로 재현하고 exact type/opaque identity/reference retention으로 보완했다.
source/새7제품31의존성 prefix 각각346/346·신규14 양쪽 통과·전체11,125는 수집만이다.
현재 두 node/boot/helper/API350·같은 project LWS0·원래 trial/구형 S1 부재·host source/custody metadata를 RO 확인했다.
host RO exec2·host/cluster/제품 API/managed DB mutation0이다. 등록 API와 user LWS binding 조건을 구분한다.
기존 Unknown/최초 pre-builder 거절 원인 미확정/모든 실패·Gap을 보존하며 source/key/journal/회계를 만들지 않았다.

1. **P1-O3 공식 actual 설치 연결:** node 초기 설치와 current user LWS 조건을 분리하고 같은 원래 source/admission/S1·
   signed first/restore custody를 현재 builder/service·canonical CNI/native OS에 공급한다.
   live7/legacy8 Known 교체·무관한8 객체로 gate 채우기·새 tenant/project/SQL로 Unknown 우회를 하지 않는다.
   startup CLI 자동 GPU service 및 실제 적격 실행은 미완료다. 최초 pre-builder 거절도 별도12회 미재현이며 원인은 여전히 미확정이다.
2. **actual P1 GPU:** daemon/whole-owner 소실·독립 GPU 집행·전체 반환·기존 중앙 적격 비영 정산·지원 멀티노드 결과/진척/ETA/중지/drain.
3. **same actual P2→P3:** 공식 offline API/CLI/worker 사용자 여정·분리 DB → 배포/장애/복구/RPO/RTO·고정 RC·최종 전체 회귀.

첫 팀 배포판은 미완료다. image350과 직전 capsule416을 개발420 rollout으로 표시하지 않고 같은 host 승인은 재질문하지 않는다.

## v0.419 이력

[설계](../../design/runtime-gpu-host-assembly-v0419.md)/[검증](../../evidence/runtime-gpu-host-assembly-v0419-2026-10-08.json).

기존 GPU host builder에 trusted member_inputs/concrete assembly·중앙 준비 조회·original graph/endpoint/member/source를 연결했다.
intent 분리/원래 digest·동일 lease loss/COMPLETE host·부분 보존/경쟁/재시작을 유지한다. 새 source/key/journal/회계는 없다.
고정 source/새7제품31의존성 prefix 각각332/332·신규24 양쪽 통과·전체11,111은 수집만이다.
최초 pre-builder 거절1 원인 미확정과 모든 예비·최소 prefix/driver 실패 원문을 유지한다.
이번 actual 접촉0이며 마지막 image350/capsule416·기존 Unknown을 새 실제 수용으로 올리지 않는다.

1. **P1-O3 실제 설치 연결:** same 적격 중앙 LWS/source/admission/S1·signed first/restore custody를 이번 assembly와 canonical CNI/native OS에 공급한다.
   live-session7/legacy runtime8 journal은 다르며 fixture Known으로 채우지 않는다. startup CLI의 자동 GPU service 공급도 아직 아니다.
   현재 Unknown tenant의 reserve 차단은 더 많은 host capability로 해결되지 않는다. 새 tenant/project·SQL·과거 관측 소급으로 우회하지 않는다.
2. **actual P1 GPU:** daemon/whole-owner 소실·독립 집행·전체 반환·기존 중앙 적격 비영 정산·지원 멀티노드 결과/진척/ETA/중지/drain.
3. **same actual P2→P3:** 공식 사용자 여정·분리 DB → 배포/장애/복구/RPO/RTO·고정 RC·최종 전체 회귀.
   최초 local pre-builder 거절의 원인도 조사하며 단순 후속 green을 독립 원인 증명으로 바꾸지 않는다.

첫 팀 배포판은 미완료다. 기존 host 승인 조합을 재질문하거나 완료한 설치/ACK/예약 거절만 반복하지 않는다.

## v0.418 이력

[설계](../../design/runtime-gpu-host-startup-v0418.md)/[검증](../../evidence/runtime-gpu-host-startup-v0418-2026-10-07.json).

운영 startup v2에 original private pin 전달/쓰기 전 검사·mount 소실 뒤 readonly/cleanup 조건 분리를 구현했다.
source/새 설치본 각각475/475·신규30 양쪽 통과·전체11,087은 수집만이다. actual 두 pin RO 검사는 rollout/GPU 권위가 아니다.
actual 같은 tenant/project의 새 CPU Draft는 CreditExposureUncertain reserve 거절·새 예약 없음·자신의 Draft 중지/멱등 재생,
기존5 GET 동일을 수용했다. 기존 ExecutionUnknown/ApiAbsent/link0/source0/hold Unknown은 보존한다.

1. **P1-O3 실제 same 실행 연결:** 공식 current source/admission/S1·signed first/restore custody·canonical CNI/native OS/builder를 연결한다.
   기존 live-session7 journal과 runtime S1 complete CREATE 조건을 별도로 대조하며 합성 Known이나 새 권위로 채우지 않는다.
   현재 Unknown tenant의 새 reserve 차단을 축소·SQL 해제·새 project/tenant 우회로 해결하지 않는다.
   새 source는 과거 누락을 소급 증명하지 않는다. 설치/ACK/현재 입력 검사만 반복하지 않는다.
2. **actual P1 GPU:** daemon/owner 소실·독립 집행·전체 반환·같은 적격 기존 중앙 비영 정산·지원 멀티노드 결과/진척/ETA/중지/drain.
3. **같은 actual P2→P3:** 공식 offline API/CLI/worker 여정·분리 DB → 배포/장애/복구/RPO/RTO·고정 RC·최종 전체 회귀.

actual image350/node capsule416과 개발418을 구분한다. 보존35DB/Unknown/Gap/이전 실패는 보존한다.
첫 배포판은 미완료이며 같은 승인 범위는 다시 묻지 않는다.

## v0.417 이력

[설계](../../design/runtime-pilot-arm-install-v0417.md)/[검증](../../evidence/runtime-pilot-arm-install-v0417-2026-10-07.json).

Spark ARM 완전 offline7wheel/31dependency/uv/image 설치 exit0·27help/625payload·ARM version-only3종을 수용했다.
Known Pod UID 정리 뒤 original helper에서 동일44SHA/prefix11010840/Python11010891·원래 mount3484를 확인했다.
workstation 세 기존 prefix/실패·부분/mount도 RO로 보존 대조했다. 이번 제품 소스/script/test 변경0·pytest 실행0이다.
v416 source/AMD 새 설치본382/382는 이전 동일 소스 기록이며 ARM pytest 통과가 아니다. 전체11,057도 이전 수집만이다.

1. **P1-O3 실제 runtime 기동:** 두 실제 설치와 original private pin에 same 중앙 사용자 LWS의 공식 source 등록/
   admission/S1·original source/sole creator·signed first/restore custody·canonical CNI/native OS·pin builder를 연결한다.
   기존 startup/stop/recovery·현재 중앙/source/outbox/archive/head/ACK·usage/release/원장/Credit을 재사용한다.
   fixture S1 complete 응답을 만들거나 새 key/journal/회계·Unknown 재효과로 연결을 대신하지 않는다.
2. **actual P1 GPU:** owner 소실/독립 집행/전체 반환/적격 기존 중앙 비영 정산·지원 멀티노드 학습/추론 결과·진척/ETA·중지/drain.
3. **같은 actual P2→P3:** 공식 offline API/CLI/worker 여정 → 고정 지원 범위/배포/장애/복구/RPO/RTO·RC·최종 전체 회귀.

ARM 설치의 완료한 조건을 반복하지 않는다. daemon/GPU/반환/정산·첫 배포판은 미완료이며 같은 승인 조합은 재질문하지 않는다.
Unknown 예약/Credit/slot·보존35DB·이전 원문과 Gap은 보존한다. 실제 image350과 v416 제품 source/두 node capsule을 구분한다.

## v0.416 이력

[설계](../../design/runtime-pilot-fresh-install-v0416.md)/[검증](../../evidence/runtime-pilot-fresh-install-v0416-2026-10-07.json).

최신 실제 workstation 전용 offline 설치와 Pod 정리 뒤44SHA/625payload/동일 inode 검증을 수용했다.
첫 v2 symlink 실패/원문/prefix는 보존하고, interpreter 선검사와 별도 고정 v3 출력에서만 진행했다.
최종 source/새 설치본 각각382/382·신규33 양쪽 통과·전체11,057은 수집만이다. daemon/GPU/반환/정산 수용은 아니다.

1. **P1-O3 실제 runtime 기동:** 이번 최신 설치와 원래 private pin에 공식 source 등록/admission/S1·same 중앙 LWS member·
   concrete source/sole creator·canonical CNI·original native/OS·기존 signed first/restore custody를 연결한다.
   현재 중앙/source/outbox/archive/head/ACK/회계와 existing startup/stop/recovery를 재사용한다. fixture 권위나 새 key/journal/회계기를 만들지 않는다.
   Spark는 ARM-compatible dependency/uv/image를 포함한 완전 offline 설치와 actual 실행이 남는다. AMD64 자료를 ARM 수용으로 올리지 않는다.
2. **actual P1 GPU:** 원래 owner 소실/집행/전체 반환/적격 기존 중앙 비영 정산·지원 멀티노드 학습/추론·진척/ETA·중지/drain을 검증한다.
3. **같은 actual P2→P3:** 공식 offline API/CLI/worker 여정 → 지원 범위/배포/장애/복구/RPO/RTO·고정 RC·최종 전체 회귀다.

v2/과거 Unknown·부분 출력·외부 FD·예약/Credit/slot·보존35DB를 강제 변경하지 않는다. 같은 승인 조합은 다시 묻지 않는다.
첫 팀 배포판은 미완료이며 선택 기능을 추가하지 않는다. product image350과 최신 host capsule/개발 wheel을 구분한다.

## v0.415 이력

[설계](../../design/runtime-link-mount-stdin-v0415.md)/[검증](../../evidence/runtime-link-mount-stdin-v0415-2026-10-07.json).

짧은 stdin 전송과 별도 고정 v2 출력으로 actual Spark mount3484/private163292026을 설치·same receipt 재검사했다.
known UID 임시 객체 정리 뒤 같은 original mount를 RO로 확인했다. v1/과거 Unknown·부분 출력·원문을 보존했다.
고정 source/새 설치본 각각325/325·신규18/mount 전체68 양쪽 통과·전체11,024는 수집만이다. 실제 GPU/반환/정산 수용은 아니다.

1. **P1-O3 실제 runtime 설치:** 공식 등록/admission/S1·현재 source credential·최신 actual runtime/capsule 설치와
   이번 원래 private directory pin의 builder 선언을 연결한다. 기존 중앙/source/outbox/archive/head/ACK/회계를 재사용한다.
   fake S1/KubeKnown/source grant를 만들거나 오래된 image350/capsule/native pair의 검증을 최신 소스 수용으로 표시하지 않는다.
2. **actual P1 GPU:** 원래 owner 소실/집행/전체 반환/적격 기존 중앙 비영 정산·지원 멀티노드 학습/추론·진척/ETA/중지/drain을 수용한다.
3. **actual P2→P3:** 같은 공식 offline API/CLI/worker 여정 → 배포/장애/복구/RPO/RTO·고정 RC·최종 전체 회귀다.

외부 FD·Unknown 예약/Credit/slot·보존35DB는 강제 변경하지 않는다. 동일 승인은 재요청하지 않고 선택 기능을 추가하지 않는다.
첫 팀 배포판은 미완료다. mount/Pod 소실/404/서명/ACK는 GPU 반환/fence/정산 권위가 아니다.

## v0.414 이력

[설계](../../design/runtime-link-mount-arm-v0414.md)/[검증](../../evidence/runtime-link-mount-arm-v0414-2026-10-07.json).

PID1 birth0 계약·신규6/mount 전체50·관련 source/새 설치본 각각307/307 통과·전체11,006은 수집만이다.
실제 Spark 새 승인 parent는 생성했지만 mount 요청은 nginx HTTP414/Unknown이다. Known 임시 객체2개만 UID 조건부 정리했다.

1. **P1-O3 실제 mount:** 긴 exec URI를 짧은 명령/STDIN으로 바꾸고 별도 새 exclusive 출력의 계약·실패/경쟁/재시작·새 설치본·actual Spark를 수용한다.
   v414 Unknown 출력은 재시도·채택·삭제하지 않는다. v412 원래 mount/실패 부분 출력·모든 원문도 보존한다.
2. **P1 실제 runtime/GPU:** 공식 등록/admission/S1/source·최신 runtime/capsule/원래 pin builder → owner 소실/GPU 집행/전체 반환/적격 기존 중앙 비영 정산·멀티노드다.
3. **actual P2→P3:** 같은 공식 offline API/CLI/worker 사용자 여정 → 배포/장애/복구/RPO/RTO·고정 RC·최종 전체 회귀다.

외부 FD·Unknown 예약/Credit/slot·보존35DB를 강제 변경하지 않는다. 같은 승인은 재요청하지 않으며 첫 배포판은 미완료다.

## v0.413 이력

[설계](../../design/runtime-gpu-installation-cleanup-v0413.md)/[검증](../../evidence/runtime-gpu-installation-cleanup-v0413-2026-10-07.json).

초기 Known pin/Program·Ready 소실 정리 전용 graph를 기존 전체 현재 Owned/S1 parent→exact root detach에 연결했다.
고정 소스·새 설치본 각각 관련1,039/1,039 통과·신규18 양쪽 통과·전체11,000은 수집만이다.
예비 TEST deadline 입력 실패/원문·과거 미확정 부채를 보존한다. 실제 host owner crash/GPU 수용은 아니다.
실제 RO4회/FD owner3·6·system Pod0/custody 부재를 재확인했다. Spark ARM64/PID1 birth0 사전 검사와 server dry-run은 통과했다.
이번 host/cluster/GPU/Secret/DB 변경0이며 mount plan의 양수 birth 조건과 맞지 않아 actual 설치는 미시도다.

1. **P1-O3 실제 설치:** root PID1 birth0을 이미 허용하는 기존 신원 계약과 mount 검증을 맞추고,
   실패/경쟁/재시작·새 설치본을 시험한 뒤 승인된 Spark platform-parent/전용 bpffs provisioning을 수행한다.
   이어 공식 등록/admission/S1·현재 source·최신 runtime/capsule와 원래 private pin의 builder 선언을 실제 설치한다.
2. **actual P1→P2→P3:** 실제 owner 소실/GPU 집행/전체 반환/적격 기존 중앙 비영 정산·다중 노드 →
   같은 actual offline API/CLI/worker 사용자 여정 → 배포/장애/복구/RPO/RTO·고정 RC·최종 전체 회귀다.
3. **보존:** v412 실패 mount/부분 경로/Unknown과 v411/v410/v409/v400/v397/v396 부채를 유지한다.
   fixture raw/KubeKnown/source grant를 실제 권위로 만들거나 외부 FD·Unknown 예약/Credit/slot·보존35DB를 강제 변경하지 않는다.

첫 팀 배포판은 미완료이며 선택 기능을 추가하지 않고 같은 승인 조합은 재요청하지 않는다.

## v0.412 이력

[설계](../../design/runtime-link-mount-v0412.md)/[검증](../../evidence/runtime-link-mount-v0412-2026-10-07.json).

기준 `d41ac390f82530534de48306d653832e0f51c23b`/개발 v0.412/schema062.
workstation1 전용 `runtime-link-pins-v0412/original`의 실제 host-lifetime bpffs 설치와 installer Pod 소실 뒤
같은 mount ID/inode를 수용했다. 기존 capsule/shared bpffs/Secret/DB/GPU는 변경하지 않았다.
첫 SYS_CHROOT 누락의 exit1/Unknown/부분 경로를 보존하고 별도 새 경로에 세 승인 capability 모두를 적용했다.
고정 소스·새 설치본 각각 관련301/301 통과·신규44 양쪽 통과·전체10,982는 수집만이다.
첫301 실행/297통과/TEST PID1 접근4실패·예비 실패도 보존한다. mount receipt는 GPU 권위가 아니다.

1. **P1-O3 초기 실패 제어·실제 runtime:** Known pin 뒤 Program/Ready가 없는 단계의 control-only 경로를
   기존 전체 current Owned/S1에 연결한다. signed 원문을 제거·보충하지 않는다. 기존 builder에 이번
   original private directory pin을 선언하고 실제 owner 소실/GPU 집행/전체 반환/적격 기존 중앙 비영 정산을 수용한다.
   Spark의 platform-parent/capsule/전용 mount는 아직 미설치이며 다중 노드 수용도 남는다.
2. **actual P2→P3:** 같은 실제 사용자 LWS의 공식 offline API/CLI/worker 여정 → 배포/장애/복구/RPO/RTO·
   고정 RC·최종 전체 회귀다. local offline 정산/restore fixture와 mount 수용을 actual GPU/RC로 표시하지 않는다.
3. **보존 부채:** 이번 첫 host 실패/부분 출력/Unknown 및 v411/v410/v409/v400/v397/v396 이력을 보존한다.
   외부 FD·Unknown 예약/Credit/slot·보존35DB를 강제 변경하지 않는다. 같은 승인 조합은 재요청하지 않는다.

첫 팀 배포판은 미완료이며 선택 기능을 추가하지 않는다.

## v0.411 이력

[설계](../../design/runtime-gpu-root-recovery-v0411.md)/[검증](../../evidence/runtime-gpu-root-recovery-v0411-2026-10-07.json).

기준 `8fcb8365cc0f1422e809d8c5cf61ff7ed5a1babd`/개발 v0.411/schema062.
Known parent 뒤 전체 owner context를 닫고 원래 전체 heads/현재 중앙 Owned/pin/S1로 root 정리 전용 복구를 연결했다.
parent 재열기·native/State 양성·새 allocation/store/key/회계·Unknown 재효과는 없다.
고정 소스·새 설치본 각각 관련977/977 통과·신규11 양쪽 통과다. 전체10,938은 수집만이다.
예비 TEST import/빈 borrower record 기대값 실패와 원문/XML도 보존한다. actual host crash/GPU 수용은 아니다.

1. **P1-O3 설치 실패 제어·실제 설치:** Known pin 뒤 Program/Ready가 없는 더 이른 설치 실패 단계에 원래 제어를 연결한다.
   부모 Known proof에 고정된 원문을 제거·보충하지 않는다. 승인된 host-lifetime 전용 bpffs/private0700 child를
   platform-parent 아래 설치하고 운영 builder에 명시한다. shared bpffs·다른 FD 소유자·보존35DB는 변경하지 않는다.
2. **actual P1→P2→P3:** 실제 owner 소실/지원 kernel·GPU 집행/전체 반환/적격 기존 중앙 비영 정산/다중 노드 →
   같은 설치의 공식 API/CLI/worker 사용자 여정 → 배포/장애/복구/RPO/RTO·고정 RC·최종 전체 회귀다.
3. **보존 부채:** v410/v409/v400/v397/v396 예비·실패·미확정 이력은 새 부분 통과로 해결됐다고 하지 않는다.
   Unknown 예약/Credit/slot을 강제 해제하지 않는다. 같은 승인 host 조합은 재요청하지 않는다. 첫 배포판은 미완료다.

## v0.410 이력

[설계](../../design/runtime-gpu-root-detach-v0410.md)/[검증](../../evidence/runtime-gpu-root-detach-v0410-2026-10-07.json).

기준 `98552c1f85359a7c1616666dd62ad0f68c14f1a2`/개발 v0.410/schema062.
원래 pin의 전체 Owned 복구와 같은 parent-stop 세션의 내구 root detach·운영 최초 입력 연결은 구현했다.
부모 소실 뒤 same-session 제어는 부모를 재열지 않는다. Unknown을 재효과/반환/정산 권위로 승격하지 않는다.
고정 소스·새 설치본 각각 관련966/966 통과·신규40 양쪽 통과다.
첫966 실행/964통과/TEST mock2실패도 보존한다. 전체10,927은 수집만이다.

1. **P1-O3 복구·실제 설치:** parent Known 뒤 whole-owner 소실의 미착수 root control-only 복원을 연결한다.
   일반 Owned 복구의 살아 있는 parent 조건과 생성 Program/Ready 조건을 정리 제어에서 분리한다.
   원래 raw/전체 current 중앙 Owned/boot/namespace/pin을 요구하며 Unknown root 효과를 새 복원으로 재허용하지 않는다.
   승인된 platform-parent의 host-lifetime 전용 bpffs mount/original0700 child를 실제 provisioning하고 builder에 명시한다.
   shared `/sys/fs/bpf`·다른 GPU FD 소유자·보존 DB는 변경하지 않는다. 효과 전 경로/현재 권한/범위를 대조한다.
2. **actual P1→P2→P3:** 같은 실제 GPU 실행의 집행/전체 반환/적격 기존 중앙 비영 정산/다중 노드 →
   같은 실제 offline 공식 API/CLI/worker 사용자 여정 → 배포/장애/복구/RPO/RTO·고정 RC·최종 전체 회귀다.
3. **보존 부채:** 예비 TEST 실패·첫966/964 원문/JUnit, v409 graph JUnit 없는 종료 및 v400/v397/v396 미확정 실패를 보존한다.
   Unknown 예약/Credit/slot은 강제 해제하지 않으며, 부분 통과를 실제 GPU/전체 배포 수용으로 표시하지 않는다.

동일 승인 host 조합은 반복 요청하지 않는다. 첫 팀 배포판은 미완료이며 선택 기능을 추가하지 않는다.

## v0.409 이력

[설계](../../design/runtime-gpu-pinned-link-v0409.md)/[검증](../../evidence/runtime-gpu-pinned-link-v0409-2026-10-07.json).

기준 `6e4f43a07f7448b42ad0a077f6574677c532b17a`/개발 v0.409/schema062.
원래 link의 내구 pin 의도/Known 원문과 exact inode 제어 전용 재열기를 구현했다.
Program/Ready를 보충하지 않으며 Unknown 경로 채택/재효과·기존 profile 전환·새 회계기는 없다.
고정 source·새 설치본 각각758/758 통과·신규77 양쪽 통과·전체10,887은 수집만이다.

1. **P1-O3 남은 제어·운영 연결:** 같은 closed 전체 inventory/current 중앙 Owned, Known creator/parent,
   original pin을 기존 S1 detach intent/result CAS로 연결한다. parent 소실 뒤 control-only 복구,
   detached Known 결과의 원문 조회와 Unknown 효과의 비재실행, 철회/경쟁/whole-owner 재시작을 시험한다.
   같은 승인 platform-parent 아래 지속 bpffs mount/original0700 child provisioning과 trusted builder도 연결한다.
   workstation1은 기존 runtime-pilot이 있고 spark에는 parent가 없다. 실제 효과 전 현재 경로/namespace/권한을 대조한다.
2. **actual P1→P2→P3:** 실제 GPU 집행/전체 반환/적격 기존 중앙 비영 정산/멀티노드 → 같은 실제 offline 공식 여정 →
   배포/복구/RPO/RTO/고정 RC·최종 전체 회귀다. 로컬/합성/RO 표본을 실제 수용으로 승격하지 않는다.
3. **보존할 부채:** 첫 중단/757·758 TEST C 오류/JUnit과 v409 legacy graph JUnit 없는 종료를 보존한다.
   90초 진단 dump 부근 종료 원인은 미확정이다. 단독83초·새 전체 관련 통과로 원인 해결을 선언하지 않는다.
   v400/v397/v396의 기존 미확정 실패도 보존한다. Unknown/예약/Credit/slot·외부 FD·보존35DB는 강제 변경하지 않는다.

같은 host 승인 조합을 다시 묻거나 선택 기능으로 종료 조건을 미루지 않는다. 첫 배포판은 미완료다.

## v0.408 이력

[설계](../../design/runtime-gpu-original-link-v0408.md)/[검증](../../evidence/runtime-gpu-original-link-v0408-2026-10-07.json).

기준 `542145cf175f5997fbb3ee891ce9ed9e72ceff59`/개발 v0.408/schema062.
원래 root link의 생성 의도/원문·같은 FD current·exact-object native detach primitive는 로컬 구현했다.
고정 source·새 설치본 각각681/681 통과·전체10,810은 수집만이다. primitive는 전체 내구 root 정리/물리 반환이 아니다.

1. **P1-O3 root 제어 완결:** original link whole-owner 내구 custody와 같은 closed 전체 inventory/현재 중앙 Owned,
   Known creator/parent job·기존 S1 intent/result를 연결한다. 운영 builder에도 연결한다.
   유실/철회/FD·inode·namespace 교체/경쟁/원문 손실/재시작·새 설치본을 시험한다. legacy 원문은 소급 변환하지 않는다.
2. **actual P1→P2→P3:** 실제 GPU 집행/전체 반환/적격 기존 중앙 비영 정산/멀티노드 → 동일 actual offline 공식 여정 →
   배포/복구/RPO/RTO/고정 RC·최종 전체 회귀다. 같은 host 조합은 재승인 요청하지 않는다.
3. **보존 부채:** v400/v397/v396 미확정 실패와 첫 v408 source674/680·6실패/원래 JUnit을 보존한다.
   새 부분 통과로 실제 수용을 선언하지 않는다. 외부 FD 종료/이동/whitelist·Unknown/Credit/slot 강제 해제·보존35DB 접촉은 하지 않는다.

첫 배포판은 미완료이며 선택 UI/부가 기능은 추가하지 않는다.

## v0.407 우선 진행

[현재 상태](../../design/status.md)/[설계](../../design/runtime-gpu-app-parent-cleanup-v0407.md)/[검증](../../evidence/runtime-gpu-app-parent-cleanup-v0407-2026-10-07.json).

기준 `6397864f80c8e5a5c6d878b0ef0e58a4add1f227`/개발 v0.407/schema062.
전체 original app 정리와 parent의 기존 S1 intent/job/result·원래 stream 수용은 로컬 구현했다.
Known creator job·전체 app heads/current Owned를 요구하며 Unknown/404로 재신호하거나 반환하지 않는다.
고정 source·새 설치본 각각 직접 관련17파일576/576 통과·전체10,766은 수집만이다.
actual GPU/물리 반환/정산·RC 수용은 아직 아니다. TEST와 실제 RO 표본을 검증 수준에 맞게 구분한다.

1. **P1-O3 original root 정리:** 같은 원래 root journal·program FD/ID/time/owner/tag·root inode와
   현재 중앙 Owned·parent Known job을 연결하는 내구 detach/control 복구를 구현/검증한다.
   non-cooperative root의 cgroup attachment-mode 변경 경쟁을 query만으로 원자 안전이라고 하지 않는다.
   지원 커널과 소유/직렬화 경계를 고정하고 철회/원문 손실/경쟁/응답 유실/재시작/새 설치본을 시험한다.
2. **actual P1→P2→P3:** 최신 환경·권한·영향을 대조한 실제 PID1/GPU 집행·전체 반환·
   적격 기존 중앙 비영 정산/멀티노드 → 같은 actual 공식 offline API/CLI/worker 여정 →
   배포/장애/복구/RPO/RTO/고정 RC·최종 전체 회귀다. 동일 host 조합은 재승인을 요구하지 않는다.
3. **보존할 수용 부채:** v400 source 재시작·v397 publication·v396 종료 실패는 원인 미확정이다.
   새 부분 통과로 해결을 주장하지 않는다. 최신 RO FD 표본3/6은 물리 반환이나 권위가 아니다.
   외부 소유자 종료/이동/whitelist·Unknown/Credit/slot 강제 해제·보존35DB 접촉은 하지 않는다.

root detach/실제 GPU 수용·첫 배포판은 미완료이며 선택 UI나 기능 확대는 추가하지 않는다.

## v0.406 이력

[현재 상태](../../design/status.md)/[설계](../../design/runtime-gpu-owned-graph-v0406.md)/[검증](../../evidence/runtime-gpu-owned-graph-v0406-2026-10-07.json).

기준 `52f4b7e5c15e1c983d44c930c3b355239d2f775f`/개발 v0.406/schema062.
닫힌 exact S1 전체 original member의 기존 Owned 복구와 원래 root journal 읽기 참조를 로컬 구현했다.
모든 original flock·원문/creator/daemon/PID1/parent/program 핀과 전체 현재 중앙 Owned mask를 요구한다.
원래 root 이력 복제·발견/adoption·새 store/key/회계·Unknown 재실행은 없다. 전체 반환은 아직 아니다.

1. **P1-O3 전체 original app prerequisite·parent/root 정리:** 기존 app allow/anchor invocation·정리 Receipt/Unknown을
   정확한 전체 목록과 대조해 공유 parent stop/root detach를 구현한다. creator fence와 현재 권한을 별도 요구한다.
   unit invocation·program ID/time/owner/tag·cgroup inode·PID birth/boot의 교체/철회·cleanup 경쟁/중간 재시작을 검증한다.
   이번 모든 member의 Owned 단계 하나 통과를 전체 physical release로 해석하지 않는다.
2. **actual P1→같은 P2→P3:** 실제 GPU 집행/철회/race/restart/전체 반환·적격 기존 중앙 비영 정산/멀티노드 →
   같은 actual offline API/CLI/worker 사용자 여정 → 배포/장애/복구/RPO/RTO/고정 RC·최종 전체 회귀다.
3. **보존 부채:** v400 source 재시작·v397 publication·v396 종료의 원인 미확정 실패를 보존하고 실제 필수 여정에서 재검증한다.

같은 승인 host 조합을 다시 묻지 않고 실제 효과 전 최신 환경/권한/영향을 대조한다.
Unknown/Credit/slot 강제 해제·중복 회계·선택 기능·보존35DB 접촉 없이 필수 순서를 따른다. 첫 배포판 미완료다.

## v0.405 이력

[현재 상태](../../design/status.md)/[설계](../../design/runtime-gpu-host-references-v0405.md)/[검증](../../evidence/runtime-gpu-host-references-v0405-2026-10-07.json).

기준 `fa9c976a5800be1c1c9d625282306a0e2ad90100`/개발 v0.405/schema062.
최초 효과 전 기존 S1 내구 이력의 전체 original member/root 참조와 exact inventory closure CAS를 구현했다.
새 schema/store/key/회계·발견/adoption·Unknown 해제는 없다. 이 목록만으로 GPU 권위/물리 반환을 주지 않는다.

1. **P1-O3 공유 Owned/전체 graph 정리:** 보존된 exact 목록과 원래 signed root journal·현재 중앙 Owned 권한을 연결한다.
   root를 빌린 member도 원래 program ID/time/owner/tag·unit invocation·cgroup inode·PID birth/boot로 정리해야 한다.
   creator 소실·권한 철회·누락/교체·PID/inode 재사용·cleanup 경쟁·중간 재시작·새 설치본을 검증한다.
   S1 closure를 creator/GPU fence·root detach·기존 FD/context/DMA 종료로 해석하지 않는다.
   과거 이미 효과가 있었지만 inventory가 없는 이력을 새 목록으로 소급 수용하지 않는다.
2. **actual P1→같은 actual P2→P3:** 최신 환경/권한/영향 대조 뒤 실제 PID1/GPU 집행·철회/race/restart/전체 반환·
   적격 기존 중앙 비영 정산/멀티노드 → 동일 설치의 공식 offline API/CLI/worker 여정 →
   배포/장애/복구/RPO/RTO/고정 RC·최종 전체 회귀다. 승인된 동일 host 조합은 다시 묻지 않는다.
3. **수용 부채 보존:** v400 creator/source 재시작·v397 publication·v396 종료 실패는 원인 미확정으로 남는다.
   v405 최초 효과 전 native root 현재성 누락 보정과 구분한다. 원래 실패/JUnit·Unknown을 보존한다.
   TEST host/kernel·로컬 설치·RO pilot/FD 표본은 actual GPU 수용/물리 반환/정산 권위가 아니다.

Unknown/Credit/slot 강제 해제·중복 회계·선택 기능·보존35DB 접촉 없이 필수 순서를 따른다. 첫 배포판 미완료다.

## v0.404 이력

[현재 상태](../../design/status.md)/[설계](../../design/runtime-gpu-host-inputs-v0404.md)/[검증](../../evidence/runtime-gpu-host-inputs-v0404-2026-10-07.json).

기준 `71e771377c3046488ec60e81c44ab68c6ffd4f56`/개발 v0.404/schema062.
운영 builder의 typed 입력과 accepted handoff final spec/shim의 concrete reader를 최초 node에 연결했다.
metadata 준비/native 현재성을 분리하고 pinned factory 사후 변경·양성 fallback·중복 회계기를 만들지 않았다.
같은 현재 중앙 mask·기존 root/deadline/issuer/source/journal·Unknown을 유지한다. 실제 GPU 수용은 아니다.

1. **P1-O3 공유 전체 original graph:** 최초 효과 전 기존 내구 이력에 전체 original member/root reference를 보존한다.
   process-local claims/디렉터리/이름 matching을 inventory로 쓰지 않는다. 현재 중앙 Owned 권한과 원래
   program ID/time/owner/tag·unit invocation·cgroup inode·PID birth/boot로 공유 parent/root/app 정리를 연결한다.
   creator 소실·누락/교체/철회·PID/inode 재사용·다중 cleanup 경쟁/중간 재시작·새 설치본을 검증한다.
2. **actual P1→P2→P3:** 최신 환경/권한/영향 대조 뒤 실제 PID1/GPU 집행/철회/race/restart/전체 반환·
   적격 기존 중앙 비영 정산/멀티노드 → 동일 actual 공식 offline API/CLI/worker 여정 →
   배포/장애/복구/RPO/RTO/고정 RC·최종 회귀다. 승인된 동일 host 조합은 다시 묻지 않는다.
3. **보존할 수용 부채:** v400 creator/source 재시작·v397 publication·v396 종료 실패는 원인 미확정으로 보존한다.
   v404 예비 shim/native-root 검증 시점 기대값 보정과 구분한다. 제품 권한 조건은 완화하지 않았다.
   새 부분 통과·RO pilot/FD 표본3/6을 실제 allocation/fence/물리 반환/정산 권위로 취급하지 않는다.

Unknown/Credit/slot 강제 해제·중복 회계·선택 기능·보존35DB 접촉 없이 필수 순서를 따른다. 첫 배포판 미완료다.

## v0.403 이력

[현재 상태](../../design/status.md)/[설계](../../design/systemd-deadline-private-v0403.md)/[검증](../../evidence/systemd-deadline-private-v0403-2026-10-07.json).

기준 `189203abddd9a8656e2faa5e8cc6b5f4bb77bd1b`/개발 v0.403/schema062.
원래 private PID1 stream의 닫힌 GPU anchor/timer write·accepted job/JobRemoved와 Owned unit stop을 로컬 구현했다.
기존 journal/중앙 권한/회계·Unknown을 재사용한다. 실제 PID1/GPU 수용은 연결된 증거 수준과 구분한다.

1. **P1-O3 운영 builder의 concrete 입력:** 최종 승인 spec/native/root/bundle/manager 입력을 기존 member factory에
   처음부터 전달한다. 원래 runtime/lease/controller/shim과 single central mask·root→deadline→기존 issuer만 사용한다.
   누락/교체/권한 철회·느린 I/O·publication/finish 실패·경쟁/재시작·새 설치본을 검증한다.
2. **P1-O3 공유 전체 original graph:** 최초 효과 전 기존 내구 이력에 전체 original member/root reference를 보존한다.
   process-local claims/현재 디렉터리/이름 matching을 inventory로 해석하지 않는다. 동일 중앙 Owned 권한과
   원래 프로그램/시간/owner·invocation/inode/birth/boot로 공유 parent/root/app 정리를 연결한다.
   creator 소실·PID/inode 재사용·권한 철회·다중 cleanup 경쟁·중간 재시작·새 설치본을 검증한다.
3. **actual P1→P2→P3:** 실제 PID1 unit·GPU 집행/철회/race/restart/전체 반환·적격 중앙 비영 정산/지원 멀티노드 →
   동일 actual 공식 offline API/CLI/worker 여정 → 배포/장애/복구/RPO/RTO/고정 RC·최종 전체 회귀다.
4. **보존할 수용 부채:** v400 creator/source 재시작·v397 publication·v396 종료 실패는 원인 미확정으로 보존한다.
   첫 v403 source 통과 중 TEST가 미지원 Timer.Unit 쓰기를 받아준 원문과 실제 setter 검토 후 보정을 구분한다.
   새 부분 통과를 실제 GPU/물리 반환/정산 수용 또는 과거 실패의 원인 해결로 해석하지 않는다.

동일 승인 host 범위는 재요청하지 않으며 실제 효과 직전 최신 대상/권한/영향을 대조한다.
Unknown/Credit/slot 강제 해제·중복 회계·선택 기능·보존35DB 접촉 없이 필수 순서를 따른다. 첫 배포판 미완료다.

## v0.402 이력

[현재 상태](../../design/status.md)/[설계](../../design/runtime-gpu-owned-v0402.md)/[검증](../../evidence/runtime-gpu-owned-v0402-2026-10-07.json).

기준 `cc1d870597c1af5d86f6cd84cd43fa7fceb3eb70`/개발 v0.402/schema062.
root 설치 원문을 보존한 original member의 Owned native/device 정리는 로컬 구현했다.
같은 signed root/parent/native·현재 중앙 Owned AND·기존 journal/회계를 사용한다. 새 creator/Unknown 실행은 없다.
공유 member/root/parent 전체 graph 복구와 실제 GPU 수용은 아직 완료되지 않았다.

1. **P1-O3 실제 private PID1 unit write와 운영 builder:** 실제 `PrivateSystemdManager.__call__`은 deadline 조회만 받는다.
   v399 등의 TEST OS write 대체는 실제 설치 구현이 아니다. 같은 원래 authenticated stream에서 닫힌
   최초 anchor/timer write·Owned stop·accepted job/result와 손실/경쟁/재시작을 구현·검증한다.
   이미 승인된 동일 host 범위를 다시 묻지 않는다. 운영 builder의 승인 final spec/native/root/bundle/manager 입력도 모두 적용한다.
2. **P1-O3 공유 전체 original graph:** 최초 효과 전 기존 내구 이력에 전체 original member/root reference를 보존한다.
   process-local claims/현재 디렉터리/이름 matching으로 전체 inventory를 추론하지 않는다. 현재 중앙 Owned 권한,
   원래 프로그램 ID/시간/owner·invocation·inode·birth/boot를 I/O 전후 검사하여 공유 graph 정리를 연결한다.
   creator 소실/PID·inode 재사용/권한 철회/다중 cleanup 경쟁/중간 재시작·새 설치본을 검증한다.
3. **actual P1→P2→P3:** GPU 집행/철회/race/restart/전체 반환·적격 중앙 비영 정산/지원 멀티노드 →
   동일 actual 공식 offline API/CLI/worker 사용자 여정 → 배포/장애/복구/RPO/RTO/고정 RC·최종 전체 회귀다.
4. **보존할 수용 부채:** v400 creator/source 재시작·v397 publication·v396 종료 실패는 원인 미확정으로 남는다.
   새 부분 통과·이번 초기 TEST/정적 실패 보정과 구분하고 원래 결과를 보존한다.

actual 효과 전 현재 환경·권한·영향을 확인한다. 이번 host/권한/GPU/managed DB/Unknown 변경·보존35DB 접촉은 없다.
중앙 usage/release·원장/Credit·CAS/불변 감사·Unknown/slot을 유지한다. 첫 배포판 미완료다.

## v0.401 이력

[현재 상태](../../design/status.md)/[설계](../../design/runtime-gpu-cri-recovery-v0401.md)/[검증](../../evidence/runtime-gpu-cri-recovery-v0401-2026-10-07.json).

기준 `1d2c8bb617adc468328222d42797d174a1416083`/개발 v0.401/schema062.
marked GPU의 명시적 중앙 입력 전달·single mask·서명 origin 후검사·활성화 I/O 정책 pin을 연결했다.
same original runtime/lease의 서비스 복원이며 **전체 owner 소실 후 정리 복구는 아니다**.
현재 권한/CAS/원래 이력·중앙 회계/Unknown을 유지한다. 실제 결과·수집/실행 수는 검증 JSON을 따른다.

1. **P1-O3 전체 original owner/Owned 복구:** trusted cleanup actor로 원래 signed parent/root/app/native
   graph를 복구한다. 기존 GPU kernel custody는 live creation lease를 요구하므로 dead creator를 새 owner로
   치환하지 않는다. 원래 root 프로그램 ID/시간/owner·unit invocation·cgroup inode·PID birth/boot와
   현재 중앙 Owned 권한을 I/O 전후 확인한다. 원래 전체 member 범위가 불명확하면 parent/root를 정리하지 않는다.
   creator 소실/PID·inode 재사용/권한 철회/다중 cleanup 경쟁/복구 중 재시작·설치본을 검증한다.
2. **P1-O3 trusted 운영 builder/actual:** builder에 최종 승인 spec/native/root/bundle/manager와
   원래 runtime/lease/shim을 제공하여 concrete GPU current를 같은 member factory에 처음부터 적용한다.
   기존 issuer만 driver-FD/grant/Open을 검사한다. fresh 실제 대상·권한·영향을 확인하고 GPU 집행/철회/
   race/restart/전체 반환을 검증한다. 새 creator 채택/이름 matching/CPU fixture fallback/foreign FD whitelist는 없다.
3. **수용 부채:** v400 source 재시작·v397 publication·v396 종료 실패는 원인 미확정으로 보존한다.
   이번 TEST CID 입력 실패와 구분하며 새로운 부분 통과로 기존 실패를 덮지 않는다.
4. **actual P1→P2→P3:** 적격 중앙 비영 정산/지원 멀티노드 → 동일 actual 공식 offline API/CLI/worker
   사용자 여정 → 배포/장애/복구/RPO/RTO/고정 RC·최종 전체 회귀다.

fresh read-only 대조에서 UID/boot·Ready2/GPU 각1·system Pod 생성 권한을 확인했다. 실제 GPU 수용은 아니다.
이미 승인된 동일 host 조합을 다시 묻지 않으며 실제 효과 직전 현재 대상/권한/영향을 대조한다.
host/mount/RBAC/NET/BPF/GPU/managed DB/Unknown 변경0·보존35DB 접촉0·첫 배포판 미완료다.
Unknown/Credit/slot 강제 해제·중복 회계기·선택 기능·합성 actual 승격 없이 필수 순서를 따른다.

## v0.400 이력

[현재 상태](../../design/status.md)/[설계](../../design/runtime-gpu-current-v0400.md)/[검증](../../evidence/runtime-gpu-current-v0400-2026-10-07.json).

기준 `d31eae54dff142a554241f1946e803638bd35736`/개발 v0.400/schema062.
concrete GPU current의 첫 node/bootstrap binding·같은 original kernel/deadline·head/ACK·중앙 origin 연결은 로컬 구현됐다.
allocation은 기존 issuer만 공급하며 slow driver I/O 뒤 같은 current를 다시 검사한다. 새 권위/회계기는 없다.
관련26파일 source942/942·새 wheel-only942/942·추가35건 양쪽 통과·원래 Popen 모두 terminal이다.
fresh offline/새 /tmp PG 재시작6/dump restore·정적/보호 검사 통과다. 전체10,548은 수집만이다.
same runtime/lease metadata 복원과 Owned reader 검증은 **전체 owner/Owned 효과 graph 복구가 아니다**.

1. **P1-O3 전체 original owner/Owned 복구:** creator 소실 뒤 fresh 실행과 정리를 분리하고 원래 signed
   parent/root/app/native graph를 trusted cleanup actor가 검증·복구해야 한다. 새 creator 채택/이름 matching/
   Unknown 재실행은 없다. 현재 권한 철회·PID/inode 재사용·다중 cleanup 경쟁·복구 중 재시작·설치본을 시험한다.
2. **P1-O3 trusted 운영 설치 적용/actual:** 기존 builder가 concrete 설치의 original controller/shim,
   final spec/native path/manager 입력을 제공하도록 연결하고 현재 환경·권한·영향을 재확인한다.
   같은 기존 issuer/driver-FD·root→deadline→grant/Open/source를 실제로 수용한다. CPU/fixture fallback,
   foreign FD whitelist·중복 allocator/회계기 없이 집행/철회/race/restart/전체 반환을 검증한다.
3. **수용 부채:** 첫 source940통과/2실패 중 head 오류 타입은 보정했고 creator/finish 실패는 원인 미확정이다.
   단일 및 새 묶음 통과로 원래 실패를 덮지 않는다. v396/v397 실패도 보존하고 재발 시 원래 단계 진단을 대조한다.
4. **actual P1→P2→P3:** 적격 중앙 비영 정산/지원 멀티노드 → 동일 actual 공식 offline API/CLI/worker 여정 →
   장애/복구/RPO/RTO/고정 RC·최종 전체 회귀다.

이번 actual/보존35DB 접촉0·첫 배포판 미완료다. 이미 승인된 동일 host 조합은 재요청하지 않는다.
Unknown/Credit/slot 강제 해제·선택 기능·합성 actual 승격 없이 첫 배포판 필수 순서를 따른다.

## v0.399 이력

[현재 상태](../../design/status.md)/[설계](../../design/runtime-gpu-deadline-kernel-v0399.md)/[검증](../../evidence/runtime-gpu-deadline-kernel-v0399-2026-10-07.json).

기준 `fa9280396fa1308a42d3f7086ed6a5eace45e60e`/개발 v0.399/schema062.
원래 GPU deadline kernel producer를 기존 signed journal/OS installer/private manager에 연결했다.
최초 capture·동일 pidfd/group 이관·signed original 복원이며 legacy 승격/CPU 양성 fallback 없음이다.
현재 권한·CAS·손실 뒤 handles/Unknown·중앙 회계 유지다. full GPU current/전체 owner 복구는 미완료다.
관련21파일 source732/732·새 wheel-only732/732·추가32건 양쪽 통과다. 원래 Popen 모두 terminal이다.
새 offline/새 /tmp PG 재시작6/dump restore·정적/보호 검사 통과다. 계획·SHA는 검증 자료를 따른다.
전체418파일10,513은 수집만이다. 과거 미확정 실패는 새 통과로 대체하지 않는다.

1. **P1-O3 concrete GPU current 연결:** 처음 node/bootstrap 전 설치가 원래 controller/shim/view,
   binary/root/bundle/reader provenance를 pin하고 기존 issuer/driver-FD·signed GPU kernel/deadline·
   source head/ACK·현재 중앙 권한을 AND로 연결해야 한다. 최초 pre-CID→final target 계약을 유지한다.
   새 positive callback/fixture/CPU fallback·별도 authority/회계기·foreign FD whitelist는 없다.
   current I/O 도중 권한/원래 handles/plan 변동, publication 손실, race, metadata 재시작, 새 설치본을 시험한다.
2. **전체 original owner/Owned 복구:** creator 소실 후 fresh 실행 조건과 정리를 분리하고 원래 signed
   parent/root/app/native graph를 trusted cleanup actor가 복구해야 한다. 새 creator 채택/이름 matching/
   Unknown 재실행은 없다. 권한 철회·parent/PID 재사용·다중 정리 경쟁·복구 중 재시작을 검증한다.
3. **기존 수용 부채:** v397 publication/v396 종료 실패는 원인 미확정이며 원래 원문을 보존한다.
   재발 시 최초 단계 snapshot과 대조하되 진단 부가 기능/동일 사례 반복으로 필수 운영 구현을 미루지 않는다.
4. **actual P1→P2→P3:** 실제 GPU 집행/철회/race/restart/전체 반환·적격 중앙 비영 정산/지원 멀티노드 →
   동일 actual 공식 offline API/CLI/worker 여정 → 장애/복구/RPO/RTO/고정 RC·최종 전체 회귀다.

동일 승인 host 조합은 재요청하지 않으며 actual 효과 직전 현재 대상/권한/영향을 대조한다.
Unknown/Credit/slot 강제 해제·선택 기능·fixture 실제 수용 승격 없이 첫 배포판 필수 순서를 따른다.

## v0.398 이력

[현재 상태](../../design/status.md)/[설계](../../design/runtime-source-diagnostic-v0398.md)/[검증](../../evidence/runtime-source-diagnostic-v0398-2026-10-07.json).

기준 `050f34d9de6901fc0efe754b250a9b480578aae0`/개발 v0.398/schema062.
원래 source owner의 최초 실패 단계·순번·시간을 제한적으로 보존하는 로컬 구현과 31건 추가 시험을 묶었다.
현재 권한·기존 제한·CAS·원래 시도/자원·중앙 회계·Unknown은 변경하지 않았다.
관련11파일 source287/287·새 wheel-only287/287·추가31건 양쪽 통과다. 전체10,481은 수집만이다.
이전 실패는 원인 미확정으로 보존하며 TEST 관측/새 통과로 원래 실패를 지우지 않는다.

1. **P1-O3 운영 provider/전체 원래 수명:** native-current/driver-FD를 기존 issuer/kernel/journal에
   연결하고 전체 original owner/Owned parent/root/app 복구를 실패/경쟁/재시작·설치본으로 검증한다.
   처음 node/bootstrap 전 current binding과 원래 grant/독립 deadline/source의 provenance를 유지한다.
   CPU/fixture 양성 fallback·새 상태 권위·회계기·foreign FD whitelist는 없다.
2. **기존 실패의 수용 부채:** v397 publication 거절과 v396 종료 실패는 미재현·원인 미확정이다.
   재발 시 원래 단계 snapshot과 보존 원문을 대조하며 수락한 효과를 취소/재실행하지 않는다.
   동일 사례 반복이나 진단 부가 기능만으로 필수 운영 구현을 미루지 않는다.
3. **actual P1:** GPU 집행/철회/race/restart/전체 반환 → 같은 적격 중앙 비영 정산/지원 멀티노드.
4. **P2→P3:** 동일 actual 공식 offline API/CLI/worker 여정 → 장애/복구/RPO/RTO/고정 RC·최종 전체 회귀.

이미 승인된 같은 host 조합은 재요청하지 않으며 실제 효과 직전 대상·현재 권한·영향을 대조한다.
Unknown/Credit/slot 강제 해제·선택 기능·과거 fixture actual 승격 없이 첫 배포판 필수 순서를 따른다.

## v0.397 이력

[현재 상태](../../design/status.md)/[설계](../../design/runtime-accept-readiness-v0397.md)/[검증](../../evidence/runtime-accept-readiness-v0397-2026-10-07.json).

기준 `360227c8adabdb22945283741f6f6f3f42dd8ca0`/개발 v0.397/schema062.
최초 running 잠금과 검증 완료를 구분하는 경합 보정은 기존 accept_ready로 구현했다.
source18파일472/472·새 시작8건 통과, 설치본7파일186건은185통과/1실패·새 시작8건 통과다.
전체417파일10,450은 수집만이다. 로컬 offline 설치/새 /tmp PG API/CLI/worker 재시작6/dump restore와 정적/보호 검사 통과다.
이번 실제 클러스터/host/managed DB/Unknown 변경은0이며 actual GPU/P2/P3/RC 미완료다.

1. **P1-O3 설치본 CPU source publication 거절의 단계 진단·보정:** readonly parent[457] line367의
   rejected=True 원문을 보존한다. 같은 설치본 단일 진단 통과는 묶음 실패 해결이 아니다.
   기존 소비된 시도·원래 자원·현재 권한·5초 계약을 유지하며 실패/경쟁/재시작과 설치본 회귀로 검증한다.
   과거 v396 종료 실패 원인은 미확정이며 이번의 시작 경합이나 publication 실패와 섞지 않는다.
2. **P1-O3 운영 provider/전체 원래 수명:** native-current/driver-FD를 기존 issuer/kernel/journal에
   연결하고 전체 original owner/Owned parent/root/app 복구를 시험한다. 새 회계기/권위/fixture 양성 우회는 없다.
3. **actual P1:** GPU 집행/철회/race/restart/전체 반환 → 같은 적격 중앙 비영 정산/지원 멀티노드.
4. **P2→P3:** 동일 actual 설치의 공식 offline API/CLI/worker 여정 → 장애/복구/RPO/RTO/고정 RC와 최종 전체 회귀.

이미 승인된 같은 host 조합은 재요청하지 않는다. 실제 효과 전 원래 UID/boot/held resources/영향을 대조한다.
Unknown/Credit/slot 강제 해제·선택 기능·과거 fixture의 actual 수용 승격 없이 첫 배포판 필수 순서를 따른다.

## v0.396 이력

[설계](../../design/runtime-gpu-host-member-v0396.md)/[검증](../../evidence/runtime-gpu-host-member-v0396-2026-10-07.json).

2026-10-07 KST, 기준 `2684cd9`/개발 v0.396/DB schema062.
trusted `runtime.member_plan`에서 원래 pre-CID lease/runtime/policy를 설치 builder에 전달하고
identity-pinned member 생성 전에 managed factory 쌍을 검사한다. 같은 creator/daemon/listener/source를
재사용한다. builder I/O는 한 번 소비하고 반환된 원래 자원은 후검사 전 보존한다. 재생성/채택/fallback 없음이다.
원래 parent inode·입력 참조·host/lease 현재성을 검사하고 검사 도중 변경 및 publication 뒤 equal-policy
교체도 거절한다. 중앙 usage/release·원장·Credit·원래 root/member claim/outbox/Unknown 보존이다.
원래 lease에 단일 builder 참조를 보존해 계획 재조립/교체/clear를 거절한다. 같은 host gate는 lease에서 한 번 검사한다.
새 lease/DB/table/키/회계기/positive current/driver provider/console 없음이다.
고정 source1,248·관련60파일 **2,308 수집/실행, 2,307 통과, 1 실패, 0 오류, 0 skip**다.
비중복 통과394/599/546/768·원래 네 Popen 모두 terminal·소스 전후 동일·934.399초다.
관련 회귀는 전체 통과하지 않았다. 실패 함수는 `test_actual_local_source_publishes_same_owner_and_post_mount_first_factory`이며 원래 실패를 보존했다.
부하 분리/Go 의존성 TEST 컴파일 cache만으로 관련 metadata 수명 실패가 해결되지는 않았다.
최신 실패는 prepared를 통과하고 finished-denied 관측에서 error가 나온 metadata 종료 단계다. 실제 GPU 효과의 증거는 아니다.
기존 control diagnostic과 단계별 원문 시험 결과를 대조하며 원래 실패를 보존한다.
최초 accept 검증 전 running lock이 잡히는 코드 경계는 확인했지만 이 실패의 원인이라는 증거는 아직 없다.
설치/단일 사례 통과로 이 source 실패를 덮거나 실제 클러스터 수용으로 올리지 않는다.
전체417파일 **10,442은 수집만**이며 전체 회귀 실행/통과0다. 예비/설치 수는 합산하지 않는다.
새 wheel-only721/721·unique721·제품 module366 새 prefix·개발 제품 bridge 없음이다.
fresh offline7제품/31의존성/27entrypoint/609payload·새 /tmp PG 공식 API/CLI/worker 재시작6/dump restore,
Ruff·format1,079·비증분 mypy533·보호63/11/45/native62/history 통과다.
실제 로컬 Go/store/pidfd/thread가 같은 managed 첫 factory/runtime/policy에 도달한다.
host/PID1/S1/배치 양성은 명시적 TEST이며 prepare_native는 GPU 효과 전 TEST 거절한다.
metadata owner 재시작은 같은 plan/member/source/lease를 보존한다. 전체 creator/parent/root/app 복구는 아니다.
actual GET 2026-10-07T00:39:07.441929+00:00·FD census 2026-10-06T22:38:14.201405+00:00·읽기 전용 exec2다.
원래 UID/boot/Ready2/privileged RO helper·pods/exec 권한·전후 metadata를 재확인했고 보존35DB/host/NET/RBAC/DB/Unknown 변경0다.
GPU FD owner는 workstation1 3/spark6·미독0·device major195/235/238 및195/500/503이다.
해당 표본에서 관리 parent 밖 기존 FD를 확인했다. 종료/이동/whitelist 없이 보존하며 이 표본을 현재 GPU allocation/fence/전체 반환의 증거로 해석하지 않는다.
새 공급 경로의 actual image/payload/native pair 배포·GPU 집행/철회/물리 반환/정산 수용은 아직 없다.
다음 **P1-O3 원래 source/launch metadata 수명 실패의 단계별 진단·보정·재검증**을 먼저 수행한다.
이후 운영 native-current/driver-FD provider와 전체 original owner/Owned parent/root/app 복구를 이어간다.
이어 actual GPU 집행/철회/race/restart/전체 반환→same 적격 중앙 비영 정산/지원 멀티노드→동일 actual P2 여정→P3 복구/RPO/RTO/고정 RC·최종 전체 회귀다.
첫 배포판 미완료·기존 승인 조합 반복 요청/Unknown timeout 해제/새 tenant/중복 회계기 없음이다.

## v0.395 우선 진행

[설계](../../design/runtime-gpu-host-native-v0395.md)/[검증](../../evidence/runtime-gpu-host-native-v0395-2026-10-07.json).

2026-10-07 KST, 기준 `86804e3`/개발 v0.395/DB schema062.
managed GPU 첫 CRI worker를 동일 runtime/policy→기존 root→deadline anchor/timer→원래 issuer grant/Open/source에
연결했다. 원래 node/bootstrap은 효과 전에 보존하고 같은 S1은 worker 전용 read-only 연결로 재검사한다.
writable SQLite thread affinity·same creator/runtime 잠금·현재 중앙 권한/원래 kernel/custody·CAS를 유지한다.
typed host admission은 deny-only다. 같은 fresh 효과는 intent 뒤에도 재검사하지만 retained Unresolved 읽기와
Known/Owned 정리는 새 생성/source/admission에 의존하지 않는다. 재실행/fallback/Unknown 삭제는 없다.
새 DB/table/키/회계기/console 없음·기존 중앙 usage/release·원장·Credit·원래 claim/outbox/Unknown 보존이다.
고정 source1,246·관련56파일 **2,195 수집/실행/통과**·실패/오류/skip0이다.
비중복623/443/702/427·원래 네 Popen exit0·소스 전후 동일·787.029초다.
전체416파일 **10,413은 수집만**이며 전체 회귀 실행/통과0이다. 예비/이전 source/설치 수는 합산하지 않는다.
새 wheel-only494/494·unique494·제품 module361 새 prefix·development product bridge 없음이다.
fresh offline7제품/31의존성/27entrypoint/608payload·새 /tmp PG 공식 API/CLI/worker 재시작6/dump restore,
Ruff·format1,077·비증분 mypy532·보호63/11/45/native62/history 통과다.
실제 S1/SQLite·원래 ELF child/pidfd/thread를 쓰지만 root/PID1/배치/BPF/driver-FD 양성은 명시적 TEST다.
TEST Open/Ready/ACK/job done은 actual allocation/fence/물리 반환/중앙 정산 증거가 아니다.
actual22:04:53 UTC GET-only/exec0·원래 UID/boot/Ready2/helper 재확인·보존35DB/host/NET/RBAC/DB/Unknown 변경0다.
새 runtime factory를 actual image/payload/native pair에 배포하지 않았다. 이전 FD census는 새 검증이 아니다.
다음 **P1-O3 운영 enrollment/member의 typed runtime/policy 공급·native-current/driver-FD와 전체 original owner/Owned parent/root/app 복구**다.
이어 actual GPU 집행/철회/race/restart/전체 반환→same 적격 중앙 비영 정산/지원 멀티노드→동일 actual P2 여정→P3 장애/복구/RPO/RTO/고정 RC·최종 전체 회귀다.
첫 배포판 미완료·기존 host 조합의 승인 반복/새 tenant/별도 회계기/whitelist 우회 없음이다.

## v0.394 이력

[설계](../../design/runtime-gpu-host-stop-v0394.md)/[검증](../../evidence/runtime-gpu-host-stop-v0394-2026-10-07.json).

2026-10-07 KST, 기준 `096fa09`/개발 v0.394/DB schema062.
외부 trusted cleanup actor가 같은 원래 PID1/private stream과 S1 Known creator만 대상으로
Subscribe→StopIntent CAS→StopUnit 한 번→accepted Job→exact JobRemoved Result를 내구화한다.
원래 owner 소실 뒤 creator stop job을 기록하는 로컬 복구 경로이며 새 creator/daemon 채택은 없다.
새 host v2는 TERM-only/no SIGKILL/5초 정책을 명시하고 기존 v1 bytes/digest/속성을 보존한다.
private module CLI는 동일 S1 inode/snapshot을 재검사한다. host stop marker는 deny-only admission
표시이며 전체 native/member fence가 아니다. parent/root/app/GPU claim·기존 Unknown·예약/Credit/slot은 보존한다.
새 DB/table/키/소유 store/회계기/console entrypoint 없음·기존 중앙 usage/release·원장 경로 유지다.
고정 source1,243·관련48파일 **1,932 수집/실행/통과**·실패/오류/skip0이다.
비중복689/387/470/386·원래 네 Popen exit0·소스 전후 동일·628.944초다.
전체414파일 **10,383은 수집만**이며 전체 회귀 실행/통과0이다. 예비/초기/설치 수는 합산하지 않는다.
새 wheel-only464/464·unique464·제품 module360 새 prefix·development product bridge 없음이다.
fresh offline7제품/31의존성/27entrypoint/607payload·새 /tmp PG의 공식 API/CLI/worker 재시작6/
dump restore와 Ruff·format1,074·원래 개발 인터프리터 비증분 mypy531·보호63/11/45/native62/history 통과다.
실제 local AF_UNIX/libsystemd 신호·typed codec/SQLite를 사용하되 PID1/root/unit stop 양성은 명시적 TEST다.
JobRemoved done은 creator stop job 성공일 뿐 GPU 물리 반환/독립 fence/중앙 정산 증거가 아니다.
actual21:17:18 UTC GET-only/exec0·원래 UID/boot/Ready2/helper 재확인·보존35DB/host/NET/RBAC/DB/Unknown 변경0다.
실제 unit 생성/종료/BPF/GPU 집행 없음·이전 FD census와 image/payload/native pair는 새 수용으로 재검증하지 않았다.
다음 **P1-O3 운영 CRI/native-current/member 공급과 기존 Owned parent/root/app 수명·전체 owner 복구**다.
이어 actual GPU 집행/철회/race/restart/전체 반환→same 적격 중앙 비영 정산/지원 멀티노드→동일 actual
P2 공식 offline 사용자 여정→P3 장애/복구/RPO/RTO/고정 RC와 최종 전체 회귀다. 첫 배포판 미완료다.
같은 승인 범위는 반복 요청하지 않으며 Unknown/새 tenant/회계기/fallback으로 우회하지 않는다.

## v0.393 이력

[설계](../../design/runtime-gpu-host-runtime-v0393.md)/[검증](../../evidence/runtime-gpu-host-runtime-v0393-2026-10-07.json).

2026-10-07 KST, 기준 `e0b65b0`/개발 v0.393/DB schema062.
공식 host→원래 creator/daemon→동일 owner/기존 root installer·issuer 조립 API와 private module
CLI 조회/metadata supervisor를 구현했다. 같은 S1 SQLite에 daemon Intent/Known/StopIntent/Exited를
내구화하며 새 DB/키/table/회계기/console entrypoint는 없다. 종료는 새 admission과 분리하되
같은 original child/pidfd만 대상으로 한다. GPU claim/root installer slot과 Unknown은 보존한다.
startup 응답 유실의 명시적 child abort도 Unknown을 지우지 않으며 timeout 뒤 재신호/재생성은 없다.
고정 source1,239·관련46파일 **1,877 수집/실행/통과**·실패/오류/skip0이다.
비중복551/379/384/563·원래 네 Popen exit0·소스 전후 동일·628.877초다.
전체412파일 **10,328은 수집만**이며 전체 회귀 실행/통과0이다. 예비/초기/설치 수는 합산하지 않는다.
새 wheel-only409/409·unique409·제품 module358 새 prefix·development product bridge 없음이다.
fresh offline7제품/31의존성/27entrypoint/605payload·새 /tmp PG의 공식 로컬 API/CLI/worker 재시작6/
dump restore와 Ruff·format1,070·원래 개발 인터프리터 mypy529·보호63/11/45/native62/history를 통과했다.
실제 ELF/child/pidfd/S1를 사용하지만 root/PID1/배치 양성 및 GPU 조립 포트는 명시적 TEST다.
actual20:51:33 UTC GET-only/exec0·원래 UID/boot·Ready2/helper 재확인·보존35DB/host/NET/RBAC/DB/Unknown 변경0다.
최초 GET coarse assertion 거절과 같은 scope 진단/재확인을 모두 보존했다. 정확한 최초 원인은 미확정이다.
FD custody는 inode/소유권/mode/nlink/size/mtime/ctime을 검사하며 읽기로 바뀔 수 있는 atime과 구분한다.
이전 FD census와 플랫폼 image/payload/native pair는 새 수용으로 재검증하지 않았고 배포 변경도 없다.
다음 **P1-O3 전체 original owner/host unit 수명·정리 복구와 운영 CRI/native-current/member 공급**이다.
이어 actual GPU 집행/철회/race/restart/전체 반환→same 적격 중앙 비영 정산/지원 멀티노드→동일 actual
P2 공식 offline 사용자 여정→P3 장애/복구/RPO/RTO/고정 RC와 전체 회귀다. 첫 배포판 미완료다.
이미 승인된 host 조합은 반복 요청하지 않으며 Unknown/새 tenant/회계기/fallback으로 우회하지 않는다.

## v0.392 이력

[설계](../../design/runtime-gpu-host-install-v0392.md)/[검증](../../evidence/runtime-gpu-host-install-v0392-2026-10-07.json).

2026-10-07 KST, 기준 `cb0a81c`/개발 v0.392/DB schema062.
기존 S1 SQLite에 CID 전 parent/creator HostIntent·HostKnown을 내구화하고 인증된 PID1의
generated slice→새 single-threaded/childless SELF scope→원래 creator pidfd 순서를 구현했다.
unit mode=fail은 이름 충돌 조건이며 PID 소속 CAS가 아니다. 기존 daemon/task는 이동하지 않는다.
유실/Unknown은 metadata 일치로 채택·재생성하지 않고 Known은 같은 원래 birth/invocation/inode로 조회한다.
새 DB/키/회계기 없음·기존 host-free wire 유지·host Unknown 노출/Kube-only rollback 차단이다.
고정 source1,236·관련44파일 **1,815 수집/실행/통과**·실패/오류/skip0이다.
비중복506/364/369/576·원래 네 Popen exit0·소스 전후 동일·662.880초다.
전체411파일 **10,307은 수집만**이며 전체 회귀 실행/통과0이다. 예비/초기/설치 수는 합산하지 않는다.
새 wheel-only347/347·unique347·제품 module350 새 prefix·development product bridge 없음이다.
fresh offline7/31/27entrypoint/603payload·공식 로컬 API/CLI/worker 재시작6/dump restore는
새 /tmp PG에서 통과했다. 원래 호스트 clean mypy527/Ruff·format1,067·보호63/11/45/native62/history 통과다.
sandbox mypy10오류와 초기 TEST selector coverage 오류는 별도 보존했고 mypy용 제품 source/type ignore 변경은 없다.
actual20:25:46 UTC GET-only/exec0·image350/payload9b8e9c8/pair365·host/NET/RBAC/DB/Unknown 변경0이다.
이전 FD census 미갱신·보존35DB 접촉0·PID1/root/배치/GPU 양성 조건은 TEST double다.
다음 **P1-O3 공식 pre-CID startup→원래 creator/daemon→root installer/issuer 조립·전체 owner
소실/원래 host unit 수명·정리 복구** 구현/시험이다. 운영 CRI/native/OS-current·driver/FD-export와
actual 집행/철회/race/restart/전체 반환→same 적격 중앙 비영 정산/지원 멀티노드→동일 actual
P2 공식 offline 사용자 여정→P3 복구/RPO/RTO/고정 RC가 남았다. 첫 배포판 미완료다.
기존 host 조합 승인은 반복하지 않으며 Unknown/새 tenant/회계기/fallback으로 우회하지 않는다.

## v0.391 이력

[설계](../../design/systemd-gpu-parent-v0391.md)/[검증](../../evidence/systemd-gpu-parent-v0391-2026-10-07.json).
private PID1 포트에서 실제 GPU Slice 속성이 거절되던 결함을 보정하고 exact parent metadata를 연결했다.
기존 closed deadline gate/CPU/legacy wire는 그대로이며 조회를 설치/할당/반환 권위로 올리지 않는다.
관련1,678 수집/실행/통과·실패/오류/skip0·원래 네 프로세스 exit0/소스 불변·586.797초다.
전체10,272 수집만·새 wheel-only299/299·module337 새 prefix·공식 로컬 offline 여정/복구 통과다.
정적/보호 검사·actual GET-only/exec0·보존35DB/Unknown 변경0이며 이전 FD sample은 갱신하지 않았다.
다음 **P1-O3 필수**는 original parent/creator 최초 설치·placement intent/result·전체 owner 복구와
공식 provider wiring이다. parent 현재 metadata 표본은 최초 설치의 original custody가 아니다.
CID 전 설치 기록과 나중 target-bound journal의 순서를 해결하되 새 키/소유 DB/회계기로 우회하지 않는다.
캡처한 creator 이동·Unknown 재발급·일반 system.slice/monitor whitelist fallback은 없다.
운영 CRI/native/OS-current/전체 driver/FD-export·지원 GPU 멀티노드와 실제 신규 GPU open 영향을
기존 host 승인과 대조해 집행/철회/race/restart/전체 물리 반환→same 적격 중앙 비영 정산/멀티노드를 검증한다.
이어 동일 actual P2 공식 설치·사용자 여정→actual P3 장애/복구/RPO/RTO/고정 RC다. 첫 배포판 미완료다.

## v0.390 이력

[설계](../../design/runtime-gpu-kernel-install-v0390.md)/[검증](../../evidence/runtime-gpu-kernel-install-v0390-2026-10-07.json).
원래 root installer의 Attempt/Program/Ready·효과 전 현재성/권한·불확실 재부착 차단과 동일 owner/
held FD의 metadata 복구를 구현했다. 기존 issuer/member grant/Open/source를 연결하며 새 회계기/키/DB는 없다.
관련1,536 수집/실행/통과·실패/오류/skip0·원래 네 프로세스 exit0·소스 불변·588.843초다.
전체10,226 수집만·actual GET-only/exec0이며 전용 예비33/33은 별도 기록이다.
새 wheel-only157/157·제품 module327 새 prefix·공식 로컬 offline 여정/복구·정적/보호 검사 통과다.
다음 **P1-O3 필수**는 원래 parent/creator 서비스 설치/placement intent/result·전체 owner 복구와
공식 installer/provider wiring이다. 원래 held root/parent 공급이 없는 현재 pilot에는 부착하지 않았다.
운영 kubelet ingress·독립 native/OS-current·완전 driver mapping/FD-export/지원 GPU 멀티노드와
root gate의 parent 밖 신규 open 영향을 기존 승인과 대조한 뒤 실제 access/철회/race/restart/전체 반환을 검증한다.
같은 적격 실행의 중앙 비영 정산/멀티노드→동일 actual P2→P3/RPO/RTO/고정 RC 순서다.
Program 없는 Unknown을 발견/새 creator로 채택하거나 예약·Credit·slot을 해제하지 않는다. 첫 배포판 미완료다.

## v0.389 이력

[설계](../../design/runtime-gpu-slice-v0389.md)/[검증](../../evidence/runtime-gpu-slice-v0389-2026-10-07.json).
전용 GPU slice의 plan/OCI/compiler/handoff/설치/복구 경로와 controller→원래 allocator를 연결했다.
systemd 이름 계층과 효과 후 mTLS 응답 실패를 보정했다. legacy/CPU/과거 receipt는 자동 변경하지 않는다.
관련1,503 수집/실행/통과·실패/오류/skip0·원래 네 프로세스 exit0·소스 불변·546.786초다.
전체10,193은 수집만·actual preflight는 GET-only다.
새 wheel-only124/124·제품 module325 새 prefix와 로컬 offline API/CLI/worker 재시작6/dump restore,
정적/보호 검사는 통과했다. 최초 TEST namespace 설치 수집 오류는 제품 실행0으로 따로 보존한다.

다음 **P1-O3 필수**는 원래 node parent/creator/root boundary installer의 intent/result·원래 inode/
program/namespace/lease·불확실 효과/복구를 구현하는 것이다. 실제 creator placement와 이 경로/issuer
공급·운영 kubelet ingress·독립 GPU native/OS-current·전체 driver/FD-export/멀티노드 호환성을 연결한다.
단순 slice 생성/현재 inode/새 matching daemon을 권위로 채택하거나 Unknown을 재발급하지 않는다.
이전 실제 GPU FD sample을 현재 권위로 올리지 않으며 기존 Pod/host service/사용자 세션의 영향·복구를
이미 승인한 host 조합과 대조한다. 무조건 종료/whitelist/broad parent fallback은 없다.
actual attach/access/우회/deadline/철회/race/restart/전체 context 반환→same 중앙 비영 정산/멀티노드→
동일 actual P2→P3/RPO/RTO/고정 RC 순서다. 첫 배포판 미완료·보존35DB/Unknown 변경0이다.

## v0.388 이력

[설계](../../design/runtime-gpu-allocation-v0388.md)/[검증](../../evidence/runtime-gpu-allocation-v0388-2026-10-07.json).
원래 creator/journal의 grant transaction에서만 Attempt/Open을 기록하고 같은 source/head/ACK에
재전송한다. allocation-current 하위 경로·전용 parent guard·FD-export 검사와 Known 복구 의미를 구현했다.
최종 관련986 수집/실행/통과·실패/오류/skip0·원래 네 프로세스 exit0/소스 불변·새 설치98/98다.
전체10,167은 수집만·실제 GPU 수용은 미완료다. 이전·설치 수를 관련986에 합산하지 않는다.

다음 **P1-O3 필수**는 GPU anchor를 node/boot/cluster-bound 전용 slice로 라우팅하는 OS/OCI/plan,
원래 parent/creator/root boundary installer의 intent/result·실패 보존과 trusted controller의 device-allow
단계를 이 allocate transaction으로 연결하는 구현이다. 현재 system.slice 직속 anchor로는 실제 issuer가
거절되므로 broad parent로 fallback하지 않는다. 독립 GPU native/OS deadline-current·운영 kubelet ingress와
전체 driver capability mapping·원래 승인 OCI FD-export/ABI 및 필수 멀티노드 호환성을 함께 검증한다.
현재 actual FD owner는 workstation1 3/spark6이며 persistence/Pod와 spark UID126 세션3을 포함한다.
원래 UID/boot/inode·운영 영향/복구를 기존 승인과 대조하고, 무조건 종료/monitor whitelist/Unknown 우회는 없다.
원래 creator/claim/lease/root pin을 유지하는 metadata 복구와 전체 owner recovery를 구분한다.
후자는 새 index/daemon으로 Unknown을 재발급하는 복구로 대체하지 않는다.
actual attach/access/FD 우회/deadline/철회/race/restart·전체 generation/context 물리 반환 → same 적격 실행의
기존 usage/release·원장·Credit 비영 정산/지원 GPU 멀티노드 → 동일 actual P2 → actual P3/RPO/RTO/고정 RC다.
v386 source 반복 시작 안정성 조건도 남긴다. actual image350/payload9b8e9c8/pair365 유지·보존35DB 접촉0이다.
동일 host 조합 승인 반복/새 회계기/키/소유 DB·선택 기능 없음·첫 배포판 미완료다.

## v0.387 이력

2026-10-07 KST, 기준 `c7d8049`/개발 v0.387/DB schema062.
[설계](../../design/runtime-device-boundary-v0387.md)/[검증](../../evidence/runtime-device-boundary-v0387-2026-10-07.json).
GPU managed-parent ancestry 정책/effective readback primitive를 구현했다. 관련659/659·fresh 설치96/96·
전체10,069 수집만·실제 두 node 미부착 verifier4를 구분한다. 실제 issuer/current/운영 CRI는 여전히 미구현이다.

다음 **P1-O3 필수**는 original host cgroup namespace/parent FD·absolute level·전체 driver mapping과
existing 중앙 예약/current·creator/journal custody를 공유하는 actual exclusive allocation issuer/current다.
원래 effect/result와 source Open publication을 연결하고 receipt/관측 시각/fixture에서 Open을 만들지 않는다.
새 authority store/회계기/default-positive callback으로 대신하지 않는다. 운영 kubelet/native ingress도 필수다.
전역 GPU 경계는 Operator/plugin/exporter·host graphics/CUDA·다른 Pod의 신규 접근에 영향을 준다.
부착 전 exact 대상/원래 FD/context·실패 보존/복구를 승인된 host 조합과 대조한다. 동일 승인 질문을 반복하지 않는다.
실제 root/member attach/access·FD 전달 우회·deadline/철회·race/restart·전체 generation/context 반환을
검증한 뒤 같은 적격 실행의 기존 usage/release·원장·Credit 비영 정산·지원 GPU 멀티노드를 수용한다.
v386 미재현 최초 source Begin 거절의 actual 반복 시작 안정성 조건도 유지한다.
이어 동일 완전 offline 설치의 actual P2 공식 API/CLI/worker 사용자 여정 → P3 복구/RPO/RTO·고정 RC다.
actual image350/payload9b8e9c8/pair365 유지·Unknown/보존35DB/SQL·lock·원본/동결 자료 변경0·첫 배포판 미완료다.

## v0.386 이력

2026-10-07 KST, 기준 `df741b5`/개발 v0.386/DB schema062.
[설계](../../design/runtime-gpu-create-start-v0386.md)/[검증](../../evidence/runtime-gpu-create-start-v0386-2026-10-07.json).
원래 승인 Create 원문/sandbox config→같은 pre-CID plan/creator lease의 CID→Start를 연결했다.
원래 CID/sandbox/Pod/destination·단일 IO·worker 재시작·유실/timeout/변조 거절을 유지한다.
`running` lock과 최초 검사 완료를 구분한 transport `accept_ready`/no-IO preflight를 보강했다.
이 표시는 native Ready/GPU/current 권위가 아니며 원래 source/full OCI/중앙/native/회계는 그대로다.
고정 source1,219·관련13파일 **320 수집/실행/통과**·실패/오류/skip0·비중복159/161 원래
두 Popen exit0·source 전후 동일·566.239초다. 전체404파일 **9,973은 수집만**이다.
새 wheel-only47/47·제품 module321 새 prefix·offline7/31/entrypoint27/payload593·공식 로컬
API/CLI/worker 재시작6/dump restore·clean mypy517/Ruff·format1,050·보호63/11/45/native62/
history/원래 CRI proto·descriptor를 확인했다. 초기/임시/진단/설치 수는 최종320에 합산하지 않는다.
초기37의 helper3실패→37/37·첫 임시289의 선언 변조 teardown1실패/mypy2오류를 보정했다.
후속289의 기존 IO10 최초 source Begin1실패·독립 진단2/2·제어된 준비 경합2/2도 따로 보존한다.
단일 source 거절의 정확한 원인은 미재현이며 준비 경합이 그 원인이라고 단정하지 않는다.
실제 RC에서 source 시작 반복 안정성을 검증할 조건에 남긴다. TEST Python gRPC server는 held Go
daemon 자체가 아니며 foreign receipt는 합성 guard다. 같은 Create/Start→원래 Go source→full
factory의 TEST native 거절 proof는 wrapper 밖에서 확인한다. 실제 GPU/운영 kubelet/P2/P3/
RPO/RTO/RC 수용·첫 배포판 완료가 아니다.
actual pilot GET은 16:48 UTC 승인 UID/boot·두 노드 Ready·helper 신원만 재확인했다.
GPU allocator/current/반환/중앙 정산은 재확인하지 않았다. actual exec/변경/DB·보존35DB 접촉0·
image350/payload9b8e9c8/pair365 유지다. 다음 **P1-O3 실제 GPU issuer/current·원래 생성 경로의
운영 설치/kubelet 진입점 구현/실패·경쟁·재시작 시험** → same 독립 GPU 집행/물리 반환·비영
중앙 usage/release/원장/Credit·멀티노드 → 동일 actual P2/P3·고정 RC다.
Unknown/새 DB·tenant 우회/새 회계기/동일 승인 반복/선택 기능 없음이다.

## v0.385 이력

[설계](../../design/runtime-gpu-start-rpc-v0385.md)/[검증](../../evidence/runtime-gpu-start-rpc-v0385-2026-10-07.json).
같은 original plan/creator/lease의 GPU StartContainer sender를 구현했다. 두 client/32호출의 단일
attempt·worker 전 no-IO·응답 유실/재시작 거절·source/full factory의 로컬 TEST native 거절을 확인한다.
관련244 수집/실행/통과·실패/오류/skip0·원래 두 프로세스 종료/소스 불변·새 설치24/24다.
전체9,926은 수집만이다. 이전/초기/설치 수를 최종244에 합산하지 않는다. 응답/소켓/metadata를 실제 GPU/v5/
운영 kubelet/P2/P3/RC 수용으로 올리지 않는다. actual/보존35DB 변경0·첫 배포판 미완료다.
다음 P1-O3 필수는 실제 GPU allocation issuer/current provider 및 원래 승인된 CreateContainer
입력→운영 설치/kubelet CRI 진입점의 구현·기존 source/journal/중앙 현재성 연결·실패/경쟁/유실/
재시작 시험이다. 이어 same 독립 GPU deadline/fence/physical release·비영 usage/release/원장/Credit·
멀티노드 → 동일 offline P2 공식 API/CLI/worker → actual P3 복구/RPO/RTO·고정 RC다.
새 authority/회계기/과거 raw 소급/Unknown/새 DB·tenant 우회/선택 기능/동일 host 승인 반복 없음이다.

## v0.384 이력

[설계](../../design/runtime-gpu-plan-creator-v0384.md)/[검증](../../evidence/runtime-gpu-plan-creator-v0384-2026-10-07.json).
원래 pre-CID plan/store→같은 retained GPU lease와 검증된 최초 OCI bundle의 로컬 조립을 구현했다.
원문/creator/daemon/단일 builder와 metadata 재시작·변조/유실 후 소모를 유지한다.
고정 관련295 수집/실행/통과·비중복151/144 모두 종료·실패/오류/skip0·새 설치16/16이다.
전체9,902는 수집만이며 실제 GPU/P2/P3/RC 수용은 아니다. 초기·이전·설치 수를 최종295에 합산하지 않는다.
다음 P1-O3 필수는 실제 cooperating allocation issuer/current provider 및 운영 kubelet-facing CRI
진입점의 구현·원래 source/journal/중앙 현재성 연결·실패/경쟁/응답 유실/재시작 시험이다.
이번 metadata 조립을 actual allocator로 올리거나 handler 추가만으로 운영 CRI를 완료하지 않는다.
이어 same 실제 GPU 독립 deadline/fence/physical release·비영 중앙 usage/release/원장/Credit·멀티노드
→ 동일 offline P2 공식 API/CLI/worker 여정 → actual P3 복구/RPO/RTO·고정 RC다.
첫 배포판 미완료·actual/보존35DB 변경0·과거 Unknown/새 DB·tenant 우회/선택 기능 없음이다.

## v0.383 이력

[설계](../../design/runtime-gpu-creator-lease-v0383.md)/[검증](../../evidence/runtime-gpu-creator-lease-v0383-2026-10-07.json).
같은 원래 creator의 typed GPU application lease를 추가했다. CPU/GPU RPC 직렬화·callback/
양쪽 응답 유실 재전송 차단·source listener 소유 전 같은 held handle을 유지한다. metadata 조정은
allocation/current/fence 권위가 아니다. pre-CID plan/store→같은 GPU lease의 운영 설치 조립은 미구현이다.
원래 **이전 제품 v0.379/TEST v0.380** 전수9,854 수집/실행/통과·네 Popen exit0·source 동일을
확인한 뒤 수정했다. 새 고정1,214의 관련6파일140 수집/실행/통과·실패/오류/skip0·원래 모두 종료다.
새 전체401파일9,886은 수집만이다. fresh offline 공식 로컬 여정/복구·wheel-only32는 actual 수용이 아니다.
다음 필수 **P1-O3** 원래 인증 store/pre-CID plan·retained GPU lease/factory 설치 composition과
실제 cooperating allocation issuer/current provider·운영 kubelet CRI를 구현하고 실패/경쟁/응답
유실/재시작을 검증한다. 기존 source/journal/중앙 권한·usage/release/원장/Credit 재사용이다.
이어 same 실제 CPU/GPU 독립 집행·비영 정산/멀티노드 → 동일 P2 공식 여정 → actual P3 복구/
RPO/RTO·고정 RC다. actual 변경/보존35DB0·첫 배포판 미완료·Unknown/DB·tenant 우회 없음이다.

## v0.382 이력 / 제품 소스 v0.379 유지

[설계](../../design/runtime-declared-handler-audit-v0382.md)/[검증](../../evidence/runtime-declared-handler-audit-v0382-2026-10-07.json).
14:56:13 UTC 실제 CRI info는 두 노드 모두 nvidia/nvidia-cdi/runc/runhcs를 선언하고 플랫폼 native
runtime 선언/플랫폼 RuntimeClass는 없다. 앞선 생성 TOML/imports와 구분하며 basename을 binary
provenance·물리 반환/fence로 올리지 않는다. 기존 v5의 원래 Python creator pidfd/전체 사전 등록/
lease/current를 지키는 운영 CRI 연결과 실제 cooperating allocation issuer/current provider가
**P1-O3 필수 구현**이다. RKE2 handler 추가만으로 완결하거나 supplied 계약을 완료로 보지 않는다.
source/journal/중앙 usage/release·원장·Credit 재사용·새 권위/회계기/소급 raw 없음이다.
고정1,213/400파일9,854 전수는 원래 session86159 실행 중·최종 수 미확정·재시작0·새 pytest0다.
원래 전수 종료/보정 → 실제 issuer/운영 CRI 구현·실패/경쟁/재시작 시험 → same CPU/GPU 독립
집행·비영 정산/멀티노드 → 동일 offline P2 공식 여정 → actual P3 복구/RPO/RTO·고정 RC다.
이번 actual 변경/보존35DB0·첫 배포판 미완료다. 새로운 global RKE2/kubelet/endpoint 영향은
적용 전 기존 승인과 대조하되 승인된 동일 host 조합은 다시 묻지 않는다. Unknown/새 DB·tenant 우회 없음이다.

## v0.381 이력 / 제품 소스 v0.379 유지

[설계](../../design/runtime-current-provider-full-regression-v0381.md)/[검증](../../evidence/runtime-current-provider-full-regression-v0381-2026-10-06.json).
실제14:06:33 UTC 같은 scope/API350의 READ ONLY는 적격0/Unknown 예약·Credit1/usage·ledger0/
독립 allocation/release source·원문0이다. 지정 custody stat 부재를 반환/fence로 사용하지 않는다.
현재 GPU current는 공급 provider 계약이고 publisher/head·BPF open/OS metadata는 issuer를 대신하지
않는다. CPU 구체 reader와 구분해 P1-O3 **실제 cooperating allocator/current provider 구현·배포**를
다음 필수 작업으로 명시한다. 기존 journal/중앙 usage/release·원장·Credit을 재사용한다.
고정1,213/전체400파일9,854의 비중복4묶음은 실행 중·최종 실행/통과 수 미확정이다.
원래 session86159/네 Popen·PID/start ticks/log/XML/terminal을 이어 확인하고 재시작하지 않는다.
소스/TEST/native 변경0·mypy515/format1,044·보호63/11/45/native62/history·actual 변경0이다.
전수 terminal/결함 보정 → P1-O3 원래 allocation effect/result·Open/Owned/중앙 현재성·허용 actual
CNI/native → same CPU/GPU 독립 deadline/fence/physical release·비영 정산/멀티노드 → 동일
offline P2 공식 여정 → 실제 P3 복구/RPO/RTO·고정 RC다. Unknown/새 DB·tenant 우회·선택 기능
없음·첫 배포판 미완료다. 더 높은 host 권한만으로 없는 원래 원문을 만들지 않는다.

## v0.380 이력 / 제품 소스 v0.379 유지

[설계](../../design/runtime-product-client-budget-v0380.md)/[검증](../../evidence/runtime-product-client-budget-v0380-2026-10-06.json).
제품 client/IO10을 같은 원래 Go/source/full factory 경로에서 시험하는2건을 추가했다.
최종 관련20파일575 수집/실행/통과·실패/오류/skip0·원래 모두 종료다. client9.260/8.047초는
timeout 없는 로컬 negative 경로이며 actual positive/native/GPU 지연 수용이 아니다. 전체9,854는
수집만이다. 기존 제품/wheel/중앙 회계·timeout 조건을 그대로 유지하며 새 설치물0이다.
13:42:26 UTC actual READ ONLY는 적격0/Unknown 예약1·Credit1/usage·ledger0다. API/node 정상/
nodes2·GPU0 선언을 새 admission/물리 반환/fence·예산 격리로 올리지 않는다.
다음 필수 **P1-O3**: 원래 적격 독립 source/Owned/current를 기존 serving source/candidate/challenge/
attest/decide/usage/release/원장/Credit으로 복구한다. 허용된 actual CNI/caller/service/lease/native/
OS·positive 전체 IO10/Control5/metadata60·과거 Finish/Publish 원인/부하/실패/경쟁/재시작 →
same LWS 실제 CPU/GPU 독립 allocation/fence·비영 정산/멀티노드 → 동일 P2 공식 여정 → actual
P3/RPO/RTO/고정 RC 전수다. 첫 배포판 미완료·Unknown/SQL/새 DB·tenant 우회/선택 기능 없음이다.

## v0.379 우선 상태

[설계](../../design/runtime-executable-digest-v0379.md)/[검증](../../evidence/runtime-executable-digest-v0379-2026-10-06.json).
원래 full ELF hash를 bounded streaming으로 바꾸되 전체 bytes/전후 identity·완전 seal·현재성/
lease/CAS/native/중앙 회계·제품 CRI10/Control5/metadata60은 유지했다. cache/새 권위 없음이다.
새53 개발/설치 통과·최종 관련19파일573 수집/실행/통과·실패/오류/skip0·원래 모두 종료다.
전체399파일9,852는 수집만이다. 메모리 개선/작은 microbenchmark 시간 개선은 실제 예산 적합성/
과거 Finish/최초 Publish 원인 해결이 아니다. fresh offline 로컬 여정/복구는 actual P2/P3/RC 아님이다.
다음 **P1-O3**: 제품 전체 pipeline의 CRI10/Control5/metadata60 지연·부하/실패/경쟁/재시작과
과거 Finish/Publish 원인을 검증한다. 이어 원래 적격 source/Owned/current 중앙 복구·허용 actual
CNI/caller/service/lease/native/OS → same actual CPU/GPU 독립 authority·비영 정산/멀티노드 →
동일 offline P2 공식 여정 → actual P3/RPO/RTO/고정 RC 전수다. actual 접촉/변경0·첫 배포판
미완료·Unknown/새 DB·tenant 우회/선택 기능 없음이며 동일 host 승인을 반복하지 않는다.

## v0.378 우선 상태

[설계](../../design/runtime-control-observation-v0378.md)/[검증](../../evidence/runtime-control-observation-v0378-2026-10-06.json).
control ACK의 무한 send를5초 이하로 제한하고 동일 idle/짧은/nonblocking timeout을 복원했다.
새13건 baseline9 통과/4 실패·개발/설치 각각13 통과다. 계측82/81의 post-mount worker10.361초를
확인해 TEST 관측을 기존 응답 cap60초에 맞췄다. 제품 CRI10/Control5/metadata60·현재성/lease/
native/회계는 그대로이며 actual 지연 적합성은 미수용이다. 최종 관련257 수집/실행/통과·실패/
오류/skip0·원래 모두 종료,
전체9,799는 수집만이다. fresh offline 공식 로컬 여정/복구는 actual P2/P3/RC가 아니다.
다음 **P1-O3** 실제 CRI10/Control5/metadata60 지연 적합성·현재성 비용의 조건 보존 보정/
부하·실패·경쟁·재시작 회귀와 과거 Finish/최초 Publish 원인 → 원래 적격 source/Owned/current
중앙 복구·허용 actual CNI/native → same CPU/GPU 비영 정산/멀티노드 → 동일 P2/P3/RC다.
actual 접촉/변경0·Unknown/새 DB·tenant 우회/선택 기능 없음·첫 배포판 미완료다.

## v0.377 우선 구현과 미해결 부하 실패

[설계](../../design/runtime-daemon-reply-budget-v0377.md)/[검증](../../evidence/runtime-daemon-reply-budget-v0377-2026-10-06.json).
idle receive None과 각 ACK send5초를 분리하는 최소 제품 보정·baseline3 실패/보정3 통과/
설치3 통과·진단의 최초 assertion 보존 순수3건을 추가했다. 중앙/권위/회계/native는 유지한다.
최종 관련244 수집/실행·243 통과/1 실패·오류/skip0·모두 종료다. Finish는 성공했고 이후
post-mount 제어 완료의 TEST10초 관측 실패(`supply.py:189`)다. 이전 Finish 거절과 같다고
단정하지 않는다. 관련 전부 통과/부하 해결이 아니다.
전체9,786은 수집만·제품 mypy515/format1,041·보호 자료 보존·fresh offline 공식 로컬 여정/
복구는 모의 runtime/합성 외부 원문이다. actual 접촉/변경0·첫 배포판 미완료다.
다음 **P1-O3**: 이전 Finish/최초 Publish와 새 post-mount 관측 실패 단계 계측·원인 확정·최소
보정과 실패/경쟁/재시작 회귀를 수행한다. 성공할 때까지 재시도하거나 현재성 조건을 완화하지 않는다.
이후 원래 적격 독립 source/Owned/current 중앙 복구·환경/추가 NET 검토 충족 뒤 제한 actual
CNI/plugin/caller/service/lease/native/OS → same actual CPU/GPU 비영 중앙 정산/멀티노드 →
동일 P2 공식 사용자 여정 → actual P3/RPO/RTO/고정 RC다. Unknown/새 DB·tenant 우회 없음이다.

## v0.376 우선 진단 / 제품 v0.375 유지

[설계](../../design/runtime-cni-preflight-load-v0376.md)/[검증](../../evidence/runtime-cni-preflight-load-v0376-2026-10-06.json).
actual 고정 환경/설치 Python API 확인·Pod server dry-run 통과다. 추가 NET_ADMIN/NET_RAW 임시
Pod create는 자동 검토에서 실행 전에 거절됐다. 명시 추가 범위 질문은 응답 전이며 우회하지 않는다.
실제 Pod/Go·CNI trial/삭제/host·network·DB·Unknown 변경0·fresh 요청 이름 부재 확인이다.
독립 로컬 병렬74 수집/실행·73 통과/1 실패·오류/skip0·원래 모두 종료다. Publish 성공 뒤5.2초
지연한 Finish 거절이며 최초 Publish와 동일 원인으로 단정하지 않는다. 단독 trace1/1은 별도다.
제품/TEST/native 변경0·전체/새 offline0·보호63/11/45/native62/history 재확인이다.
다음 **P1-O3** 병렬 실패 원인/최소 보정/실패·경쟁·재시작 시험·추가 NET 범위 승인 후 현재 환경/
actual 제한 CNI 기술 검증·원래 source/Owned/현재 중앙 복구 → same actual CPU/GPU 비영 정산/
멀티노드 → 동일 P2 공식 여정 → actual P3/RPO/RTO/고정 RC다. 첫 배포판 미완료·Unknown 우회 없음이다.

## v0.375 이력

[설계](../../design/runtime-daemon-cni-privilege-v0375.md)/[검증](../../evidence/runtime-daemon-cni-privilege-v0375-2026-10-06.json).
제한 CNI 프로파일의 제품 구현·실제 TEST kernel/exec·실패/경쟁·fresh offline 로컬 검증을
완료했다. 최종 관련346/346·전체9,780은 수집만이다. actual host/network/권한/DB/Unknown 변경0다.
다음 **P1-O3**는 원래 적격 독립 source/Owned/현재 중앙 복구와 이 프로파일의 actual CNI/plugin/
original caller/service/lease/native/OS 연결이다. 11:35:49 UTC actual 적격0/Unknown1이며
기술적 namespace 권한을 새 admission/반환/fence 근거로 쓰지 않는다. native11cap과 추가 NET
효과를 기존 승인에 대조한다. 최초 병렬 Publish의 부하/실패 재현은 여전히 남는다.
same 적격 LWS actual full CPU/실패·복구 → GPU 독립 allocation/fence/비영 중앙 정산/멀티노드 →
동일 offline P2 공식 사용자 여정 → 실제 P3/RPO/RTO·고정 RC 전수다. 원래 Gap/Unknown을 유지하고
SQL/timeout/새 source·namespace·tenant·DB로 우회하지 않는다. 첫 배포판 미완료다.

## v0.374 우선 상태

[설계](../../design/runtime-regression-corrections-v0374.md)/[검증](../../evidence/runtime-regression-corrections-v0374-2026-10-06.json).
원래 전수는9,743 실행/9,736 통과·7 실패 항목/중복 teardown 오류1로 종료했다. 최소 type 보정/
TEST 종료·관측·inventory를 묶어 최종 관련331/331·mypy515·fresh offline 로컬 여정/복구를 확인했다.
현재 전체9,748은 수집만이며 실제 CPU/GPU/설치/RC 수용이 아니다. 이전 실패와 raw를 지우지 않는다.
다음 필수 **P1-O3**: 원래 적격 독립 원문/Owned/현재 중앙 복구와 실제 non-host-network CNI의
명시 제한 권한·영향을 연결한다. 최초 병렬 Publish 거절의 부하/실패 재현은 남는다.
현재 Unknown은 기존 serving source/candidate/challenge/attest/decide만 사용하며 SQL/timeout/
새 DB·namespace·tenant로 우회하지 않는다. 승인된 동일 host 조합은 반복 질문하지 않는다.
same 적격 actual LWS full CPU/실패·복구·부하 → GPU allocation/fence/비영 중앙 정산/멀티노드 →
동일 offline P2 공식 여정 → 실제 P3/복구/RPO/RTO·고정 RC 전체 회귀다. 첫 배포판 미완료다.

## v0.373 우선 상태

[설계](../../design/runtime-regression-preflight-v0373.md)/[검증](../../evidence/runtime-regression-preflight-v0373-2026-10-06.json).
고정 source1,207/394파일9,743 전수 회귀가 실행 중이며 원래 네 handle을 유지한다. terminal은
아직 없다. 전체 제품 mypy515 오류1은 원래 종료 후 보정한다. 제품/TEST/SQL/lock 변경0다.
actual Unknown 요청은 두 node/GPU0·현재 적격0/Unknown1/usage·ledger0다. 미확정 GPU 할당으로
단정하지 않으나 실제 노출/반환/fence 또는 Credit 해제 근거도 아니다. IO 전 current/Pod-LWS
검사는 이미 있으므로 중복 pre-CNI protocol 없이 실제 CNI privilege 연결을 검증한다.
다음 전수 종료/type 보정·관련 최종 시험/commit → **P1-O3** 원래 CPU Owned/현재 복구·CNI →
same 적격 LWS actual GPU allocation/fence/비영 중앙 정산·멀티노드 → 동일 offline P2 공식 여정 →
실제 P3/복구/RPO/RTO·고정 RC다. 단순 새 DB·tenant 우회/Unknown 강제 해제·반복 승인 없음이다.

## v0.372 우선 상태

[설계](../../design/runtime-current-admission-audit-v0372.md)/[검증](../../evidence/runtime-current-admission-audit-v0372-2026-10-06.json).
actual 두 node/API TLS 정상·현재 최소 적격 LWS0·기존 Cancel/기한 경과 Unknown1·독립 원문/
일반 복구 등록0다. 설치된 READ ONLY Credit은 가격 DML 전409로 새 예약을 거절한다. 이것은
공개 인증/admission 수용은 아니다. 일반 batch recovery는 serving-lws를 거절하며 기존 serving
정산 경로만 사용한다. 기존4시험 보존/별도4추가·최종 집중8/8·초기 variant213/213·전체9,743
수집만이다. 제품/새 wheel/pair/actual 설치/Unknown 변경0·첫 배포판 미완료다.
다음 필수 **P1-O3**: 원래 실행의 적격 독립 원문/signed Owned/현재 중앙 복구 근거를 확보한다.
현재 false인 조건에서 동일 admission/host 설치/helper를 반복하지 않는다. 별도 첫 설치 전환은
미확정 실행과 공유 physical pool·상위 예산 위험의 격리 근거/대상 결정이 먼저다. 단순 새
namespace/DB/tenant 우회·Unknown 강제 해제 없음이다. 독립 가능한 로컬 준비/회귀는 계속한다.
same 적격 LWS 실제 full CPU/복구·GPU 비영 중앙 정산/멀티노드 → 동일 offline P2 공식 여정 →
실제 P3/복구/RPO/RTO·고정 전체 RC다. 기존 host 조합 승인 반복/선택 기능 추가 없음이다.

## v0.371 우선 상태

[설계](../../design/runtime-original-daemon-process-v0371.md)/[검증](../../evidence/runtime-original-daemon-process-v0371-2026-10-06.json).
원래 daemon 단발 기동을 제품 Python으로 연결했다. same creator/held child·완전 sealed ELF/config·
Cap0/NNP1·원래 calling-thread view·FD 확보 전 Go 실행 금지·no preexec_fn/재기동이다. own 정리는
fresh admission과 분리하며 기존 signed Owned/중앙 회계를 유지한다. 관련573/573·신규41·전체
9,739 수집만·offline7/31/27/591·공식 v5 LOCAL Version/foreign 거절이다. 첫 병렬570/572를
보존하며 최종 통과를 actual 부하 해결로 올리지 않는다. actual pilot/DB/권한/Unknown 변경0다.
다음 필수 **P1-O3**: 현재 중앙/Credit·원래 실행의 독립 source/Owned 복구를 재대조하고 same
적격 LWS에 이 기동기/기존 service·lease/caller/CNI/native/OS/signed full CPU·deadline/단절/전체
manager 복원/철회/경쟁/부하를 연결한다. GPU allocation/fence·same LWS 비영 중앙 정산/멀티노드
→ 동일 offline P2 공식 API/CLI/worker 여정 → 실제 P3/복구/RPO/RTO·고정 전체 RC다. 취소 재실행/
소급 source·SQL/timeout/새 tenant·project 우회·같은 승인 반복·선택 기능 없음·첫 배포판 미완료다.

## v0.370 우선 상태

[설계](../../design/runtime-original-metadata-budget-v0370.md)/[검증](../../evidence/runtime-original-metadata-budget-v0370-2026-10-06.json).
metadata IO와 native5초 제어를 분리해 native101/101(525)·첫 병렬 Python266/266·새 official 두
arch pair/offline7/31/27/590을 통과했다. 전체9,698 수집만이다. actual 현재 최소 적격 LWS0/
독립 source0/Unknown1이며 native pair 설치·actual full CPU/GPU 정산은 미수용이다.
다음 필수 **P1-O3**: 독립 original source/Owned 복구·현재 중앙 권한·same 적격 LWS의 실제
pair/caller/lease/CNI/native/OS/signed full CPU/deadline/단절/manager 복원/철회/경쟁/부하/metadata
latency → GPU allocation/fence·같은 LWS 비영 중앙 정산/멀티노드/진척·ETA/중지/drain → 동일
offline P2 공식 여정 → 실제 P3 복구/RPO/RTO·고정 전체 RC다. 소급 source/취소 재실행·SQL/
timeout/새 tenant·project 우회·같은 승인 반복/선택 기능 추가 없음·첫 팀 배포판 미완료다.

## v0.369 우선 상태

[설계](../../design/runtime-original-sandbox-rpc-v0369.md)/[검증](../../evidence/runtime-original-sandbox-rpc-v0369-2026-10-06.json).
same creator/service/source에 단발 RunPodSandbox 로컬 구현·관련484/484·offline7/31/27/590을
완료했다. 전체9,698 수집만·첫 병렬482/484·동일 source rpc55 단독 통과를 구분한다. 기존 Go
metadata5초는 유지하며 실제 부하/예산 적합성은 남는다. actual/host/DB/Unknown 변경0다.

다음 필수 **P1-O3**: 독립 original source/Owned 복구·현재 중앙 권한과 same 적격 LWS의 실제 v5
ingress/caller/lease/canonical CNI/native/OS/signed first/full CPU/deadline/단절/전체 manager 복원/
철회/경쟁/부하(metadata IO 예산 포함) → GPU allocation/fence·같은 LWS 비영 중앙 정산/멀티노드/
진척·ETA/중지/drain → 동일 offline P2 공식 API/CLI/worker 여정 → 실제 P3 복구/RPO/RTO·고정 전체
RC다. 소급 source/취소 실행의 새 admission·SQL/timeout/새 tenant·project 우회·같은 승인 반복/
선택 기능 추가 없음이다. 첫 팀 배포판 미완료·모든 과거 Unknown 강제 해제는 종료 조건이 아니다.

## v0.368 우선 상태

[설계](../../design/runtime-native-access-live-v0368.md)/[검증](../../evidence/runtime-native-access-live-v0368-2026-10-06.json).
명시 native10+PTRACE/RO host root/RW parent의 actual 접근·세 effective cap 거절/복원·original
view/FD 복원을 통과했다. UID Pod1 정리·원문 보존·제품/TEST 변경0·이번 localpytest/전체RC0이다.
중앙 Unknown user-LWS 취소/기한 경과·독립 source/연결0·노출 tenant1/usage·ledger0는 유지한다.

다음 필수 **P1-O3**: 독립 original source/Owned 복구·현재 중앙 권한과 same 적격 LWS의 실제 v5
ingress/lease/CNI/native/OS/signed first/full CPU/deadline/단절/전체 manager 복원/철회/경쟁/부하 →
GPU·같은 LWS 비영 중앙 정산/멀티노드/진척·ETA/중지/drain → 동일 offline P2 공식 여정 → 실제
P3 복구/RPO/RTO·고정 전체 RC다. 이번 접근 성공을 취소 실행의 admission/새 authority로 바꾸지
않으며 Unknown 강제 해제/새 tenant·project 우회·같은 승인 반복 없음·첫 배포판 미완료다.

## v0.367 우선 상태

[설계](../../design/runtime-prestore-member-graph-v0367.md)/[검증](../../evidence/runtime-prestore-member-graph-v0367-2026-10-06.json).
같은 graph를 same lease/중앙 아래 원래 store 전에도 연결했다. 관련429/429·신규20·전체9,643
수집만·offline7/31/27/585다. actual Unknown user-LWS Cancel/ApiAbsent/기한 경과·독립 allocation/
release source/연결0·usage/ledger0·두 node 지정 custody metadata 부재다. 다른 실행의 부재/물리
반환이 아니며 Unknown/노출 보호를 유지한다. 과거 source 공백을 새 source로 소급하지 않는다.

다음 필수 **P1-O3**: 독립 original source/Owned 복구·현재 중앙 권한과 same 적격 LWS의 실제 v5
ingress/lease/CNI/native/OS/signed first/full CPU/absolute deadline/단절/전체 manager 복원/철회/
경쟁/부하 → GPU allocation/fence·같은 LWS 비영 중앙 정산/멀티노드/진척·ETA/중지/drain → 동일
offline P2 공식 API/CLI/worker 여정 → 실제 P3 복구/RPO/RTO·고정 전체 RC다. SQL/timeout/새 tenant·
project 우회·같은 승인 반복·선택 기능 추가 없음이다. 모든 과거 Unknown 해제를 별도 완료 조건으로
추가하지 않는다. 첫 배포판은 미완료다.

## v0.366 우선 상태

[설계](../../design/runtime-creator-source-lease-v0366.md)/[검증](../../evidence/runtime-creator-source-lease-v0366-2026-10-06.json).
동일 creator/source lease의 RPC/callback lock 연결·응답 유실/대기 replay 거절·worker restart·metadata
close 로컬 구현을 완료했다. 관련354/354·전체9,623 수집만·offline7/31/27/585다. actual READ ONLY
중앙은 Unknown 예약/Credit1씩·usage/ledger0·기존 LWS2 Cancel/기한 경과이며 새 admission0다.

다음 필수 **P1-O3**: 기존 Unknown 실행의 독립 allocation/fence 출처·signed Owned 복구를 현재
실제 상태와 대조한다. SQL/timeout/새 project로 우회하지 않는다. 같은 현재 적격 LWS에 v5 ingress/
lease/CNI/native/OS/signed first 연결·full CPU/absolute deadline/단절/전체 manager 복원/철회/경쟁/
부하 → GPU·비영 중앙 정산/멀티노드/진척·ETA/중지/drain → 동일 offline P2 공식 사용자 여정 →
P3 실제 복구/RPO/RTO·고정 전체 RC. 기존 승인 반복·선택 기능/새 회계기 추가 없음·첫 배포판 미완료다.

## v0.365 우선 상태

[설계](../../design/runtime-original-creator-v0365.md)/[검증](../../evidence/runtime-original-creator-v0365-2026-10-06.json).
원래 creator held pidfd로 전용 daemon 외부 gRPC/TTRPC 입구를 제한하는 구현/실제 Version 검증을
완료했다. Python141/141·native race95/95(515)·전체9,604 수집만·official offline 두 arch pair다.
same Root foreign/없는 FD 거절과 original child exit0·UID cleanup/원문·기존44artifact 보존을 확인했다.

다음 필수 **P1-O3**: same 중앙 LWS member/source owner/creation lease에 이 v5 입구와 canonical
CNI/original native/OS/기존 signed first/restore를 연결하고 full CPU/absolute deadline·단절/전체
manager 복원/철회/경쟁/부하를 실제 검증한다. 필요한 native capability/OS 영향은 기존 격리 pilot
승인과 대조하며 같은 승인 반복 없음이다. Version/creator 종료를 allocation/fence/물리 반환으로
올리지 않는다. GPU/LWS 비영 중앙 정산/멀티노드·진척/ETA/중지/drain → 동일 offline P2 공식 여정
→ P3 실제 복구/RPO/RTO·고정 전체 RC가 남는다. 첫 배포판 미완료·선택 기능/새 회계기 추가 없음이다.

## v0.364 우선 상태

[설계](../../design/runtime-installer-admission-access-v0364.md)/[검증](../../evidence/runtime-installer-admission-access-v0364-2026-10-06.json).
기존 CPU native access를 최초 source/listener 생성 전 재사용하는 보정을 완료했다. related335/335·
신규18·전체9,595 수집만이다. actual RO helper의 효과 없는 접근/세-cap early deny·원래 root pin/
44artifact 보존이 수용 범위이며 actual image350/nodepayload9b8e9c8/site-packages는 그대로다.

다음 필수 **P1-O3**은 same 중앙 LWS member/source owner·실제 sole creator·canonical CNI·original
native/OS·기존 signed first/restore custody 연결과 full CPU/absolute deadline/단절/전체 manager 복원/
철회/경쟁/부하다. 기존 three-cap original-view 승인은 유효하며 native 실행 capability·OS 효과 변경분은
기존 격리 pilot 승인과 대조한다. helper 권한 성공을 source/CPU/GPU grant로 쓰지 않는다.
실제 GPU allocation/fence/Open·같은 LWS 비영 중앙 정산/멀티노드·진척/ETA/중지/drain → 동일 offline
P2 공식 여정 → P3 실제 복구/RPO/RTO·고정 전체 RC가 남는다. 같은 승인 반복·선택 기능 추가 없음이다.

## v0.363 우선 상태

[설계](../../design/runtime-original-view-live-v0363.md)/[검증](../../evidence/runtime-original-view-live-v0363-2026-10-06.json).
exact 권한 조합은 사용자가 명시 승인했고 이전 차단은 해소됐다. 실제 original cgroup 진입/복원·최신
installer kernel capture·private Cap0 daemon Version/peer pidfd/original exit0 입력 gate를 통과했다.
관련164/164·전체9,577 수집만·첫 배포판 미완료다. 이전 승인 대기 문장은 아래 시점의 이력이다.

다음 필수 **P1-O3**은 같은 중앙 LWS member·concrete source/sole creator·canonical CNI·original
native/OS·기존 signed first/restore custody를 actual runtime에 연결하는 것이다. full CPU/absolute
deadline/단절/전체 manager 복원/철회/경쟁/부하 → 실제 GPU allocation/fence/Open·같은 LWS 비영
중앙 정산/멀티노드·진척/ETA/중지/drain → 동일 offline P2 공식 API/CLI/worker 사용자 여정 →
P3 실제 복구/RPO/RTO·고정 전체 RC가 남는다. 기존 root/state/log/receipt·설치 payload는 보존하며
최초 절차를 덮어쓰기/새 기원으로 채택하지 않는다. 같은 승인 반복·선택 기능/별도 회계기 추가 없음이다.

## v0.362 이력 우선 상태

2026-10-06 [재개 조건 감사](../../evidence/runtime-pilot-permission-blocked-audit-2026-10-06.json):
원래 view/기존 installer 연결은 local 완료했으나 actual P1-O3의 새 hostPID/Unconfined/
SYS_CHROOT·SYS_PTRACE·SYS_ADMIN/readOnly host root·RW platform-parent 조합은 세 연속 goal turn에서
자동 검토 차단/명시 승인 대기다. 제품/노드 Ready는 현재 다시 확인했지만 권한/실제 수용 증거가 아니다.
별도 회계/선택 기능/fixture 수용·privileged helper RW/setns/sandbox 우회를 추가하지 않는다.
실제 gate를 만족하는 해당 조합의 승인 또는 구체적인 승인된 동등 실행 경로가 재개 조건이다.
이번 audit 제품/TEST 변경·시험/전체 수집 실행0이다. 목표의 P1/P2/P3 범위·종료 조건은 그대로다.

[설계](../../design/runtime-sandbox-kernel-capture-v0362.md)/[검증](../../evidence/runtime-sandbox-kernel-capture-v0362-2026-10-06.json).
원래 kernel view에서 PID1/controller를 전후 읽어 기존 installer로 구성하는 local 연결·신규16/
관련341통과·offline7/31/27/584를 완료했다. 전체9,577은 수집만이다. actual metadata/Ready/정리된
이름 부재만 재확인했고 새 node install/entry/daemon/native/OS/GPU·LWS 정산 수용은 아니다.
다음 필수 **P1-O3**: 허용된 actual original-view entry/복원·전용 daemon/capture 연결 → same 중앙
LWS member/source/sole creator/CNI/original native/OS/기존 signed first/restore·full CPU/absolute
deadline/단절/복원/철회/경쟁/부하 → 실제 GPU allocation/fence/Open·같은 LWS 비영 정산/멀티노드·
진척/ETA/중지/drain → 동일 offline P2 공식 여정 → P3 실제 복구/RPO/RTO·고정 전체 RC다.
SYS_ADMIN 새 조합은 auto-review 차단/승인 대기이며 helper/sandbox로 우회하지 않는다. 첫 배포판 미완료다.

## v0.361 우선 상태

[설계](../../design/runtime-cgroup-view-v0361.md)/[검증](../../evidence/runtime-cgroup-view-v0361-2026-10-06.json).
original cgroup view 입력 primitive/중단 예외 복원·신규33/관련300통과·offline584payload까지 완료했다.
actual PID1 AppArmor read·private cgroup `..` 진단3Pod는 UID 정리/host staging 보존했다. 네 번째
SYS_ADMIN 조합은 actual create 자동 보안검토 차단/미실행이다. 기존 readOnly helper same-view exact
wheel module 검사만 실제 수용이며 setns/daemon/native/OS deadline/GPU 권위가 아니다.

다음 미완료 필수 **P1-O3**은 허용된 실제 경로의 original-view entry/복원·전용 daemon 기동 → 같은
중앙 LWS member·concrete source/sole creator·canonical CNI·original native/OS·기존 signed first/restore
연결과 full CPU/absolute deadline/단절/manager 복원/철회/경쟁/부하다. actual GPU allocation/fence/Open·
같은 LWS 비영 중앙 정산/멀티노드 결과·진척/ETA/중지/drain → 동일 offline P2 공식 여정 → P3 실제
복구/RPO/RTO·고정 전체 RC가 남는다. 전체9,561 수집만·actual image350/node359·첫 배포판 미완료다.
같은 승인 반복 없음이지만 SYS_ADMIN 새 조합의 자동 검토 거절을 sandbox/helper RW로 우회하지 않는다.

## v0.360 우선 상태

[설계](../../design/runtime-pilot-node-install-v0360.md)/[검증](../../evidence/runtime-pilot-node-install-v0360-2026-10-06.json).
기존 installer/capsule의 실제 workstation1 새 Root0700 설치·offline7/31/27/583·원래 image·재호출 거절/
파일 보존·UID Pod-only cleanup 뒤 node 설치 보존을 수용했다. 이전 Pod emptyDir 설치와 구분한다.
원래 PID1 stream/pidfd77/held handle·독립 SHA OS codec 실제 읽기는 통과했으나 deadline/native 권위는
아니다. hostPath2/RW parent/SYS_CHROOT 영향을 기록하고 ordinary runtime/CNI/unit·DB/GPU/Unknown을
변경하지 않았다. 관련125/125·전체9,528 수집만·제품/TEST 변경0·actual 제품350이다.

다음 미완료 필수 **P1-O3**은 같은 중앙 사용자 LWS member·concrete source owner/sole creator·
canonical CNI·original native/OS·기존 signed first/restore custody의 actual runtime 연결이다. 기존 node
prefix를 새 설치로 채택/덮어쓰지 않는다. full CPU·absolute deadline·단절/전체 manager 복원·철회/경쟁/
부하 → 실제 GPU allocation/fence/Open·같은 LWS 비영 중앙 정산/멀티노드·진척/ETA/중지/drain →
동일 offline P2 공식 여정 → P3 실제 복구/RPO/RTO·고정 전체 RC 순이다. same UID·metadata·Version/
OS peer 호환성을 original LWS 실행 권위로 올리지 않는다. 같은 승인 반복·선택 기능 추가 없음이다.

## v0.359 우선 상태

[설계](../../design/runtime-pilot-install-v0359.md)/[검증](../../evidence/runtime-pilot-install-v0359-2026-10-06.json).
offline 설치 bootstrap/기존 packaged probes·신규33와 실제 restricted Pod7/31/27/583·원래 image
전체 검증/재호출 거절까지 완료했다. 실제414/import/readonly TMPDIR 실패 원문/부분 candidate 보존,
known UID cleanup을 기록했다. 최초 daemon exit1 hard-coded `/run/containerd`는 actual serve 실패이고
Pod-local16Mi emptyDir로 격리한 새 UID에서 같은 source 설치·재호출 거절·actual paired serve/Version
RPC/원래 pidfd child exit0을 통과했다. host/controller/native/OS/GPU 수용으로 올리지 않는다.
관련309/309·전체9,528 수집만·actual 제품 image350·기존 제품/host 설정·Unknown 변경0이다.

다음 미완료 필수 **P1-O3**은 같은 중앙 사용자 LWS member·source owner/concrete sole creator·
canonical CNI·original native/OS/signed first/restore custody를 actual 전용 runtime에 연결하는 것이다.
full CPU/native·absolute deadline·단절/전체 manager crash/Root 복원·철회/경쟁/부하 → 실제 GPU
allocation/fence/Open·같은 LWS 비영 중앙 정산/멀티노드·진척/ETA/중지/drain → 동일 offline P2 공식
여정 → P3 실제 장애/복구/RPO/RTO·고정 전체 RC 순이다. 설치/Version RPC는 권위가 아니다.
같은 승인 반복·선택 기능 추가 없음·보존35DB 기동/migrate0·첫 팀 배포판 미완료다.

## v0.358 우선 상태

[설계](../../design/runtime-pilot-inputs-v0358.md)/[검증](../../evidence/runtime-pilot-inputs-v0358-2026-10-06.json).
실제 원래 sandbox의 selected layer 누락을 digest-identical offline 입력물로 보완했다. 공식 준비 도구/
신규24 실패·경쟁·재시작/CLI 시험·fresh capsule-only offline console27/이미지 검증까지 완료했다.
관련276/276·최초 fixture7 실패 보존·전체9,495 수집만·실제 image350/host/runtime 변경0이다.
native pair는 v357 unchanged 재사용이며 새 native 실행/권위 수용이 아니다.

다음 미완료 필수 P1-O3은 같은 중앙 사용자 LWS member/Pod·concrete sole creator/source owner·
canonical CNI·original native/OS와 signed first/restore custody를 전용 runtime 실제 설치에 연결하는
것이다. stable private prefix의 기존 경로 거절/복구를 검사하고 ordinary runtime/전역 CNI는 바꾸지
않는다. 현재 approved pilot 대상/영향/복구와 대조해 같은 승인 반복 없이 full CPU/native·absolute OS·
단절/전체 manager crash/Root 복원·철회/경쟁/부하를 검증한다. 이어 GPU allocation/fence/Open·같은
LWS 비영 중앙 정산/멀티노드·진척/ETA/중지/drain → 동일 offline P2 공식 여정 → P3 실제 장애/복구/
RPO/RTO·고정 전체 RC다. 보존35DB 기동/migrate0·첫 팀 배포판 미완료다.

## v0.357 이력

[설계](../../design/runtime-sandbox-user-v0357.md)/[검증](../../evidence/runtime-sandbox-user-v0357-2026-10-06.json).
독립 승인된 member/archive image User·원래 CRI Pod 숫자 UID/GID/그룹을 같은 source/current/CID·
original OCI·post-mount launch/prepare·signed policy/bootstrap·Known 재시작에 연결했다. host Root peer와
내부 process user를 구분하고 legacy UID0 bytes·중앙 회계/Unknown을 보존한다. 실제 original Pod
Config10001:10001/groups[10001]·image65535:65535·OCI10001:10001은 read-only metadata 증거다.
incoming 승인값 채택/host 이름 조회/root rewrite·새 권위/회계는 없다. 실제 runtime에는 아직 미설치다.

다음 필수 P1-O3은 **같은 승인 image/content/rootfs·전용 daemon/state/netns·concrete sole-creator
실제 설치** → full CPU/native·absolute OS·단절/전체 manager crash/Root 복원·철회/경쟁/부하다.
current 대상/host 영향/복구를 기존 승인과 대조하며 ordinary runtime/전역 CNI를 바꾸지 않는다.
실제 GPU allocation/fence/Open·같은 사용자 LWS 비영 중앙 정산·멀티노드 결과/진척·ETA/중지/drain
→ 같은 offline P2 공식 여정 → P3 실제 장애/복구/RPO/RTO·고정 전체 RC가 남는다.
관련22파일 **676 수집/676 실행/676 통과**·native83/83·별도 helper1/1이다. 최초 참조 TEST1 실패를
보존하고 original terminal 뒤 해당 한 줄/전체 파일42 재검증을 비중복 합성했다. source13 동일·
최종 pin14/static9/mypy7·보존/원래 terminal은 검증을 따른다. 전체9,471은 수집만·전체 RC 미실행·
actual image350과 개발357 구분·보존35DB 기동/migrate0·같은 승인 반복 없음·첫 팀 배포판 미완료다.

## v0.356 이력

[설계](../../design/runtime-sandbox-image-v0356.md)/[검증](../../evidence/runtime-sandbox-image-v0356-2026-10-06.json).
승인 archive의 원래 config bytes·root/config digest·ARCH와 원래 CRI image store를 같은 authenticated
source/current/첫 CID에 연결했다. legacy·중앙 회계/Unknown을 보존하며 새 authority/회계를 만들지 않는다.
같은 원문 재전송/경쟁·외부 이미지/ARCH·archive 교체를 검사한다. 실제 runtime 설치/CPU/GPU 수용은 아니다.

현재 actual pause image UID/GID65535:65535와 original Pod Spec10001:10001/group10001을 같은
approved API Pod/helper/readOnly host access로 확인했다. **다음 필수 P1-O3은 독립 승인된 원래 Pod
sandbox의 닫힌 숫자 사용자 정책**이다. host Root/native controller와 process user를 구분하고 기존
UID0 signed bytes를 유지한다. incoming OCI 채택·이미지 root rewrite·임의 host 이름 조회는 하지 않는다.
그 뒤 같은 image/content/rootfs·전용 daemon/state/netns·sole creator를 설치해 full CPU/native·absolute
OS·단절/전체 manager crash/Root 복원·철회/경쟁/부하 → 실제 GPU allocation/fence/Open·사용자 LWS 비영
중앙 정산·멀티노드/진척·ETA/중지/drain → 같은 offline P2 공식 여정 → P3 실제 장애/복구/RPO/RTO·전체 RC다.
관련19파일 **568 수집/568 실행/568 통과**·native81/81(하위 포함481)·별도 helper1/1(하위 포함7)·
두 architecture 실제 offline pair·static8/mypy7·offline7wheel/31dependency/27console/581payload를
검증했다. source15 exact byte 고정·보호63/11/45/기존 Go manifests/history·same fixture host 잔여0이다.
전체9,438은 수집만·전체 RC 미실행이며 actual image350과 개발356을
구분한다. 이번 actual write/보존35DB 기동/migrate0·같은 승인 반복 없음·첫 팀 배포판 미완료다.

## v0.355 이력

[설계](../../design/runtime-sandbox-cni-v0355.md)/[검증](../../evidence/runtime-sandbox-cni-v0355-2026-10-06.json).
원래 CRI가 만든 CNI 경로를 CID 이전에 요구하던 순환을 고쳤다. 승인 canonical 부모의 원래 pin 아래
같은 authenticated daemon의 SandboxStore metadata에 한 번 결합하고 같은 source/current/creator lease·
중앙 회계/Unknown을 유지한다. 원래 record를 enrollment 전후 재검사하고 FD/path의 kernel NETNS/inode를
대조한다. 새 CNI creator/listener/key/authority journal/회계·namespace 진입/unmount·권한 승격은 없다.

관련17파일 **481 수집/481 실행/481 통과**(신규20 포함 한 번)·native whole offline race 상위80/80
(하위 포함471 통과·6package)·별도 original helper 상위1/1(하위 포함7)이다. 전체380파일 **9,419는
수집만**·전체 RC 미실행이다. AMD64/ARM64 daemon/shim 실제 offline pair를 빌드했지만 설치/ARM 실행/
CPU native·absolute OS/GPU 수용은 아니다. 소스14는 original 각 시험/빌드 동안 고정했으며 모두 terminal
뒤 enrollment1의 줄바꿈만 format해 AST 동일·다른13 byte 동일을 대조했다. 재실행 수를 늘려 세지 않는다.
최종 static8/mypy6·offline7wheel/31dependency/27console/580payload·보호63/11/45/기존 Go manifests/
native baseline53 중 수정3·보존50·역사 raw와 같은 fixture host own pytest/새 /tmp PG/native 잔여0을
확인했다. 초기 sandbox 제한·병렬 wire/drain 실패·cache 누락은 통과 합계에서 제외하며 원인/원문 보존
범위는 검증을 따른다. native 단독 통과를 실제 부하 수용으로 바꾸지 않는다.

현재 actual subject/cluster/ns·노드 UID/boot/Ready·helper/readOnly mount와 제품4 Ready/image350을
읽기 전용으로 확인했다. workstation1 TITAN RTX/amd64와 spark-6bd6 GB10/arm64의 capacity는 관측
값이며 allocation/fence 증명이 아니다. host/runtime/RBAC/Secret/PVC/managed DB/GPU 변경0·보존35DB
기동/migrate0다. 실제 installed image는 v0.350/payload235b910이며 이번 개발355는 미배포다.

다음 P1-O3은 **승인 image/content/rootfs와 concrete 전용 sole-creator 설치**다. 별도 daemon의
canonical state/netns에만 netns_mounts_under_state_dir를 명시하고 ordinary runtime/전역 CNI를 바꾸지
않는다. 현재 승인 pilot의 대상/host 영향/복구와 대조해 full CPU/native·absolute OS·단절/전체 manager
crash/Root 복원·철회/경쟁/부하를 수용한다. 이어 실제 GPU allocation/fence/Open·같은 사용자 LWS 비영
중앙 정산·멀티노드 결과/진척·ETA/중지/drain → 동일 offline P2 공식 API/CLI/worker 여정 → P3 실제
장애/복구/RPO/RTO·고정 전체 RC다. 첫 팀 배포판 미완료·같은 승인 반복 없음이다.

## v0.354 이력

[설계](../../design/runtime-sandbox-cri-producer-v0354.md)/[검증](../../evidence/runtime-sandbox-cri-producer-v0354-2026-10-06.json).
P1-O3 실제 CRI 호출의 optional 공식 overlay·same installer member reference·원래 program/CNI 대조와
실패 시 기존 CRI metadata/CNI/lease/name 보존을 구현했다. provider/sole creator는 자동 설치하지 않는다.

소스12(제품/build7·TEST5)와 관련16파일의 **461 수집/461 실행/461 통과**를 확인했다.
신규 Python16은 한 번만 포함한다. native 전체 offline race는 상위78/78(하위 포함454 통과),
원래 upstream helper의 별도 race 호출은 상위1/1(하위 포함7 통과)다. Python 합계에 더하지 않는다.
전체379파일 **9,399는 수집만**이며 전체 RC는 미실행이다. AMD64·ARM64의 실제 daemon/shim pair를
같은 overlay로 offline 빌드했다. cross-build는 ARM 실행이나 실제 CPU/GPU 수용이 아니다.
Ruff/format4·mypy2·fresh offline7wheel/31dependency/27console/579payload와 보호63/11/45/
원래 Go manifests·native baseline50 중 수정4/보존46·역사 원문을 확인했다. 실제 cluster/host/GPU/
managed DB 변경0·보존35DB 기동/migrate0다. 초기 TEST 권한 실패2는 모두 종료 뒤 복사본만 보정했고,
변경 없는 112/87/98 및 native/빌드 source 대조와 최종40/124 terminal을 검증에 분리 기록한다.

다음 P1-O3은 **원래 CNI metadata·승인 image/rootfs의 실제 설치 입력 연결과 전용 sole-creator
설치**다. 사전 고정 경로와 실제 CNI 생성 시점을 연결하고 full CPU/native·absolute OS·단절/전체
manager crash/Root 복원·철회/경쟁/부하를 수용한다. 이후 실제 GPU allocation/fence/Open·같은 사용자
LWS 비영 중앙 정산·멀티노드 결과/진척·ETA/중지/drain → 같은 offline P2 공식 API/CLI/worker 여정 →
P3 실제 장애/복구/RPO/RTO·고정 전체 RC다. 첫 팀 배포판 미완료·기존 같은 승인 반복 없음이다.


## v0.353 이력

[설계](../../design/runtime-sandbox-oci-transport-v0353.md)/[검증](../../evidence/runtime-sandbox-oci-transport-v0353-2026-10-06.json).
P1-O3 pre-store OCI의 인증된 전달·같은 CID/bytes 재전송·후속 receipt CID 결합은 로컬 구현/검증했다.

소스7 고정·관련14파일 **415 수집/415 실행/415 통과**·실패/오류/건너뜀0이다. 신규12는 한 번만
포함하며 original106/87/124/98은 모두 terminal exit0다. native 전체 offline race는 상위74 실행/74
통과(하위 포함425 통과·Python 합계와 별도)다. 전체378파일 **9,383 수집만**이며 전체 RC는 미실행이다.
초기106의 TEST setup 오류12/기존94 통과와 초기 native74 통과는 보존하고 최종 합계에서 제외한다.
나머지6파일은 그대로 두고 원래 pytest/native 종료 뒤 Python TEST의 fixture 호출/외부 peer 닫힘 관측만
보정했다. Ruff/format4·mypy3·fresh
offline7wheel/31dependency/27console/wheel-only579payload·보호63/11/45/기존 native47/history를 확인했다.
실제 cluster/host/GPU/managed DB 변경0·보존35DB 기동/migrate0다. 실제 CRI/native/OS/GPU 수용은 아니다.

다음 P1-O3은 고정 containerd **실제 pre-store CRI 호출 지점과 설치 입력**의 공식 build overlay 연결/
검증과 전용 sole-creator 설치다. full CPU/native·절대 OS deadline·단절/전체 manager crash/Root 복원·
철회/경쟁/부하 → 실제 GPU allocation/fence/Open·같은 사용자 LWS 비영 중앙 정산·멀티노드 결과/
진척·ETA·중지/drain → 동일 offline P2 공식 API/CLI/worker 여정 → P3 실제 장애/복구/RPO/RTO·고정
전체 RC를 수용해야 한다. 첫 팀 배포판은 미완료이며 기존 승인 범위는 반복해서 묻지 않는다.

## v0.352 우선 상태

[설계](../../design/runtime-sandbox-original-oci-v0352.md)/[검증](../../evidence/runtime-sandbox-original-oci-v0352-2026-10-06.json).
P1-O3 local pre-store 생성 계약·원문 store option·explicit naming은 구현/검증했다. actual 호출
transport/전용 runtime 설치·full CPU/OS/GPU 및 실제 부하 수용은 아직 남는다.

제품·build manifest8 고정·관련15파일 **598 수집/598 실행/598 통과**·실패/오류/건너뜀0이다.
신규 Python23은 한 번만 포함한다. 원래94/124와 같은 제품 closure의204/124/52 terminal을 대조했다.
마지막 TEST2만 종료 뒤 보정했고 무관한14 TEST는 byte 동일하다. Go native 전체 offline race는
상위73/73 통과(하위 포함408 통과·Python 합계에 미합산)다. 전체377파일 **9,371 수집만**이며
전체 RC는 미실행이다. 초기 dependency/TEST 누락/native/service 거절·중복 시험은 보존/최종 합계 제외다.
service 병렬 거절 원인은 미확정·단독 통과를 actual 부하 수용으로 바꾸지 않는다.
Ruff/format6·mypy5·fresh offline7wheel/31dependency/27console/wheel-only579payload·보호63/11/45/
원래 native43·history를 확인했다. actual cluster/host/GPU/managed DB 효과0·보존35DB 기동/migrate0다.

다음 P1-O3은 pre-store original producer의 인증 transport·실제 전용 CRI 생성 호출/sole creator 설치,
full CPU native/절대 OS·단절/전체 manager crash/Root 복원·철회/경쟁/부하다. 이후 actual GPU allocation/
fence/Open·같은 사용자 LWS 비영 중앙 정산·멀티노드/진척·ETA/중지/drain → 동일 offline P2 공식
API/CLI/worker 여정 → P3 actual 장애/복구/RPO/RTO·고정 전체 RC다. 첫 배포판 미완료·동일 승인 반복 없음.

## v0.351 이력

2026-10-06 v0.351 [원래 CID 이후 사전 OCI 승인 해시 결정](../../design/runtime-sandbox-oci-approval-v0351.md)/
[검증](../../evidence/runtime-sandbox-oci-approval-v0351-2026-10-06.json)을 우선한다. typed 사전 정책을
accepted original receipt/CID 뒤 exact hash로 결정해 기존 installer/capture에 연결했다. incoming OCI는
승인값으로 채택/rewriting하지 않으며 legacy SHA·signed bootstrap/중앙 회계/current/Unknown을 보존한다.
현재 API Pod의 actual 기본 CRI는 mount7/capability3/user10001/kubepods·추가 fields로 제한 profile과
다르다. 이 metadata read를 native/OS/GPU 권한으로 사용하지 않는다. actual image350과 local351을 구분한다.

고정 source4·관련12파일/4shard **457 수집/457 실행/457 통과**·실패/오류/건너뜀0·원래71/75/187/
124 모두 terminal exit0다. 전체376파일 **9,348 수집만**이며 전체 RC 회귀는 실행하지 않았다.
신규33은 포함하고 초기26/19/TEST7·집중33은 중복 합계 제외다. Ruff/format4·mypy3·fresh offline7wheel/
31dependency/27console·wheel-only579payload/typed 계약·보호63/11/45/native43/history를 확인했다.
같은 fixture host의 이번 pytest/새 /tmp PG/native 잔여0·무관한 pytest 관측1/변경0·보존35DB 기동/
migrate0다. actual full CPU/native/OS/GPU/전체 RC는 미수용이다.

다음 P1-O3은 original CRI producer의 승인 OCI/profile·독립 OS cgroup 연결과 actual sole creator 설치/
full CPU first·client/agent/whole manager crash/Root 복원·철회/경쟁/부하다. 이후 actual GPU allocation/
fence/Open·같은 사용자 LWS 비영 중앙 정산/멀티노드/진척·ETA/중지/drain → 같은 offline P2 공식 여정 →
P3 actual 장애/복구/RPO/RTO·고정 전체 RC다. 동일 승인 반복 없음·첫 배포판 미완료다.

## v0.350 이력

2026-10-06 v0.350 [최신 제품 이미지의 실제 pilot 갱신](../../design/release-runtime-candidate-v0350.md)/
[검증](../../evidence/release-runtime-candidate-v0350-2026-10-06.json)을 우선한다. 실제 API·worker3를
v0.259→v0.350으로 공식 offline 반입/CAS 갱신했다. Ready4/exact ID·멱등 Pod/ReplicaSet 일치·설치
6module hash·current TLS live/ready200과 임시5객체 known UID 정리를 수용했다. 자격/2PVC/archive/
OIDC는 보존하며 새 host 권한/전역 runtime/observer·GPU/정산·직접 DB migrate는 없다.

관련6파일/2shard **202 수집/202 실행/202 통과**·실패/오류/건너뜀0·원래 terminal exit0다.
전체375파일 **9,315 수집만**이며 전체 RC 회귀는 실행하지 않았다. static2/mypy1·offline7wheel/
31dependency/27console/578payload·보호63/11/45/native43/역사 raw·같은 fixture host 잔여0을 확인했다.
무관한 pytest 관측1/변경0·보존35DB 기동/migrate0다. 실제 fault 주입/CPU full first/GPU 수용과 다르다.

다음 P1-O3은 actual sole creator/source-control 설치·정상 CRI 승인 OCI/full installed CPU first·native/
absolute OS·client/agent/whole manager crash/Root 복원·철회/경쟁/부하 → actual GPU allocation/fence/Open·
같은 사용자 LWS 비영 중앙 정산/멀티노드/진척·ETA/중지/drain → 같은 offline P2 공식 API/CLI/worker →
P3 actual 장애/복구/RPO/RTO·고정 전체 RC다. 첫 배포판 미완료·동일 승인 반복 없음.

## v0.349 이력

2026-10-06 v0.349 [서명 CPU 소유권의 정리 전용 복원](../../design/runtime-sandbox-recovery-v0349.md)/
[검증](../../evidence/runtime-sandbox-recovery-v0349-2026-10-06.json)을 우선한다. 같은 기존 signed bootstrap의
원래 receipt raw와 정리 전용 preparation을 보존/복원한다. 기존 installed reader에 명시 독립 승인된
Root recovery controller를 연결하되 원래 descriptor는 불변이다. 현재 중앙 AND/native 권한·기존 lease/
journal/claim/CAS/회계·Unknown을 유지하며 source 새 준비·create/start·Unresolved 재실행은 금지한다.
관련682 수집·전체9,305 수집만과 terminal/초기 TEST 실패 제외는 검증을 따른다. 실제 Root/native/OS/
whole manager 수용은 아니며 actual metadata child와 TEST 양성을 구분한다. 실제 자원/보존35DB 변경0다.

**다음 P1-O3:** actual sole creator/source-control 설치·정상 CRI 승인 OCI/full CPU first/독립 승인 Root
복구 controller/native/absolute OS·client/agent/whole manager crash·자연 Begin/Finish/철회/경쟁/부하 →
actual GPU allocation/fence/Open·같은 사용자 LWS 비영 중앙 정산/멀티노드/진척·ETA/중지/drain → 같은
offline P2 공식 API/CLI/worker → P3 actual 장애/upgrade/backup/restore/RPO/RTO·고정 전체 RC다.
cold restore PID1 연결 실패는 fail-closed·v0.348 최초 관측 부하 원인 미확정·첫 배포판 미완료다.
동일 승인/완료 diagnostic을 반복하지 않는다.


최종 관련 수집/실행/통과 **682/682/682**·실패/오류/건너뜀0·85/178/256/163 모두 원래 terminal exit0다.
source6는 각 shard 동안 고정했고 모두 종료한 뒤 제품1파일의 blank line만 정리해 AST 동일을 확인했다.
TEST 변경0·최종 hash/실행 hash를 분리 보존했고 이후 변조/legacy 집중9도 통과(중복 합계 제외)했다.
Ruff/format6·mypy5·fresh offline7wheel/31dependency/27console·wheel-only578payload/복원 계약과 보호를
확인했다. 같은 fixture host의 이번 pytest/새 /tmp PG/native 잔여0·무관한 pytest 관측1/변경0다.
전체9,305는 최종 수집만이며 실제 Root/GPU/whole manager/전체 RC 수용은 아니다.

## v0.348 이력

2026-10-06 v0.348 [원래 source/control 서비스 수명](../../design/runtime-sandbox-service-v0348.md)/
[검증](../../evidence/runtime-sandbox-service-v0348-2026-10-06.json)을 우선한다. 원래 held creator/daemon과
명시 private layout의 listener4·기존 typed installer/launch/source/enrollment/CAS를 조립했다. 같은 객체의
worker 재시작/ACK 유실/32 start 경쟁·unbound 정리/bound manager custody를 시험한다. 실제 containerd
bundle 부모0711은 역할별 읽기 전용 pin이며 private listener/source/CID 조건을 완화하지 않는다.
관련254 수집·전체9,272 수집만과 실제 최종 결과를 구분한다. 초기 관련242/241/관측 실패1·Finish-only
drain은 보존/제외하며 최초10초 관측 실패의 부하 원인은 미확정이다. 실제 자원/보존35DB 변경0다.

**다음 P1-O3:** actual sole creator/source-control 설치·CPU native/armed absolute OS·client/agent 단절/
원래 manager 재개/전체 crash 복구·자연 Begin/Finish/철회/경쟁/부하 → actual GPU allocation/fence/Open·
같은 사용자 LWS 비영 중앙 정산/멀티노드/진척·ETA/중지/drain → 같은 offline P2 공식 API/CLI/worker →
P3 actual 장애/upgrade/backup/restore/RPO/RTO·고정 전체 RC다. 이번 metadata worker 재시작은 전체
manager 복구가 아니며 첫 배포판 미완료다. 같은 승인/완료 diagnostic은 반복하지 않는다.

최종 관련254/254/254·실패/오류/건너뜀0·4shard 모두 원래 terminal exit0다. source3·static3/1·fresh
offline7wheel/31dependency/27console·wheel-only578payload/서비스·부모 pin 계약·보호·같은 fixture host의
이번 pytest/새 /tmp PG/native 잔여0·무관한 pytest 관측0/변경0을 확인했다. 전체9,272는 수집만이다.

## v0.347 이력

2026-10-06 v0.347 [원래 source 게시·CPU 설치 조립](../../design/runtime-sandbox-installation-v0347.md)/
[검증](../../evidence/runtime-sandbox-installation-v0347-2026-10-06.json)을 우선한다. pre-CID installer와
post-Start original shim의 의존성을 같은 Source.Publish·typed reader/capture/control/launch로 연결했다.
원래 신원·현재 중앙 AND/회계·Unknown을 유지하며 first incoming 채택·가짜 target/양성 callback·새
key/journal/accountant·namespace 진입은 없다. source의 unbound 정리와 bind 후 manager custody를 같은
lock으로 분리한다. 관련417 수집·전체9,247 수집만·최종 실제 결과/초기 TEST 실패 제외는 검증을 따른다.
현재 pilot original metadata 읽기 전용 대조 외 자원 변경0·보존35DB 변경0·첫 팀 배포판 미완료다.

**다음 P1-O3:** 실제 sole creator/source-control 설치 → actual CPU native/armed absolute OS·client/agent
단절/원래 manager 재개·자연 Begin/Finish/철회/경쟁/부하 → actual GPU allocation/fence/Open·같은 사용자
LWS 비영 중앙 정산·멀티노드/진척·ETA/중지/drain → 같은 offline P2 공식 API/CLI/worker → P3 actual
장애/upgrade/backup/restore/RPO/RTO·고정 전체 RC다. 같은 승인·완료 diagnostic을 반복하지 않는다.

최종 관련417/417/417·실패/오류/건너뜀0·4shard terminal exit0다. 같은 source5·static5/4·fresh offline
7wheel/31dependency/27console·wheel-only577payload/typed 계약·보호·같은 fixture host 잔여0·무관한 pytest0
관측/변경0를 확인했다. 전체9,247는 수집만이다. 실제 CPU/GPU/P2/P3·전체 RC 미완료를 유지한다.

## v0.346 이력

2026-10-06 v0.346 [원래 실행 worker view·최초/서명 복구](../../design/runtime-original-worker-view-v0346.md)/
[검증](../../evidence/runtime-original-worker-view-v0346-2026-10-06.json)을 우선한다. 사전 지정한 original shim을
기존 caller 인증·signed bootstrap에 결합해 controller와 별도 view를 허용한다. 원래 Root/PID1/boot/PID·user/
ELF/pidfd·현재 중앙 AND/회계/Unknown은 유지하며 I/O 중 승인 view 간 교체도 거절한다. first-request adoption,
새 authority/회계/key/journal이나 host namespace 진입은 없다. source6·관련681 수집·전체9,224 수집만과 실제
최종 결과를 구분한다. TEST 보완 파일52 전체 재실행·변경 없는629의 동일 제품4/시험 source 대조는 검증을 따른다.
초기10/7/TEST3·이전 해당 파일50/47/TEST3은 보존·최종 합계 제외다. 실제 cluster/host/node/GPU/managed DB/
보존35DB 변경0이며 Root/PID1/native 양성은 fixture다. 첫 팀 배포판은 미완료다.

**다음 P1-O3:** actual sole creator의 source/control lifetime·설치 조립·CPU native/armed absolute OS·agent/client
단절/원래 manager 재개·자연 Begin/Finish/철회/경쟁/부하 → actual GPU allocation/fence/Open·같은 사용자 LWS
비영 중앙 정산·멀티노드/진척·ETA/중지/drain → 같은 offline P2 공식 API/CLI/worker → P3 actual 장애/upgrade/
backup/restore/RPO/RTO·고정 전체 RC다. metadata RLock를 sole creator 권위로 바꾸거나 같은 승인/diagnostic을 반복하지 않는다.

v0.346 최종 관련 수집/실행/통과681/681/681·실패/오류/건너뜀0다. 원래96/226/307과 보완52의
terminal·동일 제품/해당 시험 source를 대조했다. static6/4·fresh offline7wheel/31dependency/27console·
wheel-only576payload/변경 계약4module·보호/문서·같은 fixture host의 이번 pytest/새 /tmp PG/native 잔여0·
무관한 pytest 관측1/변경0을 확인했다. 전체9,224는 수집만이다.

## v0.345 이력

2026-10-06 v0.345 [실제 PID1·controller view·CPU 기한](../../design/systemd-manager-pilot-v0345.md)/
[검증](../../evidence/systemd-manager-pilot-v0345-2026-10-06.json)을 우선한다. 별도 원래 mount view와 실제
ARM PID1 start0의 제품 거절을 보정했다. same signed 설치 입력·Root/PID/user/boot/ELF·actual thread·
original peer pidfd·현재 중앙 AND/원래 source·기존 회계/Unknown 경계는 유지한다. 실제 두 node의 제품
신원/loader/codec primitive와 CPU disconnect/timeout/원래 invocation 정리를 확인했다. source capsule과
full first/restore/native/GPU 수용을 구분한다. source8·관련20파일/8shard869 수집·전체9,204 수집만·실제
최종 결과는 검증을 따른다. 이전810 및 초기 local TEST/actual 진단·ARM 거절은 보존·합계 제외다.
첫 배포판은 미완료다. GPU/BPF·host 직접 파일/전역 설정/helper 권한·Secret/DB/회계/Unknown 효과0·
보존35DB 변경0이며 systemd 자체 transient 효과는 있다.

**다음 P1-O3:** 같은 원래 source/control lifetime과 signed first/restore에 실제 신원/transport를 조립해
actual CPU native/armed absolute OS·agent 중단/원래 manager 재개·철회/경쟁/부하·자연 Begin/Finish 수용 →
actual GPU allocation/fence/Open/LWS 비영 정산·멀티노드/진척·ETA/중지/drain → 같은 offline P2 공식
API/CLI/worker → P3 actual 장애/upgrade/backup/restore/RPO/RTO·고정 전체 RC다. 같은 승인/metadata/
완료한 device diagnostic을 반복하지 않는다.

v0.345 최종 관련 수집/실행/통과869/869/869·실패/오류/건너뜀0·8shard terminal exit0다.
Ruff/format8/mypy4·fresh offline7wheel/31dependency/27console·wheel-only576payload/변경 계약4module·
보호/문서·같은 actual fixture host의 이번 pytest/새 /tmp PG/native 잔여0·무관한 pytest 관측1/변경0을
확인했다. 전체9,204는 collection-only이며 첫 배포판/GPU/전체 RC 수용은 아니다.

## v0.344 이력

2026-10-06 v0.344 [설치된 CPU current producer·same first/restore](../../design/runtime-sandbox-current-v0344.md)/
[검증](../../evidence/runtime-sandbox-current-v0344-2026-10-06.json)을 우선한다. mandatory 설치 입력·원래
controller/PID1/OCI/native/root pin·실제 thread UID/GID/capability·original source/creator lease와 중앙 AND를
연결했다. 동일 인증 stream·signed unit receipt·held kernel·armed absolute OS semantics가 CPU containment
current를 판독하며 fixture/서명/query만으로 GPU allocation/fence/반환·Unknown/Credit/slot 해제를 하지 않는다.
same bootstrap/root/key의 credential-free descriptor와 first/restore의 typed reader 생략/교체 방지·Known/Owned/
Unresolved를 유지한다. caller auth 뒤 OS 연결·claim 전 native 입력 대조·writer→creator→reader 순서다.
source6·관련19파일/7shard790 수집·전체9,173 수집만과 실제 실행/static/offline/종료는 검증을 따른다.
초기 product9/TEST1/TEST2 실패와 진단/보정은 원문 보존·최종 합계 제외다. Root/PID1/OS/native 양성은
fixture며 actual CPU OS 집행/pause·GPU/pilot 수용은 아니다. actual host/node/GPU/managed DB·보존35DB 변경0다.

**다음 P1-O3:** 설치자의 concrete source/control lifetime 조립·actual independent CPU OS 집행/agent 중단/
원래 manager 복구·철회/부하·자연 Begin/Finish → actual GPU allocation/fence/Open/LWS 비영 중앙 정산·
멀티노드/진척·ETA/중지/drain → 같은 offline P2 공식 API/CLI/worker → P3 actual 장애/upgrade/backup/
restore/RPO/RTO·고정 전체 RC다. 첫 배포판은 미완료이며 이미 승인한 같은 범위는 재질문하지 않는다.

최종 관련 수집/실행/통과790/790/790·실패/오류/건너뜀0·7shard terminal exit0며 새37은 포함한다.
static/fresh offline7wheel/31dependency/27console·wheel-only576payload/설치 계약4module·보호/문서와 같은
actual fixture host의 이번 pytest/새 /tmp PG/native 잔여0·무관한 pytest 관측1/변경0을 확인했다.
전체9,173은 수집만이며 actual CPU/GPU/pilot/RC 수용은 미완료다.

## v0.343 이력

2026-10-06 v0.343 [원래 PID1 동일 연결 판독](../../design/systemd-private-manager-v0343.md)/
[검증](../../evidence/systemd-private-manager-v0343-2026-10-06.json)을 우선한다. 명시 승인한 원래 manager/
library, 고정 private stream의 kernel peer/pidfd와 같은 duplicate FD의 실제 sd-bus를 기존 exact reader에
연결한다. unit/property 표면과 helper 읽기·NoSuchUnit/철회를 닫는다. Known/Owned 다른 읽기와 원래 pin을
보존하되 absence는 반환/fence/권한/Unknown 해제가 아니다. 새 회계·journal·key·positive callback은 없다.
source2·관련18파일/6shard·전체9,136 수집만·최종 실제 실행/static/offline/보호/종료는 검증을 따른다.
초기 TEST 오류/보완·최초 고정748통과는 보존·최종 합계 제외다. actual local codec/stream/FD/kernel과
fixture PID1/root/unit/native rights를 구분하며 실제 독립 OS 집행/pause/GPU/pilot 수용은 아니다.
개발 fixture 호스트의 private socket 접근 제한은 클러스터 노드 중단/권한 판정이 아니다.
actual host unit/cgroup/권한/node/GPU/Secret/managed DB·보존35DB 변경0·첫 팀 배포판 미완료다.

최종 관련 수집/실행/통과753/753/753·실패/오류/건너뜀0·6shard terminal exit0며 새71은 포함한다.
static/fresh offline/보호·같은 actual fixture host의 이번 pytest/새 /tmp PG/native 잔여0·무관한 pytest
관측1/변경0을 확인했다. 전체9,136은 수집만이다.

**다음 P1-O3:** same first/restore의 credential-free signed 설치 descriptor와 concrete native permission/
ownership/source producer를 원래 manager transport·State/process/kernel custody에 연결한다. mandatory
외부 callback을 구체적 출처로 대체하고 실제 독립 OS 집행·client lifetime/manager 복구·철회/경쟁/부하/
자연 Begin/Finish를 수용한다. 현재 중앙 AND/Known/Owned/Unresolved·회계/Credit 경계를 유지한다.
actual GPU allocation/fence/Open·사용자 LWS 비영 정산·다중 노드 학습/추론/진척·ETA/중지/drain → 같은
offline P2 공식 API/CLI/worker → P3 실제 장애/upgrade/backup/restore/RPO/RTO·고정 전체 RC가 필수다.
전송 의존성을 전체 provider/목표 완료로 바꾸지 않으며 완료한 조립/동일 승인은 반복하지 않는다.

## v0.342 이력

2026-10-06 v0.342 [CPU native State·원래 process 연결](../../design/runtime-sandbox-process-v0342.md)/
[검증](../../evidence/runtime-sandbox-process-v0342-2026-10-06.json)을 우선한다. OS plan이 있는 same first/
restore의 reader·기존 중앙 AND wrapper와 원래 code-zero Create의 process marker/원문/receipt 순서를
연결했다. Start는 original pidfd/incarnation·7namespace·정확한 cgroup2 inode/State를 대조하고
State 권한 재귀를 분리한다. exec/익명 실행 파일과 PID 교체를 혼동하지 않는다. Known/Owned·Unresolved·
현재 native/source/독립 deadline/fence·기존 회계를 유지한다. fixture/서명/State는 권위를 만들지 않는다.
source10·관련17파일/5shard·전체9,065 수집만·실제 결과/static/offline/보호/종료는 검증을 따른다.
초기64/48/TEST 호출 오류16과 보완28통과는 보존·합계 제외다. actual kernel read-only와 TEST CPU child/
OS/권한을 구분하며 실제 pause/runc/독립 집행/pilot/GPU 수용은 아니다. 보존35DB 변경0·첫 배포판 미완료다.

최종 관련 수집/실행/통과682/682/682·실패/오류/건너뜀0·5shard terminal exit0며 새28은 포함한다.
static/fresh offline/보호·같은 actual fixture host의 이번 pytest/새 /tmp PG/native 잔여0·무관한 pytest
관측1/변경0을 확인했다. 전체9,065 수집만과 구분한다.

**다음 P1-O3:** 실제 mandatory native permission/ownership/독립 OS 집행 producer·same first/restore/
client lifetime/manager 복구·철회/경쟁/부하·자연 Begin/Finish → actual GPU allocation/fence/Open·LWS 비영
정산·다중 노드 학습/추론/진척·ETA/중지/drain → 같은 offline P2 공식 API/CLI/worker → P3 실제 장애/
upgrade/backup/restore/RPO/RTO·고정 전체 RC다. 이 필수 dependency를 목표의 좁은 대안으로 바꾸지 않는다.
완료한 원래 process 연결이나 같은 승인 요청은 반복하지 않는다.

## v0.341 이력

2026-10-06 v0.341 [CPU 최초 kernel capture](../../design/runtime-sandbox-kernel-capture-v0341.md)/
[검증](../../evidence/runtime-sandbox-kernel-capture-v0341-2026-10-06.json)을 우선한다. 새 CPU OS intent의
필수 marker, anchor 첫 효과의 pidfd/cgroup2 보유·서명 원문, 같은 held handle의 timer/full custody 이전을
기존 installer/first 호출에 연결했다. 원문 전 성공 receipt를 거절하며 restore/Known에서 새 capture하지 않는다.
현재 auth/source/중앙 mask·독립 native bit/기존 회계를 유지한다. kernel 기록은 권위/물리 반환/fence가 아니다.
source9·관련11파일/3shard·전체9,037 수집만·실제 결과/static/offline/보호/종료는 검증을 따른다.
초기55통과·새14/10/TEST 이름 실패4·보완4통과는 보존·합계 제외다. 실제 local kernel과 fixture CPU OS/
capture/native rights를 구분한다. actual unit/cgroup/GPU/보존35DB 변경0·첫 팀 배포판 미완료다.
최종 관련 수집/실행/통과442/442/442·실패/오류/건너뜀0·332/64/46 terminal exit0며 새14는 포함한다.
static/fresh offline/보호·같은 actual fixture host의 이번 pytest/새 /tmp PG/native 잔여0·무관한 pytest
관측1/변경0을 확인했다. 전체9,037 수집만과 구분한다.

**다음 P1-O3:** concrete CPU native State/원래 caller/daemon receipt/CID/permission/ownership/source,
State/guard 재귀 분리·실제 독립 OS 집행·실패/철회/경쟁/재시작/Owned 정리. 실제 client/manager 복구/
자연 Begin·Finish 진단/부하 → actual GPU/Open/LWS 비영 정산·다중 노드/진척·ETA/중지/drain → 같은
offline P2 → P3 실제 장애/upgrade/backup/restore/RPO/RTO·고정 전체 RC다. 완료한 최초 capture는 반복하지 않는다.

## v0.340 이력

2026-10-06 v0.340 [원래 CPU kernel 신원 내구 연결](../../design/runtime-sandbox-kernel-custody-v0340.md)/
[검증](../../evidence/runtime-sandbox-kernel-custody-v0340-2026-10-06.json)을 우선한다. 같은 원래 snapshot의
pidfd/cgroup2 inode/현재 경로·OS invocation을 기존 signed journal의 단일 observation/복구/launch gate에
연결했다. 현재 auth/creator lease/중앙 AND mask·독립 native bit는 유지한다. kernel match/기록/exit는
실행 허가·독립 집행·fence/반환/정산이 아니다. 새 journal/key/회계/SQL은 없다.
source9·관련10파일/3shard·전체9,023 수집만·실제 결과/static/offline/보호/종료는 검증을 따른다.
초기 focused44/52 통과는 보존·최종 합계 제외다. actual read-only kernel과 fixture OS/native rights를 구분한다.
actual host unit/cgroup/GPU/보존35DB 변경0·첫 팀 배포판 미완료다.
최종 수집/실행/통과428/428/428·실패/오류/건너뜀0·332/50/46 terminal exit0며 새54는 포함한다.
static/fresh offline/보호·같은 actual fixture host의 이번 pytest/새 /tmp PG/native 잔여0·무관한 pytest
관측1/변경0을 확인했다. 전체9,023 수집만과 구분한다.

**다음 P1-O3:** 최초 OS 효과에서 원래 snapshot 보유/first installer 연결·native State/caller/daemon
receipt/CID·CPU permission/ownership/source concrete reader·실제 독립 OS 집행, 실패/철회/경쟁/재시작/
Owned 정리. State/launch auth 재귀를 피한다. 실제 client/manager 복구·자연 Begin/Finish 진단·부하 →
actual GPU/Open/LWS 비영 정산·다중 노드/진척·ETA/중지/drain → 같은 offline P2 → P3 실제 장애/
upgrade/backup/restore/RPO/RTO·고정 전체 RC다. 이번 dependency를 전체 native provider 완료로 올리지 않는다.

## v0.339 이력

2026-10-06 v0.339 [원래 CRI control 실패 진단](../../design/runtime-cri-control-diagnostic-v0339.md)/
[검증](../../evidence/runtime-cri-control-diagnostic-v0339-2026-10-06.json)을 우선한다. 같은 consumed 세션의 첫
실패 단계·Finish 수신/시간만 frozen local record로 보존한다. generic `error`의 실제 단계를 좁히기 위한 것이며
권한/5초 deadline/원장/회계를 변경하지 않는다. 진단 없음·수신·시간·ACK는 native grant/반환/재실행 근거가 아니다.
source2·관련8파일/3shard·전체8,969 수집만·최종 실제 결과/static/offline/보호/종료는 증거를 따른다.
초기 Begin 거절/TEST 정리 오류와 timing overlay·보완 진단은 보존·제외한다. 역사 Begin/Finish 원인은 미완료다.
actual host runtime/GPU/보존35DB 변경0·첫 팀 배포판 미완료다.
최종 관련 수집/실행/통과171/171/171·실패/오류/건너뜀0·88/41/42 terminal exit0며 새14는 포함한다.
static/fresh offline/보호·actual fixture host의 이번 pytest/새 /tmp PG/native 잔여0·무관한 pytest 관측1/변경0이다.
전체8,969 수집만과 구분하고 자연 오류 원인은 미완료로 유지한다.

**다음 P1-O3:** concrete CPU native current reader: 원래 caller/daemon receipt/CID·native State·kernel cgroup/
pidfd·원래 OS invocation/독립 집행·실패/철회/경쟁/재시작. 첫 실행/실제 client lifetime·원래 manager 복구·
반복 부하에서 자연 오류의 진단과 원래 이력을 함께 확인한다. 주입 실패를 자연 오류의 원인으로 올리지 않는다.
actual GPU/Open/LWS 비영 정산·다중 노드/진척·ETA/중지/drain → 같은 offline P2 공식 여정 → P3 실제
장애/upgrade/backup/restore/RPO/RTO·고정 전체 RC다. 완료한 조립/동일 승인은 반복하지 않는다.

## v0.338 이력

2026-10-06 v0.338 [CPU OS deadline·준비/실행 분리](../../design/runtime-sandbox-deadline-install-v0338.md)/
[검증](../../evidence/runtime-sandbox-deadline-install-v0338-2026-10-06.json)을 우선한다. 원래 CPU plan/exact OCI
cgroup·기존 OS reader/installer/gate를 같은 claim/journal/서명 bootstrap에 연결했다. 구성된 OS 경로의 효과 없는
custody 준비와 실제 Create/Start를 분리했고 실제 native 독립 bit·현재 auth/source/caller/fence는 유지한다.
first 준비 node는 OS 효과 전 보유하며 resolver 전 같은 gate를 연결한다. unit 유실/교체는 원래 Unresolved를
보존하고 재genesis하지 않는다. legacy hash/record·원래 OCI·중앙 회계를 유지한다.
source16·관련49파일/10shard·전체8,955 수집만·실제 최종 결과/static/offline/보호/actual-host 종료는 증거를 따른다.
초기 TEST 오류와 제품 resolver/gate 연결 순서 실패·별도 trace·보완 진단은 보존·최종 합계 제외다.
actual pilot/host runtime/GPU/보존35DB 변경0·첫 팀 배포판 미완료다.
재검증 반영 관련 수집/실행/통과2,014/2,014/2,014·실패/오류/건너뜀0·10shard exit0다. 첫 같은 고정본의
2,013통과/Go Finish 실패1과 단독 launch27 재시험27통과를 함께 기록하며 원인 해결로 승격하지 않는다.
새 OS42는 관련135에 포함한다. static/fresh offline/보호·같은 actual fixture host의 이번 pytest/새 /tmp PG/
native 잔여0·무관한 pytest 관측1/변경0을 확인했다. 전체8,955건은 수집만이다.

**다음 P1-O3:** concrete CPU native current reader: 원래 caller/daemon receipt/CID·native State·kernel cgroup/
pidfd·원래 OS invocation/독립 집행, 실패·철회·경쟁·재시작. 실제 OS 설치 전 현재 host/cluster·허용 대상/권한/
unit·cgroup 영향을 승인 범위와 대조한다. 같은 승인/완료한 CPU OS 연결을 반복하지 않는다.
기존 early-exit Go Finish1 실패의 원인과 반복 경쟁/부하를 좁혀 검증한다. 단독 재시험만으로 해결로 표시하지 않는다.
실제 client reply/caller 수명·원래 manager 전체 복구·역사 실패 RC 부하/지연 → actual GPU/Open/LWS 비영
정산/다중 노드/진척·ETA/중지/drain → 같은 offline P2 공식 여정 → P3 실제 장애/upgrade/backup/restore/
RPO/RTO·고정 전체 RC다. Unknown/Credit/slot은 timeout/임의 SQL로 해제하지 않는다.

## v0.337 이력

2026-10-06 v0.337 [CPU 최초 중앙 조회·서명 복구](../../design/runtime-sandbox-central-install-v0337.md)/
[검증](../../evidence/runtime-sandbox-central-install-v0337-2026-10-06.json)을 우선한다. 기존 first factory의 claim 전
최종 중앙 조회·handler 전 wrapper·같은 source 입력·credential 없는 signed origin/reference/peer/kind를 연결했다.
restore는 같은 preparation/remote를 요구하며 authority 전후 서명 목적지를 재대조한다. 중앙은 native 권위를
부여하지 않고 원래 current/Owned/Known/Unresolved/claim/journal/회계를 유지한다.
source7·관련18파일/6shard·전체8,908 수집만·최종 실제 결과/static/offline/보호/종료는 증거를 따른다.
초기 focused/755통과·복구 경쟁 재현2실패와 보완2통과는 보존·최종 합계에서 제외한다.
v0.336 종료 점검은 isolated shell 범위였다. raw를 보존하고 같은 실제 fixture host의 재점검과 범위 교정을 기록한다.
actual pilot/host runtime/GPU/보존35DB 변경0·첫 배포판 미완료다.
최종 수집/실행/통과757/757/757·실패/오류/건너뜀0·6shard exit0며 새31은 포함한다. static/fresh offline/보호도
통과했다. 같은 실제 fixture host의 이번 pytest/새 /tmp PG/native 잔여0·무관한 pytest 관측1/변경0이다.

**다음 P1-O3:** CPU allocation-free deadline plan·정확한 cgroup·기존 OS reader/installer/서명 bootstrap/journal,
효과 없는 준비 custody와 실제 Create/Start gates 분리·concrete native current를 구현/검증한다.
GPU plan/cgroup을 CPU에 위장하거나 claim 전 deadline/installer 후 journal의 순환을 권한 완화/별도 journal로
우회하지 않는다. 독립 kernel/OS 집행·철회·경쟁·재시작/Owned stop → 실제 reply/caller 수명·원래 manager 전체
복구·역사 실패 RC 부하/지연 → actual GPU allocation/Open/사용자 LWS 비영 정산/다중 노드/진척·ETA/중지/drain →
같은 offline P2 공식 여정 → P3 실제 장애/upgrade/backup/restore/RPO/RTO·고정 전체 RC다.
완료한 CPU central first/restore와 동일 승인은 반복하지 않으며 Unknown/Credit/slot은 임의 해제하지 않는다.

## v0.336 이력

2026-10-06 v0.336 [CPU 최종 중앙 권한](../../design/runtime-sandbox-permissions-v0336.md)/
[검증](../../evidence/runtime-sandbox-permissions-v0336-2026-10-06.json)을 우선한다. 같은 permission API/service/
remote/central mask/authority/guard/journal에 allocation 없는 CPU execution identity를 연결했다.
중앙 policy는 native permission/ownership을 제한할 뿐 source/독립 deadline/fence를 부여하지 않는다.
pending NewAdmission과 Known/Owned/Unresolved·현재 operator 권한을 유지하고 no-store 누락을 보완했다.
source7·관련17파일/6shard·전체8,877 수집만·최종 실제 결과/초기 실패/보호/offline/종료는 증거를 따른다.
최종 관련 수집/실행/통과726/726/726·실패/오류/건너뜀0·6shard exit0다. 새57통과는 최종 합계에 포함하고
초기 focused45/38/실패7·별도 진단1실패는 제외한다. 이번 pytest/새 /tmp PG/native fixture 잔여0,
무관한 pytest 관측0/변경0이다. static/offline 및 원본·동결·native 보호 검증도 통과했다.
actual pilot/host/GPU/보존35DB 변경0이며 첫 배포판은 미완료다.

**다음 P1-O3:** CPU 최종 중앙 policy+concrete native permission/ownership/source를 원래 최초 installer/restore에
연결하고 CPU OCI의 실제 cgroup과 일치하는 독립 OS deadline/kernel custody·boot/invocation/철회/재시작을
검증한다. bound authority adapter를 실제 최초 OS/native 조립 완료로 올리지 않는다. 이어 실제 native reply/
caller 수명·원래 manager 전체 복구·역사 Finish/enrollment 실패 RC 부하·지연 → actual GPU allocation/Open/
사용자 LWS 비영 정산/다중 노드/진척·ETA/중지/drain → 같은 offline P2 공식 여정 → P3 실제 장애/upgrade/
backup/restore/RPO/RTO·고정 전체 RC다. 새 회계/provider와 ACK/exit/404/timeout에 의한 Unknown 해제는 없다.
완료한 중앙 adapter·같은 승인을 반복하지 않는다.

## v0.335 이력

2026-10-06 v0.335 [원래 CPU source→최초 실행](../../design/runtime-sandbox-launch-v0335.md)/
[검증](../../evidence/runtime-sandbox-launch-v0335-2026-10-06.json)을 우선한다. 같은 first authorizer/precreate/control/
launch owner/claim/bootstrap/journal을 연결했고 구성된 CPU Publish는 metadata만 ACK한다. 미구성은 거절한다.
source10·관련41파일·전체8,820 수집만·offline/보호/종료 결과와 초기 실패/진단을 구분한다. 새27은 통과했다.
기존 enrollment 실패·drain 정상 Finish 개입은 보존하며 같은 source 재검증을 근본 원인 해결로 표시하지 않는다.
최초 source8의1,636실행/1,635통과/실패1은 완료 관측10초 초과다. TEST 관측/client cap만60초로 보정하고
cleanup에 정상 Finish를 넣었다. 보완 focused2통과는 더하지 않으며 제품 권한/deadline은 그대로다.
최종 source10 관련 수집/실행/통과 **1,636/1,636/1,636**·실패/오류/건너뜀0·8shard exit0다.
전체8,820은 수집만이다. 이번 pytest/새 /tmp PG/native fixture 잔여0·무관한 pytest 관측1/변경0을 확인했다.
actual pilot/host/GPU/보존35DB 변경0이며 첫 배포판은 미완료다.

**다음 P1-O3는 concrete CPU permission/독립 OS deadline/kernel custody installer와 실제 native client 응답/
caller 수명·원래 manager 전체 복구·역사 Finish/enrollment 실패/RC 부하·지연 수용**이다. 이어 actual GPU
allocation/effect/result/Open/사용자 LWS 비영 정산/다중 노드/진척·ETA/중지·drain → 같은 offline P2 공식
API/CLI/worker 여정 → P3 실제 장애/upgrade/backup/restore/RPO/RTO·고정 전체 RC다. 새 provider/중복 회계나
ACK/exit/404에 의한 물리 반환·fence·Unknown 해제는 없다. 완료한 source/first 조립·같은 승인은 반복하지 않는다.

## v0.334 이력

2026-10-06 v0.334 [CPU 최초 custody·기존 bootstrap/journal](../../design/runtime-sandbox-provision-v0334.md)/
[검증](../../evidence/runtime-sandbox-provision-v0334-2026-10-06.json)을 우선한다. 원래 member/CID/image/config/
OCI·held caller/동일 mount namespace·creator lease로 같은 CPU/GPU one-shot claim/key/서명 bootstrap/dispatch를
사용한다. 32경쟁·부분 실패 원문·Known/Unresolved·명시 recovery-only 새 실행 차단을 검사한다. 별도 회계/SQL은 없다.
source8·관련40파일·전체8,793 수집만·offline/보호·종료 결과는 증거를 따른다. 보완 전/focused 결과는 더하지 않는다.
최종 관련 수집/실행/통과1,609/1,609/1,609·실패/오류/건너뜀0·7shard 모두 exit0다.
이번 pytest/새 /tmp PG/native controlfixture 잔여0·무관한 pytest 관측1/변경0을 확인했다.
restore는 같은 원래 manager preparation/lease를 필수로 받으며 manager 전체 crash 복구/운영 native 권한 완료가 아니다.
CPU Publish는 계속 거절한다. **다음 P1-O3는 original CPU post-Start endpoint/archive/config/OCI → post-mount
최초 authorizer/deferred inputs → 같은 first factory/precreate/control/launch owner/source Publish 조립**이다.
concrete CPU 권한/독립 OS deadline/kernel·원래 manager 전체 복구/역사 Finish 실패 원인/RC 부하·지연 → actual GPU
allocation/Open/사용자 LWS 비영 정산/다중 노드/진척·ETA/중지·drain → 같은 offline P2 공식 API/CLI/worker 여정 →
P3 실제 장애/upgrade/backup/restore/RPO/RTO·고정 전체 RC가 남는다. 역사 실패를 해결로 소급하지 않는다.
완료한 first custody·동일 범위 승인은 반복하지 않는다. actual pilot/host/GPU/보존35DB 변경0·첫 배포판 미완료다.

## v0.333 이력

2026-10-05 v0.333 [CPU source 등록](../../design/runtime-sandbox-source-v0333.md)/
[검증](../../evidence/runtime-sandbox-source-v0333-2026-10-05.json)을 우선한다. 원래 pause receipt/CID와 independent
Pod UID plan을 기존 enrollment/source/record CAS·worker/drain에 연결했다. 최종 관련·전체8,744 수집만·offline은
증거를 따른다. focused22/25는 합산하지 않는다. CPU Publish는 endpoint metadata만 보존한 뒤 거절하며
launch-ready ACK/record·native effect/claim/journal을 만들지 않는다.
최초 core277/276/실패1(CPU Finish ACK 거절)·분리 계측1통과·같은 source 재검증을 구분한다. 최초 실패 원문은
보존하며 근본 원인 미확정/RC 부하·지연/원래 manager 복구 조건을 면제하지 않는다.
**다음 P1-O3: 원래 CPU image/config/exact OCI·post-Start endpoint와 post-mount 최초 caller의 CPU first factory/
launch owner·concrete current/독립 OS deadline/kernel custody 조립**이다. 기존 claim/bootstrap/journal/manager
복구·역사 실패/RC 부하 → 실제 GPU/LWS → 같은 offline P2/P3·고정 전체 RC가 남는다.
source 등록·같은 승인은 반복하지 않는다. actual pilot/host/GPU/보존35DB 변경0·첫 배포판 미완료다.
동일 source 재검증 후 최종 관련36파일 수집/실행/통과1,431/1,431/1,431·실패/오류/건너뜀0이다.
최초 실패를 성공으로 소급하지 않으며 전체8,744는 수집만이다.

## v0.332 이력

2026-10-05 v0.332 [CPU handler·CRI 원래 caller](../../design/runtime-sandbox-cri-v0332.md)/
[검증](../../evidence/runtime-sandbox-cri-v0332-2026-10-05.json)은 allocation 없는 accepted sandbox target와
기존 native guard/dispatch/journal을 연결한다. CPU는 typed kernel authorizer가 필요하며 일반 callback/GPU
provider로 우회하지 않는다. 최종 관련35파일 수집/실행/통과1,406/1,406/1,406·실패/오류/건너뜀0이다.
전체359파일8,719는 수집만이며 fresh offline·보호·종료 결과는 증거를 우선한다.
새50의 실패/32경쟁/응답·PID 유실/같은 journal 및 authorizer 재시작은 fixture 수준이며 actual pause/GPU 수용은 아니다.

**다음 P1-O3는 original sandbox store/CID·Pod UID plan의 CPU source 등록과 post-mount 최초 kernel caller의
CPU first factory/launch owner 조립**이다. 원래 image/config/OCI 및 concrete CPU permission/current·독립 OS
deadline/kernel custody를 공급하고 기존 creator lease/journal/bootstrap 복구를 유지한다. 이번 인증기는 이미
bound handler용이며 첫 요청을 provisioning 권한으로 만들지 않는다. 현재 Python source recipient/first factory의
GPU-only 제약을 fake allocation/GPU0로 우회하지 않는다. 전체 manager 수명/복구·historical 실패/RC 부하/지연과
GPU allocation effect/result/Open → 실제 GPU/LWS → 같은 offline P2/P3·고정 전체 RC가 남는다.
완료한 CPU handler/CRI 연결·같은 승인은 반복하지 않는다. actual host/pilot/GPU/보존35DB 변경0·첫 배포판 미완료다.

## v0.331 이력

2026-10-05 v0.331 [Finish ACK 유실·drain 검증](../../design/runtime-finish-loss-v0331.md)/
[검증](../../evidence/runtime-finish-loss-v0331-2026-10-05.json)은 변경 없는 source timeout/current와 같은
member/record를 실제 로컬 IPC에서 검사한다. 원본 관련1,189와 새2건의 최종 수집/실행/통과는
1,191/1,191/1,191·실패/오류/건너뜀0이다. 진단 36/250은 합산하지 않는다. 전체8,669는 수집만이고 역사 간헐
실패 원인은 미확정이다.
이를 해결/실제 pause/GPU/RC 수용으로 표시하지 않는다. 제품 source·기존 회계·journal·SQL 변경은 없다.

**다음 P1-O3는 CPU Python owner·Pod UID plan/installer의 독립 로컬 조립**이다. 원래 image/config/OCI와
concrete CPU permission/current·독립 deadline/kernel custody를 기존 등록/CPU dispatch/journal에 공급한다.
역사 Finish/Owned 종료/stop 실패의 원인·RC 부하/지연/전체 manager 수명·복구는 실제 설치·RC 수용 조건으로
남긴다. 같은 반복이 재현되지 않는 동안 로컬 구현을 무기한 대기시키거나 통과로 실패를 소급하지 않는다.
현재 GPU-only owner를 CPU 권한으로 취급하거나 fake GPU0/allocation·자동 OCI rewrite는 하지 않는다.
이어 actual CPU/GPU allocation effect/result/Open·기존 복구/실제 GPU-LWS → 같은 offline P2 공식 여정 →
P3 실제 장애/upgrade/backup/restore/RPO/RTO·최종 전체 RC다. 동일 범위 승인은 반복하지 않는다.
actual pilot/GPU/host/보존35DB 변경0·첫 배포판 미완료이며 아래는 당시 이력이다.

## v0.330 이력

2026-10-05 v0.330 [원래 pause producer/source](../../design/runtime-pause-source-v0330.md)/
[검증](../../evidence/runtime-pause-source-v0330-2026-10-05.json)은 원래 store의 app/pause 역할을 기존 두 reader와
같은 pinned transport/complete Create compiler에 연결한다. ACK 유실/role 혼합/store 교체/경쟁을 거절하고 원래
불확실한 bundle/mount/shim을 보존한다. 새 회계/journal/SQL·GPU0/default runc 권한은 없다.
native producer/paired build는 완료했지만 Python CPU owner/plan/provider 설치와 actual pause/GPU 수용은 아니다.
관련30파일 최신 수집/실행/통과1,189/1,189/1,187·실패2·오류/건너뜀0이며 회귀는 미수용이다.
전체357파일8,667은 수집만이다. 초기 idle Finish 거절과 최신 enrollment 종료 error/stop 중 Finish 진입 지연은
새 증거에 보존한다. **다음의 첫 작업은 이 metadata Finish/Owned 종료/stop 경쟁의 재현·수정·동일 회귀 수용**이다.
current/timeout/Unknown 경계를 완화하지 않으며 그 뒤 CPU installer/provider 조립을 이어간다.

**다음 P1-O3는 독립 CPU Python owner·Pod UID plan/installer를 같은 기존 등록 경로에 조립하고 원래 store image/
approved config/OCI와 concrete native permission/current·독립 deadline/kernel custody를 기존 CPU dispatch에
공급하는 것**이다. upstream 기본 OCI의 자동 승인/rewrite 없이 actual scoped CPU·손실/철회/경쟁/Owned 복구를
검증한다. 전체 manager listeners/held handles/custody·기존 signed bootstrap/Known/Unresolved 복구와 GPU native
allocation effect/result/Open·RC 부하/지연도 필수다. 이어 actual GPU/LWS 비영 정산/다중 노드/진척·ETA/중지/
drain → 같은 offline P2 공식 여정 → P3 장애/upgrade/backup/restore/RPO/RTO·최종 전체 RC다.
완료한 native pause producer/store selector/paired build와 동일 승인은 반복하지 않는다. 첫 팀 배포판은 미완료다.
최종 관련/전체 수집만·로컬/fixture/actual 수준은 새 검증을 우선하며 아래는 당시 이력이다.

## v0.329 이력

2026-10-05 v0.329 [pause CPU/image/OCI·기존 dispatch/journal](../../design/runtime-sandbox-execution-v0329.md)/
[검증](../../evidence/runtime-sandbox-execution-v0329-2026-10-05.json)은 same original member/receipt/creator lease와
existing ScopedRunc/guard/signed journal을 연결했다. GPU allocation/GPU0·새 회계/journal/SQL은 없고 Known/
Unresolved/Owned의 원래 복구와 current 권한 검사를 유지한다. 전체8,667은 수집만이며 실제 결과는 증거를 따른다.
actual pilot/GPU/보존35DB 변경0다. 제한 CPU profile의 로컬 ELF fixture 통과가 실제 pause 설치 수용은 아니다.
최종 관련30파일 수집/실행/통과1,189/1,189/1,189·실패/오류/건너뜀0며 보완 전/focused 결과는 합산하지 않는다.

**다음 P1-O3는 원래 pause daemon store hook/transport에서 approved image/config/OCI와 concrete CPU native
current/독립 deadline/kernel custody를 same installer/dispatch에 공급해 actual scoped CPU를 수용하는 것**이다.
원래 upstream 기본 OCI의 mounts/capabilities/추가 필드는 자동 승인하지 않는다. 지원 차이를 원래 CRI 경로에서
명시적으로 조립하고 손실/철회/경쟁/재시작/Unknown·Owned cleanup을 검사한다. 전체 manager listener/held handles/
custody 수명·기존 signed bootstrap 복구/GPU native current/allocation effect/result/Open·RC 부하/지연도 필수다.
이어 offline 실제 GPU/LWS 비영 정산/다중 노드/진척·ETA/중지·drain → 같은 offline P2 공식 사용자 여정 →
P3 장애/upgrade/backup/restore/RPO/RTO·고정 전체 RC다. 이미 완료한 CPU dispatch/member/CID/grouping/build-pair와
동일 승인은 반복하지 않는다. 첫 팀 배포판은 미완료며 아래는 당시 이력이다.

## v0.328 이력

2026-10-05 v0.328 [allocation-free pause 준비·원래 sandbox 신원](../../design/runtime-sandbox-member-v0328.md)은
같은 중앙 current/사용자·operator 권한/예약/Credit/locks와 원래 store/TLS Pod-LWS graph를 연결한다. fake CID/GPU0/
새 권위·journal·회계·SQL은 없다. [검증](../../evidence/runtime-sandbox-member-v0328-2026-10-05.json)의 최종 source
회귀/native/fresh offline과 초기 sandbox EPERM/setup·focused·전체 수집만을 구분한다. actual pilot/GPU/보존35DB 변경0다.
준비와 receipt reader이며 **pause daemon hook/transport/native 실행까지 설치한 것은 아니다**.
최종 관련24파일794/794/794·실패/오류/건너뜀0·비중복250/142/170/232 exit0이고 전체356파일8,629는 수집만이다.

**다음 P1-O3는 pause의 별도 bounded CPU/OCI/image·native 실행 권한을 이번 중앙 준비/store graph와 같은 installer/
source/원래 journal에 연결하는 것**이다. 전체 manager의 listener/held handle/custody 수명·기존 signed bootstrap/
Known/Unresolved 복구·GPU native current/allocation effect/result/Open도 필수다. 손실/철회/경쟁/재시작/Unknown·RC
부하/지연→실제 GPU/LWS 비영 정산/다중 노드/진척/ETA/중지/drain→같은 offline P2 공식 여정→P3 장애/upgrade/
backup/restore/RPO/RTO·고정 전체 RC 순서다. 완료한 GPU CID/grouping/build-pair와 pause 중앙 준비/reader·동일 승인은
반복하지 않는다. 첫 배포판은 미완료며 아래는 당시 이력이다.

## v0.327 이력

2026-10-05 v0.327 [GPU 앱 CID-owned shim·같은 build pair](../../design/runtime-grouping-v0327.md)은
daemon sandbox bootstrap/Address 재사용과 전용 shim annotation grouping을 함께 분리한다. 실제 CID/member/current/
lease/first factory/중앙 회계를 유지하며 pause를 GPU0나 기본 runc 권한으로 승인하지 않는다.
[검증](../../evidence/runtime-grouping-v0327-2026-10-05.json)의 최종 고정 회귀/native/upstream/공식 paired artifact/
fresh offline과 전체8,526 수집만을 구분한다. actual pilot/GPU/보존35DB 변경0이다.
최종 관련21파일652/652/652·비중복250/170/232 exit0·실패/오류/건너뜀0이다.

**다음 P1-O3는 pause의 독립 중앙 준비/current·원래 store/Pod UID·bounded CPU/OCI/image·별도 native 권한을
운영 installer에 조립하는 것**이다. GPU native current/allocation effect/result/Open 및 전체 manager의 listeners/
held handles/custody 수명·기존 signed bootstrap/journal Known/Unresolved 복구도 필수다.
실패/손실/경쟁/재시작/Unknown·RC 부하/지연을 시험한다. 완료한 CID 등록/앱 grouping/build-pair·동일 승인은 반복하지 않는다.
이어 offline scoped 실제 GPU 전체 반환/같은 LWS 비영 정산/다중 노드/진척/ETA/중지/drain→같은 offline P2 공식
API/CLI/worker 여정→P3 장애/upgrade/backup/restore/RPO/RTO·고정 전체 RC다. 첫 배포판은 미완료며 아래는 당시 이력이다.

## v0.326 이력

2026-10-05 v0.326 [원래 Pod UID 계획→실제 CID 등록](../../design/runtime-daemon-enrollment-v0326.md)은
독립 pre-CID 계획과 원래 store receipt를 기존 member/source/current/first factory에 연결한다. 기존 CID record
손상/정체는 enrollment fallback을 허용하지 않는다. 같은 plan의 한 builder·receipt·CAS·ACK hash/lease와 중앙
회계를 유지한다. 최종 고정 회귀/native/offline/전체 수집·중간 setup 오류는
[검증](../../evidence/runtime-daemon-enrollment-v0326-2026-10-05.json)에서 구분한다. actual pilot/GPU/보존35DB 변경0이다.
최종 관련21파일633/633/633·비중복231/170/232 exit0·전체8,507 수집만이다.

**다음 P1-O3: 독립 중앙 준비→Pod UID plan을 실제 installer에 조립하고 sandbox/pause·GPU engine별
grouping/권한, concrete native current/allocation effect/result/Open, 전체 manager의 listener/held handles/custody
수명과 기존 signed bootstrap/journal 복구를 완결한다.** 같은 plan worker 재시작은 전체 manager 복구가 아니다.
실패/손실/경쟁/재시작/Unknown·RC 부하/지연을 시험한다. 완료한 CID rendezvous/receipt/current graph와 동일 승인은
반복하지 않는다. 이어 offline scoped 설치→실제 GPU 전체 반환/같은 LWS 비영 정산·다중 노드/진척/ETA/중지/drain→
같은 offline P2 공식 API/CLI/worker 여정→P3 장애/upgrade/backup/restore/RPO/RTO·고정 전체 실행 RC다.
선택 기능 없이 필수 수용을 끝내며 첫 배포판은 미완료다. 아래 다음 작업은 당시 이력이다.

## v0.325 이력

2026-10-05 v0.325 [원래 container store↔현재 member 신원](../../design/runtime-member-identity-v0325.md)은 원래
TaskManager store의 CID/role/sandbox/Pod metadata를 필수 source receipt로 연결하고 중앙 준비 자료와 현재
Pod/LWS UID/rank/template/owner chain을 같은 lease에서 대조한다. 최초 post-mount factory/claim까지 검사하지만
Owned 진단/정리에는 생성 graph를 강요하지 않는다. 최종 시험 수·전체 수집·native/offline hash는
[검증](../../evidence/runtime-member-identity-v0325-2026-10-05.json)을 우선한다. 관련554/554/554·비중복152/170/232
exit0·전체8,479 수집만·native 검증 leaf293/upstream leaf14·offline console27/wheel-only27module/562payload다.
중간/focused/setup 결과는 최종 합계와 분리한다. actual pilot/GPU/보존35DB 변경0이다.
**다음 P1-O3는 운영 설치자의 store/event 기반 생성 전 CID enrollment, sandbox/pause·GPU app 별도 grouping/
권한, 전체 manager/held handle/custody 수명과 기존 signed bootstrap/journal 복구·RC 부하/지연 수용이다.**
손실/경쟁/재시작/Unknown을 검사한다. 완료한 중앙 준비 read/store receipt/protocol/current graph·같은 승인은
반복하지 않는다. 이어 allocation effect/result/Open·offline scoped 설치→실제 GPU 반환/같은 LWS 비영 정산/
다중 노드/진척/ETA/중지/drain→동일 offline P2 공식 여정→P3 장애/upgrade/backup/restore/RPO/RTO·전체 RC다.
아래 v0.324 이하의 다음 작업은 당시 이력이며 첫 배포판은 미완료다.

## v0.324 이력

2026-10-05 v0.324 [중앙 member 준비·source idle 분리](../../design/runtime-member-preparation-v0324.md)는 기존
권한/current/예약/Credit/locks로 pre-Create 원래 LWS UID와 rank template을 읽고 Ready graph 순환 선행 조건을
피한다. 준비 자료만 제공하며 실제 Pod/CID enrollment는 아직 인증하지 않는다. idle polling은 member mutex/lease와
분리하되 state 요청/publication의 full current·held handles/record pins를 유지한다. 기준 코드의 두 행동 실패와
최종492/492/492·실패/오류/건너뜀0은 [검증](../../evidence/runtime-member-preparation-v0324-2026-10-05.json)을
우선한다. 비중복96/164/232 exit0·fresh offline console27/wheel-only26module/561payload·전체8,417 수집만이다.
native unchanged/이번 native 재실행0·actual pilot/GPU/보존35DB 변경0다. 과거 병렬 정체의 전체 원인은 미확정이다.
**다음 P1-O3는 원래 daemon container store의 CID/role/sandbox와 현재 실제 Pod owner UID/rank를 중앙 준비 자료에
대조하여 같은 기존 member installer에 연결하고 sandbox/app 권한·grouping·전체 manager/held handles/custody
수명·기존 signed bootstrap/journal 복구 및 RC 부하/지연을 수용한다.** 실패/손실/경쟁/재시작/Unknown을 검증한다.
완료한 준비 read/idle 분리/receipt/protocol/capture·동일 승인은 반복하지 않는다. 이어 allocation effect/result/Open·
offline scoped 설치→실제 GPU 전체 반환/같은 LWS 비영 정산/다중 노드/진척/ETA/중지/drain→동일 offline P2 공식
여정→P3 장애/upgrade/backup/restore/RPO/RTO·고정 전체 실행 RC다. 아래는 당시 이력이며 첫 배포판은 미완료다.

## v0.323 이력

2026-10-05 v0.323 [원래 ShimInstance receipt](../../design/runtime-daemon-endpoint-v0323.md)는 실제 Start의 receipt를
같은 member 경로로 연결하고 future bundle 독립 정책·same lease/current·원래 bootstrap/socket·한 시도를 유지한다.
최종 관련 수·중간 실패와 native leaf279/race·upstream leaf10·offline console27/wheel-only24module/559payload·전체8,387
수집만은 [검증](../../evidence/runtime-daemon-endpoint-v0323-2026-10-05.json)을 우선한다. 관련 최종462/462/462이며
중간 실패 원인은 미확정이다. 실제 설치/GPU 수용은 아니다.
**다음 P1-O3는 중앙 approved UID/CID 운영 member enrollment를 생성 전에 설치하고 sandbox/pause와 GPU app의
별도 grouping·권한 및 전체 manager/listener/held handle/custody 수명·기존 bootstrap/journal 복구를 수용하는 것**이다.
실패/응답 유실/경쟁/재시작/Unknown·부하/지연 단계 진단을 검사한다. missing 입력을 incoming CID/양성 callback으로 채우지 않는다.
완료한 receipt/protocol/capture·동일 승인은 반복하지 않는다. 이어 독립 allocation effect/result/Open·offline scoped 설치→
실제 GPU 전체 반환/같은 LWS 비영 정산/다중 노드/진척/ETA/중지/drain→동일 offline P2 공식 여정→P3 장애/upgrade/
backup/restore/RPO/RTO·전체 실행 RC다. actual pilot/GPU/보존35DB 변경0·첫 배포판 미완료다.

## v0.322 이력

2026-10-05 v0.322 [원래 daemon 공급 통신→같은 Python owner](../../design/runtime-daemon-bridge-v0322.md)는
고정 plugin LocalSource·실제 pinned kernel IPC와 기존 중앙 program/archive capture/launch/first factory를 연결했다.
관련432통과·native 검증 leaf261/race·upstream 실제 연결 leaf10·static daemon/shim 두 architecture·offline console27/
wheel-only23module/558payload·전체8,357 수집만은 [검증](../../evidence/runtime-daemon-bridge-v0322-2026-10-05.json)을 우선한다.
**다음 P1-O3는 운영 설치자의 원래 member enrollment/endpoint receipts, sandbox/GPU app별 grouping·권한,
전체 manager/listener/held handle/custody 수명과 기존 bootstrap 복구 조립/수용**이다.
실제 root 도착·실패/응답 유실/경쟁/재시작/Unknown을 검사한다. Missing 입력을 incoming CID·양성 callback으로 채우지 않는다.
완료한 LocalSource/protocol/central capture/same owner 연결·같은 승인/metadata를 반복하지 않는다.
이어 독립 allocation effect/result/Open·checksummed offline scoped 설치→실제 GPU 전체 반환/같은 LWS 비영 정산/
다중 노드/진척/ETA/중지/drain→동일 offline P2 공식 API/CLI/worker 여정→P3 장애/upgrade/backup/restore/RPO/RTO·전체 RC다.
운영 member는 아직 미설치이며 미등록 GPU 생성은 fail-closed다. source fixture/root rename/ACK/pidfd는 실제 권위/
반환/정산 수용이 아니다. actual 접촉/변경0·보존35DB 기동/migrate0·첫 팀 배포판 미완료다.
actual host/권한/영향/자격 목적지/restart/rollback은 기존 승인과 대조한다.

## v0.321 이력

2026-10-05 v0.321 [원래 daemon 공급 hook·불확실한 생성 자료 보존](../../design/runtime-daemon-supply-v0321.md)은
실제 TaskManager에 source 준비/전체 bytes 공급을 연결하고 전용 경로의 조기 삭제/downgrade 재시도를 막는다.
관련165·native 검증 leaf237/race(신규 source34 포함)·upstream 실제 메서드 연결 leaf9·두 architecture 전체 daemon/
shim 정적 ELF·전체8,333 수집만은 [검증](../../evidence/runtime-daemon-supply-v0321-2026-10-05.json)을 우선한다.
Source/current/mount/Taskservice는 fixture·실제 daemon serve/node 설치/GPU 수용은 아니다. actual 접촉/변경0이다.
**다음 P1-O3는 운영 Source/Session↔같은 Python owner publication/중앙 program 준비와 sandbox/GPU app의
구분된 준비·권한/grouping 및 actual manager/listener/held handle/custody 수명 조립/수용**이다.
실제 root 도착·실패/응답 유실/경쟁/재시작/Unknown을 검사하며 missing provider를 양성 callback으로 대체하지 않는다.
완료한 TaskManager hook/compiler/같은 시도 보존·동일 승인/metadata를 반복하지 않는다.
이어서 독립 allocation/Open·checksummed offline scoped 설치→실제 GPU 전체 반환/같은 LWS 비영 정산/다중 노드/
진척/ETA/중지/drain→동일 offline P2 공식 여정→P3 장애/upgrade/배포/backup/restore/RPO/RTO·고정 전체 RC다.
운영 Source 미등록인 이번 daemon은 GPU fail-closed다. 첫 팀 배포판은 미완료·보존35DB 기동/migrate0다.
actual host/영향/권한/자격 목적지/restart/rollback은 기존 승인과 대조한다.

## v0.320 이력

2026-10-05 v0.320 [원래 mount 뒤 인증된 최초 실행 준비](../../design/runtime-cri-mount-inputs-v0320.md)는
원래 중앙 program/archive/bundle/lease/current를 먼저 고정하고 같은 authenticated BinaryName caller에서
기존 ImageRootfs/ServingProgram→같은 handoff/factory/claim을 연결한다. System activation은 actual root mount가 아니다.
관련31파일991통과·신규38·native 검증 leaf203/race·offline console27/wheel-only22module/557payload·전체8,321
수집만은 [검증](../../evidence/runtime-cri-mount-inputs-v0320-2026-10-05.json)을 우선한다. actual 변경/보존35DB 기동0다.
**다음 P1-O3는 actual daemon post-activation 공급 port·원래 OCI/stdio/options/중앙 program의 launch owner 조립,
sandbox/GPU app 준비·권한 분리 및 original manager listener/held handle/custody 수명 연결**이다.
실제 rootfs mount 도착·실패/응답 유실/경쟁/재시작에서 원래 one-attempt/Unknown을 검사한다.
완료한 중앙 draft/post-mount first 연결·동일 승인은 반복하지 않는다. 이어 독립 allocation effect/result/Open·
checksummed offline native bundle/scoped 설치→실제 GPU 전체 반환/같은 LWS 비영 중앙 정산/다중 노드/진척/ETA/중지/drain→
동일 offline P2 공식 API/CLI/worker 여정→P3 장애/upgrade/배포/backup/restore/RPO/RTO·고정 전체 실행 RC가 남는다.
fixture tree rename/creator/current와 실제 local kernel/image/API/PG를 actual daemon/GPU/전체 manager crash/P2/P3 수용으로
올리지 않는다. 실제 환경/권한/영향/자격 목적지/restart/rollback은 기존 승인과 대조한다. 첫 팀 배포판은 미완료다.

## v0.319 이력

2026-10-05 v0.319 [중앙 원래 실행 내용·CRI 프로그램/이미지 준비](../../design/runtime-cri-inputs-v0319.md)는
기존 중앙 current 권한/정책/plan/예약/Credit과 원래 creator lease/current/bundle·ServingProgram/ImageRootfs를 연결한다.
관련29파일943통과·신규47·native 검증 leaf203/race·offline console27/wheel-only21module/556payload·전체8,283
수집만은 [검증](../../evidence/runtime-cri-inputs-v0319-2026-10-05.json)을 우선한다. actual 접촉/변경0·보존35DB 기동/migrate0다.
**다음 P1-O3는 actual daemon의 mount activation 후 공급 port를 기존 compiler/준비 입력/handoff/launch owner에 연결하고
sandbox/GPU app의 준비·권한 분리와 original manager listener/held handle/custody 수명을 조립하는 것**이다.
실제 System mounts/stdio/options/program/image 동일성·실패/응답 유실/32경쟁/재시작/one-attempt/Unknown을 검사한다.
완료한 중앙 draft 공급/image 준비/조회/metadata·동일 승인은 반복하지 않는다. 이어 독립 allocation effect/result/Open·
checksummed offline native bundle/scoped 설치→실제 GPU 전체 반환/같은 LWS 비영 중앙 정산/다중 노드/진척/ETA/중지/drain→
동일 offline P2 공식 API/CLI/worker 여정→P3 장애/upgrade/배포/backup/restore/RPO/RTO·고정 전체 실행 RC가 남는다.
local 실제 API/DB/image·fixture creator/current/native 정책을 actual GPU/전체 manager crash/P2/P3 수용으로 올리지 않는다.
actual 환경/권한/영향/자격 목적지/restart/rollback은 기존 승인과 대조한다. 첫 팀 배포판은 미완료다.

## v0.318 이력

2026-10-05 v0.318 [원래 daemon CreateOpts의 전체 요청 공급](../../design/runtime-original-create-v0318.md)은
공식 generated request/별도 native 옵션·원래 fallback·mount/stdio/unknown·불변 사본을 기존 launch/hook에 공급한다.
관련111·native 검증 leaf203/race(신규 leaf37 포함)·offline 두 architecture shim ELF/amd64 version·전체8,236 수집만은
[검증](../../evidence/runtime-original-create-v0318-2026-10-05.json)을 우선한다. 실제 pilot/GPU/보존35DB 변경0다.
local compiler가 실제 sole creator/daemon 준비 port·program/image/sandbox/app·manager/GPU/P2/P3 수용은 아니다.
**다음 P1-O3는 원래 daemon mount activation 후의 실제 공급 port에 central-approved program/image와 준비 입력을
연결하고 sandbox/app의 구분된 준비/권한·listener/held handle/custody의 실제 manager 수명을 조립하는 것**이다.
완료한 compiler/late owner/publisher/wire와 같은 승인/metadata를 반복하지 않는다. 이어 독립 allocation effect/result/
Open·checksummed offline native bundle/scoped 설치→실제 GPU 전체 반환/같은 LWS 비영 정산/다중 노드/진척/ETA/
중지/drain→동일 offline P2 공식 여정→P3 장애/upgrade/배포/backup/restore/RPO/RTO·고정 전체 실행 RC가 남는다.
actual 작업 전 exact 환경/권한/영향/자격 목적지/restart/rollback을 기존 승인과 대조한다. 첫 팀 배포판은 미완료다.

## v0.317 이력

2026-10-05 v0.317 [원래 signed bootstrap late CRI owner 복원](../../design/runtime-cri-recovery-v0317.md)은
기존 GPUNode/중앙 권한/held shim pidfd/listener를 연결한다. 관련25파일778통과·신규20·native 검증 leaf166/race·
offline console27/wheel-only19module/554payload·전체8,236 수집만은
[검증](../../evidence/runtime-cri-recovery-v0317-2026-10-05.json)을 우선한다. actual pilot/보존35DB 변경0·첫 배포판 미완료다.
원래 listener/handle이 보존된 서비스 재기동이지 전체 manager crash나 실제 GPU 수용이 아니다.
**다음 P1-O3는 실제 승인 program/image·원래 CRI rootfs/mount/stdio/options의 독립 native request 공급·sole creator,
sandbox와 GPU app의 구분된 준비/권한·actual manager 수명 조립**이다. 완료한 publisher/wire/late owner 조립을 반복하지 않는다.
독점 allocation effect/result/Open·checksummed offline bundle/scoped 설치→실제 GPU 전체 반환/같은 LWS 비영 정산/다중 노드/
진척/ETA/중지/drain→동일 offline P2 공식 여정→P3 장애/upgrade/배포/backup/restore/RPO/RTO·고정 전체 실행 RC가 남는다.
exact 영향/권한/자격 목적지/restart/rollback을 기존 승인과 대조하며 동일 승인은 다시 묻지 않는다.

## v0.316 이력

2026-10-05 v0.316 [원래 launch 서비스/record 발행](../../design/runtime-original-launch-owner-v0316.md)은 같은 owner
scheduler/lease·원문 CAS/current/목적지 사전 검사와 installed client/control/first factory를 연결한다. 관련273·native 검증
leaf166/race(보조1 별도)·offline console27/wheel-only18module/553payload·전체8,216 수집만은
[검증](../../evidence/runtime-original-launch-owner-v0316-2026-10-05.json)을 우선한다. actual 접촉/변경0·보존35DB 기동/migrate0다.
서비스2instance 재기동은 동일 process·원래 listener/creator/launch이며 전체 manager crash/GPU 수용이 아니다.
**다음 P1-O3는 실제 승인 program/image/원래 CRI rootfs/mount/stdio/options의 독립 승인 native request 공급·actual creator
조립과 original signed bootstrap late lifecycle 복원·sandbox/app 준비/권한**이다. 완료한 publisher/scheduler/wire를 반복하지 않는다.
독점 allocation effect/result/Open·checksummed offline bundle/scoped 설치→실제 GPU 전체 반환/같은 LWS 비영 정산/다중 노드/
진척/ETA/중지/drain→동일 offline P2 공식 여정→P3 장애/upgrade/배포/복구/RPO/RTO·고정 전체 실행 RC가 남아 있다.
exact 영향/권한/자격 목적지/restart/rollback을 기존 승인과 대조하며 동일 승인은 다시 묻지 않는다. 첫 팀 배포판은 미완료다.

## v0.315 이력

2026-10-05 v0.315 [runnable original-manager shim/설치 연결 입력](../../design/runtime-installed-shim-v0315.md)은
기존 manager/Task/Group/control을 사용하고 사전 설치된 private CID record의 kernel peer/pidfd/current를 검사한다.
Python 관련78통과·native 검증 leaf166/race(보조 entry1 별도)·offline 두 architecture 실행 파일/amd64 version·전체8,203
수집만이다. [검증](../../evidence/runtime-installed-shim-v0315-2026-10-05.json)의 actual 접촉/변경0·보존35DB 기동/migrate0를 유지한다.
**다음 P1-O3는 actual sole creator의 독립 승인 request/retained group origin/control 수명·설치 record 공급과 원래 복원,
sandbox/GPU app 준비·권한**이다. 완료한 runnable main/lookup/control을 반복하지 않는다. 이어 독점 allocation effect/result/
Open·checksummed offline native bundle/scoped 설치→실제 GPU 전체 generation/thread/FD/context/DMA 반환·같은 LWS 비영
정산/다중 노드/진척/ETA/중지/drain→동일 offline P2 공식 여정→P3 장애/upgrade/배포/복구/RPO/RTO·고정 전체 실행 RC다.
동일 승인을 다시 묻지 않고 exact host/권한/자격 목적지/restart/영향/rollback을 대조한다. 첫 팀 배포판은 미완료다.

## v0.314 이력

2026-10-05 v0.314 [원래 승인 전달·CID별 생성/공유 origin](../../design/runtime-cri-original-launch-v0314.md)은 actual startup/
grouping 계약에 따라 이른 Connect/first-client approval·shared lease/native mutex 교착을 피하고 같은 원래 hook/owner/
factory/권한/journal을 유지한다. 관련224·native leaf123/race·전체8,203 수집만·offline console27·actual 접촉/변경0다.
**다음 P1-O3는 actual sole creator의 approval·retained group origin·original endpoint/connected control/custody 수명 조립과
runnable original-manager entrypoint/원래 복원, sandbox와 GPU app의 실제 준비/권한**이다. 이어 독점 allocation effect/result/
Open·완전 offline scoped artifact/배포→실제 GPU 전체 generation/thread/FD/context/DMA 반환·같은 LWS 비영 정산·다중 노드/
진척/ETA/중지/drain→동일 offline P2 공식 API/CLI/worker 여정→P3 장애/upgrade/배포/복구/RPO/RTO·고정 전체 실행 RC다.
원래 group origin/unused connection/immutable bootstrap 수명은 original manager가 소유한다. fixture/단일 member/ABI/library를
production binary·일반 sandbox/app·actual GPU 수용으로 올리지 않는다. exact 영향/권한/자격 목적지/restart/rollback을 기존 승인과
대조하고 동일 승인/완료한 lookup/handoff/control/metadata를 반복하지 않는다. 첫 팀 배포판은 미완료다.
[최신 증거](../../evidence/runtime-cri-original-launch-v0314-2026-10-05.json)를 우선하며 아래는 당시 이력이다.

## v0.313 이력

2026-10-05 v0.313 [실제 Task API/plugin·원래 owner 제어 연결](../../design/runtime-cri-native-owner-v0313.md)은 original request
전체와 BinaryName/root/mount/stdio를 native 전에 대조하고 같은 kernel peer/owner/factory/중앙 경로에 연결한다.
관련 Python196·native leaf87/race·전체8,175 수집만·offline console27·wheel-only16module/551payload다. actual 접촉/변경0이다.
**다음 P1-O3는 actual sole creator의 original launch/request/connected control handoff·production entrypoint·grouped
sandbox/app CID enrollment/원래 복원과 독점 allocation effect/result/Open·scoped artifact 배포**다. 완료한 decoder/plugin/
control/hook·동일 metadata/승인을 반복하지 않는다. exact node/권한/자격 목적지/restart·타 workload 영향/rollback을 기존 승인과
대조한 뒤 실제 GPU 전체 반환/같은 LWS 비영 정산/다중 노드/진척/ETA/중지/drain→동일 offline P2 여정→P3 배포/장애/upgrade/
복구/RPO/RTO·고정 전체 RC를 수용한다. fixture/oracle/library를 실제 권위/설치로 올리지 않는다. 첫 배포판은 미완료다.
[최신 증거](../../evidence/runtime-cri-native-owner-v0313-2026-10-05.json)를 우선하며 아래는 당시 이력이다.

## v0.312 이력

2026-10-05 v0.312 [native pre-Create hook/Python 소유 수명](../../design/runtime-cri-precreate-hook-v0312.md)은 같은 Task method 앞의
최소 Go glue와 original lease의 다른 worker 대기 교착을 피하는 Python scope다. 관련 Python185·native leaf37/race 통과,
전체342파일8,164는 수집만이다. actual GET은 선언 v0259/제품4개 Ready1·노드/helper 범위를 확인했으며 변경0이다.
**다음 P1-O3는 production native decoder/plugin 등록과 기존 Python owner 제어 연결**을 먼저 완결한다. 원래 installer
endpoint/listener·lease·bootstrap을 사용하고 grouped sandbox/app CID·복원·BinaryName/cgroup 범위를 검사한다.
이어 독점 allocation effect/result/원래 Open·scoped 설치→실제 GPU 전체 반환/같은 LWS 비영 정산/다중 노드/진척/ETA/중지/drain
→ 동일 offline P2 공식 여정→P3 장애/upgrade/배포/복구/RPO/RTO·고정 전체 RC다. 같은 승인/hook/metadata를 반복하지 않는다.
구체 영향/권한/자격 목적지/restart/rollback은 기존 승인과 직접 대조한다. fixture/ACK/compiled archive는 실제 권위/설치가 아니다.
[최신 증거](../../evidence/runtime-cri-precreate-hook-v0312-2026-10-05.json)를 우선한다. 첫 팀 배포판은 미완료이며 아래는 당시 이력이다.

## v0.311 이력

2026-10-05 v0.311 [최초 CRI 인증과 factory 연결](../../design/runtime-cri-first-create-v0311.md)은 kernel/closed routing을
최초 OCI hardening/claim 전에 검사하고 기존 factory의 중앙 I/O 전후에도 원래 caller/origin/policy를 재검사한다.
같은 journal/중앙 reader/retained original shim의 기존 인증기로 전환하며 새 권위/store/key/회계/SQL/console은 없다.
신규43·관련45파일1,713통과·전체341파일8,157 수집만·offline console27/wheel-only14module/549payload·보호 자료/최종 process0이다.
actual pilot 접촉/변경0·fixture creator/current/정책/OS/BPF/GPU다. 로컬 accepted child/factory가 실제 GPU 수용이 아니다.
**다음 P1-O3는 actual pre-Create hook·승인 OCI/rootfs/mount/CNI 준비·독점 allocation effect/result·원래 Open과 scoped CRI 배포**다.
완료한 최초 caller/중앙 연결/origin·같은 metadata 진단을 반복하지 않는다. exact host/권한/product operator 자격 목적지/
restart·영향/rollback을 기존 승인과 대조하고 동일 승인은 다시 묻지 않는다. 이어 실제 GPU/전체 반환/같은 LWS 비영 정산/
다중 노드·진척/ETA/중지/drain → 동일 offline P2 API/CLI/worker 공식 여정 → P3 배포/장애/upgrade/복구/RPO/RTO·고정 전체 RC다.
[최신 증거](../../evidence/runtime-cri-first-create-v0311-2026-10-05.json)를 우선한다. 첫 팀 배포판은 아직 미완료이며 아래는 당시 이력이다.

## v0.310 이력

2026-10-05 v0.310 [최초 CRI shim 신원 연결](../../design/runtime-cri-origin-v0310.md)은 original manager의 pre-Create
endpoint/pidfd/listener를 같은 handoff/factory/중앙 권한과 연결하고 같은 signed bootstrap에 원래 identity를 보존했다.
current는 Create 중 Connect를 하지 않으며 restore는 새 PID를 채택하지 않는다. 새 권위/store/key/회계는 없다.
신규58·관련44파일1,670통과·전체340파일8,114 수집만·offline console27/wheel-only14module/549payload다.
actual은 기존 두 helper의 자기 default shim 진단2exec/source excerpt2exec다. 초기 실패5회를 포함한9exec/Connect5·변경0은
전체 origin/manager/전용 CRI·사용자 GPU 수용이 아니다. [증거](../../evidence/runtime-cri-origin-v0310-2026-10-05.json)를 참조한다.
**다음 P1-O3는 actual pre-Create handoff hook·최초 caller 인증/OCI 준비·독점 allocation effect/result·원래 Open과 scoped CRI 배포**다.
완료한 origin/중앙 최초 연결이나 같은 endpoint 진단을 반복하지 않는다. exact host/권한/자격 목적지/재시작·영향/rollback을
기존 승인과 대조하고 동일 승인은 다시 묻지 않는다. 이후 실제 GPU/우회/기한/단절/재시작·전체 generation/thread/FD/context/DMA
반환·같은 LWS 비영 정산·다중 노드·진척/ETA/중지/drain → 동일 offline P2 API/CLI/worker 여정 → P3 배포/장애/복구·고정 전체 RC다.
첫 팀 배포판은 아직 미완료이며 rendering/합성 수용으로 낮추거나 선택 기능을 추가하지 않는다.

## v0.309 이력

2026-10-05 v0.309 [최초 중앙 권한 연결](../../design/runtime-initial-permissions-v0309.md)은 신규 intent-v2의 typed
remote/peer 입력·claim 전 같은 중앙 API의 NewAdmission/current 재검사와 journal 뒤 원래 reader를 연결했다.
신규17·관련42파일1,612통과·전체338파일8,056 수집만·offline console27/module12/payload548·보호 자료/최종 process0이다.
actual pilot 접촉/변경·보존35DB 기동/migrate0이며 positive creator/current/OS/BPF/GPU는 fixture다. 실제 API 거절을 실제
양성 최초 실행이나 allocation으로 올리지 않는다. 원래 Unknown/중앙 usage/release/원장/Credit은 유지한다.
**다음 P1-O3는 actual sole creator/current allocation issuer의 effect/result·원래 Open 공급과 scoped CRI 배포**다.
완료한 최초 중앙 연결·peer/조회/원문 보존·동일 진단을 반복하지 않는다. creator origin/첫 OCI·권한/자격 목적지/host child·
restart/rollback을 기존 승인에 직접 대조하며 같은 승인을 다시 묻지 않는다. 실제 GPU/우회/기한·재시작/단절·전체 반환·
같은 LWS 비영 정산·다중 노드/진척/ETA/중지/drain 이후 동일 설치 P2 API/CLI/worker·P3 배포/장애/복구·고정 전체 RC다.
[최신 증거](../../evidence/runtime-initial-permissions-v0309-2026-10-05.json)의 local/fixture/actual을 우선한다.
첫 팀 배포판은 미완료이며 아래는 당시 이력이다.

2026-10-05 v0.308 [CRI 조회 전 인증](../../design/runtime-cri-resolution-v0308.md)은 원래 kernel/current 권한 검사와
lease·두 pidfd를 조회 전부터 유지한다. 조회 중 종료/철회/교체·오류를 native 전에 거절하며 원래 이력/중앙 회계는 유지한다.
신규24·관련41파일1,595통과와 전체337파일8,039 수집만·offline console27/module11/payload548·보호 자료/최종 process0이다.
실제 pilot은 동일 RO helper2exec의 kernel/bundle 읽기만이며 host/자원/GPU/DB 변경·보존35DB 기동/migrate0이다.
**다음 P1-O3는 actual sole creator/current allocation issuer의 effect/result·원래 Open 공급과 scoped CRI 배포**다.
완료한 조회/peer/원문 보존을 반복하지 않는다. exact host child/권한/자격 목적지/restart/rollback을 기존 승인에 직접
대조하고 같은 승인을 다시 묻지 않는다. 실제 GPU/우회/기한·단절/재시작·전체 반환·같은 LWS 비영 중앙 정산·다중 노드/
진척/ETA/중지/drain 이후 동일 설치 P2 API/CLI/worker·P3 배포/복구·고정 전체 RC를 수용한다.
[최신 증거](../../evidence/runtime-cri-resolution-v0308-2026-10-05.json)의 local/fixture/actual 구분을 우선한다.
이번 인증/읽기는 actual allocation/반환/정산 권위가 아니다. 첫 팀 배포판은 미완료이며 아래는 당시 이력이다.

2026-10-05 v0.307 [원래 할당 원문 보존·재전송](../../design/runtime-allocation-publication-v0307.md)은 동일 native
journal→기존 allocation outbox/relay·head/ACK 연결의 로컬 구현을 완료했다. 원문 저장/응답 유실·32경쟁·원래 bootstrap
복원·current permission/ownership/allocation/boot·시각·원래 source 신원과 첫 open 불변성을 검사한다.
기존 state/Owned 권한을 재사용하며 최초 시작 창 이후 heartbeat를 허용하는 것이 실행 허용이나 timeout 반환은 아니다.
신규41·최종 관련39파일1,571통과·실패/오류/건너뜀0과 전체335파일8,015 수집만을 구분한다. 새 journal 원문의 발행 실패를
이전 ACK로 우회하지 못하도록 Create/Start의 last-raw/head 일치 검사도 유지한다.
actual pilot 접촉/변경·보존35DB 기동/migrate0이며 offline console27/payload548·보호 자료를 확인했다.
최종 pytest/새 /tmp PG 잔여 process0이다. 보강 전 관련1,569·focused 결과는 최종에 더하지 않는다.
**다음 P1-O3는 실제 sole creator/current provider의 할당 effect/result·원래 시작 원문 공급과 scoped 배포**다.
이번 발행/재전송 연결·완료한 준비/peer/IPC/FD를 반복하지 않고 원래 CRI/OCI/image/Secret/mount/CNI·OS/device 제어와
exact 영향/자격 목적지/restart/rollback을 기존 승인에 직접 대조한다. 같은 승인을 반복 요청하지 않는다.
이어 실제 GPU/우회/기한·단절/재시작/전체 반환·같은 LWS 비영 중앙 정산·다중 노드/진척/ETA/중지/drain, 동일 설치
P2 API/CLI/worker 사용자 여정·P3 배포/복구·고정 전체 RC다. [최신 검증](../../evidence/runtime-allocation-publication-v0307-2026-10-05.json)을
우선한다. provider/OS/BPF/GPU fixture·원문·ACK를 actual authority/반환/정산으로 올리지 않는다. 첫 팀 배포판은 미완료다.
아래는 당시 이력이다.

2026-10-05 v0.306 [할당 전 실행 준비](../../design/runtime-allocation-intent-v0306.md)는 신규 intent-v2의
최초 OCI/journal/bootstrap을 실제 시작 원문보다 먼저 보존한다. 준비의 선행 조건만 분리하며 현재 권한·boot/시간 창·
원래 lease·native allocation/head/deadline/fence와 원래 Unknown/중앙 회계는 유지한다. 최초 signed open의 시각/
자원·종료 상태는 모든 heartbeat와 재시작에서 그대로 검사한다. 구형 snapshot-v1 bytes는 보존한다.
신규52·최종 관련38파일1,530통과·실패/오류/건너뜀0이며 전체334파일7,974는 수집만이다. offline console27/payload547·
보호 자료와 최종 process0을 확인했고 actual pilot 접촉/변경·보존35DB 기동/migrate0이다.
**다음 P1-O3는 실제 sole creator/current provider의 할당 effect/result·원래 source 발행과 scoped 배포**다.
원래 CRI/OCI/cgroupfs/image/Secret/mount/CNI·launcher/shim/owner와 OS/device 제어를 연결하고 exact 영향/자격 목적지/
restart/rollback을 기존 승인에 직접 대조한다. 같은 승인·완료한 준비/peer/IPC/FD/metadata를 반복하지 않는다.
actual GPU/우회/기한·단절/재시작·전체 반환/같은 LWS 비영 정산·다중 노드/진척/ETA/중지/drain·동일 설치 P2/P3·
고정 전체 RC·첫 팀 배포판은 미완료다. [최신 검증](../../evidence/runtime-allocation-intent-v0306-2026-10-05.json)을
우선하며 intent/ACK/fixture를 actual 권한으로 올리지 않는다. 아래는 당시 이력이다.

2026-10-05 v0.305 [원래 CRI shim 신원](../../design/runtime-cri-peer-v0305.md)을 기존 server/lease/중앙 권한에
연결했다. accepted socket의 kernel peer PID object를 유지하며 숫자 PID 재사용·다른 프로세스·부모/ELF/argv/namespace/
cgroup 변경·권한 철회를 거절한다. 자동 shim 발견/채택·미지원 PID fallback은 없다. interpreter/argv는 코드 provenance나
allocation/fence/GPU 반환 권위가 아니며 actual creator/provider 설치와 첫 팀 배포판은 미완료다.
신규48·최종 관련34파일1,417통과·실패/오류/건너뜀0이며 전체333파일7,922는 수집만이다. 보강 전1,410통과는
제외했고 완전 offline console27·payload546·보호 자료를 확인했다. actual pilot 접촉/변경·보존35DB 기동/migrate0이다.
**다음 P1-O3는 actual sole creator/current native provider의 구현과 scoped 배포**다. 원래 shim/immutable launcher·
첫 승인 OCI/cgroupfs anchor/readonly image/Secret/mount/CNI·source/별도 제품 운영자 권한·bootstrap/manager socket을
공급한다. kernel 지원/exact host 영향/권한/자격 목적지/restart/rollback을 기존 승인에 직접 대조하며 같은 승인·완료한
peer/IPC/FD/metadata/CPU diagnostic은 반복하지 않는다. 이어 actual GPU/우회/장애/전체 반환·같은 LWS 비영 정산·
다중 노드·동일 설치 P2/P3·고정 전체 RC다. [최신 검증 기록](../../evidence/runtime-cri-peer-v0305-2026-10-05.json)을
우선하며 local/fixture를 actual acceptance로 올리지 않는다. 아래는 당시 이력이다.

2026-10-05 v0.304 [CRI 소유 서비스](../../design/runtime-cri-owner-v0304.md)는 원래 manager-held listener와
현재 provider/handler를 필수로 받아 제한된 accept/dispatch·stop/drain·Known/Unresolved 복구를 연결하는 로컬 구현이다.
서로 다른 두 fixture process가 같은 socket/receipt/bootstrap/journal을 재사용하며 signing key 없이 원래 outbox를
다시 열어 reader PID 보호를 유지한다. 새 key/권위/회계/소켓·자동 설치는 없다. 신규29·최종 관련33파일1,369통과·
실패/오류/건너뜀0이며 전체7,874는 수집만이다. 실제 두 node/RO helper와 whitelist config2exec는 읽기만이며
active config merge·provider/GPU 수용은 아니다.
**다음 P1-O3는 actual sole creator/current provider·production peer incarnation·owner service의 scoped 배포**다.
원래 OCI/rootfs/Secret/mount/CNI·source/중앙 권한·bootstrap/manager-held socket/unit을 연결하고 전용 handler cgroup 옵션과
기본 handler의 원문 SystemdCgroup=true 선언과의 차이를 숨기지 않는다. 기본 설정은 변경하지 않으며 exact 영향/권한/
자격 목적지/restart/rollback을 기존 승인에 직접 대조한다. 같은 승인·완료한 owner/IPC/FD/bundle/명령/TERM/KILL·metadata/
CPU diagnostic은 반복하지 않는다.
이어 actual GPU/우회/장애/전체 반환·같은 LWS 비영 정산·다중 노드·동일 설치 P2/P3·고정 전체 RC다. 첫 배포판은 미완료이며
[최종 검증 기록](../../evidence/runtime-cri-owner-v0304-2026-10-05.json)을 우선한다. 아래는 당시 이력이다.

2026-10-05 v0.303 [별도 CRI 호출 연결](../../design/runtime-cri-unix-v0303.md)은 private Unix peer/SCM_RIGHTS와
전용 console로 같은 영속 journal 소유자에 위임하는 로컬 구현이다. 새 journal/provider/회계·자동 listener 설치는 없다.
현재 peer·원래 권한/ownership/source/allocation/deadline을 재검사하며 fd0/1/2를 context로만 전달한다. 내부 open/dup의
닫힌 FD 번호 재사용·과다/truncated rights·유실/경쟁/재시작을 검사하고 Known/Unresolved를 원래 이력에 보존한다.
신규54·최종 관련32파일1,340통과·실패/오류/건너뜀0이며 전체331파일7,845는 수집만이다. 중간 실패/이전 소스 결과는
최종에 합산하지 않는다. fresh 완전 offline 설치console27과 보호 자료를
확인했고 실제 pilot 접촉/변경·보존35DB 기동/migrate0이다. 실제 installed shim/provider/GPU 수용은 아니다.
**다음 P1-O3는 실제 sole creator/current exclusive provider·영속 owner service/listener·설치 소유 BinaryName의 scoped
연결·배포**다. 지원 OCI/cgroup/image/Secret/mount/CNI·현재 source/중앙 권한과 production peer incarnation을 공급한다.
exact 영향/권한/자격 목적지/재시작/rollback을 기존 승인에 직접 대조하며 같은 승인·완료한 IPC/FD/bundle/명령/TERM/KILL·
metadata/CPU diagnostic을 반복하지 않는다. 이어 actual GPU/우회/장애/전체 반환·같은 LWS 비영 중앙 정산·지원 다중 노드/
진척/ETA/중지/drain·동일 offline 설치 공식 사용자 여정 P2·배포/복구 P3·고정 전체 RC다. 첫 배포판은 미완료이며
[최종 검증 기록](../../evidence/runtime-cri-unix-v0303-2026-10-05.json)을 우선한다. 아래는 당시 이력이다.

2026-10-05 v0.302 [기존 CRI bundle 연결](../../design/runtime-cri-bundle-v0302.md)은 이미 준비된 OCI 원문/rootfs/CNI를
다시 만들지 않고 원래 최초 claim·signed journal/bootstrap에 넘기는 로컬 구현이다. 원래 creation lease/class/watchdog/
image/pin/hash·Secret/mount/netns 검사와 상대 rootfs의 명시적 원래 bundle 연결을 유지한다. PID/claim 부재나 fixture를
실제 allocation/fence/GPU 반환으로 해석하지 않는다. 중앙 회계·현재 권한·Unknown/owned 복구는 기존 경로 그대로다.
신규38·최종 관련29파일1,194통과·실패/오류/건너뜀0이며 전체330파일7,791은 수집만이다. 로컬 ELF/PID/journal/
새 /tmp PG와 fixture OS/BPF/current/Kubernetes 증거이며 실제 provider/CRI/GPU 수용이 아니다. 완전 offline 설치와
SQL/lock·원본11·동결45·원래 capture/raw 보존을 확인했고 보존35DB 기동/migrate·실제 pilot 변경0이다.
**다음 P1-O3는 실제 sole CRI creator/provider·설치 소유 BinaryName·listener/stdio/lifecycle의 scoped 배포**다.
원래 current/exclusive generation custody·선택 cgroup 모드·승인 spec/image/Secret/mount/CNI·exact 영향/권한/자격 목적지/
재시작/rollback을 기존 승인에 직접 대조한다. 같은 승인·완료한 bundle 수신/명령/TERM/KILL·metadata/CPU diagnostic은
반복하지 않는다. 이어 actual GPU/우회/장애/전체 반환·같은 LWS 비영 정산·지원 다중 노드/진척/ETA/중지/drain·동일
offline 설치 P2/P3·고정 전체 RC다. 실제 provider/CRI/GPU·전체 shim 호환성·첫 배포판은 미완료며
[최종 검증 기록](../../evidence/runtime-cri-bundle-v0302-2026-10-05.json)을 우선한다. 아래는 당시 이력이다.

2026-10-05 v0.301 [LWS 명령 일치와 SIGTERM 복구](../../design/runtime-cri-lifecycle-v0301.md)는 기존 watchdog 원문/
중앙 승인/handler/custody/bootstrap/journal을 재사용한 로컬 구현이다. LWS와 OCI의 동일 명령·별도 TERM/KILL 불변 작업·
Owned 현재 권한/mTLS·경쟁/유실/재시작/복구를 연결했고 신규42·관련2,307통과를 확인했다. 전체7,753은 수집만이다.
signal/CPU 종료·fixture를 GPU 전체 반환/fence/정산 수용으로 올리지 않는다. 구형 bytes·원래 Gap/Unknown·중앙 회계를 유지한다.
**다음 P1-O3는 동일 CRI sole creator/provider·설치 소유 BinaryName 연결과 scoped 배포**다. 실제 shim bundle/PID/FD·
rootfs/image/Secret/mount/CNI·선택된 cgroup 모드를 원래 custody에 연결하고, exact 설치/권한/host 영향/자격 목적지/
재시작/타 workload 영향/rollback을 기존 승인에 직접 대조한다. 같은 승인·완료한 명령/TERM/KILL·metadata는 반복하지 않는다.
이어 actual GPU/우회/장애/전체 반환·같은 LWS 비영 중앙 정산·지원 다중 노드/진척/ETA/중지/drain·동일 offline 설치
P2/P3·고정 전체 RC다. 첫 배포판/전체 shim 호환성은 미완료며
[최종 검증 기록](../../evidence/runtime-cri-lifecycle-v0301-2026-10-05.json)을 우선한다. 아래는 당시 이력이다.

2026-10-05 v0.300 [동일 CRI native 호출과 PID 입출력](../../design/runtime-cri-native-io-v0300.md)은 원래 handler/
guard/journal/bootstrap에 닫힌 shim 요청과 같은 native Create의 PID fsync·non-TTY stdio를 연결한 로컬 구현이다.
Unknown/현재 권한/clock·owned cleanup과 기존 중앙 회계는 유지한다. **다음 P1-O3는 실제 sole CRI creator/provider와
설치 소유 BinaryName의 연결·배포**다. inline watchdog/ServingProgram/CRI OCI·shim bundle/rootfs/image/Secret/mount/CNI,
cgroup 모드와 SIGTERM→KILL 복구를 같은 원래 custody/이력에 연결한다. 현재 KILL/9-only·systemd-cgroup/TTY/exec 거절은
전체 shim/제품 stop-drain 수용이 아니므로 해당 호환성을 숨기지 않는다. exact 설치·권한·재시작·타 workload 영향·rollback을
기존 승인과 직접 대조한다. 완료한 parser/PID/stdio·같은 metadata/diagnostic은 반복하지 않는다. 이어 actual GPU/우회/
장애/전체 반환·같은 LWS 비영 정산·지원 다중 노드·동일 offline 설치 P2/P3·고정 전체 RC다. 실제 수용은 미완료며
[최종 검증 기록](../../evidence/runtime-cri-native-io-v0300-2026-10-05.json)을 우선한다. 아래는 당시 이력이다.

2026-10-05 v0.299 [사용자 LWS 지정 CRI 선택](../../design/user-lws-cri-routing-v0299.md)은 원래 placement/runtime
binding에 class name/UID/handler를 보존하고 양 rank template·현재 의존 검사·POST 직전 재검사에 연결했다.
class 삭제/교체·handler 변경 때 기본 실행기로 fallback하지 않으며 원래 registry/Unknown/owned cleanup을 유지한다.
NRI 0.11의 실제 upstream adaptation 회귀는 callback timeout/단절의 fail-open 경로를 재현했으므로 NRI-only pre-Start를
독립 fence로 채택하지 않는다. 실제 native 집행/GPU/정산 수용은 미완료다. **다음 P1-O3는 동일 CRI의 scoped native
Create/Start 집행기와 cooperating provider 연결·배포**다. class 선택을 다시 구현하거나 sidecar runc를 추가하지 않는다.
native bundle/root/pid/stdio·원래 program/image/mount/CNI·OS/device·source 연결과 exact 설치/rollback 영향을 기존 승인에
대조하고 실제 GPU/장애/전체 반환·같은 LWS 비영 정산으로 잇는다. 지원 다중 노드·동일 설치 P2/P3·고정 전체 RC는 유지한다.
수치와 증거 수준은 [최신 검증 기록](../../evidence/user-lws-cri-routing-v0299-2026-10-05.json)을 우선한다. 아래는 당시 이력이다.

2026-10-05 v0.298 [최초 OCI와 원래 custody 생성](../../design/runtime-initial-provision-v0298.md)은 mandatory program/image·
원래 Secret resolver·PVC/PV/mount/netns 초기 검사·현재 provider/head/clock·원래 creation lease를 연결한 로컬 구현이다.
기존 first journal/bootstrap을 구성하고 partial/Known/Unresolved와 새 journal 우회 금지를 보존한다. 이 초기 factory의
로컬 구현을 다시 다음 티켓으로 반복하지 않는다. **다음 P1-O3는 실제 sole creator/CRI와 현재 native provider 연결·scoped
pilot 배포**다. ordinary CRI가 이미 실행한 Pod 옆에 별도 runc를 추가하지 않으며 API metadata/pin/fixture lease를 실제
독점/fence 권위로 올리지 않는다. 실제 GPU/우회/독립 기한/재시작·단절/clock/전체 FD/context/DMA 반환·같은 LWS 기존 비영
중앙 정산을 수용한 뒤 지원 다중 노드·동일 offline 설치 P2/P3·고정 전체 RC다. 기존 승인은 직접 읽고 대조하며 같은 승인/
완료한 metadata·diagnostic은 반복하지 않는다. 아래는 당시 이력이다.

2026-10-05 v0.297 [이미지와 실제 rootfs 검증](../../design/runtime-image-rootfs-v0297.md)은 원래 program/image를
기존 GPU v3 custody/bootstrap·native 실행 전후 검사에 연결한 로컬 구현이다. archive digest만 확인하는 검사가 아니며
실제 파일 내용·metadata·xattr·link 관계도 검사한다. fixture image/OS/BPF/source는 실제 GPU 권위나 immutable snapshot이 아니다.
**다음 P1-O3는 실제 exclusive producer/current native provider와 worker/CRI factory가 program/image·Secret resolver·managed
mount/network custody를 필수 공급하는 scoped 배포**다. 기존 격리 pilot 승인과 exact 대상·권한·영향·rollback을 직접 대조하고
같은 승인/metadata/diagnostic은 반복하지 않는다. 실제 GPU/우회/독립 기한/재시작·단절/clock/전체 FD/context/DMA 반환·같은 LWS
기존 비영 중앙 정산을 수용한 뒤 지원 다중 노드·동일 설치 P2/P3·고정 전체 RC다. 첫 배포판은 미완료며 아래는 당시 이력이다.

2026-10-05 v0.296 [사용자 프로그램과 원래 GPU 실행 연결](../../design/runtime-user-program-v0296.md)은 원래 draft/options·
rank별 argv/literal 환경/자원을 기존 GPU OCI·signed bootstrap·중앙 현재 권한에 대조하는 로컬 구현이다. 선언된 image ref나
Secret 이름·mount mode 일치가 실제 rootfs/Secret/mount 내용 검증 또는 독점 allocation 권위는 아니다.
**다음 P1-O3는 실제 producer/current native provider·worker/CRI factory가 verified image/rootfs·Secret resolver·managed
mount/namespace custody와 이 program을 필수 공급하는 scoped 배포**다. 기존 isolated pilot 승인과 정확한 대상·영향·rollback을
직접 대조하고 같은 승인/metadata/diagnostic은 반복하지 않는다. 이어 실제 GPU/우회/독립 기한/재시작·단절/clock/전체 반환·
같은 LWS 기존 비영 중앙 정산·지원 다중 노드·동일 설치 P2/P3·고정 전체 RC다. 첫 배포판은 미완료이며 아래는 당시 이력이다.

2026-10-05 v0.295 [중앙 현재 권한 연결](../../design/runtime-central-permissions-v0295.md)은 실제 API auth/UoW 조회를
기존 GPU handler/mTLS·원래 journal에 연결한 로컬 구현이다. 사용자 철회/기한 뒤 새 실행과 pending Dispatch를 차단하되
현재 운영자·프로젝트 권한이 있는 원래 Known/owned 복구를 보존한다. 조회는 native 권위·새 회계·reservation/Unknown 해제가
아니다. **다음 P1-O3는 실제 exclusive producer/current provider와 worker/CRI를 이 중앙 권한·인증 경로에 연결한 scoped
pilot 배포**다. exact artifact/rootfs/명령·host child/key/journal·listener/peer/operator credential 목적지·mount 내용/namespace
inode·권한·타 workload 영향/rollback을 기존 승인과 대조하며 동일 승인/diagnostic을 반복하지 않는다. 이어 실제 GPU/우회/
독립 기한/재시작·단절/clock/전체 반환·같은 LWS 기존 비영 정산·다중 노드·동일 설치 P2/P3·고정 RC다. 첫 배포판은 미완료다.

2026-10-05 v0.294 [GPU controller 상호 TLS](../../design/runtime-control-transport-v0294.md)는 같은 원래 custody 아래 현재 peer
scope와 closed 요청을 검사하고 기존 handler에 위임한다. 로컬 TLS/ELF·OS/BPF/provider fixture를 actual allocation/GPU/정산으로
승격하지 않는다. **다음 P1-O3는 실제 exclusive producer/current provider와 API/worker/CRI를 이 port에 연결한 scoped pilot
배포**다. artifact/host child/key/journal·listener/peer credential 목적지·mount/권한/내용/namespace inode·영향/rollback을 기존
승인과 대조한다. 이어 actual runc 초기 준비/GPU/우회/기한/재시작·단절/clock/전체 반환·같은 LWS 기존 비영 정산·다중 노드·
동일 설치 P2/P3·고정 RC다. 완료한 로컬 TLS/diagnostic attach나 같은 metadata/승인은 반복하지 않으며 첫 배포판은 미완료다.

2026-10-05 v0.293 [GPU node 복원과 actual 집행 시험](../../design/runtime-gpu-node-v0293.md): 원래 GPU descriptor/정책의
provider-only 복원/closed controller와 actual 두 node의 CPU cgroup 정책 부착·새 GPU open 거절을 완료했다. actual GPU
계산·전체 FD/context/DMA 반환·exclusive allocation·API/worker/CRI 배포·정산으로 승격하지 않는다. **다음 P1-O3는 actual
exclusive producer/current provider와 API/worker/CRI transport에 이 GPU controller를 연결한 scoped 배포**다. 실제 artifact/
원래 child/key/journal·mount/주체/내용/namespace inode·영향/rollback을 기존 승인에 대조한다. 같은 metadata/승인 질문이나
완료한 diagnostic attach는 반복하지 않는다. 이어 actual runc 초기 준비/GPU/우회/기한/manager·handler 재시작/단절/clock/
전체 generation/thread/context 반환·같은 LWS 비영 정산·다중 노드·동일 설치 P2/P3·고정 RC며 첫 배포판은 미완료다.

2026-10-05 v0.292 [GPU 매핑과 실행 spec 제한](../../design/runtime-gpu-spec-v0292.md): 원래 UUID/minor/rdev/inode/boot와
승인된 OCI privilege/mount/namespace·같은 DeviceInstaller policy를 native custody/bootstrap에 연결했다. actual 두 node의
metadata 읽기·미부착 verifier8개는 GPU 실행/allocation/fence/반환/정산이 아니다. **다음 P1-O3는 actual exclusive producer/
current provider·필수 GPU profile을 공급하는 API/worker/CRI scoped 배포와 actual attach/runc 초기 준비/GPU/우회/기한/
재시작/단절/clock/모든 generation·thread·context 반환**이다. artifact/명령·mount 내용/namespace inode·원래 host child/key/
journal·system manager/native mount·영향/rollback을 기존 pilot 승인과 대조한다. 동일 metadata/승인 질문을 반복하지 않는다.
이어 같은 LWS 기존 비영 정산·지원 GPU 다중 노드·동일 설치 P2/P3·고정 RC이며 첫 배포판은 미완료다.

2026-10-05 v0.291 [원래 device 정책](../../design/runtime-device-policy-v0291.md): 같은 journal/lease의 intent·원래 cgroup/program
관측·Receipt와 신규 launch 현재성을 구현했다. 실제 x86_64/aarch64 미부착 verifier8개는 actual 집행/GPU 수용이 아니다.
**다음 P1-O3는 exact GPU device mapping·privilege/spec 제한·exclusive allocation/current provider를 같은 custody에 연결한
API/worker/CRI scoped node handler 배포와 실제 attach/우회/기한/재시작/단절/clock/전체 generation·thread·context 반환**이다.
같은 metadata/승인 질문은 반복하지 않는다. 이어 같은 LWS 기존 비영 정산·지원 GPU 다중 노드·동일 설치 P2/P3·RC다.
기존 FD/context/DMA는 deny만으로 회수됐다고 추정하지 않으며 첫 배포판은 미완료다.

2026-10-05 v0.290 [custody 복원과 설치 검사](../../design/runtime-bootstrap-v0290.md): 원래 key/target/pin/plan/source
정책을 같은 journal에서 보존·복원하고 검사 CLI를 offline 설치했다. 검사 성공은 allocation/GPU 실행 승인이 아니다.
**다음 P1-O3는 실제 device custody/current provider·API/worker/CRI 연결과 scoped node handler 배포/장애/GPU 수용**이다.
같은 metadata/승인 질문은 반복하지 않는다. 이어 같은 LWS 기존 비영 정산·지원 GPU 다중 노드·동일 설치 P2/P3·RC다.
새 bootstrap 미배포·실제 node/회계 변경0·첫 배포판 미완료다.

[시작점](README.md) · [상위 완료 기준](../../design/pilot-release-plan.md).
**완료 표기가 없는 새 타입·테이블·endpoint 이름은 후속 설계 제안이다.** 최신 source schema062·공개 API와
충돌하면 실제 코드/계약을 검토한 뒤 확정한다.

2026-10-05 v0.289 [노드 실행 경로 조립](../../design/runtime-handler-v0289.md): 같은 target/custody의 설치 Receipt·
source head·OCI/native 호출과 복구를 구현했다. 신규43·관련1,118/1,118·전체6,898 수집만이며 로컬 ELF/API/DB fixture를
actual allocation/fence/GPU 수용으로 승격하지 않는다. 실제 workstation1 app/관측 root와 제안 runtime child·DBus/cgroup
경로 metadata를 읽었고 host/cluster/unit/GPU/DB/회계 변경0이다. **다음 P1-O3는 executable/bootstrap·고정 offline artifact·
분리 runtime child의 owner/key/journal 지속성·system manager/native 경계를 실제 producer/device 정책/current source와
API/worker/CRI에 연결한 scoped pilot 배포/검증**이다. exact path/mount/권한/rollback/타 workload 영향을 기존 승인에
대조한다. 기존 readOnly helper/전역 정책을 몰래 변경하지 않으며 같은 metadata/승인은 반복하지 않는다.
이어 실제 재시작/단절/clock·GPU 우회/전체 generation/thread 반환·같은 LWS 기존 비영 정산·지원 GPU 다중 노드·
동일 설치 P2/P3·RC다. 새 handler 미배포·첫 배포판 미완료이며 아래는 당시 이력이다.

2026-10-04 v0.288 [설치와 재시작 복구](../../design/systemd-deadline-install-v0288.md): 같은 signed journal/custody의
unit 설치·원래 InvocationID 내구 관측·성공/Unresolved 재개·원래 pin 정리를 로컬 구현했다. 마지막 OS I/O 뒤 현재 권한을
검사하며 production gate factory도 권한을 올리지 않는다. 신규51·관련1,075/1,075·전체6,855 수집만이다.
최종 실제 dev user-manager CPU 정상/유실2시험과 원래 기한 종료·unit6개 정리는 실제 pilot/GPU 수용과 구분한다.
**다음 P1-O3는 actual allocation custody producer/node handler에 installer/current head/native transport를 조립하고
전용 pilot target에 배포·검증하는 것**이다. exact path/owner/mode·비밀·지속성·DBus/runtime mount/권한·rollback·타 workload
영향을 기존 승인에 대조한다. readOnly helper/전역 RKE2/containerd를 몰래 변경하지 않는다. 이어 실제 manager/handler 재시작·
단절/clock·GPU 우회/전체 generation/thread 반환·같은 LWS 기존 비영 정산·지원 GPU 다중 노드·동일 설치 P2/P3·RC다.
완료한 dev 설치나 같은 읽기/ACK/승인 질문은 반복하지 않는다. 실제 node/GPU/회계 변경0·첫 배포판 미완료이며 아래는 이력이다.

2026-10-04 v0.287 [원래 OS 기한 연결](../../design/runtime-native-deadline-v0287.md): 원래 production target/plan/
boot·service/timer InvocationID를 같은 runtime custody에 연결했다. OS 뒤 source age와 현재 provider·clock을 검사하며
Known/owned 복구/State는 launch timer 손실로 막지 않는다. 신규39와 실제 두 노드 도구/Manager 읽기는 서로 다른 증거다.
**다음 P1-O3는 전용 target의 system-manager unit 설치/native 실행 transaction과 실제 allocation custody producer/
node handler 완성**이다. 실제 도구 부재나 같은 읽기 승인을 대기 이유로 삼지 않는다. node host path/owner/mode·
비밀 목적지·지속성·mount/권한·rollback·타 workload 영향을 기존 pilot 승인에 대조하고 GPU 우회/단절/restart/manager/
clock/전체 반환·LWS 비영 중앙 정산·지원 GPU 다중 노드·동일 설치 P2/P3·RC로 잇는다. unit/host/GPU/DB/회계 변경0,
첫 배포판은 미완료다. 아래 다음 작업은 당시 이력이다.

2026-10-04 v0.286 [현재 head 연결](../../design/runtime-allocation-head-v0286.md): 원래 allocation/target/source/session·
fresh 중앙 head/ACK를 기존 outbox/remote와 같은 native journal custody에 연결했다. 신규 launch의 조회 후 기한 검사와
native 효과 뒤 철회/Unresolved 보존·Known/owned 복구 분리를 검증했다. 조회 후 provider 현재 권한도 다시 검사한다.
신규91·관련985/985·전체6,765 수집만이다.
실제 dev CPU 정상/Receipt 유실2시험은 현재 guard 호환성이지 actual source reader/독립 allocation/GPU 수용이 아니다.
**다음 P1-O3는 actual allocation custody producer·node handler/containerd/OCI와 이번 reader의 원래 source/outbox/
같은 custody 조립**이다. host 영향/권한/지속성/config/reload/rollback을 기존 pilot 승인과 대조하고 GPU 우회/장애/
전체 generation/thread·LWS 비영 중앙 정산·지원 GPU 다중 노드·동일 설치 P2/P3·RC로 잇는다. 첫 배포판은 미완료다.
완료한 dev bundle FD·읽기/ACK/설치를 반복하지 않는다. 아래 다음 작업은 당시 이력이다.

2026-10-04 v0.285 [보호된 native 실행](../../design/scoped-native-launch-v0285.md): dev CPU의 sealed Create/Start·
같은 signed journal의 별도 process 재개와 Known/Unresolved 무재실행을 수용했다. 실제 정상/Start Receipt 유실2시험은
각 원래 기한의 process2개 종료·unit5개 정리이며 launch 긍정 boolean은 시험 전용이다. 신규25·관련854/854·전체
6,674 수집만이다. **다음 P1-O3는 actual allocation/source current reader·같은 custody·node handler 권한/지속성/
config/reload/rollback·실제 containerd/OCI 호출 연결**이다. 이어 GPU 전체 반환/우회/장애·사용자 LWS 비영 중앙 정산·
지원 GPU 다중 노드·동일 설치 P2/P3·고정 RC를 수용한다. 완료한 dev bundle FD 확인을 반복하지 않는다.
중앙 회계/Unknown·node/GPU/source 변경은 없고 첫 배포판은 미완료다. 아래 다음 작업은 당시 이력이다.

2026-10-04 v0.284 [native State와 PID 연결](../../design/native-runtime-state-v0284.md): 기존 custody 아래에서
bounded native State·closed ID/status/PID·전후 현재 권한 검사와 원래 PID consumer를 구현했다. 실제 dev CPU의
sealed State3회·signed journal 재시작·원래 기한 종료·unit5개 정리를 수용했다. 실제 pilot GET은 head16/Gap이며
positive source/allocation 권한이 아니다. 신규43·관련829/829·전체6,649 수집만이다. **다음 P1-O3는 실제 allocation/
source current reader·같은 custody 연결·node handler 영향/권한/지속성·sealed Create/Start bundle FD 확인**이다.
이어 GPU 허용·우회/단절/restart/manager/clock fault/전체 generation/thread·LWS 비영 중앙 정산·지원 GPU 다중
노드·동일 설치 P2/P3·고정 RC를 수용한다. 같은 질문/읽기/ACK/설치는 반복하지 않으며 첫 배포판은 미완료다.

2026-10-04 v0.283 [OCI 기한 연결](../../design/oci-deadline-v0283.md): spec/resource 이름 순환을 제거하고 native custody의
선택 exact cgroup gate·boot/start/exe/pidfd·domain/threaded 읽기를 구현했다. 실제 개발 host rootless CPU container1개
Create/Start·원래 기한의 process2개 종료·helper exited 성공·stopped/Delete·known unit5개 정리를 수용했다.
events ENODEV는 empty가 아니며 production 권한/정산 flag는 false다. 신규43·관련523/523·전체6,606 수집만이다.
**다음 P1-O3는 actual allocation/source head·기존 custody current reader/native State/PID·node handler 영향/권한/
지속성/config/reload/rollback·GPU 장치 허용/직접 우회/단절/restart/manager/clock fault/모든 generation/thread**이다.
같은 질문/읽기/ACK/설치를 반복하지 않는다. GPU 반환·LWS 비영 정산·지원 GPU 다중 노드·동일 설치 P2/P3·고정 RC·
첫 배포판은 미완료이며 중앙 회계/SQL/Unknown은 변경하지 않았다.

2026-10-04 v0.282 [OS 절대 기한](../../design/systemd-deadline-v0282.md): 원래 target/deadline의 고정 guardian/helper/
timer와 typed native 확인을 구현했다. 개발 호스트 CPU2개/호출자 선종료·pidfd 종료/cgroup populated0·helper 성공을
수용하고 unit3개를 정리했다. diagnostic이며 actual node/container/GPU/독립 deadline 권한은 아니다.
신규70·관련480/480·전체6,563 수집만이다. **다음 P1-O3는 actual allocation/source head·기존 custody·CPU OCI
Create/Start의 cgroupsPath/process/exe·launch 직전 OS 확인·직접 우회/단절/restart/manager 장애/모든 generation**이다.
concrete node system-manager/handler 권한·지속성/config/reload/rollback 영향을 기존 pilot 승인과 대조하고 같은
질문/읽기/ACK/설치는 반복하지 않는다. GPU 반환·LWS 비영 정산·지원 GPU 다중 노드·동일 설치 P2/P3·고정 RC·
첫 배포판은 미완료다. 중앙 경로·SQL·Unknown은 변경하지 않았다.

2026-10-04 v0.281 [내구 dispatch 연결](../../design/runtime-dispatch-journal-v0281.md): 기존 journal schema·서명/
EXTRA/fsync/flock·guard를 재사용하여 native intent/result·Known/Unresolved 재개와 target/custody pin을 연결했다.
신규55·관련410/410·전체6,493 수집만이며 actual current_reader/head·OS deadline·노드 handler는 없다.
**다음 P1-O3는 실제 allocation/source head와 custody·독립 OS deadline 및 CPU container Create/Start·직접 우회/
단절/재시작·FD/cgroup/전체 generation 검증**이다. concrete host 설치/config/reload/rollback 영향은 기존 pilot 승인에
대조한다. 같은 승인/읽기/ACK/설치는 반복하지 않는다. 전체 GPU 반환·LWS 전체 현재성·기존 비영 정산·지원 GPU
다중 노드·동일 설치 P2/P3·고정 RC·첫 배포판은 미완료다. 새 중앙 권위·회계기·SQL은 없다.

2026-10-04 v0.280 [고정 native 연결](../../design/scoped-native-runc-v0280.md): guard를 sealed ELF/subprocess·
private root/bundle/spec/ID pin에 연결하고 native 준비 뒤 현재성·원래 start_before를 재검사한다. 신규69·관련256/256·
전체6,438 수집만이며 개발 호스트 runc State2회는 actual node/GPU 집행이 아니다. 새 journal/중앙 권위/회계기는 없다.
**다음 P1-O3는 기존 불변 dispatch의 실제 custody·current allocation/source head·독립 OS deadline 연결 및 CPU
Create/Start·우회/단절/재시작·FD 검증**이다. concrete handler의 지속성/config/reload/rollback·system Pod 영향은
기존 격리 pilot 승인과 대조한다. 같은 승인/읽기/ACK/설치를 반복하지 않는다. 실제 전체 generation/GPU 반환·
LWS 전체 현재성·기존 비영 정산·지원 GPU 다중 노드·동일 설치 P2/P3·고정 RC·첫 배포판은 미완료다.

2026-10-04 v0.279 [사용자 runtime guard](../../design/scoped-runtime-guard-v0279.md): 기존 LWS binding·원래 start_before/
deadline·allocation 원문 SHA와 current provider custody를 잇는 Create/Start·Known/Unresolved·owned 복구/fresh State를
로컬 구현했다. 기본 live backend/설치·기존 API/worker 연결·새 journal/authority/회계기는 없다.
신규82·관련187/187·전체6,369 수집만이며 fixture/주입 native는 actual fence/반환이 아니다.
**다음 P1-O3는 실제 native binary/root/spec·기존 journal·current allocation/source head·독립 OS deadline 연결과 CPU
우회/단절/재시작 시험**이다. 설치 영향/지속성/rollback은 기존 pilot 승인과 대조한다. 이어 실제 전체 generation/
GPU 반환·LWS 전체 현재성·기존 비영 정산·지원 GPU·동일 설치 P2/P3·고정 RC를 수용한다. 같은 읽기/ACK/설치는 반복하지 않는다.

2026-10-04 v0.278 [실제 imports 조사](../../design/release-pilot-runtime-import-actual-v0278.md): 사용자 지시로 추가
읽기 대기를 해소하고 fresh UID/권한의 실제 imports8/root4를 수용했다. 두 노드의 fragment1/324바이트·같은 SHA와
NVIDIA handler 선언을 확인했으나 NRI 필수 집행기/validator 선언은 없다. native 적용·active runtime·집행기 부재
또는 fence/반환을 증명하지 않는다. 공용 native reader/private transport와 신규36·관련250/250을 완료했고 전체
6,287은 수집만이다. **다음 P1-O3는 전용 사용자 실행의 실제 독립 producer 연결과 Create/Start 우회·연결 소실/
기한/재시작·모든 generation 반환 시험**이다. 전역 runtime/advertiser 변경 영향은 기존 승인과 대조한다.
같은 읽기 질문/ACK/설치를 반복하지 않는다. LWS 전체 현재성·기존 비영 중앙 정산·GPU·P2/P3·고정 RC는 남는다.
아래 응답 대기 표시는 당시 이력이다.

2026-10-04 v0.277 [imports 제한 읽기](../../design/release-pilot-runtime-import-read-v0277.md): 응답 대기 중 독립 로컬
구현을 완료했다. one-directory/32파일/각1MiB/총4MiB·no-follow FD·전후 path/list/file identity·비밀 제외와 기존
parser/projection을 공유한다. root version3 계약은 유지하고 fragment 선언을 원래 SHA/version으로만 보존한다.
신규49·관련214/214·전체6,251 수집만·actual 접촉/변경0이다. **다음 P1-O3는 기존 추가 읽기 범위 응답→fresh UID/
권한→실제 bounded 읽기와 native 적용/집행 경로 검토**다. 질문이나 완료한 ACK/설치를 반복하지 않는다.
LWS 전체 현재성·독립 O3/비영 중앙 정산·GPU·동일 설치 P2/P3·고정 RC는 남으며 아래는 당시 이력이다.

2026-10-04 v0.276 [사용자와 runtime 범위](../../design/release-pilot-user-runtime-scope-v0276.md): 같은 승인 OIDC
갱신·고정 TLS의 실제 사용자 CLI7개를 수용했다. 기존 ExecutionUnknown/ApiAbsent·관측/source/정산0·hold Unknown을
유지하며 DB 직접 접속/SQL·회계 변경0이다. 신규25·관련165/165·전체6,202 수집만이다. 승인된 root 메모리 읽기로
imports1의 정확한 config-v3.toml.d 패턴을 확인했지만 imports 파일/디렉터리·socket·native 집행은 미검증이다.
**다음 P1-O3는 그 정확한 경로의 bounded 추가 읽기 범위 확정→fresh UID/권한→실제 집행 경로 검토**다.
추가 읽기 응답은 아직 없으며 같은 relay/root 승인을 반복하지 않는다. LWS 전체 현재성·독립 O3 증거/비영 정산·
지원 GPU 다중 노드·동일 설치 P2/P3·고정 RC는 남는다. 완료한 ACK/설치 반복이나 Unknown 우회는 하지 않는다.
아래는 당시 이력이다.

2026-10-04 v0.275 [실제 원본 relay](../../design/observation-node-relay-actual-v0275.md): system 자격 목적지 승인을
수신했고 fresh 현재 대상/PSA·source/capture→native mount false 생략 보정→dry-run5/5·내구 CAS/UID 생성→
원본 ACK/witness16·두 번째 전달/제출0·같은 DB SHA→known UID 정리5/5·최종 readback/PSA 불변을 수용했다.
원문/head/Gap/key·중앙 경로·Unknown을 유지한다. 신규28·관련395/395·229.15초·전체6,177 수집만이다.
**다음은 사용자 LWS 전체 source/session/rank/Pod UID·철회/epoch/currentness와 O3 독립 allocation/fence/
기한/반환·같은 실행의 비영 중앙 정산**이다. 이어 지원 GPU 다중 노드·동일 설치 P2/P3·고정 RC를 수용한다.
완료한 ACK/재시작·설치/rollout은 반복하지 않는다. 첫 배포판은 미완료이며 아래는 당시 이력이다.

2026-10-03 v0.274 [relay/API namespace 분리](../../design/observation-relay-namespaces-v0274.md): 외부 자격 목적지
변경 응답을 기다리는 동안 필요한 로컬 v2 계약·현재 권한·정책·CLI와 실패/경쟁/재시작을 구현했다. v1 같은
SHA/head0·guard bytes·journal schema·중앙 회계는 유지한다. 신규58·관련367/367·173.62초·전체6,149 수집만이다.
별도 private v2 준비/init/status는 로컬 증거이며 실제 접촉/ACK/자격 목적지 변경0이다. **다음은 기존 system
목적지 범위 확정 뒤 fresh 주체/두 namespace UID/PSA·node/boot·source/capture→v2 dry-run·원본 ACK/witness·
같은 원본 재시작·known UID 정리**다. API ingress1은 제품에 유지하고 namespace/RBAC/DB/worker 정책은 변경하지
않는다. 기존 질문을 반복하지 않는다. LWS 전체 현재성·O3/GPU·동일 설치 P2/P3·고정 RC는 남는다. 아래는 이력이다.

2026-10-03 v0.273 [실제 relay admission 거절](../../design/observation-relay-admission-v0273.md): 제품 namespace의
ACK/source Secret 전달 승인은 수신했다. 실제 current 대상·source receipt/archive16·관리 capture는 통과했지만
server dry-run은 제품 `baseline`의 outbox hostPath 금지로 거절됐다. 영속 생성/ACK0·원래 plan/head0/intent0이며
제품 PSA/DB/worker/Unknown은 보존한다. 신규 실패/재시작5·관련230/230·151.84초·전체6,091 수집만이다.
**다음은 기존 격리 system namespace로 relay Secret1·Pod2·egress1의 목적지를 제한 변경하는 범위 확정→두
namespace 신원 계약/회귀→실제 ACK/동일 원본 재시작/UID 정리**다. API ingress1은 제품 namespace에 남기며
namespace/RBAC 정책은 변경하지 않는다. 기존 승인은 재요청하지 않는다. LWS 전체 현재성·O3/GPU·P2/P3·RC는
남는다. 아래는 당시 이력이다.

2026-10-03 v0.272 [전체 로컬 회귀](../../evidence/local-full-regression-v0272-2026-10-03.json): 초기8개 실행은
6,084통과/보정한 월 fixture1실패로 끝났고 unchanged6,040+수정 후 관련46의 비중복 수용 집합은 현재6,086건과
같다. source bytes/helper AST·JUnit ID의 중복/누락0을 확인했으며 단일 최신 전체/고정 RC로 승격하지 않는다.
**다음은 필수 actual O2 ACK/재시작/UID 정리**다. 승인된 동일 범위는 재승인하지 않으며 새 host 쓰기/자격 목적지
변경분을 대조한다. node 쓰기/source Secret 전달의 구체 범위 응답은 미수신이다. LWS 전체 현재성·O3 독립 증거/
비영 정산·GPU·동일 설치 P2/P3·clean RC는 남는다. 아래는 이력이다.

2026-10-03 v0.271 [Credit 월 구분 검증](../../evidence/credit-month-regression-v0271-2026-10-03.json): 누적 변경의
전체 로컬 회귀에서 고정9월 사용량/current wallet의 fixture 충돌을 독립 재현하고 현재/이전 월 두 사례로 보정했다.
제품 집계/권한·SQL/회계는 변경하지 않았다. 최종 관련46/46·수정 후 전체6,086 수집만이며 초기6,085건의8개
전체 실행은 진행 중이다. **다음은 같은 handle의 최종 결과와 현재 소스 범위 대조**다. O2 실제 ACK/재시작/UID 정리,
LWS 전체 현재성·O3 독립 증거/비영 정산·GPU·같은 설치 P2/P3·고정 RC 완료로 계산하지 않는다. 아래는 당시 이력이다.

2026-10-03 v0.270 [관리 capture 범위 검증](../../design/observation-capture-check-v0270.md): 원래 Secret/key 없이
기존 readonly receipt/journal·relay 등록/계획 종료/head를 연결했다. 실제3 identity 부재·source Pod list2 빈 결과·
원래 이력 bytes 불변을 수용했다. 관리된 API 범위이며 호스트 전체 writer/승인/fence는 false다. 신규43·관련304/304·
전체6,085 수집만이다. **다음은 P1-O2 fresh node 원본→실제 ACK/재시작/UID 정리**이며 구체 host 쓰기/source
Secret 전달 응답은 미수신이다. 같은 승인은 반복하지 않는다. LWS 전체 현재성·O3/GPU·동일 설치 P2/P3·고정 RC는 남는다.
아래는 당시 이력이다.

2026-10-03 v0.269 [source 사전 확인](../../design/observation-source-check-v0269.md): 공식 읽기 전용 CLI·실제
metadata16/source38·현재 등록/서명 원문/head·receipt/archive16/store/Gap을 수용했다. node 원본 조회/ACK·Secret
전달·클러스터 객체/DB 직접 접속/GPU/정산 변경0이며 closed-writer 범위는 미검증이다. 신규43·관련263/263·
전체6,042 수집만이다. **다음은 P1-O2 fresh writer/원본·실제 node ACK/재시작/UID 정리**이며 구체 host 쓰기/
source Secret 전달 응답은 미수신이다. 같은 승인 작업은 반복 승인하지 않는다. 사용자 LWS 전체 현재성·O3/GPU·
동일 설치 P2/P3·고정 RC는 남는다. 아래는 당시 이력이다.

2026-10-03 v0.268 [노드 relay 내구 lifecycle](../../design/observation-relay-lifecycle-v0268.md):
공식 CLI의 현재 권한/UID·내구 intent/CAS·순차 report/SHA·역순 UID 정리를 구현했다. 기존 SQLite 방식과 schema
bytes/형식을 공유하며 known UID 정리는 옛 boot/노드 건강에 막히지 않는다. canonical plan 재로드도 보정했다.
신규77·관련314/314·전체5,999 수집만, actual 접촉/변경·host ACK/자격 전달0이다. 같은 실제 입력은 로컬 init/status만
수용했다. **다음은 P1-O2 실제 CLI node ACK/같은 원본 재시작/정리**이며 새 host 쓰기/source 전달 범위 응답은
미수신이다. 사용자 LWS 전체 현재성·O3/GPU·같은 설치 P2/P3·고정 RC는 남는다. 아래는 당시 이력이다.

2026-10-03 v0.267 [노드 원본 relay](../../design/observation-node-relay-v0267.md):
같은 registration/서명 원문/head·현재 중앙 receipt/archive로 ACK/witness를 재개하는 실행 guard와 private 계획을
구현했다. 부분 commit·응답 유실/경쟁도 이력을 삭제하지 않으며 receipt 누락은 POST 전에 중단한다.
실제 metadata GET9개·현재 UID/boot/Ready·API8443 named port와 로컬 준비를 확인했다. node ACK/자격 전송·
dry-run/create·DB 접속은0이다. **다음은 P1-O2의 실제 node relay/ACK 재시작과 lifecycle 내구 intent/UID 정리**다.
새 node 쓰기/source bearer 전달의 범위 응답은 미수신이며 같은 승인 범위의 작업은 재승인 없이 진행한다.
제품 package v0.263·actual image v0.259/schema062다. 신규62·최종258/258·전체5,922 수집만이며 이전/실패를 합산하지 않는다.
사용자 LWS 전체 현재성·O3 독립 증거/비영 정산·지원 GPU·같은 설치 P2/P3·고정 RC는 남는다. 아래는 이력이다.

2026-10-02 v0.266 [실제 원문 보관과 동일 PVC 재시작](../../design/release-pilot-archive-restart-v0266.md):
공개 JWKS 회전 승인 대기를 해소했고 새 operator/user 실제 인증·공식 intent/verify32개·archive16/readback16/
operator 사본 witness16·새 API의 같은 PVC/store·raw/receipt/Gap/head·delivered0을 수용했다. worker3개·Unknown1/
usage/ledger0은 유지한다. 두 host config의 제한된 projection은 imports1 미해결이며 fence/반환 권한이 아니다.
관련104/104·전체5,860 수집만, private fixture3개와 actual 결과를 합산하지 않는다. node 원본 ACK는 미재조회다.
**다음은 node-side relay/ACK 재시작·실제 사용자 LWS 전체 신원/철회/epoch/currentness**다. O3 imports/실제 집행
범위·독립 증거/비영 정산·지원 GPU·같은 설치 P2/P3·고정 RC는 남는다. 같은 pilot/issuer/주체/1시간 공식 갱신과
일반 개발·시험·재시도는 반복 승인 없이 진행하되 새로운 대상/권한/host 영향/민감 목적지는 변경분을 대조한다.
완료한 원문 보관/PVC 설치/rollout을 반복하지 않는다. 첫 배포판은 미완료이며 아래는 당시 이력이다.

2026-10-02 12:34:22~12:34:23 UTC [다음 실행 범위 감사](../../evidence/release-pilot-next-scope-audit-2026-10-02.json):
고정 node/boot·toolkit helper 두 개는 Ready/Running이며 과거 restartCount1을0으로 요구한 임시 진단은 보정했다.
설정 원문/node exec·제품/OIDC/DB 변경0·pytest 수집/실행0이다. archive 설치는 완료돼 반복하지 않는다.
**O2는 공개 JWKS 회전 승인, O3는 정확한 기존 helper/config.toml의 제한된 메모리 읽기 승인 응답이 필요하다.**
독립 로컬 구현 이후 더 진행할 필수 actual 경로가 막혔으며 선택 기능을 추가하지 않는다. 승인 후 현재 UID/boot/
권한을 다시 확인하고 O2 raw16/witness/same-PVC restart, O3 실제 profile 적격성·독립 증거·비영 정산으로 잇는다.
이어 지원 GPU·같은 설치 P2/P3·고정 RC 전체 회귀다. 이전 수집/통과는 이번 실행으로 합산하지 않는다.

2026-10-02 v0.265 [runtime 설정의 제한된 로컬 검사](../../design/release-pilot-runtime-inspection-v0265.md):
기존 private FD/SHA와 bounded TOML v3의 고정 field/value projection을 구현했다. defaults/생략은 Unknown·imports는
미해결이며 비밀/임의 값·parser 상세 오류를 출력하지 않는다. 새 authority·회계기·원격 수집기는 없다. 신규68·관련
125/125·전체5,860 수집만이고 read 경쟁/32동시 reader·native CLI 재시작·권한false를 시험했다. actual 접촉/변경0이다.
**다음은 승인된 current operator 인증→공식 CLI raw16 intent/verify/witness→같은 PVC/API 재시작**이다.
공개 JWKS 회전 승인 응답은 대기다. O3 host 조사 전에 current helper UID·두 node/boot·config/file/field·민감 입력
목적지·비밀 제외·imports/영향을 기존 승인과 대조한다. 로컬 projection을 fence/반환 증거로 승격하지 않으며
node ACK/currentness·실제 비영 정산·지원 GPU·같은 설치 P2/P3·고정 RC는 남는다. 아래는 당시 이력이다.

2026-10-02 v0.264 [실제 runtime 구성과 O3 범위](../../design/release-pilot-authority-inventory-v0264.md):
고정 target/subject·제품 namespace UID·노드 UID/boot를 전후 확인하고 RuntimeClass5·선택 DaemonSet10·DRA v1을
읽었다. DeviceClass0·ResourceSlice0·제품 namespace ResourceClaim0이며 기존 두 GPU 노드 Ready/GPU1 광고다.
workstation2는 Ready/cordoned·GPU 광고 없음이며 시험 범위에 추가하지 않았다. host 실제 profile·독립 fence/반환·
CUDA·정산은 미수용이다. actual 변경/DB 연결/node exec0·pytest 수집/실행0, 직전156/156·5,792 수집만은 이전 기록이다.
**다음은 승인된 current operator 인증→공식 CLI raw16 intent/verify/witness→같은 PVC/API 재시작**이다.
공개 JWKS 회전 승인 응답은 대기이며 완료한 설치/rollout을 반복하지 않는다. O3 host 조회는 정확한 helper UID·
노드/boot·file/field·비밀 제외·영향을 고정하고 기존 승인과 대조한 뒤 실행한다. node ACK/currentness·비영 정산·
지원 GPU·같은 설치 P2/P3·고정 RC 전수 회귀는 남는다. 아래는 당시 이력이다.

2026-10-02 v0.263 [공식 CLI TLS 연결과 archive 여정](../../design/release-operator-cli-loopback-tls-v0263.md):
CLI의 pinned CA/loopback·원래 Host/SNI·single origin·현재 중앙 admin/멱등 key를 연결했다. 새 `/tmp` DB/native TLS의
공식 CLI4건 intent/verify·commit 후 응답 실패/재개·user 거절·source witness4·같은 store의 두 API 프로세스/bytes/
receipt/활성 Held Credit·회계 불변을 수용했다. 실제 current4개 Ready/restart0와 CLI 만료 token 거절·독립401을
확인했고 actual OIDC/DB·제품/PVC·원문/회계 변경0이다. 신규40·관련156/156·전체5,792 수집만, wheel7/source513·
fresh offline dependency31/module7/console25다. **다음은 승인된 current operator 인증→공식 CLI raw16 intent/verify/
witness→같은 PVC/API 재시작**이며 공개 JWKS 회전 승인 응답은 대기다. 이를 위한 image rollout은 반복하지 않는다.
node ACK/user currentness·O3/GPU·같은 설치 P2/P3·고정 RC 회귀는 미완료다. 아래는 당시 이력이다.

2026-10-02 v0.262 [영속 archive 설치와 운영자](../../design/release-pilot-archive-operator-v0262.md):
사용자 승인 뒤 current 대상/17권한·class·DB PVC·제품 Ready와 전용 Longhorn1GiB 생성/known UID·Bound/PV를
확인했다. 공식 고정 plan/내구 intent의 Secret config·API-only mount CAS는 이미 적용됐으며 native readOnly=false
생략만 보정해 같은 plan 재개·추가 patch0·4개 Ready/restart0·현재 Pod/RS template을 수용했다.
root UID10001/mode02700·marker0600·object0, native DB TLS/password READ ONLY의 Unknown1·usage/ledger0이다.
source HTTPS protocol 활성·head16/Gap·Hot16·ArchiveVerified0이며 신규46·관련178/178·전체5,752 수집만이다.
**다음은 current operator 인증→같은 raw16 intent/verify·source bundle/witness→같은 PVC/API 재시작**이다.
공식 공개 JWKS 회전의 추가 승인 응답은 대기이며 이번 OIDC 변경/원문 archive 쓰기0이다. DB/PVC·worker3개·
image v0.259·RBAC/host/GPU·source/key/보호 outbox와 과거 Unknown을 보존한다. 이어 node ACK/전체 user currentness·
O3 실제 독립 증거/비영 정산·지원 GPU·같은 설치 P2/P3·고정 RC 전수 회귀다. 아래는 이력이다.

2026-10-02 v0.261 [실제 자격 회전과 제품 배포](../../design/release-pilot-credential-rollout-v0261.md):
사용자 승인 뒤 기존4개 정지/Pod0·DB5역할 원자 회전/세션0·Secret CAS·새 API CA/cursor·알려진 pilot CA 전환/
복귀와 실제 TLS/SCRAM5역할·옛28P01·금지42501을 수용했다. native PodList 타입 생략과 password 미사용 TLS의
false positive를 보정했다. 신규13·최종4파일199/199·전체5,706 수집만이다. 최신 v0.259 제품 CAS rollout·멱등
재실행·새 image4개 Ready/restart0·실제 TLS/역할 재검사도 완료했다.147개 보존 해시 일치(대용량 이력2테이블 제외),
예약/hold Unknown1·usage/ledger0·기존 DB/PVC·source 원문·listener0을 유지했다.
**다음은 별도 archive1GiB/API-only 범위 확정→같은 store witness/재시작 readback·node ACK/전체 user currentness**다.
외부 trust/credential custody·DB bootstrap/복원 입력 수용은 미완료이며 전역 사고 복구를 true로 바꾸지 않는다.
이어 O3 실제 집행 영향/독립 원문·같은 LWS의 비영 정산·지원 GPU·같은 설치 P2·P3/고정 RC 전체 회귀다.
완료한 회전/반입/rollout을 반복하지 않는다. 이번 archive/PVC·새 host observer/권한·GPU 실행0이다. 아래는 이력이다.

2026-10-02 07:05:39 UTC [제품 복구 gate 감사](../../evidence/release-pilot-recovery-gate-audit-2026-10-02.json):
실제 제품 namespace의 기존 UID·Deployment4개 desired/Ready1·observed generation과 v0.244 image를 확인했다.
v0.259 노드 반입은 실제 제품 rollout이 아니다. 제품/시험 소스 변경·pytest 수집/실행·Secret/DB/host 변경0이다.
기존 authority relay는 공급된 적격 원문의 전달 경로이며 native 집행/외부 profile의 실제 수용을 대신하지 않는다.
다음은 구체 승인 뒤 current 전체 spec/UID로 공식 자격/API trust 복구 plan 준비·제품4개 유지보수 정지/Pod0·
DB5역할/세션 회수·Secret CAS·새 API trust/전체 client custody·제품 복귀와 옛 자격 거절/새 TLS·역할 검증이다.
DB route/CA·schema·OIDC/catalog·DB PVC·원문/Unknown은 보존한다. 승인 대기를 기존 image 승인으로 우회하지 않는다.

2026-10-02 v0.260 [최신 image 실제 반입](../../design/release-pilot-latest-image-v0260.md): 현재 대상/권한14·
boot/건강/helper/disk 뒤 승인된 dry-run4/4·TLS ACK·독립 ref/content·CPU0 smoke·임시5 UID 정리/receipt·
listener0을 수용했다. 실제 노드 image v0.259/schema062다. 제품/시험 소스 변경0·관련135/135·전체5,693 수집만이며
제품 rollout/DB·제품 자격/API trust/PVC·GPU/정산·Unknown 변경0이다. **다음은 승인된 exact 제품 자격/API trust·
전체 client custody 복구와 옛 자격 거절/새 TLS·DB5역할·제품 복귀 수용**이다. actual 복구와 별도 archive 승인 응답은
대기다. 이어 이번 image exact manifest/CAS rollout·영속 archive/node ACK/currentness·O3 비영 정산·지원 GPU/P2/P3다.
완료한 반입을 반복하거나 amd64 CPU smoke를 GPU/arm64·사용자 수용으로 확대하지 않는다. 아래는 이력이다.

2026-10-02 v0.259 [목표 manifest와 최신 image](../../design/release-target-manifest-image-v0259.md): 실제
host/image Python 불일치를 확인하고 기존 공식 manifest의 target 쌍을 구현했다. 최신 Client 포함 새 amd64 후보의
wheel7/source/설치512·CLI25·native TLS redirect/CA 거절을 수용했다. 신규29·관련229/229·전체5,693 수집만이다.
actual 접촉/변경·반입/rollout0이며 **다음 독립 실행은 fresh 대상/권한/disk/helper 뒤 승인된 최신 image 반입/
ref-content/CPU0 smoke/UID 정리**다. actual 자격/API trust·전체 client custody 복구와 별도 archive 승인은 대기다.
복구→exact manifest/CAS rollout·영속 archive/node ACK/currentness·O3 비영 정산·지원 GPU/P2/P3는 남는다.
명시 aarch64 metadata나 local TLS를 실제 arm64/pilot 수용으로 표시하지 않는다. 아래는 이력이다.

2026-10-02 v0.258 [현재 pilot과 authority 범위](../../design/release-pilot-authority-scope-v0258.md): 실제
고정 target/subject·두 노드 Ready/GPU1 광고·지정8권한 허용을 확인했다. H200 부재나 과거 service account 권한
부족을 현재 장애로 반복하지 않는다. GPU 가용/CUDA·독립 source/host 집행·사용자 정산은 미수용이다.
제품/시험 소스 변경0·pytest 수집/실행0이며 이전60/60·5,664 수집만과 구분한다. **다음은 승인된 actual 자격/
API trust·전체 client custody·제품 복귀 수용**이다. 최신 Client 포함 artifact/CAS rollout·별도 영속 archive/
node ACK/currentness·O3 profile의 정확한 영향/독립 증거·비영 정산·지원 GPU/P2/P3는 남는다.
기존 amd64/v0.254 image는 최신 Client나 arm64 수용이 아니다. 아래는 이력이다.

2026-10-02 v0.257 [사용자 CLI TLS와 재시작](../../design/release-cli-tls-recovery-v0257.md): 기존 Client가3xx
JSON을 성공으로 반환하는 결함을 native local TLS로 재현하고2xx-only로 보정했다. 실제 CLI의 CA/hostname 거절과
redirect GET/POST·재전송 부재·같은 key, 같은 새 `/tmp` DB의 공식 HTTPS 여정·API 재시작/usage/table/sequence 불변을
수용했다. 관련60/60·신규17·전체5,664 수집만이며 actual pilot 자격/trust/DB/cluster 변경0이다.
**다음 필수 티켓은 승인 확인 후 actual 자격/API trust 복구·전체 client custody·제품 복귀 수용**이다. 최신 Client를
포함한 source/wheel/image 대조 뒤 exact manifest/CAS rollout으로 잇는다. 기존 node image는 v0.254이며 이번 변경이 없다.
별도 archive/PVC 승인·same-store 재시작·actual node ACK/user currentness·O3/GPU/P2/P3는 남는다. 아래는 이력이다.

2026-10-02 v0.256 [실제 관측 보정 image 반입](../../design/release-pilot-relay-image-v0256.md): 승인된 current
대상/권한/boot·helper/disk 재검사→dry-run4/4→TLS download1/내구 ACK→import exit0/restart0→독립 ref/content→
GPU0/hostPath0 CPU smoke→임시5 UID 정리/receipt·listener0을 수용했다. 실제 node image는 v0.254다.
관련135/135·신규0·전체5,647 수집만이며 제품 rollout·DB·제품 Secret/trust/PVC·GPU/authority/정산 변경0이다.
**다음 필수 티켓은 승인된 actual 자격/API trust 복구·전체 client custody·제품 복귀 수용**이다. 복구 후 이번 image의
exact manifest/CAS rollout으로 잇고 반입을 반복하지 않는다. 별도 archive/PVC 승인·same-store 재시작·actual node ACK/
전체 user currentness·O3·지원 GPU·P2/P3/고정 RC 전체 회귀는 남는다. 승인 응답은 대기이며 아래는 이력이다.

2026-10-02 v0.255 [offline 후보 image](../../design/release-runtime-relay-image-v0255.md): v0.254 관측 보정을 포함한
새 image/source/wheel/설치512·manifest·CLI25·dependency31·NRI import2와 local image의 native20relay ACK1/witness1을
검증했다. rollout에는 v0.254만 추가 허용하며 Secret/archive·schema062·current CAS와 권한 경계를 유지한다.
관련169/169·신규9·전체5,647 수집만이다. actual 접촉/변경·반입/rollout·Unknown 해제0이다.
**다음 필수 티켓은 승인된 actual 자격/API trust 복구와 전체 client custody·제품 복귀 수용**이다. 승인된 반입 범위는
fresh 대상/권한/disk/helper→새 artifact TLS-ACK/ref-content/CPU0 smoke/UID 정리로 잇고 복구 후 제품 rollout을 수용한다.
별도 archive/PVC 승인·same-store 재시작·actual node ACK/전체 user currentness·O3·GPU·P2/P3는 남는다. 아래는 이력이다.

2026-10-02 v0.254 [관측 relay 경쟁 보정](../../design/observation-outbox-concurrency-v0254.md): P1-O2의 기존
outbox에서 동시 ACK·archive witness의 현재 quarantine/비교/저장을 짧은 SQLite transaction으로 직렬화했다.
같은 receipt20개 relay의 ACK1·reopen, 다른 receipt/store·역행·commit 응답 유실·writer contention·프로세스 종료와
새 `/tmp` 중앙 API의 활성 Credit/예약 불변을 검증한다. 신규20·전체5,638 수집만과 최종 관련 결과는 최신 증거를 따른다.
actual은 기존 target UID/boot/Ready read-only 대조뿐이며 cluster/DB/Secret 변경·Unknown 해제0이다.
**다음 필수 티켓은 승인된 current 대상/route의 actual 자격/API trust 복구와 전체 client custody·제품 복귀 수용**이다.
이어 이번 소스를 포함한 artifact 대조/rollout, 별도 승인된 영속 archive/PVC·same-store 재시작, 실제 node ACK·
전체 user source/currentness·O3 비영 정산·지원 GPU·P2/P3다. 아래 기록은 당시 이력이다.

2026-10-02 v0.253 [TLS와 역할 검사](../../design/release-pilot-credential-checks-v0253.md): 기존 운영자의 읽기 전용
verify-credentials에 고정 Host/SNI·새 CA/exact leaf·health·옛 CA 거절, native TLS의5역할 새 로그인·42501·옛 password
28P01을 연결했다. 현재 권한/대상·입력/trust·native desired를 대조하고, 통신 실패를 인증 거절로 세지 않는다. trace는
128KiB 봉인 memory FD 전용이다. local TLS terminator/합성 API·Kubernetes 관련268/268·신규28·전체5,618 수집만이다.
actual 자격/API CA·trust 및 storage/API 승인은 대기이며 이번 실제 접촉/회전/배포/Unknown 해제0이다.
**다음 필수 티켓은 승인된 current 대상/route의 공식 실제 복구와 TLS/역할 검사·전체 client trust/custody 수용**,
이어 v0.248 rollout/readiness/멱등성 및 별도 승인 후 archive PVC/witness·same-store 재시작이다. node-side ACK/
전체 사용자 관측·O3 비영 정산·지원 GPU·P2/P3는 남는다. 아래 기록은 당시 이력이다.

2026-10-02 v0.252 [공식 자격 복구 운영자](../../design/release-pilot-credential-operator-v0252.md): 기존 plan/native
DB·Secret CAS·runtime을 inspect/quiesce/database/secret/trust/resume/verify CLI로 연결했다. 현재 권한/FD/UID/boot·
전체4개 spec·Pod0·내구 intent를 확인하며 image/release/archive/회계를 보존한다. 합성 Kubernetes+새 `/tmp` DB에서
부분 정지/복귀·응답 유실·경쟁·fsync·drift·옛 자격 Pod/RS를 검증했다. 관련240/240·신규51·전체5,590 수집만이다.
actual 자격/API CA·trust 및 별도 storage/API 승인은 대기이고 이번 실제 접촉/회전/rollout/Unknown 해제0이다.
**다음 필수 티켓은 승인 뒤 current 대상/DB scope 재검사와 공식 운영자의 실제 적용·옛 자격 거절/새 TLS·역할별 권한·
client trust·제품 복귀 수용**, 이어 v0.248 same-schema rollout/readiness/멱등성이다. 별도 승인 후 archive PVC/witness·
same-store 재시작, node-side ACK/전체 사용자 관측·O3 비영 정산·지원 GPU·P2/P3로 잇는다. runtime Ready와 로컬 성공은
사고 복구나 첫 배포판 완료가 아니다. 아래 기록은 당시 이력이다.

2026-10-02 v0.251 [pilot 자격 회전 준비와 복구](../../design/release-pilot-credential-recovery-v0251.md):
offline private CLI와 native5역할 원자 회전·commit 응답 유실 대조·정확한 세션 종료 요청/별도 부재 조회를 구현했다.
Secret metadata·DB identity/flags·release/OIDC/archive/bootstrap/DB CA를 보존한다. 기본 사고 복구는 다른 신뢰 키의
API CA를 요구하며 같은 CA 일반 회전을 노출 자격 철회로 인정하지 않는다. actual 자격/CA·trust 승인과 별도
storage/API 승인은 응답 대기이고 이번 실제 접촉/회전/rollout/Unknown 해제0이다. 신규55·최종189/189·전체5,539 수집만이다.
**다음 필수 티켓은 승인 범위의 current 대상/권한·제품 Pod0→고정 plan DB5역할·세션 회수/부재→Secret CAS·새 trust·제품
복귀의 공식 operator 통합과 실제 수용**, 이어 v0.248 same-schema rollout/readiness/멱등성이다. 별도 승인 후 PVC/archive
witness·same-store API 재시작으로 잇는다. node-side ACK/전체 사용자 source·O3 실제 독립 정산·GPU·P2/P3는 남는다.
이 로컬 함수/fixture 성공을 실제 사고 복구나 P1/P2 완료로 표시하지 않는다. 아래 기록은 당시 이력이다.

2026-10-02 v0.250 [실제 image 반입과 배포 준비](../../design/release-pilot-current-image-v0250.md): v0.248의 실제
TLS 내구 ACK/import/node ref-content·GPU0/hostPath0 CPU smoke와 임시5 UID 정리를 완료했다. 기존 rollout의 좁은
v0.248 허용·비밀 없는 SHA receipt·보존/실패/경쟁/재개15건을 추가했다. 최종283/283·전체5,484 수집만이다.
preflight 요약 오류로 DB5역할 비밀번호·API TLS 개인키·cursor secret이 도구 출력에 포함돼 회전을 요청했다.
비밀 값을 문서/Git에 재기록하지 않는다. 실제 rollout dry-run/apply0·제품4개 마지막 GET v0.244·DB 접촉/Unknown 해제0이다.
**다음 필수 티켓은 구체 pilot 자격 회전 승인→부분 완료 재개·검증→v0.248 current same-schema rollout/readiness/멱등성**,
별도 storage/API 승인 후 PVC owner/CAS·raw16 archive witness/same-store 재시작이다. node-side ACK/전체 user source·
O3 독립 authority/비영 정산·지원 GPU·P2/P3도 남는다. 아래 기록은 당시 이력이다.

2026-10-02 v0.249 [최신 offline image 검증](../../design/release-runtime-image-verification-v0249.md): 기존 설치 도구의
exact image 모드/공식 recipe로 wheel7/source/설치512·manifest·dependency31·CLI25·NRI import2를 실제 local 수용했다.
초기 config ID FROM/공개 manifest root0600 실패를 보존하고 image 사본만0644로 보정했다. artifact는 기존128Mi 제한 안이다.
제품4개 v0.244·archive PVC 부재·DB 접촉/cluster 쓰기/Unknown 해제0이다. 최종125/125·신규35, 전체5,469 수집만이다.
**다음 필수 티켓은 current 대상/disk/helper 재검사→이미 승인된 TLS-ACK node 반입/ref-content/CPU0 smoke/UID 정리·제품
rollout 준비**이며 storage/API 승인 후 전용 PVC owner/CAS 설치와 raw16 archive witness·API 재시작 readback이다.
node-side ACK/user source·O3 독립 authority/비영 정산·GPU·P2/P3는 남는다. 아래 기록은 당시 이력이다.

2026-10-02 v0.248 [영속 archive 설치 계약](../../design/release-pilot-archive-storage-v0248.md): 기존 store·중앙 intent/
verify/receipt를 재사용하는 API-only Longhorn1GiB PVC와 fresh bundle phase45·private 기존 설치 CAS 준비를 구현했다.
UID/RV/전체 body·Bound PVC/store ID·runtime/Secret 연결·mount 충돌, config canonical root/UUID를 검증한다.
store marker가 없는데 원문/.pending이 있으면 새 신원으로 재등록하지 않는다. fsync/ENOSPC/reopen·경쟁·멱등·
비밀 비출력 시험을 추가했다. 현재 대상/권한과 actual server dry-run exit0만 확인했고 PVC 생성/API patch는 승인 대기다.
03:20:33 UTC 새 PVC 부재·기존 DB PVC Bound/API v0.244를 확인했다. systemd shared owner guard는 낮추지 않는다.
**다음 필수 티켓은 최신 package image 수용과 승인된 전용 PVC UID/PV/owner·Secret/API CAS 설치→actual retained raw16의
intent/verify/source witness·API 재시작 readback**이다. purge/PVC 삭제/DB·Unknown 해제0이며 allocation/fence 권한은 아니다.
최종 관련166/166(173.95초)·전체5,434 수집만이다. 초기165통과/UDS 경로 실패1과 중복 cohort를 합산하지 않는다.
이후 node-side ACK/user 전체 source·O3·GPU·P2/P3다.
아래 기록은 당시 이력이다.

2026-10-02 v0.247 [실제 원문/중앙 ACK 연결](../../design/release-observation-central-relay-v0247.md): 기존 outbox CLI에
pinned CA·원래 Host/SNI·명시 loopback 전송을 구현했다. fresh retained 원문16·서명/head를 검증하고 실제 중앙 commit
뒤 local ACK 전 client 실패와 새 CLI 재개16/멱등 추가0을 수용했다. operator API와 독립 READ ONLY DB의16개 raw/
envelope/registration은 exact다. receipt Accepted와 session Gap/currentness node/event Unknown·권한false는 별개다.
archive는 비활성/witness0이며 required flush exit1에도 ACK16/raw16을 보존했다. operator 사본 ACK16·노드 원본 ACK0,
projection wire_preserved=false·진단30초·공개 user group 미연결을 유지한다. schema62·Unknown 예약/hold1·usage/ledger0·
allocation/release authority source0이며 기존 provider/API 부재가 아니다. 제품4개는 여전히 v0.244다.
최종 관련178/178·전체5,377 수집만, wheel7/source payload512 SHA exact이며 새 image/전체 회귀 수용은 아니다.
**다음 필수 티켓은 P1-O2 영속 archive의 store identity/owner·설치/backup·재시작 readback, node-side ACK/재개와
전체 사용자 LWS source/currentness**다. 현재 isolated installer가 archive ownership을 거절하는 조건을 기존 store로
해결한다. 새 PVC/storage 영향은 기존 승인과 대조하고 emptyDir를 내구 archive로 수용하지 않는다.
O3 실제 독립 allocation/fence·same-attempt 비영 정산을 병행 검토하며 과거 Unknown 우회0이다. 이후 지원 GPU·P2/P3다.
아래 v0.246와 과거 기록은 당시 이력이다.

2026-10-02 v0.246 [fresh capture와 정리 복구](../../design/release-pilot-fresh-capture-v0246.md): v0.245 image의 실제
TLS-ACK import/ref-content·CPU0 smoke와 fresh source의 DurationElapsed30/sequence16·accepted=true를 수용했다.
same-inode 독립 원복과 source7/Job child·CPU 진단10 UID 정리를 완료했다. trial namespace 종료가 system 정리를 막는
결함은 DeleteNext만 좁게 분리했다. 권한/CAS/UID·불변 이력·raw Gap/권한false·보호 원문은 유지한다. 제품4개는 v0.244다.
신규 정리15건과 합성 시계 보정을 시험했다. 최종 관련230/230·전체5,355 수집만이며 최신 전수 통과로 표시하지 않는다.
**다음 필수 티켓은 P1-O2 fresh retained raw/서명/head 검증→중앙 archive/head/ACK/응답 유실·재전송·재시작/currentness**다.
이번 central transport/DB 재조회/정산/Unknown 해제0이며 public admission/GPU 검증은 아니다. O3 실제 독립 source/provider와
same-attempt reviewer 정산의 실행 가능성을 함께 확인한다. 이어 공식 사용자 여정·지원 GPU·P2/P3를 따른다.
아래 v0.245와 과거의 다음 작업은 당시 이력이다.

2026-10-02 검토 기준 `8b40338`의 [개발과 복구 절차 수정계획](../../design/release-simplification-revision-plan.md)을 저장했다.
기존 티켓·완료 기준은 유지한다. 생성/정리와 최초 기동/복구 조건 분리는 필요한 수용 결함에 적용하는 조건부 항목이며,
Credit tenant 보호를 프로젝트 단위로 단순 축소하지 않는다. 공식 CLI는 기존 중앙 경로와 journal을 재사용한다.
계획 저장은 구현·실제 시험 완료가 아니다. 다음 필수 티켓은 아래 P1-O1/O2이며 P1-O3의 증거 출처·복구 가능성은
앞 단계 진행 중 검토하되 원문 수집을 allocation/fence/회계 권한으로 승격하지 않는다.

2026-10-02 v0.245: 세 exact 범위를 승인받아 [actual source/빈 scope/current062 복원](../../design/release-pilot-approved-recovery-source-v0245.md)을
진행했다. 새 빈 scope11 UID 정리/Absent68·current062 실제 backup의142테이블/4,158,902행·sequence6 exact 격리 복원은 완료다.
fresh actual CPU2rank sum20·NRI Configure/Sync/원문16을 확인했고 socket은 current inode3089194 0:0/0755로 독립 원복했다.
source7·diagnostic10 UID cleanup도 완료다. 하지만 bounded canary가 Gap/LocalClose를 기록하고 lifecycle은 Closed/null Gap만
수용해 session accepted=false·ACK0이다. 실제 central transport/currentness/회계 권한 완료가 아니다. source/key/outbox는
protected forensic 보존 중이다. 계획 종료 계약은 로컬 구현/신규19건으로 이어갔다. marker/기간·내구 terminal/head/ready,
불시 EOF/partial/sink/interrupt·SIGTERM/restart·재개/CAS를 검증하며 raw Gap/권한false를 유지한다. **다음 필수 티켓은
P1-O1/O2 보정 image offline 반입/검증·fresh source actual→archive/head/ACK/재전송/currentness**다.
승인 대기를 다시 요청하거나 기존 Unknown1을 해제하지 않는다.
이후 O3 적격 same-attempt 독립 allocation/fence/history·현재 reviewer 정산, 실제 제품 사용자 CPU/지원 GPU 여정·제한 자격·
managed/P3를 따른다. 감사 UTC 보정의 신규3/파일10 및 관련173 통과와 source 신규19/최종집중81 통과를 합산하지 않는다.
현재 전체5,340은 수집이며 이전5,318 전수는 변경 전이다.

아래는 승인 이전 이력이다.

2026-09-30 기준 `808c6d9` 이후 재검사: source signing Secret/reviewed7 NRI lease·원복과 새 빈 admin Unknown scope11 UID
cleanup의 구체 승인 대기는 계속된다. 독립 현재 schema062 READ ONLY backup→새 private `/tmp` restore도 전체 민감 DB의
반출 목적지 승인 부족으로 실행 전에 안전 검토가 거절했다. snapshot/dump/restore0·실제 변경0이며 우회하지 않는다.
[최신 차단 감사](../../evidence/release-pilot-blocked-audit-v0244-2026-09-30.json)를 따른다. 다음은 이 세 exact 범위 승인과
fresh 환경/권한 재검사이며 기존 실행 Unknown 예약/Credit 해제는 제외한다. 이미 통과한 전수 회귀를 반복하거나 기능을 늘리지 않는다.

2026-09-30 v0.244 독립 local 검증: [실제 backup 격리 복원](../../design/release-pilot-backup-local-restore-v0244.md)은
보존된 v0.242 schema061 actual archive를 해시 재검증 후 새 `/tmp` PostgreSQL에 복원하고 기존 migrator의061→062/멱등
재실행에서142테이블/4,158,471행 SHA·sequence6·회계/위험집합 exact 보존을 확인했다. 복원본 pending command1은 재발행하지
않았으며 API/worker/issuer 미기동·fixture 종료/정리·원본 backup 보존·클러스터/원본DB/보존35DB 접촉0이다. 당시 usage/ledger0인
과거 backup이므로 현행 Unknown1·비영 billing graph·managed target/role/ACL·custody/RPO/RTO를 수용한 결과는 아니다.
최신276파일5,318건은4비중복 shard 전수 실행/통과5,318/5,318, exit0·실패/오류/건너뜀0, source915파일 byte 일치다.
[전수 회귀와 필수 gate 감사](../../design/release-pilot-full-regression-v0244.md)의 로컬 성공은 actual P1/P2/P3 수용을 대신하지 않는다.
다음 필수 작업은 exact source/새 빈 Unknown scope 승인과 실제 source/current allocation/fence·중앙 reviewer다.
**새 source가 과거 누락 이력을 소급 증명하지 않는다.** 과거 적격 자료가 없으면 O3 규칙대로 기존 Unknown을 보존한다.

아래 v0.244 증분 및 이전 버전은 실행 당시의 이력이다. 현재 다음 티켓은 위 감사의 미완료 actual gate를 우선한다.

2026-09-30 v0.244 추가 actual: [승인 route/Unknown admission](../../design/release-pilot-unknown-admission-v0244.md).
exact route10은 사용자 승인 뒤 실제 dry-run/생성/UID-spec/조건부 정리·멱등 추가 DELETE0을 완료했다. 새 user draft/placement의
reserve는 기존 Unknown exposure 때문에409 CreditExposureUncertain으로 거절돼 새 예약/group/LWS0이며 미발행 공개 stop으로
종결했다. 이 경계의 신규 실패 rollback·재시도/서비스 재생성·경쟁/CPU0/GPU1 시험4/4와 최종 관련49/49·cleanup/OIDC19/19를
통과했다. 새 빈 admin scope는 Delete/Reconcile 실패 상한 뒤 Unknown/revision23이고 owner cleanup 재개는 안전 검토에서
실행 전 거절돼11객체를 보존한다. 별도 READ ONLY 감사의 새 group/reservation0과 기존 Unknown 예약/hold1·usage/ledger0을
구분한다. 제품4개 Ready/restart0과 scope worker 복귀를 확인했다. 다음은 이 새 scope만의 명시 cleanup 승인 및 P1 source
signing Secret/reviewed7객체·NRI lease/동일 inode 원복 승인→actual raw/head/ACK·현재 allocation/fence·중앙 reviewer를 통한
기존 Unknown 복구다. 다른 프로젝트나 Credit SQL/timeout으로 bypass하지 않는다. 복구 뒤 fresh actual 사용자 여정·지원 GPU·
제한 kubeconfig·managed/P3를 따른다. 현재276파일5,318건은 수집이고 이번 full rerun은 아니다.

2026-09-30 v0.244 추가 검증: [기존 진척 API/CLI](../../design/release-pilot-progress-read-paths-v0244.md)는 actual user TLS에서
group-linked workload progress/reports200·missing/null/ETA missing-report와 일반 batch GET409를 구분했다. local standalone CLI의
progress/reports exit0·status exit4도 확인했다. 새 endpoint/회계기/제품 배포 없이 현재 경로를 재사용한다. 신규8/8은 현재 권한
재검사와 Pending/Submitted/ApiAbsent 반복 GET의 Unknown·Credit·원장 불변을 검증했다. 실제 프로그램 보고·수치 ETA·drain·
settlement는 여전히 미수용이며 exact RBAC 승인→current TTL/UID/dependency/권한→actual 사용자 여정이 다음 필수 티켓이다.
최종 관련57/57과 정적 gate가 통과했고 verify-full READ ONLY DB의 Unknown 예약/hold1·usage/ledger0도 그대로였다.

2026-09-30 v0.244: [불변 resource 계약과 actual v2 scope](../../design/release-pilot-resource-contract-v0244.md)는 기존 v1
hash/body 보존·새 Pod defaults/UID budget pin·compiler·placement/dispatch/health 현재성·실패/경쟁/재시작 구현을 완료했다.
actual 새 image/import/ref-content/GPU0 smoke/임시5 UID cleanup과 제품4개 동일062 rollout/Ready/restart0·멱등성을 검증했다.
새 v2 scope11 Ready·actual 자원 두 라운드 snapshot의 두 준비 Pod256Mi/namespace2Gi 진단도 통과했다. 새 route10 생성은
실행 전 안전 검토 차단으로0이며 exact Role4/Binding4/ClusterRole1/ClusterBinding1 승인 요청 중이다. 사용자 LWS/예약은
이번 scope에 생성하지 않았고 기존 Unknown 예약/hold1은 보존한다. 다음 티켓은 정확한 RBAC 승인→현재 권한/TTL 재검사→
actual CPU2rank 사용자 전체 여정과 독립 authority Unknown 복구다. 현재274파일 수집/실제 실행/통과5,306/5,306/5,306,
실패·오류·건너뜀0을4 비중복 shard로 검증했으며 집중92건은 중복 합산하지 않는다. P1 source/GPU·제한 kubeconfig·managed/P3는 열린다.

2026-09-30 v0.243: [scope baseline과 actual 사용자 dispatch](../../design/release-pilot-scope-baseline-v0243.md)는
old owner route10/scope11 UID cleanup과 공개 Absent, pinned default-deny 연결/실패 시험, 기존400Mi 내 streaming import,
actual v0.243 image/CPU0 smoke/임시5객체 정리와 제품4개 same-schema CAS rollout/Ready/멱등 재실행을 완료했다.
새 scope11/route10 설치 뒤 첫 route webhook selector409는 미발행 정상 stop으로 정리하고 한 pilot namespace label만
CAS로 추가했다. 다음 새 draft는 공개 reserve→prepare→route→start2.51983초·제품 worker actual LWS 생성까지 성공했으나
각 Pod의 임시 저장소 default2Gi가 namespace 전체2Gi quota를 차지해 worker가 거부됐다. 실제 두-rank Ready/프로그램/
진척·ETA/drain·중앙 정산은 미수용이다. group ApiAbsent/배포 ExecutionUnknown/Unknown 예약·hold1은 보존하며 사용량·원장0.
새 read-only resource preflight는 실제4Gi 대2Gi 실패를 current UID/spec 두 번 읽기로 재현했다. 다음 필수 P2 티켓은
역사적 scope hash를 보존하는 새 Pod별 ephemeral/GPU-default 명시 계약·pre-admission 검사, 독립 authority를 통한 Unknown
복구와 fresh actual 사용자 전체 여정이다. P1 authority/지원 GPU·제한 kubeconfig·managed/P3도 열린다.

2026-09-30 v0.242: [실제 rollout 후 예약 권한·TTL 실패 복구](../../design/release-pilot-reservation-repair-v0242.md).
v0.241 actual image/import/smoke/당시4개 rollout과 새 OIDC/scope/user reserve를 완료했지만 stop503·일반 worker
권한 오류·scope TTL 재시도 상한 초기화 결함을 확인했다. source062 boolean 증거 함수와 자동 TTL command1회 상한을
로컬 구현·실패/경쟁/재시작 시험했다. 새062 image actual import/smoke/UID cleanup→제품4개 quiesce/private backup→
전용 pilot 표준062 upgrade/role5/중앙 상태·이력 보존→exact rollout/명시 resume/Ready4를 완료했다. 기존 미발행 증거 경로가
hold1건을 정상 Released로 정리했고 group/usage/ledger0, scope는 Unknown·command 수 안정으로 보존됐다. fresh OIDC로
공개 API Stopped/revision3·활성 예약 없음·Credit held/charged/provisional0을 독립 확인했다. 다음은 owner scope/route
UID cleanup→fresh actual 사용자 LWS 전체 여정이다. P1 authority/GPU·P2·P3는 열린다.

2026-09-29 v0.240: [actual OIDC 회전과 owner scope 수명](../../design/release-pilot-oidc-scope-actual-v0240.md)은 공개
JWKS/token 회전과 실제 CPU0 scope11객체 Ready→exact UID 검증→route RBAC10개 수명→UID cleanup→scope revision72
Absent를 완료했다. Kubernetes quantity/빈 NetworkPolicy 정규화와 scope namespace binding, controller4개 pin을 보정했다.
user draft는 실제 OIDC로 생성했지만 보정 source의 새 제품 image가 pilot에 아직 없으므로 reserve 전 Stopped했고 중앙
정산과 LWS actual은 열려 있다. 다음 티켓은 v0.240 image의 offline build/TLS-ACK import/ref-content/GPU0 smoke와 제품4개
clean rollout, 이어 새 scope의 placement/route/start/progress/ETA/stop/drain/기존 usage-release·원장·Credit actual이다.

2026-09-28 v0.239: [owner-mediated exact scope operator](../../design/release-pilot-scope-owner-operator-v0239.md)는 제품 SA 권한
확대 없이 DB의 단일 승인 command만 claim하고 저장 plan을11개 manifest로 재렌더해 path/body/hash를 매 외부 요청 전
검사한다. owner kubeconfig는 private FD/0700 UDS proxy에만 남고 plan exact path의 GET/POST/DELETE만 허용한다. 로컬
기존+신규29/29, actual owner subject/cluster GET1회·mutation0을 확인했다. 다음 P2 actual 티켓은 제품 OIDC API/CLI의 새
CPU scope plan/Apply→private DB tunnel descriptor→11객체 owner 실행→UID/spec 독립 GET→actual route RBAC→사용자 LWS
진척/ETA/중지→기존 중앙 usage/release·원장·Credit 정산이며 response loss/restart/cleanup을 함께 검증한다.

2026-09-28 v0.238: [scope provisioner 신원 격리](../../design/release-pilot-scope-identity-v0238.md)는 automount-off 전용
SA를 bundle/updater에 추가하고 실제 scope worker를 route/runtime 신원과 분리했다. 제품 Deployment4개는 Available/
restart0, 새 token의34개 SSAR는 모두 거부이며 관련 ClusterRole/Binding·probe namespace는0이다. 자동 만료 없는
cluster-wide create ClusterRole은 정책 검토에서 거절돼 dry-run/create0이고 우회하지 않았다. 다음 필수 P2 티켓은 owner
kubeconfig를 제품 Pod나 Secret에 위임하지 않는 로컬 one-shot operator가 중앙 DB의 current immutable exact plan 한 건만
기존 scope UID/spec-hash/create/reconcile/delete 수명주기로 실행하도록 구현·시험하는 것이다. 그 뒤 실제 CPU scope/route와
제품 API/CLI LWS→진척/ETA→중지→기존 중앙 usage/release·원장·Credit을 재시작/응답유실과 함께 검증한다.

2026-09-28 v0.237: [route API 전송과 최소권한 수명주기](../../design/release-pilot-route-authority-v0237.md)는
current Service/EndpointSlice 고정 egress, namespace CA projection과 UID/RV CAS updater를 구현했다. 실제 projected token
29개 SSAR는 부여 전 전체 거부, probe 최소권한 부여 뒤 정확한16허용/위험13거부, binding UID 조건부 회수 뒤 전체 거부,
새 UID 복원 뒤16/13, 최종 조건부 정리 뒤 전체 거부였다. 실행 객체·DB/회계 write는0이고 임시 namespace/RBAC은 부재한다.
이는 실제 제품 scope 권한이나 user LWS 수용이 아니다. 다음 P2 티켓은 실제 scope/Queue/workload SA를 준비해 exact RBAC을
설치하고 제품 API/CLI CPU LWS 생성→진척/ETA→중지→기존 중앙 usage/release·원장·Credit 정산을 재시작/응답유실과 함께
검증하는 것이다. 이후 지원 GPU P1-V2, 제한 kubeconfig와 P3 수용을 진행한다.

2026-09-28 v0.236: [pinned OIDC와 실제 API/CLI 사용자 여정](../../design/release-pilot-oidc-cli-v0236.md)은
public-only JWKS 시험 issuer, CA hash 재검사, signing key/token cluster 미반입, static route token 제거와 projected token
rotation, 기존 Secret UID/RV CAS update를 구현했다. v0.236 image actual import/ref/content/GPU0 smoke와 operator·user
OIDC, project/Credit 조회, invalid token 거절, exact UID cleanup을 통과했다. 첫 rollout의 DB NetworkPolicy selector 회귀는
DB/회계 write 없이 보존하고 stable DB identity와 회귀시험으로 보정해 최종 runtime/OIDC restart0이다. route RBAC은
의도대로 false이며 LWS authority가 아니다. 다음 P2 티켓은 route SA exact 최소권한의 actual positive/negative/revoke
matrix→제품 API CPU user LWS→진행/ETA→중지→기존 중앙 usage/release·원장·Credit 정산→제한 kubeconfig 발급·철회다.
그 뒤 현재 지원 GPU P1/P2와 managed backup/RPO/RTO/P3다. NRI actual allocation/fence는 별도 미수용 상태를 유지한다.
집중45/45와 현재 전체263파일·5,169/5,169가 통과했고 임시 PostgreSQL 잔존0이다. 이 로컬 결과는 남은 actual gate를
대체하지 않는다.

2026-09-28 v0.235: [전용 Kubernetes pilot DB와 runtime](../../design/release-pilot-kubernetes-database-v0235.md)은
current controller pin, offline product/PostgreSQL image, 새 namespace, TLS/SCRAM role5, Longhorn PVC5GiB, schema061,
기존 Credit/원장 bootstrap/replay, API+worker3 restart와 DB outage live/ready를 actual 수용했다. 관련49/49과 정적 gate가
통과했고 전체5,157건은 이번 변경 뒤 재실행하지 않았다. dedicated PostgreSQL은 managed DB/RPO/RTO/P3가 아니며 route
token은 비권한 placeholder다. 다음 P2 티켓은 provider-independent 시험 issuer와 최소권한 route SA/token을 붙여 같은
배포의 operator→사용자 API/CLI→CPU workload/LWS→진행/ETA→중지/정산→제한 kubeconfig 발급·철회를 실행하는 것이다.
NRI source signing Secret/7객체 실제 승인과 P1 관측 gate는 이 P2 진행으로 완료 처리하지 않는다.

2026-09-28 v0.234: [전체 로컬 회귀와 정적 gate 보정](../../design/local-full-regression-static-repair-v0234.md)은
v0.233까지 261파일·5,157건을 네 비중복 shard에서 **5,157/5,157** 실행·통과했다. 정적 gate의 format1·mypy4를
보정하고 영향179/179과 현재 Ruff/format/mypy/compileall·생성물 검사를 통과했다. 전체 실행은 보정 직전이고 보정 뒤
full rerun은 하지 않았음을 분리한다. 이 로컬 결과로 actual P1/P2/P3를 승격하지 않는다. 다음 필수 티켓은 v0.233의
exact source signing Secret/7객체 구체 승인→fresh actual session→same-inode restore→raw/head/ACK·Gap/replay/restart다.

2026-09-28 v0.233: [보정 image actual import와 source Secret 경계](../../design/nri-s1-fixed-image-import-boundary-v0233.md)는
runtime-prefix/SIGTERM 보정 image를 actual secure import/ref/content와 GPU0 CPU smoke로 수용했다. 잘못된 client CIDR의
첫 attempt는 import0으로 UID cleanup하고 새 attempt에서 download1/ACK/import/smoke를 완료했다. fresh CPU LWS20/20,
생성10/정리10과 session plan7 local 검증도 끝났지만 source signing private key를 담은 system namespace Secret의 구체
payload/destination 승인이 없어 actual dry-run/create 전에 중단했다. 관련322/322 통과, 전체5,157건은 수집만 했다.
다음 필수 티켓은 그 exact Secret과 reviewed 7객체 범위 승인→another fresh source actual Configure/Synchronize→독립
same-inode restore→raw/head/ACK·Gap/replay/restart다. 성공 전 P1-O3/V1/V2·중앙 settlement로 진행하지 않는다.

2026-09-28 v0.232: [actual socket 복구와 runtime pin 보정](../../design/nri-s1-actual-recovery-runtime-pin-v0232.md)은
v0.231 source5와 새 source의 socket을 각각 same-inode root:root0755로 독립 복구하고 exact recovery/API UID cleanup을
완료했다. current image secure import/ref/content와 GPU0 CPU smoke, 새 CPU LWS20/20와 stage Job도 actual 통과했다.
session은 같은 containerd의 node status `2.2.3-k3s1`/NRI build `v2.2.3-k3s1` 표기 차이로 미수용이다. strict 단일
prefix normalization, non-unwinding SIGTERM, 독립 recovery chain을 구현해 집중97/97·관련718/718을 통과했고 전체5,157건은
수집만 했다. 다음 필수 티켓은 보정 image rebuild/import→another fresh LWS/source actual session→독립 restore와
raw/head/ACK·Gap/replay/restart다. 성공 전 P1-O3/V1/V2·중앙 settlement로 진행하지 않는다. host source cleanup도 남았다.

2026-09-28 v0.231: [actual NRI session 실패 격리와 socket 복구 경계](../../design/nri-s1-actual-session-recovery-v0231.md)는
fresh CPU LWS/source와 exact lifecycle을 actual 실행해 API default omission2종, startup gate budget, RKE2 token audience와
native sidecar 조기 cleanup 결함을 확인했다. Unknown 객체는 exact UID quarantine, 나머지 API/LWS 객체는 known UID로
정리했지만 당시 socket은 같은 inode에서 root:10001 mode0770으로 남았고 v0.232에서 복구했다. SIGTERM durable restore와
coordinator final receipt
전 normal/Unknown session DELETE 금지는 집중43/43·직접 관련113/113을 통과했다. 전체5,148건은 수집만 했다. 다음 필수
티켓이던 exact source5 recovery→독립 root:root0755 확인→UID cleanup은 v0.232에서 완료했다. fresh actual session 수용은
계속 남아 있다.

2026-09-28 v0.230: [exact 7객체 NRI session 내구 수명주기](../../design/nri-s1-live-session-lifecycle-v0230.md)는
create/reconcile, source Job terminal barrier, session canary 원문과 reverse known-UID cleanup을 owner-private 불변
head-CAS journal로 묶었다. Unknown create는 재전송/입양/cleanup 금지, response 뒤 GET 유실은 같은 UID reconcile,
replacement UID와 subject/access/node/runtime drift는 fail-closed다. 집중18/18, 직접 관련100/100 통과, 전체5,138건은
수집만 했다. actual cluster/host/socket/GPU/DB·회계 변경은0이다. 다음 필수 티켓은 another fresh LWS/source와 새
private credential/plan/lifecycle의 actual 7객체 실행→exact child stage→bounded same-inode lease→ready 즉시 원복을
독립 host final receipt로 확인하는 것이다. 그 raw/head/ACK·Gap/replay/restart만 기존 P1-O3 bridge에 보낸다.

2026-09-28 v0.229: [fresh LWS source와 one-shot session plan](../../design/nri-s1-live-session-plan-v0229.md)은 actual
CPU LWS source를 current target에 묶고 source/identity stage, coordinator/gate, exact 7객체 renderer를 구현해 server
dry-run7/7을 통과했다. 현재 image secure import·node ref/content·GPU0 smoke와 LWS10+bootstrap1+import4+smoke1의
known-UID cleanup도 actual 완료했다. 관련765/765, 전체5,120건은 수집만 했다. 실제 source Job/session Pod·host child/
socket lease/raw ACK·allocation/fence/settlement/GPU는 미수용이다. 다음 필수 티켓은 7객체 durable create/reconcile/
cleanup lifecycle과 fresh source 재생성 뒤 exact child stage→bounded same-inode lease→ready 즉시 원복의 actual 검증이다.
그 원문/head/ACK·Gap/replay/restart만 기존 P1-O3 bridge로 보낸다.

2026-09-28 v0.228: [current host 영향 preflight](../../design/nri-s1-current-host-impact-v0228.md)는 current
target/subject와 pinned helper를 재검사하고 실제 socket device26/inode2076240 root:root0755, `/run/nri`0700,
journal root root:root0755를 read-only exact stat receipt로 고정했다. 집중14/14, 관련107/107, NRI+user LWS690/690
통과, 전체5,102건은 수집만 했다. host/socket/source/Kubernetes object/GPU/DB·회계 mutation0이며 실행 승인이 아니다.
다음 필수 티켓은 fresh LWS source ID를 먼저 고정한 exact-child DirectoryOrCreate stage와 current image one-shot session
manifest/lifecycle을 구현해 private token, root coordinator/non-root observer, apply→start→ready→same-inode restore,
failure/restart와 UID cleanup을 로컬·server dry-run으로 닫는 것이다. 그 뒤에만 구체 범위 actual lease를 수행한다.

2026-09-28 v0.227: [current image actual import와 CPU 수용](../../design/nri-s1-current-image-import-v0227.md)은
v0.226 source를 network 없이 AMD64 image로 만들고 제한 runtime/image source를 검증한 뒤, 승인된 격리 pilot에서
Secret 포함 dry-run4/4→TLS/ACK→`workstation1` containerd import→독립 ref/content→hostPath/GPU0 CPU smoke→
known UID cleanup을 실제 완료했다. image/install106/106과 import/smoke129/129가 통과했고 전체5,088건은 수집만 했다.
임시 객체5개와 listener는0, 새 node image ref/content는 보존됐다. NRI socket/host permission·GPU·DB·회계 변경은0이며
P1-O3/V1/V2는 미수용이다. 다음 필수 티켓은 새 실제 user LWS/source와 exact socket/host journal 영향을 현재 승인에
대조해 bounded ready/lease/원복→raw/head/ACK·Gap/replay/restart→기존 중앙 settlement를 수행하는 것이다. 이어 현재
지원 GPU로 P1-V2를 검증하며 H200은 필수가 아니다.

2026-09-28 v0.226: [NRI 동기화 완료와 socket lease 원복 결합](../../design/nri-s1-synchronized-socket-session-v0226.md)은
Register/Configure/final Synchronize 응답 뒤 source UID가 쓰는 내구 ready receipt와 root helper의 bounded plan/decision/
same-inode restore/final receipt를 구현했다. timeout·invalid ready·apply unknown·결정 뒤 crash/restart·두 coordinator
경쟁을 닫고 권한/반환/회계는 모두 false로 유지했다. 집중51/51, 전체 NRI+user LWS676/676 통과, 전체5,088건은
수집만 했다. actual cluster/host/socket/GPU/DB·회계 변경0이며 현재 import image는 새 소스를 포함하지 않는다. 다음
필수 티켓은 current offline image build/review/import 후 새 LWS/source의 명시 범위 actual lease와 raw/head/ACK·Gap/
replay/restart를 기존 P1-O3 settlement에 연결하는 것이다. H200은 필요하지 않다.

2026-09-28 v0.225: [actual secure import와 CPU smoke](../../design/nri-s1-actual-import-v0225.md)는 승인된 격리
pilot에서 Secret 포함 server dry-run, exact TLS/ACK 전송, `workstation1` containerd import, qualified ref/content와
non-root/no-hostPath/GPU0 CPU smoke를 실제 검증했다. 임시 객체26개는 exact UID로 정리됐고 이미지 ref/content만
보존했다. 관련129/129 통과, 전체5,077건은 수집만 했다. H200은 이 gate에 필요하지 않다. actual socket lease와
NRI raw/head/ACK·Gap/replay/restart, 독립 allocation/fence/전체 반환, 기존 중앙 settlement, GPU 실행은 미수용이다.
다음 필수 티켓은 새 user LWS/source를 별도 승인된 socket lease로 관측해 기존 P1-O3 bridge에 연결하는 것이다.

2026-09-28 v0.224: [current HEAD 전체 로컬 회귀](../../design/local-full-regression-v0224.md)는 v0.223 변경을
포함한 256개 테스트 파일·5,070건을 네 비중복 shard로 실행해 **5,070/5,070 통과**, 실패·오류·건너뜀0을
확인했다. 각 process는 새 `/tmp` PostgreSQL만 사용했고 종료 후 잔존0이다. actual cluster/host/GPU/managed DB·
production accounting 변경0이며 P1/P2/P3 live 수용은 아니다. 다음 필수 조건은 v0.220 actual import 승인 chain이며
H200은 이 gate나 일반 GPU pilot의 선행 조건이 아니다.

2026-09-28 v0.223: [current offline release journey](../../design/current-offline-release-journey-v0223.md)는
v0.205 socket-lease CLI가 release verifier의 과거23개 계약에서 빠진 회귀를 실제 fresh install로 발견하고 package
metadata 대조+현재24개 계약으로 수정했다. dependency31+제품7/module7/CLI24, 새 `/tmp` DB의 API·CLI·worker6회,
기존 중앙 settlement·원장·Credit, actual local dump/restore와 합성 disposition 재시작을 통과했다. focused57/57,
관련153/153이며 전체5,070건은 수집만 했다. actual authority/managed DB/cluster/GPU/production accounting은0이고
다음 필수 조건은 v0.220 actual import 승인 chain이다. H200은 이 gate의 선행 조건이 아니다.

2026-09-28 v0.222: [current local release gate](../../design/local-release-gate-v0222.md)는 현재 tree의 Ruff/format783,
mypy433, compileall, OpenAPI·proto·design, offline lock57과 새 `/tmp` offline wheel7개/archive7/7/payload505/505
source-byte 일치를 통과했다. v0.219 이후 product/test/workflow diff0이라 전체5,069/5,069 및 v0.221 Go oracle과
결합된다. remote0이라 원격 CI는 미실행이고 actual cluster/host/GPU/managed DB·회계 변경0이다. 다음 필수 조건은
v0.220 actual import 승인 chain이며 H200은 이 gate나 일반 GPU pilot의 선행 조건이 아니다.

2026-09-28 v0.221: [offline Go wire oracles](../../design/go-wire-oracles-v0221.md)은 보존 Go1.25.0과 module cache만
사용해 checkpoint32/32와 NRI callbacks10/projection9/mutation0/chain verify를 통과하고 fresh cache rebuild byte 일치,
임시 잔존0을 확인했다. sandbox socket EPERM은 허용 환경 재실행과 분리했다. 실제 source/cluster/GPU/DB·회계·원격 CI
증거는 아니며 다음 필수 조건은 v0.220 actual import 승인 chain이다.

2026-09-28 v0.220: [current read-only readiness](../../design/nri-s1-current-readiness-v0220.md)는 새 Rancher
kubeconfig로 target/subject·권한12/12·객체5개 부재·workstation1/helper/disk·artifact/image를 다시 확인하고 private
사본 잔존0을 확인했다. actual Secret/API mutation/node import/GPU/DB·회계 변경0이다. 다음 필수 조건은 prior credential
회전 확인+exact Secret delivery/import 승인→fresh actual chain이며 H200은 이 CPU gate에 필요하지 않다.

2026-09-28 v0.219: [최신 전체 로컬 회귀](../../design/local-full-regression-v0219.md)는 v0.218까지의 256개
테스트 파일·5,069건을 네 비중복 shard로 실행해 **5,069/5,069 통과**, 실패·오류·건너뜀0을 확인했다. 각 process는
새 `/tmp` PostgreSQL만 사용했고 종료 후 잔존0이다. actual cluster/node/GPU/managed DB/회계 변경0이며 P1/P2/P3 live
수용은 아니다. 다음 필수 조건은 credential 회전+exact import 승인→actual dry-run/import/verify/smoke/cleanup→fresh
LWS/source/socket lease→기존 중앙 settlement와 현재 GPU 수용이다.

2026-09-28 v0.218: [secure-import dry-run journal](../../design/nri-s1-secure-import-dryrun-v0218.md)은 exact
plan/target/attempt/subject를 Prepared→TargetVerified→객체별 intent/accepted→Complete private canonical chain에 고정한다.
매 POST 전 current plan/certificate/target/subject/access/name absence를 재검사하고 response subset/API absence/target 불변을
확인한다. unknown response는 same-path retry0, Secret intent≠전송 증거, secret/UID receipt0이다. 집중16/16, 관련710/710,
전체5,069건 수집이며 actual API/cluster/node/GPU/DB·회계 변경0이다. 다음 필수 조건은 v0.216 credential 회전과 exact
Secret delivery+containerd import 승인→fresh actual dry-run/import→v0.214 verify→v0.215 smoke→두 journal cleanup이다.

2026-09-28 v0.217: [transfer credential generator](../../design/nri-s1-transfer-credential-generator-v0217.md)는 exact
RFC1918 endpoint의 bounded RSA2048 self-signed IP-SAN CA/private key/random bearer를 새0700/0600 O_EXCL/fsync path에
생성하고 strict restart verify한다. 기존/부분/symlink path, competing writer, 변조/만료/다른 endpoint를 닫고 stdout에는
secret 원문/hash가 없다. 실제 local generate→verify→삭제를 완료했고 집중21/21, 관련694/694, 전체5,053건 수집이다.
cluster/node/GPU/DB·회계 변경0이다. 다음 필수 조건은 v0.216의 Rancher machine credential 회전과 exact Secret delivery+
node-containerd import 명시 승인→fresh actual import→v0.214 verify→v0.215 smoke→두 journal UID cleanup이다.

2026-09-28 v0.216: 새 Rancher kubeconfig로 exact target identity 두 round, subject, import/smoke 최소 권한12/12,
객체5개 부재, workstation1 Ready/pressure/GPU request0, current helper digest+read-only `/host`, disk, candidate ref 부재,
local artifact/image를 actual read-only 재확인했다. 새 private plan4객체는 render/verify했지만 Secret payload를 API에 보내는
dry-run부터 별도 명시 승인이 필요해 실행 전 중단했고 임시 자격/plan은 전부 삭제했다. cluster/node/GPU/DB·회계 mutation은
0이다. broad Pod GET 출력에서 unrelated Rancher machine credential이 transcript에 노출돼 값 미보존과 회전 필요를 기록했다.
다음 필수 조건은 그 credential 회전과 exact Secret delivery+node-containerd import 범위 승인 후 fresh actual import→v0.214
verify→v0.215 smoke→두 journal UID cleanup이다. H200은 이 gate의 선행 조건이 아니다.

2026-09-28 v0.215: [no-hostPath smoke 수명주기](../../design/nri-s1-no-hostpath-smoke-v0215.md)는 v0.214 receipt와
import plan/target/image identity를 trial namespace의 exact non-root/read-only/tokenless/hostPath0/GPU0 Pod에 묶고,
create intent/UID→terminal imageID/log marker→UID cleanup을 immutable journal과 head CAS로 보존한다. unknown POST no-retry,
durable response 뒤 GET reconcile, failure/미관측 cleanup과 success 분리를 구현했다. 집중32/32(신규25), 관련673/673,
전체5,032건 수집이다. exact local image restricted start는 통과했지만 actual node import/Kubernetes Pod는0이다. 다음 필수
조건은 fresh actual import→ref/content verify→smoke dry-run/create/terminal/log/UID cleanup→import4객체 cleanup이다.
H200은 이 gate의 선행 조건이 아니다.

2026-09-28 v0.214: [node import 독립 검증](../../design/nri-s1-node-import-verification-v0214.md)은 current exact
plan+durable ACK+lifecycle current UID를 network 전에 묶고, import Pod의 planned spec/terminal/log/helper image와 current
target·subject/access를 확인한 뒤 current toolkit helper에서 read-only ctr list/check로 node ref/content를 독립 확인한다.
영수증은 O_EXCL/fsync와 strict restart verifier를 제공하고 no-hostPath/GPU/물리 반환/회계 권한은 false다. 집중13/13,
관련648/648, 전체5,007건 수집이다. actual current helper와 기존 image의 read-only 출력 형식만 확인했고 후보 import/
cluster mutation은0이다. 다음 필수 조건은 새 attempt의 승인된 actual4 create→TLS/ACK→import Pod를 이 verifier로 수용→
non-root/no-hostPath CPU smoke→known UID cleanup이다. H200은 이 gate의 선행 조건이 아니다.

2026-09-27 v0.213: [exact transfer 내구 ACK](../../design/nri-s1-durable-transfer-ack-v0213.md)는 기존 stdout-only
결과 구간을 Prepared→Ready→AckCommitted/TransferIncomplete owner-private O_EXCL/fsync hash-chain으로 바꿨다. ACK
event 기록 전204를 반환하지 않고 기록 실패·timeout·변조·path 재사용·동시 server를 닫는다. 집중21/21, 관련635/635,
전체4,994건 수집이다. local fixture뿐이며 actual transfer/cluster/node/host/GPU/DB/회계 변경은0이다. durable ACK도
client204 수신·node import/content·GPU/회계 권한은 아니다. 다음 필수 조건은 승인된 exact node-containerd 범위에서
새 attempt의 actual4 create→TLS/ACK→import Pod terminal/log→독립 content/ref→no-hostPath smoke→UID cleanup이다.
H200은 이 gate의 선행 조건이 아니다.

2026-09-27 v0.212: [current credential·import readiness](../../design/nri-s1-current-import-readiness-v0212.md)는
owner-only kubeconfig를 inherited descriptor로만 읽고 current target 두 round와 SelfSubjectReview 뒤에 새0700/0600
경로로 CA/token/private receipt를 물질화하고 offline exact verify한다. stdout에는 token 원문/base64/hash가 없다.
actual read-only target identity와 workstation1 Ready/pressure/GPU1, exact ctr file/socket·disk budget, subject
`user-25cp2`, system namespace create/delete SSAR8/8을 확인했다. v0.206 image ref와 import 객체4개, listener는0이며
임시 credential도 삭제했다. 집중41/41, 관련629/629, 전체4,988건 수집이다. 실제 cluster/node/host/GPU/DB/회계
mutation은0이다. 다음 필수 조건은 문서화한 exact node-containerd 범위에서 새 credential/certificate/plan/attempt의
4 create→TLS/ACK/import→content/ref/no-hostPath smoke→journal UID cleanup이다. H200은 이 gate의 선행 조건이 아니다.

2026-09-27 v0.211: [secure import 한 객체 실행기](../../design/nri-s1-secure-import-step-v0211.md)는 기존 private
journal과 operator-reviewed event head, pinned CA/token을 요구하고 두 번의 exact target identity/boot/runtime/health
snapshot 뒤에만 transport scope를 승격한다. action port는 subject/access와 target/inventory를 다시 검사하고 최초
head를 intent/absence transaction에서 CAS해 drift/stale head를 POST/DELETE 전에 막는다. 한 호출 mutation은 최대1개,
unknown POST 반복은0이다. 집중48/48, 관련588/588, 전체4,980건 수집이다. 합성 transport/local journal 시험이므로
실제 객체/node/host/GPU/DB/회계 변경은0이다. 다음 필수 조건은 current target/helper/disk와 exact node-containerd
효과 승인→새 plan/attempt의 4 create→TLS/ACK/import→content/ref/no-hostPath smoke→journal UID cleanup이다.

2026-09-27 v0.210: [secure import 객체 내구 수명주기](../../design/nri-s1-secure-import-lifecycle-v0210.md)는
exact plan/target/attempt/subject와 네 request hash를 immutable SQLite chain에 고정하고 create intent/UID/current,
역순 UID-precondition delete/reply/API absence를 재시작·동시 writer·응답 유실에 보존한다. unknown POST는 반복/채택/
cleanup하지 않고 durable response 뒤 GET 유실만 exact UID inventory로 복구한다. 집중45/45, 관련585/585,
전체4,977건 수집이다. 로컬 구현이므로 실제 객체/node/host/GPU/DB/회계 변경은0이다. 다음 필수 조건은 current
target/helper/disk 재확인과 exact node-containerd 효과 승인→새 plan/attempt actual TLS/ACK/import→content/ref/
no-hostPath smoke→journal UID cleanup이다. H200은 이 단계의 선행 조건이 아니다.

2026-09-27 v0.209: [secure import 4객체 plan](../../design/nri-s1-secure-import-plan-v0209.md)은 current target과
exact payload, IP-SAN CA/bearer, cached helper `@sha256:c927…029c`를 immutable ConfigMap/Secret+한 endpoint
NetworkPolicy+bounded Pod에 고정하고 secret-free receipt/구조 재검증을 제공한다. 집중26/26, 관련146/146,
전체4,958건 수집이며 current read-only target/helper 확인과 server-side dry-run4/4가 통과했다. actual 객체/listener/
node import는0이고 fixture를 삭제했다. 다음 필수 조건은 exact node-containerd 효과 명시 승인→새 plan actual
TLS/ACK/import→content/ref/no-hostPath smoke→UID cleanup이다. H200은 이 단계의 선행 조건이 아니다.

2026-09-27 v0.208: [exact artifact TLS·bearer·ACK 전송](../../design/nri-s1-authenticated-transfer-v0208.md)은
v0.207의 clear HTTP/wildcard 위험을 제거하고 owner-private exact bytes를 immutable snapshot, TLS1.2+, bearer,
private CIDR, download3회, receiver hash ACK,420초로 제한한다. 집중15/15, 관련120/120 및 실제78MB loopback
TLS+SHA+ACK204가 통과했고 전체4,932건은 수집만 했다. 비밀 fixture는 삭제했고 cluster/node 변경은0이다. 다음 필수 조건은 public CA ConfigMap1+bearer Secret1+
exact egress NetworkPolicy1+import Pod1의 payload/containerd 효과 명시 승인 후 actual import/content/no-hostPath smoke다.

2026-09-27 v0.207: [current Rancher target과 exact image import 준비](../../design/nri-s1-current-target-import-v0207.md)는
현재 endpoint/CA·cluster/namespace/node UID/boot/runtime을 다시 고정하고 exact image tar/gzip size·SHA를 만들었다.
exact ctr File+containerd Socket mount, emptyDir, cached image, SA token/pull/GPU0, 한 IP/port egress의
NetworkPolicy1+Pod1은 dry-run2/2다. 실제 create는 clear HTTP payload/destination과 node image-store mutation의
구체 명시 승인이 없어 API 전 거절됐고 server/객체/image 변경0이다. 다음 필수 조건은 문서의 exact78MB payload·
10.1.92.1:18766 최대420초·두 host mount/import/UID cleanup 승인 후 content/no-hostPath smoke다.

2026-09-27 v0.206: [socket lease 포함 offline AMD64 observer](../../design/nri-s1-socket-lease-image-v0206.md)는
현재 source wheel4+검증 dependency10+pcre2 patch를 network 없이 빌드해 local image ID `0eddcaa1…574d`를
만들었다.10 layer/config, package105+15, final entries7,842, non-root/read-only runtime과 image 안 lease source/
entry point를 검증했다. 계약105/105 통과. registry/pull digest나 cluster import·설치 승인이 아니며 host/GPU/DB
변경은0이다. 다음 필수 티켓은 current node 재확인→exact export hash/import/no-hostPath smoke→새 LWS/source
digest binding→승인된 socket lease/원복과 단일 outbox의 기존 중앙 settlement 수용이다.

2026-09-27 v0.205: [NRI socket lease 내구 CAS와 원복 gate](../../design/nri-s1-socket-lease-v0205.md)는
exact source/node/boot/registration과 최초 socket device/inode/uid/gid/mode/ctime을 immutable SQLite
hash-chain에 고정하고 ApplyIntent→Applied→RestoreIntent→Restored를 event-head CAS로 수행한다. intent 뒤 apply를
반복하지 않고 crash/partial syscall은 허용된 상태에서만 원복하며 inode 즉시 재사용도 차단한다. DaemonSet cleanup은
lease가 있으면 Restored/Original/current metadata를 필수로 요구한다. 집중22/22 통과. 실제 pilot socket/helper/
cluster/DB는 변경하지 않았고 기존 image에는 CLI가 없으므로 actual raw/head/ACK/replay·authority·settlement는
미완료다. 다음 필수 티켓은 새 observer image offline build/review 후 새 LWS/source/attempt에서 승인된 임시
socket lease→connection→즉시 원복→단일 outbox의 기존 central ingest/settlement 수용이다. 집중22/22,
NRI525/525, NRI+user LWS609/609가 통과했고 전체4,917건은 수집만 했다.

2026-09-27 v0.204: [실제 LWS source binding과 fail-closed handoff](../../design/nri-live-lws-binding-v0204.md)는
namespace/LWS generation·UID, node UID/boot/runtime, 두 Pod UID/node/container currentness를 재조회해 fresh
owner-private registration/binding/key를 만든다. actual H200 비의존 LWS에서 source와 새 제한 SA admission8/8을
확인했고 객체10/10을 UID 조건 정리했다. 앞선 observer는 identity/API egress·outbox까지 갔지만 root:root0755
NRI socket의 UID10001 connect가 거절돼 batch0으로 끝났다. 이때 발견한 Kubernetes deleted-object 응답은 exact
operation identity일 때만 내구 reply로 수용하도록 수정했다. 관련597/597 통과, 전체 수집4,905다. 실제 host
helper는 구체 승인이 없어 create0이며 raw/head/ACK/replay·authority·settlement는 미완료다. 다음 필수 티켓은
새 LWS/source에서 socket inode와 원래 root:root0755를 고정하고 승인된 root:10001 0770 임시 lease→즉시 원복→
단일 outbox의 기존 central ingest/settlement 수용이다.

2026-09-27 v0.203: [H200 비의존 실제 사용자 LWS CPU 수용](../../design/h200-independent-user-lws-v0203.md)은
현재 H200 없는 Rancher local에서 새 전용 namespace/Queue와 product compiler/runtime을 사용해
`workstation1` amd64 + `spark-6bd6` arm64 두 rank 사용자 Python 프로그램을 실제 실행했다. GroupReady와
Pod UID2개, 두 rank 결과20을 확인했고 GPU request0, 생성/UID조건 정리10/10, 잔존0이다. H200은 이 기능
gate의 필수가 아니며 별도 driver/NCCL·메모리·성능 수용으로 남긴다. 이는 NRI/authority/정산 수용은 아니다.
관련 compiler/runtime/user-serving 3파일은 새 `/tmp` PostgreSQL에서 104/104 통과했다.
다음 필수 티켓은 실제 LWS가 살아 있는 동안 fresh NRI registration/journal→한 번짜리 Sync/StateChange→
raw/head/ACK/replay→기존 settlement의 P1-O3/V1 수용이다.

2026-09-27 v0.202: [target-bound canary와 node-local image](../../design/nri-s1-live-image-identity-v0202.md)는
과거 node/namespace runtime hardcode를 제거하고 target node·ServiceAccount 주체→SelfSubjectReview·cluster/
Node UID/boot/Ready/runtime 재검사를 연결했다. 현재 source/lock으로 AMD64 observer를 무네트워크 빌드하고
workstation1 containerd exact digest에서 non-root/read-only actual Pod smoke exit0, live admission8/8을 확인했다.
잘린 전송은 SHA 불일치로 차단했고 임시 helper/egress는 UID 조건 정리했다. registry pull·ARM64/H200은 미수용이고
preflight registration은 user LWS source가 아니다. 다음 필수 티켓은 actual user LWS/current allocation authority
registration→rollback 가능한 UID10001 NRI socket/journal→한 번의 canary→raw/head/ACK/replay와 기존
settlement의 P1-O3/V1 수용이다.

2026-09-27 v0.201: [실제 S1 admission](../../design/nri-s1-live-admission-v0201.md)은 Rancher local의
direct API/CA·전용 두 namespace·`workstation1` UID/boot와 최소 권한 ServiceAccount를 고정했다. 실제 token
SelfSubjectReview/AccessReview13건과8객체 Strict dry-run이 통과했고 candidate/Pod는0이다. live에서 발견한 core
API group 응답 생략을 fail-closed 상태에서 수정하고 exact 정상화 회귀와 Pod RuntimeDefault seccomp 경계를
추가했다. H200은 없지만 admission 기능 검증에는 필요하지 않으며 H200 특화 수용은 별도다. preflight-only
registration, pullable=false observer와 `/run/nri` 0700·journal root 부재 때문에 실제 source/host/GPU/회계
수용은 아니다. 다음 필수 티켓은 pullable multi-arch observer와 rollback 가능한 UID10001 host 준비 후 한 번의
receipt-bound canary, 이어 동일 LWS raw/head/ACK/replay→기존 settlement의 P1-O3/V1 수용이다.

2026-09-27 v0.200: [최신 전체 로컬 회귀](../../design/local-full-regression-v0200.md)는 245개 테스트 파일·
4,867건을 네 비중복 shard로 실행했다. 최초 sandbox의 socket/localhost/PostgreSQL 권한 실패는 제품 판정에서
제외하고 보존했으며, 같은 목록을 새 `/tmp` fixture 환경에서 재실행해 **4,867/4,867 통과**, 실패·오류·건너뜀0을
확인했다. 정적·API·design·proto·offline lock과 7wheel/503 source-data 일치도 통과했다. 개발 host에 `go`가 없어
두 독립 oracle은 미실행이며 원격 CI/수용 host gate로 남는다. 다음 필수 티켓은 새 합성 경로가 아니라 전용 target의
P1-O3/P1-V1 current source/fence→동일 LWS→기존 settlement 실수용이다. 이후 P1-V2 GPU→P2 동일 배포 사용자
여정→P3 host/managed DB 복원·원격 CI 순서다.

2026-09-27 v0.199: [설치형 disposition 복원 여정](../../design/release-disposition-recovery-journey-v0199.md)은
v0.198 candidate에서 inventory→synthetic current-authority signed binding/disposition→immutable bundle을 실행하고
재시작 뒤 authority·DB outcome·bundle과 닫힌 process gate를 다시 검증했다. risk item/blocker0도 activation을 열지
않는다. 집중 **16/16**, 관련 **182/182**, 전체 4,867건은 수집만 했다. 합성 authority와 실제 current authority,
local restore와 독립 관측을 분리했다. 다음 로컬 티켓은 4,867건 전체 비중복 회귀와 RC 자료 갱신이다. 실제
P1 source/fence·GPU, P2 동일 배포 사용자 여정, P3 host/managed DB/current authority 수용은 여전히 별도다.

2026-09-27 v0.198: [설치형 populated 복원 여정](../../design/release-populated-recovery-journey-v0198.md)은
설치된 API·CLI·worker와 기존 central settlement가 만든 같은 사용자·회계 DB를 snapshot→actual dump/restore→
candidate restart→reconciliation에 연결했다. user/closed usage·ledger/rate/priced usage/hold/balance를 populated
조건으로 삼고 정상 DB에 Unknown·pending 위험을 임의로 만들지 않는다. 집중 **16/16**, 관련 **150/150**, 전체
4,835건은 수집만 했다. risk item0이어도 합성 external/current authority 때문에 process gate는 닫혀 있다. 다음
로컬 티켓은 기존 disposition/current-authority 비활성 gate 연결과 전체 회귀다. 실제 P1 source/fence·GPU,
P2 동일 배포 사용자 여정, P3 host/managed DB/복원 수용은 여전히 별도다.

2026-09-27 v0.197: [동일 설치 package→복구 여정](../../design/release-installed-pilot-recovery-journey-v0197.md)은
v0.196 current host/service/health에 합성 journal/ENOSPC를 묶고 schema061 read-only snapshot→actual custom dump→
custody→quarantine→별도 `/tmp` DB actual restore→handoff를 실행했다. candidate restart 재검증과 중단 destination
보존도 통과했다. 집중 **56/56**, 관련 **161/161**, 전체 4,811건은 수집만 했다. bootstrap DB는 populated graph가
아니므로 reconciliation snapshot/bundle을 fail closed했고 임의 SQL로 채우지 않았다. 다음 로컬 티켓은 실제
사용자/회계 graph를 같은 설치에서 만든 populated reconciliation→disposition/current-authority gate이며, 실제
pilot host/managed DB/P1 authority 입력이 오면 합성 범위를 늘리지 않고 live 수용을 우선한다.

2026-09-27 v0.196: [동일 설치 격리 host 여정](../../design/release-installed-pilot-host-journey-v0196.md)은
v2 bundle을 account-resolved `/tmp` host root에 materialize하고 실제 unit/credential projection으로 API·worker4를
성공3 cycle, preflight/start14회 실행했다. health3/TLS probe6, replay·stale CAS, 후보 부분 실패 중단,
last-known-healthy와 reviewed rollback/재수용을 확인했다. 집중 **67/67**, 관련 **173/173**, 전체 4,790건은 수집만
했다. 실제 account/UID 전환/systemd/journal/managed DB/cluster/GPU/P3 수용은 아니다. 다음 로컬 티켓은 기존
journal acceptance→backup custody→restore-drill chain 결합이며 실제 pilot host/managed DB 입력이 오면 우선한다.

2026-09-27 v0.195: [동일 설치 pilot process 여정](../../design/release-installed-pilot-process-journey-v0195.md)은
v0.194 DB 여정 뒤 offline 설치 entry point로 isolated bundle v2→내구 install-root activation/replay/recovery를
수행하고 pilot TLS API·worker4를 직접 2회 start/restart했다. DB outage에서 live200·ready503, 복구 뒤 ready200,
OIDC/cluster sentinel contact0을 확인했다. 신규/확장 **49/49**, 관련 **122/122** 통과, 전체 4,772건은 수집만 했다.
account4는 선언만 했고 실제 account/host materialization/systemd/managed DB/IdP/cluster/GPU/P3 수용은 아니다.
다음은 격리 host root의 existing host-install→service reconcile→API health receipt 결합과 실제 pilot 수용이다.

2026-09-27 v0.194: [동일 설치 pilot DB 여정](../../design/release-installed-pilot-database-journey-v0194.md)은
dependency31+제품7의 새 offline venv에서 실제 deploy/server/bootstrap entry point로
`plan→migrate→DB-owner bootstrap→check`를 수행했다. 시험 TLS PostgreSQL에서 distinct role5·schema061·runtime
비특권/fake_runtime 제외, 기존 Credit Grant/posting/audit 각 1개와 bootstrap/migration/check replay 불변,
plaintext/TLS downgrade 거절을 확인했다. 신규/확장 **35/35**, 관련 **76/76** 통과, 전체 4,758건은 수집만 했다.
이는 package→DB local fixture gate이며 managed DB/host/API listener/IdP/cluster/GPU/P3 수용은 아니다. 다음은 같은
설치의 service bundle→isolated install root→process reconcile과 pilot API TLS/runtime process readiness 여정이다.

2026-09-27 v0.193: [동일 설치 Credit·정산 여정](../../design/release-installed-accounting-journey-v0193.md)은
dependency31+제품7을 offline 설치한 같은 venv에서 rate/binding/grant/budget/enforcement→central admission→
명시적 `DurableFakeRuntime` Running→API 재시작→취소/멱등 replay→기존 settlement로 hold Released·reservation0·
Charge1·resource ledger 불변 재실행을 검증했다. 등록 agent 없는 user-workload start는 reservation 없이 실패한다.
신규/확장 **39/39**, 관련 **155/155** 통과, 전체 4,745건은 수집만 했다. fixture 회계는 변경됐지만 실제 user
program/agent/cluster/GPU/P1/P2 live/P3 증거는 아니다. 다음 독립 로컬 티켓은 동일 설치물의 pilot TLS
`migrate→DB-owner bootstrap→distinct-role check`이며 실제 전용 입력이 오면 P1-O3/P1-V1→P1-V2를 우선한다.

2026-09-27 v0.192: [동일 offline 설치 사용자 여정](../../design/release-installed-user-journey-v0192.md)은
dependency31+제품7을 빈 venv에 설치한 뒤 그 설치의 console entry point만으로 새 `/tmp` PostgreSQL init,
API/CLI/worker, 정책·draft/redaction/private spec/preflight, CAS 취소·stale 거절, API 재시작과 idempotency replay를
실행했다. 신규/확장 **29/29**, 관련 **107/107** 통과, 전체 4,735건은 수집만 했다. 이는 P2 동일 설치의 로컬
기반이며 실제 실행/ETA/정산·OIDC·LWS/GPU·host/managed DB 수용은 아니다. 다음 독립 로컬 티켓은 같은 설치의
Credit/rate→bounded CPU 실행·진척/ETA→worker 재시작·최종 정산이고, 실제 전용 입력이 오면 P1-O3/P1-V1→
P1-V2를 우선한다.

2026-09-27 v0.191: [offline dependency wheelhouse](../../design/release-offline-wheelhouse-v0191.md)는
lock export requirements33 중 현재 x86_64 Linux 활성 wheel31과 제품 wheel7을 source bridge 없는 새 `/tmp` venv에
offline/hash-only 설치했다. `pip check`, module7, CLI23, 신규 **20/20**, 관련 **55/55**를 통과했다. 최신 전체
4,726건은 수집만 했다. aarch64·취약점/license·pilot host 수용은 아니며 다음은 실제 P1-O3/P1-V1 입력 또는
선언 target artifact와 P2 동일 설치 사용자 여정이다.

2026-09-27 v0.190: [release wheel 설치 smoke](../../design/release-wheel-install-smoke-v0190.md)는 제품 wheel
7개를 ambient Python 환경이 제거된 새 `/tmp` venv에 실제 설치하고, 제품 module 7/7의 설치 경로와 console
entry point 23/23 실행을 검증했다. 신규 **14/14**, 관련 **49/49** 통과이며 최신 전체는 238파일·4,720건을
수집만 했다. 제3자 dependency는 잠긴 개발 venv bridge라 완전한 offline wheelhouse/P2 host/P3 RC 수용은 아니다.
다음 티켓은 실제 입력의 P1-O3/P1-V1→P1-V2 GPU→P2 동일 설치 사용자 여정과 dependency wheelhouse→P3 수용이다.

2026-09-27 v0.189: [최신 전체 로컬 회귀](../../design/local-full-regression-v0189.md)는 237파일·4,706건을
비중복 4 shard로 실행했다. 최초 4,705통과·1실패에서 allocation outbox의 불필요한 동적 JSON import를
archive surface 검사가 탐지했고, 허용 목록 확대 없이 정적 import로 수정했다. 집중 **24/24** 뒤 수정 소스
전체를 재실행해 **4,706/4,706 통과**, 실패·오류·건너뜀0을 확인했다. P3-RC 로컬 회귀 준비일 뿐 live
수용은 아니며, 다음 티켓은 전용 target/managed DB/source 입력에서 P1-O3 live/P1-V1 동일 run 수용이다.
그 뒤 P1-V2 GPU→P2 동일 설치 사용자 여정→P3 배포/복원 수용을 진행한다.

2026-09-27 v0.188: [H200 serving 권한 gate](../../design/h200-serving-acceptance-permission-gate.md)는
LWS/Volcano CRD와 현재 유효 권한을 read-only로 대조했다. LWS GET만 가능하고 CREATE/DELETE는 거절되며
NetworkPolicy·ResourceQuota·LimitRange CREATE도 없다. PodGroup CREATE 권한만으로 LWS 수명·격리 계약을
우회하지 않았고 live write/host/DB/source/GPU/회계 변경0이다. 관련 3파일 **102/102 통과**이며 다음 티켓은
전용 target/최소 주체에 LWS·격리·host source 권한과 schema061 managed DB/API·8 source custody를 함께
고정한 P1-O3 live/P1-V1 동일 run 수용이다. P1-V2·P2 live·P3는 미수용이다.

2026-09-27 v0.187: [H200 준비상태 재검증](../../design/h200-authority-acceptance-readiness-recheck.md)은
현재 API/context/namespace UID와 주체·권한을 read-only로 다시 대조했다. 대상은 여전히 Kubeflow/Istio 공유
namespace이고 default ServiceAccount에는 Job/Pod CREATE만 있으며 Node GET과 Namespace·DaemonSet·SA·Role·
RoleBinding CREATE가 없다. live write/host/DB/source/GPU/회계 변경0, 관련 3파일 **46/46 통과**이고
`NotReadyForAuthorityAcceptance`다. 다음 티켓은 새 wrapper가 아니라 전용 target·8 source custody·schema061
managed DB/API를 고정해 real relay와 동일 user LWS 정상/장애/재시작/응답 유실을 기존 settlement까지 실행하는
P1-O3 live/P1-V1이다. P1-V2·P2 live·P3는 미수용이다.

2026-09-23 v0.186: [P1-O3 authority→기존 정산 bridge](../../design/serving-o3-settlement-bridge.md)는
v0.185 receipt의 exact 8 authority source/session/head를 동일 user LWS의 최종 usage/release provenance와
묶고, read-only DB snapshot에서 현재 runtime/source/reviewer, Settled·ReleaseVerified·Released,
기존 ledger/Credit 재계산과 감사까지 private receipt로 봉인한다. 새 회계기는 없고 기존 metering UoW
결과만 읽는다. focused 13/13, 관련 9파일 **82/82 통과**. 합성/local fixture이며 live execution·물리
GPU 반환·P1-O3/P1-V1 수용은 아니다. 다음은 전용 격리 target/managed DB에서 real relay와 동일 run의
user LWS를 정상·rank 장애·worker 재시작·응답 유실별로 실행하는 P1-O3 live/P1-V1이다.

2026-09-23 v0.185: [P1-O3 authority relay 수용 실행기](../../design/serving-o3-authority-relay-acceptance.md)는
기존 outbox/private API만 사용해 exact allocation2+release6 source의 scope/custody, raw/head/ACK,
central currentness와 keyless restart delivery0을 대조하고 private 불변 receipt를 남긴다. focused 10/10,
관련 10파일 **77/77 통과**, 전체 4,703건은 수집만 했다. H200 read-only preflight는 API 접속 가능하나
kubeconfig0664, 공유 namespace, Node/새 namespace/DaemonSet/SA/RBAC 권한 부재로
`NotReadyForAuthorityAcceptance`다. live write/host/DB/source/GPU/회계 변경0이며 receipt는 정산·물리 반환
권한이 아니다. 다음은 실제 격리 target/managed DB/source에서 real receipt를 얻고 같은 user LWS를 기존
settlement·원장·Credit까지 수용하는 P1-O3 live/P1-V1이다. P1-V1/V2·P2 live·P3 미수용이다.

2026-09-23 v0.184: [P1-O3 private authority transport·pilot provider 조립](../../design/serving-o3-private-authority-transport.md)은
tenant/project custody의 allocation/release source 관리 API, source credential internal ingest/session/
receipt API와 pinned CA fixed-origin relay를 추가했다. 명시 pilot config만 current providers를 기존
metering UoW에 주입하며 기본은 비활성이다. CPU GPU0은 빈 device 목록을 사용한다. focused 11/11,
관련 **105/105**, schema/upgrade/deployment **58/58 통과**했고 live cluster/host/managed DB/GPU/
production accounting 변경0이다. 다음은
격리 pilot의 현재 target/credential 재확인과 exact user LWS source→기존 settlement/원장/Credit live
수용이다. P1-O3 live/P1-V1/V2·P2·P3 미수용이다.

2026-09-23 v0.183: [P1-O3 독립 release authority·settlement 결합](../../design/serving-o3-release-authority-provider.md)은
launch-fence/deadline/physical-release를 capability별 독립 source로 분리하고 exact 두 rank
allocation·현재 pinned NRI usage provenance에 묶는다. owner-private outbox와 schema060
raw/head/ACK/Gap/Conflict current provider, 불변 candidate를 기존 attest/decide UoW에 연결했으며
최종 승인은 기존 원장/Credit/quota/audit만 사용한다. focused 9/9, 관련 **201/201**,
schema/deployment **68/68 통과**, 전체 4,681건은 수집만 했다. live cluster/host/managed DB/GPU/
production accounting 변경0이고 공개 endpoint/default live provider도 없다. 다음은 private source
transport·provider 배포 조립과 격리 exact user LWS의 source→기존 settlement live 수용이다.
P1-O3 live/P1-V1/V2·P2·P3 미수용이다.

2026-09-23 v0.182: [P1-O3 allocation authority 내구 provider](../../design/serving-o3-allocation-authority-provider.md)는
도메인 분리 서명 snapshot, owner-private raw/outbox, lookup-before-retry ACK, schema059
session head/Gap/Conflict/불변 receipt와 current-head provider를 구현했다. candidate 조립은
기존 report UoW에서 source/session을 잠가 철회·회전 경쟁을 닫고 기존 provenance CAS·원장·
Credit·감사를 재사용한다. 핵심 16/16, 관련 **276/276**, schema/deployment **52/52 통과**,
전체 4,672건은 수집만 했다. 공개 endpoint/배포 credential/default live provider는 없고
실제 cluster/host/managed DB/GPU/회계 변경0이다. 다음은 독립 launch-fence/deadline/
physical-release 서명 후보를 기존 settlement challenge/attest/decide에만 연결하는 것이다.
P1-O3 release/live authority·P1-V1/V2·P2·P3 미수용이다.

2026-09-23 v0.181: [P1-O3 current-source adapter·provenance CAS](../../design/serving-o3-usage-candidate-adapter.md)는
서버에만 주입되는 allocation snapshot port와 잠근 중앙 runtime source/link·기존 usage
meter source를 조립한다. 적격 candidate를 schema058 append-only hash-chain/CAS에 저장하고
기존 report·회계·Credit Unknown·감사 UoW에서 원자 커밋한다. 과거 registration time은
backfill하지 않는다. 집중 5/5, schema 30/30, 관련 **160/160 통과**(경고2), 전체
4,661건은 수집만 했다. 시험 provider는 합성이며 live allocation 권한이 아니다. 다음은
서명된 allocation authority raw/head/ACK/replay provider, 이어 fence/deadline/physical
release candidate와 기존 settlement 연결이다. P1-O3 release/live authority·P1-V1/V2·
P2·P3 미수용이다.

2026-09-23 v0.180: [P1-O3 exact usage candidate validator](../../design/serving-o3-usage-candidate-validator.md)는
현재 두 runtime source·두 allocation authority·한 publisher의 신원 분리와 exact
group/allocation/device/resources/start/nullable-end·raw/head/receipt를 검증한다. 기존
serving metering `usage()`를 직접 호출해 candidate body를 재검증하며 Ineligible은
report/handoff null, Eligible도 기존 service의 서명·현재성·원자 UoW 전에는 회계
부적격이다. 순수 31/31, 관련 **166/166 통과**(경고2), 전체 4,656건은 수집만 했다.
보존 DB/live cluster/host/GPU/회계 변경0이다. 다음은 trusted current-source adapter와
불변 provenance/CAS, fence/deadline/physical-release candidate를 기존 settlement
challenge/attest/decide 경로에 연결하고 격리 live source로 수용하는 것이다. P1-O3
usage 로컬 일부만 완료됐고 release/live authority·P1-V1/V2·P2·P3 미수용이다.

2026-09-23 v0.179: [pilot lifecycle receipt](../../design/nri-s1-pilot-lifecycle-receipt.md)는
admission SHA, 8 CREATE install head, owner-private source raw/session head·contiguous ACK,
8 rollback head를 read-only로 재검증하고 snapshot CAS/O_EXCL receipt로 결합한다.
빈 원문·미ACK·Gap·quarantine·중앙 currentness 및 allocation/fence/deadline/physical
release/accounting capability 누락을 이유 코드로 남긴다. receipt는 항상 회계·반환
부적격이고 projection/handoff가 null이며 새 회계 경로를 만들지 않는다. S1·outbox
31파일 **461/461 통과**(경고2), 전체 4,625건은 수집만 했다. live cluster/host/DB/
GPU/회계 변경0이다. 다음은 조건을 만족하는 격리 target에서 실제 전체 lifecycle과
raw/head/ACK/replay를 실행하고, exact user LWS group의 독립 allocation/fence/release
증거를 기존 중앙 observation bridge·metering에 수용하는 것이다. S1
`NotReadyForApproval`, P1-O3/V1/V2·P2·P3 미수용이다.

2026-09-23 v0.178: [receipt-bound 한 전이 rollback CLI](../../design/nri-s1-pilot-rollback-step-cli.md)는
완료된 install journal과 기존 8객체 UID rollback/cleanup chain을 조립한다. 명시
operation index+event-head CAS 뒤 호출당 DELETE 하나 또는 cleanup 증거 하나만
내구화하고 Unknown은 재전송하지 않는다. 집중 12/12, S1 관련 **397/397 통과**
(경고2), 전체 4,621건은 수집만 했다. 사용자 승인 뒤 H200을 재확인했으나 공유
namespace, mode0664, Node/Namespace/DaemonSet/SA/RBAC 권한 부재가 동일해 live
admission/CREATE/DELETE는 0이다. 다음은 조건을 만족하는 격리 target에서
admission→8 CREATE→source 원문/head/ACK→16 rollback→기존 중앙 usage/release·
원장·Credit 수용이다. S1 `NotReadyForApproval`, P1-O3/V1/V2·P2·P3 미수용이다.

2026-09-23 v0.177: [receipt-bound 한 객체 설치 CLI](../../design/nri-s1-pilot-one-step-install-cli.md)는
검증 receipt SHA/subject와 기존 설치 journal을 pinned HTTPS transport에 연결한다.
명시 event-head CAS 뒤 호출당 다음 객체 하나만 intent→POST→UID 응답→현재 GET
순으로 진행하고, Unknown·완료·read-only status는 credential/API 전에 종료한다.
같은 head 경쟁, 응답 유실, 권한/신원/이름 drift는 재전송 없이 중단한다. 집중
19/19, S1 관련 **385/385 통과**(경고2), 전체 4,609건은 수집만 했다. live
admission/CREATE/cluster/host/DB/GPU/회계 변경은 0이다. 다음은 격리 범위에서
admission receipt와 명시 head 8단계 canary를 실행하고 기존 UID rollback→독립
source 원문·head/ACK/replay→기존 중앙 usage/release·원장·Credit 수용을 진행하는
것이다. S1 `NotReadyForApproval`, P1-O3/V1/V2·P2·P3 미수용이다.

2026-09-23 v0.176: [admission receipt·설치 journal handoff](../../design/nri-s1-pilot-admission-receipt.md)는
8객체 admission 성공을 exact registration/target/manifest/subject/attempt에 묶은
owner-private O_EXCL/fsync receipt로 보존한다. receipt를 strict 재검증한 경로만
그 SHA와 subject를 기존 불변 설치 journal scope에 넣고 공개 CREATE port를 열며,
부분 쓰기·동시 writer·변조·입력 drift·재시작은 fail-closed다. 집중 21/21,
S1 관련 **365/365 통과**(경고2), 전체 4,589건은 수집만 했다. live admission/
CREATE/cluster/host/DB/GPU/회계 변경은 0이며 receipt는 승인이나 allocation/fence·
물리 반환 증거가 아니다. 다음은 pullable digest·host 복구·managed DB를 포함한
격리 범위에서 receipt CLI를 실행하고, 그 receipt로만 한 번의 내구 S1 create/
UID rollback→독립 source 원문·head/ACK/replay→기존 중앙 usage/release·원장·
Credit 수용을 진행하는 것이다. S1 `NotReadyForApproval`, P1-O3/V1/V2·P2·P3
미수용이다.

2026-09-23 v0.175: [현재 권한 8객체 admission-only CLI](../../design/nri-s1-pilot-admission-cli.md)는
검증된 transport scope에서 객체마다 현재 주체/CREATE 권한을 재검사한 뒤 strict
server dry-run과 즉시 이름 부재·전후 신원을 확인한다. owner-private registration/
target, 명시 CA/token, immutable image만 받고 실제 CREATE·UID 저널·rollback·
회계 경로는 없다. 집중 40/40, 관련 **393/393 통과**(경고2), 전체 4,574건은
수집만 했다. 현재 H200에는 격리 target/namespace/node와 완전한 권한이 없어
live admission/cluster write/host/DB/GPU/회계 변경은 0이다. 다음은 pullable
digest·host 복구·managed DB까지 고정한 격리 범위에서 이 CLI를 실행하고,
통과할 때만 한 번의 내구 S1 canary create/UID rollback→독립 source 원문·
head/ACK/replay→기존 중앙 usage/release·원장·Credit 수용이다. S1
`NotReadyForApproval`, P1-O3/V1/V2·P2·P3 미수용이다.

2026-09-23 v0.174: [S1 pilot 고정 HTTPS transport](../../design/nri-s1-pilot-pinned-https-transport.md)는
ambient kubeconfig/exec plugin 없이 명시 v2 target·CA·token을 고정한다. CA
descriptor/hash와 exact namespace/node identity 두 round가 같아야 기존
CREATE/DELETE port에 `scope_verified`를 제공하며 실제 DELETE status/body를
저널 경계에 전달한다. mutation 직전 주체/접근권·UID/currentness 검사와 unknown
무재전송은 유지된다. 관련 **379/379 통과**(경고2), 전체 4,560건은 수집만
했다. 현재 H200 재확인은 shared Kubeflow namespace, kubeconfig mode0664,
Node·DaemonSet·SA·RBAC 권한 없음과 별도 v2 target 부재를 확인했다. 일부
ConfigMap/Job 권한은 격리 pilot 권한이 아니므로 live write/host/DB/GPU/회계
변경은 0이다. 다음은 전용 system/trial namespace·비공유 Node·완전한 좁은
권한·pullable digest·host rollback·managed DB 범위를 받아 read-only transport
검증과 8객체 server dry-run을 수행한 뒤 live S1 canary와 독립 source 원문·
head/ACK/replay→기존 중앙 usage/release·원장·Credit 수용이다. S1
`NotReadyForApproval`, P1-O3/V1/V2·P2·P3 미수용이다.

2026-09-23 v0.173: [S1 pilot 8객체 UID rollback chain](../../design/nri-s1-pilot-complete-uid-rollback-chain.md)은
나머지 RoleBinding·ClusterRole·Role·ConfigMap·ServiceAccount 삭제를 각각
별도 intent/reply/`ObjectAbsence` journal에 묶었다. CREATE UID에서 남은 집합
digest를 저널이 직접 재계산하고 다음 intent 직전 현재 이름/UID·cluster/node/
boot를 다시 대조한다. 응답 유실·409·late replacement·UID drift는 중단하며
재시작 후 8 journal head chain을 검증한다. 합성 API rollback chain만 완결됐고
Namespace 삭제, live cluster/host/DB/GPU/회계 변경은 0이다. 관련 363/363
통과, 전체 4,554건 수집만 했다. API 객체 부재는 GPU 반환/fence·Unknown/
Credit/slot 해제 근거가 아니다. 다음은 정확한 격리 대상·자격/registry/managed
DB/host 범위 재확인, live S1 canary와 독립 source 원문·head/ACK/replay→기존
중앙 usage/release·원장·Credit 수용이다. S1 `NotReadyForApproval`,
P1-O3/V1/V2·P2·P3 미수용이다.

2026-09-23 v0.172: [S1 pilot DaemonSet·host 보존 확인·세 번째 DELETE](../../design/nri-s1-pilot-daemonset-host-cleanup-and-third-delete.md)는
system namespace의 DaemonSet 소유 Pod 부재와 동일 boot의 bounded CRI
observer container 부재를 결합하고, runtime socket은 보존한다. source
attempt/outbox가 모두 없거나 모두 owner-private로 남아야 하며, 실행된 outbox는
fd-pinned read-only SQLite에서 schema/FK·서명 hash chain·ACK·file digest를
검증한다. 증거를 두 번째 저널에 불변 보존하고 직전 재검사해야 세 번째
ClusterRoleBinding UID DELETE를 허용한다. 관련 355/355 통과, 전체 4,546건
수집만 했다. live cluster/host/DB/GPU/회계 변경0이다. CRI 부재는 Unix peer
FD·GPU 반환/fence·Unknown/Credit/slot 해제 근거가 아니다. 다음은 나머지
RoleBinding·ClusterRole·Role·ConfigMap·ServiceAccount UID rollback chain,
정확한 격리 대상·자격/registry/managed DB/host 범위의 live S1 canary와 독립
source→기존 중앙 usage/release·원장·Credit 수용이다. S1
`NotReadyForApproval`, P1-O3/V1/V2·P2·P3 미수용이다.

2026-09-23 v0.171: [S1 pilot Job 자식 현재성·두 번째 DELETE](../../design/nri-s1-pilot-job-child-and-second-delete.md)는
삭제 Job UID/이름을 owner로 둔 Pod가 bounded 일관 snapshot에 없고 전후
신원·나머지 UID가 같을 때만 증거를 불변 보존한다. 두 번째 DaemonSet
DELETE 직전에도 다시 조회하며 late Pod·목록 drift·유실·409·교체를 중단한다.
관련 206/206 통과, 전체 4,535건 수집만 했다. live cluster/host/DB/GPU/
회계 변경0이며 API child 0은 host NRI·물리 GPU 반환 증거가 아니다. 다음은
DaemonSet 소유 Pod와 host socket/outbox/journal의 독립 정리 증거, 세 번째
이후 UID rollback, 정확한 격리 대상·자격·registry/managed DB·host 영향/
복구 확정 후 S1 canary→독립 source→기존 중앙 usage/release·원장·Credit
수용이다. S1 `NotReadyForApproval`, P1-O3/V1/V2·P2·P3 미수용이다.

2026-09-23 v0.170: [S1 pilot 첫 UID 조건부 DELETE 로컬 포트](../../design/nri-s1-pilot-first-uid-delete-port.md)는
완전한 8객체 CREATE 원문·첫 Job UID를 사설 불변 삭제 intent에 묶고,
현재 신원·주체/DELETE 권한을 대조한 뒤 합성 API에 한 번만 요청한다.
응답 유실·409·교체·재시작·경합은 재전송하지 않고 API 404/성공 응답도
GPU 반환·Unknown/Credit/slot 해제 권한으로 쓰지 않는다. 관련 192/192
통과, 전체 4,521건 수집만 했다. live cluster/host/DB/GPU/회계 변경0.
다음은 독립 child/host cleanup 증거와 나머지 일곱 UID rollback 경계,
정확한 격리 대상·자격·registry/managed DB·host 영향/복구 확정 후
S1 canary→독립 source→기존 중앙 usage/release·원장·Credit 수용이다.
S1 `NotReadyForApproval`, P1-O3/V1/V2·P2·P3 미수용이다.

2026-09-23 v0.169: [S1 pilot 한 객체 CREATE 로컬 포트](../../design/nri-s1-pilot-one-object-create-port.md)는
기존 UID 저널의 내구 intent 이후에만 비-dry-run POST를 한 번 보낸다.
이전 응답 UID와 cluster/namespace/node 신원·현재 주체/CREATE 접근권을
합성 API에서 전후 확인했고, 409·유실·교체·재시작은 중단한다. 관련 173/173
통과, 전체 4,502건 수집만 했다. 포트의 scope 선언은 독립 TLS/승인 증거가
아니며 live 연결/DELETE 실행·host/DB/GPU/회계 변경0이다. 다음 필수 티켓은
UID 조건부 DELETE의 내구 실행 경계, 정확한 격리 대상·자격/권한·registry/
managed DB·host 영향 확정 후 S1 canary→독립 source→기존 중앙 usage/release·
원장·Credit 수용이다. S1 `NotReadyForApproval`, P1-O3/V1/V2·P2·P3 미수용이다.

2026-09-23 v0.168: [S1 pilot 8객체 UID 저널·rollback 검토](../../design/nri-s1-pilot-eight-object-uid-journal.md)은
기존 불변 SQLite intent/response·UID 조건부 삭제 형식을 target의 두
namespace UID·전체 digest에 묶었다. namespace 삭제는 없고 응답 유실·
재시작·경합·target 변경에 fail-closed다. 관련 158/158 통과, 전체 4,487건
수집만 했다. 실제 CREATE/DELETE 실행, live UID/host·원장/Credit 증거는
없다. 다음 필수 티켓은 정확한 격리 대상·자격·host/registry/managed DB
영향 대조, 실제 실행 경계의 로컬 실패·재시작 시험, 격리 S1 canary와 독립
source→기존 중앙 usage/release·원장·Credit 수용이다. S1
`NotReadyForApproval`, P1-O3/V1/V2·P2·P3 미수용이다.

2026-09-23 v0.167: [S1 pilot 8객체 개별 dry-run](../../design/nri-s1-pilot-preexisting-scope-dryrun.md)은
사전 준비된 두 namespace·Node 신원과 객체 이름을 전후 재검사하며, 정확한
dry-run POST 응답과 직후 이름 부재를 검사한다. 관련 153/153 통과, 전체
4,482건은 수집만 했다. 합성 개별 admission은 결합 설치·실제 UID 또는
GPU 반환 권한이 아니며 H200 live POST/host/DB/GPU/회계 변경0이다. 다음은
8객체 UID 저널 설치·소유 UID 조건부 rollback의 별도 로컬 경계와 실제
격리 대상/자격·registry/managed DB·host 영향 확정 후 S1 canary→독립
allocation/fence→기존 중앙 usage/release·원장·Credit 수용이다. S1
`NotReadyForApproval`, P1-O3/V1/V2·P2·P3 미수용이다.

2026-09-23 v0.166: [S1 pilot 사전 준비 범위 사전점검](../../design/nri-s1-pilot-preexisting-scope-preflight.md)은
system/trial namespace·Node 신원을 8객체 이름 조회 전후 GET하고 403·drift를
거부한다. 404는 이름 부재로만 남기며 설치 권한을 만들지 않는다. 관련
142/142 통과(초기 시험 기대값 오류1건 수정), 전체 4,471건은 수집만 했다.
H200 live 호출·설치/host/DB/GPU/회계 변경0, S1 `NotReadyForApproval`,
P1-O3/V1/V2·P2·P3 미수용이다. 다음은 사전 준비 namespace용 별도
8객체 dry-run·UID 설치/rollback 계약의 로컬 구현과 정확한 전용 대상·
권한·registry/DB·host 영향 확인 후 S1 canary·독립 원장/Credit 수용이다.

2026-09-23 v0.165: [사전 준비 namespace용 S1 8객체 후보](../../design/nri-s1-pilot-preprovisioned-candidate.md)는
v2 target의 system/trial UID가 이미 존재한다는 가정에 맞춰 Namespace CREATE/
DELETE를 제외한다. source cluster/node/boot와 node affinity·RBAC·hostPath·
GPU0 gate를 오프라인 검토한다. 관련 97/97 통과(첫 샌드박스 AF_UNIX 차단
11실패 후 재실행), 전체 4,459건은 수집만 했다. 기존 10객체 설치·복구
포트는 이 후보를 받지 않으며 H200 live 대상/권한도 미확인이다. 다음 필수
티켓은 관리자가 사전 준비한 전용 system/trial namespace·비공유 node,
좁은 자격, managed DB/registry·host 영향/rollback을 고정한 뒤 8객체
preflight/install/UID rollback을 대조하고 실제 S1 canary→독립 source→
중앙 usage/release·원장·Credit을 수용하는 것이다. S1 `NotReadyForApproval`,
P1-O3/V1/V2·P2·P3 미수용이다.

2026-09-23 v0.164: [S1 pilot 두 namespace 신원 범위](../../design/nri-s1-pilot-two-namespace-scope.md)는
system/trial 이름·UID를 각각 고정하고 정확한 GET을 전후 수행한다. 예약 namespace·
중복·403·drift를 거부하며 기존 단일 namespace v1은 유지한다. 관련 56/56
통과, 전체 4,444건은 수집만 했다. H200 전용 system/trial namespace·비공유
node/권한은 미확인이고 기존 10객체 후보는 `local/workstation1` 고정이다.
다음 필수 티켓은 대상/권한·managed DB/registry·host 영향/rollback 확정,
그 대상에 맞춘 후보 renderer/reviewer 검토 및 실제 S1 canary→독립
allocation/fence→중앙 usage/release·원장·Credit 수용이다. S1
`NotReadyForApproval`, P1-O3/V1/V2·P2·P3 미수용이다.

2026-09-23 v0.163: [새 pilot 대상 신원 확인 포트](../../design/nri-s1-pilot-target-probe.md)를
로컬 구현해 과거 `local/workstation1` pin을 H200에 재사용하지 않도록 했다.
명시 owner-only target/kubeconfig와 endpoint·CA·cluster/namespace/node UID·
boot를 정확한 GET 두 회차로 대조하고 실패 시 중단한다. 관련 46/46 통과,
전체 4,434건은 수집만 했다. 현 H200 Node GET 403·공유 namespace·자격
mode0664이므로 live probe/설치 0이다. 다음 필수 티켓은 전용 격리 node/namespace·
scope 권한·managed DB/registry·host 영향/rollback을 확정한 뒤 이 포트 live
조회, S1 canary와 실제 독립 source→중앙 usage/release·원장·Credit 수용이다.
S1 `NotReadyForApproval`, P1-O3/V1/V2·P2·P3 미수용이다.

2026-09-23 v0.162: [H200 pilot 노드 가시성 대조](../../design/h200-pilot-node-visibility.md)에서
현재 namespace의 실행 Pod 16개 중 15개가 서로 다른 H200 노드에 각 GPU
8개를 요청함을 확인했다. 선언적 요청이며 물리 점유·전체 여유량은 아니다.
특정 Node GET도 403이라 UID/boot/host 영향은 미확인이다. 공유 namespace에
시험 workload를 추가하지 않았다. 다음 필수 티켓은 **전용 격리 pilot
namespace와 정확한 비공유 node/host·관리 주체/권한·managed DB/registry 및
host 변경·rollback 범위 확정**이다. 그 범위에서 S1 공급망·PSA/RBAC·host
영향을 대조하고 실제 S1 canary→독립 allocation/fence→중앙 usage/release·
원장·Credit을 검증한다. S1 `NotReadyForApproval`, P1-O3/V1/V2·P2·P3 미수용.

2026-09-23 v0.161: [H200 pilot 읽기 전용 범위 대조](../../design/h200-pilot-readonly-scope.md)는
사용자 승인 H200 context에 접속해 API 버전을 확인했으나 Node/Namespace
LIST와 `kube-system` GET은 403이었다. 기존 context namespace의 Pod 842개,
ResourceQuota 11개를 확인했고 NetworkPolicy LIST는 403이다. 새 Namespace·
DaemonSet·Role·ClusterRole 생성 권한은 없으며 기존 namespace Pod/Job CREATE는
격리 승인과 다르다. 실제 설치·GPU·DB·회계 변경 0. S1 `NotReadyForApproval`,
P1-O3/V1/V2·P2·P3 미수용이다. 다음은 H200 전용 namespace·node/host·managed
DB·registry와 허용 권한/host 영향·rollback을 특정한 뒤 S1 canary 및 실제
독립 allocation/fence→중앙 usage/release·원장·Credit을 수용한다.

2026-09-22 v0.160: [S1 자격 경계 포함 현재 소스 로컬 전수 회귀](../../design/local-full-regression-v0160.md)는
214개 파일·4,411건을 비중복 4묶음으로 실행해 **4,411/4,411 통과**,
실패·오류·건너뜀 0을 확인했다. 새 `/tmp` PostgreSQL fixture만 사용했고
보존35DB·실제 cluster/host/managed DB/GPU·중앙 회계 접촉은 없다. 이는
P3 로컬 회귀 준비이지 S1 등록/독립 allocation/fence/물리 반환 수용이 아니다.
S1 `NotReadyForApproval`, P1-O3/V1/V2·P2·P3 미수용이다. 다음 필수 티켓은
대상·변경 범위가 명시된 격리 pilot host·managed DB·registry에서 S1
공급망·license/CVE·PSA/RBAC·host 영향을 대조하고 실제 독립 source 원문→
중앙 usage/release·원장·Credit을 수용하는 것이다. 그 뒤 P2 동일 설치
사용자 여정과 P3 운영 배포·복원을 검증한다.

2026-09-22 v0.159: [S1 outbox 전송 자격 파일 경계](../../design/nri-s1-outbox-token-boundary.md)는
`flush --token-file`을 owner-private 단일 descriptor/16KiB/ASCII 검증으로
outbox 생성·중앙 전송 전에 고정했다. 경로 교체·링크/FIFO·비정상 내용 음성
시험과 관련 169건 통과, 전체 4,411건은 수집만 했다. v0.158 전수 통과는
변경 전 결과다. 새 outbox 소스 포함 무네트워크 로컬 이미지의 설치 해시·
Syft 최종 파일 6,110개·Grype 275행/132 ID와 scanner 관련 66건을 확인했다.
`RepoDigests=[]`이며 CVE/license 판정은 아니다. 다음은 범위가 명시된 pilot host/managed DB/
registry의 공급망·PSA/RBAC·host 영향, 실제 source allocation/fence→중앙
usage/release·원장·Credit 수용이다. S1 `NotReadyForApproval`, P1-O3/V1/V2·
P2·P3 미수용을 유지한다.

2026-09-22 v0.158: [최신 소스 로컬 전수 회귀](../../design/local-full-regression-v0158.md)는
214개 파일·4,402건을 비중복 4묶음으로 재실행해 **4,402/4,402 통과**,
실패·오류·건너뜀 0을 확인했다. 새 `/tmp` PostgreSQL fixture만 사용했고
보존35DB·실제 cluster/host/managed DB/GPU·중앙 회계 접촉은 없다. 이는
P3 로컬 회귀 준비 근거일 뿐 S1 `NotReadyForApproval`, P1-O3/V1/V2·P2·P3
미수용이다. 다음 필수 티켓은 명시된 격리 pilot 대상·registry·변경 범위에서
S1 공급망/PSA/RBAC/host 영향을 대조하고 실제 독립 allocation/fence 원문→
중앙 usage/release·원장·Credit을 수용한 뒤 P2 동일 설치 여정·P3 배포 복원
수용을 진행하는 것이다. 합성 fixture를 물리 반환 권한으로 취급하지 않는다.

2026-09-22 v0.157: [S1 registration 경계 포함 로컬 이미지·재스캔](../../design/nri-s1-registration-offline-image.md)은
현재 agent 소스 hash와 독립 Syft 일반 파일/hardlink 6,110개를 대조했다.
같은 Grype DB의 275 match row/132 ID(Critical10/High63)는 v0.154와 같고
`RepoDigests=[]`다. 비루트 격리 이미지 중복 registration 거부와 관련 64건
통과, 전체 4,402건은 수집만 했다. first-party license·취약점 수용·registry/
target·PSA/RBAC/host 영향과 독립 allocation/fence·GPU 반환·중앙 정산은 남았다.
S1 `NotReadyForApproval`, P1-O3/V1/V2·P2·P3 미수용이다. 다음은 허용 범위가
지정된 pilot 대상에서 위 영향을 대조하고 별도 S1 canary와 O3/V1/V2를 수용한다.

2026-09-22 v0.156: [S1 outbox CLI registration 경계](../../design/nri-s1-outbox-registration-boundary.md)는
원격 head/ACK 전에 source 신원 파일의 owner-only/단일 regular/크기/엄격 JSON을
확인한다. 중복·비유한·초과·링크/FIFO/권한 위반은 outbox 생성 전에 거부한다.
관련 고유 160건 통과, 전체 4,402건은 수집만 했다. 현 v0.154 로컬 이미지는
변경 전 소스라 재빌드·재스캔이 필요하다. 승인된 pilot 대상·registry/managed DB,
license/CVE·PSA/RBAC/host 영향, 독립 allocation/fence·GPU 반환·중앙 정산은
미해결이며 S1 `NotReadyForApproval`, P1-O3/V1/V2·P2·P3 미수용이다.

2026-09-22 v0.155: [최신 로컬 전수 회귀·격리 복원 중단 시험](../../design/local-full-regression-current.md)은
214개 파일·4,394건을 비중복 실행했다. 최초 결과는 **4,393통과·1실패**이며,
복원 SIGTERM 시험의 timer 경합을 수정한 뒤 해당 파일 **7/7통과**했다. 수정 후
전체 묶음 재실행은 없으므로 전수 성공으로 표시하지 않는다. 새 `/tmp` fixture만
사용했고 실제 allocation/fence·GPU 반환·중앙 정산·동일 설치 사용자 여정 및
배포 복원 수용은 수행하지 않았다. 다음 필수 티켓은 승인 범위가 명시된 격리
pilot host·managed DB·registry와 S1 공급망/PSA/RBAC/host 영향 대조, 실제
P1-O3/V1/V2 수용이다. S1 `NotReadyForApproval`, P1·P2·P3 미수용이다.

2026-09-22 v0.154: [S1 보존 JSON 경계 포함 이미지·재스캔](../../design/nri-s1-retained-json-offline-image.md)은
잠금 wheelhouse·pcre2 패치의 무네트워크 amd64 로컬 이미지를 만들고 설치 agent
세 소스와 Syft 파일 해시 6,110개를 대조했다. 같은 Grype DB의 275 match row/132 ID
(Critical10/High63)는 이전과 같으며 `RepoDigests=[]`다. 관련 115시험 통과,
전체 4,394건은 수집만 했다. first-party license·취약점 수용·registry/target·
PSA/RBAC/host 영향과 독립 allocation/fence·GPU 반환·중앙 정산은 남았다.
S1 `NotReadyForApproval`, P1-O3/V1/V2 미수용이다. 다음은 허용 범위가 지정된
pilot 대상에서 공급망·권한·host 영향을 대조한 뒤 별도 S1 canary와 O3/V1/V2를 수용한다.

2026-09-22 v0.153: [S1 보존행·source client JSON 경계](../../design/nri-s1-retained-source-json-boundary.md)는
SQLite batch/ACK/archive witness 재시작과 공용 source HTTP 응답에서 중복·비유한·
초과 입력을 거부한다. 합성 POST 반영 후 깨진 응답은 ACK하지 않고 재시작 receipt
조회로 재POST 없이 회복했다. 관련 186건 통과, 전체 4,394건은 수집만 했다.
현재 셸의 고정 `local` context 부재로 실제 GET 전에 중단한 세부 내용은 검증 JSON을 따른다.
S1 설치/독립 allocation·fence·GPU 반환/중앙 정산은 수행하지 않았다. 다음 필수
단계는 격리 pilot host·managed DB·registry/허용 변경 범위 확정, 이미지 위험·license와
PSA/RBAC·host 영향 대조, 별도 실제 S1 canary 및 P1-O3/V1/V2 수용이다.
S1 `NotReadyForApproval`, P1-O3/V1/V2 미수용이다.

2026-09-22 v0.152: [S1 중앙 응답 경계](../../design/nri-s1-central-response-boundary.md)는
outbox CLI의 중앙 head·receipt HTTP JSON 중복/비유한/초과 길이를 ACK 전에 거부한다.
합성 POST 반영 후 깨진 응답은 로컬 ACK 없이 보존하고 재시작 receipt 조회로
재전송 없이 회복했다. 관련 회귀 128건 통과, 전체 4,375건은 수집만 했다. 새 잠금
로컬 이미지의 Syft 파일 해시 6,110개와 같은 DB Grype 275 match row/132 ID
(Critical10/High63)는 이전과 같다. 공통 client·보존행의 다른 JSON 경로,
실제 CVE 수정·도달성, first-party license 정책과 registry/target/PSA/RBAC/host
영향은 남았다. 다음은 해당 입력 경로와 수정·license 근거, 별도 승인된 수용 시험이다.
S1 `NotReadyForApproval`, P1-O3/V1/V2 미수용이다.

2026-09-22 v0.151: [node/CRI JSON 관측 경계와 S1 재스캔](../../design/nri-s1-observer-json-boundary.md)은
CRI 출력·로컬 binding/config/bundle의 모호한 JSON을 거부하고 실패 관측을 `SourceInvalid`로
고정했다. 새 잠금 로컬 이미지의 파일 해시 6,110개를 독립 Syft로 대조했고 같은 DB Grype
275 match row/132 ID(Critical10/High63)와 Critical/High 34개 검토 내용은 이전과 같다.
관련 회귀 281건 통과, 전체 4,363건은 수집만 했다. 확인한 대표 다섯 CVE의 Bookworm
수정판은 아직 없고 네 first-party license 정책도 미결정이다. 다음은 잔여 실제 입력 경로·
동일 배포판 수정 가능성/라이선스 소유자 결정을 확인하고 승인된 registry pull digest·
target/PSA/RBAC/host 영향을 대조한다. S1 `NotReadyForApproval`, P1-O3/V1/V2 미수용이다.

2026-09-22 v0.150: [S1 JSON 경계 포함 이미지 재빌드·독립 재스캔](../../design/nri-s1-json-offline-rescan.md)은
잠금 로컬 amd64 이미지의 최종 파일 해시 6,108개를 Syft와 대조했고 같은 고정 DB의
Grype 275 match row/132 ID(Critical10/High63)는 v0.145 보고서 원문과 같다.
새 이미지의 archive probe·합성 JSON 경계도 통과했다. 관련 회귀 127건 통과,
전체 4,347건은 수집만 했다. Critical/High 수정·실제 입력 도달성 및 first-party
license 정책은 미해결이고 `RepoDigests=[]`다. 다음은 같은 배포판 수정판/입력 경로·
license 결정을 검증하고 별도 승인 범위의 registry pull digest·target/PSA/RBAC/host
영향을 대조한다. S1 `NotReadyForApproval`, P1-O3/V1/V2 미수용이다.

2026-09-22 v0.149: [S1 archive 입력 표면](../../design/nri-s1-archive-input-surface.md)은
고정 로컬 이미지의 agent/evidence 두 first-party 패키지 82 소스 hash와
canary/identity 15 import 모듈을 대조했다.
직접 archive/프로세스 참조는 import 범위에 없지만 gzip/perl/tar·Python tarfile은 설치돼
있고 동적/native 도달성은 미증명이다. 관련 회귀 154건 통과, 전체 4,346건은 수집만 했다.
archive CVE 6건은 pending/waiver 0이며 v0.148 JSON 변경은 이 이미지에 아직 없다.
다음은 현재 코드 이미지의 오프라인 재빌드·독립 재스캔, 잔여 실제 입력/같은 배포판
수정·first-party license 결정이다. S1 `NotReadyForApproval`, P1-O3/V1/V2 미수용이다.

2026-09-22 v0.148: [S1 Kubernetes JSON 신원 경계](../../design/nri-s1-kubernetes-json-input-boundary.md)는
공유 HTTPS 응답의 중복 키·비유한 숫자·깨진 JSON/UTF-8을 거부하고 합성 중복 UID가 outbox
생성 전에 중단됨을 시험했다. 관련 회귀 80건 통과, 전체 4,342건은 수집만 했다.
현재 이미지 OpenSSL 4건·SQLite FTS5 2건은 공식 Debian 추적기에서 Bookworm vulnerable이고,
입력 경계 강화는 CVE 수정·전체 비도달성 근거가 아니다. 나머지 실제 입력 경로·같은 배포판
수정판·first-party license, registry pull digest/target/PSA/RBAC/host 영향이 남아 S1
`NotReadyForApproval`, P1-O3/V1/V2 미수용이다.

2026-09-22 v0.147: [S1 CVE 검토 재생](../../design/nri-s1-cve-review-replay.md)은 두 로컬 이미지의
고정 private SBOM·Grype 보고서·동일 DB를 읽기 전용으로 대조해 전체 match와 패키지
source/license metadata가 같음을 확인하고 Critical/High 34개 검토 내용을 새 이미지에 재생했다.
관련 회귀 65건 통과, 전체 4,333건은 수집만 했다. 실행 도달성·같은 배포판 수정·first-party
license 정책, registry pull digest/target/PSA/RBAC/host 영향은 남아 S1 `NotReadyForApproval`,
P1-O3/V1/V2 미수용이다. 다음은 실제 source/입력 경로와 수정판 근거 및 license 결정을 검증한다.

2026-09-22 v0.146: [S1 이미지 내 FTS5 원장 경계·공급자 충돌](../../design/nri-s1-sqlite-boundary-and-vendor-conflicts.md)은
무해한 합성 FTS5 스키마의 outbox 재개방을 고정 이미지 SQLite 3.40.1에서 거부하고
거부 DB byte 불변을 확인했다. Perl/glibc/zlib의 Debian 상태·상류 범위 충돌 3건은
여전히 pending/waiver 0이며 관련 회귀 86건 통과, 전체 4,324건은 수집만 했다.
malformed FTS5 parser 안전성, 남은 CVE 수정/실행 경로, first-party license 정책,
registry pull digest/대상/PSA/RBAC/host 영향이 남아 S1 `NotReadyForApproval`, P1-O3/V1/V2
미수용이다.

2026-09-22 v0.145: [S1 outbox 변경 이미지 로컬 재빌드·재스캔](../../design/nri-s1-outbox-offline-rescan.md)은
잠금 wheelhouse·pcre2 패치로 새 amd64 image를 만들고 독립 Syft 파일 hash 6,108개 및
같은 Grype DB 275 match row/132 ID를 확인했다. 관련 시험 253건 통과, 전체 4,323건은
수집만 했다. Critical10/High63·34 ID 위험 판정, first-party license, registry pull digest,
대상/PSA/RBAC/host 영향이 남아 S1 `NotReadyForApproval`, P1-O3/V1/V2 미수용이다.

2026-09-22 v0.144: [S1 SQLite outbox 입력 경계](../../design/nri-s1-outbox-input-boundary.md)는
기존 파일의 owner/단일 링크·고정 스키마 및 `trusted_schema=OFF`를 NRI socket 전
확인한다. 필수 불변 trigger 누락은 거부하고 과거 archive 스키마는 tail을 보존한다.
합성 변조/재시작 시험과 관련 회귀 56건 통과, 전체 4,323건은 수집만 했다.
이 변경은 FTS5 CVE 수정·전체 reachability 판정이 아니며 고정 이미지 재빌드/재스캔,
남은 CVE/first-party license 결정과 승인된 registry/target·PSA/RBAC·host 영향이 남았다.
S1 `NotReadyForApproval`, P1-O3/V1/V2 미수용이다.

2026-09-22 v0.143: [S1 34개 발동 조건 카탈로그](../../design/nri-s1-cve-prerequisite-catalog.md)는
고정 Grype 원문·공급자 스냅샷에 각 ID의 입력 조건을 누락 없이 연결하고 임의 waiver/문구 변조를
거부한다. 격리 이미지에서 SQLite FTS5 기능 및 glibc/Perl/zlib 설치 버전을 실측했지만 취약
함수 도달성과 버전 충돌 3건은 미해결이다. Python 3.12 백포트 PR도 현재 open이다.
S1 `NotReadyForApproval`, P1-O3/V1/V2 미수용이며 다음은 실제 입력 경로·동일 배포판
수정/완화, 공급자 정정, license 소유자 결정과 승인된 registry/target·권한/host 대조다.

2026-09-22 v0.142: [S1 import-only 라이브러리 실측](../../design/nri-s1-runtime-import-surface.md)은
고정 로컬 amd64 이미지의 canary/identity 모듈 import를 비루트·무네트워크·마운트 없는
일회성 컨테이너에서 각각 실행해 SQLite·libcrypto·zlib 및 TLS libssl 적재를 확인했다.
취약 함수 실행/비노출이나 registry/target 수용은 아니다. 34 CVE의 입력 경로·수정 가능성,
3개 버전 충돌, 제품 license 정책과 승인된 권한/host 영향 검증이 남아 S1
`NotReadyForApproval`, P1-O3/V1/V2 미수용이다.

2026-09-22 v0.141: [S1 공급자 상태·소스 패키지 검토](../../design/nri-s1-vendor-status-review.md)는
고정 원시 자료의 34개 Critical/High ID를 Debian Bookworm 33건·CPython 1건의 공식 상태와
Syft source package metadata에 대조했다. 3개 ID의 추적기 상태/영향 버전 설명 충돌을 미해결로
분리했고 S1 SQLite outbox·TLS 사용 경로를 확인했다. 34개 모두 위험 수용·배포 승인 전이며 네
first-party wheel의 license 정책도 미정이다. 다음은 버전 충돌/실행 경로/같은 배포판 수정·완화
증거와 라이선스 소유자 결정, 그 뒤 승인된 registry/target·PSA/RBAC·host 영향 검증이다.

2026-09-22 v0.140: [S1 취약점 심사 대기열](../../design/nri-s1-vulnerability-review-queue.md)은
고정 private SBOM·Grype report·DB의 해시/owner-only·source identity를 다시 대조해 Critical/High
73행·34 ID를 전부 `pending`으로 정렬했다. Debian exact 72행/Python CPE 1행을 분리하고 네
first-party wheel의 license metadata 공백을 확인했다. 실제 노출·위험 수용은 아직 미판정이며
S1 `NotReadyForApproval`, P1-O3/V1/V2 미수용이다. 다음은 34 ID별 공급자·실행 경로·수정/완화
판정과 license 정책, 승인된 registry/target·PSA/RBAC·host 영향 대조다.

2026-09-22 v0.139: [S1 pcre2 고정 보안 수정·재스캔](../../design/nri-s1-pcre2-offline-remediation.md)은
Debian Bookworm security `.deb`의 서명된 APT 인덱스·공식 SHA256·amd64·버전을 고정해
기존 lock wheelhouse와 네트워크 없이 새 로컬 S1 이미지를 빌드했다. 실제 dpkg 105/Python 15와
Syft 일반 파일/hardlink 6,108개 해시가 일치했다. 같은 Grype DB에서 281→275 match rows,
High 66→63/Medium 99→96이며 pcre2 6건만 제거되고 신규 매칭은 없다. Critical 10/High 63,
Python binary CPE·first-party license, registry pull digest/target·PSA/RBAC·host 영향은 남아 S1
`NotReadyForApproval`, P1-O3/V1/V2 미수용이다. 다음은 남은 취약점/라이선스 triage와 승인된
registry·대상/권한/host 범위의 독립 검증이다.

2026-09-22 v0.138: [독립 Grype 취약점 스캔](../../design/nri-s1-independent-grype-scan.md)은
v0.137 고정 Syft SBOM을 공개 DB v6.1.9(생성 2026-09-22 06:30:41Z)로 비루트·무네트워크
검사하고 DB/보고서 해시·설정·SBOM 패키지 대응을 검증했다. 281 match rows/고유 ID 138,
Critical 10/High 66이며 `libpcre2-8-0=10.42-1`의 수정판이 있는 High 3건과 Python binary CPE
High 1건이 우선 triage다. 스캔은 취약점 수용이나 배포 승인이 아니며, 네 first-party license,
나머지 Critical/High, registry/target/PSA/RBAC·host 영향도 남았다. S1 `NotReadyForApproval`,
P1-O3/V1/V2 미수용이다. 다음은 pcre2 수정판의 잠금 오프라인 빌드·재스캔과 개별 triage,
그 후 승인 범위에 따른 registry/대상 검증이다.

2026-09-22 v0.137: [독립 Syft SBOM 대조](../../design/nri-s1-independent-syft-sbom.md)는
개발 호스트에서 scanner digest를 고정하고 제품 Docker-save를 비루트·무네트워크로 검사했다.
기본값 3,270개 파일 해시의 공백을 확인하고 공식 `all` 설정으로 재검사해 dpkg105·Python15
이름/버전과 일반 파일·hardlink 6,108개 해시를 기존 독립 조회/자체 인벤토리에 모두 대조했다.
이는 완전 OCI/OS 속성·서명·취약점/라이선스 심사나 제품 registry pull digest가 아니다.
네 first-party Python license 항목이 없고 target/PSA/RBAC·host 영향이 남아 S1
`NotReadyForApproval`, P1-O3/V1/V2 미수용이다. 다음은 license 정책·취약점 DB 시점과
승인 registry/대상 pull 및 권한·host 영향이다.

2026-09-22 v0.136: [S1 Docker 평탄화 교차검증](../../design/nri-s1-docker-export-crosscheck.md)은
개발 호스트의 고정 image에서 미시작·네트워크 없는 임시 컨테이너의 export를 v0.135 private 인벤토리와
대조했다. Docker 물질화 6경로를 명시 제외한 내용 6,106개·symlink 843개가 일치했고 임시 자료는
정확한 ID/경로로 정리했다. 자체 parser와 Docker engine의 로컬 교차검증일 뿐 독립 SBOM·registry
pull digest/target 실행이 아니다. PSA/RBAC·host 영향도 남아 S1 `NotReadyForApproval`, P1-O3/V1/V2
미수용이다. 다음은 승인된 registry/독립 scanner와 정확한 권한·host 영향 검증이다.

2026-09-22 v0.135: [S1 최종 명시 파일 인벤토리](../../design/nri-s1-final-file-inventory-contract.md)는
고정 로컬 amd64 이미지의 8 layer hash를 재검증하고 whiteout/교체를 접어 최종 7,791개 엔트리의
경로·일반 파일 해시를 private `/tmp` JSON으로 남겼다. 자체 parser이며 독립 OCI/OS 전체 SBOM,
취약점/라이선스 검토나 registry pull digest는 아니다. 승인된 registry/보존 범위와 독립 scanner,
정확한 PSA·RBAC·host 영향이 남아 S1 `NotReadyForApproval`, P1-O3/V1/V2 미수용이다.

2026-09-22 v0.134: [S1 cluster-scope RBAC 이름 점검](../../design/nri-s1-cluster-rbac-name-review.md)은
지정 `local`의 후보 ClusterRole/Binding 정확한 이름과 두 Namespace를 전후 cluster/node UID·boot·Ready
대조 사이에서 GET했다. 실제 4개 이름 모두 부재지만 CREATE/`bind`/`escalate` 권한·PSA/hostPath 수용이나
다른 workload 안전성은 증명하지 않는다. 자격 mode `0664`, registry pull digest/독립 전체 SBOM,
host socket/journal 영향과 중단 범위가 남아 S1 `NotReadyForApproval`, P1-O3/V1/V2 미수용이다.
다음은 공급망·정확한 권한/PSA·host 영향의 승인 대조 후 별도 범위의 server admission과 canary다.

2026-09-22 v0.133: [현재 소스 S1 오프라인 OCI 빌드](../../design/nri-s1-offline-oci-build-contract.md)는
첫 무네트워크 빌드에서 제3자 wheel 누락을 확인·수정하고 잠긴 SHA256 wheelhouse를 강제했다.
현재 amd64 로컬 image의 config/rootfs·8 layer 바이트와 패키지 inventory를 확인했다. 독립 전체
SBOM/취약점·라이선스 검토, registry pull digest, arm64/대상 노드 실행은 여전히 없다. registry 게시·
cluster/host 변경 없이 S1 `NotReadyForApproval`, P1-O3/V1/V2 미수용을 유지한다. 다음은 승인된
registry와 독립 scanner/target arch 증거, PSA/RBAC·host 영향 범위다.

2026-09-22 v0.132: [S1 Namespace·PSA 경계](../../design/nri-s1-admission-namespace-review.md)는
지정 `local`의 두 S1 Namespace가 실제 GET에서 모두 부재임을 전후 cluster/node UID·boot 재검사와
함께 확인했다. 후보의 hostPath는 Kubernetes Baseline/Restricted와 양립하지 않고 Namespace 후보에는
PSA 정책이 없으므로, 실제 admission/기본 정책이나 새 privileged 범위의 승인이 된 것은 아니다.
임의 PSA 라벨 삽입을 오프라인 reviewer가 거절한다. 공급망 전체 SBOM·pull digest, 정확한 RBAC/권한,
host socket/journal·타 workload 영향은 미완료다. S1 `NotReadyForApproval`, P1-O3/V1/V2 미수용이다.

2026-09-22 v0.131: [지정 S1 대상 GET-only snapshot](../../design/nri-s1-target-identity-contract.md)은
첨부 `local`의 Rancher bootstrap endpoint/CA를 과거 직접 API pin과 구분하고 정확한 두 GET으로
cluster/workstation1 UID 일치·Ready를 확인했다. kubeconfig mode `0664`는 owner-only가 아니다.
자격 주체/CREATE·PSA/RBAC, image pull/전체 SBOM·host socket/journal/타 workload 영향은 미검증이며
실제 dry-run/설치0이다. 이 현재성은 시점 한정이고 S1 `NotReadyForApproval`, P1-O3/V1/V2
미수용이다. 다음은 노출 범위·권한·공급망·host 영향을 검토하고 허용 범위 내 server admission을
별도 확인하는 것이다.

2026-09-22 v0.130: [S1 CREATE intent·응답 내구 저널](../../design/nri-s1-install-journal-contract.md)은
사전 생성 private 디렉터리의 로컬 SQLite에 attempt scope·canonical request/응답·UID·hash head를
보존한다. 응답 유실/재시작은 Unknown으로 두어 같은 CREATE 재전송과 다음 intent를 막고 rollback
reviewer도 실제 소유권/삭제 권한으로 승격하지 않는다. 실제 API POST/host NRI 설치는 0이며 대상
승인 범위·image pull digest/전체 SBOM·PSA/RBAC·서버 admission·타 workload 영향은 미완료다.
S1 `NotReadyForApproval`, P1-O3/V1/V2 미수용을 유지한다.

2026-09-22 v0.129: [S1 server dry-run 단계 포트](../../design/nri-s1-server-dryrun-contract.md)는
GET-only 신원/이름 점검 전후에 cluster-scope 4객체만 `dryRun=All&fieldValidation=Strict`로 검증한다.
로컬 fake API 시험은 완료했으나 실제 서버 요청은 0이고, 새 namespace가 없는 namespaced 6객체는
admission 미검증이다. 현재 create 권한·PSA/RBAC/host 영향·전체 SBOM/pull digest와 UID 내구 기록을
승인 범위에 대조해야 한다. S1 `NotReadyForApproval`, P1-O3/V1/V2 미수용을 유지한다.

2026-09-22 v0.128: [S1 이미지 패키지 inventory](../../design/nri-s1-image-inventory-contract.md)는
현재 로컬 amd64 이미지의 dpkg/Python 설치 목록을 잠긴 컨텍스트·image ID에 대조했다. 이는 전체 OCI/OS
파일 SBOM이나 registry pull digest가 아니다. arm64·실제 target/PSA/RBAC·server dry-run/UID 소유 기록은
여전히 미완료이고 S1 `NotReadyForApproval`이다. 다음은 현재 대상·허용 범위를 대조한 읽기 전용 점검과
독립 scanner/registry·서버 수용 증거다. P1-O3/V1/V2의 반환·fence·정산 수용으로 승격하지 않는다.

2026-09-22 v0.127: [S1 UID rollback 오프라인 검토](../../design/nri-s1-rollback-review-contract.md)는
10객체·등록 scope·manifest와 주장형 CREATE UID를 대조해 역순 UID-precondition DELETE 형식만 만든다.
응답 유실·재시작/교체 UID·2xx/404/409는 정리 완료나 GPU 반환이 아니며 실제 API DELETE는 없다.
내구 설치 원장·현재 UID/자식/CRI/NRI 확인, pullable image/전체 SBOM·실제 target snapshot·server dry-run과
승인 범위 대조는 미완료다. S1 `NotReadyForApproval`, P1-O3/V1/V2 미수용을 유지한다.

2026-09-22 v0.126: [S1 읽기 전용 사전점검](../../design/nri-s1-readonly-preflight-contract.md)은
UID10001 socket/journal/key·로컬 boot와 등록 cluster/node UID/boot·10객체 이름 충돌을 별도 조회한다.
CLI/포트와 fake API·임시 socket 시험은 로컬 완료다. 실제 workstation1/cluster 조회, 다른 workload 영향,
PSA/RBAC·token/소켓 접근, server dry-run, pullable image/전체 SBOM, 생성 UID/rollback은 여전히 미수용이다.
다음은 대상·허용 조회 범위를 현재 승인과 대조한 실제 읽기 전용 snapshot과 공급망·dry-run 증거다.

2026-09-22 v0.125: [S1 비루트 토큰·로컬 image](../../design/nri-s1-image-token-contract.md)는
token reader를 열린 파일 단위로 강화하고 UID10001 후보, lock 기반 wheel/의존성 컨텍스트와 개발 호스트
amd64 로컬 OCI build를 검증했다. registry pull digest·전체 OCI/OS SBOM·현재 kubelet token/host socket/
journal/PSA/RBAC·영향/UID rollback은 미수용이다. 다음은 현재 대상의 읽기 전용 사전점검과 공급망·서버 수용
자료를 고정하고 정확한 승인 범위와 대조하는 일이다. S1 실제 등록이나 P1-O3/V1 완료로 승격하지 않는다.

2026-09-22 v0.124: [S1 단일 시도 실행기·검토 전용 후보](../../design/nri-s1-runnable-candidate-contract.md)는
진입점/인수, `O_EXCL`·fsync 재등록 차단, 10객체 render/review 및 로컬 wheel을 만들었다. 실제 OCI image,
projected token의 owner-only 읽기, socket/journal/PSA·RBAC·영향, 서버 수용과 UID rollback이 없어 여전히
설치 미승인이다. 다음 구현·시험은 이를 정확한 대상에서 read-only 확인하고 승인 범위에 대조한 뒤,
승인된 경우에만 S1 live 원문/head/Gap/재시작 검증이다. 독립 allocation/fence/full release·정산은 P1-O3/V1에 남는다.

2026-09-22 v0.123: [S1 현재 신원·오프라인 후보 검토](../../design/nri-s1-offline-review-contract.md)는 TLS pin·자기 주체/cluster/node/boot 조회와 등록 전 중단, 10객체 후보의 권한/hostPath/digest/GPU0 거절 시험을 추가했다. 새 `kube-system get`·SelfSubjectReview create·SA token/API egress는 기존 S1 RBAC 초안의 추가 영향이다. 실제 이미지·Kubernetes 수용 manifest·socket 권한·Pod Security·UID 기록이 없어 S1 승인/설치는 여전히 미완료다.

2026-09-22 v0.122: [NRI 로컬 canary 사전검사](../../design/nri-canary-preflight-contract.md)는 등록/key/boot/outbox pin과 300초 단일 세션·Gap을 구현했다. 실제 socket dialer·image/manifest·현재 cluster/node UID 조회가 없어 S1 설치는 아직 `NotReadyForApproval`이다. 다음은 독립 UID provider와 배포 artifact의 offline 권한/영향/rollback 검증이며, 기존 CPU 승인으로 plugin 등록하지 않는다.

2026-09-22 v0.121: [NRI 정상 idle 경계](../../design/nri-observer-idle-contract.md)를 로컬 구현·시험했다. 이는 P1-O1/O2의 S0 관측 안정성 보강일 뿐 S1 실제 plugin 등록이나 P1-O3 allocation/fence 수용이 아니다. 다음은 S1 배포 image/manifest·정확한 host socket/journal 권한·현재 UID/boot·영향/rollback을 고정하고 승인 범위와 대조하는 작업이다. 실제 canary와 독립 source/반환 검증 없이는 V1/V2를 완료로 바꾸지 않는다.

## 1. 실행 순서와 완료 판정

| 순서/묶음 | 시작 상태 | 선행 | 완료할 결과 |
| --- | --- | --- | --- |
| P1-O1 관측/authority 연결 결정 | 로컬 완료(v0.94) | v0.93 중앙 경로 | NRI runtime 관측만 선택; allocation/fence와 설치 S1은 미수용 |
| P1-O2 사용자 scope와 내구 원본 연결 | 로컬 완료(v0.94) | O1의 wire/scope 결정 | schema054 source/group pin·기존 raw/hash/head/ACK·API/CLI·현재성 시험 |
| P1-O3 전체 반환·fence·원장 bridge | 부적격 guard 완료/적격 경로 열림 | O1/O2와 실제 source capability | 허용된 증거만 usage/release로 변환·정산; 불충분하면 Unknown |
| P1-V1 CPU 실제 통합 | 실제 API/worker 두 프로그램·rank 장애 부분 재검증(v0.120), 독립 source/정산 미수용 | O2/O3·새 범위 배포 검토 | 원시 자료→API→원장/Credit·장애/회수·정리 실측 |
| P1-V2 GPU 사용자 추론 | 미실행 | V1·GPU/엔진/현재 건강 | 양 rank 모델 결과·시간·장애·독립 반환·Credit 실측 |
| P2-R1 engine registry | 로컬 완료(v0.95) | 현재 placement/backend 구조 | schema055 불변 등록·현재 승인/세대 pin·철회/API·CLI·경합 시험 |
| P2-R2 실행 범위 provisioning | 로컬 완료(v0.96), live 권한 미수용 | R1 및 current scope 계약 | schema056 plan/apply/reconcile/delete·내구 UID·응답 유실/부분 실패 복구 |
| P2-A1 초기 구성·사용자 등록 | 로컬 완료(v0.97) | 현재 identity·quota·Credit | schema057 DB-owner offline 원자 bootstrap·receipt/audit·replay/rollback |
| P2-A2 CLI 인증 수명 | 로컬 완료(v0.98), 실제 IdP 미수용 | OIDC core·provider 독립 port | helper-owned refresh·원자 access-token cache·logout·loopback CLI |
| P2-D1 설치/운영 프로세스 | disposable dump 복원·LSN 고정 WAL 재생까지 로컬 부분 완료(v0.119), 실제 host/DB 운영 미수용 | R2/A1/A2와 실제 DB/TLS | process별 격리·내구 install/rollback/recovery와 실제 service/journal/backup/restore 수용 |
| P3-D0 지원 규모/시간 결정 | compiler 부분 완료(v0.103), 실제 입력 미확정 | P1 성능/시간 자료 | 첫 배포판의 구체 지원 범위와 시험 예산 확정 |
| P3-V1 통합/장애/부하 | 미수용 | P2/D0 | 같은 배포에서 사용자 전체 여정·부하/기한/장애 |
| P3-V2 upgrade/backup/restore | disposable dump·LSN 복구점 로컬 검증(v0.119), 운영 독립 복원/활성화 미수용 | D1·상태/외부 epoch 계약 | 과거 실행/자격 부활 없는 복원·원장 대조 |
| P3-RC release candidate | 전체 로컬 회귀 4,053/4,053 통과, RC 미완료 | 모든 필수 gate | 배포 artifact·운영/복구 실제 수용·알려진 제한·최종 회귀 |

작업량을 늘리는 방법은 한 줄씩 구현을 승인받는 대신 연결된 계약·코드·부정 시험·증거를 한 묶음으로 끝내는 것이다.
예: O1/O2 로컬 연결을 한 묶음, O3/V1의 배포 가능한 결과를 다음 묶음. 실패한 검증을 생략하여 단위를 키우지 않는다.
P1에 외부 설치 blocker가 있으면 O2의 로컬 부분과 P2의 독립 작업을 진행할 수 있다. P1을 통과했다고 표시하면 안 된다.

2026-09-22 [전체 로컬 회귀](../../evidence/local-full-regression-2026-09-22.json)는 4개 비중복 파일 샤드에서
4,053개를 모두 실행·통과한 자료다. 실제 동일 배포 사용자 여정, 독립 반환/fence, managed DB/host 복원,
지원 범위 확정이 빠져 P3-V1/V2/RC 완료 판정을 바꾸지 않는다.

2026-09-22 [실제 CPU worker 경로](../../evidence/pilot-serving-worker-control-live-2026-09-22.json)는 최신
control TLS 설정에서 종료되던 worker를 복구하고, 새 GPU 0 두 scope의 sum/squares·rank-1 장애 여정을
확인했다. 첫 실패 scope까지 UID 정리됐으나 독립 allocation/fence·회계 source는 없어 P1-O3/V1 완료는 아니다.

2026-09-22 [로컬 물리 WAL 검증](../../evidence/pilot-local-wal-recovery-2026-09-22.json)은 자체 생성한
새 `/tmp` PostgreSQL에서 base backup 이후 marker를 WAL로 재생하고 기존 DB·원장·Credit audit와
대조한다. 실제 provider backup·off-host custody·운영 RPO/RTO 또는 현재 allocation/fence 수용은 아니다.
다음 미완료 티켓은 P1-V1/V2 실제 source/serving 통합과 P2-D1/P3-V2의 대상이 식별된 격리 pilot 복원이다.
후속 [LSN 복구점 검증](../../evidence/pilot-local-wal-recovery-point-2026-09-22.json)은 snapshot 뒤 변경을
제외하고 recovery 종료/승격 및 재시작을 확인한다. 단일 writer fixture 증거로만 유지하며 managed DB·외부
artifact 같은 시점 수용으로 승격하지 않는다.

## 2. P1-O1 — 실제 관측/authority 선택

### 해결할 문제

현재 usage/release 중앙 API와 원장은 있으나, user LWS의 실제 독립 source가 승인된 allocation 경계와
전체 반환/fence를 입증하는 연결은 없다. `allocation_lifecycle.PROFILE_CAPS`의 live NRI는 OBSERVE만 허용한다.
CRI/PodResources/NRI 자료를 조합했다는 이유만으로 ALLOCATE/FENCE/RELEASE를 만들면 안 된다.

### 반드시 먼저 읽을 코드/설계

- agent의 node_runtime, node_journal, device_collector, device_checkpoint_collector, callback_inbox,
  nri_observer, observation_outbox. [지도](03-code-map.md)에서 이동한다.
- evidence의 allocation_lifecycle, boundary_events 및 serving usage/release 서명.
- [실제 source 조사](../../design/allocation-source-review.md), [설치 영향](../../design/allocation-source-install-review.md),
  [allocation v2](../../design/allocation-lifecycle-v2-design.md), [NRI wire](../../design/nri-observer-protocol-contract.md),
  [중앙 ingest](../../design/observation-ingest-contract.md), [현재 사용자 정산](../../design/user-serving-metering.md).
- 기존 고정 trial serving provider/witness는 user-lws에 자동 상속하지 않는다. 서로 다른 신뢰 승인이다.

### 결정 산출물

각 source별로 다음 행렬을 작성한다. 현재 관측이 필요한 값은 Unknown으로 두고 읽기 전용 조사로 확인한다.

| 질문 | 결정에 필요한 내용 |
| --- | --- |
| source 신원 | 실행 주체·source ID/epoch/revision·공개키·build digest·cluster/node UID·boot |
| 입력 wire | 실제 RPC/event 종류·timestamp 의미·sequence/replay/Gap·raw 크기/보존 |
| 증명 가능한 사실 | runtime 생성/시작/종료, GPU 장치 현재 매핑, allocation 경계 중 무엇인가 |
| 증명 불가능한 사실 | 단절 중 할당, kubelet 예약 전후, 다른 container generation, 미래 재시작, host GPU 접근 |
| 권한·배포 영향 | SA/RBAC·socket/host mount·daemon/sidecar 여부·다른 Pod 영향·rollback |
| 중앙 연결 | 기존 observation source/session/receipt와 user group 연결, 반환 승인자 독립성 |
| 통과 시험 | 같은 실제 UID/boot에서 실행 전/중/후·Gap·재기동·API/노드 단절의 기대 결과 |

**기본 방향:** 기존 observation을 내구·현재성 자료로 재사용하고 별도 authority/fence가 필요한 부분을 명시한다.
현 source로 full contract를 충족할 수 없으면 두 가지를 구분한다.

1. 관측/진단 경로는 구현·배포할 수 있지만 정산 eligibility는 false로 유지한다.
2. 청구 기준을 GPU allocation에서 container runtime 시간으로 바꾸거나, 전역 장치/노드 fence 방식으로 바꾸는 것은
   별도 제품/운영 의미 변경이다. 비용 절감을 이유로 구현자가 조용히 바꾸지 않는다. 근거·영향·대안을 검토한다.

설치가 필요한 경우 exact image/digest·생성 자원·권한·노드 영향·정리 계획을 먼저 작성한다.
기존 Volcano/LWS 설치 승인을 새 host-level observer 설치 승인으로 확대 해석하지 않는다.
반대로 현재 승인된 CPU 범위의 read-only 조사/로컬 구현을 새 승인 대기 때문에 중단할 필요도 없다.

### O1 종료 조건

구현할 source/port/wire와 증거 범위가 하나의 문서로 고정되고, 불가능한 주장과 외부 의존성이 명시되어야 한다.
O1 문서가 끝났다는 이유로 P1 전체를 완료하지 않는다. 조사만 반복하지 말고 O2의 구현 가능한 범위를 곧바로 진행한다.

**v0.94 결과:** [결정 문서](../../design/user-serving-observation-links.md)에서 NRI 0.11 allowlist projection을
`runtime_events` 관측 source로만 고정했다. CRI/PodResources/checkpoint는 보조이며 fixture는 합성이다.
allocation/release/fence/정산 capability는 추가하지 않았다. 새 host 설치는 없고 S1은 계속 NotReadyForApproval이다.

## 3. P1-O2 — group/source 연결과 내구 원문 수집

**v0.275 현재 증분:** [실제 원본 ACK/재시작](../../design/observation-node-relay-actual-v0275.md)을 완료했다.
원본16·ACK/witness16, 첫 전달16/제출0·두 번째 전달/제출0·같은 SHA, CAS/known UID 정리5와 최종 readback을
수용했다. Gap과 중앙 회계/Unknown은 유지한다. **남은 O2는 실제 사용자 LWS 전체 신원·철회/epoch/currentness**다.
종료된 진단 source의 archive/readback 성공을 연속성·fence·정산 권한으로 바꾸지 않는다.

**v0.270 이력:** [관리 capture 범위](../../design/observation-capture-check-v0270.md)의 기존 receipt/journal과
relay 등록·계획 종료/head·현재3 identity/source Pod 범위를 수용했다. 이는 관리된 API 범위뿐이며 호스트 전체
writer 부재·쓰기 승인·fence 증거가 아니다. fresh 원본 guard와 source/managed 범위 재검사 뒤, 구체 범위 응답에 따라
공식 lifecycle의 node ACK/witness/재시작/UID 정리와 사용자 LWS 전체 현재성으로 이어간다.

**v0.269 이력:** [공식 source 사전 확인](../../design/observation-source-check-v0269.md)을 구현하고 실제 현재
등록/head·receipt/archive16을 조회했다. node ACK/재시작·writer 범위·사용자 LWS 전체 현재성은 미수용이며 읽기
snapshot은 적용 권한이 아니다. 구체 범위 응답 후 fresh writer/원본·공식 lifecycle 실제 수용으로 이어간다.

**v0.268 이력:** [공식 lifecycle CLI](../../design/observation-relay-lifecycle-v0268.md)의 내구 intent/UID·현재
권한·CAS·report/SHA와 정리를 로컬 구현/시험했다. 새 host/source 전달 범위 응답 후 actual node ACK/재시작/정리와
사용자 LWS 전체 현재성을 수용해야 한다. 다음 v0.267의 lifecycle 미구현 표시는 그 당시 이력이다.

**v0.267 이력:** [node 원본 ACK 재개](../../design/observation-node-relay-v0267.md)의 guard/계획과
로컬 실패·경쟁·재시작을 구현했다. 실제 대상의 read-only 확인과 private 준비만이며 node ACK 쓰기/자격 전달·
lifecycle 내구 intent/UID 정리·실제 사용자 LWS 전체 현재성은 미수용이다. 중앙 archive/same-PVC 재시작은
v0.266에서 완료돼 반복하지 않는다. 아래 초기 제안과 v0.94 로컬 결과를 최신 실제 완료 범위로 해석하지 않는다.

### 제안 데이터 모델

기존 source/session/receipt를 우선 재사용한다. 추가 연결이 필요하면 예를 들어 `ServingObservationLink`를 도입한다.
이는 제안 이름이다. 단순히 serving_meter_sources에 private key나 raw node 권한을 넣지 않는다.

- 불변 scope: tenant/project/deployment/group/workload/attempt, cluster/namespace/LWS UID,
  manifest/context hash, rank별 node UID/boot, source ID/epoch/revision/build/capability, validity.
- 원문 증거 reference: 허용된 보존 store key, canonical digest, byte size, schema/domain,
  first/last sequence·previous hash/head, received_at/observed_at, retention/조사 hold.
- 현재 신뢰 projection: active/revoked/expired, contiguous head, Gap/uncertain/boot change 이유.
- 승인 변경: 새 세대 또는 불변 history. 과거 source를 새 키로 덮어쓰거나 동일 report hash를 다른 group에 재사용하지 않는다.

‘raw’의 의미는 실제 보존한 bytes/허용 projection을 명시한다. 민감한 환경·mount·command 원문을
무제한 저장하는 뜻이 아니다. 이미 redaction한 자료를 full raw wire 보존으로 표시하지 않는다.

### 처리 알고리즘

1. group의 immutable context를 읽고 source/current scope와 고정한다.
2. 관측기는 현재 node/boot/source 권한으로 제한된 입력을 받아 로컬 durable journal에 저장한다.
3. 저장 후 envelope를 발행한다. ACK 유실은 같은 envelope/hash 재전송으로 해결한다.
4. 중앙은 현재 source·revision·서명 domain·scope·크기·sequence/hash를 검사한다.
5. 원문 참조·receipt·contiguous head·감사를 한 transaction에 저장한다.
6. 동일 sequence+동일 body는 receipt replay, 동일 sequence+다른 body는 conflict/격리다.
7. Gap/boot 교체/철회/rollback에는 기존 interval을 닫거나 새 usage를 만들지 않는다.
8. 현재성을 잃은 source의 늦은 자료는 승인된 조사 경로에서 보존할 수 있지만 실행/정산 권한을 복구하지 않는다.

### 수정 지점과 시험

주 지점은 `observation_outbox`, 중앙 `observations` repository/application/transport, serving 연결 repository/port다.
기존 producer가 새 group scope를 안전하게 표현할 수 없다면 wire version을 추가하고 이전 schema를 유지한다.
API/client/CLI에는 source link 조회·현재 head/Gap·안전한 증거 export를 제공하되 private key를 반환하지 않는다.

필수 시험:

- local 저장 전 crash / 저장 후 ACK 전 crash / 중앙 commit 후 ACK 유실 / agent 재생성.
- same sequence 20동시 재전송 시1receipt·1head 전진; 다른 bytes면 conflict.
- 중앙보다 오래된 로컬 snapshot, raw가 없는 hash, source key/epoch/boot 교체, 타 tenant/group replay.
- source 철회 뒤 upload/replay, valid cache 이후 만료, oversized JSON/frame·민감 필드 처리.
- 모든 위 경우에서 **이 단계만으로 usage/ledger/Credit/hold를 변경하지 않음**.

완료 증거는 로컬 source journal과 새 PostgreSQL의 head/receipt 대조다. 실제 callback을 받았는지는 별도로 적는다.

**v0.94 결과:** schema054의 불변 link/revocation, API/Python/CLI와 currentness 재검사를 구현했다.
기존 SQLite outbox와 중앙 batch/receipt/head/archive를 재사용하며 source epoch/revision/boot, group/rank/node,
LWS/Pod/container, session/sequence/hash를 pin한다. 동일 link 20동시 replay, Gap/stale/철회/교체/타 scope,
ACK 유실·agent 재생성 회귀와 회계 테이블 불변을 새 `/tmp` PostgreSQL에서 검증했다.
합성 NRI projection이며 실제 callback은 0이다. P1-O3/V1/V2 완료로 계산하지 않는다.

## 4. P1-O3 — 정산용 증거 bridge와 독립 반환

### 계약 결정

관측 보고와 회계 보고 사이에 순수 projector/validator를 둔다. 제안 port:
`project_usage(scope, source_snapshot, retained_records, accepted_previous)` 및
`verify_release(challenge, current_sources, retained_release_records)`.
함수명은 확정 전 제안이며 구현에서 기존 계약과 맞춰 조정한다.

출력은 두 경우로 구분한다.

- Eligible: 정확한 allocation identity/resources/start/end와 참조한 원문 hash/head를 반환한다.
- Ineligible/Unknown: reason code·누락 source/rank/기간을 반환하고 **보고를 만들지 않는다**.

외부 자료 부재를 report ended_at=now로 바꾸지 않는다. process stop/Pod404/서명 hash만 있는 자료를
allocation release로 바꾸지 않는다. 변환한 보고와 raw provenance를 영구적으로 연결해 재검토 가능하게 한다.

### v1과 다세대의 경계

현재 serving-usage v1은 최대2rank·rank별 한 Pod/container identity다. health에서 교체 Pod를 관측하면
전체 graph가2개를 초과하여 기존 자동 정산은 거절한다. 이 제한을 풀려면 `len(graph)==2`만 지우면 안 된다.

다세대가 P1 수용에 필수라면 별도 v2 설계가 필요하다: logical rank, allocation ID, runtime generation,
동시에 살아 있는 할당, 이전 세대 종료 증거, 모든 generation 열거, 가격/원장 고유 키, latest snapshot/replay,
legacy v1 read/verify 호환. 지원하지 않는 동안은 Unknown과 조사 경로를 유지한다.

### 반환 승인 불변 조건

- current source/observer/requester/reviewer와 권한 분리를 기존 metering service에서 재검사한다.
- challenge 이후 새로운 보고·graph·source revision이 생기면 이전 challenge를 승인하지 않는다.
- allocation/process 부재와 future launch fence는 별도 사실이다. controller 재생성·container 재시작·노드 복귀를 포함해 검증한다.
- fence가 source와 같은 프로세스의 자체 선언이면 독립성이 성립하는지 검토한다. 프로세스 이름을 둘로 나눈 것만으로 독립성을 주장하지 않는다.
- 승인 후 원장·Credit·quota·상태/감사 변경은 하나의 UoW다. 중간 failure 때 일부 반환하지 않는다.
- source가 없어 과거 Unknown을 증명할 수 없다면 이번 adapter가 소급 정산하지 않는다.

필수 시험: rank 일부 누락, container generation 누락, 잘못된 device/boot/Pod/context, source downgrade,
단절 기간, 늦은 closed report, 월 경계, 과도 사용, 중복 approve, 승인 중 source 철회,
audit failure, API/worker 재생성, grant 만료 뒤 여전히 동작하는 runtime.

O3의 로컬 완료와 live authority/fence 수용은 다른 gate다. 합성 fixture 통과를 V1/V2 완료로 계산하지 않는다.

**v0.94 진행:** runtime-only link를 읽는 순수 assessment와 API/Python/CLI를 추가했다. 빠진 rank/currentness 및
allocation/fence/deadline/release/publish capability를 reason code로 반환하며 usage/release projection은 null이다.
이 조회는 회계 테이블에 쓰지 않는다. 적격 source port·원문 validator·기존 metering 전달과 live 수용은 여전히 열려 있다.

## 5. P1-V1/V2 — 실제 CPU/GPU 수용

### V1 CPU

기존 `validate_serving_composition_live.py`의 제품 API/worker/frontend·두 rank TLS 흐름을 기반으로 한다.
기존 scope/DB를 재개하지 않고 새 이름/UID·새 DB·새 source/key를 사용한다.
추가 observer/권한은 O1 검토서에 근거하며, 실행 프로그램의 출력만 읽어 독립 반환이라고 표현하지 않는다.

정상/각 rank 장애/worker 재기동/관측 응답 유실 시나리오마다 다음을 하나의 실행 ID로 묶는다.

1. 배포/placement/route/backend/gateway/compiled bundle digest와 current UID.
2. 한 번 요청한 사용자의 실제 결과와 양 rank 참여.
3. 원시 allocation/runtime/fence/전체 반환 자료와 해당 source/head.
4. 중앙 report sequence/context·원장 정수 수량·price snapshot·Credit postings/hold.
5. 종료/정리한 자원의 UID·404, 자격의401, 기존 controller/webhook 보존.

음성 사례는 예상 Unknown/차단을 성공 기준으로 삼는다. 가짜 ended_at로 정상 종료 수치만 맞추지 않는다.

### V2 GPU

사용자 image/argv를 받는 경로로 작은 검증 모델을 선택한다. 엔진의 공식 버전/두 아키텍처 이미지 digest·
TITAN RTX/GB10 호환성·CPU/GPU memory·모델 파일 크기·필요 network를 현재 확인한 뒤 계획을 고정한다.
이 문서의 과거 GPU/driver 정보를 최신 호환성 증거로 쓰지 않는다. 필요하면 공식 upstream 문서를 조사하고 출처/날짜를 보존한다.

정확한 GPU 수·rank 수·실행시간·반복 수·이미지 pull/스토리지·네트워크·정리 범위를 먼저 산정한다.
일반 사용자의 실행 요구가 특정 모델 하나로 고정되는 것은 아니다. 검증 모델은 지원 adapter 계약의 실측 예제다.

수용 조건: 실제 두 노드 GPU 계산/모델 분할 참여, 독립 결과 기준과 대조, 사용자 API 인증/격리,
drain/중지·기한·rank failure·source Gap, 동일한 원장/Credit 대조, 미사용 보류 반환, 안전한 Unknown,
소유 UID 정리 및 타 작업 영향 없음. V2가 성공해도 미시험 모델/장시간 규모까지 일반화하지 않는다.

## 6. P2-R1 — engine profile의 내구 registry

**v0.95 로컬 완료:** [확정 계약](../../design/serving-engine-profile-registry.md)과
[검증 JSON](../../evidence/serving-engine-profile-registry-2026-09-21.json)을 따른다. 아래 “현재 문제/후속 설계
제안”은 착수 전 기록이며 구현 상태로 반복하지 않는다. 실제 클러스터 engine/GPU 수용은 P1-V2에 남는다.

### 현재 문제

placement registry는 DB에 있으나 engine 설정은 private file catalog를 사용하며 실제 v0.90/91 시험에서는
설정 추가 뒤 프로세스를 재시작했다. backend registration은 현재 group에 대한 호출 승인이므로
재사용 가능한 engine profile registry와 동일한 개념이 아니다.

### 후속 설계 제안

- 불변 profile ID + generation, tenant/scope, protocol contract, 승인자/승인 revision, config hash, validity/revocation.
- 공개 필드와 private transport를 분리한다. CA/IP/path·namespace/service reference·Secret reference 등은
  운영자 설정으로 해석하고 API에 private key/token/임의 사용자 URL을 보관하지 않는다.
- 현재 group의 backend가 어떤 profile generation/config hash·양 rank witness를 사용했는지 고정한다.
- profile 게시만으로 실행/호출하지 않는다. 현재 group/route와 별도 backend 승인을 적용한다.
- cache가 있다면 만료/갱신/철회 범위를 명시한다. stale cache가 새 호출을 허용하지 않도록 issue/result transaction에서 재검사한다.
- 기존 private catalog UUID가 registry에 한 번 등록된 뒤에는 철회/만료 시 private fallback을 하지 않는다.
- 갱신은 실행 deadline/hold를 연장하지 않는다. 기존 group에 변경을 적용할지 새 backend 승인이 필요한지 명시한다.

새 API 후보는 운영자 engine profile list/publish/history/revoke이며 이름은 현재 serving_placements와 일관되게 검토한다.
`UserServingCatalog.engine`, `UserBackendService`, `UserInvocationService`와 기존 backend repository를 우선 수정한다.

시험: API 재시작 없이 등록→backend 승인→invoke, 두 generation 경쟁 CAS, 승인자 철회·scope mismatch,
profile 갱신 중 invoke·결과 Withheld, 만료/과거 key replay·private fallback 차단, backend pin 보존.

## 7. P2-R2 — scope 자동 준비와 회수

**v0.96 로컬 완료:** [확정 계약](../../design/serving-scope-provisioning.md)과
[검증 JSON](../../evidence/serving-scope-provisioning-2026-09-21.json)을 따른다. 아래 내용은 구현 계약으로
반영됐지만 실제 cluster-scoped provisioner 권한/CNI 적용은 아직 수용하지 않았다. 이를 로컬 합성 시험 성공과
혼동하지 않는다.

현재 live harness의 scope 생성은 시험 코드다. 그대로 운영 API의 권한으로 실행하지 않는다.
제품 provisioning은 계획 생성과 실제 변경을 나누고 모든 소유권을 내구화한다.

제안 operation model: Planned → Applying → Ready 또는 Failed/Unknown → Deleting → Absent.
각 객체에 logical key, exact API path, desired spec digest, 생성 시도, observed UID, 승인 scope,
생성/변경/삭제 결과·미확정 이유를 저장한다. 이름 prefix만으로 소유권을 판단하지 않는다.

- 먼저 dry plan에서 생성 자원·권한·CPU/GPU/저장·network·TTL·cleanup을 보여 준다.
- POST 응답 유실은 UID/spec/owner 대조로 조사한다. 다른 객체 adoption/삭제 금지.
- 일부만 생성되면 요청한 scope의 소유 객체만 정리하고 불확실한 자원은 Unknown으로 남긴다.
- 필요한 namespace/SA/Role/Binding/Queue/NetworkPolicy/Secret reference/endpoint 구성을 least privilege로 고정한다.
- 기존 사용자의 PVC/PV/Secret과 제품이 소유한 bootstrap 객체를 구분한다. 사용자 데이터는 scope cleanup에 포함하지 않는다.
- 두 요청이 같은 scope를 준비할 때 DB unique/CAS와 deterministic logical key로 중복을 막는다.

시험: 생성 각 단계 실패/응답 유실, API/worker 재시작, 이름 충돌/다른 UID, Delete 응답 유실,
실행 중 profile 철회, 만료 정리, owner graph 변경, 기존 controller/webhook 불변.
완료: 운영자 명령으로 재현 가능하며 private 파일/DB 수작업·harness monkeypatch가 필요 없어야 한다.

## 8. P2-A1/A2 — 운영 초기화·사용자 인증

### A1 provisioning

`bootstrap.seed`의 ALICE/BOB/test token은 fixture다. 운영 초기 구성은 별도 명령/서비스로 만든다.
DB 소유자의 offline bootstrap 또는 일회성 보호된 절차 중 하나를 명시적으로 채택한다.
임의 HTTP 요청이 최초 admin이 되는 방식은 금지한다.

필요 데이터: tenant/admin·project/team·membership·pool/physical quota bucket·Credit 가격/지갑/기간/
예산/초기 지급·user-workload policy·agent/runtime registration·외부 identity mapping.
UUID 상수를 여러 tenant에 재사용하지 않는다. 원자성/중간 재개·동일 입력 반복·감사·완료 표식을 설계한다.
기존 tenant가 있으면 overwrite하지 않는다. admin token/private key를 stdout/log에 자동 출력하지 않는다.

### A2 CLI auth

현재는 access token 파일로 API를 쓸 수 있다. 제공자는 미정이다. provider 독립 credential interface를 먼저 정하고
시험 issuer/loopback으로 검증한다. device flow/PKCE/외부 credential helper 중 실제 공급자에 맞는 adapter는 후속이다.
refresh token을 플랫폼 API에 보내지 않는다. private credential 저장·원자 갱신·expiry·동시 CLI·logout·재인증 오류를 다룬다.
OIDC core의 RS256/access-token typ/issuer/audience/JWKS 제한을 공급자 편의 때문에 조용히 약화하지 않는다.

시험: 빈 DB bootstrap·동시 bootstrap·재실행·타 tenant 격리·부분 실패 rollback,
계정 disable/membership 철회가 replay에도 적용, 위조 IdP admin claim 무시,
만료/refresh 실패·JWKS outage·credential file 권한·동시 사용자 context 분리·비밀 로그 유출0.
실제 SSO issuer/audience가 없으면 해당 live gate만 미확인으로 남기고 나머지 개발은 진행한다.

**v0.97 A1 결과:** [운영 초기 구성 계약](../../design/operating-bootstrap.md)에서 DB-owner offline
`gpu-platform-bootstrap plan|apply`를 구현했다. schema057 완료 receipt와 단일 audit를 기존 tenant/identity/quota,
Credit 가격·계정·기간·예산·grant/posting·enforcement, user policy, agent route와 같은 트랜잭션에서 만든다.
같은 입력은 기존 receipt를 반환하고 기존 tenant/변경 입력은 거부한다. 로컬 fixture seed를 재사용하지 않으며
principal local token·private key를 만들거나 출력하지 않는다. 새 `/tmp` PostgreSQL의 경합/재실행/두 tenant/
다섯 단계 rollback 후 재시작과 CLI 비밀 비출력을 검증했다. 실제 IdP credential 획득·refresh/logout은 A2,
운영 DB TLS/migration/process 배치는 D1이며 실제 agent/cluster readiness나 allocation authority 수용은 아니다.

**v0.98 A2 결과:** [CLI credential 수명 계약](../../design/cli-credential-lifecycle.md)에서 공급자별 인증과
refresh credential을 외부 helper에 두고 CLI가 access token만 받는 strict JSON port를 구현했다. owner-private
context/cache/lock과 helper hash를 고정하고, cache fsync+rename, 동시 refresh 단일화, expiry/refresh 실패 차단,
local-first logout, context 분리, stderr/token 비출력을 시험했다. 시험 issuer 서명 token으로 loopback 제품 API의
login→whoami→IdP admin claim 무시→DB disable 즉시 반영→logout을 실제 CLI subprocess에서 확인했다. 서버의
RS256/access-token typ/issuer/audience/JWKS/current DB 권한 검증은 약화하지 않았다. 실제 IdP/helper와 공급자
logout/revocation은 미수용이며 P2-D1 설치 여정이 다음 티켓이다.

## 9. P2-D1 — 설치 가능한 배포 구성

현재 `entrypoints.main.build`는 `profile=local`만 허용한다. 이 조건문을 지우는 것만으로 운영 모드를 만들지 않는다.
설정/신원/권한/실제 transport/DB TLS/epoch·키 lifecycle이 갖춰진 별도 pilot 배포 계약이 필요하다.

필수 산출물:

- immutable image/package digest·Python version·amd64/arm64 build 검증과 외부 controller version pin.
- API, 공통 worker, user-serving-worker, agent, report/observer의 프로세스 배치와 각각의 자격.
- 명시 DB 연결·TLS/CA·credentials/Secret reference·pool/timeout·migration 실행 주체.
- liveness/readiness의 의미: HTTP process 생존과 DB/필수 source/실행 가능성을 구별.
- API/worker 중지→migration→재기동의 호환 전략, downgrade 금지 조건.
- 로그 redaction·감사/증거 저장 경로·retention·disk full 동작.
- installation plan/검토/apply·health·rollback/uninstall; 사용자 데이터 삭제와 분리.

실제 CPU harness의 개발 호스트 PostgreSQL 앞 SSLRequest TLS terminator는 시험 구성이다.
그 구성을 그대로 운영 DB/TLS/HA 수용이라고 표시하지 않는다. 운영 DB 공급/백업 책임·인증서 신뢰 체계를 확정한다.

**v0.99 D1 core 결과:** [pilot 배포 core 계약](../../design/pilot-deployment-core.md)에서 local fixture와
strict pilot profile을 분리했다. 7-wheel release/Python/architecture와 controller version, API TLS, 동일
verify-full DB endpoint의 migration/API/세 worker별 private credential·비권한 principal을 pin한다. 명시
`migrate`만 schema를 적용하고 runtime grant·exact checksum을 확인하며, 기존 A1 bootstrap이 같은 pilot config의
DB-owner credential을 쓸 수 있다. pilot worker는 unbound 실행을 fake runtime으로 처리하지 않는다. 시험 TLS와
새 `/tmp` PostgreSQL SCRAM으로 `migrate→bootstrap→check`를 검증했지만 이는 운영 DB나 실제 service/cluster
설치가 아니다. process별 DB 권한 세분화, service/image 배치, 전체 private adapter preflight, log/backup,
restart/rollback/uninstall과 실제 DB/controller 대조가 남아 있어 D1 전체 완료로 표시하지 않는다.

**v0.100 D1 service bundle 결과:** [private adapter·service bundle 계약](../../design/pilot-service-bundle.md)에서
runtime process가 자기 DSN 하나와 필요한 adapter만 읽도록 분리했다. catalog/scope/access 계열 private file을 실제
사전검증하고, config/release/executable/unit hash를 고정한 systemd staging bundle4개를 원자 생성·검증·제한 제거한다.
생성 경합, 변조, 반복 preflight, systemd 정적 검증과 기존 API/worker 회귀를 로컬에서 통과했다. 실제 systemd
daemon에는 적용하지 않았고 단일 OS service user, journal retention/disk-full, DB/archive backup, managed restore,
gateway/access 운영 수용과 live cluster 대조가 남아 있어 P2-D1 전체 완료는 아니다.

**v0.101 D1 install root 결과:** [내구 install-root 계약](../../design/pilot-install-root.md)에서 검증된 bundle을
owner-private exact root에 불변 설치하고 SHA hash-chain event, operation replay/conflict, expected-current CAS,
rollback과 inactive-only remove를 구현했다. intent/copy/delete 중단 뒤 재시작 복구와 8동시 활성화 성공1회,
변조/기존 경로/active remove 차단을 로컬 시험했다. active SHA는 systemd 상태가 아닌 선택 영수증이며 실제
service account, daemon reload/enable/start/health/rollback, journal/backup과 live adapter 수용은 남는다.

**v0.102 D1 account bundle 결과:** [process별 service-account·credential bundle 계약](../../design/pilot-service-account-bundle.md)에서
네 runtime user와 systemd `LoadCredential` ID, process별 config/adapter projection을 bundle v2로 고정했다. raw secret은
artifact/unit/CLI 응답에 복사하지 않고 private source manifest의 path/hash로 검증한다. 기존 install root는 v1/v2 exact
file set과 부분-copy/delete 재시작을 처리한다. 실제 account/UID/GID와 `/etc/credstore` materialize, daemon/service health,
공유 observation archive ownership/backup은 미수용이며 모든 결과는 `accounts_resolved=false`다.

**v0.111 D1 host materialization 결과:** [pilot host materialization 계약](../../design/pilot-host-materialization.md)에서
검증된 v2 bundle을 격리 target의 실제 passwd/group 원문에 대조하고 unit4개0644·source credential0600을 원자 적용한다.
deployment/account/file SHA·mode를 내구 intent/receipt/event에 고정하고 `--execute`/real-root EUID/CAS/operation replay,
8동시 writer1회, intent·부분 copy·files·receipt 중단 복구와 reviewed bundle rollback을 구현했다. 변조·account drift·
unmanaged collision은 fail closed한다. 이번 실행은 개발 host의 실제 `/`, account, `/etc/credstore`, systemd bus를 변경하지
않았고 service-manager contact/start/health는 계속 false다. 승인된 pilot host에서 account 생성·credential owner/access,
daemon-reload/enable/start, process별 격리·health/log/restart/rollback과 backup을 실제 수용해야 P2-D1을 완료할 수 있다.

**v0.112 D1 service reconcile 결과:** [pilot service reconcile 계약](../../design/pilot-service-reconcile.md)에서
v0.111 current receipt를 같은 lock 아래 재검사하고 역순 stop→daemon-reload→순차 enable/start→fragment/process-health
검증을 내구 intent/event/receipt에 연결했다. 성공/실패 양쪽 중단 복구, safe-stop·first-install disable, current=null 실패
표시, previous healthy를 이용한 명시적 reviewed rollback, CAS/replay/8동시 writer를 구현했다. real adapter는 `/`·root·
trusted systemctl만 허용하지만 이번 시험은 격리 fake manager이며 실제 daemon 접촉0이다. 승인된 host에서 account/
credential 접근 격리, API live/ready, worker restart recovery, journal redaction/retention/disk-full과 real rollback을 검증하고
managed DB/archive backup 책임을 정해야 P2-D1 전체를 완료할 수 있다.

**v0.113 D1 API health acceptance 결과:** [pilot API health 계약](../../design/pilot-api-health-acceptance.md)에서
host receipt에 source config SHA를 보존하고 current materialization/service receipt와 pinned TLS listener를 한 CAS에
결합했다. TLS1.2+·request 전 exact leaf pin·bounded HTTP/JSON으로 live/ready를 검사하며 intent/event/success/failure
receipt, 중단 복구, 8동시 writer와 stale service/config 거부를 구현했다. 실제 localhost TLS adapter까지 시험했지만
실제 pilot host의 systemd 뒤 제품 API 수용은 아니다. readiness는 DB exact-schema endpoint까지일 뿐 cluster/GPU 물리
반환·fence·회계/Unknown 권한이 아니다. 실제 credential 격리·worker restart/rollback, journal redaction/retention/
disk-full과 managed DB/archive backup 책임은 여전히 남는다.

**v0.114 D1 journal 정책·증거 결과:** [pilot journal 운영 계약](../../design/pilot-journal-operations.md)에서 unit4의
namespace/identifier, 운영자 명시 persistent 용량·retention·rate 상한 compiler, current service/API health에 묶인 bounded
export redaction scan과 ENOSPC 무변경 증거 bundle을 구현했다. credential 원문/path와 고위험 credential syntax, unit/boot/
cursor 누락·충돌, service restart나 회계·Unknown·GPU 반환 claim을 거부한다. 단, 이번 evidence는 synthetic만 허용하고
`real_host_journal_validated=false`다. 실제 host의 effective config·전체 log window·drop/rotation·실제 disk full 수용과
credential 격리/worker restart/rollback, managed DB/archive backup 책임이 남아 있어 P2-D1 전체 완료는 아니다.

**v0.115 D1 backup custody 결과:** [pilot backup custody 계약](../../design/pilot-backup-custody.md)은 명시 managed DB
provider/backup·artifact/key·restore 책임, RPO/RTO·주기·보존 spec을 기존 read-only schema057 DB snapshot과
v0.104 backup manifest에 연결한다. dump·artifact6·anchor8을 hash하고 private 불변 bundle을 만들어 기존
restore-quarantine에 직접 전달한다. 새 `/tmp` PostgreSQL fixture의 동일 dump를 별도 DB로 복원해 기존 snapshot
verifier와 대조했지만 실제 RPO/RTO·off-host custody·운영 DB/외부 artifact 의미는 모두 미수용이다. P2-D1 실제
service/journal·credential/worker 복구·운영 backup/restore 인계와 P3-V2 current authority 검증은 남는다.

**v0.116 D1/V2 격리 drill 인계 결과:** [restore drill handoff 계약](../../design/pilot-restore-drill-handoff.md)은
custody의 exact backup path/SHA가 quarantine의 pinned source와 같아야만 후보 DB를 기존 read-only snapshot verifier로
대조한다. private 불변 receipt는 source/credential/DB drift와 중단·동시 writer를 거부한다. 실제 동일 dump를 새 `/tmp`
DB에 복원해 시험했지만 receipt는 복원 명령의 출처를 관측하지 않으므로 dump provenance·운영 RPO/RTO·외부 archive/
journal/key 의미·current authority와 모든 process/해제 권한은 닫혀 있다. 다음은 승인된 pilot 환경에서 이 증거들을
독립 수집하고 host/managed DB 운영 수용을 진행하는 것이다.

**v0.117 D1/V2 local dump 실행 결과:** [disposable restore harness](../../design/pilot-local-restore-execution.md)는
신뢰 가능한 현재 사용자 `/tmp` fixture dump만 새 Unix-socket DB에 `pg_restore`하고 기존 custody→quarantine→
read-only audit로 대조한다. 명시 용량/시간 예산과 소스·출력 무결 실패는 성공 기록 없이 종료한다. 임시 DB는
정리되며 결과 파일은 운영 서명/독립 재검증 증거가 아니므로 실제 managed DB·off-host/WAL/RPO/RTO·host
service/credential·current authority·복원 활성화 미수용 상태는 변하지 않았다. 다음은 추가 로컬 wrapper가 아니라
현재 대상·승인 범위를 확정한 pilot 운영 수용이다.
후속 [SIGTERM 중단 검증](../../evidence/pilot-local-restore-cancellation-2026-09-22.json)은 임시 server·복원
자식 정리와 동일 입력 재시작을 보강했지만 운영 target/승인을 대체하지 않는다.

## 10. P3-D0/V1/V2/RC — 종료 가능한 배포 수용

### D0: 지원 규모부터 명시

현재 일반 학습 최대60초·추론60~870초 실험 제한을 실제 팀 요구에 충분하다고 가정하지 않는다.
지원 노드/사용자/동시 작업/최대 실행시간·ETA freshness·latency·raw 보존량·복구 목표를 선언해야 한다.
미확정 값은 ENV 항목으로 기록하고 제공된 요구가 없으면 숫자를 사실처럼 만들지 않는다.
제한 확장은 기존 timer 한 곳만 수정하는 일이 아니다. grant/agent deadline·source validity·spool/retention·
report seq·DB backlog·credit overrun·drain·키/인증서 만료를 함께 검증한다.

**v0.103 D0 compiler 결과:** [지원/수용 plan 계약](../../design/pilot-release-acceptance-plan.md)은 모든 target/SLO/
retention/RPO/RTO/test budget을 양의 정수 또는 null로 받고 ENV-01..11과 P1-O3/V1/V2·P2-D1 evidence를 pin한다.
첫 release compiler 상한·용량과 최소 정상/동시/장애/upgrade/restore 예산을 계산하되 null을 채우거나 evidence 내용을 실제
수용하지 않는다. `declared_ready_for_acceptance_run`과 `support_accepted=false`를 분리한다. 운영자의 실제 수치·ENV
결정과 선행 gate가 없으므로 D0 완료가 아니라 입력/검증 경로의 부분 구현이다.

### V1: 한 설치에서 전체 사용자 여정

새 admin→두 사용자/프로젝트→서로 다른 예산→사용자 GPU 학습·보고/ETA/checkpoint→사용자 GPU 추론→
제한 kubeconfig/log/watch→권한 철회·drain/기한→원장·잔액/보류0 또는 설명 가능한 Unknown.
측정하지 않은 사용자 프로그램의 ETA는 unknown이며, 진행률 보고만으로 예상 완료시간을 보장하지 않는다.

다중 사용자와 동일 physical pool에서 cap/Credit 초과0, 중복 key·동시 취소/승인·source Gap·DB outage·
worker 재시작·노드/engine 장애를 시험한다. 정의한 workload 수/실행시간/반복 수와 관측 기간을 보고한다.
단 한 번의 성공을 SLA나 운영 HA로 표현하지 않는다.

### V2: upgrade/backup/restore

새 시험 DB에서 운영과 유사한 graph를 만든다: OIDC mapping, 사용자 spec, pending/issued command,
open/closed interval, Unknown hold, placement/backend generation, unresolved invocation, access lease,
observer raw/head/receipt, checkpoint lineage.
구버전→새 migration의 checksum/idempotency·불변 보존을 검증한다.

복원은 API/worker/issuer를 격리한 상태에서 시작한다. 외부 epoch·현재 runtime·source head·키/회수 이력과
대조하기 전 새 실행/자격 발급을 막는다. restore 전 활성 토큰/lease·이미 발행된 Create/invoke가 부활하지 않아야 한다.
DB만 backup하면 충분한지, 별도 journal/보관 raw/CA·서명 키/외부 epoch가 필요한지 목록화한다.
원장과 balance를 재계산해 일치하는지 확인하고, 불명확한 실행은 Unknown으로 남긴다.

v0.104의 [복구 격리 계약](../../design/restore-quarantine-contract.md)은 schema057 DB dump와 여섯 외부 artifact,
여덟 backup/current anchor를 hash로 고정하고 rollback/더 최신 외부 상태/동일세대 충돌을 구분한다. API read-only,
worker dispatch-off, issuer issuance-off가 아니면 입력부터 거부한다. exact match도 process/credential/dispatch/Unknown
release를 항상 막으므로 실제 활성화 권한은 아니다.

**v0.105 populated DB drill 결과:** [복원·회계 재대조 계약](../../design/restore-database-audit.md)은 새 `/tmp`
PostgreSQL의 운영 유사 graph를 read-only snapshot한 뒤 실제 pg_dump/pg_restore한다. exact SQL001..057, 모든 base table과
sequence 지문, 기존 `month_segments`·Credit 가격 함수로 재계산한 ledger/priced usage/rounding/posting/hold/balance를
복원본에서 대조한다. observation/ledger/external identity/checkpoint 불변 이력과 Unknown reservation/hold,
미완료 command·slot·credential·승인 lease가 자동 해제/재전송되지 않는 격리 결과를 확인했다. 이는 synthetic
current-schema local drill이다. 구버전→057 migration, 외부 journal/archive/key 실제 복원, current cluster/철회/owner
UID·epoch 대조, restored credential 실제 무효화와 systemd gate·운영 승인·process 재개가 남아 V2 전체 완료는 아니다.

**v0.106 historical upgrade 결과:** [schema053→057 복원 upgrade 계약](../../design/restore-database-upgrade.md)은
exact SQL001..053 populated DB를 실제 full dump/restore한 뒤 기존 migrator만으로 054..057을 적용한다. 054 완료 뒤
중단 상태 거부, 두 migrator의 advisory-lock 경합 재개, 재실행 멱등성을 확인했다. migration journal을 제외한 기존
table/sequence, ledger/Credit/balance, graph와 Unknown·credential·lease·command·slot risk 집합은 exact 보존하며,
새 table8개는 비어 있어야 한다. 이는 current 경로 데이터의 합성 schema053 조립 drill이며 실제 v0.93 운영 backup,
외부 artifact/current cluster, credential 회전·폐기, systemd gate·운영 승인·process 재개는 미수용이다.

**v0.107 reconciliation 결과:** [비활성 reconciliation receipt 계약](../../design/restore-reconciliation.md)은
v0.104 quarantine bundle 원본과 v0.105 current populated 또는 v0.106 historical-upgrade snapshot, 현재 schema057 DB를
한 호출에서 다시 검증한다. restored risk8종의 nonzero count를 고정 필수 조치와 `Pending` register로 만들고 외부
anchor/integrity/risk blocker를 하나의 receipt에 결합한다. exact anchor와 ledger/Credit/balance 일치도 credential·command
처리, 외부 evidence 의미, dump→DB 복원 결합을 승인하지 않으며 process gate는 계속 실패한다. 이는 합성 로컬 receipt다.
실제 위험별 current-authority disposition evidence, 운영 dump restore log, 외부 journal/archive/key 복원, current cluster,
systemd/two-stage 승인과 재개 후 중복 효과0은 남아 P3-V2 전체 완료가 아니다.

**v0.108 disposition 결과:** [current-authority disposition 계약](../../design/restore-disposition.md)은 v0.107의
위험 count를 item/revision/target inventory로 고정하고 current anchor에 결합된 두 Ed25519 authority의 restore
binding과 item별 disposition을 검증한다. verifier는 서명 주장이 아니라 현재 DB의 credential tombstone, lease
Revoke event/CAS generation, command terminal state, invocation termination receipt/slot과 Unknown 잔존으로 결과를
재계산한다. 기존 제품 처리 경로로 첫 다섯 범주를 완료해도 Unknown reservation/Credit/execution과 독립 restore 실행
관측 부재 때문에 process gate는 계속 닫힌다. 실제 운영 dump/log, 외부 journal/archive/key 복원, current cluster와
systemd/two-stage 승인·재개 후 중복 효과0은 남아 P3-V2 전체 완료가 아니다.

**v0.109 실행 관측 결과:** [독립 restore 실행 관측 계약](../../design/restore-execution-observation.md)은 수행자와
ID/epoch/key가 모두 다른 current observer가 command, dump read, exit, target 네 사건을 strict sequence·previous SHA·
Ed25519 signature로 잇고 raw bytes와 contiguous head를 중앙 ACK에 고정한다. v0.108 disposition/live DB와 current
authority를 재검증하며 ACK 유실 재전송은 같은 bundle SHA를 만든다. 합성 journal 계약의 independently-observed와
운영 evidence 의미를 구분해 후자는 false이고 모든 process/credential/dispatch/Unknown-release gate는 계속 닫힌다.
실제 v0.93 dump, 운영 observer 권한·설치, 외부 journal/archive/key 복원, current cluster owner UID/epoch/allocation,
systemd/two-stage 승인·재개 후 중복 효과0은 남아 P3-V2 전체 완료가 아니다.

**v0.110 외부 artifact staging 결과:** [외부 restore artifact 계약](../../design/restore-external-artifacts.md)은
v0.104의 여섯 artifact를 원본과 다른 owner-private path/inode의 staging copy로 exact hash/bytes 대조하고 current
여덟 anchor generation/digest에 묶는다. v0.109까지의 DB/live disposition/current authority/observer chain을 모두
재검증하며 source·staging·anchor drift와 catalog 누락을 fail closed한다. 모든 item은 StagedArchive이고 journal replay,
signing-key 활성화, process/credential/dispatch/Unknown release는 금지된다. 합성 bytes staging은 실제 archive/journal/
key store 복원이나 독립 관측이 아니다. 실제 운영 외부 artifact, current cluster, systemd/two-stage 승인·재개 후
중복 효과0은 남아 P3-V2 전체 완료가 아니다.

### RC: 첫 배포판 종료

- P1/P2/P3 필수 항목의 실제 증거 링크와 미시험 지원 범위가 모두 적혀 있다.
- 전체 로컬 suite를 한 번 실행하고 결과를 보존한다. 수집 수를 통과 수로 표시하지 않는다.
- 관련 protobuf/OpenAPI·NRI/checkpoint oracle·wheel/import·upgrade·권한 부정 시험이 통과한다.
- 다른 개발자/새 환경에서 문서로 설치/사용/복구할 수 있다. 개발자 개인 `.local` 파일이 숨은 필수값이 아니다.
- 알려진 실패/지원 제한·rollback·운영자 조치·다음 릴리스가 정리돼 있다.
- 선택 UI와 운영 HA는 후속으로 남기되, 필수 안전/정산 결함을 선택 기능으로 밀지 않는다.

## 11. 요구 추적

| 요구 영역 | 대응 묶음 | 증거 |
| --- | --- | --- |
| FR-02/03/05/26·NFR-01/03 | O1~O3, R1/R2, A1/A2, V1/V2 | 현재 권한·source 분리·감사·복원·타 tenant 부정 |
| FR-07/14/15/16 | O2/O3/V1/V2, D0 | 시간/자원·원장·내부 Credit·Unknown·정확한 반환 |
| FR-49/50/87·UR-02 | P1, R1/R2, D1 | 사용자 다중 노드 추론·API/CLI·엔진/배포 |
| 제한 접근·보고/복원 전체 요구 | A2, D1, P3 | 기존 traceability의 정확한 ID/수용 시험 연결 |

이 표는 [원본268행 추적표](../../design/traceability.md)를 줄이거나 대체하지 않는다.
새 티켓을 완료할 때 기존 ID별 구현/시험/실측·미완료를 업데이트한다. 문서 작성량을 완료율로 환산하지 않는다.
