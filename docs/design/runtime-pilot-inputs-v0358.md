# v0.358 — 전용 runtime의 offline 설치 입력물

2026-10-06 KST, 기준 `c0a5f67`, DB schema062.
[검증](../evidence/runtime-pilot-inputs-v0358-2026-10-06.json).

## 실제 확인과 해결 범위

같은 승인 pilot의 subject/cluster/namespace·노드 UID/boot/Ready·기존 helper/readOnly mount/access를
전후 대조했다. 실제 API/worker3는 여전히 image350/payload235b910이며 노드 종료나 Kubernetes 권한
부족으로 해석할 상황은 아니다. known API Pod의 원래 sandbox 이미지 index/AMD manifest/config는
있지만 선택된 compressed layer 하나가 없어 원래 `ctr images export`가 실패했다. 실제 Pod가 존재해도
완전한 offline 설치 이미지가 있다는 보장은 아니다. 실패 stderr와 content 진단을 보존했다.

원래 store의 index/manifest/config bytes를 읽기 전용으로 수집하고, 공개 registry에서 정확히 같은
digest의 layer 296,517bytes를 개발 호스트에 준비했다. TLS 목적지를 제한하고 registry token은
메모리에만 두며 redirect에 Authorization을 전달하지 않는다. 준비에는 네트워크를 사용했다.
원래 blob bytes/digest를 바꾸지 않고 OCI archive를 구성하여 기존 전체 archive/config/layer/diffID/
tree 검증을 통과했다. 새 이미지 채택/root rewrite·실제 store pull/import/unpack/수리는 하지 않았다.
archive SHA는 `4921ae6c734dfcc5b602d6fe5e02b7a7d98905aa0f1c802a2ffa7e6fd1066617`다.

## 계약과 구현

`scripts/prepare_runtime_pilot_inputs.py`는 다운로드·unpack·daemon 시작·host 설치를 하지 않는
입력 준비 도구다. `--project-root`, `--pair-manifest`, 독립 `--pair-sha256`, `--wheel-dir`,
`--dependency-requirements`, `--dependency-wheelhouse`, `--image-archive`, 독립 `--image-reference`,
`--runtime-config`, `--uv-binary`, 새 `--output-dir`을 받는다. 모든 경로는 절대 경로다.
파일 직접 실행과 `python -m scripts.prepare_runtime_pilot_inputs`를 모두 지원한다.

기존 source/wheel payload·hash-pinned wheel-only 의존 검증·`SandboxImageApproval`을 재사용한다.
pair 독립 pin/duplicate JSON 거절·두 artifact hash/bytes/architecture·config 전용 root/state/netns/
CNI 경로·TCP 없음·NRI 비활성·same guarded runtime을 검사한다. 실제 paired daemon의 `config dump`
도 확인했다. containerd가 기본 `runc` 이름을 병합하므로 그 이름도 동일한 guarded type/shim/BinaryName/
Root에 명시적으로 연결한다. 일반 runc fallback이나 새 실행 허가는 아니다. `config dump`는 serve가 아니다.

빌드 입력은 nofollow ancestor/leaf walk와 O_PATH regular 분류 뒤 pinned FD로 읽고 복사 전후 identity/
hash를 대조한다. 공유 개발 cache의 디렉터리 권한은 바꾸지 않는다. 이 read-only 입력 읽기는 기존
runtime의 private custody/permission 검사가 아니며 기존 `opened()`와 dependency 권한 조건은 유지한다.
새 /tmp output0700·파일0600·O_EXCL/fsync·USTAR regular 파일만 쓰고, 경합/부분 실패/재시작에 기존
출력을 채택하거나 덮어쓰지 않는다. 실패 leaf는 보존하며 성공 receipt나 실행 권위로 해석하지 않는다.

공식 준비 결과는 regular45파일, product7wheel/dependency31wheel/source582payload다.
capsule132,536,320bytes SHA `c09e7e05fcb16b0afdd3576572e4cb5f2b9c2fb2171195a5ba29bfc21786f1e7`.
모든 entry의 bytes/hash/mode를 재검사했다. 같은 capsule 파일만 새 private /tmp 환경에 추출하여
기존 공식 offline 설치 검증과 console27 진입점, 별도 fresh wheel-only 환경의 원래 이미지 전체 검증을
통과했다. 설치 프로그램 실행/import에 기존 개발 bridge·이전 dependency wheelhouse를 쓰지 않았다.
repo source는 wheel 동등성 검증의 비교 기준으로만 사용했다. credential/key는 묶지 않는다.

