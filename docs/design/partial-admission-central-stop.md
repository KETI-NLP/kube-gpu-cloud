# 부분 admission 응답 유실과 기존 중앙 취소 연결

기준 `132e5fa2` / 개발 v0.829 후속 / DB schema064. [검증](../evidence/partial-admission-central-stop-2026-10-28.json). 실제 클러스터 작업이 아닌 설치자 구현과 새 `/tmp` PostgreSQL/API/worker 시험이다.

## 원인과 변경

과거 실제 실패의 원인은 [v619 조사](first-admission-recovery-hardening-v0619.md)와 구분한다. 당시 실행은 이미 중지·LWS 삭제됐고 보조 holder도 DeadlineExceeded로 종료됐다. 현재 ExecutionUnknown은 계속 실행 중이라는 뜻이 아니라 반환·정산 미확정 기록이다. 상세 health 예외는 당시 기록되지 않아 소급 확정하지 않는다.

이번에 별도로 재현한 결함은 `OriginalServingSequence`가 전체 admission 함수의 성공 반환 뒤에만 그룹 ID를 보관한다는 점이다. 중앙 prepare와 실제 group GET이 성공했어도, 뒤이은 NetworkPolicy/route/start 응답이 유실되면 같은 살아 있는 설치자에서 `stop_group_once`가 대상을 얻지 못했다. 원래 그룹이 있었음에도 로컬 성공 receipt가 없다는 조건이 기존 중앙 취소를 막았다.

`admit_user_serving.admit`에 선택적인 trusted receiver `on_group_prepared`를 추가한다. 기존 prepare 응답의 group ID와 현재 group GET의 deployment/group ID를 대조하고 원래 actual-group 파일을 기록한 뒤, 두 ID만 receiver에 전달한다. callable 여부는 첫 HTTP/출력 생성 전에 검사하고, 반환값은 None만 허용한다. grant/readiness bool을 받지 않는다. 기존 standalone CLI 인자는 바뀌지 않는다.

통합 sequence는 이 actual receipt를 기존 exclusive/fsync transcript에 `central-stop-only`, authority=false로 기록한 뒤 사본과 불변 pin을 보관한다. 이후 admission이 실패해도 같은 process/thread의 명시적 stop에는 사용할 수 있다. 전체 성공 admission과 이 취소 대상은 분리한다. 부분 receipt로 member 관측·native bind/activation/start를 재개하거나 admission을 재발행할 수 없다. 저장 실패 뒤에는 target을 publish하지 않고 다음 효과를 중단한다.

## 기존 권한·회계 경계

취소는 기존 group→deployment→group 현재 조회와 정확한 ID 대조, 호출자의 revision/idempotency key 및 중앙 현재 권한·CAS·멱등성·원자 회계/감사를 그대로 사용한다. 새로운 stop endpoint·worker·상태 권위·회계기·SQL은 없다. 원래 host current 상실은 중앙 취소의 추가 전제조건이 아니다.

- 중앙 Create 미발행: 기존 Unissued 취소 경로가 Stopped와 hold/예약 해제를 원자적으로 판단한다.
- 중앙 Create 발행: 기존 stop은 Stopping/Delete를 거치며 ApiAbsent 뒤에도 ExecutionUnknown·Unknown hold/예약을 보존한다. 삭제·로컬 프로세스 소실을 반환 증거로 쓰지 않는다.
- stop 응답 유실·권한 거절·CAS 경합: 자동 재전송하지 않고 기존 GET-only 관찰만 한다.
- reserve/prepare 응답 유실 등으로 actual group receipt를 못 받은 경우: DB의 ID를 추측하거나 새 source/owner로 채택하지 않는다. 기존 공식 API/불변 중앙 이력으로 조사해야 한다.

새 process나 transcript가 과거 receipt/FD를 복원·채택하는 구현이 아니다. 기존 디렉터리에서 생성자 재시작을 거절하고, 별도 디렉터리의 새 sequence도 기존 target을 발견하지 못한다. 원래 부모 전체 소실 이후의 적격 복구·독립 allocation/end/fence는 여전히 별도 필수다. 과거 pilot의 Unknown180·quota·slot은 이번에 변경하지 않았다.

## 검증과 다음 작업

변경 전 실제 로컬 API에서 start commit 뒤 응답 유실/worker Create 발행 유무 두 경우 모두 stop 대상 부재를 재현했다(2실패). 최초 보조 fixture가 잘못된 policy 인자를 전달한 2실패와, 수정 후 stop 즉시 receipt의 Stopping을 최종 ExecutionUnknown으로 기대한 시험 오류 1실패는 별도 보존한다. 제품 회계 상태를 그 기대에 맞춰 바꾸지 않았다.

코드 안정화 후 서로 다른 5파일/두 묶음의 **173수집·173실행·173통과, 신규18**, 실패/오류/skip0이다. 먼저 admission/신규 부분 취소105, 이어 sequence/기존 실패 복구/FirstPilotDriver68을 실행했고 nodeid 중복0·현재 collection/JUnit exact를 확인했다. 초기/예비 결과를 합산하지 않는다. 권한 철회·CAS 경합·stop 응답 유실·원래 current 상실·그룹/target 변경·재시작·기록 실패·보수적 Unknown과 실제 로컬 CPU Popen/pipe 수명을 회귀했다. Kubernetes/native/GPU 양성은 TEST port이며 실제 클러스터 수용이 아니다. 새 `/tmp` DB teardown 뒤 pidfile 잔여0·정적 lint/format/type/diff/design 통과·보존35DB 접근0이다.

다음은 P1-O3/R2의 실제 적격 allocation/end/fence·부모 전체 상실 후 복구 경로와 합법적인 실행 조건을 해결하는 것이다. 같은 실행의 source/S1/Raw/archive/headACK·재전송/재시작/current·기존 비영 GPU/LWS 정산·지원 다중노드, 동일 설치 P2, P3/고정 RC·최종 전수는 남는다. 이번 관련 회귀를 전체 프로젝트 회귀나 GPU 수용으로 표시하지 않는다. Rancher는 이동하지 않는다.
