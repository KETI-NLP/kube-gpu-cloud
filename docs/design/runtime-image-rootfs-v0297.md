# 승인된 이미지와 실제 GPU 실행 파일 내용 검증

2026-10-05 KST, v0.297, 기준 `6596ec9`, DB schema062. 원래 사용자 image reference와 실행 rootfs 내용을
기존 GPU OCI·signed custody에 연결하는 로컬 구현이다. 이미지 이름·annotation·Docker config ImageID를
승인된 manifest/index digest나 실제 파일 내용으로 대신하지 않는다. 실제 독점 allocation producer·worker/CRI
배포·GPU 계산/전체 반환·같은 LWS 비영 정산과 첫 배포판 수용은 미완료다.
[검증 기록](../evidence/runtime-image-rootfs-v0297-2026-10-05.json)은 실제 로컬 파일/실행 이력과 합성 image/권위 및 실제 pilot 미접촉을 구분한다.

## 검증 입력과 기존 실행 연결

trusted provisioner는 원래 중앙 intent에 포함된 digest-pinned image와 node architecture를 사용하여
`ImageRootfs.prepare(archive, reference=..., architecture=..., root=...)`를 호출한다. archive는 offline OCI-layout
tar이고 root는 기존 containerd/CRI가 unpack한 절대 경로다. 검증기는 pull·extract·장치 open·grant·새 journal/key를
수행하지 않는다. 압축 해제 중에는 bounded private temporary file만 만들며 실제 rootfs를 수정하지 않는다.

