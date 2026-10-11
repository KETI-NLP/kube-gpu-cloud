# 독립 실행 입력의 중앙 조회 전 검증 — v0.540

기준 `f26321c` / v0.539 / DB schema062. [현재 상태](status.md), [수정계획](release-simplification-revision-plan.md), [최종 검증](../evidence/runtime-independent-input-preflight-v0540-2026-10-11.json)을 함께 본다. P1-O3의 기존 first whole 준비 결함 보정이며, 새로운 실행 권위·프로필·저널·회계기를 추가하지 않는다.

## 결함과 구현

미해석 member 선언은 resource/RPC/permission 일부만 검사했다. 잘못된 native 경로·source pin·image/user/layout·GPU mapping·Kubernetes 입력이 기존 `resolve_member` 호출 뒤 full bound 검사에서야 거절됐다. 기준 모듈을 메모리에서 실행한 합성 시험에서 invalid native binary의 중앙 조회1을 재현했고, 수정 후 동일 입력은 조회0으로 거절된다. 이는 실제 클러스터 실행 실패를 재현했다는 뜻이 아니다.

`runtime_gpu_host_execution._independent_inputs`로 **기존 bound 선언의 정적 검사**를 공유한다. source/permission transport, Kubernetes TLS/경로/UID, native binary/root/pin/CRI 옵션, sandbox/image/user/layout, GPU mapping/device/mount/environment, network pin, caller/hash/namespaces/argv, protected majors와 기존 RPC 검사를 수행한다. 기존 `inputs`는 실제 Binding·intent·target·시간·namespace/node/device 연관과 full 요청 검사를 계속 수행한다.

`runtime_member_resolution.declaration`은 중앙 조회 전에 공통 검사와 selector↔mapping/Kubernetes cluster 대조를 수행한다. V2/V3는 기존 infrastructure declaration/scope/protected majors, V3는 기존 driver/scope/release sources 검사를 재사용한다. 선언은 canonical JSON으로 분리하며 원본을 변경하지 않는다. `SandboxUserPolicy.validate_fields`는 기존 numeric image-user 검사를 member SHA 없이 수행한다. 실제 constructor는 여전히 **실제 target SHA**를 요구한다. TEST binding/미래 Pod·timestamp/가짜 member SHA를 만들어 사전검사하는 경로가 아니다.

정적 검사는 파일·socket·SQLite·native provider를 열지 않는다. malformed/alias/서로 다른 scope는 deny-only다. 선언 통과·pin/hash·source GET는 현재 중앙 권한, creator lease, full Pod graph, S1/custody, effect-time/CAS, 독립 allocation/fence/물리 반환 및 중앙 usage/release·원장·Credit 심사를 대체하지 않는다. 사용자에게 임의 CRI·callback·native 권한을 제공하지 않는다.

## 시험과 실제 읽기의 구분

신규109개는 독립 필드45의 조회 전 거절과 JSON 재읽기45, IO/가짜 target 금지, 32 동시 invalid native 거절, 기준 코드 비교, 새 격리 프로세스 거절, infrastructure/driver/release10, alias/device 불일치5다. 초기 시험의 tuple/list assertion46 실패와 잘못된 protected-major fixture1 실패는 보존한다. fixture를 보정했으며 제품 guard를 낮추지 않았다. 집중246 통과는 최종 회귀에 중복 합산하지 않는다. 최종 관련14파일의 수집/실행/통과·고유 case·source/collection-JUnit 대조와 전체556파일 **15,643 수집만/전수 실행0**은 연결된 증거에서 확인한다.

기존 Rancher 자격·같은 fixture 읽기 token으로 실제 제품4/Secret hash/API·DB Pod/두 node UID·boot/helper와 공식 TLS CLI Draft1/placement1/Ready scope5/policy2/Credit을 전후 대조한다. 현재 승인 범위의 원래 RO helper로 AMD host536 manifest/파일46/payload697, GPU mapping1·CDI metadata3·driver/runc/systemd/crictl pin, 두 node의 kubelet configz와 **기존 API Pod**의 primary sandbox 진단을 읽었다. source4/revision8은 기존 `_fresh` TLS GET, CNI6 pin/SHA·original Calico credential·layout29/빈 구조 대조를 통과했다. host write/새 자원/source CAS/CNI 실행/새 group·예약/GPU/kubelet 신호/BPF/수동 DB·보존35DB·old pilot 접촉0이다.

API Pod 진단은 미래 사용자 LWS 정책이 아니다. 현재 hostname/log directory/cgroup parent에 포함된 **다른 Pod UID·name**을 복사하지 않는다. 실제 사용자의 중앙 Binding/실제 Pod graph와 독립 운영자 runtime 정책으로 준비해야 하며, 받은 RPC residue를 자체 승인하지 않는다. 이번 읽기는 새 code540 host 설치, retained original manager FD 또는 first whole/Owned/native/GPU/정산 수용이 아니다. image523/host536/source8은 유지한다. v539 사용자/pause 원문 공급과 양 노드 검증은 이전 실제 증거이며 이번 양 노드 전체 검증이라고 소급 표시하지 않는다.

## 다음 개발·시험과 미완료 조건

같은 승인 범위를 재질의하지 않는다. 기존 공급 원문과 current source/CNI를 재사용하고, 실제 input으로 나머지 독립 opaque/native 선언 및 infrastructure의 원래 PID1/FD lease를 준비한다. 미래 group/Pod/name/UID가 필요한 필드는 공식 사용자 실행의 **실제 중앙 값**으로만 연결한다. 기존 verifier539/사전검사540를 필요한 coherent offline 설치/source current 연결에 함께 반영하고, retained original manager FD·원래 kubelet/primary FD·조건부 복구로 checked first whole/Owned를 진행한다. 단순 공급/회전만 반복하거나 준비 전 일회성 SELF probe/Unknown을 만들지 않는다.

효과 직전에 현재 권한/source/scope/UID/boot/primary feature와 Canal credential/IPAM/log/cache/route/NetworkPolicy 영향을 기존 승인과 대조한다. scope 만료 `2026-10-11T15:08:20.940314Z`를 연장하지 않았다. 이어 ARM CNI·실제 GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 중앙 비영 정산/다중 노드 → 같은 설치 P2 공식 사용자/복구 → P3 운영/RC/최종 전수 실행이다. **첫 배포판은 미완료**다. Unknown/Credit/slot의 강제 해제·새 프로젝트 우회·선택 UI/기능 추가·종료 조건 축소는 없다.
