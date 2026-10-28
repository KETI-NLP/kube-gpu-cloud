# v0.359 — 전용 runtime offline 설치 bootstrap

## v0.829 후속: caller umask와 독립적인 exact-mode 쓰기

[검증](../evidence/observation-snapshot-offline-2026-10-28.json). 새316회귀의 선행311 실행에서 caller umask077이 선언0755 binary를0700으로 만들어 다음 exact-mode 검증을 실패시키는 실제 결함을 확인했다. `write`는 검토된0600/0755만 받고 새 O_EXCL/NOFOLLOW inode를0600으로 생성해 완전히 쓴 뒤 **동일 열린 FD**에 fchmod/실제 모드 확인/fsync를 적용한다. 전역 umask·이미 존재하는 경로나 다른 inode의 권한을 바꾸지 않는다. 부모0700·자료0600·바이너리0755·부분 출력 보존/채택 거절 계약은 그대로다.

umask000/022/027/077은 별도 자식에서 검증해 시험 부모의 전역 설정을 바꾸지 않았다. fchmod 실패는 private partial manifest만 보존하고 완료 영수증/자동 재호출 채택 없이 거절한다. 같은6전체파일316수집/실행/통과(신규5)·948phase·손상/경쟁/재시작16별도 사례·새 현재 V6 모드 검증을 수용했다. 캡슐 바이트와 별도로 수정 installer SHA를 전달본에 고정했다. 실제 host/기존 설치·source/키/Unknown/Credit 변경은 없으며 아래 최초 v359의 실제 설치 이력은 현재 새 입력 수용이 아니다.

## 최초 계약과 수용 이력

2026-10-06 KST, 기준 `8c4a68f`, DB schema062.
[검증](../evidence/runtime-pilot-install-v0359-2026-10-06.json).

## 구현 계약

`scripts/install_runtime_pilot_inputs.py`는 표준 라이브러리만으로 시작한다. CLI는 Root와 고정
`/var/lib/gpu-platform/runtime-pilot`을 요구하며, `--capsule`, 독립 `--capsule-sha256`,
`--python`, 독립 `--python-sha256` 네 인자만 받는다. 임의 verifier·프로그램·destination을
CLI로 받지 않는다. `install_files`는 로컬 시험이 가능한 byte staging 함수이며 실행 권위가 아니다.

USTAR regular 파일45와 닫힌 manifest/profile/architecture·duplicate JSON·각 entry의 UID/GID/mode/
bytes/SHA를 모두 검사한 뒤 출력명을 배타적으로 소비한다. nofollow ancestor FD와 O_PATH leaf 분류로
symlink/FIFO/디렉터리·공유 writable 부모·hardlink를 거절한다. 복사 전후 source identity/hash와
destination inode를 재검사하고 private0700/0600·O_EXCL/fsync를 적용한다. 기존/부분 경로는 보존하며
재호출에서 채택·덮어쓰지 않는다. 성공 receipt로 부분 출력을 소급 승인하지 않는다.

같은 capsule의 uv·hash-pinned31dependency·product7wheel을 offline/no-index/no-deps로 새 환경에
설치한다. Python3.12와 architecture, 독립 interpreter pin, staged artifact SHA를 전후 확인한다.
막 만든 배타적 빈 `python` 디렉터리에만 uv `--allow-existing`을 사용한다. `uv-cache`와 `tmp`도
private0700·배타 생성이며 기존 것을 채택하지 않는다. 작은 환경의 `TMPDIR`는 이 private 경로다.
읽기 전용 host `/tmp`를 쓰거나 shared cache/runtime permission 조건을 완화하지 않는다.

기존 release 검증의 `MODULES`, `ENTRY_POINTS`, `PROBE`, `RUNTIME_PROBE`, `_validate_probe`를
packaged `gpu_platform.entrypoints.release_install_probe`로 옮겼다. 기존 다섯 선언의 AST/상수는
동일하고 개발 도구의 re-export도 유지한다. fresh wheel-only 환경에서 원래 package/dependency 집합·
payload SHA·console27 help·전체 원래 sandbox image/config/tree를 검사한다. 별도 개발 스크립트나
개발 전용 `packaging` 의존성을 노드 설치에 넘기지 않는다. `uv.lock`·의존 집합은 바꾸지 않았다.

설치기는 daemon을 시작하지 않고 host runtime/CNI·credential·source/native/allocation/fence 권한을
만들지 않는다. 기존 중앙 usage/release·원장·Credit·현재 권한/CAS/멱등/불변 이력/원자 회계·감사를
유지하며 새 listener/key/authority journal/회계기는 없다. Unknown 해제 경로도 없다.

