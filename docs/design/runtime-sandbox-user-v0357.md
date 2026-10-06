# v0.357 — 독립 승인된 원래 sandbox 숫자 사용자

2026-10-06 KST, 기준 `3157c92`, DB schema062.
[상태](status.md)/[검증](../evidence/runtime-sandbox-user-v0357-2026-10-06.json).
actual installed image는 v0.350/payload235b910이며 이번 runtime은 미설치다.

## 실제 차이와 구현 계약

현재 subject/cluster/ns·node UID/boot/Ready/helper/readOnly mount/access·known API Pod UID를 대조해
그 original sandbox와 pause image 하나만 다시 읽었다. image UID/GID65535:65535에 대해 원래 CRI
Config의 run_as_user10001/run_as_group10001/supplemental_groups[10001]과 실제 OCI user10001:10001/
additionalGids[10001]을 확인했다. raw image/config/env/ref나 비밀은 출력하지 않고 숫자/digest/count만
남긴다. 이 metadata read는 source/native/OS/GPU 권한, allocation/fence 또는 실제 CPU 수용이 아니다.

`SandboxUserPolicy`는 설치자가 **독립적으로 선언한** member SHA·image User·원래 Pod의 숫자
run_as_user/run_as_group·supplemental_groups를 불변 입력으로 유지한다. 같은 기존 archive approval의
원래 image User를 대조한다. original authenticated CRI만 original SandboxStore.Config.Linux의
security_context를 읽고 닫힌 5필드 `original_user`로 전달한다. 같은 SandboxStore의 record/hash/current를
enrollment 전후 재검사한다. incoming OCI/annotation/임의 callback이나 첫 client를 승인 기준으로
삼지 않는다. 양방향 선언값 비교·같은 첫 CID/원문/current 재전송만 허용한다.

UID/GID는 원래 containerd/runc의 0..2147483647 범위이고 bool/음수/범위 밖/중복·과다 group을
거절한다. overrides는 UID/GID를 함께 명시한다. overrides가 없으면 승인된 numeric uid:gid만 사용하며
UID-only·named fallback이나 host passwd/group 조회를 하지 않는다. 명시 숫자 override가 있으면 image의
named User는 정확한 승인 config 문자열로만 대조하며 lookup/실행 사용자가 되지 않는다. primary GID를
additionalGids에 포함하고 승인 supplemental groups만 순서 보존/중복 없이 더한다.

host Root creator/controller/peer의 신원·I/O UID/GID·native current/OS deadline과 sandbox 내부 process
user는 별개다. root 권한 gate를 process UID와 혼동하거나 삭제하지 않는다. 승인된 새 original OCI를
최초 생성할 뿐 기존/들어온 config를 root로 재작성하지 않는다. legacy 선언은 여전히 root-only이며
default wire/Spec/identity/기존 signed policy bytes에 user_policy를 넣지 않는다.

## 실행·서명·복구 연결

같은 `SandboxOCIApproval` → source/enrollment → `OriginalSandboxLaunchInputs` → deferred authenticated
post-mount capture/prepare → `SandboxSpec` → 기존 native guard/dispatch journal/bootstrap를 연결한다.
새 user policy는 같은 policy SHA와 signed bootstrap 원문에 포함한다. exact original process user·image
config SHA·rootfs tree·member/receipt/CID·current·original creator lease 검사를 유지한다. Known/Owned
복구는 기존 signed policy를 읽고 새 admission/user/source로 재채택하지 않는다. legacy 원문은 그대로다.

새 listener/key/authority journal/회계·image pull/extract·host 사용자/namespace 변경·Unknown/Credit/slot
해제는 없다. 중앙 usage/release·원장·Credit/current·CAS 경로를 재사용한다. SQL001..062/uv.lock·원본11·
동결45/기존 Go manifests/history·보존35DB를 보존한다. 로컬 DB는 새 /tmp PostgreSQL fixture만 사용한다.

관련 시험/Go race/서명 bootstrap·응답 유실/재전송/경쟁·legacy current/복구 회귀·두 architecture 실제
offline pair의 original terminal 및 source hash는 연결된 검증에 확정한다. TEST positive store/kernel/
native/OS와 실제 compilation/metadata read를 실제 full CPU/GPU 수용으로 올리지 않는다.

## 검증과 최초 참조 시험 보정

새 Python33은 숫자 override/fallback·불리언/범위/부분 지정/이름 조회 거절·원래 closed user·legacy
bytes·실제 Go transport 응답 유실/32경쟁/metadata worker 재시작·archive materialization·기존 signed
bootstrap Known 재시작을 검사한다. 새 Go 상위2/하위20은 original numeric metadata 및 exact process
UID/GID/additionalGids/Username/Umask 대조다. native whole standalone offline race는 상위83/83 통과,
하위 포함503·6package다. 별도 원래 CRI helper race 상위1/1(하위 포함7)도 통과했다. 이 수를 Python
통과 수와 합산하지 않는다.

최초 Python676 실행 중675 통과/1 실패를 보존한다. `asdict`로 만든 old-policy 참조가 신규 선택 필드
None을 포함했던 기존 TEST1뿐이다. 제품의 legacy hash/record는 이 필드를 생략한다. 원래 모든 own
pytest/collect/compile terminal 뒤 그 TEST에 None 생략 확인 한 줄만 더했다. source13(제품11/신규TEST2)
bytes와 다른 selected TEST·import fixture/AST는 그대로이며 최종 source14에 해당 TEST1을 추가한다.
별도 전체 파일42 재검증을 원래 무수정131+다른 group503과 비중복 합성한다. 최초 실패를 지우거나
다른 fixture 권한·새 current/admission으로 바꾸지 않는다. 원래 raw/JUnit/log와 최종 결과는 검증에 남긴다.

최종 수정 파일42/42가 통과해 관련22파일 비중복 **676 수집/676 실행/676 통과**다. 전체 Python
실행 시도718(717 통과/1 최초 실패)과 unique676은 다르다. 재실행42는 중복 집계하지 않는다.
같은 fixture host own pytest/새 /tmp PG/native 잔여0·무관한 pytest1 변경0을 확인했다.

AMD64/ARM64의 원래 containerd/shim pair는 실제 offline 빌드이며 upstream1409 원문과 기존 Go
manifests를 보존했다. final Ruff/format9·mypy7·fresh offline7wheel/31dependency/27console·582payload/
wheel-only numeric policy roundtrip을 확인했다. SQL/lock63·원본11·동결45·native baseline57 중 수정3/
보존54·역사 raw를 대조했다. 전체382파일9,471은 수집만이며 전체 RC는 실행하지 않았다.

## 남은 필수 실행

다음 P1-O3은 같은 승인 image/content/rootfs·전용 daemon의 canonical state/netns·concrete sole creator를
실제 설치하고 full CPU/native·absolute OS·단절/전체 manager crash/Root 복원·철회/경쟁/부하를 수용한다.
ordinary runtime/전역 CNI는 변경하지 않으며 current 대상/host 영향/복구를 기존 승인과 대조한다.
이후 실제 GPU allocation/fence/Open·같은 사용자 LWS 비영 중앙 정산·멀티노드 결과/진척·ETA/중지/drain
→ 동일 offline P2 공식 API/CLI/worker 여정 → P3 실제 장애/복구/RPO/RTO·고정 전체 RC다.
같은 승인 반복 없음·선택 기능 추가 없음·첫 팀 배포판 미완료다.
