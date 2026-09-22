# S1 NRI 단일 시도 실행기와 검토 전용 후보 — v0.124

2026-09-22. 기존 [S1 신원·오프라인 검토](nri-s1-offline-review-contract.md)를 실행 진입점까지 잇되, **실제 설치·plugin 등록·allocation/fence 권한은 아직 없다.** 이 문서는 구현 계약이고 실제 클러스터 증거가 아니다.

`gpu-platform-nri-canary`는 최대 300초의 단일 세션만 실행한다. 고정 `workstation1`/전용 ServiceAccount 신원 조회, 현재 boot/registration/key/outbox 검사를 완료한 뒤 outbox의 `canary-attempt` 파일을 `O_EXCL`·fsync로 확정한다. 이후에만 `/run/nri/nri.sock`가 symlink 아닌 소켓인지 검사하고 한 번 연결한다. EOF/종료 Gap은 기존 내구 outbox에 남는다. 같은 journal에서 프로세스·DaemonSet이 재시작되어도 표식 때문에 소켓 재연결은 거절된다. 표식 직후 실패하면 그 source는 소모되며 자동 재시도를 하지 않는다. 새 실험은 새 source 등록/키/별도 journal과 범위 재검토가 필요하다. CLI는 업로드·ACK·정산을 수행하지 않는다.

`gpu-platform-nri-s1-render`는 owner-only registration 파일, 두 개의 digest 이미지 참조와 CA SHA256을 받아 `{review_only:true,objects,review}` JSON을 stdout으로 출력한다. 10개 객체는 두 Namespace, SA, 불변 registration ConfigMap, `workstation1` DaemonSet, 좁은 Role/Binding·ClusterRole/Binding, 같은 노드 affinity의 GPU 0·scheduling gate·300초 CPU Job이다. DS 진입점과 인수는 현재 CLI와 연결되고 key/registration/outbox는 사전 생성 host journal을 가리킨다. 출력 최상위는 Kubernetes List가 아니며 바로 apply할 수 없다. 오프라인 reviewer는 command/args/selector, 이미지 digest, 두 hostPath, 권한 범위를 검사한 뒤에도 `apply_authorized=false`, `uid_guarded_rollback_ready=false`를 반환한다. 공급한 digest의 실제 이미지/SBOM/실행 가능성은 검증하지 않는다.

설치 후보가 요구하는 노드 영향은 NRI host socket plugin 등록과 `10001` 소유 private journal/키/registration, SA token 및 API egress, `selfsubjectreviews create`, `kube-system get`, `workstation1 get`, hostPath를 허용할 Pod Security Admission이다. 기본 projected ServiceAccount token이 현재 non-root 프로세스와 기존 HTTPS transport의 owner-only token 조건을 만족하는지도 미검증이다. 별도 토큰 취급·투영 모드 결정 없이 후보를 실행 가능하다고 주장하지 않는다. 현재 socket owner/mode, journal 경로 존재·소유권, namespace 이름 충돌, 실제 PSA·RBAC, 다른 workload 지연, OCI 이미지/보안 자료, 서버 dry-run도 확인되지 않았다.

실제 S1을 시작하려면 현재 cluster/node UID·boot와 승인 범위를 먼저 읽고, 이미지·SBOM·정확한 manifest/server dry-run, 토큰/소켓/journal 권한, Pod Security/네트워크, 생성 전 이름 충돌과 영향 범위를 증빙해야 한다. 생성 객체의 실제 UID를 기록한 뒤 UID가 같은 객체만 중단·정리하는 계획을 승인 범위와 대조한다. 이름만 적힌 reviewer의 rollback 후보는 삭제 권한이 아니다. CPU Job gate 해제 역시 명시적 별도 결정이다. 실패해도 중앙 Unknown/Credit/slot을 timeout 또는 SQL로 해제하지 않는다.

로컬 fake API·합성 등록·후보, socketpair/SQLite·임시 PostgreSQL 시험은 live NRI 원문·현재 node UID·GPU allocation/물리 반환이나 중앙 사용량 정산을 증명하지 않는다. 기존 중앙 usage/release·원장·Credit는 수정하지 않았다. 다음은 토큰·이미지 artifact와 서버 검증을 완성하고 실제 승인 범위와 대조하는 작업이며, 독립 allocation/fence/full release는 P1-O3에 남는다.
