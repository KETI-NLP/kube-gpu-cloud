# S1 UID rollback 오프라인 검토 — v0.127

삭제안의 의존 순서는 입력 manifest 배열을 섞어도 Job/DaemonSet·권한 객체 다음에 Namespace가 오도록 고정한다. 삭제 응답이 404여도 별도 조회에서 같은 UID가 보이면 `StillPresent`로 남긴다.

2026-09-22. [읽기 전용 사전점검](nri-s1-readonly-preflight-contract.md) 이후에도 실제 S1 설치는 `NotReadyForApproval`이다. `nri_s1_rollback.review_rollback`은 기존 10객체 reviewer와 등록 cluster/node/boot·manifest digest를 먼저 재검사하고, 호출자가 제시한 CREATE 응답의 객체별 UID·요청 digest를 대조한다. 이 응답은 **주장(claim)** 이며 설치기가 남긴 내구 원장이나 실제 API 서버 응답이라는 증거가 아니다. 함수는 API에 접속하지 않고 아무것도 삭제하지 않는다.

모든 응답이 있을 때만 역순 `DELETE` 형식과 Kubernetes `DeleteOptions.preconditions.uid`, `Foreground` 전파를 출력한다. 앞 객체의 부재와 자식 상태를 독립 확인한 뒤 다음 단계로 넘어가야 하고 namespace는 자식 inventory를 확인해야 한다. 응답 유실·부분 생성·재시작에서는 이름의 GET/404로 빈 UID를 채우지 않고 삭제안 전체를 보류한다. 중복 UID·이름/manifest/request digest·cluster/node/boot 불일치는 거절한다. `delete_authorized=false`, `claim_is_durable_install_proof=false`, `cleanup_complete=false`는 항상 고정이다.

`classify_delete_response`는 모의 200/202/204도 독립 상태 확인 전에는 pending, 404는 missing/unobserved, 409는 precondition conflict로 분류한다. 현재 UID가 기대 UID와 다르면 교체 객체 보호로 분류한다. 어느 응답도 GPU 물리 반환·Unknown 예약/Credit/호출 slot 해제나 중앙 정산을 뜻하지 않는다. 실제 중단/rollback에는 CREATE intent·response의 내구 원문, 현재 주체/권한과 UID 대조, Pod/CRI·NRI 연결 종료, 다른 workload 영향, 자식 잔존·증거 보존을 별도로 확인해야 한다. 이 검토기는 이를 대체하지 않으며 apply/delete 경로가 없다.
