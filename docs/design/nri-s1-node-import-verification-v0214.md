# v0.214 NRI S1 node import 독립 검증

2026-09-28 KST. [현재 상태](status.md),
[검증 기록](../evidence/nri-s1-node-import-verification-v0214-2026-09-28.json),
[v0.213 내구 전송 ACK](nri-s1-durable-transfer-ack-v0213.md),
[v0.210 import 수명주기](nri-s1-secure-import-lifecycle-v0210.md)를 함께 본다.

## 목적과 증거 경계

전송의 `AckCommitted`와 import Pod의 종료만으로 node containerd에 image reference와 필요한 content가 남았다고
판정할 수 없다. 반대로 API404, Pod 삭제, 관측 누락은 image/GPU/물리 반환이나 Credit·호출 slot 해제의 근거가 아니다.
v0.214의 `verify_nri_s1_node_import.py`는 새 회계기를 만들지 않고 한 secure-import attempt의 서로 다른 근거를 다음과
같이 결합한다.

1. current certificate가 포함된 exact 4-object plan과 plan receipt를 offline 재검증한다.
2. 별도 transfer chain이 `AckCommitted`이고 artifact/certificate hash가 plan과 일치해야 한다.
3. immutable lifecycle journal이 네 객체의 current UID를 모두 보존하고 create/delete outcome이 Unknown이 아니어야 한다.
4. current target을 전후 두 번 대조하고 import Pod를 journal UID로 GET한다. 계획한 전체 spec이 current Pod에 포함되고,
   terminal `Succeeded/Completed/exit0/restart0`, digest-pinned helper image/imageID와 exact completion marker를 요구한다.
5. 현재 subject와 `pods/exec` 권한을 매번 다시 읽은 뒤, current NVIDIA toolkit helper의 UID·node·privileged 상태·
   read-only `/host` mount·digest를 고정한다. 이 helper에서 고정된 read-only `ctr images list name==REF`와
   `ctr images check --quiet name==REF`만 실행한다. 각 exec 뒤 helper를 같은 UID로 다시 읽는다.

성공 영수증은 node reference와 current-platform content readiness만 `true`로 둔다. verifier 자신은 import/remove/GC,
cluster object 변경, host permission 변경을 하지 않는다. no-hostPath workload, GPU 실행·물리 반환, allocation/fence,
Credit·usage/release·slot 권한은 모두 `false`다. 후속 정산은 기존 중앙 usage/release·원장·Credit 경로만 사용한다.

## 내구성·경쟁·재시작

결과는 owner-private parent의 새 absolute path에 O_EXCL mode0600으로 쓰고 file과 parent를 fsync한다. 같은 출력 path의
경쟁자는 하나만 이기며 기존 결과를 덮어쓰지 않는다. strict offline verifier는 exact field set, UUID/hash/image/helper,
authority false flag와 optional current target binding을 다시 계산하므로 재시작한 후 구조·형식 mismatch나 다른 boot/node에
영수증을 재사용할 수 없다. 영수증 SHA를 원래 import plan과 외부에서 다시 묶는 것은 v0.215 smoke handoff가 수행한다.

plan/transfer/lifecycle가 불완전하면 kubeconfig를 열기 전에 중단한다. 이후 Pod 실패, subject/access 변경, helper 교체,
manifest digest 형식 오류, content 미준비, closing target drift 중 하나라도 발생하면 영수증을 쓰지 않는다. verifier의
두 exec command에는 `import`, `rm`, content GC 또는 runtime restart가 없다.

## 현재 실측과 로컬 검증의 구분

현재 pilot에서 read-only로 확인한 helper는 `workstation1`의
`gpu-operator/nvidia-container-toolkit-daemonset-rthgb`, container
`nvidia-container-toolkit-ctr`, image digest `c927adbc…029c`이며 privileged `/host` mount는 read-only다. fixed existing
helper reference에 대해 `ctr images list`와 `ctr images check --quiet` 출력 형식을 확인했다. 이는 후보 image import,
새 object create/delete, no-hostPath smoke 또는 GPU 실행 증거가 아니다.

검증기 집중 **13/13**, 검증기를 포함한 NRI/renderer/lifecycle/transfer/materializer/probe 관련 **648/648**가 socket 허용
환경에서 통과했다(경고2). 제한 sandbox의 선행 실행은 socket/file-metadata `EPERM`으로 541통과·64실패·30오류였으며
제품 결과에 합치지 않았다. 전체 suite는 **5,007건 수집만** 했고 최신 전체 실행은 v0.200의4,867/4,867이다.
Ruff/format, package mypy433 source와 새 script mypy1 source, compileall, design check를 통과했다. actual import와
node image mutation, cluster object mutation, GPU, DB/회계 변경은0이다.

## 다음 gate

다음은 current target에서 새 credential/certificate/plan/attempt/transfer receipt를 만들고 승인된 exact
node-containerd import를 수행한 뒤 이 verifier로 Pod/log와 node ref/content를 수용하는 것이다. 이어 candidate image를
사용하지만 hostPath와 privileged 권한이 없는 non-root CPU smoke를 별도 UID/lifecycle로 실행하고, journal의 known UID만
역순 정리한다. runtime restart, old image/content delete/GC, NRI socket chmod/lease, GPU, DB·회계는 이 단계에 포함하지
않는다. H200은 이 기능 gate에 필요하지 않으며 H200 driver/NCCL·메모리·성능은 별도 hardware acceptance다.
