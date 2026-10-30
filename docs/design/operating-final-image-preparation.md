# 중간 native 복사 없이 최종 이미지 파일만 준비

2026-10-31 · 기준 `9f7d9c41c026f761ea70b84d7a494ca58e1c3df4` · v0.829 후속 / schema066 유지.
[현재 상태](status.md) · [검증](../evidence/operating-final-image-preparation-2026-10-31.json) · [용량 문제](operating-image-storage-preflight.md).

## 구현한 범위

`gpu_platform_agent.runtime_image_prepare.prepare_image`와 `scripts/prepare_runtime_image.py`를 추가했다.
기존 full OCI verifier가 계산한 최종 tree에서 살아남은 파일의 원래 blob/offset과 inode별 수정 시간을 함께 유도한다.
기본4항목 반환과 기존 image/native/current 검사는 그대로다. 원문 reference·manifest/config·diffID·tree를 바꾸거나 새 이미지를 만들지 않는다.
모든 compressed hash·전체 decoded diffID/footer/padding·metadata·whiteout/opaque·가상 symlink·hardlink 검사를 먼저 마친다.

작성은 원래 UID의 비공개 parent 아래 **새 child 하나**에만 한다. parent FD lock·no-follow 경로·원래 archive FD/이름 pin을 유지한다.
최종 디렉터리와 살아남은 regular inode만 만들고, 원래 blob에서 필요한 내용을 bounded read/write한다.
덮인/삭제된 파일·중간 layer rootfs·decoded layer 임시 파일·content store·snapshot은 만들지 않는다.
hardlink는 같은 원래 node identity만 공유하고 내용이 같은 별도 파일은 별도 inode로 쓴다.
symlink는 마지막에 만들고 writer가 따라가지 않는다. uid/gid→mode/xattrs 순서·mtime ns를 보존하고 파일/디렉터리/parent를 fsync한다.
호스트 parent0700은 유지하며 최종 container root는0755로 만든다. 이는 비root 사용자도 컨테이너 안의 `/`를 탐색하게 하기 위한 것이다.
기존 profile이 제외하는 초기 root 속성/mtime를 새로운 실행·GPU 권위로 추가하지 않는다.

최종 실제 파일은 기존 `ImageRootfs.current()`의 전체 rootfs/hash/metadata/외부 hardlink 거절로 다시 검사한다.
완료 반환은 기존 `ImageRootfs`다. CLI의 `native_snapshot_registered`, `space_reserved`, `allocation_fence_release_accounting_authority`는 false다.
설치 준비 명령이며 사용자 요청·CRI Run 경로에서 자동 실행하지 않는다. 이것만 실행해도 containerd에 이미지가 등록되는 것은 아니다.

## 용량·실패·재시작 계약

명시 입력은 `archive/reference/architecture/parent/name/max_regular_bytes/max_entries`다.
실제 FS geometry의 regular-file block 반올림과 entry 한도, f_bavail·f_favail을 작성 전에 대조한다.
inode 필요량은 디렉터리+symlink+**unique regular inode**+root다. hardlink 경로마다 inode를 요구하지 않는다.
한도는 파일 복사량/entry에 대한 것이며 metadata·journal·cache·다른 writer를 포함하는 전체 디스크 상한이나 공간 예약이 아니다.
파일별 fallocate는 작성 중인 파일의 실제 데이터 공간 확보이며, 후속 active/cache나 GPU/quota/Credit의 예약이 아니다.
공간 부족·unsupported metadata/fallocate·원문/이름/내용 경합·잘못된 hash·다른 writer·최종 검증 실패는 고정 오류로 거절한다.

기존 child는 파일/디렉터리/symlink 모두 거절·보존한다. 실패/프로세스 종료의 partial은 비공개 parent 안에 보존하고 자동 삭제·재개·채택하지 않는다.
명시적으로 다른 새 child에서 다시 준비할 수 있다. 완성 artifact의 응답 유실/재시작 조회는 기존 `ImageRootfs.prepare/current`로 다시 전체 검증한다.
어떤 결과도 native owner/열린 FD·Group 현재 권한·allocation/fence·Unknown 해제·사용량 정산을 대신하지 않는다. 새 회계기/journal/키/SQL은 없다.

