# 만료된 실행 구역의 gateway 인계

2026-11-07 · 기반 `9c81709c` · 중앙 `3e2de0ec` / schema068 유지.
[현재 상태](status.md) · [검증 기록](../evidence/gateway-closed-scope-successor-2026-11-07.json).
후속 [실제 복귀와 새 사용자 초안](gateway-current-scope-activation.md)에서 아래 구현을 실제 수용했다.
이 문서의 시험 수와 당시 남은 작업은 앞선 구현 증분의 기록이며 현재 다음은 후속 상태를 따른다.

기존 gateway의 실행 구역이 정상 만료되어 Absent가 된 경우를 지원한다. 원래 설치·생성 원장·
TLS를 보존하면서 CPU gateway를 중지하고, 같은 프로젝트의 새 승인 구역으로 이어가는 경로다.
임시 차단을 재설치하거나 Absent 구역을 Ready로 덮어쓰지 않는다. GPU 반환·fence·정산 계약은 변경하지 않는다.

## 원인과 변경

기존 인계는 최초 번들의 구역에서 한 번 이동하는 경우만 지원했다. 또 CPU 유지보수는
이전 구역이 Ready이고 전역 임시 차단이 남아 있다고 요구했다. 실제 이전 scope `3a782eca`는
정상 폐쇄된 Absent97이고 원래 차단2개도 공식 철회가 끝났으므로 이 전제를 충족할 수 없었다.
이는 노드 장애나 Kubernetes 권한 부족이 아니다.

새 구현은 기존 경로에 다음 계약을 연결한다.

- `pilot_gateway_scope_handoff`: 최대8회의 같은 번들 인계 계보를 보존한다. 다음 인계의 원래 owner는
  직전 인계의 next owner와 같아야 하며, 프로젝트·클러스터·노드·자원·저장소·네트워크 범위를 늘리지 않는다.
- `pilot_gateway_scope_destinations`: 모든 폐쇄 선행 구역을 실제 DB에서 재검사한다. 원래 Apply/Done,
  ownership token·불변 계획·11객체 UID/body·revision·활성 명령/그룹을 대조한다.
  새 목적지는 기존 renderer의 Secret·읽기 전용 Role·Binding3개뿐이며 TLS bytes는 같다.
- `pilot_gateway_maintenance prepare --closed-scope`: 위의 실제 Absent 이력과 원래 `verify-removed`
  영수증을 요구하는 CPU 중지 전용 모드다. 옛 구역의 Secret/Role/Binding은 원래 CREATE 증거로
  보존하되 현재 존재한다고 요구하지 않는다. 제품·gateway namespace와 나머지 자원은 실제 UID로 확인한다.
- `resume_pilot_gateway prepare --successor-destinations-directory`: 완료한 원래 중지 이력과 정확한 다음
  인계의 목적지 원장을 연결한다. 새 구역의 현재 Ready/승인·정확한 UID, 실제 설치된 목적지·제한 접근,
  현재 중앙 release·이미지·자격과 CPU/원래 DB역할 종료 확인이 있어야 기존 CAS/기동/seal을 진행한다.

중지 모드로 복귀·GPU 실행 권한을 얻을 수 없다. 새 구역 없이 옛 만료 구역에 복귀하거나,
다른 인계 가지로 바꾸거나, 이미 철회한 차단을 존재하는 것처럼 취급하는 요청은 거절한다.
현재 권한과 원본 이력은 각 효과 전에 재검사한다. 불명확한 CAS/CREATE 응답을 자동 재발행하지 않는다.

## 내구 기록과 하위 호환

유지보수도 기존 gateway의 canonical·소유자 전용 디렉터리 검증기를 사용한다.
`/tmp` 경로만 허용하던 옛 제약을 제거해 이미 보존한 backup 경로에서 원본을 그대로 사용한다.
이는 상대 경로·symlink·다른 소유자·느슨한 파일 권한을 허용하는 변경이 아니다.

기존 단일 인계와 옛 유지보수 기록은 기존 bytes와 해시 목록으로 검증한다. 새 closed-scope 중지부터는
그 앞의 중지/부분 기동 계보와 원래 input 영수증·생성 원장 SHA도 이어서 고정한다.
원래 guard metadata·삭제 영수증·이전 sealed 기록·미확정 intent를 새 값으로 덮어쓰지 않는다.

## 운영 순서

