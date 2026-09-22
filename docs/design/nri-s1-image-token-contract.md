# S1 비루트 토큰과 로컬 이미지 공급망 — v0.125

2026-09-22. [직전 단일 시도 후보](nri-s1-runnable-candidate-contract.md)의 토큰/이미지 공백을 **로컬 검증 범위**에서 좁혔다. S1 설치나 allocation/fence/full release 승인은 아니다.

Kubernetes의 [projected volume 문서](https://kubernetes.io/docs/concepts/storage/projected-volumes/#securitycontext-interactions)에 따르면 Linux Pod의 모든 container가 같은 `runAsUser`를 지정하면 kubelet은 projected ServiceAccount token을 그 UID 소유·0600으로 제공한다. S1 관측기 Pod와 유휴 CPU Job의 Pod/container를 UID10001·`runAsNonRoot=true`로 고정하고 reviewer가 UID0·불일치를 거절한다. 실제 노드 kubelet/Pod Security·token 소유권은 아직 측정하지 않았으므로 `projected_token_readability_verified=false`다.

공유 `KubernetesHTTPS`는 매 요청 때 token 경로를 새로 열어 열린 descriptor의 regular file·현재 euid 소유·단일 link·group/world 권한 없음·1..16384 byte를 검증한다. projected volume의 symlink와 교체는 허용하되 열린 파일을 한 번만 읽으며, 내부 공백/빈 token·크기 경합은 거절한다. CA SHA256·HTTPS origin·리다이렉트 차단은 기존 경계다. 이 변경은 기존 CPU/Kubernetes 경로에도 적용하므로 관련 회귀를 함께 실행했다. 검증 실패는 NRI socket 접속 전에 S1 신원 조회에서 중단한다.

`scripts/prepare_nri_s1_image.py`는 기존 `uv.lock`을 수정하지 않고 오프라인 workspace wheel4개, third-party hash-pinned requirements, CycloneDX1.5 lock-dependency inventory, base·파일 SHA256 provenance를 새로운 `/tmp` 빌드 컨텍스트에 만든다. 생성물은 source tree·자격을 포함하지 않는다. `deploy/nri-s1/Containerfile`은 과거 CPU pilot에서 사용한 Python base digest를 고정하고 hash 검증 설치·`pip check`·제품 import 뒤 UID10001로 전환한다. 로컬 amd64 OCI build와 `--network none --read-only` CLI 시작만 확인한다. CycloneDX는 **lock dependency graph**이며 이미지 layer/OS 전체 SBOM이 아니다. Docker image ID는 로컬 식별자이고 `RepoDigests=[]`면 registry pull 가능 digest가 아니다.

개발 호스트 Docker cache에는 고정 base를 받아 두 로컬 시험 image 태그를 생성했다. 외부 registry push, 클러스터 apply, host NRI socket 접속, 기존 DB 접근은 없었다. 실제 배포 전에는 두 architecture의 pull 가능 digest·image/OS SBOM, registry 접근, 실제 token·journal·socket UID/mode, PSA/RBAC/API egress, 타 workload 영향, server dry-run, 생성 객체 UID 기반 중단·rollback을 현재 환경·승인 범위와 대조해야 한다. 이름만 있는 offline rollback 목록과 synthetic manifest는 실제 삭제 권한이 아니다. 중앙 usage/release·원장·Credit 경로는 수정하지 않았다.
