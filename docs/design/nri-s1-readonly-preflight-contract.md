# S1 노드·클러스터 읽기 전용 사전점검 — v0.126

2026-09-22. [S1 이미지·토큰 후보](nri-s1-image-token-contract.md) 다음의 독립 로컬 구현이다. 설치 준비를 판정하는 도구가 아니라, 정확한 대상에서 채워야 할 증거의 좁은 조회 포트다. 현 [설치 검토](allocation-source-install-review.md)의 S1 `NotReadyForApproval`은 유지한다.

`gpu-platform-nri-s1-host-preflight --registration-file <owner-only file>`은 등록 source ID·boot와 고정 `/run/nri/nri.sock`, `/var/lib/gpu-platform/boundary-observer/<source-id>`의 **메타데이터만** 읽는다. 소켓·상위 경로 symlink/UID10001 POSIX 접근, journal 0700·UID10001, 등록/key regular owner-only·크기, outbox/`canary-attempt` 부재, 로컬 `/proc` boot 일치를 검사한다. key bytes를 읽거나 소켓에 connect하지 않고 파일 생성/chmod도 하지 않는다. 출력의 `posix_snapshot_passed`는 ACL·SELinux/AppArmor·실제 connect 가능성, projected token 가독성, registration/key 내용·outbox head 또는 실행 호스트의 Kubernetes Node 신원을 증명하지 않는다. `host_node_identity_verified=false`와 `install_authorized=false`는 불변이다. CLI는 경로·UID를 인자로 바꿀 수 없고 임시 경로 주입은 단위 시험 내부에만 있다.

`inspect_cluster(api, registered, items)`는 오프라인 manifest reviewer를 먼저 통과시킨 뒤 명시 API port로 **GET만** 수행한다. `kube-system` UID, workstation1 Node UID·boot·Ready·runtime을 registration에 대조하고 후보10객체의 정확한 이름을 조회해 충돌 UID를 나열한다. 404는 그 순간 이름이 없었다는 사실만 뜻하며 create/삭제/반환 권한이 아니다. 403·응답 불량·node UID/boot 불일치는 거절한다. 관리자 credential의 주체, 실제 SA RBAC, Pod Security, 네트워크, server-side dry-run은 확인하지 않는다. 다른 네임스페이스의 workload 상태·지연도 별도 조사다. 이 포트는 현재 자격을 취득하거나 클러스터에 POST/PATCH/DELETE하지 않으며 `install_authorized=false`다.

개발 호스트 `san-Precision-5820-Tower`에는 NRI 소켓이 없고 이 호스트는 설계 대상 workstation1이 아니다. 그래서 실제 노드·cluster를 이번 코드 시험에 접촉하지 않았다. 합성 registration/fake API와 임시 AF_UNIX socket의 통과는 물리 GPU 반환, live source/승인, 현재 대상 snapshot이 아니다. 실제 사전점검은 현재 node UID/boot와 정확한 접속 자격·허용 조회 범위를 확인한 뒤 각 대상에서 별도로 해야 한다. 생성 객체 UID 기록과 UID precondition을 이용한 중단·rollback은 이 조회만으로 만들 수 없으며, 기존 원장·Credit/Unknown 예약을 해제하지 않는다.