layout/index에서 원래 reference의 manifest 또는 index digest를 찾고 descriptor size/SHA를 검사한다. multi-architecture
index는 linux/amd64 또는 linux/arm64의 정확한 단일 supported manifest를 선택한다. config의 architecture/os,
압축된 layer SHA와 config가 선언한 압축 해제 `diff_ids`를 각각 대조한다. config ID와 manifest/index digest는 별개다.
[OCI manifest](https://github.com/opencontainers/image-spec/blob/v1.1.1/manifest.md)와
[image index](https://github.com/opencontainers/image-spec/blob/v1.1.1/image-index.md)를 기준으로 이 입력을 구분한다.

layer는 순서대로 가상 filesystem metadata에 적용한다. whiteout과 opaque whiteout은 tar 순서에 관계없이 lower layer에만
먼저 적용하여 같은 layer의 새 파일을 숨기지 않는다. file/dir·symlink·regular-file hardlink, UID/GID/mode와 SCHILY xattr
bytes를 보존한다. symlink parent는 메모리 안에서만 해석하며 host 경로를 따라가지 않는다.
[OCI layer 규칙](https://github.com/opencontainers/image-spec/blob/v1.1.1/layer.md)을 참조하되 범용 unpacker 구현은 아니다.

실제 rootfs는 directory FD에서 nofollow로 읽는다. 파일 내용 SHA/size·유형·권한·소유·xattr·symlink target과 실제 hardlink
inode 관계, 누락/추가 경로를 가상 최종 tree에 대조한다. 특수 파일은 열지 않는다. 파일/dir의 read 전후 metadata와
directory membership을 검사하며 tree 밖 hardlink writer는 거절한다. 원래 root device/inode/UID/GID/mode와 tree digest만
작은 record에 보존하고, 재시작 때 경로를 새로 capture하거나 전체 tree/archive를 bootstrap에 넣지 않는다.

image가 있는 GPU record는 `runtime-gpu-device-spec/v3`이며 원래 program이 필수다. 기존 v1/v2 bytes는 유지하고 자동
업그레이드나 누락 필드 fallback을 하지 않는다. 원래 program의 image reference/architecture·OCI absolute root/readonly와
image record를 대조하고 기존 native의 실행 전후 spec 검사에서 실제 파일 tree를 다시 읽는다. 기존 signed bootstrap과
custody SHA가 program/image를 함께 보존하므로 record를 strip·downgrade하거나 다른 root로 바꾸면 원래 custody가 아니다.
GPUSpec 밖에서 만든 자기 일관적인 dataclass/hash는 독립 승인이나 실행 권위가 아니다.

Known은 archive/rootfs가 사라져도 원래 Receipt를 재실행하지 않으며 owned kill/복구에 새 image 준비를 요구하지 않는다.
변조/실행 후 재검사 실패·StartReceipt 유실은 같은 원래 journal에서 Unresolved로 남는다. 파일을 되돌리거나 archive를
다시 받아도 원래 Dispatch를 재시도하지 않는다. 중앙 usage/release·원장·Credit·현재 권한·source/head·deadline·device gate는
그대로이며 이미지 검사 성공으로 native allocation/fence/return bit를 올리지 않는다.

## 지원 범위와 남은 실제 조건

현재 profile은 Linux amd64/arm64, OCI/Docker schema2, tar/gzip layer, 명시적 parent directory를 지원한다. zstd·nested index·
중복 platform 선택·특수/sparse 파일·symlink hardlink·알 수 없는 PAX ACL은 fail closed다. binary xattr의 hdrcharset도
처리한다. 이미지 파일의 mtime identity와 범용 OCI unpack conformance는 주장하지 않는다. 원래 root의 속성은 별도로 pin하지만
OCI가 정의하지 않은 초기 root directory 속성을 layer에서 추정하지 않는다. 이미지가 지원 범위에 맞는지는 실제 artifact로
수용해야 하며 모든 containerd snapshotter/이미지에 자동 적용된다고 가정하지 않는다.

tree read와 native 효과는 분산 원자 연산이나 immutable snapshot 증명이 아니다. hostile host writer의 동시 변경을 모두
배제했다고 주장하지 않는다. 실제 provisioner는 독점/immutable rootfs와 승인된 별도 mount 내용·Secret UID/RV/key·network
namespace custody를 공급해야 한다. 전체 tree를 실제 읽으므로 큰 이미지의 비용도 실제 pilot에서 측정해야 하며 느리다고
current permission/source/deadline 검사를 생략하거나 unchecked cache로 대체하지 않는다.

다음 P1-O3는 실제 exclusive producer/current native provider와 worker/CRI factory에 program/image·Secret/mount/network
custody를 필수 공급하는 scoped 배포다. 기존 격리 pilot 승인과 artifact/child/key/journal·listener/credential 목적지·권한·
타 workload 영향/rollback을 직접 대조하고 같은 승인/metadata/diagnostic을 반복하지 않는다. 실제 GPU/우회/기한/재시작·
단절/clock/모든 generation/thread/FD/context/DMA 반환·같은 LWS 기존 비영 중앙 정산을 수용한 뒤 지원 다중 노드와 동일
offline 설치의 P2/P3·고정 전체 RC로 이어간다. 이 로컬 image 검사로 필수 실제 수용 조건을 축소하지 않는다.

## 최종 시험과 보존 결과

신규 `test_runtime_image.py` 68개와 `test_runtime_image_native.py` 10개를 포함했다. 실제 filesystem의 content/mode/
symlink/hardlink/xattr·read race·root inode 교체, descriptor/config/arch/diff ID·whiteout 순서·binary xattr를 검사한다.
sealed ELF를 사용하는32경쟁·실행 전후 변조·원래 bootstrap 복원·Known 무재실행·Unresolved 무재시도를 검증했지만
실제 OCI/GPU 사용자 프로그램을 실행하거나 실제 exclusive allocation/fence/전체 반환을 수용하지 않았다.

최초 관련52파일 실행은2,094통과/1실패·1,075.14초였고, v0.290에서 늘어난 CLI를 반영하지 못한 기존 image 설치 시험의
25개/호출56개 기대값이 원인이었다. 현재 승인된 entry point 목록에서 개수/호출 수를 도출하고 실제 실행한 CLI 이름 집합도
검사하도록 고쳤다. 첫 보정의 Python wrapper/실제 CLI 혼동도 고쳐 집중113/113·13.49초를 확인했다. 제품 CLI는 이번에 추가하지 않았다.

소스/시험 안정화 후 서로 겹치지 않는27/25파일을 두 process와 각각 새 /tmp PostgreSQL·private fixture에서 병렬 실행했다.
최종 수집/실행/통과는 A1,073/1,073/1,073·674.39초, B1,022/1,022/1,022·676.76초이며 둘 다 terminal exit0·실패/오류/
건너뜀0·경고각2다. 관련52파일의 고유 시험2,095개 모두 통과했다. 두 JUnit의 합계1,351.086초는 wall time이 아니다.
이전 umask/fixture/charset 실패·preliminary 중단·첫 전체 관련 실패·집중 시험을 최종에 합산하지 않는다.

전체323파일7,541은 수집만이며 전체 회귀 통과가 아니다. fresh 완전 offline 제품7/의존성31/module7/console26·payload537,
별도 fresh wheel-only module7 import·Ruff/format5·mypy2를 확인했다. SQL/lock63·원본11·동결45·capture/raw와 기존 패키지의
GPUSpec 국소 변경 외 tracked 파일을 보존했다. 기존 중앙 회계·journal·OS·source·bootstrap 구현은 바꾸지 않았다.
보존35DB 기동/migrate0, 실제 cluster/host/global runtime/helper mount·privilege/GPU/Secret/managed DB·중앙 회계·원래 source/
key/outbox/Gap/Unknown 변경0이며 최종 증분 pytest/새 /tmp PostgreSQL/native 잔여 process0이다. 새 wheel은 실제 pilot에 미배포다.
