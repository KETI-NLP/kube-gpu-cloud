# 독립 런타임 opaque 정책의 닫힌 작성 경로

## 목적과 계약

P1-O3 첫 실행은 incoming Run/Create를 정책으로 채택하지 않고 독립 설치 주체가 승인한 runtime residue를 요구한다. 기존 decoder/projection은 있지만 작성자가 protobuf를 직접 다루면서 미래 member/program/routing 필드를 섞을 위험이 있었다.
`gpu_platform_evidence.runtime_cri_policy.sandbox_policy`와 `create_policy`를 제품 Python 패키지에 추가했다. 각각 독립 승인된 PodSandboxConfig/ContainerConfig의 **잔여 필드 dict**만 받는다. caller가 승인 출처를 보유해야 하며 이 함수가 승인 출처를 만들어 주지 않는다.
동결 CRI descriptor와 기존 `sandbox_opaque_policy`/`create_opaque_policy`를 재사용한다. 새 source/wire profile/console/API/승인·native authority·journal·회계기0이다. 결과는 원래 `sandbox_opaque_base64`/`create_opaque_base64`에 넣는 정책 bytes이며 full RPC가 아니다.

```python
from gpu_platform_evidence.runtime_cri_policy import create_policy, sandbox_policy

sandbox_residue = sandbox_policy(independently_approved_sandbox_config)
create_residue = create_policy(independently_approved_container_config)
```

예시의 승인 입력은 실제 환경의 별도 승인 자료여야 한다. 중앙 template/현재 Pod/incoming snapshot을 나머지 runtime 승인으로 자동 채택하는 코드는 없다. 미래 Pod UID/CID/request/receipt를 만들어 전송하지 않는다.
닫힌 snake-case descriptor 필드, map/list와 scalar의 exact type, 알려진 enum, 정수 범위, canonical bytes와 depth/JSON/wire 크기를 검사한다. alias collision·unknown·null·bool→integer/string→integer coercion을 거절한다.
미래 member metadata와 Create program/env/labels/image reference·중앙 CPU period/quota/memory는 값이 empty/default여도 금지한다. RPC routing/sandbox config는 Config 필드가 아니므로 받지 않는다. 메시지 presence와 반복 순서·나머지 mount/device/security/annotations는 보존한다.
Run labels/annotations와 나머지 runtime 값은 그대로 독립 승인이 필요하다. 함수의 성공·정책 hash·단순 Pod map 일치는 실행/물리 반환 권위가 아니다. 기존 current member/graph/원래 Pod/프로그램/권한·effect-time/native/image/최종 OCI/device/source/S1 검사는 변경하지 않았다.
현재 parser의 bytes schema는 그대로다. 작성 함수는 operator-side local 준비에 사용할 수 있으므로 이를 쓰기 위해 완료한 host 공급/rollout을 반복하지 않는다. actual whole의 완전한 opaque/native 선언을 이번에 작성·수용했다고 주장하지 않는다.

## 최종 시험·보존

관련7파일 354 수집/실행/통과·신규52·fail/error/skip0·경고2다. `354 passed, 2 warnings in 149.41s (0:02:29)`. 전체553파일 15,335 수집만/전수 실행0·같은 source1483·고유 case·collection/JUnit exact다. 초기50은 두 full-request 부정 시험 추가 전이며 중복 합산0이다.
Ruff2파일/mypy1제품·설계/OpenAPI/CRI descriptor/diff 검사 통과·초기 import-order1은 formatter로 보정했다. 기존 source1481 전체/native70·SQL/lock63·원본11/frozen45/history·직전 private42+343 보존·자체 /tmp PostgreSQL 잔존0이다.

## 증거와 실제 범위

[검증 자료](../evidence/runtime-cri-policy-authoring-v0534-2026-10-11.json)는 신규 작성기 시험, 기존 wire/deferred Run/Create/termination/current-member 검사, 32 동시 호출과 두 새 프로세스의 재작성, 정확한 수집/JUnit·source/hash 보존을 구분한다. TEST literal은 실제 kubelet/Pod/native/GPU 승인 자료가 아니다.
현재 pilot을 GET와 기존 공식 TLS CLI로 전후 읽었다. 제품4 UID/spec/Ready1·API/DB Pod/Secret hash·node UID/boot/helper·Draft1/placement1/Ready scope5/policy2/Credit 금액을 보존했다.
같은 fixture issuer/key/subject의 1시간 read token2만 private /tmp600 파일에 만들었다. 제품 OIDC key/자격·scope 만료 `2026-10-11T15:08:20.940314Z` 변경0이다. CLI의 임시 credential 파일은 기존 API Pod private tmp에서 사용·정리했으며 durable Secret 변경0이다.
이번 actual cluster resource 변경·pilot host exec/write·source CAS/새 group/예약·GPU·kubelet 신호/device BPF·수동 DB/보존35DB/old pilot DB 접촉0이다. API의 정상 읽기와 수동 DB 접근을 구분한다.
현재 제품 image523, 마지막 검증 host532/source7·coherent prefix `runtime-pilot-f08b9ecbfab824c91bf9c0d8f4cf67ed`와 개발534의 수준은 다르다. 이번 host prefix/source 파일을 다시 읽거나 encoder를 host에 설치하지 않았다.
다음 P1-O3는 실제 독립 런타임 값으로 완전한 정책/native 입력을 준비하고 actual group/Pod selector·원래 manager FD 유지/조건부 original 복구를 한 retained owner에 연결한다. static 준비 없이 Unknown 생성/일회성 SELF probe·완료 공급 반복0이다.
효과 직전 current scope/권한/UID/boot/primary feature/공유 Pod 영향→checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 usage/release/원장/Credit 비영 정산/멀티노드→같은 P2 사용자/복구→P3 운영/RC/최종 전수 실행이다. 첫 배포판 미완료이며 기존 동일 승인 범위를 재질의하지 않는다.