## 실패와 보정

개발 backup filesystem의 비root 가용 공간0 때문에 첫 apply가 중단됐다. 새 untracked installer의
부분 파일을 완전히 보정했다. 보호45 경로와 무관한 ignored `.local/uv-cache`만
`/tmp/gp359.WHgUsZT7/preserved-uv-cache`에 recoverable 이동하고 원래 cache 경로에 symlink를
두었다. cache 약533MiB를 삭제하지 않았고 약558MiB 가용 공간을 되찾았다. 다른 데이터·보존35DB는
건드리지 않았다. 이 `/tmp` cache는 영구 보관이 아니며 공간 확보 뒤 복구하거나 새 cache를 준비한다.

실제 trial 최초 긴 exec argv는 Rancher HTTP414로 실행 전에 실패했다. prefix/manifest/python/cache가
없음을 읽기 진단으로 확인하고 이후 bootstrap bytes를 STDIN으로 전달했다. 첫 실제 설치의
postprobe는 개발 verifier의 `packaging` import 때문에 실패했다. 기존 검증을 packaged module로
옮겨 해결했다. 다음 실제 postprobe는 RUNTIME_PROBE 호출의 `sys/json` import 누락이었다. 기존
호출과 같은 prefix를 적용하고 exact nested command를 isolated Python에서 실행하는 회귀를 추가했다.
후속 trial에서는 console/payload 단계를 지난 뒤 기존 image 검증이 거절됐다. 원래 검증기가
`TemporaryFile`을 쓰므로 읽기 전용 `/tmp` 대신 installer 전용 TMPDIR를 준비했다. exact 환경/mkdir
statement와 실제 temporary FD 위치/0700/종료 뒤 잔여0을 별도로 검사한다. 이미지 검사 자체는 같다.

각 원래 실패 로그/진단/capsule/소스 pin을 보존했다. 부분 설치를 재사용하지 않고 다른 known UID의
새 trial로 검증한다. 첫 두 실패 Pod 정리는 UID 조건부 terminal exit0다. 세 번째 UID의 삭제도
조건부로 성공했으나 동시에 다음 local 보정으로 private driver의 마지막 source-pin assertion이
실패했다. 삭제 receipt와 이 terminal을 모두 보존하고 전체 성공으로 표시하지 않는다. 최종 cleanup은
모든 original terminal 뒤 같은 고정 소스로 진행한다. 404/종료/삭제는 trial Pod 상태일 뿐 물리 반환/
native fence/Unknown 증명이 아니다.

## 로컬 시험과 범위

최종 고정 소스4파일의 관련9파일 **309 수집/309 실행/309 통과**, 신규33 포함 한 번이다. 32 contenders,
symlink/ancestor/FIFO/공유 writable/hardlink/기존 경로·duplicate/PAX/UID/mode/JSON/hash/foreign ARCH/
authority flag/bool size·fsync/부분 복사 실패 보존·재시작 거절·stdlib CLI/unprivileged 거절·원래 검증
AST·isolated payload 호출·private tempfile을 검사했다. TEST binary/wheel은 실행 권위가 아니다.
보정 전 source 단계의305/305,307/307,308/308과 최종309를 합쳐 unique 시험 수로 표시하지 않는다.
전체384파일 **9,528은 수집만**, 전체 RC 미실행이다. 네 단계 실행 시도1,229 통과와 최종 unique309는
구분한다. 최종 original pytest/collect/build 종료 이후 제품/TEST 편집0이다.

static Python4/mypy3는 통과했으나 imported graph skip이며 전체 graph 수용이 아니다.
offline7wheel/31dependency/27console·wheel-only583payload를 검증했다. native pair는 기존 v357
산출물/hash를 재검사해 재사용했으며 이번 native build/race/ARM 실행은 없다. SQL/lock63·원본11·
동결45·native59/history는 보존했고 보존35DB 기동/migrate0이다.

## 실제 격리 설치

같은 승인 subject/cluster/ns·노드 UID/boot/Ready·기존 helper/readOnly mount와 access를 매 단계
전후 대조했다. system namespace의 실제 trial은 GPU0, hostPath/hostPID/hostNetwork 없음,
capabilities ALL drop, no SA token, seccomp RuntimeDefault, readOnlyRootFilesystem이다. 캐시된
image350만 Never pull로 사용하고 새 private emptyDir만 쓰며 기존 제품/host runtime·RBAC·Secret·
DB·GPU 설정을 바꾸지 않았다. emptyDir의 ephemeral node storage 사용은 실제 영향에 포함한다.

