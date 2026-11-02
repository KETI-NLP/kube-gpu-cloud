# 개발 전용 동일 노드 유지보수: 기존 실행 권한 철회

2026-11-02 · 기반 `5859039c` · v0.829 후속 / schema066.
[검증](../evidence/operating-maintenance-revocation-2026-11-02.json) ·
[앞선 CPU 중지](operating-gateway-maintenance.md) ·
[동일 노드 재사용 계획](first-admission-recovery-hardening-v0619.md).

## 목적과 완료 범위

사용자가 확인한 개발 전용 클러스터·동일 workstation1/Spark 사용 승인으로 진행했다.
같은 범위의 승인을 다시 요청하거나 추가 GPU/H200·더 높은 kubeconfig를 요구하지 않았다.
Unknown 보존을 이유로 개발 전체를 중단하지 않고, 앞서 중지한 gateway의 기존 실행 권한을
원래 catalog 원장으로 실제 철회했다. 새 회계기·Unknown 해제·환불 경로는 만들지 않았다.

이번 완료는 **옛 gateway 계정의 scoped 실행 권한 철회와 접근 거절**이다.
GPU 물리 차단·반환·새 사용자 실행/정산의 완료는 아니며 첫 배포판도 미완료다.

## 기존 구현의 응답 유실 보정

기존 `serving_catalog_scope_access.py revoke`는 DELETE intent만 남기고 응답과 연결하지 않았다.
응답이 불확실한 원래 UID가 계속 조회되면 재시작 시 DELETE를 다시 보낼 수 있었다.
기존 renderer·현재 사용자/cluster·정확 UID/RV·binding 우선·전체 대상 사전 검사·writer lock을
유지하면서 같은 디렉터리에 request digest에 연결된 불변 응답 기록을 추가했다.

- intent/result의 path·plan·원래 grant UID·RV·파일명/세대·응답 타입을 검사한다.
  고아 응답·변조는 이미 대상이 부재해도 거절한다.
- 원래 객체가 남았는데 응답이 없거나 불확실하면 `CatalogDeleteOutcomeUnknownNoResend`다.
  수락 응답 후 객체가 남아도 다시 삭제하지 않는다. 삭제 중이면 GET으로 완료만 확인한다.
- 원래 객체의 GET404는 이 RBAC 철회의 부재 확인으로만 쓴다. 유실 후 부재인 원래 객체는
  재삭제 없이 대조하고 나머지 대상만 진행한다. GPU 반환 증거로 쓰지 않는다.
- 확정 HTTP409만 새 현재 권한/원래 UID/body/RV 대조 후 별도 CAS 요청이 가능하다.
  실패·timeout을 무조건 재시도하지 않는다. 과거 응답 없는 intent도 보수적으로 호환한다.
- 철회는 scope 만료·활성/Unknown 그룹·없어진 SA에 새 생성 조건을 요구하지 않는 기존 계약을
  그대로 유지한다. 현재 Kubernetes 권한과 대상 cluster/UID는 계속 재검사한다.

이는 기존 도구의 요청/응답 이력 보정이며 별도 권한 원장·allocator·accountant가 아니다.

## 실제 실행과 현재 영향

원래 `operating-live-gateway-20261101/catalog`의 계획/생성/설치 영수증·23파일을 보존했다.
현재 user-25cp2·cluster/두 노드 UID/boot·gateway replica0/Pod0·admission 가드2와 원래
10개 grant의 UID/body를 사전 확인했다. 공개 CLI는 **DELETE10/POST0**으로 binding5개를 먼저
철회했고, 새 CLI 프로세스의 같은 원장 재실행은 **DELETE0/POST0**이었다.
새 request10/result10/철회 영수증1만 추가했다. 원래 설치 영수증은 역사 자료로 계속 검증된다.

