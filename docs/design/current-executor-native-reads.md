# 현재 실행 계정의 예약 전 조회 권한 수용

후속 로컬 공식화: [두 기존 계획 단일 렌더·durable 보존·설치/재개 runbook](executor-read-install-plans.md).
관련250통과/신규23부분집합이며 아래 실제8권한 설치를 반복한 것이 아니다. 같은 설치 전체 P2 수용은 여전히 남는다.

2026-11-07 · 제품 `5ec9cace` / v0.829 후속 / schema068.
[현재 상태](status.md) · [기존 설치](original-operating-control-installation.md) ·
[검증](../evidence/current-executor-native-reads-2026-11-07.json).

## 실제 원인과 보완

새 `348e6215/Ready5` 구역의 `agent-execution`은 관리자 kubeconfig나 gateway의 권한을 상속하지 않는다.
원래 scope11객체와 gateway catalog10개는 정상이었지만, 실행 계정용 member/infrastructure GET 연결8개가
이 새 구역에는 없었다. 이전 구역의 설치 성공을 새 계정의 현재 권한으로 대입하지 않는다.

설치된986파일/새85543c92 prefix에서 원래 두 bootstrap을 한 번씩 전송했다.
둘 다 `review_native_access`의 `OriginalNativeAccessRejected`, 원래 자식 exit1로 끝났다.
timeout이 아니며 InfrastructureProcessPreparation·이미지 child·FirstBootstrapJournal 이전이다.
임시 Memory 자격 파일은 작성됐지만 S1·native activation·사용자 GPU·예약·정산은0이다.
실패한 packet/child를 재전송하거나 닫힌 FD 수명을 채택하지 않았다.

원래 frame과 같은 검사 목록으로 실행 계정의 실제 SSR/SSAR를 조회했다.
각34종 중 다음7종 GET만 누락됐고 나머지27종은 기대와 같았다.

- `gpu-platform-scoped` RuntimeClass 하나와 자기 구역 StatefulSet GET.
- `gpu-operator` namespace 하나, 해당 노드의 exporter/device-plugin Pod2개와 DaemonSet2개 GET.

기존 `render_release_pilot_route_rbac.py --member-graph-only`의 v3 member와 v4 infrastructure 모드를
각각 사용했다. infrastructure는 두 노드의 정확한 Pod4 UID·DaemonSet2 UID·namespace UID를 고정한다.
기존 `serving_catalog_scope_access.py prepare → execute → verify`로 원래 owner/현재 Ready scope·
승인/TTL·실행 SA UID·의존 UID를 재검사하고 내구 intent/원래 UID 영수증에 연결했다.
실제 POST4+4, DELETE0이며 각 완료 원장을 다시 연 결과 POST0/DELETE0·같은8UID다.

새 cluster-admin·wildcard·Secret 조회·Pod exec/create/delete·StatefulSet list/watch/변경 권한은 없다.
scope11객체·gateway catalog10개·route slot2·노드/driver·source 키/epoch는 변경하지 않았다.
역사 receipt는 현재 권한이 아니다. 설치 뒤 같은 SA의 실제 인증/TLS에서 원래
`review_native_access` 함수를 다시 실행해 각34종(허용13/거절21)과 정확한 GET10 UID를 수용했다.
검사 함수의 신원·응답 echo·허용/거부·evaluationError·교체/삭제 검사를 완화하지 않았다.

## 알려진 실패의 정리와 보존

원래 caller에서 두 Popen exit1/ready0·미예약을 확인하고 자기 pipe만 닫았다.
이번 CPU holder2/egress2만 UID/RV 조건 삭제했고 system quota0·기존 정책 inventory를 확인했다.
별도 원래 RO helper에서 각 Pod UID mount/디렉터리와 Memory 자격 부재, underlying stage 빈 상태,
이번 S1 attempt 부재·새 native root 빈 상태·daemon log 부재를 확인했다.
이는 이 예약 전 실패의 정리 증거이며 기존 GPU/Unknown의 반환·fence 권위가 아니다.
원래 로컬 TLS forward·분리 DB역할의 두 연결/임시 DSN도 종료했다.

원래 중앙35테이블은 전후 동일하며 같은 Draft1/배치/route·중앙/gateway·노드 boot/helper를 보존했다.
source119·원래 S1/retirement와 과거 원문/감사를 유지한다. 보존35DB는 기동하지 않았다.

첫 읽기 전용 진단은 host에서 service DNS를 직접 해석하려 해 실패했다.
원래 `KubernetesHTTPS`의 SNI/CA와 명시적 connect address로 고쳤고 권한/목적지를 바꾸지 않았다.
비밀값을 터미널에 출력하지 않고 임시 진단 자격은 자기 Memory 경로에서만 사용했다.

## 시험과 검증 수준

관련6전체파일의 최종 고유 결과는 **150수집/150실행/150통과·신규0**,
실패/오류/skip/중복0이며 pytest 프로세스별 경고2다.
처음150실행은149통과/1실패였다. `test_runtime_native_access.py`의 AST 단언이
운영 제어 추가 전 재검사3곳을 기대해 현재4곳을 거절했다. 제품 코드는 바꾸지 않고
관측·운영 양쪽 callback이 각각 같은 신원/권한·원래 manager/관측 수명을 재검사하는지 확장했다.
변경 파일 전체37개를 재수집/실행/통과하고 포맷 뒤 같은37개를 다시 검증했다.
변경 없는5파일113개와 최종37개만 합쳐150이며 예비/중복 결과를 더하지 않는다.
Ruff/check·format과 diff 검사를 통과했다. 새 `/tmp` PG fixture는 종료했고 보존35DB는 기동하지 않았다.

권한 철회/과도한 허용/UID 교체·응답 echo/identity 오류·예약 전 거절, 정확한 GET-only 렌더,
원래 owner/현재 승인·SA/의존성 교체·응답 유실/재시작·동시 설치·UID 조건 철회 시험이다.
로컬/합성 RBAC·원장 시험과 위 실제 SA/TLS 검사·8UID 설치 증거를 구분한다.
전체 저장소 수집/전수·추가 설치본 시험·새 실제 GPU·비영 정산은0이다.

## 다음 개발·시험

완료한8권한·986 공급·source 등록/회전·gateway 인계·사고/driver 작업은 반복하지 않는다.
실패한 attempt와 stage는 보존하고 새 명시적 attempt/stage의 원래 수명을 시작한다.
같은 Draft/profile/route와 현재 권한·source/boot/이미지·합산 용량·private operating TLS를 확인하고
예약 전 내구 S1 → 같은 실제 GPU 계산/독립 raw·headACK → 긍정적인 종료/재실행 차단 →
기존 비영 usage/원장/Credit·예약/보류/claim 반환을 수용한다.
P1 다중노드/장애와 같은 설치 P2/P3·고정RC/전수는 여전히 미완료다.

새 scope의 설치 runbook에는 gateway catalog뿐 아니라 위 실행 계정용 두 GET-only 계획을 포함한다.
현재 owner 원장과 정확한 UID로 공식 렌더/설치를 수행하고, scope 만료/교체 뒤에는 원래 catalog의
UID 조건 revoke를 사용한다. namespace 삭제로 cluster binding까지 없어졌다고 추정하지 않는다.
P2에서는 이 필수 순서가 개인 어댑터 없이 배포물/runbook으로 수행되는지도 수용해야 한다.
