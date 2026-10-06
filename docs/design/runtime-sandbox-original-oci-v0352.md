# v0.352 — 원래 store OCI 생성과 순환 없는 CPU deadline 이름

2026-10-06 KST, 기준 `63cbfb1`, DB schema062.
[상태](status.md)/[검증](../evidence/runtime-sandbox-original-oci-v0352-2026-10-06.json)을 함께 본다.
실제 pilot은 v0.350/payload235b910이며 이번 로컬 변경을 아직 배포하지 않았다.

## 확인된 생성 순서와 결함

고정 containerd v2.2.3의 `podsandbox/sandbox_run.go`는 원래 OCI를 만든 뒤 `WithSpec`으로 container
store에 넣고, 그 다음 `NewTask`를 호출한다. `core/runtime/v2/bundle.go`의 `NewBundle`은 spec Any의
원문을 그대로 config.json에 쓴다. 기존 원래 CPU receipt는 container/sandbox store의 Spec도 해시한다.
따라서 receipt hash가 들어간 deadline 이름을 그 Spec 안에 먼저 넣으려면 해시 고정점이 필요하다.
v0.351의 accepted receipt 뒤 기대 hash 계산은 비교 입력의 pre-CID 문제는 풀었으나 이 store 생성
순환까지 풀지는 않았다. 기본 CRI OCI를 사후 관측해 승인값으로 채택하는 것은 해결책이 아니다.

또한 Go `WithSpec`의 구조체 재인코딩은 빈 배열·명시 zero 필드를 생략할 수 있다. Python canonical
원문과 같다고 가정하지 않고, 원래 생성 단계에서 승인한 bytes를 그 상태로 store에 공급해야 한다.

## 구현 계약

`SandboxOCIApproval.original(preparation, container_id)`는 **store 삽입/receipt 수용 전** 원래 creator가
이미 발급한 CID와 설치자가 명시한 이미지/CNI/자원 정책으로 bounded OCI bytes를 만든다. 같은 기존
creator lease와 현재 중앙 준비를 전후 검사한다. missing/late/attempted/Owned-only·외부 PID·정책/신원/
architecture 변조를 거절하며 file/store/namespace/native/OS를 변경하지 않는다. 새 CID를 발급하거나
sole creator 권위를 만들지 않는다. accepted receipt 뒤 `resolve()`도 같은 renderer를 사용한다.

새 deadline naming은 명시적 `original-cid-v1`이다. 이름은 원래 member 전체 기록·CID·naming을 해시한
`gp-sandbox-original-…service`로 정하므로 원래 store Spec 전에 결정할 수 있다. 최종 실행 target과
DeadlinePlan/기존 journal은 **최종 receipt·OCI·정책 hash도 계속 결합**한다. 이름이 같다는 이유로 다른
receipt의 실행·소유권·invocation을 수용하지 않는다. 실제 CPU containment/current/native/독립 절대
OS deadline·현재 중앙 심사는 여전히 모두 필요하다.

기존 `receipt-v1`이 기본값이며 기존 unit 이름·target canonical bytes/hash를 그대로 유지한다. 새 이름은
기존 실행에 자동 적용하지 않는다. 새 target만 `deadline_naming`을 명시하고 bootstrap/복구의 기존
target reader가 이를 보존한다. 명시 legacy/default field·Unknown naming·임의 extra field는 canonical
기록으로 받지 않는다. 새 이름 target의 rollback/Owned 정리에는 이 새 필드를 읽는 reader가 필요하다.
역사적 원문 삭제/재서명·unit 이름 재채택·Unknown 재실행은 없다.

launch → 기존 capture → prepare/policy → DeadlinePlan에 동일 naming을 전달한다. bounded mount0/
capability0/user0/device/resource/namespace 조건은 그대로이며 일반 CRI 호환을 위해 삭제하지 않았다.
독립 deadline anchor가 없는 경로에서 새 naming은 거절한다. legacy explicit SHA 경로는 유지한다.

별도 native `ociproducer.OriginalSandboxSpec`은 표준 `NewContainerOpts`를 반환해 **새 원래 container**에
승인 원문 Any를 공급한다. namespace/CID/CPU role/원래 runtime options·exact hash를 대조하고 deep copy를
유지한다. 기존 Spec이 있으면 거절하여 default OCI나 incoming config를 rewrite하지 않는다. JSON/hash
검사는 serializer 입력 보호일 뿐 image/실행 권한 검증을 대체하지 않는다. 기존 `SandboxSpec.spec`의
closed profile과 실제 native/OS/current 검사는 여전히 필수다. 제어/shim 패키지와 분리하여 원래 작은
control 바이너리의 의존성을 넓히지 않는다. 기존 native manifests/source43은 보존한다. 새 producer는
`ociproducer/build.mod`·`build.sum`을 별도로 사용한다. 기존 pinned containerd의 같은 버전으로 필요한
client/bundle 의존성을 개발 캐시에 검증·보충한 뒤 최종 빌드/시험은 `GOPROXY=off`로 수행한다.
기존 go.mod/go.sum·daemon build manifests·uv.lock을 수정하지 않았다.

