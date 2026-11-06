# 실제 원래 bootstrap과 유지보수 차단

2026-11-06 · 기반 `53e05c39` · 중앙 `f6f4b9d8` / schema068 유지.
[현재 상태](status.md) · [검증 기록](../evidence/original-bootstrap-maintenance-cut-2026-11-06.json).

## 예약 전에 확보한 실제 기록

같은 source-bound967 설치·source4/revision10·Draft/profile generation1을 사용했다. 원래 부모 한 개가
두 실제 installer child와 응답 파이프를 유지했고, 양쪽에 bootstrap을 한 번씩 전달한 뒤 각 원래
child의 전체 사용자 이미지 검증과 `NativeExecutionBootstrapRetained`를 받았다. 기동 전 S1 header/head·
원래 namespace/PID/FD·현재 권한과 template을 검증한 뒤에만 기존 중앙 예약을 요청했다.

이는 빈 디렉터리나 순수 packet 검증이 아니라 실제 원래 수명의 bootstrap이다. 다만 S1 metadata
자체는 allocation/fence·GPU 반환·사용량 정산 권한이 아니다. 사용자 member에 bind하거나 native를
activate/start하기 전까지의 기록이며, 이 기록으로 과거 실행이나 새 정상 측정 결과를 소급 생성하지 않는다.

`prepare_serving_webhook_namespace`에도 남아 있던 `/tmp` 출력 강제를 공통 내구 생성기로 보정했다.
전용 부모/경로 pin·exclusive 생성·부모와 child fsync·현재 권한/CAS를 유지하고, 권한 검사 중 출력
경로가 교체되면 PATCH 전에 거절한다. 기존 namespace 선택 label은 이미 맞아 실제 label PATCH는 없었다.

## 실제 실행이 중단된 원인

기존 정책 슬롯2개의 원래 UID와 공식 종결된 이전 group을 대조해 재사용했다. 새 정책 슬롯은 만들지
않았다. 중앙 reserve→prepare→route→start와 정책 CAS3을 완료했고 새 LWS/leader StatefulSet도 생성됐다.
그러나 StatefulSet의 Pod CREATE는 남아 있던 유지보수 `ValidatingAdmissionPolicy`가 거절했다.

정책 generation은 `eb8d43f5-daff-453e-aaf4-21aef5585e7f`다. 해당 정책은 특정 과거 실행만이 아니라
개발 클러스터의 NVIDIA resource와 `gpu-platform-scoped` Pod 생성을 차단한다. 따라서 holder의
CPU 준비 성공이나 placement 의존성 조회 성공은 사용자 Pod admission 성공을 뜻하지 않았다.
이 차단을 예약 전에 확인하지 못한 것은 이번 실행 준비의 누락이다. Kubernetes 권한 상향이나 새 GPU가 필요한 문제가 아니다.

새 group은 `cc0faedb-57e3-4c1d-a9ff-fde8e68c402c`, deployment는
`bba1ce3c-b184-4cb2-a77c-84b9c365351d`다. 실제 사용자 Pod·NRI source/observer·native activation/start·
GPU 계산은0이다. 공식 중앙 Stop 뒤 group은 `ApiAbsent`지만 **예약GPU2와 Credit780 microcredits는 Unknown**이다.
provisional/finalized 사용료는0이며, Pod 부재나 bootstrap 종료만으로 이 보류를 해제하지 않았다.

## 원래 응답과 종료의 실패 처리

확인된 admission 거절 뒤 자기 caller PID에만 SIGINT를 보내 관찰 진행을 중단했다. native 자식이나
프로세스 그룹에는 신호를 보내지 않았다. 원래 `poll` 응답 하나가 남아 있는 상태에서 close를 호출해,
앞쪽 child는 닫혔지만 뒤쪽 close는 wire 전에 거절되면서 FIRST 표식만 남는 결함이 드러났다.

