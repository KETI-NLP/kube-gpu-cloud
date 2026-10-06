# v0.351 — 원래 CID 이후 사전 OCI 승인 해시 결정

2026-10-06 KST, 개발 기준 `362b148`, DB schema062.
[상태](status.md)/[검증](../evidence/runtime-sandbox-oci-approval-v0351-2026-10-06.json)을 함께 본다.
실제 pilot image는 v0.350/제품 payload235b910이며 이번 개발 보정은 아직 배포하지 않았다.

## 실제 정상 CRI 대조와 승인 범위

fresh subject/cluster/ns/node UID·boot·Ready·원래 helper/readOnly host mount/current exec 권한을 대조한
뒤 현재 제품 API Pod UID 하나에 한정해 같은 Root helper에서 `crictl pods/inspectp`를 읽었다.
exec의 host 영향은 메타데이터 read뿐이고 host file/runtime/RBAC/observer·GPU·Secret/DB는 변경하지 않았다.
raw OCI/env를 저장·출력하지 않고 구조/개수/해시만 원래 Pod/helper의 전후 동일성에 결합했다.
`runtime_spec_canonical_sha256`은 inspectp runtimeSpec의 canonical 재인코딩 hash이며 bundle raw hash가 아니다.

확인된 이 API Pod sandbox는 mount7, 비어 있지 않은 capability set3, user10001, kubepods systemd cgroup,
hostname/annotations·oomScoreAdj·maskedPaths/readonlyPaths/seccomp/sysctl, memory limit 미선언이다.
기존 bounded CPU profile의 mount0/capability0/user0·독립 deadline parent/명시 memory/closed fields와 다르다.
현재 이 입력은 그 profile의 수용 대상이 아니다. 일반 CRI 모두가 동일하다고 확대하지 않는다.
이번 observation을 제품 승인값으로 채택하거나 실제 pause/Root/native/OS·allocation/fence/GPU 수용으로
표시하지 않는다. 이후 AFTER metadata에서도 original node/helper와 제품4 Ready/image350을 확인했다.

## 이번에 해소한 실제 구현 의존성

기존 `OriginalSandboxLaunchInputs`는 service가 CID 전에 조립될 때 이미 exact spec SHA를 요구했다.
하지만 제한 CPU OCI의 cgroupsPath 자체가 original accepted receipt/CID와 deadline service 이름을 포함한다.
fake CID/zero hash나 incoming config 해시 채택 없이 이 입력을 선언할 수 있도록 typed
`SandboxOCIApproval`을 연결했다. source/kernel/sole creator·이미지/current 권한을 대신 증명하는 객체는 아니다.

사전 입력은 member hash·explicit image config bytes·network namespace·CPU/memory·deadline parent 선택·
OCI version이다. CID/receipt/spec digest 필드가 없고 승인 callback/임의 template/subclass를 받지 않는다.
constructor는 image/명령/env/user/절대 cwd·bounded 자원·정규 경로만 검사하며 file/receipt/PID1을 읽지 않는다.
owner PID와 immutable policy를 고정하고 repr에는 image/env 원문을 노출하지 않는다.

기존 launch constructor는 같은 preparation/member·image/resource/network·deadline anchor 선언과 이 정책을
대조한다. 원래 source Publish 뒤 `resolve()`가 같은 기존 creator lease/current preparation/accepted store
receipt 원문 digest와 CID를 대조해 기존 closed CPU OCI의 기대 bytes/hash를 결정한다. receipt/member/CID/
policy 교체, missing/Unknown·Owned-only recovery·foreign PID와 post-refresh drift는 거절한다.
file read/write·rootfs materialization·native invocation·새 key/journal/회계는 없다.

그 **한 해시**를 기존 typed installer와 deferred capture에 공유한다. authenticated first/mounted original
caller 뒤의 기존 materializer가 exact bytes·기존 profile·image/source/current/OS/native 조건을 다시 검사한다.
incoming spec를 읽어 기대값을 변경하지 않고 OCI를 rewrite하지 않는다. legacy explicit SHA 입력은 그대로다.
기존 signed bootstrap/dispatch target/정책 schema와 원문도 바꾸지 않는다. 기존 중앙 usage/release·원장/
Credit·현재 권한·CAS/멱등성/불변 이력·Unknown 경계는 그대로이며 독립 실제 권한이 없으면 실행할 수 없다.

