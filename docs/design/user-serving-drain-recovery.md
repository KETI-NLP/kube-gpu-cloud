# 사용자 추론 drain·현재 상태 관측·재시작 복구 — v0.92

기반 `a66107c`. 정상 종료 유예와 보안상 즉시 중지를 구분한다. API/CLI만으로 운영하며 일반 운영 gate는 유지한다.

## API·데이터·상태

`POST /api/v1/user-serving-deployments/{id}:drain`은 `{grace_seconds: 0..30, reason}`과 현재 배포 `If-Match`, `Idempotency-Key`를 받는다. 기존 cancel 권한(소유자 또는 해당 project manager)을 적용하며 `GET .../{id}/drain`과 Python client·`serving drain/drain-status`를 제공한다. 미제출 그룹은 기존 stop을 사용한다.

schema053의 `user_serving_drains`는 group별 한 번만 기록하는 불변 요청이다. 요청자·DB 시각·당시 배포 revision·유예 시간·이유·`min(기존 실행 deadline, 요청 시각+유예)`를 저장한다. 연장/취소/새 key 덮어쓰기를 허용하지 않는다. 배포 revision은 drain 동안 바꾸지 않고 별도 불변 요청의 존재로 새 호출을 차단한다. CAS는 진입 시 배포 상태의 경쟁을 검증하며 동일 key는 현재 drain 상태를 반환한다.

공개 drain 상태는 Draining/DeadlineElapsed/Stopping/ApiAbsent/Stopped이며 배포의 기존 Submitted/Stopping/ExecutionUnknown 상태와 함께 표시한다. ApiAbsent는 Kubernetes 객체 부재이고 물리 자원 반환이나 Credit 정산 완료가 아니다.

## 호출·권한·회계 규칙

새 요청은 witness 조회 전과 issue transaction 안에서 모두 차단한다. 이미 journal에 발행된 요청은 drain 시작 이전의 해당 group 요청이고 drain/호출/실행 기한 내이며 현재 사용자·owner·placement·route·backend·양 rank 신원이 그대로인 경우에만 결과를 반환한다. 기존 key 재조회는 새 추론을 보내지 않는다.

성공 응답으로 slot이 반환되면 worker가 즉시 기존 stop 경로로 연결한다. Unknown/Withheld slot은 종료가 확인되지 않았으므로 drain deadline까지 보존한다. 기한이 지나면 응답을 내보내지 않고 stop한다. worker/API가 재시작돼도 DB 기록으로 판단하며 요청을 다시 발송하지 않는다. 권한 철회·승인 만료·실행 기한·명시적 stop은 유예보다 우선한다. 유예는 새로운 quota/Credit 예약이나 기한 연장이 아니다. 전송된 hold는 독립 반환 증거가 없으면 Unknown이고 Charge를 생성하지 않는다.

## 현재 상태 관측·장애 복구

전용 worker는 Submitted/Run 그룹의 route 의존 객체·현재 transport 승인·LWS 소유 UID·양 rank graph를 외부 GET으로 확인한다. DB transaction은 외부 조회 동안 닫는다. 관측 완료 시 현재 그룹/실행 의향/최근 관측 position을 다시 확인하고5초를 넘은 관측은 실패로 처리한다. 최근 관측 후5초 간격을 DB 기록으로 조절하며 worker 재시작으로 baseline을 잃지 않는다.

startup의 부분 graph는 두 rank가 나타나기 전까지 허용한다. 이때 `healthy=true`와 `Pending`은 의존 객체 확인 및 startup 허용을 뜻하며 endpoint 준비 완료가 아니다. 두 UID가 모이면 고정하고, Ready를 관측한 뒤 Pending 회귀·rank 소실/교체·의존 객체 불일치/조회 실패는 보수적으로 stop한다. backend 등록에 이미 witness가 있으면 그 UID도 기준으로 사용한다. `UserHealthObserved` event에는 관측 UID·ready 여부·제한된 사유만 남기며 Secret payload·외부 오류 원문을 기록하지 않는다.

삭제는 기존 scope/소유 UID 조건을 요구한다. 다른 LWS UID는 삭제하지 않고 불확실성을 유지한다. 플랫폼은 Create를 재발송하지 않는다. Kubernetes/LWS controller 자체가 Pod를 교체할 수 있으므로 이 기능이 controller의 자동 복구를 예방한다고 주장하지 않는다. 변경된 graph를 검출하고 기존 그룹을 중지하는 경계다. 단일 worker의 주기적 읽기이며 전체 클러스터 장애 검출 시간·고가용성 SLA를 수용한 것은 아니다.

## 실제 시험 범위

[v0.91 범위](serving-placement-registry-live-review.md)와 같은 bounded CPU scope·fresh 임시 DB를 사용한다. 각 scope25bootstrap 객체, CPU1100m/1536Mi·GPU0, bootstrap900초·engine240초/시작창30초, 기존35DB 시작/migrate0·controller/webhook·host 변경0이다.

별도 drain scope는 사용자 CPU 프로그램의 응답을 최대6초 지연시켜 journal Issued 중30초 drain을 요청하고 새 호출409·기존 응답·자동 중지·Unknown hold를 대조한다. 두 장애 scope는 정상 계산과 graph 기록 후 API/worker를 재시작하고, UID를 재확인한 **해당 scope rank0 또는 rank1의 전용 `/tmp/stop-rank` marker만 기록해 사용자 시험 프로그램을 exit17로 종료**하여 재시작 후 graph 검출/중지·Create 재발송0을 확인한다. 호스트·다른 workload·controller는 변경하지 않는다. 각 scope의 bootstrap UID 정리·executor401·기존 stack 보존을 확인한다.

## 다음 구현 기준

- UW-LWS-4-account: 독립 사용량·전체 반환·fence·Credit 원장을 연결한다. API404만으로 반환/환급 금지, 누락/중복/지연 보고와 재시작에서 원장1회 검증이 선행한다.
- UW-LWS-4-gpu: 실제 사용자 GPU 모델의 양 rank 추론과 수치·사용량·전체 반환을 새 명시 범위에서 수용한다.
- scope 자동 준비·engine registry, 운영 SSO/tenant bootstrap·CLI login, 운영 DB/TLS/HA·backup restore, 장기 ETA와 선택 UI는 별도 전체 제품 범위다.

## 검증 기록의 해석

[검증 JSON](../evidence/user-serving-drain-recovery-2026-09-21.json)과 [현재 상태](status.md)에 로컬 시험·실제 scope·bundle hash·정리 결과를 기록한다. 첫 실제 drain은 새 호출 차단 후 결과 조건이 맞지 않아 실패했고 상세 응답을 보존하지 못해 원인은 미확인이다. 진단 기록을 보완한 동일6초 조건의 별도 scope는 제품 변경 없이 통과했다. 두 rank 장애 시험도 별도 scope이며 정상 계산 이후 worker를 재시작한다. 성공 재시험으로 초기 실패나 운영 SLA 미수용을 지우지 않는다.

SQL049/050/051/052의 seeded draft·OIDC mapping·billing을053으로 반복 migrate하는 회귀 시험이다. 전체 실행 그래프를 가진 운영 DB migration, 실제 SSO·HA나 GPU 모델 추론을 수용한 것은 아니다. 기존35DB는 재개하지 않는다.
