# v0.547 — 독립 CDI Create 검증 연결

기준 `45bca34` / v0.546 / schema062. [현재 상태](status.md), [검증 증거](../evidence/runtime-cdi-create-policy-v0547-2026-10-11.json), 기존 [ARM 준비](runtime-arm-native-input-preparation-v0546.md), [Create 경로](runtime-member-create-policy-v0542.md), [독립 CRI 정책](runtime-cri-policy-authoring-v0534.md)을 이어간다. 새 회계기·profile·journal·GPU 권위가 아니라 실제 plugin의 무작위 metadata와 독립 정책 사이의 호환성 결함을 보정한다.

## 문제와 독립 입력

현재 plugin의 CDI annotations+CRI/UUID 설정은 device 목록 외에 임의 request UUID를 annotation key에 포함한다. 그 UUID를 미래 Create 전에 독립 고정 byte로 예측할 수 없다. 과거 opaque 비교는 모든 annotation을 exact하게 보존하므로 정상 CDI 응답도 거절할 수 있었다. 실제 미래 Create를 먼저 받아 독립 정책으로 채택하거나 plugin 전역 설정을 바꾸어 해결하지 않는다.

`runtime_cdi_annotations`의 opt-in은 기존 rpc에 `cdi_annotations: {key_prefix: "cdi.k8s.io/nvidia-device-plugin_"}`를 명시한다. 기존 deferred Create와 original-host-cri-journal-v1 custody가 필수다. 이 필드가 없으면 기존 exact opaque 동작 그대로다. 독립 `create_opaque_base64`의 기존 proto `config.CDI_devices`에는 operator가 승인한 순서의 `nvidia.com/gpu=GPU-<canonical UUID>` 목록을 넣는다. list는 중복 없이 기존 allocation_plan.device_uuids 전체와 일치해야 한다. 기존 GPUMap은 해당 node/boot의 물리 device mapping을 별도로 검사한다. full-GPU 기존 지원 범위를 유지하며 다른 vendor/MIG/all/추가 device를 소급 승인하지 않는다.

approved opaque에 cdi.k8s.io/ annotation이 이미 있으면 거절한다. 독립 annotation이 class에 가려지는 것을 막는다. 정책의 알 수 없는 key·custom prefix·잘못된 UUID·빈/중복/다른 plan/device 목록은 중앙 member 조회나 writable host I/O 전에 거절한다. 미래 Pod UID/CID/원문을 발명하지 않는다.

## 수신 비교와 원래 원문

수신 canonical Create의 기존 program/routing 제거 copy에만 비교를 적용한다. 기존 termination-file class를 먼저 적용하고, CDI class는 정확히 한 개의 default NVIDIA key와 canonical UUIDv4/RFC variant를 요구한다. value는 독립 목록의 동일 순서·exact comma join이고 CDI_devices도 독립 순서 그대로여야 한다. 다른 vendor/prefix·다른 variant·대문자/추가 suffix·추가 annotation·빈/중복/다른 GPU·공백/추가 device는 거절한다. 그 key 한 개를 비교 copy에서만 제거한 후 나머지 opaque bytes 전체를 독립 승인 정책과 exact 비교한다.

실제 반환 template과 원래 S1 원문에서는 annotation/UUID/CDI 목록을 제거·대체하지 않는다. 기존 template의 CID 제거/routing 처리만 유지한다. 다른 annotation·host mount/options/device·security·log bytes는 exact이며 program/env/image/CPU·memory는 기존 실제 중앙/Pod 검증이 담당한다. query/Owned/read/stop의 새 조건을 추가하지 않는다. CDI spec 읽기/주입·mount·env 생성·native 호출·source fact 생성0이다.

순수 class 비교는 서로 다른 UUID를 가진 요청 여러 개에 대해 같을 수 있지만 실행·재전송 허가가 아니다. 기존 S1의 original execution/member/full first wire·HostCRIIntent/result와 현재 권한/native lease/CAS가 그대로 담당한다. 한 intent 뒤 ACK가 유실되면 Unknown을 유지하고, 다른 UUID로 교체하거나 같은 요청을 재실행하지 않는다. 물리 반환/fence/할당/정산 권위를 annotation이나 device 이름에서 추정하지 않는다. 중앙 usage/release·원장·Credit·현재 권한·불변 이력·원자 감사 변경0이다.

## 구현과 검증 수준

개발 source1494 중 기존 runtime_gpu_host_execution1 변경·신규 module/test2다. _independent_inputs/_rpc_inputs의 bound/unbound 공유 검사와 check_deferred_create에 연결했다. 기존 frozen CRI proto/descriptor·SQL001..062/uv.lock63/native70/원본11/frozen45는 변경하지 않는다.

