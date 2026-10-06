# v0.356 — 승인 archive와 원래 CRI 이미지 신원 연결

2026-10-06 KST, 기준 `242414c`, DB schema062.
[상태](status.md)/[검증](../evidence/runtime-sandbox-image-v0356-2026-10-06.json).
현재 actual image는 v0.350/payload235b910이며 새 runtime은 아직 미설치다.

## 계약과 구현

`SandboxImageApproval.from_archive(archive, reference, architecture)`는 설치자가 승인한 digest reference를
기존 `runtime_image`의 **한 번의 전체 archive 검증**으로 읽는다. manifest/index·config/layer digest·
diffID·tree/hardlink/xattr 검사는 재사용한다. 원래 config bytes를 그대로 얻고 별도 수작업 JSON 복사나
canonical 재인코딩을 하지 않는다. archive inode/owner/mode/time pin과 자기 PID·불변 입력을 재검사한다.
caller가 주장한 config/tree/hash를 constructor에 넣거나 새 content/accounting verifier를 만들지 않는다.
기존 `archive_tree`의 3값과 모든 digest bytes는 보존하며 `archive_config`만 원문을 읽는 API로 추가한다.

기존 `SandboxOCIApproval`에 명시 image approval을 연결하면 config bytes·같은 archive/ref를 대조한다.
legacy 선언의 identity/Spec bytes/기본값은 그대로다. 새 정책은 같은 authenticated original-oci 요청의
닫힌 `original_image` 4필드(profile/architecture/target digest/config digest)를 요구한다. 원래 source
plan은 CNI와 이미지 원문을 첫 CID에 보존하고 같은 bytes/current만 재전송한다. 다른 digest·ARCH·
명시 null·추가 필드·archive 교체를 거절한다. legacy 선언은 새 image facts를 채택하지 않는다.

실제 optional CRI overlay caller는 `containerdImage.Target()`와 원래 CRI image store의 `image.ID`를
공급한다. ImageID는 **config blob digest**이며 manifest/index digest가 아니다. Go는 sha256·허용 image
media type·bounded descriptor를 검사하고 같은 pinned enrollment로 metadata를 전달한다. source는
승인 ref의 root digest와 config digest를 대조한다. multi-arch index의 root와 선택 child manifest를
혼동하지 않는다. 프로그램/env/cwd/CNI·현재 SandboxStore 전후 검사와 standard original store option은
기존 경로를 유지한다. 사용자 annotation/OCI/응답을 image 승인 기준으로 삼지 않는다.

이 일치는 snapshot/content-store immutability·native/OS/allocation/fence 권한이 아니다. post-mount
authenticated worker의 기존 `ImageRootfs.prepare`·exact config SHA·rootfs tree·현재 권한·accepted
receipt·sole creator·absolute OS가 계속 필요하다. 새 listener/key/authority journal/회계·pull/extract/
snapshot 생성·OCI rewrite·Unknown/Credit/slot 해제는 없다. SQL001..062/uv.lock·원본11·동결45·
기존 Go manifests/history와 보존35DB를 보존한다.

## 실행한 시험과 빌드

관련19파일/6분리 묶음 **568 수집/568 실행/568 통과**·실패/오류/건너뜀0이며 신규 Python19는 한 번
포함했다. manifest/index × AMD64/ARM64·원문 noncanonical config·foreign root/config/ARCH/추가 필드/
null·archive inode/mode/bytes/current·legacy 거절·같은 Go pinned store/CNI·32경쟁 재전송을 검사한다.
native whole offline race 상위81/81(하위 포함481·6package)·원래 helper 별도 race 상위1/1(하위 포함7)은
Python 합계에 더하지 않는다. native는 own Python/build 전에 단독 실행했다. 기존 실패의 실제 부하
원인 확정이나 actual 부하 수용을 주장하지 않는다. source15는 모든 원래 시험/빌드 전후 exact bytes로
고정했고 종료 뒤 format/TEST 변경0이다. 전체381파일9,438은 수집만이며 전체 RC는 미실행이다.

같은 pristine upstream1409파일을 보존한 optional v4 overlay로 AMD64/ARM64의 실제 containerd/shim
pair를 offline 빌드했다. 설치나 ARM 실행은 아니다. static8/mypy7·fresh offline7wheel/31dependency/
27console·wheel-only581payload/typed 계약·보호63/11/45/기존 Go manifests·native baseline55 중
수정4·보존51/history를 확인했다. same fixture host의 own pytest/새 /tmp PG/native 잔여0·무관한
pytest1 변경0이다. 초기 private image-read driver import 오류는 실제 작업 전에 종료했고 private 경로만
수정했다. 원래 tool terminal에 남기며 통과 합계에서 제외한다. source/native/compiler 시험 실패는 없다.

## 실제 환경에서 확인한 다음 장애물

동일 approved subject/cluster/ns/node UID/boot/Ready/helper/readOnly mount/access와 현재 API Pod UID를
대조한 뒤 그 sandbox와 **원래 pause image 하나**만 crictl로 읽었다. host 파일/image/Pod/Secret/DB/
namespace/unit/GPU 변경은 없다. 원문 config/env/reference는 출력·커밋하지 않고 digest·count·숫자만
남겼다. image 기본 UID/GID는 `65535:65535`, 현재 Pod Spec은 UID/GID `10001:10001` 및 추가 group
10001이다. 기존 bounded CPU 정책은 image/Spec 모두 UID0만 허용하므로 이 실제 이미지를 아직 수용하지
못한다. 이는 노드 종료·Kubernetes 권한 부족·GPU allocation 부재를 증명하는 오류가 아니다.

다음 P1-O3은 **승인된 원래 Pod sandbox 사용자와 image 사용자 사이의 닫힌 숫자 UID/GID 연결**이다.
native/controller의 host Root 권한과 namespace 내부 process 사용자를 구분하고, 기존 signed UID0
bytes는 보존한다. incoming UID/OCI 채택·강제 root image rewrite·named-user 임의 host lookup 없이
현재 원래 metadata/중앙 graph와 승인된 최초 Spec을 연결한다. 이어 같은 approved image/content/rootfs·
전용 daemon/state/netns·concrete sole creator를 실제 설치해 full CPU/native·absolute OS·단절/전체
manager crash/Root 복원·철회/경쟁/부하를 수용한다. 같은 승인을 반복하지 않는다.

이후 실제 GPU allocation/fence/Open·같은 사용자 LWS 비영 중앙 정산·멀티노드 결과/진척·ETA/중지/drain
→ 같은 offline P2 공식 API/CLI/worker 여정 → P3 실제 장애/복구/RPO/RTO·고정 전체 RC가 남는다.
local TEST store/kernel/native/OS 양성·실제 compilation/metadata 읽기·실제 CPU/GPU 수용과 전체 수집/
실행/통과는 검증 자료에서 구분한다. 첫 팀 배포판은 미완료다.
