# 유지보수 차단 사전 검사와 종료 확인

2026-11-06 · 기반 `8116b7d4` · 중앙 `f6f4b9d8` / schema068 유지.
[직전 실제 중단](original-bootstrap-maintenance-cut.md) · [현재 상태](status.md) ·
[검증](../evidence/maintenance-admission-exit-2026-11-06.json).

현재 원래 기동 전 사고는 [실제 원문과 중앙 결정](incident-pre-native-installed-probe.md)으로
ResolvedOperatorBorneUnmeasured 종결됐다. GPU예약2/Credit보류780μC·연결quota6개만 반환했고 과거 Unknown과
영구 retirement는 보존했다. 아래 최초 시험 때의 Unknown은 당시 상태이며, 같은 사고 복구를 다시 수행하지 않는다.
11월7일 [원래 UID 조건 철회와 새 scope 수용](maintenance-exit-new-scope.md)에서
guard2 철회와 `verify-removed/probe-open` 실제 성공을 수용했다. 아래의 유지/거절은 최초 시험 이력이며
현재 승인 대기가 아니다. 실제 GPU·비영 정산은 여전히 별도 필수 수용이다.

## 예약과 실행 요청의 사전 검사

`admit_user_serving`은 기존 placement·예산·정책 슬롯 검사 뒤, reserve 직전에 Kubernetes의
유지보수 Policy·Binding 목록을 읽는다. 이후 prepare·각 NetworkPolicy CAS·route·start 직전에도
원래 실행 주체의 현재성 검사와 유지보수 목록 조회를 반복한다. 조회 거절·불완전 pagination·중복·
잘못된 신원과 남아 있는 유지보수 객체는 다음 변경을 막는다. 일부 설치나 철회 중인 정책도 통과시키지 않는다.

검사는 기존 이름 접두사·maintenance-generation annotation·Binding의 policyName으로 플랫폼의
임시 유지보수 객체를 식별한다. 무관한 보안 정책을 제거하거나 모든 admission을 허용한다고 선언하지 않는다.
목록 조회에 필요한 읽기 권한이 없으면 fail-closed하며 새 권한을 자동 부여하지 않는다.

이 조회는 예약·Pod CREATE와 원자적인 분산 lease가 아니다. 마지막 조회 뒤 정책이 바뀌거나
다른 admission이 거절하면 여전히 중단될 수 있다. 이미 커밋된 예약·보류는 자동 반환하지 않고
원래 transcript와 현재 중앙 상태로 정상 또는 공식 사고 복구를 수행한다. 동일 출력의 재실행으로 재예약하지 않는다.

## 공식 종료와 재개 확인

기존 `pilot_maintenance_admission remove`는 원래 생성 원장·session/body·현재 권한·UID/RV와
내구 DELETE intent를 사용한다. 이번 변경은 이 삭제 계약을 바꾸거나 자동 철회를 추가하지 않는다.

새 `verify-removed`는 원래 DELETE intent와 absent receipt가 모두 일치하고, 현재 같은 객체 이름이
없는지 확인한다. receipt가 없으면 새로 만들지 않는다. 응답 유실은 기존 `remove`의 같은 원장
GET-only 재개로 먼저 대조해야 한다. 다른 UID의 재생성·권한 철회·원장 경로 교체는 거절한다.

새 `probe-open`은 위 종료 확인과 현재 전체 유지보수 목록 검사를 거친 뒤 CPU·GPU·scoped·init-GPU
Pod를 **서버 dry-run만** 수행한다. 완료 뒤 목록과 원래 종료 기록을 다시 확인한다. 실제 Pod나 GPU
계산을 생성하지 않으며, 결과는 물리 반환·fence·사용량 정산·Unknown 해제 권한이 아니다.