같은 caller/파이프에서 원래 poll 응답을 소비하고, `close`가 effects 집합에 없음을 확인해 기존
FIRST-only 저수준 경로로 **아직 보내지 않은 close 한 번만** 전달했다. 두 원래 structured terminal의
FD 종료·namespace 복원·자격 제거·runtime 미시도와 각 exit0을 확인했다. wrapper의 부분 close 기록을
완료 이력으로 덮어쓰지는 않았다. borrowed FD를 재생성하거나 새 PID를 원래 owner로 채택하지 않았다.

재발 방지를 위해 port는 pending 응답이 있으면 close 표식을 소비하지 않으며, paired sequence는
두 port 모두 pending이 없는지 먼저 검사한 뒤에만 어느 한쪽의 close를 시작한다. 이미 전송한
close의 응답 유실은 기존 FIRST-only·같은 응답 관찰 계약을 그대로 따른다. 자동 close 재전송은 없다.

실제 S1 metadata2개의 SQLite 원문24,576바이트를 읽기 전용으로 대조해 개발 호스트 backup에도
보존했다. 원래 node S1과 source119파일/키/epoch는 그대로다. 임시 holder2/정책2는 UID/RV 조건으로
정리했고 system quota0이다. 자기 로컬 터널·자격 사본도 정리했으며 원래 kubeconfig는 보존했다.

## 관련 회귀와 보존 검증

최종 고정 소스의4전체파일231수집/실행/통과와 유지보수 전체파일44수집/실행/통과를 고유 합산해
**5파일275·신규6·실패/오류/skip/중복0**을 수용했다. 각 실행의 경고는2건이다. 원래 pending-close
재현4실패→보정 후4통과와 예비25/170은 최종에 더하지 않는다. 새 close 보정의 실제 native 재시험은 아직이다.
최종2,468 source SHA·Ruff/format6파일·mypy3파일(`follow-imports=skip`)을 대조했다.

실제35테이블 중 새 실행 관련14개가 변경됐고 원장·정산·source·기존 권한/scope 등15개 보호 테이블과
기존 사고 group은 불변이다. Credit hold는 initial/unconsumed780, provisional/finalized0이다.
SQL001..068/lock·원본11/동결45/내구92·보존35DB 비기동과 기존 CPU pilot 스크립트를 유지했다.
이번 전체 저장소 수집/전수 실행은0이며 과거35,652는 수집만이다.

## 다음 필수 구현과 검증

1. 원래 유지보수 설치 원장·현재 UID2를 사용하는 공식 종료를 사전 절차에 연결한다. 원래 metadata
   사본과 current UID 검증은 완료했지만 guard 삭제는 아직 하지 않았다. 종료와 새 실행의 경합도 검증한다.
2. 이번 실제 기동 전 중단의 내구 기록과 기존 중앙 usage/release·원장/Credit을 연결하는 공식 복구
   경로를 수용한다. `Unknown` 보류는 그 전까지 유지한다. 빈 S1·Pod404·조회 누락으로 반환/fence를 추정하지 않는다.
3. 복구 후 새 원래 수명에서 같은 GPU 정상 계산→원문/head/ACK→종료/차단→비영 중앙 정산을 수용한다.
   새 scoped 자격은 실제 bootstrap과 기존 허용 실행/정리 시간을 포함하도록 유효기간을 맞춘다.
   실행 시간·현재 권한 검사를 완화하거나 살아 있는 frame의 자격 파일을 교체하지 않는다. 이번 Pod 거절 원인은 자격 만료가 아니다.
   완료 layout/키/CNI·빈 mount 최초 준비·source 회전·이전 사고/driver/reboot를 반복하지 않는다.
4. 지원 다중노드/장애→동일 설치P2의 공식 사용자 여정/부분 종료 재개→P3 비영 원장 복원·운영/고정RC·최종 전수로 종료한다.

첫 배포판은 미완료다. 이번 실제 bootstrap과 보존된 실패 기록은 정상 GPU 수용이나 비영 정산 완료가 아니다.