최종 known UID `420e8d1e-070a-4c8c-91cd-585e18b43af4`에서 실제 Python3.12.14와 interpreter
SHA를 독립 대조하여 offline7wheel/31dependency·fresh wheel-only583payload/console27·원래 image
전체 검증을 통과했다. 개발 bridge나 이전 제품 site로 검증을 대신하지 않았다. capsule45regular파일/
132,536,320bytes SHA `28f062f9f06021e2ba8e94a85d032add130818e57f3ab77782ec45d755f7d052`다.
설치기 SHA는 `698565dd6bfaeb9574fd38669c8f3a596a51264848a4d7b30364e0115a529a47`다.
이것은 실제 restricted Pod 설치 성공이며 actual host/controller·native CPU·GPU/LWS 수용은 아니다.

같은 UID의 실제 설치기 재호출은 typed 거절되었고44artifact SHA·Python/cache inode가 유지됐다.
최초 private replay driver의 SyntaxError는 installer 실행 전 실패이며 성공 합계에서 제외한다.
원래 paired daemon을 기동했으나 socket 전 exit1이었다. 원문은
`containerd: mkdir /run/containerd: read-only file system`이다. 실제 upstream
`CreateTopLevelDirectories`가 전용 state와 별개로 hard-coded default state를 생성함을 확인했다.
config dump에서는 private grpc/ttrpc·debug/metrics 없음인데도 발생하는 serve 단계 차이다.
기동/receipt terminal exit0만으로 daemon serve 성공을 주장하지 않는다. 원래 child의 terminal과
log SHA를 보존했고 그 trial을 UID 조건으로 정리했다. 후속 trial은 Pod 내부 `/run/containerd`에
16Mi private emptyDir를 추가해 같은 source/capsule을 검증한다. 노드 `/run/containerd`를
공유하거나 수정하지 않고 capability·host namespace/mount·SA/RBAC 권한은 늘리지 않는다.

후속 known UID `68a50fb8-890a-4b95-a29d-447e89a1cc00`에서 같은 source4파일/capsule로 실제
offline 설치와 재호출 거절을 다시 통과했다. 실제 installed paired ELF를 기동하여 private Unix
`containerd.services.version.v1.Version/Version` RPC의 `2.2.3+unknown`을 확인했다. 기존 build의
revision 문자열은 빈 값이며 독립 ELF SHA로 신원을 대조한다. `/proc`의 같은 child executable SHA,
capability0·NoNewPrivs1·socket inode 전후 동일·원래 pidfd 보유 종료/terminal exit0을 확인했다.
실제 log14,771bytes/SHA와 원문을 private /tmp에 보존한다. container/task/Create/GPU·source/native/
allocation/fence 호출0이며 이 성공을 full CPU/OS/sole creator 권위로 해석하지 않는다. 매 단계 같은
current 대상/helper/access를 대조했으며 두 성공 trial 모두 known UID 조건으로 정리했다. 실패 trial까지
총5개를 현재 namespace 목록에서도 부재 확인했다. 원문/공식 capsule은 local private 경로에 보존하고
trial emptyDir만 Pod 수명과 함께 폐기했다. 기존 실제 제품 API/worker3·OIDC와 두 노드는 Ready다.

## 남은 필수 수용

이 설치 bootstrap과 restricted Pod 시험은 actual host/controller·same central LWS member·source owner/
concrete sole creator·canonical CNI·original native/OS/signed first/restore custody 수용과 다르다.
다음 필수 P1-O3은 그 신원들을 실제 전용 runtime에 연결하고 full CPU/native·absolute OS deadline·
단절/전체 manager crash/Root 복원·철회/경쟁/부하를 검사하는 것이다. ordinary runtime/전역 CNI를
바꾸거나 readOnly helper를 임의 RW로 전환하지 않는다. 현재 승인 pilot의 구체 영향/복구와 대조해
같은 승인 반복 없이 진행한다. 이어 실제 GPU allocation/fence/Open·같은 사용자 LWS 비영 중앙 정산/
멀티노드 결과·진척/ETA/중지/drain → 동일 offline P2 공식 여정 → P3 실제 복구/RPO/RTO·고정 전체 RC다.
선택 기능 추가 없음·첫 팀 배포판 미완료다.