image command 검증은 `sandbox_program`으로 공유했다. 기존 Linux/architecture/absolute command/root user/
bounded argv/env/중복 env 거절은 유지하고 cwd의 문자열·절대 경로·NUL 부재를 명시했다. profile의
capability/mount/device/resource/cgroup/namespace 조건을 일반 CRI 양성에 맞춰 삭제하지 않았다.

## 관련 검증 수준과 원문 보존

새 `test_runtime_sandbox_oci.py`33건은 no-CID 입력, exact legacy/deadline 해시, receipt 미수용/교체·current
철회/Owned 거절·source/config 미채택·policy/own PID/post-I/O 변조·32 경쟁, 사전 선언 불일치,
원래 source 게시와 typed installer/capture의 같은 해시·PID1/first claim 없음 등을 검사한다.
actual local original Go source/Connect/kernel/ELF/archive·기존 원문과 TEST central/Root/native/OS를 구분한다.
실제 pause/runc/독립 OS/GPU·전체 manager crash 수용은 아니다.

최초 focused26/19/TEST7은 새 TEST에서 기존 `calls` 보조함수의 모듈 위치를 잘못 지정한 오류다.
원래 핸들83003 terminal exit1 뒤 TEST만 보정했고 집중33은 exit0이다. 초기 원문/JUnit은 보존하고
최종 관련 합계에 중복 합산하지 않는다. 모든 live own pytest/collect 중 source/시험 편집은 없다.
최종 고정 source4·관련12파일/4shard457 수집, 전체376파일9,348 수집만과 실제 결과를 검증 JSON에
분리 기록한다. Ruff/format4·mypy3·fresh offline7wheel/31dependency/27console·wheel-only579payload와
새 typed 입력 shape·기존 첫 factory mandatory 계약, SQL/lock63·원본11·동결45/native43·signed history를
검증한다. 보존35DB 기동/migrate0이며 DB 관련 시험은 새 /tmp PG fixture만 쓴다.

최종 관련 수집/실행/통과 **457/457/457**·실패/오류/건너뜀0·71/75/187/124 원래 terminal exit0다.
source4는 각 원래 shard 전후 고정이며 신규33은 포함하고 초기/집중 결과는 중복 합계 제외다.
static4/mypy3·fresh offline/wheel-only·보호를 통과했다. 같은 fixture host의 이번 pytest/새 /tmp PG/
native 잔여0·무관한 pytest 관측1/변경0을 확인했다. 전체9,348는 수집만·전체 RC는 미실행이다.

## 다음 필수 개발·실제 시험

다음 P1-O3은 이번에 실제 확인한 **original CRI producer의 OCI 입력/안전한 지원 profile/독립 OS cgroup
연결**을 구현·대조하는 것이다. 승인 정책과 original CRI 생성 경로가 맞는 입력을 실제로 공급해야 하며,
incoming 기본 OCI 관측을 approval template·새 상태 권위로 승격하거나 fake CID로 순환을 메우지 않는다.
사전 선언과 accepted CID의 의존성 해소를 full CPU 수용으로 오인하지 않는다. 같은 격리 대상의 actual
sole creator/source-control 설치, full installed CPU first/native/absolute OS·client/agent/whole manager
crash/독립 승인 Root 복원·Begin/Finish/철회/경쟁/부하가 남는다. cold PID1 복원 실패는 fail-closed다.

그 뒤 actual GPU allocation/fence/Open·같은 사용자 LWS 비영 중앙 usage/release/원장/Credit·지원 GPU
멀티노드 학습/추론·진척/ETA/중지/drain → 같은 offline P2 공식 API/CLI/worker 여정 → P3 actual 장애/
upgrade/backup/restore/RPO/RTO·고정 전체 RC다. 새로운 host/runtime 쓰기는 구체적 효과와 기존 승인
범위를 먼저 대조한다. 완료한 이미지 반입/동일 승인을 반복하지 않고 첫 팀 배포판은 미완료다.
