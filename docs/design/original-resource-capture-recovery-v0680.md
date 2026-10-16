# v0.680 — 원래 typed 자원 관측·signed S1·pin 복구 연결

기준 `a1d817a` / schema062. 개발680과 제품 source `8d66ad3` / image675를 구분한다. 제품의 마지막 실제 수용은 v678이며 이번 증분은 LOCAL 구현·시험이다. [검증 기록](../evidence/original-resource-capture-recovery-v0680-2026-10-17.json). 한국 시간10월16일에 시작한 시험의 원래 UTC epoch와17일 결과를 구분해 보존한다. 첫 배포판은 미완료다.

## 계약과 구현

명시적 `runtime-original-target-driver-lifecycle/v4`에만 네 가지 typed 자원 graph를 원래 grant 전 capture·actor·signed S1 Start→선택 pin intent/known→Ready에 연결한다. V1/V2/V3 wire와 역사적 원문은 유지한다. 공식 설치 선택도 같은 profile을 전달하며 incoming RPC가 관측 provider나 권한을 선택하지 않는다. 관측 thread는 고정 state/coverage/close와 원래 typed pin 포트의 kernel I/O를 처리하고 현재 권한·journal·grant callback은 원래 caller에 남는다. 부분 setup/Ready 응답 유실/관측 실패에서 같은 원래 actor를 닫으며 새 observer를 재시작하지 않는다.

원래 GPUDriverObservation에 `RM_resources`와 원래 네 coverage 묶음을 보존한다. 같은 page 세대가 여러 DMA map을 지원할 수 있어 edge를 page 개수로 제한하지 않는다. 진입 때 미관측/preexisting backing은 나중의 같은 주소와 연결하지 않는다. pending 자원이 있으면 원래 Close는 같은 capture에서 미종료 상태를 유지한다. tracked-drained는 관측 map 완료일 뿐 물리 반환이 아니다. 모든 전체 반환/fence/회계/실행 권한은 false다.

`runtime-original-target-trace-pins/v3`는 기존50개와 typed52개를 합친 정확한102개를 선언한다. page master의 DMA 참조는 별도 pin 소유권으로 복제하지 않는다. 각 scope의 map shape·program map ID·named hook·cookie·zero miss와 S1 coverage를 대조한다. 새 profile만 최대65536 byte를 사용하고 기존 pin v1/v2의32768 상한은 유지한다. 부분 pin 응답 유실 때 원래 intent와 생성된 pin을 보존하고 Known/Ready/grant를 만들지 않는다.

owner 상실 뒤에는 기존 keyless 진단 복구가 같은 서명 원문·bootstrap·exclusive writer lock·현재 중앙 Owned 심사 아래 원래 pin만 RO로 연다. live 관측과 같은72-byte typed 이력 decoder/renderer를 공유하며 모든 kernel read 전후 현재 권한·pin/object를 재확인한다. 네 전체 private snapshot을 다시 읽어 비교하고 주소·세대 token·import FD를 출력하지 않는다. 새 attach/adopt/map update/key/source/journal 쓰기는 없다. 원래 Gap과 Unknown을 보존하며 진단 결과는 continuity false다.

코드: [capture](../../packages/agent/src/gpu_platform_agent/runtime_target_driver.py), [actor](../../packages/agent/src/gpu_platform_agent/runtime_target_driver_actor.py), [pin/RO decoder](../../packages/agent/src/gpu_platform_agent/runtime_target_trace_pins.py), [공유 history](../../packages/agent/src/gpu_platform_agent/runtime_rm_resource_history.py), [공유 renderer](../../packages/agent/src/gpu_platform_agent/runtime_rm_resource_report.py), [순수 계약](../../packages/evidence/src/gpu_platform_evidence/runtime_rm_resource_graph.py). 공식 설치의 닫힌 핵심 import는 기존28+새5=33개이며 임의 plugin/CLI 재귀 탐색은 없다. 실제 wheel/host capsule 공급이나 제품 재배포 수용으로 표시하지 않는다.

## 실제 검증과 보존