원래 SA UID `e462152d-cc70-485c-95f3-cfd31b18d423`의 검사 전용 TokenRequest1(600초)을 사용했다.
자격은 프로세스 메모리에서만 사용하고 파일·로그·커밋에 남기지 않았다. 실제 runtime의 옛 projected
자격이나 GPU custody를 되살린 것이 아니다. 같은 직접 API/TLS·같은 토큰으로 SSR2/SSAR12를 비교했다.
철회 전 LWS create/delete·Pod list3개 허용, 원래 민감 작업3개 거절이었다. 철회 후6개 모두 거절이며
인증 신원은 정상이다. 실제 Pod list도 **200→403**이었다. 관리자 `--as` 모사나 인증 실패를 거절 증거로 쓰지 않았다.

현재 gateway namespace `gpu-platform-serving-gateway-v0829-r2`의 API/worker는 계속 replica0/Pod0다.
이 계정의 catalog 실행 권한은 없으며 해당 gateway 서비스는 유지보수 중 사용할 수 없다.
원래 제품 API·scope-worker·DB/PVC·central user-worker replica0·NetworkPolicy·가드2는 유지한다.
member GET-only4/engine TLS GET3 등 이번 대상 밖 권한은 변경하지 않았다.
철회한 옛 UID를 복구할 수는 없다. 재설치가 필요하면 기존 renderer/현재 권한/새 명시 catalog 세대와
새 UID로 설치해야 하며, 옛 영수증으로 자동 재생성하거나 replica1로 재개하지 않는다.

공식 CLI GET4/4·ExecutionUnknown6/예약 활성·Credit 보류180/청구0·각 quota GPU2·원래92파일 SHA를
최종 확인했다. source/key/epoch·업무 DB·GPU/driver/host/서비스 변경·reset·재부팅은0이다.
두 노드의 완전 장치 FD census는 권한 거절0·workstation1 보유3/Spark6이며 전용 parent는
loaded/inactive/dead·빈 ControlGroup이다. 실제 조회 결과이지 FD0·옛 GPU 반환/물리 fence의 증명이 아니다.

## 시험과 보존

고정4,753파일 SHA·관련5전체파일 **114수집/114실행/114통과·신규12**다.
실패/오류/skip/중복/잔여 임시 PG0·경고2·Ruff check/format2·mypy1(import 추적 제외) 통과다.
별도 collect-only는114수집/실제 실행0이며 통과 수에 더하지 않는다. 유실 전/후·수락 후 잔존·503,
확정409 경쟁·원래 UID 교체·이력 변조·legacy 부재·동시 writer·중간 현재 인증 상실/재시작을 검증했다.
Kubernetes 양성은 TEST이며 실제 클러스터 양성은 위 UID 철회/자기 계정 거절로 한정한다.
새 `/tmp` PostgreSQL만 사용했다. 최초112통과는 실행 중 소스 보정으로 `source_same=false`이므로
최종114에 합산하지 않는다. 초기 mypy2진단과 감사 wrapper의 import 경로 오류도 보정 전 실패다.

audit76참조·직전116참조·중앙933/3ab·SQL001..066·uv.lock·원본11·동결45·보존35DB를 검증했다.
`pilot_gateway_cpu.py` 원래 SHA와 설치 runtime/image를 유지했다. 현재 프로젝트 전체 수집/전수0이다.

## 다음 필수 개발·시험

**P1-O3/R2 동일 노드 native/물리 제어 인계**가 다음이다. 가드2를 유지한 상태에서 현재 GPU 접근
인프라와 기존 native 제어의 원래 소유권을 연결하고, 새 실행을 위한 실제 prospective gate의 실패·경쟁·
재시작을 검증한다. 이번 권한 철회를 host root 차단이나 새 발행 권한으로 승격하지 않는다.
적격 인계 뒤 정상 분리 수용 세대의 실제 GPU/LWS/NRI/raw/archive/headACK·유실/재전송·재시작·현재성,
독립 allocation/반환 심사와 기존 비영 원자 usage/release·원장/Credit·claim·다중노드를 수용한다.
이후 **같은 설치**의 P2 공식 API/CLI/worker 여정→P3 장애/복구/RPO·RTO/runbook/고정 RC 전수다.
옛 Unknown을 새 DB/tenant/physical 별칭으로 숨기지 않으며 선택 기능을 추가하지 않는다.
