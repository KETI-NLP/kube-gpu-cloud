# v0.91 registry를 사용한 CPU 수용 범위

2026-09-21. 사용자가 허용한 테스트 클러스터 개발·CPU 시험을 이어간다. [v0.90의 구체적 자원/권한 범위](serving-composition-live-review.md)를 그대로 사용하며 새 scope와 새 임시 DB만 만든다. 각 실행25bootstrap 객체, CPU1100m/1536Mi, GPU0, Pod 최대900초·engine240초/시작창30초, 캐시 이미지/오프라인 bundle, nonroot·private TLS/SCRAM·제한된 executor·UID 조건부 정리 조건은 동일하다. 기존35DB·controller/webhook·호스트는 변경하지 않는다.

harness의 `--registry` 모드는 사용자 draft 이후 API로 profile을 publish하고 프로필 파일 편집/서버 재시작 없이 reserve→prepare한다. engine backend는 여전히 private snapshot이라 시작 후 한 번 API/worker를 재시작한다(총 process starts2). 실행 후 placement revoke로 새 호출 차단·기존 stop을 유도하고 과거 publish 요청 replay가 현재 Revoked를 반환하는지 확인한다. registry migration052는 새 임시 DB에만 적용한다.

별도 scope의 CPU sum/squares 결과20/60, invocation journal1건, frontend 차단, 철회 후 API404·Unknown Credit hold/Charge0을 대조한다. 독립 물리 반환/정산이나 graceful drain을 수용한 것으로 표현하지 않는다. 실패 로그를 보존하고 모든 새 bootstrap 객체404·발급 executor401·기존 stack 보존을 확인한다. 이번 실행의 현재 노드 상태를 사전/사후 관측하며 v0.90 상태를 현재 사실로 가정하지 않는다.