```bash
python -m scripts.pilot_maintenance_admission verify-removed \
  --directory ORIGINAL_RECORD_DIRECTORY --kubeconfig KUBECONFIG --plan-sha256 PLAN_SHA256
python -m scripts.pilot_maintenance_admission probe-open \
  --directory ORIGINAL_RECORD_DIRECTORY --kubeconfig KUBECONFIG --plan-sha256 PLAN_SHA256 \
  --probe-namespace PRESERVED_NAMESPACE --probe-image APPROVED_IMAGE
```

대문자 인자는 원래 기록과 현재 검증한 값으로 지정한다. 과거 native PID/FD를 새 프로세스에 채택하는 명령이 아니다.

## 실제 개발 클러스터 결과

새 사전 검사가 기존 유지보수 정책을 예약 전에 거절했다. 공식 원장 검증과 서버 dry-run4개에서
CPU는 허용, GPU·scoped·init-GPU는 원래 정책으로 거절됐다. 실제 Pod·GPU·호스트·DB 변경은0이며
선택35테이블·Secret·노드 boot·제품/gateway·scope 신원과 원래 metadata를 유지했다.
새 `verify-removed/probe-open`의 실제 성공 검증은 아직이다. guard가 남아 있는 현재의 `verify/probe`와 구분한다.

정책2개의 실제 철회 요청은 실행 환경 자동 안전 검토가 클러스터 전체 보안 제어 삭제로 거절해
프로세스 생성 전에 중단했다. 삭제 요청은 전송되지 않았고 우회하지 않았다. 정확한 두 객체와
클러스터 전체 GPU/scoped admission 영향에 대한 사용자 확인을 요청했다. 이는 더 높은 kubeconfig 요청이 아니다.

당시 group `cc0faedb-57e3-4c1d-a9ff-fde8e68c402c`의 GPU2·Credit780μC는 Unknown이었다.
공식 incident GET과 읽기 전용 DB 스냅샷에서 실제 grant1건, grant generation1과 취소된 workload generation2를 확인했다.
따라서 NoGrantIssued 처리나 Pod 부재·빈 bootstrap S1을 근거로 해제하지 않는다. 기동 전 운영 pin·
return·usage report·settlement는 각각0이며, 이전에 종결된 사고를 다시 열거나 그 증거를 새 사고에 대입하지 않는다.

## 관련 검증

관련3전체파일에서 최종 고유225사례·신규33을 수용했다. 최초225실행은223통과/시험 단언2실패였다.
공통 비공개 파일 도구가 누락된 receipt를 ValueError로 정규화하는 계약에 맞춰 시험 단언만 보정하고,
유지보수 전체71개를 다시 수집/실행/통과했다. 제품과 나머지 시험 소스가 같아 공통154+최종71로 계산한다.
각 실행의 경고는2건이며 최종 실패/오류/skip/중복은0이다. 고정2,468 SHA·Ruff/format4·mypy2를 대조했다.
감사58참조와 이전 실제 bootstrap 감사311참조를 대조했다. 전체 저장소 수집/전수 실행은 이번0이며 과거35,652는 수집만이다.

## 다음 필수 작업

정확한 범위의 실제 정책 철회와 원래 기록 기반 종료 확인은11월7일 완료했다.
만료된 scope의 Absent97을 보존하고 새 Ready5 scope를 준비했으며, 다음은 기존 gateway의 새 scope 인계다.
기동 전 중단의 적격 원문/
현재 자원·장치 결과와 중앙 원자 사고 결정은 이미 실제 수용했다. 같은 보류 해소를 반복하거나
driver/reset/reboot를 기본 절차로 만들지 않는다. 중단 뒤 원래 intent/응답과 현재 API의 대조는
[공식 조회 명령](admission-restart-inspection.md)을 사용하며 자동 재실행/해제하지 않는다.

이후 같은 GPU 정상 계산·원문/head/ACK·종료/차단·비영 정산과 예약 반환, 지원 다중노드 P1,
동일 설치 P2 사용자 여정, P3 복원/운영·고정RC/전수 검증이 남아 있다. 첫 배포판은 미완료다.
