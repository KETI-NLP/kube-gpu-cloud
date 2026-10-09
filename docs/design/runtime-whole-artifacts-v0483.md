# v0.483 — 전체 runtime 구현을 묶는 신규 offline 공급 계약

기준 `9ac6450d942aa9678435f18eed140e0c707d74ba`/schema062.
[현재 상태](status.md)/[남은 티켓](../handoff/sol-development/04-remaining-work.md)/
[검증](../evidence/runtime-whole-artifacts-v0483-2026-10-09.json).
기존 pilot·독립 설치457/image455/node471과 이전 출력은 보존했다. 이번 host 설치·primary 활성화0이다.

## 결함과 범위

기존 capsule v5/pair v2는 초기 frontend8개 Python 모듈을 고정했다.
그 뒤 추가한 domain/packet/common view/event 및 evidence·동결 descriptor까지 같은 빌드에
묶어 공급해야 한다. 역사8-module 목록을 조용히 늘리지 않고 capsule **v6**와 pair **v3**를 추가했다.
builder의 `--kubelet-frontend --whole-frontend`가 명시적으로 선택한다.
whole-only flag, v6/v2·v5/v3 혼합은 출력 전에 거절한다. 과거 v1..v5/v1..v2는 유지한다.

새 v3 inventory는 현재 native non-test 입력38개와 7개 제품 패키지의 **전체683개 원문·데이터**다.
기존 wheel/source 검사에 있던 source walk를 stdlib-only installer helper로 옮겨 같이 쓴다.
source 범위·bytecode 제외·symlink/비정규 파일 거절·기존 오류 메시지를 유지했다.
MODULES와 7개 module 목록의 일치 및 원래 source walk와 전체 결과 동일성을 시험했다.
별도 import discovery/provider/registry/원문 journal/회계기는 추가하지 않는다.

native 입력은 이 계약의 닫힌38개 집합이고 실제 native 신규 파일도 숨겨 인수하지 않는다.
전체 package payload는 기존 wheel/source 검사와 같아야 한다. 필수 새 helper·CRI descriptor,
7개 package root, 정상 경로·SHA 형식을 검사한다. build pair와 capsule의 전후 대조는
원문 누락이나 다른 릴리스의 wheel·ELF·source 혼합을 거절한다.

## 빌드·포장·설치·실패

원래 creator overlay·daemon/shim/동일 frontend의 3개 target 빌드를 재사용한다.
매 compiler 호출 전후 전체 inventory와 원래 overlay/creator 입력을 대조한다.
exclusive architecture build lock과 실패/부분 ELF 보존을 재사용하며 재시도로 덮어쓰지 않는다.
v6 manifest의 `kubelet_frontend`는 `inputs_sha256`, 재계산 가능한 `source_sha256`, `protocol=GPCRID05`다.
native38/전체 payload의 canonical digest를 설치 전 재계산하고 manifest package payload와 완전히 같아야 한다.
외부 capsule pin·entry hash/size/ELF architecture·원래 runtime policy도 그대로 적용한다.
이 값은 공급 metadata이지 allocation/fence/physical return/source 권한이 아니다.

기존 payload-addressed 고정 parent/leaf와 exclusive staging을 유지한다.
이미 존재하거나 실패한 leaf는 adopt/덮어쓰기/자동 재진입하지 않는다.
자격·키·source/native 권리·daemon 시작·node-global 설정 변경0이다.
기존 중앙 usage/release·원장·Credit, current/CAS/멱등성/불변 이력/Unknown 경계는 변경하지 않는다.

## 실제 로컬 검증과 한계

최종 관련9파일317건을 수집·실행해317건 모두 통과했다(28.02초·신규38·실패/오류/skip0·기존 경고2).
38건에는 혼합/누락/변조·전체 helper/data copy 중 drift·competing compiler·실패/재시도 보존,
실제 bundled amd64 ELF의 두 feed/worker 재시작/동시 종료/전체16MiB 원문도 포함한다.
bundled original IO3건은 중앙·signed member·native effect의 명시 TEST 포트이며 실제 GPU 권위가 아니다.
전체517파일14,024건은 수집만/전수 실행0이다. 이번 Go race 실행0이며 과거 통과를 가산하지 않는다.
Ruff/format6·changed-script-only mypy4(`--follow-imports=skip`)·descriptor 검사를 통과했다.

실제로 amd64/arm64 daemon/shim/frontend ELF6개와 현재 wheel7개를 offline 빌드했다.
amd64 v6 capsule의46개 regular file·원문683/native38·dependency wheel31을 검증하고
새 /tmp leaf에 staging했다. 새 wheel-only 환경에서 제품7개와 공식 console CLI27개를 검증했다.
개발 dependency bridge를 쓰지 않았고 lock export와 requirements를 대조했다.
containerd `config dump`만 실행했으며 daemon은 시작하지 않았다.
**arm64는 ELF compile만**이고 완전 capsule/설치/target 실행 수용은 잔여다.

초기 집중37pass는 최종 관련 수에 더하지 않는다. 첫 관련315pass/1fail(27.69초)은
기존 release source 오류 메시지 계약을 노출했고 제품을 보정했다.
그 전의 실제6 ELF/capsule/CLI 성공도 최신 공급 script 통과로 표시하지 않는다.
316pass(28.90초) 뒤 최종 검토에서 저장소 밖 직접 실행(-I)에 공유 helper import가 실패함을 찾았다.
기존 builder와 같은 명시 repo bootstrap으로 직접 실행을 보정하고 regression1건을 추가했다.
새 review output에서 다시 빌드·capsule·stage·CLI·관련317 시험을 수행했다.
316pass와 그 전 실제 출력은 최신 공급 source의 통과로 가산하지 않는다. 이전 출력은 모두 보존했다.
wheel 초기 캐시 read-only·hatchling 누락 실패를 보존하고 기존 읽기 전용 로컬 declared backend로
새 output에서 빌드했다. 제품 dependency·uv.lock·기존 환경을 변경하지 않았다.

SQL/lock63·원본11·frozen45·기존 native70/제품 runtime/중앙 회계·서명 이력·직전 private66을 보존했다.
이번 cluster/실행 host/제품·보존35DB/GPU/source/자격 접촉0이다.
DB 시험0·새 /tmp PostgreSQL fixture parent empty다.

## 다음 필수 개발·시험

arm64 완전 offline capsule·불변 staging, fresh exact node/helper/설치물·자격 목적지와 기존 승인 범위를 확인한다.
기존 pilot/기존 node leaf를 보존하고 새 설치물의 공급·target readback으로 진행한다.
actual original kubelet/effective whole route·두 arch/CNI/NP를 수용해야 한다.
node-global 변경이 필요하면 fresh exact 영향/backup/rollback을 별도로 대조한다.
NET 추가 미답변/적용0·source458 old455 자동 인수0이며 동일 승인 범위의 반복 질문은 하지 않는다.

same-install actual GPU/독립 source/raw/head-ACK/current/철회·물리 반환→같은 사용자 LWS 비영 기존 중앙
정산/Credit/claim·멀티노드→same P2 offline/API·CLI·worker 사용자·실패/복구→P3 운영/장애/upgrade/
restore/RPO/RTO/RC·최종 전체 회귀가 잔여다. 첫 배포판 미완료이며 목표를 축소하지 않는다.
