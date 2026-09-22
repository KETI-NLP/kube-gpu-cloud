# v0.163 S1 새 pilot 대상 신원 확인 포트

2026-09-23 KST, 기반 `ecd0ca1`, schema057. 과거 `local/workstation1`에 고정된
`scripts/probe_nri_s1_target.py`를 H200으로 치환하지 않는다. 새
`scripts/probe_nri_s1_pilot_target.py`는 **관리자가 별도로 특정한 격리 pilot**의
정확한 신원만 읽기 전용으로 확인한다. 이는 [H200 노드 가시성](h200-pilot-node-visibility.md)의
403·공유 namespace 상황을 해결하거나 설치를 승인하는 도구가 아니다.

입력은 `--kubeconfig`와 `--target-file` 두 owner-only·단일 regular file이다.
target JSON 계약 `gpu-platform-nri-s1-pilot-target/v1`은 `context`, `server`,
`ca_sha256`, `cluster_uid`(`kube-system` UID), `namespace`, `namespace_uid`,
`node`, `node_uid`, `boot_id`를 정확히 요구한다. 중복 키·추가/누락 필드,
비정상 타입, symlink/hardlink·권한/크기 위반은 API GET 전에 거부한다.
현재 kubeconfig의 mode는 0664이므로 이 도구에 그대로 전달하지 않는다.
자격 파일의 내용이나 token은 기록하지 않으며 파일 권한을 자동 변경하지 않는다.

도구는 확인한 kubeconfig descriptor를 모든 `kubectl` 자식에 상속해
`/proc/self/fd/N`으로 사용한다. 경로를 재개방하는 동안의 파일 교체를
막으며 자격 사본을 만들지 않는다. 로컬 `kubectl config view`에서 이
descriptor 경로가 동작함을 비밀 출력 없이 확인했다. 도구는 **지정 context**에 연결된 HTTPS server,
CA bytes hash, 단일 inline token 자격 방식을 대조한다. ambient current-context,
exec plugin·auth-provider·TLS 우회는 신뢰하지 않는다. 그 다음 정확한
`kube-system` Namespace, pilot Namespace, Node를 GET하고 같은 세 GET을
다시 수행한다. 두 시점 모두 UID/삭제 시각·Node boot/runtime/Ready·cordon을
검사한다. 요청은 각각 15초·응답4MiB 제한이며 실패 stderr/원본 token을
보고하지 않고 GET 실패나 신원 변경 시 중단한다. broad LIST, POST/PATCH/
DELETE, host socket 연결은 없다.

성공 결과의 `exact_identity_snapshot=true`는 두 번의 조회 시점에 한정된다.
`namespace_isolation_verified`, GPU 점유/여유, host NRI socket/journal,
credential CREATE 권한, `install_authorized`는 항상 false다. 권한 있는
관리 주체가 **전용 비공유 node/namespace**, PSA·NetworkPolicy, host 영향·
rollback, managed DB·pullable registry digest를 확인하기 전에는 S1 canary를
실행하지 않는다. 이 도구는 기존 중앙 usage/release·원장·Credit에 쓰지 않는다.

[검증 기록](../evidence/nri-s1-pilot-target-probe-2026-09-23.json): 신규 23건과
기존 고정 대상 23건, 합계 **46/46 통과**(경고2). 전체 4,434건은 수집만 했고
전수 실행하지 않았다. 합성 runner만 사용했고 실제 H200 Node GET·host/DB/GPU
작업은 0이다. S1 `NotReadyForApproval`, P1-O3/V1/V2·P2·P3 미수용이다.