## 시험 수준과 초기 실패

새 Python 시험은 생성 전 receipt 없음 → 실제 Go 원문 store serializer/기존 receipt reader → 실제
upstream `NewBundle`의 원문 유지 → 그 receipt의 수용 → 같은 expected SHA를 연결한다. store/Pod/
central 권한은 TEST이고 실제 실행 클러스터의 store·sole creator 수용은 아니다. 기존 이름/기록 보존,
새 full target/plan의 receipt 구별, 늦은 rewrite·current/PID/정책/architecture 거절·32 경쟁도 검사한다.
native 시험은 새 표준 option의 clone·기존 Spec 거절·외부 routing/options·경쟁과 원래 receipt 변조를 검사한다.

초기 93 실행/59 통과/1 실패/33 setup 오류는 adapter의 client import가 기존 제어 바이너리의 Go
의존성 범위까지 넓힌 문제다. 해당 원래 pytest 종료 뒤 패키지를 분리했다. 다음 93/92/1은 새 producer
시험의 별도 build manifest에 client/bundle 의존성이 부족한 문제다. 원문/보고서를 보존하고 최종 합계에
섞지 않는다. Go 초기 빌드 거절은 실제 실행된 native 시험 0이다. 최종 결과는 검증 JSON을 따른다.
원래 pytest/collect가 실행 중일 때 제품/TEST 편집을 하지 않는다. PG 시험은 새 /tmp fixture만 사용한다.

추가한 Known 재시작 TEST의 mandatory `OCIDeadline` 누락으로 94/93/1 거절이 있었다. 제품 guard는
정상적으로 거절했고 원래 시험 모두 종료 뒤 TEST만 보정했다. Go TEST도 원래 daemonport 시험에
client/bundle 코드를 링크하여 원래 kernel IPC fixture의 ELF를 늘렸다. 별도 `ociproducer` TEST 패키지로
분리해 원래 native43과 ELF/current/deadline 검사를 유지한다. 병렬/순차 native 초기 실패 원문을 보존한다.
Python 병렬 publication의 기존 service Begin 거절1도 보존하며 원인은 미확정이다. 동일 제품/manifest8을
유지한 단독 재시험 결과를 검증 JSON에 분리한다. 단독 통과를 실제 부하 수용이나 이 거절의 원인 확정으로
해석하지 않는다. 마지막 TEST2 보정과 무관한 14개 TEST는 이전 byte와 같으며 해당 terminal shard의
제품/manifest closure가 최종본과 같은 것을 확인한다. 초기·집중·중복 실행은 최종 합계에서 제외한다.

최종 관련 Python15파일은 598 수집/598 실행/598 통과이며 신규23을 한 번만 포함한다. native 전체
offline race는 상위73 실행/73 통과(하위 포함408 통과)로 별도 집계한다. 전체 Python377파일의
9,371건은 수집만 했다. 실패/오류/건너뜀0인 최종 관련 결과를 전체 RC·실제 pilot 통과로 확대하지 않는다.

## 영향·미완료 조건·다음 티켓

이번 실제 cluster/host/node/helper/RBAC/Secret/PVC/managed DB/GPU 변경은 없다. 원래 source·키·
journal·중앙 usage/release/원장/Credit을 재사용하며 Unknown·Credit·slot을 해제하지 않는다. SQL001..062/
uv.lock·원본11·동결45·역사 서명 원문은 보존한다. 로컬 생성/bundle 시험을 실제 GPU allocation/fence,
물리 반환·full CPU/OS·전체 RC 수용으로 표시하지 않는다.

다음 P1-O3은 **이 pre-store producer의 원래 승인 transport와 실제 전용 CRI 생성 호출을 연결**하고,
같은 sole creator/source-control/dedicated runtime 설치에서 full CPU first/native·절대 OS deadline,
단절/전체 manager crash/독립 Root 복원·철회/경쟁/부하를 수용하는 것이다. 생성 option 자체를 추가한
것은 kubelet의 현재 CRI producer 호출을 변경/설치한 것이 아니다. 구체적인 host/runtime 영향은 현재
대상과 이미 승인한 격리 pilot 범위에 대조해 진행하며 같은 승인은 반복해서 묻지 않는다.

그 뒤 actual GPU allocation/fence/Open·같은 사용자 LWS의 비영 중앙 정산·멀티노드/진척·ETA/중지/drain →
동일 offline 설치의 P2 공식 API/CLI/worker 여정 → P3 actual 장애/복구/RPO/RTO와 고정 전체 RC다.
첫 팀 배포판은 미완료다. 선택 기능이나 새 회계기로 범위를 늘리지 않는다.
