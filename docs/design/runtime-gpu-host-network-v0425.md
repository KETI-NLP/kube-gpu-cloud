# v0.425 — 동일 sandbox CNI를 원래 GPU handoff에 연결

기준 `20beb8cec0439b262f0bd8c111d50012dbd7d724`/schema062.
[현재 상태](status.md)/[남은 티켓](../handoff/sol-development/04-remaining-work.md).
[검증](../evidence/runtime-gpu-host-network-v0425-2026-10-08.json).

## CID 이전 선언과 원래 namespace의 공급 시점

운영 assembly는 CID 이전에 GPU handoff 입력을 고정하지만 CNI 경로는 원래 sandbox가 생성한 뒤에 생긴다.
GPU용 새 CNI 실행기나 incoming OCI의 path 복사를 만들지 않고 기존 OriginalSandboxCNI를 선언한다.
같은 assembly가 생성한 OriginalMemberGraph만 network_membership으로 공급한다. 외부 supplied graph는 거절한다.
기존 string namespace 입력은 유지하며 이 경우 두 번째 graph 정책은 거절한다.

기존 CNI가 최초 authenticated sandbox metadata를 받으면 같은 preparation 객체와 held FD를 함께 유지한다.
동일 metadata의 replay라도 다른 preparation으로 갈아끼우지 않는다. 실패/부분 기록과 FD는 원래 객체에 남는다.

## 원래 sandbox와 GPU application store의 연결

첫 GPU handoff의 정확한 managed original creation/plan lease 안에서만 typed CNI를 사용할 수 있다.
application_path는 현재 target의 binding/group/generation/rank/boot/Pod/start_before로 sandbox 신원을 대조한다.
원래 sandbox preparation의 현재 중앙/Pod 심사와 accepted sandbox/application store receipt를 재검사한다.
sandbox CID와 application sandbox_id, namespace/runtime/Pod 이름·UID/sandbox store hash가 원래 CNI receipt와 같아야 한다.
현재 parent pin/held namespace FD·kernel namespace type·path inode도 기존 방식으로 대조한다.
이 검사는 신원/metadata 현재성이지 allocation/fence/native 권한이나 물리 반환 증거가 아니다.

원래 application receipt에 고정된 spec=ZERO 신원과 final target은 spec hash만 다를 수 있다.
관측 path를 기존 GPUSpec/InitialBundle에 전달하며 OCI의 namespace path는 여전히 exact 비교한다.
기존 storage/environment I/O 뒤 hardening 전과 최종 current 뒤에도 같은 CNI/두 graph를 재검사한다.
새 source/key/journal·OCI rewrite·namespace 진입/생성/파괴·GPU open·회계 변경은 없다.
Owned restore/cleanup은 기존 signed bootstrap에 기록된 concrete path/pin을 사용하며 fresh CNI graph를 복구 gate로 추가하지 않는다.

## 검증과 다음 구현

실제 로컬 원문/SQLite/ELF와 기존 Go enrollment를 시험한다. 중앙/Pod/host/kernel namespace/GPU 양성은 명시 TEST 포트다.
TEST regular file을 namespace type으로 투영한 성공을 실제 CNI mount나 GPU 수용으로 표시하지 않는다.
사례·원문·실패·고정 소스·새 설치본 결과·정적/보존/문서 대조는 위 증거에 별도 기록한다.

고정 source1,298·관련15파일 source382/382(321.419초)·새7제품31의존성 prefix382/382(319.444초),
신규20 양쪽 통과·382 raw 사례 ID 동일·원래4 Popen씩 terminal/JUnit·실패/오류/skip0이다.
제품 module365는 새 prefix·TEST dependency-site/peer repo import는 남으며 all-child wheel-only 여정은 아니다.
628payload·Ruff/format1,134/mypy552·보호63/11/45/native62/history·직전 private77 참조 항목 대조가 통과했다.
전체446파일11,244는 수집만·전체 회귀 실행/통과0이다. 예비16중15통과/setup1오류·교정20통과·타입 지적1은 별도 보존한다.
독립 TEST fixture 파일 분리와 optional receipt bytes 확인을 명시했으며 제품 권한 gate는 완화하지 않았다.

GPU startup CLI는 아직 metadata-only다. 다음 P1-O3는 원래 source/admission/S1·signed first/restore custody와
독립 승인된 late mount/mapping 및 이 CNI 선언을 닫힌 운영 설정에서 같은 service에 공급하는 경로다.
canonical CNI의 추가 capability는 기존 승인과 대조하며 동일 host 설정의 승인은 반복 요청하지 않는다.
live7→legacy8 Known·gate 채우기·새 source/key/journal/tenant/project/SQL 우회는 하지 않는다.
이어 actual GPU/whole-owner 복구/반환/기존 중앙 적격 비영 정산/지원 멀티노드 → same P2→P3/RC·최종 전체 회귀다.
이번 actual 접촉/rollout/Unknown 변경0이며 첫 배포판은 미완료다.
