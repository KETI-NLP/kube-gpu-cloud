# 원래 사고 대상의 현재 Kubernetes 차단 검증

2026-11-04 · 기반 `4090a7c3` · v0.829 후속 / schema067 유지.
[현재 상태](status.md) · [호출 실행 신원](incident-invocation-cut.md) ·
[검증 기록](../evidence/incident-admission-observation-2026-11-04.json).

원래 사고 namespace에서 기존 GPU 차단 정책의 실제 거절을 확인했다.
첫 요청은 namespace의 Pod Security Admission restricted 정책이 먼저 거절했다.
검사용 Pod를 비루트·권한 상승 금지·ALL capability drop·RuntimeDefault로 보정한 뒤,
GPU 자원 요청과 전용 runtimeClass 요청 모두 원래 guard의 정확한 generation 메시지로 거절됐다.
보안 정책이나 RBAC를 완화하지 않았으며 실제 Pod는 생성하지 않았다.

## 관측 범위와 권한 경계

`scripts/inspect_incident_admission.py`는 기존 admission 도구의 정책 생성식·현재 자격 FD·
신원 조회·SSAR·서버 dry-run 거절 판정을 재사용한다. 새 정책이나 원래 생성 journal을 만들지 않는다.
이미 알려진 policy와 binding UID를 명시하고 현재 객체의 의미를 대조하므로, 읽기 관측에 필요 없는
과거 생성 이력이나 변경 권한을 요구하지 않는다. 변경·정리에는 기존 원래 생성자 절차가 계속 필요하다.

입력 사고 계획의 SHA·cluster/namespace/node UID·rank·architecture와 false 권한 flag를 검증한다.
각 검증 구간의 앞뒤에서 현재 인증 신원·cluster·namespace와 guard 두 개의 UID/RV/generation/spec,
비삭제 상태·policy type checking, 노드 UID/boot/architecture를 대조한다.
GPU와 runtimeClass 요청의 서버 dry-run은 각각 해당 generation의 Forbidden 메시지가 있어야 통과한다.
PSA·quota·RBAC의 다른 Forbidden이나 timeout은 성공으로 취급하지 않는다.
관측은 단조 시계 120초 이내로 제한하고 시작·종료 UTC와 원문 결과를 기록한다.

노드 heartbeat RV·cordon·taint·Ready 상태는 이 admission 관측의 일치 조건이 아니다.
이 도구는 실제 작업을 배치하거나 driver의 건강을 확인하지 않으므로 불필요한 유지보수 조건을 추가하지 않는다.
guard RV나 원래 node boot가 바뀌면 이전 구간은 거절하고, 과거 출력을 덮어쓰지 않고 새 구간을 관측한다.

출력은 `incident-current-admission/v1`의 서명 없는 운영자 관측이다.
`admission_denial_observed=true`는 해당 구간의 두 요청 거절만 뜻한다.
`creation_history_verified`, `central_plan_current_verified`, `host_fence_verified`와 기존 8개 권한은 false다.
직접 host 실행·이미 발행한 명령·기존 프로세스의 종료나 GPU 소유권 회수는 이 출력으로 증명하지 않는다.

## 공식 실행 방법

운영자 소유 0700 디렉터리의 0600 사고 계획 파일과 유효한 kubeconfig를 준비한다.
기존 정책 generation과 이미 확인한 두 UID를 사용하고 출력은 새 절대 경로를 지정한다.
같은 명령을 다시 실행해도 기존 출력은 덮어쓰지 않는다. kubeconfig나 원문을 저장소에 커밋하지 않는다.

```bash
python -m scripts.inspect_incident_admission \
  --incident-plan /PRIVATE/incident-plan.json \
  --kubeconfig /PRIVATE/kubeconfig \
  --subject EXPECTED_SUBJECT \
  --generation ORIGINAL_GUARD_GENERATION \
  --policy-uid ORIGINAL_POLICY_UID \
  --binding-uid ORIGINAL_BINDING_UID \
  --runtime-class gpu-platform-scoped \
  --probe-image invalid.local/not-pulled:dry-run \
  --output /PRIVATE/NEW-observation.json
```

고정 public Pod 사양만 서버에 전송하며 실제 image pull이나 container 실행은 없다.
원래 사고 계획을 조회할 공식 중앙 코드가 아직 설치되지 않은 환경에서는 역사 계획으로 대상 신원을
대조할 수 있지만, 그 결과를 현재 중앙 계획 심사로 사용해서는 안 된다.
최종 사고 처리자는 최신 중앙 계획과 현장 증거를 다시 결속해야 한다.

## 실제 결과와 로컬 회귀

2026-11-04 03:06:59.762752–03:07:03.296049 UTC의 3.533초 구간에서 원래 사고 project namespace,
workstation1과 Spark, 기존 policy/binding의 동일 신원을 확인했다. 성공 구간의 실제 요청 28건에는
GET·신원/권한 조회와 서버 dry-run 2건만 있다. 두 dry-run은 정확한 guard 거절로 끝났다.
앞선 PSA 거절 1건과 로거 text/bytes 오류는 별도 실패 기록으로 보존하며 성공에 가산하지 않는다.
역사 계획 SHA `9e62833fe30c9e9dd975b680fa1f56099e738099fe5abdaf5aabc1bdd58e2d42`를 사용했으며
현재 중앙 계획 검증은 false다. 실제 host/GPU/DB·Unknown/Credit/slot 변경은 없다.

고정 관련 5개 전체 파일은 **232수집·실행·통과**이며 신규 62건이다.
수집과 JUnit의 정확 ID, 전후 2,308개 source SHA, Ruff/format 4파일·mypy 2파일을 대조했다.
실패·오류·skip·중복은 0이며 전체 **35,332건은 수집만** 했다.
새 시험은 명시적 합성 TEST 포트이며 실제 클러스터 증거와 합산하지 않는다.
기존 4개 dry-run 모드 시험에는 PSA restricted 사양 단언을 추가했다.

최종 회귀는 기존 system Python 3.12.3 환경에서 수행했다.
Conda Python 3.12.10의 예비 관련 232통과 뒤 전체 수집은 `os.pidfd_open` 부재로 5파일 오류였다.
제품의 Linux 조건을 완화하지 않고 정상 지원 환경으로 옮겨 전체 수집을 완료했으며 예비 통과는 미가산이다.
SQL001..067/uv.lock·원본11/동결45·원래92 SHA쌍을 보존했고 보존35DB·로컬 PostgreSQL은 실행하지 않았다.
기존 node observer 시험의 자기 SQLite journal은 임시 디렉터리에서 검증했다.

## 다음 필수 작업

이번 실제 admission 관측을 완료 작업으로 취급하고 새 승인·설치·동일 관측을 반복하지 않는다.
다음은 원래 구세대 명령과 host 실행 경로의 차단, 유지보수 이력·현재 source/driver 증거를 결합한
장치 재수용, 독립 최종 심사와 기존 중앙 운영 부담·hold/quota/호출 slot의 원자 사고 종결이다.
필요한 제품 공급과 보존 자료 복구 준비를 묶어 같은 장치에서 적용한 뒤,
새 실제 GPU 실행의 비영 정상 정산·다중노드 → 동일 P2 → P3/RC로 진행한다.
admission 거절이나 사고 종결을 정상 GPU 정산 성공으로 바꾸지 않는다.