## 실제 원문 검사와 합성/설치 시험

같은 실제 vendor AMD/ARM OCI 원문에 새 최종 origin/mtime 계산을 적용했다. manifest/config/tree SHA가 직전과 같다.
AMD269,515 entry/235,031 unique final file origin·regular copy19,759,529,984 bytes,
ARM268,044/233,717·18,539,941,888 bytes다. 원래 node identity/blob 범위와 모든 최종 inode의 timestamp coverage를 검사했다.
이 조회의 설치물은 v2이며 **해당 verifier 파일 SHA가 최종 v4와 동일**하다. 전체 v2를 최종 v4로 표시하지 않는다.
최종 file origin의 security.capability/기타 security xattr 수는 양쪽0이다. 이것만으로 daemon 권한/실제 전개 가능성을 승인하지 않는다.
원문/파일 위치를 읽었을 뿐 전체 GPU rootfs를 host에 쓰거나 GPU 코드를 실행한 검증은 아니다.

고정4,595 파일 SHA·관련12전체파일 **523수집/523실행/523통과(신규70)**·실패/오류/skip0·경고2다.
새 **929/1e1e42f7b6989402bbbf6722a6b610049c2ba2f0b624b8b8c09cc4681434e00d** offline7wheel/31의존성 설치에서도 같은523개를 제품 source bridge 없이 검증했다.
두 실행·집중70/이전226·중간 소스517/522의 성공은 가산하지 않는다. 전체 **32,975는 수집만/전수 실행0**·기존32,905 ID 유지+70이다.
합성76-layer에서는 최종3-byte inode 하나만 썼고, hardlink/whiteout/forward link·큰/빈 파일·mtime·root/parent mode·inode 단위·경쟁·ENOSPC·프로세스 종료/재시작을 시험했다.
초기 관련516통과/1실패는 새 모듈이 없는 예전 설치 Python으로 `-I` child를 시작한 실행기 문제였다. 원문을 보존하고 이번 설치 Python으로 보정했다.
최종 코드 안정화 후 전체 관련/설치 시험을 다시 실행했다. Ruff/format4·mypy3·diff 통과·새TMP/잔여 PG pidfile0·보존35DB 미접촉이다.

private audit164참조 SHA `c0d53fc01a7121e65156deab97d42aa4675d65738fc92ebdb4be65fb657f9ef4`다.
원문은 `.local/regression-evidence/operating-image-final-20261031/`에 보존했다. 직전 audit73 SHA·SQL001..066·uv.lock·원본11·동결45를 재대조했다.
실제 host18c/중앙41b8353f/gateway fa36542f·원래 node/helper UID/boot·단일 worker/Ready를 유지했다.
host 파일/서비스/RBAC/source·DB/Unknown/Credit·GPU/native/LWS/정산 변경0이다. 새 개발 설치물이 실제 host에 설치된 것은 아니다.

## 다음 필수 작업

P1-O3/R2의 **bounded 준비 전체 연결은 아직 미완료**다. 이번 최종 rootfs를 불필요하게 다시 전체 복사하지 않고
기존 containerd/native cache에 원래 reference/config/ChainID로 등록하는 경로·현재 original FD/권한 검사를 구현·시험해야 한다.
content/cache/metadata/active copy까지 포함한 실제 필요량·현재 caller의 읽기/복사 권한·실패/경쟁/재시작을 확인한다.
준비를 reserve 전에 완료하는 실제 연결과60초 사용자 실행 한도는 아직 수용하지 않았다. 805GB 문제가 실제 노드에서 해결됐다고 선언하지 않는다.
필요한 보정 공급·완전 operating-v4 template/제한 executor GET·원래 startup/live FD·사전policy/pin/NRI/실제 Group→
같은 실제GPU/LWS/TLS·raw/archive/headACK/current/유실·재전송·재시작·기존 독립심사/원자 usage·원장·Credit 정산/정산후claim·
지원다중노드→동일 설치P2/P3/RC·최종 고정전수를 이어간다. 새 GPU/driver/Rancher 이동·강제 cache/Unknown 해제는 추가하지 않았다. 첫 배포판 미완료다.
