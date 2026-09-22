# v0.170 S1 pilot 첫 UID 조건부 DELETE 로컬 포트

2026-09-23 KST, 기반 `a89419c`, schema057.
[8객체 설치 UID 저널](nri-s1-pilot-eight-object-uid-journal.md)과
[한 객체 CREATE 포트](nri-s1-pilot-one-object-create-port.md)를 잇는
별도 private SQLite `S1PilotDeleteJournal` 및 `delete_first_pilot_object`를
추가했다. 이 포트는 역순 rollback의 **첫 Job 한 건**만 다룬다.
사전 준비된 system·trial Namespace 자체는 삭제하지 않는다.

삭제 저널은 설치 시도 UUID, manifest/target digest, 8개 CREATE 응답의
불변 event head, 첫 삭제안 digest에 묶인다. 여덟 응답이 모두 내구화되지
않았거나 CREATE 결과가 Unknown이면 파일 생성 전 중단한다. DELETE intent에는
정확한 path, `Foreground` [DeleteOptions의 UID precondition](https://kubernetes.io/docs/reference/kubernetes-api/definitions/delete-options-v1-meta/)을
원문 보존하고 fsync되는 불변 hash chain에 먼저 기록한다. 같은 저널을
재개해도 미응답 intent를 재전송하지 않는다. 현재 cluster/두 namespace/Node
신원과 여덟 객체 UID, 대상 Job의 GVK·UID·삭제 상태를 GET으로 대조한 뒤
현재 주체와 해당 이름의 DELETE SelfSubjectAccessReview를 확인한다.
그 다음 주입 API port의 `delete_with_status`로 UID-precondition DELETE를
한 번만 요청한다. 정상 reply 상태·본문을 보존하고 Job 이름 GET 및 전체
신원·이름 snapshot을 다시 확인한다.

[Kubernetes Job DELETE API](https://kubernetes.io/docs/reference/kubernetes-api/batch/job-v1/)의
응답이 성공이어도 Pod·CRI/NRI·host socket·자식 잔존은 별도 문제다. 이 포트의
`NameAbsentAtInstant`는 API 이름 부재 관측일 뿐 GPU 물리 반환, 재실행 차단,
Unknown 예약·Credit·호출 slot 해제 또는 원장 정산 권한이 아니다. 202와
동일 UID 존재도 보류하며 409·응답 유실·잘못된 reply·교체 UID·Node drift는
재시도 없이 중단한다. 삭제 저널의 `cleanup_complete=false`,
`gpu_released=false`, `delete_authorized=false`는 고정이다. 다음 일곱 객체는
앞선 삭제의 독립 부재·자식 inventory/host 영향 검증 전 자동 진행하지 않는다.

실제 `KubernetesHTTPS`에는 `delete_with_status`와 두 namespace pilot
transport/승인 gate가 연결되지 않았다. `api.scope_verified`는 합성 port의
주장일 뿐 독립 TLS·현재 관리자 승인 증거가 아니다. H200의 전용 격리 node·
두 namespace·Node GET 권한, registry/managed DB, host NRI 영향과 복구 범위가
확정되기 전 live DELETE는 금지한다. 실제 cluster/host/DB/GPU·중앙 회계에는
접촉하지 않았다.

다음 필수 티켓은 독립적인 child/host cleanup 증거와 나머지 일곱 객체의
순차 UID rollback 경계, 이어 정확한 격리 pilot·자격/권한/공급망 승인 후
실제 S1 canary→독립 source 원문→기존 중앙 usage/release·원장·Credit 수용이다.

[검증 JSON](../evidence/nri-s1-pilot-first-uid-delete-port-2026-09-23.json):
관련 8파일 **192/192 통과**(경고2), 전체 **4,521건 수집만** 했다.
S1 `NotReadyForApproval`, P1-O3/V1/V2·P2·P3 미수용이다.
