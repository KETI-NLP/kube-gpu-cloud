# S1 CREATE intent·응답 내구 저널 — v0.130

2026-09-22. [S1 dry-run 단계](nri-s1-server-dryrun-contract.md)와 [오프라인 rollback 검토](nri-s1-rollback-review-contract.md) 사이의 로컬 기록 공백을 좁힌다. `S1InstallJournal`은 호출자가 사전 생성한 owner 0700 디렉터리에 owner-only SQLite 파일을 만들고, 등록 cluster/node/boot·manifest digest·attempt UUID를 불변 scope로 고정한다. 각 CREATE 후보의 canonical request와 digest를 `Intent`, 반환된 전체 API 객체·UID를 `Response`로 순차·hash-chain 이벤트에 기록한다. SQLite `BEGIN IMMEDIATE`·`synchronous=EXTRA`·불변 update/delete trigger를 사용하고 재개방 때 scope·순서·hash·응답 identity를 다시 검증한다. 같은 UID 사용자에 의한 DB 전체 교체까지 인증하는 외부 서명/앵커는 없다.

안전한 생성 순서는 Namespace→ServiceAccount/ConfigMap→Role/ClusterRole/Binding→DaemonSet→gate가 있는 Job으로 고정한다. intent를 내구화한 뒤에는 응답을 잃은 요청을 **UnknownRequestOutcome**으로 유지하며 같은 요청을 자동 재전송하지 않는다. 선행 응답이 없는 동안 다음 CREATE intent도 기록하지 않는다. 같은 응답 replay는 멱등이고 UID·본문이 다른 응답은 충돌이다. 쓰기 실패 중간에는 SQLite transaction을 rollback한다. 10개 응답이 다 있어야 기존 UID-precondition rollback reviewer에 후보를 넘기며, 그 reviewer의 `delete_authorized=false`를 바꾸지 않는다.

이 모듈은 Kubernetes credential·POST/DELETE, 실제 CREATE 응답의 출처 인증, host NRI 설치, CPU gate 해제, 물리 GPU 반환이나 중앙 원장·Credit 조작을 제공하지 않는다. 호출자가 넣은 응답은 로컬 저장된 **주장**이므로 독립적인 실제 생성 UID 소유·자식/CRI/NRI 상태·현재 권한 확인 없이는 설치/rollback 증거가 아니다. 개발 호스트의 새 `/tmp` SQLite fixture에서만 시험했고 기존 보존 DB는 열거나 migrate하지 않았다. 실제 대상 범위·권한·공급망·PSA/admission/타 workload 영향을 검토하기 전 S1은 `NotReadyForApproval`이다.