1. 원래 gateway·생성 원장·sealed/activation과 완료된 차단 철회 원장을 보존한다.
2. 공식 새 scope owner로 새 구역을 설치하고 현재 Ready/승인·11객체 UID를 확인한다.
3. `pilot_gateway_scope_destinations prepare/execute`로 정확한 다음 인계의 목적지3개를 설치하고
   재생의 추가 CREATE0·같은 UID·동일 TLS를 확인한다.
4. `pilot_gateway_maintenance prepare --closed-scope`, 원래 두 CPU Deployment의 `step`, `verify`를 수행한다.
   replicas0이나 Pod 부재만으로 끝내지 않고 기존 실제 CPU/CRI census와 원래 분리 DB역할의 연결 종료를 확인한다.
5. 새 구역에 기존 renderer의 제한 catalog 접근을 연결한다. 현재 중앙 release에 맞는 runtime 입력과
   `--successor-destinations-directory`로 복귀를 준비하고 기존 inputs/CAS/activate/seal 경로를 사용한다.
6. 같은 설치의 공식 API/CLI로 새 Draft/placement를 확인하고 새 정상 사용자 GPU 실행을 수용한다.

개발 호스트에서 실행하는 운영 도구의 변경이다. DB migration·중앙/노드 이미지 재공급·
새 host observer/CAP·driver/reset/reboot나 별도 회계기를 요구하지 않는다.

## 이번 실제 수용

새 scope `348e6215/Ready5`와 두 폐쇄 선행 구역의 계보를 실제 read-only DB로 대조했다.
기존 sealed gateway·원래 차단 철회 영수증·현재 CPU 신원·분리 DB역할에 기반한 공식
`prepare --closed-scope`가 통과했다. 이 준비는 replicas를 변경하지 않았다.

새 구역에서 기존 Secret·읽기 전용 Role·Binding3개를 공식 Installer로 설치했다.
같은 원장 재생의 추가 CREATE0·같은3 UID를 확인했고, 별도 조회로 canonical body와
원래 TLS bytes가 같음을 대조했다. 선택35테이블은 시작 전과 모두 동일하다.
중앙·기존 gateway의 UID/spec·Secret SHA는 그대로이며 새 scope의 Pod/LWS와 실제 GPU 호출은0이다.
중앙·노드·gateway runtime 이미지를 새로 공급하지 않았고 host/driver/BPF/reset/reboot·DB migration도0이다.

계획 준비 첫 시도에서 비공개 어댑터의 파일 SHA 지정이 맞지 않아 효과 전에 중단했다.
이어 실제 보존 경로 대조에서 옛 `/tmp` 전용 제약을 확인해 위의 공통 검증기로 보정했다.
예비 출력과 원본을 보존했으며 불명확한 원격 요청을 재발행하지 않았다.

## 로컬 검증과 보존

관련10전체파일은 **321수집/321실행/321통과·신규53**이다. 겹치지 않는3프로세스로 실행했고
실패/오류/skip/중복0·pytest별 경고2다. scope 계보 위조/깊이·owner/UID 교체·승인 철회,
CPU/DB 미종료·동시 writer·CAS 응답 유실/재시작·원본 보존·옛 해시 형식과 새 복귀 제한을 검증했다.
클러스터/native는 TEST이며 실제 목적지3개 설치 검증과 구분한다.

실행 전후 Python/SQL/config 부분집합2,372 SHA를 대조했고 새 `/tmp` PG 종료를 확인했다.
Ruff/format9파일·mypy `--follow-imports=skip`6모듈을 통과했다. 이전2,490 source pin 중
검토한 운영 도구6개만 변경했고 나머지2,484개·SQL001..068·uv.lock·원본11·동결45·내구92·
원래 guard metadata·CPU 관찰 코드와 보존35DB 비기동을 확인했다.
이전 감사151참조와 이번 비공개 감사92참조를 보존했다. 전체 저장소 수집/전수·설치본-only 시험은0이다.

옛 기록 형식 호환성을 보정하기 전의 예비 회귀는 중단 출력으로 보존했다.
이 예비 실행과 개별 개발 시험은 최종321에 더하지 않는다. 로컬 시험을 실제 GPU/정산 완료로 계산하지 않는다.

## 이 구현 증분 종료 시점의 남은 실제 수용

CPU gateway의 실제 중지·새 catalog 접근 연결·복귀·seal과 현재 사용자 정책/새 Draft/placement를
완료한 뒤, 같은 새 실행의 정상 GPU 계산·원문/headACK·종료/fence·비영 중앙 정산을 검증한다.
지원 다중노드 P1, 같은 설치 P2, P3 고정 RC/전체 회귀·복원은 그대로 남아 있다.
이전 종결 사고나 원래 attempt를 재실행하지 않는다.
