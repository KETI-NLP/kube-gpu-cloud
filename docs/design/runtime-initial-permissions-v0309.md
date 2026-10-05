# 최초 runtime custody와 중앙 현재 권한 연결

2026-10-05 KST, 개발 v0.309, 기준 `8a1c9de`, DB schema062. 실제 sole creator가 최초 journal을 만들 때도
기존 중앙 runtime-permissions API를 사용하도록 factory를 연결한다. [검증 기록](../evidence/runtime-initial-permissions-v0309-2026-10-05.json)은
로컬 생성/복구와 실제 중앙 거절을 actual GPU 공급자/제품 설치 수용과 구분한다. 새 권위나 회계 서비스는 만들지 않는다.

## 최초 admission과 원래 journal

신규 intent-v2의 create_node는 typed RuntimePermissionRemote와 원래 peer SHA를 반드시 받는다. 누락·반쪽 입력·
callback/boolean 대체는 최초 claim 전에 거절한다. peer SHA는 신뢰할 수 있는 creator가 공급해야 하며 이 입력만으로
shim provenance나 GPU ownership이 생기지 않는다. snapshot-v1의 기존 포트와 원래 서명 bytes는 호환 보존한다.

승인된 OCI/image/program으로 아직 실행하지 않는 ScopedRunc custody를 계산한 뒤 동일 endpoint/reference와
create/NewAdmission으로 최초 중앙 권한을 조회한다. 원래 target·custody·program/options 신원을 보낸다. 이후 실제
공급자 current state와 clock을 재검사하고서만 원래 initial-custody claim과 journal을 만든다. 느린 중앙 I/O의 권한/
ownership/시간 변경을 준비에 그대로 이월하지 않는다. Key 읽기·claim/journal 생성은 이 조회 뒤에 있다.

journal이 생기면 기존 CentralRuntimePermissions로 원래 공급자 reader를 감싼다. bootstrap 저장 전후의 current와
후속 native 호출은 그 reader를 사용한다. 운영 중 NewAdmission/Owned는 동일 journal의 기존 이력에서 도출하므로
최초 phase를 계속 강제하거나 current base reader를 우회하지 않는다. 새로운 endpoint/operation/key/session/ledger는 없다.
중앙 응답은 현재 정책의 시점 검사일 뿐이며 actual allocation/source/deadline/fence bit를 True로 바꾸지 않는다.

## 실패와 원래 복구

최초 중앙 거절과 조회 뒤 current/clock 변화는 claim/journal 생성 전에 거절한다. claim 뒤 철회·bootstrap 저장 뒤
실패는 원래 partial 파일과 journal을 보존하고 닫는다. 다른 journal 경로/새 key로 다시 만들지 않으며 생성 부재를
native 효과 부재나 물리 반환으로 취급하지 않는다. 원래 creation lease·CAS/O_EXCL·32경쟁의 한 승자 경로는 유지한다.

복원은 기존 bootstrap으로 원래 custody/journal을 연 뒤 같은 CentralRuntimePermissions를 다시 연결한다. Known은
Owned로 조회해 재실행하지 않고 pending/Unresolved나 새 Start는 기존 NewAdmission/current gate를 유지한다.
원래 TERM/KILL/Delete 복구를 최초 admission 정책으로 막지 않는다. Unknown·예약·Credit·호출 slot을 해제하지 않는다.
remote credential은 bootstrap/journal에 넣지 않고 설치 소유의 별도 현재 자격 경로를 사용한다.

## 증거와 실제 배포의 한계

신규 local 시험은 실제 private OCI/image/ELF·원래 signed journal/bootstrap·32경쟁·실패/복원을 사용한다. positive
policy/creation lease·shim·GPU/current/OS/BPF는 fixture다. 실제 API/auth/UoW와 새 /tmp PostgreSQL은 사용자 자격과
무관한 실행의 최초 admission이 거절되고 claim/회계가 생기지 않는 것을 확인한다. 실제 양성 최초 사용자 실행 수용은 아니다.
credential 누출 검사는 fixture 경로명과 구분되는 고유 시험 token으로 수행한다. 중앙 wrapper를 교체하지 않고 원래
provider port를 계측한다. 초기 실패와 focused 결과를 최종 고정 소스 회귀에 합산하지 않는다.

최종 관련42파일 수집/실행/통과1,612/1,612/1,612·실패/오류/건너뜀0이며 신규17개를 포함한다.
비중복17/13/12파일592/447/573개가 terminal exit0·경고각2로 통과했다. 전체338파일8,056는 수집만이다.
초기90통과2/8통과9/57통과1실패와 focused17통과를 합산하지 않는다. fresh offline console27/module7/wheel7/의존성31·
wheel-only module12/payload548·Ruff/format4·mypy1·보호 자료와 최종 실제 호스트 pytest/새 /tmp PG process0을 확인했다.

이번 actual pilot 접촉/변경·host/runtime/helper/Secret/GPU/managed DB 변경0이다. 이전 v0.308의 kernel/bundle 읽기를
이번 소스의 설치나 최신 actual 검증으로 표시하지 않는다. 보존35DB는 시작/migrate하지 않으며 SQL001..062·uv.lock·
원본11·동결45·역사적 capture/raw를 보존한다. 문서는 저장소 형식과 증거 수준을 유지하고 rendering은 미검증이다.

다음 P1-O3는 실제 sole creator/current allocation issuer의 effect/result·원래 Open 공급과 scoped CRI 배포다.
완료한 중앙 최초 연결·peer/조회/원문 보존·동일 진단을 반복하지 않는다. 실제 creator origin/첫 OCI·권한/자격 목적지/
host child·restart/rollback 영향을 기존 승인에 직접 대조하고 같은 승인을 다시 묻지 않는다. 실제 GPU/우회/기한·
재시작/단절·전체 generation/FD/context/DMA 반환·같은 LWS 비영 중앙 정산·다중 노드/진척/ETA/중지/drain을 수용한 뒤
동일 offline 설치 P2 API/CLI/worker 사용자 여정·P3 배포/장애/복구·고정 전체 RC를 완료한다. 첫 팀 배포판은 미완료다.