## 실제 시험과 보존

신규 TEST24는 opaque TEST binary/wheel과 실제 파일/hash/archive/CAS를 사용하며 native 실행/권위가 아니다.
32 contenders 한 출력, fsync 실패 보존, 복사 중 변경, 재시작 덮어쓰기 거절, symlink/ancestor/FIFO,
pair pin/JSON·artifact/dep/source drift·foreign config·bool UID·shared cache/hardlink 입력을 검사한다.
관련8파일 **276 수집/276 실행/276 통과**다. 최초274 실행은267 통과/7 실패였다. dependency fixture가
host umask 때문에 group-writable로 만들어졌고 이미지 fixture가 문자열인 것이 원인이었다.
모든 원래 pytest/collect/install terminal 뒤 TEST fixture2곳만 보정했으며 제품 조건은 바꾸지 않았다.
fixture 보정 뒤274/274 통과했으나 커밋 전 직접 CLI 검토에서 저장소 import 경로 오류를 발견했다.
모든 original terminal 뒤 기존 도구의 direct-file import 처리를 적용하고 direct/module help2 시험을
추가했다. 다시 고정한 source2로 세 group을 모두276/276 재검증했다. 원래 JUnit/log는 보존하며 재시도를
unique276에 더하지 않는다. Python 실행 시도824 중817 통과/7 실패와 최종 unique276를 구분한다.
최종 terminal 뒤 두 import의 줄바꿈만 정리했고 AST·TEST bytes 동일을 별도로 대조했다.

전체383파일 **9,495는 수집만**·전체 RC는 미실행이다. static Python2/mypy1은 통과했으나 mypy는
`--follow-imports=skip`이며 전체 import graph 수용은 아니다. 기존 duplicate module mapping으로 종료한
초기 full graph 시도와 초기 build-input private-walk 오류는 성공 합계에서 제외한다. native source59/
manifest와 기존 두 architecture pair bytes/source pins를 재검사해 v357 산출물을 재사용했다. 이번 native
build/race 또는 ARM 실행을 보고하지 않는다. SQL/lock63·원본11·동결45·history를 보존했다.
같은 fixture host의 own pytest/새 /tmp PostgreSQL/native 잔여0·무관한 pytest1 변경0을 확인했다.

## 남은 수용과 다음 티켓

이 묶음은 설치 입력물이지 실제 native CPU/GPU 또는 release-candidate 수용이 아니다.
실제 host/runtime/CNI/RBAC/Secret/PVC/DB/GPU 변경0·보존35DB 기동/migrate0다.
기존 중앙 usage/release·원장·Credit·현재 권한/CAS/멱등/불변 이력/원자 회계·감사를 유지한다.
새 authority journal/key/회계기를 만들지 않으며 Unknown을 timeout/404/종료/관측 누락으로 해제하지 않는다.

다음 필수 P1-O3은 같은 중앙 사용자 LWS member/Pod, concrete cooperating sole creator와 original
source/control owner, canonical CNI 입력, original ELF/PID1/controller 및 signed first/restore custody를
실제 전용 runtime에 연결하는 설치다. stable private prefix 아래 기존 경로 거절/복구를 검증하고 ordinary
runtime/전역 CNI는 바꾸지 않는다. 이미 승인된 pilot의 현재 대상·구체 영향·복구와 대조해 진행하며 같은
승인을 반복하지 않는다. 이어 full CPU/native·absolute OS·단절/전체 manager crash/Root 복원·철회/
경쟁/부하 → 실제 GPU allocation/fence/Open·같은 LWS 비영 중앙 정산/멀티노드·진척/ETA/중지/drain
→ 같은 offline P2 공식 API/CLI/worker 여정 → P3 실제 장애/복구/RPO/RTO·고정 전체 RC다.
선택 기능 추가 없음·첫 팀 배포판 미완료다.