최종 관련28파일 **1151 수집/1151 실행/1151 통과·신규131**, 실패/오류/skip0·경고2다. collection/JUnit testcase가 정확히 일치하고 source1689 전후 SHA가 같다. 기존1679 중13개 변경·1666개 SHA 보존·새10개다. 이번 전체 프로젝트 수집/실행은0이며 관련 회귀를 전체 통과로 쓰지 않는다. 기존56 및 typed16 bytecode의 generator/program 원문은 변경하지 않았다. 원본11/SQL001..062/uv.lock/동결 자료·baseline·v679 private67개 SHA를 보존한다.

시험은 원래 signed S1·실제 로컬 actor/lock/inode·TEST kernel/driver/중앙 포트를 구분한다. V4 threaded/nonthreaded·grant 전 Ready·exact replay·여러 caller·pending→양성 free·partial attach·Ready 응답 유실 전후·변조/회귀/다른 coverage·pin102/부분52개·원래 keyless 재시작·읽기 중 철회/객체 변경/같은 counter의 private 이력 변경·기존 V1~V3·RM USER-only 거절·fresh 설치 import 누락/변조/foreign/duplicate/symlink를 검증했다. 선택한 기존 signed pin/복구 회귀는 검증 기록의 정확한 node ID를 참조한다.

예비 sandbox9 setup error와 허용 로컬9통과·pin1통과/TEST context-manager 오용1실패를 별도로 보존했다. reader의 기존 명시적 close 방식에 맞춰 TEST를 보정했으며 생산 복구 권한/재관측을 추가하지 않았다. 추가 startup 예비69통과도 최종 합계에 더하지 않는다. 첫 관련 묶음은913통과·238 setup error로 terminal1이다. 부모 증거의umask077을 자식 이미지 fixture에도 전달해 예상 rootfs mode와 달라졌다. 과거 검증 runner와 같은 자식umask022/Go cache를 명시하고 동일 고정 소스를 새 디렉터리에서 재실행했다. 부모 증거는0700/0600 비공개로 유지하며 이 실패/예비 통과를 최종 합계에 더하지 않는다.

이번 원격 host/운영 DB/보존35DB 접근·GPU/BPF 실행·observer 설치·source 회전·재배포는 모두0이다. 새 PG 기동도 없으며 로컬 signed SQLite/native fixture만 사용했다. 별도 실제 GET-only 사전 확인에서 기존 cluster/제품 namespace/Spark node/helper UID·boot가 같은지 확인했다. Spark는 kernel7.0.0-1019-nvidia/arm64/Ready이고 원래 helper는Running이다. 제품 runtime Deployment4는각Ready1/image675이며 별도pilot-oidc는Ready1/image579다. 드라이버/NVML·실제 V4 attach/사용자 GPU/반환/정산 수용을 뜻하지 않는다. 최초 product jsonpath 줄바꿈 오류는 read-only 표현식만 보정하고 재조회했다. 자원 변경·Secret 조회는0이다.

실제 예정 영향은 기존18→34 hook,50→102 pin,14→34 map,68→136 trace FD다. 추가 host 권한/RBAC·driver/firmware 변경은 없다. 실제 적용 전 대상 UID/boot/build/helper/원래 cgroup·현재 권한·설치 범위를 기존 승인과 새로 대조한다.

## 다음 개발·시험 — P1-O3/R2

새 V4 import33을 포함한 공식 후보·ARM capsule을 준비해 지원 build의 원래 V4 관측·pin/owner 상실을 실제로 검증하고 shared/exporter-peer/preexisting/pool/deferred/firmware 완전성과 원래 end/fence/전체 host FD-VMA를 묶어 적격 반환 producer를 닫는다. 완료한675 설치를 반복하거나 개인 임시 driver로 대체하지 않는다. 부분 graph·balanced counter·pin/ACK만으로 현재 RM USER-only release 거절을 제거하지 않는다. 실제 사용자 GPU를 실행해 새 Unknown을 만들기 전에 반환/복구의 적격성을 확보한다.

이어서 같은 실제 사용자 GPU/S1/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→동일 설치 P2 공식 여정/복구→P3 범위·장애/복구·RPO/RTO·runbook/RC·고정 source 전수다. 완료한 OS/firmware·capsule/source 등록이나 단순 자기 component 실험을 반복하지 않는다.