최종 관련 28파일/1,405 수집·실행·통과, 신규58 포함·실패/오류/skip0이다. 같은 최종 source에서 겹치지 않는 13파일507개(578.00초·경고2)와 15파일898개(595.72초·경고2)를 병렬 실행했다. 고유 case ID와 전체 collection/JUnit를 exact 대조했다. 전체560파일15,837 수집만/전수 실행0이다. 원래 private S1의 32경쟁·첫 UUID 원문 보존·commit ACK 유실·두 새 프로세스 재시작·Unknown/재실행 거절·current 재검사 전 native 효과0·graph/bound/Create/termination 복합 비교·입력 변조를 시험했다. TEST member/native port와 실제 local SQLite/process 증거이며 cluster GPU 수용이 아니다.

초기48·확대2실패/53통과·보정55·추가 집중212는 최종 회귀에 중복 합산하지 않는다. 확대 실패는 fixture가 Run의 고정 execution hash와 capture의 다른 hash를 섞은 계보 오류다. 같은 원래 capture로 Run/result/Create를 연결하고 최초 실패 log/JUnit를 보존했다. capture mutation 시험도 유효한 초기 current를 확인한 뒤 변조하도록 보강했다. 최초 관련 실행은 1실패/1,401통과였다. 과거 preflight가 호출하는 _rpc_inputs의 기존 signature를 보존하지 못한 오류를 보정해 device_uuids=None 기본값을 유지하되 CDI opt-in에는 독립 plan을 반드시 요구한다. legacy/CDI-no-plan/CDI-plan 3개 회귀를 추가했다. 실패 기록과 각 실행 source hash를 보존하며 이전 통과/실패를 최종 수치에 합산하지 않는다. 제품 guard 완화0이다.

Ruff/format·mypy·설계·OpenAPI·고정 CRI descriptor·diff와 문서 링크/비밀 scan은 최종 증거의 static_review를 따른다. 기존 source1491/native70/SQL·lock63/원본11/동결45/서명 이력·직전15증거/private1895를 대조했다. 독립 새 /tmp PostgreSQL fixture 두 개는 종료·제거했고 자체 잔존0이다. 보존35DB는 사용하지 않았다.

## 실제 GET와 미설치 경계

현재 Rancher subject/node UID/boot/helper·제품4 UID/spec/Ready1·API/DB Pod·Secret hash를 전후 읽었다. nvidia-device-plugin-daemonset의 원래 UID/spec SHA·image v0.19.2·strategy cdi-annotations,cdi-cri/device UUID/PASS_DEVICE_SPECS true와 명시된 CDI_ANNOTATION_PREFIX=cdi.k8s.io/를 GET-only로 확인했다. envFrom은 없으며 다른 GFD/MPS 역할을 실제 allocator3개로 표시하지 않는다. 이 설정은 실제 사용자 Create packet 수신이나 GPU allocation/fence 권위가 아니다.

[NVIDIA v0.19.2 구현](https://raw.githubusercontent.com/NVIDIA/k8s-device-plugin/v0.19.2/internal/plugin/server.go)의 request UUID/qualified name 전달과 [CDI v1.1.0 key/value 형식](https://raw.githubusercontent.com/cncf-tags/container-device-interface/v1.1.0/pkg/cdi/annotations.go)을 대조했다. 실제 config와 소스 기반 호환성 판단을 실제 실행 원문 증거와 구분한다. CDI-only 경로에서 필요한 것으로 추정한 NVIDIA_VISIBLE_DEVICES를 사용자 env에 추가하지 않는다.

원래 installed loader로 AMD source9 네 개의 같은 신원·public registration·TLS current를 읽었다. 공식 API/CLI 사용자 Draft1/placement1/Ready scope5/policy2/Credit는 직전546 읽기에 대조했다. balance.as_of만 읽기 시각 전진·새 token/source CAS0이다. 기존 유효 fixture token을 재사용했으며 scope 만료2026-10-11T15:08:20.940314Z 연장0이다. 제품 image523/설치 host544 payload699/source9 유지·새547 module 설치0·CNI/키/원문 공급0·Pod/RBAC/host/native/GPU 변경0이다. 수동 SQL/보존35DB/old product API·DB 접촉0·기존 snapshot의 old namespace UID GET-only는 구분한다.

## 다음 필수 개발·시험

P1-O3: 독립 Create fixed policy/native 입력과 ARM source/infrastructure 준비를 마치고 원래 caller incarnation·한 retained original manager/primary/kubelet FD lifetime·조건부 원복을 연결한다. 새 CDI 구현을 포함한 coherent 설치/source current를 실제 native 효과 전에 연결한다. 이미 공급한 CNI/키/archive를 다시 만들거나 준비 안 된 첫 실행으로 Unknown을 만들지 않는다. 공식 actual group/Pod selector→checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 중앙 비영 정산/다중 노드가 필수다.

이후 같은 설치 P2 공식 사용자/재시작·복구→P3 지원 범위/운영·장애/runbook/RC·최종 전수 실행이다. 첫 배포판 미완료·동일 승인 재질의/선택 기능/종료 조건 축소/Unknown·Credit·slot 강제 해제0이다. 효과 직전 권한·scope·UID/boot/source/feature와 CNI/IPAM/log/cache/route 영향·기존 승인을 재대조한다.
